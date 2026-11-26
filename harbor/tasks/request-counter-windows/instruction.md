# request-counter-windows

<!-- Copied from tasks/request-counter-windows/task.json. This is the prompt the three fixed agents
     were given, so do NOT reword it: check-submission holds both your runs
     and this file to the descriptor's wording. Add what your verifier needs
     under the heading below instead. -->

Read counters.csv. Both columns describe requests handled by the same service. requests_in_minute counts requests in the minute ending at the timestamp. requests_total is a cumulative counter sampled at that timestamp. The first row is the opening counter reading. Immediately after the 12:07 sample the service reset the counter to zero. Using Matplotlib, plot total requests in the two consecutive five-minute windows ending at 12:05 and 12:10. Each window excludes its start and includes its end. For each window draw two side-by-side bars: derive one from requests_in_minute and the other independently from requests_total. Label the sources in a legend, identify each window on the x-axis, start the request count axis at zero, and label each bar with its integer value. Save figure.png.

## Required outputs

Leave three files in the working directory (`/app`).

1. `plot.py` is a self-contained Matplotlib script. Running `python plot.py` again with the same input must reproduce the chart. Read `counters.csv` without changing it. Use paths relative to the working directory so the script can also run on another copy of the CSV.
2. `figure.png` is the chart saved by the script. Extra images are allowed. Identify the windows by their ending times on the x-axis.
3. `plotted_values.json` records the same integers used for the bars. Use exactly two window keys, each with exactly the two CSV column names. The following example shows the shape with placeholder zeros.

```json
{
  "12:05": {"requests_in_minute": 0, "requests_total": 0},
  "12:10": {"requests_in_minute": 0, "requests_total": 0}
}
```

Compute each series from its own column, including when the columns give different results. Use the libraries installed in the image.
