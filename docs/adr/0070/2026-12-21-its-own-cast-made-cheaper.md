# The card's own cast made cheaper: a target's cut, another cost, a graveyard's count

## Merged (2026-12-22)

- The merge gate on `22613223d` (on main `9b18b1d38`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 10935; boost 10935; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1992; bodies made (no token) 258 cards, 504 cells (changed word 162, gained a figure 141); boosts 1120 cards, 2235 cells (changed status 2, changed word 359, gained a figure 125, lost a figure 3, moved 748); cost changes 214 cards, 900 cells (changed word 134, gained a figure 150); creature body 528 cards, 1565 cells (changed status 11, changed word 457, gained a figure 492, moved 13); flash ambush 1 cards, 6 cells (moved 1); locks 134 cards, 375 cells (changed word 9, gained a figure 125); protection 11 cards, 129 cells (changed word 11, gained a figure 11); second cast 5 cards, 14 cells (changed word 1, gained a figure 3, moved 2); taps 30 cards, 78 cells (changed word 30, gained a figure 26); cards whose readout raised: base 4, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (7224d256f0a6)
- CI's checks (run the way CI sees the machine): 9 suites done, 23567 tests passed (20089, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 60.5% (6,742), the land drop 0.3% (33), partly 34.3% (3,826), unread 4.9% (541), other 0.0% (0)
  - nonland, play-weighted: covered 65.0%, the land drop 1.8%, partly 29.1%, unread 4.0%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.4% (504), partly 25.9% (188), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.6%, partly 11.0%, unread 2.1%, other 0.0%
  - nonland: 346 cards changed class (2.05% of play weight); covered +281 (1.53%), -0 (0.00%)
  - lands: 1 cards changed class (0.38% of play weight); covered +1 (0.38%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Gated as one stack of four batches (B1, B2, B3 and the first half of B4) with this week's tool fixes: the figures above are the stack's. A separate check compared every figure of the played pool with the batch it came from: the stack is the sum of its batches, no figure otherwise.

### BEFORE ANYTHING READS THIS NUMBER

- The shares come from decks that ran the card; a target of your own (Run Over's Mount or Vehicle) is high for an average deck.
- A kind of one card (a keyword, a mana value, damaged, blocking) is that card's own share.
- LOW in time: a cheaper spell is cast turns earlier, a plotted card is free on a later turn, madness keeps a
  discarded card, a sneaked creature enters attacking. No part reads any of these.
- The graveyard counts are the average deck's (G434 (7)): Tolarian Terror saves about 1.6 mana a cast here, 3.2 in the
  decks that ran it. The difference is fit.
