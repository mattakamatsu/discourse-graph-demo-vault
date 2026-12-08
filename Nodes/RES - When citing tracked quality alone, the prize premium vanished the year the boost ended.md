---
nodeTypeId: "node_i7PzyKw2NfkA8asBfxeey"
nodeInstanceId: "01a25796-935c-7f98-9acc-e9e876ecd641"
drafted_by: "claude"
reviewed_by:
created: "2026-12-08"
---
With citing proportional to quality alone, papers whose authors won the prize were cited 1.99× as often as matched papers in the last boost year, and 0.99× as often the year after: no premium left.

## Grounding
![[status-boost-sim.png]]

Blue dashed line. Numbers from `experiments/status-boost-sim/results.json`, alpha 0.0, prize ÷ no-prize citations per year:

| Year | Ratio |
|---|---|
| last boost year (6) | 1.99 (single runs 1.90–2.07) |
| 1 year after (7) | 0.99 (single runs 0.95–1.04) |
| 5 years after (11) | 1.00 (single runs 0.95–1.04) |
| final (24) | 1.00 (single runs 0.96–1.05) |

## Method context
- Experiment: [[EXP - Simulate a two-year status boost under two citing rules]]
- Parameters: alpha 0, 60 runs of 2000 papers.
- Run on: 2026-12-08.

## Caveats
- Prize papers still ended with 1.05× the total citations, all of it banked during the boost.
- A toy model: papers don't age, the field doesn't grow, and quality is known exactly to the model.
