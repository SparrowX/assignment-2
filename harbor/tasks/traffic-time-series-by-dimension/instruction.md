# traffic-time-series-by-dimension

<!-- Copied from tasks/traffic-time-series-by-dimension/task.json. This is the prompt the three fixed agents
     were given, so do NOT reword it: check-submission holds both your runs
     and this file to the descriptor's wording. Add what your verifier needs
     under the heading below instead. -->

Read traffic.csv. Each row gives the request count for one minute, ISP, and HTTP status code. Using Matplotlib, make a 2-by-2 grid of line charts with these panel titles: 'All traffic' (top left), 'By ISP' (top right), 'By status code' (bottom left), and 'By ISP and status code' (bottom right). At each minute show the total across all rows, the totals for each ISP, the totals for each status code, and the original counts for each ISP/status pair, respectively. Put minutes in time order on the horizontal axis and requests per minute on the vertical axis. Mark each sampled point and identify every series in the multi-line panels with a legend. Save figure.png.

## Required outputs

Leave these behind in `/app`, which is also the working directory. `plot.py` must
refer to these files by bare filename rather than by absolute path. State this
requirement explicitly: the verifier re-runs the script in a copied workspace,
so an absolute output path would point outside that copy.

TODO: decide whether extra images are allowed and say so. The example allows
them and grades the one named `figure.png`; requiring "exactly one figure" is
also fine, but then your verifier has to actually check it -- do not state a
rule you do not enforce.

1. **`/app/plot.py`** - the plotting script. Self-contained and re-runnable:
   `python plot.py` from `/app` must reproduce the figure with no arguments and
   no manual steps. It must read the input file rather than hard-code results,
   and it must render the same image every time it runs.
2. **`/app/figure.png`** - the chart, as saved by that script.
3. **`/app/plotted_values.json`** - the values shown in the chart. Generate this
   file from the same variables used to draw the figure. Part 3 requires this
   sidecar because the verifier cannot reliably recover exact values from the
   PNG. **TODO:** Specify the exact keys and value types, and include a small
   all-zero example like the one in `harbor/example/instruction.md`.

TODO: state the prohibitions your verifier relies on, e.g. do not modify the
input file.

Only the libraries already installed are available and there is no network
access; everything you need is in the image.
