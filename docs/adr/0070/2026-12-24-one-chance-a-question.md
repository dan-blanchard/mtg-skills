# One chance a question: whom it is asked of, and which families ask (2026-12-24)

An independent review of the reader that says how likely a card's condition holds
(`gates.py`) found one question answered in two ways, or asked of the wrong permanent.
Mended here, each by a figure worked by hand from the counted tables before the code was
asked (`impact/mend-reads-2/hand.tsv`; rulings G757, CR 115.1, 608.2c).

**Whom it is asked of.**

- "It" is the target the condition's OWN instruction names (`gates._target_asked`), not the
  first one a walk of the line hands out: the counter of Throw from the Saddle and Ent's Fury
  goes on your creature, never on the one it damages or fights.
- The card that asks is a creature of the kind only where it can be one
  (`gates.out_and_named`): not as it dies (Elder Cathar 1.11 to .80 points, Arcbound Condor),
  not where the text says "another", not where its own words rule it out.
- "Another artifact" on an artifact asks what stands BESIDE such a card
  (`data/kinds_beside.json`), not the average deck's turns with two.
- A card that dies is one of the deaths it counts (`gates.died`): a turn of three is seen by
  three of the dying. Inga Rune-Eyes .09 to .21.
- "Dies during your turn" (Jenova, Ancient Calamity) is the part of your creatures' leavings
  your own turn has, .28 .34 .37 on turns 5, 7 and 9, never a flat half.

**Which families ask.** The one condition value (.70) stood where a file counts the answer:

- the costs (`cost_impact`): a card's own cut as it is cast, the cuts of your other spells, an
  ability's own. Delirium (Drag to the Roots 1.03 to .53 mana), a second draw (Gwaihir the
  Windlord .83 to .20), void, three Lessons (Gran-Gran .67 to .10), a legendary creature, a
  Class's level, max speed. An artifact given up this turn is Suspicious Detonation's own
  counted share of casts paid the cheaper way, .397 (`cheaper_casts.json`, `asked`;
  PROVISIONAL: this slice's own count, near a blind judge's .38, not re-derived);
- the noncreature permanents a removal line takes beside its creatures (Council of Echoes .12
  to .04), and a removal link read by itself;
- the cards moved out of a graveyard, a land drop at a Class's level, a face-down body, a stun
  counter "if it's your turn" (Rapier Wit .78 to .41);
- a lasting protection: "during your turn" at the part of your creatures' leavings that turn
  has (Zurgo Helmsmasher 2.78 to 1.35 points), "two creatures died this turn" at .02.

A spell of more mana than any count holds ("eight mana was spent") falls by the last counted
fall for each mana more, not by .70: Ultros .22 to .08 points.

## Before anything reads this number

- A player HOLDS a cut spell for its condition: the turn's share is LOW for a removal spell
  that waits (delirium .36 of a cast's turns, .46 to .52 of the casts in the data; provisional).
- What still reads the one value, place by place, with its question, its cards and whether a
  count answers it: `impact/mend-reads-2/left.tsv`. 733 limited cards move with it, 2.4 of
  the 50 the pool weighs. The largest question a count we hold answers is an ability's
  "activate only if" (24 cards, .32: Rivendell, Minas Tirith, Bonders' Enclave), which no
  family asks the reader; cards in hand are 13 cards, .02.
- "If you've cast another spell this turn" (Focus the Mind, three cards) keeps .70 on
  purpose: the counted share, .91, takes the spells cast after it too, and such cards were
  paid the cheaper way .65 to .85 of the time (provisional).
