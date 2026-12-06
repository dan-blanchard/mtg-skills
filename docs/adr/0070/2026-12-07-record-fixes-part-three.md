## Amendment, 2026-12-07: record fixes, part three: one owner per text, and four one-card gaps

Rows of `links.legacy` blocked by a gap (the table step's plan, phase B: B7, "one owner
per text", and B6, one-card record gaps). Each fix closes one gap in the record's build,
the shared reads it calls, or a link's read of it, one commit each, and deletes the rows
that then turn nothing. Proofs with the proof kit over every card the bulk holds
(35,454), outputs in `~/mtg/tuner-work/cause-graph/impact/record-fixes-3/` (one
`noneeds` dump per commit, `verdict-<sha>.txt` against the commit before, main's
baseline `kit/baselines/03478ecc…` for the first; probes in `probe/`). Card texts are
the repository's own lookups (`kit/card.sh`, `cards/`); rules are `rules-lookup` on the
2026-06-19 rules file (`rules.txt`).

### The rulings used (quoted from the rulings digest, `drafts/rulings-digest.md`)

- ONE-VALUE: "Every condition in every per-card number reads ONE value, 0.70, whoever's
  the condition is: the controller's own (...), another player's choice (...), a state
  of the game, a count, a flip (...)".
- WHERE-PUT: "A condition gates what its sentence says it gates (...) a condition gates
  the clause it opens and what that clause goes on to do in the same sentence, and no
  more."
- G56: "A coin flip reads one half in every number." (CR 705.1.)
- COST: "A cost is priced by supply where the board measures it, and is a condition
  where it does not (...)" (mana on a trigger is not priced: a condition of the
  controller's own).

### One owner per text: the mechanism

A condition the record holds may be words a link fact reads as what they are. The
record marks such a condition with the fact (`terms.Condition.read_as`: `x_needed`,
`narrowed`, `delay`, `creature`), decided by ONE shared read that the fact's reader
calls too, and a link that carries the fact reads the record without it
(`terms.carried`, through `legacy.DeathRead.carries` and `legacy.ManaRead.carries`). The
record keeps the condition: a link of another family built from the same instruction,
which carries no such fact, still reads it as a condition.

### Fix 1: "If X is N or more" is the X its caster pays (DEATH L8 deleted)

"Create X 1/1 white Soldier creature tokens. If X is 5 or more, destroy all other
creatures." (Martial Coup; its ruling: "Martial Coup checks the number you chose for
X"). The owner is `DeathLink.x_needed` (the turn `cast_turn` waits for the X); the
shared read is `reads.x_paid_needed`, which `deaths._x_needed` calls and the record
marks the condition by (`x_needed`). Verdict against main's baseline
(`verdict-2f025192.txt`): numbers none, link facts none, lanes 0, scan 46 rows, none
not ok.

### Fix 2: a check of the target on its own clause is its narrowing (DEATH L8b deleted)

"Destroy target permanent if it's red." (Hydroblast); "Tap target permanent. If it's an
artifact, destroy it." (Topple the Statue). The owner is `DeathLink.narrowed`; the
shared read is `reads.target_check`, which `deaths._target_check` calls and the record
marks the condition by (`narrowed`). Verdict (`verdict-6c7d58ec.txt`): nothing moved,
scan 45 rows.

### Fix 3, held: a static's check of its creature (DEATH L32b stays, blocked)

"Enchanted creature gets +2/+2 as long as it's a Vampire. Otherwise, it gets -2/-2."
(Gift of Fangs; Clutch of Undeath, Nyx Infusion, Phyrexian Boon, Serra's Boon). No fact
owns this text: `DeathLink.narrowed` does not read a static's own condition
(`deaths._static_shrink` narrows by the affected filter alone; the -2/-2 link holds no
narrowing), so the row cannot go without a number moving. Read as a narrowing
(`Non:Vampire`, `Non:Zombie`, `Non:Enchantment`, `NotColor:Black`, `NotColor:White`;
`probe/l32b_num.py`), the five cards move by the narrowing's own reading (limited /
Brawl / Commander):

| card | theirs, main | theirs, narrowed | yours, main | yours, narrowed |
|---|---|---|---|---|
| Gift of Fangs | 0.598 / 0.647 / 0.665 | 0.591 / 0.639 / 0.665 | 0.682 / 0.713 / 0.612 | 0.664 / 0.694 / 0.595 |
| Clutch of Undeath | 0.557 / 0.629 / 0.701 | 0.506 / 0.571 / 0.700 | 0.619 / 0.690 / 0.698 | 0.606 / 0.674 / 0.683 |
| Nyx Infusion | 0.547 / 0.619 / 0.649 | 0.541 / 0.612 / 0.649 | 0.624 / 0.682 / 0.597 | 0.610 / 0.666 / 0.583 |
| Phyrexian Boon | 0.547 / 0.619 / 0.649 | unchanged | 0.624 / 0.682 / 0.597 | 0.543 / 0.596 / 0.519 |
| Serra's Boon | 0.344 / 0.443 / 0.504 | unchanged | 0.406 / 0.493 / 0.421 | 0.338 / 0.418 / 0.353 |

Theirs is main's times the measured presence of an opposing creature the narrowing
names (Gift of Fangs on limited: 0.598 x 0.9887 = 0.591); yours rests on the stated
share of your creatures it names. With the row deleted and no owner, the -2/-2 would
read the condition value (theirs 0.665 to 0.465 on Commander). The row's `blocked_by`
says so; the move is a question for the coordinator (below). Commit 04a6d074 changes
that text alone.

### Fix 4: a threshold of the card's own counters is its delay (MANA L7c deleted)

"At the beginning of your upkeep, put a night counter on this artifact. Then if it has
eight or more night counters on it, remove all of them and create eight colorless snow
artifact tokens named Replicated Ring with "{T}: Add one mana of any color."" (Replicating
Ring). The owner is `ManaLink.delay`; the shared reads are `reads.counter_threshold` and
`reads.own_counter_delay`, which `mana._chain_gate` calls and the record marks the
condition by (`delay`, on its own clause or one above it in the sentence). Verdict
against fix 2's dump (fix 3 changed one string; `verdict-f96c5a2c-vs-6c7d58ec.txt`):
nothing moved, scan 44 rows.

### Fix 5: a condition every creature it targets meets (DEATH L13 deleted)

"Destroy target nonland permanent if it's a creature or if {G}{W} was spent to cast
this spell." (Mythos of Nethroi; its ruling: "Determine as the spell resolves whether
the permanent is destroyed, either because it's a creature at that time or because
{G}{W} was spent to cast the spell."). The condition is read per named type: the shared
read `reads.met_by_a_creature` (the condition, or an arm of its "or", checks the target
is a creature) marks it `creature`, and a removal link that names a creature
(`DeathLink.creature`) reads no condition for it. A noncreature permanent it names
waits on the other arm; no number reads a condition for a noncreature (the removal row
counts one by the label alone). Verdict (`verdict-9d9d8e75.txt`): nothing moved, scan 43
rows.

### Fix 6: a target only some games hold is a condition of every instruction (MANA L7f deleted)

"At the beginning of each player's upkeep, that player chooses target player who
controls more lands than they do and is their opponent. The first player may search
their library for a basic land card, put that card onto the battlefield, then
shuffle." (Oath of Lieges; its ruling: "A player can't be targeted by this ability
unless it's true"). CR 603.3d: "If a choice is required when the triggered ability goes
on the stack but no legal choices can be made for it, (...) the ability is simply
removed from the stack." The record holds such a target (`reads.target_some_games_hold`,
which `mana._chain_gate` reads too) as a condition of the game's on every instruction of
the ability (`Condition` placed `target`). Oath of Druids holds it as well, with no link
that reads it. Verdict (`verdict-e48c9f5b.txt`): nothing moved, scan 42 rows. The terms
golden records of Oath of Lieges hold the condition.

### Fix 7: a made token's ability waits on what made it; MANA L7 keeps one card, held

"When you cast this spell, you may pay {C}. If you do, create a 1/1 colorless Eldrazi
Scion creature token for each nontoken creature that died under your control this turn.
Those tokens have "Sacrifice this token: Add {C}."" (Vile Redeemer). An ability an
instruction hands out exists only once that instruction happened, so its instructions
wait on what that instruction waits on (`terms._Builder._carry_granting_waits`, up
through the static that hands it out), as its conditions are carried (`granting`). The
tokens' mana waits on the {C} paid by the record (a payment of mana on a trigger, the
controller's own condition), and MANA L7 no longer turns it. Verdict
(`verdict-a933b2b1.txt`): numbers none; link facts on two cards: Vile Redeemer
(`own_condition` False to True: the wait is the controller's own) and Thief of Existence
("exile up to one target (...). If you do, Thief of Existence gains "When this creature
leaves the battlefield, target opponent draws a card.""): the opponent's draw now waits
on the exile, `conditional` and the word "a condition", read by no number (no number
counts an opponent's gain).

MANA L7 keeps Canoptek Wraith, its count 1, blocked: "you may pay {3} and sacrifice it.
If you do, choose a land you control. Then search your library for up to two basic land
cards which have the same name as the chosen land" gives two readings. By WHERE-PUT the
"if you do" gates its own sentence and the search is certain (mana 3.703 / 5.360 / 6.042,
limited / Brawl / Commander); the search reads the land chosen only in the gated
sentence (phase's `SameNameAsParentTarget`), so it waits on the payment by that
reference (2.592 / 3.752 / 4.229, the row's reading).

### Fix 8: a parked per-object coin flip is one side of each coin (DEATH L16b deleted)

"Whenever this creature or another Goblin enters, each player flips a coin. Each player
whose coin comes up tails sacrifices a creature of their choice." (Goblin Assassin; its
ruling: "This coin flip has no winner or loser."); "When Rakdos enters, flip a coin for
each creature that isn't a Demon, Devil, or Imp. Destroy each creature whose coin comes
up tails." (Rakdos, the Showstopper). CR 705.2: "Some effects that instruct a player to
flip a coin care only about whether the coin comes up heads or tails. No player wins or
loses a coin flip for this kind of effect." phase types the flip with no outcome and
parks the clause after it under its name `per_object_coin_flip_outcome`. The shared walk
reads that clause as one side of each object's coin (`reads.parked_flip_outcome`,
`exclusive_arms`: a flip arm `per_object`, a half), so the record holds the outcome
(`Outcome` kind `flip`, share 0.5) and the removal number weighs it as every typed flip
(`impact.WEIGHED`; G56). Who flips: each player their own coin (Goblin Assassin), one coin
for each creature (Rakdos): each object at a half, the expected count linear. Neither
card lands in DEATH L5b: the other side of the coin gives nothing in the text, so no
outcome is missing. Mana Clash holds the same parked clause and no creature link.

The movers, the flip's half in place of the one condition value (main x 0.5 / 0.70,
every other piece of the number unchanged; limited / Brawl / Commander):

| card | theirs, main | theirs, now | yours, main | yours, now |
|---|---|---|---|---|
| Rakdos, the Showstopper | 1.171 / 1.139 / 4.789 | 0.836 / 0.814 / 3.420 | 0.873 / 0.989 / 1.579 | 0.623 / 0.706 / 1.128 |
| Goblin Assassin | 0.358 / 0.280 / 1.063 | 0.256 / 0.200 / 0.759 | 0.511 / 0.560 / 0.602 | 0.365 / 0.400 / 0.430 |

No row crossing: both stay in every removal row and Rakdos in every wipe row
(`5eb400db/pool.json`). Verdict against fix 7's dump (`verdict-5eb400db.txt`): numbers on
exactly these two cards, theirs and yours; link facts on the two (`conditional` True to
False, the word "a condition" gone, `branch` the flip); lanes 0; scan 41 rows, none not
ok. Hand values: main x 0.5 / 0.70, main's value being the number's own (Rakdos theirs on
Commander 4.7886 x 0.5 / 0.70 = 3.4204; pinned on the three boards, both sides, in
`test_links_record_fixes_part_three.py`). Fix 8's commit missed one pin
(`test_links_weighed_outcomes.py`, Goblin Assassin at 1.063); CI on the last code commit
found it and commit 995e9041 updates it.

The retirement canary on Goblin Assassin's open flip now names the parked read.

### The simplify pass

One reviewer over the combined source diff (quality only). Applied: a flip's typed
outcomes read once (`reads._typed_flip_outcomes`); a unit's target only some games hold
read once a unit; the granting-wait carry returns at once on a tree that hands out no
ability; `_read_as` tests the counter delay as `mana._chain_gate` does; legacy's
docstring no longer calls L7f and L16b live. Skipped: the counter kinds' map in
`_chain_gate` (the verdict's choice among kinds stays as it was) and the target-check tag
test in `deaths._condition_blockers` (it reads the effect's wrapper, not the unit's
condition).

### The proof

Per commit, against the commit before (`noneeds` dumps): fixes 1, 2, 4, 5 and 6 moved
nothing; fix 3 changed one string; fix 7 moved link facts on Vile Redeemer and Thief of
Existence and no number; fix 8 moved the two cards above; the simplify commit (3f2bc490,
`verdict-3f2bc490-vs-5eb400db.txt`) moved nothing. Lanes 0 and the table scan clean on
every commit (47 rows on main to 41).

The full dump of 3f2bc490 against main's baseline (`verdict-final.txt`): numbers on
Goblin Assassin and Rakdos, the Showstopper (theirs and yours); link facts on four cards
(those two, Vile Redeemer, Thief of Existence); lanes 0; the scan 41 rows, none not ok; the
need pages change in values on 314 Commander needs and 168 Historic Brawl needs, none in
its top 10 or top 25 on either board (`topn-commander.txt`, `topn-brawl.txt`: 0 of 505 and
0 of 344). VERDICT: "TUNER-READ VALUES MOVED (scoring run needed): theirs on 2 cards; yours
on 2 cards; need pages (Commander board): 314 in order, 314 in values, 0 needs on one side
only; need pages (Historic Brawl board): 167 in order, 168 in values, 0 needs on one side
only". No removal or wipe row answer moved.

CI's checks on 995e9041 (`tools/ci.sh`, `ci-995e9041.txt`: ruff, format, `uvx ty check
src/` clean; mtg-utils 14,518 passed, 952 skipped; every skill's suite passed; the run on
3f2bc490, `ci-3f2bc490.txt`, stopped on the pin above) and the standing checks
(`standing-checks-995e9041.txt`, with `standing-tree-995e9041.json`, moved into the
folder: a/b PASS 40, c PASS) pass.

### The tables, and what the slice leaves

The tables as the code has them: DRAW 18 rows (sixteen blocked), MANA 6 (five blocked),
DEATH 15 (twelve blocked), USES 2 (one blocked).

Questions for the coordinator, each with both numbers and the reading I recommend:

- DEATH L32b (fix 3): read a static's check of the creature it applies to as its
  narrowing (the table above: Commander theirs unchanged, limited and Brawl theirs down
  by the measured presence, yours down by the stated share), or keep main's reading (no
  condition and no narrowing). Recommended: the narrowing, which the text gives ("as long
  as it's a Vampire. Otherwise" is what the creature the caster enchants is); it needs
  `deaths._static_shrink` to read the static's condition into `narrowed` and the record
  to mark it `narrowed`.
- MANA L7 (fix 7): Canoptek Wraith's search certain (6.042 on Commander) or waiting on
  the payment (4.229). Recommended: waiting on the payment, read by the reference (the
  search names the land the gated sentence chose), built as a structural reach of an
  "if you do" to a later sentence whose instruction reads the parent target the gated
  clause chose.
