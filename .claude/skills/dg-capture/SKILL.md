---
name: dg-capture
description: Use when turning reading, meeting notes, a conversation or a run's output into discourse-graph candidates in this vault. Triggers include "capture this", "what's in this paper for our question", "pull candidates from these notes", "stage that as evidence", or pasting text and asking what belongs in the graph. Writes #xxx-candidate lines in an Inbox note; never creates node files.
---

# Capture candidates

A candidate is one line a person can read and decide on: promote it to a node, edit it, or delete it. Your job is to stage good candidates, not to decide.

## Steps

1. **Find the target.** Which question, hypothesis or claim is this for? Run `python3 scripts/dg.py list` and name the existing node. If none fits, a `#que-candidate` may be the first thing to stage.
2. **Pick the note.** Use the Inbox note the person names, or make `Inbox/<topic> - <YYYY-MM-DD>.md`. Start it with one line saying where the material came from.
3. **Write one line per candidate**, ending in its tag:
   - `#que-candidate`: a question, ending in `?`
   - `#hyp-candidate`: a proposed answer that predicts something
   - `#clm-candidate`: a general statement
   - `#evd-candidate`: one observation from a source, past tense, specific
   - `#res-candidate`: one observation from our own run, with the number
   - `#iss-candidate`: a next step someone could take
4. **Ground every EVD and RES line** with an indented child line:
   - EVD: `> "verbatim quote"` and the source (`[[@citekey]]`, page or figure). Copy the quote from text you opened in this session.
   - RES: the number and the output file it came from, e.g. `experiments/x/results.json`.
   If you can't ground it, leave the line out and say why.
5. **Check for duplicates**: `python3 scripts/dg.py list --type EVD` (or the relevant type). Note overlaps rather than restaging.
6. **Hand off**: list the candidates you staged, the note's path, and anything you couldn't check. The person promotes by hovering a tag in Obsidian and clicking **Create …**, or by asking you (skill `dg-promote`).

For findings from papers with figure panels, the `discourse-graph:evidence-candidates` skill goes deeper (quote checking, figure crops). Use it if it's installed, and stage into this vault's Inbox.
