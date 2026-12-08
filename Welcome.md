# Welcome

This is a small working discourse graph: questions, hypotheses, claims, evidence, an experiment and its results, linked by typed relations, plus an agent setup so Claude Code can do the typing with you. The topic (do citations reward author status or paper quality?) is just there to have something real to look at. Replace it with your own.

## First time opening it

1. Open this folder as a vault in Obsidian (1.9 or later).
2. Obsidian asks whether to trust the vault's plugins. Choose **Trust author and enable plugins**. (Discourse Graph 1.9.0, Datacore)
3. Open a terminal in this folder and run `claude`, and trust the folder when asked. Claude Code reads `CLAUDE.md`. For the paper-reading skills, run `/plugin install discourse-graph@discourse-graph-skills` if Claude Code reports the plugin as enabled but not installed.

## A five-minute tour

1. **The question.** Open [[QUE - How much do citations reward author status rather than paper quality|QUE - How much do citations reward author status rather than paper quality?]]. Click the telescope icon in the left ribbon to open the Discourse Context panel: it lists what addresses this question.
2. **Claims and their evidence.** From the panel, open [[CLM - The citation premium from a status prize is small and short-lived]] and then the EVD that supports it. Each EVD holds a verbatim quote, the source, and how it was measured.
3. **An experiment the agent ran.** [[EXP - Simulate a two-year status boost under two citing rules]] links to its code in `experiments/status-boost-sim/`, has a dated log, and two RES nodes whose numbers come from `results.json`.
4. **A judgment call waiting for you.** Open the HHMI evidence node [[EVD - Citations to HHMI investigators' pre-prize articles rose only slightly, and only briefly, after appointment]]. In the Discourse Context panel, under *tentative relations*, Claude proposed that it **opposes** the hypothesis. Click ✓ if you agree. Leave it if you don't.
5. **The canvas.** Open [[Status and citations]]. If it shows as text, click the layout icon at the top right (**View as canvas**). Drag cards around; the layout is yours. To add a relation, use the **Discourse relation** tool to draw from one card to another.
6. **Candidates.** Open [[Inbox/Reading notes - Azoulay 2014]]. Hover a `#clm-candidate` tag and click **Create Claim**: the line becomes a node and a link.
7. **Tables.** `Bases/Discourse nodes.base` lists every node, with a view of those nobody has reviewed yet.

## Things to try with Claude Code

- "Promote the question candidate in the Azoulay reading notes."
- "What does the RES with preferential attachment support or oppose? Propose relations."
- "Add the new nodes to the Status and citations canvas."
- "Rerun the simulation with a four-year boost and log it."
- "Here's a PDF: stage evidence candidates for our question." (needs the `discourse-graph` plugin)
- "Run the check."

Claude drafts; you decide. Nodes it writes say `drafted_by: claude`, relations it proposes wait for your ✓, and `reviewed_by` is yours to fill in.

## Making it yours

- Node and relation types live in the plugin's settings (Settings → Discourse Graph). Add the types your work needs; `scripts/dg.py` reads the same settings.
- Delete `Nodes/`, `Canvas/`, `Inbox/`, `experiments/status-boost-sim/` and `relations.json` to start empty. Keep `CLAUDE.md`, `.claude/`, `scripts/`, `templates/` and `Bases/`.
