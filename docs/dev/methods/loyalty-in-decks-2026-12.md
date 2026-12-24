---
title: How much loyalty the planeswalkers people play are printed with
files:
  - mtg-utils/src/mtg_utils/data/loyalty_in_decks.json
kind: measured
script: outside the repo, beside the measurements, impact/words-finish/loyalty_shares.py (sha256 d161773d5dfadd3d0e758992e55af0f995c783dfd8c4a34fb5f6f82f75110567)
sha256:
  - 314cd4cababebf147065cb6547096106f42b31e4b2eaa78f30a0441d0da023dd
---

## WHAT IT DOES

Of the planeswalkers people play, the share whose printed loyalty is N or less, for N from 1 to 9, and the same for battles by
their printed defense. Each card counts by how much it is played: limited's own decks for limited (64 planeswalkers, 36
battles), the played pool for Brawl and, carried, Commander (223 and 28). `noncreature_impact._small_enough` alone reads it:
damage that may hit a planeswalker removes the share of them small enough (on limited 3 damage .23, 4 .70, 5 .90). It must not
be asked how much loyalty is LEFT on one: it is the printed number, HIGH for one whose first ability went up, LOW for one that
went down or was attacked. A creature that turns into a planeswalker is left out, for the supply of planeswalkers to hit does
not count it as one; with those ten cards' backs in, 3 damage would read .31 and 4 .73.

## WHY NOTHING WE HAVE CAN DO IT

Searched for "printed loyalty", "starting loyalty", "loyalty" and "defense" in the code, the pages, the data files, phase's types,
the history and the backlog. The nearest things: `crosswalk/core.py`'s `card_loyalty` holds ONE card's printed loyalty, and
`deaths.py` reads it for the card's own abilities; `data/loyalty_uses.json` counts how often those abilities are used;
`data/noncreature_supply.json` says how often a planeswalker is there to hit, not how much damage it takes; for creatures
`Board.toughness_at_most` is the same kind of table and `Board.killable` the same reading. None says how much loyalty the
planeswalkers people play have. The backlog had it as unrecorded. The replay tables record no loyalty, so what is left of it
when it is hit cannot be counted.

## WHAT THE OWNER SAID ABOUT IT

Nothing found on loyalty as a size, or on damage to planeswalkers (searched: planeswalker, loyalty, battle). Decisions 113 and
212 are about how often a planeswalker's own abilities are used, another question.

NOT DONE YET: nobody but its maker has derived the count again, and it had no measurement plan of its own.

## HOW IT ENDS

A newer pool replaces the file by the same script. A record of the loyalty left on a planeswalker when it is hit would replace
the idea.
