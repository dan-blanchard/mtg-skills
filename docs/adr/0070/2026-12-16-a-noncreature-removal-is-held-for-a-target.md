## Amendment, 2026-12-16: a noncreature removal is held for a target

The count of noncreature removals (ADR-0070's amendment of that name) read a timed one-shot
at its ordinary cast turn: the share of boards with a target on the turn the copy is cast.
That reading was a STATED FLOOR, the first item of its "BEFORE ANYTHING READS THIS NUMBER".
This slice reads it HELD, on limited's board. Outputs:
`~/mtg/tuner-work/cause-graph/impact/noncreature-held/` (the fix round's in its `fix-round/`).

### The decision it reads

The owner's decision of 2026-12-16: a one-shot is TIMED, "cast on the first turn a target
exists" (the reanimation ruling, carried to every one-shot). A targeted spell is cast with
its target: CR 601.2c, "The player announces their choice of an appropriate object or
player for each target the spell requires"; CR 601.2e, "If the proposed spell is illegal,
the game returns to the moment before the casting of that spell was proposed".

### The measurement and its re-derivation

The supply run's extension (`impact/noncreature-supply/report.txt`, section 8; `nch.py`,
`ncht.py`). For a removal first castable on own turn c (1..8), it reports, per side, kind
and moment:
- the share of games REACHING own turn c in which a nontoken target exists on SOME own
  turn from c to 20 (the held share);
- the turn the target first appears;
- the share in which none ever does (the game ended first, or none by turn 20).

The kinds are art, ench (Auras and Sagas in), ae, pw, nonbasic land, nlnc (every nonland
noncreature kind: artifact, enchantment, planeswalker, battle) and the floor. The moments
are START (the start of own turn t), INSTANT (that start, or the end of the opponent's
turn after it) and END. The shares are conditional on reaching c ONLY.

The re-derivation was blind and EQUAL (`impact/rederive-noncreature-held/answer.txt`). Of
the games reaching own turn 3, the opponent has a nontoken noncreature artifact or
enchantment at the start of some own turn 3 to 20 in 9,562,075 of 17,005,722 games,
0.562286. The single-turn share at turn 3 on the same games is 0.152167.

`data/noncreature_supply.json` gains a `held` block. It was written by
`impact/noncreature-supply/noncreature_inputs.py`, re-run on the run's files as they are
now (76 sources, each with its sha256), and its digest is re-pinned (`302ed3c8…`). Known
answers (all PASS):
- the re-derived 0.562286 and single-turn 0.152167;
- the earlier 0.319009;
- at t = c, the first-turn share equals the supply's single-turn share (0 of 192 cells
  differ);
- the run's own held json (0 of 4,592 cells differ);
- held = the sum of the first-turn shares, and held + never = 1.

### The formula (`noncreature_impact.held_board`)

A TIMED SINGLE-TARGET REMOVAL is one that passes the removal number's own test for a timed
kill (`impact._levelled`, called, not cloned): a one-shot its player times (a spell, the
card's own enters or cast trigger, an ability counted once: Field of Ruin's), no sweep, no
edict. A REPEATABLE ability (one the number also reads repeating, `impact._at_its_rate`)
is never held (G195), whatever its once reading.

events = Σ_c a(c) × H_m(c)

- **a(c):** the copy's arrival on own turn c, from the shared machinery
  (`impact.uses_by_turn`: `Board.arrival`'s share of seen copies cast on c). It weighs
  reaching c.
- **H_m(c):** the held share from c for the link's union of kinds, at the moment its speed
  gives. `impact._at_instant_speed` gives the instant window; otherwise the start of own
  turn is read. A copy arriving past own turn 8 reads c = 8's row: the run measured c = 1..8,
  and the held share is flat in c (0.55 to 0.56 for an A/E target).

The A/E union is measured; its split is a stated priority: an artifact if one ever appears
from c, else the enchantment (the held use goes to the first target, which may be an
enchantment). The nonland
noncreature union's split is stated: planeswalker, artifact and enchantment from their own
held shares, a battle the rest, scaled to H(nlnc).

The held reading is LIMITED'S ALONE. The first build lifted it on Commander (and Brawl)
over the opponents' boards, `1 - (1 - H)^opponents` (about 0.91 a cast for an A/E target),
as three independent boards. It is not independent: limited's 1 − H is almost all "the game
ended" (0.4234 of 0.4244), an end the three boards share; the lift cubes limited's game
length. The coordinator's G194 (from the review's D): on Brawl and Commander the held
reading is UNSIZED, with the word "unsized: held for a target: no data for this board (the
held share is limited's), so the single-turn reading at its cast turn", and the card keeps
main's single-turn reading there, a stated floor, until a Commander board counts
noncreature permanents over a game.

Read the single-turn share at the cast turn instead (unchanged, a STATED floor with the word
"stated: a floor: read at its cast turn, not held for a target") where:
- the held reading measures no union for the kinds (any land, a subtype such as Equipment
  or Aura, a planeswalker with an artifact or enchantment, a battle on a carried board);
- the use is an edict, or a sweep;
- the board is Brawl or Commander (G194).

The A/E creatures past the held union: the single-turn creature share scaled to the part the
held union leaves, stated: per use, `creatures × (1 − H_union) / (1 − s_union)`, never past
`1 − H_union`, so the parts of one use never sum past one permanent.

An untimed use (a repeating trigger, a repeating activated ability) keeps the single-turn
share on each turn of use, measured. In the first build a repeatable use whose
once-ceiling was held could read its repeating reading instead (Goblin Tinkerer 0.095 ->
0.129, Miracle Worker 0.082 -> 0.187); since G195 a repeatable ability never reads the held
share, so its once reading is main's. The same reading applies on your own side's rows for
a removal aimed at your own permanent.

| input | limited | Brawl | Commander |
|---|---|---|---|
| a(c), the arrival | measured (E29) | modelled with limited's hold | modelled with limited's hold |
| H(c), the held share | measured for a card in hand; carried for an activated or turned-face-up use of a permanent | unsized (G194): the single-turn floor | unsized (G194): the single-turn floor |
| the A/E split of the held union | a stated priority over a measured union | not read | not read |
| the nlnc split | stated | not read | not read |
| A/E creatures past a held union | the single-turn share scaled to what the held union leaves, stated | not read | not read |

### The trap: the game's length counted once

H(c) is conditional on the game reaching c only. A game that ends before a target appears is
a game with no target, and a(c) already weighs reaching c. The number must not weigh
reaching a later turn t again. By hand, on Disenchant (limited, theirs, instant;
`length_once.py`, `length_once.txt`):
- arrival mass: 0.78226 casts per seen copy;
- counted once (the number): Σ a(c) H(c) = 0.44626 artifacts or enchantments a seen copy;
- weighing reaching t again (the trap): 0.41614.

The reviewer's rough 0.49 held, against 0.333 at the cast turn, differs in three ways:
- it added the A/E creatures (0.068, the single-turn floor here; past the held union since
  the fix round, 0.04682);
- the arrival mass is 0.78, so copies never cast count nothing;
- the held share is per game reaching c, so the games that end first count as none.

Disenchant reads 0.44626 + 0.04682 creatures = 0.49309 on limited (0.514 in the first build,
its creatures past the single-turn union), against 0.333 before.

### Hand values (`hand_values.py`, `hand_values.txt`, the data files alone; tests at ±5e-5)

| card | board, side | before | after |
|---|---|---|---|
| Disenchant (instant) | limited, theirs | art 0.14270, ench 0.12261 | 0.24160, 0.20466 |
| Disenchant | commander, theirs | 0.39030, 0.20232 | unchanged (G194) |
| Disenchant | limited, yours | 0.12752, 0.10365 | 0.23212, 0.18908 |
| Abrade's artifact mode | limited / commander | 0.14270 / 0.39030 | 0.24160 / unchanged |
| Naturalize | limited, theirs | 0.14270, 0.12261 | 0.24160, 0.20466 |
| Containment Breach (a sorcery: the start of own turn) | limited | 0.14904, 0.12964 | 0.22957, 0.19543 |
| Reclamation Sage (its enters trigger: the start) | limited | 0.14194, 0.11774 | 0.25351, 0.21404 |
| Qasali Pridemage, Aura of Silence (an ability counted once: carried) | limited | | 0.27129, 0.22746; 0.24903, 0.21076 |
| Oblivion Ring's alternative (nlnc) | limited | pw 0.00315, battle 0.01059, art 0.14329, ench 0.12145 | 0.00995, 0.00441, 0.24325, 0.20614 |
| Oblivion Ring's alternative | commander | 0.00981, 0, 0.36136, 0.18743 | unchanged |

The first build's Commander values (Disenchant 0.58055, 0.21787; Reclamation Sage 0.59609,
0.22774) were its lift, removed by G194. The A/E creatures past the held union (the fix
round's `fix-round/hand_values.py`): Disenchant 0.03887 + 0.00795 on limited (0.05671 +
0.01130 before), Reclamation Sage 0.04137 + 0.00801, Abrade's artifact creature 0.05542
(0.06445). Abrade's modes stay the two numbers' alternatives. Fracture (an artifact, an enchantment or
a planeswalker) and Acid Web Spider (an Equipment) keep the floor.

### The census (`census_cmp.py`, `census.txt`; main 21bbbfe5's code before)

The first build's census. On limited, 281 played cards are sized. The ratio of after to
before:
- 105 unchanged (sweeps, lands, edicts); repeatable abilities moved: 5 on limited (G195
  stops it);
- median 1.36;
- 7 past 2.5 (Haywire Mite 0.194 → 0.517, Felidar Cub and Kami of Ancient Law 0.134 →
  0.338: activated once, held from an early arrival).

Kinds-part statuses on limited move from 264 stated / 17 measured to 92 stated / 189
measured; on Brawl and Commander from 245 stated / 16 carried to 70 stated / 191 carried.
Alternatives: median ratio 1.44 on limited, 1.00 on Commander (most are battle-holding
nlnc unions there).

For the owner: on Commander, 14 single-target creatures and spells read 0.90 to 0.94
permanents a seen copy (Reclamation Sage 0.920, Leonin Relic-Warder 0.932, Cathar Commando
0.938, from about 0.59 to 0.65): with their A/E creatures they exceed one permanent a cast
(the review's F: Reclamation Sage 0.920 against 0.901 casts), not only nearly one. G194
removed the lift; the fix round reads the creatures past the held union.

### The fix round (the review `drafts/review-noncreature-held.md`; G194, G195)

The independent review found the file and the formula right, and four faults in the code:
1. **Commander's lift (G194).** `held_board` reads limited's board alone; elsewhere a held
   use keeps the single-turn reading with the unsized word above. Why: 1 − H is limited's
   game length, shared by every board of one game, and Commander has no noncreature supply
   of its own.
2. **One use past one permanent (the review's F).** The A/E creature part was read past the
   single-turn union (about 0.6 left), not the held union (about 0.08 left on the first
   build's Commander). It is now scaled to what the held union leaves and capped there:
   per use, the kinds and the creatures sum to at most one permanent.
3. **Repeatable abilities (the review's G, H; G195).** A link the number also reads
   repeating (`impact._at_its_rate` gives a reading) is never held. Why: its once reading is
   only the ceiling on its repeating reading, and a raised once-ceiling let the lesser of
   the two switch over (five limited cards moved; Goblin Tinkerer stated -> measured).
4. **A permanent's one-use ability (G195, the review's C).** An ability counted once
   (`activated`, `granted:activated`: Haywire Mite, Cathar Commando, Aura of Silence,
   Qasali Pridemage, Field of Ruin) and every trigger that waits on the battlefield read
   the same held share marked CARRIED, with the word "carried: held for a target: a
   permanent's one-use ability waits on the battlefield; the held share was measured for a
   card held in hand". Why: the run measured a card held in HAND; a permanent must also
   survive on the battlefield. A spell stays measured, and so does a trigger whose event
   is the card's own arrival or a moment from hand (`_FROM_HAND`: its own enters, its
   cast, cycling, CR 702.29c; mutate, CR 702.140d; exploit, CR 702.110b; and a Saga's
   chapter I, CR 714.3a). The predicate is STRUCTURAL (the verification's point 5): a
   trigger is carried unless its delivery is one of those, so a new trigger kind is
   carried by default, never silently measured (a face-up trigger, Ainok Survivalist;
   monstrosity, Protector of the Wastes, 0.3376 a seen copy, carried since). Of the
   verification's 14 cards (`fix-round/offer14.py`, `offer14.txt`) 1 reads a carried held
   use, 13 stay measured (their held use is a chapter I, an enters or a cast; their attack,
   combat-damage, upkeep and granted triggers are not timed, so never held); across the
   bulk only Protector of the Wastes moves, in status alone.

The census of the fix round (`fix-round/census_cmp.py`, `census.txt`: the first build's walk
`census.py` on this tree against main 21bbbfe5's rows; 1,131 played cards holding a link
this number reads):
- Brawl and Commander: 0 cards differ from main in values, 0 in statuses.
- Limited: 405 differ, every one with a held word (a timed single-target held use); 274 in
  status. Held on limited: 659 bulk cards measured (355 played), 99 carried (56 played).
- The largest single-target total a seen copy beside its uses (`casts.py`): limited Price of
  Freedom 0.782 / 0.782, Brawl Price of Freedom 0.810 / 0.813, Commander Smallpox 2.580 /
  2.602 (an edict of each player). One card passes its probe's uses: Kappa Tech-Wrecker on
  Commander, 0.629 / 0.607, equal to main's reading (the probe reads a link's uses without
  the wait routes the number weighs: its ninjutsu route).
- The five highest limited ratios after / before: Graf Reaver 4.78 (0.002 -> 0.012), The
  Elderspell 3.01, Cut Short 2.89, Haywire Mite 2.66 (0.194 -> 0.517, carried), Keening
  Apparition 2.50 (0.134 -> 0.335, carried).

### The proof

`impact.py` and `deaths.py` are untouched; the diff is `noncreature_impact.py`, the data
file and the tests. The quick comparison against main's baseline `b89d7829…` (`quick-verdict.txt`): "QUICK
READING: nothing the tuner reads moved, as far as a quick dump can see" (NUMBERS: 35,447
cards, cards moved per value none; LINK FACTS 0 differ; LANES 0 changed; need pages 0
changed on both boards; links code equal to the baseline's). Tests: 20 tests (34 cases) in
`test_links_noncreature_impact.py`, 7 tests (11 cases) in `test_links_noncreature_supply.py`. Ten mutations
each fail a test (`mutations.txt`): no held reading; every use at the start; one
opponent's share on Commander; the enchantment its own held share; the creatures dropped;
every copy held from turn 1; a battle held on a carried board; any land as nonbasic; the
creature part measured; no nlnc union. The whole mtg-utils suite: 17,285 passed, 973 skipped, none failed. Deck-forge: 3,023
passed. The standing checks: PASS (`standing-checks-9ca78345-dirty.txt`).

The fix round (`fix-round/`): the diff is `noncreature_impact.py` and its tests again. The
quick comparison against the same baseline (`fix-round/quick-verdict.txt`): "QUICK READING:
nothing the tuner reads moved, as far as a quick dump can see" (NUMBERS: 35,447 cards,
cards moved per value none; LINK FACTS 0 differ; LANES 0 changed; need pages 0 changed on
both boards). Tests: 24 tests (43 cases) in `test_links_noncreature_impact.py`. Five
mutations each fail a test (`fix-round/mutate.py`, `mutations.txt`): the held reading read
off limited's board (5 fail); the creatures past the single-turn union (6); a repeatable
once reading held, and the review's M3, the held share applied to a repeatable use (1 each:
Devout Harpist); a permanent's one-use ability read measured (2: Qasali Pridemage, Aura of
Silence). The whole suites and the standing checks are the coordinator's gate.

### BEFORE ANYTHING READS THIS NUMBER

- WHAT "HELD" ASSUMES: every copy is used on the first turn any target of its kinds exists.
  A player may hold it for a better target, never find the mana, or have cast it already on
  a creature (a modal card). It is an upper reading of use, the stated floor its lower one.
- The arrival a(c) is the cast curve of the card's class: when a copy is cast, standing for
  when it can first be. A copy that can be cast earlier than it is cast is held only from
  its cast turn: a floor on the held reading's start.
- On Brawl and Commander the held reading is unsized (G194): those boards read the
  single-turn floor at the cast turn until a Commander board counts noncreature permanents
  over a game.
- A permanent's one-use ability reads the held share CARRIED (G195): it must also survive
  on the battlefield until its target appears, which the run did not measure.
- Past own turn 8 a copy reads turn 8's held share (the run measured c = 1..8).
- The held reading reads EXISTENCE, not a cast: a target the opponent casts and loses
  within its own turn is not seen, nor one made and gone within yours (the report's
  extension, item 4).
- Limited's supply is THIN and SET-DEPENDENT: the held A/E share from turn 3 runs from 0.289
  (SOS) to 0.802 (DFT).
- Each kind's worth is stated later and counted apart (the owner's decision); a land's
  worth in mana waits on the design's A.2.

### What stays known wrong

- Any land, a subtype (Equipment, Aura, Vehicle, Saga) and a planeswalker beside an artifact
  or enchantment have no held union: the single-turn floor (Strip Mine, Acid Web Spider,
  Fracture).
- An edict and a sweep keep the floor at their cast turn.
- The A/E creatures past the held union: the single-turn creature share scaled to the part
  the held union leaves, stated.
- A trigger that waits on the battlefield (monstrosity, an attack or combat-damage trigger)
  reads carried; a Saga's chapter I, a cycling, mutate or exploit trigger fires from hand
  and stays measured. A heroic trigger ("Whenever you cast a spell that targets ~": Triton
  Cavalry) waits on the battlefield, but its link's facts are an own cast's
  (`triggered:cast_spell`, `own_moment`), so it reads measured.
- A link reads "Aura attached to a creature you control" as any enchantment (Miracle
  Worker, Devout Harpist, Savaen Elves; the backlog).
- The nonland noncreature union's split over kinds is stated.
- A card's status is the worst over its links and parts.
- The earlier slice's known wrongs stand (Decimate's best link, Strip Mine's own side, land
  events dwarfing the rest, `ae`'s artifact lands, the Or-arm hold's whole links).

### Coverage

`proof-kit coverage --summary` of this tree's full `--noneeds` dump (`9ca78345`) against
main's baseline `b89d7829…` (`coverage-summary.txt`, `coverage-summary-baseline.txt`):
- no card changes class (nonland covered 3,962, 41.8% of play weight; lands as before);
- the leave row's held links now note `carried` on the Brawl board where they noted
  `stated`, so the covered nonland cards' worst input moves: stated 2,603 → 2,594, carried
  90 → 96, unknown 1,264 → 1,267.

Few move: a held link's A/E creature part keeps its stated floor, and a link's input is the
worst over its parts (Abrade, Disenchant: still `stated` on the row).

The fix round: the row reads the Brawl board, where the held reading is unsized (G194).
The census finds 0 cards whose values or statuses differ from main 21bbbfe5 on Brawl, so
the row reads as main's and its note (`docs/proof-kit.md`) needs no change; the first
build's `carried` notes are gone. Not re-run.

### Merged (2026-12-16)

- The independent review (`drafts/review-noncreature-held.md`), by a reviewer who did not
  write the slice: the file equal to the run's section 8 on all 336 cells, four hand values
  equal to the code's to five places; NOT YET for the Commander lift, a count past the
  held union, repeatable abilities reading the held share, and permanents marked measured.
  The coordinator's G194 (no lift on Brawl or Commander: main's single-turn reading stays
  and the held part is unsized there) and G195 (a permanent's one-use ability and a trigger
  that waits on the battlefield read the held share carried; a repeatable ability never
  reads it) follow the owner's standing rules of the same day.
- Two fix rounds by a third agent: the first verified by the reviewer (their surviving
  mutation now fails a named test; Disenchant on limited 0.493 permanents a seen copy
  against 0.782 casts), the second (the waiting-trigger predicate, built as a default with
  a short list of from-hand events) by the coordinator, its four rule numbers checked.
- The merge gate on `2a75da92` (on main `122fef1c`): the whole pool compared with main's
  baseline: no number the tuner reads, link fact, lane or need page moved on any of 35,447
  cards (no scoring run); the source stamp equal; CI's checks passed.
- Coverage (`proof-kit coverage --summary --against` main's baseline, the rows made with
  this slice's own kit): no card changes class (41.8% of played nonland weight by a
  number; the count's creature-alternative floor stays each card's worst input, stated).
- Known wrong, listed above: a heroic trigger (Triton Cavalry) reads measured; the arrival
  curve stands in for the first castable turn; copies arriving past turn 8 read turn 8.
- Nothing reads `permanents_removed` but the coverage row and the readout.

