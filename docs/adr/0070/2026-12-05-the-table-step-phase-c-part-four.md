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
