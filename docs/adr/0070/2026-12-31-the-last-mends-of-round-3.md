# The last mends of round 3, before the blind check

The written points of the three last looks at round 3, on limited; every other figure stands. Ranges are in
`tests/mtg-utils/test_links_mend_next_91.py`.

- **A sweep of "mana value X"** is cast with the value, from none to what is left of the turn's mana, that catches most
  (`impact.with_x`): Crime // Punishment .24 to .72 of theirs.
- **A use that reads its card's own power** holds the counter its line puts first (`how_many.one_use`, `impact.put_first`), LOW:
  Rust Harvester's life .56 to 1.13.
- **What a wearer does** comes no earlier than the turn after the card and its equip are both paid for: Avacyn's Collar's Spirits 4.4
  to 2.9 points, Slayer's Plate 2.2 to 1.8.
- **"Artifacts and/or creatures" as a size** counts both: your creatures, your artifacts that are none (the counted artifacts less
  the counted artifact creatures, limited alone) and the maker (Thousand Moons Smithy).
- **What is done for each creature a removal takes** is read on the way the removal is (`families.figures_of`,
  `effect_events_impact.taken_before`): Winds of Abandon 1.07 searches to 1.97.
- **The Omens** are counted in games whose deck holds one copy of the card, every cast then that card's (ruling G817; CR 721.3d):
  Sagu Wildling's spell half .49 to .56 of its casts, and what followed an Omen is now written (.05 to .25).
- **A trigger's chosen mode** is a mode's sweep (Orcus, Prince of Undeath, yours .75 to .51); a permanent's sweep read by its
  kind's share says HIGH.
- **Words, no figure**: HIGH for a wearer taken to die and for divided damage dealt to the smallest first; LOW for a nonbasic land
  read from the pooled supply, for Desperate Measures and for a returned creature's first attack; a figure at 0 says why it is not counted; a
  way to cast a card is no option of a choice.

## BEFORE ANYTHING READS THESE NUMBERS

Twenty of limited's 7,226 cards move (`impact/mend-next-91/moved.tsv`), thirteen of them the Omens. No sweep's or search's word
is a figure. Nothing of the tuner's signals, lanes or presets was changed.

## Merged (2027-01-01)

- The merge gate on `2196871f4b1defe512442c71468a547cf5d32d74` (on main `005b13737`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 19 cards; events on 35 cards; removal_row on 2 cards; theirs on 42 cards; wipe_row on 2 cards; yours on 452 cards; need pages (Commander board): 316 in order, 317 in values, 0 needs on one side only; need pages (Historic Brawl board): 183 in order, 185 in values, 0 needs on one side only.
  - NUMBERS: 35566 cards, 853584 cells; cards moved per value: bodies 19, events 35, gained 42, mana 13, removal_row 2, theirs 42, wipe_row 2, yours 452
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 36; body 7, boost 25, draw 3, mana 1; loose or errored: 0
  - LINK VALUES: cards differing 474; body 8, draw 14, mana 1, removal 452; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 911; arrivals 16 cards, 43 cells (changed word 4, gained a figure 8, moved 5); bodies made (no token) 3 cards, 1 cells (changed word 2, moved 1); boosts 59 cards, 122 cells (changed status 1, changed word 26, gained a figure 4, lost a figure 2, moved 46); card draw 46 cards, 63 cells (changed status 2, changed word 9, gained a figure 1, moved 42); cost changes 6 cards, 18 cells (moved 6); counterspells 1 cards, 2 cells (moved 1); creature body 78 cards, 82 cells (changed word 1, moved 78); creature tokens' bodies 37 cards, 95 cells (changed word 12, moved 36); creatures taken 2 cards, 18 cells (changed word 1, moved 2); effect events 35 cards, 91 cells (changed word 6, moved 34); flash ambush 2 cards, 3 cells (moved 2); graveyard 3 cards, 3 cells (moved 3); life 40 cards, 76 cells (changed status 1, changed word 12, moved 38); mana 28 cards, 67 cells (changed status 1, changed word 7, lost a figure 2, moved 26); mill 6 cards, 7 cells (moved 6); prices 1 cards, 1 cells (moved 1); protection 20 cards, 97 cells (moved 20); removal 710 cards, 670 cells (changed word 677, gained a figure 1, moved 480); second cast 8 cards, 18 cells (moved 8); taps 5 cards, 6 cells (changed word 1, moved 5); tokens 21 cards, 33 cells (changed word 10, moved 19); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35566 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 507 needs; needs on one side only 0; pages changed in order 316; per-card values changed 317; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 344 needs; needs on one side only 0; pages changed in order 183; per-card values changed 185; commanders' need lists differ False
  - source stamp: equal (69718dd9f386)
- CI's checks (run the way CI sees the machine): 9 suites done, 35037 tests passed (31559, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - READ (nonland): 78.9% of play (8,360 of 11,142 cards)
  - PRICED (nonland): 61.3% of play (6,246 of 11,142 cards)
  - OWED (nonland): 0.1% of play (39 of 11,142 cards)
  - READ (lands): 91.4% of play (616 of 726 cards)
  - PRICED (lands): 84.2% of play (543 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 97.8% of play (6,142 of 6,832 cards)
  - limited: PRICED (nonland): 79.1% of play (4,631 of 6,832 cards)
  - limited: OWED (nonland): 0.1% of play (8 of 6,832 cards)
  - limited: READ (lands): 99.1% of play (368 of 394 cards)
  - limited: PRICED (lands): 93.7% of play (328 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 2 cards changed class (0.04% of play weight); covered +1 (0.00%), -1 (0.04%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- No scoring run before Commander switches: the moved values and the need pages were read by hand instead (no lane moved, no first place, five newcomers to a first twenty, each the sweep its page asks for). An Omen's creature still reads 7 to 15 percent high; it waits with Crime // Punishment's own losses and Slayer's Plate until the blind check.
