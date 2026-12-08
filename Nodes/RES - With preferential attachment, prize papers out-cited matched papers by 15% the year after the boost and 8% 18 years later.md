---
nodeTypeId: "node_i7PzyKw2NfkA8asBfxeey"
nodeInstanceId: "01a25796-935c-7030-9087-da9617c1c5b6"
drafted_by: "claude"
reviewed_by:
created: "2026-12-08"
---
With citing proportional to quality × (citations so far + 1)^0.8, prize papers were cited 1.15× as often as matched papers the year after the boost ended, 1.12× five years after, and 1.08× in the final year, 18 years after.

## Grounding
![[status-boost-sim.png]]

Orange solid line. Numbers from `experiments/status-boost-sim/results.json`, alpha 0.8, prize ÷ no-prize citations per year:

| Year | Ratio |
|---|---|
| last boost year (6) | 2.12 (single runs 1.99–2.25) |
| 1 year after (7) | 1.15 (single runs 1.07–1.23) |
| 5 years after (11) | 1.12 (single runs 1.04–1.19) |
| final (24) | 1.08 (single runs 0.96–1.18) |

## Method context
- Experiment: [[EXP - Simulate a two-year status boost under two citing rules]]
- Parameters: alpha 0.8, 60 runs of 2000 papers.
- Run on: 2026-12-08.

## Caveats
- The premium shrinks over time, and by the final year some single runs show none (lowest 2.5% of runs: 0.96).
- alpha 0.8 is a choice, not a measurement. See [[ISS - Measure how strongly citations attract citations in real data]].
- At alpha 1 the top 1% of papers took 42% of all citations and single runs ranged 0.38–1.53 in the final year: which papers ran away mattered more than the prize.
