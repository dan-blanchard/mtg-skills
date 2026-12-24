---
title: The list of lines phase reads wrongly that no rule of ours reads yet
files:
  - mtg-utils/src/mtg_utils/_card_ir/open_lines.py
kind: parser
verdict: pending
---

## WHAT IT DOES

`data/open_lines.json` names a line of a card by the digest of phase's own reading of it, with a word saying what is wrong.
This module loads it. A line named there counts as unread, and gives no number but in the families its row names under
`stands`, where the wrong word touches one effect of the line and the others are right (49 of the 133 rows; in 25 of
them every family's figure stands, a floor). It holds no reading, no structure and no sentence of a card said in other words: it takes a wrong reading away and puts nothing in its place.

## WHY NOTHING WE HAVE CAN DO IT

A clause phase itself parks is marked by phase and is unread by itself; a line phase reads WRONGLY carries no mark, so
nothing in the tree tells it from a right one. The bridge ledger and `misparsed_shapes.py` mend by a pattern: where one reads the
line, the row goes. Until 2026-12-23 the rows were loaded by the module of the two tables of reworded lines, which are
deleted; this module is what stays of it.

## WHAT THE OWNER SAID ABOUT IT

A card with a real misreading does not count as read until it is mended (218). Gaps are closed by our own parser, from the
printed words and phase's parse, by rules that could be offered to phase; a card's words are never said otherwise (238).

## HOW IT ENDS

Every rule of our parser that reads a line takes its rows out, and a test allows the list only to shrink. When it is empty
the module, its file and the opened lines' place in the numbers go together.
