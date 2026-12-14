## Amendment, 2026-12-14: the board-wipe labels: a view per key

The board-wipe lanes become named views over the leave links, a key at a time, as the
removal keys did ("the removal labels: two facts and a view per key"). This slice is the
design's step 1 (`~/mtg/tuner-work/cause-graph/drafts/design-wipe-label.md`, re-census
`drafts/recensus-wipe-label.md`): one view per board-wipe key, registered, and censused
against today's lane key over the whole bulk. NOTHING READS THE VIEWS: no lane, number,
row or page moves. Outputs: `~/mtg/tuner-work/cause-graph/impact/wipe-views/` (the
re-census's `probe.py`, changed to emit each sweep link's facts and the views' verdicts,
→ `probe-8edac378.jsonl.gz`; `census_views.py` → `census-8edac378.txt`;
`classify_views.py` → `classes-8edac378.txt`; `diff_refined.py` → `diff_refined.txt`;
`mutate.py` → `mutations.txt`; the quick comparison `quick-<sha>/` and its verdict). Card
texts are `uv run proof-kit card` (`cards.txt`, `cards-tests*.txt`); rule texts
`rules-lookup` on the 2026-06-19 rules file.

### The decisions it builds on

- The owner's "THE BOARD-WIPE FAMILY'S BOUNDARIES" (2026-12-13): (1) a planeswalker's
  ultimate is out of the row; (2) "a same-name or attached-to-it rider makes no board
  wipe ... out of the wipe row's noncreature arm and the wipe searches"; (3) "a sweep of
  one combat's creatures is in the label and not served as a board wipe ... out of the
  wipe keys"; (4) "own-token cleanups out; one-type sweeps in".
- The owner's "SWEEPS OF ALL ATTACKERS STAY BOARD WIPES" (2026-12-14) and the
  coordinator's G149: ruling (3) reaches only the card's own combat (`own_combat`);
  Goblin Swine-Rider's "each attacking creature and each blocking creature" stays a wipe;
  another named creature's combat and an Equipment's creature's are one combat's
  creatures too, out in a later slice. G145: "each other creature that shares X with it"
  is a narrowed sweep. G147: the first board-wipe slice's odd offers.
- The coordinator's answers to this slice (2026-12-14): the views are built on
  `labels.sweeps_for_the_row`, the source of truth for "a sweep" (reach all OR each
  player's), so the each-player-only cards are an extra label-only class, not narrowed
  away; the `creature` subject is a per-link function beside `KEY_VIEWS`, as
  `land_removal_kind` is.

### The views

At the end of the removal views in `labels.py`, each `sweeps_for_the_row(link)` (removal,
reach all or each player's, no planeswalker's ultimate, no `rider`, not `own_combat`)
and the key's own clauses:

| key | view | beyond `sweeps_for_the_row` |
|---|---|---|
| `mass_removal|you|` | `sweeps_away` | not to hand (`mass_bounce`'s); not lands alone (land destruction's); not the `defense` route (damage to battles alone, CR 120.3h + 704.5v: no sure removal of one, as in the removal key); not a continuous toughness change (`delivery` `static`: `population_shrink`'s) |
| `mass_removal|you|creature` | `kills_en_masse` | `sweeps_away`, `creature`, to a graveyard (CR 700.4: "The term dies means 'is put into a graveyard from the battlefield.'") |
| `mass_bounce|any|` | `bounces_en_masse` | `bounces` (a move to hand, no ultimate), reach all, not lands alone |
| `population_shrink|any|` | `shrinks_en_masse` | reach all, the `shrink` route (CR 704.5f), one-shot or continuous |

`KEY_VIEWS` holds `mass_removal`, `mass_bounce` and `population_shrink` beside the removal
keys: every view is removal, so the table and its per-card form (`card_key_view_links`,
the removal links) hold them, and `test_every_view_is_removal` covers them. The
`creature` subject is `kills_en_masse`, one link at a time, as a land subject is
`land_removal_kind`. The clauses "not to hand", "not lands alone", "not `defense`" and
"not static" are the design's split of the family between its keys, no ruling.
`keep_n_wrath` has NO view: the links do not yet carry the kept count in every case
(a power-bounded or up-to keep, "the rest") nor the chooser's scope ("each opponent
chooses"): the re-census's plan items 6 and 7.

### The census (`census-8edac378.txt`; all / legal anywhere / Commander)

| key | both | lane only | label only | the re-census's refined (legal) |
|---|---|---|---|---|
| `mass_removal|you|` | 820 / 774 / 765 | 30 / 28 / 28 | 205 / 192 / 186 | 769 / 33 / 40 |
| `mass_removal|you|creature` | 693 / 654 / 647 | 19 / 18 / 18 | 192 / 179 / 173 | 649 / 23 / 39 |
| `mass_bounce|any|` | 51 / 51 / 49 | 3 / 3 / 3 | 5 / 5 / 5 | 50 / 4 / 5 |
| `population_shrink|any|` | 147 / 145 / 144 | 2 / 2 / 2 | 1 / 1 / 1 | 145 / 2 / 1 |

The difference from the refined counts (`diff_refined.txt`) is the each-player class
(E below: 155 legal on `|you|`, 142 on `|creature`), which the refined views left out by
reading reach all alone, and the slices merged since the re-census: Ember Gale (its side)
and Gaze of the Gorgon, Glyph of Doom, Glyph of Reincarnation, Venomous Breath (the built
`own_combat` takes only the source's own combat, G149) moved from lane only to both
(Trial // Error likewise on `mass_bounce`); Combo Attack, Nahiri's Wrath, Homing
Lightning, Izzet Staticaster, Light of Judgment and Vodalian War Machine left the label
side (their gaps closed); Giant Albatross, Ib Halfheart, Goblin Tactician and
Trailblazer's Torch entered it (the same narrower `own_combat`). Less E, every count
equals the refined count moved by exactly these cards.

### Every one-sided card in one class (`classes-8edac378.txt`; legal anywhere, `|you|` / `|creature`)

Label only, `mass_removal` (192 / 179):

- **E, 155 / 142**: each player's only, every one a sacrifice or a move each player makes
  (Abyssal Gatekeeper, "each player sacrifices a creature of their choice"; Barter in
  Blood, "Each player sacrifices two creatures of their choice"; Butcher of Malakir,
  "each opponent sacrifices a creature of their choice"). A sweep by
  `sweeps_for_the_row`; the lane does not hold it. NO RULING DECIDES THE KEY; both
  readings: (a) the row's sense, served as a board wipe (the row's own test already drops
  one creature per opponent on a one-opponent board); (b) an edict, `edict_makers`'s,
  not served as a wipe (the key slice would add `reach == "all"`). Not decided by the
  builder; settled at merge by the coordinator's G152: (b), as the design the owner's
  boundaries were ruled on has it (only "each player sacrifices all" is both an edict
  and `mass_removal`); the `mass_removal` key slice adds the clause, and the board-wipe
  row keeps counting these cards by its own line.
- one creature type or tokens, 12 / 5: the owner's ruling (4), "one-type sweeps in":
  label right, a lane gap (Tivadar's Crusade, Goblin Pyromancer, Aether Snap).
- each player sacrifices ALL of a kind, 7 / 5: label right (CR 701.21a), a lane gap (All
  Is Dust, Living Death, Wave of Vitriol).
- other, 4 / 4: label right, lane gaps: Day of Black Sun (a destroy after a mass effect,
  CR 701.8a), Suleiman's Legacy (one type, ruling 4), Killing Wave (each creature's
  controller sacrifices it unless they pay), Pure // Simple ("Destroy all Auras and
  Equipment", `|you|`), Call to the Void (the creatures each player chose, destroyed;
  `|creature`, the lane holding `|you|`).
- the tokens this card made, 4 / 2: the owner's ruling (4) takes them out, and the links
  lack the fact (`tokens_only` is not set on them: the re-census's plan item 5): label
  wrong until then (Saproling Burst, Tombstone Stairwell, Arcane Artisan).
- G149, 3 / 3: one combat's creatures, not the card's own (Giant Albatross; Ib Halfheart,
  Goblin Tactician; Trailblazer's Torch): out of the keys by G149 (2), a link gap for the
  next slice; label wrong until then.
- "each other creature that shares X with it", 2 / 2: a narrowed sweep by G145, label
  right (Brightflame; Coward // Killer).
- a mass tuck, 2 / 0: label right, a lane gap (Aetherspouts, The Great Aurora).
- S, 1 / 1: Goblin Swine-Rider, every attacker and blocker: a wipe by the owner's ruling
  of 2026-12-14; label right, a lane gap.
- -1/-1 counters or a one-sided or granted shrink, 1 / 14: label right (CR 704.5f), the
  lane's creature read misses it (Wind Shear; Black Sun's Zenith, Archfiend of Ifnir).
- legal nowhere: 1 / 1 legal of 4 (Welcome to . . . // Jurassic Park).

Lane only, `mass_removal` (28 / 18):

- R2, 11 / 3: a same-name or attached-to-it rider: the owner's ruling (2) takes it out;
  the lane is wrong (Maelstrom Pulse, Detention Sphere, Echoing Ruin).
- R3, 5 / 4: a sweep of the card's own combat, ruling (3); the lane is wrong (Abu Ja'far,
  Wall of Nets, Cathedral Membrane).
- no leave link, 4 / 0: the links cannot read the card: LEDGER ROWS for the key slice
  (the re-census's plan item 8: Avatar's Wrath's airbend, Sculpted Sunburst, Selective
  Obliteration, Path of Mettle's keyword-absence damage).
- your own side only, 4 / 3: label right, the lane's damage arm reads no controller
  (Cinder Giant, Sorrow's Path, Splintering Wind: "each creature you control").
- the permanents come back, 4 / 0: no removal by the label's `back` (Golden Argosy and
  Planar Guide return them at the next end step; Thieves' Auction puts them back
  redistributed, G127): label right.
- `|creature` only: "exile it instead", 6: no creature dies (CR 700.4), label right (Anger
  of the Gods, Crush the Weak, Yamabushi's Storm); noncreature permanents only, 1 (Blot
  Out the Sky), label right; an "or" of two sweeps whose creature arm is unread, 1
  (Catastrophe): a LEDGER ROW.

`mass_bounce|any|`: label only 5, a mass bounce of a type the lane does not name, label
right (Hurkyl's Recall, Rebuild, Cut the Tethers); lane only 2 with no leave link
(Consuming Tide, Raise the Palisade: LEDGER ROWS) and 1 R2 (Echoing Truth).
`population_shrink|any|`: label only 1, Gloomdrifter (a granted shrink), label right;
lane only 2 R2 (Bile Blight, Echoing Decay).

No class is new but E, S and G149 (the re-census's "one combat" class split by the
owner's ruling of 2026-12-14 and G149); every card of every class falls in a class the
re-census or a ruling named.

### What the key slices will need

| key | ledger rows (legal cards the links cannot read) | lane-only cards a ruling takes out | lane-only cards the label rightly drops | label-only cards that enter |
|---|---|---|---|---|
| `mass_bounce` | 2 (Consuming Tide, Raise the Palisade) | 1 (R2) | 0 | 5 |
| `population_shrink` | 0 | 2 (R2) | 0 | 1 |
| `mass_removal|you|creature` | 1 (Catastrophe) | 7 (R2 3, R3 4) | 10 | 179, of them E 142 |
| `mass_removal|you|` | 4 (and Sunimret, legal nowhere) | 16 (R2 11, R3 5) | 8 | 192, of them E 155 |

Before the `mass_removal` switches: a decision on E; the own-token fact (ruling 4: four
cards would enter wrongly); G149 (2)'s fact (three label-only cards would enter, and five
cards both sides hold would stay: Gaze of the Gorgon, Glyph of Doom, Glyph of
Reincarnation, Venomous Breath; Trial // Error on `mass_bounce`). `keep_n_wrath` waits on
the kept count and the chooser's scope.

### Proof

- Tests (`test_links_wipe_views.py`, real cards): per view its cards in and out (an
  ultimate, a same-name rider, the card's own combat, a targeted kill, lands alone, each
  player's one bounce, a return to hand, battles alone, a continuous shrink, an exile, an
  "exile it instead"), the creature subject inside the plain one, registration, and the
  tree form equal to the card form; `test_every_view_is_removal` holds the new entries;
  Evacuation is `mass_bounce`'s too in `test_the_key_views`. `mutate.py` removed each
  clause in turn: every one fails a named test but `shrinks_en_masse`'s `reach == "all"`,
  which no link on the bulk turns (no shrink reaches each player alone).
- The census's card form equals its per-link verdicts on every card (an assertion in
  `census_views.py`); 0 probe errors on 35,447 cards.
- Lint, format and `uvx ty check src/` clean. Both whole suites under an empty HOME and
  cache (`suite-mtg-utils.txt`, `suite-deck-forge.txt`): mtg-utils 16,205 passed, 973
  skipped; deck-forge 3,023 passed.
- The quick comparison against main a0fddfd5's kit baseline (`quick-42e01e78/`,
  `verdict-quick-42e01e78.txt`): numbers none on 35,447 cards, link facts 0 cards, lanes
  0, need pages 503 (Commander) and 342 (Historic Brawl) with none changed, the table scan
  31 rows ok; "QUICK READING: nothing the tuner reads moved, as far as a quick dump can
  see". The kit's label columns (`removes`, `sweeps`, `is_removal`, `is_sweep`, the
  outlet links, in `facts.jsonl.gz`) are equal; the kit dumps no `KEY_VIEWS` view, so the
  new views show only in this slice's census. A quick dump is no merge proof: the full
  dump is the coordinator's.
- The probe ran on the views' code before the last docstring edit (`8edac378`, the tree
  of 41ac9a11 but one docstring line of `shrinks_en_masse`).

### The independent check and the merge gate (the coordinator's, 2026-12-14)

- The independent check (`~/mtg/tuner-work/cause-graph/drafts/review-wipe-views.md`, a
  checklist: the slice moves nothing): merge. Nothing reads the four views (`KEY_VIEWS`
  is indexed by name with existing keys; one test iterates it and passes); each view is
  a condition on link facts only and matches the table above; its own recount of
  `mass_bounce` from the saved probe gives 51 / 3 / 5; the class counts sum to every
  header, so no one-sided card is unclassed; ten cards read from their text fit their
  classes.
- The coordinator's G152: the 155 each-player edicts stay out of the board-wipe keys
  (reading (b) above); the `mass_removal` key slice adds the clause.
- No scoring run: the proof shows nothing the tuner reads moved.
- The merge gate: the branch rebased onto main d4a3d038; ONE full dump of the rebased
  head 401fc780 from main's checkout against main's baseline `1699dcf3…`
  (`~/mtg/tuner-work/cause-graph/impact/wipe-views/dump-401fc780/`,
  `verdict-mine-401fc780.txt`): numbers, card basics, link facts, link values, lanes
  and need pages on both boards none; "nothing the tuner reads moved". CI's checks on
  that head pass (the whole mtg-utils suite 16,234 passed, deck-forge 3,023).

