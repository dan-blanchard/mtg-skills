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
`peek2.py` for single cards).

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
