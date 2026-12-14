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
| etb, activated_sac, instant, cost | `delivery` (`via` for a delayed one) and `mana`; for an activation, the units of the link's `ability` key holding its `verb` (their cost leaves, `crosswalk.at_instant_speed`'s timing): no link fact holds an activation's cost leaves or its sorcery timing |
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
| 1 | a planeswalker's ultimate only | Rowan, Scholar of Sparks // Will's [-7] |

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
157 (down 189 / up 86 over all classes: Aether Gust's red-or-green narrowing, a threshold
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
  (Angel of Condemnation: `activated_sac` 1 → 0).

### Odd offers (both readings; nothing decided)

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
