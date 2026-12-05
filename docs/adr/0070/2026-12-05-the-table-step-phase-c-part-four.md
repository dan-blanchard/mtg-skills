## Amendment, 2026-12-05: the table step, phase C, part four

Part four of phase C deletes the rows of three rulings: another player's choice reads the one
value (C3), "Do X. When you do, Y" with X mandatory is no condition (C5), and an optional
trigger is no count-once reason (C13). Each slice is proved against the commit before it on
every card the bulk holds (35,454, one an oracle id) with the proof kit
(`~/mtg/tuner-work/cause-graph/impact/kit/`; outputs in
`~/mtg/tuner-work/cause-graph/impact/table-c4/`). Every mover is named with its number before
and after on the limited, Brawl and Commander boards and pinned through the public entry
against a value worked by hand from its text and the boards' inputs
(`tests/mtg-utils/test_links_table_step_c.py`; the hand scripts in `table-c4/scripts/`, their
outputs `table-c4/hand-*.txt`); each deleted row's test became a test of the record's answer
on a real card of the row (`test_links_legacy.py::test_a_deleted_rows_card_reads_the_record`).
Card texts are the repository's own lookups (`kit/card.sh`, `table-c4/cards/`); rules are
`rules-lookup` on the 2026-06-19 rules file (`table-c4/rules.txt`).

### C3: another player's choice reads the one value (deleted: DRAW L25, L20b, L43; MANA L44; DEATH L43. Split: DRAW L25d, L43b, both blocked)

**The ruling.** "Every condition in every per-card number reads ONE value, 0.70, whoever's
the condition is: the controller's own (...), another player's choice (a loss an opponent may
decline, `opponent_decides`), a state of the game, a count, a flip, a creature of yours given
up." (the amendment "one value for every condition", 2026-12-02).

**Every card of the five rows, by whose the gain is and what the decision waits on**
(`table-c4/probe-c3-deciders.txt`, `probe-c3-deciders-l43.txt`, `probe-c3-records.txt`; texts
in `table-c4/cards/c3-*.txt`):

- DRAW L25 (20 cards), another player's "may" on the instruction's own clause, read as the
  controller's "you may". On five the gain is the controller's, counted on the controller's
  share: Shakedown Heavy ("Whenever this creature attacks, defending player may have you draw a
  card. If they do, untap this creature and remove it from combat."), Bane, Lord of Darkness,
  Combustible Gearhulk, Palantír of Orthanc and Tell Me What You See ("target opponent may have
  you draw a card"). There the ruling reads another player's decision: the part goes, with
  L20b, which only undid L25 on the last four. On the other fifteen the gain is the deciding
  player's own, counted on another player's share (Harbor Guardian and Sibilant Spirit's
  "defending player may draw a card", Phelddagrif, Questing Phelddagrif, Soldevi Heretic and
  Tataru Taru's "target opponent may draw a card", Indentured Djinn and Shah of Naar Isle's
  "each other player / each opponent may draw up to three cards", Explosion of Riches, Kuroki,
  Thief of Talents, Kaya, Intangible Slayer and Myr Custodian's "each opponent may scry 1",
  Tempt with Bunnies, Wernog, Rider's Chaplain's "each opponent may investigate", Willie
  Lumpkin, Postman's "that player may draw a card"): on that player's share the "may" is their
  own option, which L25's reading gives and the record does not (it reads a decider who is
  another player as another player's on every share; `terms.resolved` reads on the share only a
  decider who may be the controller). They stay behind **DRAW L25d** (blocked by that gap),
  whose predicate reads the share the facts are read on (`DrawRead.share`, set by
  `legacy.draw_facts`: the one change outside a row, an input to the row's predicate). No
  number reads a gain counted on another player's share; their facts would have moved
  (`optional` off, `opponent_decides` on), no number.
- DRAW L43 (10 cards), an instruction after another player's option decided by no one else.
  Nine wait on an "if a player does / doesn't" (Browbeat's "If no one does", Risk Factor,
  Rakdos, Patron of Chaos, Gravestorm, Covenant of Minds, Distant Memories, Clackbridge Troll,
  Braids's Frightful Return, Tell Me What You See's surveil): each is conditional already, the
  condition value read once (`draw_impact.delivered_share`), so `opponent_decides` turning on
  moves no number; the part goes. The tenth, Zur's Weirding ("If a player would draw a card,
  they reveal it instead. Then any other player may pay 2 life. If a player does, put that card
  into its owner's graveyard. Otherwise, that player draws a card."), waits on an "otherwise":
  the card-draw number weighs that arm at the rest of the other players' option already (the
  ruling on exclusive outcomes: "an "instead" or "otherwise" the arm its condition gives at that
  condition's (...) value and the other arm at the rest of it"), and `draw_impact._weighed`
  exempts only an "if you don't" from a second reading, so deleting the row reads the option
  twice (0.30 x 0.70 of each draw: 0.1963 / 0.2231 / 0.2377 to 0.1374 / 0.1562 / 0.1664). The
  plan's 0.238 to 0.166 was that double reading. It stays behind **DRAW L43b** (blocked by the
  number's double reading; check (b) of part two's brief).
- MANA L44 (Divert Disaster: "Counter target spell unless its controller pays {2}. If they do,
  you create a Lander token."): the countered spell's controller decides (CR 118.12a:
  "[Do something] unless [a player does something else]" means "[A player may do something
  else]. If [that player doesn't], [do something]."), a decider who may be the controller but
  is not the Lander's own player, so another player's on every share. The Lander was
  conditional already (the record's "if they do"), and the mana number reads `opponent_pays`
  only in its plain-repeat test: no number moves (0.9533 / 1.2421 / 1.6999 mana). The record
  reads the "If they do" as waiting on the counter, a mandatory instruction, where the text
  asks about the payment (the record error the ruling on "Do X. If you do, Y" names for this
  card); the condition it gives is the same.
- DEATH L43 (Breaking Point: "Any player may have Breaking Point deal 6 damage to them. If no
  one does, destroy all creatures."): the sweep turns `certain` False and takes the count-once
  word "an opponent's choice"; its condition was read already, so the number is unchanged
  (theirs 1.2316 / 0.9628 / 4.0721, yours 0.9803 / 0.9387 / 1.4778), still in every removal
  and wipe row. Its `certain` is read by the need pages.

**What moved** (`table-c4/verdict-C3-vs-main.txt`, `hand-c3.txt`): one card's number.
Shakedown Heavy, card draw, 0.4921 / 0.6253 / 0.5945 to 0.3444 / 0.4377 / 0.4162: one card a
use, counted once, on the first turn it can attack after it arrives (it waits out summoning
sickness, CR 302.6: "A creature can't attack unless it has been under its controller's control
continuously since their most recent turn began.") while still out, 0.5180 / 0.6582 / 0.6258
uses, delivered 0.95, times 0.70. Link facts on 15 cards (13 card draw: the five L25 cards and
the nine L43 cards, Tell Me What You See in both; Divert Disaster's Lander; Breaking Point's
sweep). No row crossing, no lane. DRAW L2's count falls from 210 to 207 (Shakedown Heavy, Bane
and Palantír of Orthanc no longer read as optional: a separate commit). The plan's Zur's
Weirding mover stays (above).

### C5: "Do X. When you do, Y" with X mandatory is no condition (the record's view; deleted: MANA L4, DEATH L4)

**The ruling.** ""Do X. When you do, Y" with X mandatory is no condition. Brokers Hideout
("When this land enters, sacrifice it. When you do, search your library for a basic Forest,
Plains, or Island card ..."), Back for More ("Return target creature card from your graveyard
to the battlefield. When you do, it fights up to one target creature you don't control"),
Primal Witchstalker, Kraven's Last Hunt. CR 603.12: reflexive triggers "trigger based on whether
the trigger event or events occurred earlier during the resolution"; X is no choice and is read
as occurring. Today's reading stands: a view says a wait on a mandatory instruction is no
condition, and the L4 rows of the mana and removal tables go with no number moving." (the
amendment "rulings for the table step", 2026-12-04).

**The view, in two sentences.** `terms.after_is_condition` now reads no condition where the
record's "when you do" waits on a mandatory instruction (`terms.reflexive_on_mandatory`: the
relation `when_did` and the wait `mandatory`, which the record gives only to an instruction
that is no option and under no condition of its own), the reading the two L4 rows gave their
links. An "if you do" after a mandatory instruction (the relation `did`: the owner's ruling
that such an X is a cost priced by its supply, CR 118.12) and a "when you do" after an option,
a payment or an action of the controller's (DEATH L4x, the slice on costs) are untouched; the
record tells them apart by its relation and its wait, so no row is split.

**Every card of the shape** (`table-c4/scan-when-main.json` from `scripts/scan_when.py`: every
record on the bulk with a "when you do" after a mandatory instruction, 137 records on 102
cards): the waited-on instruction is the controller's own on every one (its player slot the
controller, the card itself, a target or a filter the controller acts on: a sacrifice, a mill,
a reveal, an exile, a counter put on the card, a token made, a tap of the controller's
permanents), none another player's instruction or choice. Two rows went with the view: MANA L4
(6 Commander-legal cards, 7 on the bulk: Brokers Hideout and its four cycle-mates, Primal
Witchstalker, Oyaminartok, Polar Werebear) and DEATH L4 (23 cards); with the view in place each
turned no fact on any of its cards (`table-c4/rowturns-c5-*.txt`, every link built with and
without the row on the three shares).

**What moved** (`table-c4/verdict-C5-vs-C3.txt`), limited / Brawl / Commander, before to after,
each up by 1 / 0.70 (its "when you do" read 0.70, now none), the five the plan named:

- removal, Calibrated Blast ("Reveal cards from the top of your library until you reveal a
  nonland card. Put the revealed cards on the bottom of your library in a random order. When you
  reveal a nonland card this way, Calibrated Blast deals damage equal to that card's mana value
  to any target."): theirs 0.5073 / 0.5103 / 0.5528 to 0.7247 / 0.7291 / 0.7897, yours 0.5544 /
  0.5577 / 0.6041 to 0.7920 / 0.7968 / 0.8631. Already in every removal row; no wipe row.
- card draw: Rewrite History ("When the fourth plan counter is put on this enchantment,
  sacrifice it. When you do, return up to two target instant and/or sorcery cards from your
  graveyard to your hand.") 1.0715 / 1.1108 / 1.1559 to 1.5307 / 1.5868 / 1.6513; U.S.S.
  Farragut, Bold Explorer ("At the beginning of the next end step, put it on the bottom of your
  library. When you do, draw a card.") 0.3659 / 0.4596 / 0.5224 to 0.5228 / 0.6566 / 0.7462; The
  Last Ronin ("II — Mill four cards. When you do, return target creature card from your
  graveyard to your hand.") 0.2894 / 0.3798 / 0.4578 to 0.4134 / 0.5426 / 0.6540; Glissa's
  Retriever ("Corrupted — When this creature dies, exile it. When you do, return up to X target
  cards from your graveyard to your hand, where X is the number of opponents who have three or
  more poison counters.") 0.1754 / 0.1933 / 0.3105 to 0.2506 / 0.2761 / 0.4436.

The hand values are each card's number before, an intermediate (its uses, timing and amount
the number's own, unchanged by the slice), divided by 0.70: the slice changes the condition
alone. Link facts moved on eleven cards: the five, and the planeswalker- or battle-damage leave
links of six L4 cards the row did not reach (it read only an instruction's own link): Caldera
Breaker, Minsc & Boo, Timeless Heroes, The Royal Scions, Windmill Slam, Yotia Declares War and
Vhal, Scholar of Elements, `conditional` off and the count-once word "a condition" gone, no
number (a link that damages a player, planeswalker or battle removes no creature). No row
crossing, no lane. DEATH L48 turns one card more (49 to 50 on the bulk, a separate commit):
Craig Boone, Novac Guard's "Whenever you attack with two or more creatures, put two quest
counters on Craig Boone. When you do, ..." reads no condition from its "when you do" now, so
the trigger's event qualifier, which L48 reads as an intervening "if" (the owner's ruling on an
event's qualifier keeps the condition value), is its one condition; its number is unchanged.

### C13: an optional trigger is no count-once reason (stopped: no row deleted)

**The ruling.** "A ruling reaches every case that shares its reason. (...) three rulings of
2026-12-02 had each been built on one sentence shape and left its twin (...; "you may" no
condition, yet an optional trigger a count-once reason)." (the amendment "a ruling reaches its
reason ...", 2026-12-03).

**Measured, then stopped** (the slice's rows deleted in an uncommitted tree, dumped with the
kit: `table-c4/wip13/`, `verdict-wip13-vs-C5.txt`, `facts-wip13-vs-C5.txt`, `c13-movers.txt`;
the patch `table-c4/c13-wip.patch`). Deleting DRAW L2 with L10, L10c and L45 moves 58 cards'
card-draw numbers, all up, nothing else (no lane, no removal, mana or token number; link facts
on 574 cards: `optional` on 443, the word on 228; the mana family's L10 and L45 untouched). The
ten largest, limited / Brawl / Commander: Peace in Our Time 0.6544 / 0.7436 / 0.7923 to 2.1216 /
2.7296 / 3.2371; Oath of Ghouls and Elfhame Sanctuary 0.5916 / 0.6069 / 0.6355 to 2.2177 /
2.5673 / 2.9805; Mirri's Guile 0.4211 / 0.4694 / 0.4859 to 1.5933 / 2.1217 / 2.4055; Endless
Horizons 0.4846 / 0.5361 / 0.5928 to 1.4944 / 1.9860 / 2.4448; Oblivious Bookworm 0.8277 /
0.8582 / 0.8730 to 2.6323 / 3.0790 / 2.7022; The Second Doctor 0.7491 / 0.8011 / 0.8390 to 1.8290
/ 2.5889 / 2.4489; Shadrix Silverquill 0.6933 / 0.7598 / 0.8169 to 1.5329 / 2.3299 / 2.2907;
Bringer of the Blue Dawn 0.6112 / 0.8700 / 1.0120 to 1.3871 / 2.3624 / 2.4808; Party Thrasher and
Academy Loremaster 0.5625 / 0.6536 / 0.6096 to 1.8420 / 2.2208 / 1.8292. On every mover the
word was the link's only count-once word (each moved link carries none after it).

**Why it stopped.** On eight movers the once-a-game reading the word gave had masked a reading
the text does not support, and the word's row cannot be split to keep them: a `words` row's
predicate sees only the finished link (`draws._number_words`), which carries none of the
structures below (by the brief's stop rule: more than the slice's rows).

- A trigger's "you may" that gives something up, read as free on the instruction after the
  sentence that waits on it (the brief's check on costs): Party Thrasher ("you may discard a
  card. If you do, exile the top two cards of your library, then choose one of them. You may
  play that card this turn."), Ardent Dustspeaker ("you may put an instant or sorcery card from
  your graveyard on the bottom of your library. If you do, exile the top two cards of your
  library. You may play those cards this turn."), Redcap Gutter-Dweller ("you may sacrifice
  another creature. If you do, put a +1/+1 counter on this creature and exile the top card of
  your library. You may play that card this turn.": no creature counted, `sacrifices` 0) and
  Neera, Wild Mage ("you may put it on the bottom of its owner's library. If you do, reveal
  ..."): each play link waits on nothing in the record and gives up nothing.
- What the option gives up after it: Elfhame Sanctuary ("you may search your library for a
  basic land card, reveal that card, put it into your hand, then shuffle. If you do, you skip
  your draw step this turn.": the skipped draw not read, so a card a turn for free) and
  Oblivious Bookworm ("you may draw a card. If you do, discard a card unless a permanent entered
  the battlefield face down under your control this turn or you turned a permanent face up this
  turn.": the discard, under its "unless", not read).
- A use that removes its card, repeated: Lim-Dûl's Paladin ("At the beginning of your upkeep,
  you may discard a card. If you don't, sacrifice this creature and draw a card."), its draw,
  which happens only with the card's own sacrifice, read every upkeep (the reads that count such
  an instruction once, `reads.removes_its_card` and `reads.with_its_removal`, do not reach it).
- A condition the record does not hold: Oath of Ghouls ("that player chooses target player whose
  graveyard has fewer creature cards in it than their graveyard does and is their opponent. The
  first player may return a creature card from their graveyard to their hand."), a target only
  some games hold (CR 603.3d), the gap MANA L7f stands for on Oath of Lieges; with the condition
  read, the ruling on the count-once ceiling would keep it near once.

What it needs: either the word row's predicate given the link's record and unit (so a split L2b
keeps the word on those shapes, read as main reads them), or the four readings fixed first (the
record reading an option's give-up on the later sentences it gates; a skipped draw step as a
card taken; a removal in one arm counted once; a player target's comparison as a condition).
The other fifty movers were taken to read as their texts say (the review found more among them that do not: below): a free "you may" repeating at its trigger's rate,
a loot's discard taken, Sylvan Library's put-back taken, a "you may" whose downside is no card
(Peace in Our Time's "If they do, they can't attack this turn", Academy Loremaster's "spells
they cast this turn cost {2} more"). The tables stay as C5 left them.

### The part against main

A simplify pass (`edbc4e4e`) merged DEATH L4x's two predicates into one and fixed stale row
names in two docstrings; no value or fact moves. The full dump of `edbc4e4e` against main's
baseline (`table-c4/verdict-final-vs-main.txt`): numbers move on six cards, C3's and C5's
(card draw: Shakedown Heavy down; Rewrite History, U.S.S. Farragut, Bold Explorer, The Last
Ronin, Glissa's Retriever up; removal: Calibrated Blast up on both sides); no row crossing; link
facts on 26 cards; no lane; no loose link; every table row's recount equal to its stated count.
The need pages (`needtop-commander.txt`, `needtop-brawl.txt`): on the Commander board 278 pages
change in order and values, none in its top 10 or top 25 (the deaths and leaves pages, Calibrated
Blast rising from about rank 3,500 to 2,200 on "the commander dying"); on the Historic Brawl
board none. CI's checks and the standing checks pass (`ci-final.txt`,
`standing-checks-edbc4e4e.txt`). The tables, counted from the code: DRAW 19 rows (twelve
blocked), MANA 14 (ten blocked), DEATH 23 (eighteen blocked), USES 2 (one blocked).

### What the review left

`~/mtg/tuner-work/cause-graph/drafts/review-table-c4.md`: merge after text fixes; no code or
number to change. Exactly the six named cards' numbers moved; link facts on 26 cards (15 by
C3, 11 by C5, none by the simplify pass); the reviewer's hand values from the boards' inputs
equal the code's (Shakedown Heavy 0.4162 on Commander, 0.4377 on Brawl; Calibrated Blast
theirs 0.86307 x 0.915 = 0.7897 and 0.79678 x 0.915 = 0.7291; The Last Ronin 0.6540 / 0.5426;
U.S.S. Farragut 0.7462 / 0.6566); the two kept rows are right (DRAW L25d: on the deciding
player's own share the "may" is that player's option, and no number reads that share; DRAW
L43b: deleting it would read Zur's Weirding's other-player option twice, 0.166 against
0.2377). Left for later slices:

- **C13 needs more than the eight cards named.** Several of the other fifty repeat a return
  of a target card from the graveyard and would read as finding one every time (Wort,
  Boggart Auntie's "you may return target Goblin card from your graveyard to your hand";
  Ravos, Soultender; Krile Baldesion; Necromantic Thirst; Emeria Shepherd; Treasury Thrull;
  Sword of Light and Shadow), and others a search for a card type read as always finding
  one (Ratcatcher, Tempest Hawk, Remembrance): Oath of Ghouls's gap. A trigger with no legal
  target is removed from the stack (CR 603.3d), so a repeating return needs a graveyard
  supply and a repeating search a library one before the count-once word can go.
- **C5 also reaches a "when you do" whose instruction needs something given up**: Tip the
  Scales ("Sacrifice a creature. When you do, all creatures get -X/-X until end of turn,
  ..."; its ruling: "You must sacrifice exactly one creature if you control one at that
  time. Doing so causes a 'reflexive' ability to trigger."), Minsc & Boo, Timeless Heroes's
  -2, Yannik, Scavenging Sentinel ("exile another creature you control until Yannik leaves
  the battlefield. When you do, ..."), Cemetery Desecrator, Nyssa of Traken. Main's DEATH L4
  already read their death links with no condition, so only Minsc & Boo's planeswalker and
  battle damage links' facts move and no number does; their links count no creature given
  up. It is the cost ruling's case ("Do X. If you do, Y" with X mandatory: a cost priced by
  its supply) under "when you do": for the slice on costs. "Any number" read as mandatory
  (Yotia Declares War) also fits Nihiloor, Teferi Akosa of Zhalfir's -3, Nyssa of Traken and
  Jalira's Show.
- **"The waited-on instruction is the controller's own" holds on today's cards, not in the
  code.** `terms.reflexive_on_mandatory` checks the relation and the wait only; no card of
  the bulk has a "When they do" or "When that player does", and no reached record's
  instruction is another player's. A card that printed one would be read as the
  controller's until the view asks whose instruction it waits on.
