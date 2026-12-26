---
title: How often haste that has a price is given to a creature on the turn it comes
files:
  - mtg-utils/src/mtg_utils/data/haste_given.json
kind: measured
script: outside the repo, beside the measurement under impact/: mend-words-7/count.py (one set at a time), mend-words-7/write_haste_given.py
sha256:
  - 9d13052f9f44f02a4c1bfef0f5db7d37b0040c12ea84c47077f06b9fa20b9e0e
---

## WHAT IT DOES

Two shares, counted over limited's recorded games; no result of a game is read. `given_up`: a creature that may give itself
haste by giving up another creature; of the turns it is cast on, those on which it attacks that very turn (one card in one set
has the shape: 910 of 3,824, and on each of the 910 the ability is logged). `left`: own turns with a creature cast that leave
so many lands or more unspent, by own turn (thirteen sets, 41 million such turns): what an equip beside the cast is paid with.
`_analysis/links/boost_impact.py` reads both; on Brawl and Commander they are carried.

## WHY NOTHING WE HAVE CAN DO IT

`haste_arrival.json` says how often a creature that HAS haste attacks as it comes, not how often one is given it.
`Board.spare_mana` is half of all lands on every turn: it read the equip beside a turn-three creature as always paid, where .21
of such turns leave a land. `own_counts.json` holds a line's uses on any turn and for any of its choices.

## WHAT THE OWNER SAID ABOUT IT

Counted before stated, and used only for the kind of thing it was counted on (as `counts-over-limited-games-2026-12.md`). An
option of a choice stands at its full number (decision 122).

## HOW IT ENDS

A count of the same two questions over more games replaces the file. The first share rests on one card: a second card of its
shape in a set with recorded games is counted with it.
