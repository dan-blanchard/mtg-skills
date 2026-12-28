---
title: How often an instant or sorcery with a kicker is kicked
files:
  - mtg-utils/src/mtg_utils/data/kicked_spells.json
kind: measured
script: outside the repo, beside the measurement under impact/: left-rest-1/kicks/count.py (one set at a time), left-rest-1/kicks/write.py; the second count, mend-known-top/kicked_spells.py
sha256:
  - 5f9c79cf1af65c17b10f7d72d41ce2d78b7b70cb83653ff965c0dfb265f7f49b
---

## WHAT IT DOES

For 25 instants and sorceries with one kicker in mana: of their casts in limited's recorded games, the share that were kicked, over
all and by own turn; no result of a game is read. The mana spent on the turn, less the printed mana value of each spell cast on it,
is 0 for an unkicked cast and the kicker's mana for a kicked one; any other rest is not read. A card stands in the file only where a
second program, written apart, counts within a tenth of it; eight others are named in its `meta` and are read as before.
`_analysis/links/own_casts.py` (`paid`) reads it on limited, in the place of the share that a turn's lands and colours can pay for.

## WHY NOTHING WE HAVE CAN DO IT

`own_counts.json` holds the lines that go on the stack: a permanent's "when it enters, if it was kicked" is counted there, a
spell's own kicked half never is. The way-costs table says on how many turns the mana is there (.16 to .25 of a cast for a kicker of
another colour), and players hold such a spell until it is: .37 to .85 are kicked.

## WHAT THE OWNER SAID ABOUT IT

Counted before stated, and used only for the kind of thing it was counted on: each row is its own card's, none is lent to another.

## HOW IT ENDS

A count over more sets replaces the file. Logs that say which cost was paid would make it exact.
