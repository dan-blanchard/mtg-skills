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
- G91 (the coordinator's, under the owner's delegation): "A static toughness reduction's
  check of the creature it applies to is a narrowing of what the link takes, not a
  condition." (...) "the controller chooses what to enchant, so the reduction lands on a
  creature that is NOT a Vampire: the link is narrowed to such creatures (the board's
  measured presence for the kind), as a targeted "destroy target non-Vampire" is."
- G92 (the coordinator's, under the owner's delegation): "Canoptek Wraith's search waits
  on the payment that chose its land (...) The card stays behind MANA L7 until the record
  carries a wait to an instruction that acts on what a waiting instruction chose."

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

### Fix 3, held, then built by G91: a static's check of its creature is its narrowing (DEATH L32b deleted)

"Enchanted creature gets +2/+2 as long as it's a Vampire. Otherwise, it gets -2/-2."
(Gift of Fangs; Clutch of Undeath, Nyx Infusion, Phyrexian Boon, Serra's Boon). As the
slice first found it, no fact owned this text: `DeathLink.narrowed` does not read a static's own condition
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
said so (commit 04a6d074 changed that text alone), and the coordinator ruled the
narrowing (G91). Commit 00000403 builds it: the shared read `reads.recipient_check` (a
static's own `RecipientMatchesFilter`, or its `Not`) marks the condition `narrowed`, and
`deaths._static_shrink` reads it into the link's `narrowed`
(`deaths._recipient_narrowing`: a check turned over names its one kind turned over, as a
"non-" filter's own token is spelled), the link carrying the fact. All five are read by
structure (no card held). DEATH L32b is deleted. The numbers after are the "narrowed"
columns above, measured on the commit (`probe/g91-after.jsonl`; the board's inputs in
`probe/g91-hand.txt`). Hand values, opposing creatures: main's times the board's measured
share for the kind (`Board.narrowing_basis`): Gift of Fangs 0.598 x 0.9887 (an opposing
non-Vampire's presence) = 0.591 on limited; Clutch of Undeath 0.557 x 0.908 (the
non-Zombie figure) = 0.506; Nyx Infusion 0.547 x 0.9892 = 0.541; a non-black or non-white
creature's figure 1.0 (Phyrexian Boon, Serra's Boon unchanged); on Commander the three
opponents' boards together about 1. Your own creatures read the stated share of them
(`Board.names`: 1 − `one_subtype` (0.05, stated) = 0.95 for a creature type; 1 − the
enchantment share (0.044, measured on limited) = 0.956 for a non-enchantment; 1 −
`one_colour` (0.22, limited's measured mean of one colour, carried to Brawl and
Commander) = 0.78 for a colour) through the
number's own timed take, pinned at the number's values (Phyrexian Boon 0.519, Serra's
Boon 0.353, Gift of Fangs 0.595 on Commander). No row crossing on any board. Verdict
against the commit before's dump (`verdict-00000403-vs-3f2bc490.txt`): numbers on
exactly the five cards (theirs on Gift of Fangs, Clutch of Undeath, Nyx Infusion; yours
on all five), link facts on the five, lanes 0, scan 40 rows, none not ok.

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
(`DeathLink.creature`) reads no condition for it. Mythos of Nethroi's one leave and death
link names every nonland permanent (`Permanent`, `Non:Land`) and carries `creature`, so it
reads no condition for its noncreature reach either, as main's L13 read it. No number
reads a condition for a noncreature (the removal row counts one by the label alone). A
condition per named type waits on one link per type (backlog). Verdict (`verdict-9d9d8e75.txt`): nothing moved, scan 43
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

MANA L7 keeps Canoptek Wraith, its count 1, blocked, its reading ruled (G92: the row's,
4.229): "you may pay {3} and sacrifice it.
If you do, choose a land you control. Then search your library for up to two basic land
cards which have the same name as the chosen land" gives two readings. By WHERE-PUT the
"if you do" gates its own sentence and the search is certain (mana 3.703 / 5.360 / 6.042,
limited / Brawl / Commander); the search reads the land chosen only in the gated
sentence (phase's `SameNameAsParentTarget`), so it waits on the payment by that
reference (2.592 / 3.752 / 4.229, the row's reading). G92 rules the second; the row is
released when the record carries a wait to an instruction that acts on what a waiting
instruction chose (phase's `SameNameAsParentTarget`, past "Then").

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

G91's commit 00000403, in full against main's baseline (`verdict-final-g91.txt`): numbers
on seven cards (theirs on five: Clutch of Undeath, Gift of Fangs, Goblin Assassin, Nyx
Infusion, Rakdos, the Showstopper; yours on those and Phyrexian Boon, Serra's Boon); link
facts on nine; lanes 0; the scan 40 rows, none not ok; no removal or wipe row answer
moved; need pages changed in values on 319 Commander and 171 Historic Brawl needs, none in
its top 10 or top 25 (`topn-g91-commander.txt`, `topn-g91-brawl.txt`). VERDICT:
"TUNER-READ VALUES MOVED (scoring run needed): theirs on 5 cards; yours on 7 cards; need
pages (Commander board): 314 in order, 319 in values, 0 needs on one side only; need pages
(Historic Brawl board): 167 in order, 171 in values, 0 needs on one side only". CI's
checks (`ci-00000403.txt`: ruff, format, ty clean; mtg-utils 14,532 passed, 952 skipped;
every skill's suite passed) and the standing checks (`standing-checks-00000403.txt`: a/b
PASS 40, c PASS) pass.

### The tables, and what the slice leaves

The tables as the code has them: DRAW 18 rows (sixteen blocked), MANA 6 (five blocked),
DEATH 14 (eleven blocked), USES 2 (one blocked).

Both readings this slice left open are ruled: DEATH L32b by G91 (built, the row deleted)
and Canoptek Wraith by G92 (MANA L7 stays, blocked on the record's read named above).

### What the review left (2026-12-07)

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-record-fixes-3.md`)
recomputed every mover by hand (Rakdos, the Showstopper, Goblin Assassin and the five
Auras on both sides: all cells equal), found nothing counted twice, and asked for two text
corrections, made above: Mythos of Nethroi's one link reads no condition for its
noncreature reach either (as main's L13 did), and the own-side shares are named by their
inputs. It judged G91 and G92 to follow from the owner's rulings (G92 by CR 608.2c: the
search names "the chosen land", and no land is chosen unless the payment is made). Four
low points go to the backlog, none moving a number: `terms.carried` drops a marked
condition whatever its placement (latent: no card differs); `deaths._condition_blockers`
still reads Mythos of Nethroi's condition for its `unpriced` word; `target_some_games_hold`
matches any `ControlsCount` inside a `TargetOnly` (Oath of Lieges and Oath of Druids, both
right); Rakdos, the Showstopper's sweep reads no narrowing (older than this slice). The
own-side share is the board's mean, not the colours of the deck playing the card.
