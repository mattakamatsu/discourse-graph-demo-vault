---
name: dg-log-experiment
description: Use when setting up, running or logging a computational experiment in this vault, or turning a run's output into results. Triggers include "let's test this with a simulation", "run the analysis", "log this run", "what did the run show", "make RES nodes from the output", or working in experiments/. Creates an EXP node and experiments/<name>/ folder, keeps a dated log, and stages results whose numbers come only from output files.
---

# Log an experiment

The point is that every number in the graph can be traced to a file a run wrote, and every run to the code and parameters that produced it.

## Set up

1. **Name what it tests.** Find the HYP or QUE (`python3 scripts/dg.py list`). Create the experiment node: `python3 scripts/dg.py new EXP "<what we'll do>"`, and propose `EXP tests HYP` (skill `dg-relate`).
2. **Make the folder** `experiments/<short-name>/` with the code. The script writes its numbers to `results.json` (or CSV) next to itself, and figures to `attachments/<short-name>*.png`. Fix the random seeds so a rerun gives the same numbers.
3. **Fill the EXP's Setup section**: the code path, the run command, every parameter.

## Run and log

4. **Run it** and read the output file, not just the terminal.
5. **Add a dated line to the EXP's Log** for each run: what changed and why, including runs that didn't work. A failed run is a result worth keeping.
6. **Look at every figure** before using it, for clipped axes, overlapping labels, and whether it shows what the text will say.

## Stage results

7. **One RES per observation**, past tense, with the number: first as `#res-candidate` lines in an Inbox note (skill `dg-capture`), or as nodes if the person asks. Copy each number from the output file and name the file. Embed the figure with `![[file.png]]`.
8. **Put limits in Caveats**: model simplifications, parameter choices that weren't measured, spread across runs.
9. **Link** each RES `derived from` the EXP, and propose what it supports, opposes or informs.
10. **Check**: `python3 scripts/dg.py check`.

`Nodes/EXP - Simulate a two-year status boost under two citing rules.md` is a worked example.
