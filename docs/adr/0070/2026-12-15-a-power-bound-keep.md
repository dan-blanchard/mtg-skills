## Amendment, 2026-12-15: a sweep that spares "total power 4 or less" reads what real players lost

Two cards say: "Each player chooses any number of creatures they control with total power 4
or less, then sacrifices all other creatures they control." (Slaughter the Strong {1}{W}{W},
Destined Confrontation {2}{W}{W}; their rulings: the active player chooses first, then each
other player in turn order, knowing the choices before them; the total is checked after
the choice, so two 2/2s or a 1/1 and a 3/3 may be kept; a creature's negative power
subtracts from the total.) The amendment "each player keeps N, the rest go" stopped on
them: phase types the instruction as a `ChooseAndSacrificeRest` with a fixed
`total_power_cap` and no `keeper_constraint`, so the link carried no kept count and both
read as full sweeps (Commander 5.8173 / 2.1111 and 6.1879 / 1.9960 opposing / own
creatures a game). Every card's text below is from `uv run proof-kit card`.

### The owner's decisions (`~/mtg/tuner-work/cause-graph/drafts/rulings-digest.md`)

- 2026-12-14, "THREE DECISIONS OF THE OWNER'S" (3): "Measure first, then build": plan the
  power-by-turn measurement on the 17Lands tables (the plan checked before the run, the
  result re-derived independently), then derive the kept count from it; no stated "keeps
  one each" stand-in.
- 2026-12-15, "TWO MORE DECISIONS OF THE OWNER'S" (1): the tuner reads "Real casts less the
  matched baseline (Recommended)": what real players lost on the real casts of Destined
  Confrontation, corrected the way kill spells are (what is lost on matched turns without
  the card subtracted); limited's table, carried to Commander and Brawl marked carried.
  The measured table of what a player could keep (rules C / B / A) stays as the bracket.

### The rules (`rules-lookup`, the rules file of 2026-06-19)

- 608.2d: "If an effect of a spell or ability offers any choices other than choices
  already made as part of casting the spell, activating the ability, or otherwise putting
  the spell or ability on the stack, the player announces these while applying the
  effect."
- 101.4: "If multiple players would make choices and/or take actions at the same time, the
  active player (the player whose turn it is) makes any choices required, then the next
  player in turn order (...) makes any choices required, followed by the remaining
  nonactive players in turn order. Then the actions happen simultaneously."
- 701.21a: "To sacrifice a permanent, its controller moves it from the battlefield
  directly to its owner's graveyard. A player can't sacrifice something that isn't a
  permanent, or something that's a permanent they don't control."

### The measurement (`~/mtg/tuner-work/cause-graph/impact/power-bound-keep/`)

`baseline.py` (output `baseline.json`, `report.txt`'s last section): every real single
cast of Destined Confrontation (TLA, arena id 97288) on the caster's own turn with no
attack and not busy, the creatures each player lost that turn less the mean of matched
quiet turns (the same player, turn and board, no cast), by how many creatures that player
had at the end of the turn before. Before it, three published kill-spell figures were
reproduced by the same code path (226,184 casts 0.9148; 839,451 casts 0.9123; 865,605
casts 0.9185). Its three-creature row was re-derived independently by an agent not told
the value (`impact/rederive-power-bound-baseline/answer.txt`): measured 1.620 real, 1.594
corrected on 382 casts; re-derived 1.622 real, 0.027 baseline, 1.595 corrected on 394
casts (every single cast; 1.587 on the 321 where the caster used no ability).

The table the tuner reads (`not_busy|levels01`; corrected, with its 95% range):

| creatures | the non-casting player | casts | the caster | casts |
|---|---|---|---|---|
| 0 | (none cast) | | 0 | 382 |
| 1 | 0.716 (0.537, 0.896) THIN | 25 | 0.063 | 531 |
| 2 | 0.920 | 166 | 0.317 | 348 |
| 3 | 1.594 | 382 | 0.843 | 156 |
| 4 | 2.242 | 465 | 1.806 | 59 |
| 5 | 2.980 | 285 | 2.716 THIN | 27 |
| 6 or more | 4.681 (mean count 6.912) | 198 | 3.915 THIN (mean count 6.667) | 18 |
| pooled | 2.366 | 1,521 | 0.346 | 1,521 |

The caster's pooled figure the coordinator's record gives, 0.357, is that population's
loss BEFORE the baseline is subtracted (0.357 real, 0.011 baseline); the file carries
both, and the number reads the corrected 0.346, the owner's reading on both sides.

### The fact (commit d0c150e2)

`reads.total_power_kept` (crosswalk, shared): a `ChooseAndSacrificeRest`'s fixed
`total_power_cap`, read from the tree; the leave link carries it as `DeathLink.keeps_power`
(`deaths._creature_power_kept`) where the choice can name a creature; `keeps` stays 0. The
board-wipe job read's spared power (`job_quality/board_wipe._spared_power`) reads the same
helper, its values unchanged. No card name and no oracle text; phase writes the bound on
both cards, so no correction row and no canary.

### The input (commit 65b67833)

`mtg-utils/src/mtg_utils/data/power_bound_keep.json` (the data folder is the package's,
`mtg_utils/data/`, beside `general_inputs.json`), written by
`~/mtg/tuner-work/cause-graph/impact/power-bound-keep/power_bound_inputs.py` from the
measurement's own `baseline.json` (the table) and `real_kept.json` (the open last row's
mean count, the same casts' readable boards; the baseline's rows carry none), and copied
byte for byte; `test_links_power_bound_keep.py` pins its sha256. It carries, as
`general_inputs.json` does, `per`, `population`, `source`, `status`, a `boards` flag
(limited measured, Brawl and Commander carried), the bound (4, the measured card's text),
and per side and row the casts, the real and control means, the value, its sd, its 95%
range, the control levels and a thin mark (under 30 casts); the rule past the table
(stated) and for another bound (carried).

### The reading (commit 25577394)

By the house's convention for a sweep that spares a kept count (`Board.past_kept`, Divine
Reckoning's and Duneblast's path), which the brief named: one use takes, from each player
on a side, the measured loss for that player's creature count (`impact.power_kept_at`; the
non-casting player's table for opponents, the caster's for your own side), over the
board's measured spread of creature counts (`Board.power_kept_loss`), on the turn the
spread is read at: for a timed use, a spell, every own turn pooled (`per_use`'s
`spread_turn`). Such a sweep is no timed sweep (`impact._timed_sweep`: it keeps some of an
opponent's creatures, as Divine Reckoning does), so its uses are the plain spell row's.

- Past the table: a count at or past the open last row's floor (6) keeps the creatures
  that row kept, its mean count less its value (2.231 an opponent, 2.752 the caster), and
  loses every other (`past_the_table`, STATED): 6: 3.768, 7: 4.768, 10: 7.768 for an
  opponent; the measured row for exactly 6, 3.822 on 102 casts, sits 0.054 above it. The
  Commander and Brawl spreads hold "6 or more" at 7 (stated), limited's runs to 10.
- No creature, nothing lost. A bound other than 4 would read this table, carried; no
  card has one.
- Carried: `Board.power_kept_status(bound, count)` gives `measured` on limited, `carried`
  on Brawl and Commander and for another bound, `stated` at or past the floor, from the
  file's flags. No output reports it yet (as `Board.names_carried`).

### The census

`~/mtg/tuner-work/cause-graph/impact/power-bound-keep-build/` (`census.py`,
`census_report.py`, `census.json`, `census.txt`): every card of the kit baseline's pool
(35,447, main e20b32bf), every leave link on the controller's share and another player's,
built on main and on the branch, 0 errors on either.

- Link facts change on exactly two cards, both shares: Slaughter the Strong and Destined
  Confrontation, `keeps_power` None to 4 on the `ChooseAndSacrificeRest` link; no other
  card carries the fact.
- Removal numbers, theirs / yours, before and after:

| board | Slaughter the Strong | Destined Confrontation |
|---|---|---|
| Commander | 5.8173 / 2.1111 to 2.3326 / 0.7757 | 6.1879 / 1.9960 to 2.2913 / 0.7620 |
| Brawl | 1.3754 / 1.3410 to 0.5812 / 0.4247 | 1.3831 / 1.2363 to 0.5630 / 0.4114 |
| limited | 1.7594 / 1.4004 to 0.7020 / 0.5404 | 1.9251 / 1.4113 to 0.6792 / 0.5229 |

- Rows: both stay in every removal row. Both stay board wipes on Commander (one use takes
  2.7225 of the opponents' creatures against the line 2) and limited (0.9203 against
  0.75), and leave Brawl's wipe row (0.7343 against 0.75).
- Lanes: none read the fact (both hold `keep_n_wrath|each|`, `mass_removal|you|creature`
  and `mass_removal|you|`, unchanged).
- The job read (`job_quality.job_score`, every job, on both cards and eight neighbours:
  Wrath of God, Divine Reckoning, Duneblast, Cataclysm, Archfiend of Depravity, Balancing
  Act, Stick Together, Tip the Scales): unchanged (Slaughter the Strong board wipe 0.34,
  Destined Confrontation 0.41).
- Need pages: in the quick comparison below.
- The 55 scored precons: one holds a mover, Abzan Armor (Slaughter the Strong; `decks.txt`).
  Its ten removal cards now read 3.56 removals a game, under the Commander stopgap floor
  3.76 (they read about 4.2), two cards short: `tests/deck-forge/test_budgets.py`'s
  printed-precon test follows.

### The hand recomputation (`hand-recomputation.txt`, `hand.py`, `hand-inputs.txt`)

Slaughter the Strong on the Commander board, the opponents' side: uses 0.8568 (`cast_by(3)`,
the plain spell row: E29's arrival, measured on limited, modelled for Commander) x 3
opponents (stated board) x the table (carried) over one opponent's pooled spread (E24's
engine games, measured, rough; "6 or more" at 7, stated): 0.2317x0.7162 + 0.1413x0.9197 +
0.0785x1.5936 + 0.0469x2.2420 + 0.0278x2.9805 + 0.0626x4.7684 = 0.90750, so 2.33265; code
2.3326490, inside [2.313, 2.353], which rules out the full sweep (5.8173), one kept a player
(2.3797), two kept (1.4618), the spread at rule C's cast turns (2.8286) and the cast
population's own pooled loss (6.0805). Your side: 0.8568 x (0.2301x0.0632 + 0.16x0.3166 +
0.0999x0.8428 + 0.0684x1.8057 + 0.0458x2.716 + 0.1196x4.2482 = 0.90538) = 0.77573, code
0.7757308. Destined Confrontation the same with uses 0.8416 (`cast_by(4)`): 2.29127 and
0.76197, code 2.2912668 and 0.7619690. Wrath of God by the same arithmetic: your side
0.73114 x 2.73 = 1.99601 (code 1.9960122), the opponents' side its timed sweep, 6.18786,
both unchanged; the table takes 0.599 of one opponent's pooled mean count (1.5146) a use.

### Proof

- Tests on real cards (`tests/mtg-utils/test_links_power_bound_keep.py`, through
  `mtg_utils.testkit`, numbers through `impact` inside two-sided ranges around the hand
  values): the bound read from each card's tree (`reads.total_power_kept` on the node, 4,
  equal to the link's `keeps_power`; no kept count); no power bound on Archfiend of
  Depravity, Cataclysm, Divine Reckoning or Wrath of God; the data file's digest; what the
  input says of itself (per, population, source, status, boards, bound; each row's range
  holds its value; thin under 30 casts); the table read as measured below the floor and by
  the stated rule past it; the marks (limited measured, Brawl and Commander carried,
  another bound carried, a count past the floor stated); both cards' numbers on Commander
  and limited; Wrath of God and Divine Reckoning as before on both boards; every counted
  link one the builder built, carrying the bound. Each fails with its fix removed
  (`mutations.txt`, `mutations.py`: five mutations, each restored after: the link fact
  dropped fails 8 tests, the number's branch off 4, the data file changed 1, the carried
  mark ignored 1, the rule past the table flat 3). `test_links_keep_n.py`'s Slaughter the
  Strong row keeps no kept count (its comment points here). No misparse row, so no canary.
- `tests/deck-forge/test_budgets.py`: the printed Abzan Armor precon's ten removal cards
  read 3.56 removals a game, under the stopgap floor, two cards short (eight under the
  old five); the test is renamed `test_a_printed_precon_against_the_stopgap_and_five`.
- The census above: two cards' link facts, no others; 0 errors.
- The quick comparison against main e20b32bf's baseline (`quick-25577394/`,
  `quick-verdict.txt`): numbers moved on exactly the census's two cards (theirs, yours,
  events and wipe_row); lanes changed on 0 cards; card basics on 0; 0 loose or errored
  links; link facts differ on every card with a leave link (9,888), the new field written
  on every link, of which the census shows the two above change; need pages (Commander
  313 of 503, Historic Brawl 186 of 342) change only by the two cards' values and places
  (`need-pages.txt`, `need_pages.py`: each stays on the same pages and moves down on every
  one; no other card's value or membership changes); the clean-card samples equal.
- The standing checks (`standing-checks-25577394.txt`): PASS (a/b 40 PASS, c PASS), equal
  to the last run's on main's ancestor 5b7b7a79 but for the commit and run time.
- The whole mtg-utils suite 16,398 passed, 973 skipped; the whole deck-forge suite 3,023
  passed (under an empty HOME and cache; `pytest-mtg-utils.txt`, `pytest-deck-forge.txt`);
  ruff, ruff format and `ty` clean.

### What stays known wrong

- The table is conditional on a player's creature count and is read over the board's
  spread every own turn pooled, while real casters cast it into bigger boards (3.67
  creatures on average against limited's pooled 1.60): on limited one use reads 0.920 of
  the opponent's creatures where a real cast took 2.366. The same holds for Divine
  Reckoning's and Duneblast's kept counts; no reading of the moment its player picks is
  built for a sweep that keeps some (the timed-sweep reading, rule C and the 1.233 within a
  turn, is measured on full sweeps).
- The caster's rows above three are thin (5: 27 casts, 6 or more: 18) and the one-creature
  opposing row is thin (25 casts).
- Past the table the kept count is held at the last row's (stated); the open row's mean
  count is the readable boards' (`real_kept.json`), not the baseline's own casts'.
- Commander and Brawl read limited's two-player table, carried; a four-player board's
  choices (each player chooses knowing the earlier choices, CR 101.4) are not measured.

### Odd offers (both readings; nothing decided)

Numbers `alt-readings.txt` (`alt_readings.py`), opposing / own side; Commander, Brawl,
limited.

- The thin one-creature opposing row (0.716 on 25 casts, high because casters aim the
  card at a lone big creature): (a) as built, measured; Slaughter the Strong 2.3326,
  0.5812, 0.7020; Destined Confrontation 2.2913, 0.5630, 0.6792. (b) read at the
  two-creature row's share (0.920 / 2 = 0.460): 2.1800, 0.5360, 0.6490; 2.1413, 0.5193,
  0.6279. Your side unchanged.
- The moment its player picks: (a) as built, the spread every own turn pooled (the kept
  count's path). (b) the spread at rule C's cast turns (the timed sweep's measured delay,
  no within-turn factor): Slaughter the Strong 2.8286 / 0.8568, 0.6740 / 0.5045, 0.8145 /
  0.6697; Destined Confrontation 3.0059 / 0.9283, 0.6787 / 0.5140, 0.8933 / 0.7595. (c)
  the measured cast population's own pooled loss a cast (2.366 an opponent, 0.346 the
  caster) times the board's players and the uses: 6.0805 / 0.2961, 1.8723 / 0.2735,
  1.8044 / 0.2636; 5.9727 / 0.2909, 1.8137 / 0.2650, 1.7459 / 0.2551 (the caster's
  pooled figure counts the casts with no creature of their own).
- Past the table: (a) as built, the last row's kept count held (stated); (b) the "6 or
  more" row flat for every count at or past 6: Slaughter the Strong 2.3186 / 0.7416,
  0.5776 / 0.4076, 0.7000 / 0.5285; Destined Confrontation 2.2774 / 0.7284, 0.5595 /
  0.3949, 0.6773 / 0.5114.
- The caster's figure: (a) as built, corrected (pooled 0.346); (b) the record's 0.357,
  the same casts before the baseline is subtracted (0.011 a cast; the by-count rows move
  by at most 0.03).
- Brawl's board-wipe row: as built, both cards leave it, one use 0.7343 of the opponent's
  creatures against the line 0.75, by 0.016.
