## Amendment, 2026-12-07: record fixes, part four: outcomes the record lacked, deciders it could not name, and granting conditions

Rows of `links.legacy` blocked by a gap in the terms record, a shared read or the parse
(the table step's plan, phase B: B6, B8, B9's leftovers). Each fix closes one gap, one
commit each, and deletes or narrows the rows that then turn nothing. Proofs with the proof
kit over every card the bulk holds (35,454), outputs in
`~/mtg/tuner-work/cause-graph/impact/record-fixes-4/` (one `noneeds` dump per commit,
`verdict-<sha>*.txt` against the commit before, main's baseline `kit/baselines/e581a23f…`
(439dc6be) for the first; probes and hand scripts in `probe/`). Card texts are the
repository's own lookups (`kit/card.sh`, `cards/`); rules are `rules-lookup` on the
2026-06-19 rules file (`rules.txt`).

### The rulings used (quoted from the rulings digest, `drafts/rulings-digest.md`)

- ONE-VALUE: "Every condition in every per-card number reads ONE value, 0.70, whoever's
  the condition is: the controller's own (...), another player's choice (...), a state
  of the game, a count, a flip (...)" / "A choice the controller makes ("you may") is NOT
  a condition: an optional effect reads as unconditional."
- R13: "exclusive outcomes of one ability are weighed by chance, never added (...) an
  "instead" or "otherwise" the arm its condition gives at that condition's (...) value and
  the other arm at the rest of it".
- G55: "A conditional repeating use reads the smaller of once and the condition value
  times its repeating reading".
- G56: "A coin flip reads one half in every number." (CR 705.1.)
- G57: "A repeating ability with a better version "instead": the plain part in full, the
  ceiling on what the upgrade adds."
- G62 (the glossary's "Free choice": "The number reads the outcome that is best for the
  thing it counts"): "An "if you do" after the controller's own free "you may" is a free
  choice read at its best, no condition".
- G60's note: "Not this: a condition the counted use or event always meets (...), which is
  none".

### Fix 1: a parked "Otherwise" is an exclusive outcome (DRAW L33b narrowed)

phase drops the "if" of the sentence before a clause it parks as "Otherwise" (an
`Unimplemented` named `otherwise`) and types both sentences as plain steps: "Reveal the top
card of your library. If it has the same name as a card in your graveyard, put it into your
graveyard. Otherwise, draw a card." (Candles of Leng). The shared walk now holds them as one
"otherwise" outcome (`reads.exclusive_arms` over `reads.parked_otherwise_weighed`, read on the
clause's `name`, never its text): the "if" sentence (from the last clause phase marks as a
new sentence, or the head, to the parked clause) is the arm its condition gives, the record
holding that dropped condition (asks `unread`, placed `clause`); the "otherwise" sentence, to
the next new sentence (`reads.open_arms`, `reads.parked_arm`), is the rest, its recovery mark
"a condition" the arm's flipped "if" (placed `otherwise_of`, dropped where the outcome is
weighed, `terms.weighed_otherwise`). Every number then weighs it as a typed "otherwise"
(R13), the arm under a condition counted under the ceiling where it repeats (G55). Of the 37
cards the bulk holds with a parked "Otherwise" (`probe/otherwise_census.txt`), 12 are weighed;
held by structure, with no outcome: a clause phase left unparsed, a die, a coin flip or a vote
anywhere before it on the chain (Spelling Bee's word, Vault 11: Voter's Dilemma's votes,
Poultrygeist's die, Plasma Caster's flip: fix 4), a step both arms share in the "if" sentence
(Advice from the Fae's one `Dig` for "Look at the top five cards" and the "if" arm's two
cards: weighed, the "otherwise" arm's one card would find no cards set aside), and a player's
option there (Matter Reshaper's "You may put that card onto the battlefield if (...).
Otherwise, put that card into your hand.", its ruling: "If you don't put the card onto the
battlefield for any reason, you put the card into your hand": a decline as well as a
condition, which no outcome kind of an "otherwise" holds; the row's reading, the one card,
is the glossary's free choice at its best); and a parked "Otherwise" the ability's own
chain does not reach (a mode: Etched Host Doombringer; a made token's granted trigger: Scriv,
the Obligator), held with no outcome and no number at stake. The census holds 37 cards: 12
weighed and 25 held. DRAW L33b is narrowed to those (4
Commander-legal cards to 2: Advice from the Fae, Matter Reshaper).

The movers (limited / Brawl / Commander), each by R13 and G55 on the number's own pieces
(`probe/f1-before.jsonl`, `f1-after.jsonl`, `pieces.py`):

| card | number | main | now | hand |
|---|---|---|---|---|
| Candles of Leng | cards | 0.395 / 0.620 / 0.788 | 0.119 / 0.186 / 0.236 | the draw the rest arm: main x 0.30 |
| Gandalf, Westward Voyager | cards | 0.397 / 0.632 / 0.613 | 0.119 / 0.189 / 0.184 | main x 0.30 |
| Vexing Arcanix | cards | 0.402 / 0.643 / 0.821 | 0.281 / 0.450 / 0.555 | the "if" arm, conditional, the smaller reading (G55): Commander once 0.8340 uses x 0.95 x 0.70; limited repeating 0.4227 x 0.95 x 0.70 |
| Bounty of the Luxa | cards | 1.494 / 1.986 / 2.445 | 0.339 / 0.375 / 0.415 | the draw the "if" arm, under the ceiling: once, 0.6240 uses x 0.95 x 0.70 (Commander) |
| Bounty of the Luxa | mana | 1.171 / 1.363 / 1.508 | 1.771 / 2.348 / 2.903 | the mana the rest arm, no condition of its own, each first main phase it is out: 3 x 3.2260 uses x 0.30 (Commander) |
| Rose Room Treasurer | mana | 0.963 / 1.363 / 1.289 | 0.552 / 0.590 / 0.618 | the Treasure the "if" arm ("if this is the first or second time this ability has resolved this turn"), once at 0.70 |
| Grisly Sigil | theirs | 0.455 / 0.462 / 0.507 | 0.555 / 0.590 / 0.656 | the 3 damage at 0.70 as before, plus the 1 damage, now a link of its own arm, at 0.30 (0.4987 an unconditioned use on Commander, the number's own) |

Bounty of the Luxa reads lopsided by the rulings as built (its two arms alternate by the
text): the "if" arm under the count-once ceiling, the "otherwise" arm every turn at the rest.
No removal or wipe row answer moved (Grisly Sigil is in every removal row on main).
Verdict against main's baseline (`verdict-c49458f5.txt`): numbers on exactly these seven
cards; link facts on them and Clay Pigeon (legal nowhere: its sacrifice of itself is the
rest arm, its number unchanged); lanes 0; scan 40 rows, none not ok.

### Fix 2: an "instead" of the amount alone is the amount's (DEATH L8c deleted)

"Target creature deals damage to itself equal to its power. If that creature has flying,
it deals twice that much damage to itself instead." (Cut Propulsion). CR 614.1a: "Effects
that use the word "instead" are replacement effects." The damage is dealt with flying or
without; only its size doubles. phase types the doubled form alone (one `DealDamage` of a
`Multiply` amount under `TargetHasKeywordInstead`). The shared read
`reads.instead_sizes_alone` (an "instead" whose one typed instruction is a multiple of an
amount, nothing beside it on the chain but the target it names) marks the condition
`read_as` `amount`, and a removal link that reads no size from its amount (no fixed amount,
no counted one) carries `amount` (`terms.carried`). The removal number reads "damage equal to
its power" as a kill of no fixed size either way, so no weighing is needed. Verdict
(`verdict-310a1e0b-vs-c49458f5.txt`): nothing moved, scan 39 rows.

### Fix 3: a static's "instead" is one outcome (DEATH L32d deleted)

"Enchanted creature gets -2/-2. It gets -5/-5 instead as long as you've completed a
dungeon." (Precipitous Drop): phase types two statics on the enchanted creature, the -5/-5
under `CompletedADungeon`; the walk over an ability's effects enters no static. The new
shared read `reads.static_arms` holds a static under a condition (not a check of its own
creature, G91's narrowing) that takes more toughness than a plain static of the same
objects beside it as the arm its condition gives, the plain one as the rest; an
"additional" reduction of the same size (Patriarch's Desire's "an additional +2/-2") is no
arm. The record gives both statics the outcome (`terms._Builder._static_outcome`). The
removal number weighs it by G57; one use, so the plain part in full plus the condition value
on what the upgrade adds is 0.30 x the -2/-2 + 0.70 x the -5/-5. Hand values from the
boards' inputs alone (`probe/hand_fix3.py`, `hand_fix3.txt`: the arrival row's uses times
the timed take of a creature of toughness 5 or 2 or less, the level 0.915 on the opponents'
side): theirs 0.7314 / 0.7358 / 0.7839 to 0.6761 / 0.7007 / 0.7433 (hand 0.6764 / 0.7007 /
0.7433), yours 0.8006 / 0.8056 / 0.8394 to 0.7476 / 0.7685 / 0.7667 (hand 0.7480 / 0.7685 /
0.7667). It stays in every removal row. Verdict (`verdict-47a9101f-vs-310a1e0b.txt`):
numbers and link facts on Precipitous Drop alone, lanes 0, scan 38 rows.

### Fix 4: a coin flip's parked other outcome (DEATH L5b narrowed)

"Pay {E}{E}: Choose target creature that's blocking equipped creature. Flip a coin. If you
win the flip, exile the chosen creature. Otherwise, this Equipment deals 1 damage to it."
(Plasma Caster): phase types the flip with its win alone and the damage as a plain step after
a parked "Otherwise". The shared walk holds that sentence as the flip's other outcome
(`reads.parked_flip_otherwise`; CR 705.1: "equal likelihood that either side lands face
up"), ended at the next new sentence, its recovery mark the lost flip, no condition; the
record misses no outcome for it (`reads.flip_outcomes_missing`). Each side a half (G56),
added: theirs 0.5316 / 0.5064 / 0.5619 to 0.5214 / 0.5131 / 0.6556 (hand: 0.5 x main / 0.70
for the exile, whole 0.7594 / 0.7234 / 0.8027, plus 0.5 x the 1 damage, the number's own
reading of one use, 0.2833 / 0.3028 / 0.5084); yours 0.581 / 0.584 / 0.614 to 0.599 / 0.596
/ 0.645. It stays in every removal row. DEATH L5b is narrowed to Crooked Scales (2 cards to
1), whose lost flip the walk skips as the card's own drawback ("If you lose the flip,
destroy target creature you control unless you pay {3} and repeat this process."; its
ruling: "You can keep trying to destroy your opponent's creature as long as you have mana to
pay"): weighed at a half alone its win arm reads 0.374 on Commander where main reads 0.524
(the condition value), and each {3} paid flips again (one repeat: 0.75 a win, 0.562), while
your own creature lost is read nowhere: held, `Outcome.missing` still needed (a question for
the coordinator). Verdict (`verdict-676ab2e1-vs-47a9101f.txt`): numbers and link facts on
Plasma Caster alone, lanes 0, scan 38 rows.

### Fix 5: the opponents who took an option decide what it counts (MANA L7h deleted)

"At the beginning of your upkeep, each opponent may create a Treasure token. For each
opponent who does, you create a Treasure token." (Tempting Contract): phase repeats the
second token for each player who `PerformedActionThisWay` the `AcceptedOptionalEffect`
(`reads.counted_takers`; the bulk holds it on the six Tempting Offer cards, Tempting
Contract, Noble Heritage and Maître Tree, `probe/each_opp_census.txt`). Each such opponent
decides whether their repetition happens: the record holds another player's `may`, written
`counted`, on the instruction. MANA L7h, which set that decision on the mana link, went.
MANA L7b stays, blocked: the mana number reads another player's decision at no value
(`made()` takes the condition value only on `conditional`; the plan's B8), where ONE-VALUE
reads it at 0.70 (with L7b deleted: Tempting Contract 1.801 to 2.574 mana on Commander,
Terrapact Intimidator 4.965 to 7.093, Rootweaver Druid 3.400 to 4.857; Hired Giant's and
Old-Growth Dryads' lands are the opponents'), and the amount each opponent's choice gives
(Tempting Contract's Treasure, Rootweaver Druid's land "under your control") is read for one
opponent, a per-opponent count the number does not have. The five cards' mana numbers do not
move. One card moved that the fix had not named: Tempt with Bunnies ("For each opponent who
does, you draw a card and you create a 1/1 white Rabbit creature token."), whose second draw
card draw now reads as the opponents' decision, at the one condition value (ONE-VALUE:
"another player's choice"): 1.449 / 1.504 / 1.628 to 1.232 / 1.278 / 1.384 cards (hand on
Commander 0.8568 x (0.95 + 0.95 x 0.70) = 1.3837), for one opponent as before. Verdict
(`verdict-7a923477-vs-676ab2e1.txt`): numbers and link facts on Tempt with Bunnies alone, lanes
0, scan 37 rows.

### Fix 6: each opponent's object, written as yours (DEATH L17 deleted)

"For each opponent, choose up to one target artifact or enchantment that player controls.
For each permanent chosen this way, its controller may exile it." (Disorienting Choice):
phase repeats the `TargetOnly` for each opponent and writes its filters `controller: You`,
before a clause done by the chosen object's controller (`ParentTargetController`), who
cannot be the controller where the object is theirs. A `misparsed_shapes` row keyed on those
three together writes them `controller: Opponent` (`_each_opponents_choice_as_yours`, with
its retirement canary); the record names that opponent the exile's decider
(`terms._Builder._object_controller`), and DEATH L17 (and `legacy.may_by_its_controller`)
went. Census of every clause of the bulk repeated for each opponent
(`probe/each_opp_census.txt`): one card has the three together; three more write "that player
controls" under "for each opponent" as yours with no "its controller" clause (Mega Flare,
Shellshock, Tolarian Contempt: the same misparse, left to a row of their own, whose removal
numbers it moves: the backlog); Nihiloor's "tap up to one untapped creature you control" is
right. The commit's row read a field phase writes as a bare string and stopped the
whole-bulk dump (14 cards); commit 086ad6be fixes it, and fixes 6 to 8 were proved with that
patch in (`<sha>p` folders). Verdict (`verdict-41d19232p-vs-7a923477.txt`): no number;
Disorienting Choice's exile link reads `whose` theirs (was yours) and the removal label
holds, so the card enters the removal row on every board (limited, Brawl, Commander:
noncreature removal by the label alone, `labels.removes`: "a permanent an opponent controls
can leave", membership by the rules alone; here at the opponent's own option). Its row floor
in events (`roles.removals_a_game`) reads 1.0 a seen copy on every board, the noncreature
rule's one, not discounted for the opponent's option; its creature number is 0 (the
coordinator's ruling G94: the label as defined admits it); lanes 0; scan
36 rows.

### Fix 7: card draw reads the shared once-with-its-removal (DRAW L2f deleted)

"At the beginning of your upkeep, you may discard a card. If you don't, sacrifice this
creature and draw a card." (Lim-Dûl's Paladin): the draw comes only with the sacrifice of the
card itself. The removal links read that (`reads.with_its_removal` where
`reads.removes_its_card` is True); card draw did not, and DRAW L2f held the draw to one use by
a count-once word. `reads.once_with_its_removal` is now the one read of both. L2f went; the
draw does not repeat, main's 0.577 cards on Commander. Verdict (`verdict-f25a950cp-vs-41d19232p.txt`): no number;
link facts on Lim-Dûl's Paladin alone (`repeatable` True to False, the word gone); lanes 0;
scan 35 rows.

### Fix 8: a granting condition a free pick or the counted event settles (DRAW, MANA and DEATH L27c deleted)

CR 702.165a: "Backup N" means "When this creature enters, put N +1/+1 counters on target
creature. If that's another creature, it also gains the non-backup abilities of this creature
printed below this one until end of turn." The controller picks the target: a free choice
read at its best, met (`reads.met_by_own_pick`: a `Not` of `TargetMatchesFilter` of `SelfRef`,
no other player choosing the target). "When Harold and Bob dies, if it was a creature, return
it to the battlefield." (its ruling: "you'll return it to the battlefield when it dies while
it's a creature"); CR 700.4: "The term dies means "is put into a graveyard from the
battlefield."": the card counted dies as the creature it is printed, so a trigger on the card
itself leaving the battlefield whose condition asks types its printed type line meets is met
(`reads.met_by_its_own_event`: `WasType`, Old-Growth Troll; `ZoneChangeObjectMatchesFilter`,
Princess Yue's "if she was a nonland creature"). The record settles both `always`, on the
clause and on what it grants. Every card of the three rows (Doomskar Warrior, Hangar
Scrounger, Scorn-Blade Berserker; Harold and Bob, Old-Growth Troll, Princess Yue;
Mirror-Style Master, Voldaren Thrillseeker) reads the record as the rows read it
(`probe/` record dumps with and without the rows: equal). Verdict (`verdict-edb1cb6bp-vs-f25a950cp.txt`): no number;
link facts on Voldaren Thrillseeker alone, its granted ability's damage to a planeswalker or
a battle (`conditional` True to False: the rows read only the builders that read the shared
condition reads, the record reads every one alike); lanes 0; scan 32 rows.

### The simplify pass

One reviewer over the combined source diff (quality only). Applied (commit 88e10209, no value
moving): one walk of an ability's own clause chain (`reads._ability_clauses`,
`_clauses_before`), one flip arm and one untyped-flip read, the static outcome's group by the
record's own index, legacy's parked "Otherwise" by `reads.PARKED_OTHERWISE`, the reads used
only in `reads.py` made private. Skipped: folding `_toughness_taken` with
`deaths._static_amount` (they differ on a counted toughness: it could move values), and three
small speedups (`_static_arms`' inner loop, memoizing `once_with_its_removal`, guarding
`instead_sizes_alone` by a whole condition). Verdict
(`verdict-88e10209-vs-edb1cb6bp.txt`): nothing moved, scan 32 rows.

### The proof

Per commit, against the commit before (`noneeds` dumps): fix 1 (c49458f5, against main's
baseline) the seven cards of its table; fix 2 (310a1e0b) nothing; fix 3 (47a9101f) Precipitous
Drop; fix 4 (676ab2e1) Plasma Caster; fix 5 (7a923477) Tempt with Bunnies's card draw; fix 6
(41d19232, proved as `41d19232p` with 086ad6be's row fix in: its own commit's row stopped the
dump, `41d19232-failed/`) Disorienting Choice's removal-row answer and link fact; fix 7
(`f25a950cp`) Lim-Dûl's Paladin's link facts; fix 8 (`edb1cb6bp`) Voldaren Thrillseeker's link
facts; the simplify commit (88e10209) nothing. Lanes 0 and the table scan clean on every
commit (40 rows on main to 32).

The full dump of 88e10209 against main's baseline (`verdict-final.txt`): numbers on card draw
(Bounty of the Luxa, Candles of Leng, Gandalf, Westward Voyager, Tempt with Bunnies, Vexing
Arcanix), mana (Bounty of the Luxa, Rose Room Treasurer), theirs (Grisly Sigil, Plasma Caster,
Precipitous Drop) and yours (Plasma Caster, Precipitous Drop); one removal-row answer
(Disorienting Choice, into every board's), no wipe-row answer; link facts on 13 cards; lanes 0;
the scan 32 rows, none not ok; the need pages change in values on 283 Commander and 171
Historic Brawl needs, none in its top 10 or top 25 (`topn-commander.txt`, `topn-brawl.txt`: 0
of 505 and 0 of 344). VERDICT: "TUNER-READ VALUES MOVED (scoring run needed): removal_row on 1
cards; theirs on 3 cards; yours on 2 cards; label booleans on 1 cards; need pages (Commander
board): 278 in order, 283 in values, 0 needs on one side only; need pages (Historic Brawl
board): 167 in order, 171 in values, 0 needs on one side only".

CI's checks on 88e10209 (`tools/ci.sh`, `ci-88e10209.txt`: ruff, format, `uvx ty check src/`
clean; mtg-utils 14,548 passed, 952 skipped; every skill's suite passed) and the standing
checks (`standing-checks-88e10209.txt`, with `standing-tree-88e10209.json`, moved into the
folder: a/b PASS 40, c PASS) pass.

### The tables, and what the slice leaves

The tables as the code has them: DRAW 16 rows (fourteen blocked), MANA 4 (three blocked),
DEATH 10 (seven blocked), USES 2 (one blocked).

Left: DRAW L33b (Advice from the Fae's shared `Dig`; Matter Reshaper's "you may ... if ...
Otherwise", which needs an outcome kind for a free decline of an "otherwise"); DEATH L5b
(Crooked Scales's repeat: a question for the coordinator, both numbers above); MANA L7b (the
mana number's reading of another player's decision, B8, and a per-opponent count); the three
cards that share fix 6's misparse with no "its controller" clause (Mega Flare, Shellshock,
Tolarian Contempt); Rose Room Treasurer's "When you do" after its "otherwise" is a new sentence
the arm does not reach (it keeps its condition, as on main); Bounty of the Luxa's lopsided
reading by the rulings as built (above).

Rebased onto 238a8866 (costs, part three) as 01786e78 (fix 6's row fix is 5c45cf5e, the simplify
pass 3b9bf4d4; the shas above are pre-rebase; the rebase conflicted only in `legacy.py`'s
docstring). Against main's baseline `kit/baselines/719b6e82f3a1a1ec1fb021f685b67536fa7cae84`
(`review-record-fixes-4/verdict-coordinator.txt`): the same ten cards' numbers (and Clay Pigeon,
an Un-card), bit-equal to 88e10209's; link facts on 13 cards; lanes 0; scan 32 rows, none not
ok; need pages 0 of 505 / 344 changed in their top 10 or top 25.

### What the review left (2026-12-08)

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-record-fixes-4.md`)
reproduced every moved number by hand to four decimals, read all twelve weighed "Otherwise"
cards and eleven held ones (every bucket right), found each of eight mutations caught by a
named test, and judged the coordinator's rulings G93 (Crooked Scales held), G94 (Disorienting
Choice counts by the label) and G95 (Bounty of the Luxa as built: a hold would only keep
main's numbers, no more right) to follow the owner's words. Five text corrections, made above
and in the backlog. Two code points move no number and go to the backlog: fix 6's row writes
`controller: Opponent` (any opponent) where the text means that player; two walks write the
clause cap as a literal. Two weighed outcomes read as the rulings give them and are known
wrong by the text, neither read by the tuner: Candles of Leng and Rose Room Treasurer (the
backlog).
