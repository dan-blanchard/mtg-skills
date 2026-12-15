## Amendment, 2026-12-14: the board-wipe lanes become labels, part two: the mass-removal keys

The last two board-wipe idents become thin emitters over the views ADR-0070's amendment
"the board-wipe labels: a view per key" built: `mass_removal|you|creature` on
`labels.kills_en_masse` and `mass_removal|you|` on `labels.sweeps_away`, one per commit,
after a first commit that narrows both views to reach `all`, as part one ("the board-wipe
lanes become labels, part one") and the removal keys did. Outputs:
`~/mtg/tuner-work/cause-graph/impact/wipe-keys-2/` (card texts `cards.txt` by `uv run
proof-kit card`; rule texts `rules.txt` by `rules-lookup` on the 2026-06-19 rules file;
the views probe `views_probe.py` → `views-<sha>.jsonl.gz`, `views_diff.py` →
`views-diff-11995bfc.txt`; the lanes probe `lanes_probe.py` and `lanes_probe_diff.py` →
`lanes-probe-diff-6dccf24d.txt`; the ledger census `rows_census.py` →
`rows-census-wip.txt`; the readers `readers.py` → `readers-6dccf24d.txt`; the board-wipe
job read `bw_jobread.py` → `bw-jobread-diff.txt`; the quick comparison
`quick-6dccf24d/` and `verdict-quick-6dccf24d.txt`; the scoring decks `precons.py` →
`precons.txt`; every script runs through `run.sh` on a `git archive` of the tree).

### The decisions it builds on

- The coordinator's G152 (under the owner's delegation, 2026-12-14): "THE EACH-PLAYER
  EDICTS STAY OUT OF THE BOARD-WIPE KEYS ... When those keys switch, the views take reach
  `all` only ...; the each-player edicts are served by the edict key, and the board-wipe
  ROW keeps counting them by its own line."
- The owner's "THE BOARD-WIPE FAMILY'S BOUNDARIES" (2026-12-13): (2) "a same-name or
  attached-to-it rider makes no board wipe"; (3) "a sweep of one combat's creatures is in
  the label and not served as a board wipe ... out of the wipe keys"; (4) "own-token
  cleanups out; one-type sweeps in". The owner's "SWEEPS OF ALL ATTACKERS STAY BOARD
  WIPES" (2026-12-14) and the coordinator's G149 and G156 (one other creature's combat).
- Strict membership (2026-11-28): by the rules alone; relevance is asked only where a
  count or an offer is made.

### The each-player clause (11995bfc)

`sweeps_away`, and through it `kills_en_masse`, takes `reach == "all"` beside
`sweeps_for_the_row`, which is unchanged: the board-wipe row and its search keep counting
the edicts by their own line. CR 701.21a: "To sacrifice a permanent, its controller moves
it from the battlefield directly to its owner's graveyard." Over every card the bulk
holds (`views-diff-11995bfc.txt`): 165 cards (155 legal anywhere, 149 Commander-legal)
leave `sweeps_away` and 152 (142, 137) leave `kills_en_masse`, every one of them a card
whose row sweep is an each-player link not reaching all ("Each player sacrifices two
creatures of their choice" — Barter in Blood; "each opponent sacrifices a creature of
their choice" — Butcher of Malakir); none enters; the row's sweep read moves on no card.
The seven "each player sacrifices all" cards stay in `sweeps_away` (All Is Dust, Bringer
of the Last Gift, Living Death, Living End, Scrap Mastery, Single Combat, Wave of
Vitriol), five of them in `kills_en_masse` too (Scrap Mastery and Wave of Vitriol take no
creature).

### The two switches

1. `mass_removal|you|creature` (691e1830) emits where a leave link of the face is in
   `kills_en_masse`: a sweep of the key whose creatures die (CR 700.4: "The term dies
   means 'is put into a graveyard from the battlefield.'"). The hand walk
   `removal_tutors.kills_creatures_en_masse`, which only this subject called, is deleted
   with `_MASS_KILL_TAGS`, `_OVERLOAD_KILLS` and `_RECOVERED_KILL_VERBS`.
2. `mass_removal|you|` (6dccf24d) emits where a leave link of the face is in
   `sweeps_away`, and the subject as in 1. Two bridge-ledger rows pinned by the key keep
   the legal cards the links cannot read, each gap-gated on no link in the view:
   `negated_arm_mass_exile_unread` (Avatar's Wrath, "airbend all other creatures": a
   typed `ChangeZoneAll` to exile whose `And` filter holds a `Not` arm, which
   `deaths._names_a_permanent` reads as naming no permanent) and
   `parked_mass_exile_unread` (Sculpted Sunburst, Selective Obliteration, and Sunimret,
   legal nowhere: a parked exile the recovery grammar reads as every permanent of a swept
   type, `reads.recovered_each_permanent`, which the leave walk's
   `deaths.RECOVERED_ROUTES` do not read). Neither serves the `creature` subject (an
   exile kills nothing). The older rows `one_sided_sweep_creature_half_dropped` (Path of
   Mettle) and `creature_sweep_branch_dropped` (Catastrophe, the `creature` subject)
   fire as before. `rows-census-wip.txt`: each row's shape matches only its pins on the
   whole bulk.

Hand code deleted: the lane body and `_board_wipe_signals`. The walk `mass_removal_effects`
stays, with the arms the old lane docstring described moved onto it: the board-wipe job
read (`job_quality/board_wipe.py`) calls it, and its code is unchanged.

### The lanes diff (`lanes-probe-diff-6dccf24d.txt`; every card the bulk holds, 35,447)

| ident | holders before / after (legal) | in | out |
|---|---|---|---|
| `mass_removal|you|` | 802 / 804 | 30 | 28 |
| `mass_removal|you|creature` | 672 / 683 | 32 | 21 |

(`recount-6dccf24d.txt`; Commander-legal 793 / 795 and 665 / 675.) The kit's lanes diff
(`lanes_diff.py` → `lanes-diff-6dccf24d.txt`) is the probe's 83 cards and 24 more whose
`mass_removal|you|` signal changes by its text alone (the old lane quoted a parked
clause, the emitter quotes none: Angrath, Minotaur Pirate; Bonfire of the Damned).

No other ident moves but one (below). Every card, by class, each read from its text:

`mass_removal|you|`, IN (30 legal):

- one creature type or tokens, by ruling (4) (12): Aether Snap ("exile all tokens"),
  Angel of Glory's Rise ("exile all Zombies"), Chainer, Dementia Master ("exile all
  Nightmares"), Drudge Spell ("destroy all Skeleton tokens", G153), Goblin Pyromancer
  ("destroy all Goblins"), Hazezon Tamar, Pure Reflection, Sengir Autocrat, Serene Heart
  ("Destroy all Auras"), The War Games, Tivadar's Crusade, Zombie Apocalypse.
- each player sacrifices all of a kind (7): All Is Dust, Bringer of the Last Gift, Living
  Death, Living End, Scrap Mastery, Single Combat, Wave of Vitriol.
- others the label reads and the lane missed (4): Day of Black Sun ("Destroy those
  creatures", CR 701.8a), Killing Wave ("For each creature, its controller sacrifices it
  unless they pay X life"), Pure // Simple ("Destroy all Auras and Equipment"),
  Suleiman's Legacy ("destroy all Djinns and Efreets").
- a mass tuck (2): Aetherspouts, The Great Aurora.
- "each other creature that shares X with it", G145 (2): Brightflame, Coward // Killer.
- every attacker and blocker, the owner's ruling of 2026-12-14 (1): Goblin Swine-Rider.
- a one-sided shrink (1): Wind Shear ("Attacking creatures with flying get -2/-2").
- Welcome to . . . // Jurassic Park ("Destroy all Walls"), one type; and three cards legal
  nowhere.

`mass_removal|you|`, OUT (28 legal):

- a same-name or attached-to-it rider, ruling (2) (11): Banishment, Bile Blight,
  Declaration in Stone, Deputy of Detention, Detention Sphere, Echoing Calm, Echoing
  Decay, Echoing Ruin, Legion's End, Maelstrom Pulse, Sever the Bloodline.
- the card's own combat, ruling (3) (5): Abu Ja'far, Cathedral Membrane, Defiant
  Vanguard, Kjeldoran Frostbeast, Wall of Nets.
- one other creature's combat, G149 and G156 (4): Gaze of the Gorgon, Glyph of Doom,
  Glyph of Reincarnation, Venomous Breath.
- your own side only, the label right (4): Cinder Giant, Glimpse of Tomorrow ("Shuffle
  all permanents you own"), Sorrow's Path, Splintering Wind.
- the permanents come back, the label right (4): Golden Argosy, Planar Guide, Sudden
  Disappearance, Thieves' Auction.
- and Isle of Vesuva, legal nowhere.

`mass_removal|you|creature`, IN (32 legal): the plain key's INs whose creatures die
(All Is Dust, Bringer of the Last Gift, Living Death, Living End, Single Combat; Day of
Black Sun, Killing Wave, Suleiman's Legacy; Drudge Spell, Goblin Pyromancer, Pure
Reflection, Tivadar's Crusade, Zombie Apocalypse; Brightflame, Coward // Killer; Goblin
Swine-Rider; Wind Shear; Welcome to . . . // Jurassic Park); Call to the Void ("Destroy
each creature chosen this way", the lane holding the plain key alone); -1/-1 counters
or a one-sided or granted shrink the old creature read missed (13): Archfiend of Ifnir,
Black Sun's Zenith, Carnifex Demon, Choking Fumes, Contagion Engine, Darkness Descends,
Gloomdrifter, Harbinger of Night, Infestation, Liliana's Influence, Lockjaw Snapper,
Midnight Banshee, Soul Snuffers.

`mass_removal|you|creature`, OUT (21 legal): "exile it instead", no creature dies, the
label right (6: Anger of the Gods, Crush the Weak, Draconic Intervention, Gallifrey Falls
// No More, Underworld Fires, Yamabushi's Storm); noncreature permanents only (Blot Out
the Sky); and the plain key's OUTs that held the subject (ruling (2): Bile Blight,
Echoing Decay, Maelstrom Pulse; ruling (3): Abu Ja'far, Cathedral Membrane, Defiant
Vanguard, Kjeldoran Frostbeast; G149/G156: Gaze of the Gorgon, Glyph of Doom, Glyph of
Reincarnation, Venomous Breath; own side: Cinder Giant, Sorrow's Path, Splintering Wind).
Catastrophe keeps it by its row.

Against the views' census: the each-player class (155 / 142) is gone by the clause; the
own-token cards (Saproling Burst, Tombstone Stairwell, Arcane Artisan, Dual Nature) and
G149's (Giant Albatross, Ib Halfheart, Goblin Tactician, Trailblazer's Torch) do not
enter (`tokens_only`, `one_combat`); every other card is in the class the census gave it.

One other ident: `voltron_matters|you|carrier|low` enters on Kjeldoran Frostbeast, the
membership floor's commander-damage fallback, which fires on a creature with power 2 or
more and no other high-confidence plan (`has_other_plan`): its only plan key was
`mass_removal`.

### Every reader, its offers before and after (`readers-6dccf24d.txt`; legal and not)

- The "Board wipes" serve (`signal_specs/data_1.py`, `("mass_removal", "you")`, serve
  `mass_removal|you|`, its extras reanimation and board protection): 33 cards on (the
  plain INs), 29 off (the plain OUTs).
- The "Mass-death payoff" serve (`data_4.py`, `mass_removal|you|creature` and
  `creature_recursion|you|mass`): 31 on, 22 off; its "Board wipes (mass death)" extra
  (`_shared._BOARD_WIPE_EXTRA`, the subject alone, searched by the `board-wipe` preset):
  35 on, 22 off (the subject's INs and OUTs). Its comment, which called a one-type sweep
  no mass death, now says what is built (ruling (4)).
- The `board-wipe` preset (`mass_removal`, `mass_bounce`, `population_shrink`): 32 on, 29
  off (Wind Shear held `population_shrink` before). Through it `roles.is_board_wipe` where
  no board is measured (60-card formats, `set_scan`) counts the same cards and the
  `board_wipe` role search sources them there.
- The `removal` preset by its keys (`mass_removal` among six; `is_interaction` reads it):
  30 on, 18 off (the rest of the OUTs hold another of its keys; Bile Blight and Echoing
  Decay stay in the preset by its toughness arm; Venomous Breath, Gaze of the Gorgon,
  Glyph of Doom, Glyph of Reincarnation, Abu Ja'far, Cathedral Membrane and Defiant
  Vanguard now hold no removal ident: the backlog, and the next slice); its toughness arm, a
  link view, is unchanged.
- `_tuner/metrics._SPINE_AVENUE_KEYS`: a spine key held by 27 more cards and 17 fewer.
- The membership floor: `has_other_plan` silences the voltron fallback on Kjeldoran
  Frostbeast no more (above).
- The measured rows (the kit's `wipe_row` and `removal_row` on the Commander, Brawl and
  limited boards): moved on no card; they read `sweeps_for_the_row` /
  `removes_for_the_row`, which this slice leaves as they were.
- The board-wipe job read (`job_quality/board_wipe.py`): reads neither ident; its walks
  (`mass_removal_effects`, `mass_bounce_effects`, `mass_shrink_effects`) keep their code,
  and its key reads are `plus_one_makers` and the token keys. Over every card legal
  somewhere (33,303; 845 answered), score and features moved on 0 cards
  (`bw-jobread-diff.txt`).
- `edict_makers`, `keep_n_wrath`, `mass_land_denial`, `mass_bounce`, `population_shrink`:
  no card's answer moves (the lanes diff holds no other ident). `crosswalk` (`reads.py`,
  `core.py`) names the key in docstrings only.

### Proof

- The views probe (`views-diff-11995bfc.txt`, the each-player clause alone, every card
  the bulk holds, 0 errors): the 155 legal each-player cards leave `sweeps_away`, the 142
  of them that kill a creature leave `kills_en_masse`, the 7 "sacrifices all" stay, and
  `sweeps_for_the_row` moves on no card.
- The quick comparison of 6dccf24d against main 5c782eaf's kit baseline
  (`verdict-quick-6dccf24d.txt`): numbers none on 35,447 cards, card basics 0, link facts
  0 cards and 0 loose or errored links, lanes on 107 cards (the 83 of the diff and the 24
  by text alone), need pages 503 (Commander) and 342 (Historic Brawl) with none changed,
  107 dirty cards each, the clean-card sample 0 of 300 differing, the table scan 31 rows
  ok. QUICK READING: "tuner-read values moved: lanes on 107 cards". A quick dump is no
  merge proof: the full dump is the coordinator's.
- Tests (real cards): `test_links_wipe_views.py` (Barter in Blood and Butcher of Malakir
  out of both views and still a sweep for the row; All Is Dust, Living Death in);
  `test_links_wipe_keys.py` (the INs with the subject: All Is Dust, Living Death, Living
  End, Tivadar's Crusade, Day of Black Sun, Killing Wave; the INs without it:
  Aetherspouts, Wave of Vitriol, Anger of the Gods; the each-player edicts out and still
  `edict_makers`; the OUTs Maelstrom Pulse, Abu Ja'far, Wall of Nets, Glyph of Doom,
  Golden Argosy, Thieves' Auction, Glimpse of Tomorrow, Saproling Burst; the three
  ledger-kept cards and the rows' pins; the lane against its views on every snapshot
  card). `uv run build-card-snapshot` added Selective Obliteration. The flagship
  `tests/deck-forge/test_signal_keys_real_cards.py` proves the key (Wrath of God).
- Two older pins turned (5th commit): `test_crosswalk.py`'s Living Death ("then
  sacrifices all creatures they control") is `mass_removal` by G152, and the v23 pin and
  `test_serve_idents_data_1.py` drop Bile Blight (ruling (2)).
- Lint, format and `uvx ty check src/` clean; both whole suites under an empty HOME and
  cache (`suite-mtg-utils.txt`, `suite-deck-forge.txt`): mtg-utils 16,345 passed, 973
  skipped; deck-forge 3,023 passed. The standing checks: `standing-checks-<sha>.txt`.
- Scoring decks holding a card whose idents change (`precons.txt`): EldraziUnbound_CMM
  and EldraziIncursion_M3C (All Is Dust), GraveyardOverdrive_M3C and SquirreledAway_BLC
  (Maelstrom Pulse), SultaiArisen_TDC and NecronDynasties_40K (Living Death),
  TimeyWimey_WHO (Coward // Killer; Gallifrey Falls // No More), BlightCurse_ECC
  (Archfiend of Ifnir, Black Sun's Zenith, Carnifex Demon, Midnight Banshee, Soul
  Snuffers), EternalMight_DRC (Archfiend of Ifnir), RevenantRecon_MKC (Black Sun's
  Zenith).

### What stays known wrong

- Avatar's Wrath, Sculpted Sunburst and Selective Obliteration keep the key by ledger rows
  until the leave walk reads a `Not` arm and a recovered exile (the backlog's "A recovered
  exile has no route"); Catastrophe's creature branch and Path of Mettle's damage half by
  their older rows.
- Kjeldoran Frostbeast is a voltron carrier by the floor's fallback (above).

### Odd offers (both readings; settled at merge by the coordinator's G158, the first one put to the owner)

G158: Wind Shear, the one-type and -1/-1 sweeps on the mass-death serve and Kjeldoran
Frostbeast's fallback ident stand as built (each is what the text says; the floor works
as designed). The first offer, a sweep of a creature type the card itself makes (Sengir
Autocrat, Hazezon Tamar, Chainer, Pure Reflection, and Drudge Spell by G153), merges as
built and is put to the owner by picker: by the text every such permanent from every
source, a one-type sweep; by the example in his own ruling (4), a cleanup and no board
wipe. The answer is built in the next slice.

- Cleanups of one creature type that is the card's own kind, newly on "Board wipes", in
  the `board-wipe` preset and so a 60-card board wipe: Chainer, Dementia Master ("exile
  all Nightmares"), Hazezon Tamar ("exile all Sand Warriors"), Sengir Autocrat ("exile all
  Serf tokens"), Pure Reflection ("destroy all Reflections"), The War Games ("exile all
  Warriors"), Angel of Glory's Rise ("exile all Zombies"), Aether Snap ("exile all
  tokens"). (a) As built: each takes every such permanent from all sources, a one-type
  sweep by ruling (4), as G153 read Drudge Spell. (b) For Chainer, Hazezon Tamar, Sengir Autocrat and Pure
  Reflection the type is the one the card itself makes or turns creatures into (Aether
  Snap makes no tokens, Angel of Glory's Rise is no Zombie, The War Games gives Warriors
  to every player), a drawback or cleanup no player would sweep for: no board
  wipe for a count or an offer.
- One-type and -1/-1 sweeps newly on "Mass-death payoff" and its "Board wipes (mass death)"
  extra: Tivadar's Crusade, Goblin Pyromancer, Drudge Spell, Pure Reflection, Suleiman's
  Legacy, Welcome to . . . // Jurassic Park; Black Sun's Zenith, Archfiend of Ifnir,
  Carnifex Demon, Midnight Banshee, Soul Snuffers. (a) As built: creatures die en masse
  (CR 700.4), what an aristocrats payoff wants. (b) The serve's own comment before this
  slice: a one-type sweep is no board's mass death. The serve's meaning changes, not only
  its comment: before this slice one-type sweeps held no `mass_removal` key.
- Wind Shear ("Attacking creatures with flying get -2/-2 and lose flying until end of
  turn"), newly on "Board wipes" and in the `removal` preset's keys (it held
  `population_shrink` and so the `board-wipe` preset before): (a) every attacker it names,
  as the owner's 2026-12-14 ruling keeps sweeps of all attackers; (b) a combat trick
  against fliers, no board wipe.
- Kjeldoran Frostbeast, newly `voltron_matters|you|carrier` by the floor's fallback once
  `mass_removal` no longer counts as its plan: (a) as built, a 2/4 creature with no other
  plan reads as a body to suit up; (b) its end-of-combat kill is its plan and it is no
  voltron carrier.

### The independent review, the scoring run and the merge gate (the coordinator's, 2026-12-14)

- The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-wipe-keys-2.md`):
  merge after text fixes, applied. Every class read from its cards' text matches the
  ruling it cites but Call to the Void (the backlog); the deleted helpers have no caller
  left; the job read's `mass_removal_effects` code is unchanged; both ledger rows fire
  only on their pins; its mutation (the reach-`all` clause removed) fails eight named
  tests.
- The coordinator's G158 (the odd offers) and the known wrong the review found: seven
  combat-population kills hold no removal ident until the next slice.
- Scoring run N195 against N186 (the 55 precons): 0 changed pairs, though ten precons
  hold a card whose lanes change.
- The merge gate: the branch on main 5c782eaf; ONE full dump of the head 86da45b3 (the
  source and test trees of the merged head are equal to it) from main's checkout against
  main's baseline `392fd204…` (`~/mtg/tuner-work/cause-graph/impact/wipe-keys-2/dump-86da45b3/`,
  `verdict-mine-86da45b3.txt`): lanes on 107 cards (the 83 of the diff and the 24 whose
  quoted text alone changes); numbers, card basics, link facts, link values and need
  pages on both boards none. CI's checks on that head pass (the whole mtg-utils suite
  16,345 passed, deck-forge 3,023).

