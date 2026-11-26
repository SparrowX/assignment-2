#!/bin/bash
set -euo pipefail
cd /app

cat > plot.py <<'PY'
import json
from pathlib import Path

import matplotlib.pyplot as plt

instances = [(90, 10), (10, 100)]  # (requests, mean latency in ms)
window_seconds = 10
completed = sum(count for count, _ in instances)
total_latency_ms = sum(count * mean_ms for count, mean_ms in instances)
values = {
    "mean_latency_ms": total_latency_ms / completed,
    "throughput_qps": completed / window_seconds,
}

fig, axes = plt.subplots(1, 2, figsize=(7, 3.5), layout="constrained")
for ax, key, ylabel in zip(axes, values, ["Mean latency (ms)", "Throughput (QPS)"]):
    bars = ax.bar(["Service"], [values[key]], width=0.5)
    ax.set_ylabel(ylabel)
    ax.set_ylim(0, values[key] * 1.2)
    ax.bar_label(bars, fmt="%g", padding=3)
fig.savefig("figure.png")
plt.close(fig)
Path("plotted_values.json").write_text(json.dumps(values, indent=2) + "\n")
PY

python plot.py
