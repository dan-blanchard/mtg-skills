## Amendment, 2026-12-21: bodies with no number

Five kinds of body read nothing because the card is not, or not yet, the creature printed: Vehicles, Spacecraft, a star or X size, a 0/0 that
arrives with counters, "can't attack unless ...". Each now reads the body presence's own rents, QUICK PASS, by a row of `data/quick_pass.json`.

### The owner's decisions it builds

156 ("a Vehicle: its body's worth less that of the creature that crews it"), 14 (own timing, carried worth), 74, 75 and 88 (the quick pass),
29 (a counter's worth is the band difference: unchanged for counters on a body that has a size without them); the coordinator's G258 (an X is
the board's mana at the cast's turn less the fixed part), G291.7 (seven or more of something is out), G434 (5).

### The five readings

| row | the body | errs |
|---|---|---|
| B1.1 | a printed toughness of 0 (CR 704.5f) with the +1/+1 counters it enters with (CR 614.1c), and an X paid on any body (CR 107.3m): the size it enters with | either |
| B1.2 | a size counted off your lands, creatures, a basic land type, devotion or your basic land types (CR 604.3), by own turn, the band at each level; domain and converge at two (stated; converge never from the card's colour identity) | low |
| B1.3 | a Vehicle: the share of own turns your creatures have total power N (CR 702.122a; `Board.spread`, `Board.power_at_most`) times its rents less the cheapest plain creatures of power N, never below 0; another permanent's arrival and stay | low |
| B1.4 | a Spacecraft (CR 702.184a, 722.2b): your creature of greatest power tapped each turn until the counters are there, then the body with its tier's keywords, less that creature on each turn tapped, never below 0 a copy | low |
| B1.5 | "can't attack unless ..." (CR 508.1c): defender's rent on the 0.3 of the time the condition fails; "can't attack or block unless ...": the whole at 0.7 | either |

CR 302.6 stops only a cost with {T}, so a creature that arrived this turn crews and stations. The facts are `creature_body.CreatureBody`'s
(`counted`, `from_counters`, `crew`, `station`, `unless`, `read_units`); the tree gained the crew number (`card_keyword_amounts`).

### Read once

`read_units` names the abilities the body reads whole. The boost number reads their links 0 (`boost_impact.ITS_BODY`) and the meter gives the
unit to the body family. A figure of another number on such a body is quick pass too (`body_presence.on_its_body`). A Vehicle worth no more than
its crew answers 0 (`NO_BETTER`), counted as a zero answer.

### The census

`slice-kit census c5a25f50b <head> --played`, on the final code: 1663 of 106,699 cells differ. Cards moved, on every board alike but for the counts named:

| family | cards | what moved (limited / Brawl / Commander) |
|---|---|---|
| creature body | 215 | 207 / 206 / 207 gain a figure, 8 change status, none loses one |
| boosts | 112 | 20 gain a figure, the rest a word |
| protection | 8 | the words only |
| second cast | 2 | the values only |

### Left out

A size counted off a graveyard, a hand, artifacts or one creature type; copies and devour; a Vehicle's other ways to become a creature (exhaust,
a static, a sacrifice) and the counters it puts on itself; a condition that asks the body to have grown, an opponent's board, one creature type
or seven of something; the back face of a transforming card, which has no body number at all.

### BEFORE ANYTHING READS THIS NUMBER

1. Every figure here is a reading by rule, not a measurement: no Vehicle, Spacecraft or star body was in the rents' population.
2. The creatures' powers are drawn apart from each other and from the turn (the power table is pooled over turns: high before own turn 5).
3. The crew is charged a whole turn's rent, though a creature that arrived that turn could not have attacked.
4. A converge creature with {X} is read as cast for three more mana than it needs (`impact.printed_value`): low.
5. B1.5 charges defender's rent, so Gadrak (a 5/4 flier that "can't attack unless you control four or more artifacts") reads 16.17 against 16.58 unrestricted,
   and one that NEVER attacked would still read about 15.2: HIGH for fliers and large bodies.
6. B1.1 is HIGH for a card that spends its counters (the row says so; the table above says "either"): Ingenious Prodigy, Walking Ballista.
7. Embodiment of Agonies reads as a 1/1 flier (9.34 limited, 7.52 Brawl) where it should read "toughness 0": it counts the mana costs in your graveyard, and
   phase writes a fixed 1. One card's misparse (play weight 0.0007%), in the backlog.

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
