---
title: How much of a kind of permanent there is in play, in each limited set
files:
  - mtg-utils/src/mtg_utils/data/kinds_in_play_by_set.json
kind: measured
script: outside the repo, under impact/judged-mana/by-set (plan.md, out_by_set.py, make_out.py), which runs reach-and-when-2/kinds_held.py and own-kinds/beside.py from their own text; the Equipment of HOB by impact/mend-popular-gaps/c4_equipment_out.py and write_equipment_out.py
sha256:
  - e0ec4fb246ca78549fcb5d2df0efb50a1f849d414d7c4163880a5f7c2b3d22d0
---

## WHAT IT DOES

The counts of `kinds_held.json`, `kinds_beside.json` and `turn_counts.json`'s `enters` before their sets were joined: by own turn 1 to 12, in each
of 24 limited sets, the share of own turns with one to four or more of a kind of permanent of yours out (`held`, `permanent`), beside a creature
of yours (`beside`, `beside_permanent`), the kind's share of the creatures that entered (`share`), and how often one enters in a round (`enters`).
Only the kinds a card played in that set asks for. A turn with fewer than 2,000 of the kind's own entries in the set holds the set's nearest
counted turn, moved as the joined count moves between the two (427 of the turns); a kind with no turn at 2,000 has no row and the reader takes the joined file's. `having._own` reads it for a board in the asking card's own sets (`Board.sets`), on limited alone.

The Equipment of The Hobbit (`permanent`, 2,566,806 own turns) were counted later, for a card that puts a counter on each of them: by the fact tables the replay
data was set down in, the user's own real turns but a game's last. The same query over Final Fantasy gives that set's row as it stands, within .005 of each cell from
turn 2 on. `how_many.levels` reads it for how MANY of a kind of permanent there are (`having.out_at_home`), as the shares were read before.

## WHY NOTHING WE HAVE CAN DO IT

The three files join the sets that play a kind, each by its own entries: "a Goblin or Orc" beside Snarling Warg reads every set with a Goblin, where the
card is played in The Lord of the Rings alone. `kinds_by_set.json` holds shares of decks by set, and no turns: how often one is out needs the turn.

## WHAT THE OWNER SAID ABOUT IT

Counted before stated, and a figure only for the kind of card it was counted on. The coordinator's reading G723, point 4: a kind only some sets bring is
read in the average deck of the sets that print cards asking for it. No decision speaks of kinds in play by set; searched "own set", "by set", "average deck".

## HOW IT ENDS

The next run of the two scripts over more games writes this file with them; a card that asks for a kind no row holds is a new run of `make_out.py`.
