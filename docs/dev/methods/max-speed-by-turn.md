---
title: How often a player is at max speed, by own turn
files:
  - mtg-utils/src/mtg_utils/data/max_speed.json
kind: measured
script: outside the repo, impact/mend-last-joins/max_speed.py (its plan stands in its head) and write_max_speed.py
sha256:
  - 0ae280c08a8bd418e4835730c6c1c8ca4f78ce8b2014de33ce752410c24cd3d9
---

## WHAT IT DOES

The share of a player's own turns on which their speed is 4 (CR 702.179e), beside a copy of a card with "Start your
engines!", by the own turn that copy came and the own turn that asks, as that turn begins and as it ends: for a creature still
out, a creature gone (its graveyard's ability), a land, any other permanent. Counted over Aetherdrift's logged limited games,
5.1 million turns of a copy; who won is never read. `links/gates._at_max_speed` reads it for every family.

## WHY NOTHING WE HAVE CAN DO IT

Speed was read as three turns with a loss of the opponent's after THIS card came, each turn by itself (`turn_counts`). That
leaves out an engine that came first, the turn of the last rise itself, and that such turns run together: .10 of a Surveyor's
turns for .31 counted.

## WHAT THE OWNER SAID ABOUT IT

As the counts before it (`counts-over-limited-games-2026-12.md`): counted before stated, planned before the run, used only for
the kind of card it was counted on. The replay files hold no speed: it follows from the opponent's life by CR 702.179a and
702.179d. Its check is an ability that shows it: Risen Necroregent's end step trigger, logged only at speed 4, is there on .81
of the turns the count puts at 4 and on .010 of the others, as often on those where the first engine came that very turn.

## HOW IT ENDS

A second logged set with the mechanic is counted beside it. When no card asks for max speed any more the file goes.
