# The line of 2026-12-26: a second cast, a counted boost, and what is done instead

Status: accepted. Date: 2026-12-26.

Amends ADR-0070. Three slices and their mends, built side by side and joined one after another. Each has its own amendment;
this one says what holds for the whole and is in none of them.

## What it holds

- **A second cast comes as often as it was counted** ([its amendment](2026-12-26-a-second-cast-comes-as-often-as-it-was-counted.md)):
  by the kind of cast and its cost on every board, by the card's own copies on limited. A warp card's body stays only for the
  copies that were cast at the full price.
- **A counted line's boosts, their prices and an equip's read the card's own count** on limited, and an artifact or an
  enchantment stays as long as its own copies did
  ([its amendment](2026-12-26-a-counted-lines-boosts-and-the-stay-of-what-is-no-body.md)).
- **Our parser reads what is done instead, otherwise, or unless somebody does something else**
  ([its amendment](2026-12-26-done-instead-otherwise-or-unless.md)): sixteen cards, by patterns phase could take over.

## What the joining settled

- **A ceiling comes last.** A line the log gives a highest number of uses is held under it after the chance that its target is
  there, never before: laid first, the chance was taken twice (Lake-town, Miriam). What is paid is paid for the same finished uses.
- **Turns are counted by the copy, not by the arrival.** A card that comes back to the hand and is cast again is out more often
  than it is cast the first time; what its lines do while it is out follows its turns. What the second arrival itself does is in
  the learned kind for the return and is not paid here again.
- **Seven of 33,400 legal cards read otherwise in the tuner**: Repulsive Mutation is a counterspell as Mana Leak is; Withercrown is
  no upkeep of yours; Katara, Timeline Inquiry and Miles "Tails" Prower carry a clearer label; two are wrong and known: Combustion
  Man's damage may be refused by whoever would take it, and Bounty of the Luxa makes its three mana every second turn, not each.

### BEFORE ANYTHING READS THESE NUMBERS

The mends were read by a reviewer who wrote none of them, on the joined version, and four of the counts were made anew from the
game logs. Turns a copy stand up to 12% high on 114 cards, for two scales are mixed there; the order for the common scale names it.

## Merged (2026-12-26)

- The merge gate on `2ba45616849e7331649eb6ebb5d6f50b0529b0df` (on main `f0144909e`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 48 cards; events on 23 cards; theirs on 23 cards; yours on 58 cards; lanes on 7 cards; need pages (Commander board): 213 in order, 213 in values, 0 needs on one side only; need pages (Historic Brawl board): 166 in order, 166 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 48, events 23, gained 4, theirs 23, yours 58
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 11; boost 4, death 2, draw 5, leave 2, mana 2; loose or errored: 0
  - LINK VALUES: cards differing 29; draw 4, removal 26; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1978; arrivals 26 cards, 25 cells (changed word 19, moved 13); bodies made (no token) 12 cards, 5 cells (changed word 10, moved 5); boosts 1252 cards, 1642 cells (changed status 19, changed word 1112, gained a figure 14, moved 952); card draw 201 cards, 115 cells (changed word 149, gained a figure 6, moved 102); cost changes 27 cards, 29 cells (changed word 14, moved 15); counterspells 2 cards, 9 cells (gained a figure 1, moved 1); creature body 41 cards, 44 cells (moved 41); creature tokens' bodies 82 cards, 61 cells (changed word 63, moved 57); effect events 37 cards, 13 cells (changed word 34, gained a figure 1, moved 9); graveyard 10 cards, 8 cells (changed word 8, moved 8); life 97 cards, 87 cells (changed word 74, gained a figure 3, lost a figure 4, moved 59); locks 27 cards, 27 cells (moved 27); mana 70 cards, 123 cells (changed word 18, gained a figure 1, moved 63); mill 23 cards, 16 cells (changed word 18, moved 12); prices 16 cards, 16 cells (moved 16); protection 19 cards, 79 cells (moved 19); removal 114 cards, 169 cells (changed word 43, gained a figure 6, moved 89); second cast 390 cards, 2726 cells (changed word 383, lost a figure 9, moved 384); taps 29 cards, 22 cells (changed word 8, moved 22); tokens 77 cards, 51 cells (changed word 58, moved 51); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 7 ['Combustion Man', 'Katara, Seeking Revenge', 'Miles "Tails" Prower', 'Opening Ceremony', 'Repulsive Mutation', 'Timeline Inquiry', 'Withercrown']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 505 needs; needs on one side only 0; pages changed in order 213; per-card values changed 213; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 344 needs; needs on one side only 0; pages changed in order 166; per-card values changed 166; commanders' need lists differ False
  - source stamp: equal (83b62f1f3712)
- CI's checks (run the way CI sees the machine): 9 suites done, 33407 tests passed (29929, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - READ (nonland): 77.2% of play (8,162 of 11,142 cards)
  - PRICED (nonland): 61.0% of play (6,168 of 11,142 cards)
  - OWED (nonland): 0.1% of play (33 of 11,142 cards)
  - READ (lands): 90.3% of play (606 of 726 cards)
  - PRICED (lands): 84.1% of play (541 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 95.5% of play (5,923 of 6,832 cards)
  - limited: PRICED (nonland): 77.8% of play (4,512 of 6,832 cards)
  - limited: OWED (nonland): 0.0% of play (2 of 6,832 cards)
  - limited: READ (lands): 98.8% of play (363 of 394 cards)
  - limited: PRICED (lands): 93.7% of play (328 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 5 cards changed class (0.02% of play weight); covered +4 (0.02%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- The line of 2026-12-26: seven cards read otherwise in the tuner, each read by hand (Repulsive Mutation, Withercrown, Katara, Timeline Inquiry and Tails right; Combustion Man and Bounty of the Luxa known). No scoring run: decision of 2026-12-25.
