## Amendment, 2026-12-06: record fixes, part two: eight one-card gaps in the record

Rows of `links.legacy` blocked by a one-card gap in the terms record (the table step's plan,
phase B, line B6, and the record's own gaps the plan's section 1 names). Each fix closes one
gap in the record's build (and the shared reads it calls), one commit each, and deletes the
rows that then turn nothing the text does not say. Proofs with the proof kit over every card
the bulk holds (35,454), outputs in `~/mtg/tuner-work/cause-graph/impact/record-fixes-2/`
(one `noneeds` dump per commit, `verdict-<sha>.txt` against the commit before, main's baseline
`kit/baselines/4d42e52a…` for the first; the probes in `probe/`). Card texts are the
repository's own lookups (`kit/card.sh`, `cards-*.txt`); rules are `rules-lookup` on the
2026-06-19 rules file (`rules.txt`).

### The rulings used (quoted from the rulings digest, `drafts/rulings-digest.md`)

- ONE-VALUE: "Every condition in every per-card number reads ONE value, 0.70, whoever's the
  condition is: the controller's own (...), another player's choice (a loss an opponent may
  decline, `opponent_decides`), a state of the game, a count, a flip (...)" / "A choice the
  controller makes ("you may") is NOT a condition: an optional effect reads as
  unconditional."
- G48: "An event's qualifier keeps the condition value until the event's rate reads it".
- G55: "A conditional repeating use reads the smaller of once and the condition value times
  its repeating reading".
- G58: "On your own side, "a permanent of your choice" is a creature every time. (...) an
  "unless [you do something else]" of the controller's own is the controller's option,
  declined (CR 118.12a (...))."
- G59: "A page that watches ANY creature dying reads each player's share on its own, and adds
  them."
- G60: "A granting condition on the card's own state is an ordinary condition."
- The table step's B1-3 (its amendment, "The rule"): a decider who may be the controller and is
  the instruction's own player "is the share's player: on the controller's share the
  controller's own option, no condition; on another player's share another player's
  decision."

### Fix 1: a Ring-bearer chosen is a condition, not a mode chosen as the permanent entered

CR 701.54a: "Each time the Ring tempts you, choose a creature you control. That creature
becomes your Ring-bearer until another creature becomes your Ring-bearer or another player
gains control of it." CR 603.4: "A triggered ability may read "When/Whenever/At [trigger
event], if [condition], [effect]." (...) This rule is referred to as the "intervening 'if'
clause" rule." The choice is made as the Ring tempts, not as the permanent entered, so the
record no longer files it as a free choice (`terms.MODE_AS_ENTERED` holds the chosen label
alone). `ChoseOtherRingBearer` is a condition of the game's (`target_or_event`): Galadriel of
Lothlórien's "Whenever the Ring tempts you, if you chose a creature other than Galadriel as
your Ring-bearer, scry 3." and Gandalf, Friend of the Shire's "..., draw a card." hold it, as
DRAW L12b gave it them. `ChoseRingBearer`, on Call of the Ring's "Whenever you choose a
creature as your Ring-bearer", is its trigger's event (`terms.TRIGGER_EVENT_CONDITIONS`); its
qualifier keeps the condition value by DRAW L48 (G48), which now turns 37 cards (36). Aragorn,
Company Leader and Faramir, Field Commander hold the condition in their records and have no
link that reads it. DRAW L12b is deleted. Verdict against main's baseline
(`verdict-3f590932.txt`): numbers none, link facts none, lanes 0, scan clean.

### Fix 2: a label another player chooses in the ability is their decision

"When you set this scheme in motion, target opponent chooses self or others. If that player
chooses self, the player sacrifices two creatures of their choice. If the player chooses
others, each of your other opponents sacrifices a creature of their choice." (Feed the
Machine; its ruling: "The targeted player may choose "self" even if they can't perform the
resulting action."). The record filed the label as the controller's mode chosen as the
permanent entered. Where the ability itself has an opponent choose the label (phase's `Choose`
with a `chooser` naming an opponent: the shared read `reads.chooser_tag` over
`reads.OPPONENT_CHOOSERS`, which `draws._chooser` now reads too), the instructions it gates
hold `Choice("label", "another")` and that player's decision (`Decider` how `chooses`):
another player's choice, the one condition value by ONE-VALUE, as the row's condition was
(`impact._chance` reads both at `Board.conditional`). DEATH L12c is deleted. Link facts on
exactly its two cards, Feed the Machine and May Civilization Collapse (both legal nowhere):
`conditional` and `own_condition` True to False, `certain` True to False, the word "a
condition" to "an opponent's choice"; no number (`verdict-ef8b48bc.txt`). Surrender Your
Thoughts and The Fate of the Flammable hold the same record and no link. A Siege's label
stays the controller's free choice.

### Fix 3: a guessed outcome is a condition of the guessing player's

"(...) an opponent guesses which number you chose, then you reveal the number you chose. If
they guessed wrong, they lose life equal to the number they guessed and you draw a card. If
they guessed right, sacrifice this enchantment." (The Toymaker's Trap). The record kept
phase's `Guessed` outcome unplaced; it now holds it as a condition another player's guess
settles (`terms._guessed`, read by the `EffectOutcome` signal's `Guessed` variant; asks
`random_or_revealed`, whose `another`). The two arms exclude each other, but the record holds
no `Outcome` for them, so no number weighs them as one: each arm reads its condition, as DRAW
L28 and DEATH L28 had it (the weighing of exclusive outcomes is another slice's). Both rows are
deleted. The Seventh Doctor's "If they guessed wrong, you may cast it without paying its mana
cost" gains the condition in its record; no link reads that instruction. Verdict
(`verdict-c60e02b8.txt`): nothing moved.

### Fix 4: an ability's own condition the record cannot place is carried

"If damage would be dealt to Outfitted Jouster while it's equipped, prevent that damage. When
damage is prevented this way, sacrifice an Equipment attached to Outfitted Jouster." CR
615.1a: "Effects that use the word "prevent" are prevention effects." phase names the
replacement's condition only by its text (`OnlyIfStatic`); the record kept it in the ability's
`unplaced` and carried it to none of its instructions. It is now also held as a condition the
record does not read (`terms._unplaced_held`: asks `unread`, placed where the ability puts
it), carried as every condition of the ability is. DEATH L28b is deleted (the Jouster's
sacrifice reads the condition as the row gave it).

The same carry reaches every ability whose own condition phase names only by its text
(`probe/unplaced-cands.txt`, 254 cards probed before the dump). Movers, each a condition by
the rulings, the one condition value:

| card | text | ruling | Commander before / after |
|---|---|---|---|
| Kosei, Penitent Warlord | "As long as Kosei is enchanted, equipped, and has a counter on it, Kosei has "Whenever Kosei deals combat damage to an opponent, you draw that many cards (...)"" | G60 | 0.856 / 0.599 cards (× 0.70; limited 0.795 / 0.557, Brawl 0.832 / 0.583) |
| Honored Hierarch | "As long as this creature is renowned, it has vigilance and "{T}: Add one mana of any color."" | G60, G55 | 3.500 / 0.511 mana (the ceiling: once at 0.70, 0.70 × 0.7306, the number's own one use; limited 2.945 / 0.484, Brawl 3.146 / 0.501) |
| Learned Learner (legal nowhere) | "As long as you have a maximum hand size other than 7, Learned Learner has "{T}: Draw a card."" | ONE-VALUE (a state of the game) | 0.891 / 0.624 cards |

Worldknit (legal nowhere) moves a mana link fact. A static toughness reduction under such a
condition keeps no condition behind the new row DEATH L28c, blocked: the record cannot say
what a condition it does not place asks, so it cannot tell a state of the game from DEATH
L32b's shape (what the creature is or does) or L32c's (whose turn). Tahngarth's Rage
("Enchanted creature gets +3/+0 as long as it's attacking. Otherwise, it gets -2/-1.") was
put to the owner and is ruled (G68, fix round 1 below): no condition, 0.516 kept. Homarid's
"-1/-1 as long as there is exactly one tide counter on this creature" (G60 would read it a
condition, a link fact and no number) is held with it: neither moves. Verdict (`verdict-5b3e73af.txt`): the
three numbers above, link facts on those four cards, lanes 0, scan clean.

### Fix 5: the opponent who picked what a parked clause reaches decides it

"{T}: Target opponent chooses any number of creatures they control. During that player's next
turn, the chosen creatures attack if able, and other creatures can't attack. At the beginning
of that turn's end step, destroy each of the chosen creatures that didn't attack this turn."
(Oracle en-Vec; its ruling: "the target player chooses which creatures will attack on their
next turn."). The record held no decider for the parked destruction. The shared read
`reads.picked_by_an_opponent` (a clause phase left unparsed, the recovery's `Mass` subject, no
sacrifice of theirs, after an earlier choice of an opponent's permanents,
`reads.opponent_chose_before`, moved from `deaths._an_opponent_chose`) now names that opponent
the decider (`Decider` how `chooses`); the removal links read the same read for their reach.
DEATH L16d is deleted; nothing moved (`verdict-972f0f7c.txt`).

### Fix 6: "its controller may" is the controller of the object the ability targets

"Choose another target creature. Its controller may exile it with an aegis counter on it."
(Livio, Oathsworn Sentinel); "Whenever this creature attacks, choose up to one target nonland
permanent. Its controller may sacrifice it. If they don't, this creature deals 5 damage to
that player." (Star Athlete). CR 701.21a: "A player can't sacrifice something that isn't a
permanent, or something that's a permanent they don't control." The record wrote the "may" as
the controller's own. It now names the controller of the object the ability targets
(`terms._Builder._object_controller` over `reads.root_target_filter` and
`reads.filter_controller_side`; the actor read `reads.its_controllers`, shared with
`legacy.may_by_its_controller`): `target_controller` where that object may be yours, aligned,
so the share's reading applies (B1-3); none where the ability targets nothing (Gorbag of Minas
Morgul's "you may sacrifice it" of the creature its trigger watches, which the first build of
the fix read as another player's and the simplify commit corrected). DEATH L17b is deleted
(fix round 1 puts it back, narrowed and blocked, for Pillar Tombs of Aku's shape alone).
DEATH L17 is narrowed to an object the parse names as the controller's own: Disorienting
Choice's "choose up to one target artifact or enchantment that player controls. (...) its
controller may exile it", whose filter phase writes as `controller: You` (a link fact; it
needs a `misparsed_shapes` row).

On the controller's own share the option is theirs, no condition (B1-3; G58; G59 for the "any"
side). Movers, your side only (the opponents' side and the removal rows do not move):

| card | Commander yours before / after | hand |
|---|---|---|
| Livio, Oathsworn Sentinel | 0.508 / 0.726 (limited 0.442 / 0.632, Brawl 0.580 / 0.829) | the reading before over 0.70 |
| Star Athlete | 1.339 / 1.666 (1.200 / 1.457, 1.337 / 1.765) | the blitz sacrifice 0.9013 (unchanged) + the target sacrifice at its attack trigger's uses 0.7645 (the number's own pieces, `probe/f6-pieces.txt`) |
| Pillar Tombs of Aku | 0.423 / 2.385 (0.393 / 1.498, 0.328 / 1.530); "any" 0.766 / 2.729 | your own upkeep's "may", a creature every time (G58), at each of your upkeeps it is out, 2.5735 uses capped by your creatures (the number's own pieces); "any" adds another player's share, 0.3437 (G59). Put back at main's reading by fix round 1 (DEATH L17b, narrowed, blocked) |

Verdict (`verdict-30ae6867.txt`): numbers on exactly those three cards, your side. The
`test_links_terms_deciders` pins that held the reading before are updated in the commit.

### Fix 7: an "or" of the zones an ability works from is its zone fact

"{2}{W}: Return Skyblade's Boon to its owner's hand. Activate only if Skyblade's Boon is on
the battlefield or in your graveyard." CR 113.6b: "An ability that states which zones it
functions in functions only from those zones." The shared read `reads.is_zone_fact` settled
one such zone but held an "or" open; it now settles an `Or` of `SourceInZone` among whose zones
are all the ability is otherwise known to work from (`reads._either_zone`). DEATH L3b is
deleted. The same read settles an eminence trigger's "if ~ is in the command zone or on the
battlefield" (thirteen cards write such an "or"): Sidar Jabari of Zhalfir's "Eminence —
Whenever you attack with one or more Knights, if Sidar Jabari is in the command zone or on the
battlefield, draw a card, then discard a card." loses the one condition value, 0.147 / 0.210
cards on Commander (limited 0.131 / 0.187, Brawl 0.140 / 0.200: the reading before over
0.70); link facts of Hex, Kellan's Companion and Inalla, Archmage Ritualist
(`verdict-f8542a70.txt`).

### Fix 8, stopped: phase's `up_to` where the text has none (MANA L10; deleted in fix round 1)

The record takes an "up to" option from phase's effect-level `up_to`. For the 19 cards of MANA
L10, by their texts: a "you may" on 8 (Bounty of Skemfar, also "up to one"; Eivor,
Wolf-Kissed; Elvish Rejuvenator; Freestrider Lookout; Ignis Scientia; Kaslem's Stonetree;
Shigeki, Jukai Visionary; Silverback Elder); an "up to" on 5 (Cartographer's Survey, Expand the
Sphere, Mind Roots, Patron of the Moon, Worldsoul's Rage); "any number" on 4 (Choco, Seeker of
Paradise; Famished Worldsire; Through the Forest Gate; Wrenn and Seven's 0: CR 107.1c, "that
player may choose any positive number or zero"); none on 2 (Cavalier of Thorns; Hit It!, whose
ruling reads "If there is at least one land card among the top five cards of your library,
you must put one onto the battlefield."). The row reads all 19 as no option (wrong on 17); the
record reads all 19 as optional (wrong on 2). phase types the two shapes field for field alike
(a `Dig` with `up_to: true`; Cavalier of Thorns and Elvish Rejuvenator differ only in `reveal`
and where the rest go), so the record cannot take an option only from the text without
reading the description: it needs a `misparsed_shapes` row, outside this slice, and the fix is
stopped. `mana_impact.chooses` reads `optional` only as a floor (a use worth no less than
declining it leaves, which is nothing for a land put onto the battlefield): with the row
deleted every one of the 19 cards' mana numbers is unchanged on the three boards and only
`optional` turns (`probe/f8-with.jsonl`, `f8-without.jsonl`). A question for the owner: delete
MANA L10 now (17 links right, Cavalier of Thorns' and Hit It!'s wrong, no number moves) or
keep it until the `misparsed_shapes` row?

### The simplify pass

One reviewer over the combined source diff (quality only): the actor read lives once
(`reads.its_controllers`); the picked read runs only on a clause phase left unparsed;
`terms._label_deciders` and `terms._unplaced_held` take what they need. Skipped as minor: a
per-tree cache for `_label_choice` (rare: only `ChosenLabelIs`), the second scan
`deaths._recovered_link` makes through `opponent_chose_before` (kept for one shared
definition).

### The proof

The per-fix dumps, verdicts, CI run and standing checks named in this section are of the
commits before the branch was rebased onto main 5f0c0d94; the rebased head 772b05ce was dumped
in full by the coordinator (`impact/review-record-fixes-2/772b05ce/`, its verdict against main's
baseline `kit/baselines/c56a9933…` in `verdict-coordinator.txt`: numbers on the seven cards,
link facts on nine, lanes 0, scan 46 rows, none not ok). Fix round 1's proofs are its own
(below).

Per commit, against the commit before (`verdict-<sha>.txt`, `noneeds` dumps; `facts-<sha>.txt`
and `pool-<sha>.txt` list every difference): fix 1 (3f590932, against main's baseline) and fix
3 (c60e02b8) and fix 5 (972f0f7c) moved nothing; fix 2 (ef8b48bc) link facts on its two cards;
fix 4 (5b3e73af) numbers on Kosei, Penitent Warlord, Learned Learner and Honored Hierarch,
link facts on those and Worldknit; fix 6 (30ae6867) your side on Livio, Oathsworn Sentinel,
Star Athlete and Pillar Tombs of Aku, and Gorbag of Minas Morgul's link facts, which the
simplify commit (befa972c, `verdict-befa972c-vs-f8542a70.txt`: numbers none, link facts on
Gorbag alone) put back; fix 7 (f8542a70) Sidar Jabari of Zhalfir's card draw, link facts on it,
Hex, Kellan's Companion and Inalla, Archmage Ritualist. Lanes 0 and the table scan clean on
every commit.

The full dump of befa972c against main's baseline (`verdict-final.txt`): numbers moved on
exactly the seven cards above (card draw: Kosei, Learned Learner, Sidar Jabari; mana: Honored
Hierarch; your side: Livio, Star Athlete, Pillar Tombs of Aku); link facts on nine cards (Feed
the Machine, Hex, Honored Hierarch, Inalla, Kosei, Learned Learner, May Civilization Collapse,
Sidar Jabari, Worldknit; the share-built facts of fix 6 are not in the no-share dump); lanes 0;
the Historic Brawl need pages unchanged; the Commander pages change on 285 needs, none in its
top 10, 116 in its top 25 (`topn-final.txt`): Pillar Tombs of Aku enters the top 25 of 116
pages ("the commander dying" 90, "creatures that dies" 21, "creatures that sacrificed" 4,
"creatures that exploited" 1), Jaya Ballard, Task Mage leaves 111. VERDICT: "TUNER-READ VALUES
MOVED (scoring run needed): yours on 3 cards; need pages (Commander board): 285 in order, 285
in values". No removal or wipe row answer moved.

CI's checks on befa972c (`tools/ci.sh`, `ci-befa972c.txt`: ruff, format, `ty` clean; mtg-utils
14,295 passed, every skill's suite passed) and the standing checks
(`standing-checks-befa972c.txt`: a/b PASS 40, c PASS) pass.

### Fix round 1

The review (`drafts/review-record-fixes-2.md`, its files in
`impact/review-record-fixes-2/mine/`) found every fix right by the cards, the rulings and its
hand values but one number, Pillar Tombs of Aku's your side, and framed DEATH L28c's question
with two numbers where the rulings give three. The owner ruled on that number and on the
slice's two open questions (the rulings digest, 2026-12-06):

- G67: "A card that leaves when another player declines stops there": Pillar Tombs of Aku's
  own sacrifices on your upkeeps are your option, but each opponent's choice reads the one
  condition value and their decline ends the card, about 0.27 on Commander (the review's hand
  values 0.268, Brawl 0.614, limited 0.653), not 2.385 and not main's 0.423; "Until the card's
  own exit on another player's decline is BUILT, the card stays at main's reading behind a
  blocked row."
- G68: Tahngarth's Rage's "Otherwise, it gets -2/-1" reads no condition: "not attacking is the
  creature's normal state and the controller chooses when to cast the Aura." 0.516 of the
  opponents' creatures on Commander stays, not the condition value (0.361) nor the rest of it
  (0.155).
- G69: MANA L10 is deleted now: 17 of its 19 cards read right; Cavalier of Thorns and Hit It!
  read `optional` wrongly until a parser-correction row tells the two forms apart, "a
  known-wrong fact on two cards, no number moving, on the backlog".

The review's findings and what this round did with each: (1) Pillar Tombs of Aku's your side
(2.385 as built, into the top 25 of 116 Commander need pages): back at main's reading, fix 1
below; (2) DEATH L28c's question carried two numbers where the rulings give three (0.516,
0.361, 0.155): ruled (G68), the row's text now says so; (3) Livio, Oathsworn Sentinel's "any"
side (0.508) below its your side (0.726): on the backlog, not this slice's; (4) stale text the
rebase left: the counts, the pre-rebase proofs and the third number are corrected here (the
ADR index line and CLAUDE.md's links paragraph wait for the merge); (5) the test pins use the
number's own pieces: Pillar Tombs of Aku's pin is now main's value on the three boards, Star
Athlete's the review reproduced by its own loop, and Honored Hierarch stays pinned on
Commander only.

Proofs: `~/mtg/tuner-work/cause-graph/impact/record-fixes-2-fix1/` (one folder a dump, named
by its commit; the verdicts; `probe/` the shape scan and Pillar Tombs of Aku's cells against
main's).

**Fix 1: a decline that ends the card on every player's step keeps main's reading (DEATH L17b,
narrowed, blocked).** The predicate is the shape, no card name: a sacrifice a player may
decline at a penalty (`reads.punisher_choice`), on a trigger at a step of every player's turn
(`reads.every_players_step`; CR 102.1: "The active player is the player whose turn it is."),
whose decline removes the card itself (`reads.declining_removes_its_card`: the step the
decline sets off, `reads._punisher_decline`, is among the instructions that happen only as
the ability removes its own card, the shared `reads.with_its_removal`). The row sets
`decided` on every share, as main's wider L17b did; its `blocked_by`: the removal number does
not read the card's own exit on another player's decline (G67). On the whole bulk nine cards
(15 names, faces included) hold a punisher sacrifice and one holds the shape
(`probe/shape.txt`): Pillar Tombs of Aku; the other eight trigger at the controller's own
step, a chapter or an attack, and none of their declines removes the card (the round's
verification, `~/mtg/tuner-work/cause-graph/drafts/verify-record-fixes-2-fix1.md`: merge
after this one wording fix; it also noted that the informational card-draw standing check
`draw_check.py` stops on a TypeError, as in earlier rounds: the backlog).
Its numbers, your side (limited / Brawl / Commander): main 0.3929 / 0.3279 / 0.4226; as built
1.4984 / 1.5295 / 2.3849; after 0.3929 / 0.3279 / 0.4226; every cell of its pool row equals
main's (`probe/pillar-vs-main.txt`). Its theirs side (0.3380 / 0.2741 / 0.3438) and row answers
never moved. Verdict against the rebased head 772b05ce (`verdict-f34c0e06-vs-772b05ce.txt`):
numbers on Pillar Tombs of Aku alone (yours), link facts none (the no-share dump), lanes 0, scan
47 rows, none not ok (L17b recounts 1, on the controller's share's build alone). Livio,
Oathsworn Sentinel and Star Athlete keep fix 6's reading (Star Athlete's decline deals damage
and leaves the card in play; Yawgmoth Demon's trigger is at your own upkeep).

**Fix 2: MANA L10 is deleted (G69).** With it the 19 cards' mana links read the record's
`optional` (True): right on the 17 whose text says "may", "up to" or "any number" (fix 8's
list above), known wrong on Cavalier of Thorns and Hit It!, pinned so in
`test_fix_round_1_known_wrong_optional_on_two_cards_mana_l10_held` and on the backlog. MANA
L45 had undone L10 on Rampant Frogantua and The Gitrog, Ravenous Ride; it is now deleted alone
and turns 14 Commander-legal cards, not 16 (the scan of the deleting commit 6c7d8787 found the
stated count stale, `verdict-6c7d8787-vs-f34c0e06.txt`; fbdc0b92 restates it). Verdict:
numbers none, link facts on exactly the 19 cards (mana, `optional`), lanes 0.

**DEATH L28c** keeps its reading, now ruled (G68); what blocks deleting the row is the record
carrying a condition there (`terms._unplaced_held`), which with the row deleted would read the
-2/-1 at the condition value.

**The proof on the last code commit.** The full dump of fbdc0b92 against main's baseline
(`verdict-fbdc0b92-vs-main.txt`): numbers moved on six cards (card draw: Kosei, Penitent
Warlord, Learned Learner, Sidar Jabari of Zhalfir; mana: Honored Hierarch; your side: Livio,
Oathsworn Sentinel and Star Athlete only); link facts on 28 cards (the nine above and MANA
L10's 19); lanes 0; the table scan 46 rows, none not ok; the Historic Brawl need pages
unchanged; the Commander pages change on 240 needs, none in its top 10 or top 25
(`topn-fbdc0b92-commander.txt`, `topn-fbdc0b92-brawl.txt`: 0 of 505 and 0 of 344 needs differ
in either). VERDICT: "TUNER-READ VALUES MOVED (scoring run needed): yours on 2 cards; need
pages (Commander board): 240 in order, 240 in values, 0 needs on one side only". Against fix
1's dump (`verdict-fbdc0b92-vs-f34c0e06.txt`): numbers none, link facts on the 19 cards, lanes
0, scan clean.
CI's checks on fbdc0b92 (`tools/ci.sh`, `ci-fbdc0b92.txt`: ruff, format, `uvx ty check src/`
clean; mtg-utils 14,351 passed, 952 skipped; every skill's suite passed) and the standing
checks (`standing-checks-fbdc0b92.txt`, with `standing-tree-fbdc0b92.json`, moved into the
round's folder: a/b PASS 40, c PASS) pass. The text commit after it (DEATH L28c's reason and
`blocked_by`, a test comment, this file, the backlog) changes no fact.

### The tables, and what the slice leaves

The tables as the code has them after fix round 1: DRAW 14 rows (eight blocked), MANA 9 (seven
blocked), DEATH 21 (seventeen blocked), USES 2 (one blocked).

Left (the backlog, "What record fixes, part two left"): DEATH L28c, ruled, blocked on the
record carrying a condition there; DEATH L17 (Disorienting Choice's target, a
`misparsed_shapes` row); DEATH L17b (Pillar Tombs of Aku, until the removal number reads the
card's own exit on another player's decline, G67); the two known-wrong `optional` facts MANA
L10's deletion leaves (a `misparsed_shapes` row); the "any" side of a decider who may be the
controller reads another player's share where the link is not each player's (Livio's "any"
0.508 below its your side 0.726), as built in the table step's B1-3; Star Athlete's your side
rests on the removal number's own uses and cap (`probe/f6-pieces.txt`).
