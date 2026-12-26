---
title: What share of the opponents' aimed answers has each card type
files:
  - mtg-utils/src/mtg_utils/data/answers_by_type.json
kind: measured
script: outside the repo, beside the measurement under impact/: mend-words-7/answers_by_type.py
sha256:
  - a97a78b01bd8695dc4aa2683ed07f5d73f3038e2244cf9455375c876a823999d
---

## WHAT IT DOES

For every card of limited's played pool whose link to a creature aims (947 cards), the creatures this repo's own removal number
says a copy removes, times how much the card is played, summed by the card type of the face that aims. "Protection from
creatures" and "hexproof from instants" read it (`_analysis/links/protection_impact.py`, row S2.1 of `quick_pass.json`): what
share of the answers they stop. Counted on limited, carried to Brawl and Commander.

## WHY NOTHING WE HAVE CAN DO IT

Row S2.1 stated a half for instants and had nothing for the other types, which read the one condition value, .7 of all answers.
`own_cast_rates.json` counts casts by type, answers and other spells together; `kinds_in_decks.json` counts cards.

## WHAT THE OWNER SAID ABOUT IT

Counted before stated, and a figure is used only for what it was counted on: the shares are of aimed answers, so a creature's own
protection from creatures, which is about its fights, does not read them.

## HOW IT ENDS

The script is run again when the removal number or the pool changes by more than a little; its sources are named by their sums in
the file. A share by board replaces the carried one once Brawl's own answers are weighed.
