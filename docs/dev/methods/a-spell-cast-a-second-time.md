---
title: How often a spell cast from the hand is cast a second time, by what the second cast costs
files:
  - mtg-utils/src/mtg_utils/data/second_casts.json
kind: measured
script: outside the repo, under impact/own-casts-2 (plan.md, count.py, hazard.py, table.py, build.py; by-card.txt and hazard.txt are what they print), then the mended count.py, table.py and build.py of impact/mend-own-casts-2/
sha256:
  - d8dca8db500e8aeb59115b3a7c5547f420e9e7abef517c3fcfd57e16cbc585bf
---

## WHAT IT DOES

Of the copies cast from the hand on an own turn that have not been cast again, in the games that reach a turn, the share cast
again on it from the graveyard or from exile: by the kind of the second cast (flashback, harmonize, warp, rebound, paradigm), by its
mana value, by the turn of the first cast and by that turn, the next, and so on. Counted over the recorded limited games of 25
sets, 106 cards, 1,889,000 first casts (the three escape cards have their own counts alone). For each first cast, over all turns:

| mana value of the second cast | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| flashback | .64 | .79 | .62 | .65 | .58 | .46 | .46 | .27 | .31 | .20 |
| harmonize | | | | | .31 | .55 | .48 | .30 | .56 | |
| warp (the printed cost, from exile) | | | .60 | .46 | .47 | .47 | .47 | .26 | | .17 |

Rebound .78; paradigm, whose copy comes on every turn, 1.55 casts. A cost between two counted ones reads the nearest.
`cast_turn.comes_again` reads it for `impact.Again`, the board on which every family reads a card's second cast, wherever the card's own copies were
not counted (`casts_again` in `own_counts.json`), and on Brawl and Commander, where it is carried and says so.

How it was told: the log lists casts with the card's number and no zone. On the player's own turn the first casts are the listed
ones, at most the copies the hand lost that turn (held before, drawn and tutored, less those discarded and held after); on the
opponent's turn, whose draws no list holds, they are the casts `seen` pairs to a held copy. A cast that is no first cast came
from elsewhere, and belongs to the first copy cast from the hand that has none yet. Some sets list one cast twice; the share of such listings among
the spells that cannot be cast from elsewhere (.001 in the new sets, .024 at most) is taken off, set by set. Left out: a cast of a copy
that was milled or discarded and never cast from the hand (.03 to .22 a copy), and a third cast. Whether a cast is of the copy cast
first or of one milled beside it cannot be told; in decks with one copy, where it can, the shares lie within .015 of
these but for warp at four mana (.04 lower). A table by
cost and turn alone, without the turn of the first cast, missed the raw shares by more than the plan allowed, so both turns stand in it. A cell of under 200
waiting copies holds that turn's share over all first turns.

It is a kind's figure: the cards of one cost lie apart (Eviscerator's Insight .27 and the other five-mana flashbacks up to .62), and read for the 98 cards
of 3,000 copies or more as if nobody had counted them it misses their own second casts by a third either way (the rule before it by twice).
A row with one card (flashback 0 and 1, harmonize 4, 7 and 8, warp 2, 7 and 9) is that card's.

## WHY NOTHING WE HAVE CAN DO IT

`own_counts.json` held each card's FIRST cast alone. `arrival.json` holds when a card of a mana value is cast from the hand, and the second cast
was read off it: on the turn after the first or the first its cost allows, in every game that reaches it, .7 to .8 of all copies whatever it costs.
`ways_to_cast.json` and `cheaper_casts.json` hold which way a FIRST cast is made. Searched in `data/` for "again", "second", "graveyard", "flashback".

## WHAT THE OWNER SAID ABOUT IT

A second cast is the card's own numbers again at the second cast's cost, a part of its own (decision 83): that stands, and only how often and when is
counted now. Rates are measured, never guessed; a figure is used only for the kind of card it was counted on, so a kind nobody
counted (escape, jump-start, retrace, buyback: they ask for cards or a discard besides mana) reads flashback's with the word HIGH.

## HOW IT ENDS

The same script over more sets replaces the file whole. A set that prints jump-start, retrace, escape or buyback in number gives those kinds a row
of their own, and `cast_turn.stands_for` then finds it by itself.
