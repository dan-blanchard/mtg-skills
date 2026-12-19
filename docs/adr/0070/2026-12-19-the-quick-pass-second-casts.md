## Amendment, 2026-12-19: the quick pass: second casts

A card cast again from a graveyard or exile is its own part: the card's own numbers again at the
second cast's cost, from the turn after the first (the owner's decision 83, QUICK PASS). The
first cast stays as G70 and G71 read it. One generic wrapper over the registry: the board's
arrival is moved (`impact.Again`, `impact.cast_again(board, cost)`), every family's read is taken
on that board, and each figure not 0 is a part of the new card family "second cast", status
QUICK PASS. Read by nothing the tuner uses (the registry and the readout only); NOT SCORED.

### The owner's decisions it builds

83 (this); 13 and 14 (own timing, carried worth); 25 (a number's status is its worst input);
74, 75 and 88 (the quick pass; the coordinator's (a)s); G258 and G265 (the QUICK status); G263;
G275 (mayhem and disturb read nothing).

### The unit and the formula

Sized: a card one of whose FACES prints, as phase names it in `ConceptTree.card_keywords`
(folded by `reads.normalised_keyword_name`), flashback, escape, harmonize, jump-start, retrace,
warp, buyback, rebound or paradigm (the first such keyword in the faces' order): every family's
figure for the card read again on the board of its second cast (`impact.cast_again`), each
figure not 0 its own part of the card family "second cast", status QUICK PASS.
Unsized, 0 with a word (all three boards): `cast_turn.MAYHEM`, `cast_turn.DISTURB`,
`families.NOTHING_AGAIN` ("no family's number reads the card"), `cast_turn.NO_COST` (the
keyword's cost row is missing from `card_alt_costs`).

Notation: a card of mana value m (`impact.printed_value`), its second cast's mana value c
(below), a board B with arrival A (`Board.arrival`) and reaches R. A gives, for the card's class,
own turns t with share s_t among the games that reach t (`A.turns(m, R, cls)`).

    the second cast's turn   u(t) = max(t + 1, A.first(c))          (A.first(c) = max(1, ceil(c)))
    the second cast's shares  s'_u = sum of s_t over the t with u(t) = u, for u < len(R), R[u] > 0
    Again.first(m)            = max(A.first(m) + 1, A.first(c))
    Again.sweep_turn(f, d)    = A.sweep_turn(max(f + 1, A.first(c)), d)
    B' = cast_again(B, c)     = B with arrival Again(first_cast=A, cost=c, rows=A.rows)
    for each family F with a card-level read (FAMILIES' `read`, and the creature body's
    `_presence_read`):  part "second cast (<kind>): <F's label>: <F's part>" = F.read(card, B', deck)
    figure by figure, kept where not 0, in F's own unit; status QUICK (an INFO part keeps its own).

So a figure on B' is per seen copy, holds the first cast's chance (the second is conditional on
it: a share s'_u is the first cast's share, the games that reach u counted by the family as on
B), and counts the game's turns left from u. The parts are never added to the first cast's
figure or to each other. A body's presence is limited's total on every board
(`body_presence.read_on`, "carried total"): on a second cast's board it carries LIMITED's second
cast (`read_on` returns `cast_again(measured_board(), c)` when `board.arrival` is an `Again`).

The second cast's mana value c, by kind (`cast_turn.SECOND_CAST_COSTS`; the cost text is
`ConceptTree.card_alt_costs`, rendered from phase's typed cost by `cost_text.keyword_alt_costs`,
its mana symbols summed by `cast_turn._cost_value` as `miracle_cost` does, X as nothing):

| kind | c | what else it asks (NOT priced, disclosed) |
|---|---|---|
| flashback, escape, harmonize | the keyword's own cost | escape: cards exiled; flashback: life, a sacrifice or creatures tapped where printed (Group Project, c = 0); harmonize: up to one creature tapped (lowers the cost: read at full) |
| jump-start, retrace | m | a card discarded; a land card discarded |
| warp | m (cast from exile after the warped turn) | life where printed (Timeline Culler) |
| buyback | m + the buyback cost (the first cast must pay buyback for the card to return) | none; the FIRST cast is still read at m (BEFORE 11) |
| rebound, paradigm | 0 | rebound: only if cast from your hand (the counted cast is) |
| mayhem, disturb | read as nothing, with the word | G275 |

| input | what | function | file / key | status L / B / C |
|---|---|---|---|---|
| s_t | the first cast's arrival | `Board.arrival.turns` | `data/arrival.json` | as the family reads it |
| c | the second cast's mana value | `cast_turn.second_cast` | the tree's `card_alt_costs` | read |
| u(t) | the turn after, or the cost's | `impact.Again` | none | STATED (decision 83) |
| F's figure | the family's own inputs | F.read | F's own | F's own statuses, the part QUICK |

No number is typed: the new code's numeric literals are 0 and 1
(`test_the_code_holds_no_input_number_of_its_own`).

### The rules (from rules-lookup)

- 702.34a flashback: "Flashback appears on some instants and sorceries."
- 702.138a escape: "Escape represents a static ability that functions while the card with escape is in a
  player's graveyard."
- 702.133a jump-start: "Jump-start appears on some instants and sorceries."
- 702.81a retrace: "Retrace is a static ability that functions while the card with retrace is in a
  player's graveyard."
- 702.180a harmonize: "Harmonize represents three static abilities: ..."
- 702.187a/b mayhem: "Mayhem is a static ability that functions while the card with mayhem is in a
  player's graveyard." / "'Mayhem [cost]' means 'As long as you discarded this card this turn,
  you may cast it from your graveyard by paying [cost] rather than paying its mana cost.'"
- 702.88a rebound: "Rebound appears on some instants and sorceries." (its meaning: "If this spell
  was cast from your hand, ... at the beginning of your next upkeep, you may cast this card from
  exile without paying its mana cost")
- 702.192a paradigm: "Paradigm represents two spell abilities, one of which creates a delayed
  triggered ability."
- 702.185a warp: "Warp represents two static abilities that function while the card with warp is on
  the stack, one of which may create a delayed triggered ability." ("Its owner may cast this card
  after the current turn has ended for as long as it remains exiled")
- 702.146a disturb: "Disturb is an ability found on the front face of some double-faced cards", and
  712.6b (cast transformed: "the resulting spell will have its back face up and have only the
  characteristics of its back face. Its mana value is calculated using the mana cost of its front
  face.")
- 702.27a buyback: "Buyback appears on some instants and sorceries." ("If the buyback cost was paid,
  put this spell into its owner's hand")
- 118.9 alternative costs (left out).

The full outputs are in the plan's `rules.txt`.

### Built from the shared reads, extended, never cloned

The board's arrival (every read of a cast turn goes through it: `Again` is an `Arrival`);
`card_alt_costs` as `miracle_cost` reads it; `body_presence.read_on`.

### The registry and the coverage words

The card family "second cast" (`families._second_cast` its row: face, keyword, value, status, word;
`_second_cast_read` the parts); `ability_classes._second_cast_keyword`; the words `MAYHEM`,
`DISTURB`, `NOTHING_AGAIN`, `NO_COST`.

### The census

PREDICTED on the planner's scratch copy of f49e93e5a + batch 0: only "second cast" moves, 201
cards on each board (158 with a part: flashback 83, warp 26, escape 18, harmonize 9, jump-start 7,
paradigm 5, rebound 5, retrace 3, buyback 2; 43 read as nothing: no family 24, disturb 11, mayhem
8). MEASURED on main `2cbd42dc2` (mill merged since): brawl 350 cells, commander 350, limited 356,
201 cards each, no other family moves; 159 cards with a part (flashback 84), 42 read as nothing
(no family 23): three cards (Random Encounter, Inspiration from Beyond, Wreck and Rebuild) gain
a "mill: yours" part from the mill family that merged after the plan. Coverage, PREDICTED (the
gate confirms): nonland covered 5,284 (54.278%) -> about 5,407 (55.377%), +123 cards, +1.099
points of nonland play weight; lands 490 unchanged; none lost: those figures are on the plan's
base (5,284 / 54.278% is batch 0 before its review, not main's). On `2cbd42dc2` the reviewer's
per-card classes give +124 cards (Random Encounter covered through mill), +1.100 points, none
lost; the gate gives the totals.

### The hand examples

`hand.py` (never the new code); FIRST is the family's own first-cast figure, SECOND the hand
value (the code equals it to six places, but for Sever the Bloodline on limited and Brawl, where
the removal number is not linear in the arrival table).

| card (boards L/B/C) | part | FIRST | SECOND |
|---|---|---|---|
| Think Twice | draw yours | 0.743 / 0.583 / 0.650 | 0.644899 / 0.499803 / 0.588499 |
| Faithless Looting | draw yours | 0.371 / 0.308 / 0.345 | 0.320919 / 0.263359 / 0.311863 |
| Sever the Bloodline | removal theirs | 0.684 / 0.474 / 0.878 | 0.534422 / 0.348475 / 0.763188 |
| Chemister's Insight | draw yours | 1.402 / 0.994 / 1.169 | 1.170649 / 0.822043 / 1.040555 |
| Woe Strider | presence (all three) | 10.280 | 8.056380 |
| Ephemerate | blinks | 0.781 / 0.648 / 0.727 | 0.675654 / 0.554494 / 0.656583 |
| Whispers of the Muse | draw yours | 0.742 / 0.616 / 0.691 | 0.627912 / 0.492601 / 0.619830 |
| Haliya, Guided by Light | presence (all three) | 10.280 | 8.412211 |

### BEFORE ANYTHING READS THIS NUMBER

1. HIGH: graveyard hate, the mana spent elsewhere that turn, and the game ending are not read: a
   second cast is taken on the first turn its cost allows after the first.
2. HIGH for a permanent (escape, warp): its card must leave the battlefield before an escape; the
   turn after its cast is read. Warp's counted first cast stands for the warped one, whose stay
   is a single turn in truth: the second full stay is above the card's worth. The size, on
   limited: an escape creature's second stay read from the turn after its first cast is about
   50% above a recast after the first copy has left (Woe Strider 8.06 against 5.29).
3. UNDER: a repeatable kind is read as ONE second cast: LOW for escape, retrace and buyback
   (G275.3); LARGE for paradigm (CR 702.192a: a free copy at the beginning of each of your
   precombat main phases for the rest of the game: five played cards; the coordinator's G290
   keeps the single read, inside decision 83's wording, and files the rest: backlog).
4. LOW: harmonize's cost is read in full (a tapped creature lowers it).
5. NOT PRICED: the extra a second cast gives up (escape's exiled cards, jump-start's discarded
   card, retrace's land, flashback's life or sacrifice where printed).
6. THE SAME ARMS AS THE FIRST: "unless it escaped" (Uro, Kroxa, Phlage: the escaped titan's stay
   is unread and its sacrifice read again) and "if this spell was cast from a graveyard" (Plunder
   the Trollshaws, Secrets of the Key, Twinned Vision, Increasing Devotion, Ruthless Negotiation)
   are read on the second cast as G70 and G71 read the first.
7. The removal number is not linear in the arrival table on limited and Brawl (about 1%).
8. Six cards' keyword is a unit phase built (Constant Mists, Fantastic Elasticity, Galvanic
   Iteration, Rite of Harmony, Surge of Acclaim, Wreck and Rebuild): their part is in the
   readout, their row's class is the unit's own.
9. Double counting: a disturb card's back face is already read in its own figures (once, "it
   transforms first": Luminous Phantom's life trigger 0.95 on limited): hence G275. A flashback's
   printed life payment is read today by the life family as the card's own, on the first cast
   (Deep Analysis -2.21 life on limited), and again on the second. The graveyard family reads no
   second cast as a card moved (no link on the keyword), and the cost family no flashback as mana
   saved: no unit keeps a second cast twice.
10. The trick number (a one-turn boost cast as an instant) does not read the arrival on limited:
    its second cast equals its first (Prey's Vengeance 0.182 kept, about 15% over); Brawl and
    Commander move.
11. Buyback: CR 702.27a makes the FIRST cast pay m + the buyback cost; the code reads the second
    at the first turn m + b allows, one turn early at the least (Whispers of the Muse: 6, not 7),
    and the first at m: a LOW over-read (two cards, play weight 0).
12. UNDER: an "escapes with" counter (CR 702.138c) is not read on the second cast: the escaped
    body is bigger (Woe Strider, Phoenix of Ash; Chainweb Aracnir's enter damage is its power: 1
    read, 4 in truth).
13. X: a keyword cost's X is read as nothing for c while the figures read the first cast's X
    (Devil's Play, Zenith Festival, Nature's Rhythm): the second cast is timed early.

### Odd offers, as the coordinator decided them (G275, each (a))

Mayhem read nothing (CR 702.187b: a card cast and resolved is not discarded); disturb read
nothing (CR 712.6b: another object, already read once); repeatable kinds read once; warp as
written; the arms as the first cast; the extra costs not priced; a row whose second cast reads
nothing is Z with `NOTHING_AGAIN`.

### Left out

Alternative costs (CR 118.9), Foretell, Dash, another card given flashback (Snapcaster Mage), the
extra costs of a second cast, the repeats.

## Merged (2026-12-19)

- The merge gate on `b80f45d5a` (on main `c90bbf260`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): need pages (Commander board): 0 in order, 0 in values, 638 needs on one side only; need pages (Historic Brawl board): 0 in order, 0 in values, 380 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: gained 10
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 18524; boost 10806, draw 8008, protection 2348; loose or errored: 0
  - LINK VALUES: cards differing 47; draw 47; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1608; boosts 464 cards, 2123 cells (changed status 29, changed word 461, gained a figure 392, moved 28); card draw 631 cards, 1418 cells (changed word 223, gained a figure 440, moved 1); mana 5 cards, 0 cells (changed word 5); protection 72 cards, 678 cells (changed status 2, changed word 72, gained a figure 56, moved 2); second cast 453 cards, 2075 cells (changed word 107, gained a figure 346); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 638; pages changed in order 0; per-card values changed 0; commanders' need lists differ True
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 380; pages changed in order 0; per-card values changed 0; commanders' need lists differ True
  - source stamp: equal (7c99a76cbecc)
- CI's checks (run the way CI sees the machine): 9 suites done, 22603 tests passed (19125, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 51.1% (5,694), the land drop 0.3% (30), partly 40.7% (4,538), unread 7.9% (880), other 0.0% (0)
  - nonland, play-weighted: covered 57.3%, the land drop 1.7%, partly 33.9%, unread 7.1%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 66.7% (484), partly 28.2% (205), unread 3.7% (27), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 83.8%, partly 12.8%, unread 2.1%, other 0.0%
  - nonland: 285 cards changed class (2.72% of play weight); covered +268 (2.61%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- Merged as ONE STACK of three batches (the one condition value, second casts, an opponent's cards lost) on one gate: the gate's coverage and verdict figures are the stack's, not this batch's alone. The verdict's 'needs on one side only' is a renamed key (a need's key holds its Board, which gained the field hand_land_share): every need page and every commander's need list is equal (impact/quick-pass/stack/needs_equal.py, output needs_equal-b80f45d5a.txt), and the scoring run N219 against N218 changed 0 swaps on every set.
