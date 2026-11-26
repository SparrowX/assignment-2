#!/bin/bash
set -euo pipefail

cat > plot.py <<'PY'
import json
from pathlib import Path

import matplotlib.pyplot as plt

requests = 1000
l1_hits = 800
l2_hits = 150
l2_lookups = requests - l1_hits
rates = {"L1": 100 * l1_hits / requests, "L2": 100 * l2_hits / l2_lookups,
         "Overall": 100 * (l1_hits + l2_hits) / requests}

fig, ax = plt.subplots(figsize=(6, 4), layout="constrained")
bars = ax.bar(list(rates), list(rates.values()))
ax.set(ylim=(0, 100), ylabel="Hit rate (%)")
ax.bar_label(bars, labels=[f"{value:g}%" for value in rates.values()], padding=2)
fig.savefig("figure.png")
plt.close(fig)
Path("plotted_values.json").write_text(json.dumps(rates, indent=2) + "\n")
PY

python plot.py
