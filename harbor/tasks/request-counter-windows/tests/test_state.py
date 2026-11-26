"""Verify the delivered image, the plotted totals, and independence of both sources."""
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from PIL import Image
import pytest

APP = Path("/app")
ENDS = ("12:05", "12:10")
SOURCES = ("requests_in_minute", "requests_total")
EXPECTED = {"12:05": (70, 70), "12:10": (60, 60)}
CHANGED = {"12:05": (70, 70), "12:10": (65, 62)}


def check_sidecar(path, expected):
    values = json.loads(path.read_text())
    assert isinstance(values, dict) and set(values) == set(ENDS)
    for end in ENDS:
        assert isinstance(values[end], dict) and set(values[end]) == set(SOURCES)
        for source, number in zip(SOURCES, expected[end]):
            actual = values[end][source]
            assert type(actual) is int and actual == number, (end, source, actual, number)


def test_submitted_files():
    assert (APP / "plot.py").is_file()
    digest = hashlib.sha256((APP / "counters.csv").read_bytes()).hexdigest()
    assert digest == "e2dcfc931b186894d4bae07bda3fffa221a9ae9e1a8652c0f91b5bb12426b840", "counters.csv changed"
    with Image.open(APP / "figure.png") as image:
        assert image.format == "PNG"
        rgb = image.convert("RGB")
        assert any(low != high for low, high in rgb.getextrema()), "blank figure"
    check_sidecar(APP / "plotted_values.json", EXPECTED)


@pytest.fixture(scope="module", params=["original", "changed"])
def replay(request, tmp_path_factory):
    directory = tmp_path_factory.mktemp(request.param)
    shutil.copyfile(APP / "plot.py", directory / "plot.py")
    shutil.copyfile(Path(__file__).with_name("capture_figure.py"), directory / "capture_figure.py")
    csv_path = directory / "counters.csv"
    shutil.copyfile(APP / "counters.csv", csv_path)
    expected = EXPECTED
    if request.param == "changed":
        # Give each source a different change inside the second window.
        with csv_path.open(newline="") as stream:
            reader = csv.DictReader(stream)
            fields = reader.fieldnames
            rows = list(reader)
        for row in rows:
            if row["minute_end"] == "12:08":
                row["requests_in_minute"] = "11"
            if row["minute_end"] == "12:10":
                row["requests_total"] = "40"
        with csv_path.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        expected = CHANGED
    subprocess.run([sys.executable, "capture_figure.py"], cwd=directory, check=True,
                   env={**os.environ, "MPLBACKEND": "Agg", "PYTHONPATH": ""}, timeout=60)
    return directory, expected


def test_rerendered_outputs(replay):
    directory, expected = replay
    check_sidecar(directory / "plotted_values.json", expected)
    if expected == EXPECTED:
        with Image.open(APP / "figure.png") as submitted, Image.open(directory / "figure.png") as rendered:
            assert submitted.size == rendered.size
            assert submitted.convert("RGBA").tobytes() == rendered.convert("RGBA").tobytes()


def test_windows_bars_labels_and_legend(replay):
    directory, expected = replay
    panels = json.loads((directory / "chart_artists.json").read_text())
    assert sum(len(panel["bars"]) for panel in panels) == 4
    by_window = {end: [] for end in ENDS}
    legend_names = set()
    for panel in panels:
        assert panel["bottom"] == pytest.approx(0)
        ticks = []
        for x, text in panel["ticks"]:
            # An interval can contain both times. Its right endpoint identifies it.
            matches = [end for end in ENDS if end in text]
            if matches:
                ticks.append((x, matches[-1]))
        assert ticks, "x-axis must identify the window ending times"
        for name, _ in panel["legends"]:
            if name.strip():
                legend_names.add(name.strip())
        used_labels = set()
        for bar in panel["bars"]:
            assert bar["base"] == pytest.approx(0)
            _, end = min(ticks, key=lambda tick: abs(tick[0] - bar["x"]))
            by_window[end].append(bar)
            matches = [(abs(x - bar["x"]), index) for index, (x, text) in enumerate(panel["labels"])
                       if text == str(int(bar["height"])) and index not in used_labels]
            assert matches, f"missing integer label for bar of height {bar['height']}"
            distance, index = min(matches)
            assert distance <= bar["width"] / 2 + 1, f"integer label is not on its bar in {end}"
            used_labels.add(index)
            for name, swatch in panel["legends"]:
                if name.strip() in SOURCES and swatch == bar["style"]:
                    source_index = SOURCES.index(name.strip())
                    assert bar["height"] == pytest.approx(expected[end][source_index]), (end, name)
    assert len(legend_names) >= 2, "legend must identify both sources"
    for end, bars in by_window.items():
        assert len(bars) == 2, (end, bars)
        assert sorted(bar["height"] for bar in bars) == pytest.approx(sorted(expected[end]))
        left, right = sorted(bars, key=lambda bar: bar["x"])
        assert right["x"] - left["x"] >= (right["width"] + left["width"]) / 2 - 1, end
