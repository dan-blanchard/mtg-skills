## Amendment, 2026-12-20: a saved mana that had a use

The cost-change number (`links/cost_impact.py`, `mana_saved(card, board, deck=)`) counted a
GROSS saving, in its own unit "mana saved"; the owner's unit for mana (2026-12-16) is MANA
THAT HAD A USE, which a rock's number already nets. This slice gives the two parts that save
YOU mana a second part in that unit: `yours_used` beside `yours` (your spells' saving: a
static, a one-shot) and `own_arrival_used` beside `own_arrival` (the card's own cut the curve
cap does not price, quick pass). Each own turn's saving is one more mana held that turn, read
at the share a made extra mana had a use (`data/mana_use_share.json`, through the walk the
rocks' and the mana tokens' readings use). The gross parts stay beside it as INFO and are
never added to it, as `mana_made` stays beside `mana_with_a_use`.

### The owner's decisions it builds

- Decision 114 (2026-12-20, by picker): a mana saved on a cast is ONE MORE MANA AVAILABLE
  THAT TURN, counted only at the share a mana rock's mana had a use; STATED on limited (the
  share was measured on made mana, not on savings), carried to Brawl and Commander.
- The owner's unit for mana, mana that had a use (decisions 3 and 17 of 2026-12-16), and its
  rule that mana made stays beside it as information, never added.
- The diagnosis `drafts/diagnosis-own-value-misses.md` section 1 (decision 110) named the gap;
  its figures were provisional and are recomputed below.

### The formula

Let a card be out on own turn t with weight `out(t)` and arrive on own turn t with weight
`arr(t)` (`impact.use_turns`, as the gross reads them), and let `S(t)` be the gross reading's
saving on that turn: your turn and the opponent's turn after it (the use share's turn covers
both: `mana_use`'s docstring, "over the turn and the opponent's turn after"). With
`spent(t, h)` the mana of `h` extra mana held on own turn t that had a use
(`mana_use._Shares.spent`, the existing walk: the whole rows' `sum over j = 1..n of
share_j(t, k = n)`, a fraction read between two whole rows, past the widest row the rest
unspent with the word `FOURTH`):

- a static on a measured kind: `yours_used = sum_t out(t) spent(t, S_own(t) + S_their(t)) +
  arr(t) spent(t, S_their(t))`, times the one condition value where the gross reads it;
- a colour with `deck=`: the deck's share of the colour times each turn's saving, inside
  `spent` (the mana held that turn is the deck's share of it); with no deck the colour
  stand-in's own-turn saving, inside `spent`;
- a static on a carried cast-trigger group: `amount x per_turn_out` on a turn out,
  `amount x arrival_round` on the arrival turn, each inside `spent`;
- a one-shot: each use's `amount x spells` inside `spent` on the use's turn, times the
  delivery's chance;
- the card's own cut: on each cast turn, `spent(t, min(cut, generic mana) + shards)` (a cut by
  a count: `min(amount x count_on(t), generic mana)`, the amount's own share, CR 118.7a), times
  the share of copies cast that turn, times the quick pass's row factor.

A tax on you, a tax on the opponents and the opponents' saving are no extra mana for you:
they keep their gross mana and have no part with a use. Status: the worst of the gross part's,
STATED (the borrowed share) and the share's own marks (measured on limited, carried on Brawl
and Commander): stated on every board, quick pass for an own cut.

### The rules

| rule | text (`rules-lookup`, release 2026-11-06) | what it settles here |
|---|---|---|
| 601.2f | "The total cost is the mana cost or alternative cost ..., plus all additional costs and cost increases, and minus all cost reductions." | a reduction lowers what the cast pays: the mana not paid stays available |
| 118.7a | "Effects that reduce a cost by an amount of generic mana affect only the generic mana component of that cost." | an own cut is capped by the card's generic mana (unchanged) |
| 106.4 | "Each player's mana pool empties at the end of each step and phase" | no rule carries a saving past its turn: the share's own window is the lane's decision |

That the mana kept "had a use" at a made mana's share is the owner's decision 114, not a rule.

### Built from the shared reads, extended, never cloned

`mana_use.saved_share(board)` returns the table's reader (`_Shares`) for mana that can be
spent on anything; its walk `_spent` is renamed `spent` (public; the mana tokens' `held` calls
it as before). `cost_impact` imports `mana_use` at call time (`mana_use` imports
`cost_impact`). `_measured`, `_colour_stand_in`, `_static_value`, `_one_shot_value`,
`_measured_part`, `_yours` and `own_cut` take a keyword `spent`; with none each reads as
before, to the bit (Arcane Signet, every gross figure of the hand cards: equal on base and
head).

### The registry and the coverage words

The cost family's units are `mana saved (from your side)` and `mana that had a use`. Its
coverage value and status count `yours_used` and `own_arrival_used` in place of their gross
parts (the gross figures carry `INFO: mana saved, gross; never added to the mana that had a
use`); the taxes and the opponents' saving count their gross. Its plan parts (`Family.parts`)
give your saving and the own cut in mana that had a use under the gross part's side name.
`uncounterable_impact.own_figures` leaves out both own-cast parts. The tuner reads nothing of
the cost family: the slice is not scored.

### The census

Base `f73f2d03` against head, played pool (`impact/saved-mana-use/build/census*.txt`): only the cost
family moves, on each of limited, Brawl and Commander (the whole-pool census differs in 978 cells, all
of them cost cells: 326 a board). 163 cards gain a cell on each board: `yours_used` on 131 (130 nonland)
and `own_arrival_used` on 32; no lost cell; the INFO word changes on the gross `yours` (131) and
`own_arrival` (32), their values unchanged to the bit. No other family, no tax, no gross figure moves.
The ratio `yours_used / yours` (limited): median 0.307, range 0.213 to 0.360; `own_arrival_used /
own_arrival`: median 0.365, range 0.265 to 0.393. Coverage (a `--noneeds` dump of the head against the
baseline): covered nonland cards unchanged at 6,461; the cost links' inputs move toward stated
(carried 268 to 249, stated 4,029 to 4,051, unknown 1,007 to 1,004).

### The hand examples

`~/mtg/tuner-work/cause-graph/impact/saved-mana-use/hand.py` (`hand-head.txt`), equal to the
code to six places:

| card | board | gross | with a use | ratio |
|---|---|---|---|---|
| Ruby Medallion, deck Lightning Bolt, Shock, Opt, Mountain | limited / Brawl | 1.5620 / 1.5050 | 0.4746 / 0.4667 | 0.30 / 0.31 |
| Ruby Medallion, no deck | limited / Brawl | 0.9661 / 0.9343 | 0.2964 / 0.2929 | 0.31 / 0.31 |
| Goblin Electromancer | limited / Brawl | 0.5754 / 0.5332 | 0.1824 / 0.1715 | 0.32 / 0.32 |
| Goblin Warchief | limited / Brawl | 0.6091 / 0.5780 | 0.1941 / 0.1880 | 0.32 / 0.33 |
| The Great Henge (own cut) | limited / Brawl | 1.7390 / 1.0085 | 0.5450 / 0.3541 | 0.31 / 0.35 |
| Thalia, Guardian of Thraben (taxes) | limited | -1.0042 / 1.1753 | none | unchanged |

The diagnosis's Henge 0.417 on Brawl read each amount's own row's j-th shares; this slice
reads the existing walk (whole rows, a fraction between them): 0.354.

### Left out

1. A modal spell's savings, and any change to how a transformed face is read (not this
   slice): a back face's static cut is read from the arrival as the gross reads it, so it
   gains the part too (Curious Homunculus // Voracious Reader's back face, "Instant and
   sorcery spells you cast cost {1} less": `yours_used` 0.1824 limited, 0.1715 Brawl).
2. The opponents' saving (THEIRS) and the taxes: gross only.
3. The ability reducers (unsized as before).
4. A saving past three mana a turn reads three (`FOURTH`).
5. No played card is both "can't be countered" and an own cut: the change to
   `uncounterable_impact.own_figures` moves nothing played and is not pinned by a card test.
   The gross `yours` now carries the INFO word, so for a "can't be countered" card's saving
   `own_figures` keeps `yours_used` (mana that had a use), not the gross; no card moves.

### BEFORE ANYTHING READS THIS NUMBER

1. The share was measured on MADE extra mana, not on savings: a saving is borrowed onto it by
   the owner's decision 114 (stated). A deck that holds a reducer may spend its saved mana
   more or less often than a deck holding a rock.
2. The gross saving per turn is a MEAN over turns; reading the share at the mean is not the
   mean of the share. The whole-row walk is CONVEX on turns 4 to 20 (each extra mana adds
   more than the last: turn 5's increments 0.425, 0.555, 0.435; turn 8's 0.257, 0.373,
   0.413), so reading at the mean likely reads LOW where savings vary, not high (stated; the
   review's probe). On turns 2 and 3 the walk is not monotone: the third row sits below the
   second (turn 2: 0.573 then 0.476; turn 3: 0.570 then 0.501), so a three-mana saving there
   reads less than a two-mana one; the mana tokens share this and it predates the slice (the
   backlog).
3. Everything the gross reading left stays (the cost number's amendments' own lists: the kind
   mix carried, the colour stand-in, Commander's round, the dropped filters).
4. The value tests' table row for a saved mana (row 7) still prices the gross figure at a
   mana that had a use's worth; it must read `yours_used` / `own_arrival_used` (the backlog).

## Merged (2026-12-20)

- The merge gate on `2912f0153` (on main `e2186bc89`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 0; none; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 275; cost changes 275 cards, 825 cells (changed word 275, gained a figure 275); cards whose readout raised: base 4, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (e2c0a1c42014)
- CI's checks (run the way CI sees the machine): 9 suites done, 23243 tests passed (19765, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 58.0% (6,461), the land drop 0.3% (33), partly 36.1% (4,020), unread 5.6% (628), other 0.0% (0)
  - nonland, play-weighted: covered 63.5%, the land drop 1.8%, partly 30.1%, unread 4.6%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.3% (503), partly 26.0% (189), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.2%, partly 11.4%, unread 2.1%, other 0.0%
  - nonland: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Independent review (Opus) against thirteen real cost cutters read from their oracle text, two recomputed by hand: MERGE AFTER FIXES, three text fixes, no logic change (the coordinator's round, the review's words). Not scored: the tuner reads nothing from the cost family.
