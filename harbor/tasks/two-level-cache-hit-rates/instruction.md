# two-level-cache-hit-rates

<!-- Copied from tasks/two-level-cache-hit-rates/task.json. This is the prompt the three fixed agents
     were given, so do NOT reword it: check-submission holds both your runs
     and this file to the descriptor's wording. Add what your verifier needs
     under the heading below instead. -->

A service received 1,000 requests. Every request checked L1 once. L1 served 800 hits. All 200 misses went to L2, where 150 were served and the rest went to the origin. Using Matplotlib, draw three vertical bars labeled L1, L2 and Overall, in that order. For each individual cache, plot the percentage of its lookups that it served. For Overall, plot the percentage of incoming service requests served by either cache. Use a linear y-axis from 0 to 100 labeled 'Hit rate (%)' and label each bar with its percentage. Save figure.png.

## Required outputs

Leave `plot.py`, `figure.png` and `plotted_values.json` in `/app`. Running `python plot.py` again in a fresh copy of the working directory with the same inputs must reproduce the chart and the JSON values. Use relative paths and generate the JSON from the data used to plot. Extra figures are allowed.

All input numbers are in the prompt. In `plotted_values.json`, use exactly the three keys below. Record a JSON number for each percentage on a 0–100 scale. Decimal labels on the figure are allowed. The zeros illustrate the format.

```json
{"L1": 0, "L2": 0, "Overall": 0}
```
