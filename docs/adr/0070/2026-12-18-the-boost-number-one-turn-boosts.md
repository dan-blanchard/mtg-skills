## Amendment, 2026-12-18: the boost number: one-turn boosts

Slice B4 sizes a one-turn boost of one creature, a fixed-amount instant pump (a combat
trick), from the trick measurement M-T: per seen copy, three events in their own units, never
added (opposing creatures killed, your creatures kept, the opponent's life), STATED. Every
other one-turn boost stays unsized with its word (decision 13). New module
`links/trick_impact.py` (`tricks`, `link_trick`, `trick_row`, `one_turn`, `trick_inputs`).

### The owner's decisions it builds on

31 (one-turn boosts unsized until measured: now measured for these rows only); 13 (the run's
population only: every other one-turn link keeps a word); 14 and 18 with G215 (own timing,
carried worth; no board-own timing mix: the departure is recorded); 25 (the status: stated);
G215 (the user's casts; the bias paragraph's words).

### The facts (BoostLink)

`targets` (the ability's target count, from `reads.effect_target_count` / `effect_targets`;
a variable count, CR 601.2c, reads as two or more), `unit_effects` (the ability's effect
kinds), `key_units` (how many units carry the key effect), `untaps` (the ability untaps).
Set from the shared reads, the same on every link of an ability. They are new on EVERY boost
link: the quick comparison shows 10,806 cards' link facts differ (boost only; no lane, row or
need page reads them: nothing outside `boosts.py` and `trick_impact.py` does).

### The unit and the formula

Per seen copy: limited `x_e = S_row(e)`; Brawl and Commander `x_e = S_row(e) * C_board(card) /
C_limited(card)` (offer 2). `e` is kills (`creatures removed`), kept (`your creatures kept`,
a new unit) or damage (`life points`, the opponent's). No delivered share (the figure is as
played). A card's sized links of one ability read one cast, counted once; abilities add. The
coverage value of a link is the largest of the three parts, never a sum. Inputs
(`data/trick_inputs.json`): `S_row` (per-cast part measured, multi-cast and busy carry stated
and carried), `PER_CAST`, `CARRIED_CASTS` (41 to 56% of casts), `TIMING_MIX`, `CASTS`
(`life_impact.reading` + `uses` over `Board.arrival`, ratio to limited's). Every sized part is
`stated` (decision 25). Marks: `AS_PLAYED`, `KEPT_UNPRICED`, `EITHER`, `POOLED`,
`CONDITIONAL_RIDER`. Bands: R1 3-4 own, 2 / 5-6 / 7+ thin and pooled; R2 groups strike,
evasion, other own, deathtouch pooled; R3 pooled; R4 (sorcery) never.

### The rules (from `rules-lookup`)

514.2 (until-end-of-turn effects end in cleanup); 611.2a (duration as stated); 115.1a
(a spell is targeted by "target"); 115.4; 115.10a (affected is not targeted); 601.2c (a
variable number of targets); 701.26b (untap).

### Built from the shared reads, extended, never cloned

`reads.effect_targets`, `effect_target_count`, `has_variable_target_count`,
`find_owner_wrapper` (the export's per-unit target count, now a link fact);
`life_impact.reading` / `uses` over `Board.arrival` (the casts); `boosts.link_word` (the kind
words kept); the registry's `built` (the other families on the face).

### The inputs file

`data/trick_inputs.json` (7 rows), written by
`~/mtg/tuner-work/cause-graph/impact/boost-number-b4/trick_inputs.py` from the M-T run's
`trick_measure.json`; sha256
`4817013329f59cc8809e3b9e43f30e6b2ceed23e2c752297eafc0fb5e41b848c`, pinned by a test with
three cells checked against the run's JSON.

### The registry and the coverage words

The boost row gains three figures and the unit `your creatures kept`. Words left on unsized
one-turn links: `NOT_A_SPELL`, `WITH_REMOVAL`, `MODAL`, `NOT_ALONE`, `GROUP_PUMP`,
`PROTECTIVE_RIDER`, `UNREAD_AMOUNT`, `KEYWORD_ONLY`, `HASTE_RIDER`, `SORCERY`, `SHRINK`,
`NOT_ONE`, `MULTI_TARGET`, `NO_BAND`, plus the kept `PROTECTION_WORD`, `HASTE_WORD`,
`TOKEN_WORD`.

### The census

Quick census against main `49a38e71d` (after the rebase onto B3; `slice-kit census 49a38e71d
<head> --played --family boost`, `fix-round/census.txt`; the reviewer's `census_boost.txt` gives
the same figures): only `boost` moves, on each board, 1,101 cards (all by word), 126 figure
cells gained (42 cards, three figures each); no other family. Sized: 42 played cards, 0.121% of nonland play weight (R1 11, R2 evasion 12, R2 other 5,
R2 strike 4, R1 3-4 5, R3 5). Unsized by word, e.g.: ability-delivered 692 cards (3.776%),
beside a leave link 83 (0.898%), modal 71, beside another effect 66, pump-all 40 (0.180%).
Coverage figures: `coverage-summary.txt`.

### The hand examples

Giant Growth: limited 0.093017 / 0.201409 / 0.662425; Brawl x1.030157; Commander x1.101440.
Act of Heroism (band 3-4): 0.087841 / 0.182015 / 0.352259. Aim High (R2 other): 0.133476 /
0.277455 / 0.156808. Brute Strength (R2 evasion): 0.096527 / 0.231030 / 0.845866. Defiant
Strike (R3): 0.034871 / -0.006140 / 0.496549. Each within 0.5% in `test_links_trick_impact.py`.

### BEFORE ANYTHING READS THIS NUMBER

1. Every part is STATED: the single-cast figure is carried to copies cast on multi-cast or busy
   turns (41 to 56% of casts); the figure is what a trick does as played less matched quiet
   turns; the control's remaining bias is not one-signed and nothing bounds the trick's own
   choice of fight (G215).
2. It applies to the run's population only (one creature, fixed amount, instant, pure); every
   other one-turn boost reads nothing (the ability-delivered ones, 3.78% of nonland play
   weight, are NOT covered: decision 31, a measurement of their own, M-T2). The one-turn share:
   G218's 4.15% of nonland play weight is the cards holding a one-turn boost link, of which
   3.78% is delivered by an ability; the 5.5% of the build's draft was a wider count (any card
   whose link carries a one-turn word) and is not cited. The new unit, `your creatures kept`,
   is events, never added to creatures removed or to points.
3. Kills are the removal family's unit reported under the boosts; a card with a leave link is
   never sized here, so no kill is read twice. Never add them to the removal figure.
4. Your creatures kept are events; their worth is unread (offer 1). Damage is one opponent's
   life (one combat), nothing lifted for three opponents.
5. R3's kept figure is negative (-0.006 per seen copy, inside its noise; offer 4).
6. Bands and groups: R1's 2, 5-6 and 7+ and R2's deathtouch are thin or empty and read their
   row pooled; the band is the unconditional P+T only.
7. Brawl and Commander carry the per-cast events and limited's timing mix; the casts move by the
   board's arrival as a ratio to limited's (offer 2); an adventure's trick face reads the
   arrival class the shared machinery gives its card. The casts are the all-instant arrival
   rows (limited's mana value 1 casts 0.781 of seen copies; M-T's R1 tricks 0.715, so the rows
   run about 9% high for tricks). The ratio cancels that on limited and assumes tricks move
   between boards as all instants do (stated).
8. The card's figure is `tricks`, never the sum of its links' coverage values.
9. Stolen Vitality (0.0007% of play weight) reads R2 evasion because phase drops its turn
   condition ("if it's your turn, trample; otherwise first strike"); by rule R-a it is R1 3-4,
   so its damage part is about 2.4 times over. A parse gap, closed in the tree in a later slice
   (the backlog). Ashnod's Intervention's (0.0038%) granted return-to-hand trigger is read by
   nothing: the trick part is right and the rider is an unread mark.
10. 14 played cards sized here come from sets outside the measurement's 25 (Ashnod's
    Intervention, Brute Strength, Built to Smash, Evasive Maneuvers, Feral Ferocity,
    Groundswell, Mammoth Growth, Massive Might, Ornamental Courage, Prey's Vengeance, Run Amok,
    Stolen Vitality, Tactical Advantage, Tethermage's Advantage): the same kind of card (a
    one-creature fixed-amount instant pump), which is what decision 13 asks.

### Odd offers, as the coordinator decided them (G218: all five the recommended reading)

1. Kept creatures: events only, mark `KEPT_UNPRICED`; the worth later.
2. Brawl and Commander casts: the per-seen figure times the board's arrival over limited's for
   the same class and mana value.
3. A split card's halves read together, as the run did.
4. R3's negative kept read as measured, not clipped.
5. The number lives in a new module `links/trick_impact.py`, dispatched from `families.py`.

### Left out

Ability-delivered one-turn boosts (activated, triggered, granted), pump-alls, keyword-only
grants, shrinks, X and counted pumps, sorcery pumps (R4), protective and haste riders, modal and
multi-target pumps, fights and bites, a pump beside any other family's link, a cost link included:
Aerial Boost (convoke) and Become Immense (delve) were IN the run (R2, R1) but read 0 here
(`NOT_ALONE`), because the cost family links them now: an under-read; the kept creatures' worth.

### Merged

Left for the coordinator.

## Merged (2026-12-18)

- The merge gate on `ba45c2632` (on main `7061bf22f`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 10806; boost 10806; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 4175; boosts 4175 cards, 1431 cells (changed word 4175, gained a figure 159); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (fc2e495addc2)
- CI's checks (run the way CI sees the machine): 9 suites done, 21568 tests passed (18090, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 40.8% (4,542), the land drop 0.3% (29), partly 49.2% (5,478), unread 9.8% (1,093), other 0.0% (0)
  - nonland, play-weighted: covered 46.1%, the land drop 1.7%, partly 42.6%, unread 9.6%, other 0.0%
  - lands, cards (726): covered 1.2% (9), the land drop 64.7% (470), partly 30.3% (220), unread 3.7% (27), other 0.0% (0)
  - lands, play-weighted: covered 0.9%, the land drop 82.9%, partly 14.0%, unread 2.1%, other 0.0%
  - nonland: 37 cards changed class (0.11% of play weight); covered +35 (0.10%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Built from a work order (`drafts/work-order-boosts-b4.md`) on the re-derived trick measurement (M-T), reviewed
  independently (nine faults: one test gap closed, two one-card readings disclosed above and in the backlog (G219),
  six of text), fixed, verified ("merge").
- REBASED after the hold's level merged (main `7061bf22f`): the Brawl and Commander figures this amendment quotes
  above predate it. The plan's hand script, re-run on the new `arrival.json`
  (`impact/boost-number-b4/hand-after-H/`), gives for Giant Growth (kills / kept / damage) Brawl 0.0772 / 0.1672 /
  0.5498 and Commander 0.0866 / 0.1874 / 0.6164 (0.0958 / 0.2075 / 0.6824 and 0.1025 / 0.2218 / 0.7296 before);
  limited's are unchanged. The tests hold the recomputed values.
