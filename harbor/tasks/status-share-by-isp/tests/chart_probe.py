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
    from matplotlib.patches import Wedge

    wedges = [p for p in ax.patches if isinstance(p, Wedge) and p.get_visible()]
    legend = ax.get_legend()
    texts = [t.get_text() for t in ax.texts if t.get_visible()]
    if legend is not None and legend.get_visible():
        texts.extend(t.get_text() for t in legend.get_texts())
    return {"title": ax.get_title(), "bounds": list(map(float, ax.get_position().extents)),
            "texts": texts, "wedges": [
                {"pct": abs(float(p.theta2) - float(p.theta1)) / 3.6,
                 "color": list(map(float, p.get_facecolor())), "label": p.get_label()}
                for p in wedges]}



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
