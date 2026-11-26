from pathlib import Path
import re

import pytest

from chart_probe import check_delivered, read_values, replay

EXPECTED = {"L1": 80, "L2": 75, "Overall": 95}


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    directory = tmp_path_factory.mktemp("cache_rates")
    panels = replay(directory)
    check_delivered(directory)
    return directory, [p for p in panels if p["bars"]]


def test_per_cache_and_overall_percentages(result):
    directory, _ = result
    for source in (Path.cwd(), directory):
        values = read_values(source)
        assert isinstance(values, dict) and values.keys() == EXPECTED.keys()
        for cache, rate in EXPECTED.items():
            assert type(values[cache]) in (int, float) and values[cache] == pytest.approx(rate)


def test_axis_order_bar_heights_and_percent_labels(result):
    _, panels = result
    assert len(panels) == 1
    panel = panels[0]
    assert panel["scale"] == "linear" and panel["ylim"] == pytest.approx([0, 100])
    assert panel["ylabel"].strip() == "Hit rate (%)"
    bars = sorted(panel["bars"])
    assert len(bars) == 3
    ticks = sorted((x, label.strip()) for x, label in panel["ticks"] if label.strip())
    assert [name for _, name in ticks] == list(EXPECTED)
    for (x, base, height), (tick, name) in zip(bars, ticks):
        assert min(bars, key=lambda bar: abs(tick - bar[0]))[0] == x
        assert base == pytest.approx(0) and height == pytest.approx(EXPECTED[name])
        labels = [text for pos, text in panel["labels"]
                  if min(bars, key=lambda bar: abs(pos - bar[0]))[0] == x]
        assert any(float(n) == EXPECTED[name] for text in labels
                   for n in re.findall(r"(?<![\d.])(\d+(?:\.\d+)?)\s*%?", text)), (name, labels)
