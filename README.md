# Discourse graph demo vault

An Obsidian vault set up for working on a discourse graph with Claude Code. Open `Welcome.md` in Obsidian for the tour; `CLAUDE.md` is the agent's orientation.

## Get it

Download the ZIP (**Code → Download ZIP** on GitHub, or [this link](https://github.com/mattakamatsu/discourse-graph-demo-vault/archive/refs/heads/main.zip)) and unzip it, or clone it:

```bash
git clone https://github.com/mattakamatsu/discourse-graph-demo-vault.git
```

Then in Obsidian choose **Open folder as vault**, pick the folder, and click **Trust author and enable plugins**. In a terminal in the same folder, run `claude`.

## What's here

- **Obsidian plugins, pinned:** Discourse Graph 1.9.0 and Datacore 0.1.29, with node types (QUE, HYP, CLM, EVD, EXP, RES, @source, ISS), relation types and allowed relations configured. Sync and publishing are off, and no account credentials are included.
- **Content:** 11 nodes and 14 relations (2 left tentative for you to accept), one discourse canvas, three Bases views, and an Inbox note of candidates.
- **An experiment:** `experiments/status-boost-sim/sim.py`, a toy citation model. Its output (`results.json`, `attachments/status-boost-sim.png`) grounds the two RES nodes.
- **Agent layer:** `CLAUDE.md`; five skills in `.claude/skills/` (capture, promote, relate, canvas, log-experiment); `.claude/settings.json` offers the public [discourse-graph skills plugin](https://github.com/DiscourseGraphs/discourse-graph-skills).
- **`scripts/dg.py`:** writes nodes, relations and canvases in the formats the plugin reads, and checks the vault. Python standard library only. Tests: `python3 scripts/test_dg.py`.

## Requirements

- Obsidian 1.9 or later
- Claude Code
- Python 3.10 or later (numpy and matplotlib for the simulation only)

## Sources and licenses

The EVD nodes quote the abstract of Azoulay, Stuart & Wang (2014), "Matthew: Effect or Fable?", *Management Science*, https://doi.org/10.1287/mnsc.2013.1755. The simulation and its results were made for this demo.

The bundled plugins keep their own licenses: Discourse Graph (Apache-2.0) and Datacore (MIT), each in its folder under `.obsidian/plugins/`.
