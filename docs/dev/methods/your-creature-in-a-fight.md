---
title: How often your own creature dies in the fight your spell starts
files:
  - mtg-utils/src/mtg_utils/data/own_fighter.json
kind: measured
script: outside the repo, impact/words-k/write_fights.py over the two saved counts impact/run-counts-4/fights.json and impact/rederive-counts-4/mine.json
sha256:
  - 42c92ac6e1dae368cf1bc93de6572d775ef4d7bd1416459508e2540fd6bbeb86
---

## WHAT IT DOES

Creatures of yours lost on the turn you cast a spell that makes one of yours fight one of theirs, a cast, more than on a cast of a
spell where only yours deals damage: a cell for an instant that gives your fighter no toughness, one that gives it some in your own
main phase, a sorcery that gives it some, a toughness beyond any power, and a creature the spell itself brings back.
`_analysis/links/fight_impact.py` reads it. It must not be read for an arriving creature's own fight nor for one an ability starts:
none was counted.

## WHY NOTHING WE HAVE CAN DO IT

Searched: fight, fighter, own creature lost, dies in the fight, bite. `trick_inputs.json` holds your creatures KEPT by a pump and its
control is a quiet turn; `power_bound_keep.json` a loss to one sweep; `impact.SPELL_FIGHT_SHARE` the kill of such a spell and nothing
of yours. The removal number had a word there (`families.YOUR_FIGHTER`).

## WHAT THE OWNER SAID ABOUT IT

A word on an effect is no answer (ruling G745); counted before stated, planned and checked before the run and re-derived by someone who
had not seen it (his rules of 2026-11-30 and 2026-12-01: two counts agree here within .004 on every row); a figure is read only for the
kind of card it was counted on (2026-12-16). What may be read of the two counts is ruling G751.

## HOW IT ENDS

A count of the same spells over more games replaces the file; a count of an arriving creature's fight is a cell more.
