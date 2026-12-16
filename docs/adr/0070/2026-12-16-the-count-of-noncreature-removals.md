## Amendment, 2026-12-16: the count of noncreature removals

The removal number (`impact.impact`) counts creatures only: `impact.counted_links` keeps a
leave link only where it can name a creature (`DeathLink.creature`). 232 played cards hold
a leave link it drops for that reason alone (Abrade's artifact mode, Witch Enchanter,
Sheoldred's Edict's planeswalker mode, Farewell's artifact and enchantment modes,
Boseiju, Who Endures, Field of Ruin): "a link no number counts", about 3.0% of played
nonland weight and 2.2% of land weight. This slice is slice A1 of
`~/mtg/tuner-work/cause-graph/drafts/design-removal-leftovers-and-tapped-lands.md`, PART A:
a SIBLING number that COUNTS those removals as events on a measured supply, and no worth.
The removal number, `counted_links`, every row, lane, need page and swap are unchanged.
Outputs: `~/mtg/tuner-work/cause-graph/impact/noncreature-removal/`.

### The decisions it reads

- The owner's decision of 2026-12-16 (the design's question 1, settled): noncreature
  removal is counted as EVENTS now and gets a STATED WORTH PER KIND LATER, counted apart;
  the tuner does not read it until removal as a whole is decided after the body slices. So
  this slice states no worth and nothing the tuner reads reads it.
- The owner's standing rule, confirmed the same day: a figure is used only for the kind of
  card it was measured on; a card outside it reads nothing (unsized, with its word) until
  its own condition is read. Here: a narrowing the supply file cannot answer (a mana value,
  a land type, a same-name rider, a "nonAura" enchantment) leaves the link at 0 with
  `UNREAD`, never at a neighbouring kind's share; damage to a planeswalker or battle (no
  loyalty or defense recorded) likewise (`LOYALTY`).
- The supply run's rules (its report, sections 4 and 5): the nontoken share is "a target
  exists"; tokens are no target; the two numbers never count one creature twice; Brawl
  and Commander carry the share as a floor, no counts, battles nothing.

### The unit

Opposing noncreature permanents removed over a game, per seen copy, in EVENTS (permanents
that leave the battlefield: destroyed, CR 701.8a; sacrificed, CR 701.21a; exiled, bounced,
tucked), by kind: artifact, enchantment, planeswalker, battle, land. No worth: each kind's
worth is stated later and counted apart (the owner's decision above); a land's worth in mana is a
later decision (the design's A.2 gives a formula, the opponent's land drop lost over the
turns left, with no measured input for an opponent's land drop: a word, `LAND_WORTH`, and
no value).

### The file

`data/noncreature_supply.json`, written by
`~/mtg/tuner-work/cause-graph/impact/noncreature-supply/noncreature_inputs.py` from the
supply run's own output files (`ncs_st.SET.parquet`, `ncs_tok.SET.parquet`,
`noncreature-supply.json`, `report.txt`; the re-derivation's `answer.txt`; 51 sources, each
with its sha256), digest `ac73a655…` pinned by `test_links_noncreature_supply.py`. By side
(theirs, yours), moment (the start and end of the user's own turn) and own turn 1..20,
pooled over 24 sets of limited's replays: the share of states with at least one NONTOKEN
permanent of each kind and the mean count, the run's unions where it measured one (an
artifact or enchantment, `ae`; an artifact creature or not, `art_incl_cre`; an enchantment
with Auras and Sagas, `ench`), tokens apart (never a target, the run's rule), the Aura
split, the per-set spread as INFO, the carry marks. Known answers (all PASS): the
re-derived 0.319009 = 5,303,599 of 16,625,212 (theirs, start of own turn 5, `ae`); every
cell of the run's own json equal (0 of 4,000 differ); every share at most its mean and
within [0, 1], every union between its largest part and its parts' sum, the Aura split
adding up; FDN's per-set figure as the run's report prints it.

### The formula (`links/noncreature_impact.py`, `permanents_removed(card, board)`)

The links: a leave link that is an effect, can take another player's permanent (`whose`
theirs or either; on your own side `either` alone: a sacrifice of your own artifact is a
payment, the design's slice A4), is no blink (`kept_by_you` counts), no cleanup of the
card's own tokens and not the card itself, and names a noncreature kind (`types`; a
`Permanent` names all five), every narrowing one the supply reads (`Non:` a type,
`Non:Creature`, `NonToken`, `NotSupertype:Basic` → the nonbasic land column,
`Subtype:Equipment` / `Vehicle` / `Aura` / `Saga` → their columns).

How often and when, and a use's chance, are the removal number's, reused: the card's
readings (`impact._readings`), its own stay (`own_stay`), `uses_by_turn` (arrival, use
rates, the step and event rates), the summoning-sickness routes (`wait_routes`), the
count-once ceiling (`_at_its_rate`: the smaller of once and repeating), the one condition
value and the weighed outcomes (`_chance`), the weighing of an ability's exclusive
outcomes (`outcomes_weighed`) and the sum over abilities and faces (`best_by_ability`: a
mode taken whole, its creatures with its kinds). A use's turn is the turn the machinery
gives (every turn pooled by states where it gives none, `_turn_known`).

One use takes, of ONE player's board at the start of the use's own turn: a sweep (reach
`all`) the mean count of each kind it admits; any other use (a target, an each-opponent
edict, a forced choice) one permanent where there is one: the share of boards with at
least one of its kinds, split in a stated order (a planeswalker, a battle, an artifact or
enchantment, an artifact or enchantment creature, a land), each group's share read where
the supply measures it whole (the A/E union: an enchantment is the union less the
artifact share; `ae` holds artifact and enchantment lands too, about 0.002, so the
enchantment share holds them) and the groups independent of each other (stated). A use
reaches one board, or each opponent's for a sweep, an each-player edict or one target of
each opponent's; ONE target its controller aims among several opponents' boards (a
target, an edict of one target player's) reads each share `s` as `1 - (1 - s)^opponents`
(`Board.opponents`), as the removal number reads a timed kill over several opponents
(`Board.narrowing_basis`). Several targets read as one (a floor). A repeating use takes no
more of a kind than the board holds at its last turn of use (stated). The removal number's
measured level of a timed kill (`Board.kill_level`, a creature kill's) is not read.

The timing: a one-shot is cast at its ordinary turn, not held (a floor; decision 7 reads
it timed). A one-shot its player times (`impact.timed`) reads the share at the cast turns
the shared arrival gives; the owner's decision reads a one-shot TIMED (cast on the first
turn a target exists: a targeted spell is cast with its target, CR 601.2c: "The player
announces their choice of an appropriate object or player for each target the spell
requires"; an illegal proposal is undone, 601.2e). That reading needs the share of games in
which a nontoken target has appeared by each own turn, which the run's tables do not hold;
until it is measured the cast-turn share is a STATED FLOOR: status `stated`, word "stated:
a floor: read at its cast turn, not held for a target".

On Brawl and Commander (the run's carry marks): the share carries as a FLOOR; the counts do
not, so a sweep there is UNSIZED, "unsized: a sweep's count is limited's alone" (the owner's
rule: a figure only for what it was measured on); limited keeps its mean count; an
each-player edict (Smallpox) is no sweep and keeps its carried share; battles carry
nothing. A part's status: `measured` (limited, one measured share or count, not a timed
one-shot), `carried`, `stated` (a timed one-shot's floor, a split over groups measured
apart); the worst over the card's links.

Left at 0 with a word (`NoncreatureRemoved.left`): damage to a planeswalker or a battle
(CR 120.3c, 120.3h: loyalty and defense counters, which the replays do not record); a link
of no type; a narrowing the supply cannot read (a mana value, a land type, a same-name
rider); a rider on one object; the kinds of an `Or` arm whose own narrowing the leave
links drop (below).

### The Or-arm hold (fix round 1, item 1)

`deaths._narrowing` keeps what every arm of an `Or` target asks, so an arm's own narrowing
is lost: Boseiju, Who Endures's "target artifact, enchantment, or nonbasic land an opponent
controls" read ANY land (0.518 a seen copy on limited, where its text allows a nonbasic
one, about 0.157). The shared `_narrowing` is left alone (its fix moves 92 cards' leave
links, a scored slice of its own). A new link fact, `DeathLink.arms_dropped`
(`deaths._arms_dropped`, by structure: the core types of each `Or` arm whose own
narrowing the flattened `narrowed` lacks, `""` for an arm of no core type), is read by
this number only: those kinds read 0 with "unsized: an Or target's arm whose own narrowing
the links drop (its kinds)", and the other arms' kinds stay sized, since the fact names the
dropped arm's types (Boseiju keeps its artifact and enchantment arms: 0.312 on limited,
from 0.830); an arm of no core type, or a `Permanent` arm, leaves the whole link unread
(Cryoclasm's "Plains or Island", Sink into Stupor's "spell or nonland permanent"); a
creature arm is the removal number's and changes nothing here (Banishing Slash's "tapped
creature", Everything Comes to Dust). The fact is set on links of 68 census cards (33
played); 32 of the played are alternatives that read 0 now (Sink into Stupor 0.863 on
Commander, Commit // Memory 0.755, Talion's Throneguard 0.883, Press the Enemy 0.841),
Boseiju the one own part (`movers.txt`).

### The split with the removal number

The supply run's rule ("NOT COUNTING ONE CREATURE TWICE"): a link the removal number does
not count (`creature` false) is this number's: its kinds in `Removed.kinds`, and, where it
names artifacts or enchantments and no "noncreature", the artifact and enchantment
creatures it takes in `Removed.creatures` ("a creature removed": no other number counts
them; Abrade's "Destroy target artifact" takes an artifact creature 0.064 a seen copy on
limited, past its 0.143 noncreature artifacts). A link the removal number counts (it can
name a creature: "another target nonland permanent", "target permanent", "target creature
or planeswalker") reads ONLY the noncreature supply here, in `Removed.alternative`: the
same uses the removal number counts as creatures, read on what else they can take, an
alternative to its creature and never added to it, and no coverage of its own. Tested
(`test_a_target_nonland_permanent_is_the_removal_numbers`): Oblivion Ring's own part is 0,
its alternative 0.279 noncreature permanents on limited beside the removal number's 0.737
creatures, and no link is counted by both. The modes of one ability are each number's own
alternatives: Abrade's damage mode is the removal number's, its artifact mode this
number's; neither number adds the other's.

### The census (`census.py`, `census.txt`; the whole bulk, 35,447 cards, 40 s)

As built (before fix round 1; since then a sweep reads 0 on Brawl and Commander, a timed
one-shot is stated, and one target reads 1 - (1 - s)^3 on Commander: `movers.txt`):

2,869 bulk cards hold a leave link that can take an opponent's noncreature permanent;
1,131 are in the played pool. This number's own part is sized on 813 bulk cards and 281
played (196 artifact, 148 enchantment, 19 planeswalker on limited and 20 on Brawl and
Commander, 10 battle on limited and none carried, 60 land; 212 with A/E creatures), 3.31% of
played nonland and 2.23% of land weight; 355 more played cards have an alternative only.
Statuses (limited): 122 measured, 159 stated; Brawl and Commander 122 carried, 159 stated.
The largest on Commander: Smallpox 2.58 (lands), Restore Balance 2.53, Armageddon 2.53,
Sylvan Primordial 2.47, Planetary Annihilation 2.45, Fall of the Thran 2.36, Ori, Plate
Stacker 1.64; on limited: Armageddon 3.94 lands, Planetary Annihilation 3.80, Fall of the
Thran 3.24, then single-target land and A/E removal near 0.75. Left at 0: 423 played cards
with damage to a planeswalker or battle (most inside abilities the removal number already
covers: "any target"), 13 with an unread narrowing, 2 with a rider.

The absurd list, for the owner (`census.txt`, end):
1. Boseiju, Who Endures read ANY land (0.52 a seen copy on limited) for "nonbasic land an
   opponent controls": the leave links drop an `Or` arm's own narrowing
   (`deaths._narrowing`). Held since fix round 1 (the Or-arm hold): its land arm reads 0.
2. A targeted land removal of either side reads your own land on "yours" (Strip Mine 0.71
   on limited; 48 cards), as the removal number reads your own creature for "target
   creature".
3. Land events dwarf the rest: Armageddon removes 3.94 lands a game on limited against an
   A/E removal's 0.27; the events are right by the rules, the worth is not this number's.
4. On Commander a sweep reads the share with at least one, times three (Armageddon 2.52
   against 3.94 on limited). Smallpox is an each-player edict, read right. Since fix round
   1 a sweep is unsized on Brawl and Commander.
5. "Destroy target noncreature permanent" and "target permanent" read a land as a target
   once no other kind is there (Terastodon 0.34; Vindicate's alternative 0.49 of lands).
6. Decimate takes only its best link (the removal number's rule for one ability's links).

### Hand values (`hand_values.py`, `hand_values.txt`: the data files alone; tests at ±5e-5)

| card | board | hand | code |
|---|---|---|---|
| Abrade, "Destroy target artifact." | limited | artifact 0.14270, A creature 0.06445 | equal |
| Abrade | commander | one target among 3 boards: 0.39030, 0.12391 (0.16161, 0.07105 before fix round 1) | equal |
| Disenchant | limited | artifact 0.14270, enchantment 0.12261 (the A/E union less the artifact), creatures 0.05671 + 0.01130 | equal |
| Farewell (the artifact mode, whole) | limited | 0.18893 + 0.11023 (the enchantment mode's 0.23579 smaller) | equal |
| Farewell | commander | unsized since fix round 1 (3 × share 0.54136 + 0.32147 before) | 0 |
| Sheoldred's Edict, the planeswalker mode | limited / commander | 0.00321 / 0.01150 | equal |
| Strip Mine | limited | land 0.75106 | equal |
| Oblivion Ring (alternative) | limited | planeswalker 0.00315, battle 0.01059, artifact 0.14329, enchantment 0.12145 | equal |
| Oblivion Ring (alternative) | commander | 0.00981, 0, 0.36136, 0.18743 (one target among 3 boards) | equal |
| Strip Mine, your own side | limited | 0.70671 (against theirs 0.75106) | equal |
| Vindicate (alternative, the aim order: a land last) | limited / commander | artifact 0.15374, land 0.48842 / 0.41273, 0.22276 | equal |

A hand value sums each one-shot's arrival row (`data/arrival.json`) over own turns 1..20
times the supply's share or mean at the start of that turn. The review re-derived 48 hand
cells on three boards, all equal to the code (`drafts/review-noncreature-removal.md`).

### The proof

As built: `impact.py`, `deaths.py` and every file the tuner reads untouched (the diff added
`noncreature_impact.py`, the data file and the coverage worker's leave row); the quick
comparison against main's baseline `9e64a5ce…`: "QUICK READING: nothing the tuner reads moved, as far as a quick dump can see" (NUMBERS: 35,447 cards, cards moved per value none; LINK FACTS 0 differ; LANES 0 changed; need pages 0 changed on both boards; links code equal to the baseline's; `quick-verdict.txt`). Tests: 15 tests (20 cases) in `test_links_noncreature_impact.py` and 8 cases in `test_links_noncreature_supply.py`; thirteen mutations each fail at least one test (`mutations.txt`; M13, the use's chance, failed none until its test was added). The whole mtg-utils suite: 17,153 passed, 973 skipped, 1 failed, the known SIGINT case `test_an_interrupt_keeps_the_lock_and_starts_nothing[2]` of a suite started as a shell background job (the backlog's entry; it passes alone: 4 passed); the whole deck-forge suite: 3,023 passed. The standing checks (`standing-checks-5b23c026-dirty.txt`): PASS (a/b 40 PASS, c PASS).

Fix round 1 (the review `drafts/review-noncreature-removal.md`; the branch rebased onto
main `dc6b44ce`; its baseline `bd63a37f…`): `deaths.py` gains the link fact `arms_dropped`
(read by this number only) and `impact.py` is untouched. The quick comparison: "UNVERIFIED
(changed from the baseline: deaths.py): QUICK READING: nothing the tuner reads moved, as far
as a quick dump can see" (NUMBERS: 35,447 cards, cards moved per value none; LANES 0
changed; need pages 0 changed on both boards; LINK FACTS 9,888 cards differ, every one by
the new key alone: with `arms_dropped` set apart, 0 differ, and 241 bulk cards hold a
non-empty one, `facts_cmp.txt`; `quick-verdict-fix1.txt`). Census movers (`movers.txt`,
played pool): the Or-arm hold 33 cards (Boseiju's own part 0.830 → 0.312 on limited, 32
alternatives to 0); a sweep unsized on Brawl and Commander 21 (Armageddon 2.525 → 0,
Farewell 0.863 → 0 on Commander; limited unchanged); the timed floor's status 262; one
target among three boards 545 on Commander (Abrade 0.233 → 0.514, Field of Ruin 0.282 →
0.587). Tests: 18 tests (24 cases) in `test_links_noncreature_impact.py`, 8 in
`test_links_noncreature_supply.py`; nineteen mutations each fail a test
(`mutations-fix1.txt`; the review's surviving M2, your own side read as theirs, and M5, a
land aimed first, now fail). The whole mtg-utils suite 17,217 passed, 973 skipped, none
failed; deck-forge 3,023 passed; the standing checks PASS
(`standing-checks-54823abe-dirty.txt`).

### BEFORE ANYTHING READS THIS NUMBER

- The timing: a one-shot is read at its ordinary cast turn; the owner's decision 7 reads a
  one-shot TIMED; the cumulative share of games with a target by each turn is unmeasured.
  The review's figures on limited: Disenchant about 0.49 held for a target against 0.333 as
  built; Abrade about 0.28 against 0.207. Every timed one-shot here is a stated floor.
- On Commander a targeted use reads one target among three opponents' boards,
  `1 - (1 - s)^3` of limited's one-board share (since fix round 1; before it, one
  opponent's board): a floor carried.
- Limited's supply is THIN and SET-DEPENDENT: the opponent's A/E share at the start of own
  turn 5 runs from 0.107 (DMU) to 0.533 (DSK) by set; planeswalkers are under 1%, battles
  MOM's alone.
- Brawl and Commander carry limited's share as a FLOOR (a table with more opponents and
  Sol Rings is far above it) and no count: a sweep is unsized there, and every Commander
  figure is a floor until engine games count opposing noncreatures.
- Each kind's worth is stated later and counted apart (the owner's decision); a land's worth
  in mana waits on the design's A.2 and a measured opponent land drop.
- The split over kinds is stated (independence between groups, an aim order).

### What stays known wrong

- The Or-arm hold leaves out a dropped token the supply could read (`Non:Land`: Sink into
  Stupor, Commit // Memory, Press the Enemy, Talion's Throneguard; `Subtype:Vehicle`: Momentum
  Breaker), names an alternative it holds in no word, and is set only on links `deaths._link`
  builds.
- Decimate takes only its best link (a land at 0.738 on limited), under the shared "best
  within one ability" rule; a use of several targets reads as one (Hex-like noncreature
  removal under-read).
- Strip Mine's own side: 0.71 of your own lands a seen copy on limited, the removal
  number's "either" convention (a targeted removal is read on your own side too), printed
  apart and never netted: listed for the owner.
- Land events dwarf the other kinds (Armageddon 3.94 lands a game on limited against an
  A/E removal's 0.27): right as events by the rules; a land removal's worth is the owner's,
  later.
- `ae` includes artifact and enchantment lands (about 0.002 of states), so an enchantment
  read as the A/E union less the artifact share holds them.
- The Or-arm hold leaves a whole link unread where an arm names no core type or every type
  (Cryoclasm, Sink into Stupor's alternative); the shared `_narrowing` fix is its own slice.
- A modal spell's modes are each number's alternatives: a card whose modes can all be
  chosen (Farewell, "one or more") reads its best mode.
- A repeating use's cap is the board's count at its last use (what the opponent replays is
  unread).
- An "instead" on a repeating ability reads its arms at their chance (the removal number's
  G57 ceiling, `upgrade_worths`, is not read here).
- Damage to a planeswalker or battle has no value (loyalty and defense unrecorded).
- The status of a card is the worst over its links, not of the link the sum chose.

### Coverage

After fix round 1 (`coverage-summary-fix1.txt`, this tree's full `--noneeds` dump of
`54823abe` against main's baseline `bd63a37f…`): nonland covered 3,806 → 3,919 cards
(+113), 40.0% → 41.5% of play weight (+1.58%), none lost; 14 of the as-built +127 leave
covered (sweep-only cards: their sweeps on the Brawl board read 0 with "unsized: a sweep's
count is limited's alone", 17 cards, 0.29%: Farewell, Cleansing Nova, Armageddon); by
worst input, carried 89 → 91 and stated 2,417 → 2,547 (the timed floor is stated); lands:
the same 9 (2.23%) partly → covered resting on the land drop, Boseiju, Who Endures among
them (its artifact and enchantment arms stay sized).

As built (before fix round 1):

`proof-kit coverage --summary` of this tree's full `--noneeds` dump (`5b23c026`) against
main's baseline `9e64a5ce…` (`coverage-summary.txt`): nonland covered 3,807 → 3,934 cards
(+127), 40.0% → 41.8% of play weight (+1.80%), none lost (99 partly → covered: Sheoldred's
Edict, Abrade, Farewell, Kogla, the Titan Ape, Haywire Mite; 28 unread → covered:
Disenchant, Fracture, Naturalize, The Elderspell, Stone Rain; 28 unread → partly); by worst
input, carried 66 → 89 and stated 2,444 → 2,540 (the one-target split over kinds is
stated), unknown 1,292 → 1,300; lands: 9 lands (2.23% of land weight: Boseiju, Who Endures,
Field of Ruin, Demolition Field, Dust Bowl, Ghost Quarter) go from partly to covered resting
on the land drop. The design's estimate was 133 cards (1.81% / 2.23%). "leave: not counted"
keeps 298 nonland cards (2.81%): blinks, self-exiles returned transformed, payments and
the card's own stay (the design's A2 to A4), loyalty and defense damage, unread narrowings;
one link reads "carried: battles carry nothing" (Final Act).

### Merged (2026-12-16)

- The independent review (`drafts/review-noncreature-removal.md`) with 48 hand cells from the
  file, each equal to the code's (limited: Disenchant 0.1427 artifacts and 0.1226
  enchantments; Abrade's artifact mode 0.1427 and 0.0645 artifact creatures; Farewell's
  0.1889 and 0.1102, on Commander 0.5414 and 0.3215; Strip Mine 0.7511 lands; Oblivion Ring's
  alternative 0.1433 and 0.1215), and its verification of the fix round, by a reviewer who
  did not write the slice: NOT YET (Boseiju, Who Endures read any land; a sweep's count was
  read on boards it does not carry to; a one-shot read at its cast turn was called
  measured), then MERGE AFTER TEXT FIXES, the wording applied.
- The owner's decisions of 2026-12-16: noncreature removal is counted as EVENTS now and gets
  A STATED WORTH PER KIND later, counted apart; and the standing rule on borrowed figures.
  The coordinator's G193: a one-shot is TIMED by the owner's decision on reanimation; until a
  follow-up reads the measured "a target has appeared" share (measured since, and re-derived
  equal: 0.562 of games reaching own turn 3: `impact/noncreature-supply/report.txt`, section
  8), the cast-turn share stands as a STATED FLOOR.
- The measurement behind the file (`impact/noncreature-supply/`): planned, its plan
  independently checked, run (one known answer that stopped it was ruled on its own
  population), and its figure re-derived blind and equal (0.319009 = 5,303,599 of
  16,625,212).
- The merge gate on `d3ce5def` (on main `4f5d2eff`, after a rebase whose one conflict, the
  coverage registry's two new blocks, the coordinator resolved by keeping both): the whole
  pool compared with main's baseline: no number, link value, lane or need page moved on any
  of 35,447 cards (no scoring run); the link facts differ on 9,888 cards by the ONE new key
  `arms_dropped` (the coordinator's whole-pool comparison with that key set aside: 0 rows
  differ; the reviewer's sample of 440 links: 0); the source stamp equal; CI's checks
  passed.
- Coverage (`proof-kit coverage --summary --against` main's baseline, the rows made with
  this slice's own kit): played nonland cards covered by a number 34.5% to 35.6% of cards
  (3,849 to 3,962) and 40.2% to 41.8% of play weight: 113 cards newly covered (Disenchant,
  Abrade, Sheoldred's Edict), none leaving; unread 12.6% to 12.3%; 9 lands newly covered
  (Boseiju, Field of Ruin, Ghost Quarter: the land-drop line 76.3% to 78.6% of played land
  weight).
- Nothing reads `permanents_removed` but the coverage row.

