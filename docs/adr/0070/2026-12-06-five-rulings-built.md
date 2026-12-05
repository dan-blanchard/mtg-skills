## Amendment, 2026-12-06: five rulings built: escape, the active player's decision, a card's own exit, a label's never-outcome, a shuffled card

Five of the owner's rulings of 2026-12-06 (the rulings digest, G61 to G71), each built as one
commit with its own measurement and proof. Proofs and scripts:
`~/mtg/tuner-work/cause-graph/impact/rulings-g61-g71/` (one folder a dump, named by its
commit; each `verdict-<sha>-vs-<sha>.txt` against the commit before; `probe/` the
measurement scripts and censuses, `rules.txt` the rules looked up). The items are cited by
their rulings, not by commit. G62 (an "if you do" after the controller's own free "you may")
is a later slice's.

**The rulings** (quoted from the digest; the owner's words in quotation marks):

- G71 (2026-12-06): "Sacrifice it unless it escaped" is never met on the counted cast, "Never,
  like mayhem". CR 702.138a: "Escape [cost]" means "You may cast this card from your graveyard
  by paying [cost] rather than paying its mana cost."
- G61: a decision that falls to each turn's active player is the controller's own on the
  controller's own turn (by picker). CR 102.1: "The active player is the player whose turn it
  is."
- G67: a card that leaves when another player declines stops there, "Ends when an opponent
  declines".
- G64: a row's label follows the either/or rulings where they read an outcome as never
  happening; with the coordinator's correction (Coercive Portal leaves the removal row on every
  board), confirmed: "Yes, it stands".
- G63: a card shuffled from the hand as a cost is priced like a discard, from the spare cards
  the player holds.
- G75 (the coordinator's, under the owner's delegation): G71's reason reaches every number of
  a card that is sacrificed as it enters on the counted cast (Uro's mana reads its land once).
- G76 (the same): "For a row's label, a vote's arm is "never" only where the outcome the
  rulings read does not remove."

### 1. What each item measured, built and moved

Every mover on the whole bulk (35,454 cards), main 413fd526 to the last code commit, limited /
Brawl / Commander; each item's verdict against the commit before names exactly its own
movers.

**G71, escape** (`reads._VARIANT_CAST_ZONES` gains `Escape`; phase's `CastViaEscape`, "escapes
with" (CR 702.138c, 702.138d), read as that variant, `reads._VARIANT_TAGS`; the new shared
read `reads.leaves_as_it_enters`, read by `reads.unit_repeats`). The census (the verification
of S8's fix round): three cards carry `CastVariantPaid` `Escape`, eleven `CastViaEscape`. On
the cast from the hand the titan is sacrificed as it enters (its enters trigger removes it,
under no "may", no player's "unless", no exclusive outcome and no condition the counted cast
leaves open), so its stay ends there and its "enters or attacks" trigger goes off once, in
every family. Link facts move on the three titans (`conditional` of the sacrifice,
`repeatable` of the trigger's links); the eleven "escapes with" cards move nothing.

| card | value | main | built | hand |
|---|---|---|---|---|
| Phlage, Titan of Fire's Fury | theirs | 0.885 / 0.824 / 1.202 | 0.697 / 0.718 / 0.758 | cast share of a 3-drop creature (0.8372, 0.8760, 0.9013) x one timed 3 damage (0.8327, 0.8191, 0.8409) |
| Phlage | yours | 1.906 / 2.237 / 2.026 | 1.612 / 1.664 / 1.656 | the card itself once, plus the 3 damage once |
| Uro, Titan of Nature's Wrath | mana | 0.650 / 0.866 / 0.822 | 0.666 / 0.757 / 0.766 | one land from the hand the turn it arrives: arrival x reach x a spare land in hand that turn x 2 turns of one mana |

Kroxa's numbers do not move: its only counted link is its own sacrifice, read whole on your
side whatever its condition (`impact.per_use` returns before `_chance` for `whose == "self"`),
and its trigger feeds no number. Uro's removal number and cards gained do not move; Uro's
mana does, by
G75 (the coordinator's ruling: G71's reason reaches every number of a card sacrificed as it
enters; the verification's "does not move" was about Uro's removal number). Uro's mana goes UP
on limited and down on the other two because main's repeating reading spread its uses over
every turn it is out, the arrival turn included, at the board's stated event rate, 0.5 a turn
(`Board.event_rate`; 1.136, 1.496, 1.361 uses), reading only 0.123, 0.144, 0.137 of a use on
own turn 3, where a land played early is worth most (1.419 on that turn against 0.671 two
turns on, as the spare land in hand runs out); the once reading puts a whole use on the turn
it arrives (0.256, 0.245, 0.208 on own turn 3, 0.837, 0.876, 0.901 in all),
which outweighs the lost attacks on limited, where a 3-drop creature's stay is short, and not
on Brawl and Commander, where its longer stay gave more attacks. Uro's cards gained (0.856 on
Commander) does not move because its draw link was counted once already: the conservative
rule held it back for its event ("no measured rate for its event", plan E35 R6), so main read
one draw at the cast share, 0.95 x 0.9013, the reading the stay now gives. No row answer
moves.

**G61, Fraying Line** ("At the beginning of each player's upkeep, that player may pay {2}. If
they do, they put a rope counter on a creature they control. Otherwise, exile this artifact
and each creature without a rope counter on it, then remove all rope counters from all
creatures."). The shape on the bulk: one card (row DEATH L5c's). The "otherwise" takes the
artifact with it (`reads.with_its_removal`), so it comes once a copy, by the controller's free
decline at their first upkeep after it arrives at the latest, earlier where an opponent
declines; the record holds the "if" never met on the use counted (`terms._Builder.
_declined_once`, the outcome's `held` `False`), the "otherwise" whole. The number reads it with
its existing pieces: a one-shot (the use removes its card, so it does not repeat), counted in
the games the card is cast (a 4-mana artifact's arrival: 0.6888, 0.7828, 0.8340; a trigger at
a step of every player's turn reads no passed step of the controller's own), with no stay of
its own past that; per use, every creature on a side without a counter (the board's stated
share 0.8, `Board.with_counter`).

| value | main (0.70 of it, row L5c) | built | per use |
|---|---|---|---|
| theirs | 0.621 / 0.596 / 2.298 | 0.887 / 0.852 / 3.283 | 1.288 / 1.088 / 3.936 |
| yours | 0.810 / 0.842 / 1.275 | 1.157 / 1.202 / 1.822 | 1.680 / 1.536 / 2.184 |

The earlier review's "about 3.9 a use" is the per-use figure. It stays in every wipe row (a
use 1.288 and 1.088 against 0.75, 3.936 against 2). The rope counter the card puts on a
creature of yours as it enters is not read: the "without a rope counter" narrowing reads the
board's stated share on both sides, so your side does not lose one fewer (the backlog): read
(your creatures less the chance you had one), your side would be about 0.885 / 1.035 / 1.673
against the built 1.157 / 1.202 / 1.822 (the review's finding 4). Row
DEATH L5c is deleted; no other card has the shape, and a repeating "otherwise" of it (read
yours whole, theirs at the rest of the value, by G61) is on none.

**G67, Pillar Tombs of Aku** ("At the beginning of each player's upkeep, that player may
sacrifice a creature of their choice. If that player doesn't, they lose 5 life and you
sacrifice this enchantment."). Built as a read of the card's own stay, shared:
`reads.ends_on_another_decline` (a punisher sacrifice on a trigger at a step of every player's
turn whose decline removes the card itself) and `impact.own_stay`, the board the card's own
links are read on, every stay it holds kept `Board.conditional ** Board.opponents` a round
(`impact.kept_a_round`): each opponent's step their choice at the one value, their decline the
card's end; your own steps your own option (G61, G58), never your exit. The shape on the bulk:
one card (row DEATH L17b's). Your side: your upkeeps after each copy arrives, by reach and
stay, 1.5731 / 2.0905 / 2.5735, each K rounds on kept 0.70 to the power of the opponents, K
times (0.343 a round on Commander): 0.6858 / 0.8319 / 0.2953 upkeeps, times the chance you
have a creature: 0.6533 / 0.6142 / 0.2675 (the review's hand values), from main's 0.3929 /
0.3279 / 0.4226 (row L17b, the one condition value). By its text the card also ends on your
own upkeep with no creature (you cannot sacrifice, so you "don't"): read that way your side
would be at most 0.626 / 0.478 / 0.258; the build keeps the values the owner's ruling G67
quotes (the review's finding 5). The opponents' side is counted once (the count-once word "an
opponent's choice" under the ceiling, and G65, which names this card), though the text alone
would let it repeat at each opposing upkeep until a decline; on its first opposing upkeep,
which no decline comes before: unchanged, 0.338 / 0.274 / 0.344; by G65 the "any" side adds the two (0.991 /
0.888 / 0.611). No row answer moves (Commander's removal row stays out). Row DEATH L17b is
deleted.

**G64, Coercive Portal**. One shared test, `outcomes.never` (a vote's outcome other than the one
its controller forces: against one opponent their own vote and the tie rule, against more
none, R13's smaller outcome), read by the shared weighing (`outcomes._group`, where it picks
the forced arm) and by the rows' labels (`labels.takes_another_permanent` on a board, and the
sweep label's noncreature path), and, in a follow-up commit, by the removal row's floor in
events (`roles.removals_a_game`, which counted a noncreature removal as one removal a game by
the label with no board). A coin flip's, a die's, a random mode's and a label the controller
gives happen. The census (every noncreature removal or sweep link in an outcome, the kit's
facts on main): Coercive Portal is the only one in a vote. It leaves the removal row on every
board (limited, Brawl, Commander); no number, link fact or lane moves. The floor in events
(`probe/events.py`, the 1,461 cards with the noncreature label, each board): Coercive Portal
alone, 1.0 to 0.0 removals a game on every board; the interaction row's `events` for a deck
holding it do not move (its roles since G64 hold no removal role, card draw alone, and the row
reads removals a game only for those: a deck of it and Murder reads 0.3 / 0.2 / 0.1 events
before and after, `probe/events_row.py`). G76 (a second follow-up commit): `outcomes.never`
takes the arms of the vote's group holding a link of the same reading; where the controller
forces no outcome, none is never if every arm holds one (whichever comes removes), and the
labels pass the card's links of the label. No card on the bulk has the shape: the dump moves
nothing; a machinery test on fictional links pins it.

**G63, Lat-Nam's Legacy** ("Shuffle a card from your hand into your library. If you do, draw two
cards at the beginning of the next turn's upkeep."). phase writes the move and the shuffle that
completes it as two instructions; the "if you do" now asks about the move
(`terms._completes_a_move`, CR 701.24a), and a move of any one card of yours from your hand
into your library is a discard's payment (`supplies.from_hand_to_library`, read by
`terms._what` and `supplies.cost_spend`): a mandatory payment the board measures
(`terms.paid_mandatory`), no condition, the supply carried on the link. The census (every "if
you do" on an instruction from a hand, `probe/shuffle_census*.txt`): Lat-Nam's Legacy alone; the
wheels that shuffle a whole hand (Step Between Worlds, Turtles in Time) are each player's
option, not a card of yours given up. No number moves: 1.486 / 1.545 / 1.648, two cards at
the delivered share 0.95 times a 2-mana instant's cast share (0.7823, 0.8131, 0.8672). Row
DRAW L64 is deleted: it turned only the link's `spends`, () to (("discard", 1),), the ruling's
reading. DEATH L64's `blocked_by` loses Lat-Nam's part (its free-option cards wait on G62, its
Winter's Chill on a record fix).

### 2. What the whole of it moved

The kit's full dump of the last code commit, e82d5d76 (the G64 floor's 9abc41be and G76's
e82d5d76 after the five items; each moves nothing in the dump against the commit before, and
the dump of e82d5d76 equals 70233054's need pages byte for byte), against main's baseline
(`verdict-e82d5d76-vs-main.txt`): numbers move on five cards (the opponents' side 2: Fraying
Line, Phlage, Titan of Fire's Fury; your side 3: those and Pillar Tombs of Aku; mana 1: Uro,
Titan of Nature's Wrath), the removal row on one (Coercive Portal, every board), the wipe row
on none; link facts on five (death 3, draw 2, leave 4, mana 1: the three titans, Fraying Line,
Lat-Nam's Legacy); lanes 0; the table scan 43 rows, all ok. Each item's verdict against the
commit before names exactly its own movers (`verdict-<sha>-vs-<sha>.txt`). Need pages
(`topn-commander.txt`, `topn-brawl.txt`, `ranks-brawl.txt`): on Commander 311 of 505 pages
change their order somewhere and none its top 10 or top 25; on Historic Brawl 167 of 344
change order, 26 their top 10 (all "creatures that dies": Phlage leaves, Summon: Bahamut and
Daemogoth Woe-Eater enter 11 each, Chandra, Flamecaller 4) and 88 their top 25 (Phlage leaves
77; Marauding Raptor enters 60 "the commander dying" pages, Mortarpod 10, Skophos
Maze-Warden 3, Nahiri's Resolve 2). The three most changed pages are that one "creatures that
dies" page under different commanders: Phlage at rank 7 (2.237) leaves and ranks 8 to 13 move
up one (Dreamshaper Shaman 2.155, Ziatora, the Incinerator 2.155, Greed's Gambit 2.070,
Daemogoth Woe-Eater 1.882, Redcap Gutter-Dweller 1.882, Chaos Balor 1.864). CI's every step
passes on e82d5d76 (`ci-e82d5d76.log`: ruff, the format check, `uvx ty check src/` clean,
every suite under an empty HOME and cache, mtg-utils 14,402 passed); the standing checks PASS
(`standing-checks-e82d5d76.txt`: a/b PASS 40, KNOWN FAIL 0, FAIL 0; c PASS), their output
files moved into the proof folder (70233054's too). The docs commits change `legacy.py`'s
docstring alone in the source. The tables as the code has them: DRAW 13 rows (seven blocked),
MANA 9 (seven blocked), DEATH 19 (sixteen blocked), USES 2 (one blocked).

### 3. Left, and questions

- **Fraying Line's rope counter**: its "without a rope counter" narrowing reads the board's
  stated share on both sides, not the counter it puts on a creature of yours as it enters (your
  side about 0.885 / 1.035 / 1.673 read so, against 1.157 / 1.202 / 1.822).
- **The stay read** (`impact.own_stay`) scales every stay the board holds, a made token's
  included, and only the removal number reads it; Pillar Tombs of Aku has no other number.
  `reads.leaves_as_it_enters` repeats part of `reads.removes_its_card`'s walk, read for the
  counted cast (the review's notes; the backlog).

### 4. What the review left

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-rulings-g61-g71.md`:
merge after text fixes, its hand values matching to four places) asked one test-only pin,
made (Phlage, Titan of Fire's Fury's your side, 1.612 / 1.664 / 1.656, which orders the 26
Historic Brawl top-10 pages: `test_a_titan_cast_from_the_hand_on_your_side`), and the text
above (Uro's spread at the board's stated event rate, Kroxa, Fraying Line's rope counter,
Pillar Tombs of Aku's own upkeep and its opponents' side). On the backlog:

- **Pharika's Spawn** (moves rows when fixed): "This creature escapes with two +1/+1 counters
  on it. When it enters this way, each opponent sacrifices a non-Gorgon creature of their
  choice." phase types no escape condition on its trigger, so its edict is counted on the cast
  from the hand (1.923 of the opponents' creatures on Commander, in every removal and wipe
  row), where by CR 702.138c ("An ability that reads "[This permanent] escapes with [one or
  more of a kind of counter]" means "If this permanent escaped, it enters with [those
  counters]" That ability may have a triggered ability linked to it that triggers "When it
  enters this way."") and G71's reason it reads 0 on the counted cast.
- **`reads.leaves_as_it_enters`** is true on three cards it should not be (no number moves):
  Stangg (its sacrifice is a delayed trigger's, "when that token leaves the battlefield"),
  Treacherous Pit-Dweller ("When this creature enters from a graveyard", which the counted
  cast never meets) and Sleeper Agent (a gain of control, not a leaving).
- **G75 departs from G71's own sentence** "Kroxa's and Uro's numbers do not move either way":
  that sentence was about the removal number; Uro's mana moves 0.822 to 0.766 on Commander and
  0.650 to 0.666 on limited. The owner has been told.
