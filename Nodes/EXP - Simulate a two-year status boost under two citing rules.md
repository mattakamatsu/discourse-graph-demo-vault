---
nodeTypeId: "node_Qbdr-LbBCb_WjPFNTnjTX"
nodeInstanceId: "01a25796-935c-768f-b9af-ccf8e1bbd330"
drafted_by: "claude"
reviewed_by:
created: "2026-12-08"
status: "done"
---
## Purpose
Test [[HYP - A short-lived status boost leaves a lasting citation advantage when citations attract citations]] in a world where we control the citing rule: does a boost that ends leave anything behind?

## Setup
Code: `experiments/status-boost-sim/sim.py`. Run: `python experiments/status-boost-sim/sim.py` (needs numpy and matplotlib, about a second).

- 2000 papers with lognormal quality (sigma 0.5), 25 years, 3 new citations per paper per year on average.
- Each year a paper's chance of being cited is proportional to quality × (citations so far + 1)^alpha.
- Papers are sorted by quality and every other one gets the prize, so prize and no-prize papers are matched on quality.
- In year 5 the prize doubles (2.0×) the prize papers' chance of being cited, for 2 years. Then it does nothing.
- alpha = 0: cite on quality alone. alpha = 0.8: also cite what is already cited. alpha = 1 is also run and saved.
- 60 runs per alpha, seeds 0–59. Output: `experiments/status-boost-sim/results.json` and `attachments/status-boost-sim.png`.

## Results
- [[RES - When citing tracked quality alone, the prize premium vanished the year the boost ended]]
- [[RES - With preferential attachment, prize papers out-cited matched papers by 15% the year after the boost and 8% 18 years later]]

## Log
- 2026-12-08: First run compared alpha 0 with alpha 1, averaging per-run ratios. alpha 1 was too noisy to read: a few runaway papers dominated each run's group means.
- 2026-12-08: Switched to alpha 0.8, kept alpha 1 in the results for comparison, and pooled citations across runs before taking the ratio. Raised runs from 30 to 60.
