## Amendment, 2026-12-16: the counterspell number lifted

The counter number's slice C2 (the design
`~/mtg/tuner-work/cause-graph/drafts/design-counter-and-arrivals-numbers.md`, A2.1, A2.1b,
A2.1d, A6's C2; the owner's decisions 4, 5, 13, 14 and 16 of 2026-12-16): on Brawl and
Commander, `counter_impact.spells_stopped` reads limited's read LIFTED by a model's ratio,
for the groups the model fits. Read by nothing: no lane, existing number, need page or swap
moves, and it is not scored. Limited is unchanged, bit for bit.

### The model (`counter_impact.model_casts`, `lift`)

The design's A2.1 recursion, per own turn t over the curve's own seen copies: the copies held
`H(t) = max(0, H(t-1) - C_opp(t-1) - C_own(t)) . R(t)/R(t-1) + a(t)` (`H(0) = 0`), cast on
the opponents' turns after it with `q(t) = s(t) . (1 - (1 - pi(t) . u(t))^n)`, `C_opp(t) =
H(t) . q(t)`. `a` is the curve's own inflow (a card's `by_card`, a cell's `inflow_by_mv`, the
pooled curve's every cell by seen copies); `s`, `pi`, `u` the group's `by_own_turn` row (12 =
12+, HARD's missing turn 1 reads turn 2's; on the lifted boards each CARRIED from limited, `pi`
a how-often figure carried by the owner's decision 4 over decision 14); `n` is `Board.opponents`; `R` the board's
`reaches`, none past its table (the reading that reproduces the C1 builder's known answer
exactly). On the lifted board the own-turn casts in the recursion are limited's times
`R_B(t)/R_L(t)`. `lift = Σ C_opp(B) / Σ C_opp(limited)`, same inflow and pieces: the model's
level is never read.

### The known answer (`model_known_answer`; limited, one opponent, limited's reaches)

Pooled by group over its (group, mana value) cells, each by seen copies, against the
measured pooled opponent-turn casts; the file's tolerance is ±10% (`meta.lift_tolerance`):

| group | rebuilt | measured | ratio | lifted |
|---|---|---|---|---|
| HARD (without mv 4) | 0.6099 | 0.5990 | +1.8% | yes |
| NARROWED | 0.6650 | 0.6260 | +6.2% | yes |
| SOFT | 0.6665 | 0.6244 | +6.7% | yes |
| MODAL (without mv 6) | 0.5234 | 0.5362 | −2.4% | yes |
| PERMANENT | 0.3585 | 0.2849 | +25.8% | no |

A cell is left out where every card of it is a not-lifted one (below):
`data/counter_lift.json`, written by
`~/mtg/tuner-work/cause-graph/impact/counter-number-c2/counter_lift.py` from the inputs file,
the C1 export's cards and `cost_features.py`'s card reads (each named with its sha256),
digest pinned: MODAL mv 6 (Artistic Refusal, convoke; with it −12.1%) and HARD mv 4 (Brush
Off, Out of Air, a cost reduction of their own; with it +1.0%, C1's figure). The faces fix
moved NARROWED from the design's +5.6% (0.6541 / 0.6195) to +6.2%.

### The lift (`lifted_casts`, `link_parts`)

On a board the inputs file does not mark measured:

- opponent-turn casts: limited's curve's, times `lift`; own-turn casts: limited's, times
  `R_B(t)/R_L(t)` (stated); both scaled down together where their sum passes `1 -
  never_castable` (marked "capped: never castable");
- MEASURED = the lifted opponent-turn casts times the group's measured stop share;
  INFERRED = the lifted opponent-turn casts times the inferred share plus the lifted
  own-turn casts times the own-turn share; the parts kept apart as on limited;
- the one condition value as on limited (a carried curve only);
- status STATED (`LIFTED_STATUS`: the owner's decision 4, "marked stated"; the design's
  A2.1, the worst input the opposing mix `pi`), marked "lifted: model off by X on limited",
  X the group's known answer above;
- its inputs: Commander's own the reaches `R` (engine runs: precons, a weak pilot) and `n`
  (stated); CARRIED from limited `s`, `pi` (how often an opponent's turn offers a target: a
  how-often figure, carried by decision 4 over decision 14), `u`, the inflow `a` and the
  stop shares (the carried worth); STATED limited's own-turn casts rescaled by `R_B/R_L`;
- beside each lifted part its LOWER END (`Part.lower_end`, INFO; the owner's decision 26):
  the same part read with `n` = 1 on the board's own timing, never added, never counted by
  coverage; the readout shows it beside the figure as "measured lower end" / "inferred
  lower end" where it differs (on Brawl, one opponent, it is the figure).

Not lifted, 0 with a word of its own (the design's A2.1d; the owner's decision 13). A2.1d
read these as limited's curve carried unchanged ("carried: not rebuilt"); decisions 13 and 14
replace that: a borrowed figure known wrong is unsized.

- PERMANENT: "unsized: not lifted: a counter on a permanent (A2.1d)";
- a card whose first castable turn is not its mana value: "unsized: not lifted: its first
  castable turn is not its mana value". `cast_turn.cost_feature` (new) reads it by
  structure: a keyword that pays the cost by other means (`costs.SELF_PAYING_KEYWORDS`:
  convoke, CR 702.51a; delve, 702.66a; improvise, affinity, emerge), a card-root alternative
  cost (phase's `casting_options` `AlternativeCost`, CR 118.9: Force of Will, Daze, Flare of
  Denial, Force of Negation), a keyword alternative cost of fewer mana than its mana value
  (`card_alt_costs`: foretell, CR 702.143a; web-slinging; suspend, a special action, CR
  116.2f), or a cost reduction of its own (`commander_cost.read_self_discount`, priced or
  not: Mystical Dispute, Out of Air, Brush Off). A dearer alternative cost (Counterflux's
  overload) is none.

Ward, "becomes the target" and "can't be countered" stay protection (decisions 5, 16). The
word "unsized: lifted boards wait on slice C2" is gone. The coverage registry's `why` now
sees the card (`Family.why(card, link, board)`; the cost feature is the card's); its input
for a lifted part is `stated` (`COUNTER_INPUT`).

### Does the model assume three independent opponents? (the coordinator's G194)

The game's end does not enter per opponent: the reaches `R(t)` are the board's own, applied
once a round to the whole table, so the fault G194 found in `1-(1-H)^3` (one game ends for
all three at once) is not made here. But `q(t)`'s `1 - (1 - pi . u)^n` does treat the round's
`n` opponent turns as independent trials, each offering an admitted spell and a use with
limited's per-turn `pi` and `u`; that is a per-opponent independence (listed below as an
odd offer).

### The hand values (`counter-number-c2/hand_lift.py`, `hand-lift.txt`, no repo code)

| card | limited | Brawl | Commander |
|---|---|---|---|
| Counterspell (HARD, own) | 0.4609 + 0.1468 | 0.4664 + 0.1491 (λ 1.0120) | 0.6020 + 0.1918 (λ 1.3061) |
| Essence Scatter (NARROWED, own) | 0.6579 + 0.0290 | 0.6684 + 0.0296 (λ 1.0159) | 0.8906 + 0.0385 (λ 1.3537) |
| Mana Leak (SOFT, mv 2 cell) | 0.4921 + 0.1000 | 0.4974 + 0.1018 (λ 1.0109) | 0.6344 + 0.1273 (λ 1.2893) |

(measured + inferred; stated 0 on every board.) Counterspell's Commander recursion, step by
step: turn 2, `a` 0.45223, `q` = 0.4611 × (1 − (1 − 0.7069 × 0.3591)^3) = 0.26953, `C_opp`
0.12189; turn 3, held 0.32917 × 0.999 + 0.06231 = 0.39115, `q` 0.35581, `C_opp` 0.13918;
Σ C_opp 0.853987 against limited's 0.653825. The design's A4 read Counterspell's lift on its
cell's inflow (1.3015, 0.600 + 0.192); the code reads the card's own inflow, as A4 said the
script would.

### The census (`counter-number-c2/census-compare.txt`; main `0b8c6942` against this branch)

780 cards with a countering link; LIMITED differs on 0 cards in any field. Brawl and
Commander: 258 cards sized (121 played; 0.0197 of play weight; HARD 44, MODAL 33, SOFT 34,
NARROWED 10 played), all stated; none sized on main. Not lifted, played: 13 cost-feature
cards (Daze, Flare of Denial, Mystical Dispute, Saw It Coming, Metallic Rebuke, Spectral
Denial, Wizard's Retort, Brush Off, Out of Air, Ice Out, Artistic Refusal, Ertai's Scorn,
Force of Will) and 12 PERMANENT ones (Ertai Resurrected, Wesley Crusher, Fear of Impostors …).
Commander / limited measured: 1.261 to 1.475, median 1.327. The cap binds on Commander for 19
cards (11 played; MODAL's heavy own-turn casters and Mana Drain), never on Brawl.

### The proof

`test_links_counter_lift.py`: the known answer by group (each inside ±10%, and its figures
pinned), PERMANENT outside it, the left-out cells (Artistic Refusal; Brush Off, Out of Air)
and their cost features, the data file's digest; the hand values above on Brawl and
Commander; Hope-Ender Coatl, Daze, Flare of Denial, Saw It Coming and Mystical Dispute
unsized on the lifted boards with their words and sized on limited; Counterspell,
Counterflux and Mana Leak with no cost feature; ward (Tolarian Terror) still protection;
the cap (mechanics). Nineteen mutations, each failing its test
(`counter-number-c2/mutations.txt`). The census: limited unchanged on all 780 cards. The
quick comparison against the baseline `8496d25e` (main `0b8c6942`;
`counter-number-c2/quick-verdict.txt`): nothing the tuner reads moves (a quick dump: no
merge proof; the full dump at the merge gate is still owed) (numbers, card basics,
link facts, lanes, need pages). Coverage (`counter-number-c2/coverage-summary.txt`,
`coverage-entering.txt`; a full `--noneeds` dump of this branch against the baseline):
played nonland covered 35.6% of cards and 41.8% of play weight before, 36.2% and 43.3%
after; 75 cards enter covered (1.60% of play weight; Counterspell, Three Steps Ahead, Mana
Leak, Strix Serenade, Spell Pierce …) and one enters "covered (the land drop)" (Jwari
Disruption), 15 move from unread to partly (Pact of Negation, Flusterstorm …), none leaves. Both whole
suites under an empty HOME and cache: mtg-utils 17,389 passed, 973 skipped; deck-forge 3,023
passed. Lint, format and `ty` pass. The standing checks: `counter-number-c2/standing-checks-*.txt`.

### BEFORE ANYTHING READS THIS NUMBER

1. On Brawl and Commander it is limited's read lifted by a model's ratio, STATED: the
   opposing mix (`pi`), the opponents a round, whether they can pay an "unless", and
   limited's own-turn casts rescaled by the reaches are stated; `u` is a floor; `s`, `pi`,
   `u` and the inflow are limited's. It reads above limited by design. `pi`, how often an
   opponent's turn offers a target, is a how-often figure carried from limited (the owner's
   decision 4 takes it so, over decision 14); the reaches are Commander's own engine runs
   (precons, a weak pilot).
2. The model's level is off on limited by +1.8% (HARD), +6.2% (NARROWED), +6.7% (SOFT),
   −2.4% (MODAL); whether its lift is right cannot be tested on limited (one opponent).
   The level error divides out of λ; what is left, the error in the lift itself, is
   untested.
3. The round's opponent turns are treated as independent trials (above). Sized: with the
   round's opponents fully correlated (n = 1) Counterspell reads 0.506 + 0.171 on Commander
   against the built 0.602 + 0.192; a holder's choice among three chances is not three
   independent trials. The owner's decision 26 keeps n = 3, stated, with that n = 1 reading
   beside each lifted part as its lower end (INFO), and puts "the share of opposing spells
   worth countering in multiplayer" on the measurement list.
4. PERMANENT and cost-feature cards read 0 there (not covered), though more opponents' turns
   would raise them.
5. The cap binds for 19 cards on Commander: their casts there are `1 - never_castable`.
6. MEASURED and INFERRED are separate parts; the inferred stops were never seen.
7. Everything C1's "BEFORE ANYTHING READS THIS NUMBER" says of the limited read holds for
   the lifted one (the curve "as its decks cast it", the group's stop shares, narrowed arms
   unsized until C4, the C3 readings).

### Odd offers (each with both readings; none decided here)

1. The status of a lifted part. Built: STATED (the owner's decision 4, "marked stated"; the
   design's A2.1 and A6, input `stated`). The other reading, the brief's "marked CARRIED":
   the parts would read `carried` and the coverage input `carried`; the values do not move.
2. The per-opponent independence of `1 - (1 - pi . u)^n`. Built: as the design writes it
   (Counterspell 0.6020 on Commander, λ 1.3061). The other reading, one opponent turn a
   round (`n` = 1, the reaches alone): Counterspell 0.5055 (λ 1.0969), Essence Scatter
   0.7264, Mana Leak 0.5259 (`counter-number-c2/n1-reading.txt`).
3. A cost reduction of its own as a cost feature. Built: yes (the design's "a card whose
   first castable turn is not its mana value"; its examples name convoke, delve and
   pitches only): Mystical Dispute, Brush Off, Out of Air, Ice Out, Wizard's Retort,
   Ertai's Scorn, Spectral Denial are unsized on the lifted boards, and HARD's known answer
   leaves mv 4 out (+1.8%). The other reading: they are lifted, HARD's known answer is
   +1.0% over every cell. Three Steps Ahead (spree, CR 702.172a: the counter mode's {1}{U}
   is an additional cost) is first castable for its counter at 3 mana, mana value 1, and is
   lifted as built (λ −4.4% with its inflow moved two turns); it goes with this offer's
   answer. ANSWERED (the coordinator's G198): a plain cost reduction is lifted at its
   printed cost; a spree card reads its counter mode's whole cost (the fix round, below).
4. PERMANENT's flash-trigger cards. The pooled curve the limited read uses is those six
   cards', while the inflow and the pieces `s`, `pi`, `u` pool every delivery (A2.5); on
   that mix the model reads −3.9% (0.4919 / 0.5119), a figure of no one population. Built:
   not lifted, as A2.1d decides. The other reading: lift the flash-trigger cards once the
   run's pieces are split by delivery.
5. The cap. Built: both terms scaled down together. The other reading: the own-turn casts
   kept and only the opponent-turn casts cut (the measured part lower for the 19 capped
   cards).

### The fix round (after the independent review, `drafts/review-counter-number-c2.md`)

1. THE LOWER END (the owner's decision 26). `link_parts` reads each lifted part a second time
   with `n` = 1 (`lifted_casts(..., opponents=1)`, the board's own reaches and cap) and
   carries it as `Part.lower_end`, INFO: never a part of the number, never added, `None`
   where nothing is lifted (limited). The registry's counter read (`families._counter_read`)
   gives it as a figure apart, "measured lower end" / "inferred lower end", with the word
   `LOWER_END_INFO`, where it differs from the figure; the coverage row's value is the
   figure's alone; the readout's legend says what it is. Counterspell on Commander:
   0.601981 + 0.191775, lower end 0.505545 + 0.170798; Essence Scatter 0.890602 + 0.038530,
   lower end 0.726379 + 0.032620 (`counter-number-c2/fix-round/hand_fix.py`,
   `hand-fix.txt`, no repo code). Over the 258 sized cards the lower end is 0.714 (Temur
   Charm) to 0.862 (Cryptic Command) of the figure, median 0.829; on Brawl it is the figure.
2. SPREE (G198). The cast-turn read gives the counter mode's whole cost by structure:
   `cast_turn.mode_cost` reads the face's `card_modal_mode_costs` (spree, CR 702.172a;
   tiered, 702.183a) at the link's mode, shared with the tiered sweep's read. On Brawl and
   Commander `counter_impact.lift_curve` reads, for a counter whose whole cost
   (`counter_cost`) is above its face's mana value, its group's `inflow_by_mv` and never
   castable share at the whole cost in place of its own (marked "lifted at its counter
   mode's whole cost, its group's inflow there: N"), its casts still its own; where its
   group has no supported cell there it is `NOT_LIFTED_COST`. Built so, not as a cost
   feature, because the tree gives the cost: the copies become castable as a counter at the
   whole cost, which is what the inflow is. Three Steps Ahead (whole cost 3): Brawl 0.324444
   + 0.124606 to 0.323749 + 0.124461, Commander 0.435400 + 0.164932 to 0.435933 + 0.162764
   (λ 1.357741 to 1.402506: MODAL's inflow at 3 gathers the opening hand's copies at turn 3,
   where the reviewer's two-turn shift moved every copy); limited 0.320680 + 0.121071
   unchanged. The only other played spree or tiered counter: Phantom Interference (whole
   cost 2), Commander 0.477749 + 0.148611 to 0.477595 + 0.148546.
3. NOT BUILT, the owner's to place: G198 also lifts a plain cost REDUCTION at its printed
   cost, but this round's census was bounded to the spree cards, so `cost_feature` still
   unsizes the seven played reduction cards and HARD's known answer still leaves mv 4 out.
   G198's reading, measured on a probe copy with the reduction arm removed
   (`fix-round/reductions-lifted.txt`), moves ten cards, limited none: on Commander
   Mystical Dispute 0.6266 + 0.1285, Spectral Denial 0.5853 + 0.1482, Wizard's Retort
   0.5690 + 0.2039, Brush Off 0.5417 + 0.2270, Out of Air 0.5737 + 0.1746, Ice Out 0.5953 +
   0.2086, Ertai's Scorn 0.5911 + 0.2055; the data file `counter_lift.json` would be
   regenerated (HARD +1.0% over every cell).

The fix round's census (`fix-round/census-compare-fix.txt`, the first builder's census with
the lower ends): LIMITED differs from main `0b8c6942` on 0 of 780 cards; Brawl and Commander
differ from the slice's head `f2f10529` on 2, Three Steps Ahead and Phantom Interference. Its
tests: the lower end on Counterspell and Essence Scatter through `spells_stopped` (below the
figure on Commander, the figure on Brawl, none on limited), the readout's lower-end parts
and the coverage row's value, Three Steps Ahead at its whole cost on Brawl and Commander and
unchanged on limited. Six mutations, each failing its test (`fix-round/mutations.txt`).

### Merged (2026-12-16)

- The owner's decisions built: counterspells are lifted to Brawl and Commander for the
  kinds the model fits (4); the lift keeps the board's opponents as independent, marked
  stated, with the one-opponent reading shown beside it as the lower end (26: Counterspell
  on Commander 0.602 measured, lower end 0.506); counters on permanents and cost-feature
  cards stay unsized with their words (13).
- The independent review (`drafts/review-counter-number-c2.md`), by a reviewer who did not
  write the slice: four hand values equal the code's to six places; lambda rebuilt
  (0.853987 / 0.653825 = 1.306); MERGE AFTER TEXT FIXES with one finding (a spree card
  lifted at its base cost), fixed with the lower end by a third agent and verified by the
  reviewer: MERGE (Three Steps Ahead reads its counter mode's whole cost from the tree).
- The merge gate on `aebf05f8` (on main `3e3c2242`): the whole pool compared with main's
  baseline: no number the tuner reads, link fact, lane or need page moved on any of 35,447
  cards (no scoring run); the source stamp equal; CI's checks passed.
- Coverage (`proof-kit coverage --summary --against` main's baseline, the rows made with
  this slice's own kit): played nonland by a number 39.1% -> 40.7% of play weight (81 cards
  enter, 1.62%: Counterspell, Mana Leak, Strix Serenade, Spell Pierce, Three Steps Ahead,
  Mystic Confluence; none leave); the covered cards' stated input 23.7% -> 25.3%.
- On the measurement list (the owner's decision 26): the share of opposing spells worth
  countering in multiplayer. Backlog: counterspells with a cost reduction (10 cards, their
  own slice); Pact of Negation reads HARD's pool.
- Nothing reads `spells_stopped` but the coverage row and the readout.

