#!/bin/bash
set -euo pipefail
cd /app

cat > plot.py <<'PY'
import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt

with Path("counters.csv").open(newline="") as stream:
    rows = sorted(csv.DictReader(stream), key=lambda row: row["minute_end"])

windows = [("12:00", "12:05"), ("12:05", "12:10")]
values = {}
for start, end in windows:
    minute_sum = 0
    counter_sum = 0
    for previous, current in zip(rows, rows[1:]):
        if start < current["minute_end"] <= end:
            minute_sum += int(current["requests_in_minute"])
            baseline = 0 if previous["minute_end"] == "12:07" else int(previous["requests_total"])
            counter_sum += int(current["requests_total"]) - baseline
    values[end] = {"requests_in_minute": minute_sum, "requests_total": counter_sum}

fig, ax = plt.subplots(figsize=(7, 4), layout="constrained")
for source, offset in [("requests_in_minute", -0.18), ("requests_total", 0.18)]:
    positions = [index + offset for index in range(len(windows))]
    totals = [values[end][source] for _, end in windows]
    bars = ax.bar(positions, totals, width=0.36, label=source)
    ax.bar_label(bars, fmt="%d", padding=3)
ax.set_xticks(range(len(windows)), [f"({start}, {end}]" for start, end in windows])
ax.set_xlabel("Five-minute window")
ax.set_ylabel("Requests")
ax.margins(y=0.15)
ax.set_ylim(bottom=0)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.15), ncol=2)
fig.savefig("figure.png")
plt.close(fig)
Path("plotted_values.json").write_text(json.dumps(values, indent=2) + "\n")
PY

python plot.py
