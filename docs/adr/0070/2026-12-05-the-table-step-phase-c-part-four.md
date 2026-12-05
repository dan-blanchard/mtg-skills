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
