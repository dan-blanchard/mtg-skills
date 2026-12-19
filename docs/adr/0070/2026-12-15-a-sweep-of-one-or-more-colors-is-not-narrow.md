## Amendment, 2026-12-15: a sweep of "one or more colors" is not narrow, and the commander checks read colour

The board-wipe job read (`job_quality/board_wipe.py`) took a sweep whose filter's colour count is
"one or more colors" (`ColorCount` at GE 1) as `narrow`, a colour slice: All Is Dust read −0.11,
the lowest of its class, and Ugin, the Spirit Dragon's −X 0.07. By the module's own definitions
`_NARROW` names a slice (one colour, multicolored) and `_SPARES` a class the caster can arrange
to be theirs (as `NotColor`), and "one or more colors" is every coloured permanent: no slice, it
spares the colorless (the independent review of the sacrifice-all slice, sections D and E). Its
two commander checks, `keeps_commander` and `kills_commander`, read no colour, so under a
colorless commander the gate `upgrade_gates._spares_less_of_the_deck` would not stop All Is Dust
being cut for a wipe that kills the commander. This slice applies the coordinator's G170: such a
sweep is no narrow slice and no clean sweep, it spares through the read's EXISTING `spares`
feature, and the commander checks ask the sweep's own colour filter of the commander. No weight
is added, changed or typed in. Outputs: `~/mtg/tuner-work/cause-graph/impact/wipe-colored-spares/`
(the probe `probe.py` over the whole bulk on main, `main.jsonl.gz`, and on the branch,
`new.jsonl.gz`; the census `census.py` and `census.txt`; `hand-recomputation.txt`;
`mutations.txt`; the quick comparison `quick/` and `quick-verdict.txt`; the standing checks
`standing-checks-48e3a8e6-dirty.txt`; the suites `pytest-*.txt`).

### The rules

- CR 105.2: "An object can be one or more of the five colors, or it can be no color at all. An
  object is the color or colors of the mana symbols in its mana cost, regardless of the color of
  its frame. An object's color or colors may also be defined by a color indicator or a
  characteristic-defining ability."
- CR 105.2c: "A colorless object has no color."
- CR 702.114a: "Devoid is a characteristic-defining ability. "Devoid" means "This object is
  colorless." This ability functions everywhere, even outside the game."

So "permanents … that are one or more colors" is every permanent but the colorless ones: a
colorless commander, by its cost (Zhulodok, Void Gorger, {5}{C}) or by devoid (Ulalek, Fused
Atrocity), survives All Is Dust, and a coloured one does not. All Is Dust's rulings add that lands
"are colorless unless an effect states otherwise".

### The read

- The structural test, a new shared read `crosswalk.reads.spares_only_colorless(filt)`: the
  filter is a `Typed` filter (its colour count on its own object, not in an `Or` / `And` arm),
  it carries at least one `ColorCount`, and each of them refuses an object of no colour and
  admits one of every number of colours from one to all five (the count of `_COLOR_LETTERS`),
  through the comparators `filter_admits` already uses (`_COMPARE`). No card name, no oracle
  text, no number but 0 and 1. "Multicolored" (GE 2) refuses a one-coloured object and
  "monocolored" (EQ 1) a two-coloured one: both stay slices.
- In `_tree_sweeps`, such a sweep drops `ColorCount` from its predicates and sets `spares`, and
  carries its filter as `_Sweep.colour_spared`. So `narrow` reads 0, `spares` 1 (the existing
  feature, 0.23), and `clean` 0 (it requires no `spares`: colorless creatures survive).
- The commander checks: `keeps_commander` answers True where a sweep's `colour_spared` refuses
  the commander, and `kills_commander` (a lethal sweep of every creature, no predicate left)
  answers True only where the colour count admits it. Both ask a second new shared read,
  `crosswalk.reads.color_count_admits(filt, colors)`, of the commander's colours as
  `trees.object_facts` already reads them, the record's `colors` (the rules' colours: a devoid
  card's record has none) (a double-faced commander's record carries none at its top level: its
  front face's colours, CR 712.6c: "While a double-faced permanent has its front face up, it has
  only the characteristics of its front face"; `board_wipe._colours` over `_front_field`, the
  face read `_size` already did, fix round 1). The commander's mana cost is not parsed.
- Ravnica at War ("Exile all multicolored permanents", `ColorCount` GE 2) keeps its reading:
  narrow, no spares, −0.05.

### The census (legal cards, the whole bulk, 35,447 cards, no errors; `census.txt`)

The probe dumps, for every card, the deck-free score, the features, every `_Sweep` field and,
for every scored card, `[keeps_commander, kills_commander]` under Zhulodok, Void Gorger; Ulalek,
Fused Atrocity; and Atraxa, Praetors' Voice ({G}{W}{U}{B}). Scored legal cards: 851 before, 851
after. Exactly two cards move, the two with the shape (the bulk holds three sweeps with a
`ColorCount`: these two and Ravnica at War):

- All Is Dust: −0.11 → 0.29 (`narrow` 1 → 0, `spares` 0 → 1; the sweep's predicates
  `ColorCount` → none, `spares` False → True, `colour_spared` set). [keeps, kills] under
  Zhulodok and Ulalek [False, False] → [True, False]; under Atraxa [False, False] → [False, True].
- Ugin, the Spirit Dragon: 0.07 → 0.47 (the same features and fields), and the same commander
  answers.

Every other card is equal in score, features, sweep fields and commander answers. Re-run on the
fix round's head (aac36c15, `_front_field` now serving `_size` too), with Valki, God of Lies (a
double-faced commander, front face {1}{B}) beside the three: the same two movers, the same
scores, every other legal card equal. The commander checks, [keeps, kills], main → branch, the
same for All Is Dust and Ugin's −X:

| Commander | Colours | Main | Branch |
|---|---|---|---|
| Zhulodok, Void Gorger | colorless ({5}{C}) | [False, False] | [True, False] |
| Ulalek, Fused Atrocity | colorless (devoid) | [False, False] | [True, False] |
| Atraxa, Praetors' Voice | {G}{W}{U}{B} | [False, False] | [False, True] |
| Valki, God of Lies | front face {1}{B} (CR 712.6c) | [False, False] | [False, True] | The precons
(the 55) holding a mover: Eldrazi Unbound and Eldrazi Incursion (All Is Dust); none holds Ugin.

### The hand recomputation (`hand-recomputation.txt`)

From the text and `WEIGHTS` (the weighted sum, no intercept): All Is Dust, creatures 0.21, breadth
4 × −0.02, lethal 0.07, spares 0.23, cost 7 × −0.02: 0.29. Ugin's −X the same with flexible 0.20
(X, a bound the caster sets) and cost 8 × −0.02: 0.47. Both equal the code's and the review's
figures.

### The proof

- The tests (`tests/mtg-utils/test_job_quality_board_wipe.py`, real cards): All Is Dust (0.29)
  and Ugin (0.47) not narrow, sparing, no clean sweep, `colour_spared` set; Ravnica at War still
  narrow (−0.05); the commander checks under Zhulodok, Ulalek and Atraxa for both sweeps; the
  sacrifice-all test's All Is Dust row now 0.29. Each was shown to fail with its condition
  removed (`mutations.txt`): `ColorCount` kept in the predicates fails 5; no `spares` from the
  colour count fails 3; every colour count read as sparing fails Ravnica at War; `keeps_commander`
  reading no colour fails 4; `kills_commander` reading no colour fails 4; every commander read as
  coloured fails 4.
- Lint, format and `uvx ty check src/` clean. The whole mtg-utils suite under an empty HOME and
  cache: 16,455 passed, 973 skipped; the whole deck-forge suite: 3,023 passed.
- The quick comparison against main's baseline (`quick/`, `quick-verdict.txt`): numbers on 35,447
  cards, link facts (0 loose or errored), lanes and both boards' need pages unchanged ("nothing the
  tuner reads moved, as far as a quick dump can see"); the kit dumps no job read, so the census is
  its proof.
- The standing checks (`standing-checks-48e3a8e6-dirty.txt`, the docs uncommitted): PASS (a/b 40
  of 40, c PASS).

### What stays known wrong

- In a deck read `spares` stays 1 whatever colours the deck holds (as `NotColor` does today);
  the deck-read `one_sided` reads no colour, so All Is Dust in an Eldrazi deck whose own board is
  colorless reads symmetric.
- A colour count inside an `Or` / `And` arm is read by neither shared read (no card today).
- Ugin's −X surely kills a coloured commander though its X is the caster's, as the read takes a
  caster-set mana-value bound (Pernicious Deed reads a sure kill); a caster-picked power bound
  reads none (Expel the Interlopers, `power_bound_hits`).
- `trees.object_facts` reads no colours for a `transform` / `modal_dfc` record (the adapter
  omits its top-level `colors`), so every `HasColor` / `ColorCount` read of such an object sees it
  colorless; only the two commander checks here read the front face (the backlog).
- From the sacrifice-all slice, still: Killing Wave's `kills_commander`; Living End's `NO_COST`;
  the mass returns; Wave of Vitriol's lands.

### Odd offers (both readings; settled at merge by the coordinator's G171: each as built)

G171: `spares` reads 1 in every deck, as `NotColor` does today (a deck that is mostly colorless
reading the sweep as one-sided is a deck feature for a later slice); Ugin's −X kills a colored
commander, as Pernicious Deed's caster-set mana-value bound already reads a sure kill.

- **`spares` in a deck read.** (a) As built: 1 in every deck, the deck-free reading (as
  `NotColor`). (b) Read against the deck: 1 only where the deck's own creatures are mostly
  colorless (`_deck_fills_spared`), and then `one_sided` too.
- **Ugin's −X and a coloured commander.** (a) As built: `kills_commander` True, as every
  caster-set bound. (b) False: the caster picks X below the commander's mana value.

### The independent review, the scoring runs and the merge gate (the coordinator's, 2026-12-15)

- The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-wipe-colored-spares.md`),
  by the reviewer of the slice before, who had recommended the reading and was told to judge
  the code: NOT YET, for one fault: a double-faced commander read as colorless, the adapter
  leaving top-level `colors` off `transform` and `modal_dfc` records (CR 712.6c). Fix round 1
  (the commander checks take the front face's colours where the record has none) was verified
  by the same reviewer: `_front_field` is `_size`'s former lookup line for line; Esika, Kytheon
  and Valki answer killed and not kept; with the fix removed the two Valki tests fail. Only
  three scored sweeps carry a colour count; two move and Ravnica at War is a true slice.
- The coordinator's G171: the two odd offers as built.
- Scoring: N205 (the head before the fix round) and N206 (the final source tree) against N204
  give the same answer: 2 changed pairs, on one deck (Timey-Wimey's two board-wipe upgrades
  return to Martial Coup and Winds of Abandon, as they were before the amendment "the
  board-wipe job read scores 'each player sacrifices all'": near-ties that move with All Is
  Dust's place among the ranked candidates); the two precons that hold All Is Dust (Eldrazi
  Unbound, Eldrazi Incursion) do not change.
- The merge gate: the branch on main 1fbbab93; ONE full dump of the head e0b3b61f (the merged
  head's source and tests trees are equal to it) from main's checkout against main's baseline
  `386c72ef…` (`~/mtg/tuner-work/cause-graph/impact/wipe-colored-spares/dump-e0b3b61f/`,
  `verdict-mine-e0b3b61f.txt`): nothing the kit dumps moved; the kit dumps no job read, so the
  census above is the proof of what moved. CI's checks pass (16,457 passed in the mtg-utils
  suite).

