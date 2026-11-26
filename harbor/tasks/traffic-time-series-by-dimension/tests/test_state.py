import csv
import hashlib
import io
import math
from pathlib import Path
import re

import pytest

from chart_probe import check_delivered, read_values, replay

DIGEST = "412dd64bb4ffaa9598654c55a3d0ccdf8e3626273cde56110c409024b304a444"
TITLES = ("All traffic", "By ISP", "By status code", "By ISP and status code")


def expected_values(traffic):
    rows = list(csv.DictReader(io.StringIO(traffic.decode())))
    minutes = sorted({r["minute"] for r in rows})
    isps = sorted({r["isp"] for r in rows})
    codes = sorted({r["status_code"] for r in rows})

    def series(isp=None, code=None):
        return [sum(int(r["requests"]) for r in rows if r["minute"] == minute
                    and (isp is None or r["isp"] == isp) and (code is None or r["status_code"] == code))
                for minute in minutes]

    return {"minutes": minutes, "all": series(), "by_isp": {i: series(i) for i in isps},
            "by_status": {s: series(code=s) for s in codes},
            "by_pair": {i: {s: series(i, s) for s in codes} for i in isps}}


@pytest.fixture(scope="module", params=["original", "shuffled_and_changed"])
def result(request, tmp_path_factory):
    traffic = Path("traffic.csv").read_bytes()
    assert hashlib.sha256(traffic).hexdigest() == DIGEST
    if request.param == "shuffled_and_changed":
        header, *rows = traffic.replace(b"12:03,B,503,26", b"12:03,B,503,46").splitlines()
        traffic = b"\n".join([header, *reversed(rows)]) + b"\n"
    directory = tmp_path_factory.mktemp(request.param)
    panels = replay(directory, traffic=traffic)
    if request.param == "original":
        check_delivered(directory)
        assert read_values(Path.cwd()) == read_values(directory)
    return panels, read_values(directory), expected_values(traffic)


def test_each_minutes_counts(result):
    _, values, expected = result
    assert values == expected
    def check_types(node):
        if isinstance(node, dict):
            for key, child in node.items():
                if key != "minutes":
                    check_types(child)
        else:
            assert all(type(value) is int for value in node)
    check_types(values)


def test_layout_lines_and_legends(result):
    captured, _, expected = result
    panels = {p["title"]: p for p in captured if p["lines"]}
    assert len([p for p in captured if p["lines"]]) == len(TITLES)
    assert set(panels) == set(TITLES)
    tl, tr, bl, br = [panels[t]["bounds"] for t in TITLES]
    assert max(tl[2], bl[2]) <= min(tr[0], br[0]) + 0.003
    assert max(bl[3], br[3]) <= min(tl[1], tr[1]) + 0.003
    groups = [{(): expected["all"]}, {(i,): v for i, v in expected["by_isp"].items()},
              {(s,): v for s, v in expected["by_status"].items()},
              {(i, s): v for i, status in expected["by_pair"].items() for s, v in status.items()}]
    for title, series in zip(TITLES, groups):
        panel = panels[title]
        assert panel["xlim"][0] < panel["xlim"][1]
        assert len(panel["lines"]) == len(series), title
        for keys, ys in series.items():
            candidates = [line for line in panel["lines"] if line["y"] == ys]
            assert len(candidates) == 1, (title, keys, ys)
            line = candidates[0]
            xs = line["x"]
            assert len(xs) == len(ys) and all(a < b for a, b in zip(xs, xs[1:]))
            for x, tick in panel["ticks"]:
                for j, pos in enumerate(xs):
                    if math.isclose(pos, x, rel_tol=0, abs_tol=1e-9) and re.search(r"\d\d:\d\d", tick):
                        assert expected["minutes"][j] in tick, (title, tick, j)
            assert line["style"][2] not in (None, "", " ", "None"), (title, "missing line")
            points = {tuple(offset) for offsets in panel["scatters"] for offset in offsets}
            points.update(tuple(point) for point in line["markers"])
            assert all((x, y) in points for x, y in zip(xs, ys)), (title, "missing markers")
            if keys:
                matching = [style for label, style in panel["legend"]
                            if all(re.search(rf"(?<![a-z0-9]){key}(?![a-z0-9])", label, re.I)
                                   for key in keys)]
                assert len(matching) == 1, (title, keys, panel["legend"])
                if matching[0] is not None:
                    assert matching[0] == line["style"], (title, keys, "legend swatch")
