#!/bin/bash
set -euo pipefail

cat > plot.py <<'PY'
import csv
import json
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt

with Path("traffic.csv").open(newline="") as stream:
    rows = list(csv.DictReader(stream))
minutes = sorted({r["minute"] for r in rows})
isps = sorted({r["isp"] for r in rows})
codes = sorted({r["status_code"] for r in rows})
pairs = Counter()
for row in rows:
    pairs[row["isp"], row["status_code"], row["minute"]] += int(row["requests"])

by_pair = {isp: {code: [pairs[isp, code, minute] for minute in minutes] for code in codes}
           for isp in isps}
by_isp = {isp: list(map(sum, zip(*by_pair[isp].values()))) for isp in isps}
by_status = {code: [sum(pairs[isp, code, minute] for isp in isps) for minute in minutes]
             for code in codes}
total = list(map(sum, zip(*by_isp.values())))
values = {"minutes": minutes, "all": total, "by_isp": by_isp, "by_status": by_status,
          "by_pair": by_pair}

fig, axes = plt.subplots(2, 2, figsize=(10, 7), layout="constrained")
series = {
    "All traffic": {"All traffic": total},
    "By ISP": {f"ISP {isp}": data for isp, data in by_isp.items()},
    "By status code": by_status,
    "By ISP and status code": {f"ISP {isp} / {code}": by_pair[isp][code]
                               for isp in isps for code in codes},
}
for ax, (title, lines) in zip(axes.flat, series.items()):
    for label, data in lines.items():
        ax.plot(minutes, data, marker="o", label=label)
    ax.set(title=title, xlabel="Minute", ylabel="Requests per second")
    if len(lines) > 1:
        ax.legend()

fig.savefig("figure.png")
plt.close(fig)
Path("plotted_values.json").write_text(json.dumps(values, indent=2) + "\n")
PY

python plot.py
