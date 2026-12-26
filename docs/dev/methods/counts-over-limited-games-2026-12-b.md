---
title: Four more counts over limited's games, each asked for by a card number
files:
  - mtg-utils/src/mtg_utils/data/combat_targets.json
  - mtg-utils/src/mtg_utils/data/kinds_by_set.json
  - mtg-utils/src/mtg_utils/data/land_uses.json
  - mtg-utils/src/mtg_utils/data/own_death_leaves.json
kind: measured
script: outside the repo, beside the measurements under impact/: measure-attacking (combat_targets), shapes-5/kinds_by_set.py with own-slots-1/double_faced_by_set.py for the double-faced cards (kinds_by_set), shapes-lands and mend-next-3 make_land_uses.py with counts3-a/write_land_uses.py (land_uses), shapes-5/write_own_death.py
sha256:
  - 3b183ead376aa7e82c87a178719452c4143339c8b616e0cd4dee2d0a46a9d796
  - c3f1bc6afec3f957b386020e7ee13918d2c8ff86ead7cc2c9bedc44f5bc1cdeb
  - 64076db458eac5754eb9a77124818688e415538ea32537b1bc44c52ced819046
  - 60d912c6807acd7e192c2b024dce7bba64df88c748450274e535a75963c7aab5
---

## WHAT IT DOES

How much less a removal takes when it may aim only at an attacking or a blocking creature; how much of a set's decks a kind
of card is, for the sets that print cards asking for it; how often a land's other ability is used, by what it costs, and when a land that taps for mana is given up for a tapped one, and what that costs; how much more often
a creature with a trigger on its own death leaves than the others of its size. Counted per copy seen or per own turn over the recorded limited
games of the sets each file names. The link numbers under `_analysis/links/` read them.

## WHY NOTHING WE HAVE CAN DO IT

`use_turns` and `event_rates.json` hold a permanent's uses by mana, never a land's; `kinds_in_decks.json` averages over the
sets that play a kind and not over those that ask for it; no file held what a combat-only aim costs a spell.

## WHAT THE OWNER SAID ABOUT IT

As the first seven counts (`counts-over-limited-games-2026-12.md`): counted before stated, planned and checked before the run,
re-derived by someone else before a number reads it, used only for the kind of card it was counted on.

## HOW IT ENDS

The next count of the same question over more games replaces the file. A question no card asks any more takes its file with it.
