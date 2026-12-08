---
nodeTypeId: "node_2unblKFUVJkOdOnT8MstZ"
nodeInstanceId: "01a25796-935c-7311-b37b-ed7b4169522e"
drafted_by: "claude"
reviewed_by:
created: "2026-12-08"
---
## Why
[[RES - With preferential attachment, prize papers out-cited matched papers by 15% the year after the boost and 8% 18 years later]] depends on how strongly citations attract citations (alpha in the model). The demo picked 0.8. A real estimate would say which line in the figure the citation record follows.

## Next step
Take a citation dataset with yearly counts (OpenAlex has them), and fit how a paper's new citations in a year scale with its citations so far, controlling for age. Then rerun [[EXP - Simulate a two-year status boost under two citing rules]] with the fitted value and with paper aging added.
