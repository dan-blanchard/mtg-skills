## Amendment, 2026-12-15: the board-wipe job read scores "each player sacrifices all"

The board-wipe job read (`job_quality/board_wipe.py`) takes its population from the row's view
since the amendment "the board-wipe job read's population reads the views". That slice stopped
on seven Commander-legal cards the row counts as board wipes and the read could not score: "each
player sacrifices all of a kind" (All Is Dust, Living Death, Killing Wave, Living End, Scrap
Mastery, Bringer of the Last Gift, Wave of Vitriol). A deck's wipe row could hold All Is Dust and
the tuner could never order, upgrade or prefer it as a wipe. This slice scores them in the read's
EXISTING mode `sacrifice`, over the sacrificed filter, symmetric (the coordinator's G168). No
weight is added, changed or typed in. Outputs: `~/mtg/tuner-work/cause-graph/impact/wipe-sacrifice-all/`
(the probe `probe.py` over the whole bulk on main, `main.jsonl.gz`, and on the branch,
`new.jsonl.gz`; the census `census.py` and `census.txt`; `peek.py`, `peek2.py` for single cards;
`callers.py` and `callers.txt`; `hand-recomputation.txt`; `mutations.txt`; the quick comparison
`quick/` and `quick-verdict.txt`; the standing checks `standing-checks-5d07586e-dirty.txt`; the suites
`pytest-*.txt`).

### The rules

- CR 701.21a: "To sacrifice a permanent, its controller moves it from the battlefield directly to
  its owner's graveyard. A player can't sacrifice something that isn't a permanent, or something
  that's a permanent they don't control. Sacrificing a permanent doesn't destroy it, so
  regeneration or other effects that replace destruction can't affect this action." So "each
  player sacrifices all X they control" takes every player's X, the caster's included, and is a
  kill no indestructible stops (All Is Dust's ruling: "Regeneration, umbra armor, and
  indestructible can't save permanents from All Is Dust").
- CR 118.12a: "Some spells, activated abilities, and triggered abilities read, '[Do something]
  unless [a player does something else].' This means the same thing as '[A player may do
  something else]. If [that player doesn't], [do something].'" Killing Wave's "For each creature,
  its controller sacrifices it unless they pay X life" is each creature's controller's option
  (its ruling: "A player may choose to pay life for some creatures and sacrifice the rest").

### The read

A row link (`labels.sweeps_for_the_row`) whose instruction is a `Sacrifice` is scored like every
other sweep (`board_wipe._view_effects` no longer refuses the verb), by the same feature code:

- **The mode** `sacrifice` (`board_wipe._mode`: one row, `"Sacrifice": "sacrifice"`), the mode
  `ChooseAndSacrificeRest` already reads, a kill (`_KILLS`, so `lethal`).
- **The filter** the sacrificed filter (`effect_filter`), and for a sacrifice of "it" an ability
  repeats over each object of a population (Killing Wave: `repeat_for` an `ObjectCount` of
  creatures, the sacrifice's target the `ParentTarget` in hand) that population
  (`reads.looped_population`, the links' own read): `board_wipe._swept_filter` takes the unit.
- **Whose** (`board_wipe._swept_controller`): a player sacrifices only what they control (CR
  701.21a), so a `Sacrifice` takes the permanents of whoever it makes sacrifice
  (`lanes._shared.sacrifice_actor_scope`): `each` reads `None`, every player's (the seven), and
  `opponents` reads `Opponent`, one-sided (no such card today). The filter's own controller
  (`ScopedPlayer` on All Is Dust) is no longer read for a sacrifice.
- **The test for "all"** is the link's `reach`, which the row's view already reads
  (`link.each_player and link.reach != "all"` is skipped, G152): the links read a `Sacrifice` as
  reaching `all` where its count is the number of objects its own filter matches
  (`reads.sacrifices_every_match`: All Is Dust's and Living Death's `count` is a `Ref` of an
  `ObjectCount` over the sacrificed filter itself) or where it sacrifices each object of a looped
  population (Killing Wave), and as reaching `one` where its count is a number (Barter in Blood's
  `count` is `Fixed` 2: "Each player sacrifices two creatures"). Shown on both: All Is Dust's link
  `reach` `all`, `each_player` true; Barter in Blood's `reach` `one`, `each_player` true
  (`peek.py`); Barter in Blood stays unscored.
- **Killing Wave's "unless"** (CR 118.12a): the read has one feature for a sweep that may not
  happen, the gate (`_Sweep.gated`: a condition, a delayed trigger, a coin flip, text phase could
  not parse), which keeps it from `clean` and so from `cheap_clean`. An `unless_pay` on the
  wrapper that owns the sweep's instruction (`reads.effect_wrapper_field`) now gates it, no other
  feature and no new weight; the link's `certain` (False on Killing Wave) is the same fact on the
  links' side. No scored sweep held an `unless_pay` before (the census: no card moves).
- **The mass reanimations** (Living Death, Living End; Scrap Mastery's artifacts, Bringer of the
  Last Gift's creature cards): the read scores the SWEEP only. The riders it reads are a draw, a
  token or life the caster gets in the sweep's unit (`rider`), tokens the wiped players get back
  (`refills`) and a token for each of your own creatures destroyed (`replaces_yours`); a return of
  cards from a graveyard to the battlefield is none of them, so no rider is read, and a symmetric
  return (each player puts back their own) would be no rider for the caster alone in any case
  (the rider asks for something the caster gets and the wiped players do not).

### The census (legal cards, the whole bulk, 35,447 cards, no errors; `census.txt`)

Scored before 844 (Commander-legal 833), after 851 (840). OUT none. IN exactly the seven, all
Commander-legal, and no other card. No card that had a score moves (844 stay, 0 moves). Barter in
Blood stays unscored, and so do the 153 each-player edicts and the 6 beside a land edict.

| card | score | creatures | breadth | lethal | one_sided | spares | narrow | flexible | cost | clean | cheap_clean |
|---|---|---|---|---|---|---|---|---|---|---|---|
| All Is Dust | −0.11 | 1 | 4 | 1 | 0 | 0 | 1 | 0 | 7 | 0 | 0 |
| Living Death | 0.30 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 5 | 1 | 0 |
| Killing Wave | 0.30 | 1 | 1 | 1 | 0 | 0 | 0 | 1 | 8 | 0 (gated) | 0 |
| Living End | 0.76 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 4 | 1 | 1 |
| Scrap Mastery | −0.05 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 5 | 0 | 0 |
| Bringer of the Last Gift | 0.33 | 1 | 1 | 1 | 0 | 1 | 0 | 0 | 8 | 0 (gated) | 0 |
| Wave of Vitriol | 0.12 | 0 | 2 | 1 | 0 | 1 | 0 | 0 | 7 | 0 | 0 |
| Wrath of God | 0.76 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 4 | 1 | 1 |
| Damnation | 0.76 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 4 | 1 | 1 |
| Austere Command | 0.34 | 1 | 1 | 1 | 0 | 0 | 0 | 1 | 6 | 0 | 0 |
| Plague Wind | 0.47 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 9 | 1 | 0 |

(bounce, small, cheap, repeat and rider are 0 on every row.) Killing Wave's cost 8 is its {B}
plus `X_ASSUMED` 3 plus `_BOARD_X` 4, as for every X sweep; Bringer of the Last Gift's "if you
cast it" (`WasCast`) gates it and its "all other creatures" spares its own body; Wave of Vitriol's
nonbasic lands are no swept type, its `NotSupertype` predicate a class spared; Living End, with no
mana cost, costs `NO_COST` 4 as every unpriced card.

Four of the 55 precons hold one of the seven (each newly scored, none moving): Eldrazi Unbound and
Eldrazi Incursion (All Is Dust), Sultai Arisen and Necron Dynasties (Living Death).

### The hand recomputation (`hand-recomputation.txt`)

From the weights (no intercept): All Is Dust = creatures 0.21 + breadth 4 × −0.02 + lethal 0.07 +
narrow −0.17 (its "one or more colors", the `ColorCount` predicate) + cost 7 × −0.02 = −0.11;
Living Death = 0.21 − 0.02 + 0.07 + cost 5 × −0.02 + clean 0.14 = 0.30. Both equal the census.

### The callers (`callers.txt`)

| card | `_sweeps_creatures` | `_sweeps_no_creatures` | keeps / kills a colorless commander | keeps / kills a colored one |
|---|---|---|---|---|
| All Is Dust | True | False | False / False | False / False |
| Living Death | True | False | False / True | False / True |
| Killing Wave | True | False | False / True | False / True |
| Living End | True | False | False / True | False / True |
| Scrap Mastery | False | True | False / False | False / False |
| Bringer of the Last Gift | True | False | False / True | False / True |
| Wave of Vitriol | False | True | False / False | False / False |

(Kozilek, the Great Distortion and Atraxa, Praetors' Voice as the commanders.) Right by the
cards: the five creature sweeps are board-wipe upgrade jobs (`issues._sweeps_creatures`), Scrap
Mastery and Wave of Vitriol sweep no creature and are barred from unnamed board-wipe fills
(`swaps`' `_sweeps_no_creatures`); Living Death, Living End and Bringer of the Last Gift sacrifice
the commander for sure (Bringer spares only itself). Wrong by the cards: All Is Dust spares a
colorless commander and sacrifices a colored one for sure, but `keeps_commander` and
`kills_commander` read no colour predicate (only a chosen set, a type left out, a power line,
the caster's own pick), so both answer False on both; Killing Wave's caster may pay X life to keep
the commander, but `kills_commander` reads no gate and answers True.

### The proof

- The tests (`tests/mtg-utils/test_job_quality_board_wipe.py`, real cards): All Is Dust (−0.11),
  Living Death (0.30) and Killing Wave (0.30, gated, no clean sweep) scored in the mode
  `sacrifice`, every player's, lethal; Barter in Blood (reach one) unscored; Wrath of God 0.76
  unchanged (`test_the_reference_sweeps_read_as_before`). Each was shown to fail with its condition
  removed (`mutations.txt`): the `_mode` row gone fails the three; the controller branch gone
  fails All Is Dust and Living Death (`ScopedPlayer`); the gate gone fails Killing Wave (0.44); the
  looped population gone fails Killing Wave (no type, no sweep); the view's reach-one skip gone
  fails Barter in Blood; the old exclusion restored fails the three.
- Lint, format and `uvx ty check src/` clean. The whole mtg-utils suite under an empty HOME and
  cache: 16,446 passed, 973 skipped; the whole deck-forge suite: 3,023 passed.
- The quick comparison against main's baseline (`quick/`, `quick-verdict.txt`): numbers on 35,447
  cards, link facts (0 loose or errored), lanes and both boards' need pages unchanged ("nothing the
  tuner reads moved, as far as a quick dump can see"); the kit dumps no job read, so the census is
  its proof.
- The standing checks (`standing-checks-5d07586e-dirty.txt`, the docs uncommitted): PASS (a/b 40
  of 40, c PASS).

### What stays known wrong

- All Is Dust's "one or more colors" is the `ColorCount` predicate, which the read takes as
  `narrow` (a colour slice), so it reads −0.11, below Scrap Mastery, though it sweeps every
  colored nonland permanent; and the callers read no colour (above).
- Killing Wave: `kills_commander` answers True though the caster may pay to keep it; phase types
  its life payment as `PayLife` `Fixed` 0 (the X dropped), which no read here uses.
- Living End reads 0.76, a reference wipe at four mana, by `NO_COST`, though it is cast only by
  suspend three turns after it is exiled (or by a cascade).
- The mass return of Living Death, Living End, Scrap Mastery and Bringer of the Last Gift, the
  reason most decks play them, is read by no feature of this read (the recursion read reads it).
- Wave of Vitriol's basic land for each nonbasic land sacrificed (each player's, its controller's
  option) is read as nothing.

From the independent review, by the module's own definitions:

- All Is Dust's "one or more colors" is the `ColorCount` predicate at GE 1, which the read takes
  as `narrow`, though `_NARROW` names a slice (one colour, multicolored) and GE 1 is every
  colored permanent; by `_SPARES` ("a class the caster can arrange to be theirs", as `NotColor`)
  it spares colorless permanents (0.29 so read). Ugin, the Spirit Dragon's −X has the same
  predicate and reads narrow on main (0.07; 0.47 so read, by arithmetic): a slice of its own.
- Living End: `NO_COST` 4 equals `_REFERENCE_COST` 4, so it takes `cheap_clean` (0.44);
  `NO_COST`'s docstring names suspend, and no suspend read exists (`costs.py` keeps suspend at
  printed value).
- `keeps_commander` and `kills_commander` read no colour: the two precons that hold All Is Dust
  (Eldrazi Unbound, Eldrazi Incursion) have colorless commanders, so the gate in
  `upgrade_gates._spares_less_of_the_deck` will not stop it being cut for a wipe that kills the
  commander (no such swap in scoring run N204).

### Odd offers (both readings; settled at merge by the coordinator's G169)

G169: Killing Wave stays gated (another player's "unless they pay" is their decision, CR
118.12a); All Is Dust is merged as built (narrow, −0.11), KNOWN WRONG, and is corrected with
Ugin, the Spirit Dragon in the next slice (not narrow, sparing colorless: a third reading, (c),
0.29; reading (b)'s 0.20 is against `clean`'s definition, colorless creatures surviving);
Living End as built until a suspend cost is read; a symmetric mass return is no rider.

- **Killing Wave's "unless they pay X life".** (a) As built: a gate (no clean sweep), 0.30.
  (b) No gate: the caster pays for none of their own and every opponent's choice is theirs; a
  clean sweep, 0.44. (c) Neither: STOP on the card for a feature the read lacks (a sweep each
  player may buy their way out of).
- **All Is Dust's colour predicate.** (a) As built: `narrow`, −0.11. (b) Not narrow ("one or more
  colors" is every colored permanent, nearly every nonland one): 0.06 with no clean sweep, 0.20
  with one.
- **Living End's cost.** (a) As built: `NO_COST` 4, 0.76. (b) Its suspend cost {2}{B}{B} with
  the three turns it waits, a sweep no deck casts on demand.
- **A symmetric mass reanimation.** (a) As built: no rider (the riders are the caster's own
  draw, token or life). (b) A rider where the caster's graveyard is fuller than the opponents'
  (a deck read, which the read does not have).

### The independent review, the scoring run and the merge gate (the coordinator's, 2026-12-15)

- The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-wipe-sacrifice-all.md`):
  merge after text fixes, applied; no code changed. Its hand recomputation of All Is Dust
  (−0.11) and Living End (0.76) equals the code's; with the reach test dropped Barter in Blood
  is scored and its test fails; `ChooseAndSacrificeRest` cards are another tag, untouched.
- The coordinator's G169: the odd offers as above; All Is Dust's score is known wrong and is
  the next slice.
- Scoring run N204 against N203 (the 55 precons): 2 changed pairs, on one deck (Timey-Wimey:
  Coward // Killer is upgraded to Season of Weaving where it was upgraded to Martial Coup, The
  Day of the Doctor to Mizzium Mortars where it was to Winds of Abandon; guide adds 11 and cuts
  16 unchanged). None of the seven cards is in those pairs: the builder's probe
  (`~/mtg/tuner-work/cause-graph/impact/wipe-sacrifice-all/swapdiff.txt`) shows every sweep
  field, feature, deck feature, commander answer and upgrade-gate answer of the six cards equal
  on main and the head, and no sweep of any legal card differing beyond the seven; All Is Dust
  and Scrap Mastery, castable in that deck's colours, now join the cards the upgrade order
  ranks by (`upgrade_gates._blended_percentiles`), which moves every percentile slightly
  (about 0.003 on a stand-in list). The step that then prefers the two new adds was not
  pinned (it needs a tuner run).
- The merge gate: the branch on main eb3eaf22; ONE full dump of the head 4d9ca33b (the merged
  head's source and tests trees are equal to it; text followed) from main's checkout against
  main's baseline `ac95f330…`
  (`~/mtg/tuner-work/cause-graph/impact/wipe-sacrifice-all/dump-4d9ca33b/`,
  `verdict-mine-4d9ca33b.txt`): nothing the kit dumps moved; the kit dumps no job read, so the
  census above is the proof of what moved. CI's checks pass (16,446 passed in the mtg-utils
  suite).

