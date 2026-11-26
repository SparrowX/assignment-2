"""Verify the submitted chart represents the whole service over one shared window."""
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image
import pytest

APP = Path("/app")
EXPECTED = {"mean_latency_ms": 19, "throughput_qps": 10}
LATENCY_UNIT = r"\b(?:ms|msecs?|milliseconds?)\b|毫秒"
QPS_UNIT = (r"\bqps\b|\b(?:req(?:uest)?s?|queries)\s*(?:/|per)\s*"
            r"(?:s|secs?|seconds?)\b|请求\s*/\s*秒")
NUMBER = r"(?<![\d.])[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"


def check_values(directory):
    values = json.loads((directory / "plotted_values.json").read_text())
    assert isinstance(values, dict) and values.keys() == EXPECTED.keys()
    for name, expected in EXPECTED.items():
        value = values[name]
        assert type(value) in (int, float) and value == pytest.approx(expected), (name, value)


def test_delivered_files():
    assert (APP / "plot.py").is_file()
    with Image.open(APP / "figure.png") as image:
        assert image.format == "PNG"
        assert any(low != high for low, high in image.convert("RGB").getextrema()), "empty canvas"
    check_values(APP)


@pytest.fixture(scope="module")
def rendered(tmp_path_factory):
    work = tmp_path_factory.mktemp("service_metrics")
    shutil.copyfile(APP / "plot.py", work / "plot.py")
    shutil.copyfile(Path(__file__).with_name("capture_figure.py"), work / "capture_figure.py")
    subprocess.run([sys.executable, "capture_figure.py"], cwd=work, check=True, timeout=60)
    return work


def test_delivered_chart_is_reproducible(rendered):
    check_values(rendered)
    with Image.open(APP / "figure.png") as delivered, Image.open(rendered / "figure.png") as fresh:
        assert delivered.size == fresh.size
        assert delivered.convert("RGBA").tobytes() == fresh.convert("RGBA").tobytes()


def test_service_metrics_in_separate_panels(rendered):
    panels = json.loads((rendered / "captured_panels.json").read_text())
    panels = sorted((panel for panel in panels if panel["bars"]), key=lambda panel: panel["bounds"][0])
    assert len(panels) == 2, "expected two panels with bars"
    left, right = (panel["bounds"] for panel in panels)
    assert left[2] <= right[0] + 1, "the latency panel must be left of the throughput panel"
    assert min(left[3], right[3]) > max(left[1], right[1]), "panels must be side by side"
    for panel, metric, units in zip(panels, EXPECTED, [LATENCY_UNIT, QPS_UNIT]):
        expected = EXPECTED[metric]
        assert len(panel["bars"]) == 1, f"{metric}: expected one service-wide bar, got {len(panel['bars'])}"
        base, height = panel["bars"][0]
        assert base == pytest.approx(0) and height == pytest.approx(expected), (metric, base, height)
        low, high = panel["ylim"]
        assert low == pytest.approx(0) and high >= expected, (metric, low, high)
        assert re.search(units, panel["units"], re.IGNORECASE), (metric, panel["units"])
        numbers = [float(n) for label in panel["labels"] for n in re.findall(NUMBER, label)]
        assert any(math.isclose(value, expected) for value in numbers), (metric, panel["labels"])
