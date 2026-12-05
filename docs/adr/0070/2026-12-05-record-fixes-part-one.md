## Amendment, 2026-12-05: record fixes, part one: a delayed trigger's wait, a gift's delivery, hideaway's key

Three rows of `links.legacy` were blocked by a gap in the terms record or in a link's key
(the table step's plan, phase B: B3, B4, B5). This slice closes the three gaps, one commit
each, and deletes or narrows the rows that then turn nothing the text does not say. Proofs
with the proof kit (`~/mtg/tuner-work/cause-graph/impact/kit/`) over every card the bulk
holds (35,454), outputs in `~/mtg/tuner-work/cause-graph/impact/record-fixes-1/` (one dump
per commit, `verdict-<sha>.txt` against the commit before; the probes in `probe/`). Card
texts are the repository's own lookups (`kit/card.sh`); rules are `rules-lookup` on the
2026-06-19 rules file (`record-fixes-1/rules.txt`).

### The rulings used (quoted from the rulings digest, `drafts/rulings-digest.md`)

- ONE-VALUE: "Every condition in every per-card number reads ONE value, 0.70, whoever's the
  condition is: the controller's own (...), another player's choice (...)" / "A choice the
  controller makes ("you may") is NOT a condition: an optional effect reads as
  unconditional."
- WHERE-PUT: "A condition gates what its sentence says it gates (...) a condition gates the
  clause it opens and what that clause goes on to do in the same sentence, and no more."
- COST: "A cost is priced by supply where the board measures it, and is a condition where it
  does not (...). Everything else (...) reads the one condition value."
- G54: ""Do X. If you do, Y" with X mandatory is a cost priced by its supply. (...) what the
  board cannot price keeps the condition value."

### Fix 1: a delayed trigger's body waits on its creating clause's "if [a player] does"

Horn of Plenty: "Whenever a player casts a spell, they may pay {1}. If the player does, they
draw a card at the beginning of the next end step." CR 603.7a: "Delayed triggered abilities
are created during the resolution of spells or abilities (...) A delayed triggered ability
won't trigger until it has actually been created". The shared read of how far a clause's
condition reaches, `reads.gating_wrappers`, ended at a delayed trigger's body; with
`delayed=True` it goes on from the body to the clause that creates it
(`reads._delayed_creator`, by phase's `CreateDelayedTrigger`). The record's "if you do" read
(`terms._Builder._job_instruction`) asks it where its own chain finds no wait, and marks such
a wait `After.delayed`. The condition reads do not ask it.

Every card of the shape on the bulk (`probe/afters.py`, the record with and without the
reach): 35 cards gain a wait in a delayed body. By what the wait is on:

- another player's or each player's option: Horn of Plenty (each player's, aligned: the draw
  is the casting player's). On the controller's share (the draw is theirs when they cast) the
  draw is their own condition, no option and no other player's decision: the record holds
  "they may pay {1}" as that player's option with nothing given up, not as a payment, so the
  condition value here rests on the record's reading of an "if [the player] does" after the
  player's own option as their condition (the reading the rows below hold back inside the
  controller's own delayed bodies), not on the ruling on costs. Its number stays 0.366 / 0.460 / 0.522 cards (limited
  / Brawl / Commander): the condition value now, the other player's decision before. The
  number counts the draw once a game (its "a delayed trigger" word), where the text gives one
  each spell its controller casts and pays for: a ceiling, as for every delayed trigger.
- a payment or an action of the controller's (read as the record reads the same wait outside a
  delayed trigger: a condition of their own, or a cost priced by supply): Akoum Stonewaker,
  Cadric, Soul Kindler, Esoteric Duplicator, Felhide Spiritbinder, Flameshadow Conjuring, Human
  Torch, Inalla, Archmage Ritualist, Kavaron Harrier, Najal, the Storm Runner (mana), Saheeli,
  Radiant Creator (energy, when you do), Mercurial Spelldancer (its counters). Link facts on
  six (Akoum Stonewaker, Cadric, Felhide Spiritbinder, Flameshadow Conjuring, Kavaron Harrier,
  Saheeli: the made token's delayed exile or sacrifice: `conditional`, `own_condition`, the
  word "a condition"); no number.
- fourteen more gain the wait and have no link in its body, so nothing reads it (a creature
  exiled and returned at the next end step and the like: Astral Slide, Obzedat, Ghost Council,
  Teysa of the Ghost Council, Gilraen, Dúnedain Protector, Sentinel of the Pearl Trident among
  them; the list is `probe/f1-shape-cards.txt`).
- the controller's own free option, a mandatory instruction, or one the record cannot read:
  kept on the reading before by the new rows DRAW L64 and DEATH L64, blocked (below).

DRAW L45b (another player's "may" on a trigger read as yours) and DRAW L20 (another player
decides every instruction of a unit that holds their payment anywhere) are deleted. On their
cards, by the text:

| card | text that decides | the record now | Commander cards before / after |
|---|---|---|---|
| Horn of Plenty | the casting player's payment | own condition (yours), not decided, not optional | 0.522 / 0.522 |
| Compulsive Research | "Then that player discards two cards unless they discard a land card": the "unless" gates the discard's sentence | the draw not decided | 0.855 / 1.221 |
| Swallowed by Leviathan | "Surveil 2, then counter the chosen spell unless its controller pays": the "unless" gates the counter | the surveil not decided | 0.285 / 0.407 |
| Wesley Crusher, Starfleet Cadet | the "unless" is in another mode | the draw mode not decided | 0.294 / 0.419 |
| Gix, Yawgmoth Praetor | "its controller may pay 1 life. If they do, they draw a card": the controller's own on their share (the table step's B1-3) | not decided (the word "an opponent's choice" gone) | 0.340 / 0.340 |
| Unifying Theory | "that player may pay {2}. If the player does, they draw a card": the same | not decided | 0.583 / 0.583 |
| Breathstealer's Crypt | "instead they draw a card and reveal it. (...) that player discards it unless they pay 3 life": the draw is certain | not decided (a draw of either player's, no number) | 0 / 0 |

Hand values (Commander; the share of seen copies cast, 0.8568, and Wesley's mode, 0.8831, are
the number's own uses): Compulsive Research (3 drawn − 2 taken + 2 filtered × 0.25) × 0.95 ×
0.8568 = 1.221; Swallowed by Leviathan 2 × 0.25 × 0.95 × 0.8568 = 0.407; Wesley Crusher
(2 − 2 + 2 × 0.25) × 0.95 × 0.8831 = 0.419; each the value before divided by 0.70 (WHERE-PUT;
limited 0.761 / 1.087, 0.254 / 0.362, 0.262 / 0.375; Brawl 0.790 / 1.128, 0.263 / 0.376, 0.280 /
0.401). Tarnation (a Plane, legal nowhere; "Whenever a player commits a crime, they may draw
a card") lost L45b's "you may" too: on another player's share its draw reads another player's
decision and no option, DRAW L25d's gap; no number.

DRAW L64 and DEATH L64 keep the reading before (no wait in the body) where the wait is on the
controller's own free option, a mandatory instruction or one the record cannot read. Before /
with the rows deleted, Commander:

- Hazoret's Favor ("you may have target creature you control get +2/+0 and gain haste until
  end of turn. If you do, sacrifice it at the beginning of the next end step."), your
  creatures leaving 0.629 / 0.440; Junkyo Bell 0.604 / 0.423: the record reads an "if you do"
  after the controller's own free option as their condition (as it does outside a delayed
  body, a gap wider than this slice), where the glossary's "Free choice" reads "declining an
  option" at "the outcome that is best for the thing it counts" and its "Condition" is one
  "the acting player cannot simply decide"; which of the two the "if you do" takes is a
  question for the owner, not yet asked. Link facts only: Erica Ortegas, Plucky
  Pilot; Gyrus, Waker of Corpses; Séance; Attack-in-the-Box; Boulder Jockey (legal nowhere).
- Lat-Nam's Legacy ("Shuffle a card from your hand into your library. If you do, draw two
  cards at the beginning of the next turn's upkeep."), 1.648 / 1.153 cards: G54's mandatory
  cost, a card from the hand that the record holds as no payment; whether the hand's spare
  cards price it, no ruling says.
- Winter's Chill ("its controller may pay {1} or {2}. If that player doesn't, destroy that
  creature at end of combat"), theirs 0.770 / 0.539, yours 0.841 / 0.589: the record cannot name
  "that player" (its wait `unknown`), and that alone blocks. The rulings settle both sides
  (the review): on an opponent's creature the payment is another player's choice, the one
  condition value (0.539, the reading with the row deleted); on your own creature it is your
  own option (CR 118.12a's "[A player may do something else]. If [that player doesn't], [do
  something]" read on the controller's share), no condition (0.841, the reading the row
  keeps). So neither keeping nor deleting the row is right on both sides; the card stays in
  Commander's removal row at 0.770, as on main.

Table scan: DRAW L64 1 card, DEATH L64 8 (bulk), each recount ok. Kit verdict against main
(`verdict-a8cefcf5.txt`): numbers moved on exactly Compulsive Research, Swallowed by Leviathan,
Wesley Crusher (card draw, up); link facts on 14 cards (the seven of L20 and L45b, Tarnation
not among the legal ones but in the bulk, and the six payment cards above); lanes 0; the
tables hold.

### Fix 2: gift's delivery holds the gift cost, the controller's own option

CR 702.174a: "The first ability is always "As an additional cost to cast this spell, you may
choose an opponent." Paying a spell's gift cost follows the rules for paying additional costs
in rules 601.2b and 601.2f–h." CR 702.174b: "On a permanent, the second ability represented by
gift is "When this permanent enters, if its gift cost was paid, [effect]." On an instant or
sorcery spell, (...) "If this spell's gift cost was paid, [effect]."" The cost is the
controller's own option, chosen as the spell is cast; what it gives up is a gift to the chosen
opponent (702.174d to i: a Food, a card, a tapped Fish, an extra turn, a Treasure, an
Octopus). The delivery's record now holds that option and payment, the keyword record's own
(`terms.KEYWORD_DELIVERIES`): an option of the controller's, no condition of chance (ONE-VALUE).
DRAW L10c now reads the keyword's "may" only where the trigger that buys the instruction holds
it (exploit, exert), so the delivery keeps its option (L10c's eight cards unchanged).

DRAW L19 and MANA L19 (the delivery conditional by its verb) are deleted. On every one of their
14 cards the delivery is the opponent's gain: the record now reads it not conditional and
optional, where the rows read it conditional and not optional. No number reads the opponent's
gain: the card-draw number counts the controller's gains only (`labels.gains_cards`), the mana
number the controller's mana, so no number moved (`verdict-70813f86.txt`: numbers none; link
facts on exactly the 14 cards: Archival Whorl, Coiling Rebirth, Consumed by Greed, Cruelclaw's
Heist, Dawn's Truce, Dewdrop Cure, Long River's Pull, Octomancer, Peerless Recycling, Starfall
Invocation, Wear Down, Wildfire Howl in card draw, Bilbo's Gambit and Blooming Blast in mana).
Which number should read the gift given: none counts what an opponent gains today; if one
should (a card or a Treasure handed to an opponent as the price of an upgrade), it is a new
measure, not this record's. The upgrade itself ("If the gift was promised, instead ...") still
reads its `AdditionalCostPaid` as the controller's own condition, as a kicker's.

### Fix 3: a hideaway's link reads its linked play's record

CR 702.75a: "Hideaway N" means "When this permanent enters, look at the top N cards of your
library. Exile one of them face down (...)"; CR 607.2a: an ability that refers to "the exiled
cards" is linked to the ability that exiled them. The link stays built from the hideaway
trigger (one card, looked at and filtered, delivered as the card enters) and reads its record
at the card's linked play (`reads.linked_exile_uses`, the instructions of the card's other
abilities on phase's `ExiledBySource`; `exiles_until_host_leaves` reads it too), so it takes
that ability's condition and option. Before / after, every fact that moved, all 16 cards:

| card | the play's gate | before | after | number |
|---|---|---|---|---|
| Mosswort Bridge | "if creatures you control have total power 10 or greater" | conditional (verb) | conditional, optional | unchanged |
| Clive's Hideaway | "if you control four or more legendary creatures" | same | same | unchanged |
| Collector's Cage | "if you control three or more creatures with different powers" | same | same | unchanged |
| Howltooth Hollow | "if each player has no cards in hand" | same | same | unchanged |
| Shelldock Isle | "if a library has twenty or fewer cards in it" | same | same | unchanged |
| Spinerock Knoll | "if an opponent was dealt 7 or more damage this turn" | same | same | unchanged |
| Windbrisk Heights | "if you attacked with three or more creatures this turn" | same | same | unchanged |
| Cemetery Tampering | "if there are twenty or more cards in your graveyard" | same | same | unchanged |
| Fight Rigging | "if you control a creature with power 7 or greater" | same | same | unchanged |
| Rabble Rousing | "if you control ten or more creatures" | same | same | unchanged |
| Wiretapping | "if you have nine or more cards in hand" | same | same | unchanged |
| Widespread Thieving | "you may pay {W}{U}{B}{R}{G}. If you do" | same | conditional (own), optional | unchanged |
| Smuggler's Buggy | its trigger's combat damage | L19b | optional (L19b keeps the condition) | unchanged |
| Watcher for Tomorrow | its leaving (a put into hand) | L19b | L19b | unchanged |
| Evercoat Ursine | no linked play the record reads | L19b | L19b | unchanged |
| The Dragon-Kami Reborn | no linked play (the Egg's cast is its own link) | L19b | L19b | unchanged |

Every play condition is one the board cannot read, so it keeps the one condition value, which
is what L19b gave by the verb: nothing moves. Widespread Thieving's wait is a payment of
mana by the controller, their own condition (COST: mana on a trigger is not priced). DRAW L19b
is narrowed (16 cards to 4) to the links with no linked play the record reads or whose play's
only gate is its own trigger's event, which the link, delivered as the hideaway goes off, does
not read; with it deleted, Commander: Smuggler's Buggy 0.832 / 1.189, Watcher for Tomorrow
0.917 / 1.309, Evercoat Ursine 1.430 / 2.042, The Dragon-Kami Reborn 1.387 / 1.982 cards, none
justified by the text.

### The simplify pass

One build of a keyword's terms serves its own record and the instruction it delivers
(`terms._Builder._keyword_terms`); the waits that give something up are named once
(`terms.GIVING_UP_WAITS`, read by `_your_cost` and by L64's predicate); the instructions on
`ExiledBySource` are found once per tree (`reads.linked_exile_uses`, memoized), which
`exiles_until_host_leaves` asks per exile node. No fact or number moved (the shape's 65 cards
probed before and after, and the final dump below). Fix 2's commit missed two tests that pinned
L19's reading (the card-draw and the mana links' gift tests); two commits of their own
correct them.

### The proof

Per commit, against the commit before (`verdict-<sha>.txt`; `noneeds` dumps): fix 1
(a8cefcf5, against main's baseline) moved the card-draw number on exactly Compulsive
Research, Swallowed by Leviathan and Wesley Crusher, Starfleet Cadet, link facts on 14 cards
(those of L20 and L45b, Tarnation among them, and the made tokens' delayed leaving above);
fix 2 (70813f86) moved no number and link facts on exactly the 14 gift cards; fix 3
(7d9dca4f) moved no number and link facts on 13 hideaway cards (`optional`, and Widespread
Thieving's `own_condition`); the simplify pass (0e18c73a) moved nothing. Lanes 0 and the
table scan clean on every commit. The full dump of 0e18c73a against main's baseline
(`verdict-final.txt`): numbers moved on the three card-draw cards only, link facts on 41
cards, lanes 0, need pages on both boards unchanged (no page changed in order, none in its
top 10 or top 25), the tables clean: "VERDICT: nothing the tuner reads moved (no scoring run
needed)".

CI's checks (`tools/ci.sh`, then the mtg-utils suite again on b73a70b9 after the mana gift
test's fix: `ci-0e18c73a.txt`, `ci-b73a70b9.txt`) pass; the standing checks on b73a70b9
pass (`standing-checks-b73a70b9.txt`: a/b PASS 40, c PASS).

### The tables, and what the slice leaves

The tables as the code has them: DRAW 17 rows (ten blocked), MANA 11 (nine blocked), DEATH 23
(nineteen blocked), USES 2 (one blocked).

Left (the backlog's "What record fixes, part one left"): DRAW L64 and DEATH L64 (the owner's
answer on an "if you do" after the controller's own free option; whether a card shuffled from the hand is a
spare card; Winter's Chill's payment); DRAW L19b's four cards (the play's trigger event on the
link; the plays the record does not link); a hideaway link reads its play's condition and
option, not its cost (the play's use facts are another unit's); only a wait reaches a delayed
trigger's body, not a condition of the creating clause (not measured); phase types
Octomancer's "Gift an Octopus" as a gift of a card.

### What the review left

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-record-fixes-1.md`: merge
after text fixes, no code or number to change) recomputed the three movers by hand to the
code's values (Compulsive Research (3 - 2 + 2 x 0.25) x 0.95 x 0.8568 = 1.2209 on Commander),
read nineteen of the 35 delayed-body cards and all sixteen hideaway cards by their text, and
failed a named test with each fix switched off. Its corrections are in the text above: six
cards' link facts, not seven; the rows L64 hold a question for the owner, not a reading "no
ruling" gives; Winter's Chill; what Horn of Plenty's condition value rests on; Watcher for
Tomorrow's 1.309. Two questions go to the owner with both numbers: Hazoret's Favor and Junkyo
Bell (0.629 and 0.604 of your creatures on Commander as a free choice read at its best, 0.440
and 0.423 as the controller's own condition), and whether a card shuffled from the hand is a
spare card (Lat-Nam's Legacy 1.648) or takes the condition value (1.153). Outside the slice:
Compulsive Research reads two cards discarded where the free choice of a land would read
one, as before it.
