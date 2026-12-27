---
title: What a player gives up who may choose among kinds of permanent
files:
  - mtg-utils/src/mtg_utils/data/ways_given.json
kind: measured
script: outside the repo, impact/mend-judged-top-price/picks/picks.py and unless/unless.py beside it (a plan.md in each), write_picked.py and write_unless.py
sha256:
  - 368c04ecace9dd82ba4b2e637843c7d7c449173013c5a60148af2d817da2da57
---

## WHAT IT DOES

`picked` in `data/ways_given.json`: of the permanents a player gives up by their own choice ("sacrifices a permanent of their
choice", CR 701.21a; annihilator, CR 702.86a), the share that are creatures, and on your own side lands, by the kind the card
allows: any, nonland, nonland and no token, an artifact or creature, a creature or Vehicle, a creature or land. Thirteen cards,
each over its own set's logged limited games, 1,365 to 90,184 events each; who won is never read. What told: the permanents gone from that
side at the turn's end by printed type, less the same on like turns with nothing asked; where they miss the number asked by more than
a tenth, what the lands and the others leave of it. `links/picks.py` reads it, on boards that read the cards' own counts: the
card's own share, else the mean of its kind.

`unless_paid` there: of the casts of a card that has you discard "unless you pay" (CR 118.12a), the share on which you do: Rush of
Inspiration .240 (16,107 casts on their caster's own turn), Waterbending Lesson .625 (97,045). Told by the cards discarded that turn,
less the same on turns of the same number with another card cast that draws; a card that always discards reads 1.000 (33,841 casts).
`links/draw_impact.py` reads it on the same boards.

## WHY NOTHING WE HAVE CAN DO IT

A creature was read a quarter of the time on the opponents' side and every time on yours, by statement. The counts say how much
the kind asked for matters: .30 of any permanent, .56 of a nonland one, .91 where tokens are barred too. A discard you may pay off
was read as made on .30 of the casts, by statement.

## WHAT THE OWNER SAID ABOUT IT

The counted share decides in limited, on both sides. Off limited nothing here is read: the opponents' pick stays a quarter, yours
is the least the card allows. Planned before the run, and counted before the review's own figures were opened; those were a quick
look at one card: Earth-Cult Elemental .14 of the opponents' for .23 here, about .19 of yours for .15. A card no strict count could
be made for (a use too rare, a second way out, a token that hides it) has no row.

## HOW IT ENDS

A later set's cards are counted beside these. When the logs name what was sacrificed, that count takes its place.
