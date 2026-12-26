---
title: How often your own creature dies in the fight your spell starts
files:
  - mtg-utils/src/mtg_utils/data/own_fighter.json
kind: measured
script: outside the repo, impact/words-k/write_fights.py over the two saved counts impact/run-counts-4/fights.json and impact/rederive-counts-4/mine.json; its arrivals, impact/words-8/write_arrivals.py over impact/count-tuck/fight_arrivals.json and impact/recount-tuck/mine.json, verdict.json
sha256:
  - bb2dd3a28c627c2f3a79c5cebc6e34a73894ad3754cce7810c6866e1bff2d827
---

## WHAT IT DOES

Creatures of yours lost on the turn you cast a spell that makes one of yours fight one of theirs, a cast, more than on a cast of a
spell where only yours deals damage: a cell for an instant that gives your fighter no toughness, one that gives it some in your own
main phase, a sorcery that gives it some, a toughness beyond any power, and a creature the spell itself brings back.
`_analysis/links/fight_impact.py` reads it. These cells must not be read for an arriving creature's own fight, nor any of the file for
one an ability starts later: two counts of that differ.

`arrivals` holds the creatures that fight as they arrive (Affectionate Indrik, Kraul Harpooner, Agatha's Champion, Kogla and Yidaro,
Wolverine, Fierce Fighter, Hivespine Wolverine), a cell a card: your creatures dead outside combat on the turn of the cast, a cast
whether it fought or not, more than on a cast of another creature of its set and mana value that does nothing as it arrives. A cell
serves its own shape alone: the printed body, the condition, the modes, whom it may fight. One more, a battle that makes another
creature of yours fight (Invasion of Muraganda // Primordial Plasm), was counted once, by the recount alone: stated.

## WHY NOTHING WE HAVE CAN DO IT

Searched: fight, fighter, own creature lost, dies in the fight, bite. `trick_inputs.json` holds your creatures KEPT by a pump and its
control is a quiet turn; `power_bound_keep.json` a loss to one sweep; `impact.SPELL_FIGHT_SHARE` the kill of such a spell and nothing
of yours. The removal number had a word there (`families.YOUR_FIGHTER`).

## WHAT THE OWNER SAID ABOUT IT

A word on an effect is no answer (ruling G745); counted before stated, planned and checked before the run and re-derived by someone who
had not seen it (his rules of 2026-11-30 and 2026-12-01: two counts agree here within .004 on every row); a figure is read only for the
kind of card it was counted on (2026-12-16). What may be read of the two counts is ruling G751.

## HOW IT ENDS

A count of the same spells over more games replaces the file; a count of another arriving creature's fight is a cell more of `arrivals`.
