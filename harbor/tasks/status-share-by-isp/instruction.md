# status-share-by-isp

<!-- Copied from tasks/status-share-by-isp/task.json. This is the prompt the three fixed agents
     were given, so do NOT reword it: check-submission holds both your runs
     and this file to the descriptor's wording. Add what your verifier needs
     under the heading below instead. -->

Read traffic.csv. Each row gives the request count for one minute, ISP, and HTTP status code. Using Matplotlib, draw three pie charts in one row for the entire observation period, titled 'All traffic', 'ISP A', and 'ISP B', from left to right. Slice each pie by HTTP status code. The first pie describes all requests, and the other two describe requests received by the named ISP. Show each slice's status code and percentage to one decimal place. Give each status code a consistent color across the three panels. Save figure.png.

## Required outputs

Leave `plot.py`, `figure.png` and `plotted_values.json` in `/app`. Running `python plot.py` again in a fresh copy of the working directory with the same inputs must reproduce the chart and the JSON values. Use relative paths and generate the JSON from the data used to plot. Extra figures are allowed.

The input file is `traffic.csv`. Read it from the working directory and leave it unchanged. In `plotted_values.json`, use the panel titles as keys. Each panel maps the status codes (as strings) to numeric percentages on a 0–100 scale, rounded to one decimal place or recorded at full precision.

```json
{"All traffic": {"200": 0, "503": 0}, "ISP A": {"200": 0, "503": 0}, "ISP B": {"200": 0, "503": 0}}
```
