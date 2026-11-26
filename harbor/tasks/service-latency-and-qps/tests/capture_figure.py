"""Capture panel geometry and visible bar values when plot.py saves figure.png."""
import json
import runpy
from functools import wraps
from pathlib import Path

from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

savefig = Figure.savefig


@wraps(savefig)
def record(figure, fname, *args, **kwargs):
    result = savefig(figure, fname, *args, **kwargs)
    target = getattr(fname, "name", None) if not isinstance(fname, (str, Path)) else fname
    if not target or Path(target).resolve() != Path("figure.png").resolve():
        return result

    figure.canvas.draw()
    renderer = figure.canvas.get_renderer()
    panels = []
    for ax in figure.axes:
        if not ax.get_visible():
            continue
        bars = [bar for bar in ax.patches if isinstance(bar, Rectangle) and bar.get_visible()]
        bounds = ax.get_window_extent(renderer)
        labels = [label.get_text() for label in ax.texts if label.get_visible()]
        for label in figure.texts:
            box = label.get_window_extent(renderer)
            if label.get_visible() and bounds.x0 <= (box.x0 + box.x1) / 2 <= bounds.x1:
                labels.append(label.get_text())
        panels.append({
            "bounds": [float(v) for v in bounds.extents],
            "ylim": [float(v) for v in ax.get_ylim()],
            "units": " ".join(label.get_text() for label in (ax.xaxis.label, ax.yaxis.label)
                              if label.get_visible()),
            "bars": [[float(bar.get_y()), float(bar.get_height())] for bar in bars],
            "labels": labels,
        })
    Path("captured_panels.json").write_text(json.dumps(panels))
    return result


Figure.savefig = record
runpy.run_path("plot.py", run_name="__main__")
