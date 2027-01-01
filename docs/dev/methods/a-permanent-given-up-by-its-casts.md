---
title: How often a card's casts gave a permanent of yours up, by card
files:
  - mtg-utils/src/mtg_utils/data/ways_given.json
kind: measured
script: outside the repo, impact/mend-judged-top-price/left.py (its plan is plan.md there) and write_given.py
sha256:
  - cb0aace112c80a589f9000680c0a7868cfd9c61c1420d6e1bd8b779c2882708d
---

## WHAT IT DOES

`given_up` in `data/ways_given.json`: of ALL casts of a card that may give up a permanent of yours (bargain, CR 702.166a; a kicker
that is a sacrifice, CR 702.33a; emerge, CR 702.119a; "sacrifice a creature or pay {4}"), the share that did. Fifteen cards, each
over its own set's logged limited games; who won is never read. Where the payment saves mana, the mana spent that turn tells, less
the turn's other spells as printed; else a permanent that could be given is gone at the turn's end, less the same on the casts of
plain removal with as many of them on like turns. `links/ways.given_up_at` reads it, on boards that read the cards' own counts.

The five Flares of one cycle ("you may sacrifice a nontoken ... creature rather than pay this spell's mana cost", CR 118.9) were counted
later, on every cast (`impact/recount-2`, before it `impact/count-2`): by the creature that is gone, .11 (Flare of Cultivation) to .60;
by the mana .003 to .031 more. Flare of Duplication has 424 casts: thin.

## WHY NOTHING WE HAVE CAN DO IT

`paid_when_it_can` holds how often a casualty or a gift is taken; the log names those. A bargain was read as paid whenever it could
be (Torch the Tower .60 of its casts for .29 counted), and "or pay {4}" only on the turns short of the lands (Stir Up Trouble .30
for .67): the permanent is given with the lands there too, to cast a second spell.

## WHAT THE OWNER SAID ABOUT IT

Counted before stated, planned before the run, used only for the kind of card it was counted on. Counted twice, by two programs
that did not know each other's figures: six cards within a fifth; for the four sorceries and Hamlet Glutton the second gives a floor, which these stand
above; Torch the Tower, Vayne's Treachery, Johann's Stopgap and Ice Out read lower there, and `impact/mend-judged-top-price/why.py`
finds why: its control was held by whose turn it was alone. Known answers: plain spells read "under their cost" on .001 to .02 of
casts; on the three cards both ways tell, what left reads a ninth to a fifth low.

## HOW IT ENDS

A later set's bargains and kickers are counted beside these. When the logs name what a cast was paid with, that count takes its place.
