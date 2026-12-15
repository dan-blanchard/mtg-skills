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
- 2026-12-15, the coordinator's G164 (fix round 1; the owner is told and can overturn it):
  on the limited boards, the population the measurement was made on, one use reads the
  card's own measured loss a cast; on Brawl and Commander, carried, the by-count table at
  the count a player holds on the board a timed sweep is cast into; the carried reading is
  said plainly to run low, and is not scaled up by limited's ratio.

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

### The fact (commit aa1b445c)

`reads.total_power_kept` (crosswalk, shared): a `ChooseAndSacrificeRest`'s fixed
`total_power_cap`, read from the tree; the leave link carries it as `DeathLink.keeps_power`
(`deaths._creature_power_kept`) where the choice can name a creature; `keeps` stays 0. The
board-wipe job read's spared power (`job_quality/board_wipe._spared_power`) reads the same
helper, its values unchanged. No card name and no oracle text; phase writes the bound on
both cards, so no correction row and no canary.

### The input (commit 39f72a2f)

`mtg-utils/src/mtg_utils/data/power_bound_keep.json` (the data folder is the package's,
`mtg_utils/data/`, beside `general_inputs.json`), written by
`~/mtg/tuner-work/cause-graph/impact/power-bound-keep/power_bound_inputs.py` from the
measurement's own `baseline.json` (the table) and `real_kept.json` (the open last row's
mean count, the same casts' readable boards; the baseline's rows carry none), and copied
byte for byte; `test_links_power_bound_keep.py` pins its sha256. It carries, as
`general_inputs.json` does, `per`, `population`, `source`, `status`, a `boards` flag
(limited measured, Brawl and Commander carried), the bound (4, the measured card's text),
and per side and row the casts, the real and control means, the value, its sd, its 95%
range, the control levels and a thin mark (under 30 casts), and each side's pooled loss a
cast over every cast (read on limited by the fix round's reading); the rule past the table
(stated) and for another bound (carried).

### The reading (commit 42dd38b2, fix round 1; first built in 1d8eb50d)

Such a sweep is timed as one, as on main (both cards read Wrath of God's cast turns before
the slice; the first build refused the bound and the fix round restored it), so its
uses are the timed-sweep class's ("sweep_spell": E29's sweep row with rule C's delay, the
cast turns Wrath of God reads: `uses_by_turn`, `spell_class`, `_readings`). In
`impact.per_use`:

- On the board the table was measured on (`Board.power_kept_status(bound) == "measured"`:
  limited), one use takes from each player the measured loss a cast, the non-caster's
  pooled figure for each opponent (2.3656) and the caster's for your own side (0.3456)
  (`impact.power_kept_pooled`, the file's `pooled`): the measurement itself, applied to the
  population it was measured on, no table lookup.
- On another board (carried: Brawl, Commander), the by-count table at the count a player
  holds on the board a timed sweep is cast into, the board Wrath of God's own path reads:
  for each opponent `Board.timed_sweep` times `Board.mean_on("theirs", cast turn)` (each
  cast turn of the class's uses), for your own side your creatures as a plain sweep reads
  them (`Board.creatures_on("yours")`, 2.73 on Commander). The path carries a mean count a
  player, not a spread, so the table is read on the line between its two whole rows
  (`impact.power_kept_at`, stated).
- Past the table: a count at or past the open last row's floor (6) keeps the creatures that
  row kept, its mean count less its value (2.231 an opponent, 2.752 the caster), and loses
  every other (`past_the_table`, STATED). No carried board reads a count that high (the
  largest, Commander's, 4.35 a player).
- No creature, nothing lost. A bound other than 4 reads this table, carried; no card has one.
- Marks: `Board.power_kept_status(bound, count)` gives `measured` on limited, `carried` on
  Brawl and Commander and for another bound, `stated` at or past the floor, from the file's
  flags. No output reports it yet (as `Board.names_carried`). `Board.power_kept_loss`, the
  first reading's, is deleted.
- The binding check holds by construction: on limited a use is 2.3656 opposing creatures
  (the measured pooled loss a cast; every single cast 2.371) and 0.3456 of your own (the
  caster's measured, thin above three).

### The census

`~/mtg/tuner-work/cause-graph/impact/power-bound-keep-build/` (`census.py`,
`census_report.py`, `census.json`, `census.txt`, rerun on 42dd38b2): every card of the kit
baseline's pool (35,447, main e20b32bf), every leave link on the controller's share and
another player's, built on main and on the branch, 0 errors on either.

- Link facts change on exactly two cards, both shares: Slaughter the Strong and Destined
  Confrontation, `keeps_power` None to 4 on the `ChooseAndSacrificeRest` link; no other
  card carries the fact.
- Removal numbers, opposing / own creatures a game (and a use), before the slice, as first
  built (1d8eb50d), and now; Wrath of God beside them:

| board | card | before | first built | now, a game | now, a use |
|---|---|---|---|---|---|
| Commander | Slaughter the Strong | 5.8173 / 2.1111 | 2.3326 / 0.7757 | 3.1566 / 0.5419 | 4.0820 / 0.7007 |
| Commander | Destined Confrontation | 6.1879 / 1.9960 | 2.2913 / 0.7620 | 3.3343 / 0.5123 | 4.5604 / 0.7007 |
| Commander | Wrath of God | 6.1879 / 1.9960 | same | same | 8.4633 / 2.7300 |
| Brawl | Slaughter the Strong | 1.3754 / 1.3410 | 0.5812 / 0.4247 | 0.6941 / 0.2070 | 0.9938 / 0.2963 |
| Brawl | Destined Confrontation | 1.3831 / 1.2363 | 0.5630 / 0.4114 | 0.6841 / 0.1908 | 1.0623 / 0.2963 |
| Brawl | Wrath of God | 1.3831 / 1.2363 | same | same | 2.1479 / 1.9200 |
| limited | Slaughter the Strong | 1.7594 / 1.4004 | 0.7020 / 0.5404 | 1.5775 / 0.2305 | 2.3656 / 0.3456 |
| limited | Destined Confrontation | 1.9251 / 1.4113 | 0.6792 / 0.5229 | 1.5898 / 0.2323 | 2.3656 / 0.3456 |
| limited | Wrath of God | 1.9251 / 1.4113 | same | same | 2.8646 / 2.1000 |

  A use of either card takes, of what a full sweep (Wrath of God) takes there: on limited
  0.826 (the measured 2.366 against the 2.865 creatures the timed-sweep path reads; the
  measured casts' own boards held about 4.05), on Commander 0.482 and 0.539, on Brawl
  0.463 and 0.495.
- Rows: both stay in every removal row and every board-wipe row: one use of the opponents'
  creatures 4.08 and 4.56 against Commander's line of 2, 0.99 and 1.06 against Brawl's
  0.75, 2.37 against limited's 0.75 (the first build took both out of Brawl's).
- Lanes: none read the fact (both hold `keep_n_wrath|each|`, `mass_removal|you|creature`
  and `mass_removal|you|`, unchanged).
- The job read (`job_quality.job_score`, every job, on both cards and eight neighbours:
  Wrath of God, Divine Reckoning, Duneblast, Cataclysm, Archfiend of Depravity, Balancing
  Act, Stick Together, Tip the Scales): unchanged (Slaughter the Strong board wipe 0.34,
  Destined Confrontation 0.41).
- Need pages: in the quick comparison below.
- The 55 scored precons: one holds a mover, Abzan Armor (Slaughter the Strong; `decks.txt`).
  Its ten removal cards' removals a game against the Commander stopgap floor 3.76: before
  the slice about 4.21 (over); as first built 3.56 (under, two cards short); now 3.71 (under
  by 0.05, one card short); under the rejected readings below, the pooled loss on every
  board about 4.15 (over), the spread at the cast turns about 3.65 (under).
  `tests/deck-forge/test_budgets.py`'s printed-precon test follows.

### The hand recomputation (`hand-recomputation-r1.txt`, `hand_r1.py`, `hand-inputs-r1.json`, `hand_inputs_r1.py`)

Slaughter the Strong on the Commander board, carried, the opponents' side: the sum over its
cast turns (the timed-sweep class's uses, 0.77329 in all: E29's sweep row with rule C's
delay, measured on limited, modelled for Commander) of the turn's uses x 3 opponents
(stated board) x the table (carried) read at 1.233 (`timed_sweep`, measured on limited
within a turn) x one opponent's mean count that turn (E24's engine games, measured, rough),
between its two whole rows: turn 6, uses 0.1033, a board of 2.391, rows 2 to 3, 1.1834;
turn 7, 0.1008, 2.878, rows 2 to 3, 1.5116; turn 8, 0.0877, 3.162, rows 3 to 4, 1.6983;
... (thirteen turns, every one in the file): 3.15658 a game, 4.0820 a use; code 3.1565785,
inside [3.125, 3.188], which rules out the full sweep (5.8173), the first reading (2.3326),
the spread at the cast turns (2.8286) and the pooled loss a cast on every board (5.4879).
Your side: uses 0.77329 x the caster's table at 2.73 (rows 2 to 3: 0.3166 + 0.73 x 0.5262 =
0.70073) = 0.54186, code 0.5418644. Destined Confrontation the same at its own cast turns
(uses 0.73114): 3.33432 and 0.51233, code 3.3343158 and 0.5123288. Wrath of God by the same
arithmetic, no keep: the sum of uses x 3 x 1.233 x the mean, 6.18786 (code 6.1878611), and
0.73114 x 2.73 = 1.99601 (code 1.9960122), unchanged.

### Proof (fix round 1, on 42dd38b2)

- Tests on real cards (`tests/mtg-utils/test_links_power_bound_keep.py`, through
  `mtg_utils.testkit`, numbers through `impact` and `card_per_use`): the bound read from
  each card's tree (`reads.total_power_kept` on the node, 4, equal to the link's
  `keeps_power`; no kept count); no power bound on Archfiend of Depravity, Cataclysm, Divine
  Reckoning or Wrath of God; the data file's digest; what the input says of itself; the
  table read as measured below the floor, by the stated rule past it and on the line
  between two rows; the marks (limited measured, Brawl and Commander carried, another bound
  carried, a count past the floor stated); THE BINDING CHECK, on limited a use of either
  card equal to the data file's pooled loss a cast on each side (read from the file, not
  typed), the class `sweep_spell` and a game the timed-sweep uses times it; the carried
  Commander and Brawl numbers inside 1% of the hand values; Wrath of God and Divine
  Reckoning as before on Commander and limited; every counted link one the builder built,
  carrying the bound. Each fails with its fix removed (`mutations-r1.txt`, `mutations.py`:
  eight mutations, each restored after: the link fact dropped fails 10 tests, the number's
  branch off 6, the data file changed 1, the carried mark ignored 5, the rule past the
  table flat 1, the measured board reading the table 2, no interpolation 5, not timed as a
  sweep 6). `test_links_keep_n.py`'s Slaughter the Strong row keeps no kept count. No
  misparse row, so no canary.
- `tests/deck-forge/test_budgets.py`: the printed Abzan Armor precon's ten removal cards
  read 3.71 removals a game, just under the stopgap floor, one card short (seven under the
  old five); the test is `test_a_printed_precon_against_the_stopgap_and_five`.
- The census above: two cards' link facts, no others; 0 errors.
- The quick comparison against main e20b32bf's baseline (`quick-42dd38b2/`,
  `quick-verdict-r1.txt`): numbers moved on exactly the census's two cards (theirs, yours,
  events; no row moves, wipe_row moved in the first build only); lanes changed on 0 cards;
  card basics on 0; 0 loose or errored links; link facts differ on every card with a leave
  link (9,888), the new field written on every link, of which the census shows the two
  above change; need pages (Commander 313 of 503, Historic Brawl 186 of 342) change only by
  the two cards' values and places (`need-pages-r1.txt`, `need_pages.py`); the clean-card
  samples equal.
- The standing checks (`standing-checks-42dd38b2.txt`): PASS (a/b 40 PASS, c PASS), equal
  to the first build's (1d8eb50d) but for the commit and run time. Against the last run on
  main's ancestor 5b7b7a79 one informational row of check b differs (the "enters" group
  0.997 to 0.998, the twenty new sets' rank 0.515 to 0.517), by Detention Sphere (OTJ,
  0.4076 to 0.6485 per seen copy), which main's distinct-from slice moved in e20b32bf; no
  card-set of the checks is one of this slice's cards. (The first hand-back called the run
  equal to 5b7b7a79's; it was not, by that row.)
- The whole mtg-utils suite 16,400 passed, 973 skipped; the whole deck-forge suite 3,023
  passed (each in the foreground of its own command, under an empty HOME and cache;
  `pytest-mtg-utils-r1.txt`, `pytest-deck-forge-r1.txt`); ruff, ruff format and `ty` clean.

### What stays known wrong

- The table is by creature count on limited's creatures; a Commander or Brawl board's
  creatures, a commander among them, may be bigger, so each player keeps fewer: unmeasured,
  and a further reason both sides may read low.
- The row the tuner reads (single casts, no other removal ability: 382 casts at three
  creatures, 1.594) is bracketed, not itself re-derived: the independent re-derivation
  took every single cast (394 casts, 1.595) and the casts with no ability at all (321,
  1.587).

- THE CARRIED READING RUNS LOW. On limited the same reading (the table at the board a timed
  sweep is cast into) gives 1.512 opposing creatures a use where the card measured 2.366, 36%
  low (`timed-probe.txt`), for two reasons: players hold this card for bigger boards than a
  plain sweep's (4.05 creatures a player on the measured casts, 3.67 on the readable boards
  of `real_kept.json`, against the path's 2.86), and a table read at a mean count loses some
  against the real spread (the table is convex: read at the measured casts' own mean, 4.05,
  it gives 2.277, not 2.366). Brawl's and Commander's true figures are therefore somewhere
  above the carried ones. Measuring the board an asymmetric sweep is cast into, and how
  often, is a later measurement; the carried reading is not scaled up by limited's ratio,
  since a later, fuller cast also reaches fewer games and nothing measures that.
- Your own side off limited reads the table at your creatures as a plain sweep reads them
  (2.73 on Commander), not at the turn it is cast; on limited the path's 0.369 a use against
  the measured 0.346 (+7%), the caster's rows thin above three (5: 27 casts, 6 or more: 18).
- The thin one-creature opposing row (25 casts) is read as measured where a carried board's
  count falls below two.
- Past the table the kept count is held at the last row's (stated); the open row's mean
  count is the readable boards' (`real_kept.json`), not the baseline's own casts'; no board
  reads it now.
- Commander and Brawl read limited's two-player table, carried; a four-player board's
  choices (each player chooses knowing the earlier choices, CR 101.4) are not measured.

### Odd offers (both readings; settled: the coordinator's G164, and the owner's decision of 2026-12-15)

Rejected alternatives (the coordinator's G164), each with its Commander number, opposing /
own a game (`alt-readings.txt`, `alt_readings.py`; the first two at the plain spell row's
uses, as first built):

- The first reading, the table over the spread every own turn pooled (the kept count's
  path): 2.3326 / 0.7757 and 2.2913 / 0.7620. Rejected: it did not reproduce the
  measurement on its own population (limited 0.92 a use against 2.366 a cast).
- The spread at rule C's cast turns: 2.8286 / 0.8568 and 3.0059 / 0.9283. Rejected: the timed-sweep path reads a mean at the cast turn; the turn's spread
  (`Board.spread`) is the plain board, without the fuller board a timed sweep is cast into
  (`timed_sweep`).
- The measured pooled loss a cast on every board (at the timed-sweep uses now read):
  5.4879 / 0.2672 and 5.1888 / 0.2527. Rejected off limited: it carries limited's casts'
  boards (4.05 creatures a player) to boards whose own counts differ, scaling by nothing
  measured.

Remaining offers on the carried reading (`alt-readings-r1.txt`, `alt_r1.py`):

- The thin one-creature opposing row (0.716 on 25 casts, high because casters aim the card
  at a lone big creature): (a) as built, measured; Commander 3.1566 and 3.3343, Brawl 0.6941
  and 0.6841. (b) read at the two-creature row's share (0.920 / 2 = 0.460): Commander 3.0636
  and 3.2718, Brawl 0.6630 and 0.6691. Your side unchanged; limited unchanged (it reads the
  pooled loss).
- The "6 or more" row: (a) as built, the last row's kept count held past the floor (stated);
  (b) the row's value flat. No board's reading reaches six creatures a player now (the
  largest 4.35), so neither moves a number.
- The caster's figure: (a) as built, corrected (pooled 0.346); (b) the record's 0.357, the
  same casts before the baseline is subtracted (0.011 a cast); limited's own side a game
  0.2305 against 0.2381 for Slaughter the Strong.

### The owner's decision, the scoring run and the merge gate (the coordinator's, 2026-12-15)

- The coordinator's G164: limited reads the measured loss a cast; Brawl and Commander read the
  table on the timed-sweep board, CARRIED and known to run low, not scaled up.
- The owner, by picker, 2026-12-15, on the one precon that changes: "Merge as built": the
  measured reading and Abzan Armor's changed swaps are accepted; the Commander figure stays
  marked carried, and the measurement of the board an asymmetric sweep is cast into is owed.
- The branch was held for that decision while seven slices merged; it is rebased onto main
  4b8a9ada (one conflict, an import list in `job_quality/board_wipe.py`, both sides' names
  kept), and everything below is of the rebased head ecfd3e55.
- Scoring run N209 against N206 (the 55 precons): 6 changed pairs, on one deck (Abzan Armor,
  which holds Slaughter the Strong: its expected removals a game fall just under the floor,
  3.71 against 3.76, so the tuner adds Loran of the Third Path for removal and Farseek as a
  ramp upgrade and no longer adds Perimeter Captain, a guide add (5 to 4), or Sunscape
  Familiar; its other four upgrades keep their adds with other cuts; guide cuts 11
  unchanged). The same change as scoring run N201 before the rebase.
- The merge gate: ONE full dump of ecfd3e55 (the merged head's source and tests trees are
  equal to it) from main's checkout against main's baseline `5a03cd8f…`
  (`~/mtg/tuner-work/cause-graph/impact/power-bound-keep-build/dump-ecfd3e55/`,
  `verdict-mine-ecfd3e55.txt`): numbers on 2 cards (Slaughter the Strong, Destined
  Confrontation: events, theirs, yours); link values on those 2; link facts on 9,888 cards by
  the new field alone, none loose or errored; lanes and card basics none; need pages 313 on
  the Commander board and 185 on Historic Brawl's (186 in values), by the two cards' new
  numbers. CI's checks pass (16,516 passed in the mtg-utils suite).

