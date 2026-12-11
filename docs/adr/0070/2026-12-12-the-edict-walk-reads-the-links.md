## Amendment, 2026-12-12: the edict walk reads the links

The edict lane became a label over the leave links in the slice before (the amendment "the
edict lane is a label"), but the edict WALK, `removal_tutors._tree_edict_answers`, kept its
own reads, and its build was held there. This slice moves the walk onto the links in two
parts: who gives the permanent up (A-1), then the types it names (A-2). The design and its
whole-bulk census are `~/mtg/tuner-work/cause-graph/drafts/design-edict-walk.md`, Part A,
and `impact/edict-walk/`; this slice's outputs are in
`~/mtg/tuner-work/cause-graph/impact/edict-walk-build/`. Every card the bulk holds: 35,447
(`CardPool.by_name`, one per oracle_id). Card texts are the repository's own lookups
(`kit/card.sh`); rule texts are `rules-lookup` on the 2026-06-19 rules file.

### The decisions it follows (quoted from the rulings digest)

- THE EDICT LANE'S BOUNDARIES (the owner's, 2026-12-11): "(1) PUNISHERS AND OFFERS ARE IN.
  A sacrifice the opponent MAY make or may decline is an edict by the strict rules reading
  (...) The verdict of batch 16e (2026-11-02, "a punisher is no edict") is RETIRED". "(2)
  THE LANE'S KEY IS A FORCED SACRIFICE ONLY."
- G116 (the coordinator's, under the owner's delegation): "A land a player MAY sacrifice is
  in the `land_destruction|you|sacrifice` key and the `land-removal` preset (three cards:
  Argothian Wurm and Shivan Wumpus, "any player may sacrifice a land of their choice. If a
  player does, put this creature on top of its owner's library"; Braids, Arisen
  Nightmare)". The other reading (gate the key on the link's `certain` fact) is one line to
  restore. WITHDRAWN by the owner's ruling of 2026-12-12 (fix round 1, below).
- The backlog's verdict that a keep-N sweep is disjoint from edicts: Global Ruin and Stick
  Together leave the job read's edict answer.

"Edict" is no rules term. The rules the walk's readers rest on, as the tool returned them:
CR 701.21a ("A player can't sacrifice something that isn't a permanent, or something that's
a permanent they don't control"); CR 118.12a ("[Do something] unless [a player does
something else]" means "[A player may do something else]. If [that player doesn't], [do
something]"); CR 603.3a ("A triggered ability is controlled by the player who controlled
its source at the time it triggered"); CR 101.4's example ("Each player sacrifices a
creature"); CR 205.3g (the artifact types, Vehicle among them) and 205.3i (the land types,
Island and Plains among them).

### The walk's readers

The six `*-edict` presets (through `removal_edict_answers(card, "edict")`), `creature-edict`
also in `roles.is_interaction` on a board with no measured `Board` (60-card formats; the
measured boards read `removes_for_a_row`) and in `ROLE_SEARCH["interaction"]`'s prefilter;
the interaction job read (`job_quality.removal._answers`, the tuner's interaction gate);
`twohg_scan._ir_removal_reach`; `_land_destruction`'s `sacrifice` subject (read by the
`land-removal` preset and the "Land destruction" avenue); and `kills_creatures_en_masse`
(`mass_removal|you|creature`). The brackets' mass land denial is a separate read and never
calls the walk.

### A-1: the giver (54bc6496)

`deaths.instruction_link` builds the leave link one instruction makes, with the builders
`leave_links` calls (`_link`, `_recovered_link` for a clause phase left unparsed, and a
granted trigger read from its holder's side as `_granted_links` reads it). The walk keeps a
sacrifice as an edict where that link has a giver (`labels.gives_up`), the fact the
`edict_makers` key reads, in place of `sacrifice_actor_scope`; it walks the units a card
hands out too (`ConceptTree.iter_units_with_grants`) and no longer skips a parked
every-player sacrifice as "a tax". A sacrifice the links read no giver for whose filter
names no player or no type stays the ledger-promoted fallback. `sacrifice_actor_scope`
stays for its other readers (`triggers_damage`, `tree_synthesis.combat`,
`job_quality.board_wipe`).

Proof. The census's `walk_census.py` re-run on main 28653423 equals the census's file byte
for byte (nothing moved since); on the build it equals the census's `walk-giver.json`, and
`probe.py` (350 named cards: presets, the job read, the interaction role, 2HG reach, the
edict links) equals `probe-giver.json` (`walk-a1.json`, `probe-a1.json`). Every card in or
out, by the census's class:

| reader | main | A-1 | in | out |
|---|---|---|---|---|
| `creature-edict` | 219 | 230 | 11: W1 punishers Braids, Arisen Nightmare, Fandaniel, Telophoroi Ascian, Pillar Tombs of Aku; W2 offers Brain Gorgers, Prowling Pangolin, Innocent Traveler // Malicious Invader; W3 granted Demon of Wailing Agonies, Inevitable End; W4 parked Gluttonous Hellkite, Goblin Assassin, Tariff | 0 |
| `artifact-`, `enchantment-`, `planeswalker-edict` | 24, 18, 23 | 25, 19, 24 | Braids, Arisen Nightmare (its "shares a card type" read) | 0 |
| `land-edict` | 38 | 41 | Argothian Wurm, Shivan Wumpus (W2), Braids, Arisen Nightmare | 0 |
| `universal-edict` (Permanent) | 62 | 64 | Braids's Frightful Return, Rakdos, Patron of Chaos (W1) | 0 |
| any typed answer | 326 | 341 | the 15 above | 0 |
| the job read (`job-read-diff.txt`) | | | 15: the 15 above but Argothian Wurm and Shivan Wumpus (which had an answer: 0.31 to 0.37 by breadth), and Incriminate, Malik, Grim Manipulator (untyped, W5) | Global Ruin, Stick Together (keep-N, W5), Stroopwafel Cafe (legal nowhere) |
| `land_destruction|you|sacrifice` | 38 | 41 | Argothian Wurm, Braids, Arisen Nightmare, Shivan Wumpus (G116) | 0 |
| `kills_creatures_en_masse` | 732 | 732 | 0 | 0 |

The kit against main's baseline (`kit/baselines/0e7bf8bd…`, `verdict-a1-vs-main.txt`):
numbers none, link facts none, lanes on exactly Argothian Wurm, Braids, Arisen Nightmare
and Shivan Wumpus (each `land_destruction|you|sacrifice` added, nothing else), the table
scan 38 rows ok. No card outside the census moved.

### A-2: the links' types (d3621e95)

An edict answers the types its link names (`DeathLink.types`: a subtype read as its type,
an "it" as what it names) in place of `_perm_answer_types`, which keeps no subtype but a
land's and leaves an "it" untyped. Kept on the walk's own read: a sacrifice that "shares a
card type with" the one before it (Braids, Arisen Nightmare, whose ruling lets an opponent
sacrifice "any permanent they control that shares any card type with it": the link says a
permanent narrowed `SharesQuality`) and the ledger-promoted sacrifices (no link).

Proof. `walk_census.py` on the build equals the census's `walk-giver-linktypes.json`
(`walk-a2.json`, `walk-cmp-a2-vs-a1.txt`): five cards in, none out, every one in the
design's A3: `creature-edict` +Incriminate ("That player sacrifices one of them"), +Killing
Wave ("its controller sacrifices it"); `artifact-edict` +Momentum Breaker ("a creature or
Vehicle"); `land-edict` and `land_destruction|you|sacrifice` +Nature's Wrath ("an Island
or blue permanent"), +Omen of Fire ("a Plains or a white permanent": forced every-player
sacrifices); `universal-edict` +The Five Stages of Grief (legal nowhere);
`kills_creatures_en_masse` none. The probe (`probe-diff-a2-vs-a1.txt`): the job read's
breadth on Incriminate and Killing Wave (0 to 1, `answers_creatures` and the 60-card
interaction role now true), Momentum Breaker (1 to 2) and The Five Stages of Grief; 2HG
reach for Incriminate and Killing Wave (`(False, None)`). The kit against A-1
(`verdict-a2-vs-a1.txt`): numbers none, link facts none, lanes on Nature's Wrath and Omen
of Fire only, the table scan 38 rows ok.

The walk against the key (`walk-cmp-a2-vs-main.txt`): by typed answers 4 key-only legal
cards (Choice of Damnations, Desolation, Make an Example, Malik, Grim Manipulator), none
walk-only (21 key-only on main); counting untyped answers, Desolation alone (its ledger
row: phase parks the sacrifice, and the walk reads no parked land sacrifice). A test pins
it on every snapshot card (`test_the_edict_walk_and_the_key_agree_on_every_snapshot_card`).

### Tests

The presets' fixtures by the decisions: `creature-edict` takes Prowling Pangolin, Brain
Gorgers and Braids, Arisen Nightmare (out of `should_not_match`), Inevitable End, Gluttonous
Hellkite and Incriminate; `artifact-edict` Momentum Breaker; `land-edict` Argothian Wurm and
Nature's Wrath, keeping Chain of Vapor out (its leave link names no giver); `land-removal`
Argothian Wurm. Braids's punisher test now asserts the interaction role and the land key;
the job read pins Global Ruin and Stick Together at no answer; 2HG reach for Braids,
Arisen Nightmare `(True, None)` and Inevitable End `(False, None)`. `_REAL_CASES` unchanged
(its `land_destruction` case is Numot, the Devastator). No new snapshot name.

### The simplify pass (8937008b) and the proof against main

A review of the combined diff for reuse and simplification: `instruction_link` returns its
branch's link directly; the walk asks `labels.gives_up`, the one owner of "a link gives a
permanent up" (the same answer: a sacrifice instruction's link is an effect and never a
blink); the helper's docstring says it reads the instruction alone. Its larger finding,
that `instruction_link` builds the link a second time beside the memoized `leave_links`,
is left for the backlog (an index of each instruction's link kept as `death_links` builds
them; the two builds agree on every card the bulk holds but Perilous Predicament, whose
memoized links hold a second edict link (the nonartifact creature, Creature alone) that the
instruction's link folds into its Artifact + Creature one: the union of types is the same,
so no reader moves). `walk_census.py` and `probe.py`
on 9fc42dfa equal the A-2 build's byte for byte.

The kit's full dump of the simplify pass (9fc42dfa before the rebase) against main's baseline
(`verdict-head-9fc42dfa-vs-main.txt`): numbers none on every card and board, link facts
none, lanes on exactly five cards (Argothian Wurm, Braids, Arisen Nightmare, Shivan Wumpus,
Nature's Wrath, Omen of Fire: `land_destruction|you|sacrifice` added, nothing else), the
need pages unchanged on both boards (503 Commander needs, 342 Historic Brawl: none on one
side only, none changed in order or value), the table scan 38 rows ok.
CI's checks the way CI sees the machine (`ci-9fc42dfa.txt`): ruff, format and `ty` clean;
mtg-utils 14,954 passed, 959 skipped, every skill's suite passed. The standing checks
(`standing-checks-9fc42dfa.txt`, moved into the slice's folder): PASS (a/b 40 PASS, c
PASS).

Scoring decks holding a card whose reader moved (`~/mtg/tuner-work/w-2026-11-27/roots/`,
read only), as the design found: EndlessPunishment_DSC and WorldShaper_EOC (Braids, Arisen
Nightmare: the presets, the job read, the land key, which opens the "Land destruction"
avenue in the first and deepens it in the second), GraveyardOverdrive_M3C (Gluttonous
Hellkite: `creature-edict`, the job read) and PartyTime_CLB (Stick Together leaves the job
read): 4 of 55. No scoring deck holds an A-2 card.

### What is left

- `instruction_link` builds the instruction's link a second time, from the instruction
  alone (the backlog): the two builds agree on every card the bulk holds today but Perilous
  Predicament, whose memoized links hold a second edict link (the nonartifact creature,
  Creature alone) that the instruction's link folds into its Artifact + Creature one: the
  union of types is the same, so no reader moves.
- Two link gaps the census saw (the backlog): Make an Example's link names no type, and
  Din of the Fireherd's land arm reads `whose` `either` where its creature arm reads
  `theirs`.
- Desolation and Choice of Damnations wait on phase (their ledger rows).
- Part B, the graveyard-fill need on the links, is its own slice.
- From fix round 1 (the backlog): Tariff's parked "unless" is not in its link, so the job
  read keeps its `edict_each` weight; May Civilization Collapse's label choice reads as a
  decline.

### Fix round 1: a sacrifice a player may decline (23267550, 3e0ac71b)

Outputs: `impact/edict-walk-build/fix1/` (the `fix1/` files below) and the dump
`impact/edict-walk-build/fix1-3e0ac71b/`. The review
(`~/mtg/tuner-work/cause-graph/drafts/review-edict-walk-build.md`) put two questions to the
owner; he ruled both (the rulings digest, "A SACRIFICE
THE OPPONENT MAY DECLINE: NO EDICT WEIGHT IN THE JOB READ, AND NOT SERVED AS LAND
DESTRUCTION", 2026-12-12, by picker):

- "(1) THE INTERACTION JOB READ, which gates the tuner's removal upgrades, gives a
  sacrifice the opponent may decline NO forced-edict weight (read off the link's
  `certain` fact) (...) The punishers stay edicts in the lane and the `*-edict` searches,
  as he ruled on 2026-12-11". His words: "No edict weight if declinable (Recommended)".
- "(2) A LAND SACRIFICE A PLAYER MAY DECLINE IS NOT SERVED AS LAND DESTRUCTION: the "Land
  destruction" avenue and the `land-removal` search take only land sacrifices a player
  must make (Nature's Wrath, Omen of Fire); Argothian Wurm, Shivan Wumpus and Braids,
  Arisen Nightmare stay out of them, as on main before." His words: "Not served
  (Recommended)". This WITHDRAWS the coordinator's G116.

What scoring run N152 showed on the build before this round
(`~/mtg/tuner-work/w-2026-11-27/diff-{25,ho,fresh}-N151-N152.txt`): Braids, Arisen
Nightmare proposed as the interaction upgrade of Eliminate the Competition in
MarduSurge_TDC, where N151 added Goblin Bombardment, and in place of Despark in
PartyTime_CLB;
Fandaniel, Telophoroi Ascian reshuffling eight pairs of RevenantRecon_MKC.

THE FACT. The walk keeps a third part: the edicts a player must make, those whose
instruction link (`deaths.instruction_link`) is `certain` (`DeathLink.certain`: the
terms record's `decided` turned over, no player but the controller deciding whether it
happens). A punisher ("each opponent may sacrifice … For each opponent who doesn't" —
Braids, Arisen Nightmare, Fandaniel) and a "target opponent may sacrifice … If they
don't" (Rakdos, Patron of Chaos) carry the decider `another` / `may`; an offer ("any
player may sacrifice a land of their choice" — Argothian Wurm, Shivan Wumpus) `any_player`
/ `may`; an "unless they pay" or "unless they discard" (CR 118.12a: "[Do something]
unless [a player does something else]" means "[A player may do something else]. If
[that player doesn't], [do something]") `another` / `unless`: each reads `certain`
False. "Each player sacrifices" (Wildfire, Hurloon Shaman) and Goblin Assassin's "Each
player whose coin comes up tails sacrifices a creature of their choice" (a coin flip, no
decline) read `certain` True. `removal_edict_answers(card, "edict", must=True)` serves
the third part (a ledger-promoted sacrifice counts as forced, as the ledger reads it).

(1) THE JOB READ. `job_quality.removal`'s `edict_each` is set only for an edict a player
must make; a declinable one stays an answer (its breadth, cost and timing read as
before). Every card whose score moved, on the whole bulk (every card with an edict
answer, 346 on the build; `fix1/jscan-*.json` and the probe):

| card | main | build | fix |
|---|---|---|---|
| Braids, Arisen Nightmare | none | 0.72 | 0.37 |
| Braids's Frightful Return | none | 0.72 | 0.37 |
| Rakdos, Patron of Chaos | none | 0.59 | 0.24 |
| Fandaniel, Telophoroi Ascian | none | 0.41 | 0.06 |
| Rishadan Cutpurse ("unless they pay {1}") | 1.03 | 1.03 | 0.68 |
| Rishadan Brigand, Rishadan Footpad ("unless they pay {3}" / "{2}") | 0.90 | 0.90 | 0.55 |
| Possessed Portal ("unless they discard a card", each player) | 0.74 | 0.74 | 0.39 |
| The Long Reach of Night ("unless they discard a card") | 0.63 | 0.63 | 0.28 |

Each by its text a sacrifice the player may decline; the last five held the weight on
main too (the walk read an "unless" as forced there) and lose it by the ruling's words.
Against them: Murder 0.43, Doom Blade 0.35, Chainer's Edict 0.41, Diabolic Edict 0.57,
the forced Fleshbag Marauder 0.85, unchanged. The other cards the slice gave an answer
keep the build's score: those with no `edict_each` on the build (Argothian Wurm and Shivan
Wumpus 0.37, Brain Gorgers, Gluttonous Hellkite, Demon of Wailing Agonies, Pillar Tombs of
Aku 0.21, Prowling Pangolin 0.37, Innocent Traveler 0.25, Inevitable End 0.34, Incriminate
0.41, Malik, Grim Manipulator 0.31, Killing Wave 0.21) and the forced Goblin Assassin 0.72.
HELD: Tariff (no answer on main; 0.76 since this slice, above Swords to Plowshares
0.64), a sacrifice each player may decline by its text ("unless they pay that
creature's mana cost"), whose clause phase leaves unparsed (`Unimplemented` "Unsupported
unless clause"): the record holds no decider and the recovered link reads `certain`.
Giving the record the "unless" moves Tariff's removal number, which this round may not;
the backlog.

(2) THE LAND KEY. `_land_destruction`'s `sacrifice` subject reads only the walk's third
part, so the key itself is gated (the smaller change: the avenue and the preset read the
key's idents and nothing else that could tell an offer from a forced sacrifice). Its
readers: the "Land destruction" avenue (`signal_specs`, `land_destruction|you|*`: it
opens and serves the cards) and the `land-removal` preset (`_land_removal_concept`, the
key's subjects but `punish`): both now take Nature's Wrath and Omen of Fire and not
Argothian Wurm, Shivan Wumpus or Braids, Arisen Nightmare; `signal_keys`' subject role
(`sacrifice`: the doer) is metadata. No other reader wanted the offers. One more card
leaves, against main too: May Civilization Collapse (a Scheme, legal nowhere), whose
target opponent "chooses self or others" (a label, `decides` `chooses`), so neither land
link is `certain`, though whichever arm is chosen its players must sacrifice (the
backlog). The edict lane and the `*-edict` presets are unchanged: Argothian Wurm stays
in `land-edict`.

Proof. `walk_census.py` on 3e0ac71b (`fix1/walk-fix1.json`) equals the build's
`walk-simplify.json` on every card's forced, actorless and seam types and
`kills_creatures_en_masse`; `land_destruction` loses `sacrifice` on exactly Argothian
Wurm, Braids, Arisen Nightmare, May Civilization Collapse and Shivan Wumpus.
`probe.py` (`fix1/probe-diff-fix1-vs-build.txt`): the presets equal the build's but
`land-removal` on those four; `edict_each` 1 to 0 on the nine cards above; nothing else.
The kit's full dump of 3e0ac71b against main's baseline (`kit/baselines/ca4a1fa3…`, main
4c80fd2b; `fix1/verdict-fix1-vs-main.txt`): numbers none on every card and board, link facts
none, lanes on exactly three cards (`land_destruction|you|sacrifice` added on Nature's
Wrath and Omen of Fire, removed on May Civilization Collapse, nothing else), the need
pages unchanged on both boards (503 Commander needs, 342 Historic Brawl), the table scan
31 rows ok. The tests: `test_a_sacrifice_an_opponent_may_decline_takes_no_edict_weight`
(Braids, Arisen Nightmare's `edict_each` 0, Goblin Assassin's and Fleshbag Marauder's 1)
and `test_land_destruction_takes_only_a_land_sacrifice_a_player_must_make` (Nature's
Wrath and Omen of Fire in the key and `land-removal`, Argothian Wurm in neither and in
`land-edict`), with `land-removal`'s fixtures (Nature's Wrath matches; Argothian Wurm and
Braids, Arisen Nightmare do not), each failing with its fix removed.
CI's checks the way CI sees the machine (`fix1/ci-fix1.txt`, on 3e0ac71b with this
section's text): ruff, format and `ty` clean; mtg-utils 14,994 passed, 961 skipped, every
skill's suite passed. The standing checks (`fix1/standing-checks-3e0ac71b.txt`, moved into
the folder): PASS (a/b 40 PASS, c PASS). The text fixes of the review are in this commit:
the rebased commit ids above, Perilous Predicament's exception to "the two builds agree",
the backlog's `labels.gives_up` line, and the stale G116 comment on `land-edict`'s fixture.

### What the verification of fix round 1 left (2026-12-12)

The independent verification (`~/mtg/tuner-work/cause-graph/drafts/verify-edict-walk-fix1.md`)
recomputed the job read over the whole bulk on main, the reviewed head and the fixed one:
`edict_each` changes on exactly nine cards and no other; the five typed `*-edict` presets
and the lane's key (347 holders) are unchanged by the round; the land key against main
gains Nature's Wrath and Omen of Fire and loses May Civilization Collapse (legal nowhere);
both mutations fail named tests; the dumped commit and the head are equal as code. Three
points it put for the owner, told to him at the merge: (a) Tariff keeps the full edict
weight (0.76; it had no answer on main) though each player may decline by its text: phase
leaves its "unless" unparsed, so its link reads certain, and gating it needs the record to
hold the decider, which moves its removal number: the backlog; (b) five cards that held the
weight on main lose it by the ruling's words (an "unless they pay / discard" is a
sacrifice the opponent may decline, CR 118.12a by the verifier's lookup): Rishadan
Cutpurse 1.03 to 0.68, Rishadan Brigand and Rishadan Footpad 0.90 to 0.55, Possessed
Portal 0.74 to 0.39, The Long Reach of Night 0.63 to 0.28; (c) the land gate sits on the
key itself, where the owner's words name the avenue and the search: every reader of the
key is one of those two, so nothing differs today.
