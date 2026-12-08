# CLAUDE.md

Claude Code reads this file when it starts in this folder. It describes the vault and how an agent should work in it.

## What this vault is

A small demo discourse graph for Obsidian and Claude Code. It shows the pieces a research group would use: typed nodes, relations, a canvas, an experiment that an agent runs and logs, and the review step where a person decides what counts.

The topic is deliberately outside anyone's lab: do citations reward who wrote a paper, or how good it is? It draws on one paper (Azoulay, Stuart & Wang 2014) and one toy simulation. Swap in your own questions once the mechanics are familiar.

The person using it is a researcher. Keep replies short, say what you changed and where, and ask before anything you can't undo.

## Layout

| Path | What's there |
|---|---|
| `Nodes/` | One Markdown file per discourse node. Frontmatter holds `nodeTypeId` and `nodeInstanceId`. |
| `relations.json` | Every relation between nodes. The Discourse Graph plugin owns this file; change it only through `scripts/dg.py`. |
| `Canvas/` | Discourse canvases (tldraw, stored as Markdown). Draw them with `scripts/dg.py canvas`. |
| `Inbox/` | Scratch notes, holding `#xxx-candidate` lines that may become nodes. |
| `experiments/<name>/` | Code and outputs for a computational experiment. Figures go in `attachments/`. |
| `Bases/` | Table views of the nodes (Obsidian Bases). |
| `templates/` | The body each node type starts with. |
| `scripts/dg.py` | Command-line helper for nodes, relations, canvases and checks. Standard library only. |
| `.obsidian/plugins/discourse-graphs/data.json` | Plugin settings: node types, relation types, which relations are allowed. |

## Node types

| Prefix | Type | A good one |
|---|---|---|
| `QUE` | Question | An open question the group cares about. |
| `HYP` | Hypothesis | A proposed answer, with what it predicts. |
| `CLM` | Claim | A general statement someone could argue with, resting on evidence. |
| `EVD` | Evidence | One observation from a source, past tense, with a verbatim quote or figure, and how it was measured. |
| `EXP` | Experiment | Something we ran: purpose, setup, a dated log. |
| `RES` | Result | One observation from our own experiment, with the number, the figure, and the output file it came from. |
| `@` | Source | A paper: `@citekey`, with citation and abstract. |
| `ISS` | Issue | A next step someone could pick up. |

Titles follow the format `PREFIX - statement` (sources: `@citekey`). Run `python3 scripts/dg.py types` for the allowed relations, for example `EVD supports CLM`, `EXP tests HYP`, or `QUE informs QUE` (a narrower question informs a broader one). To relate two types the schema doesn't connect, tell the person: they can add the relation in Settings → Discourse Graph, and dg.py picks it up.

## Who decides what

The agent drafts; a person decides.

- **Candidates first.** When capturing from a paper, a conversation or a run, write `#evd-candidate`-style lines in an `Inbox/` note. Make a node file only when the person asks, or picks a candidate to promote.
- **Relations you add are tentative.** `dg.py relate` without `--accept` writes the relation as not yet accepted (in `relations.json` that is `"tentative": false`, the plugin's spelling; accepted relations have no `tentative` field). The person accepts it with ✓ in the Discourse Context panel (telescope icon), or tells you to (`--accept`).
- **Attribution.** New nodes get `drafted_by: claude` and an empty `reviewed_by`. Only the person fills in `reviewed_by`.
- **Canvases.** Running `dg.py canvas` on an existing canvas only adds cards and arrows; it moves nothing. Never pass `--replace` without asking: it throws away the person's layout. Ask the person to close the canvas tab in Obsidian before you change the file.

## Grounding rules

- An EVD quote is copied from a source you read in this session: a PDF, a web page, an abstract in Zotero. Never quote from memory. If you can't get the text, say so and leave the item as a candidate.
- A RES number is copied from a file the experiment wrote (`results.json`, a CSV, a log), never typed from a plot or remembered from a run. Name the file in the node.
- Keep evidence and interpretation apart: EVD and RES say what was seen; CLM and HYP say what it means.
- In EVD, RES and CLM nodes, put limits in a `## Caveats` section rather than hedging the title.

## Tools

```bash
python3 scripts/dg.py types                           # node types and allowed relations
python3 scripts/dg.py list [--type EVD]               # nodes and their ids
python3 scripts/dg.py new EVD "statement" [--body-file f.md]
python3 scripts/dg.py promote Inbox/note.md 7         # line 7 becomes a node; the line becomes a link
python3 scripts/dg.py relate "EVD - ..." supports "CLM - ..."    # tentative; add --accept only when told
python3 scripts/dg.py canvas "Name" --all             # new canvas, or add what's missing to an existing one
python3 scripts/dg.py check                           # run after every change
python3 scripts/test_dg.py                            # run after changing dg.py
```

Refer to nodes by their full title, with or without `[[ ]]`. Titles may contain `?`, `:` or `/`; dg.py makes a safe filename and keeps the full title as an alias.

Never write relations into a node's frontmatter: the plugin reads them only from `relations.json`.

## Skills in this vault

| Skill | Use it to |
|---|---|
| `dg-capture` | Turn reading, notes or a conversation into candidate lines in `Inbox/` |
| `dg-promote` | Make a node from a candidate the person picked |
| `dg-relate` | Propose relations between nodes, as tentative |
| `dg-canvas` | Draw a canvas or add new nodes and relations to one |
| `dg-log-experiment` | Set up, run and log a computational experiment, and stage its results |

The public `discourse-graph` plugin adds `evidence-candidates` (staging findings from papers, with quotes and figure panels) and `figure-extraction`. `.claude/settings.json` offers it when the folder is trusted; or install it with `/plugin marketplace add DiscourseGraphs/discourse-graph-skills` and `/plugin install discourse-graph@discourse-graph-skills`.

## Before sharing the vault

The plugin's sync feature stores credentials in `data.json` (`spacePassword`, `accountLocalId`), and opening a canvas caches this computer's absolute file paths in it. `dg.py check` fails on the first and warns on the second; `dg.py strip-credentials` removes both.
