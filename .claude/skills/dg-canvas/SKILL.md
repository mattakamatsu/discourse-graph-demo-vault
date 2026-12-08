---
name: dg-canvas
description: Use when drawing or updating a discourse canvas in this vault. Triggers include "draw a canvas", "map this out", "put the new nodes on the canvas", "show the graph for this question", "update the canvas". Writes Canvas/<name>.md through dg.py; on an existing canvas it only adds cards and arrows, so a person's layout survives.
---

# Draw or update a canvas

A canvas is where a person arranges the argument by hand. Treat their layout as theirs.

## Steps

1. **Pick the nodes.** All of them (`--all`) or a neighbourhood: a question plus what addresses it, the evidence for those, and so on. `python3 scripts/dg.py list` gives exact titles.
2. **Ask the person to close the canvas tab** in Obsidian if it's open, so the plugin doesn't save over your change.
3. **Draw**:
   ```bash
   python3 scripts/dg.py canvas "Name" --all
   python3 scripts/dg.py canvas "Name" --node "QUE - ..." --node "CLM - ..."
   ```
   - New name: lays the cards out in rows (questions on top, then hypotheses and claims, then evidence and results, then sources, experiments and issues) and draws accepted relations as arrows.
   - Existing name: adds cards that aren't there yet, in a column to the right, and arrows for relations not yet drawn. Nothing on the canvas moves.
   - `--include-tentative` also draws relations not yet accepted, every one between cards on the canvas, not only new ones. Usually better: let the person accept, then run the command again to add those arrows.
   - `--replace` redraws from scratch and loses the layout. Ask first.
4. **Check**: `python3 scripts/dg.py check` confirms every card resolves to a node and every arrow to a relation.
5. **Tell the person** what you added and that they can reopen the canvas. New cards sit to the right of the existing ones for them to place.

Edit canvases only through dg.py or Obsidian. Hand-editing the JSON can stop the canvas loading.
