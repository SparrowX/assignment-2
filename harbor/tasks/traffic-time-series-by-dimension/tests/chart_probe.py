"""Replay plot.py in a fresh directory and inspect the figure actually saved."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
from functools import wraps

from PIL import Image


def read_values(directory):
    return json.loads((directory / "plotted_values.json").read_text())


def replay(directory, *, traffic=None):
    shutil.copyfile("plot.py", directory / "plot.py")
    shutil.copyfile(__file__, directory / "chart_probe.py")
    if traffic is not None:
        (directory / "traffic.csv").write_bytes(traffic)
    subprocess.run([sys.executable, "chart_probe.py"], cwd=directory, check=True, timeout=60,
                   env={**os.environ, "MPLBACKEND": "Agg", "PYTHONPATH": ""})
    captured = json.loads((directory / "capture.json").read_text())
    assert hashlib.sha256((directory / "figure.png").read_bytes()).hexdigest() == captured["sha256"]
    return captured["panels"]


def check_delivered(directory):
    with Image.open("figure.png") as delivered, Image.open(directory / "figure.png") as rerun:
        assert delivered.format == rerun.format == "PNG"
        assert delivered.size == rerun.size
        assert delivered.convert("RGBA").tobytes() == rerun.convert("RGBA").tobytes()


def capture(ax):
    from matplotlib.colors import to_rgba
    from matplotlib.lines import _mark_every_path

    def style(line):
        return [list(to_rgba(line.get_color())), str(line.get_marker()), line.get_linestyle()]

    def marked_points(line):
        if str(line.get_marker()) in ("None", "", " ") or line.get_markersize() <= 0:
            return []
        path = line.get_path()
        if line.get_markevery() is not None:
            path = _mark_every_path(line.get_markevery(), path, line.get_transform(), ax)
        return path.vertices.tolist()

    lines = [line for line in ax.lines if line.get_visible() and len(line.get_xdata())]
    legend = ax.get_legend()
    entries = []
    if legend is not None and legend.get_visible():
        for text, handle in zip(legend.get_texts(), legend.legend_handles):
            entries.append([text.get_text(), style(handle) if hasattr(handle, "get_marker") else None])
    scatters = [[list(map(float, offset)) for offset in collection.get_offsets()]
                for collection in ax.collections if collection.get_visible() and hasattr(collection, "get_offsets")]
    return {"title": ax.get_title(), "bounds": list(map(float, ax.get_position().extents)),
            "ticks": [[float(t), label.get_text()] for t, label in zip(ax.get_xticks(), ax.get_xticklabels())],
            "xlim": list(map(float, ax.get_xlim())), "legend": entries, "scatters": scatters,
            "lines": [{"x": list(map(float, line.get_xdata(orig=False))),
                       "y": list(map(float, line.get_ydata(orig=False))),
                       "style": style(line), "markers": marked_points(line)} for line in lines]}



if __name__ == "__main__":
    from matplotlib.figure import Figure

    savefig = Figure.savefig

    @wraps(savefig)
    def record(figure, fname, *args, **kwargs):
        result = savefig(figure, fname, *args, **kwargs)
        target = fname if isinstance(fname, (str, Path)) else getattr(fname, "name", None)
        if isinstance(target, (str, Path)) and Path(target).resolve() == Path("figure.png").resolve():
            figure.canvas.draw()
            panels = [capture(ax) for ax in figure.axes if ax.get_visible()]
            digest = hashlib.sha256(Path(target).read_bytes()).hexdigest()
            Path("capture.json").write_text(json.dumps({"panels": panels, "sha256": digest}))
        return result

    Figure.savefig = record
    runpy.run_path("plot.py", run_name="__main__")
