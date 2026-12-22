# A condition turn by turn, and counted boosts (batch B8c)

1. ONE WALK BY TURN (`boost_impact.weighed`; ruling G479 (c)): a boost under a condition a file answers takes, on each own turn, that turn's chance, never the average chance times the
   average worth. Sylvan Advocate 0.842 to 2.135 on limited, 0.672 to 1.838 on Brawl; a condition is never worth more than the
   same boost always held. The cap holds only where the
   always-held figure is above 0: below it the rent's step is at fault (the slice `own-turns` floors it; G487), so Heartlash Cinder stays 0.218 on Brawl.
   Outside both pools the cap also takes Scute Mob from 4.812 to 4.539 on limited, which is its work.
2. A COUNT'S LEVELS take the same walk: each number at its share of each turn, at the band step of that number (`boost_impact.by_level`), in a one-turn boost an ability delivers too.
3. NEW COUNTS (`BoostLink.counts`): a kind of permanent of yours (`yours:`, `yours:others:`), from `kinds_held.json`'s one to four or more; the creature cards in your graveyard as your turn
   starts (`buried:Creature`, `graveyard_supply.json`); a creature or an artifact counts itself where its text does not say "other". Lands are read at their
   counted spread on limited. Domain and converge read two at least, the average deck's stated two.
4. A fixed part beside the count ("+X/+1") and a multiple ("+2/+2 for each") are read.

### BEFORE ANYTHING READS THIS NUMBER

- LOW: an Aura reads its count on the turn it is cast; a count past four is four, past five creature cards five; creature cards milled by the same trigger are not seen; domain at two.
- NOTHING: a shrink by a count, Foods, Gates, Shrines and named cards, every other graveyard count, cards in hand, counters, attackers, a creature's own power, mana spent.

## Merged (2026-12-22)

- The merge gate on `5227e8f75` (on main `e6ebecc18`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 10981; boost 10981; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1059; boosts 497 cards, 1394 cells (changed status 5, changed word 375, gained a figure 255, lost a figure 2, moved 105); cost changes 40 cards, 0 cells (changed word 40); creature body 271 cards, 969 cells (changed status 178, changed word 30, gained a figure 149, moved 150); effect events 254 cards, 753 cells (changed word 21, gained a figure 163, moved 77); mana 5 cards, 0 cells (changed word 5); protection 5 cards, 27 cells (changed status 2, changed word 3, gained a figure 2, moved 2); second cast 4 cards, 30 cells (changed word 4, gained a figure 4); cards whose readout raised: base 6, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (85bb61af480c)
- CI's checks (run the way CI sees the machine): 9 suites done, 24203 tests passed (20725, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 68.6% (7,646), the land drop 0.3% (35), partly 27.2% (3,027), unread 3.9% (434), other 0.0% (0)
  - nonland, play-weighted: covered 71.3%, the land drop 1.8%, partly 23.7%, unread 3.2%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 71.9% (522), partly 23.6% (171), unread 3.2% (23), other 0.0% (0)
  - READ (nonland): 73.1% of play (7,681 of 11,142 cards)
  - PRICED (nonland): 60.1% of play (6,050 of 11,142 cards)
  - OWED (nonland): 2.6% of play (344 of 11,142 cards)
  - READ (lands): 87.6% of play (532 of 726 cards)
  - PRICED (lands): 83.2% of play (479 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 89.0% of play (5,375 of 6,832 cards)
  - limited: PRICED (nonland): 73.1% of play (4,187 of 6,832 cards)
  - limited: OWED (nonland): 4.8% of play (291 of 6,832 cards)
  - limited: READ (lands): 92.3% of play (314 of 394 cards)
  - limited: PRICED (lands): 86.8% of play (291 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 215 cards changed class (1.46% of play weight); covered +199 (1.40%), -3 (0.01%)
  - lands: 1 cards changed class (0.00% of play weight); covered +1 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Gated as one stack of seven slices (B6b, BB's back faces, B8c, the first sweep, the ways' counted inputs, bodies-2, the ledger): the figures above are the stack's. A separate check compared every figure of the played pool with the slice it came from: the stack is the sum of its slices. Read no longer, on purpose: Traitorous Blood (its pump lands on the stolen creature), Saurian Explorer and Svella, Ice Shaper (a permanent that taps for mana later is no filter).

Census against `601af58fc` (`slice-kit census`, the played pool): only `boosts` moves, 91 cards on each board (limited, Brawl, Commander); 63 cells gain a
figure on each, none is lost.
