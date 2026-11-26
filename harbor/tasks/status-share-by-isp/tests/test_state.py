import hashlib
import math
from pathlib import Path
import re

import pytest

from chart_probe import check_delivered, read_values, replay

DIGEST = "412dd64bb4ffaa9598654c55a3d0ccdf8e3626273cde56110c409024b304a444"
GROUPS = ("All traffic", "ISP A", "ISP B")


@pytest.fixture(scope="module", params=["original", "more_503s"])
def result(request, tmp_path_factory):
    traffic = Path("traffic.csv").read_bytes()
    assert hashlib.sha256(traffic).hexdigest() == DIGEST
    counts = [(860, 140), (810, 90), (50, 50)]
    if request.param == "more_503s":
        traffic = traffic.replace(b"12:03,B,503,26", b"12:03,B,503,46")
        counts = [(860, 160), (810, 90), (50, 70)]
    expected = {group: {code: value * 100 / sum(pair) for code, value in zip(("200", "503"), pair)}
                for group, pair in zip(GROUPS, counts)}
    directory = tmp_path_factory.mktemp(request.param)
    panels = replay(directory, traffic=traffic)
    if request.param == "original":
        check_delivered(directory)
        assert read_values(Path.cwd()) == read_values(directory)
    return panels, read_values(directory), expected


def test_shares_use_each_panels_request_total(result):
    _, values, expected = result
    assert isinstance(values, dict) and values.keys() == expected.keys()
    for group, shares in expected.items():
        assert isinstance(values[group], dict) and values[group].keys() == shares.keys()
        for code, share in shares.items():
            value = values[group][code]
            assert type(value) in (int, float)
            assert value == pytest.approx(share, abs=0.050001), (group, code, value, share)


def test_pie_layout_slices_labels_and_colors(result):
    captured, _, expected = result
    panels = sorted((p for p in captured if p["wedges"]), key=lambda p: p["bounds"][0])
    assert [p["title"] for p in panels] == list(GROUPS)
    bounds = [p["bounds"] for p in panels]
    assert all(a[2] <= b[0] + 0.003 for a, b in zip(bounds, bounds[1:]))
    assert max(b[1] for b in bounds) < min(b[3] for b in bounds)
    colors = {}
    for panel in panels:
        shares = expected[panel["title"]]
        wedges = panel["wedges"]
        assert len(wedges) == len(shares)
        assert len({tuple(w["color"]) for w in wedges}) == len(wedges)
        text = " ".join(panel["texts"])
        percentages = re.findall(r"(?<![\d.])(\d+\.\d)\s*%", text)
        assert sorted(percentages) == sorted(f"{v:.1f}" for v in shares.values())
        for code, share in shares.items():
            assert re.search(rf"\b{code}\b", text)
            candidates = [w for w in wedges if math.isclose(w["pct"], share, abs_tol=0.055)]
            named = [w for w in wedges if re.search(rf"\b{code}\b", w["label"] or "")]
            if named:
                candidates = [w for w in candidates if w in named]
            if code in colors:
                candidates = [w for w in candidates if w["color"] == colors[code]]
            assert len(candidates) == 1, (panel["title"], code, share)
            colors[code] = candidates[0]["color"]
