## Amendment, 2026-12-15: the interaction job read reads the links

The owner's ruling of 2026-12-12 (THE REMOVAL FAMILY'S BOUNDARIES, (3)): "the interaction
job read moves onto the links, as its own scored slice". The interaction job read
(`_analysis/job_quality/removal.py`, "how good an answer is this card") gates the tuner's
removal upgrades; until this slice it read the hand-written removal and edict walk
(`lanes.removal_tutors.removal_edict_answers`). Outputs:
`~/mtg/tuner-work/cause-graph/impact/job-read-links/`: the read over every legal card on
main and on the slice (`jobread_dump.py` through `terms-1/run.sh` → `jobread-6f005a3c.json.gz`,
`jobread-e94e3a22.json.gz`, the legal names `legal_names.py` → `legal-6f005a3c.txt`), the
census (`census.py` → `census-e94e3a22.json` / `.txt`; `out-with-key.txt`), card texts
(`proof-kit card`: `cards-examples.txt`, `cards-hand.txt`), `hand-recomputation.txt`,
`mutations.txt`, the precons (`decks.py` → `decks-e94e3a22.txt`), the test runs
(`pytest-5df08001.txt`, `pytest-roles-5df08001.txt`) and the quick comparison
(`quick-5df08001/`, `quick-verdict.txt`).

### The read as stated, before it changes (main 6f005a3c)

Doom Blade ("Destroy target nonblack creature."), read by the walk: 0.35.

| question | the walk's fact today | Doom Blade |
|---|---|---|
| is it an answer | a `Destroy` node `removal_edict_answers(card, "removal", soft=True)` yields; its tag not in `MASS_TAGS` | yes |
| what it answers | the node's filter types (`_perm_answer_types`; "any target" damage `Any`) | Creature: breadth 1 (+0.06) |
| how | the node's concept (`_mode`): destroy, exile, tuck, bounce, edict, damage, shrink, fight, counters | destroy |
| condition | a filter predicate other than `Another`, a mana-value floor, or the unit's `condition` | nonblack: conditional (no +0.15) |
| size | the node's fixed amount (`_amount`; X or a count read as a kill) | none |
| whose, one or each | the filter's controller `Opponent` (`opp_only`); an edict's player reach, `each` only where the link is `certain` | either side's; one |
| speed, kind | `at_instant_speed(tree, unit)`, `_unit_kind(unit)` of the node's unit | instant spell (+0.09) |
| cost | the card's cast cost (`_removal_cost`) | 2: cheap (+0.20) |
| total | 0.06 + 0.20 + 0.09 | 0.35 |

The read's callers (`grep`): every one but two GATES. `upgrade_gates._does_the_job` (the add
must do the job by the read, only where the cut is read: `JobRead.whole_job` false),
`_reads_worse_at_the_job` (no upgrade to a weaker read at no lower cost),
`_lateral_at_the_job` (no swap for the same read and cost), `_pays_a_sacrifice_more`, the
`answers_creatures` gate and `_job_cost` (`deploy_cost`) gate an interaction upgrade; the
interaction read orders no page (`orders` false: the swap loop's `read.orders` blends skip
it). Two ORDER: `card_quality/spell.py`'s `answer` feature (a spell the interaction or
board-wipe read scores) and `card_quality/noncreature_permanent.best_job`, both inside the
quality read, the third term of the ordering jobs' blend and of theme strength.
`recheck._FUELED_JOBS` and `issues` read other jobs.

### The read on the links

An answer is a link of the card's removal links (`labels.removal_links`, the record as
written) in the view the template's rows count, `labels.removes_for_the_row`: a permanent
an opponent controls (or either side's) leaves the battlefield by an effect, not as a
cost, does not come straight back, and no planeswalker's ultimate makes it leave (the
coordinator's G118: an ultimate is no removal for a count; `labels.removes` would take
it, which is why the row's view and not the wider one). A sweep stays the board-wipe
job's, as `MASS_TAGS` kept phase's mass tags out of the walk: a link of `reach` all, or one
by which every player it names gives up what they do not pick (`each_player` with no
`giver`: Global Ruin's and Stick Together's "sacrifices the rest"). The damage links of one
instruction (a creature's, a planeswalker's and a battle's, `damage` / `loyalty` /
`defense`: "any target", CR 115.4) are one answer, so Lightning Bolt still answers three
types. Every feature the read weighs is a link fact; no weight was added, changed or typed:

| feature | the link fact |
|---|---|
| breadth | `types` (a `Permanent` all six; the "non-" words do not narrow it, as before) |
| unconditional | none of `conditional`, `cast_elsewhere`, a predicate among `narrowed` (a "non-", subtype or two-type word is a type, no condition), and Winnow's hand-written row |
| small | a damage or shrink route's `amount` below `KILL_SIZE` (an X or a count is none: a kill) |
| exile | `to` exile |
| edict_each | a `sacrifice` with a `giver`, `each_player` and `certain` (a sacrifice another player may decline takes none: the owner's ruling of 2026-12-12) |
| opp_only | `whose` theirs |
| etb, activated_sac, instant, cost | `delivery` (`via` for a delayed one) and `mana`; for an activation, the unit the link was built from (its cost leaves, `crosswalk.at_instant_speed`'s timing; as built the units of the link's `ability` key holding its `verb`, since fix round 1 `unit_index`): no link fact holds an activation's cost leaves or its sorcery timing |
| aura_host, self_sacrifice, land_back, cheap / three | the card's, as before |

A counterspell stays a hand-written read of the card's trees (`_counter_answers`): no
permanent leaves, so no link. A Pacifism-style Aura had no answer from the walk and has
none now (Pacifism: no score before or after).

### The census (legal cards, `census.py` over `jobread_dump.py`'s two runs)

Main's walk answers 7,083 of 32,566 legal cards, the links 5,352: 1,842 leave, 111 enter,
and 999 stay with a changed value or gate fact (567 up, 396 down; `census-e94e3a22.json`).

OUT, by why (three examples each read from their text, `cards-examples.txt`):

| n | class | examples |
|---|---|---|
| 1,226 | no leave link at all: | |
| (604) | damage to players only, the controller's included | Abraded Bluffs (1 to target opponent), Acidic Soil, Adarkar Wastes (1 to you) |
| (314) | an exile of a card in a hand, graveyard or library | Academy Rector, Aggressive Negotiations, Agonizing Remorse |
| (154) | a power cut or a shrink that kills nothing | Alpha Kavu (-1/+1), All-Seeing Arbiter (-X/-0), Abuelo's Awakening |
| (129) | a return or tuck of a card, not a permanent | Aberrant Mind Sorcerer, Agonizing Memories, Approach of the Second Sun |
| (25) | the rest: mixes, and link gaps | Chaos Defiler, Gimli, Mournful Avenger, Choice of Damnations |
| 529 | the controller's own permanents only: | |
| (262) | an exile of its own permanent (a self-blink, a token's) | Aethergeode Miner, Akoum Stonewaker, Altaïr Ibn-La'Ahad |
| (267) | its own damage, tuck, destroy, bounce, shrink, fight | Alabaster Dragon (shuffles itself), Aether Storm (destroys itself), Alora, Merry Thief |
| 86 | sweeps only | Aetherspouts, Ajani, Strength of the Pride's [0], All Is Dust |
| 1 | a planeswalker's ultimate only | Rowan, Scholar of Sparks // Will, Scholar of Frost (Will's [-7]) |

Perennial Behemoth (0.42) and Thought-Knot Seer (0.38) leave; 33 OUT cards hold a
removal-family key by a bridge-ledger row or a link gap (`out-with-key.txt`): the first
odd offer.

IN (111):

| n | class | examples |
|---|---|---|
| 66 | a toughness cut the walk did not read (a static -N/-N, an Aura's, a switch) | About Face, Ancestral Vengeance, Boon of Emrakul |
| 23 | a sacrifice of a target, or a granted punisher sacrifice | Arcum Dagsson, Ashling, the Extinguisher, Aura Flux |
| 22 | granted or delayed bounces, fights, exiles, riders, tucks | Arm with Aether, Grothama, All-Devouring, Strip Bare, Unification |

VALUE (999, by the features that moved; largest classes): `opp_only` 282 (the link's
`whose` theirs: an each-opponent edict, a per-opponent target, Age of Ultron; down where a
"target opponent or planeswalker" can be your own walker: Aether Charge), `unconditional`
157 (over all classes, the 275 cards answered before and after whose `unconditional` moved: 189 lost it and 86 gained it; by score, 182 of them went down and 93 up: Aether Gust's red-or-green narrowing, a threshold
restriction the record holds as a condition; Airship Crash, whose flying narrows only one
arm), `breadth` 110 (the link's types: Summary Judgment's tapped creature, Acid Web
Spider's Equipment now typed), `exile` 50 (a self-exile, a spell exiled: Arc Blade,
Assert Authority), `small` 33. The largest movers: Papalymo Totolymo +0.66 (its edict read
on a link), Grist, Voracious Larva -0.60, Barbarian Ring and Cabal Pit -0.59 (the
activation's own sacrifice and threshold, which the walk missed), Summary Judgment -0.52.
`edict_each` moved on six: Gluttonous Hellkite, Papalymo Totolymo, Pharika's Spawn,
Ravenous Rotbelly up; Epicenter (its every-player arm is a sweep) and Infernal Offering
(one chosen opponent, not `each_player`) down.

The named cards, main → links: Perennial Behemoth 0.42 → none; Thought-Knot Seer 0.38 →
none; Alaborn Zealot 0.35 → 0.35; Doom Blade 0.35 → 0.35; Murder 0.43 → 0.43; Swords to
Plowshares 0.64 → 0.64; Chaos Warp 0.61 → 0.61; Beast Within 0.61 → 0.61; Braids, Arisen
Nightmare 0.37 → 0.41 (`opp_only`); Goblin Bombardment 0.14 → 0.14.

### The hand recomputation (`hand-recomputation.txt`)

Murder ("Destroy target creature", {1}{B}{B} instant): breadth 0.06 + unconditional 0.15 +
three 0.13 + instant 0.09 = 0.43. Fleshbag Marauder ("each player sacrifices a creature of
their choice" as it enters, {2}{B}): breadth 0.06 + unconditional 0.15 + three 0.13 +
edict_each 0.35 + etb 0.16 = 0.85. Oblivion Ring ({2}{W}, exile another target nonland
permanent until it leaves): breadth 4 × 0.06 = 0.24 + unconditional 0.15 + three 0.13 +
exile 0.07 + etb 0.16 = 0.75. Each equals the read, and main's.

### Deleted

`removal_edict_answers`' `must` (the job read reads the link's `certain`) and
`_common.MASS_TAGS`. The walk stays for its other readers, untouched: the type presets
(`removal_edict_targets_type`), `twohg_scan`'s removal reach (`soft=True` and the edict
walk), the land-destruction lane's must-make part (`_edict_answers(tree, must=True)`), the
edict presets and `kills_creatures_en_masse`.

### The proof

Tests on real cards (`test_job_quality_removal.py`): a targeted kill, an exile and a
bounce by `to`; any-target damage one answer of three types; a forced edict's weight and
a punisher's none; a static toughness cut in; player-only damage, a hand exile, a
planeswalker's ultimate and a sweep out. Each fails with its condition removed
(`mutations.txt`: main's walk; `removes` for the row's view; no sweep test; reach alone;
no grouping; no `certain`; `to` unread). The touched and reading suites pass under an
empty HOME and cache (every `test_links_*`, `test_job_quality*`, `test_card_quality*`,
`test_tuner*`, `test_twohg_scan`, `test_theme_page_reads`, `test_lane_gaps_aura_etb_roles`:
5,146 passed, 1 skipped; deck-forge's `test_roles`: 112 passed); ruff, format and `ty`
clean. The kit dumps no job read: its quick comparison against main's
baseline (`quick-verdict.txt`) reads "nothing the tuner reads moved" (lanes, link facts,
numbers and need pages equal), so the census is this slice's proof; the full dump and the
scoring run are the merge gate's. The precons holding a mover: all 55 (`decks-e94e3a22.txt`: pain lands
and Talismans, which the walk read as damage answers, leave); five hold a card that enters
(Animated Army, Sliver Swarm, Silverquill Influence, Eldrazi Incursion, Tricky Terrain);
40 one whose value changes.

### What stays known wrong

- Untyped links read no type: Alaborn Zealot ("destroy that creature and this creature")
  keeps breadth 0 and no creature, 0.35 as before.
- A recovered damage clause has no planeswalker or battle link (Burn at the Stake: breadth
  1 where "any target" is three).
- Brightflame's and Combo Attack's targeted damage is read only as a sweep (reach all), so
  they leave.
- Tariff's "unless they pay" is not in its link (the backlog); Infernal Offering's
  sacrifice is not `each_player`.
- An activation whose key two removal abilities share reads the plainer one's cost
  (Angel of Condemnation 0.13 → 0.50, Trigon of Corruption 0.02 → 0.39: `activated_sac`
  1 → 0). Fixed in fix round 1 (below).

### Odd offers (both readings; settled after the review by the coordinator's G140: see "Fix round 1")

1. **The 33 cards a removal-family key holds by a bridge-ledger row or a link gap**
   (`out-with-key.txt`: Grim Contest, Keranos, God of Storms, Porcuparrot, Gimli, Mournful
   Avenger, Prepare // Fight, Dispatch, Hixus, Prison Warden, Choice of Damnations,
   Barrin's Spite, Argentum Masticore …; and Chaos Defiler, a link gap with no key). (a)
   As built: no answer, since the read reads links and a ledger row serves a key, not a
   link. (b) Keep the walk's answer for a card whose removal-family key a ledger row serves
   (the brief's "cards the links cannot read … keep their reading").
2. **Damage that can only remove a planeswalker** (Lava Spike 0.23, Lava Axe 0.21; the
   `loyalty` route): (a) as built, an answer of one type, as the walk gave; (b) out, as the
   owner took it out of the `removal` key (2026-12-12 (2)).
3. **Aetherflux Reservoir** (Pay 50 life: 50 damage to any target) enters at 0.32: (a) in,
   by strict membership (G119 (2)); (b) out as a cost out of reach.
4. **Portal of Sanctuary** ("Return target creature you control and each Aura attached to
   it") enters as a bounce: (a) in, an opponent's Aura on your creature is theirs; (b) out,
   as a return of your own creature.
5. **`opp_only` off the link's `whose`** (336 cards up 0.04, 36 down: Braids, Arisen
   Nightmare 0.37 → 0.41):
   (a) as built, the link's `whose` theirs; (b) the walk's reading, the filter's controller
   only (a sacrificed permanent's filter names none).

Settled by the coordinator's G140, under the owner's delegation: (1) (a), no answer until
the cards' links exist (keeping the walk for named cards would keep it alive), the list in
the backlog; (2) (b), built in fix round 1; (3) (a), in, as G119 (2) holds; (4) (a), in as
built, logged as overrated in the backlog; (5) (a), as built.

### Fix round 1

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-job-read-links.md`)
said not yet: one bug in the slice's own code, a selection rule that hid a card's stronger
answer, shapes the owner has ruled out, and one older link gap that changed a swap for the
worse (scoring runs N176 → N181: 85 changed pairs on 16 precons). The coordinator's G140
rules on each. Outputs: `~/mtg/tuner-work/cause-graph/impact/job-read-links-fix1/`: the
read over every legal card at main f1ebf68e, at the slice as reviewed (822229df) and after
each fix (`dumps.sh`, the builder's `jobread_dump.py` and `census.py` unchanged;
`jobread-<sha>.json.gz`), the movers by fix (`movers.py` → `movers-by-fix.txt`), the census
against main (`census-aa3bfecc.json` / `.txt`, `top-movers-aa3bfecc.txt`, the texts in
`cards-top-movers.txt`), the scope probes for items 3 (c) and 4 (`granted-links.tsv`,
`delayed-creators.tsv`), `mutations.txt`, the test runs and the quick comparison.

Main f1ebf68e reads every legal card exactly as 6f005a3c did (no difference in score,
features, creatures or cost), and the slice as reviewed reads exactly as the builder's
e94e3a22 did, so the slice's census stands as written.

What was built, each its own commit, every card it moves against the reviewed build by
fix (`movers-by-fix.txt`, `movers-fix3c.txt`; 248 cards in all: 68 up, 8 down, 172 out,
none in):

1. **The link's own unit** (`removal._ability_units`). An activation's cost and timing are
   read at the unit the link was built from, `DeathLink.unit_index`, which
   `deaths.death_links` sets on every link a unit's walk builds (a delayed or granted link
   it sets up included) over the same `trees_for` tree the read takes. It is exact where
   the ability key and the instruction's verb are not: Trigon of Corruption's two {T}
   abilities each put a counter, Angel of Condemnation's two {2}{W}, {T} abilities each
   exile. A link no unit's walk built (a keyword's or a rule's own) has no unit. Four
   cards, each back to main's value: Trigon of Corruption 0.39 → 0.02 and Angel of
   Condemnation 0.50 → 0.13 (`activated_sac`), Banewhip Punisher 0.35 → 0.44 and Hunter of
   Eyeblights 0.19 → 0.28 (`instant`: the activation's own unit, not the enters trigger
   whose key its link shares).
2. **The best answer** (`removal.features`). Where a card has several answers the read
   takes the one whose features score highest by the read's own weights (the weighing is
   `_common.weighed`, which `JobRead.score` calls too); answers that score the same keep
   the order the read gave them before (the broadest, then one that removes outright, then
   an unconditional one, then the first). No weight changed. 70 cards up, none down: Tear
   Asunder 0.60 → 0.70 (its unconditional artifact-or-enchantment exile over its kicked
   exile of any nonland permanent), Expel from Orazca 0.53 → 0.75, Rona's Vortex 0.45 →
   0.67, Kolaghan's Command 0.37 → 0.43. Unholy Heat does not move (0.45): its
   unconditional two-damage answer of two types is both its broadest and its best; its fall
   from main's 0.69 is the delirium arm's condition, which is right, and that arm's missing
   planeswalker link (a restated arm's gap, below).
3. **Not an answer.**
   (a) Damage that can only remove a planeswalker: the `removal` key's route test is one
   shared predicate, `labels.kills_one_by_its_route` (`removes_one` reads it), and a damage
   answer none of whose links passes it is dropped. 137 cards out (Lava Axe 0.21, Lava
   Spike 0.23, Hellrider), 10 down where such damage was the best answer (Chandra's Defeat
   0.57 → 0.35, whose planeswalker link lacked the creature link's red narrowing; Witch
   Hunter 0.61 → 0.47; Chandra, Fire of Kaladesh 0.39 → -0.08, whose one answer left is
   Roaring Flame's [-2] at a loyalty cost). Any-target damage keeps its three types.
   (b) A switch of power and toughness and a buff at a toughness cost: one predicate over
   the shrink view, `labels.a_shrink_left_out`, which the `removal` preset's toughness arm
   now reads too (unchanged there). 26 cards out: the review's 25 and Twisted Reflection, a
   switch.
   (c) A sacrifice a granted trigger makes its holder give up (built after the
   verifier's census, `verify-job-read-links-fix1.md`, D): no link fact marks a grant to a
   population, but one condition on the link's facts selects exactly the taxes and
   drawbacks handed out (`removal._hands_out_its_own_sacrifice`, beside the sweep
   exclusion): route `sacrifice`, `delivery` `granted:triggered` (a granted ability of the
   triggered kind, `deaths._granted_links`), no `giver` (no player picks the permanent:
   the ability's "this" is its holder), not `targeted`, not `on_host`, at any `whose`. A
   granted sacrifice a player picks stays an answer (Inevitable End: a `giver`), and so
   does a granted destroy. Nine cards out, none other, each read from its text
   (`cards-fix3c.txt`, `movers-fix3c.txt`): Kataki, War's Wage 0.41, Magus of the
   Tabernacle 0.21, Pendrell Mists 0.21, Energy Flux 0.34, Vile Consumption 0.34, Aura Flux
   0.34 (each a tax on every permanent of a kind), Dismiss into Dream 0.25 and Hellish
   Rebuke 0.65 (a drawback handed to the opponents' permanents; Hellish Rebuke entered with
   the slice above Murder), and Crystalline Nautilus 0.19 (a bestowed buff with a
   drawback). The Tabernacle at Pendrell Vale, the same tax by "destroy", stays known wrong:
   widening the condition to a destroy takes the combat-tied kills Cruel Deceiver, Mirror
   Shield and Vraska, Swarm's Eminence.
4. **Berserk's condition: NOT built.** phase puts "if it attacked this turn" on the clause
   that creates the delayed trigger (`TargetMatchesFilter{AttackedThisTurn}` on the
   `sub_ability`), not on the trigger's own body; the record holds it there (`read_as`
   `narrowed`), and the delayed `Destroy` has no condition, because the record's condition
   read does not cross from a delayed body to the clause that creates it
   (`reads.gating_wrappers`: "The record's 'if you do' read asks it; the condition reads
   do not"). Carrying it is a new reading in that shared read, and it reaches every
   instruction under a conditional creator: 46 legal cards (`delayed-creators.tsv`: Armor
   of Thorns, Dragon Whelp, Animate Dead, Necromancy …), of which three have a delayed
   removal link read with no condition, all this shape (Berserk, Nettling Imp, Norritt).
   Its own next slice, by the verifier's recommended shape: carry the creating clause's
   check of the delayed trigger's own object (`TargetMatchesFilter`, or its `Not`) into
   that link's `narrowed`, the fact the record already names (`read_as` `narrowed`); it
   reaches about six creators (Berserk, Nettling Imp, Norritt among them); not the wider
   reading. Until then VirtueAndValor takes Berserk over Sheltered by Ghosts.

The census against main after the round (`census-5de6ee82.txt`): main answers 7,083 legal
cards, the read now 5,180: 1,980 leave, 77 enter, 990 stay with a changed value or gate
fact (602 up, 353 down). The ten largest movers against main, each read from its text
(`cards-top-movers.txt`): up, Papalymo Totolymo -0.07 → 0.59, Pharika's Spawn 0.22 →
0.61, Ravenous Rotbelly 0.37 → 0.76, Gluttonous Hellkite 0.21 → 0.56, Fatal Attraction
0.17 → 0.50, Rashida Scalebane 0.29 → 0.57, Friendly Fire 0.06 → 0.30, Impact Resonance
0.33 → 0.57, Kraul Whipcracker 0.40 → 0.64, Sarkhan the Masterless -0.03 → 0.21; down,
Grist, Voracious Larva -0.60, Barbarian Ring -0.59, Cabal Pit -0.59, Valki, God of Lies
-0.53, Chandra, Fire of Kaladesh -0.47, Rakdos Guildmage -0.44, Epicenter and Infernal
Offering -0.35, Dwarven Sea Clan and Practiced Tactics -0.34. Of these the downs read
right; the ups that still look wrong are below.

The proof: tests on real cards (`test_job_quality_removal.py`: Trigon of Corruption and
Angel of Condemnation read `activated_sac`; Tear Asunder its unconditional answer; Unholy
Heat its broadest, also its best; Lava Axe, Hellrider, Twisted Image, Boon of Emrakul and
Guise of Fire no answer; Kataki, War's Wage and Hellish Rebuke no answer, Inevitable End
an answer), each shown to fail with its fix removed but Unholy Heat's, which
holds both ways by design (`mutations.txt`). Every `test_links_*`, `test_job_quality*`,
`test_tuner*`, `test_card_quality*` and `test_theme_presets` pass under an empty HOME and
cache (5,760 passed, 965 skipped), deck-forge's `test_roles` (111 passed); ruff, format and
`ty` clean. The kit dumps no job read; its quick comparison of the round's head against
main's baseline (`quick-verdict.txt`) reads "nothing the tuner reads moved" (lanes, link
facts, numbers and need pages equal), as item 4 was not built and the shared predicates
change no lane.

### What stays known wrong after fix round 1

- Real removal with no link has no answer (G140 (5)): the 33 cards a removal-family key
  holds by a bridge-ledger row or a link gap (`out-with-key.txt`), and Galvanic Discharge,
  Harnessed Lightning, Beastie Beatdown, Flourishing Grapple, Trial of Agony, Spark of
  Creativity, Case of the Gateway Express, Heretic's Punishment, Spiked Pit Trap, Voracious
  Dragon, Behemoth of Vault 0, and the combat-tied kills Pit Spawn, Sword of Kaldra and
  Wooden Stake. What it costs: a refused upgrade against a cut the read scores; a plain
  add is unaffected.
- The Tabernacle at Pendrell Vale 0.41: the taxes' shape by "destroy" (item 3 (c)).
- Berserk's dropped "if it attacked this turn" (0.57, tied with Warbriar Blessing): its
  own next slice (item 4). Nettling Imp and Norritt already read conditional (0.35)
  through a narrowing.
- Overrated (G140 (6)): Star Athlete 0.52 (a declinable punisher with no `giver`),
  Rashida Scalebane 0.57 (the attacking-or-blocking limit dropped, and the Dragon
  subtype read as breadth, not as a condition: `_TYPE_WORDS`), Papalymo Totolymo
  0.59 ("who lost life this turn" dropped), Grothama, All-Devouring (an attacker's
  controller's optional fight), Soul Ransom (breadth 0), Portal of Sanctuary (a rider on
  your own creature's return). Also, from the movers: Pharika's Spawn 0.61 and Ravenous
  Rotbelly 0.76 take the each-opponent edict weight for an edict only an escape cast or a
  sacrifice of your own Zombies sets off; Friendly Fire 0.30 reads a random amount as a
  kill; Kraul Whipcracker 0.64 reads a token-only destroy at breadth 4.
- A restated arm has no planeswalker or battle link (Unholy Heat's six damage reads one
  type).

### The verification, the rescore, the owner's decision and the merge

- Fix round 1's independent verification
  (`~/mtg/tuner-work/cause-graph/drafts/verify-job-read-links-fix1.md`, with its addendum
  on item 3 (c)): VERIFIED. `unit_index` is set on every link a unit's walk builds; the
  choice sorts on score and ties keep the old order; no weight changed (the numeric grep
  of the diff finds nothing); `weighed` is the same expression moved, so the other six
  jobs' reads are unchanged; `labels.kills_one_by_its_route` is exactly the old route
  test and the preset arm's boolean is unchanged; the narrow granted-sacrifice condition
  takes exactly nine non-answers; the census against main recounts exactly (7,083
  answered to 5,180; 1,980 out, 77 in, 990 changed).
- The coordinator's runs on the round's head f0109b79
  (`~/mtg/tuner-work/cause-graph/impact/verify-job-read-links-fix1/`): lint, format and
  types clean; the whole mtg-utils suite 16,071 passed and the whole deck-forge suite
  3,023 passed, under an empty HOME and cache; three mutations each fail named tests
  (`coordinator-mutations-f0109b79.txt`: the verb match put back; breadth first put back;
  the granted-sacrifice exclusion removed).
- The rescore, N183 against N176 on the 55 precons, on the branch rebased onto main
  e077c21a: 85 changed pairs on 20 decks (the 25: 60 pairs, 21 adds, 2 cuts; held-out:
  18, 8, 0; fresh: 7, 2, 0), most pairs the same add re-paired, 31 real card changes.
  Guide adds 6 lost and 3 won, one guide cut lost (reported, never a gate). The review's
  section S traced N181's changes; three of N183's are logged as WORSE: Virtue and Valor
  takes Berserk over Sheltered by Ghosts (Berserk's link drops "if it attacked this
  turn"); Sultai Arisen upgrades Putrefy and Tear Asunder into two counterspells (Negate;
  An Offer You Can't Refuse) where one was Pongify; Blood Rites takes Braids, Arisen
  Nightmare over Tragic Slip (accepted by the owner in N154). N183's changes that N181 did
  not have were read by the coordinator alone, not traced: Tinker Time takes Prismari
  Command and Parallel Lives where it took Chainsaw and Primal Vigor; Eldrazi Incursion
  takes Ulamog, the Defiler and Banner of Kinship where it took It That Betrays and Bane
  of Bala Ged; World Shaper takes Assassin's Trophy where it took Lightning Bolt.
- The owner, by picker (2026-12-14): "Merge now, Berserk next": Berserk's delayed-trigger
  condition is the next small scored slice, in the verifier's narrow shape.
- The merge gate: ONE full dump of the rebased head from main's checkout against main's
  baseline `82dbf401…` (`impact/job-read-links-fix1/dump-ebc666ae/`,
  `verdict-mine-ebc666ae.txt`): "VERDICT: nothing the tuner reads moved": the kit dumps
  no job read, and the two shared views the round refactored (`labels.removes_one`, the
  preset's toughness arm) move no lane, number, link fact or need page.

