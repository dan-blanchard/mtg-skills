## Amendment, 2026-12-15: the board-wipe job read's population reads the views

The board-wipe row, its search and the board-wipe keys find their sweeps through the links' views
(`labels.sweeps_for_the_row`, `sweeps_away`, `kills_en_masse`, `bounces_en_masse`,
`shrinks_en_masse`). The board-wipe JOB READ (`job_quality/board_wipe.py`: how good a sweep a card
is) found its sweeps by the hand-written walk (`lanes.mana_and_wipes.mass_removal_effects`,
`mass_bounce_effects`, `mass_shrink_effects`, `static_population_shrinks`), so the row and the read
disagreed on which cards sweep. This slice makes the read's POPULATION the view's; its fitted
weights and its feature reads are unchanged. Outputs: `~/mtg/tuner-work/cause-graph/impact/wipe-job-read/`
(the probe `probe.py` over the whole bulk on main, `main.jsonl.gz`, and on the branch,
`new.jsonl.gz`; the gap `gap.py`; the census `census.py` and its output `census.txt`; `peek.py`,
`peek2.py` for single cards; `hand-recomputation.txt`; the quick comparison `quick/` and
`quick-verdict.txt`; the standing checks `standing-checks-a4c7cffd.txt`; the suites
`pytest-*.txt`).

### The read as stated (main, e69bfb2f)

| card | walk fact | the read's sweep | features (non-zero) | score |
|---|---|---|---|---|
| Wrath of God | `mass_removal_effects`: `DestroyAll` over Creature | destroy, spell, all players' | creatures 1, breadth 1, lethal 1, clean 1, cheap_clean 1 (cost 4) | 0.21 − 0.02 + 0.07 + 0.14 + 0.44 − 0.08 = 0.76 |
| Cyclonic Rift | `mass_bounce_effects` by `crosswalk.overload_sweep` on its targeted `Bounce` | bounce, overload, opponents' (nonland permanents you don't control) | creatures 1, breadth 4, bounce 1, one_sided 1, flexible 1, cost 7 | 0.21 − 0.08 + 0.36 + 0.25 + 0.20 − 0.14 = 0.80 |
| Living Death | none: the walk has no arm for a `Sacrifice` each player makes, and its exile from graveyards is no sweep | none | none | no score |

### The gap, recounted on main (legal cards, the whole bulk, 35,447 cards, no errors)

845 legal cards have a job score; 1,062 have a link of `labels.sweeps_for_the_row`; 830 have both.

Row sweeps with no score: 232, by why the walk misses them —

- 153 an edict of each player's (`each_player`, reach one: Abyssal Gatekeeper, Barter in Blood,
  Curfew), and 6 more with a land edict beside it (Pox, Smallpox): the walk reads no edict;
- 34 a sweep of lands alone (Armageddon, Acid Rain): the walk's swept types hold no land;
- 7 "each player sacrifices all" (All Is Dust, Living Death, Killing Wave, Living End, Scrap
  Mastery, Bringer of the Last Gift, Wave of Vitriol): no walk arm for `Sacrifice`;
- 7 the walk holds the node and the read drops it: three back faces (Archangel Avacyn // Avacyn,
  the Purifier; Elesh Norn // The Argent Etchings; Jin-Gitaxias // The Great Synthesis: the read's
  own decision) and four whose filter names no core type (Call to the Void, Druid of
  Purification, Grenzo's Rebuttal, The Horus Heresy: a set chosen or not chosen);
- 22 the walk misses a node the view names: a creature type or a set (Goblin Pyromancer, Tivadar's
  Crusade, Serene Heart, Suleiman's Legacy, Zombie Apocalypse, Pure // Simple, Angel of Glory's
  Rise, Hazezon Tamar, Aether Snap, Day of Black Sun), a mass bounce of noncreature permanents or of
  one player's (Rebuild, Reduce to Dreams, Hurkyl's Recall, Remove Enchantments), a `Bounce`,
  `PutOnTopOrBottom` or `ChooseAndSacrificeRest` not typed as a mass verb (Cut the Tethers,
  Aetherspouts, Single Combat), a mass tuck of what each player owns (The Great Aurora), a parked
  damage clause (Brightflame, Coward // Killer), every attacking and blocking creature (Goblin
  Swine-Rider: the walk's combat veto), damage to battles (Joyful Stormsculptor);
- 3 a sweep an ability hands out (Noxious Field, Terminal Velocity, Gloomdrifter): no unit of the
  card holds it.

Scored cards with no row link: 15 —

- 10 one creature's combat (`one_combat`, refused by the view: Abu Ja'far, Cathedral Membrane,
  Defiant Vanguard, Gaze of the Gorgon, Glyph of Doom, Glyph of Reincarnation, Kjeldoran
  Frostbeast, Trial // Error, Venomous Breath, Wall of Nets);
- 5 the links read no sweep at all (Avatar's Wrath, Consuming Tide, Raise the Palisade, Sculpted
  Sunburst, Selective Obliteration: the bridge ledger keeps their board-wipe keys).

### The population on the view

A card has a sweep of its own for the read when a link of `labels.sweeps_for_the_row` says so,
and the read scores THAT link's instruction (`board_wipe._view_effects`): its unit is
`DeathLink.unit_index`, as the interaction job read finds it (`removal._ability_units`), and in
that unit the effect phase types with the link's verb (`board_wipe._link_nodes`); an overload link
(verb `Overload`, CR 702.96a: "replacing all instances of the word 'target' with the word
'each'") lands on the effect `crosswalk.overload_sweep` makes a sweep; where the unit holds two
effects of the verb, the one whose own link (`deaths.instruction_link`, the shared builder) has the
link's route, destination, side and types; a shrink link lands, besides, on the population shrink
its unit holds (`static_population_shrinks`: Elesh Norn, Grand Cenobite's static, Wind Shear's
one-shot). Every feature (mode, magnitude, scale, cost, discount, one-sided, spared, the deck
features) is computed by the code that computed it, from the same node and unit.

Deleted from the walk, the view carrying them: an exile the unit returns to the battlefield (a
blink: `removes`' `back`), a sweep of your own side (`filter_controller` or `filter_owners`
`You`: `removes`' `whose`), and "all other permanents with the same name" after a target
(`SameNameAsParentTarget`: the view's `rider`). The view also refuses a planeswalker's ultimate,
one creature's combat (`one_combat`) and a cleanup of a type the card makes (`own_kind`), which
the walk did not read.

Kept, named as hand-written (no link fact carries them, or the view takes what the read cannot
score):

- the read's swept types (`_SWEEP_TYPES`, now `board_wipe._swept_filter`, applied before the units
  are counted so a node it refuses makes no card modal): a sweep of lands alone is none (the row's
  view takes Armageddon, which no row counts), nor one whose filter names no permanent type the
  read reads;
- an edict of each player's (`each_player`, reach one: Barter in Blood, Curfew; the coordinator's
  G152) and a sacrifice each player makes of what they control (`Sacrifice`, CR 701.21a: Living
  Death, All Is Dust): the read has no mode for it (`_mode` reads `Sacrifice` as `other`) nor a
  reading of whose permanents it takes;
- a transform back face (the read's own decision, as before);
- overload (`crosswalk.overload_sweep`), a spree mode's cost, `_CLAUSE_DROPPED` (Extinction, Do or
  Die), as before;
- a card the links read no sweep of at all (no leave link reaching all or each player:
  `board_wipe._read_by_the_links`) keeps the walk (`_walk_effects`: `mass_removal_effects`,
  `mass_bounce_effects`, `mass_shrink_effects`, and every static population shrink): Avatar's
  Wrath, Consuming Tide, Raise the Palisade, Sculpted Sunburst, Selective Obliteration, each
  scored as before.

The three vetoes are gone from the walk's path too (the review's finding): a card the links
read no sweep of is no longer refused for a blink return, a sweep of your own side or a
same-name tail (Planar Guide would score if it took the walk); none of the five walk cards
has one, and their scores are equal. `_walk_effects`' docstring still says "kept as it was":
the backlog.

### Stopped: the view's sweeps the feature reads cannot take (no score, as before)

- **An each-player edict** (153 legal cards, 147 Commander-legal; 6 more with a land edict beside
  it): "Each player sacrifices a creature" (Barter in Blood), "Each player returns a creature they
  control to its owner's hand" (Curfew), Abyssal Gatekeeper. Readings: (a) no score, as built and
  as before (G152: the edict key serves them, the row counts them by its own line); (b) a sweep of
  one permanent of each player's, which needs a feature the read lacks.
- **Each player sacrifices all of a kind** (7, all Commander-legal): All Is Dust ("Each player
  sacrifices all permanents they control that are one or more colors"), Living Death ("…then
  sacrifices all creatures they control…"), Killing Wave ("For each creature, its controller
  sacrifices it unless they pay X life"), Living End, Scrap Mastery, Bringer of the Last Gift, Wave
  of Vitriol. Readings: (a) no score, as built; (b) the read's mode `sacrifice` (a kill, as
  `ChooseAndSacrificeRest` reads) over the sacrificed filter, symmetric, which adds a `_mode` row
  and a reading of whose permanents a `Sacrifice` under each player's scope takes.
- **A filter naming no permanent type the read reads** (17): a creature type ("At the beginning of
  the end step, destroy all Goblins" — Goblin Pyromancer; Tivadar's Crusade, Zombie Apocalypse,
  Suleiman's Legacy, Angel of Glory's Rise, Hazezon Tamar), a subtype of a noncreature (Serene
  Heart, Pure // Simple), tokens (Aether Snap), a set tracked or chosen ("Destroy those creatures"
  — Day of Black Sun; Call to the Void, Druid of Purification, Grenzo's Rebuttal, The Horus Heresy,
  Single Combat, Cut the Tethers), attacking creatures put on top or bottom (Aetherspouts).
  Readings: (a) no score, as built; (b) the link's own `types` for the read's types, which also
  needs the read's `narrow` to see a creature type (else "destroy all Goblins" reads as a clean
  Wrath of God).
- **A sweep an ability hands out** (3): Noxious Field (enchanted land "has '{T}: This land deals 1
  damage to each creature and each player'"), Terminal Velocity, Gloomdrifter (threshold: "has
  'When this creature enters, nonblack creatures get -2/-2 until end of turn'"). No unit of the
  card holds the effect; the walk never read them either.
- **A back face** (3, the read's own decision): Archangel Avacyn // Avacyn, the Purifier; Elesh
  Norn // The Argent Etchings; Jin-Gitaxias // The Great Synthesis.

No row link lacked a unit (`unit_index` −1) or a node of its verb, beyond the three handed-out
sweeps.

### The census (legal cards, the whole bulk, 35,447 cards, no errors; `census.txt`)

Scored before 845 (834 Commander-legal), after 844 (833).

OUT, 10, every one a sweep of one creature's combat (`one_combat`, the owner's ruling (3)): Abu
Ja'far ("When this creature dies, destroy all creatures blocking or blocked by it", −0.14), Glyph
of Doom ("…destroy all creatures that were blocked by that creature this turn", −0.02), Venomous
Breath ("…destroy all creatures that blocked or were blocked by it this turn", 0.01), Cathedral
Membrane, Defiant Vanguard, Gaze of the Gorgon, Glyph of Reincarnation, Kjeldoran Frostbeast,
Trial // Error (0.25), Wall of Nets.

IN, 9:

- a mass bounce of noncreature permanents or of one player's (4): Rebuild ("Return all artifacts
  to their owners' hands", 0.19), Reduce to Dreams ("Return all artifacts and enchantments…",
  0.22), Hurkyl's Recall ("Return all artifacts target player owns to their hand", 0.21), Remove
  Enchantments (0.23: known wrong, below);
- a parked damage clause (2): Brightflame ("…deals X damage to target creature and each other
  creature that shares a color with it", 0.27), Coward // Killer ("Killer deals 3 damage to target
  creature and each other creature that shares a creature type with it", 0.11), each read by the
  read's recovered arm as Harsh Mercy is, mode `other`;
- every attacking and blocking creature (1): Goblin Swine-Rider ("Whenever this creature becomes
  blocked, it deals 2 damage to each attacking creature and each blocking creature", −0.38; the
  owner's "sweeps of all attackers stay board wipes", G149), which the walk's combat veto refused;
- damage to battles (1): Joyful Stormsculptor ("…deals 1 damage to each opponent and each battle
  they protect", −0.39: an odd offer, below);
- a mass tuck of what each player owns (1): The Great Aurora ("Each player shuffles all cards from
  their hand and all permanents they own into their library…", 0.22).

Moving while in, 1 (no other score moves): Hezrou // Demonic Stench −0.26 to −0.38: the creature
face's "Whenever one or more creatures you control become blocked, each blocking creature gets
-1/-1 until end of turn" is a row sweep (every blocking creature: G149) the walk's combat veto
refused, and a trigger sweep sets `repeat`; its best sweep is still Demonic Stench's.

Named, before → after: Wrath of God 0.76 → 0.76; Damnation 0.76 → 0.76; Cyclonic Rift 0.80 →
0.80; Blasphemous Act 0.82 → 0.82; Toxic Deluge 0.78 → 0.78; Plague Wind 0.47 → 0.47; Evacuation
0.45 → 0.45; Elesh Norn, Grand Cenobite 0.13 → 0.13; Raise the Palisade 0.68 → 0.68 (the walk,
kept); All Is Dust, Living Death, Killing Wave, Barter in Blood none → none (stopped); Maelstrom
Pulse none → none (the view's rider).

Of the 55 precons one holds a card whose score appears, disappears or moves: Timey-Wimey
(Coward // Killer).

### The hand recomputation (`hand-recomputation.txt`)

Rebuild ({2}{U}): creatures 0, breadth 1, bounce 1, cost 3, clean 0 so cheap 1: −0.02 + 0.36 −
0.06 − 0.09 = 0.19, the probe's 0.19. Reduce to Dreams ({3}{U}{U}): breadth 2, bounce 1, cost 5,
cheap 0: −0.04 + 0.36 − 0.10 = 0.22, the probe's 0.22.

### The proof

- The tests (`tests/mtg-utils/test_job_quality_board_wipe.py`, real cards): Rebuild and Reduce to
  Dreams newly scored at their hand values; Wrath of God 0.76 and Cyclonic Rift 0.80 as before; a
  rider (Maelstrom Pulse), a planeswalker's ultimate (Liliana, Death's Majesty) and one creature's
  combat (Venomous Breath) with no score; Raise the Palisade keeping the walk's 0.68. Each was shown
  to fail with its condition removed, on the worktree and restored: the walk for every card fails
  the two new sweeps (and Maelstrom Pulse and Venomous Breath, whose refusal the walk no longer
  states); the links for every card fails Raise the Palisade; no overload location fails Cyclonic
  Rift; no node of the link's verb fails Wrath of God; the row's view without `rider`, without
  `one_combat` or without the ultimate fails Maelstrom Pulse, Venomous Breath and Liliana, Death's
  Majesty each. The Jack of Hearts test hands `_tree_sweeps` its card's view effects.
- Lint, format and `uvx ty check src/` clean. The whole mtg-utils suite under an empty HOME and
  cache: 16,441 passed, 973 skipped, 1 failed (`test_proof_kit.py::test_an_interrupt_keeps_the_lock_and_starts_nothing[2]`,
  a timing test of the kit's lock, which passed alone, 3 of 3); the whole deck-forge suite: 3,023
  passed.
- The quick comparison against main's baseline (`quick/`, `quick-verdict.txt`): numbers on 35,447
  cards, link facts (0 loose or errored), lanes and both boards' need pages unchanged ("nothing the
  tuner reads moved"); the kit dumps no job read, so the census is its proof.
- The standing checks (`standing-checks-a4c7cffd.txt`): PASS (a/b 40 of 40, c PASS).

### What reads the read

The `board_wipe` `JobRead` (`job_quality.READS`: `orders`, `fill_orders`, `in_deck`) ORDERS the
tuner's wipe candidates (the fill's lead, `swaps.fill_lead`, and the upgrade order) and GATES an
upgrade by score; `issues._sweeps_creatures` GATES (a card the read sees no creature sweep in is
no board-wipe upgrade job); `upgrade_gates._sweeps_fewer_kinds`, `_bounces_for_a_kill`,
`_spares_less_of_the_deck`, `_sweeps_no_creatures` and `board_wipe.keeps_commander` /
`kills_commander` GATE a wipe swap. Nothing COUNTS by it: the rows count by the links
(`labels.sweeps_for_a_row`).

Five IN cards sweep no creature (Rebuild, Reduce to Dreams, Hurkyl's Recall, Remove
Enchantments, Joyful Stormsculptor): `swaps`' `_sweeps_no_creatures` now bars them from
unnamed board-wipe fills; four sweep creatures (Brightflame, Coward // Killer, Goblin
Swine-Rider, The Great Aurora) and become board-wipe upgrade jobs by
`issues._sweeps_creatures` (Coward // Killer in Timey-Wimey, 0.11).

### What stays known wrong

- The stopped classes above: 7 "each player sacrifices all" sweeps of Commander's row (All Is
  Dust, Living Death, Killing Wave) still have no score, so the fill sorts them last and
  `_sweeps_creatures` keeps them from the wipe job; so do the 17 sweeps whose filter names no
  permanent type the read reads (Goblin Pyromancer, Day of Black Sun).
- Remove Enchantments is scored (0.23) as a bounce of everyone's enchantments; its text returns
  only cards its controller owns and controls, and Auras on its controller's permanents or on
  attacking creatures, the view's own known wrong (the board-wipe keys, part one).
- Hurkyl's Recall reads `one_sided` 0: "target player owns" is ownership, and the read's
  `one_sided` reads control (`filter_controller`).
- Brightflame and Coward // Killer read as mode `other`, with no damage amount: the read's
  recovered arm has no mode for a parked damage clause (Harsh Mercy's destroy reads `other` too).
- The Great Aurora's controller reads `ScopedPlayer` (each player's own), `one_sided` 0, as it
  should; its tuck takes the caster's permanents too, which the read cannot weigh against the
  lands each player puts back.

### Odd offers (both readings; settled at merge by the coordinator's G167: each as built)

G167: Joyful Stormsculptor keeps its score until a slice refuses a sweep of battles alone (the
gates keep it out of every creature-wipe slot today); "each other creature that shares a color
[or a creature type] with it" (Brightflame, Coward // Killer) is a population, not the
same-name or attached rider of the owner's boundary (2), and stays a sweep for the row and the
read; Hezrou sweeps every blocking creature (G149) and stays.

- **Joyful Stormsculptor** (damage to each battle an opponent protects, −0.39): (a) as built, a
  sweep of the view's (`sweeps_for_the_row` takes a `defense` link), scored with no swept type
  (breadth 0, creatures 0); (b) none, as `sweeps_away` and the row's count refuse damage to a
  battle alone ("no sure removal of one").
- **Brightflame, Coward // Killer** (a target and every creature sharing a colour or a creature
  type with it): (a) as built, sweeps of the view, read by the recovered arm; (b) riders on one
  object, as the owner's ruling (2) takes a same-name rider, which the view does not read today.
- **Hezrou** ("each blocking creature gets -1/-1" whenever creatures you control become blocked):
  (a) as built, a row sweep (every blocking creature, G149), its trigger read as `repeat`; (b) one
  combat's creatures, refused as Venomous Breath is.

### The independent review, the scoring run and the merge gate (the coordinator's, 2026-12-15)

- The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-wipe-job-read.md`):
  merge after text fixes, applied; no code changed. All 834 cards scored on both sides
  have features equal bit for bit; its hand recomputation of Rebuild (0.19) and Reduce to
  Dreams (0.22) equals the code's; the walk everywhere fails 5 tests and the verb match
  dropped fails 20; the builder's one failing test in its whole run (a proof-kit lock
  timing test) cannot be reached by this diff, and CI's run passes it.
- The coordinator's G167: the three odd offers as built.
- Scoring run N203 against N186 (the 55 precons): 3 changed pairs, on one deck
  (Timey-Wimey: Coward // Killer, now a board-wipe job card at 0.11, is upgraded to Martial
  Coup on the board-wipe page where it was upgraded to Swords to Plowshares as removal;
  Grasp of Fate takes Swords to Plowshares where it took Path to Exile; The Moment is
  upgraded to Riftmarked Knight; guide adds 11 and cuts 16 unchanged), read as the slice's
  intended effect and told to the owner with G167.
- The merge gate: the branch on main e69bfb2f; ONE full dump of the head 970cbe4b (the
  merged head's source and tests trees are equal to it; text followed) from main's
  checkout against main's baseline `a4d0d854…`
  (`~/mtg/tuner-work/cause-graph/impact/wipe-job-read/dump-970cbe4b/`,
  `verdict-mine-970cbe4b.txt`): nothing the kit dumps moved (numbers, link facts, link
  values, lanes, need pages, card basics: none); the kit dumps no job read, so the census
  above is the proof of what moved. CI's checks pass (16,442 passed in the mtg-utils
  suite).

