# ADR-0070 amendment: one-turn boosts, the other half (batch B6b)

### Merged (2026-12-22)

Census against the base (86b23ee37, all 37,036 cards, after the review's fixes): boosts 199
cards a board (84 of them played; 212 cells gained, 2 lost, 4 status changes); second cast 3
cards; protection 1 card (Allosaurus Shepherd: "can't be countered" keeps a share of the boost
it now has). No other family moves. Lose Calm and Traitorous Blood lose the figure they had on
the base (a stolen creature's keywords read as yours): no row reads a theft.

Six readings, all QUICK PASS, rows B6b.1 to B6b.6 of `data/quick_pass.json` (written by
`~/mtg/tuner-work/cause-graph/impact/one-turn-boosts-2/rows.py`):

| row | reads | errs |
|---|---|---|
| B6b.1 | enlist (CR 702.154a): an attack trigger's measured uses, +X/+0 at the power (half the P+T) of each size of your creatures, times the counted chance that another is out | high |
| B6b.2 | haste given to your creatures, by a static or an activation (CR 702.10b): the counted creatures entering on each turn after the giver's arrival, each the attack all creatures make on their first able turn, unblocked, in ONE OPPONENT'S LIFE POINTS, a figure of its own, never added to the points; an activation on one creature counts one a turn, its mana beside | high |
| B6b.3 | a base power and toughness set for a turn by an ability (CR 613.4b): the rise from the body's own size, or from each size of your creatures | low |
| B6b.4 | the P/T half of a line that also saves (Foot Elite, Rampaging Spiketail): alone, the save the protection number's | either |
| B6b.5 | a spell that sets a base: the trick row of the rise on your average creature of its cast turns | low |
| B6b.6 | a pump whose only keyword is haste: its P/T's row | low |

The tree: a pump phase writes with no duration is held for the turn where it is enlist's
(the rule's "until end of turn") or a spell's own (a lasting one is `Permanent` in the
tree); a one-turn `SetPower` / `SetToughness` of two printed numbers is a link
(`BoostLink.base_set`), never one that makes a creature.

### The registry

The boosts family gains the figure "theirs, attacks of your creatures it gives haste"
(life points) beside "theirs, its own haste's arrival attack".

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: haste given by {T}: the giver's own attack is not taken off; a creature that would
  not have attacked; enlist: the helper's own attack, and a helper that is tapped or sick; haste an ability pays for, counted on a turn the mana was
  just spent on that creature; a spell that also takes every ability away (Gift of Tusks, Dance
  of the Skywise, Dragonshift).
- LOW: a static's haste on its own arrival turn; a set base on the average creature, not
  the smallest; power gained for toughness lost at the same size (Flexible Waterbender: 0);
  haste given to a reach or unread creature (about 8% of the mix: read as never attacking); a
  keyword beside a set base on a target (Creeperhulk's trample).
- NOTHING: reach for a turn (the reach rent pools every size), an artifact or enchantment
  made a creature for a turn (Tough Cookie), haste on the card's own body by an activation
  (Savage Knuckleblade), a stolen creature's haste, toughness as damage, a pump beside a
  fight in a second mode of one instruction (Savage Punch), a haste under a condition on its
  arrival turn (Goblin Tomb Raider); a pump on a creature a spell steals; a grant of more
  than one protective keyword (Akroma) or one paid for as it resolves (Campsite Cuisine); a base
  set on a cast whose spells the tree does not name (the five Mimics); an ability used once a
  game that gives haste (Audacious Knuckleblade); a base set on a back face (Chrome Host Hulk).
  A second pick is never summed with the first (Rookie Mistake).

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
