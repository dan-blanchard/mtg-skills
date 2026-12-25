## Amendment, 2026-12-08: the token count, slice 0: the machinery, and the rows that move nothing

The amendment "the token links read the record" gave every token link (`BodyLink`,
`links/bodies.py`) the terms record's facts and a table, `legacy.BODY`, whose rows turned
each back to none: the token count (`impact.bodies`) was the one per-card number that read
no condition, no other player's decision, no option and no either/or outcome. This slice
makes `bodies` read those facts through the same pieces the removal, mana and card-draw
numbers use, while every row that would turn a number stays in the table, and deletes the
rows whose deletion moves no number. No per-card number, lane or need page moves on any of
the 35,454 cards. The slices after it delete the remaining rows one ruling at a time. Design
(provisional, one agent's emulation): `drafts/design-token-value.md`, section 1 and Q8's S0.
Outputs in `~/mtg/tuner-work/cause-graph/impact/token-value-0/`; card texts are `kit/card.sh`
lookups (`texts.txt`), rules `rules-lookup` on the 2026-06-19 rules file (`rules.txt`).

### What `bodies` now goes through

- **A link's chance** (`impact.body_chance`), as the removal number's `_chance` and the mana
  number's `link_mana` read it: none where a cast from another zone than the hand gates it
  (`cast_elsewhere`; A3: the cast counted is from the hand); `Board.conditional` (the one
  value, 0.70) where a condition or another player's decision gates it (ONE-VALUE, C3);
  times `impact.outcomes_chance` over the weighed kinds (`impact.WEIGHED`: a mode at random,
  a die's row, an "otherwise", a vote, a coin flip, an "instead", an "if you don't"), with
  another player's decision the link already reads not weighed twice
  (`reads_its_own_doing=opponent_decides`). An arm's condition is read once: the arm its
  condition gives is weighed at 1 (`outcomes.arm_chance`) and its link's own `conditional`
  carries the value, the design's Q2.
- **The count-once ceiling** (G55: "A conditional repeating use reads the smaller of once
  and the condition value times its repeating reading", the token count named): `BodyLink`
  gains `unpriced`, the conservative rule's words, and carries one word only, "a condition"
  (`legacy.A_CONDITION`), where a condition or another player's decision gates the link
  (`bodies._count_once_words`). A link with the word counts once (`impact.times`,
  repeatable off), and its repeating reading is `impact.repeat_reading` at its own rate
  (a step each turn, a loyalty ability, the use-rate table, its own combat, a land of yours,
  a creature of yours leaving); the smaller per route, as `mana_impact.link_mana` takes it
  (`impact.body_worth`, `impact.body_readings`). A delivery with no rate has no repeating
  reading, so such a gated link reads once, as in the other numbers. The words beyond a
  condition that the other numbers carry (an event the board has no rate for, the card's
  own limits, a delivery with no rate) are not built: the owner's ruling of 2026-12-08,
  "measure tokens first, then decide".
- **An "instead" on a repeating ability** by G57 (`impact.upgrade_worths`, given the token
  count's own two readings): the plain part in full, the ceiling on what the upgrade adds.
- **A group held** where an arm holds a verb the token family reads and no counted link
  (`impact.arms_held` over `bodies.body_arms_read`, the token count's read of
  `impact.unread_arms`). Since fix 1 every family's arm read is one function,
  `deaths.arms_read`: an arm reads where it holds one of the family's verbs (the token
  family's `deaths.TOKEN_MAKERS`, `Token` and `CopyTokenOf`, made public for it; the leave
  family's `LEAVE_READ_VERBS`; the mana family's `MANA_READ_VERBS`) or a clause phase left
  unparsed (`deaths.UNPARSED`, `Unimplemented`), which may hold any family's verb, as the
  leave and mana verb sets already counted it.
- **The weighed outcomes** by `impact.use_value` over the card's links: the arms of a group
  added, each at its chance, and every other link the best.
- **The plain creatures given up as it resolves** (`BodyLink.sacrifices`, CREATURE-COST) on a
  repeating link, capped by the creatures you have through `impact.paced` (a small record of
  that one supply, `impact._Given`). No card of the bulk reaches the cap on a measured board
  (Caesar, Legion's Emperor, the one repeating link carrying `sacrifices`, reads the same with L1k deleted on all three boards: `verdict-69fbd6e5-vs-b43cf461.txt`), so its test reads a real card on a test board (below).

(Its first point ended on 2026-12-24: separate abilities add,
[token makers that both happen are added](2026-12-24-token-makers-that-both-happen-are-added.md).)

What stays the token count's own: the best of the card's links (never a sum over its
abilities: `use_value` takes the best where no weighed outcome joins them); a count that is X
or counted taken as one; `optional` and `own_condition` read for no value (ONE-VALUE: a "you
may" is no condition); the stated `Board.event_rate` for an ungated trigger on an unrated
event; exert as another cost (G88).

Every fact is still turned back to none by a row wherever a number would move, so with the
table as shipped `bodies` reads what it read before on every card: the float operations of an
ungated link are unchanged (a chance of 1.0 multiplies exactly, the count multiplies the sum
of routes as before), and the kit's dump of part 1 against main's baseline moved no number.

### The rows deleted, and the facts now showing

Deleted, each alone and the five together moving no number on any of the 2,857 cards with a
body link on any board (`emul.py`, scenarios `-L1i` to `-L1s` and `P1`), the design's finding:

| Row | Shape | Why no number moves | Facts now showing |
|---|---|---|---|
| L1i | the controller's own "you may" | no number reads `optional` (ONE-VALUE) | `optional` on 46 links of 42 cards (Herd Baloth, Awakening Zone, Minsc & Boo, Timeless Heroes …) |
| L1k | a plain creature given up as it resolves | `paced` reads it; the cap never binds (Caesar, Legion's Emperor's attack trigger) or the link is a one-shot (Rakshasa Gravecaller's exploit trigger) | `sacrifices` 1 on Caesar, Legion's Emperor and Rakshasa Gravecaller |
| L1m | an "if you don't" | Baral and Kari Zev's follows the controller's own free option: the better arm (`outcomes.free_decline`). Charismatic Conqueror's token link is in the arm the condition gives, read at 1; the record marks its "if they don't" a free decline, the backlog's known misread of another player's option, which changes nothing in the token count now or in W (0.643 on Commander either way) | `if_not` on Baral and Kari Zev and Charismatic Conqueror |
| L1r | a label the controller chooses | not a weighed kind (`impact.WEIGHED`): the best link, the controller's own choice of label (R13) | `labels` on Zndrsplt's Judgment |
| L1s | an "if you win" | not a weighed kind: the link reads whole, as before | `won` on Side to Side (legal nowhere) |

Side to Side's "if you win" shows and no number reads it: G56 keeps the condition value for
a chance nobody knows, which the removal number holds as a condition (DEATH L5); reading it
so in the token count is left to the outcome slice (S4), on one card legal in no format (the
backlog).

L1m on L1y's three links (Fishing Gear, Rulik Mons, Warren Chief, Springheart Nantuko) is kept
as a split row, **L1my**, blocked with L1y and deleted with it (`L1y.delete_with`): deleted
before L1y's gap is closed, the "if you don't" arm would be weighed at the rest of the
condition L1y holds off it, reading it twice. The kit's verdict of part 2 against part 1:
facts on exactly those 48 cards, no number, no lane, the scan clean (23 rows, eight blocked).

### The hand values (`tests/mtg-utils/test_links_token_count.py`)

Each with its fact turned on by a test-local table, read through `bodies(card, board)` on the
Commander board, inside ±0.002 of a value from the card's text, the one condition value 0.70
and the board's cast share (`impact.cast_by`: a sorcery of mana value 2 0.86717, of 5
0.81727; a creature of mana value 2 0.91892, of 5 0.85985, of 6 0.82641; another permanent of
mana value 4 0.83404, of 5 0.8337):

| Piece | Card (text) | Shipped | With the fact | Hand value |
|---|---|---|---|---|
| a plain condition, one-shot | Hour of Promise ("Then if you control three or more Deserts, create two 2/2 black Zombie creature tokens.") | 1.635 | 1.1442 | 2 x 0.81727 x 0.70 |
| the ceiling (G55's example) | Georgiou, Terran Emperor ("At the beginning of your end step (...) Then if your life total is 0 or less, create ten 1/1 red Officer creature tokens.") | 22.261 | 5.7849 | 10 x 0.82641 x 0.70 (once on the turn it arrives, smaller than every end step at the value) |
| another player's decision alone | Acererak the Archlich ("Whenever Acererak attacks, for each opponent, you create a 2/2 black Zombie creature token unless that player sacrifices a creature of their choice.") | 0.7645 | 0.4381 | 0.62582 x 0.70: once on the first turn it can attack after it arrives (CR 302.6), in the games that reach it and while it is out (`impact.once_after`), smaller than every attack at the value (0.5352) |
| a condition and another player's decision, read once | Charismatic Conqueror ("they may tap that permanent. If they don't, you create a 1/1 white Vampire") | 1.422 | 0.6432 | 0.91892 x 0.70 (an event with no rate: once; the value once, not twice) |
| a one-shot "instead" | Conqueror's Pledge ("If this spell was kicked, create twelve of those tokens instead.") | 9.807 | 8.3362 | 0.81727 x (0.70 x 12 + 0.30 x 6) |
| an "instead" upgrade (G57) | Skeletal Swarming ("create a tapped 1/1 black Skeleton creature token. If a creature died this turn, create two of those tokens instead.") | 6.441 | 3.8043 | 3.2207 (the plain Skeleton every end step) + 0.8337 x 0.70 |
| an "otherwise" | Brood Birthing ("If you control an Eldrazi Spawn, create three (...) Otherwise, create one of those tokens.") | 2.602 | 2.0812 | 0.86717 x (0.70 x 3 + 0.30 x 1) |
| a die (CR 706.1a, 706.3a) | Swarming Goblins (a d20: 1—9 one Goblin, 10—19 two, 20 three) | 2.580 | 1.3758 | 0.85985 x (9/20 x 1 + 10/20 x 2 + 1/20 x 3) |
| a coin flip (G56, CR 705.1) | Bottle of Suleiman ("Flip a coin. If you win the flip, create a 5/5 colorless Djinn") | 0.834 | 0.4170 | 0.83404 x 0.5 |
| a cast elsewhere (A3) | Increasing Devotion ("If this spell was cast from a graveyard, create ten of those tokens instead.") | 8.173 | 4.0864 | 5 x 0.81727 |
| a group held (`arms_held`) | Conquest Mission ("Create a 1/1 colorless Borg artifact creature token. If this enchantment has six or more quest counters on it, create two of those tokens instead.", the "instead" left unparsed) | 1.900 | 1.9004 | the plain Borg whole, as shipped (G57), not 0.30 x 1.9004 = 0.5701 |
| supply caps a resolving sacrifice (`paced`) | Caesar, Legion's Emperor ("Whenever you attack, you may sacrifice another creature. When you do, choose two — • Create two 1/1 red and white Soldier creature tokens") | 2.165 | 2.0 on a test board | the Commander board with one other creature of yours (`your_creatures` 1) and none arriving: one creature to give up, one use, two Soldiers (more than two with the cap removed) |

The "shipped" column is the token count with the table as it stands.

### The emulation check

With the table as the design's W scenario leaves it (every unblocked row deleted; L1z at the
one value; L1m kept on L1y's links; the design's event row, G48 on the other tables' L48
predicate, and its carrier word, G51 and G73, added in the script only), this slice's `bodies`
reproduces the design's W on every one of the 2,857 cards on all three boards, the fifteen
largest Commander movers and twenty drawn ones among them (`emulcmp-1a852af5.txt`). Before fix
1 one card differed (`emulcmp.txt`): Conquest Mission, whose "create two of those tokens
instead" phase leaves `Unimplemented`, read 0.570 against the design's 1.900; with the shared
arm read its group is held by its shape and reads 1.900, as main, which is what G103 asked
for, with no row of its own. Under W `arms_held` holds three cards' groups: Conquest Mission
(the unparsed arm), Charismatic Conqueror (a repeating link held back by its condition with
no link in the other arm, whose arm is a tap) and My Followers Ascend (legal nowhere), the
last two reading the same held or not; with the table as shipped it holds none. The W numbers of the movers
(424 cards, 407 Commander-legal, one up: Goblin Traprunner) are in `W-movers.json` for the
next slices.

### What each later slice deletes

- **S1**: L1j (A3; G70's reason): Increasing Devotion 8.173 to 4.086.
- **S2**: G48's event row and G51 / G73's carrier word (the word "a condition" on
  `deaths.waits_for_its_carrier`, the one word, a condition's).
- **S3**: L1b (G52); L1e, L1w, L1f, L1g; L1a, L1c, L1d, L1h with L1z by G100 (an X by the
  cast turn it needs, a quality of the controller's own card one use, an opposing target's
  quality the value).
- **S4**: L1l, L1n, L1o, L1p, L1q, after G101 (the arm an "otherwise" does not give, no
  ceiling), G102 (a flip with no share kept at main's behind a split row: Mirror March,
  Flock of Rabid Sheep) and G103 (Currency Converter held behind a blocked row; Conquest
  Mission is held by its shape since fix 1).
- **S5**: G46's count on every player's turn; later the costs of G85 (G104) and, if the
  owner rules for them, the count-once words beyond conditions.
- The blocked rows (L1t, L1u, L1v, L1x, L1y with L1my, L1z, L1aa) go when their gaps close.

### What the later slices' briefs must say

- The slice deleting the outcome rows: Side to Side's "if you win" needs G56's reading (the
  condition value, as DEATH L5 holds it) or a written exclusion; today it reads whole.
- The slice deleting the condition rows re-checks that a gated trigger on an event the board
  has no rate for reads the same under the shared ceiling (`repeat_rated` gives it no
  repeating reading, so once) as at the token count's stated event rate; the reviewer found
  them equal on every card today.

### Proofs

Files in `~/mtg/tuner-work/cause-graph/impact/token-value-0/`, main's baseline
`kit/baselines/fcb831df…` (c3ce8625), the kit with `BODY` in its table scan:

1. Part 1 (b43cf461), a `noneeds` dump against the baseline (`verdict-b43cf461.txt`): no
   number on any card on any board, lanes 0, the scan clean (53 rows); the body facts differ
   on 2,857 cards only by the new field `unpriced`, `()` on all 3,063 links
   (`factcmp-b43cf461.txt`).
2. Part 2 (69fbd6e5), a `noneeds` dump against part 1 (`verdict-69fbd6e5-vs-b43cf461.txt`):
   no number, lanes 0, the scan clean (49 rows; BODY 23, each row's recount equal to its
   stated cards); facts on exactly the 48 cards above (`factcmp-69fbd6e5.txt`: `optional` on
   46 links, `sacrifices` on 2, `branch` on 4).
3. Each deleted row alone and the five together, on every card with a body link on the
   three boards (`emul.py`, `emulcmp.txt`): no number moves.
4. The last code commit (30be27f8, whose source is part 2's), the full dump against the
   baseline (`verdict-30be27f8.txt`): "VERDICT: nothing the tuner reads moved (no
   scoring run needed)"; no number, lanes 0, the need pages unchanged on both boards (505
   and 344 needs), the scan clean; the body facts differ on 2,857 cards by `unpriced` (`()`
   on every link) and on the 48 cards above (`factcmp-30be27f8.txt`).
5. ruff, the format check and ty after each commit; CI's checks (`ci-30be27f8.txt`: every
   suite green) and the standing checks (`standing-checks-30be27f8.txt`: PASS; check d's
   table `draw-check-30be27f8.txt`) on 30be27f8. The simplify pass found nothing to change
   that would not touch a proven commit's source (a comment reflow in `bodies.py`, and a
   shared sum of route readings with `mana_impact.link_once_and_again`, left).

Fix round 1 (the independent review, `drafts/review-token-value-0.md`: nothing moved, its
hand values equal on all nine cards; three small fixes, one commit each): fix 1 (1a852af5)
the shared arm read above; fix 2 (a89517fb) Acererak the Archlich tests another player's
decision alone, and Charismatic Conqueror's comment says what it tests; fix 3 (fb0726c0)
Conquest Mission tests `arms_held` and Caesar, Legion's Emperor `paced` (each case's
mutation fails its test). The W emulation on 1a852af5 (`emul-1a852af5.log`,
`emulcmp-1a852af5.txt`) changes Conquest Mission alone against the one before, on every
board. On the last code commit (fb0726c0), a `noneeds` dump against the baseline
(`verdict-fb0726c0.txt`): no number on any card on any board, lanes 0, the table scan
clean (BODY 23, every recount ok), the need pages not dumped (`noneeds`, as asked); its
`pool.json`, `lanes.json` and decompressed `facts.jsonl.gz` are byte-identical to the full
dump of 30be27f8, whose need pages equal the baseline's. ruff, the format check and ty
clean; CI's checks green on fb0726c0 (`ci-fb0726c0.txt`).

### What the verification of the fix round left (2026-12-08)

The same independent reviewer (`~/mtg/tuner-work/cause-graph/drafts/verify-token-value-0-fix1.md`)
checked the round: the shared arm read (`deaths.arms_read`) leaves the removal and mana
families' reads as they were (their verb sets already held an unparsed clause); `pool.json`,
`lanes.json` and the decompressed facts of the last code commit are byte-identical to the
full dump of 30be27f8, whose need pages equal main's; in the W scratch scenario only Conquest
Mission changed (1.9004 held, 0.5701 not); removing `arms_held`, dropping the unparsed clause
from the arm read, removing `paced` or ignoring another player's decision each fails a named
test. Two text corrections, made above and in the test's docstring.
