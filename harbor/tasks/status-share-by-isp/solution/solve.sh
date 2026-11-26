#!/bin/bash
set -euo pipefail

cat > plot.py <<'PY'
import csv
import json
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt

panels = {"All traffic": Counter(), "ISP A": Counter(), "ISP B": Counter()}
with Path("traffic.csv").open(newline="") as stream:
    for row in csv.DictReader(stream):
        code = row["status_code"]
        count = int(row["requests"])
        panels["All traffic"][code] += count
        panels[f"ISP {row['isp']}"][code] += count

codes = sorted(panels["All traffic"])
palette = plt.get_cmap("tab10").colors
colors = dict(zip(codes, palette))
values = {}
fig, axes = plt.subplots(1, 3, figsize=(10, 3.5), layout="constrained")
for ax, (title, counts) in zip(axes, panels.items()):
    total = sum(counts.values())
    values[title] = {code: 100 * counts[code] / total for code in codes}
    ax.pie([values[title][code] for code in codes], labels=codes, autopct="%.1f%%",
           colors=[colors[code] for code in codes], startangle=90)
    ax.set_title(title)

fig.savefig("figure.png")
plt.close(fig)
Path("plotted_values.json").write_text(json.dumps(values, indent=2) + "\n")
PY

python plot.py
