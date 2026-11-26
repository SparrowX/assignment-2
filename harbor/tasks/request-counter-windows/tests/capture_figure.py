"""Record visible Matplotlib artists while replaying the submitted script."""
import json
import runpy
from functools import wraps
from pathlib import Path

from matplotlib.figure import Figure
from matplotlib.patches import Patch, Rectangle

savefig = Figure.savefig


def style(patch):
    return [[float(channel) for channel in patch.get_facecolor()], patch.get_hatch() or ""]


@wraps(savefig)
def record(figure, fname, *args, **kwargs):
    result = savefig(figure, fname, *args, **kwargs)
    if not isinstance(fname, (str, Path)) or Path(fname).resolve() != Path("figure.png").resolve():
        return result
    figure.canvas.draw()
    renderer = figure.canvas.get_renderer()
    panels = []
    for ax in figure.axes:
        bars = []
        for patch in ax.patches:
            if not isinstance(patch, Rectangle) or not patch.get_visible():
                continue
            bounds = patch.get_window_extent(renderer)
            bars.append({
                "x": float((bounds.x0 + bounds.x1) / 2),
                "width": float(bounds.width),
                "height": float(patch.get_height()),
                "base": float(patch.get_y()),
                "style": style(patch),
            })
        if not bars:
            continue
        ticks = []
        for position, label in zip(ax.get_xticks(), ax.get_xticklabels()):
            if label.get_visible() and label.get_text().strip():
                x, _ = ax.get_xaxis_transform().transform((position, 0))
                ticks.append([float(x), label.get_text()])
        labels = []
        for label in [*ax.texts, *figure.texts]:
            if label.get_visible():
                bounds = label.get_window_extent(renderer)
                labels.append([float((bounds.x0 + bounds.x1) / 2), label.get_text().strip()])
        legends = []
        for legend in [ax.get_legend(), *figure.legends]:
            if legend is not None and legend.get_visible():
                for label, handle in zip(legend.get_texts(), legend.legend_handles):
                    legends.append([label.get_text(), style(handle) if isinstance(handle, Patch) else None])
        panels.append(dict(bars=bars, ticks=ticks, labels=labels, legends=legends,
                           bottom=float(ax.get_ylim()[0])))
    Path("chart_artists.json").write_text(json.dumps(panels))
    return result


Figure.savefig = record
runpy.run_path("plot.py", run_name="__main__")
