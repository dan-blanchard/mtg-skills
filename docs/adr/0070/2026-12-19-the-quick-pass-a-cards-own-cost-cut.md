## Amendment, 2026-12-19: the quick pass: a card's own cost cut

Batch Q5c. A cut of the card's own spell's cost that the curve cap does not price
(G259: not the curve cap's; G310: Q5a's no-value line withdrawn) reads the mana its one cast
saves, QUICK PASS, in the cost family's `own_arrival` part, never added to `yours` (the cut of
other spells). The saving happens once, on the card's one cast. All counts below are
PREDICTED on the base `650894bb6` (census `slice-kit census 650894bb6 <head> --played`,
saved as `impact/quick-pass/q5c/build-census.txt`); the gate confirms them.

### The owner's decisions it builds

13 (a figure is used only for the kind it was measured on), 74 and 75 (the quick pass),
78 (1) (paid another way: N8), 80 (the one condition value), 81 (counts the board carries),
88; the coordinator's G259, G291 (the OUT kinds), G296, G310, G315 and G332.

### G332: a condition on an opponent's ACTION is an opponent's state

"A player attacked you during their last turn" (Avenge) is an opponent's action, so it is an
opponent's-state condition and is NOT read at the condition value, as with Hagra Mauling,
Red Alert! and Heroic Return (G315.3: the four sit on an opponent's state). The shared read
`reads._leaf_reads` now adds `COND_OPPONENT` for the tags in `_OPPONENT_ACTION_TAGS` (the one
tag `AnyPlayerAttackedYouLastTurn`, when not negated). The read serves every quick-pass
family (boosts, protection, mana, rituals), so a card of any family whose condition is that
tag moves with it; on the played pool only the cost family moved (census below). No other tag
was judged the same kind and none was added.

### The facts (`CostLink`)

Three fields, set on the card's own ModifyCost static only: `condition_leaf` (the typed
condition's tag), `condition_reads` (`reads.condition_reads`: what the condition reads, the
opponent's state among them) and `board_count` (`mana._counts(qty, bare=True)`, the count the
shared board read answers).

### The rules

| rule | what it says here |
|---|---|
| 601.2f | the total cost is the mana cost or alternative cost, plus increases, minus all cost reductions; it applies to an alternative cost too |
| 118.7a | a reduction by generic mana affects only the generic component |
| 118.7b | a reduction by coloured or colourless mana the cost does not ask for reduces generic mana by that amount |

The Great Henge's ruling of 2025-10-02: the cut reduces only the generic mana; the coloured
mana must still be paid. (CR text from `rules-lawyer/comprehensive-rules-20260619.txt`
through `rules-lookup`.)

### The formulas

With `g` the generic mana of the printed cost, `s_t` the share of seen copies cast on own turn
`t` (`impact.cast_turns` at the PRINTED mana value), `a` the cut's generic mana, `k` its
coloured symbols, `c` the one condition value (0.7, measured 0.696, table row Q5.3) where held:
FIXED `saved = (min(a, g) + k) x sum(s_t) x c`; BY A COUNT `saved = sum_t s_t x min(a x n_t,
g)`, `n_t = mana_impact.count_on` (table row Q5.6, factor 1). Every sized part is QUICK PASS.
On a SECOND cast `g` and `k` are the second cast's own (fix round 1, below).

### Built from the shared reads, extended, never cloned

`mana._counts` (new keyword `bare`, default off: every caller reads as before),
`reads.condition_reads`, `terms.condition_leaf`, `quick_pass.admits` / `row_for` / `out_word`,
`impact.cast_turns`, `mana_impact.count_on`, `commander_cost.colored_pips`.

### The registry and the coverage words

Rows Q5.3 (a fixed cut held for a condition) and Q5.6 (a cut by a count) of
`data/quick_pass.json`; N8 gains `OWN_CUT_PAID` (a cut for an additional cost
paid: 9 cards, no value, decision 78 (1)). Unsized words (`cost_impact.`): `OWN_CUT_COUNT`
(a count no board read carries), `OWN_CUT_TARGET` (the target's quality), `OWN_CUT_OPPONENT`
(an opponent's state, now Avenge too), `quick_pass.TYPE_MATCH`, `quick_pass.HIGH_THRESHOLD`,
`OWN_CUT_UNTYPED`, `OWN_CUT_SECOND_CAST`; `OWN_CUT_FREE_SECOND` (a second cast with no mana
to cut).

### The census (predicted)

The cost family alone moved: 3 boards x 545 cells, 167 differ, 134 cards, 33 gain a figure
(0 lost); the order, planned on `4db44aff6` with the four opponent-state cards in, counted
38. Coverage on this base: +27 nonland cards, +0.324 points before fix round 1 (the reviewer's
recount); after it +25 nonland cards, +0.309 points, after the second round +26 and +0.319 (PREDICTED: `cov.py rows` / `compare` over
the 134 cards and the six that moved in the round, one covered card, Doctor Doom, lost); the
gate confirms.

THE FIVE cards the order's 38 read that this base does not (`build-five.txt`):
Hagra Mauling, Red Alert!, Heroic Return and Avenge: "its own cost cut for an opponent's
state: unread" (G315.3, G332); and Cactarantula ("if you control a Desert"): its condition now
reads `land_subtype`, so it carries "a type match in the condition: the narrowed share's, a
later row" (`quick_pass.TYPE_MATCH`). The `land_subtype` read arrived with the batch Q3 commit
`650894bb6` (`git log -S land_subtype`), after the order's base.

### The hand examples

Bolt Bend 1.549905 / 1.098807 / 1.292155 (limited / Brawl / Commander), Bone Picker 1.655934,
Discontinuity 1.841924 / 1.213253 / 1.586486, The Great Henge 1.739037 / 1.008470 /
2.526622 (`q5c/hand.py`, `hand.txt`).

### Left out

Every unsized word above with its cards (`q5c/census.tsv`). The second cast: the second-cast
family re-reads every family on its own board, so a card with both a second cast and a read
own cut reads the cut on the second cast's own mana: none when it is cast without paying its
mana cost (rebound, CR 702.88a; an alternative cost, CR 118.9; a cut of nothing saves nothing,
CR 601.2f), else against its own generic mana (CR 118.7a). Only Unnatural Summons holds both a
second cast and a read cut (rebound, free); no played card has both today.

### BEFORE ANYTHING READS THIS NUMBER

1. The cast share is at the PRINTED mana value: a cut that holds also lets the card be cast
   earlier, which no part reads (LOW).
2. "You weren't the starting player" (Surgical Metamorph 0.062%, Phantasmal Extraction) is read
   at the condition value 0.7 against a known share of about a half (HIGH; the share is a
   backlog line). "A creature died" or "a permanent left" this turn, by any player (Bone
   Picker, Dreaded Bat-Cloud, Temporal Intervention), a warped spell and off-turn casts are read
   at the condition value (G336: kept, the kind of morbid, the controller arranges it as often
   as not). A legendary-creature condition (Arwen's Gift, Wrath of the Bloodmane) is read at
   the condition value (HIGH on limited, LOW on Brawl and Commander, where the commander is
   one).
3. Leyline Binding's domain reads the colours among your permanents (stated, LOW in a domain
   deck).
4. A count's mean is capped, not each game's count (`min` of a mean: HIGH by a little where
   the cap binds).
5. Mental Modulation's dropped "during your turn" is a parse gap (backlog).
6. Brass Knuckles' condition ("two or more Equipment attached") is filled by its own copy (a
   token Equipment): the type-match reason does not fit it; unsized, disclosed.
7. Tezzeret, Cruel Captain's refusal is a condition on the TARGET's quality ("if it's an
   artifact creature"), kept out by G336; it is reached today because phase holds the card type
   "artifact" as a subtype (a misparse, backlog).

### Decision 78's two halves

Decision 78 (1) reads "own cost paid another way or cut by a count (... the tuner's curve cap
prices it)". A cost PAID another way is on the no-value list by the decision's words (N8: 9
cards, even though no curve cap prices them: G315.1). A cut BY A COUNT has no value of its own
only where the tuner's curve cap prices it (the decision's own parenthesis; G259, G315): the 8
counted cuts the cap does not price read a figure (row Q5.6). CLAUDE.md's no-value item gets
those words at the merge; the owner is told.

### Fix round 1 (G336, after the review "quick-pass-5c")

- F1: a second cast (`families.SECOND_CAST`, `impact.cast_again`) reads no own cut when it is
  made without paying its mana cost (rebound; `cast_turn.second_cast` carries cost 0) or for
  {0}; a paid second cast reads the cut against the second cast's own generic mana and
  coloured symbols (`SecondCast.pips`, CR 118.7a), never the first cast's. No card holds a
  paid second cast with a read own cut (a script over the whole card data: Unnatural Summons
  is the only card with both); a mechanics test on Bolt Bend stands for it.
- F2: `uncounterable_impact.kept` leaves the cost family's `own_arrival` part out: the saving
  happens at the cast, countered or not (Suspicious Detonation). No other kept part moved.
- F3: Drag to the Underworld joins the hand table (the count's cap binds): the cap's mutation
  now fails.
- F4: a life total kept AT OR BELOW a printed number (The End, Spawn of Mayhem; `reads`
  `COND_LIFE_AT_MOST`) is read as the high threshold, in the shared read, for every family.
- F5: a presence condition on any other subtype of the deck's cards (a Vehicle, an Equipment,
  a Saga, an Aura, a Plan; `COND_OTHER_SUBTYPE`, keyed on the typed filter's subtype property,
  never on a list of names, the creature and land types excluded) is a type match, out for
  every family (Truck Toss). It moved six other played cards, each LOSING a figure (none
  gained): Brass Knuckles, Tezzeret, Cruel Captain, Timber Paladin (boosts, Equipment / artifact
  / Aura), Doctor Doom and Tom Bombadil (protection, Plan / Saga); and F4 moved Spawn of
  Mayhem (boosts). Tezzeret's condition ("if it's an artifact creature") reaches the read as a
  subtype "artifact" in phase's tree.
- F6: Q5.6 is the counted cut's own row (by id, `cost_impact.COUNTED_ROW`).
- F7: the texts: the citation CR 118.7a (and 601.2f); the condition value 0.7; the items above.

### Fix round 1, second round (G341, after the verification "quick-pass-5c")

- The other-subtype mark reads an EITHER-OR filter by its easiest arm, as `_or_reads` reads
  bars (`reads._has_other_subtype`, with `_or_reads` dropping the mark from an Or condition that
  has an arm without it): Doctor Doom ("an artifact creature or a Plan": its own Doombots fill
  the first arm) reads its protection figure again (1.499 on limited, as at `271f4cfcd`) and is
  covered again; Tom Bombadil (Sagas, no either-or) stays refused. Census against `3aee33ac8`
  (played, all families): exactly Doctor Doom moved. The older creature-subtype mark has the same
  blindness and is NOT touched (it would move merged families): 2 played cards hold it out
  (Oura, the Imitator and The Indomitable; `fix2-ctype-count.txt`), a backlog line.
- A mechanics test whose second cast carries two coloured symbols (Bolt Bend with a patched
  `second_cast`) pins the cap's `- pips`: the mutation that drops them fails it.
- Brass Knuckles and Tezzeret, Cruel Captain: the BEFORE list's items 6 and 7.
- Recount by the round 1 script (`predict.py` over the 134 cards): +26 nonland cards, +0.319
  points (was +25, +0.309); Doctor Doom is covered again, nothing is lost.

## Merged (2026-12-19)

- The merge gate on `d6c64296cafa0e3a6401bb65ba0a45da55d4a681` (on main `efcce05de`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 10917; boost 10917, protection 2; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 803; boosts 225 cards, 579 cells (changed status 5, changed word 128, gained a figure 120, lost a figure 24, moved 9); cost changes 255 cards, 183 cells (changed word 255, gained a figure 61); locks 187 cards, 690 cells (changed word 96, gained a figure 91); mana 67 cards, 201 cells (changed status 5, changed word 67, gained a figure 62, moved 5); protection 2 cards, 16 cells (changed word 1, gained a figure 1, lost a figure 1); removal 72 cards, 186 cells (changed status 2, changed word 7, gained a figure 70, lost a figure 1, moved 2); cards whose readout raised: base 4, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (af5c859aef2a)
- CI's checks (run the way CI sees the machine): 9 suites done, 23096 tests passed (19618, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 58.0% (6,461), the land drop 0.3% (33), partly 36.1% (4,020), unread 5.6% (628), other 0.0% (0)
  - nonland, play-weighted: covered 63.5%, the land drop 1.8%, partly 30.1%, unread 4.6%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.3% (503), partly 26.0% (189), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.2%, partly 11.4%, unread 2.1%, other 0.0%
  - nonland: 133 cards changed class (1.58% of play weight); covered +109 (1.24%), -1 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Merged as one of five batches stacked on main efcce05de (own-cost cuts, one-shot mana and sweeps, prowess and the counter verbs, the locks family, counted boosts), reviewed as a stack (review-stack3: VERIFIED after one test fix), gated once on d6c64296c: nothing the tuner reads moved, so no scoring run.
