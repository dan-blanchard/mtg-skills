---
title: How often a spell of a kind only some sets have is cast, in the sets that ask for it
files:
  - mtg-utils/src/mtg_utils/data/casts_by_set.json
kind: measured
script: outside the repo, beside the measurement under impact/mend-reads-3/casts-by-set (plan.md, count.py, askers.py, make.py, check.py), then impact/judged-mana/by-set/make_casts.py and impact/mend-judged-mana/note_casts.py
sha256:
  - 544d3cf630c98a4d6fe04de541078330714c7900838d34d5d626d877bbdcaf84
---

## WHAT IT DOES

How many artifact, colourless, enchantment, historic and multicoloured spells a player casts a turn, by turn number and by whose
turn it is, over the recorded limited games of the sets that print cards whose trigger waits for such a cast, each set weighed by
those cards' share of its main decks. A card with devoid is colourless (CR 702.114a): the colours are the card's own, not its mana
cost's. A sixth row, `colourless|7`, counts the colourless spells of mana value 7 or more, for the cards that ask for just those.
`how_often` reads the file wherever it reads such a cast, and `cost_impact.casts_by_turn` for the two kinds told by a card's number
of colours. Counts only, no result of a game. Four rows were counted by two people who did not see each other's figures; colourless
by the second of the two, and now again by the script; the 25 sets added together come back to `own_cast_rates.json` in the kinds
that file counts right.

Since 2026-12-25 a second block, `sets`, holds the same casts and those of the other kinds a card asks for (instants and sorceries,
creatures, noncreature and historic spells) in EACH of the 25 sets, so that a card reads the sets it is played in: Abstract Paintmage's mana is
for Secrets of Strixhaven's instants and sorceries, not for every set's. A kind with fewer than 2,000 of the user's casts on own turns 1 to 12
of a set has no row there and the joined one is read. The seven kinds counted before come back to the last cast; the 25 sets added together
come back to `own_cast_rates.json` (`impact/judged-mana/by-set/casts.py`, its known answers in the script). Its own second count is owed to the reviewer.

## WHY NOTHING WE HAVE CAN DO IT

`own_cast_rates.json` holds the same kinds, every set pooled: a deck of a set with hardly a colourless card stood beside one built on
them, and it takes a card with devoid for a coloured one. `turn_events.json` holds events by the sets that ask, no casts by kind; `kinds_by_set.json` holds shares of decks, not casts a turn.

## WHAT THE OWNER SAID ABOUT IT

Counted before stated, a figure only for the cards it was counted on, and a set's own mechanic never averaged over the sets without
it (the coordinator's reading G723, point 4). No decision of the owner's speaks of casts by kind; searched "kind", "set", "average deck".

## HOW IT ENDS

The next count of the same question over more games or sets replaces the file. A new card that waits for a cast of a sixth kind, or a
set that prints the first of them, is a new run of `askers.py` and `make.py`.
