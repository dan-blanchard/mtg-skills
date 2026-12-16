## Amendment, 2026-12-16: a noncreature removal is held for a target

The count of noncreature removals (ADR-0070's amendment of that name) read a timed one-shot
at its ordinary cast turn: the share of boards with a target on the turn the copy is cast.
That reading was a STATED FLOOR, the first item of its "BEFORE ANYTHING READS THIS NUMBER".
This slice reads it HELD. Outputs: `~/mtg/tuner-work/cause-graph/impact/noncreature-held/`.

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
edict.

events = Σ_c a(c) × H_m(c)

- **a(c):** the copy's arrival on own turn c, from the shared machinery
  (`impact.uses_by_turn`: `Board.arrival`'s share of seen copies cast on c). It weighs
  reaching c.
- **H_m(c):** the held share from c for the link's union of kinds, at the moment its speed
  gives. `impact._at_instant_speed` gives the instant window; otherwise the start of own
  turn is read. A copy arriving past own turn 8 reads c = 8's row: the run measured c = 1..8,
  and the held share is flat in c (0.55 to 0.56 for an A/E target).

The A/E split is exact: artifact = H(art), enchantment = H(ae) − H(art). The nonland
noncreature union's split is stated: planeswalker, artifact and enchantment from their own
held shares, a battle the rest, scaled to H(nlnc).

On Commander (and Brawl), one target is aimed among the opponents' boards:
`1 - (1 - H)^opponents`. With H about 0.56 per opponent this gives about 0.91: a copy is
used in nearly every game it is cast. That is honest as the held reading (three independent
boards, each carrying limited's shorter game, a floor per board). It is also a CEILING OF
USE: it assumes every copy is spent on the first target there is.

Read the single-turn share at the cast turn instead (unchanged, a STATED floor with the word
"stated: a floor: read at its cast turn, not held for a target") where:
- the held reading measures no union for the kinds (any land, a subtype such as Equipment
  or Aura, a planeswalker with an artifact or enchantment, a battle on a carried board);
- the use is an edict, or a sweep;
- the part is the artifact or enchantment creatures past a held union.

An untimed use (a repeating trigger, a repeating activated ability) keeps the single-turn
share on each turn of use, measured. The same reading applies on your own side's rows for a
removal aimed at your own permanent.

| input | limited | Brawl | Commander |
|---|---|---|---|
| a(c), the arrival | measured (E29) | modelled with limited's hold | modelled with limited's hold |
| H(c), the held share | measured, re-derived | carried (a floor per board) | carried, `1 - (1 - H)^3` |
| the A/E split | exact from the measured unions | carried | carried |
| the nlnc split | stated | carried, stated | not read (battles carry nothing): the single-turn floor |
| A/E creatures past a held union | the single-turn share, stated | stated | stated |

### The trap: the game's length counted once

H(c) is conditional on the game reaching c only. A game that ends before a target appears is
a game with no target, and a(c) already weighs reaching c. The number must not weigh
reaching a later turn t again. By hand, on Disenchant (limited, theirs, instant;
`length_once.py`, `length_once.txt`):
- arrival mass: 0.78226 casts per seen copy;
- counted once (the number): Σ a(c) H(c) = 0.44626 artifacts or enchantments a seen copy;
- weighing reaching t again (the trap): 0.41614.

The reviewer's rough 0.49 held, against 0.333 at the cast turn, differs in three ways:
- it added the A/E creatures (0.068, the single-turn floor here);
- the arrival mass is 0.78, so copies never cast count nothing;
- the held share is per game reaching c, so the games that end first count as none.

Disenchant reads 0.44626 + 0.06801 creatures = 0.514 on limited, against 0.333 before.

### Hand values (`hand_values.py`, `hand_values.txt`, the data files alone; tests at ±5e-5)

| card | board, side | before | after |
|---|---|---|---|
| Disenchant (instant) | limited, theirs | art 0.14270, ench 0.12261 | 0.24160, 0.20466 |
| Disenchant | commander, theirs | 0.39030, 0.20232 | 0.58055, 0.21787 |
| Disenchant | limited, yours | 0.12752, 0.10365 | 0.23212, 0.18908 |
| Disenchant | commander, yours | 0.14516, 0.12050 | 0.25718, 0.20988 |
| Abrade's artifact mode | limited / commander | 0.14270 / 0.39030 | 0.24160 / 0.58055 |
| Naturalize | limited, theirs | 0.14270, 0.12261 | 0.24160, 0.20466 |
| Containment Breach (a sorcery: the start of own turn) | limited / commander | 0.14904, 0.12964 / 0.40699, 0.21115 | 0.22957, 0.19543 / 0.56405, 0.21841 |
| Reclamation Sage (its enters trigger: the start) | limited / commander | 0.14194, 0.11774 / 0.36639, 0.18965 | 0.25351, 0.21404 / 0.59609, 0.22774 |
| Oblivion Ring's alternative (nlnc) | limited | pw 0.00315, battle 0.01059, art 0.14329, ench 0.12145 | 0.00995, 0.00441, 0.24325, 0.20614 |
| Oblivion Ring's alternative | commander | 0.00981, 0, 0.36136, 0.18743 | unchanged (battles carry nothing: the floor) |

The A/E creatures are unchanged everywhere (Disenchant 0.05671 + 0.01130 on limited).
Abrade's modes stay the two numbers' alternatives. Fracture (an artifact, an enchantment or
a planeswalker) and Acid Web Spider (an Equipment) keep the floor.

### The census (`census_cmp.py`, `census.txt`; main 21bbbfe5's code before)

On limited, 281 played cards are sized. The ratio of after to before:
- 105 unchanged (sweeps, lands, edicts);
- median 1.36;
- 7 past 2.5 (Haywire Mite 0.194 → 0.517, Felidar Cub and Kami of Ancient Law 0.134 →
  0.338: activated once, held from an early arrival).

Kinds-part statuses on limited move from 264 stated / 17 measured to 92 stated / 189
measured; on Brawl and Commander from 245 stated / 16 carried to 70 stated / 191 carried.
Alternatives: median ratio 1.44 on limited, 1.00 on Commander (most are battle-holding
nlnc unions there).

For the owner: on Commander, 14 single-target creatures and spells read 0.90 to 0.94
noncreature permanents a seen copy (Reclamation Sage 0.920, Leonin Relic-Warder 0.932,
Cathar Commando 0.938, from about 0.59 to 0.65). The held share saturates three boards:
nearly one a cast.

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

### BEFORE ANYTHING READS THIS NUMBER

- WHAT "HELD" ASSUMES: every copy is used on the first turn any target of its kinds exists.
  A player may hold it for a better target, never find the mana, or have cast it already on
  a creature (a modal card). It is an upper reading of use, the stated floor its lower one.
- The arrival a(c) is the cast curve of the card's class: when a copy is cast, standing for
  when it can first be. A copy that can be cast earlier than it is cast is held only from
  its cast turn: a floor on the held reading's start.
- On Commander one target among three opponents' held shares saturates near the cast share
  (0.91 a cast for an A/E target): a ceiling of use, carried from limited's shorter games.
- Past own turn 8 a copy reads turn 8's held share (the run measured c = 1..8).
- The held reading reads EXISTENCE, not a cast: a target the opponent casts and loses
  within its own turn is not seen, nor one made and gone within yours (the report's
  extension, item 4).
- Limited's supply is THIN and SET-DEPENDENT: the held A/E share from turn 3 runs from 0.289
  (SOS) to 0.802 (DFT).
- Each kind's worth is stated later and counted apart (the owner's decision); a land's
  worth in mana waits on the design's A.2.

### What stays known wrong

- Any land, a subtype (Equipment, Aura, Vehicle, Saga), a planeswalker beside an artifact or
  enchantment, and a battle on a carried board have no held union: the single-turn floor
  (Strip Mine, Acid Web Spider, Fracture, Oblivion Ring's alternative on Commander).
- An edict and a sweep keep the floor at their cast turn.
- The A/E creatures past a held union keep the single-turn floor, so a held card's
  creature part reads below its noncreature part's reading.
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
