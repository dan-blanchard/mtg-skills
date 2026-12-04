## Amendment, 2026-11-28: the impact number

**The number.** `links/impact.py` turns a link's facts into a count: the creatures a card is
expected to make leave the battlefield over a game. It is how many times the link goes off
(`uses`: once for a one-shot; each of your turns the card is out for a step trigger, a
static or a free ability; less often for an ability that asks mana, an attack or another
event) times how many creatures one use takes (`per_use`: every creature the route is big
enough for when it reaches all; up to its number from each player a sacrifice asks; one
creature when one it can take is there). A link that reaches all takes what is there the
first time and what arrived since each time after; no link takes more creatures than are
ever there; a card takes itself once. No order is stated anywhere (Dan's decision: the
order "should fall out mathematically" from "the number of things dying due to the same
card").

**The inputs** are a `Board`, each number measured once and saying where, or marked as
stated. Limited's are measured from 17Lands' public replay data for six Premier Draft sets
(4,914,092 games): the share of games that last at least N of your own turns (9.2 on
average), each side's creatures over all turns, creatures cast per turn, the toughness of
the creatures on the battlefield. Commander's game length is measured from 1,339
four-player engine games between printed precons (10.5 of your own turns); its boards are
limited's later turns, scaled, until measured ones replace them. A one-shot goes off in
the share of games that reach the turn it can be cast, and a repeatable link counts each
later turn by the share of games that reach it. Measured per cast on the cards it applies
to: a kill of no fixed size (X damage, a power's worth, a fight) is big enough 0.97 of
the time (`impact/constants.txt`; 0.95 until 2026-11-29), and a modal spell removes as often as the number says with no share for its
other modes. Stated and unmeasured: how often a condition holds or a player declines
(0.5), an ability gets half your mana, an event trigger goes off every other turn.

**New link facts it reads**: the fixed number of a damage or toughness route and how many
permanents a sacrifice asks of each player (`amount`), the mana an activated ability asks
each use (`mana`), whether every player a sacrifice names makes it (`each_player`),
whether the ability states a condition (`conditional`). A card that makes creature tokens counts the bodies it makes
(`links/bodies.py`), each one more creature of yours that can die.

**Checked against two measured truths the tuner never reads** (result files in
`~/mtg/tuner-work/cause-graph/impact/`, written up in `e15-impact-number.md`):

- *Measured events.* On the turns a player cast exactly one card, the opposing creatures
  that left the battlefield outside combat. For the cards with a link that goes off at
  cast, the number orders them at 0.77 on Foundations (20 cards; Day of Judgment 3.43
  against 3.24 measured, single removal 0.9 against 0.82 to 0.98) and at 0.34 pooled over
  the five other sets (96 cards), which it was not built on. Today's blend of job read,
  play-rate and card quality orders the same cards at 0.05 and -0.09. Set by set the
  number wins on four, and loses on Tarkir: Dragonstorm (0.04 against 0.43) to a
  two-faced card, a narrow filter and a reflexive trigger its facts do not carry yet.
  With stated discounts for modal spells and fights the pooled figure was 0.47; measuring
  those constants removed the discounts, and single removal spells now sit within a
  hundredth of each other, as their measured counts nearly do. (Corrected 2026-11-30: E15's
  per-cast rule kept a cast only on a turn with no ability at all, so it dropped every cast
  whose own enters or reflexive trigger went off. Counted again with the card's own abilities
  allowed, the number orders the cards at 0.72 on Foundations (25 cards) and 0.49 over the
  five other sets, today's blend at 0.01 and -0.09: `impact/kills_per_cast_v2.py`,
  `e15_recheck.py`, `e15-recheck.txt`; the last amendment.)
- *Win rates.* Within the removal cards of the six sets (245 cards), against each card's
  measured result (win rate with the card seen minus with it unseen): the number orders
  them at +0.20, today's blend at +0.21, play-rate alone at +0.34.

So the number counts events and is no better than the blend as a measure of how good a
card is.

**Where it leads** (Dan's decisions, 2026-11-28, third grilling). Only on the pages that
ask "how many of this event": a commander's death, sacrifice and leaves needs
(`Need.impact`). There the page is one list in the number's exact order, play-rate only
between equals, with no weak list apart and no 10% broad line. Today's blend keeps
ordering the template jobs. A blink "should count for abilities that are triggered on
permanents leaving the battlefield, and for things that trigger on things entering",
and is no removal: a "leaves the battlefield" trigger (`deaths.unit_leave_waits`, CR
603.6c) is fed by every leave link of a matching type, blinks included; enters triggers
wait for their own family. What a deck is counted as having toward a need, and what a
cut that supplies it is upgraded from, stay the repeatable suppliers.

**The removal row** (the same decisions). In a format with a measured board
(`Format.board`: Commander for now) the interaction row counts a card when it is removal
by the strict label and the number says it is more likely than not to take a permanent
(`labels.removes_for_a_row`, a line of 0.5). Removal of a permanent that is no creature
counts by the label alone until boards of other permanents are measured; counterspells
and Pacifism-style Auras stay on their hand-written lanes; today's blend orders the job;
Against today's role in Commander both count 5,690 cards, today's alone 230 and the
label's alone 467 (255 of them land and other noncreature removal), each with its
reason in `~/mtg/tuner-work/cause-graph/families/row-differences.md`. Other formats keep the lanes'
answer until they have a board of their own: on limited's, 819 of today's cards fall
under the line.

**A commander's statics change the board.** `impact.board_under` reads the board a
card's own statics leave opposing creatures on (a base toughness set to a number, a
fixed -N), and a commander with such a static gets a need for the cards that kill more
on that board than on the plain one, ordered by how many more. Under Maha, Its Feathers
Night a -1/-1 to each creature every turn gains about thirteen kills a game, a one-shot
one about five, and a destroy or a board wipe nothing: Dan's example, with no card and
no order stated.

**Competitive Brawl.** With no role rows and no filler there, an add that needs a slot
takes the place of the card the fewest of the commander's ladder lists run (Dan's
decision, for now; later the card with the least impact for its role). By the Brawl
yardstick the swaps' mean worth with the lists read goes from -0.27 ± 0.37 points to
+0.43 ± 0.43 (a random swap -0.17).

**How narrow a filter is.** A link says what else its target has to be
(`DeathLink.narrowed`: "NotColor:Black", "WithKeyword:Flying", "Cmc:LE:3", "Token",
"Tapped", "Subtype:Goblin"), and `Board.names` turns that into the share of creatures on
the battlefield it names, measured on the six sets (a token 0.18, one colour 0.22, a flyer
0.15, the mana value and power tables; `~/mtg/tuner-work/cause-graph/impact/narrowing_shares.py`
and its `narrowing-shares.txt`, saved 2026-11-29) or stated (one creature type 0.05, any
other narrowing 0.5; a combat or tapped state was a stated 0.3 until E20 measured the combat
shares, in the last amendment). In Commander "Destroy all Goblins"
counts 0.25 creatures a game where "destroy all creatures" counts 4.9. The events check cannot test this, since
it counts removals per cast and a narrow spell is cast when its target is there.

**The board-wipe row** (Dan's line, 2026-11-28). On a measured board it counts a sweep
by the strict label (`labels.sweeps`: a removal link that reaches every permanent its
filter names, or makes each player it names sacrifice) where one use is expected to take
at least two of the opponents' creatures (`sweeps_for_a_row`); a sweep of permanents
that are no creatures counts by the label alone. A wipe, a one-sided wipe and "each
opponent sacrifices a creature" count; flyers only and one creature type do not. An
overloaded spell has a second link that reaches all (CR 702.96a). Against today's row in
Commander both count 708 cards, today's alone 152, the label's alone 223 (the
each-opponent edicts, and sweeps of lands and other noncreature permanents).

**Lands count toward neither row** (Dan's decision, 2026-11-28). Land destruction is
removal by the label, and a "destroy all lands" is a sweep, but a link that takes lands
and nothing else counts toward no template row (`labels._lands_only`): a deck's removal
and board-wipe counts are not met by taking lands. A named condition on a fact, applied
only where the count is made.

**Measured against the guides** (reported, never a gate), N49 against N44, guide adds
and plan line: the 25, 121 and 508 to 119 and 518; the held-out twenty, 106 and 418 to 111
and 418; the fresh ten, 49 and 173 to 53 and 172. By step: the impact-ordered pages and
leave triggers moved three decks (N46); the removal row moved the most decks and came out
level (N47); narrowness moved little (N48); the board-wipe row added four guide adds on
the held-out set and three on the fresh one (N49). `~/mtg/tuner-work/w-2026-11-27/RUNS.md`
has each run.

**Still to come, in the order Dan set** (the next amendment has the boards): the lanes as
labels with their hand code deleted, mana (its census is
`~/mtg/tuner-work/cause-graph/families/mana-census.md`).
