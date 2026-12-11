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
  restore.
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

### A-1: the giver (a46a19c1)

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

### A-2: the links' types (1486764e)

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

### The simplify pass (9fc42dfa) and the proof against main

A review of the combined diff for reuse and simplification: `instruction_link` returns its
branch's link directly; the walk asks `labels.gives_up`, the one owner of "a link gives a
permanent up" (the same answer: a sacrifice instruction's link is an effect and never a
blink); the helper's docstring says it reads the instruction alone. Its larger finding,
that `instruction_link` builds the link a second time beside the memoized `leave_links`,
is left for the backlog (an index of each instruction's link kept as `death_links` builds
them; the two builds agree on every card the bulk holds). `walk_census.py` and `probe.py`
on 9fc42dfa equal the A-2 build's byte for byte.

The kit's full dump of 9fc42dfa against main's baseline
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
  alone (the backlog): the two builds agree on every card the bulk holds today.
- Two link gaps the census saw (the backlog): Make an Example's link names no type, and
  Din of the Fireherd's land arm reads `whose` `either` where its creature arm reads
  `theirs`.
- Desolation and Choice of Damnations wait on phase (their ledger rows).
- Part B, the graveyard-fill need on the links, is its own slice.
