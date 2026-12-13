## Amendment, 2026-12-14: the removal lanes become labels, part three: the removal key

The design's step 3 (`~/mtg/tuner-work/cause-graph/drafts/design-removal-label.md`) for the
big key, `removal|you|`, as parts one and two did theirs, with the recount
(`~/mtg/tuner-work/cause-graph/drafts/recount-removal-key.md`) as its plan: the lane is a
thin emitter over its view in `labels.KEY_VIEWS`, the owner's three decisions of 2026-12-14
built ("THE `removal` KEY BEFORE IT SWITCHES"; the crimes page, his decision (3), is its
own slice after this one), and the coordinator's G125 (2) to (4). No link fact, number or
row answer changes. Outputs: `~/mtg/tuner-work/cause-graph/impact/removal-key/` (the
census recount on main 1fd7383e, `recount.py` → `recount-main.txt`; the readers before and
after, `readers.py` on main and on the branch → `readers-main.jsonl.gz`,
`readers-head-4.jsonl.gz`, `readers_diff.py` → `readers-diff.txt`; every mover classed,
`lanes_classes.py` → `lanes-classes.txt`; why each ledger card has no link,
`probe_gap.py` → `probe-gap.txt`; the 2HG gate's candidates `gate_try.py`; the `burn`
preset's damage leavers `burn_check.py`; the Aura kills `auras.py`; the mutations
`mutations.txt`; the full dump of the last code commit `dump-347cb1ea/` and its verdict).
Card texts are `proof-kit card` (`cards-gap.txt`, `cards-tests.txt`); rule texts
`rules-lookup` on the 2026-06-19 rules file (`rules.txt`).

### The decisions it builds on (quoted from the rulings digest)

- The owner, 2026-12-12 (the removal family's boundaries): (1) "untargeted, combat-tied,
  delayed and granted kills are in the `removal` key and served"; (2) "damage that can only
  remove a planeswalker is out of the `removal` key and its avenue".
- The owner, 2026-12-14 ("THE `removal` KEY BEFORE IT SWITCHES"): (1) "Stands": the
  planeswalker-only list (147 cards, 142 legal) leaves the key, its avenue, the `removal`
  preset and the 60-card interaction count; (2) "Targeted removal only": the count with no
  measured board reads removal that TARGETS (Murder, Lightning Bolt), "no Alaborn Zealot,
  Ohran Viper or The Tabernacle at Pendrell Vale"; (3) the crimes page "by the rule", its own
  slice after the key.
- The coordinator's G125: (2) the 2HG scan's removal reach "keeps the cards that can hit a
  planeswalker (the bucket's own subject)"; (3) the `burn` preset "is direct damage by its
  own description: it reads `direct_damage` and the key's damage routes only"; (4) "A
  TARGETED permanent its controller must sacrifice ... is removal of that permanent by
  strict membership (CR 701.21a; an effect, an opponent's permanent can leave, no choice
  of theirs): the key's view takes it".
- G119 (1) (a delayed kill of a targeted creature is `targeted`), G119 (2) (Aetherflux
  Reservoir by strict membership), G118 (ultimates out of the removal keys), the wipe
  boundaries (2) (a rider on one object is single-target removal), "keep own-target uses"
  and "you own" is yours.

### The census, recounted on main 1fd7383e

(all / legal anywhere / Commander-legal) The lane held 3,272 / 3,119 / 3,070 cards, its
view (`removes_one` as it stood) 3,217 / 3,073 / 3,026: both 3,059 / 2,925 / 2,878, lane
only 213 / 194 / 192, view only 158 / 148 / 148. Against the recount (main c36f13e7: 3,059 /
215 / 168): the misreads slice put Dead Reckoning and Midnight Arsonist in both and took
Suffocation and Your Inescapable Doom out of both (their damage is a player's), and took
the ten misread cards (Mind Whip, Justice, Lotleth Giant, Demanding Dragon, Simulacrum,
Captain's Hook, Divine Reckoning, Last One Standing, Sundering Titan, Uncontrolled
Infestation) out of the view-only side. Nothing else moved.

### The key (6c009b6f, ab9c0ace, d9248e92)

`removal_tutors._removal` emits `removal|you|` where the tree has a link in
`labels.removes_one`, and `removal|you|target` beside it where one of them is `targeted`
(CR 115.1; 115.10a: "Unless that object or player is identified by the word 'target' ...
it's not a target"). Deleted, each read by this lane alone (every caller checked in
`mtg-utils/src` and `tests`): its body (five arms), `_untyped_burn_reaches_board`,
`_SINGLE_TARGET_DAMAGE_TAGS` and `_COUNTER_TUCK_CHOICE_RE` with its re-export in
`lanes/__init__.py`. Kept, read by the walk or other lanes: `_recovered_removal`,
`_toughness_kill`, `_qualified_destroy_target_type`, `_tuck_preceded_by_selection`,
`out_of_reach`, `has_nested_damage_reaching`. The interaction job read and the `*-removal`
type presets read the walk (`removal_edict_answers`), not the key: neither moves (the dump).

The view takes a target its controller must sacrifice (G125 (4); CR 701.21a: "A player
can't sacrifice ... a permanent they don't control"): `labels._sacrifices_its_target`, a
`sacrifice` link that is `targeted`, has no `giver` and is `certain`. On the bulk seven
cards hold a targeted sacrifice another player's permanent can be; five are admitted
(Sarkhan the Mad's [−2], "Target creature's controller sacrifices it", already in the
lane; Arcum Dagsson, Ashling, the Extinguisher, Mercy Killing, Reweave enter) and two stay
out: Incriminate ("That player sacrifices one of them of their choice": the player picks,
the edict key's) and Star Athlete ("Its controller may sacrifice it": their choice). The
recount's 32 are the cards with a sacrifice of one permanent another player may control
and no giver: on main today six of them are `targeted` (the misreads slice's
`reads.sacrifices_a_target`; Star Athlete among them) and 26 name the permanent with no
"target" (Lingering Death, Slow Motion, the Flux enchantments), which stay out (the
backlog); Incriminate's link has a giver. `labels.removes`, `removes_for_the_row` and the removal number do not change.

`removal|you|target`: 3,131 / 2,993 / 2,946 cards; the key 3,246 / 3,101 / 3,053, so 115
hold the bare ident alone. `SERVED_SIGNAL_KEYS` lists keys, and `removal` is in it; the
key-agreement gate resolves a subject on a key that is not a subject key to the key's one
spec, `("removal", "you")`, whose serve names `removal|you|` alone, so `avenue_spec_for`
opens no avenue for `removal|you|target` or `removal|you|damage` (`Serve.counts_ident`),
and the "Removal / interaction" avenue serves exactly the bare key's cards.

THE AURAS (the coordinator's G132 (1), 12807280). The first build left an Aura's kill of
the creature it enchants out of the `target` subject, as the coordinator's brief said; that
was wrong. The owner's decision (2) is "removal that TARGETS", and the 177 / 41 he was shown
counted an Aura spell as targeted; CR 115.1b: "Aura spells are always targeted ... The
target is chosen as the spell is cast ... An Aura permanent doesn't target anything; only
the spell is targeted." So the emitter also writes `removal|you|target` where a link of the
view removes the object the card's own Aura spell targets: `labels.removes_its_aura_target`,
read from two facts only, the card's printed enchant ability (`ConceptTree.card_enchant_filter`,
phase's root-level `Enchant` keyword; CR 303.4a: "An Aura spell requires a target, which is
defined by its enchant ability") and the link's `on_host` (it takes the object the card is
attached to). An Equipment's `on_host` link and a card that only makes or becomes an Aura
have no enchant ability of their own. `DeathLink.targeted` does not change (the Aura
permanent's ability targets nothing); the crimes slice reads the same test. It adds the
subject on 26 cards, all legal (`auras.txt`: Aggression, Paroxysm, Watery Grasp, Yoke of the
Damned, Venom), every Aura the key holds by such a kill; an Aura whose record drops its
enchant restriction (the backlog's 27 faces) would read none, and none of the 26 is one.

### The lanes diff, every card classed (`lanes-classes.txt`)

The key moves on 188 / 170 / 169 cards out and 162 / 152 / 152 in, every one in a class of
the recount's (each card's text read there) or item 2's:

| | class | cards / legal | three cards |
|---|---|---|---|
| out | (c) damage only to a player or planeswalker, the owner's decision (1) | 147 / 142 | Lava Axe, Boros Charm, Balefire Liege |
| out | (a) your own land, artifact or the card itself made a 0/0 with counters (CR 704.5f kills nothing here) | 13 / 13 | Cyclone Sire, Crawling Barrens, Kenku Artificer |
| out | legal nowhere | 11 / 0 | Tax Bolt, Whammy Burn, Cleaver Blow |
| out | (a) a sweep whose only target is a player or planeswalker (`mass_removal` keeps it) | 8 / 6 | Bonfire of the Damned, Lavalanche, Chandra's Flame Wave |
| out | (a) your own permanent only | 6 / 6 | Rats of Rath, Whiptail Moloch, Zabaz, the Glimmerwasp |
| out | (c) a permanent "you own" ("Yours, everywhere") | 2 / 2 | Despotic Scepter, Staff of Compleation |
| out | (a) the countered card, no permanent (CR 701.6a) | 1 / 1 | Hinder |
| in | (c) the owner's (1): an untargeted kill | 62 / 58 | Aether Flash, Drop of Honey, Horobi, Death's Wail |
| in | (c) the owner's (1): a combat-tied kill | 49 / 49 | Ohran Viper, Alaborn Zealot, Thicket Basilisk |
| in | (a) a targeted destroy, damage or tuck the lane missed (CR 701.8a, 704.5g) | 25 / 20 | Consign to Dream, Toxic Stench, Wild Swing |
| in | (c) the owner's (1) and G119 (1): a delayed kill of a target | 8 / 7 | Berserk, Blood Frenzy, Winter's Chill |
| in | (c) the owner's (1): a granted kill | 5 / 5 | The Tabernacle at Pendrell Vale, Mirror Shield, Cruel Deceiver |
| in | (c) G125 (4): a target its controller must sacrifice | 4 / 4 | Arcum Dagsson, Ashling, the Extinguisher, Mercy Killing |
| in | (c) the wipe boundaries (2): a rider on one object | 4 / 4 | Strip Bare, Street Sweeper, Corrosive Ooze |
| in | (a) a destroy of a creature a player chooses (CR 701.8a) | 4 / 4 | Imperial Edict, Wei Assassins, Sadistic Shell Game |
| in | (c) G119 (2): a cost out of reach | 1 / 1 | Aetherflux Reservoir |

No (d) card: Sarkhan the Mad, the recount's one, is settled by G125 (4). Besides the key,
`removal|you|target` is added on 3,131 cards and `removal|you|damage` on 1,801 (the
proof), and six cards move on `voltron_matters|you|carrier` (below).

### The ledger (a0942bbc, 0ddb7c0a)

Deleted: `burn_planeswalker_target_dropped` (Cragganwick Cremator, Flames of the Blood
Hand, Kaboom!, Unstable Footing: damage to "target player or planeswalker", the owner's
decision (1)), with `_BURN_PLANESWALKER_RX` and its gap `_no_permanent_reaching_damage_node`,
which no other row read. Re-gated on the view (`_no_removal_link`) and moved beside the new
rows: `insult_injury_aftermath_face_removal` and `tetsuo_equipped_condition_removal_parked`
(Tetsuo's beside its parked-condition gap, so Awaken the Sleeper's "If it's equipped" does
not fire it). New rows, after a `probe_gap` pass (`probe-gap.txt`), grouped by gap, each
pinned by the key: `event_opened_parked_removal_held` (Argentum Masticore, Chomping
Mastasaur, Keranos, God of Storms, Magma Pummeler: a parked clause opening on its own event,
which `deaths._recovered_held` holds), `counted_parked_damage_held` (Ian the Reckless,
Morgue Burst, Mount Velus Manticore, Niv-Mizzet, Guildpact, Porcuparrot, Rumbling
Aftershocks, Sentinel Tower, Voracious Dragon, Zenith Flare: a parked burn of an amount
`deaths._recovered_amount` cannot state; read on the clause recovered as damage, so a "where
X" parked on a tap or a life loss is none), `target_and_mass_damage_read_as_sweep`
(Brightflame, Combo Attack), `granted_parked_destroy_unread` (Shackles of Treachery),
`copy_same_name_destroy_unread` (Callidus Assassin, Evil Twin), `toughness_exchange_damage_unread`
(Grim Contest; it also fires on The Great Aerie, a plane legal nowhere the lane held),
`per_opponent_target_damage_dropped` (Mega Flare) and `combat_state_target_damage_dropped`
(Sonar Strike), the last two listed misparses. Every one of the 23 cards targets the
permanent it removes ("any target", "target creature", "target nonland permanent",
"target Equipment"), so each row has a `removal|you|target` twin (`_removal_rows`); the
second round (G132 (2)) gives the rows whose removal is damage a `removal|you|damage` twin
and splits Argentum Masticore's destroy (`event_opened_parked_destroy_held`) from the three
burns (`event_opened_parked_damage_held`). On the
bulk each row fires on its pins alone (The Great Aerie apart; the readers probe's `ledger`).

### The readers, before and after (`readers-diff.txt`; out / in, legal anywhere)

- SERVE: the "Removal / interaction" avenue 170 / 152, exactly the key. The crimes serve
  (unchanged; it reads the key) 169 / 150: newly on, 119 legal cards by an untargeted
  link only (Ohran Viper, Aether Flash, Alaborn Zealot, the 26 Auras above among them) and
  31 targeted (Berserk, Consign to Dream, Mercy Killing); newly off, 169, the
  planeswalker-only class among them (Lava Axe and Boros Charm, crimes by CR 700.13): for
  the crimes slice.
- COUNT: the `removal` preset reads `removal|you|target` in place of the bare key, its other
  keys as they were: 154 / 40. The no-board interaction role (the 60-card tuner, slot
  budgets, `set_scan`, the `ROLE_SEARCH` prefilter; `cube_balance`, `cube_diff`,
  archetype-audit and card-search read the preset) 154 / 38 (main 92ee9cb8 against the
  branch, `readers-r2-*.jsonl.gz`), against the 177 / 41 the owner was shown. The
  differences left, each by its cause: 27 his list took out stay in, the 21 ledger cards
  (their rows emit the subject), Sarkhan the Mad (G125 (4)), and Bartz and Boko, Dead
  Reckoning, Master of the Wild Hunt, Midnight Arsonist and Signature Slam (the misreads
  slice made their links `targeted`); 4 leave that his list kept, the cards of the deleted
  row (Cragganwick Cremator, Flames of the Blood Hand, Kaboom!, Unstable Footing: his
  list counted them by their row); 7 his list brought in stay out, four misreads the
  misreads slice fixed (Demanding Dragon, Lotleth Giant, Mind Whip, Simulacrum), No Quarter
  (phase's fallback "any target" on an instruction that deals no damage is no target, CR
  115.4: that slice) and Imperial Edict and Wei Assassins (a creature a target opponent
  chooses is no target, CR 115.10a: that slice); and 4 enter that it did not count, the
  targeted sacrifices (Arcum Dagsson, Ashling, the Extinguisher, Mercy Killing, Reweave).
  No Aura differs now. The pins stay: Murder, Lightning Bolt, Condemn and Chaos Warp in;
  Alaborn Zealot, Ohran Viper and The Tabernacle at Pendrell Vale out of the count and in
  the key.
- The no-board board-wipe role: none. The measured-board rows, the removal number and the
  job read read the links and the walk: none (the dump).
- GATE: the 2HG scan's removal reach (`twohg_scan._removal_reach`) keeps a reach whose
  DAMAGE can take a planeswalker (G125 (2); `_ir_removal_reach` now says so) or that the
  `removal` key holds, whatever the role; any other reach still needs the role, as before
  (451d3d85, 347cb1ea). Gated on the walk's planeswalker reach of any kind, 65 legal cards
  would have entered (All Is Dust, the annihilators, Smokestack, Pox: `gate_try.py`). A
  planeswalker's ultimate reaches nothing (the coordinator's G132 (3), after G118,
  98abebb8): the shared walk's granted-body read does not hold back an emblem's damage, so
  the scan skips the granted bodies of a unit `reads.is_ultimate` names, and Chandra, Spark
  Hunter, Koth of the Hammer and Lukka, Wayward Bonder, whose only such damage is their
  ultimate's emblem, stay out. The bucket moves 20 / 3 legal. In: Aether Gust,
  Depressurize, Unification (targeted removal the lane missed, now in the count). Out, the
  20 that are no removal by the rules:
  - Argothian Uprooting, Case of the Filched Falcon, Crawling Barrens, Cyclone Sire,
    Emergent Sequence, Haunted Screen, Iron Man Armor, Kenku Artificer, Noyan Dar, Roil
    Shaper, Pizza Face, Gastromancer, Rootwise Survivor, Waker of the Wilds, Wall of
    Resurgence: each puts +1/+1 counters on a land, an artifact or itself and makes it a
    0/0 creature, which the counters keep alive (CR 704.5f kills nothing there);
  - Rats of Rath: "Destroy target artifact, creature, or land you control";
  - Rile: "Rile deals 1 damage to target creature you control";
  - Spiteful Bully: "3 damage to target creature you control";
  - Whiptail Moloch: "it deals 3 damage to target creature you control";
  - Wicked Guardian: "you may have it deal 2 damage to another creature you control";
  - Despotic Scepter: "Destroy target permanent you own" (the owner's "Yours, everywhere");
  - Staff of Compleation: "{T}, Pay 1 life: Destroy target permanent you own" (the same
    ruling).
- SERVE: the `burn` preset ("Burn / pingers") reads `direct_damage`, the key's
  `removal|you|damage` subject (`labels.damages_one`, emitted by the lane and by the ledger
  rows whose removal is damage, which get a `damage` twin: G132 (2), Argentum Masticore's
  destroy split into a row of its own) and a concept arm over the wipe label's damage links
  (`labels.damages_all`: a `sweeps` link by damage, no ultimate), the smallest structural
  read of a damage sweep (`direct_damage` holds a sweep only where it also hits a player).
  The first build read the key's damage links alone; G132 (2) keeps damage sweeps and the
  ledger's damage. It moves 1,217 / 219 legal (`burn-classes.txt`): out, 1,205 with no
  damage link (destroy, exile, tuck, sacrifice, shrink, bounce: Murder, Beast Within, Chaos
  Warp), 7 fights (Plow Through, Kogla, the Titan Ape, Rhino's Rampage, Hivespine Wolverine,
  Kogla and Yidaro, Sawblade Slinger, The Curse of Fenric) and 5 with damage to your own
  permanents or the card itself only (Goblin Tinkerer, Rile, Spiteful Bully, Whiptail
  Moloch, Wicked Guardian), as G132 (2) rules; in, 196 damage sweeps the key never held
  (Pyroclasm, Anger of the Gods, Blasphemous Act: the sweep arm reads every one, not only
  those the old preset held) and 23 damage kills newly in the key with no player damage
  (Aether Flash, Caltrops, Circle of Flame, Guilty Conscience, Sarkhan the Masterless).
- GATE: the membership floor's voltron fallback (`voltron_matters|you|carrier`, the low
  commander-damage subject a creature with no other plan takes) moves on six cards,
  each right by its own rule (texts read): Rats of Rath ("Destroy target artifact,
  creature, or land you control"), Spiteful Bully and Whiptail Moloch (3 damage to "target
  creature you control") take it, their only removal key gone; Dinosaur Hunter, East-Mark
  Cavalier and Vampire Slayer ("Whenever this creature deals damage to a Dinosaur /
  Goblin or Orc / Vampire, destroy that creature") lose it, holding the key. None is
  legendary. Nothing changed.
- `_tuner.metrics._SPINE_AVENUE_KEYS` holds `removal`: the avenue stays spine-excluded.
  No other reader of a `removal` ident (`need_reads`, `pair_reads`, the card gates,
  `cut_check`, `deck_stats` and the DOER subjects read none).

### Proof

The full dump of 98abebb8 (the last code commit, on main 92ee9cb8) against main's baseline
`516dc1cc…` (`verdict-98abebb8-vs-main.txt`): numbers none on 850,728 cells, card basics
none, link facts and link values 0 cards, the need-read numbers none, need pages 503 / 342
with none changed in order or value on either board, the table scan 31 rows ok. Lanes on
3,434 cards (`lanes-diff-98abebb8.txt`), every one accounted for: 344 move on the key (188
out, 162 in, less the six below: every one classed above), six on the key and on
`voltron_matters|you|carrier`, and 3,084 on the subjects alone (1,283 gain `target`, 1,797
`target` and `damage`, 4 `damage`). No label boolean moves. VERDICT: TUNER-READ VALUES
MOVED (scoring run needed): lanes on 3434 cards. (The first build's full dump, of 347cb1ea
before the rebase as a44f79f1, `verdict-a44f79f1-vs-main.txt`, read the same with lanes on
3,420 cards.)

The scoring decks (`~/mtg/tuner-work/w-2026-11-27/roots/{25,ho,fresh}`): six of 55 hold a
card the key moves on, as the recount found: AbzanArmor_TDC (Staff of Compleation out),
EndlessPunishment_DSC (Sadistic Shell Game in; Theater of Horrors, Vial Smasher the Fierce
out), PlaneswalkerParty_CMM (Sarkhan the Masterless in), SliverSwarm_CMM (Lavabelly Sliver,
Spiteful Sliver out), LoreholdSpirit_SOC (Balefire Liege out), MostWanted_OTC (Boros Charm
out). Nearly every deck holds a card gaining a subject, which no reader on a measured board
reads, and a card leaving or entering the `burn` preset (`readers-diff.txt`). Every scoring
deck is Commander: the interaction row, its guard and the job read read the label or the
walk, unchanged; what can move a proposal is the avenues' and pages' offers.

Tests: `test_links_removal_keys.py` gains the key's section (in by the label: Ohran Viper,
Berserk, Aether Flash; in by the targeted sacrifice: Sarkhan the Mad, Mercy Killing; out by
the owner's decision: Lava Axe, Boros Charm; out by the rules: Rats of Rath, Hinder; out as
the edict key's or a choice: Diabolic Edict, Star Athlete; the subjects: Murder `target`,
Shock `target` and `damage`, Ohran Viper neither, Paroxysm `target` by its Aura spell; the
23 ledger pins and their rows; the lane and both subjects against the view on every
snapshot card; the `removal` preset's targeted count with Paroxysm in; the `burn` preset
with Pyroclasm and Brightflame in and Murder and Prey Upon out; the 2HG bucket on Lava Axe,
Boros Charm, Paroxysm and Chandra, Spark Hunter). `test_phase_gaps_damage.py` pins the
deleted row's four cards out of the key; `test_crosswalk.py`'s Hinder test reads no
removal; `test_theme_page_reads.py`'s Aetherflux Reservoir test reads G119 (2) (in the key
and, targeted, in the no-board count, as the owner's 177 / 41 had it);
`test_bridge_ledger.py` lists the misparse rows. Each was shown to fail with its change
reverted (`mutations.txt`, `mutations-r2.txt`). Every test run of the second round ran as
CI does, under an empty HOME and cache.

### The first build's odd offers, ruled (the coordinator's G132)

The first build (through 6dafe53f) put three offers to the owner; the coordinator ruled them
(G132, under the owner's delegation) and this round builds the rulings:

1. AURA KILLS AND THE TARGETED COUNT: reading B. The Aura spell targets the creature as it
   is cast (CR 303.4a, 115.1b), so `removal|you|target` takes an Aura whose removal is of
   the object it enchants (above). The first build's reading A came from the coordinator's
   brief ("do NOT add it to the subject"), which G132 calls wrong: it took the link's
   `targeted` for the spell's targeting.
2. THE `burn` PRESET: reading B in part. Damage sweeps and the ledger's damage cards are
   burn; fights and damage to your own permanents only are not (above).
3. THE 2HG BUCKET'S ULTIMATE EMBLEMS: reading B. Out, by G118 (above).
4. The crimes lists stay in the outputs (`readers-diff.txt`, `crimes` lines) for the crimes
   slice, which changes the serve.

No new offer is decided here. One consequence for the record: the sweep arm puts 196
legal damage sweeps the old preset never held into the `burn` preset (Pyroclasm, Anger of
the Gods, Blasphemous Act), beside keeping the ones it held.

### What is left

The backlog's "What the removal keys' part three left".
