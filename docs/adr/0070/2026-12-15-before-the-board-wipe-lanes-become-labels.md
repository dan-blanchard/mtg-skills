## Amendment, 2026-12-15: before the board-wipe lanes become labels: seven link misreads fixed at their cause

The board-wipe signal lanes are next to become views over the links. A re-census of that
design against main 68d83bf4 (`~/mtg/tuner-work/cause-graph/drafts/recensus-wipe-label.md`,
section 2 and slices 1 to 3 of section 4; `impact/wipe-label-recensus/`) found seven cards
whose LINKS are wrong, four of them counted as sweeps in every board-wipe row. This slice
fixes each at its cause, by structure, in three commits, and changes no rule of a row or a
number. Outputs: `~/mtg/tuner-work/cause-graph/impact/wipe-misreads/`. Card texts are `uv run
proof-kit card`; rule texts `rules-lookup` on the 2026-06-19 rules file.

### The rules

- CR 115.1: "Some spells and abilities require their controller to choose one or more
  targets for them. The targets are object(s) and/or player(s) the spell or ability will
  affect. These targets are declared as part of the process of putting the spell or ability
  on the stack. …"
- CR 115.10a: "Just because an object or player is being affected by a spell or ability
  doesn't make that object or player a target of that spell or ability. Unless that object
  or player is identified by the word "target" in the text of that spell or ability, or the
  rule for that keyword ability, it's not a target."
- CR 102.4: "A spell or ability may use the term "your team" as shorthand for "you and/or
  your teammates." In a game that isn't a multiplayer game between teams, "your team" means
  the same thing as "you.""
- CR 301.5c (on the attached rider): "An Equipment can't equip more than one creature."
- CR 704.5g and 701.8a: damage at least a creature's toughness destroys it; to destroy a
  permanent is to move it to its owner's graveyard.
- The rider, as the amendment "the board-wipe row: a planeswalker's ultimate and a rider are
  no board wipe" built it: `reads.sweep_rider` reads `same_name` off phase's
  `SameNameAsParentTarget` and `attached` off an `AttachedTo` one object; the owner's ruling
  2 of 2026-12-13: "A same-name or attached-to-it rider makes no board wipe ... single-target
  removal by their main effect". The row reads `not link.rider`; the number does not.

### A. Riders (commit b06c4618)

- **Homing Lightning, Izzet Staticaster** ("deals 4 [1] damage to target creature and each
  other creature with the same name as that creature"). Cause: phase parks the clause
  (`Unimplemented`), so `sweep_rider` never sees a filter; the recovered link
  (`deaths._recovered_link`) read "each other creature" as damage to every creature, no
  rider. Fix, the recovery stage's mark: `recovery.SAME_NAME_AS_TARGET` ("with the same name
  as that", never "as ~"), and the recovered sweep link carries `rider` `same_name` where it
  holds; the targeted half (`_recovered_target_half`) carries none. Retirement canary
  `test_same_name_rider_is_still_parked_canary`.
- **Light of Judgment** ("Destroy up to one Equipment attached to that creature"). Cause:
  phase types it right, a `ChooseObjectsIntoTrackedSet` (max 1, `Equipment` `AttachedTo
  DeclaredTarget`) then a `DestroyAll` of its `TrackedSet`; the leave walk read the set as
  an untyped mass. Fix, a link gap in `deaths.py`: a `TrackedSet` a choice into a tracked set
  filled is that choice's filter, the chosen objects (`_chosen_into_the_set`, read as the
  chosen group is: no sweep). Its link: one Artifact, `Subtype:Equipment`, `rider`
  `attached`. No canary (phase's structure is right). The other choices into a tracked set at
  v0.133.0 feed no leave verb but Duneblast's and Mount Doom's "destroy the rest", whose
  `Not{InTrackedSet}` is not the set: unchanged.

### B. Targets read as "each" (commit 0a81fb5b)

- **Combo Attack** ("Two target creatures your team controls each deal damage equal to their
  power to target creature") and **Nahiri's Wrath** ("deals damage equal to the total mana
  value of the discarded cards to each of up to X target creatures and/or planeswalkers").
  Cause: phase parks both; the recovery stage put `Mass` on any "each" (and `EachObject` on
  Nahiri's Wrath's "to each"), so the recovered link reached all. Each "each" spreads the
  verb over targets (CR 115.1): Combo Attack's over its two dealers, Nahiri's Wrath's over its
  X targets. Fix, the recovery stage's mark: `recovery._each_over_targets_dropped` takes out
  "each of [up to N] target(s)" and a "target … each deal/get/gain/fight" before the mass and
  object marks are read, so the object marks read the targets (`TargetObject`). Each link is
  now targeted, reach one, as a typed "each of up to two target creatures" is (Volcanic
  Salvo). Nahiri's Wrath's X targets count as one (`targets` 1; the X is not placed).
  Retirement canary `test_each_over_targets_is_still_parked_canary`. Combo Attack leaves the
  bridge ledger row `target_and_mass_damage_read_as_sweep` (its gap closes; Brightflame
  stays).

### C. Side misreads (commit a93788a7)

- **Ember Gale** ("Creatures target player controls can't block this turn. ~ deals 1 damage
  to each white and/or blue creature that player controls"). Cause: phase writes the damage
  filter `controller: You`. Fix, a `misparsed_shapes` row: after a filter of `TargetPlayer`,
  a later filter written `You` is written `TargetPlayer` where the text names "that player
  controls" and no "you control" (`clause_grammar.names_that_players_not_yours`; the
  structure alone also holds Nature's Will, whose own "you control" the grammar keeps). Its
  link: `whose` `either`, one player's (`one_player`), `targets_player`. Canary
  `test_target_players_board_as_yours_canary`.
- **Vodalian War Machine** ("When ~ dies, destroy all Merfolk tapped this turn to pay for its
  abilities"; its abilities cost "Tap an untapped Merfolk you control"). Cause: phase drops
  "tapped … to pay" and writes every Merfolk, no controller. Fix, a `misparsed_shapes` row:
  where the text says so (`clause_grammar.tapped_to_pay_for_its_abilities`), the destroyed
  filter takes the controller of the card's own `TapCreatures` cost of its types (`You`, the
  cost's own words). Its link: `whose` `yours`. "Tapped this turn" stays unread. Canary
  `test_paid_taps_destroyed_canary`.

### The census (`census.py`, `census.txt`; the slice's quick dump against the baseline)

Over the whole bulk (35,447 cards), from the kit's own files (link facts, the per-board
numbers and rows, the lanes): link facts differ on exactly the seven cards and no other,
each change the one its text gives (A: `rider` on three, Light of Judgment's reach, types
and narrowing; B: reach `all` to `one`, `targeted`; C: `whose`); no shape-mate moved. Numbers
(theirs / yours / events, Commander; Brawl and limited in `census.txt`):

| card | before | after | rows |
|---|---|---|---|
| Homing Lightning | 4.141 / 2.298 / 4.141 | unchanged | out of all three wipe rows; stays in the removal rows |
| Izzet Staticaster | unchanged numbers | unchanged | out of all three wipe rows; stays in the removal rows |
| Light of Judgment | events 0.742 | events 1.000 | none (its Equipment destroy now a noncreature removal: `roles.removals_a_game`'s one) |
| Combo Attack | 4.215 / 2.339 / 4.215 | 0.790 / 0.863 / 0.790 | out of all three wipe rows; stays in all three removal rows |
| Nahiri's Wrath | 4.215 / 2.339 / 4.215 | 0.790 / 0.863 / 0.790 | out of all three wipe rows; stays in all three removal rows |
| Ember Gale | 0 / 0.233 / 0 | 0.209 / 0.202 / 0.209 | into the Brawl (0.225) and limited (0.229) removal rows |
| Vodalian War Machine | 0.222 / 0 / 0.222 | 0 / 0 / 0 | none |

The riders keep their numbers (the number reads no rider; only the row does). Those
numbers count every opposing creature: the recovered sweep link carries neither the typed
form's `SameNameAsParentTarget` narrowing nor its amount (unsized), so Homing Lightning
reads 4.141 and Izzet Staticaster 4.434 opposing creatures and removal events a game on
Commander, where Bile Blight's typed rider reads 1.323. Known wrong, the next slice. Lanes change
on two cards: Nahiri's Wrath gains `removal|you|`, `removal|you|target`, `crime_makers|you|`;
Ember Gale gains `color_hoser|you|` and `crime_makers|you|` (an opponent's white and blue
creatures). Combo Attack's lanes are unchanged (the ledger row's three idents are now the
label's). The interaction job read (`jobread_dump.py`, method unchanged; `jobread-movers.txt`):
Combo Attack and Nahiri's Wrath none to 0.34 (a damage answer); Light of Judgment 0.30
unchanged with a `destroy` mode added; the others unchanged. Need pages: only these cards'
values move (`needs-movers.txt`: Commander 282 pages, Historic Brawl 168, no page gains or
loses a card other than Ember Gale and Vodalian War Machine; no reorder without a mover).
No scored precon holds a mover (`decks.txt`).

### The hand recomputation (`hand-recomputation.txt`)

Nahiri's Wrath, Commander, opposing creatures: the arrival row of a mana value 3
single-target removal spell (E29 v1.2, `data/arrival.json`) summed over the turns the
Commander board reaches is 0.86307; times the measured kill level 0.915 (E31) and no
narrowing, condition or size share: 0.78971. Range [0.77, 0.81]; the code: 0.78970905.
Its own side: 0.86307, the code's.

### Proof

Tests (`tests/mtg-utils/test_links_wipe_misreads.py`, `test_misparsed_shapes.py`, through the
testkit; Nahiri's Wrath, Ember Gale, Vodalian War Machine and Nature's Will added to the
snapshot): each of the seven reads as stated; look-alikes that do not move (Incite
Rebellion's parked "each creature that player controls" sweep: no rider, reach all,
untargeted, either side's; Duneblast's "destroy the rest": still a sweep; Nature's Will
untouched by the row); the four canaries. Each fails with its fix removed (the A, B and C
source changes stashed in turn: 3, 2 and 4 tests fail). The kit's quick dump
(`quick-a93788a7/`, `quick-verdict.txt`): link facts differ on 7 cards, loose or errored 0;
the moved values are on these seven cards only; table scan 31 rows ok. Ruff, format and
`ty` clean; the whole mtg-utils suite 16,126 passed, 973 skipped, and the whole deck-forge
suite 3,023 passed, under an empty HOME and cache (`pytest-*.txt`; the first mtg-utils run
found `test_links_removal_keys` still pinning Combo Attack to the ledger row, fixed in
10bcd683). The standing checks (`standing-checks-10bcd683.txt`): PASS (a/b 40 PASS, c PASS).
The standing checks write beside the script by design (`impact/standing-checks-10bcd683.txt`,
`standing-tree-10bcd683.json` and `slice-b/draw-check-10bcd683.txt`, as 88 earlier runs
did); a copy is in the slice's folder.
A full dump and a scoring run are the coordinator's.

### What stays known wrong (the re-census's other open gaps)

- Brightflame, Coward // Killer: a shared-quality rider ("shares a color / a creature type
  with it") read as a sweep, in all three wipe rows (slice 1's QA question).
- Homing Lightning and Izzet Staticaster are out of the wipe rows, but their numbers still
  count every opposing creature (4.141 and 4.434 on Commander; Bile Blight's typed rider
  reads 1.323): the recovered link needs the same-name narrowing and the amount. THE NEXT
  SLICE (the coordinator's G147: narrowed as the typed form is).
- Nahiri's Wrath's X targets read as one target (Volcanic Salvo's two typed targets read
  1.332); Combo Attack's two dealers' power is no amount (the recovered link is unsized),
  it is not read as a bite (0.790; a bite spell's share would give 0.758) and it needs
  two creatures of your team to be cast (its 2018-06-08 ruling).
- Vodalian War Machine's "tapped this turn" is unread (all your Merfolk).
- Combat-only sweeps (ruling 3's fact on the victims): slice 4.
- Own-token cleanups (ruling 4; Saproling Burst, Tombstone Stairwell, Dual Nature): slice 5.
- Keep-N chooser scope (Archfiend of Depravity, Liliana, Dreadhorde General, Ajani): slice 6.
- Keep-N kept count (Duneblast, Mount Doom, Last One Standing, Slaughter the Strong, Balancing
  Act, Stick Together): slice 7.
- No-link sweeps (Avatar's Wrath, Sculpted Sunburst, Selective Obliteration, Raise the
  Palisade, Consuming Tide, Path of Mettle, Catastrophe): slice 8.
- Witch's Vengeance's class read as reach one (in neither the label nor the keys).

### Odd offers (both readings; settled after the review by the coordinator's G147: reading one for all three)

- **Ember Gale enters the Brawl and limited removal rows** (0.225 and 0.229 over the two-player
  line, 0.16: `removal_fraction` 0.20 of a plain kill; Ember Gale is legal in no Brawl
  format, so the Brawl row moves for no legal Brawl deck): its 1 damage to one player's white and blue creatures is now read on an
  opponent's board. Reading one: it is removal by the text, counted by the row's line as any
  card is. Reading two: a one-damage, colour-narrowed rider on a "can't block" spell is no
  removal a deck should count toward the row.
- **Light of Judgment's events rise from 0.74 to 1.00**: its Equipment destroy, now typed, is
  removal of a noncreature permanent, which `roles.removals_a_game` counts as one event.
  Reading one: it can destroy an opponent's Equipment, a removal by the text. Reading two: an
  attached rider is "single-target removal by its main effect" (ruling 2), so the rider
  should add no event of its own.
- **Ember Gale's new `color_hoser|you|` lane**: reading one, a sweep of white and blue
  creatures on an opponent's board is a colour hoser; reading two, one damage after a
  "can't block" is a combat trick, not a hoser.

### The independent review, the scoring run and the merge

- The review (`~/mtg/tuner-work/cause-graph/drafts/review-wipe-misreads.md`, a fresh
  agent): MERGE AFTER TEXT FIXES (applied above; its readings are the coordinator's G147).
  Each of the seven fixes matches the card's text and rulings; with the slice's code on
  and off over 923 candidate cards, recovered trees differ on 4 cards, corrected records
  on 2 and links on the 7, and nothing else; the "each over targets" rewrite touches 187
  sentences in the bulk, every one naming its objects as targets; each canary asserts the
  misparse first; both mutations fail named tests. A latent gap, logged:
  `deaths._chosen_into_the_set` takes the last choice before the destroy without
  matching the set it fills (no card on the bulk hits it).
- Its hand recomputation, Ember Gale on Commander, opposing creatures: 0.20874 from the
  text and the board's inputs (the code: 0.208737).
- Scoring run N187 against N183 (the 55 precons): 0 changed pairs; no precon holds a mover.
- The coordinator's run on the frozen head 6431024c: lint, format and types clean; the
  whole mtg-utils suite 16,126 passed and the whole deck-forge suite 3,023 passed, under
  an empty HOME and cache.
- The merge gate: the branch rebased onto main 6ea05595 (the job read's "unconditional");
  ONE full dump of the rebased head from main's checkout against main's baseline
  `f8a64367…` (`~/mtg/tuner-work/cause-graph/impact/wipe-misreads/dump-7b16039a/`,
  `verdict-mine-7b16039a.txt`): link facts on the seven cards, none loose or errored; the
  wipe row on four cards and the removal row on one; lanes on two (Ember Gale, Nahiri's
  Wrath); card basics none; need pages 278 on the Commander board and 166 on Historic
  Brawl's, by these cards' values.

