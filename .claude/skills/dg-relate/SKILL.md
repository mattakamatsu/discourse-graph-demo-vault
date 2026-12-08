---
name: dg-relate
description: Use when proposing or recording relations between discourse nodes in this vault. Triggers include "connect these", "what does this evidence support", "link the result to the hypothesis", "what's this related to", "accept that relation", or after promoting a node. Writes relations to relations.json through dg.py, tentative unless the person accepts them.
---

# Propose relations

Relations are judgments: does this evidence support that claim, or cut against it? Propose them with a one-line reason each; the person accepts.

## Steps

1. **See what's allowed**: `python3 scripts/dg.py types` lists triples such as `EVD supports CLM`, `RES informs ISS`, `EXP tests HYP`. Only those can be written.
2. **Read both nodes** before proposing. Propose `opposes` as readily as `supports`: evidence that cuts against a hypothesis is worth surfacing.
3. **Write each as tentative**:
   ```bash
   python3 scripts/dg.py relate "EVD - ..." supports "CLM - ..."
   ```
   The complement works too (`"CLM - ..." "is supported by" "EVD - ..."`). Running the same relation twice adds nothing.
4. **Tell the person** each relation with its reason in one line, and where to accept it: open either node, open the Discourse Context panel (telescope icon, or the command *Toggle discourse context*), and click ✓ next to the relation under *tentative relations*.
5. **Accept only when told**: `python3 scripts/dg.py relate ... --accept` accepts an existing tentative relation, or records a new one as accepted.
6. **Check**: `python3 scripts/dg.py check`. To show new accepted relations on a canvas, use `dg-canvas`.

Never write relations into frontmatter; the plugin reads only `relations.json`.
