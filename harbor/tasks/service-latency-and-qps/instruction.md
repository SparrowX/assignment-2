# service-latency-and-qps

<!-- Copied from tasks/service-latency-and-qps/task.json. This is the prompt the three fixed agents
     were given, so do NOT reword it: check-submission holds both your runs
     and this file to the descriptor's wording. Add what your verifier needs
     under the heading below instead. -->

Two instances served traffic concurrently during the same 10-second observation window. Instance A completed 90 requests with a mean request duration of 10 ms. Instance B completed 10 requests with a mean request duration of 100 ms. Using Matplotlib, make a figure with two side-by-side panels showing service-wide metrics across all completed requests. On the left, plot the mean request latency in milliseconds. On the right, plot throughput in completed requests per second (QPS). Draw one bar per panel, start both y-axes at zero, include units in the axis labels, and label each bar with its numeric value. Save figure.png.

## Required outputs

Leave the following files in the working directory (`/app`). The observation window and all input numbers are in the prompt above.

- `plot.py` is the self-contained Matplotlib script. Running `python plot.py` from a fresh working directory must reproduce the figure and JSON file using relative paths.
- `figure.png` is the requested two-panel chart. Additional images are allowed.
- `plotted_values.json` is a JSON object with exactly two numeric fields, `mean_latency_ms` and `throughput_qps`. Write the same values used as the heights of the left and right bars, respectively. The zeros below illustrate the format.

```json
{"mean_latency_ms": 0, "throughput_qps": 0}
```
