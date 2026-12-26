---
title: How often a removal takes the Equipment on the creature it names, by set
files:
  - mtg-utils/src/mtg_utils/data/noncreature_supply.json
kind: measured
script: c2_equipment.py and write_attached.py, kept with the measurements outside the repo (impact/mend-popular-gaps/); the rest of the file by noncreature_inputs.py (impact/noncreature-supply/)
sha256:
  - 457afb08bf83ef48a028adb80a848bdd554f6868fae75342785bcc1e246fa8c5
---

## WHAT IT DOES

The block `attached` of the file that says what noncreature permanents there are to remove. For a set that plays a removal
with "destroy (or exile) up to one Equipment attached to that creature": the share of a player's own turns, by turn, on which the opponent has
an Equipment out, and how much of that such a removal takes. FIN at Light of Judgment (37,977 casts): an Equipment there at .452 of
the casts, gone at .235, gone on the same turns without the card at .007. FDN at Fiery Annihilation (34,223 casts): .074, .048, .001.
Someone else counted the same two first, by queries of their own: .45 and .237 of the casts; .074 and .048.
`_analysis/links/noncreature_impact.py` reads it, for the sets a card is played in; a card of any other set, and any board but
limited's, says that nobody counted it.

## WHY NOTHING WE HAVE CAN DO IT

The file's own supply is an average of all sets and of nontoken permanents (.07 to .10 of the turns have an Equipment), and says nothing of
which creature carries one. Final Fantasy has five times as many as that, Foundations about as many.

## WHAT THE OWNER SAID ABOUT IT

A card is read by its own sets where they were counted, and a figure is used only for the kind of card it was counted on (2026-12-16).

## HOW IT ENDS

The same script over another set, once one is played that has such a card.
