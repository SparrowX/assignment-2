# traffic-time-series-by-dimension

<!-- Copied from tasks/traffic-time-series-by-dimension/task.json. This is the prompt the three fixed agents
     were given, so do NOT reword it: check-submission holds both your runs
     and this file to the descriptor's wording. Add what your verifier needs
     under the heading below instead. -->

Read traffic.csv. Each row gives the request count for one minute, ISP, and HTTP status code. Using Matplotlib, make a 2-by-2 grid of line charts with these panel titles: 'All traffic' (top left), 'By ISP' (top right), 'By status code' (bottom left), and 'By ISP and status code' (bottom right). At each minute show the total across all rows, the totals for each ISP, the totals for each status code, and the original counts for each ISP/status pair, respectively. Put minutes in time order on the horizontal axis and requests per minute on the vertical axis. Mark each sampled point and identify every series in the multi-line panels with a legend. Save figure.png.

## Required outputs

Leave `plot.py`, `figure.png` and `plotted_values.json` in `/app`. Running `python plot.py` again in a fresh copy of the working directory with the same inputs must reproduce the chart and the JSON values. Use relative paths and generate the JSON from the data used to plot. Extra figures are allowed.

Read the unmodified `traffic.csv` from the working directory. Use the following JSON structure for the plotted values. `minutes` lists the unique minute strings in time order. Every numeric array contains one integer request count per minute in the same order. ISP and status keys are strings. The example shows a single placeholder minute.

```json
{
  "minutes": ["12:00"],
  "all": [0],
  "by_isp": {"A": [0], "B": [0]},
  "by_status": {"200": [0], "503": [0]},
  "by_pair": {"A": {"200": [0], "503": [0]}, "B": {"200": [0], "503": [0]}}
}
```
