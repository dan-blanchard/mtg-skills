## Amendment, 2026-12-19: a body reads the board's own cast timing

On Brawl and Commander a creature card's body presence (`body_presence.presence`) is now
read on the board's OWN cast timing (how many of its seen copies are cast, and on which own
turns), with limited's worth of each cast carried. Until now both boards carried each body's
whole limited total. Limited's own reading does not change. The number is read by nothing on
the tuner's path (the value readout and the coverage rows only), so no scoring run is needed.

### The owner's decisions it builds

- Decision 94 (2026-12-19, by picker, "Yes, Brawl's own timing"): "on Brawl and Commander a
  creature body reads the board's own cast timing with limited's worth per creature carried
  (decision 14's rule, as every other family); REPLACES 'Carry each body's total'
  (2026-12-15)". That earlier ruling is fix round 1 of "the body presence of a creature card".
- Decision 14 (2026-12-16, "own timing, carried worth"): how often something happens is read
  on the board's own timing, and only the worth of each event is carried from limited. Haste's
  arrival-turn attack already reads it ("haste on Brawl and Commander: own timing, carried
  worth").
- The per-turn rents on Brawl's or Commander's own survival curve, which the owner declined on
  2026-12-15, STAY declined. The stay that sets a cast's worth is limited's (design
  `drafts/design-value-exchange-2.md`, section 1, "Bodies").

### The formula (`body_presence.profiles`, `weights`, `read_on`)

On a board this number's inputs file does not mark measured (`meta.boards`: Brawl and
Commander), per seen copy, in points of win chance:

`presence_B = sum_c arrived_B(c) x W(c)`, with
`W(c) = sum_{t>=c} [rent(kind, t) + the measured keywords' rents] x reach_L(t) / reach_L(c) x S_L(t - c | c, mana value)`

| input | limited | Brawl and Commander |
|---|---|---|
| `arrived_B(c)`: the share of seen copies cast on own turn c (`Board.arrival` times the board's reach) | measured (E29) | the board's own (fitted, `data/arrival.json`): OWN TIMING |
| `reach_L(t) / reach_L(c)`: the chance limited's game goes on from the cast turn | measured | CARRIED (part of the worth of a cast) |
| `S_L`: limited's stay per copy by mana value and cast turn (`data/stay.json`, E29 behind it) | measured | CARRIED |
| `rent`, keyword rents (`data/body_presence.json`) | measured | CARRIED |
| the one condition value (a defender that attacks under a condition) | limited's | limited's, as before |

`W(c)` is limited's worth of a copy cast on own turn c (its remaining stay included), so on
limited `sum_c arrived_L(c) x W(c)` is the number as it was, to the bit. A cast turn that
limited's games never reach would read nothing: none does today, since every board's reach
runs to own turn 20 and limited's is above 0 there. `read_on(board)` is now the board whose
WORTH a body reads (limited for both). A second cast (`impact.Again`, decision 83) reads the
board's own second-cast timing through `board.arrival`, so `read_on` no longer builds
limited's second cast. The status stays `carried` on Brawl and Commander; the mark
"carried total" becomes `CARRIED_WORTH_MARK` ("own timing, carried worth: the measured
board's worth per cast on this board's own arrival").

What reads the same weights moves with it, each by the same rule:
- **The protection number's kept stay** (`protection_impact.kept_stay`): it walks
  `body_presence.profiles` on the board, with limited's reach for the step shares. A
  lasting protective keyword on a creature's own body, its stops, its redirected answer and a
  ward's tax now read the board's own timing.
- **A creature's "can't be countered"** (`uncounterable_impact.kept`): `p_c` times the body's
  points on the board (Toski, Bearer of Secrets: 0.01238124 x 4.247331 = 0.05258721 on
  Brawl, x 4.393633 = 0.05439861 on Commander), added to the protection family's points.
  A quick-pass row that reads protection on the card's own body moves too (Q1.4, Paradise
  Druid).
- **The second cast's body** (the card family `second cast`).
- **The body family's keyword input status** (`families._body_keywords`: "stated" where a turn
  the copy can be out reads a stated cell) reads the turns on the new weights.
Haste's arrival-turn attack is unchanged (it already read the board's own timing).

### Built from the shared reads, extended, never cloned

`profiles` is `impact.from_turn` (the stay walk every number uses) on limited, started at
each cast turn of the board's own `Arrival.turns`. On the measured board it is
`impact.arrival_profiles` unchanged. No new data file and no new input.

### The hand values (`~/mtg/tuner-work/cause-graph/impact/body-timing/hand_values.py`, `hand-values-before-code.txt`; the pinned data files alone, never the number; equal to the code to 1e-6)

Points of win chance per seen copy (the kind's rent and the measured keywords' rents). Before =
limited's total, which both boards carried.

| card | cast share L / B / C | limited | Brawl before / after | Commander before / after |
|---|---|---|---|---|
| Grizzly Bears (2/2, mana value 2, neither small) | 0.871 / 0.753 / 0.773 | 8.853464 | 8.853464 / 7.839499 | 8.853464 / 7.232676 |
| Hill Giant (3/3, mana value 4, neither medium) | 0.789 / 0.579 / 0.627 | 8.609654 | 8.609654 / 6.751806 | 8.609654 / 6.982661 |
| Serra Angel (4/4 flying, vigilance, mana value 5, flying large) | 0.730 / 0.512 / 0.582 | 14.894419 | 14.894419 / 10.985080 | 14.894419 / 12.060513 |

The known answers first: limited's three totals equal the merged number's (Bears' and Serra
Angel's kind parts 8.853464 and 13.702217 are `test_presence_by_hand`'s), and the design's
stock reading (route A below) reproduces design section 1's table (Bears 8.619, Hill Giant
7.612, Serra Angel 10.441 on Brawl).

Commander's 2-drop reads lower than Brawl's though it is cast more often (0.773 against
0.753). Commander casts later (its longer game spreads the arrival), and a later cast carries
limited's smaller remaining worth. This is the longer game's remaining stay that the
design's section 1 leaves unread ("carried", for bodies and kills alike).

### The registry and the coverage words

No change: the `body` card family's status stays `carried` on Brawl and Commander. No card
gains or loses a number.

### The census (`slice-kit census <main> <head> --played`, on Brawl and Commander)

As run on the build (`impact/body-timing/build/census.txt`; 11,868 played cards, 105,423 cells,
12,844 differ): only `creature body`, `protection` and `second cast` move, and only on Brawl
and Commander; no card gains or loses a figure, no status or word changes; nothing moves on
limited; haste's arrival-turn figure does not move.

| family | board | cells | differ | median move | largest |
|---|---|---|---|---|---|
| creature body | Brawl | 6,334 | 5,787 | 17.2% | 45.6% |
| creature body | Commander | 6,334 | 5,787 | 18.3% | 28.1% |
| protection | Brawl | 1,620 | 602 (150 cards) | 20.6% | 45.3% |
| protection | Commander | 1,620 | 602 (150 cards) | 18.6% | 30.5% |
| second cast | Brawl | 354 | 33 | 23.2% | 46.2% |
| second cast | Commander | 354 | 33 | 13.5% | 17.7% |

After over before runs 0.54 (a seven-drop: K'rrik, Son of Yawgmoth) to 1.10; the three cards
above 1 are mana value 0 (Dryad Arbor, Ornithopter, Shield Sphere), cast on turn 1 on these
boards, which limited's row never does (the reviewer read them; by the rule). The planned
ranges (`impact/body-timing/factor-table.txt`) held.

### Left out

- Brawl's and Commander's own stay (the per-turn rents on their survival curves): declined
  (2026-12-15), and still declined.
- The longer game's remaining stay, and the 25 or 40 life: unread and carried, for bodies and
  kills alike (design section 1).
- Route A, the design's stock reading (`sum_c arrived_B(c) x kinds.<kind>.<c>.r`): not built.
  It prices a body on another basis than limited's own number (within 13% of it), and its
  keyword stocks are not split by kind. See the odd offer below.

### BEFORE ANYTHING READS THIS NUMBER

- The gross body (decision 4) holds the average creature's other text. Its re-measurement as
  a body alone (decision 95) is planned and checked (`drafts/plan-body-net.md`) and HELD by
  the owner (decision 97): a uniform cut of every body moved no ordering on the 20 Brawl
  decks.
- The odd offer, ruled by the coordinator (2026-12-19): route B, as built (limited's rent
  basis, limited unchanged; Brawl Bears 7.84, Hill Giant 6.75, Serra Angel 10.99). Route A
  (the design's stock basis; 8.62, 7.61, 10.44) is not built.

## Merged (2026-12-19)

- The merge gate on `be45227b1` (on main `069a09100`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 0; none; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 18444; creature body 18444 cards, 36888 cells (moved 18444); protection 366 cards, 2962 cells (moved 366); second cast 52 cards, 104 cells (moved 52); cards whose readout raised: base 4, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (3078ed055b32)
- CI's checks (run the way CI sees the machine): 9 suites done, 23116 tests passed (19638, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 58.0% (6,461), the land drop 0.3% (33), partly 36.1% (4,020), unread 5.6% (628), other 0.0% (0)
  - nonland, play-weighted: covered 63.5%, the land drop 1.8%, partly 30.1%, unread 4.6%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.3% (503), partly 26.0% (189), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.2%, partly 11.4%, unread 2.1%, other 0.0%
  - nonland: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- The independent review (five creatures by hand to 4e-15 on Brawl and Commander, limited bit-equal to main) and its text-only fix round are in the head; the pre-review printed LOOK / HARD / FAIL: none.
