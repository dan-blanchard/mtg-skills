## Amendment, 2026-12-17: The hold's level fitted to real play

Slice H of `drafts/design-brawl-length-and-hold.md` (sections 1.2, 2 and 5), built on slice L
("Brawl's game length from the data", held unmerged by the owner's decision 46 until this
slice exists: the two are scored together). On the BRAWL and COMMANDER boards each arrival
row (the share of seen copies cast on each own turn) is multiplied by one factor per kind and
mana value, so that on BRAWL the share cast by the game's end equals what Untapped measured on
Historic Brawl. The row's shape by turn stays limited's model's. This CHANGES WHAT THE TUNER
READS on `brawl`, `historic_brawl` and `commander` decks and on Competitive Brawl's need pages
(which fall back to COMMANDER), on purpose (decisions 41, 42 and 44): a SCORED slice, and the
scoring is the coordinator's.

### The owner's decisions it builds

- 33: Historic Brawl's figures about a player's own cards may stand in for Commander, marked a
  proxy; never where three opponents change the answer.
- 41: length first (slice L), then the hold's LEVEL fitted to the remaining gap by kind and mana
  value, limited's shape kept; Commander reads the fitted model at its own length.
- 44: removal spells, board wipes and adventure spell faces take the instant-or-sorcery cell's
  factor at their mana value, stated.
- 45: the existing Brawl and Commander test values this moves are repinned from the code, not
  recomputed (the coordinator's, after this slice).
- 46: slice L is held until this slice exists; the two are scored together.

### What changed

- `data/arrival.json`, written by `~/mtg/tuner-work/cause-graph/impact/brawl-hold/brawl_hold.py`
  from slice L's file and `impact/brawl-seen-cast/brawl_seen_cast.json` (ff65052e..., the
  re-derived run; `cells.Play_Brawl_Historic`), each input's sha256 recorded
  (`inputs_brawl_hold`) and the file's digest pinned (`test_links_brawl_hold.py`):
  - the 46 Brawl rows and the 46 Commander rows multiplied by their cell's factor (and 8 land
    rows each at factor 1, below), stored at
    12 places (5-place rows cannot keep the design's shape check of 1e-9);
  - a `level` block: per cell the factor c, the measured share with its cast and seen counts,
    the model's share, Commander's share before and after, and the status;
  - limited's rows, `stay_by_cast_turn`, `limited_mana`, `band` and `modelled_notes` equal
    (asserted; limited's block byte-equal in the file).
  - KNOWN ANSWER FIRST: the same multiply, rounding and serialisation with every factor forced
    to 1 reproduces slice L's `arrival.json` byte for byte (58,890 bytes).
- `impact.py`: the two arrival names, and a land's own arrival class `land` (G214, below). BRAWL: "fitted: end share measured on Historic
  Brawl, limited's shape carried". COMMANDER: "fitted: Historic Brawl's level carried (decision
  33), limited's shape, the engine's length". No factor is in code. No family, number or
  registry row changes: an input of every number on the two boards moves.
- `tests/mtg-utils/test_links_brawl_hold.py`: the digest; the level's statuses; c for creature
  3; the 24 measured cells' `cast_by` on BRAWL at the measured share +- 0.0005; COMMANDER
  creature 3 at 0.685 +- 0.001; Gilded Lotus, Phyrexian Arena and Murder on both boards; the
  two removal lines; the shape (mean cast turn and share cast by turn 3 equal to slice L's to
  1e-6, both boards); no turn's share above 1. Each range excludes slice L's value (the shape's
  must not move); each test fails under a named mutation (`impact/brawl-hold/mutations.txt`:
  the level dropped, a row's shape swapped, removal rows left at the model, a turn above 1, the land rows removed,
  Commander reading Brawl's rows, the name reverted).

### The level, and why a level and not a shape

`c[kind|mv] = cast / seen (Untapped, Historic Brawl) / sum(row_L[1:21])`, the model's own
end-of-game share at slice L's length on BRAWL; `row_H[t] = c x row_L[t]` for every turn. It
reads: a share 1 - c of seen copies is never cast; the rest arrive on limited's timing.

The model's own knob, its hazard scale, cannot do it: halving the hazard gives creature 1 0.723
against 0.843 measured and creature 3 0.633 against 0.654, so each cell would need its own
scale, and a scaled hazard pushes casts later, which changes limited's shape (the owner's "keep
limited's shape" rules it out). The factor moves the level only: every row's
`row[t] / sum(row)` equals slice L's to 2.7e-12 on both boards, and so does the mean cast turn
(Brawl creature 3: 5.0496).

| cell (BRAWL) | seen | measured | model at L | c | Commander before -> after |
|---|---:|---:|---:|---:|---|
| creature 1 | 1,772,013 | 0.8428 | 0.9250 | 0.911 | 0.938 -> 0.855 |
| creature 2 | 2,896,242 | 0.7530 | 0.8953 | 0.841 | 0.919 -> 0.773 |
| creature 3 | 2,628,345 | 0.6539 | 0.8601 | 0.760 | 0.901 -> 0.685 |
| creature 5 | 935,676 | 0.5117 | 0.7554 | 0.677 | 0.860 -> 0.583 |
| creature 7+ | 781,162 | 0.3343 | 0.6064 | 0.551 | 0.825 -> 0.455 |
| other permanent 0 | 168,308 | 0.9099 | 0.8648 | 1.052 | 0.891 -> 0.937 |
| other permanent 3 | 1,966,213 | 0.6724 | 0.8144 | 0.826 | 0.869 -> 0.718 |
| other permanent 5 | 633,745 | 0.5121 | 0.7204 | 0.711 | 0.834 -> 0.593 |
| instant or sorcery 1 | 2,554,142 | 0.6484 | 0.7676 | 0.845 | 0.861 -> 0.727 |
| instant or sorcery 2 | 2,734,224 | 0.6132 | 0.7772 | 0.789 | 0.867 -> 0.684 |
| instant or sorcery 3 | 1,422,787 | 0.5950 | 0.7479 | 0.795 | 0.857 -> 0.682 |

All 24 cells are in the `level` block and in `impact/brawl-hold/brawl_hold.txt`; every fitted
Brawl share equals the measured one to 3e-12. One factor is above 1 (other permanent 0,
1.052); the largest share cast on one turn among the games reaching it is 0.2885 (Brawl
creature 1, turn 1), so no turn's share passes 1.

### Measured, carried, stated, per board

- BRAWL: the end-of-game share is MEASURED (Untapped, Historic Brawl, pooled; cast / seen);
  the shape by turn is limited's model's, carried; the length is slice L's bound. Removal,
  sweep and adventure rows take the instant-or-sorcery factor: STATED (decision 44). Standard
  Brawl reads Historic Brawl's figures, carried.
- COMMANDER: the factors are CARRIED, Historic Brawl's level as a proxy (decision 33), on
  Commander's own modelled rows at the engine's length (10.49 own turns); never Brawl's rows or
  length. When Commander's length is set from Playgroup (M4) its script re-models the rows and
  multiplies by the same stored factors.
- LIMITED: unchanged, bit for bit.

### What moves

| read | BRAWL L -> H | COMMANDER before -> after |
|---|---|---|
| Gilded Lotus, mana made | 8.036 -> 5.713 | 11.445 -> 8.137 |
| Phyrexian Arena, cards gained | 2.050 -> 1.693 | 2.785 -> 2.300 |
| Murder, creatures removed | 0.687 -> 0.546 | 0.790 -> 0.628 |
| `removal_line` | 0.16 (0.1554) -> 0.12 (0.1226) | 0.43 (0.4336) -> 0.34 (0.3421) |
| `wipe_line` | 0.75 (a fixed count) | 2.0 (a fixed count) |

The plain kill that sets `removal_line` reads the instant-or-sorcery 2 row (a link with no
card), so the line falls by that cell's factor, 0.789, as Murder falls by 0.795.

### The census (slice L `cde526c20` -> this slice, played cards; `impact/brawl-hold/`)

`census_any.sh` over every family: LIMITED 0 of 31,362 cells moved. On BRAWL and COMMANDER
every family moves, alike on both boards (the factors are one table). Median new / old over the
moved cells: arrivals 0.731 (126 cards), boosts 0.760 (598), card draw 0.774 (2,931 on Brawl, 2,932 on Commander), cost
changes 0.774 (140), creature body 0.735 (254: the haste arrival attack only; body presence
carries limited's total and does not move), graveyard 0.767 (238), life 0.774 (1,611), mana
0.789 (1,086), removal 0.774 (2,741), tokens 0.760 (1,378). The largest falls are the mana
value 7+ creatures' (0.551: Craterhoof Behemoth's arrival attack, Old Gnawbone's mana, Sunderflock's
removal); Vat of Rebirth's arrivals fall further (0.540) through its creature supply.

Lands: 0 cells move, but for the removal arm of Midgar, City of Mako // Reactor Raid, a cast
spell face (the removal 3 factor). Rises (|new| > |old|; 610 cells shrink toward 0 on negative values, life lost and taxes): 32 cells on 11 cards are nonland permanents of mana
value 0 (other permanent 0's measured factor 1.052: Mox Opal, Everflowing Chalice, Mishra's
Bauble ...), 2 cells are Hopeful Initiate's per-kind split on Commander.
Hopeful Initiate on Commander: its "artifact creature" part rises x1.52 while its total falls
x0.909 (on Brawl every part falls x0.760); one card read two ways suggests a reading switch, such
as the count-once ceiling or a kind mix by turn. Not traced; a later slice should trace it.

The rows the tuner reads (slice L's gate dump against this slice's quick dump, `crossings.txt`).
One line, set by the spell 2 cell, judges every class. Cheap creatures and permanents (c 0.84 to
0.95) cross in, and five-to-seven-mana creatures (c 0.55 to 0.68) cross out. Hapatra joins at
0.342 against the rounded 0.34.
- `removal_line`, BRAWL: 12 played cards cross. Out: Vilis, Broker of Blood; Clive, Ifrit's
  Dominant; Demon of Loathing; Winnowing; The Tarrasque; Raphael, Fiendish Savior; Old Man
  Willow; Olivia's Attendants; Butcher of Malakir; Blaster Hulk; Aethersquall Ancient. In:
  Penregon Besieged.
- `removal_line`, COMMANDER: 28 cross. Out: Glorybringer; Drakuseth, Maw of Flames; Inferno of
  the Star Mounts; Nova Hellkite; Omnath, Locus of Rage; Vilis, Broker of Blood; Niv-Mizzet,
  Parun; Brash Taunter; Incinerator of the Guilty; Siege Dragon; Tovolar's Huntmaster; Emptiness;
  Dahar Master; The Scorpion God; The Tarrasque; Together as One; Carnival // Carnage; Miasma
  Demon; Olivia's Attendants; Necropolis Fiend; Grim Poppet; Endbringer; Blaster Hulk;
  Apocalypse Hydra. In: Hapatra, Vizier of Poisons; Ruthless Sniper; Blazing Bomb; Glistening
  Oil. The line falls by the 2-mana spell's factor (0.789) while a 5-to-7-mana creature's
  removal falls by 0.55 to 0.68.
- `wipe_line`: no card crosses on either board (a fixed count; the two wipe-row changes against
  main, Ashling the Pilgrim and Olivia's Wrath, are slice L's). The over-full wipe row's test fixture counts Cyclonic Rift (0.596 events,
overload a one-sided wipe) as a sweeper; a single-target kill would keep the fixture's sweeper
count unchanged, so it is the fixture's taste, not a fault.

The quick comparison against main's baseline (slices L and H together, `quick-verdict.txt`):
lanes 0, link facts 0; tuner-read values move on the removal row (203 cards over the whole
pool), the wipe row (2) and the Commander need lists (638 needs on one side only; Historic
Brawl's 380, as slice L).

### BEFORE ANYTHING READS THIS NUMBER

- Re-derived by the review (2026-12-18): c for creature 3, other 5 and spell 3; the Commander
  multiply; Murder; both lines; 21 card values by hand; the script re-run to the same bytes
  (c for creature 3:
  0.653856 / 0.86009 = 0.760218; Commander creature 3: 0.90126 x 0.760218 = 0.685154; one
  turn's per-turn share against `reaches`, Brawl creature 3 turn 6: 0.062034 / 0.809642 =
  0.0766; Murder on Brawl 0.686982 x 0.795470 = 0.546474; `impact/brawl-hold/hand_values.txt`).
- The factors mix a wrong hold, tutored copies counted as seen (nearly always cast) and
  concessions; none is separable in Untapped's data, and the level is, if anything, high.
- Commander's factors are a proxy (decision 33), never to be read where three opponents change
  the answer.
- The factor is the measured share over the model's at BRAWL's length, applied to Commander's
  longer row. It carries the never-cast share as a proportion, not the end share. Where Brawl's
  gap is time (a slower hold a longer game relieves), Commander under-reads its level. Where it
  is length-free (dead cards, tutored copies, concessions), the carry is neutral. The direction
  is probably low on Commander, not sized.
- Mana value 7+ cells hold cost-reduced cards, which the model reads at their printed cost.
  Untapped's "played" counts a copy put into play by any means: the measurement's definition,
  not checked here.
- A LAND KEEPS FACTOR 1 (G214): a land is played, not cast, and the other-permanent factors
  were measured on nonland cards, so on a land they would be a borrowed figure (the owner's
  decision 13). A land with a stay (`stays_as` gives `other_land`: its front face's type line
  holds Land) has its own arrival class, `land` (`arrival_class`), and Brawl and Commander
  their own `land|0..7` rows, slice L's other-permanent rows unfitted, named in the `level`
  block "not fitted: a land is played, not cast"; limited has none, and a land there reads
  another permanent's row as before. Untapped's `land|0` cell (0.826, played given available)
  is another measure, INFO. Tested: Bojuka Bog on both boards equals slice L's value.
- The existing Brawl and Commander test values this moves are NOT recomputed here: the
  coordinator repins them (decision 45). At this slice's head the whole mtg-utils suite fails
  1,008 tests in 66 files (by the board in the test's id or traceback: Brawl 276, Commander
  522, both 26, unnamed 184; `impact/brawl-hold/failing-tests.tsv`), every one an
  AssertionError; ten drawn at random are each a plain value change by one cell's factor
  (`failing-sample.txt`). deck-forge fails 1: Abzan Armor's expected removals a game on
  COMMANDER, 3.71 -> 2.96, further under the Commander stopgap floor (its card-short asserts
  move, not only a number). Slice L's arrival digest pin moved to `test_links_brawl_hold.py`
  and its arrival-name check reads the fitted name; its other values are the repin's.
- Scored by the coordinator, with slice L: the precon audit (held-out 20, Commander), the Brawl
  tune diffs and a Competitive Brawl tune (need pages); the removal floor question returns to
  the owner with the combined swaps (decision 46).

## The Commander floor re-derived (the owner's decision 58)

The owner's decision 58 (2026-12-18): re-set Commander's removal floor, keep Brawl's. The
Commander floor (`COMMANDER.removal_floor`) is a stopgap DEFINED by the printed precons: the
midpoint of the 22nd and the 23rd lowest of the 55 printed Commander precons' expected removals
a game (unrounded removals x cards seen, the interaction row's own events), to two decimals, so
that 22 of the 55 sit under it. It was 3.76 (2026-12-03, at 6449f81b). The hold lowers every
removal figure to about 0.78 of what it was, which would have left 41 of 55 under 3.76.

Re-derived by that same definition on this branch (39e8606be) with the saved script
(`~/mtg/tuner-work/cause-graph/impact/floor-stopgap/hold-h/f1_floor_rows.py`, `rows-39e8606be.json`,
`sorted-39e8606be.txt`): the 22nd lowest is Sliver Swarm (2.858129), the 23rd Sultai Arisen
(2.876281), the midpoint 2.8672, so **2.87**; 22 of the 55 printed precons sit under it (the
next lower and higher one-decimal values, 2.8 and 2.9, would leave 18 and 23 under). Known answer
first: the same script on main's code (e810947ba) counts 25 of 55 under 3.76 (the 22nd and 23rd
lowest there are Sliver Swarm 3.623762 and Desert Bloom 3.642095; `sorted-e810947ba-main.txt`):
the count drifted from 22 at 6449f81b because other slices moved removal numbers since.

The Brawl floor stays 2 (limited's, carried): its old numbers overstated what decks do.
Tests that pinned the old floor or a deck's "cards short" of it moved to what the code now gives
(`~/mtg/tuner-work/cause-graph/impact/brawl-hold/floor-reset.md`).

## Merged (2026-12-18)

- Reviewed independently (six faults: one test, five of text), fixed, verified; the
  Commander floor re-derived (the owner's decision 58: 3.76 -> 2.87 by its own definition;
  Brawl's stays 2). The merge gate on `f30e91283` (`proof-kit gate`;
  `impact/brawl-hold/gate-f30e91283.json`): TUNER-READ VALUES MOVED, as meant (every
  family's numbers on the Brawl and Commander boards; limited: none); CI's checks passed
  (18,025 and 3,023 tests).
- SCORED (N215 against N213, main's base run on all four sets): the 55 printed precons: 29
  adds change (the 25: 22; the held-out 20: 5; the fresh 10: 2), changed pairs 84 / 21 /
  19; decks under the Commander floor 25 -> 23 of 55; guide adds in the changed decks 89
  -> 92 (reported, never a gate). The Brawl set (40 decks, Arena wildcards): 9 decks
  change (the owner's own 2 of 10, Historic Brawl 7 of 20, Competitive Brawl 0 of 10), 15
  adds; decks under Brawl's floor 9 -> 14 of 26; "upgrade the main theme" 36 -> 23,
  interaction 3 -> 18. Shown to the owner before the merge (decision 59: merge both).
- COVERAGE unchanged in class (an input changed, no number added).

