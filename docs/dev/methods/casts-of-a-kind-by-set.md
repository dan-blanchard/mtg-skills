---
title: How often a spell of a kind only some sets have is cast, in the sets that ask for it
files:
  - mtg-utils/src/mtg_utils/data/casts_by_set.json
kind: measured
script: outside the repo, beside the measurement under impact/mend-reads-1/casts-by-set (plan.md, count.py, askers.py, make.py, check.py)
sha256:
  - fee25f27ab42c800e4c48412388c8351ade34c50b1b0843901662a8b87e15dab
---

## WHAT IT DOES

How many artifact, colourless, enchantment, historic and multicoloured spells a player casts a turn, by turn number and by whose
turn it is, over the recorded limited games of the sets that print cards whose trigger waits for such a cast, each set weighed by
those cards' share of its main decks. `how_often` reads it wherever it reads such a cast. Counts only, no result of a game. PROVISIONAL:
nobody else has re-derived it yet; the 25 sets added together do come back to `own_cast_rates.json` in all five kinds.

## WHY NOTHING WE HAVE CAN DO IT

`own_cast_rates.json` holds the same kinds, every set pooled: a deck of a set with hardly a colourless card stood beside one built on
them. `turn_events.json` holds events by the sets that ask, no casts by kind; `kinds_by_set.json` holds shares of decks, not casts a turn.

## WHAT THE OWNER SAID ABOUT IT

Counted before stated, a figure only for the cards it was counted on, and a set's own mechanic never averaged over the sets without
it (the coordinator's reading G723, point 4). No decision of the owner's speaks of casts by kind; searched "kind", "set", "average deck".

## HOW IT ENDS

The next count of the same question over more games or sets replaces the file. A new card that waits for a cast of a sixth kind, or a
set that prints the first of them, is a new run of `askers.py` and `make.py`.
