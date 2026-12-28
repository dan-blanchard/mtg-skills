---
title: How often a Vehicle with a creature-only line is crewed
files:
  - mtg-utils/src/mtg_utils/data/vehicle_crew.json
kind: measured
script: outside the repo, beside the measurement under impact/: mend-missing-numbers-1/crew_write.py (which runs crew_share.py)
sha256:
  - c7b5d0cc905ed5537e0697270cabceee13b70bf5c06c630f5e86796ae58ea16c
---

## WHAT IT DOES

Of the own turns after its arrival turn that such a Vehicle is out in limited's recorded games, the share on which its crew ability
was logged; no result of a game is read. `_analysis/links/mana_impact.py` reads it for the mana of a line the permanent may use only
while it is a creature. One card in the pool asks this (Flywheel Racer), so the share is counted on it, in its own set. A second
program, written apart, counted .379 where this one counts .377.

## WHY NOTHING WE HAVE CAN DO IT

`body_presence.crewable` is how often the board could crew a Vehicle (about .95 from turn 6), not how often a player does. No table in
`data/` holds a count of crew activations.

## WHAT THE OWNER SAID ABOUT IT

Counted before stated, and used only for the kind of thing it was counted on.

## HOW IT ENDS

A second Vehicle of the shape, or a count of crews over all Vehicles by their abilities, replaces the one figure.
