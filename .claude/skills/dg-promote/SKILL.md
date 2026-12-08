---
name: dg-promote
description: Use when the person picks a candidate to become a discourse node in this vault, or asks for a node directly. Triggers include "promote that", "make it a node", "turn line 4 into evidence", "add a claim that...", "create a QUE for...". Creates the node file from its type's template, fills it in, and replaces the candidate line with a link.
---

# Promote a candidate

## Steps

1. **Confirm which line.** Find the candidate in its note and its line number (`grep -n candidate Inbox/*.md`). If the person's choice is ambiguous, ask.
2. **Sharpen the title if needed**, and say so. A title is one statement: EVD and RES in the past tense with the number, CLM general, QUE ending in `?`. Filenames can't hold `?`, `:` or `/`, so the file drops them and keeps the full title in `aliases`; either form finds the node. Edit the candidate line before promoting if the person agrees.
3. **Promote**: `python3 scripts/dg.py promote "Inbox/<note>.md" <line>`. This creates `Nodes/<PREFIX> - <title>.md` from the template, sets `drafted_by: claude`, and turns the line into a link to the new node. To make a node with no candidate line, use `python3 scripts/dg.py new <TYPE> "<statement>"`.
4. **Fill the body** from the template's sections, carrying over the candidate's quote or number and its source. Leave a section empty rather than invent content for it. Don't touch `reviewed_by`.
5. **Propose its relations** with the `dg-relate` skill (tentative), for example the EVD to the CLM it supports and to its `@source`.
6. **Check**: `python3 scripts/dg.py check`. Then tell the person the new file's path and the relations waiting for them.
