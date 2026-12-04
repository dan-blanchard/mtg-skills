# Card fit is derived from causes and waits, one event family at a time

A lane says "these cards do X" and a serve table says "this lane wants cards from that
set". Both are hand-written per key (393 served keys, 305 lane functions), and 75 of
182 recent fixes moved a card across one of those boundaries. The commander-need read
(ADR-0061) derives what a commander waits for and hand-wrote what supplies it, for
about 20 of phase's 115 trigger kinds. A commander that waits for a creature dying was
fed `sacrifice_outlets`, `edict_makers` and the token makers, whoever's creature it
watched: Toxrill, the Corrosive, which watches creatures you don't control, was offered
your own sacrifice outlets and tokens.

The 2026-11-27 exploration (`docs/plans/cause-graph-exploration-2026-11-27.md`) built
the supply side for one family, "a creature dies", from the trees: a table of rules
steps and phase effect names, no card names. It reached about 97% of the lanes' true
members, and what it added were rules-true links the lanes had dropped as relevance
calls.

**Decision** (Dan, grilled 2026-11-28):

1. **A card's fit with another card is a link.** One card's instruction causes an
   event another card's trigger waits for. Links are read from the trees by shared
   reads and a table of rules steps, each row one rule checked with `rules-lookup`.
   `mtg_utils/_analysis/links/` holds them, one module per event family.
2. **A link carries facts, never a verdict**: the route and its rule, certain or
   needing a big enough number, whose object, one or all, cost or effect, how it is
   delivered, repeatable. No card is ruled in or out of a family. Phase's effect
   vocabulary is closed, so a family's tables are gated on it: every effect is a route,
   is known to make the event by a route not yet read, or is known not to. A new phase
   effect fails the test until someone classifies it.
3. **Relevance is a condition on facts.** Where a consumer needs fewer cards than the
   family holds, it says so as a condition on a link's facts ("repeatable", "certain"),
   never as a card name. Dan's past rulings on a lane become such conditions when the
   lane moves; one that will not fit goes back to him.
4. **The end state is lanes as labels.** Membership moves to links one family at a
   time. A lane's name stays, as a label computed from link facts, and its hand-written
   code is deleted in the commit that moves it.
5. **A family ships on correctness.** A link ships when the rules say it is true and
   every difference from what it replaces is explained. The upgrade guides' scores are
   reported with it and never block. A family stops and comes back to Dan if more than
   about 5% of its members need an exception over the definition (not a parse fault),
   or if it needs more hand-written rows than it deletes.
6. **Order among links is stated, not fitted**: a repeatable link before a one-shot
   one, a link that reaches every creature before one that reaches one, a cheaper card
   before a dearer one, with today's play-rate and card-quality blend inside a tier.

## The first family: a creature dies (CR 700.4)

`links/deaths.py`. Six routes, each ending in "is put into a graveyard from the
battlefield": destroy (CR 701.8a), sacrifice (CR 701.21a), a direct move, lethal damage
(CR 704.5g), a fight (CR 701.14a) and toughness 0 or less (CR 704.5f). The first three
are certain; the last three need a big enough number. Fifteen phase effects map to a
route; four keywords carry a sacrifice in their own rule (exploit CR 702.110a, devour
CR 702.82a, casualty CR 702.153a, bargain CR 702.166a); 22 effects can kill by a route
not read yet and are listed as such; 204 cannot. A wait is a trigger watching a death
or a sacrifice, with whose creature it watches. `feeds(link, wait)` is the one test: a
destroyed creature was not sacrificed; a creature of yours has to die for a wait that
watches yours.

**Step 1, shipped here: the commander's death need.** `commander_need` builds a "dies",
"sacrificed" or "exploited" need from the trigger's own waits:

- A card **supplies** the need when one of its links feeds the wait for certain and
  repeatably. Three conditions on facts narrow that, each the read's own line:
  a link that kills only when a number is big enough, or when another player chooses,
  is no supplier; where a creature of yours has to die, a link you would have to aim
  at your own creature is none either (a sacrifice and a link that reaches every
  creature are); and a card that kills itself for certain counts as a body that needs
  no outlet, where the wait could be watching that card (not a token-only wait, CR
  111.1; not another creature type).
- A need is named for whose creature it watches ("creatures that dies", "opponents'
  creatures dying", "the commander dying"), so a commander with two death triggers has
  two needs.
- Any other feeding link makes the card a **weak supplier** (`Need.weak`): on the
  need's page after the suppliers, counted nowhere else (not in the broad line, not in
  what the deck has, not by `satisfies`).
- The page leads with the stated order (`Need.strength`, the tuner's `_lead`).
- Bodies to kill, the token makers, are still read off their keys, and only where the
  wait watches creatures of yours and not only nontoken ones (any token, whatever its
  creature type). A card that makes the objects another card's cost
  or filter needs is a second kind of link, not built.

Step 2, not in this commit: the family's lanes (sacrifice outlets, edicts, removal,
board wipes) become labels over the links.

## Measured

- **The read against its prototype** (32,573 Commander-legal cards): the same links and
  waits on 31,485 cards. The other 1,088 fall into eight classes, and in each the
  shipped read is the rules-true one: an ability whose own cost sacrifices its card
  does not repeat (368; CR 701.21a, CR 113.6); a destroy or damage that names no
  controller can hit either side (332); who sacrifices is read per player, so "target
  opponent sacrifices" is an opponent's creature (109; CR 701.21a); a counted "-1/-1
  for each Swamp" is a toughness reduction (64); creature types come from CR 205.3m
  (78); a Saga chapter does not repeat (66; CR 715.2b); a sacrifice another player
  decides is not certain (15); an Equipment's creature is yours and an Aura's follows
  its enchant restriction (87; CR 702.6a, CR 303.4a).
- **The need against the table it replaces** (34,858 Commander-legal nonland cards):

  | commander's wait | old table | suppliers now | in both | weak now |
  |---|---|---|---|---|
  | another creature you control dies (Meren of Clan Nel Toth) | 4,774 | 4,365 | 3,936 | 3,633 |
  | a creature token dies (Grismold, the Dreadsower) | 4,774 | 3,768 | 3,560 | 3,883 |
  | a creature you don't control dies (Toxrill, the Corrosive) | 4,774 | 323 | 144 | 3,816 |
  | the commander itself dies (Kokusho, the Evening Star) | 4,774 | 725 | 656 | 3,820 |
  | an opponent sacrifices a creature (Legate Lanius, Caesar's Ace) | 4,774 | 111 | 108 | 206 |

  The old table was one set for every wait. For Meren, the 838 cards only the old table
  held: 385 feed it once and are weak now; 182 never sacrifice a creature (the lane is
  wider than this event: artifacts, lands, payoffs); 120 make only opponents sacrifice;
  31 kill only when a number is big enough or another player decides; 117 mention a
  creature sacrifice with no link, mostly cards that only reward a sacrifice, with
  about fifteen real gaps (alternative costs and back-references, each a one-shot).
  The 429 cards only the links supply: 360 sacrifice or destroy themselves by a
  trigger or a cost, the same kind of card as the self-sacrificers the old table held;
  the rest reach every creature or sacrifice a creature of yours by a trigger. No
  difference was a dispute over the definition.
- **The upgrade guides** (reported, not a gate; baseline N36, run N39): 53 of 55 precon
  tunes are identical.
  - Dance of the Elements (Ashling, the Limitless: "Whenever you sacrifice a nontoken
    Elemental") went from 6 guide adds to 10. Its page now offers the Elementals that
    sacrifice themselves (evoke, CR 702.74a): Grief, Solitude and Subtlety were won,
    with Ashling's Command, Roaming Throne and Ygra, Eater of All; Cavalier of Night
    and Rottenmouth Viper were lost.
  - Fae Dominion (Tegwyll, Duke of Splendor) went from 7 guide adds to 6 (Kindred
    Discovery lost) and its plan line from 17 to 14. Its death need used to be
    broad (over a tenth of its pool under the old table) and opened no page; the
    suppliers alone are under the line, so the page opens and takes four adds
    (Viscera Seer among them).
  - Totals: the 25, 727 swaps / 342 guide cuts / 120 guide adds (121 before), plan
    496 (499); held-out 20, 562 / 264 / 115 (111), plan 412 unchanged; the fresh ten
    unchanged.

## Amendment, 2026-11-28: the rules gate, Dan's rulings on suppliers, the engine as a check

**A gate on the rules side.** The roster gate proved every phase effect was classified. Nothing
proved the routes were every rule that puts a creature into a graveyard. `links.death_rules`
holds two saved searches of the Comprehensive Rules and a row for each of the 108 rules they
hit: the route, keyword, effect node or state-based action that reads it, why no creature
dies, or a named gap. A test checks the rows against the newest local rules file. Classifying
them found the legend rule (CR 704.5j, read off `BecomeCopy` and `CopyTokenOf`), seven
keywords whose own rules sacrifice a creature (emerge, offering, champion, decayed, blitz,
mobilize, encore), and a Saga creature's sacrifice after its last chapter (CR 704.5s): 281
new links on 254 cards. A link also records whether its route gets past indestructible (CR
702.12b) and whether only tokens it made can die.

**Dan's rulings on what a death need is offered** (they stand until a computed impact number
replaces the stated order; the findings' "second round of decisions"):

- A repeatable link supplies the need whether it always kills or needs a big enough number:
  damage, fights and toughness reduction are how creatures are often made to die, and
  toughness reduction is one of the few kills that get past indestructible. A link aimed at
  your own creature supplies it too. A one-shot link stays in the weak list. So does a copy
  that only meets the legend rule (not Dan's ruling: it kills only a legendary creature you
  chose to copy).
- The page's order: repeatable, a sure kill, no aiming, every creature, cheaper.
- The broad line is judged on the need's sure suppliers (`Need.breadth`). "Your own creature
  dies" was 13% of a two-colour pool by every supplier, so it had never led a page; its sure
  suppliers are 3 to 5%, and every death commander checked now gets its page.
- A wait keeps what else it asks of the creature (`DeathWait.narrowed`: "with a counter on
  it"). A token and a card that sacrifices itself are no body for such a wait. Found when the
  first scoring run sent token makers to The Swarmlord.

Measured against the guides (reported, never a gate), N41 against N39: the 25, guide adds 120
to 121, plan line 496 to 508 (Fae Dominion); the held-out twenty, guide adds 115 to 107, plan
line 412 to 418 (Witherbloom Pestilence -5: Dina's page now leads with bodies and outlets over
Gray Merchant of Asphodel and the one-shot sacrifices; Dance of the Elements -3); the fresh
ten unchanged at 49, plan line +3.

**The engine as a second opinion.** A probe on phase's own engine (E14 in the findings'
result files) casts a card on a fixed board and records the typed events. It sees 2,914 of
the 5,122 death-link cards it could cast, agrees on whose creature in 89% of them, and found
with no table the gaps listed in the backlog (an artifact creature under "destroy target
artifact", about 300 cards). It reports one board and not what a card can do, so it is a
check on a derived read and a way to count events, not a replacement for the read.

## Amendment, 2026-11-28: one read for "a permanent leaves the battlefield", and labels over it

**The read.** "A creature dies" is now one slice of a wider read
(`deaths.leave_links`, `card_leave_links`): every way a card's text can make a permanent
leave the battlefield. A link also says which permanent types its instruction names
(`types`), where the permanent goes (`to`: graveyard, exile, hand, library), whether it comes
back (`back`: a blink, or an exile that lasts until the card leaves) and whether it can name
a creature. The death links are exactly the leave links that put a creature into a
graveyard, on every Commander-legal card, so an exile or a bounce cannot feed a "dies"
trigger. What the wider walk added:

- Returns to hand and tucks (phase's `Bounce`, `PutAtLibraryPosition`, `PutOnTopOrBottom`).
- Damage to a planeswalker or a battle, two routes of their own (CR 120.3c + 704.5i,
  CR 120.3h + 704.5v): "any target" (CR 115.4), "target player or planeswalker".
- A subtype names its permanent type (an Equipment is an artifact, a Forest a land).
- A destroyed or sacrificed "it" the tree does not type is still a permanent (CR 701.8a,
  701.21a): a leave link of no known type, never a death link.

**What comparing it found in the death read.** Each was a fault in the slice already on
main:

- A sweep whose filter names no controller was read as hitting only your creatures, from
  the tree's default scope (Kindred Dominance).
- Damage to "that creature's controller" was read as a second way to kill a creature
  (Chandra's Outrage).
- "Treasures you control have '{T}, Sacrifice this artifact: …'" was read as the card
  sacrificing itself (Goldspan Dragon). "This" in an ability a card hands out is whatever
  holds the ability.
- A sacrifice of every permanent its own filter matches reaches all (Living Death, All Is
  Dust); the mass-removal lane's looser test took Din of the Fireherd for a sweep.
- An "it" is the object the ability names, with its side (`boosts.named_object`,
  `boosts.object_recipient`): the creature blocking the card is another player's.
- Only creatures fight, and only a creature has a toughness to lower, whatever names them
  (flanking, CR 702.25a).
- Granted triggers, abilities an effect hands out for a while and a made token's
  abilities are read; so are a switch of power and toughness (CR 613.4d) and a counted
  static -X/-X.

**Labels.** `links/labels.py` holds named views over the links. Each is a condition on a
link's facts, stated once, and rules on membership by the rules alone (Dan's decision: a
card that deals 1 damage is removal; relevance is asked only where a count or an offer is
made). Removal is a link that can make a permanent an opponent controls leave the
battlefield, by an effect and not as a cost, where the permanent does not come straight
back. A sweep is a removal link that reaches every permanent its filter names. Nothing
reads the labels yet: a template row takes a strict label together with the condition the
impact number gives it.

**Against today's lanes and the engine.** The strict removal label and the union of today's
eleven removal lanes agree on 5,436 Commander-legal nonland cards. The lanes alone hold 330
and the label alone 304; every one is assigned a reason in
`~/mtg/tuner-work/cause-graph/families/leaves-differences.md`. Of the lanes' 330: 151 only
lower power or change something that is not toughness, 92 sit in a clause phase left
unparsed, 23 have a link on your own permanent or as a cost only, and the rest are an "it"
the parse does not type, a container the read does not open, or a toughness set to a
number. Of the label's 304: 46 are blinks that can be aimed at an opponent (left out of
removal by the condition above), about 140 are triggers that kill without choosing a
target (the creature in combat with the card, each creature that enters), and the rest are
narrow instructions the lanes leave out. The probe on phase's engine, on a board of ten
objects a side, saw an opponent's permanent leave on 14 cards the read has no link for,
down from 167 when the wider read was first compared; the differences it named were the
tuck phase types as a library position, the planeswalker damage and the switches.

**Measured against the guides** (reported, never a gate), N43 against N41: the 25 and the
fresh ten are identical on every deck; the held-out twenty go from 562 swaps and 107 guide
adds to 561 and 106, plan line 418 unchanged. Two decks moved: Dance of the Elements (a
sacrifice of "it" is now a supplier: Thunderkin Awakener for Grief) and Witherbloom
Pestilence (the order of the sacrifice page).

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

## Amendment, 2026-11-28: the removal row is a floor in events, and each format has its board

Dan's fourth grilling of the day. The question was his own idea from the morning: judge a
template row by what its cards are expected to produce, not by how many there are.

**The measurement** (`~/mtg/tuner-work/cause-graph/e18-removal-target.md`). A deck's expected
removals a game is the sum of its cards' impact numbers times the share of the deck a game
sees. Over 4,912,879 17Lands games from six sets, comparing decks at the same player skill:
a deck expecting under one removal a game loses 0.6 to 1.5 points of win rate in every set,
the gain is in by two (+0.6), and in no set does more removal lose. So there is a floor and
no ceiling.

**Dan's decisions.**

- The removal row is a floor only. Nothing is trimmed, and no add is held back, for holding
  more removal.
- The floor is 2 expected removals a game in two-player formats, where it is measured, and 5
  in Commander, where it is scaled (two for each of three opponents is six; the printed
  precons hold a median of about five).
- The board-wipe row stays as built.
- Past the floor, an upgrade of a removal card may spend its slot on the plan (2026-11-29).
  The old ceiling also marked the row full, and a full job's upgrade moves onto the theme.
  With no ceiling at all that stopped, and plan-consistent adds fell by 24, 19 and 7 on the
  three precon sets. Dan's rule: the slot may go to the plan once the deck's expected removals
  are over the floor, whatever the card count; at or under the floor it never does.
- A counterspell, an Aura that neutralizes a creature in place, and removal of a permanent
  that is no creature each count as one removal toward the floor, until they have numbers of
  their own.

**What is built.** On a format with a measured board the interaction row reads
the board's floor (`Board.removal_floor`: Commander 5, Brawl 2, limited 2): the deck's interaction and
board-wipe cards' removals (`roles.removals_a_game`) times `Board.cards_seen` over the deck's
size, against the floor. The row keeps its card fields so every reader still works: `current`
is the card count, `min` the cards held plus the single removal spells that would close the
gap, `max` no ceiling (`budgets.NO_CEILING`), and `measure: "events"` / `events` /
`events_floor` carry the measure (`budgets.events_row` is the one test for such a row).
A wipe or a repeatable kill closes a gap faster than a kill spell. 22 of the 55 printed
precons sit under Commander's floor. `min + 1` is the card count from which the deck is past
the floor (the cards held, less the ones it could lose and still expect the floor, each
counted as the row's average member, plus one); `swaps.job_room` reads it. (Until
2026-11-29 it was a separate `plenty` field. The average is now taken over the row's own
members, but in Commander every sweep the board-wipe row counts also passes the
interaction row's label, so every wipe is a member too and the average is the same as
before; whether a wipe belongs in the interaction row is the owner's open decision.)

**A board for each format with one** (`impact.BOARDS`, `Format.board`). Commander's is the
measured engine board (E16: 199 four-player games for the boards, 1,339 for length). Brawl's
is new (E17: 216 two-player engine games between nine Competitive Brawl ladder lists; eleven
of the twenty lists could not be played and the pilot is weak): 9.2 own turns, 1.9 creatures
on your side, 1.4 on the opponent's. Brawl and Historic Brawl read it; Competitive Brawl has
no role rows and reads none. Sealed and draft read limited's.

**Each board carries its row lines** (`Board.removal_line`, `Board.wipe_line`). Commander's
are Dan's: 0.5 of a removal, a sweep of two creatures. Limited's are fitted to the measured
per-cast counts, as Dan asked (`impact/fit-limited-lines.txt`): 0.2, because every card
players evidently use as removal (111 of 116 measured above the per-cast noise) has a number
of 0.21 or more, and 0.75, because the sweeps measured to take about two creatures have 0.78
or more where the narrow ones have 0.42. Brawl takes limited's lines: on a board where an
opponent has 1.4 creatures no sweep reaches two.

**Stated, not measured:** the cards a Commander or Brawl game sees (scaled from limited's
draws), Commander's floor, and the one-removal count for answers the number does not reach.

**Measured against the guides** (reported, never a gate), plan line and guide adds on the 25,
the held-out twenty and the fresh ten. Before the floor (N51): 522, 417, 169 and 120, 109, 50.
The floor with no ceiling of any kind (N52, N53): 497, 398, 162 and 119, 103, 49. With the
slot rule (N55, what shipped): 508, 409, 163 and 123, 108, 49. Only 8, 9 and 5 swaps are the
floor being filled; the rest is removal slots that used to go to the plan and now stay.

## Amendment, 2026-11-29: the first lane is a label (sacrifice outlets), and its payoffs split off

Dan's rulings of the fourth grilling: a lane is deleted only after what its text bridges
caught is read from structure, so no card is lost, with a ledger row for a single card's
oddity; and the sacrifice key, which mixed makers with payoffs, splits in two.

**Read from structure first.** phase types these sacrifices and nothing read them: one
paid as an alternative cost (CR 118.9: the Flares, Demon of Death's Gate, Fireblast's two
Mountains) and one that is a keyword's cost (Cabal Therapy's "Flashback—Sacrifice a
creature", Gift of Doom's morph, Phyrexian Soulgorger's cumulative upkeep; ward's cost is
the targeting player's and stays out). The crosswalk decorates each as a cost concept, so
every lane sees it. The links also read a keyword's sacrifice where the card hands the
keyword out: casualty given to spells you cast (Anhelo, the Painter), devour on a token
the card makes (Dragon Broodmother), and a devour phase left unparsed (Thromok the
Insatiable, through the recovery stage's concept).

**The label.** `labels.makes_you_sacrifice`: a link by sacrifice of another permanent of
yours, not only tokens the card made, and of something other than lands alone. Forced
sacrifices (Lord of the Pit), keyword sacrifices, the end-step sacrifice of a creature the
card lends you and sacrifices in abilities the card hands out are in: membership is the
strict reading, and how much one matters is the impact number's question. The lane
`_sacrifice_outlets` emits the key where the label holds, and its hand code is deleted.

**The payoffs' own key.** `sacrifice_payoffs|you|` (`labels.pays_off_your_sacrifice`): a
trigger that waits for a sacrifice of yours. The two keys share one spec, so either half
opens the sacrifice avenue; a reader that wants makers reads outlets, and the theme reads
both.

**A sacrificed "it" is three texts in one node.** phase writes "its controller sacrifices
it" (Arcum Dagsson), "sacrifice it" (Slave of Bolas) and a "sacrifice this creature" it
binds to the ability's target (Heart Wolf) as the same `Sacrifice` of `ParentTarget`. The
rules tell them apart: a player sacrifices only a permanent they control (CR 701.21a), so
"sacrifice it" is yours or nothing, and "its controller sacrifices it" is whoever controls
it. The recovery stage marks which the text says (`clause_grammar.sacrificed_it_reading`,
`ConceptNode.sacrificed_it`), as it marks a mass effect phase types as a targeted one,
and a retirement canary fails once phase tells them apart itself.

**Measured.** Over Commander-legal nonland cards the outlet key goes from 1,129 cards to
1,153 (the label's 1,151 and two ledger rows: Plumb the Forbidden, whose sacrifice phase
types with no subject, and Start // Finish, whose second half phase has no record of).
82 payoffs and 17 sacrifices another player makes leave; 59 forced, 21 keyword, 16
end-step and 15 handed-out sacrifices join. 124 cards hold the payoff key, 42 of them both.
Each moved card has its reason in
`~/mtg/tuner-work/cause-graph/families/outlet-differences.md`.

**Not done.** The card sacrificing only itself (`sacrifice_outlets|you|self`) is still a
hand walk. `links.deaths` imports `lanes._shared` for who sacrifices, so the two lanes
import the labels lazily. The edict, removal, board-wipe and blink lanes come next, in
that order.

## Amendment, 2026-11-29: what the reviews found, and review as a standing step

Between 2026-11-28 and the morning of 2026-11-29 about twenty-five commits of this ADR's work
went to main on tests and CI alone. Dan asked whether they had been reviewed. One had. The rest
were then reviewed by independent agents told to check real cards and recompute numbers by hand,
and the reviews found faults that no test had: the tests pinned what the code did, and nobody
had compared the code with the cards.

**In the read** (218 cards compared with their oracle text and rulings). "Exile it instead" was
ignored, so Anger of the Gods read as killing creatures. The object a trigger hit had no type
(Ohran Viper), and neither did an Aura's enchanted land (Kudzu). A token the card just made was
dropped (Kiki-Jiki). "Until this leaves" was read on one wording and missed on the other
(Banishing Light). A keyword's sacrifice always said creature. A link inside a delayed trigger
took the outer ability's delivery. `feeds` let any outlet feed another card's exploit trigger
and checked no type on a sacrifice wait. Each is now read from structure (`deaths.py`: the
`_Made` tracker, `_event_object`, `reads.exiles_what_it_hits_instead`, the facts `via`,
`refires`, `mode_times`, `spares`, `DeathWait.by_self`), and the leave side has a roster gate of
its own.

**In the number.** Its arithmetic matched its formula on every card recomputed. What fed it
did not: any activated ability asking no mana counted as used every turn, loyalty abilities and
ultimates included, so 114 planeswalkers scored above Wrath of God; a one-target spell counted
on both sides of a trigger on any creature; a commander's toughness static thinned the creatures
on the board and not the ones arriving; overload and one-shot activations were priced at the
printed mana value. Loyalty abilities now follow CR 606.3 (a plus or zero each turn, an ultimate
after the turns of plussing it needs), and a link carries its loyalty cost and the X in its cost.

**In the rows.** Burn that can also hit a planeswalker passed "noncreature removal by the label
alone" (180 cards in Commander's interaction row, Lava Axe among them), and so did a link with no
type. One predicate decides it now: the link's types go beyond creature and land, and damage to a
planeswalker or a battle is none. The floor row had made every interaction card read as at its
floor, so no other row's trim could cut one; the removal job read priced an optional sacrifice
(Fireblast's Mountains) as one every cast pays; a full board-wipe row lent a slot to the plan
with the deck under its removal floor.

**Numbers called measured.** The narrowing shares and the unknown-size share had no saved
source. They are re-measured with saved scripts (`impact/narrowing_shares.py`,
`impact/toughness_tail.py`, `constants.txt`) or marked stated in `Board`.

**Dan's decisions of 2026-11-29.** Your side of the board keeps its own measured count (2.73 in
Commander, against 1.64 for each opponent's: both measured at the end of your own turn, the
moment you act). A minus loyalty ability counts once a game. An X in an ability's cost is three
mana. A one-shot activated ability is used at the later of the card's mana value and the
ability's mana. On a theme page that mixes makers, payoffs and fodder, the page keeps its mix
and each kind is ordered within itself (makers by the number, fodder by the creature tokens
made). Past the removal floor, whatever the card count, an upgraded removal card's slot may go
to the plan.

**The repeatable side, measured, and the conservative rule.** The check that earned the number
its place (E15) measured one-shot spells at the cast. E19 (`e19-repeatables.md`: 9.0 million
turns on which a player cast nothing, six 17Lands sets) measured the rest: the fourteen
permanents the number called repeatable removed a twenty-fifth of what it predicted per turn in
play (corrected 2026-11-30: E19 counted only non-combat deaths, only the user's own turns and
the empty last turn; re-measured over both players' turns with every route of leaving counted,
`impact/repeat_kills_v2.py`, `repeat_compare_v2.py`, the over-prediction is about 3 to 5 times
today and 5 to 7 before the rule, so the direction stands and unread repeatable links measure at
noise level, but the size "25 times" is not measured), each held back by a limit the parse shows weakly (a condition, a counter the target
needs, a loyalty cost), while a permanent that goes off once, later, was predicted within 1.6
times. Dan's rule: "an ability counts every turn only where every cost and limit of it is read
(mana, tap, a sacrifice or counters it can count); anything else counts once." It is built as a
whitelist (`deaths._ability_blockers`, `card_blockers`, `_link_blockers`; the link's `unpriced`
names the test that failed), after a first build as a list of known gaps let through whatever
nobody had listed. An edict where the victim picks among permanents takes a creature a quarter
of the time (`Board.victim_creature`, stated; his decision).

**The residue, and how long a card stays out.** Dan held the merge until the residue was
fixed. The whitelist had flattened real repeatable removal, so the limits it could price are
priced from the card's own text and the board, each number stated: a restriction that only names
timing is once a turn (King's Assassin); the card's own combat takes the attack and blocked
shares; a cost that taps other creatures needs that many; a cost paid from a supply the board can
count is capped by it (`spends`, `Board.supply`: a graveyard card a turn, half a discard, half a
land, half the starting life); a death or sacrifice trigger with a readable watched filter fires
at the event's rate times the filter's share (Mayhem Devil). A condition or narrowing the
ability's own text states and no typed node carries is marked by the recovery stage
(`clause_grammar.stated_limits`, `recovery.mark_unread`, `ConceptNode.unread`; 155 abilities over
the Commander pool, with retirement canaries), and such a link counts once. And the last
unmodelled limit was measured: a creature is still in play one of its controller's turns after
the cast 71% of the time, three turns after 48%, ten turns after 18%; another permanent 79%, 66%
and 36% (`Board.survives_creature` / `survives_other`, from 18.2 million creatures and 4.3
million other permanents; measured for limited; Brawl's and Commander's creature curves are one steady leave rate measured from the engine games' flows, 0.17 and 0.25 a turn, E20; their other-permanent curves are limited's, stated). `turns_out`
counts each later turn by the share of games that reach it and the share of such permanents
still in play. Viscera Seer went from 9.8 of your creatures a game to 4.1, Shattergang Brothers
from 22.5 to 11.0, Royal Assassin from 6.6 to 3.1.

**How right the number is now**, by an independent reader checking cards against their text,
three times over (`drafts/review-resample-3.md` under `~/mtg/tuner-work/cause-graph/`): of the
forty highest numbers on the opponents' side, 29 wrong, then 10, then 2; of the forty highest on
your side, 2, 0, 0; cards scoring above Wrath of God, 330, then 166, then 21, of which one
wrong; of forty near the removal row's line, 9, 3, 3; of sixty repeatable links the rule lets
through, 15, 5, 1. The reader recomputed survival's arithmetic by hand and it matched. The
three false wipes and the fallback-clause misfire it named last are fixed. Left: fourteen
well-known repeatable removal cards still count once (a sacrifice or tap cost that names a
type), a planeswalker takes the other-permanent survival curve, and summoning sickness is not
modelled (the cast turn counts as a use).

**The floor's anchor moved.** Commander's floor of 5 was set when the printed precons read a
median of about five expected removals a game. With the corrected numbers they read 3.8
(quartiles 3.2 and 4.9), and 42 of 55 sit under the floor. In limited, where the floor of 2 is
measured, about 72% of games were played by decks under it. Dan kept 5 (2026-11-29).
The cost shows in the precon tunes: about twice as many swaps go to filling the floor (17 across
the twenty held-out decks, from 9), and plan-consistent adds fall by about 4% (N62 against N58:
504, 409 and 163 to 488, 389 and 154; guide adds 122, 108 and 48 to 111, 104 and 47).

**The practice from here** (proposed to Dan, and followed meanwhile). No change to the links,
the number or what reads them merges on tests alone: it is reviewed against real cards, a
number is recomputed by hand on a sample, the fixes are verified by someone other than the
fixer, and a number called measured is saved with the script that made it.

## Amendment, 2026-11-29: the combat shares and the engine's creature stay, measured (E20)

Dan chose two stated inputs to measure next. The combat shares, from six 17Lands sets (68.1
million creature-turns): a creature able to attack does so on 0.40 of its controller's turns
(the code had stated 0.7), an attacker is blocked 0.25 of the time, and a creature blocks on
0.09 of an opponent's turns (one stated 0.3 had stood for both). A card that names an attacking
or blocking creature is held until there is an attack, and finds 0.69 of that player's
creatures attacking and 0.21 of the attacked player's blocking. `Board.attack_rate`, `blocked`,
`blocks`, `attacking_in_an_attack` and `blocking_in_an_attack` carry them; `in_a_state` is gone.
And the creature stay in the engine's games: of the creatures a player has at the end of their
own turn, about a quarter are gone by the end of their next in four-player Commander games and
about a sixth in two-player Brawl games (limited's followed first step is 0.29). The dumps carry
no identity, so the rate is a range by what is assumed of creatures that arrive and leave
between two counts (0.21 to 0.29, and 0.10 to 0.20); the boards take one steady rate, 0.25 and
0.17, the figures an independent re-derivation settled on.

The first version of both measurements was wrong (a leave rate divided by creatures that had
only just arrived; attackers set against a board without the turn's deaths; the any-moment
share used for a card held until an attack) and a review that re-derived the numbers from the
files caught it before it merged. The corrected scripts say what the first ones got wrong.

A kill that waits on combat now counts for what combat gives it: Sylvan Basilisk and Phage the
Untouchable fall under the removal row's line; Settle the Wreckage and Aetherize keep theirs.

## Amendment, 2026-11-30: the mana number (E21)

The mana family gets its number, the sister of the removal number, built on the same
`Board` and the same conservative rule. `links/mana_impact.py`: `mana_made(card, board)`
is the extra mana a card is expected to give its controller over a game beyond their land
drops, the best of its `ManaLink`s (`link_mana`). Nothing reads it yet: the ramp row and
Dan's three conditions on it (net mana, lands in the land row, main-phase mana) come next,
and the links carry the facts those conditions need (`restricted`, `lasts`).

By kind. A ritual gives its net mana once, in the share of games that reach its turn. A
rock or a mana creature gives its mana each of your turns it is out: a creature's own {T}
waits out summoning sickness (CR 302.6), a permanent that enters tapped waits a turn, and
a trigger at your upkeep, draw step or first main phase starts the turn after the cast. A
land put onto the battlefield is one mana each later turn, less any land the same use
gives up (Harrow; Lotus Field; a fetch land is worth nothing, it replaces itself). A
Treasure is its mana once. A cost paid in counters lasts as long as the counters. A
trigger on the card's own death waits for it to die. A face reached only by transforming
counts once (the conservative rule's reading; confirmed by Dan's decision, 2026-11-30).

Dan's decisions of 2026-11-30, each asked with its costed alternatives:

- **An extra land play** is the next land drop played early: one mana for two turns
  (stated), on the measured share of turns a player has a spare land (all of them on turn
  one, half on turn four, an eighth by turn nine). A second extra play needs a second
  spare land. Exploration 6.3 on the Commander board, where "a land for the rest of the
  game" gave 13.0.
- **A trigger on a player drawing** has a rate from the rules: each player draws in their
  draw step (CR 504.1). Where an opponent may pay to stop it, half do (the board's stated
  share for another player's choice). Smothering Tithe 7.3. A trigger on a player's second
  card a turn has no such rate and counts once.
- **A count the board carries is read; another is one, once.** An opponent's artifacts,
  enchantments, lands and creatures are measured from the engine's games, summed over
  opponents at the turn of use (Dockside Extortionist 0.7 on its second turn: the engine's
  precon tables hold few artifacts that early). A count of one creature type of yours is
  half your creatures (stated).
- **An Aura that adds mana to the land it enchants is yours**: where the card's controller
  chooses the object a benefit lands on, it is their own. Counted over the Aura's stay,
  and only for what the land could not already tap for (Wild Growth 6.2; Abundant Growth
  0). An Aura that answers the permanent it enchants is no mana of yours.
- **A sacrifice for mana, or to fetch a land,** is used at half the rate creatures arrive
  (stated: you feed it spare bodies, not the standing board). Ashnod's Altar 7.6.
- **Each kind stays on its own measured curve.** Still in play ten turns on: a land 99%
  (by count, so a cracked fetch land is no loss), a mana rock 58% (14 cards), a mana
  creature 35% (27 cards), against the 36% and 18% of every noncreature permanent and
  every creature. The removal number's curves are untouched.

Measured against real play (E21, `~/mtg/tuner-work/cause-graph/e21-mana-number.md`,
scripts `impact/mana_measured.py` and `mana_compare.py`): 2.4 million casts over six
17Lands sets, each card against casts of the same mana value on the same turn that make
no mana, on the one quantity every kind shares, mana spent beyond lands played. The number
orders cards (rank +0.57 over 124 card-sets) and predicts more than players were seen to
spend: land ramp 2.4 times, rocks 3.1, mana creatures 2.4, Treasure makers 1.3, one-shot
mana 1.2. Spent mana is a floor on mana available, so some of the gap is expected; how
much is not known, and no row may read the number as an absolute until that is settled.

Three independent passes found what the build missed, as the sixth amendment says they
would. The first comparison scored land ramp on a yardstick of its own and called it
right; the land a card gives up was not subtracted, then subtracted where another clause
loses it; phase's "any number" was read as an amount (Fastbond at 1,562); a land's stay
counted a cracked fetch land as lost; the rock curve inherited the empty last turn of a
game that ends on the opponent's turn. The last sample: 4 wrong of the 60 highest nonland
numbers, 2 of 50 at random, none of 40 staples, and the lands right after two more
rounds. The single cards left are in the backlog under "The mana number".

Two faults the passes found reach the removal number on main and are not fixed here: its
survival tables keep that empty last turn (a creature still out after five turns reads
33% where 36% is measured), and a repeatable trigger at your upkeep counts the turn its
card is cast (28 cards, a quarter high). This change moves three removal numbers, each an
"otherwise" branch hanging on a flip, a vote or an opponent's choice and now read as
conditional (Plasma Caster, Jalum Grifter, Vault 11: Voter's Dilemma).

## Amendment, 2026-11-30: two faults of the removal number, and landfall

Dan ruled on four things on 2026-11-30, built as one change.

**The empty last turn.** A quarter of the 17Lands games end on the opponent's turn with the
user on the draw. The replay files then show the user one more turn: no hand, no lands,
nothing spent. It is no turn of the user's. The survival tables counted it as a turn on which
everything had left, and five other measured inputs read it as a turn too. All of them are
measured again without it, through one shared test (`impact/replay_turns.py`). A creature
still out one turn later is now 0.741 (was 0.711); five turns later, 0.356 (was 0.330). Any
other permanent: 0.824 and 0.601 (were 0.794 and 0.555). Limited games last 8.9 of your own
turns, not 9.2. An opponent has 1.61 creatures at the end of your turn (was 1.56), you have
2.10 (was 2.04), and 0.56 creatures arrive a turn (was 0.55). A creature able to attack does
so on 0.42 of its controller's turns (was 0.40: the creatures able to attack on that empty
turn counted as staying home). The opponent has the same empty last turn when the user is on
the play and the game ends on the user's turn (52% of those games); dropped too, a creature
blocks on 0.10 of an opponent's turns (was 0.09), and the other combat shares hold. Brawl and Commander keep their engine-measured creature
curves and game lengths, and take limited's other-permanent curve and attack rate, as before.
The toughness and narrowing shares, the land, rock and mana-creature curves and
the spare-land shares do not move: the first three never read that turn, and the scripts
behind the last four already dropped it. Limited's removal line (0.2) and wipe line (0.75)
still fit the measured counts, and the two-player floor of 2 still sits where the win rate
turns (`e18`'s curve, re-run).

**A step that has passed.** A permanent is cast in a main phase, so the cast turn's upkeep,
draw step and first main phase are over. A trigger at one of those steps of your own turns
now first goes off on the next turn, for the removal number and the mana number alike: one
code path (`impact.use_turns`). A step on an opponent's turn, or on each player's turn, comes
round after the cast and does not wait in the removal number. Twenty-five Commander cards
move, by a median of 10% (Anowon, the Ruin Sage 9.41 to 6.41; Tetravus 2.17 to 1.42).
Sheoldred, Whispering One does not: her edict is on each opponent's upkeep.

**Landfall.** A trigger on a land of yours entering, with nothing more asked of the land
(`deaths.watches_your_land_entering`: no land of a type, no second land in a turn, no land
from a named zone, no "if", working from the battlefield), goes off at the measured share of
your turns on which you play a land: 1.0 on turns one and two, 0.87 on turn four, 0.54 on
turn seven, 0.41 by turn ten (`Board.land_drop`, `impact/land_drop.py`; Brawl and Commander
take limited's), from the turn after the cast: the card is cast on curve, so that turn's
land paid for it. Lands your other cards put onto the battlefield are not added, which is a
limit. Both numbers, and `bodies`, now repeat such a trigger. Lotus Cobra's mana goes from
1.0 to 3.2, and Caustic Crawler's kills from 0.68 to 0.77 in Commander. For a dear card the
rate counts less than the one use it was given before: Admonition Angel 0.97 to 0.88, Omnath,
Locus of Rage 1.19 to 0.66 (its Elementals are fewer). A trigger that asks more of the land
still counts once (Valakut, the Molten Pinnacle; Faldorn, Dread Wolf Herald's land "from
exile").

**A face reached by transforming counts once.** Dan confirmed the reading. Nothing changes.

Of 6,161 cards with a removal link, 276 move by more than 2% in Commander, 344 in Brawl and
2,067 in limited. Six Commander cards reach the removal line, each at 0.47 before (Swathcutter
Giant by the attack rate; Ashmouth Hound and four more whose trigger is a block or combat
damage to a creature, by the block share), and
nine cross the wipe line upward, the sweeps of tapped or attacking creatures (the attack
rate). In Brawl ten reach the removal line. In limited nineteen reach it, one drops under
it, and one reaches the wipe line. None fall under either Commander line. The full diff is
`impact/removal-fixes-diff.txt`.

## Amendment, 2026-12-01: what the review of the measured values found, who picks the moment, the removal line as a share of a plain kill, decision 3 on hold

*A card's figure in this amendment and the ones after it is the code of its round. A later round's
amendment replaces it; arrival (E29) moved most of them. The figures as merged are the eighth
review's amendment and the tests of `test_links_arrival.py`.*

An independent review (`~/mtg/tuner-work/cause-graph/drafts/review-build-measured.md`) held the
merge. Each finding is fixed at its mechanism (diff against main:
`impact/measured-values-diff-13-review.txt`; the sum rule's check: `impact/sum-check.txt`).

- **Summing (decision 9).** Abilities share a key, and are never added, where they share a
  resource: a walker's loyalty abilities (CR 606.3; an ultimate now waits on the walker's own
  stay); a trigger on the card's own attack and its {T} abilities (CR 508.1f, not with vigilance,
  CR 702.20b); one trigger phase types once per destination ("dies or is put into exile"); a
  counter the card places and the link that takes a creature with it (`deaths._chained_to_placements`;
  two {T} abilities that mark and take alternate, `own_counters`); a Saga's chapters keep their
  own keys (CR 714.2b). A trigger on an event the board has no rate for (Kozilek's Return's
  graveyard trigger) is the card's alternative best link, as a use from the hand is. Grandeur and
  any other second copy count nothing on a singleton board (`DeathLink.needs_copy`). The check
  over the pool: 54 cards summed, none sharing a resource.
- **The spread (decision 6), and who picks the moment** (Dan's rule, 2026-12-01: a use rate
  takes all the context of the use). A one-shot its player times (`impact.timed`: a spell; the
  card's own enters or cast trigger, its Saga chapter I, its own turning face up, becoming
  monstrous or exploiting, `DeathLink.own_moment`; an ability counted once, a loyalty minus
  included; whatever an Aura or Equipment does to the creature it is put on) is held until there
  is a target, so the creature it is aimed at is there (`Board.timed_takes`; the standing check,
  `impact/e15-check-measured-values.txt`, reads plain kill spells at 1.065 of what they removed
  per cast with a creature there and enters-trigger removal at 1.011). A narrowed timed spell, a
  bite and a fight read as main did (a Poisson of the board's mean) until the owner rules on the
  per-game measurement (`impact/per-game-casts.txt`; the third review, 2026-12-01). A sacrifice of several
  opponents' is timed for one of them, who has a creature (stated), and each other has one at the
  pooled share (Fleshbag Marauder in Commander: 1 + 2 x 0.59 = 2.18; Diabolic Edict 1). The
  spread applies where the player does not pick the moment or acts every turn: a repeatable use
  on each turn it is out (by-turn table), a trigger at a step or on another event (on its turn),
  a card's own leaving (on the turn it leaves), a forced effect, keep-N and counts; the wipe row
  reads a link on the turns it is used (`impact.card_per_use`). A sweep stays linear in the mean.
  Edicts not timed read the spread (`_edict_takes`). The engine's "6 or more" is read at
  limited's measured mean for that bin (7.0; the engine's own, 9.2, is its token-heavy boards).
  Greatest power counts the card itself where it is a creature; "entered this turn" takes your
  own turn's share for a use at sorcery speed.

  **The board a timed cast finds, measured** (`impact/cast_board.py`, `cast-board.txt`; 17Lands
  replays of twenty-six sets through the tidy tables, `17lands-tidy/`, `replay_tidy.py`, verified
  against the raw files; the per-turn inputs from one function, `turn_inputs.frame`, which gives
  FDN's per-cast counts exactly as the raw-file reader did: `turn-inputs-reproduce.txt`; the odd
  thirteen sets in release order measured, the even thirteen held out). **Sweeps** (a card whose
  every removal link reaches all, of creatures among its types, keeps none, neither modal nor
  two-faced): 42 cards, 114,181 casts; the cast found 1.233 times the same turn's mean (held out
  1.261) and 1.817 times the board's mean over every turn (held out 1.89). The number reads them
  only inside that population (`impact._timed_sweep`, the third review): every narrowing read by
  the board (not "with the same name": Bile Blight; not "blocking or blocked": Fight to the Death),
  an amount fixed or an X its player chooses (`DeathLink.chosen_amount`; not a count of a resource
  paid: Territorial Aetherkite's energy), not modal (`DeathLink.modal`, phase's card-root modes, CR
  700.2: Seeker's Folly), one face (`DeathLink.faces`), creatures among the types ("all artifacts
  and creatures": Beyond the Quiet). The threshold rule for the cast turn (since replaced by rule C) over-read on limited (the
  rule's turn 7.66 against the casts' 6.93, `sweep-turn-check.txt`); three readings are measured
  for the owner (`sweep-timing.txt`, below). **Narrowed spells, bites and fights**: the narrowing
  lifts and the bite and fight share `cast_board.py` measured are not read (the third review: the
  flying lift was 74% one modal spell; plain bites remove about one creature per cast); a timed
  narrowed spell, bite or fight reads as main did until the owner rules on the per-game measurement
  (`per-game-casts.txt`). Where a ruling fills `Board.timed_named`, the other opponents' boards
  count their measured share of no creature.

  **A use counted once on no known turn** (the coordinator's call, 2026-12-01): a use the
  conservative rule counts once whose turn the link's facts do not fix (a trigger on another
  creature entering, a spell cast, a combat event) reads every turn pooled, not the card's first
  turn out; a Saga's chapter N reads the board N - 1 of your turns after it enters
  (`DeathLink.chapter`, CR 714.3c); a trigger on the card's own leaving keeps the turn it leaves
  (`impact._turn_known`). **A supply-capped use** comes once its supply has built up
  (`_placed_by_supply`: each turn's uses no more than the supply gathered by then pays for);
  limited's graveyard flow is measured by turn, so Grim Lavamancer's uses move later there (1.26
  to 0.59 against main's pro-rata reading of a Poisson board), while Commander's and Brawl's flow
  is one flat fit from turn 1 (E24 F), which gives it a graveyard on turn 1 (backlog).

  **The standing check.** Every later change to the removal number must pass E15's per-cast
  check on the LIMITED board (`measured-values-tools/e15_recheck_tree.py <tree>` on main and on
  the branch, `e15_compare.py`, `e15_holders.py`): predicted over measured by group, the rank
  correlation on Foundations, on the five other sets and on the twenty sets added 2026-12-01, with
  ties as they fall and among the cards the number tells apart, and the cards whose agreement got
  worse; two-faced cards (17Lands logs one id for both faces) and combat-only removal (filed as
  combat kills) are listed apart, out of the groups. No group's agreement may get worse than on
  main without a stated reason. It stays independent of `cast_board.py`: that measures the board
  at the cast, the check the creatures removed. Its per-cast counts are `kills_per_cast_v2.py`'s
  through the tidy tables (`kills-tidy-vs-raw.txt`). On this change
  (`impact/e15-check-measured-values.txt`), predicted / measured, main to branch, six sets: plain
  kill 0.859 to 1.065, enters 0.809 to 0.996, conditional 0.458 to 0.978, narrowed 0.620 to 0.680,
  bites 0.881 to 0.892, fights 0.988 to 0.915, sweeps 0.566 to 0.813, all 0.788 to 0.978; twenty
  new sets: plain kill 0.855 to 1.058, narrowed 0.593 to 0.598, sweeps 0.580 to 0.812, all 0.776 to
  0.962. Rank, main to branch: FDN 0.716 to 0.725, the five other sets 0.496 to 0.440, the twenty
  new 0.411 to 0.369; among the cards the number tells apart 0.857 to 0.967, 0.567 to 0.551, 0.605
  to 0.462. What holds the rank: a plain timed kill reads 1.0 per cast while narrowed spells,
  bites and fights read as main did, far below the 0.85 to 1.0 they remove per cast; per game the
  narrow ones are cast less often (`per-game-casts.txt`), which the per-cast check does not see.
- **Conditions (decision 1).** The mana link reads whose a condition is as the removal link does;
  a cast timing (Sulfurous Blast), "attacks alone" (Nefarox) and a mode chosen as the card
  entered (Frontier Siege) are the controller's own. A resource the controller must have to pay
  (eight energy — Blaster Hulk; {C} — Bearer of Silence) is a cost they can pay: own.
- **Counts (decision 10).** `mana_made` takes a deck (`ManaDeck`: the deck's basic-type shares and
  colours); with none, a basic type's count is your lands x 0.6 (stated: about that share of a
  deck's lands carry a basic type) x one over the card's colours.
- **The activation figures** are measured by a saved script over one population ({T} kept):
  0.193 / 0.134 / 0.162 / 0.139 / 0.088.

**Decision 3 is on hold** (Dan, 2026-12-01: the rate comes mostly from utility abilities, and
whether a target exists is already counted in one use). An ability that asks mana is priced on
half your mana each turn, as on main; the measured table is recorded on the board and read by
neither number. Of the 595 cards decision 3 had moved, every priced activated link's uses equal
main's on every board (1,275 link-board pairs).

**The removal line is a share of a plain kill spell** (Dan's decision, 2026-12-01: "Half of what
a plain kill spell is worth"). A plain kill is "Destroy target creature an opponent controls" at
two mana, one target, no condition (`impact.PLAIN_KILL`, `plain_kill`); a card counts toward the
removal row where its removals, as a share of the plain kill's on the board, reach
`Board.removal_fraction` to two places. Timed, the plain kill reads 1.00 on every board. Commander
0.5 (line 0.50), Dan's ruling; the two-player boards 0.20 (line 0.20), the line fitted to
limited's measured counts (the coordinator's reading, 2026-12-01). The wipe line stays a number
of creatures.

**The second review's findings** (2026-12-01, `rev34/`). An end-step sacrifice of "that player"
(Archfiend of Depravity) is the active player's: one opponent's creatures past two each opponent's
end step, not all three at once (`DeathLink.active_player` from phase's `TriggeringPlayer`; 6.47
to 2.16). An edict of "the greatest power (or mana value) among creatures that player controls"
names one of each player's whenever they have a creature (Crackling Doom, Soul Shatter 1.56 to
2.18, back in the wipe row). A trigger with no rate on a card with a main effect counts once at the
stated `event_rate` and never above that main effect (Kozilek's Return's graveyard trigger, Ugin's
Binding's: 4.42 to 1.00). The legend rule takes only a legendary copy (CR 704.5j: City of Death's
token copies, dies 4.38 to 0.29). Uses that share what they spend are alternatives
(`impact.sum_key`): the {T} abilities an Aura or Equipment grants (Lavamancer's Skill), the links
on the creature an Aura is on (Crown of Suspicion), the card's own uses that cost mana or its tap
(Scourge of Kher Ridges, Harbinger of the Hunt, Cabal Patriarch: stated, each assumes the same
share of your mana), and an ability that ends the card against the rest (Festering Evil 7.78 to
4.13); `sum-check.txt` now keys as the number does and names those resources (40 cards summed, none
sharing one). Exploit's "when ~ exploits" (CR 702.110a), "when you cycle this card" (CR 702.29a)
and a permanent spell's own resolution (an escape's "when it enters this way") are timed.
Eye of Singularity (phase drops "with the same name") and Tombstone Stairwell and Dual Nature
(phase drops "created with ~") are misparses, backlogged; the timed sweep no longer reads them.

**The third review's findings** (2026-12-01, `drafts/review-build-measured-3.md`): the timed
sweep only inside its measured population (above); the narrowing lifts and the bite share not read;
Banewhip Punisher's counter and the kill that needs it one use (`impact.sum_key` keeps a chained
link's key; `sum_check.py` names a counter placement another link consumes as a shared resource);
heroic's "whenever you cast a spell that targets ~" and mutate's "whenever this creature mutates"
(CR 702.140d) are own moments; a Saga chapter on a transforming card's back face (CR 712.2:
Sheoldred // The True Scriptures) at the stated `event_rate`; a graveyard trigger with no rate is
no wipe of its own (Ugin's Binding); a "Then" sentence after a spell's conditional first sentence
is not under its condition (Wolf Strike, Burrog Barrage); exploit's and cycling's own triggers
cite CR 702.110b and 702.29c.

**Against main** (`impact/measured-values-diff-13-review.txt`, causes in
`impact/measured-values-rowcause.txt`): Commander's removal row 4,711 to 4,722 (67 in, 56 out),
its wipe row 627 to 638 (26 in, 15 out); Brawl's 4,815 to 4,828 and 572 to 661; limited's 4,847 to
4,859 and 657 to 726. Of Commander's removal row out: 17 triggers counted once on another event,
read on every turn pooled; 14 triggers on the card's own leaving, 14 repeatable activated
abilities and 7 repeatable triggers, each on its turn's board; 4 narrowed repeatable uses. Of the
wipes out, 7 "each opponent sacrifices a nontoken creature" (1.87 to 1.88, a true narrowing, for
Dan), 4 triggers counted once on another event (Ugin's Binding by the rule above), 2 narrowed
sweeps, 2 others.

## Amendment, 2026-12-01: Dan's decisions of 2026-11-30 on the third review's measurements

Dan ruled on the six questions the third review left (`drafts/review-build-measured-3.md`), from
the measurements of `impact/` (17Lands replays of twenty-six sets through the tidy tables, re-run
on the corrected tables of 2026-12-01, `strict_only` where turn order matters; no figure moved
but the other-condition share, 0.68 to 0.67):

1. **Per game, not per cast** (`per_game_casts.py`, `per-game-casts.txt`: of the games in which a
   card was in hand and castable, the share it was cast times its removals per cast). A bite
   counts as a plain kill (0.746 against 0.751 per castable game: `Board.timed_bite` 1.0). A
   fight takes its measured share of a plain kill (0.652 / 0.751 = 0.867, `timed_fight`). A
   narrowed timed kill keeps main's reading, the share of creatures it can hit (flyer-only 0.25
   measured, 0.21 read). The standing check moves to per castable game
   (`measured-values-tools/e15_per_game.py`, `e15-per-game.txt`: the number and the measurement
   each over its plain-kill group's mean), with the per-cast table beside it for one round. The
   cast share (0.795) is not built into every one-shot: it would rescale the floors, undecided.
2. **Conditions** (`cond_kinds.py`, `cond-kinds.txt`): 0.86 where the card's controller meets
   the condition (29 cards, 305,515 casts) and 0.67 where they do not (9 cards, 41,742 casts:
   thinly measured), in place of the stated 0.9 and 0.5 (superseded on 2026-12-02 by the one condition value, the amendment "one value for every condition").
3. **Sweeper timing, rule C**: a timed sweep is cast `timed_sweep_delay` (2.79 of your turns,
   limited's, carried unscaled to Brawl and Commander and stated there) after the turn it can
   first be, takes that turn's mean times the same-turn ratio (1.233), and counts in the games that
   reach that turn (`sweep-timing.txt`: on the twenty new sets the casts found 3.13 creatures and
   removed 1.63 a game; rule C reads 3.23 and 1.82). The threshold rule and its constant are gone.
4. **An edict on a board of one opponent** ("each opponent sacrifices a creature") is removal and
   no board wipe; with more than one opponent it is a wipe where it reaches the line
   (`labels.sweeps_for_a_row`, from `Board.opponents`).
5. **A modal spell with a sweep mode** is a timed sweep times the share of casts that take the
   sweep mode (`modal_sweeps.py`, `modal-sweeps.txt`: 0.747 cast-weighted over 18 cards); the card
   still takes the best of its modes.
6. **The six nontoken each-opponent edicts** (Accursed Marauder, Chain Devil, Danse Macabre, In the
   Pale Moonlight, Sins of the Father, Susurian Dirgecraft) stay under Commander's wipe line of two:
   the line decides.

Against main (`impact/measured-values-diff-13-review.txt`, causes in
`impact/measured-values-rowcause.txt`): Commander's removal row 4,711 to 4,776, wipe row 627 to
647; Brawl's 4,815 to 4,823 and 572 to 594 (75 each-opponent edicts leave by decision 4); limited's
4,847 to 4,863 and 657 to 612 (83 by decision 4).

## Amendment, 2026-12-01: the fourth review's fixes

The fourth review (`drafts/review-build-measured-3.md`, "Fourth review"; scripts and outputs in
`impact/review-build-3/`) found six misreads in the third round's build; each is fixed by
structure (`impact/sweep-cast-turns.txt` lists the 61 cost-feature sweeps, old and new):

1. **A sweep's cast turn reads its costs** (`links/cast_turn.py`, `sweep_cast_turn`), not its
   printed mana value: a reduction per creature on the battlefield
   (`commander_cost.read_self_discount`) is castable once the board's creatures bring it within
   your lands, never under its coloured symbols (CR 118.7a: Blasphemous Act on turn 5, 7.79 with
   the delay); suspend is cast from exile N turns after its suspend cost (CR 702.62a: Living End
   on turn 7, no delay); a tiered spell's tier, a kicker (CR 702.33a), the X a sweep needs ("If X
   is 5 or more": `DeathLink.x_needed`, the caster's choice and no condition) and a cheaper curve
   cost are the cost of the mode that sweeps; convoke, improvise, emerge, miracle, a trigger on
   being cycled or turned face up, and an ability activated from the hand take the measured mean
   sweep cast turn (`Board.mean_sweep_turn` 6.93, `sweep_turn_check.py`, `sweep-turn-check.txt`;
   held out 7.54).
2. **The cast turn is not rounded**: board and reach are read at the same fractional turn
   (`reach_at`; Wrath of God in Commander 7.79, was 7.98).
3. **The one-opponent edict rule** (decision 4) takes only a fixed, read count of one per
   opponent: an unread X or a fraction (Death Cloud, Pox, Restore Balance, Season of Loss) stays a
   wipe on the two-player boards.
4. **No mode share where every mode sweeps** (`DeathLink.every_mode_sweeps`: Fire Magic's tiers).
5. **A bound its player picks is read** (`:chosen`): "all but the one chosen" (Duneblast,
   `Not:chosen`) and an upper bound name every opposing creature, a lower bound every creature
   with power above 0 (Expel the Interlopers' chosen number, Fell the Mighty's target's power,
   Wrath of the Skies' energy bought with X); stated, the player's own creatures not weighed.
6. **An amount counted off something its controller pays or has** is read AT the count where
   the board carries it (`DeathLink.counts`, `mana_impact.count_on`, the one read the mana number
   uses; Dan's decisions of 2026-11-30): your Swamps as your lands at the cast turn times the
   stated basic-type share (Mutilate), half your creatures for a tribe (Olivia's Wrath,
   Thundercloud Shaman), devotion by its stated proxy, and domain and converge as the colours
   among your permanents (stated: the deck's colours, else the card's identity; Planar Despair,
   Radiant Flames). Where the board has no figure (energy, cards exiled, a sacrificed creature's
   power, counters it did not place, snow permanents, Gates; `DeathLink.counted_amount`) it is one
   kill at the unsized share, counted once, and no wipe (Territorial Aetherkite, Specter of
   Mortality; `impact/counted-sweeps.txt`). An X its player picks, a bite and a count of every
   creature are not such a count. Tetzimoc's prey counters are its own placements, read already
   (`own_counters`).
7. **Summoning sickness** (round 9): a creature card's activated ability with {T} in its cost
   (its own or one its own static gives it) and a trigger on its own attack wait a turn after the
   cast unless the card has haste (CR 302.6, 702.10b, 702.10c; `deaths.summoning_sick`,
   `has_haste`), in `impact.use_turns`' `wait`, which the removal number, `bodies` and the mana
   number all take; a noncreature permanent's {T} ability does not wait. 542 cards move
   (`impact/sickness-moves.txt`; Novablast Wurm 5.31 to 3.25 in Commander, Witch Hunter 3.08 to
   2.01; a haste creature's attack trigger in the mana number no longer waits: Goldspan Dragon
   2.85 to 3.27).
8. **Cards the replay data cannot see** (`end_turn_check.py`, `end-turn-check.txt`), listed apart
   in both standing checks: a card that ends the turn (Ultima: the log's end-of-turn snapshot is
   unchanged on 0.80 of its casts though 1.85 creatures a cast are logged killed outside combat;
   the read, destroy all artifacts and creatures, is right), and removal cast only in combat that
   destroys or deals damage (Knockout Blow: 1.18 killed in combat a cast, 0.10 counted; the log
   files those kills as combat kills); an exile in combat is seen (Elspeth's Smite 0.99).

Measured and not built (M5, `narrow_kinds.py`, `narrow-kinds.txt`): per game in which it could be
cast, every narrowing kind with pure single-mode cards on the twenty-six sets reads 0.84 to 1.12
of a plain kill except flying (0.33), blocking (0.11) and attacking-or-blocking (0.24), where
today's reading is 0.25 to 1.0. The model 1 - (1 - s)^k fitted on the odd thirteen sets runs k to
its bound (a narrowed kill is a plain kill); on the even thirteen its error is 0.167 against
today's 0.366 and equal to reading every narrowed kill as a plain kill, and it misses the flying
and combat-state kinds. Why Slagstorm reads under its measurement in limited
(`slagstorm_why.py`, `slagstorm-why.txt`): its casts came later (6.42 against rule C's 5.79) into
smaller creatures (0.93 of toughness 3 or less against the board's 0.80).

Against main (`impact/measured-values-diff-15-review.txt`, `impact/measured-values-rowcause.txt`):
Commander's removal row 4,711 to 4,765, wipe row 627 to 612; Brawl's 4,815 to 4,815 and 572 to
566; limited's 4,847 to 4,854 and 657 to 582.

## Amendment, 2026-12-01: narrowed timed kills, measured by kind

Dan's ruling of 2026-11-30 on the fourth review's M5 ("Measured by kind") replaces the part of his
first decision that kept main's reading for a narrowed timed kill. A narrowed timed kill (a spell,
the card's own enters trigger, an ability counted once; one target) is a plain timed kill times
its kind's measured per-game figure over a plain kill (`Board.timed_named`, `narrowing_kind`;
`narrow_kinds.py`, `narrow-kinds.txt` and `.json`, re-run with `per_game_casts.py` on the tidy
tables, `strict_only`). The rules for reading it:

- A figure above 1 is read as 1. That is the lane's own reading: a narrowing cannot make a kill
  better than a plain one. Mana value at most N measured 1.082, mana value exactly N 1.124.
- The flyer-only figure, 0.334, is thinly measured: 2 cards, 1,649 casts.
- A kind with no measurement takes 0.9384 (`timed_named_carried`). That is the measured kinds'
  figures, as read, averaged by castable games (0.9606 before the cap). It is carried from the
  measured kinds, not measured.
- A card naming several narrowings takes the smaller figure, not the product. The one measured
  several-narrowing card (four "non-" creature types, 1,792 casts) measured 1.02, against the
  smaller's 0.94 and the product's 0.78.
- A token naming every creature is no narrowing.
- With more opponents the figure f is raised by the chance one of the others holds a creature
  the narrowing names: `1 - (1 - f) * n ** (P - 1)`. Here n is the chance an opponent's board
  holds none (`Board.none_named`, its measured empty-board share counted) and P is the number of
  opponents. On Commander's board flyer-only becomes 0.56.
- A kill only of a creature in combat (attacking, blocking, either) keeps main's reading. The
  kills rule cannot see it (`end-turn-check.txt`).
- Untimed narrowed links keep the share of creatures named.

Measured and not built (M6, `m6_combat_kills.py`, `m6-combat-kills.txt`): the combat-only kills
measured by the combat kills they add. On the cast turns, the opponent's creatures killed in
combat are compared with matched turns on which no instant or sorcery was cast: same player's
turn, turn number, attackers and blockers. Per game over a plain kill:

| Kind | Matched on attackers and blockers | Matched on attackers alone | Cards |
|---|---|---|---|
| attacking or blocking | 0.763 | 0.913 | 7 |
| attacking | 0.912 | 0.854 | 3 |
| blocking | 0.361 | 0.674 | 2 |

The figure depends on which turns are matched; blocking moves the most. Exiles in combat add no
combat kills, and the kills rule sees them already.

Against main (`impact/measured-values-diff-16-review.txt`, `impact/measured-values-rowcause.txt`):

| Board | Removal row | Wipe row |
|---|---|---|
| Commander | 4,711 to 4,825 | 627 to 612 |
| Brawl | 4,815 to 4,917 | 572 to 566 |
| limited | 4,847 to 4,921 | 657 to 582 |

## Amendment, 2026-12-01: the fifth review's fixes (arrival pending)

Dan ruled on 2026-11-30 that arrival — the turn a card comes out — is to be fixed for all three
numbers in this branch, together with the use rate, and the removal floors re-fitted on the new
scale. The E29 measurement for it is running, and the use-rate path (E28 v5.1, `Board.use_grid`)
stays partway until arrival is built. Meanwhile the fifth review (`drafts/review-build-measured-3.md`,
"Fifth review") is fixed as follows:

1. **Unread counts.** A sweep sized by a count the board has no figure for (energy, cards exiled,
   lands destroyed this way) is a sweep at the measured share of a plain full sweep, not one kill
   (`Board.counted_sweep_share` 0.817; `counted_sweeps_measure.py`, `counted-sweeps-measure.txt`).
   - The figure comes from five cards with 200+ casts on the twenty-six sets, from 0.58 to 1.07 by
     card. It is limited's, carried to Brawl and Commander.
   - Such a sweep is a wipe where it reaches the line.
   - Counts the text floors are read at the floor (`DeathLink.counts` `floor:N`,
     `deaths._count_floor`): Essence Pulse's life gained before it, Swarmyard Massacre's two tokens.
   - Counts the board carries are read at the board's figure:
     - a sacrificed creature's power, at a creature's mean printed power (`Board.mean_power` from
       `power_at_most`): Fling, Heart-Piercer Manticore, Corpse Explosion;
     - a creature of yours it names, at your greatest power (Nibelheim Aflame);
     - the attacking creatures, at the card plus your others times the attack rate (Cleaving
       Skyrider).
   - The 50 cards are listed in `counted-sweeps.txt`.
2. **Tiers.** A tiered spell's tier is the mode of the link's own unit (`DeathLink.unit_index`):
   Cloud's Limit Break's Omnislash is cast at 2 + 4 + 2.79. All four tiered cards were checked.
3. **Bounds and X.**
   - "Power greater than target creature's power" (Fell the Mighty, `Power:GT:target`) is read
     above the least power among the creatures in play. There are n of them, the board's mean
     rounded, each drawn from `power_at_most`.
   - An X paid in mana is the mana you have on the cast turn (`Board.your_mana`) less the rest of
     the cost (`impact.with_x`): Wrath of the Skies' bound, Bane of the Living's and Flowstone
     Slide's -X/-X.
4. **Miracle and morph.** A miracle (CR 702.94a) is cast as it is drawn: an untimed sweep at the
   miracle cost, never above its hard cast (Terminus). A morph turned face up is an untimed sweep on
   the board and mana of the measured mean sweep turn (`impact._readings`).
5. **Summoning sickness** also reads the untap symbol (CR 107.6) and a crewed Vehicle's trigger on
   its own attack (CR 301.7, 702.122a).

Measured, not built:

- **M7.** The curve `1 - (1 - s)^k` fitted on the measured kinds, capped at 1, with flyer-only and
  the combat kinds left out:
  - k is 6.95 with kinds weighted equally and 6.62 weighted by castable games.
  - Held out, it errs 0.108, against the flat 0.9384's 0.051 and main's share's 0.253. The held-out
    kinds are all broad.
  - For a narrow kind it reads 0.30 at s 0.05 (a Wall kill), against the flat 0.94.
- **M8.** Single-target kills per castable game:

  | Delivery | Per castable game |
  |---|---|
  | Sorcery speed | 0.790 |
  | Instant or flash | 0.720 |
  | Enters trigger | 0.687 |

  The sorcery and instant figures are stable over the two halves of the sets; the enters-trigger
  figure is noisier (`m7_m8.py`, `m7-m8.txt`).

## Amendment, 2026-12-01: unmeasured narrowings on the curve (Dan's ruling on M7)

Dan's ruling of 2026-11-30 on M7 replaces the measured kinds' average (0.9384) of the earlier
"Measured by kind" ruling. It covers narrowed timed kills (`Board.timed_names`):

- **A kind with no measurement of its own** takes the curve `1 - (1 - s)^k`. Here s is its share
  of the opposing creatures on that board (`Board.names`), and k is 6.62: fitted on the measured
  kinds, each capped at 1, weighted by castable games (`m7_m8.py`, `m7-m8.txt`).
- **Flyer-only takes the curve.** Its 0.334 is recorded as confounded and not read
  (`TIMED_NAMED_CONFOUNDED`): both its cards have a use from the hand that is not a cast.
- **A measured kind keeps its figure**, capped at 1.
- **With more than one opponent**, the opponents' creatures are taken together: the curve becomes
  `1 - (1 - s)^(k x opponents)`, and a measured figure f becomes `1 - (1 - f)^opponents`. That
  never puts a measured kind below its one-opponent figure. This replaces
  `1 - (1 - f) * n^(P-1)` and is stated for Commander.
- **Stated shares.** Where s is itself a stated default (`one_subtype`, `other_narrowing`), the
  result is stated too: `Board.names_stated` gives it, and the row-cause file marks it "[s stated]".
- **Unchanged:** combat-only kills and untimed narrowed links.

The thirty kinds with the most cards, with their s and their figure on each board, are in
`m7_kinds_table.py` / `m7-kinds-table.txt`.

Against main (`impact/measured-values-diff-18-review.txt`, which still holds round 11's partial
use rate):

| Board | Removal row | Wipe row |
|---|---|---|
| Commander | 4,711 to 4,781 | 627 to 645 |
| Brawl | 4,815 to 4,874 | 572 to 600 |
| limited | 4,847 to 4,867 | 657 to 614 |

## Amendment, 2026-12-01: the sixth review's fixes

- **INTERIM.** A narrowing whose share rests on a stated default reads main's share, not the curve,
  until M9 measures the share (`Board.timed_names`, `names_stated`). The stated defaults are one
  creature type or keyword, 0.05, and a narrowing with no share, 0.5. The rule moves 84 cards on
  each board; 26 / 25 / 24 leave the removal row (Commander / Brawl / limited).
- **k is fitted, not measured** (`TIMED_NAMED_K`'s docstring and the table above).
- **Two narrowings that are not one.**
  - `DealtDamageThisTurn` is phase's source predicate: a creature that dealt damage, "to you this
    turn" — Reciprocate, Retaliate.
  - `WasDealtDamageThisTurn` is the recipient: a creature that was dealt damage (Fatal Blow).
  - The first, and `BlockingSource`, are combat narrowings and keep main's reading.
- **Counts.**
  - Volcanic Eruption's count is its X targets: the X paid in mana, under another's condition
    (`x-targets`).
  - Arcbond's sweep is delayed until a later damage event: another's condition, not a timed sweep.
  - Tip the Scales reads a sacrificed creature's mean toughness.
  - Dead of Winter keeps the counted share: no deck reaches the removal number.
- **A count its player picks is the greatest of yours**, unless the pick gives up the creature (a
  sacrifice, in the cost or an instruction before it, `_gives_up_a_creature`); then it is a
  creature's mean.
  - Greatest: Corpse Explosion, Nibelheim Aflame, Nova Flame, Showstopping Surprise, Too Greedily,
    Too Deep, Electryte.
  - Mean: Fling, Heart-Piercer Manticore, Rupture, Bloodfire Infusion, Ichor Explosion, Tip the
    Scales (toughness).
- **An own condition that gives up a creature** takes its measured share
  (`Board.sacrifice_conditional` 0.768: `sacrifice_kinds.py`, ten cards, 66,493 casts; the rest of
  the own group 0.88) (superseded on 2026-12-02 by the one condition value, the amendment "one value for every condition").

Measured, not built (M9, `m9_presence.py`, `m9-presence.txt`): presence of a matching opposing
creature over any creature, from card data on the replay lists.
- Wall 0.021, Human 0.58, legendary 0.37, flyer 0.46, blue 0.38, green-or-white 0.71.
- Held out on the measured kinds it errs 0.141, against the curve's 0.098 and main's 0.200. The
  measured kinds are mostly bounds, which presence under-reads.
- The engine dumps carry no card identity.

## Amendment, 2026-12-01: measured presence for identity kinds, and the arrival seam

Dan's ruling of 2026-12-01, "Measured presence for identity kinds", covers a narrowed timed kill
whose narrowing is about what the creature IS: colour, colour count, creature type, keyword,
supertype, card type, or an "or" of them measured as the or.

- **What it reads.** The measured presence (`Board.presence`, `Board.narrowing_basis`): the share
  of games in which the opponent has a matching creature in play from the kill's cast on, over the
  same for any creature (`m9_presence.py` over every game of the 26 sets, `strict_only`, weighted by
  E29's cast turns of a two- or three-mana instant or sorcery; `data/narrowing_presence.json`).
- **More opponents.** It becomes `1 - (1 - p)^opponents`, stated.
- **What keeps its old reading.**
  - A kind with its own measured removal figure keeps it.
  - Size bounds keep the fitted curve.
  - States, tokens and counted bounds are unchanged.
- **Absent kinds.** A token no card of the 26 sets meets keeps main's share: Goblin-or-Orc,
  Reflection, Sliver, horsemanship. One token at 0 is kept, because a card of the sets meets it.
- **What it retires.** The interim stated-share rule, for every kind presence covers.
- **What stays stated.** The remaining stated shares are states and relations, not identities:
  DistinctFrom, SameNameAsParentTarget, Not, SharesQuality, enchanted-by, counted bounds, the chosen
  type or colour. Uncovered "non-" types also stay (Giant, Kraken, Leviathan...). Together they back
  67 Commander removal-row cards (`row-basis.txt`).

**The arrival seam** (Dan's ruling of 2026-11-30: arrival for all three numbers, E29). Every read
of the turn a card comes out goes through one object, `Board.arrival` (`impact.Arrival`): the own
turns a seen copy is cast on, each with its share among the games that reach it, the rest never
cast. Its readers:

- `cast_by`, `turn_weights` / `turns_out` and `leave_turns`;
- `use_turns`' one-shots and its use-rate arrival turn;
- `_placement_uses`;
- the mana number's back face and land costs;
- the timed sweep's cast turn (`sweep_turn`), and the turn counts and X are read at (`read_turn`).

Its instance is on curve. A dump of every card's numbers on the three boards, before and after,
differs nowhere at the dump's precision of 1e-6.

## Amendment, 2026-12-01: arrival in all three numbers (E29 v1.1), and the use rate finished

Dan's rulings of 2026-11-30 and 2026-12-01:
- Arrival is fixed for all three numbers in this branch.
- Commander and Brawl carry limited's holding, marked stated, with the band recorded.
- The removal floors are re-fitted on the new scale: reported here, his to decide.

**What `Board.arrival` reads** (`impact.Arrival`, `data/arrival.json` from `e29_board_tables.py`):
the share of seen copies cast in each round of own turn t.
- An instant or sorcery cast on the opponent's turn counts on t.
- A flash permanent counts from the next own turn.
- The table is by class: creature, other permanent, instant or sorcery. A card's class is read
  from what it is while out (`arrival_class`).
- It is by mana value, 7 standing for 7 or more.
- A land is played, not cast, and keeps on curve.

Every number is now per **seen** copy. A deck's figure stays each card's × `cards_seen` / deck size.

**Cost features.** A cost feature shifts the first castable turn, and that turn indexes the table
as a mana value (Blasphemous Act castable on turn 5 reads the 5 row). Suspend's resolution turn
indexes it the same way.

**Sweeps.** Rule C's `timed_sweep_delay` is replaced by the class's own distribution from the first
castable turn. Each cast turn finds its own board, with the measured same-turn ratio 1.233 kept
(`sweep_timing_arrival.py`, `sweep-timing-arrival.txt`, method d):

| Unseen sets | Board per cast (found) | Arrival | Rule C | Per game (measured) | Arrival | Rule C |
|---|---|---|---|---|---|---|
| Twenty | 3.13 | 3.11 | 3.23 | 1.63 | 1.77 | 1.82 |
| Thirteen held out | 3.25 | 3.17 | 3.34 | 1.61 | 1.99 | 2.00 |

A sweep with an unread cost no longer takes the mean sweep turn: it takes its printed cost and the
table.

**Stays.**
- The stay reads limited's creature / other-permanent table by cast turn.
- Rocks, mana creatures, lands and planeswalkers keep their own curves: E29 tables them with other
  permanents.
- Brawl's and Commander's stays are their own engine curves, not split by cast turn.

**Mana.** `LIMITED.your_mana` is E29's mana with mana permanents (section D).

**The commander** is not drawn. `impact.on_curve(board)` gives it the turn its cost allows and its
own stay. No number in the tree is computed for the commander as a card today: `slot_budgets`
leaves commanders out, and `board_under` reads its statics.

**The use rate** (E28 v5.1) reads the arrival's turns. On each arrival turn the card's own mana
value is taken from the mana left, as E28 defines it. This is E28's definition, not the on-curve
patch it replaces.

**Checks** (`tests/mtg-utils/test_links_arrival.py`):
- **a. Use rate, limited**, turns with a use per turn out by cost 1 / 2 / 3 / 4+: 0.284 / 0.216 /
  0.172 / 0.102, against E28's 0.275 / 0.206 / 0.159 / 0.090. That is within the grid's held-out
  error (mean 0.034). Brawl reads 0.297 / 0.238 / 0.217 / 0.157; Commander 0.301 / 0.243 / 0.228 /
  0.170 (superseded by the seventh review's modelled 7+ rows: Brawl 0.297 / 0.238 / 0.213 /
  0.146, Commander 0.300 / 0.243 / 0.225 / 0.162).
- **b. A plain kill on limited**, per seen copy by mana value 1 to 6: 0.781 / 0.782 / 0.763 / 0.738
  / 0.674 / 0.658. Pooled by seen copies it is about 0.75, against E29's measured 0.722. It was 1.0
  on curve.
- **c. Turns out per seen copy** are within 8% of E29 section F (iii).

**The band** for Brawl and Commander (`data/arrival.json` `band`; the ratio of turns out to on
curve, mana value 1 → 6):

| Board | Class | No hold | Limited's hold (the point) | Twice the hold |
|---|---|---|---|---|
| Commander | Creatures | 0.74–0.97 | 0.66–0.75 | 0.49–0.50 |
| Commander | Instants and sorceries | 0.74–0.97 | 0.47–0.67 | 0.33–0.46 |

The point is read; the band is recorded and not read.

## Amendment, 2026-12-01: the arrival round's remaining checks (round 17)

### The floors (report only; `Board.removal_floor` unchanged)

**Why 22 under became 43 under.** E18's figure was 22 of the 55 printed precons under the
Commander floor of 5, median about 5.6. Today main reads a median of 3.85, with 43 under.
- `slot-budgets` prints the same as my sum: `events` 3.5 / 3.8 / 2.7 for Abzan Armor / Death Toll
  / Grand Larceny on main, against my 3.60 / 3.84 / 2.75. So main's truth today is the lower
  figure.
- I ran the same sum on commits along main (`precon_removals_55.py`):

  | Commit | When | Median | Under the floor |
  |---|---|---|---|
  | 4eea6992 | just after the floor was set | 5.21 | 23 |
  | d478e167 | — | 5.16 | 26 |
  | 797d2e57 | the conservative repeat rule | 3.85 | 41 |
  | 3eb42bdc | main | 3.85 | 43 |

- The drop is the conservative repeat rule (63f2917d / 797d2e57, Dan's decision of 2026-11-29). A
  repeatable ability counts every turn only where its whole cost is read. It landed after the floor
  was set; the empty-last-turn fix moved nothing.

**E18's fit on the new scale** (`target_refit.py`, `target-refit-main.txt` / `-now.txt`). Six sets,
4.9M games. The tidy tables carry no deck list, so the other twenty sets cannot be read this way.
- Win rate against same-skill decks crosses zero at about 1.75–2 expected removals a game, on main
  and now alike.
- It gains up to about 3.5–4 (+0.8 to +1.0 points).
- Past 4 the figures are within their noise (+0.1 ± 0.5; 5 or more −1.6 ± 2.2, 2,000 games). No
  band significantly loses, so "more removal never hurts" holds, within the noise at the top.
- Limited's knee stays at about 2.

**What each candidate rule would set:**
- **(i) E18's method re-applied.** Limited's knee is about 2. E18 scaled it to Commander as 2 for
  each of three opponents, 6, set at 5 beside the precons' median of about 5. Today the median is
  3.96, so the same reasoning sits between 4 and 6.
- **(ii) Keep 5 and 2.** 43 of 55 precons sit under 5. Of the 20 Brawl ladder lists, 4 sit under
  2 (main 3; median 3.02 → 3.13).
- **(iii) The same share under the floor as at its setting** (0.42). That gives a Commander floor
  of 3.66 now (`floors-precons-brawl.txt`, which also holds the histogram).

### The mana number against real play

E21 rerun (`mana_compare_v2.py`, `mana-compare-main.txt` / `-now.txt`, six sets, 124 card-sets).

**Per cast**, as E21 took it: the same on main and now. Rank +0.56. Rocks 3.0 / 2.9, dorks 2.4,
land ramp 2.3, Treasure 1.3 / 1.4.

**Per seen copy, absolute** (new):

| Kind | Main | Now |
|---|---|---|
| Rocks | 4.12 | 2.32 |
| Mana creatures | 3.53 | 2.23 |
| Land ramp | 3.28 | 1.87 |
| Treasure | 1.68 | 1.39 |
| Permanent's mana once | 1.47 | 1.50 |
| Rank | +0.55 | +0.53 |

The remaining excess is E21's: the mana is there but not spent. Land ramp's L, the lands present,
is as predicted; its B, the mana spent, is not. Rocks and mana creatures match on the turns just
after the cast and part on later turns. That points at the spend rate, not the stay: both stays
are measured.

### Check a's cost-2 cell

0.216 against 0.206 measured, where the held-out error is 0.002.
- Reading the mana as E29's distribution instead of its mean gives 0.213. Cost 2's grid row dips at
  mana left 1, so a mean read between 0 and 2 overshoots.
- E28's own grid, applied to the measured turns out, reads 0.209.
- The last 0.004 is the number's turn mix against E28's actual turns out.
- So: within the grid's own in-sample error (0.003) plus the mean-for-distribution read. Fine, and
  the distribution read is a candidate change.

### Adventure spell faces

Now read: the spell face's own mana value and E29's `adventure` row. A mana value the table lacks
reads the instant-or-sorcery row. Bonecrusher Giant's Stomp; Murderous Rider 0.51 in limited.

## Amendment, 2026-12-01: the seventh review's fixes (arrival read by real cards)

1. **An instant or sorcery reads the instant-or-sorcery row.** `stays_as` now gives `spell`. Its
   stay is read on the noncreature curve, as before. Effects, limited / Commander:
   - Wrath of God 1.955 / 6.497 (it had read 1.747 / 5.703; superseded by item 8's sweep row:
     1.925 / 6.188);
   - Murder 0.763 (superseded by item 8's removal row: 0.792);
   - Rampant Growth 2.90.

   Checks b and c now take each card's class from `stays_as`.
2. **A stock a cost spends (life, lands) is counted from each arrival turn.**
   `impact.arrival_profiles` and `supply_over`. Vona on the Commander board 0.001 → 0.53 (0.456 since a {T} in any cost is one use a turn: the
   eighth review's amendment). The rest
   of Vona's fall from main's 2.84 is the use rate.
3. **An X in an activated ability is paid on the turn after the card arrives**, against the
   ability's other mana only. Karn's Sylex 0.009 → 3.81.
   - An X paid in life (Vicious Rivalry) is picked to fit, as the number reads a picked X:
     1.955 in limited against 1.79 measured per seen copy (1.925 on item 8's sweep row).
4. **Brawl's and Commander's mana value 0, 7+ and adventure rows come from the model**
   (`e29_board_tables.py`):
   - the model's own row, its nearest row for a mana value it lacks, its instant-or-sorcery row for
     adventure faces;
   - marked `modelled_notes`, with the known weakness (cost-reduced cards) in the JSON;
   - with E29 v1.2 the model's 7+ and 0 rows are its own: a Commander 7-drop is cast 0.825 as a
     creature, 0.785 as another permanent and 0.788 as an instant or sorcery, about as often as a
     6-drop.
5. **A shifted first castable turn.** The hold belongs to the card's own class and cost; the shift
   moves the turn it is counted from.
   - Suspend reads its suspend cost's row with the cast N turns later (`DeathLink.cast_shift`).
     Living End limited 1.23, Commander 5.51 (row 4 shifted 3; superseded by item 8's sweep row:
     1.04 / 4.59).
   - Blasphemous Act keeps the board-discounted castable turn as its row (fair, by the review):
     1.91 / 6.72 (superseded by item 8's sweep row: 1.99 / 6.43).
6. **A {T} in the cost is at most one use a turn** (CR 107.5): no uses-on-a-used-turn factor for
   `tap_*` and `mana_tap`.
   - An ability an Aura or Equipment gives its host takes its cost's use rate. A creature host
     waits out summoning sickness (`deaths._granted_use`).
   - Lavamancer's Skill 0.66 / 1.11.
   - What keeps the old reading: X abilities and loyalty abilities, because E28's population left
     them out (loyalty is one a turn by CR 606.3 on the walker's schedule). So does the one land
     (Desert), whose tap is its mana: untested.
7. **Tests.** Real-board tests on real cards go through `impact` and `mana_made` for each class
   (`test_links_arrival.py`). The mechanics suites stay on curve.
8. **Removal spells and sweeps read E29 v1.2's own rows**, chosen by structure
   (`impact.spell_class`):
   - A timed creature sweep reads `sweep`.
   - A single-target removal of a creature reads `removal`. Fixed-size damage is excluded, because
     E29 left it out of its removal population: it is also aimed at players.
   - Any other instant or sorcery reads the spell class.
   - A creature's removal enters trigger reads its creature's row. E29 v1.2 measured those
     creatures held longer than other creatures (1.41 / 1.53 / 1.15 turns at mana value 2 / 3 / 4,
     against 0.80 / 0.86 / 0.79); this is recorded, not built.
   - Limited's removal row casts 0.79 / 0.79 / 0.79 / 0.75 / 0.75 / 0.65 at mana value 1 to 6.

## Amendment, 2026-12-01: the eighth review's fixes

1. **A cost with {T} in it is at most one use a turn**, whatever else it asks (CR 107.5;
   `deaths.ability_use_kind`'s `other_cost_tap`, the other-cost class's rate with one use a used
   turn). Vona, Butcher of Magan ("{T}, Pay 7 life") limited / Commander: 0.323 / 0.527 → 0.280 /
   0.456, against the reviewer's hand 0.311 / 0.433.
2. **Grandeur's second copy is read on every board** (`Board.second_copy`): none in a singleton
   deck (CR 903.5b), else the share of games that see a second copy, measured on limited at
   0.029 for an uncommon (`second_copy.py`, `second-copy.txt`; rares 0.010, Skoa itself 0.024).
   Rarity is a printing's fact and the link has none, so the uncommon's, the larger, is used.
   Skoa, Embermage's grandeur link in limited falls from 0.42 a turn out to that share of it, and
   Korlash's mana likewise.
3. **The real-board tests are two-sided** around the computed values (Wrath of God 1.85–2.0,
   Vona 0.42–0.50, Karn's Sylex 3.6–4.0, Living End 0.95–1.15, Banisher Priest 0.80–0.87,
   Rampant Growth 2.75–3.05, Mind Stone 3.6–3.95).
4. **The figures as merged** (limited / Commander, on opponents' creatures): Wrath of God
   1.925 / 6.188; Murder 0.792 / 0.863; Living End 1.04 / 4.59; Blasphemous Act 1.99 / 6.43;
   Karn's Sylex 1.16 / 3.81; Vicious Rivalry 1.925 / 6.188; Lavamancer's Skill 0.66 / 1.11; the
   mana of Rampant Growth 2.90 / 4.15 and Mind Stone 3.78 / 4.84.

## Amendment, 2026-11-30: the stated values, measured

Dan decided what each stated input of the two numbers becomes, the inputs were measured from
six sets of 17Lands replays (E25, `~/mtg/tuner-work/cause-graph/e25-measured-values.md`) and from
the engine's Commander and Brawl games (E24, `e24-engine-measurements.md`), each measurement was
reviewed independently (`drafts/review-e25.md`, `drafts/review-e24.md`), and a value is used only
as far as its review allows. E15's per-cast check was corrected on the way (its rule dropped every
cast whose own trigger went off) and E19 re-measured. The twelve decisions were built one at a
time, each with a dump of both numbers over every Commander-legal card with a link on the three
boards and a diff explaining every move (`impact/measured-values-diff-01.txt` to `-12.txt`).

**What reads what.**

1. *Conditions*: a condition its controller meets (a cost paid or a way the card was cast;
   raid's "if you attacked this turn"; "if you do" or "when you do" after a "you may" of theirs
   under no condition of its own) is priced at 0.9, any other at 0.5
   (`reads.effect_condition_owned`, `DeathLink.own_condition`, `ManaLink.own_condition`).
2. *Narrowings*: the catch-all splits into the shares E25 measured.
3. *Abilities that ask mana* are used at the measured rate for what they ask (`Board.activated`),
   not on half your mana.
4. *A trigger on your own creature dying or leaving* goes off at the measured rate a round
   (`rate_event`); a "leaves the battlefield" trigger on your creatures is now priced.
5. *Supplies* a cost spends are measured flows (graveyard, spare cards) and stocks past a reserve
   (lands past five, life above the winners' lower quartile).
6. *The spread of creature counts* replaces every Poisson reading (`Board.none_named`,
   `at_least`, `past_kept`); a creature in combat with the card is there whenever the use comes,
   and an ability of a creature card that is out counts your creatures with it among them.
7. *A planeswalker* stays on its own curve (`stays_as` "planeswalker").
8. *"With a counter on it"* takes the creatures the card marks itself where it places that
   counter (`deaths.counter_placements`, `impact.own_counters`).
9. *A card's number* is the best link within one ability and the sum over separate abilities
   (`sum_by_ability` over `deaths.ability_key`): a spell's modes, abilities that sacrifice the
   card as they are paid, its {T} abilities (CR 107.5), an Aura's abilities on the creature it
   enchants, and a trigger phase reads twice each share one key; a use from the hand (cycling,
   channel) is the alternative to casting. The hundred largest movers were read against their
   text; two residual double counts are in the backlog.
10. *Counts the board did not carry*: an opponent's hand, your lands, your lands of one basic
    type, the greatest power, by turn; devotion and the colours among your permanents by a stated
    proxy.
11. *Combat shares*: limited's on every board, Dan's decision after seeing the engine's.
12. *E15 corrected*: a kill of no fixed size 1.00, a fight 0.83.

**Every board input** (L limited, B Brawl, C Commander; "measured" names its script and output
under `~/mtg/tuner-work/cause-graph/impact/`; E25's are `e25_measure.py` pooled by `e25_pool.py`,
E24's `e24_measure.py`):

| input | L | B | C | source | decision |
|---|---|---|---|---|---|
| `reaches` (games lasting N own turns) | 8.9 turns | 9.2 | 10.5 | measured: `board_counts.py`; E17 `inputs-brawl-engine.json`; `reaches.py` | 2026-11-30 (phantom turn) |
| `survives_creature` | followed, 0.741 at 1 | steady 0.17 a turn | steady 0.25 | measured: `survival.py`; E20 `engine_survival.py` | 2026-11-29 |
| `survives_other` | 0.824 at 1 | L | L | measured (L); stated (B, C) | 2026-11-29 |
| `survives_planeswalker` | KM 0.774 / 0.643 / 0.531 / 0.446 / 0.382, then 0.14 a turn | KM 0.674 / 0.469 / 0.357 / 0.271 / 0.181 (rough) | L, stated | E25 item 9, `e25-09-planeswalkers.txt`; E24 H2 | **7** |
| `survives_rock` / `_mana_creature` / `_land` | measured | L | L | `rock_stay.py`, `land_stay.py`; stated (B, C) | 2026-11-30 |
| `creatures` / `your_creatures` | 1.61 / 2.10 | 1.36 / 1.92 | 1.64 / 2.73 | measured: `board_counts.py`; E17; E16 | 2026-11-29 |
| `arrivals` | 0.56 | 0.71 | 1.10 | measured: `arrivals.py`; E17; E16 | |
| `your_spread` / `their_spread` | by turn and pooled, 0 to 10+ | by turn (rough), 6+ at 7.0 | by turn (rough), 6+ at 7.0 | E25 item 8; E24 dumps, every count (`e24_spread_full.py`), the 6+ bin at limited's measured mean; `links/spreads.py` by `measured-values-tools/spread_tables.py` | **6**, review |
| `toughness_at_most` | measured | measured | measured | `toughness_tail.py` | |
| `cards_seen` | 16.8 | 16.8 | 18.8 | measured (L); scaled, stated (B, C) | 2026-11-28 |
| `removal_fraction` (line) / `wipe_line` / `removal_floor` | 0.2 (line 0.20) / 0.75 / 2 | 0.2 (0.20) / 0.75 / 2 | 0.5 (0.50) / 2 / 3.76 | the line a share of a plain kill spell with no level (`plain_kill`, timed: 1.00 a cast; the plain kill spell itself takes `kill_level`, but the line does not move with it: Dan's ruling B of 2026-12-01): Dan's 0.5 (C); the fitted 0.2 (L, B: the coordinator's reading); wipe as before; Commander's floor a stated stopgap ("the Commander floor's stopgap"), the two-player floor as before | 2026-12-03 |
| `timed_sweep` / `timed_sweep_delay` / `modal_sweep_share` | 1.233 / 2.79 turns / 0.747 (held out 1.261 / 2.87) | L | L | `cast_board.py` (26 sets, the corrected tidy tables: unchanged), rule C, read only inside the measured population (`_timed_sweep`); `modal_sweeps.py` (18 cards); delay unscaled, stated (B, C) | Dan, 2026-11-30 |
| `kill_level` | a timed single-target removal of an opposing creature, on every reading it has: 0.915 removed a cast, own turn with no attack (every cast pooled 0.937, biased up about 0.02 by attack turns). MEASURED on spells; CARRIED from kill spells to every other timed delivery (the card's own enters trigger, whose one clean card, Fear of Abduction, read 0.891 a cast, 0.947 of it; an ability counted once, a planeswalker's minus among them; an Aura on its host; a Saga chapter; a granted one-shot; a delayed, face-up or cast trigger); never a sweep, an edict or an untimed use | L, carried | L, carried | MEASURED, E31: `e31_kill_level.py` → `e31-kill-level.json` / `.txt`, cards in `e31-card-lists.txt` (35 clean card-sets, 32 cards, 20 sets, 302,655 casts; bootstrap 0.908 to 0.922; held out 0.989 number over measured); re-derived independently, `review-e31/rederive_e31.py` | Dan, 2026-12-01 |
| `spell_fight_share` | a fight spell's and a bite spell's share of `kill_level`: 0.96 (fights 0.960 on 13 cards and 190,948 casts; bites 0.956 on 23 cards and 665,198 casts; fight minus bite -0.025 to +0.045); a bite by the link's own facts, damage a creature deals itself none (`deaths._bites`: Cut Propulsion) | L, carried | L, carried | MEASURED, E31 (the same) | Dan, 2026-12-01 |
| `timed_bite` / `timed_fight` | a fight or a bite no spell delivers: 1.0 (a plain kill) / 0.867 of a plain kill per castable game; with the level carried, save by the card's own enters trigger (no level) | L | L | `per_game_casts.py`, `per-game-casts.txt` (bite 0.993, fight 0.652 / 0.751 per game, measured on spells), CARRIED; E31's enters-fight class (5 cards, 0.813 of the level) failed its held-out test and keeps this | Dan, 2026-11-30; 2026-12-01 |
| `arrival` (limited) | the share of seen copies cast in each round of own turn 1..21, by class (creature, other permanent, instant or sorcery, single-target creature removal spell, timed creature sweep; adventure spell faces tabled) and mana value 0..7+ | MEASURED (E29 v1.1, 25 sets, 246M seen copies; the removal and sweep rows E29 v1.2) | — | `e29_measure.py`, `e29_pool.py` → `e29-arrival.json`; `e29_board_tables.py` → `data/arrival.json` | Dan, 2026-11-30 / 12-01 |
| `arrival` (Brawl, Commander) | the same, MODELLED from each board's reaches, cards seen and mana with limited's hold carried (the point of a band: no hold / limited's / twice; mana value 7+ limited's measured row) | — | STATED (modelled) | `e29_pool.py` `model_boards`, `e29_board_tables.py` | Dan, 2026-12-01 |
| `stay_by_copy` | limited's COPIES of a creature or another permanent whose own cast stint is in play at the end of own turn s + k, among those cast on own turn s whose game reaches it, by class, mana value 0..7+ and s (cost-feature cards and Rooms left out; a mana value under 200,000 seen copies pooled toward 3: other 0 / 1 and 6 / 7; null under 200 copies reaching); mana creatures, rocks and planeswalkers keep their curves; tokens and lands (`other_land`) keep E29's stay and, for lands, the other-permanent arrival (not a land's own) | MEASURED (E32's stay; 25 sets, 99.4M creature and 20.5M other seen copies, 3,844 and 1,233 card-sets); creature mana value 0 CARRIED from 1 (no copies) | — (their own stays) | `e32_stay_table.py` over the fact tables (`card_groups.e89d2565`) → `data/stay.json`, `e32-stay-table.txt` / `.json`; every cell the review's (`review-e32/out/alt.json`) to 1e-6 | Dan, 2026-12-01 |
| `stay_by_cast_turn` | E29's stay by class (the card's id, pooled over mana value): since 2026-12-01 read only where `stay_by_copy` has no cell, for a token a card makes, and for a land read as another permanent | MEASURED | its own curves | `e29-arrival.json` `after_arrival.stay_by_cast_turn` | E29 v1.1; Dan, 2026-12-01 |
| `your_mana` (limited) | lands and mana permanents, E24's definition (start of turn N + 1) | MEASURED (E29 section D) | E24 | `data/arrival.json` `limited_mana` | E29 v1.1 |
| `presence` | a narrowed timed kill of what a creature IS (colour, colour count, type, keyword, supertype, card type, an or of them, measured as the or): the share of games the opponent has a matching creature in play from the kill's cast on over any creature (87 tokens; 1 at 0, a card of the sets meeting it; Goblin-or-Orc, Reflection, Sliver, horsemanship absent from the 26 sets: main's share) | L, `1 - (1 - p)` | L, `1 - (1 - p)^3` (stated) | `m9_presence.py`, `m9-presence.txt`, `data/narrowing_presence.json` (every game, `strict_only`, E29-weighted) | Dan, 2026-12-01 ("Measured presence for identity kinds") |
| `sacrifice_conditional` | an own condition that gives up a creature of yours (`DeathLink.gives_up`), 0.768 of the reading with the condition at 1 (the rest of the own group 0.88); read divided by `kill_level` where the kill takes it (superseded on 2026-12-02 by the one condition value, the amendment "one value for every condition"): the field is deleted | L (carried) | L (carried) | STATED since 2026-12-01: first measured by `sacrifice_kinds.py`, `sacrifice-kinds.txt` (10 cards, 66,493 casts) on the own rule's biased count; E31 could not measure it again (Q2b failed leave-two-out and its held-out test) | the sixth review; Dan, 2026-12-01 |
| `counted_sweep_share` | a sweep sized by a count the board has no figure for, 0.817 of a plain full sweep per cast | L (carried) | L (carried) | `counted_sweeps_measure.py`, `counted-sweeps-measure.txt` (5 cards, 21,516 casts) | the fifth review, 2026-12-01 |
| `timed_named` / `timed_named_k` | a narrowed timed kill's kind's per-game figure over a plain kill, read at most 1 (20 kinds; flyer-only's 0.334 confounded, not read); any other kind the curve `1 - (1 - s)^k`, k 6.62 FITTED, not measured (least squares on 17 kinds with s from 0.177 up, three kinds of five cards setting it, five at a stated s; an extrapolation below 0.177); INTERIM: where s rests on a stated default (`names_stated`) main's share, no curve; several narrowings the smaller; more opponents `1 - (1 - s)^(k x P)` and `1 - (1 - f)^P` (stated); combat-only kills and the combat narrowings (`BlockingSource`, `DealtDamageThisTurn`) keep main's reading | L (curve on its own s) | L (curve, raised for three opponents) | `narrow_kinds.py`, `narrow-kinds.txt`; `m7_m8.py`, `m7-m8.txt` (fitted) | Dan, 2026-11-30 ("Measured by kind"; M7); interim rule, the sixth review |
| `token` | 0.18 | 0.26 | 0.29 | measured: `narrowing_shares.py`; E17; E16 | |
| `one_colour`, `flying`, `legendary`, `mana_value_at_most`, `power_at_most` | measured | L | L | `narrowing_shares.py`; stated (B, C) | 2026-11-29 |
| `artifact` | 0.094 (was 0.101) | L | L | E25 item 2, `e25-02-narrowing.txt` | **2** |
| `colourless` / `multicoloured` | 0.188 / 0.098 | L | L | E25 item 2 | **2** |
| `even_mana_value` | 0.632 (a chosen parity: the larger, stated) | L | L | E25 item 2 | **2** |
| `historic` / `enchantment` | 0.177 / 0.044 | L | L | E25 item 2 | **2** |
| `entered_this_turn` / `_yours` / `controlled_since_turn_began` | 0.348 / 0.024 / 0.652 | L | L | E25 item 2 (the opponent's turn; yours, for a use at sorcery speed) | **2**, review |
| `one_subtype` | 0.05 | 0.05 | 0.05 | stated | **2** (kept) |
| `other_narrowing` (the true remainder) | 0.5 | 0.5 | 0.5 | stated | **2** |
| `with_counter` | 0.2, or the card's own placements | same | same | stated; own placements read | **8** |
| `victim_creature` | 0.25 | 0.25 | 0.25 | stated | 2026-11-29 |
| `blocked` / `blocks` / `attacking_in_an_attack` / `blocking_in_an_attack` | 0.25 / 0.10 / 0.69 / 0.21 | L | L | E20 `combat_shares.py`; stated (B, C; E24's measure the pilot) | **11** |
| `attack_rate` | 0.42 | L | L | E20; stated (B, C) | **11** |
| `unsized` / `fight` | 1.00 / 0.83 | same | same | E15 corrected: `kills_per_cast_v2.py`, `e15-recheck.txt` | **12** |
| `own_conditional` / `conditional` | 0.86 / 0.67; read divided by `kill_level` where the kill takes it, so a conditional kill does not move (superseded on 2026-12-02 by the one condition value, the amendment "one value for every condition"): `own_conditional` is deleted, `conditional` 0.70 multiplies the level | same | same | STATED since 2026-12-01: first measured by `cond_kinds.py`, `cond-kinds.txt` (26 sets, the own rule's casts, a count since found biased: 17lands-tidy `TRAPS.md`); E31's condition classes failed its rule (one card each, or Q2b's spread) | Dan, 2026-11-30; 2026-12-01 |
| `spare_mana` | 0.5 | 0.5 | 0.5 | stated. Superseded for activated abilities by the use rate (the `use_grid` row below, Dan's rulings of 2026-11-30); still read by an X in the cost, a land's {T}-only ability and activations from the hand | as before |
| `activations` (recorded, read by neither number) | 0.193 / 0.134 / 0.162 / 0.139 / 0.088 (rough) | L x 0.213 / 0.138 | L x 0.276 / 0.138 | `measured_activations.py`, `measured-activations.txt` ({T} kept, one population); E24 G2 | **3**: superseded by E28's use rate (the `use_grid` row below); recorded, unread |
| `use_grid` / `use_free` / `uses_when_used` (the use rate) | a repeatable activated ability's turns with a use by mana cost and mana left; a cost with no mana by kind; uses on a used turn (one where the cost holds {T}, CR 107.5) | L, CARRIED (stated) | L, CARRIED (stated) | MEASURED for limited on E28 v5.1's population, `e28_use_grid.py` (pumps, draws, equip, crew and the like); for removal CARRIED: none of the 26 sets has a creature with a repeatable {T}-only kill, so Visara, Royal Assassin and Masticore read a rate pooled from other abilities | Dan, 2026-11-30 |
| `second_copy_seen` | a cost discarding another card of the same name (grandeur): 0.029 of games see a second copy (uncommons; rares 0.010, mythics 0.005, Skoa 0.024); none in a singleton deck | — (singleton) | — (singleton) | MEASURED: `second_copy.py`, `second-copy.txt` (17Lands strict games, 26 sets) | the eighth review, 2026-12-01 |
| `event_rate` (any other trigger event) | 0.5 | 0.5 | 0.5 | stated | **4** (kept) |
| `your_deaths` / `your_leaves` | by turn, 0.313 / 0.397 a round pooled | 0.202 / 0.307 | 0.473 / 0.593 | E25 item 4, `e25-04-own-creatures-leaving.txt`; E24 D (fit) | **4** |
| `graveyard_per_turn` | by turn, 0.62 a round (rough) | 1.09 | 1.04 | E25 item 5; E24 F (fit) | **5** |
| `spare_cards` | by turn, 0.27 a turn (land cards past five) | L | L | E25 item 6 (owner's rule); stated (B, C) | **5** |
| `your_lands` / `lands_kept` | by turn / 5 | by turn / 5 | by turn / 5 | E25 item 10; E24 I (fit); 5 stated | **5**, **10** |
| `your_life` / `life_kept` | by turn / 10 | by turn (rough) / 12.5 | by turn (rough) / 20 | E25 item 7 (winners' lower quartile 10); E24 E; half the starting life stated (B, C) | **5** |
| `spare_land`, `_two`, `_three` | measured | L | L | `land_stay.py`; stated (B, C) | 2026-11-30 |
| `land_drop` | measured | L | L | `land_drop.py`; stated (B, C) | 2026-11-30 |
| `their_artifacts` / `_enchantments` / `_lands` | measured | measured | measured | `opponent_permanents.py` | 2026-11-30 |
| `their_hand` | by turn | by turn (rough) | by turn (rough) | E25 item 10; E24 F | **10** |
| `your_greatest_power` / `all_greatest_power` (turns with a creature) | by turn | 2.96 / 3.36 (rough) | 4.42 / 5.47 (rough) | E25 item 10 (printed power); E24 I; the turns with none from the spread unless the card is a creature that is out | **10**, review |
| `devotion_per_land` | 0.5 x your lands x colour share | same | same | stated, for the owner | **10** |
| colours among your permanents | the card's own colours | same | same | stated | **10** |
| `tapped_land_cost` / `tapped_land_net` | 1.09 / 0.95 | L | L | E25 item 11a, `e25-11a-tapped-land-turn.txt` (read by nothing yet) | recorded |
| `TRIBE_SHARE`, `SACRIFICE_SHARE`, `EXTRA_LAND_TURNS`, `UNCOUNTED`, `X_COST_VALUE` | 0.5, 0.5, 2, 1, 3 | same | same | stated | 2026-11-29 / 30 |

**How much moved** (Commander, the removal number on opponents' creatures, cards moving by more
than 2%; the removal line and the wipe line crossed up / down): 1 conditions 130, +50 / 0 and +7 /
0; 2 narrowings 35, +1 / 0 and 0 / -3; 3 activations 190, 0 / -56; 4 own creatures 7; 5 supplies
17, 0 / -1; 6 spread 3,773, +4 / -87 and +2 / 0; 7 planeswalkers 8; 8 own counters 6; 9 sums 92,
+2 / 0; 10 counts none (the mana number: 13 cards); 11 none; 12 unsized and fight 261. Over all
twelve, 4,711 Commander-legal cards counted toward Commander's removal row and 4,624 do now; the
wipe row went from 627 to 633. The five precons the removal fixes were checked on read 3.60,
3.84, 5.55, 2.75 and 3.40 expected removals a game before and 3.58, 3.83, 5.29, 2.74 and 3.38 now,
against the floor of 5. The largest falls are priced activations (Shattergang Brothers 9.51 to
2.93, Contested Cliffs 6.07 to 1.10); the largest rises, abilities added (Eye of Singularity 4.92
to 9.83, Festering Evil 3.65 to 6.69), conditions of one's own (Desolation Giant 2.46 to 4.42) and
a narrowing now read (Defiler of Souls 0.27 to 3.34).

**Stated for the owner, and limits**: the backlog's "What the measured values left".

## Amendment, 2026-12-01: the measured level of a timed kill

E31 measured what a timed kill takes a cast, and what a condition or a fight costs it, to a checked
plan (`~/mtg/tuner-work/cause-graph/drafts/plan-e31-kill-level.md`, its check
`drafts/plan-check-e31.md`), and was re-derived independently (`drafts/review-e31.md`: its per-set
figures reproduced exactly on FDN and OTJ). Results in `e31-kill-level.md`; scripts and outputs
`impact/e31_*.py`, `e31-kill-level.json` / `.txt`, `e31-card-lists.txt`. The unit throughout:
opposing creatures removed per cast, over every single cast.

**Dan's rulings.**

1. *A timed single-target kill takes the measured level*, `Board.kill_level` 0.915: what a clean
   single-target kill spell (destroy or exile target creature, no condition, narrowing, mode or
   return: 35 card-sets, 32 cards, 20 sets) removes a cast on its player's own turn with no
   attack, 302,655 casts (bootstrap 0.908 to 0.922). Every cast pooled reads 0.937, which the
   draw-spell placebo shows biased up about 0.02 by attack turns. One figure, not split by
   instant or sorcery (the split is timing, not the card). It replaces 1.0.
2. *A fight spell and a bite spell take one share of the level*, `Board.spell_fight_share` 0.96
   (fights 0.960 on 13 cards and 190,948 casts; bites 0.956 on 23 cards and 665,198 casts; the
   two are not told apart, -0.025 to +0.045). It replaces 0.867 for a fight and 1.0 for a bite.
   A creature that fights (or bites) when it enters keeps today's reading, `timed_fight` 0.867 /
   `timed_bite` 1.0 with no level: that class (5 cards, 0.813 of the level) failed its held-out
   test.
3. *The condition shares keep their values and are stated*: `own_conditional` 0.86,
   `sacrifice_conditional` 0.768, `conditional` 0.67 were measured on a count since found biased
   (the own rule drops the casts on which a "you may ... When you do" option was taken), and E31's
   condition classes failed its rule, so they could not be measured again. They were measured over
   the number with no level, so they hold it: where the kill takes the level they are read divided
   by it (`_chance`'s `level`), and a conditional kill's number does not move (superseded on 2026-12-02 by the one condition value, the amendment "one value for every condition").

**Two rulings on the review** (Dan, 2026-12-01, `drafts/review-kill-level.md`). A. The level is
CARRIED from kill spells to every timed single-target removal: the card's own enters trigger, an
activated ability counted once (a planeswalker's minus among them), a removal Aura on its host, a
Saga chapter, a granted one-shot, a delayed, face-up or cast trigger. B. The removal line holds
where it was: `plain_kill`, the line's yardstick, is the plain kill spell with the level at 1
(Commander 0.43, Brawl and limited 0.16). The level corrects how much a kill spell removes; it is
no evidence that a card which takes no level is removal.

**Where the level is read** (`impact._levelled`, `per_use`): a timed use (`timed`) of one
opponent's side, `"theirs"`, that takes one creature a target (no sweep, no edict, no permanent
its victim picks), on every reading `per_use` gives it: aimed (`Board.timed_takes`), main's share
for a combat narrowing or one resting on a stated default (the review's finding 1: before the
fix these read above a plain kill spell; a narrowing cannot make a kill better than a plain
one), one target per opponent, a random target. Measured on spells, carried to every other
delivery (ruling A), save a fight or a bite by the card's own enters trigger, which keeps its
reading (ruling 2). Sweeps, edicts and untimed (repeatable) uses take none. On main's-share
readings a fight or bite spell takes the level and not the share, as main read no fight share
there (Dissension in the Ranks, Rivals' Duel, Mutiny, Breaking of the Fellowship). The inputs relative to a plain kill multiply it and
take nothing twice (the plan check, section 4, confirmed in the code): a narrowed kind's figure,
the presence table and the curve (`found` in `aimed`), `unsized` and the size shares
(`_big_enough`), and the arrival rows, which are cast shares (`cast_by`). A bite is a bite by the
link's own facts (`deaths._bites`): damage a creature deals to itself, phase's `damage_source:
Target` on the `ParentTarget` ("Target creature deals damage to itself equal to its power" — Cut
Propulsion, and 12 more cards at v0.133.0), needs no creature of yours and is no bite; Cut
Propulsion reads as a plain timed kill of no fixed size, an over-read: it kills only a creature
whose power is at least its toughness, a share the board does not carry (the backlog). The review's other bite-class cards whose
damage can hit a planeswalker, a battle or any target (Bite Down, Hard-Hitting Question, Piercing
Exhale, Cosmic Hunger, Self-Destruct) are bites by structure and take the share.

**How much moved** (every Commander-legal card's removal number on main 4db5fbde and with the
review's fixes and rulings A and B, by its best link's group; `drafts/kill-level/kill-compare.txt`,
dumped by `kill_level_dump.py`, compared by `kill_level_compare.py`). On limited, by 0.915: clean
kills (1,308), narrowed kills (284), enters kills (373), main's-share narrowings (150), one target
per opponent (16), a random target (1), and by ruling A timed activated abilities (424), Auras
(96), Saga chapters (32), granted one-shots (28), delayed (10), face-up (12) and cast triggers (9),
other own-moment triggers (25), and fights and bites no spell delivers (19). By 1.000: the three
conditional groups (44, 61, 18), sweeps, edicts, a permanent its victim picks, repeatable uses
and enters fights. Fight spells 1.013, bite spells 0.878. Outside its group's ratio by more than
0.005: 30 cards on limited, 29 on Brawl, 34 on Commander: each board's 25 / 24 / 29 multi-link
cards whose number sums or caps another ability, four fight or bite spells read on main's share
(the level, no share: 0.915) and Spirit Flare (a conditional bite: 1.000). Every timed
single-target kill keeps its order against the plain kill spell: on each board the count of
levelled cards above it is main's. Only the groups that take no level rise against it (limited:
edicts 86 to 117, repeatable 28 to 44, sweeps 470 to 484, enters fights 4 to 8, conditional own 2
to 9). The removal line is main's (0.16 / 0.16 / 0.43); no card crosses it or the wipe line
because of the line. Cards that leave the removal row because their own number fell by the level:
Infernal Reckoning and Marjhan (limited), Infernal Reckoning and Steadfast Armasaur (Brawl),
Gremlin Mine (Commander); none joins it, and the wipe row is unchanged. The standing check a1
(clean kills per copy seen, number over measured) moves from 1.066 / 1.036 to 0.975 / 0.948,
inside its band of 0.90 to 1.11 on both measures.

## Amendment, 2026-12-01: the stay per copy (E32)

E32 measured the turns a permanent is in play per seen copy, by cast turn, as a query over the
17Lands fact tables (`~/mtg/tuner-work/cause-graph/e32-presence.md`; plan
`drafts/plan-e32-presence.md`, its check `drafts/plan-check-e32.md`), and was re-derived
independently by another method (`drafts/review-e32.md`; scripts and outputs
`impact/review-e32/`). The unit throughout: own turns 1 to 20 at whose end a copy is on the
battlefield, per SEEN copy (a copy never cast counts 0), limited, 25 sets.

**The fault.** The tuner's turns out compose the measured arrival, the reaches and a stay, and
the stay carried the gap (a Shapley split of the three pieces). E29's stay (`stay_by_cast_turn`)
was pooled over mana value and counted the card's ID as still in play, so another copy, or the
same card returned, kept it "alive": creatures of mana value 3 to 6 read 2.375 / 2.045 / 1.761 /
1.373 turns against 2.287 / 1.920 / 1.570 / 1.278 measured per copy (3.8 / 6.5 / 12.2 / 7.4%
long; mana value 1 and 2 were right, 3.392 / 2.804 against 3.382 / 2.787). The review found
E32's own decision rule (J in three cells) decided by set-to-set noise, and that fixing the one
wrong piece reproduces the measure everywhere.

**Dan's ruling.** Rebuild the stay for all creatures and other (non-creature, nonland)
permanents on limited per COPY, by class, mana value and cast turn, composed with the tuner's own
arrival and reach as before. Not in it: mana creatures and rocks keep their curves
(`survives_mana_creature`, `survives_rock`: separate faults, in the backlog), as do
planeswalkers, lands and tokens; Brawl and Commander keep their steady-rate stays (nothing is
measured there); `on_curve` boards keep the composed path; the arrival and reach tables are
untouched.

**The table** (`Board.stay_by_copy`, `data/stay.json`, written by
`impact/e32_stay_table.py`, its output `e32-stay-table.txt` / `.json`; queries over the fact
tables through `replay_tidy.facts(card_groups="e89d2565")`, one set a process, pooled in DuckDB).
Every seen copy of a card whose tuner class is creature or other (front face no land), cost-
feature cards and DSK's Rooms left out, as E32 left them; cast turn s the ceiling of its cast
position; paired to its own cast stint by the fact tables' rule; the share whose stint is in play
at the end of own turn s + k among those whose game reaches it, k = 0 to 20 - s. A mana value
under 200,000 seen copies is pooled with its neighbour toward 3 (other 0 / 1 and 6 / 7; a
creature of mana value 0 has no copies and takes mana value 1's row: CARRIED, not measured); a
cell with under 200
copies reaching is null and falls back to today's reading, E29's stay by class, then the board's
curve (the null cells hold at most 0.003 turns a seen copy; E29's cells are what the review's
corrected composition fell back to). 99.4 million creature and 20.5 million other seen copies,
3,844 and 1,233 card-sets. Every cell equals the review's corrected stay to 1e-6. Its shape
against E29's, the share still in play k turns after the cast, pooled over cast turns:

| creature mana value | k = 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| 1 (per copy \| E29's) | 0.809 \| 0.793 | 0.704 \| 0.686 | 0.609 \| 0.595 | 0.519 \| 0.512 | 0.434 \| 0.437 |
| 3 | 0.693 \| 0.707 | 0.547 \| 0.572 | 0.433 \| 0.464 | 0.342 \| 0.378 | 0.273 \| 0.311 |
| 5 | 0.638 \| 0.683 | 0.480 \| 0.541 | 0.361 \| 0.435 | 0.277 \| 0.356 | 0.221 \| 0.298 |

**Where it is read** (`impact._still_out`, the one reader): a creature or another permanent of a
mana value, by the same mana value the arrival row is read at (`turn_weights`,
`arrival_profiles`, the use-rate loop of `use_turns`, `leave_turns`). That value is `start`, the
later of the card's mana value and its ability's mana (and the mana number's `hosted` / `delay`),
not the copy's own mana value, so a cheap creature with a costly ability reads a bigger
creature's stay, 6 to 11% short: Nin, the Pain Artist 0.5230 before, 0.4472 now, 0.5405 with its
own mana value; Plaguebearer 0.3623, 0.3415, 0.3663. Keyed by the copy's own mana value, 17 card
numbers of 32,573 cards would change (`impact/review-stay/rs_keyed.py`); an X card read on its X
(Orochi Hatchery) is arguably right as it is. Which key is the owner's decision (the backlog). A
token the card makes (`turn_weights` / `leave_turns`' `token`: `mana_impact._lasting` and a made
token's own death) keeps E29's stay. A land is read as another permanent (`stays_as`'s
`other_land`): its numbers are identical to before, but "as before" is the other-permanent
arrival row and E29's other stay, not a land's own; the table's population has no lands.

**What it reads.** `turns_out` on limited per seen copy, through what real cards are read as,
against E32's measured turns in play (cost-feature cards out): creatures of mana value 1 to 7
3.396 / 2.771 / 2.271 / 1.925 / 1.614 / 1.283 / 1.310 against 3.423 / 2.794 / 2.291 / 1.941 /
1.604 / 1.290 / 1.321 (-0.8% to +0.6%); other permanents of mana value 0 / 1 (pooled by seen
copies), 2, 3, 4, 5: 3.005 / 3.112 / 2.880 / 2.233 / 1.774 against 2.993 / 3.104 / 2.865 / 2.213 /
1.760 (+0.3% to +0.9%); 6 / 7 1.433 against 1.402 (+2.2%, known when ruled). The review's cards
through the public entries on limited: Prodigal Pyromancer's removal number 0.2626 to 0.2457
(-6.4%), Kumano, Master Yamabushi's 0.1617 to 0.1410 (-12.8%); Llanowar Elves' `mana_made`
2.945 and Mind Stone's 3.779, unchanged. These matches are CONSISTENCY, not evidence: the table
is J / R over the very copies E32 counts, so arrival x reach x stay recovers E32's figure save
where the tuner's arrival and reach differ, and cannot show a wrong stay (`drafts/review-stay.md`
finding 4). The standing check a2 says so (CONSISTENCY, within 2%; it was E29 section F against
E29's own tables, within 8%). The held-out version is a2h (review-e32's B3): for each set, the
stay fitted on the other sets composed with that set's own arrival and reach, against that set's
measured turns in play; median of measured over composed in [0.95, 1.05] and no more than 19 of
25 sets on one side, bands fixed 2026-12-01. Creatures of mana value 1 to 7 pass (medians 0.951
to 1.007; 11 to 15 of 24 or 25 sets below 1); other permanents 0 / 1, 2, 4 and 6 / 7 pass (1.012
to 1.049); other permanents of mana value 3 and 5 FAIL on the median (1.067 and 1.064; above 1
in 14 of 25 and 14 of 24 sets, ranges 0.737 to 1.206 and 0.632 to 1.425). Held out, the stay of
those two cells reads short.

Main's stay on the same test (`drafts/stay-table/a2h_compare.py`, output `a2h-compare.txt`:
main e89d2565's own `_still_out`, E29's stay, against the stay per copy fitted on the other sets;
the same per-set arrival and reach, sets and bands). The comparison is not symmetric, and it
favours main: E29's stay was fitted on every set, the tested one included, while the stay per
copy never sees the set it is tested on. Each cell: the median of measured over
composed, the sets above / below 1, and the verdict:

| class and mana value | OLD (main) | NEW (per copy) |
|---|---|---|
| creature 1 | 0.993, 10 / 15, PASS | 0.995, 10 / 15, PASS |
| creature 2 | 0.994, 12 / 13, PASS | 1.007, 13 / 12, PASS |
| creature 3 | 0.953, 7 / 18, PASS | 0.995, 11 / 14, PASS |
| creature 4 | 0.948, 4 / 21, FAIL | 1.006, 14 / 11, PASS |
| creature 5 | 0.911, 1 / 24, FAIL | 0.997, 12 / 13, PASS |
| creature 6 | 0.927, 4 / 21, FAIL | 0.993, 11 / 14, PASS |
| creature 7 | 0.900, 6 / 18, FAIL | 0.951, 9 / 15, PASS |
| other 0 / 1 | 0.852, 10 / 15, FAIL | 1.020, 14 / 11, PASS |
| other 2 | 0.983, 11 / 14, PASS | 1.012, 13 / 12, PASS |
| other 3 | 1.099, 17 / 8, FAIL | 1.067, 14 / 11, FAIL |
| other 4 | 1.056, 14 / 11, FAIL | 1.018, 14 / 11, PASS |
| other 5 | 0.981, 10 / 14, PASS | 1.064, 14 / 10, FAIL |
| other 6 / 7 | 1.040, 9 / 7, PASS | 1.049, 9 / 7, PASS |

Main's stay fails 7 of the 13 cells on that test, the stay per copy 2, and the new one is nearer
1 in 10 of the 13 (main's is nearer at creature 2, other 5 and other 6 / 7). It is worse held out for other permanents of mana value 5 (1.064 against main's 0.981) and
still fails at mana value 3 (1.067; main 1.099). With Auras left out of both the fit and the test
(18.9% of other 3's seen copies, 13.1% of other 5's), other 5 passes (new 1.049, main 1.016) and
other 3 does not (new 1.071, main 1.128): the mix of kinds explains part, and something else
remains unexplained at mana value 3. The standing checks carried both as known failures until
the same day, when the check's fixed band (0.95 to 1.05) was replaced by one sized to each cell's
own sampling error: a cell fails when 1.0 lies outside the 95% bootstrap interval of its median
over sets AND the median is further than 0.03 from 1. Both cells then pass (other 3: 1.067,
interval 0.965 to 1.115; other 5: 1.064, interval 0.871 to 1.188): they were inside their own
noise. The rule still fails every creature fault of main's old table (creature 5: 0.911, interval
0.888 to 0.956), but it cannot see a 5 to 15% fault in an `other` cell, whose sets scatter two
to three times as far as creatures' (`impact/standing-checks-4cb79202.txt`).

**How much moved** (every Commander-legal card with a removal, body or mana link, 10,146, before
and after, at full precision: `drafts/stay-table/stay_dump.py`, `stay_compare.py`,
`stay-compare.txt`). Brawl and Commander: no number of any card differs, nor any `turns_out`.
Planeswalkers, lands, mana on the rock, mana-creature and land curves and every one-shot spell:
identical on every board, save two creatures whose best mana link reads the card's own creature
stay (Goldspan Dragon's and Roxanne, Starfall Savant's tokens made on an attack). On limited,
removal numbers moved on 593 of 4,938 cards, bodies on 1,200 of 2,676, mana on 188 of 1,818. By
group, the mean ratio after over before of a repeatable best link: creatures of mana value 1 to 7,
removal 1.003 / 0.983 / 0.946 / 0.920 / 0.891 / 0.921 / 0.927, bodies 1.002 / 0.987 / 0.951 /
0.929 / 0.904 / 0.929 / 0.939; other permanents, removal 0.932 / 0.980 / 1.030 / 1.029 / 0.935 /
0.985 / 0.966, bodies 0.829 / 0.968 / 1.032 / 1.032 / 0.904 / 0.982 / 0.996. Groups whose best
link is a one-shot move by 0.9985 to 1.0001 (removal) and 0.997 to 1.003 (mana): a card's number
adds up all its links, so a card with a one-shot best link moves mostly through another,
repeatable link (Aerial Extortionist's enters link is unchanged at 0.66779 while its
combat-damage link went 0.48713 to 0.44566; Electric Seaweed and Knight of the Mists likewise:
the review's `rs_probe.py`), and a one-shot link itself moves only when it waits on the card's
own leaving (`leave_turns`). The 1,297 card-numbers more than 0.01 from their group's mean each
have a reason in `stay-compare.txt`, tested by running the code (`drafts/stay-table/
stay_reasons.py`: the link values before and after, the stay re-keyed by the card's own mana
value, the per-use and per-mana-use values by turn; the earlier reasons were pattern guesses,
28 of 100 sampled false, among them "read at a higher mana value" and the inverted "more / less
than its class"): the class and mana value's turns out from the cast, to
0.0005 (371), or from the turn after, summoning sickness or a passed step (134); an activated
ability at the measured use rate by the mana left each turn (298); each removal use read on its
turn's measured creature counts (79); each mana use worth what it gives from its turn on (50); a
trigger at an event's rate by turn (25); its links added up, a moved link with unmoved ones (20);
a one-shot on the card's own leaving (19); the stay keyed by `start` (15 of the 17); unchanged
(259: no link moved, its mana links on their own curves, 181; no link reads its own stay, 78);
not explained (27: 22 removal numbers, most of them effects that lower toughness, such as Elesh
Norn, Grand Cenobite and Kaervek, the Spiteful; 4 mana; 1 bodies). Rows on limited: nine cards
leave the removal row as their number falls below the line (Akoum Hellkite, Fallen Ferromancer,
Flowstone Overseer, Kumano, Master Yamabushi, Rathi Assassin, Spitting Hydra, Subterranean
Spirit, Suncrusher, Super-Skrull); none joins it, and the wipe row is unchanged.

**What it leaves** (`drafts/review-stay.md`, backlog rows). (1) "Other permanent" is one stay row
over kinds whose stays differ about twofold: per-copy stay at k = 3, FDN mana value 0 / 1, Auras
0.452 against Equipment 0.958 and enchantments 0.938; BLB's Food-like artifacts 0.242 (mana
value 0 / 1), its artifacts 0.323 against Equipment 0.944 (2). A non-creature card moves with its
row's mix, not with what it is: Wild Growth and Utopia Sprawl's mana -16% (3.583 to 3.006),
Hermetic Study -3.4%, Goblin Bombardment -3.0%, Rod of Ruin +3.7%, Sword of Fire and Ice +3.5%;
neither the old row nor the new one is right for a kind that stays. A stay by kind needs its own
plan. (2) The stay is keyed by `start`, not the copy's own mana value (above): 17 card numbers,
an owner decision. (3) Lands still read the other-permanent arrival and E29's stay. (4) A
creature of mana value 0 reads mana value 1's row, carried. (5) Two early-cast cells are
implausible, at about 4e-5 of an arrival: creature mana value 2 cast on own turn 1 (0.12 in
play at k = 0) and 3 on own turn 1 (0.028, 463 copies). (6) Tokens keep E29's id-presence stay.
(7) Possible, unchecked: back-face ids hold user stints (SIR 93,141, MOM 848,590), so a
transforming double-faced card may end its front copy's stint when it transforms
(`17lands-tidy/TRAPS.md`; shared by E32 and E29).

## Amendment, 2026-12-01: the card family's links

The third family, read the way the mana family was before its number existed:
`links/draws.py` gives one `DrawLink` per way a card's own text can put a card at a
player's disposal, or let them choose among cards, as facts and no verdict. **No
number, row or search reads the links yet**: the `card_draw` role, its row and its
search (`ROLE_SEARCH["card_draw"]`, the `card-draw` preset) are untouched, and no
existing test's expectation moved.

**The routes**, each with the rule it rests on, looked up with `rules-lookup`:

| route | rule | what it reads |
|---|---|---|
| `draw` | CR 121.1 ("putting the top card of their library into their hand") | `Draw`; connive (701.50a: "draws a card, then discards a card"); a gift of a card (702.174e, to an opponent by 702.174a); becoming the monarch (725.2: "At the beginning of the monarch's end step, that player draws a card"; `title: monarch`, the draw repeating while the title is held: a fact, no rate) |
| `to_hand` | CR 121.5 (a move "without using the word 'draw'" is no draw) | a search to hand (701.23a), a dig's kept cards, a return from a graveyard or exile, a wish from outside the game (108.3b), an explore's land (701.44a), discover (701.57a), learn (701.48a), a reveal-until, a pile split, a search or reveal another player splits (`chooser`), a return of chosen graveyard cards (a `Bounce` of graveyard cards) |
| `play` | CR 601.3 + 116.2a (a cast needs an effect that allows it; a land played "from the zone it was in"); glossary "Play" | an exile off the top of a library with a play permission in the same ability (impulse), the top of a library (a static, CR 401.5), cards a linked ability exiled (607.2a), cascade (702.85a), hideaway (702.75a) |
| `token` | CR 111.2 with the token's own subrule | a Clue (111.10f; investigate 701.16a), a Blood (111.10g), a Map (111.10s) |
| `select` | CR 701.20e ("look at one or more cards") | scry (701.22a), surveil (701.25a), clash (701.30a), look and reorder, a tutor to the top or a card put on top (401.4) |

A play from a graveyard (flashback, escape, a graveyard-cast static) is not this family:
it is the card's own reuse or the recursion row's. A permanent returned to a hand (a
bounce) is the leave family's.

**A link's facts** (the fields of `DrawLink`): route, rule and verb; who gains (`whose`:
yours, each player, only others, a player the controller picks, the controller of an
object the ability names, a player whose side the parse doesn't say; `also` for "you and
target opponent each draw"); the amount (`amount`, `amount_kind` fixed / up to / X /
counted / open / unknown, `counts` the quantity counted); for a dig `looked` and the kept
`amount`; what leaves the gaining player's hand in the same ability (`discards` with
`discard_when` before / after / cost and `discard_random`, `returned` for a put-back,
`hand` for a wheel's whole hand to the graveyard or the library, `per_discarded` where
the draw counts what was discarded, `keep_for_life` for Sylvan Library); `filters`, the
cards seen or swapped beyond what is kept (ruling 3 below); where the cards come from
(`from_zone`, and `source` where it is another player's library); for a play, the window
(this turn, until the end of the next turn, until a later step, while the card stays, a
later turn, no end, only while the ability resolves), `free`, `play_mode` play or cast,
`narrowed`; delivery and repeatable as the other families say them; conditional and
whose condition, optional, `opponent_decides` (an opponent may pay or choose to stop
it: Rhystic Study, Palantír of Orthanc); the cost (`mana_in`, `tap`, `costs` one word a
leaf, `life_paid`, `life_lost`), `spends_itself` and `from_hand` (cycling, CR 702.29a,
spends the card from the hand: an alternative to casting it, the `hand:` key of
`deaths.ability_key`); a replacement's `replaces` and `replaces_whose` (CR 614.11;
dredge, CR 702.52a, read as the return it is); the trigger's `rated_by` for a draw
trigger (`reads.drawing_players`); the `mode` of a modal spell or ability; `back_face`;
`unpriced`, the conservative rule's words; `chooser` (who splits a search or a pile),
`discarded_later` (Memory Jar's end-step discard), `target_side` (for a gain by the
controller or owner of an object the ability names, whose that object can be: any
player's, only an opponent's, only yours — the nearest object the ability names by a
filter, read by the shared filter reads; Deadly Cover-Up destroys all creatures before
the exile whose owner draws, so the ability's leave links are not the read),
`compensates` (that object is one the same ability removed or countered), `title`. Whose draw it is is two fields, read
together: phase writes "each other player draws a card" as a draw by `Controller` under
its ability's `player_scope: Opponent`, "its controller investigates" an investigate
under `ParentObjectTargetController`. The shared read is `reads.instruction_player`
(an instruction's player slot with its wrapper's `player_scope`; a trigger's "that
player" by `reads.triggering_actor_side`: on an attack the attacking player,
phase's `valid_source` or the attacking creatures' controller; on a trigger's first
instruction, "its controller" is the watched object's).

**The roster gate** (`test_links_draws::test_every_phase_effect_is_classified`): every
`EFFECT_VARIANTS` entry is in exactly one of `EFFECT_READS` (32: 29 read as a route,
3 as cards leaving the hand beside one), `UNREAD_DRAW_EFFECTS` (34, each with why: copies,
control changes, digital-only instructions, dungeon rooms and the initiative, the Ring's
loot, a draw given up to the Words cycle, an unparsed clause) or `NO_DRAW_EFFECTS` (175). A new phase effect
fails until classified. The mirror exposes no closed roster of static modes (a plain
string or a one-key variant) or replacement events (a plain string), so `STATIC_ROUTES`
(the play from the top of a library, a play of linked exiled cards) is rows with no
gate, and every replacement's body is read whatever event it replaces (a draw, a life
gain — Lich —, a scry — Eligeth, Crossroads Augur —, prevented damage).

**Three views** (`links/labels.py`), each a condition on facts; a card can be in more
than one. `gains_cards`: you gain, or freely pick the player who gains, at least one
card to hand or to play (a draw, a move to hand, a play, a Clue, Blood or Map) — the
sense a row will count (the owner's decision of 2026-12-01, ruling 2). A gain by the
controller of a permanent the same ability removes (Get Lost's Maps, Oblation's two
cards) is out of it, and is `gains_cards_by_own_target` where that permanent may be
yours: kept so a deck that wants the tokens, or wants to remove its own permanent (its
commander under Witness Protection, Dan's example), can still find the card. One that
can take only an opponent's permanent (King Solomon's Frogs) is in neither. And
`selects_cards`: selection with no card gained. `gain_links`, `own_target_gain_links`,
`select_links` per card. Since the second review, the own-target view's condition is
by structure: the gainer is the controller or owner of an object the ability refers to,
and that object can be yours (Swans of Bryn Argoll's damage source; Lodestone Bauble's
cards from a player's graveyard), `compensates` kept as its own fact.

**A split** (a search, a reveal or a dig followed by phase's `ChooseFromZone`) is read
by one rule (`draws._split`): who chooses is the choice's `chooser` as typed; who
separates is not in the parse; what is kept is what each put after the choice sends to
a hand — the chosen cards (the choice's count), or the rest (the cards set aside less
the count: Gifts Ungiven's 2 of 4), nothing where no put goes to a hand (Elemental
Teachings, Emergent Ultimatum); where only the chosen cards have a put, a pick by you
keeps its count (Atraxa, Grand Unifier) and a pick by another player, or among piles a
dig set aside, names no count (Steam Augury and Murmurs from Beyond are typed alike;
Curator of Destinies, Epiphany at the Drownyard). `UNREAD_SHAPES` lists what the parse
cannot tell apart: a reveal-until with nothing after it (Kaboom!, Chaos Mutation,
Chaotic Transformation read as a card to hand), such a split, and a chooser typed as
the controller where the text names an opponent (Intuition, The Celestial Toymaker).
Two misparses are corrected for every lane in the correction layer, each with its
`retirement_canary`: a reveal-until whose kept card a later instruction moves
(`misparsed_shapes`, five cards; no served key moves) and Scheming Symmetry's search by
the players its `TargetOnly` chose (its `topdeck_stack|you|` keys go: the searchers are
the target players; since the last review the shared tutor read takes a search by
players you target as able to be yours, `reads._players_you_chose`, so the card keeps
the keys it had on main, and the six cards the two rows touch have the same served keys
as on main).

**The owner's rulings of 2026-12-01**, recorded for the number that will read the links
(none is applied here; each fact above is one a ruling asks for):

1. The number counts cards gained, not netting the card itself; discards and cards the
   effect takes from your hand are subtracted.
2. Yours only; opponents' gains are kept as a fact, not subtracted.
3. Selection: a filtered card (seen or swapped beyond what is kept) at a stated quarter:
   scry N filters N; a loot of N filters N; Brainstorm gains 1 and filters 2; a dig of 4
   keeping 1 gains 1 and filters 3.
4. A Clue is a card at a measured cracking rate; Blood like a loot; Map by its explore.
5. Impulse by window (this turn; later or free; off the top of the library per turn in
   play).
6. A tutor to hand and a graveyard return to hand are cards gained; a tutor to the top
   of the library is selection only.
7. Only cards leaving your hand reduce the number: a wheel by the hand given up; a
   sacrificed permanent or life paid does not (they are recorded as cost facts).
8. Abilities that each spend the card are alternatives, not summed (cycling against
   casting).

**The census** (Commander-legal pool, 32,573 cards; scripts and outputs in
`~/mtg/tuner-work/cause-graph/families/`, `draw_links_census.py` and
`draw_links_only_census.py`): 7,614 links on 6,913 cards. Cards with a link of each
route: draw 3,854, to_hand 1,826, select 858, play 481, token 215; by who gains: yours
6,461, chosen 247, each 166, theirs 72, controller_of 36, either 8; by a play's window:
this turn 141, while the ability resolves 129, no end 118, until the end of the next
turn 74, a later step 15. 814 links name no amount. **6,142 cards are in
`gains_cards`**, 30 in `gains_cards_by_own_target` (25 in it alone), 851 in
`selects_cards`; the `card_draw` role holds 3,888 and the `card-draw` preset 2,124.

**Against the role** (`draw-differences.md`, each group counted and 20 of each sampled
with the card's text from `scryfall-lookup`): 116 role members are in neither
`gains_cards` nor `selects_cards` — 76 whose draw sits in a clause phase left unparsed
(the role reads it by the recovery stage's text reading; the links read no text), 18 in
the own-target view, 14 where only another player gains (ruling 2), 3 where a player
the parse gives no side gains (a damaged player: Shocker; a back-reference not traced:
Breathstealer's Crypt), 5 aftermath cards
whose drawing half phase carries no tree for. 2,373 cards are in `gains_cards` and not
the role: 1,720 to hand, 456 plays, 134 tokens (rulings 4 to 6 make each a card gained)
and 90 draws (53 by becoming the monarch, the rest mostly in an ability a card hands out
or an emblem's, which the role's IR walk does not open). No difference was a dispute
over a definition.

**The independent review** (`~/mtg/tuner-work/cause-graph/drafts/review-draw-links.md`,
190 cards read against their text) found faults the rulings rest on, fixed in the same
change, each with a real-card test: who gains for investigates, attack triggers, exile
returns and Scheming Symmetry's targeted searchers (a phase-misparse workaround with its
`retirement_canary`); the monarch missing; searches and piles another player splits
(Gifts Ungiven, Intuition, Curator of Destinies) read by their first put; look counts
lost (Fact or Fiction's 5; X digs read as filtering 0); costs of abilities an Aura hands
out; a reveal-until-then-cast read twice; a flashback's life read as the hand cast's;
two spell units read as modes; "that many" draws; Etali's per-player exile; investigate's
count. Its second round found a split read sending "the rest" to a hand whatever the
parse said, an attack trigger read as any player where the parse says another player
(Firemane Commando), inconsistent split counts, the own-target view's condition too
narrow, reveal-until's default destination, and Deadly Cover-Up's side, each fixed with
a test (the reveal-until default with nothing after it stays a listed gap). Its last
verification found the "no filter means unknown" rule overcorrected: phase writes "you"
as `valid_target: Controller` and "an opponent" as `Opponent`, so a trigger with no
`valid_target` watches any player ("Whenever a player plays a land, that player draws"
— Horn of Greed: each, back in `gains_cards`); a trigger's object-controller draw after
a payment (Gix, Yawgmoth Praetor) is the watched creature's controller's. Each
`UNREAD_SHAPES` row is pinned by a test on its named cards. The first comparison had found four more (a search's puts read twice, "each
player may search" read as yours, replacements of other events than a draw not read, an
Aura's granted ability read as every player's).

Adding the module to `labels.py`'s imports puts it in the signal path's import closure,
so the persisted signals index and the card-reads sidecar are keyed anew and rebuilt once;
no value they hold changes.

## Amendment, 2026-12-02: the card-draw number

The card family gets its number, the sister of the mana number, built on the same
`Board`, the same arrival and stays and the same conservative rule. `links/draw_impact.py`:
`cards_gained(card, board, deck=)` is the cards a card is expected to gain its controller
over a game, per seen copy. Every input is read from `data/draws.json`, E37's data file
(`~/mtg/tuner-work/cause-graph/impact/e37/draws.json`, written by `impact/e37_draw_inputs.py`,
reviewed in `drafts/review-e37.md` and verified in two rounds, the last in
`drafts/verify-e37-round2.md`), copied byte for byte (until slice C; since then
`data/general_inputs.json`, the amendment "one general formula for every effect"); a test
pins its digest and that the module holds no number but 0 and 1. **Nothing reads the number yet**: the `card_draw` role,
its row and its search are unchanged (the row is the next slice), and `mana_made`, `impact`
and `bodies` are byte-identical over the Commander-legal pool on the three boards
(`impact/slice-b/numbers_identity.py`, 32,573 cards, 0 differences).

**What it counts** (the owner's rulings of 2026-12-01 and 2026-12-02). A link's use moves
`Cards(gained, taken, filtered)`; its worth is gained less taken plus a filtered card at the
stated quarter. Yours only (`gains_cards`, and `selects_cards` for the filtering). Links of
one ability unit are added (Opt's scry and draw; Deduce's card and Clue), exclusive outcomes
of the unit weighed, never added (R13 below), the best of its modes; units are then summed
by the shared rule (`impact.sum_by_ability`: cycling, which spends the card, is the
alternative to casting it; a trigger on cycling the card rides on its cycling and is added
to it). By route: a draw or move to hand its amount (an X at the shared stated X, any other
count at the mana number's stated `UNCOUNTED`); a wheel gives up the hand at the start of
its turn after the draw, less itself; an explore and a Map's crack a land at the deck's land
share (`DrawDeck`; with none, the card is one filtered card), the rest filtered, the land the
explore's own rule (CR 701.44a) and no condition; a Blood's crack a card drawn and one
discarded, the discard filtered; a play by its window (a static play off the top its stated
cards a turn, with no delivered share past them); a tutor to the top of its searcher's
library one filtered card (R14).

**The owner's rulings of 2026-12-02 on the review (R13, R14).** R13: exclusive outcomes of
one ability are weighed by chance, never added: a die's results table by the share of the
die each row covers (CR 706.1a: "the die must have N equally likely outcomes"; 706.3a), one
coin flip at a half (CR 705.1: "equal likelihood that either side lands face up"; 705.2), a
mode chosen at random at its share; an "instead" or "otherwise" the arm its condition gives
at that condition's measured value (`condition.own` where the condition is its controller's
own, `condition.other` otherwise, in place of the delivered share as for any conditional
link; since 2026-12-02 the delivered share times the one condition value, the amendment "one
value for every condition") and the other arm at the rest of it; a vote (will of the council: the choice with
more votes, the cards' own text; CR 701.38a defines only how players vote, "each player,
starting with a specified player and proceeding in turn order, chooses one of those
choices") at its smaller outcome, stated, nothing measuring votes. R14: a tutor to the top
counts one filtered card at the stated quarter, where the search puts the cards it finds on
top (`DrawLink.to_top`; 46 cards). The outcomes are read off phase's structure
by the shared `reads.exclusive_arms` (a `RollDie`'s rows, a `FlipCoins`' win and loss, a
`TopVotes` vote's choices, a random `modal`'s modes through `reads.random_mode_count`, which
the removal number's `random_modes` now reads too; an `*Instead` condition's sub-ability
and the instruction before it, with its `else_ability` the replaced instruction's
continuation; an "if" with an `else_ability`; an "if you don't", phase's `Not` of
`EffectOutcome`, with its chain to a new sentence as an "instead"'s (fix round 2), against
the instruction it asks about) and carried on each link as
`DrawLink.branch` (`draws.Branch`: group, kind, arm, the share where the rules fix it, whether
the condition is its controller's own). An "instead"'s replacement ends at a new sentence
(phase's `sub_link: SequentialSibling`: Take the Fall's "Draw a card." resolves in either
arm), and an instruction an "instead" asks about ("If a creature card was discarded this
way" — Lukka, Wayward Bonder) resolves in both arms. The new-sentence mark is a
heuristic: Aang's Journey's new sentence carries none and reads right only because phase
copies the continuation into `else_ability`, and Burning Curiosity's both-arm play reads
"those cards" at the taken arm's count. Where no chance is read the smaller outcome is
taken, stated and listed: a vote (R15 below), a die with a modifier or more than one die,
flips until a loss. A council's dilemma vote (each vote has its effect) has no arms. In an "if you don't", a link that already reads the doing it asks
about at its own value (an optional link, one another player decides, a play at its
window's share: Bane, Lord of Darkness) keeps that value and is not weighed twice. The
round changed 112 cards' numbers through R13 (271 in all) (`impact/slice-b-fix1/compare.py` over
`pool_after.py`, against the review's `pool-29a74729.json`), among them Contact Other
Plane 5.91 to 1.67 on limited (1.67 by hand), Fblthp, the Lost 1.71 to 1.29, Sail into the
West 6.44 to 1.43, Nothic 3.22 to 0.58, Finale of Revelation 3.93 to 1.99 and Field Research
3.26 to 2.11. The round's other fixes: an own-cast trigger ("When you cast this spell") is a
cast-delivered one-shot (`reads.is_self_cast_trigger`; Kozilek, Butcher of Truth); a step on
every player's turn that gives only the active player skips the cast turn's passed step
(Howling Mine 0.413 to 0.401); a Saga chapter goes off on its chapter's turn
(`impact.at_chapter`, shared with the removal number); a "when you cycle" trigger takes its
card's cycling keyword's share and is added to the cycling draw (Krosan Tusker 0.295 to
0.521); a static play off the top takes no further share (Future Sight 0.817 to 0.887).

**Fix round 2 (the owner's rulings R15 and R16 of 2026-12-02, and the verification's
fixes).** R15: a vote stays at its smaller outcome on every board. With two voters the
controller can force or win a tie, and Plea for Power, Coercive Portal, Galadriel,
Elven-Queen and Sail into the West's embark give a tie to the draw ("or the vote is tied",
their own text), so on the limited and Brawl boards their draw is certain where the number
reads the smaller outcome: a known limit. R16: several coin flips at once read their exact
expected value, each flip a half (CR 705.1: "equal likelihood that either side lands face
up"), the arm a flip gives resolving once a flip (`reads.flip_count`, `Branch.times`);
"Flip that many coins" after the ability's own choice of a number reads the least it can
choose, the conservative reading where no ruling reads the choice (Yusri, Fortune's Flame:
one flip, 0 to 0.285 on limited; superseded by G12, below). Friend or foe is the controller's own choice and reads as
a spell's modes do, the best label for them (Khorvath's Fury 0 to 0.654, Virtus's Maneuver
0 to 0.740). A modified die stays at its smaller outcome. The fixes: an "if you don't"'s
arm runs to the end of its sentence chain as an "instead"'s does (Covenant of Minds' five
cards weighed at `condition.other`, 3.27 to 1.68, since 2026-12-02 the one condition value; Lim-Dûl's Paladin, Braids, Arisen
Nightmare, Braids's Frightful Return, Tell Me What You See, and Cosima, God of the Voyage's
granted trigger); a search takes the outcome of the put that decides where its cards go
where the search itself sits in none (Distant Memories 1.82 to 1.46, Scholar of New
Horizons, Loyal Inventor); an "if you don't" after a dig's keep reads the dig as found, as
every typed dig is read, its own arm then giving nothing (fix G: Contagious Vorrac 0.71 to
1.42, Blossom Prancer, Rosecot Knight, Pulsar Squadron Ace, Adventure Awaits, Inscribed
Tablet; a typed dig's hit rate from the deck is the next slice's). Eighteen cards' numbers
moved, each by one of these (`impact/slice-b-fix2/compare.py` over `pool_after.py`, against
`slice-b-fix1/pool-bbe7b528.json`); `mana_made`, `impact` and `bodies` stay byte-identical
to main 2ba4d420 on the three boards.

The inputs, as corrected by slice C (the amendment "one general formula for every effect"
below; until then the number read E37's `data/draws.json`: a flat 0.97 for a cast-delivered
link, the measured cards per use 0.921 / 0.951 for every other, the Clue's cracking table
composed with the board's reaches, and cycling by route, plain 0.274 / landcycling 0.328).
Every figure is read from `data/general_inputs.json`, written by
`impact/general_inputs.py` from E37's re-derived `impact/e37/draws.json`:

| input | read as | status (limited / Brawl / Commander) | source |
|---|---|---|---|
| `delivered_share` 0.95 | the share of a gaining link's amount a use delivers, cast-delivered or not (the measured 0.968 / 0.967 / 0.976 / 0.969 of draws a cast delivers and 0.921 / 0.951 per use of a draw ability beside it as checks) | stated / stated / stated | the owner's ruling G6 of 2026-12-02 |
| `condition` 0.70 (until 2026-12-02 `condition.own` 0.780 / `.other` 0.498 / `.may` 0.90, in place of the share) | the delivered share TIMES it for a conditional link or one another player can stop, whoever's the condition; an optional link reads as unconditional (the amendment "one value for every condition") | measured, thin, on one-shot cast-delivered draws, loots and tutors, carried to every other link (`input_status` also marks a one-shot return to hand measured: a limit, the amendment "one value for every condition") / carried / carried | `e39/pooled.json` (E39) |
| `cycled.nonland` 0.3125 / `.land` 0.060 | one card at the cycled share a seen copy, plain cycling and typecycling alike | measured at {2} (both routes pooled) and on lands, carried at other costs / carried / carried | `e35a/cycling.SET.json` |
| `cast_trigger.broad` 0.812 (arrival 0.256) / `.narrow` 0.309 (0.192) | uses per turn out of a trigger on your own cast, the arrival round on the turn a copy arrives: a general input about how a trigger is delivered, resting on few cards | measured, thin, on E37's 24 card-sets, carried on every other card / carried / carried | `verify-e37/v4_cast_trig_pool.json` |
| `token_cracked` 0.698 | tokens cracked per Clue, Blood or Map token made, whatever its turn | measured on Clues, carried to Blood and Map / carried / carried | `e37/clue.*.parquet`, the crude overall share (G5) |
| `crack` | Clue 1; Blood drawn 1, discarded 1; Map an explore | stated (the rules, CR 111.10f, 111.10g, 111.10s, 701.44a) | |
| `hand_by_turn` | a wheel's hand given up, less the wheel itself | measured / carried / carried | `e35b1/e35b1.json` |
| `stated` | a filtered card 0.25; an impulse this turn 0.5; to the end of your next turn, no end or free 0.75; off the top 0.5 a turn | stated | the owner, 2026-12-01 |
| a die's row, a flip, a random mode | the chance by the rules (CR 706.1a, 706.3a, 705.1), several flips at once each a half | the rules | R13, R16 |
| friend or foe; a count the player chooses | the controller's best label, as a spell's modes; the best for the thing counted (Yusri, Fortune's Flame's five flips) | the controller's choice | R16; G12 |
| `the smaller outcome` | a vote (R13, R15), and outcomes no chance is read for (a modified die, several dice, flips until a loss) | stated | R13, R15, R16; the rest the conservative reading |

`draw_impact.input_status(name, board, link)` reads each entry's per-board flags, and an
input measured on limited is carried for a link outside the population it was measured on:
a cast-trigger group outside its card-sets, the nonland cycled share at a cost other than
{2}, the share cracked on a Blood or a Map. (Before slice C it also marked the flat cast
share carried on 2,034 of the 2,714 links reading it and the cards per use on 2,408 of
2,717: `impact/slice-b-fix1/draw-census-<sha>.txt`.)

From the `Board`: arrival and stays, the one use-rate table (ruling 9) for activated
abilities (the stated `spare_mana` where it has no kind: an X), the rules' rate for a step
trigger (a trigger on every player's step is a use a turn of each; where "that player"
gains, only yours), the measured combat, land-drop and leave rates. `step_trigger.end_step`
is marked read in the file but its status is provisional (one agent's rows): the number does
not read it, and an end-step trigger takes the rules' rate (until slice C; since then
`data/general_inputs.json`, the amendment "one general formula for every effect", which holds
no such entry).

**What it reads of a link.** `DrawLink` gains the facts the use count reads
(`deaths.unit_use_facts`: step, turns, combat, watched, landfall, the use-rate kind,
sickness, loyalty, X, sacrifices, spends, counters, a mode chosen at random, a Saga
chapter's number), its `unit`, `cast`, `cycling` (CR 702.29a, 702.29e), `branch` (R13) and
`spells`, the breadth of a trigger on your own cast
(`reads.cast_trigger_breadth`: broad for any spell, a bare noncreature or instant-or-sorcery
filter; narrow for any other, a named zone, or the second spell each turn, phase's
`NthSpellThisTurn`), which reproduces E37's 24 card-sets. A loyalty ability is priced as
the activated ability it is (CR 606.2), as in the mana family. Phase types "Whenever you
play a land or cast a spell" as two units: units next to each other that differ only in
their event are one ability, counted once (The Endstone; a limit: two printed triggers
alike in all else would merge). Plan E35's R6 words join `unpriced`: a repeatable trigger
on an event the card family did not measure, or an optional one, counts once.

**The yardstick** (`impact/draw_check.py`, in `standing_checks.sh`, reported with no
threshold; output `impact/slice-b/draw-check-<sha>.txt`): the number on `LIMITED` against
`e35b2-yardstick.r2.parquet` per seen copy, gross cards gained for the same links, with the
verification's exclusions, the backlog's misread cards and, since fix round 1, the cards of
the review's findings 2 and 7 left to the next slice (`NEXT_SLICE`: two rows, Inscribed
Tablet and Vivien Reid, out of the limited sets; 46 rows out, 757 compared). The number's
side for a row is the number's own sum over the row's links (`draw_impact._by_unit`, then
`sum_by_ability`), no longer the largest of its abilities:

| form | rows | rank agreement | predicted / measured: median (25th to 75th) |
|---|---|---|---|
| one-shot | 136 | 0.68 | 0.90 (0.86 to 0.97) |
| one-shot by use | 133 | 0.45 | 1.74 (0.90 to 2.74) |
| repeatable | 413 | 0.31 | 0.89 (0.57 to 1.40) |
| token maker | 74 | 0.64 | 0.95 (0.85 to 1.23) |
| all | 756 | 0.43 | 0.93 (0.71 to 1.41) |

(Fix round 2: two rows moved, Braids's Frightful Return's chapter III, 3.24 to 1.75, and
Braids, Arisen Nightmare, 1.57 to 0.87; `draw-check-<sha>.txt`.) 197 rows are off by more
than two times (198 at fix round 1), by cause: a one-shot use (a land or artifact that
sacrifices itself, a Saga chapter, a leave trigger) counted once at the card's arrival where
players used it far less (58); a link the conservative rule or R6 counts once (89, five of
them token makers: a condition, a count, an optional trigger, an unmeasured event), low
where the event comes often and high where seldom; a rate or cards per use (44 repeatables,
6 token makers: activated abilities whose own text lowers their cost read at full mana, the
use-rate table's cost-4+ row, a draw that is one mode of a bigger ability, a discover cast
rather than kept); an adventure's creature face (1). Inscribed Tablet's excess at 29a74729
(listed then as a one-shot use) was its "otherwise, draw a card" added to its dig with the
land taken as certain: the first is fixed by R13, the second is the typed-dig misread
(finding 7), so the row is out until the next slice. The one-shot side reads about a tenth
low, as the verification found the measured side reads a few percent high per held copy.

**E36, in sample only** (ruling 9): the 104 activated abilities that gain cards are used
1.24 times as often as a table refitted without them predicts (1.09 to 1.42; by cost row
0.80 / 1.34 / 1.13 / 1.65), measured but not shown to predict on held-out sets, so the one
pooled table stands.

**The census** (`impact/slice-b-fix1/draw_census.py`, `draw-census-<sha>.txt`; the first
run's in `impact/slice-b/`): 7,479 counted links; 6,673 cards with a number on limited
(6,672 Brawl, 6,674 Commander); 1,769 repeatable links counted once, chiefly R6's unmeasured
events (693), a condition (579), a count (259) and an optional trigger (221). **The top of
every board is mostly link misreads, not what the cards' text says.** On limited the top
ten are Tenuous Truce (11.6), Jin-Gitaxias, Core Augur (8.4, the one that reads as its
text: seven cards each end step), Curse of Obsession, Wheel and Deal, Variable Chaser // Arc
of Fortune, Super Intelligence, Well of Ideas, Jace, Memory Adept, Atraxa, Grand Unifier and
Chandra, Hope's Beacon; on Commander Tenuous Truce reads 30.3, Curse of Obsession 24.3,
Super Intelligence 16.1, Well of Ideas 16.0 and Righteous Authority 12.2. The causes, none
worked around in the number, each in the backlog with its count: a step trigger of one other
player or of an enchanted object read as yours on every turn (8 cards: those five, Oath of
Scholars, Oath of Ghouls, Asylum Visitor; the review's finding 2; they top every board until
the next slice fixes the link fact), and a discard of the whole hand in another ability of
the same card never netted (Curse of Obsession's and Song of Creation's end step); another
player's gain or cast read as yours (Wheel and Deal's targeted opponents' seven; the
opponent's free cast of Allure of the Unknown and Itazura, Lingering Wick); wheels that net
no hand, "may discard their hand" and "shuffle their hand" (7 cards: Variable Chaser // Arc
of Fortune, Raphael's Technique, Snort, Sway of the Stars, Ruin Grinder, Sail into the West's
embark, Wheel and Deal); discards missed (Breakthrough; Careful Consideration, whose
"instead that player draws" reads no player of yours since R13 weighs it, so it reads low);
"up to N" read as N (26 cards with N of three or more; Atraxa at eight); a play's amount read
as the cards exiled rather than the cards it lets you cast (Chandra, Hope's Beacon's five);
conditions near impossible read at the one condition value 0.70 (until 2026-12-02 `condition.other` 0.498; Fiery Gambit's three flips,
Heaven Sent's "an opponent has 0 or less life", Tallyman of Nurgle's seven deaths) or
dropped (Stillness in Motion, Sab-Sunen); Jace, Memory Adept's ultimate ("Any number of
target players each draw twenty cards", played as a mill) read as twenty cards of yours, a
player you pick (ruling 2); Valakut Exploration's window, Fact or Fiction's piles
and typed digs read as certain hits (Tezzeret, Agent of Bolas; Vivien Reid; Inscribed
Tablet: the review's finding 7, the next slice with finding 2).

**Known limits** (each in the backlog): the link misreads above; an "if cast from a
graveyard" condition read at the one condition value 0.70 (until 2026-12-02 `condition.own`
0.78), though a cast from the hand never meets it (From Father to Son, Plunder the
Trollshaws, Increasing Ambition, Secrets of the Key; Twinned Vision's "wasn't cast from your
hand" likewise); the smaller outcome taken where no chance is read (a modified die: Diviner's Portent, The
Deck of Many Things; a vote, though with two voters the controller can force a tie its
card gives to the draw: R15's tie case, Plea for Power, Coercive Portal, Galadriel,
Elven-Queen, Sail into the West), and a council's dilemma vote's choices read as if each
happened once; a typed dig read as a certain hit, an "if you don't" after
it then giving nothing (fix G; its hit rate from the deck is the next slice's); a one-card
look whose type check phase writes on the put ("If it's a Zombie card, you may … put it
into your hand. If you don't put the card into your hand" — Archghoul of Thraben, Cabaretti
Ascendancy, Gathering Stone, Territory Culler) still weighs the keep
by the rest of the condition value; a "you may … If you do / Otherwise" reads the condition
value for the "if you do" arm, so the "otherwise" draw keeps the rest, 0.30 (Petals of
Insight; 0.22 until 2026-12-02); an arm that puts
the cards onto the battlefield or casts them free holds no link of the family, so its other
arm is read alone at the rest of the condition's value (Beseech the Mirror, Thunderous
Debut, Zuko's Conviction, From Father to Son); R14 reads only a search put on top
(Long-Term Plans' "third from the top" reads nothing) and Green Sun's Zenith's search reads
as a selection by its put of the card itself into the library (its found card goes onto the
battlefield). **Exclusive outcomes phase leaves unstructured are still added** (the
verification's finding 2; a `misparsed_shapes` row each where fixable): Advice from the
Fae's "otherwise" is `Unimplemented`, so two cards and one are added; Reclaim the Wastes'
"instead of one" was an extra search, so one land and two (a `misparsed_shapes` row since
2026-12-02 writes it as phase's kicked "instead", weighed by R13: 1.26 on limited, not 1.78);
The Five Doctors' kicked "onto the
battlefield instead" is an extra move, its five to the hand never weighed; Sorcerer's
Strongbox's draw sits outside the flip's win and its sacrifice is dropped (three cards a
use, repeatable); Mutalith Vortex Beast's "flip a coin for each opponent you have. For each
flip you win, draw a card" is typed as one flip with no outcome and an unconditional draw,
so it reads a card on every board where R16 would read half a card an opponent, unlike
Yusri, Fortune's Flame; Covenant of Minds' opponent's choice is `Unimplemented`, so its
three cards to the hand have no link. **Arms that hold no link** (findings 6 and 7):
Careful Consideration's taken draw is a player of no side; Farsight Ritual's unbargained
dig has no link (2.02 against 2.41 by R13); Deliver Unto Evil's "otherwise" arm is missing;
Compleat Devotion is typed "instead" (`TargetHasKeywordInstead`) though its pump and draw
both happen (harmless: no link in the pump arm); Burning Curiosity's both-arm play reads
"those cards" at the taken arm's 3 (2.78 by R13). **A Saga chapter goes off on its
chapter's turn but is counted in every game that reaches the Saga's cast** (the shared
`impact.at_chapter`, in the removal number too: only 0.656 of the games reaching a
mana-value-5 Saga's cast reach its chapter III on limited, 0.782 on Commander; a fix moves
the removal number, so it is its own slice with a scoring run: All Good Things... reads
3.76; fixed by the amendment "how often and when"), and a chapter's "exile a card from your
hand" is not subtracted. **Causes in the
top 40 named nowhere else**: Shang-Chi, Aetherflux Conduit and Glorious Purpose (a
threshold near out of reach, counted once at the arrival share) and Pain's Reward (the
high bidder read as you). Counting once can outrank the priced count of the same ability (Agency Coroner's
"draw two instead" counted once at 0.73 uses against its priced draw's 0.27: the shared rule,
the owner's to read); Gamble's random discard counts as a filtered card by the loot reading;
Windfall reads nothing, its draws read as the hand given up where its text draws the greatest
number any player discarded; flashback's second cast is not counted (Faithless Looting, Think
Twice); with no `DrawDeck`, an explore's or a Map's land share is a stated nothing (the card
one filtered card); two printed triggers alike in all but their event merge as one ability
(River Kelpie, Market Gnome); `draw_impact.uses` repeats `mana_impact.uses`' opening.

## Amendment, 2026-12-02: one general formula for every effect

**The owner's rulings** (the sixth grilling, 2026-12-02; the backlog entry "One general
formula for every effect: the plan from here" states them in full and is the record; the
numbers below are the ones the slice C brief gives). *The model* (G1): every per-card number
is the times an ability goes off (by how it is delivered only) x a general share of its text
one use delivers x the amount on the card or a count off the board x the chance of a branch
or condition. An effect keeps a measured input of its own only where a second decision comes
later (a Clue, a Treasure) or its size depends on the opponents' board (removal, sweeps);
life gained, extra phases, dice and coins get none. *The bar for a new measured input*: the
general value shown wrong by about 1.5 times or more on at least 20 cards in both halves of
the sets; below it the general value, marked carried. *A kind, never a card*: the tuner reads
values for a kind of card; a card's own record is a check, never an input. G5: the card-draw
number's special inputs are replaced by general ones, and a Clue keeps one figure, the share
cracked. G6: one delivered share, 0.95, for every effect that is not removal (the owner's
stated value, between the measured 0.97 of a cast-delivered draw and 0.92 / 0.95 per use of a
draw ability). Cast triggers (after the re-derivation): the broad and narrow rates and their
arrival-round rates stay, a general input about how a trigger is delivered that every effect
on such a trigger will read, marked as resting on few cards. G12: a count the player chooses
reads the best for the thing counted (Yusri, Fortune's Flame: five flips; the damage a lost
flip deals is a cost fact). Conditions are not changed here: the draw family's measured 0.78
/ 0.498 / 0.90 stay until one pooled measurement of what a condition is worth over every kind
of effect (plan E39) lands as its own slice, with a scoring run since it moves the removal
and mana numbers (it did: the amendment "one value for every condition", below). *The order, settled*: (1) this simplification and E39, and an ablation of
the count-once rule; (2) the older misread links; (3) the card-draw row and its search gap;
(4) a generic "is or makes this kind of object" link; (5) the event tail by one generic
table, a group at a time; then the ramp row and the lanes as labels. Pages keep sorting by
the exact number for now.

**Why** (`~/mtg/tuner-work/cause-graph/ablation-draw-inputs.md`, re-derived independently in
`drafts/rederive-ablation-draw.md`, which equals it wherever both exist). Swapping every
special input for a general one (V9) moved the fit to measured play by +0.007 in mean
absolute log error (interval -0.002 to +0.016) against a spread of 0.53 already there, and
the rank agreement by -0.034 (-0.056 to -0.014); the one share alone (V1) by +0.003 (+0.002
to +0.005) and -0.018 (-0.027 to -0.010). The general inputs are slightly worse in places
and better nowhere: where the change is detectable (the size of one-shots, which the one
share lowers where they already read under measured; the ordering of all rows and of carried
repeatables) it is worse, and the one point in their favour (measured repeatables' error,
-0.019) has an interval spanning 0. Every amount is far under the owner's bar. Only dropping
conditions altogether (V4) is clearly worse (+0.019, and +0.083 on the rows that read one).

**What slice C replaced and deleted.** `data/draws.json` (E37's 3,956-line, 108,715-byte file)
is deleted; the number reads `data/general_inputs.json` (368 lines, 16,676 bytes, written by
`impact/general_inputs.py` from E37's re-derived `impact/e37/draws.json`, a test pinning its
digest and that `draw_impact` holds no number but 0 and 1), a file with a general name that
other families will read: `delivered_share` 0.95 (stated, G6; the measured cast-delivered
groups 0.968 / 0.967 / 0.976 / 0.969 and the cards per use 0.921 / 0.951 kept beside it as
checks), `token_cracked` 0.698 (the crude share of 1,983,208 limited Clues cracked, every turn
and board; carried to Blood and Map, each crack still by its token's rule), `cycled` 0.3125
for a nonland card (plain cycling and typecycling pooled at {2}, carried to every cost) and
0.060 for a land, `cast_trigger` as it was, and the condition values, the hand by turn, the
stated quarter and impulse windows and the crack rules as they were. Deleted with the old
file: the Clue table's composition with the game's length (`clue_cracks`), the cards per use
split by whose turn it is (`_opponents_turns`), the cast-delivered test (`_cast_delivered`),
cycling by route, and the `input_status` populations that no longer had an input to mark (the
flat cast share's four groups, the cards per use's ability shape); `input_status` still marks
a cast-trigger group outside its card-sets, the nonland cycled share at a cost other than {2}
and the share cracked on a Blood or a Map as carried. `draw_impact.py` lost 194 lines and
gained 90 (848 to 744; most of the gain its docstrings). Two rulings came with it: G12 in the shared `reads.flip_count` (the
most a "choose a number" allows: Yusri's five flips, 0.285 to 1.471 on limited), and R14 on
an "otherwise" arm (`draws._top_in_other_arm`: a search whose card goes to a hand in one arm
and on top of the library in the other is a tutor to the top there, one filtered card:
Loyal Inventor 0.417 to 0.511, as the second verification worked it).

**Before and after** (local main 59676a3e against the branch; `impact/slice-c/`).
Against measured play (`draw_check.py`, 756 rows; `fit.py` for the error and a paired
bootstrap over 745 card-sets, 2,000 resamples):

| form | rows | rank agreement | predicted / measured, median (25th to 75th) | off > 2x | mean abs. log error |
|---|---|---|---|---|---|
| one-shot | 136 | 0.677 to 0.677 | 0.900 (0.861 to 0.965) to 0.882 (0.843 to 0.945) | 1 to 1 | 0.136 to 0.150 |
| one-shot by use | 133 | 0.447 to 0.430 | 1.744 (0.901 to 2.742) to 1.745 (0.930 to 2.829) | 57 to 58 | 0.790 to 0.802 |
| repeatable | 413 | 0.312 to 0.307 | 0.890 (0.570 to 1.395) to 0.907 (0.579 to 1.422) | 128 to 129 | 0.599 to 0.597 |
| token maker | 74 | 0.636 to 0.594 | 0.952 (0.852 to 1.228) to 0.942 (0.835 to 1.228) | 11 to 11 | 0.382 to 0.389 |
| all | 756 | 0.426 to 0.407 | 0.930 (0.707 to 1.406) to 0.936 (0.726 to 1.447) | 197 to 199 | 0.528 to 0.532 |

The error rose by +0.004 (+0.002 to +0.006) and the rank agreement fell by -0.018 (-0.027 to
-0.010): about V1's, and smaller than V9's +0.007 / -0.034, as expected, since V9 also swapped
the conditions and the cast-trigger rates, which this slice keeps. Over the Commander-legal
pool (32,573 cards, 6,826 with a counted link), cards moved by more than 5% / 10% / 25%: 299 /
248 / 1 on limited, 271 / 245 / 1 on Brawl, 406 / 329 / 1 on Commander (the one is Yusri;
Loyal Inventor moves 23%); the movers are Clue, Blood and Map makers (the one share cracked in
place of the composed table: Thraben Inspector 0.736 to 0.622 on Commander) and cycling cards
(plain cycling 0.274 to 0.3125, landcycling 0.328 to 0.3125); every other card moves by the
0.97 or 0.921 / 0.951 to 0.95 alone, under 5%. The top 40 keeps 36 on limited, 39 on Brawl and
38 on Commander, its head unchanged (Tenuous Truce, Jin-Gitaxias, Curse of Obsession: the link
misreads the next slice fixes). `impact`, `mana_made` and `bodies` are byte-identical to main's
on the three boards for every Commander-legal card (`impact/slice-b/numbers_identity.py`).

## Amendment, 2026-12-02: one value for every condition

**The owner's rulings of 2026-12-02** (slice D). Every condition in every per-card number reads
ONE value, 0.70, whoever's the condition is: the controller's own (raid, kicker, bargain, "if
you do" after their own "you may"), another player's choice (a loss an opponent may decline,
`opponent_decides`), a state of the game, a count, a flip, a creature of yours given up. An
additional-cost condition reads the same value (the owner: apply the bar as written). A choice
the controller makes ("you may") is NOT a condition: an optional effect reads as unconditional.
The value MULTIPLIES the rest of the number, the `kill_level` of a timed kill included. That is
not exactly how it was measured: E39 measured removal against a kill's level by the cast's
timing, and the code multiplies by the flat level (the unit gap, under "What it replaced"). A
conditional repeatable link still counts once, under the count-once rule of 2026-11-29 (its
whitelist has no condition), so the value multiplies a single use. Only the card-draw number
weighs the arms of an "instead" or "otherwise" (R13): the arm the condition gives reads the
value and the other the rest. The mana and removal numbers never weigh them; they take the
better arm as each reads. Cabal Ritual reads 0.70 x 3 net mana a cast, where weighing would
give 2.4 (0.70 x 3 + 0.30 x 1), and Fatal Push likewise takes the better of its two arms.

**The measurement** (E39, `~/mtg/tuner-work/cause-graph/e39-conditions-pooled.md`; plan
`drafts/plan-e39-conditions-pooled.md` and its check; re-derived independently in
`drafts/review-e39.md`). The value is the share of an effect's unconditional yield that one
cast delivers when a stated condition gates it. It is counted per single cast from the hand on
the caster's own turn, not busy, as the yield over the family's own number for the same link
with every condition value at 1 (card draw: the amount times the measured unconditional share
of its shape; removal: the number at 1 times E31's level by the cast's timing). Pooled over the
conditional one-shot card-draw (draw, loot, tutor) and removal links of 47 card-sets on 26
limited sets, 639,595 casts: **0.696 by casts** (a ratio of sums; 95% bootstrap over card-sets
0.61 to 0.80; over sets, which share a control and players, 0.59 to 0.84), 0.751 by card-set;
re-derived at 0.694 on 46 card-sets. The file holds it rounded, 0.70, with the unrounded
figure, the interval, the weighting and the card-set count beside it. **Thin**: under 20
card-sets in a half (FIT 19, HELD 28), one card-set (DMU's Ghitu Amplifier) holds 11% of the
casts, the halves read 0.81 against 0.63 by casts (0.77 against 0.74 by card-set), and the value
lies between about 0.68 and 0.81 by which 2 to 14 card-sets are in. Status: measured on
limited's one-shot cast-delivered draws, loots and tutors. `draw_impact.input_status` marks it
carried for any other link except a one-shot move to hand a cast or the card's enters trigger
delivers: it marked every such link measured, a graveyard return included (Deliver Unto Evil),
though E39 left returns and digs out; since slice 2b only draws and library searches. It is **carried** to mana, token makers, repeatable and by-use links, a use on the
opponent's turn, a declined loss, a delayed amount, another player's choice to stop a draw, and
to Brawl and Commander. No family or group reached 20 card-sets in a half, so no split passed
the owner's bar: own against another's read 0.708 against 0.667 by casts (1.06 times), and 0.700
against 0.699 once the five card-sets whose group contradicts their text are moved.

**What it replaced.** The removal number's `Board.own_conditional` 0.86, `conditional` 0.67 and
`sacrifice_conditional` 0.768 were stated since 2026-12-01, first measured on a count since found
biased, and read divided by `kill_level`. They are now one field, `Board.conditional`, read from
`data/general_inputs.json` (`condition`, written by `impact/general_inputs.py` from E39's
`impact/e39/pooled.json`; no number typed into code). `_chance` no longer divides it by the
level, so a conditional timed kill reads its level times 0.70: 0.6405 a cast, where it read
0.86, 0.67 or 0.768. That leaves a unit gap. E39 measured the value against the number at 1
times E31's level by the cast's timing, 0.915 on a turn with no attack and 1.000 on an attack
turn, while the code multiplies the value by the flat `kill_level` 0.915. Over E39's 20
levelled removal card-sets the measured denominators are 1.050 times the number at 1 times
0.915 (`drafts/review-e39.md`, F4), so a conditional timed kill reads about 5% low, and a raid
card, whose condition holds only on attack turns, about 9% low. The standing check shows it:
the conditional group reads 0.923 of measured (below), an under-read of that size. It is left
as it is: a difference under about 1.5 times does not earn an input of its own (the owner's bar
for a measured input). Whether an attack-gated condition should read E31's attack-turn level of
1.000 is the owner's question. The file's `reads_rule` and `Board.conditional`'s comment
state the gap since slice 2b. The mana number's own / other pair is the same one field. The card-draw
number read `condition.own` 0.78, `condition.other` 0.498 and `condition.may` 0.90, each IN
PLACE OF the delivered share. These are now one `condition` entry the delivered share is
multiplied by (0.95 x 0.70 = 0.665 a card), and `condition.may` is deleted: an optional link
reads the delivered share alone. In an "if you don't", the controller's own optional link no
longer reads a value of its own, so it is weighed by the rest like any other (no card's number
moved by that). The link facts (`own_condition`, `gives_up`, `Branch.own`) stay as facts;
nothing reads them for a value. The slice's first commit (19c5f905) changed only two key names
in the file's `reads_rule` strings, and no number. Its file (sha256 b88c3bd5…) was written by
`impact/general_inputs.py` as it stood between the two commits: slice C's script with those two
strings renamed. No copy of that version was kept, so no saved script regenerates the file:
`impact/general_inputs.py.bak-slice-d` regenerates 85b29fb9's (18e2a829…), and the current
script regenerates f4c25d07's byte for byte (35f72644…, the digest the test pins). 19c5f905's
file differs from 85b29fb9's in those two strings alone.

**Before and after** (85b29fb9 against slice D; `impact/slice-d/pool.py` and `compare.py` over
the 32,573 Commander-legal cards, one per oracle id). Cards that move by more than 5% / 10% /
25%:

| number | limited | Brawl | Commander | direction |
|---|---|---|---|---|
| `impact` theirs | 132 / 118 / 43 (294 move) | 131 / 117 / 43 | 133 / 117 / 42 | an own condition down (-25.5% levelled, -18.6% not); a creature given up down (-16.6% / -8.9%); another's condition and a declined loss +4.5% unlevelled, -4.4% levelled |
| `impact` yours | 102 / 83 / 0 (245 move) | 103 / 82 / 0 | 103 / 84 / 0 | the same ratios, unlevelled |
| `mana_made` | 11 / 11 / 0 (117 move) | 11 / 11 / 0 | 11 / 11 / 0 | own -18.6% (11 cards), another's +4.5% |
| `bodies` | 0 | 0 | 0 | reads no condition |
| `cards_gained` | 1,473 / 950 / 611 (1,503 move) | 1,471 / 946 / 611 | 1,473 / 948 / 611 | another's +33.6% (0.4977 to 0.665), an option +5.6% (0.90 to 0.95), own -14.7% (0.78 to 0.665); an "instead" or "otherwise" rest arm -40.3% after another's condition, +36.4% after an own one |

Every mover carries a condition, an option or a weighed branch (no fault). The removal row
(`Board.removal_line`): limited gains Raka Sanctuary; Brawl gains Raka Sanctuary and Clockwork
Hydra; Commander loses Ambulatory Edifice, Embersmith, Ruthless Sniper, Voldaren Ambusher and
Wolf in _____ Clothing. The wipe row (`Board.wipe_line`): limited and Commander lose Oros, the
Avenger; Brawl gains Arcbond, Ashling the Pilgrim and The First Eruption. Embersmith, Ruthless
Sniper and Oros, the Avenger leave their rows because of the count-once rule, not because of the
value: each is a repeatable trigger by its text, read as one use because its link is
conditional. Against measured play the standing checks pass. The removal number over measured,
per seen copy, moves from 1.144 (85b29fb9, `impact/standing-checks-85b29fb9.txt`; main
57679109's is 1.145, the figure `standing-checks-f4c25d07.txt` prints beside 0.923) to 0.923
for its 27 conditional card-sets (measured 0.519), the unit gap's under-read, 0.889 to 0.876 for the sweep group and 1.063
to 1.043 for the modal or multi group; its rank agreement on the twenty new sets goes 0.488 to
0.501 (main 0.477). The card-draw number's fit (`draw_check.py`, 756 rows; `slice-c/fit.py`):
mean absolute log error +0.0003 (-0.0084 to +0.0087), rank agreement -0.004 (-0.020 to +0.011),
rows off by more than two times 199 to 206; the one-shot rows do not move.

**Leads, not built** (each in the backlog). Additional-cost conditions read 0.55 on their five
card-sets (kicker, bargain; all in the HELD half) against 0.76 for the rest. A split by what a
condition asks ("after an action" 0.82 against an added cost 0.55) is the one the data hints
at; whose it is turned out a poor guide. Token makers' conditions are not read at all
(`BodyLink` carries none). Some card-sets E39 found in the wrong group. The slice's review
(`drafts/review-slice-d.md`) found the code does what the rulings say and left limits for the
next slices, none fixed here: the unit gap above; a mode the controller picks as a permanent
enters still read as a condition (the Siege cycle); another player's "unless" on a damage,
fight or shrink route never read (Blazing Salvo); another player's choice between two outcomes
read at 0.70 on both arms (Tell Me What You See); no condition read on a static play off the top
of a library (The Lunar Whale); a condition every counted cast meets, "if you cast it from your
hand", still read at 0.70 (Coal Stoker); and returns marked measured.

## Amendment, 2026-12-02: how often and when (slice 2a)

The first of the misread-link slices (the work list
`~/mtg/tuner-work/cause-graph/drafts/prep-step2-misreads.md`, rows A1, A3, A4 and D1): how many
times, and when, a link goes off, fixed in the shared reads every per-card number uses. Each
cause moves only the cards it covers (the pool before and after each commit, its scripts and
outputs in `~/mtg/tuner-work/cause-graph/impact/slice-2a/`).

**A step trigger watching one player** (A1). A step is part of every turn (CR 500.1: "Each of
these phases takes place every turn") and a turn is its active player's (CR 102.1: "The active
player is the player whose turn it is"), so a trigger at "enchanted player's upkeep", "the
upkeep of enchanted creature's controller" or "the chosen player's upkeep" goes off once a
round, on that player's turn, and its "that player" is that player, whoever controls the Aura
(CR 303.4e: "An Aura's controller is separate from the enchanted object's controller or the
enchanted player"). The shared read `reads.step_player` gives the player whose step it is off
phase's `valid_target` (`AttachedTo`, `ParentTargetController`, `SourceChosenPlayer`; a
`PlayerMatching` of every player but you is each other player's): the Aura's printed enchant
restriction (Enchant opponent: an opponent; Enchant creature you control: you), an
Equipment's creature yours, the card's own choice of an opponent (Black Vise), else a player
the controller picks (`chosen`: Enchant player, Enchant creature). `deaths.event_facts` gives
such a trigger `turns` `""` (your own), `"one"` (one player's, once a round: `impact._turns`
and `draw_impact._step_rate` count one a round) or `"opponents"`, and
`reads.instruction_player` reads its "that player" as that player (the card-draw links'
`whose`). Before, a phase trigger with no turn constraint read as every player's step and its
"that player" as you. Six cards move, all named by the work list: Tenuous Truce 11.83 /
13.51 / 30.51 cards to 2.96 / 3.38 / 3.81 (once a round; the opponent's card is theirs),
Curse of Obsession 6.74 / 10.16 / 24.48 to 3.37 / 5.08 / 6.12 (`chosen`, in the gaining
label by the owner's ruling of 2026-12-01), Super Intelligence 5.71 to 2.86 on limited,
Righteous Authority 3.37 to 1.69, Well of Ideas 5.55 to 2.79 (the other players' cards
theirs), and Cruel Reality's removal 6.72 to 2.24 on Commander (one opponent's upkeep, not
three; limited and Brawl, one opponent, unchanged). The one-shot Auras on a creature
(Aggression, Lingering Death, Slow Motion and the rest) do not move: one player's step and
every player's both come round after the cast without waiting. Asylum Visitor's "each
player's upkeep" (phase's `Player`), Howling Mine and a "your upkeep" trigger read as before.
Since the review's first fix round (its finding 4), a `chosen` step trigger, whose gain the
card-draw number reads as yours, is timed as yours too (`draw_impact._own_step`): your own step,
which has passed on the turn the card is cast (CR 603.2b: "When a phase or step begins, all
abilities that trigger 'at the beginning of' that phase or step trigger"), so it first goes off
the turn after, as Phyrexian Arena's upkeep does. Curse of Obsession 3.37 / 5.08 / 6.12 to 2.19
/ 3.62 / 4.54, Super Intelligence 2.86 to 2.12 and Righteous Authority 1.69 to 1.10 on limited;
a trigger read as another player's (Cruel Reality's removal, Tenuous Truce's enchanted
opponent) comes round after the cast and does not move.

**An ability that spends its own card** (A3). An ability whose every use removes its card from
the battlefield (CR 701.21a: "To sacrifice a permanent, its controller moves it from the
battlefield directly to its owner's graveyard") goes off once. The shared repeat read
`reads.unit_repeats` (read by `bodies`, the mana, card-draw and death links,
`card_reads.makes_tokens_repeatedly` and the limited closer's engine read) now asks
`reads.removes_its_card` (the walk the removal number had as `deaths._removes_its_card`, moved
to the crosswalk, its host set read as the existing `ATTACHED_OBJECT_PREDICATES`) whether
the ability's cost sacrifices or exiles the card (from the graveyard too: CR 113.6m) or an
instruction removes it with no condition; a "you may" removal the ability does something
without still repeats (`_used_again_when_declined`: Preferred Selection's look each upkeep).
Before, only an activated ability's cost that sacrificed the card typed as its `target` ended
it, and no trigger's own effect did. The removal number's links were already one-shot by the
same walk: no death or leave link changes key or repeat. 61 cards move in `bodies` and none
elsewhere but the card-draw number: The Fantasticar 5.76 / 6.57 / 7.60 to 3.22 / 3.34 / 3.48,
Promise of Bunrei 4.68 / 2.65 / 7.19 to the same, Robot Domination 3.35 to 2.07, Pinnacle
Starcage 0.04 to 0.55 on limited, and the abilities that exile their card from the graveyard
(embalm, eternalize, Dauntless Cathar 0.50 to 0.84) one use each. In the card-draw number 33
cards' links stop repeating; the 23 the conservative rule held to once do not move, nor does
Coercive Portal (its draw reads nothing by R15), and nine priced each turn do: Sensei's Divining Top 1.64 to 0.84 on limited ("then put this artifact on
top of its owner's library"), Gandalf, Wandering Wizard 0.27 to 1.69 (a {6} ability once, in the
games that reach its mana, no longer at the use rate's share each turn), Diviner's Lockbox,
Survivor's Med Kit, Pumpkin Bombs and Humble Defector (the card given to an opponent), Silent
Gravestone, Mtenda Griffin and Hithlain Rope. Unlucky Cabbage Merchant's land no longer repeats,
and its `mana_made` does not move: the conservative rule counted it once already (its watched
Food has no rate). Left, each a limit of the walk: phase drops Demonic Covenant's "If two cards
that share all their card types were milled this way", so its sacrifice reads unconditional and
its Demon once (`bodies` 1.45 to 0.55 on limited; its death links were so already); a card
returned by a token's own ability (Sengir Nosferatu's Bat) or to its owner's hand to be cast
again (Nurgle's Rot) counts once. Since the review's first fix round (its finding 3) the walk
reads a removal that does not always happen as conditional: one in an exclusive outcome
(`reads.effect_arms`, the arms `reads.exclusive_arms` gives along the shared effect walk, a new
sentence closing an "instead" or "if you don't" as the card-draw walk closes it,
`reads.open_arms`: Coercive Portal's carnage, Pillar Tombs of Aku's "If that player doesn't",
Mistbreath Elder's "Otherwise") or under an "unless" (`unless_pay`: Icy Prison), so the
ability repeats; the instructions that happen only with that removal (`reads.with_its_removal`:
Coercive Portal's "destroy all nonland permanents") stay once in the removal number. An exile
paid as the cost that the same ability returns to the battlefield is no removal (Tatsumasa, the
Dragon's Fang; Shifty Doppelganger; the craft artifacts, which come back transformed, CR
702.167a). 163 cards change their read; two numbers move: Mistbreath Elder's return of another
creature each upkeep (1.74 to 3.40 on your side, limited; an over-read, about 2.61 at most by
its text, which asks for another creature and makes its own return the "otherwise" arm:
backlog) and Tatsumasa's Dragon (0.55 to 0.12 in `bodies`: a {6} ability at the use rate,
finding 5's question).

**An ability that works only from the graveyard** (A4). An ability that states the zone it
works in works only there (CR 113.6b), and embalm and eternalize work "while the card … is in a
graveyard" (CR 702.128a, 702.129a), so such an ability is no battlefield ability: it cannot be
used on the turns its card is out. The shared read `reads.works_only_from_graveyard` (the
unit's zones, `reads.unit_zones`, the graveyard alone, less a trigger on the card's own arrival
there: its death, cycling or discard, read as those events are) makes `reads.unit_repeats`
false, and `deaths.event_facts` carries it as a use fact, `graveyard` (`DeathLink`, `DrawLink`
and `ManaLink.graveyard`, and since the review's first fix round `BodyLink.graveyard`). Each
number then counts the use once, and on a permanent (`impact.on_its_leaving`: a creature or
another permanent) in the share of games in which the card leaves play, on those turns
(`impact.leave_turns`, the measured stay): the card-draw and mana numbers from the slice, the
removal number (`impact.uses_by_turn`, reading the board of those turns through `_turn_known`)
and `bodies` since the fix round. The removal number's older reading of a trigger on the
card's own death or leaving is not this one and is kept: its count at the cast, re-timed to
the turns the card leaves, as if every cast copy left (backlog). An instant or sorcery is in
the graveyard as it resolves (CR 608.2n) and keeps its once at the cast. A condition that only
says the card is in the zone the ability works from (phase's `SourceInZone` of the one zone the
ability functions in, `reads.is_zone_fact`: "if this card is in your graveyard" on a graveyard
trigger, "Activate only if this card is in your graveyard", cumulative upkeep's "if this
permanent is on the battlefield", CR 702.24a) is that zone fact, not a condition: since the
review's first fix round (its finding 6) no number reads it as the 0.70 (`reads.effect_
conditional`'s gating conditions, `deaths._condition_blockers`, the card-draw and mana
numbers' activation gates). 107 cards carry one; five numbers move: Vengeful Pharaoh's
removal (0.24 to 0.35 on limited, entering Commander's removal row at 0.52), Stalking Yeti's
"if it's on the battlefield" fight (0.46 to 0.66), Animate Dead's and Dance of the Dead's
return (0.47 to 0.68 on your side) and Braid of Fire's cumulative-upkeep mana (0.58 to 0.83).
Genesis, Master of Death and the other "you may pay … If you do" graveyard triggers do not
move: their 0.70 is that "If you do" after the controller's own "you may", a condition by the
owner's ruling (the amendment "one value for every condition"), not the zone. Gigapede's
"you may discard a card. If you do, return this card to your hand" has no number that reads
it: its only number is the removal number's count of that return as one of your creatures
leaving, the leave share (0.35 on limited) before and after, which is itself a misread
(backlog, the fix round's verification). Such an ability is used after the card's stay, never
in place of it, so since the fix round (the review's finding 7) it keys apart from the card's
battlefield abilities (`deaths.ability_key`: `graveyard:ends` where it exiles the card, so two
that each do are alternatives, else `graveyard:N`) and `impact.sum_by_ability` adds it to the
better of the stay and an ability that ends it (before, its cost's exile gave it the `ends`
key, the stay's alternative). Soul of Innistrad reads its battlefield return plus its graveyard one, 0.75 to 1.10 cards on limited
(0.35 + 0.75); five other cards move in the card-draw number (Soul of Ravnica, Lochmere
Serpent, Seasoned Cryomancer, Faerie Dreamthief, Merfolk Pupil), and Tymaret, the Murder King
and Soul of Shandalar in the removal number (Soul of Shandalar's opponents' side 0.39 to 0.79
on Commander, back in its removal row). The standing check `sum_check.py` (check c, outside the
repo: `~/mtg/tuner-work/cause-graph/impact/measured-values-tools/sum_check.py`) follows: a
`graveyard:` key's per-turn resources (your mana each turn, its tap, the tap of the permanent it
grants to) are compared only with other `graveyard:` keys, since the card is in one zone at a
time and the number never puts a battlefield use and a graveyard use on the same turn (a
battlefield turn counts only while the card is still out at its end, the graveyard use on the
turn it leaves); every other resource (the tokens it makes, a counter it places, its cast) is
still compared across the two. Before the edit it failed Soul of Shandalar's "your mana each
turn" alone. Check c reads the opponents' side only, so a sum on your own side (Tymaret) is not
checked (backlog).
Out of scope, said so: a use from a graveyard the card reached by being discarded or milled,
never cast, is not read; nor is one that goes off again while the card stays there (Bridge from
Below's Zombie for each creature of yours dying counts once). 439 cards have such an ability;
101 move in the card-draw number (Deathless Pilot 0.30 / 0.51 / 0.46 to 0.44 / 0.45 / 0.61,
its use rate each turn out replaced by the share of games the card leaves, at 0.95;
Soul of Innistrad 1.69 to 0.75 and Runehorn Hellkite 1.83 to 0.94 on limited, a once at the
cast moved to the leaving), four in the removal number on your own side (Necrosavant, Nim
Devourer, Tymaret, the Murder King and Gollum, Patient Plotter: a sacrifice of your creature
in the cost, once), Colossal Rattlewurm's mana (1.19 to 0.28 on limited) and Bridge from
Below's `bodies` (1.17 to 0.81). Dauntless Cathar, Fanatic of Rhonas and Honored Hydra moved
with A3 (their graveyard cost exiles the card) and do not move again; Vengeful Pharaoh's
removal moves to the turns it leaves, its count kept and its taking no different there. Those
counts were each cast copy's; the review's first fix round weighs them by the card having left
(its finding 1): 46 cards move in `bodies` (Mother Bear 1.46 to 0.93 on limited, Champion of
Wits 0.61 to 0.44, Glyph Keeper 0.61 to 0.35, Suspicious Shambler 1.19 to 0.80, Bridge from
Below 0.81 to 0.20, Dauntless Cathar 0.84 to 0.44), 24 in the removal number on your side
(Necrosavant 0.59 to 0.26) and three on the opponents' (Vengeful Pharaoh 0.51 to 0.24, Soul of
Shandalar, Carrionette), which leave Commander's removal row (0.60 / 0.69 / 0.57 to 0.36 / 0.39
/ 0.41, under its line); the card-draw and mana numbers do not move.

**A Saga's later chapter** (D1). Chapter N goes off N - 1 of your turns after the Saga enters
(CR 714.3c: "As a player's precombat main phase begins, that player puts a lore counter on each
Saga they control with one or more chapter abilities"), so it is counted only in the games that
reach that turn: the one helper both numbers share, `impact.at_chapter(profile, chapter,
board)`, now scales each use it moves by the board's reach of the later turn over its reach of
the turn the Saga came (a turn past the board's last drops). Before, the use was moved to its
turn with its count kept, as if every game reaching the cast reached chapter III. Nothing reads
the Saga staying for a one-shot, so nothing else is scaled. 237 cards have a chapter II or
later; 36 move in the removal number on the opponents' side and 38 on yours, 75 in the
card-draw number, none in `bodies` or the mana number, and no card crosses a row's line: All
Good Things... 3.81 / 4.38 / 4.75 to 3.16 / 3.73 / 4.24 cards, Heaven Sent 4.97 to 4.06,
Genesis of the Daleks 0.84 / 0.89 / 3.67 to 0.36 / 0.46 / 2.23 creatures, Trial of a Time Lord
2.03 to 1.77 and Vault 11: Voter's Dilemma 1.55 to 1.21 on limited. A chapter I, as the Saga
enters, does not move (The Eldest Reborn's edict).

**Two tuner reads outside the numbers** (the review's finding 2). `reads.unit_repeats` is read
by `card_reads.makes_tokens_repeatedly` (the polymorph fodder admission,
`signal_specs/data_3._polymorph_fodder_body`, and an order in `_tuner/issues.py`) and by
`_tuner/metrics._engine_reason` (the limited closer read), so A3 and A4 change them. Over the
whole Commander-legal pool against local main 5cb9fc51, after the fix round
(`~/mtg/tuner-work/cause-graph/impact/slice-2a-fix1/tokdiff-5cb9fc51-1f294597.txt`; the review
counted 33 and 11 before it; Tatsumasa, the Dragon's Fang and Pillar Tombs of Aku are restored
by finding 3's fix, and the fix round flips nothing new; `plays_extra_lands` does not move):
`makes_tokens_repeatedly` turns false on 32 cards: Awaken the Sky Tyrant, Bridge from Below
(debatable: it goes off again while it stays in the graveyard), Dauntless Cathar, Defenders of
Humanity, Demonic Covenant (wrong: phase drops its mill condition), Eternal Student, Expendable
Lackey, Fairgrounds Patrol, Ghoulcaller's Accomplice, Goldmeadow Nomad, Heron-Blessed Geist,
Illustrious Historian, Inquisitive Puppet, Kathari Bomber, Leering Onlooker, Mechtitan Core,
Monkey Cage, Mother Bear, Myriad Construct, Nearheath Chaplain, Nurgle's Rot (debatable: it
returns to its owner's hand), Parasitic Implant, Photosynthetic Physician, Pinnacle Starcage,
Promise of Bunrei, Robot Domination, Seasoned Pyromancer, Sengir Nosferatu (debatable: its
Bat's own ability returns it, which the walk does not read), Spider-Slayer, Hatred Honed, Stoic
Grove-Guide, Suspicious Shambler and The Fantasticar; the limited closer read loses its reason
on 9: Bridge from Below (debatable), Defenders of Humanity, Demonic Covenant (wrong), Mechtitan
Core, Monkey Cage, Nurgle's Rot (debatable), Pinnacle Starcage and The Fantasticar
(`creature_engine`), and Throwing Knife (`repeat_reach`). The rest are corrections: each
ability spends its card.

## Amendment, 2026-12-02: a condition is read where the text puts it (slice 2b)

The second of the misread-link slices (the work list
`~/mtg/tuner-work/cause-graph/drafts/prep-step2-misreads.md`, rows A5 and D3, and the backlog
entry "What one value for every condition left", items (d), (f), (j), (k), (l)): whether a
link's effect happens, as the card's own sentences say, in the shared condition reads every
per-card number uses. Each cause moves only the cards it covers (the pool before and after each
commit, its scripts and outputs in `~/mtg/tuner-work/cause-graph/impact/slice-2b/`). The value
of a condition is unchanged (the one 0.70); what changes is which links it gates.

**A condition gates what its sentence says it gates** (A5). The controller follows a spell's
or ability's instructions in the order written and reads "the whole text" by "the rules of
English" (CR 608.2c), so a condition gates the clause it opens and what that clause goes on to
do in the same sentence, and no more. The shared walk `reads.gating_wrappers` finds, for an
instruction, the clauses whose condition reaches it: the clause that owns it, each clause it
continues in the same sentence (up a `sub_ability` that does not start a new sentence, phase's
`sub_link: SequentialSibling`, the mark `reads.exclusive_arms` already reads, through
`reads.starts_sentence`), and the "if" an "otherwise" is the other arm of (an "instead"'s
`else_ability` is the replaced instruction's continuation and is not gated). The links read
it through `reads.effect_conditional` / `effect_gated` / `effect_condition_owned` with
`as_written=True`; the default, which the signal lanes, `card_classify` and
`_arena_crosscheck` call, is unchanged (the lane guard at the end of this amendment). (i) A condition reaches the
instructions chained after it: Invoke Despair's "If they can't, they lose 2 life and you draw
a card", Domri Rade's "If it's a creature card, you may reveal it and put it into your hand",
Stillness in Motion's "Then if your library has no cards in it, exile this enchantment and put
five cards …", Magmasaur's sweep after "If you don't, sacrifice this creature" (since the fix
round no condition: a free decline of its controller's own, below), Itzquinth,
Firstborn of Gishath's bite chained after its reflexive target, and Selfcraft Mechan's draw
after "When you do, put a +1/+1 counter on target creature", now read as Buzzard-Wasp
Colony's "If you do, draw a card" (the backlog's (g), second half). A conditional repeatable
link counts once by the count-once rule, so Domri Rade's +1 is 0.536 / 0.555 / 0.578 cards
(it read 2.307 / 1.989 / 2.904, a card every turn) and Stillness in Motion 0.670 (from 2.772
on limited). (ii) A spell's or an activated ability's condition on its first instruction
stops at a new sentence: Plan the Heist's "Surveil 3 if you have no cards in hand. Then draw
three cards." draws three unconditionally (1.841 to 2.472 on limited), as Silver Scrutiny
and Fervent Mastery; the removal number read so already (`deaths._a_later_sentence`, now the
shared read's, deleted) and Wolf Strike does not move. A trigger's first instruction keeps
gating the whole ability, as phase also writes an intervening "if" there (Planar Collapse),
so the stop is not read for triggers (a limit). (iii) "Each player who controls …" is a
condition on each player's share (phase's `player_scope: ControlsCount`): Depopulate's and
Shatter the Sky's draw, No Witnesses' Clue, Scholarship Sponsor's and Natural Balance's lands
and Natural Balance's sweep. In the card-draw number an "otherwise" is weighed against its
"if" (R13) and reads no condition of that clause's (`otherwise=False`): before, the arm of a
spell's first-instruction "if … Otherwise" read the condition as well as the rest (0.70 x
0.30), and five cards' rest arms now read the rest alone (Accumulate Wisdom 0.754 to 0.855,
Behold the Unspeakable, Flow State, Follow the Lumarets, Regal Sliver). Over the 32,573
Commander-legal cards, 728 have an instruction the read changes; 42 move in the card-draw
number, 5 in the removal number on each side (Fraying Line 0.887 / 0.852 / 3.283 to 0.621 /
0.596 / 2.298, Magmasaur 0.664 to 0.465 and back to 0.664 in the fix round, Itzquinth 0.871 to 0.610, Searing Blaze's and Rancid
Earth's "instead" chains), 4 in the mana number (Scholarship Sponsor 2.767 to 1.937, Natural
Balance, Mari, the Killing Quill's Treasure after "If you do, you draw a card", Bill Ferny,
Bree Swindler's three Treasures, 0.611 to 1.758: gated, its link now counts once in the games
that reach it, more than its blocked trigger's rate gave), none in `bodies`; Replicating
Ring's tokens, chained after "Then if it has eight or more night counters on it", keep that
condition read once, as the turns its counters take (`ManaLink.delay`), not again as the value.
Magmasaur left
the Brawl wipe row here and is back on it after the fix round; no card crosses the removal line. Up by the count-once rule, as the
backlog's ablation found of it: Bonder's Ornament (0.398 to 0.458; "each player who controls
a permanent named Bonder's Ornament" always holds for the player who activated it: fixed in
the fix round, 0.398 again),
Vivien's Grizzly. Not moved, each explained: Neheb, Dreadhorde Champion's mana (the mana
family's own walk read "if you do" after a "you may" as no condition, the next cause);
Pillar Tombs of Aku (the chained sacrifice is of the card itself, read by no number); Veil of
Summer (its condition is the draw's own). The mana family keeps its own chain walk
(`mana._chain_gate`), which still carries a condition across a new sentence (two mana links:
Canoptek Wraith's land search after "If you do, choose a land you control. Then search …",
Oath of Lieges'; a limit). Impossible Inferno moves up (0.336 to 0.481) by (ii) though its "You may
play it" plays the card the gated instruction exiled: a play reads only its own clause's
conditions, not those of the instruction that took its cards (reading those too would move 12
more cards, not all rightly: Burning Curiosity plays from either arm of its kicker; a limit,
in the backlog).

**A reflexive "when you do" after the controller's own option** (the backlog's (d) and (g)).
"These reflexive triggered abilities … trigger based on whether the trigger event or events
occurred earlier during the resolution of the spell or ability that created them" (CR 603.12),
and an "if you do" "checks whether the player chose to pay an optional cost" (CR 118.12): after
the controller's own "you may" both ask the same thing, and the owner's ruling reads the "if you
do" as a condition (the thing has to be there to give up). One structure, one read, in every
family: the shared `reads.reflexive_holds` is the one exception, a "when you do" after an
instruction that is no choice and under no condition of its own, which holds whenever the
ability resolves (Back for More's fight; the removal number's reading, moved there from
`deaths._conditional`). The mana family read an "if you do" or "when you do" after a "you may"
as a choice and no condition (`mana._condition_kind`'s `choice`, Springbloom Druid's own
example, the second review's reading of 2026-11-30, which the owner's ruling of 2026-12-02
supersedes); it now reads them as the other families do, the land or creature given up still
taken with what it buys (`mana._waits_on`). The walk of cause 1 also goes from a
mode to the clause that chooses it, so a reflexive "When you do, choose one —" gates each mode
(Gorbag of Minas Morgul's draw read 0.8277 with its Treasure already gated in the mana walk).
17 cards move in the mana number (Springbloom Druid 3.387 / 4.017 / 4.857 to 2.371 / 2.812 /
3.400, Neheb, Dreadhorde Champion 0.789 to 0.552, Larval Scoutlander, Ashnod, Flesh
Mechanist; Ziatora, the Incinerator 3.848 / 6.465 / 6.678 to 1.247 / 1.545 / 1.735 and
Scuzzback Scrounger 1.939 to 0.586, repeatable triggers now gated and counted once by the
count-once rule; Purestrain Genestealer up on limited, 1.819 to 1.937, by the same rule), 4 in
the card-draw number (Gorbag 0.8277 to 0.5794, Caesar, Legion's Emperor, Hylda of the Icy
Crown, Hawkeye, Master Marksman), none in the removal number (Cornered Crook read so already)
or `bodies`; no row crossing, no top-40 change. Selfcraft Mechan's draw moved with cause 1, its
"when you do" reaching the chained draw. Left: a "when you do" after an instruction that is no
choice reads as no condition in the removal and mana numbers and as a condition in the
card-draw number (no ruling covers it; in the backlog).

**A condition on where the spell was cast from** (D3; the backlog's (k)). A spell is cast from
"where it is (usually the hand)" (CR 601.2), and the numbers count that cast (`impact.cast_by`).
So a condition on the zone the card was cast from is settled by it: the shared
`reads.cast_zone_holds` reads "if you cast it" and "if you cast it from your hand" (phase's
`WasCast` with no zone or the hand, `CastFromZone` Hand: the Myojin cycle) as met on every
counted cast, and a cast from another zone ("If this spell was cast from a graveyard", a
flashback cast, CR 702.34a; exile; a library) as met on none, through a "not", an "instead",
an "and" or an "or", and only where the condition asks about the card's own cast
(`reads.casts_its_card`: a spell, or a trigger watching the card; Breathless Knight's "another
creature … you cast it from a graveyard" keeps reading as a condition). The links ask
`effect_conditional` for it with `cast_from_hand=True` (`reads.counted_read(tree)`, the reading
the numbers ask for), so a met condition is none, and read a never-met one through
`reads.effect_cast_elsewhere` as a link fact, `cast_elsewhere` (`DeathLink`, `DrawLink`,
`ManaLink`): the removal number's `_chance` and the mana number give it 0, the card-draw
number's delivered share 0; and an "instead" or "otherwise" on such a condition
(`ExclusiveArm.held`, `Branch.held`) gives its arm 1 or 0 and the other arm the rest, 0 or 1,
in place of the one value (`draw_impact._arm_value`). The removal number's own exemption,
`deaths._holds_when_cast`, which took any `WasCast` as met, graveyard casts included, is now
the shared read's (since the fix round through `reads.cast_held`, below). 96 Commander-legal
cards have such a condition on an instruction; as the code settles them after the fix round, 63
are met on a cast from the hand (64 with The Tarrasque's static "as long as it was cast"), 22
never, 4 read as a condition (the foretold arms, below), and 7 watch another object and keep
their condition (Wild Pair, Light-Paws, Emperor's Voice, Mirror of Life Trapping, The Sibsig
Ceremony, Chainer, Nightmare Adept, Preston, the Vanisher, Rapid Augmenter; the first count
here, 67 and 29, took `cast_zone_holds` alone). 14 move: Coal Stoker's mana 1.656 / 1.771 / 1.855 to 2.366
/ 2.530 / 2.649 and Iridescent Tiger's, and the card-draw number's "if you cast it" triggers
(Tiamat 2.045 to 2.921, Marina Vendrell's Grimoire, Weftwalking, Geological Appraiser,
Retriever Phoenix) whole; Plunder the Trollshaws 1.263 to 0.743, Increasing Ambition 1.089 to
0.641 and Secrets of the Key 0.881 to 0.518 (one arm), From Father to Son 0.223 to 0.743 (the
tutor to the hand, now the whole arm), Ruthless Negotiation 0.519 and Nibelheim Aflame 0.472 to
0 (their draws only on a graveyard cast); Delayed Blast Fireball's removal 1.207 / 3.665 to 0.950
/ 2.385 on limited and Commander (its 5-damage sweep only when cast from exile; undone by the
fix round, a foretold arm reading the one value). No row crossing;
Tiamat and Marina Vendrell's Grimoire enter the card-draw top 40. The flashback cast itself (a
second use of the card from the graveyard) is not read: the numbers count the cast from the
hand only (in the backlog).

**A static play off the top of a library reads its condition** (the backlog's (j)). The
card-draw number read such a play (Future Sight's "You may play lands and cast spells from the
top of your library") at the stated cards a turn and no delivered share, and never read a
condition on it. It now goes through the same helper every draw link does,
`draw_impact.delivered_share`, which gives it no delivered share and the one value where a
condition gates it. The seven cards the slice-D review listed move and no other: The Lunar
Whale ("As long as The Lunar Whale attacked this turn, you may play the top card of your
library") 0.344 / 0.391 / 0.417 to 0.241 / 0.274 / 0.292, Verge Rangers, The Reality Chip,
Fortune Teller's Talent, Ranger Class and Summoning Materia likewise (x 0.70: a gated
repeatable link counted once already), Augur of Autumn 1.554 to 1.429 (only its coven creature
casts are gated, its lands each turn as before); Future Sight does not move.

**Two corrections that move no number** (the backlog's (l) and (f)).
`draw_impact.input_status("condition")` marks the value measured only for a one-shot draw or a
library search to the hand that a cast or the card's enters trigger delivers, E39's
population: returns (Deliver Unto Evil) and digs (Impulse) read it carried, as E39 left them
out. The unit gap of the slice-D amendment (the value measured against the kill level by the
cast's timing, multiplied by the flat level) is stated in `data/general_inputs.json`'s
`condition` `reads_rule` (written by `impact/general_inputs.py`, regenerated; the pinned digest
updated) and in `Board.conditional`'s comment. The pool is unchanged by this commit.

**The rebase onto slice 2a's fix round, and the first fix round** (2026-12-02; the independent
review `~/mtg/tuner-work/cause-graph/drafts/review-slice-2b.md`, the owner's rulings of
2026-12-02; scripts and outputs `~/mtg/tuner-work/cause-graph/impact/slice-2b-fix1/`). The slice
was rebased onto main 56851164 with `reads.is_zone_fact` kept in `_gating_reads` on both paths:
over the 32,573 Commander-legal cards on the three boards, the 290 (card, board, number) movers
from main to the rebased head are the slice's own movers from 791b54ac, each at the same ratio,
no card moved by both, and all 264 of main's fix-round movers keep their values
(`rebase-proof.txt`). Then four fixes, each moving only the cards it covers:

- *A foretold arm reads the one value, as a kicker's* (the owner's ruling, "Like kicker: 0.70").
  Foretell casts the same card from exile for its foretell cost (CR 702.143a), a choice of how to
  cast the copy counted, where flashback is a second cast from a graveyard (CR 702.34a), still
  never on a counted cast. `reads.counted_cast_zones` reads the zone off the card's own
  alternative casts (`ConceptTree.card_alt_costs`: foretell, Exile), carried with the rest of
  the links' read by `reads.counted_read(tree)`; `cast_zone_holds` reads a condition on it as a
  condition. Delayed Blast Fireball's removal is 1.207 / 0.894 / 3.665 again (0.70 x its
  5-damage arm; Brawl keeps its plain arm); Lifestream's Blessing and Ultimate Magic: Holy and
  Meteor carry it in no number. No other route to a cast from exile (plot, suspend, an
  adventure, madness) has such a condition in the pool.
- *An "if you don't" after the controller's own free option is no condition* (the owner's
  ruling, "No condition: a free choice"). `reads.free_decline`: phase's `Not` of
  `EffectOutcome` after the option `reads._choice_before` finds (the controller's own "you may",
  under no condition), that option no payment (phase's `PayCost`: CR 118.1 calls a cost "an
  action or payment"), and not a trigger acting for "that player" on other players' turns. The
  links' read drops it, in every number, so it holds back no repeating use, and the card-draw
  number reads its arm whole (`ExclusiveArm.held`, the field a cast from the hand settles too).
  Another player's (Fraying Line; Pillar Tombs of Aku, Web of Inertia) or
  one after a payment (Smothering Tithe, Mind Whip and 12 more) stays a condition; so does
  Slicer, Hired Muscle's own "you may have that player gain control … If you don't", kept
  only by the "that player" guard.
  36 cards carry one; 15 move: Magmasaur's sweep (0.664 /
  0.695 / 2.824, back on Brawl's wipe row; yours 1.200 to 1.459 on limited) and 14 in the
  card-draw number (In Search of Greatness 0.134 to 0.554, its scry repeating again; Lim-Dûl's
  Paladin 0.485 to 0.693, Yennett, Cryptic Sovereign, Synth Eradicator, Cosima, God of the
  Voyage, Ziatora's Envoy, Break Out, Hakbal of the Surging Soul, Discover the Impossible,
  Origin of the Avengers, Black Widow, Super Spy, Dakra Mystic, Rashmi, Eternities Crafter
  (down on limited, 1.086 to 1.044, its rate below the one use), Spark of Creativity). An option
  that is a discard or a sacrifice is read as free (Lim-Dûl's Paladin moves; the four sacrifice
  options of the controller's own move no number), a reading of the ruling's "payment" for the
  owner to confirm. The read takes an option the tree gives no actor as the controller's
  (the verification's finding 1): Brazen Bluff's, Charismatic Conqueror's and Star Athlete's
  are another player's, Kuroki, Thief of Talents's "if they don't" is pinned to its own "you
  may cast", and Preferred Selection's option includes a payment; all five read as free and
  move no number today (in the backlog). Where
  the option is a play (Rashmi, Yennett, Discover the Impossible), the play keeps its own
  window's share beside the whole "if you don't" arm, more than one card a use (in the backlog).
- *The removal number asks the one shared cast read*: `deaths._holds_when_cast` asks
  `reads.cast_held`, so a trigger watching another object keeps its "if you cast it". The review
  expected no mover; one moves by it: The Sibsig Ceremony ("Whenever a creature you control
  enters, if you cast it, destroy that creature …"), now conditional and counted once, yours
  1.358 / 1.158 / 1.669 to 0.460 / 0.350 / 0.440.
- *"Each player who controls a permanent named [the card]" holds for its controller*
  (`reads.scopes_you_meet`, through `reads.named_permanent_refs` and `filter_takes_in_card`): of
  the 11 cards with a `ControlsCount` scope only Bonder's Ornament names itself; it reads 0.398 /
  0.599 / 0.769 again.

*The count-once rule, as it stands.* The newly read conditions meet the count-once rule (a
conditional repeatable link counts once) both ways; main 56851164 to this slice, limited /
Brawl / Commander: down, Ziatora, the Incinerator's mana 3.848 / 6.465 / 6.678 to 1.247 /
1.545 / 1.735, Thomil, the Destroyer's 1.509 / 1.911 / 4.403 to 1.404 / 1.612 / 1.751,
Scuzzback Scrounger's 1.939 / 2.338 / 1.926 to 0.586 / 0.613 / 0.631, Ashnod, Flesh
Mechanist's 2.782 / 4.067 / 3.353 to 1.455 / 2.056 / 2.384, Domri Rade's cards 2.307 / 1.989 /
2.904 to 0.536 / 0.555 / 0.578, Herald's Horn's 2.012 / 2.327 / 2.785 to 0.458 / 0.521 / 0.555,
Vraska, Golgari Queen's 1.857 / 1.793 / 2.647 to 0.458 / 0.521 / 0.555, Stillness in Motion's
2.772 / 3.209 / 3.726 to 0.670 / 0.694 / 0.722, Zhentarim Bandit's mana 0.814 / 0.982 / 0.809
to 0.586 / 0.613 / 0.631, The Sibsig Ceremony's (above), and, on limited (the verification's
list, `impact/verify-slice-2b-fix1/once-*.txt`), Egon, God of Death's 1.401 to 0.795, Cabaretti
Ascendancy's 1.107 to 0.640, Gathering Stone's 0.645 to 0.271, Bison Whistle's 0.890 to 0.552,
Scrying Sheets's 0.689 to 0.552, Caesar, Legion's Emperor's 0.768 to 0.524, Omnath, Locus of
All's 0.658 to 0.513, Dryad Greenseeker's 0.751 to 0.557, Territory Culler's 0.130 to 0.118
and Bucolic Ranch's 0.312 to 0.303; up, Dakra Mystic's draw on Commander (it repeats again by
the free decline, and its use rate there gives 0.654 uses against the one counted before), Bill Ferny, Bree Swindler's
mana 0.611 / 0.736 / 0.607 to 1.758 / 1.840 / 1.893, Vivien's Grizzly's cards 0.143 / 0.277 /
0.257 to 0.222 / 0.294 / 0.293, Purestrain Genestealer's mana 1.819 to 1.937 on limited (3.040
/ 3.076 to 2.431 / 3.009 on the others). The owner's two rulings of 2026-12-02 that the next
slice builds, not built here: counting once is a ceiling (a held-back ability reads the smaller
of one use and what it would read repeating at its own rate times the condition value), and an
optional cost paid on resolution reads as the cost it is where that cost is a creature given up
(it repeats, capped by your supply of creatures, with no condition value), any other optional
payment still counting once.

*No tuner read through the mana number.* Nothing outside `_analysis/links/` calls `mana_made`,
`card_mana_links` or `ramp_links`, so this slice's mana movers move no tuner read; the removal
number's movers (Fraying Line, Itzquinth, Searing Blaze, Rancid Earth, The Sibsig Ceremony on
yours) are the ones the tuner reads.

*The lane guard.* Production `extract_signals` (27,810 served signals) and `card_classify`'s
`own_land_colors(strict=True)`, `mana_source` and `color_sources` on 4,269 cards (the review's
2,418 covered and moving cards, every card the fixes cover, and 2,000 seeded Commander-legal
cards): 0 signal and 0 `card_classify` differences from main 56851164 to this slice, and 0 and
0 with `effect_conditional` / `effect_gated` / `effect_condition_owned` defaulted to the
corrected reading (`as_written`, `cast_from_hand`), so no card's lanes would differ if they took
it (`lane-guard.txt`).

*The whole slice against main.* Movers on each board: 4 in the removal number on the opponents'
side, 5 on yours, 23 in the mana number, 76 in the card-draw number, none in `bodies`; no card
crosses `Board.removal_line` or `Board.wipe_line`; the card-draw top 40 gains Tiamat (every
board) and Marina Vendrell's Grimoire (Brawl) and loses Blood for the Blood God! (limited),
Calix, Destiny's Hand and Stillness in Motion (Brawl) and The Five Doctors (Commander); the mana
top 40 and Commander's top 100 on either side do not change.

## Amendment, 2026-12-02: counting once is a ceiling; an optional creature cost is a cost (slice 2c)

The owner's two rulings of 2026-12-02 on the count-once rule, raised by the reviews of slices 2a
(`drafts/review-slice-2a.md`, finding 5) and 2b (`drafts/review-slice-2b.md`, finding 1), each
built as its own commit (scripts and outputs `~/mtg/tuner-work/cause-graph/impact/slice-2c/`).
The count-once rule itself was tested and stays (E40); these rulings bound what it reads.

**Ruling 1, counting once is a ceiling** (the owner's words): "An ability the count-once rule
holds back (repeatable by the shared repeat read, with a non-empty `unpriced`) reads THE SMALLER
of (a) once, as today, and (b) what it would read repeating at its own rate, times the condition
value where a condition is among the reasons. 'Its own rate' is the rate its DELIVERY already has
on the board when nothing is held back: a step trigger each of its turns; an activated ability
the use-rate table at its cost; a trigger on an event at that event's measured rate where the
board carries one. Where the delivery has no rate the board can read (an event with no measured
rate), (b) does not exist and the link reads once, as today. So a condition or an unread limit
can only LOWER a number, never raise it." An ability that is one-shot by its own text (it spends
its card: Pinnacle Starcage, Gandalf, Wandering Wizard) is not covered and reads as before (plan
E42 settles it).

*Built.* One shared reading, `impact.repeat_rated(delivery, unpriced, …)`: a held-back use has a
rate of its own where its delivery is a step trigger (CR 500.1: each phase "takes place every
turn"), a loyalty ability (CR 606.3: one a turn), an activated ability with a use-rate kind (E28's
table, `use_kind`), a trigger on the card's own attack, or a trigger on an event with a measured
rate (the card's own combat, E20; a land of yours entering; a creature of yours dying or leaving,
`rate_event`; the rules' rate of a player drawing; the card-draw number's own cast, E37), and no
word of `unpriced` says the board has no rate (`impact._NO_RATE_WORDS`: an event, step or watched
object without one, plan E35's R6 "no measured rate", an ability on another permanent, a delayed
trigger, a delivery with none). The condition value is read where a condition is among the
reasons or gates the link (`impact.repeat_reading`, the one reading each number takes; every link with a condition word is
conditional already, so no value is added twice or out of nowhere). Each number takes the smaller
of its once reading and the same link read with its words dropped: the removal number in
`impact.card_link_impact` (`_at_its_rate`, only where the link then repeats: a counted amount or a
narrowing the board does not read still holds it), the mana number in `mana_impact.link_mana`, the
card-draw number in `draw_impact.link_draws` (since the fix round the reading with fewer uses,
`impact.count_once_ceiling`, below). `bodies` has no count-once rule and does not move. This
ruling changes no link fact, label or signal (the second one changes link facts, below): the wipe
row's per-use reading (`card_per_use`) is the once reading's, as before.

*Sizes* (db2707c5 against the commit, over the 32,573 Commander-legal cards on the three boards,
`cmp-c1.txt`, `analyze1-c1.txt`). Every mover goes down, every one has a held-back link whose
repeat reading is below once on that board, and none rises. Movers limited / Brawl / Commander:
the removal number on the opponents' side 192 / 183 / 149 (210 cards), on yours 426 / 333 / 371
(456), the mana number 21 / 18 / 20 (23), the card-draw number 405 / 260 / 324 (427), `bodies`
none. The reasons on the movers' links, most common first: the opponents' side "a sacrifice that
names a type or quality" 45, "an amount counted off the board" 37, "a condition" 32, "it harms
its own card" 18, "counters it cannot count" 18, a restriction 12; yours "a sacrifice that names
a type or quality" 202, "it harms its own card" 82; the mana number "a condition" 12, "an amount
counted off the board" 10; the card-draw number "a condition" 150, "an optional trigger" (R6) 113,
"an amount counted off the board" 91. The largest, on limited: Aethersquall Ancient 1.797 to
0.720 (its "Pay eight {E}" sweep counted once at the cast, at the energy cost's use rate),
Laccolith Rig, General Kudro of Drannith 0.657 to 0.099, Venat, Heart of Hydaelyn, Broadside
Bombardiers, Tainted Specter, Kiku, Night's Flower 0.722 to 0.246; yours Vein Drinker 1.218 to
0.508, Tracker, Tahngarth, Talruum Hero; cards Saprazzan Heir 2.483 to 0.829 (an optional
trigger on being blocked), Infiltration Lens 1.673 to 0.524, Drelnoch, Sphinx of the Revelation,
Gix, Yawgmoth Praetor 0.876 to 0.067. All 23 mana movers: Bill Ferny, Bree Swindler 1.758 /
1.840 / 1.893 to 0.428 / 0.515 / 0.425 (slice 2b's up-mover, now 0.70 x 3 Treasures at its
blocked rate), Erinis, Gloom Stalker, Teval, the Balanced Scale, Purestrain Genestealer 1.937 /
2.431 / 3.009 to 1.273 / 2.128 / 2.153 (0.70 x its land each attack), Ancient Copper Dragon,
Rapacious One, Fire Lord Ozai, Thomil, the Destroyer 1.404 / 1.612 to 1.056 / 1.337 (Commander
keeps once, 1.751), Ant-Man, Elusive Avenger, Prosperous Bandit, Misfortune Teller, Battle Angels
of Tyr, Burakos, Party Leader, Emissary Green, Cavern-Hoard Dragon, Photon, Mighty Marvel, Locke,
Treasure Hunter, Mastermind Plum, Orcrist, Goblin-cleaver (Brawl), The Gitrog, Ravenous Ride,
Cloud, Ex-SOLDIER (limited), Zhentarim Bandit 0.586 / 0.631 to 0.570 / 0.566 (Brawl keeps once,
0.613), Ashnod, Flesh Mechanist (Commander 2.384 to 2.347). Slice 2b's other up-movers: Vivien's
Grizzly 0.222 to 0.120 cards on limited. Not moved, as the ruling says: a held-back step trigger
whose rate is above once (Herald's Horn 0.458), a trigger on an event with no measured rate
(Harvester of Souls 0.564; Embersmith and Ruthless Sniper's cast triggers), Domri Rade, Vraska,
Golgari Queen, Stillness in Motion, Ziatora, the Incinerator, Scuzzback Scrounger (each repeat
above once). The removal row (`Board.removal_line`) loses 14 cards on limited, 4 on Brawl and 30
on Commander by this ruling (net over the slice 14 / 4 / 29: Terror Ballista comes back by the
second; the fix round's tables below), every one (General Kudro of Drannith on every board, Tainted Specter,
Vikya, Scorching Stalwart, Skarrgan Hellkite, Kiku, Night's Flower, Rune-Brand Juggler, Broadside
Bombardiers …; `cmp-c1.txt`); the wipe row loses none. Top of each board: the card-draw top 40
swaps Aetherflux Conduit for Blood for the Blood God! on limited; Commander's removal top 100
swaps Aethersquall Ancient for Ral, Caller of Storms; the mana top 40 does not change.

*Not built: a held-back link whose delivery has no measured rate though no word says so*
(listed for the owner, each with its once and what its delivery's stated reading would give;
`analyze1-c1.txt`). A mana ability, which the mana number reads each turn as paying for itself,
never at the use-rate table: 25 cards, four of them positive (Bolg's Company 1.674 against 1.455
on limited, Kykar, Wind's Fury 0.789 / 0.741, Illuminor Szeras 0.789 / 0.621, Soldevi Adnate
0.837 / 0.728), the rest a use that costs more mana than it makes (Cabal Stronghold -2.997
against -22.341 on Commander), where the smaller value would amplify that net loss (fewer uses
would not: the fix round); an activated
ability with no use-rate kind (Alquist Proft, Master Sleuth's cards 1.692 / 1.088); a trigger at
the stated `Board.event_rate` (Mishra, Lost to Phyrexia's "enters or attacks" 1.713 / 1.231 and
Savra, Queen of the Golgari's sacrifice trigger 1.092 / 0.462 on Commander). A restriction
"Activate only if …" is a held-back reason, not a condition word: its links (43) read their rate
with no condition value. By the first ruling, Commander's top 100 on your side (not compared
when its commit was written) swaps Aethersquall Ancient for Bearer of the Heavens.

**Ruling 2, an optional cost paid as a repeating trigger resolves is read as the cost it is,
where that cost is a creature given up** (the owner's words): "'At the beginning of your end
step, you may sacrifice another creature. When you do, ...' (Ziatora, the Incinerator; CR 118.12
calls the '[do something]' a cost): the trigger repeats at its delivery's rate, capped by your
supply of creatures exactly as the whitelist caps the same sacrifice written as an activation
cost, with NO condition value on top and no count-once blocker from it. Only a plain creature
('a creature', 'another creature'): a sacrifice that names a type or quality, an 'artifact or
creature', a payment of mana, a discard, life or anything else stays a condition counted once,
as today. Only REPEATING triggers: a one-shot (a spell, an enters trigger) keeps today's reading.
In every number." CR 118.12: "[A player] may [do something]. If [that player] [does, doesn't, or
can't], [effect]." … "The action [do something] is a cost, paid when the spell or ability
resolves." A player sacrifices only a permanent they control (CR 701.21a).

*Built.* One shared read in the crosswalk, `reads.paid_on_resolution(tree)`: the clauses of the
card's own repeating triggers (`reads.unit_repeats`) whose "if you do" or "when you do"
(`reads.creatures_given_up`) is on the controller's own option (`reads._choice_before`, the walk
`free_decline` and the condition reads share) to sacrifice plain creatures of theirs
(`reads.plain_creatures`, moved from `deaths` to the crosswalk: `Creature` with at most
"another"), each with the creatures it gives up. The links' read (`reads.counted_read`'s new
`paid_clauses`) drops that clause's condition where the text puts it (`reads._gating_reads`, as
it drops a free decline), so no condition value and no "a condition" word; the mana number's
own chain walk drops it too (`mana._chain_gate`); and each link the clause pays for, and the
sacrifice itself, carries the creatures as `sacrifices` (`reads.creatures_paid_for`: the removal
links in `deaths.death_links`, the card-draw links in `draws._base`, where the "you may" is the
cost's and no option of the gain's own, so plan E35's R6 "an optional trigger" no longer holds
it back; the mana number read the creature given up so already, `mana._creatures_given`, which
the fix round folds into the same walk). The
same caps as an activation cost's then apply: the removal and card-draw numbers no more uses than
the creatures you hold and those that arrive over the card's turns out (`impact.paced`), the
mana number a sacrifice for mana or a land at half the arriving creatures, any other mana link
by the same supply. The default reads (signals, `card_classify`, `_arena_crosscheck`) pass no
clauses and are unchanged.

*Sizes* (the first ruling's commit against this one, `cmp-c2.txt`, `cover2-c2.json`). 26
Commander-legal cards carry such a clause (Ashnod, Flesh Mechanist, Birthing Ritual, Cabal
Therapist, Crovax the Cursed, Kor, Cause of Vengeance, Terror Ballista, Ziatora, the
Incinerator …); 12 move, every one of them a card with the clause, all up, the condition value
gone, limited / Brawl / Commander. The removal number on the opponents' side: Ziatora 0.229 /
0.214 / 0.455 to 0.327 / 0.305 / 0.650, Terror Ballista 0.191 / 0.239 / 0.382 to 0.273 / 0.342 /
0.546 (a kill each attack; it comes back into Commander's removal row, which the first ruling
took it out of: over the slice no net row change, 0.537 at the base, 0.382, then 0.546), Surtland Flinger 0.241 / 0.258 / 0.454 to 0.290 / 0.305 / 0.612; on yours none.
The mana number: Ziatora 1.247 / 1.545 / 1.735 to 3.848 / 6.465 / 6.678 (three Treasures each
end step, its reading before slice 2b), Ashnod 1.455 / 2.056 / 2.347 to 2.782 / 4.067 / 3.353,
Fire Lord Ozai 0.153 / 0.233 / 0.437 to 0.218 / 0.332 / 0.624. The card-draw number: Kor 0.524 /
0.561 / 0.587 to 0.768 / 1.087 / 1.029, Vampire Gourmand 0.542 / 0.583 / 0.538 to 0.774 / 0.933
/ 0.768, Greven, Predator Captain 0.258 / 0.462 / 0.433 to 0.368 / 0.659 / 0.619, Tribute to
Horobi // Echo of Death's Wail 0.664 to 0.949, Sephiroth, Fabled SOLDIER 0.661 to 0.944, Eddie
Brock // Venom, Lethal Protector 0.557 / 0.583 / 0.599 to 0.795 / 0.832 / 0.856. The cap is
one creature a use against the creatures you hold and those arriving over the turns out
(limited: 2.1 + 0.56 a turn out, Ziatora 2.818 against 1.283 uses); it binds on none of the 26
on any board. Some still count once by a word not from the cost, as the ruling leaves them:
the amount of a sacrificed creature's power, which the whitelist does not price (Ziatora's and
Surtland Flinger's damage, Fire Lord Ozai's mana, Greven's cards: read at the first ruling's
ceiling), a back face (Echo of Death's Wail, Venom), "enters or attacks", which has no measured
rate (Sephiroth). The other 14 have no number link the clause pays for (a pump, a discard, a
counter). `bodies` reads no condition and no supply and does not move; no top 40 or top 100
changes. Not moved, as the ruling says: a payment of mana (Mind's Eye 0.445), an "artifact or
creature" (Beetle-Headed Merchants 0.258), a one-shot (Cavalier of Night 0.467).

*Not covered as worded, listed for the owner.* Thomil, the Destroyer's "[0]: You may sacrifice a
creature. If you do, add {B}{B}{B}" is a loyalty ability, not a trigger: it reads the first
ruling's ceiling, 1.056 / 1.337 / 1.751, where read as a cost it would read 1.509 / 1.911 / 4.403
(its reading before slice 2b). Scuzzback Scrounger's "you may blight 1" puts a -1/-1 counter on
a creature of yours and gives none up: 0.586 / 0.613 / 0.631, where read as a cost 1.939 / 2.338
/ 1.926. The other loyalty edges the ruling does not reach, each a "you may sacrifice a creature"
of an ability, not a trigger: Vivien on the Hunt's [+2] ("You may sacrifice a creature. If you
do, search your library …"; no number link today), Grist, the Hunger Tide's [−2] ("You may
sacrifice a creature. When you do, destroy target creature or planeswalker") and Way of the
Deathbringer's granted [−2] ("You may sacrifice a creature. If you do, create a 4/4 green Beast
creature token with trample"). Caesar, Legion's Emperor, which the read missed, is read since
the fix round.

*The fix round* (2026-12-02, after the independent review `drafts/review-slice-2c.md`; scripts
and outputs `~/mtg/tuner-work/cause-graph/impact/slice-2c-fix1/`).

- **The ceiling bounds the uses in the card-draw number.** `link_draws` took the reading with
  the smaller worth, so a link that loses cards (a counted amount read as one card against a
  whole hand given up: Narset, Jeskai Waymaster; Vaultguard Trooper; Duplicity) took the
  reading with MORE uses because its worth was more negative. `impact.count_once_ceiling` is
  the one helper: the repeat reading where it has fewer expected uses (its uses over a game
  times its chance of happening), else once; `link_draws` goes through it. No card's number
  moves (a card's total is never below 0); of the 16 cards with a negative-worth link, 13 now read
  fewer uses (Narset 1.510 to 0.557 on limited, Chandra, Flamecaller 1.314 to 0.523, Duplicity
  0.766 to 0.366, Jackdaw on Commander only) and 3 read the fewer already (Ajani Unrelenting,
  Sensation Gorger, The Unluckiest Planeswalker; `census1-3beb1dee.txt`),
  and the links of one ability now always take the same reading (Nael, Avizoa Aeronaut's did
  not). *Not made as worded in the removal and mana numbers*: there a use's worth differs between
  the two readings (a timed kill read against the board where a creature is, a repeating use
  against the board of each turn it goes off; mana made early worth more over the game), so
  fewer uses would raise 152 removal cards (231 card-board cells, every one up: Murderous
  Betrayal 0.531 to 0.764 on Brawl) and 2 mana cards (Erinis, Gloom Stalker 3.928 to 4.316,
  Purestrain Genestealer 2.128 to 2.431 on Brawl; `cmp-uses-everywhere.txt`). They keep the
  smaller value; no removal link's worth is negative, and the mana links that lose mana (filter
  lands, Cabal Stronghold) are mana abilities, which have no repeat reading. For the owner
  (backlog).
- **One walk for a plain creature of yours given up.** `mana._creatures_given` and
  `reads.creatures_given_up` / `paid_on_resolution` are one walk, `reads.creatures_given_up`:
  the controller's own option (`_choice_before`) to sacrifice plain creatures. The links read it
  on the card's repeating triggers, the mana family on every ability unit, a loyalty ability's
  included (each sacrifice once, however many clauses wait on it); "up to N" keeps each caller's
  answer by `up_to` (N for the mana family, one for the links; no such clause in the pool). On
  every ability unit of every Commander-legal card the one walk gives both old walks' answers but
  on one clause (`census2-33751623.txt`). In it a target whose controller phase leaves untyped is
  the controller's: the option is theirs, and "To sacrifice a permanent, its controller moves it
  from the battlefield directly to its owner's graveyard" (CR 701.21a). The one card it newly
  covers, in any number: Caesar, Legion's Emperor ("Whenever you attack, you may sacrifice
  another creature. When you do, choose two — …"), whose card-draw number goes 0.524 / 0.561 /
  0.587 to 0.768 / 1.087 / 1.029, as Kor, Cause of Vengeance reads (its pre-slice-2b value; no
  other number of it moves). A sacrifice another player performs stays out: Brain Gorgers ("any
  player may sacrifice a creature of their choice. If a player does, counter Brain Gorgers") and
  Prowling Pangolin are unchanged. Mandatory untyped sacrifices before a "when you do" (Minsc &
  Boo, Timeless Heroes; Victimize; Tip the Scales) are no option and neither walk reads them.
- **Corrections.** Over the slice (66527a6b to the fix round, every Commander-legal card,
  `linkdiff-66527a6b-765ba3f4.txt`) the leave links' FACTS change on 27 cards: `sacrifices` on 38
  links, and `conditional`, `own_condition` and `unpriced` on 8 links of 4 cards (Fireblade
  Artist, Surtland Flinger, Terror Ballista, Ziatora, the Incinerator); the card-draw links on 7
  cards (Caesar, Kor, Vampire Gourmand, Greven, Tribute to Horobi, Sephiroth, Eddie Brock) and
  the mana links on 3 (Ashnod, Fire Lord Ozai, Ziatora). The labels (`makes_you_sacrifice`,
  `removes`, `sweeps`) change on none, nor any served signal or `card_classify` answer
  (`lane-guard.txt`, 3,033 cards). Terror Ballista is no net row change (above): over the slice
  the removal row loses 14 / 4 / 29 cards and gains none; the wipe row does not move.
- **The rates the ceiling reads.** On limited they are measured: the attack rate and the combat
  shares (E20), the use-rate table (E28), the land drop, the cast trigger (`data/general_inputs.json`).
  On Brawl and Commander they are limited's, CARRIED (the code says "limited's, stated"); only a
  creature of yours dying or leaving is measured on each board (E24, E25), and the step, loyalty
  and drawing rates are the rules'. 97% of the ceiling's movers on those boards rest on carried
  rates (the review's census: all 149 opponents'-side movers on Commander, 369 of 371 on yours,
  289 of 324 in the card-draw number, all 20 in the mana number), while the stated `event_rate`
  and `spare_mana` leave a link at once. `Board.combat_rate` falls back to the stated
  `event_rate` for a combat event it has no share for, and `impact.repeat_rated` treats any
  combat as rated; no held link hits that today.
- **The removal row's leavers, classed by their text** (the review, "The removal row"; the
  opponents' side, before to after, the board it leaves on). Real removal a player counts on
  (10): General Kudro of Drannith 0.657 / 0.687 / 0.822 to 0.099 / 0.127 / 0.378, Skirsdag
  Flayer 0.808 to 0.389, Kiku, Night's Flower 0.808 to 0.389, Hand of Justice 0.755 to 0.412,
  Rune-Brand Juggler 0.776 to 0.392, Broadside Bombardiers 0.825 to 0.367, Bloodshot Cyclops
  0.638 to 0.392, Flameblast Dragon 0.537 to 0.410, Nefarox, Overlord of Grixis 0.537 to 0.410
  (Commander), Skarrgan Hellkite 0.496 to 0.146 (limited). Deck-dependent or narrow (12):
  Barrage Ogre, Lys Alana Scarblade, Rust Harvester, Apocalypse Hydra, Vikya, Scorching
  Stalwart, Rin and Seri, Inseparable, Jagged-Scar Archers, Keeper of the Dead, Bolrac-Clan
  Crusher, Tiger-Tribe Hunter, Tovolar's Huntmaster, Durkwood Tracker. Not removal anyone counts
  on (19): Aethertorch Renegade, Ballista Watcher, Bjorna, Nightfall Alchemist, Blood Aspirant,
  Fervent Paincaster, Flamewright, Korozda Gorgon, Slag Strider (pings of 1), Creepy Doll,
  Plague Fiend (a coin flip, the opponent's payment), Nimbus Champion, Sage-Eye Avengers
  (bounce), Tainted Specter (a symmetric ping the opponent can decline), Electryte, Gouged
  Zealot, Magus of the Scroll, Marjhan, Order of the Mirror, Trailblazer's Torch. The repeat
  reading drops the unread limit with the word, so it is an upper bound on a fully read
  repeating use: Viscerid Drone's snow-Swamp ability, its cost word dropped, reads 0.4834 where
  its easier Swamp ability, capped by the Swamp supply, reads 0.4670; Skirsdag Flayer's
  "Sacrifice a Human" is capped by all your creatures. And a card whose text guarantees one use
  now reads its use rate below once: Skirsdag Flayer is a Human and can sacrifice itself,
  Rune-Brand Juggler can suspect itself, Skarrgan Hellkite's riot can meet its own restriction
  (Skirsdag 0.808 to 0.389 on Commander). No ruling covers that; for the owner.

## Amendment, 2026-12-03: a ruling reaches its reason, and the terms of an instruction (the seventh grilling)

The owner asked to be questioned on everything that had been reported as reading wrongly and
kept because a decision already covered it. Fourteen such items were listed; the facts are in
`~/mtg/tuner-work/cause-graph/drafts/grill-facts-2026-12-02.md` and `grill-facts-2026-12-03.md`.
His rulings, each with its reason. NOTHING in this amendment is built yet except where it says
so; the order of work is at the end.

**How rulings and tests are applied from now on.**

- *A ruling reaches every case that shares its reason.* Each ruling is recorded with one
  sentence saying why, applied to every card that reason covers, and the cards that moved are
  listed afterwards; anything that crosses a row line or changes a swap is still flagged.
  Reason: three rulings of 2026-12-02 had each been built on one sentence shape and left its
  twin (an optional creature sacrifice on a trigger but not on a loyalty ability; "if you
  don't" but not "otherwise"; "you may" no condition, yet an optional trigger a count-once
  reason).
- *On a near-tie, the general formula's reading holds.* When a test compares two readings
  that both exist and adds no input, the reading the one formula gives is the default; a
  special reading has to earn its place at the owner's bar (about 1.5 times, 20 cards, both
  halves of the sets), even when it is what the code does today. Reason: the rule fixed
  before E42 kept "one certain use" for a one-shot ability on a near-tie, though the
  use-rate table is what the formula gives an activated ability.
- *The terms of an instruction are normalized once.* The owner asked why readings key on a
  sentence's wording at all. They key on phase's shapes, which mirror the sentence: a cost
  before the colon; "you may … If you do" as an optional effect and a condition on its
  outcome; "When you do" as a reflexive trigger; "unless" as a wrapper mark; "if you don't" as
  a negated condition; "otherwise" as an else branch. About twenty shared reads and about
  eighty sites in the four link modules each work out part of it. Ruling: ONE record per
  instruction in our own meaning layer over the parse, its **terms** (who decides; what it
  takes: nothing, a cost and the thing given up, a condition and what it asks about; which of
  several exclusive outcomes and what sets its chance), read first by the per-card numbers
  only; the signal lanes move later, as their own step with a scoring run. Step 1 is a pure
  refactor that reproduces today's numbers exactly on every Commander-legal card; step 2
  applies the rulings as changes to one table from the terms' kinds to values. The remaining
  read slices on conditions, choices and outcomes fold into it. The vocabulary is in
  `mtg-utils/CONTEXT.md`, "Derived links and per-card numbers".

**What the table will say (rulings on values).**

- *A cost is priced by supply where the board measures it, and is a condition where it does
  not*, wherever the card writes it and whether the ability is one-shot or repeating. Measured
  supplies (the count-once whitelist's, `deaths.SUPPLIES`): mana (the use-rate table), plain
  creatures, lands, spare cards to discard, life above the winners' lower quartile, untapped
  creatures to tap, cards in the graveyard. Everything else (an artifact, energy, a sacrifice
  naming a type or quality, counters the read cannot count, tapping other kinds of permanent,
  an exile from a hand) reads the one condition value. (The question put to the owner listed a
  discard and life among the unpriced; that was the coordinator's error, corrected by the
  census of `drafts/design-proviso-record.md` §1.2: the ruling's principle is unchanged, the
  measured list is longer.) The record's design was checked before anything was built
  (`drafts/design-check-terms.md`: build with changes; twelve adopted, the design's §8), and
  step 1 is cut into slices: the record and its census with no reader, then card draw, mana
  and removal reading it one at a time, token makers left to step 2. Reason: the rules call an optional payment made as an effect
  resolves a cost (CR 118.12), so it is the same cost in another sentence; and a cost nobody
  prices was being read as free (1,366 cards carry one, 1,092 as an activation cost and 276
  as an additional cost to cast, by the design check's recount; about 620 links held to one
  full use: Aetherflux Conduit's fifty energy) while a mere condition took 0.70. Springbloom Druid's "you may sacrifice a
  land. If you do" reads by the supply of lands again (about 3.4 mana on limited, from 2.37).
- *A vote reads its smaller outcome in every number when there is more than one opponent; on a
  two-player board it reads the outcome the controller can force with their own vote and the
  card's stated tie rule*, and the smaller outcome where the card states none. Reason: the
  card-draw number took the smaller outcome and the removal, mana and token numbers counted
  every outcome in full (Magister of Worth 6.8 removals on Commander); and the rules define no
  tie (CR 701.38), so a card's own tie rule is what decides between two players (Plea for
  Power: 0 to about 2.1 cards there).
- *"You pick the player" stays your gain, less what the same card takes from that player.*
  Reason: you can pick yourself, so the gain is real; what was wrong is that Curse of
  Obsession's end-step discard of that player's hand was not subtracted.
- *One-shot abilities wait for a measurement.* The use-rate table's rows for abilities costing
  four or more are re-measured first, then E42's comparison is run again; until then a
  spend-the-card ability keeps one certain use. Reason: the table reading is the general one
  and was closer overall, but it is suspected of reading costly abilities low, which is
  exactly where the two readings disagree most.
- *Conditions are measured by what they ask.* One measurement splitting conditions into kinds
  (an added cost such as kicker, a count or type, an action this turn or this resolution, the
  target or a revealed card, and a condition on a repeating trigger per turn out), with token
  makers added to reach 20 cards a kind; a kind earns its own value only at the owner's bar,
  and reads 0.70 otherwise. Reason: four places lean away from 0.70 and only one had the cards
  to test.

**Row targets.**

- *The removal floor is re-derived once the reads settle*: the limited curve re-read at its
  knee on the corrected number, what the printed precons hold, and the row's line (half a
  plain kill spell in Commander, a fifth on two-player boards) re-read with it; the ten
  removal cards the count-once ceiling took out of the row are its test cards, and they leave
  the row meanwhile. Reason: the floor of 5 was set when the 55 printed precons held a median
  of 5.6 expected removals a game with 22 under it; on today's number they hold 4.2 with 42
  under it (3.7 and 47 with the upgrade guides' swaps applied), so the floor had become much
  stricter with no change in evidence.
- *A stopgap until then*: Commander's floor sits where it sat among the printed precons, the
  level 22 of the 55 fall under on today's number: 3.76 (the next amendment). Scoring run
  N90 against N89: swaps made for the interaction floor 42 to 22 over the 55 tunes;
  plan-consistent adds 494 / 391 / 153 to 505 / 411 / 162 and guide adds 109 / 105 / 49 to
  114 / 113 / 51 on the 25, the held-out twenty and the fresh ten (reported, never a gate).
  The two-player floor of 2 waits for the re-derivation. Left: the row shows a deck's
  removals rounded down to a tenth, so one deck of 110 (Blood Rites, 3.760028) displays
  "3.7 removals a game, floor 3.76 ok" (`drafts/review-floor-stopgap.md`).
- *Commander's carried rates stay carried, and say so.* Of the Commander board's 91 inputs 22
  are measured on engine games, 48 carried from limited, 13 stated. The removal row is
  sensitive to two of the carried ones (when a card is cast: a quarter either way moves the
  precons' median by about 0.22; what a timed sweep takes: about 0.6) and hardly at all to
  attack rates, combat shares or use rates. One check of those two against Playgroup's
  published figures is planned after the measurements above; the rest are no longer raised as
  defects.

**Order.** The terms record (scouted, then the pure refactor, then the table); the remaining
reads outside it (one summoning-sickness read for all three numbers, who gains the cards and
the card-draw shapes, costs that reduce themselves and keyword copies); then the three
measurements (costly ability rates and E42 again; conditions by what they ask; the removal
floor and line); then the card-draw row.

**Left as decided, and no longer raised:** kicker at 0.70 until its kind is measured;
conditional timed kills about 5% low; a typed dig read as a certain hit until the deck's hit
rate is read (queued); exact order on the pages until every number is read by the tuner.

### The record, slice 1 (2026-12-03): built, read by nothing

**What exists.** `mtg-utils/src/mtg_utils/_analysis/links/terms.py`: `terms(tree)` returns, once
per parsed tree (an in-memory `_xw_terms` memo, never persisted), one frozen `Terms` record per
instruction (an effect node, a cost leaf, a static definition, the ability root, the card's own
cast, a keyword whose links have no node), keyed by POSITION (`TermsKey`: the face, the unit's
origin and index, the field path from the unit's node; a cost `("costs", i, j)`), never by
`id()`. The fields are the design's after its check (`drafts/design-proviso-record.md` §8):
`decides`, `gives_up` (keys into `TreeTerms.payments`, each `Payment` held once with its
`what`, `when`, `surface`, `count` and the count-once whitelist's own `supply` standing and
`pool`), `conditions` (what each asks, whose, where the text puts it, settled always / never /
open), `after` (what an "if you do" waits on: a
free option, a payment, an action, a mandatory instruction, another player's option), `outcome`
(with `held`, `own`, `voters`, `tie_rule`), `choice` and `unplaced`. It differs from the design in
three places, each because one record has to say more than one thing: `decides`, `outcome` and
`choice` are tuples (Rhystic Study's "you may" and its opponent's "unless" on one instruction);
`After` tells a payment by a "pay" instruction from an action that gives something up;
`Payment.pool` names the supply. It is built over every root the link modules walk (the units, granted
definitions and triggers, tokens' and `GenericEffect`'s statics, emblems, delayed bodies, the
arms the shared walk prunes, kept as `unplaced`, and `decline` / `on_decline`); a nested ability
carries the conditions of what grants it (`placed: granting`). It calls the shared reads and
changes none of their answers; it reads no oracle text and states no number.

**Nothing reads it.** No lane, `card_classify`, `theme_presets`, `roles`, tuner or link module
imports it, directly or through another module (`test_nothing_reads_the_record`, the parsed
import closures); it sits in none of the tree store's, the signals index's or the card-reads
sidecar's code keys.

**The gates and tests** (`tests/mtg-utils/test_links_terms.py`): roster gates over the mirror
schema (every condition, quantity, cost leaf, wrapper / trigger / replacement field, player
reference and outcome container has a place or a stated reason it has none; a payment's
standing is the whitelist's reading of the same leaf); every raw gating feature of the scout's
census, regenerated at this base (1,006, `tests/fixtures/terms_raw_features.json`), has a place;
every link and wait the four families make on the testkit's cards has a record at its key;
65 golden records on 61 real cards, each the whole record of one instruction worked from its oracle
text; two loads of a card give equal keys and records.

**The departure census** (`~/mtg/tuner-work/cause-graph/impact/terms-1/census.py`,
`derive.py`, `flags.py`): every link of every Commander-legal card in the four families,
26,920, each found its record (no loose link). Each condition, option, decider, cost and outcome
fact was derived from the record by the design's §4.3 rules and compared with the link's own;
every one of the 1,526 differences sat under a named legacy flag, none under no flag (the
counts as built: `impact/terms-1/census-5f0e5a1b/census.txt`; after the fix round below, the
census's own section).

### The record, slice 1, fix round 1 (2026-12-03): right by the text

An independent review (`~/mtg/tuner-work/cause-graph/drafts/review-terms-1.md`) read 55 cards'
records against their oracle text and found the record wrong in a few systematic places the
census could not see, because each sat in a field the census did not compare or behind
`Condition.read_by`. Agreement with today's link facts is not the record being right: the record
is checked against the text (golden records, the review's card list), the census against the
record. After the fix round:

- **By the text.** A plus or zero loyalty ability gives up nothing, a minus one its count (CR
  606.4: Thomil, the Destroyer). One "you may" is recorded once: the trigger's own "may" (CR
  603.5) stays on the trigger's record and the clause that writes it, and an "if you do", "if you
  don't" or "when you do" arm carries no copy (its `After` points at the option; Magmasaur's
  decline arm no longer carries the option taken). The arm another player takes in an "unless"
  has its decider (CR 118.12a: Blazing Salvo's 5 damage). A tap of N creatures has its count
  (Heritage Druid). An effect's "up to" is its actor's option (Faerie Mechanist's "you may
  reveal"). A trigger's EVENT written as a condition is no condition (CR 603.4: battalion's
  `MinCoAttackers`, Boros Strike-Captain; `ExceptFirstDrawInDrawStep`; an `EventTime` "while" or
  "during", an event count, a state trigger's state, CR 603.8), but a STATE written on a trigger
  is one: phase writes a station tier in the same `EventTime` ("As long as this permanent has N
  or more charge counters on it, it has [abilities]", CR 721.2a), and the record keeps it, as the
  condition of what grants the trigger (fix round 2). Who ACTS is what the shared player reads
  name (`reads.instruction_player`, `lanes._shared.sacrifice_actor`); the record's decider is who
  is OFFERED the option (fix round 2): the offer phase writes (`reads.effect_offered_to`, a
  named player, the clause's own actor, a payment's payer), the player who sacrifices only where
  the text names that player back, else the controller ("you may look at the top card of target
  opponent's library" is yours: Precognition). Peace in Our Time's "that player may draw" is
  each player's, you on your turn; a player tag the shared read leaves with no side is
  `either_player` (`terms.UNSIDED_PLAYERS`).
- **`read_by` is gone.** A condition is in the record only where it reaches the instruction by
  the text: its own clause's; another clause's where the as-written read reaches it (Admiral's
  Order's counter, Baleful Mastery's exile, Burnout's draw and Ancient Animus's fight carry none).
  The two places the record departs from a shared read are one method each, with their cards
  and a census flag: `_departs` (who: an "unless" payer the player read names as you, a
  sacrifice the edict read keeps as yours; L46) and `_reaches` (a first clause's condition
  carried to the rest of its own sentence: A Killer Among Us; L47).
- **Keyword payments** take their standing from the count-once whitelist: a keyword's record
  gives up the cost leaves phase writes for it (Encore, Casualty, Bargain: one payment with the
  leaf); a keyword with no leaf (exploit, devour, emerge, blitz, offering, champion, gift, exert)
  has its own payment, "unread" since fix round 2 (the record cannot say: phase writes no cost
  for it; not "unmeasured", since a creature and mana are supplies the board measures), with
  what it gives up by its defining rule quoted in `terms.UNREAD_KEYWORD_PAYMENTS` for the table
  step to price.
- **The numbers' own conditions** (the design check's change 9) are listed beside the record as
  data, `terms.NUMBERS_OWN_CONDITIONS` (site, link fact, what it asks): `x-targets`, a delayed
  amount's later event, `declined`, a held-back use's condition word, another player stopping
  a draw, the other arm, a dig's found keep, the smaller outcome, a second copy.
- **"You pick the player" is no term.** The player a gain or a loss goes to is a link fact (who
  receives); the ruling's subtraction of what the card takes from that player is the card-draw
  links' to make (`DrawLink.compensates`, `target_side`). It is outside the record by design.
- **Shared reads, no cycle.** The builder calls the shared reads, made public where it needed a
  private one (the old names kept: `reads.present`, `gating_reads`, `choice_before`,
  `owner_index`, `instead_kind`, `DONE_CONDITIONS` and others; `core.watches_your_casts`;
  `sacrifice_actor`, since slice 2 in `reads`), and imports no link module it will be read by: the count-once
  whitelist's cost reads and supplies moved unchanged from `links.deaths` to `links.supplies`,
  which both import (`deaths` keeps every old name). No link fact, number or lane moves (the
  whole-pool identity).

**The census after the fix round** (`~/mtg/tuner-work/cause-graph/impact/terms-1/`, run on the
branch; output `impact/terms-1-fix1/census-<commit>/census.txt`, the before/after table
`impact/terms-1-fix1/census-compare.txt`). Every open condition the record holds is compared
(no `read_by` filter); new facts compared: `loyalty_given` and the count-once `cost_words`. The
catch-all flags were tightened to one site and the exact shape each (L1, L6, L15, L16, L19, L25,
L35). 1,898 differences on 26,920 links, every one under a named flag, none unflagged, no loose
link. New flags: L45 card draw's trigger-level "you may" on every instruction (243), L48 a
trigger's event read as an intervening "if" (97), L50 a -X loyalty read as -1 (15), L51 cost
words read for the card's own activated abilities only (15), L52 a made token's mana link with
its maker's words (1); L46, L47 and L49 file none. What the census compares, and each reading it
states as outside the record with the reason and the module that owns it (the removal number's
`x`, `spares` / `keeps`, `random_target`, `attacked`; card draw's `chooser`, `discards`,
`costs`, `delivered_share`; mana's `lands_lost`, `restricted`, `delay`, `chosen`; a condition's
`asks`; a vote's voters and tie; card-level and keyword payments; the use-fact `unpriced`
words), is in the census's `README.md`.

**Open, both facts recorded and the cards listed:** whether a carried "you may" reaches a
"then shuffle" tail; whether a class level, level counters, a counter threshold and "solved"
are restrictions or a payment made before (L31's 9 cards); whether the "otherwise" of an "if you
do" on an own option is an own condition, as the shared read takes it, where its "if you don't"
twin is not (L36: Fraying Line).

### The record, slice 1, fix round 2 (2026-12-03): four record fixes

The fix round's verification (`drafts/review-terms-1.md`, "Follow-up: the fix round") found
three of its changes wrong by the text, and one standing wrong. After fix round 2:

- **A station tier stays a condition** (CR 721.2a): `terms.TRIGGER_EVENT_CONDITIONS` is a table
  by tag of the event qualifiers, each with why and a card; a station tier, the same
  `EventTime(HasCounters)` as Bristlebane Battler's "while" and Darksteel Reactor's state
  trigger, is told by the card's station keyword (CR 702.184a) and the charge counter its rule
  counts (`terms._station_tier`), and kept as a `granting` condition: 16 triggers on 15 cards
  (H.M.S. Bounty, D-7 Battle Cruiser).
- **Who decides is who is offered the option** (above): 3 deciders change, all to you
  (Precognition, Predatory Nightstalker, Xanathar, Guild Kingpin).
- **An arm follows its decider.** An optional trigger's "may" is whoever's the "may" phase also
  writes on its first clause (6 trigger records: Horn of Plenty, Jace, Multiverse Architect).
  Once every record is built, each `After` says whose option it waits on as that option's
  record does (`terms.option_deciders`, `terms.AFTER_DECIDER`): 21 arms now wait on another
  player's option (Chain Lightning, Horn of Plenty, Charismatic Conqueror; Peace in Our Time's
  is among them though its option is each player's, yours on your own turn: the arm's value
  is two-valued where the decider's is not, a gap listed for the next slice),
  5 on one of yours (Slicer, Hired Muscle; Superior Spider-Man). The "if you do" reads walk the
  chain the arm is in: 25 of the 26 arms that pointed at no instruction now point at theirs (a
  delayed trigger's "pay … If you don't": Pact of Negation); Lukka, Wayward Bonder's "otherwise"
  arm says why in `unplaced` (`terms.UNPLACED_AFTER`). A test over every testkit card holds that
  no record contradicts its own option.
- **A keyword payment with no cost leaf is "unread"** (above): exploit 23, devour 23, emerge 15,
  blitz 18, exert 28, gift 25, champion 12, offering 6, a handed-out casualty 3.

Nothing moves (the whole-pool identity) and nothing imports the record. The census
(`impact/terms-1-fix2/census-compare.txt`): 1,895 differences on 26,920 links (1,898 before),
none loose; 5 under no flag, each a link read the corrected record now shows: card draw reads an
"if the player does" after another player's payment as an own condition (`reads.condition_owned`
through `reads.choice_before`, which reads the offer by `player_scope` and `optional_for` only:
Curse of Chaos, Gix, Yawgmoth Praetor, Unifying Theory), and none after a mode's own option (the
same read walks the chain from the ability's `execute` only: Lord Skitter's Butcher, twice).

### The record, slice 2, part 1 (2026-12-03): an arm carries its option's decider

The third verification's first item. An `After` now says who decides the option it waits on
(`After.decider`, `Decider.who`'s vocabulary), not "yours" or "another player's":
`waits_on` says only what the instruction is (an option, a payment, an action, a mandatory
instruction, an option under a condition of its own; "another_option" is gone), and an option
not yours alone names nothing of yours given up. On the Commander-legal pool (1,877 arms;
`~/mtg/tuner-work/cause-graph/impact/terms-2/afters-part1.txt`): 1,401 wait on an option of
yours, 45 on another player's, and 47 whose decider may be you or another now say so: 21 each
player's on their own turn (Curse of Chaos, Gix, Yawgmoth Praetor, Unifying Theory, Peace in Our
Time, Horn of Plenty, Pillar Tombs of Aku), 13 any player's (Argothian Wurm, Browbeat), 7 a
chosen player's (Apathy, Dance of the Dead), 6 the controller of what the ability names (Chain
Lightning). Golden records pin Curse of Chaos, Gix, Unifying Theory and Peace in Our Time. The
departure census (`impact/terms-2/census-part1/`, the same comparison as fix round 2 with the
derivation reading the decider: an option is the controller's own only where its decider is
you) files the five differences fix round 2 left under no flag: L53, card draw reads an "if you
do" on an option that may be yours as your own (Curse of Chaos, Gix, Unifying Theory); L54, card
draw's read never reaches a mode's clause chain (Lord Skitter's Butcher, twice). 1,895
differences, none under no flag. Who sacrifices (CR 701.21a, `sacrifice_actor` and the
`TARGETED_PLAYERS` it returns) moved from `lanes._shared` to `_card_ir/crosswalk/reads.py`,
re-exported from the lanes module, so the record imports no lane module.

### The record, slice 2 (2026-12-03): card draw reads the record

The card-draw links are the first family to read the record, as a pure refactor: every field
of every link and wait of the four families, and every per-card number, is byte-identical on
the Commander-legal pool (proofs in `~/mtg/tuner-work/cause-graph/impact/terms-2/`).

**What is derived.** `draws` reads each link's facts off the record at the key of the
instruction it is built from (`terms.site`; a keyword's own link, cascade's cast, at its
keyword's record, `terms.keyword_site`), by the design's §4.3 views at the end of `terms.py`.
The views are literal and family-neutral (fix round 1, below): each is the §4.3 rule as
written, holds no card-draw rule, and is what the mana and removal slices will read as it is.
`conditional` (an open condition the counted cast does not settle, wherever the text places
it, an "otherwise" arm's flipped "if" and an activation restriction included; or an "if you
do" / "if you don't" / "when you do", or its "otherwise", that is no free decline of the
controller's own option and no creature priced on a repeating trigger), `own_condition`
(every such condition the controller's, an "if you do" on an option whose decider is the
controller), `cast_elsewhere` (a condition settled never), `optional` (a "you may" of the
controller's taken for it, wherever the record writes it, not carried, no creature priced
for it), `opponent_decides` (a decider not the controller, or an "if you do" on an option not
the controller's alone), the resolving part of `sacrifices` (`terms.creatures_given`; an
activation cost's stay the use facts', `deaths.unit_use_facts`, the removal slice's) and each
instruction's `branch` (the record's outcomes, `terms.outcomes`, an "if you win" among them,
read through `legacy.draw_outcomes`; a group numbered where the walk first meets it; a search
whose card a later put decides keeps that put's branch, `_deciding_put_branch`, as before).
Deleted from `draws`: `_opponent_pays` (now L20's predicate), `_gated`, `_base`'s condition /
option / paid block and its six shared-read calls (`effect_conditional`, `effect_gated`,
`effect_condition_owned`, `effect_cast_elsewhere`, `creatures_paid_for`,
`restricting_conditions`), `_whose`'s decider (it now gives only whose), the gift's and
hideaway's forced `conditional`, and `_steps`' own arms walk (`open_arms` and the `Branch`
built from `exclusive_arms`, which `_steps` still asks only whether an "else" continues an
"instead"). `chooser` stays computed as before: the record holds a pile's chooser only for
`SeparateIntoPiles`, and no term for who splits a search's or a reveal's cards (the census's
"outside the record"). A card-draw link with no record at its key raises (`LookupError`): it
is a root the record's builder does not walk (the design check's change 8), and a default
would be a fact read from nothing. No card hits it on the whole pool (0 of 35,454 cards, 8,075
card-draw links, `impact/terms-2-fix1/loose.py`), and nothing outside `_analysis/links/`
builds card-draw links yet, so it can stop a tool or a test, not a tune.

**The legacy table** (`_analysis/links/legacy.py`, `DRAW`, applied in one place:
`legacy.draw_facts`, and `legacy.draw_outcomes` for `branch`): 29 rows, each a flag of the
departure census (a letter added where one census flag holds several shapes; L5 and L9b are
the design's L5 exclusive outcomes and L9 activation-restriction gate), the facts it turns,
its predicate as code naming one shape, a reason, the cards it changes (removing the row alone
changes a link of theirs, measured by `impact/terms-2-fix1/shadow.py`) and `blocked_by`: what
must be fixed before the row can be deleted without a wrong answer by the card's text, empty
where it can simply be deleted once ruled on. A row rewrites what the derivation reads
(`reads`), sets a value after it (`sets`) or adds a count-once word (`words`):

| flag | facts | predicate | cards | blocked by |
|---|---|---|---|---|
| L5 | conditional, own, cast_elsewhere | an "otherwise" arm (its flipped "if", the "if you do" it is the rest of): weighed as a branch | 17 | |
| L9 | conditional, own, branch | a flip with no share, an "if you win" (its "won" outcome dropped) | 1 | |
| L12 | conditional, own | a label chosen as the permanent entered | 7 | |
| L12b | conditional, own | a Ring-bearer chosen, filed as a mode chosen as it entered | 3 | no condition in the record (Galadriel, Gandalf) |
| L27 | conditional, own | a condition of what grants the ability (`granting`) | 15 | |
| L28 | conditional | an `unplaced` condition (unparsed, a guessed outcome) | 1 | The Toymaker's Trap's guess unplaced |
| L31 | conditional, own | an activation restriction on the card's own state | 5 | |
| L9b | own | an "Activate only if" condition of the controller's | 1 | |
| L33 | conditional | the recovery stage's "a condition" mark | 5 | |
| L34 | conditional, own | a condition settled never | 5 | |
| L48 | conditional, own | the trigger's event written as its condition | 39 | |
| L53 | own | an "if you do" on an option of each / a chosen / any player | 3 | |
| L25 | opponent_decides, optional | another player's "may" on the clause itself or a named player's | 39 | |
| L25b | opponent_decides | a "may" carried from an earlier clause, its decider not the controller alone | 9 | each player's decider not resolved against the link's own player (Snort, Wheel of Potential) |
| L49 | opponent_decides | another player's "up to" | 1 | |
| L43 | opponent_decides | an "if you do" on another player's option | 13 | |
| L10 | optional | an "up to" of the controller's | 178 | |
| L10b | optional | cascade's "You may cast" (the keyword's record) | 37 | |
| L10c | optional | exploit's or exert's "may" on the instructions its trigger buys | 8 | |
| L10d | optional | a replacement's "you may … instead" (dredge, Abundance) | 17 | |
| L45 | optional | the controller's own trigger "you may" | 237 | |
| L45b | optional | another player's trigger "may" | 1 | Horn of Plenty's delayed body |
| L19 | conditional | a gift's delivery | 11 | no "if its gift cost was paid" |
| L19b | conditional | a hideaway's link | 16 | keyed at the trigger's conceal (the play's condition and "You may play" option unread) |
| L41 | own | a static's play permission (holds on 67 cards, changes 1) | 1 | |
| L54 | own | an "if you do" whose option sits in a mode with it, not found from the root | 1 | |
| L20 | opponent_decides | another player's payment anywhere in the unit | 7 | Horn of Plenty's delayed body |
| L20b | opponent_decides | `instruction_player`'s decider on a draw | 4 | |
| L2 | unpriced | R6 on an optional rated repeating trigger | 210 | |

With the table emptied, the facts are the literal views' alone: 1,055 field differences from
main on the pool's 7,615 card-draw links (771 cards), every one named by a row. The departure
census's `derive.py` holds the rules the views held before fix round 1, so the
census's card-draw differences (768: conditional 105, own_condition 29, decided 64, optional
283, option_held 210) are 287 fewer: optional 251 (L10 to L10d), conditional 18, own 2 and
count-once words 14 (L5), own 1 (L9b), branch 1 (L9). The census's other card-draw rows are
outside this slice (L35 branch 4: the search's put, unchanged; L22 / L23 sacrifices 15 and
L51 cost words 1: the activation cost's use facts, `deaths`). `draws.py` is 30 lines shorter
(3,061 to 3,031); `legacy.py` (844 lines with the table) is new.

**What reads the record now.** `draws` and `legacy` import `terms`, nothing else. By the import
graph, removal (`deaths`, `impact`), mana (`mana`, `mana_impact`) and `bodies` reach `terms`
only through `draws` (`labels`' card-draw views, reached by way of `card_reads` and
`theme_presets`, and the numbers' type hints of `DrawLink`), never by importing it (a test).
`terms` and `legacy` sit in the signals index's code key and in the card-reads write-back
sidecar's (`card_reads._READERS`, walked by `write_back.content_key`), so both invalidate by
themselves, and in none of the tree store's. No lane's value moved (production
`extract_signals`, `card_classify` and the tuner reads on the whole pool).

**Fix round 1** (2026-12-03; the independent review `drafts/review-terms-2.md`). Three card-draw
readings sat inside the views: `optional` counted a "you may" only where written on the
instruction, the trigger or a named player (now L10 to L10d), `outcomes` dropped the "won"
outcome (now L9's, through `draw_outcomes`), and `own_condition` read an activation restriction
as never the controller's own (now L9b); `open_conditions`, `after_is_condition` and
`cast_elsewhere` left out an "otherwise" arm (now L5). Rows wider than their reason were split
(L12 / L12b, L25 / L25b / L49, L45 / L45b, L20 / L20b, L19 / L19b) and every row says what
blocks its deletion; the gaps are in the backlog with the review's record errors (Trynn,
Champion of Freedom; Gollum, Scheming Guide; Call of the Ring), none fixed here. The moved
`sacrifice_actor` code cites annihilator as CR 702.86a and the edict actors as CR 701.21a
alone. No link fact, number or lane value moved.

**Fix round 2** (2026-12-03; the verification `drafts/verify-terms-2-fix1.md`). A row can be
deleted alone as a visible change only where no other row hangs on it. A pair scan over every
two rows (`impact/terms-2-fix2/pairscan.py`: each row deleted alone, and where that gives a
fact that is neither card draw's reading nor the record's, every other row deleted with it; a
count-once word of `unpriced` is a fact apart, each added by its own reader) finds six rows
that cannot be: L20b undoes L25 on all four of its cards (Tell Me What You See, Palantír of
Orthanc, Combustible Gearhulk, Bane, Lord of Darkness), L20 undoes L43 on two (Gix, Yawgmoth
Praetor; Unifying Theory), L48 undoes L27 on four Station cards (Starship Enterprise), L45
undoes L10 (Trail of Crumbs) and L10c (Battlefield Scavenger), and L10 (15 cards) and L10c
(3) turn the `optional` L2 reads, so either deleted alone gives L2's count-once word to
triggers neither reading words (Weatherlight, Watchful Naga). Each names those rows in
`delete_with`; deleted with them, closed (`legacy.deleted_with`: L45 takes L10, L10c and L2),
no row gives such a fact on any Commander-legal card, and a test states it on a witness card
of each pair. Every row's count is unchanged. L25b names its gap (a seventh `blocked_by`):
the record's decider of Snort's "Each player may discard their hand and draw five cards" and
Wheel of Potential's "Each player may exile their hand and draw …" is `each_player` (Oath of
Scholars' `either_player`), never resolved against the link's own player, so with L25b deleted
the views give the controller's own draw `opponent_decides` True and `optional` False. L19b's
gap also loses Mosswort Bridge's "You may play the exiled card" option. The table is not
the only place card draw departs from the record: the two departures this section names as
outside the slice stay outside the table, and the legacy docstring and CLAUDE.md now say so
with their counts on the Commander-legal pool, measured by patching each away
(`impact/terms-2-fix2/outside.py`): the search's `branch` from its deciding put
(`_deciding_put_branch`, L35) on 2 links and 1 card's link count (Distant Memories, Loyal
Inventor, Scholar of New Horizons), and the activation cost's `sacrifices` from the use facts
(`deaths.unit_use_facts`) on 65 links of 63 cards.

### The record, slice 3 (2026-12-03): mana reads the record

The mana links are the second family to read the record, as a pure refactor: every field of
every link and wait of the four families, and every per-card number, is byte-identical on the
Commander-legal pool (proofs in `~/mtg/tuner-work/cause-graph/impact/terms-3/`).

**What is derived.** `mana` reads each link's `conditional`, `own_condition`,
`cast_elsewhere`, `optional`, `opponent_pays` (`terms.decided`: another player decides it) and
the resolving part of `sacrifices` (`terms.creatures_given`) off the record at the key of the
instruction it is built from (`terms.site`; firebending's own link at its keyword's record,
`terms.keyword_site`), through the same literal, family-neutral views card draw reads; no view
was added and the record is unchanged (its dump byte-identical to main's). Each link is built
with where it is read (`mana._Built`: the instruction, the root the old reading started from,
the activated ability whose restriction it read on a `Mana` effect, whether a conditional grant
hands it out) and its facts come from `legacy.mana_facts` on a `legacy.ManaRead`, which also
carries the unit's chain walk (`mana._chain_gate` and the wrappers it reads,
`mana._chain_to_mana`) for the rows that stand for it. A mana link with no record at its key
raises, as a card-draw link does: none on the whole pool, and nothing outside
`_analysis/links/` builds mana links yet.

**The table** (`legacy.MANA`, 29 rows, the `Departure` shape of `legacy.DRAW`; a row may now
set one value per fact or a value it computes from the read). Flags are the census's where it
filed the shape for mana, its card-draw flag where mana departs the same way (L10, L45), the
design's L5 for a flip, and new numbers where the census compared no such fact (it never
compared mana's `optional`):

| flag | facts | predicate | cards | blocked by |
|---|---|---|---|---|
| L5 | conditional, own | a coin flip's arm or an "if you win": a condition of chance | 1 | `ManaLink` holds no outcome fact: the flip's Treasure would be certain (The Gold Saucer); the same gap leaves a die roll's row certain with the table or without it, no row standing for it (Journey to the Lost City's "1—9 \| You may put a land card from among those cards onto the battlefield.") |
| L12 | conditional, own | a label chosen as the permanent entered | 1 | |
| L48 | conditional, own | a trigger's event written as a condition ("while you're the monarch") | 1 | |
| L27 | conditional, own | a condition of what grants the ability (`granting`) unread | 6 | |
| L39 | conditional, own | a granted trigger's own intervening "if" unread | 1 | |
| L31 | conditional, own | an activation restriction on the card's own state (station, level) | 4 | |
| L42 | conditional, own | an "Activate only if" read only on a `Mana` effect, not a token or land the ability makes | 3 | |
| L10 | optional | an "up to" of the controller's; on eight of its cards the text says "You may put" the land (Bounty of Skemfar, Eivor, Wolf-Kissed, Elvish Rejuvenator, Freestrider Lookout, Ignis Scientia, Kaslem's Stonetree, Shigeki, Jukai Visionary, Silverback Elder), where the record's optional is the right one by the text | 19 | the record's up_to where the text has none (Cavalier of Thorns, Hit It!: "Put a land card from among them onto the battlefield") |
| L45 | optional | the trigger's own "you may" read on every link it delivers | 20 | |
| L55 | optional | a "you may" in a mode or a die's row, off the trigger's clause chain | 2 | |
| L25 | opponent_pays | a "may" of a player who may be the controller (each, either, a target's controller) | 9 | the decider never resolved against the link's player (Kynaios and Tiro of Meletis, Oath of Lieges, Natural Balance); the row also turns Demolition Field, where its reason is not true: "That land's controller" of "target nonbasic land an opponent controls" is always an opponent, and the fault there is outside the record (below) |
| L44 | opponent_pays | an "unless" another player pays on the spell's first clause | 1 | |
| L19 | conditional | a gift's delivery, by its verb | 2 | no "if its gift cost was paid" at the delivery (card draw's L19) |
| L56 | conditional, own | a grant with a condition of its own: conditional, never own | 5 | |
| L7 | conditional | an "if you do" on the chain after an instruction no other player pays (`_chain_gate` "other"; both its cards "you may pay"), the link's own record waiting on nothing | 2 | the record does not carry it past "Then" (Canoptek Wraith, two readings) or to the tokens' ability (Vile Redeemer) |
| L7d | conditional | an "if you don't" on the chain after the controller's own free option (Vaan, Street Thief; Kellan, the Kid), which the record reads as none | 2 | |
| L7e | conditional | a condition the counted cast always meets (Apex of Power's "If this spell was cast from your hand") | 1 | |
| L7f | conditional | a target chosen by a count of what a player controls (`ControlsCount`; its one card counts lands): a target only some games hold | 1 | no condition for it in the record; with no legal target the trigger is removed (CR 603.3d), so the search would be certain (Oath of Lieges) |
| L7g | conditional | a condition on a clause after the link's own instruction (Recross the Paths's clash, after its land is put) | 1 | |
| L7b | conditional, own | another player's option on the chain (`_chain_gate` "opponent"): a condition, not the controller's | 5 | no condition on an amount others' choices count: Tempting Contract's Treasure would be unconditional; and neither the derived `conditional` nor the mana number reads another player's decision as a condition (`made()` takes the condition value only on `conditional`): Terrapact Intimidator's Landers ("target opponent may have you create two Lander tokens", the record holding the opponent's decision and no condition) would be counted as certain |
| L7h | opponent_pays | the same option: every link the unit delivers is that player's to decline (the predicate is L7b's, holding on 6 cards; it changes one, and on the rest sets what the record gives) | 1 | no decider for an amount others' choices count: Tempting Contract's Treasure would be no one else's decision |
| L4 | conditional | a reflexive "when you do" after an instruction that is no choice, read as holding whenever the ability resolves (`reads.reflexive_holds`; CR 603.12 says only that a reflexive trigger triggers on whether its event occurred earlier in the resolution) | 6 | |
| L7c | conditional, own | a counter threshold the card's own step trigger counts to: a delay | 1 | `delay`, outside the record, reads the same condition (Replicating Ring) |
| L21 | conditional | "Activate only during an opponent's turn": a timing | 1 | `lasts`, outside the record, reads the same restriction (Lavinia, Foil to Conspiracy) |
| L57 | optional | a "you may" on a link no trigger delivers itself (a spell's, an activated, loyalty, delayed or granted body's) | 33 | |
| L58 | optional | the controller's option on the trigger's clause chain, read on every link it delivers | 3 | |
| L58b | optional | another player's option on the chain read as the controller's (Smothering Tithe, Snowfall) | 2 | |
| L59 | optional | the option a creature is given up for on a repeating trigger | 3 | |
| L29 | sacrifices | a creature given up as any unit's option resolves, not only a repeating trigger's | 2 | |

With the table emptied, the facts are the literal views' alone: 170 field differences
(conditional 41, opponent_pays 11, optional 80, own_condition 1, sacrifices 2, count-once
words 35) on 126 of the pool's cards (3,668 mana links), each explained by a row whose
removal alone moves it, one of them by two (Oath of Lieges's count-once word "a condition":
L7f sets the condition it needs, L25 drops the `opponent_pays` that would withhold it), and each
row's removal alone moves exactly its stated cards (`impact/terms-3/shadow.py`; again after
fix round 1, `impact/terms-3-fix1/`). The pair scan (`impact/terms-3/pairscan.py`) finds two rows that
undo another: L45 undoes L10 on Rampant Frogantua and The Gitrog, Ravenous Ride, L56 undoes L27
on four cards (Alchemist's Talent, Joraga Treespeaker, Sorcerer Class, The World Tree); each
names it in `delete_with`, and deleted with it no row gives a fact neither reading has. After
fix round 1 split L7b, the scan (`impact/terms-3-fix1/proof/pairscan-*.json`) finds a third:
L7h deleted alone leaves L7b's condition on Tempting Contract's Treasure with no other player
deciding it, so `_link_words` adds "a condition", which neither reading has; L7h names L7b. No row
of one table turns a link of the other family, so no pair across `DRAW` and `MANA` does.

**What was deleted.** From `mana.py` (2,782 to 2,764 lines; 245 removed, 227 added, the most
of them docs): the condition, own-condition and cast-elsewhere reads at eight link
constructors, the gift's forced `conditional`, `_gated`, `_stated_condition` (the record's
"a condition" mark gives the same answer), `_creatures_given` (the record's payments, L29),
`_chooses` and `_controllers_option` (L58's predicate in `legacy`), `_opponent_pays` (the
record's decider gives the same answer), and `_unit_facts`' condition, opponent and option
overrides. The chain walk stays (`_chain_gate`, now over `_chain_to_mana`): `delay` reads
it. `lands_lost` reads the unit's clause chain (`mana._chain`) and `_waits_on` (whether the
next clause is an "if you do" on the instruction that takes the land), not the gate walk. The
derived facts read the walk only through rows: its verdict (`ManaRead.gate`) in L4 and L7 to
L7h, the wrappers it reads (`ManaRead.chain`) in L7, L7d, L7f, L7g, L55, L58 and L58b.

**What stays outside** (`impact/terms-3/outside.py`). An activation cost's
creatures in `sacrifices` (`deaths.creatures_sacrificed`, a use fact added to the record's
resolving ones, as card draw's: 24 links on 24 cards). The lands a use takes: `lands_lost` is
the owner of a land the record also holds as a payment (15 links on 15 cards: Springbloom
Druid's "you may sacrifice a land. If you do", Harrow's additional cost, Knight of the
Reliquary's activation cost); no derived mana fact reads a land payment as a cost (the "if you
do" on it is still a condition), the mana number subtracts `lands_lost` once, and a table step
that prices a land by supply reads one of the two, never both; an activation cost's land is
also in `spends`, the cap on uses, which is no second loss. The facts the record does not hold:
who receives (`whose` other than yours on 130 links, 31 of them a token's; `chosen` on 42),
how much (`amount` none on 279, `counts` on 40), what the mana pays for (`restricted`, 200),
how long it lasts (`lasts` past a step, 50), when it starts and stops (`delay` 1, `temporary`
4), what a use asks (`mana_in` on 575, `spends` on 87), and the count-once words of cost,
delivery and amount. Of the pool's 3,668 mana links, 511 are a token maker's.

**What the verification of fix round 1 found outside the table**
(`~/mtg/tuner-work/cause-graph/drafts/verify-terms-3-fix1.md`; older than the slice, moved by
none of it, each in the backlog). Two kinds of outside fact are no settled design. A use's mana
(`mana_in`), `spends` and the activation cost's creatures in `sacrifices` are costs the record
also holds as payments, the trap `lands_lost` is: the mana number reads the link's fact and
never the record's, so the four are settled together before a number reads the record's
payments (on 23 of the 24 creature links the counts agree; Springjack Pasture's "{T},
Sacrifice X Goats: Add X mana of any one color." is 3 on the link and has no count in the
record; `mana_in` and `spends` were not compared). And `whose` is wrong by the text on three
cards: Tempting Contract's "each opponent may create a Treasure token" reads yours; Rootweaver
Druid's search reads theirs, though "They each put one of those cards onto the battlefield
tapped under your control"; Demolition Field has one search link, "That land's controller may
search", marked yours though the land is "target nonbasic land an opponent controls", and no
link for "You may search your library for a basic land card, put it onto the battlefield, then
shuffle". L25's example there was that wrong `whose`; its blocker now names Natural Balance.
One question for the owner is recorded undecided in the backlog: whether the Hideouts'
mandatory "sacrifice it. When you do" is a condition when L4 is ruled on.

**What reads the record now.** `draws`, `mana` and `legacy` import `terms`; removal (`deaths`,
`impact`), the numbers and `bodies` reach it only through `draws` or `mana` (a test). The
signals index's and the card-reads sidecar's code keys (`card_reads._READERS` holds
`links.mana`) cover `terms` and `legacy`, so both invalidate by themselves; the tree store's
covers neither. No lane value moved.

### The record, slice 4 (2026-12-03): removal reads the record

The leave and death links are the third family to read the record, as a pure refactor: every
field of every link and wait of the four families, every per-card number on the three boards,
the four labels, the removal and wipe row answers, every commander need page that reads the
links and every lane value are byte-identical on the Commander-legal pool (proofs in
`~/mtg/tuner-work/cause-graph/impact/terms-4/`).

**What is derived.** Every builder of `deaths` reads its link's `conditional`,
`own_condition`, `cast_elsewhere`, `certain` (`terms.decided` turned over; on a route that is
not certain at all, damage, fight, shrink, loyalty and defense, `certain` is False whoever
decides, so the record's decider there turns no fact: 8 link builds on 5 cards), the resolving
part of `sacrifices` (`terms.creatures_given`) and `random_modes` (`legacy.random_modes`, the
record's `random` outcome) off the record at the key of the instruction it is built from: an
instruction or cost leaf (`_link`), a made object (`_made_link`), a planeswalker or battle
damaged (`_counter_damage_links`), the legend rule (`_legend_link`), a clause phase left
unparsed (`_recovered_link`, at its node), a static or handed-out toughness reduction (at the
static's definition), a keyword's own sacrifice (its keyword's record; a token's keyword at the
instruction that makes the token) and a Saga creature's own sacrifice (its rule's record,
`terms.rule_site`). The facts come from `legacy.death_facts` on a `legacy.DeathRead` (the
site, the builder, the unit, the root the old reading started from, the instruction, its role,
route and whether it names a creature; for a parked clause the recovery's reading and whether
an opponent picks). A leave link with no record at its key raises: none on the whole pool.

The count-once whitelist's cost reads, which the card-draw and mana links share
(`deaths.ability_blockers`, `unit_use_facts`), read the record of the card's own activated
ability (`deaths.use_record_facts`): the measured supplies a cost spends
(`terms.supplies_spent`: the removal and card-draw links' `spends`) and the cost leaves the
whitelist does not price, in its words and order (`terms.unmeasured_costs`,
`supplies.cost_word`), each departure a row of `legacy.USES` naming the families it turns. The
record and its payments are unchanged (the dump byte-identical to main's); the new views
(`creatures_paid`, `supplies_spent`, `unmeasured_costs`, `activation_payments`, `rule_site`,
`legacy.random_modes`) are literal, each tested on five cards whose value was written from the
text first.

**The table** (`legacy.DEATH`, 30 rows; `legacy.USES`, 2; `cards` counts every card the bulk holds
whose links the row changes, 35,454 cards, since the fix round below):

| flag | facts | shape | cards | blocked by | delete with |
|---|---|---|---|---|---|
| L5 | conditional, own | a coin flip's or clash's arm: a condition of chance | 19 | `DeathLink` holds no outcome fact (Boompile's destroy-all would be certain) | |
| L48 | conditional, own | a trigger's event written as a condition: an intervening "if" | 51 | | L27 |
| L12 | conditional, own | a label chosen as the permanent entered: an own condition | 5 | | |
| L3 | conditional, own | an activation restriction: no condition (the whitelist's word) | 70 | the whitelist's restriction word and `attacked` read it outside the record (Ancient Hellkite, Greater Gargadon) | |
| L27 | conditional, own | what grants the ability, its conditions unread | 19 | | |
| L4 | conditional, own | a reflexive "when you do" after an instruction that is no choice: holds | 25 | | |
| L8 | conditional, own | "If X is N or more" on the clause: the X paid (`x_needed`) | 4 | `x_needed` reads it outside the record (Martial Coup) | |
| L8b | conditional, own | `TargetMatchesFilter` on the clause: a narrowing | 15 | `narrowed` reads it outside the record (Hydroblast) | |
| L8c | conditional, own | an "instead" with no base form beside it (the unit's one instruction) | 1 | the record's "instead" a condition of the one instruction for both forms (Cut Propulsion) | |
| L8e | conditional, own | an "instead" beside its base form under another verb, read as one with none | 14 | | |
| L8d | conditional, own | how a spell was paid for, a rider of its first instruction | 1 | | |
| L13 | conditional, own | a condition that holds whenever the target is a creature | 1 | one condition for every permanent the link names (Mythos of Nethroi) | |
| L26 | conditional, own | a cost leaf read under its ability's first-clause conditions | 3 | | |
| L61 | conditional, own | a stated condition no node carries, unread on the planeswalker / battle damage | 6 | | |
| L62 | conditional, own, cast_elsewhere, decided | a handed-out ability's cost and planeswalker / battle damage: no terms | 10 | | |
| L15 | the four | the legend rule's link (CR 704.5j): no terms | 13 | | |
| L32 | the four | a static or handed-out toughness reduction: no condition | 13 | | |
| L16 | the four | a parked clause reads none of the record's terms but a stated condition | 7 | | |
| L16b | conditional | a parked clause after a flip typed with no outcome: a condition | 2 | no outcome in the record (Goblin Assassin's sacrifice would be certain) | |
| L16c | conditional | a parked "sacrifice it" of a card that is no creature | 2 | | |
| L16d | decided | a parked clause reaching what an opponent chose: theirs to decide | 1 | no decider in the record (Oracle en-Vec) | |
| L36 | own | the "otherwise" of an "if you do" on the controller's option: own | 2 | | |
| L28 | conditional | a condition the record cannot place (a guessed outcome) | 1 | no condition in the record (The Toymaker's Trap) | |
| L28b | conditional | the ability's own condition the record cannot place (`OnlyIfStatic`), kept on the ability's record only | 1 | not carried to its instructions (Outfitted Jouster) | |
| L25 | decided | another player's "may" on the clause: no other player's decision | 3 | | |
| L37 | decided | a pile another player splits: no other player's decision | 2 | | |
| L43 | decided | after another player's option declined: no one else decides | 2 | | |
| L17 | decided | "Its controller may exile it": that player decides | 2 | the record's "its controller may" is the controller's (Livio, Oathsworn Sentinel) | |
| L17b | decided | a sacrifice another player may decline at a penalty (`punisher_choice`): another's decision | 6 | the same, Star Athlete | L25 |
| L17c | decided | a sacrifice of your own permanent you may decline at a penalty, read as another's decision | 2 | | |
| L30 (USES) | cost words | the mana number's land of any land type: measured | 1 | | (mana) |
| L60 (USES) | cost words | a cost leaf phase could not parse: "unimplemented" | 13 | no payment in the record | (removal, card draw, mana) |

With `DEATH` emptied, the facts are the literal views' alone: on every card the bulk holds, 668
field differences (conditional 336, own_condition 38, certain 15, count-once words 279) on 291
cards (13,626 leave links), each explained by a row whose removal alone moves it, and each row's
removal alone moves exactly its stated cards (on the Commander-legal pool, as the slice first
measured with `shadow.py`, 614 on 270 cards of 12,765 leave links). With `USES` emptied, 14
cards' links move (removal 6, card draw 4, mana 5; Commander-legal, 7), each by a row naming
that family (the review's `scan.py --all --uses`, `impact/terms-4-fix1/`). The pair scan
(`pairscan.py`, and the same scan over the whole bulk) finds two rows that undo another: L48 undoes L27 on D-7 Battle
Cruiser and Dawnsire, Sunstar Dreadnought; L17b undoes L25 on five cards (Braids's Frightful
Return; Braids, Arisen Nightmare; Fandaniel, Telophoroi Ascian; Pillar Tombs of Aku; Rakdos,
Patron of Chaos). Across the tables, on the 2,578 trees with links of two or more families, no
row of `DEATH`, `DRAW` or `MANA` turns another family's link.

**What was deleted.** From `deaths.py` (5,864 to 5,812 (285 removed, 233 added, most of them docs) lines): `_conditional`,
`_carried_gate`, `_COST_RIDERS`, `_holds_for_a_creature`, `_wrapper_before`,
`_after_an_open_flip`, `_link`'s decider block, the condition reads at seven builders
(`effect_conditional`, `effect_condition_owned`, `effect_cast_elsewhere`,
`effect_decided_by_another`, `punisher_choice`), `_with_unread`'s condition lines (the record
holds the stated condition), `death_links`' `creatures_paid_for`, `activation_blockers`, and
the `cost_spends` and `cost_blockers` imports; `may_by_its_controller` moved to `legacy`. The
shared reads they called stay in `reads.py` (lanes call them).

**One owner each, and what stays outside** (`outside.py`). An activation cost's creatures are
`deaths.creatures_sacrificed`'s (the use fact the removal, card-draw and mana numbers read);
the record's plain-creature payments are the other side and no number reads them: they agree
on 12,111 of 12,256 activated abilities and differ on 145 of 140 cards (199 leave, 15 card-draw,
8 mana links): a sacrifice named by a type or quality the use fact counts ("Sacrifice a Goblin
creature" — Airdrop Condor), an X ("Sacrifice X creatures" — Krav, the Unredeemed), a filter
the record files as a plain creature and the use fact does not ("Sacrifice one or more
artifacts" — Radiant Lotus). A loyalty ability's cost is `deaths.ability_cost`'s; the record
holds only a minus ability's payment and no count for a -X (15 leave links on 9 cards). The
whitelist's "a condition" for an ability's own condition (`_condition_blockers`) stays a use
fact: the record files that condition on each instruction (4,110 abilities on 3,567 cards); so
do the restriction, event, limit, card and delivery words (the design check's change 2), the
card-draw and mana links' `random_modes` (3 card-draw links), and the mana number's `spends`
(slice 3's). An exclusive outcome no derived fact reads (an "instead", a die's row, a vote, an
"if not", labels, an "otherwise" the link reads as no condition) is L5's gap: 219 link builds.

**The proofs** (`terms-4/proof/`, main 3de045d1 against 50eedf73, the shared scratch cache):
`linkfacts` (every field of 12,765 leave, the card-draw, mana and body links and every wait),
`pool` (removal theirs and yours, `mana_made`, `bodies`, `cards_gained`, the removal and wipe
rows, three boards), `labels` (`removes`, `sweeps`, `makes_you_sacrifice` per link,
`pays_off_your_sacrifice` per wait, the card-level views, the two rows and
`creature_removals` on three boards) and `needs` (the 320 distinct needs of 3,790 commanders
that read the links, every read's value on the 9,240 cards with a leave link and each page's
full order) are byte-identical; `lanes` changes 0 of 32,573 cards; the record dump (189,078
lines) is byte-identical; no link of the whole pool (13,626 on 35,454 cards) is loose. Building
the leave links over the pool takes 3.32 s on main and 2.79 s on the branch with each tree's
record already built (6.28 s, once a tree, shared with the card-draw and mana links); one
`impact` pass over the pool 7.35 s and 7.88 s, likewise measured with every tree's record
already built: in a cold process nothing else builds the record first (no tuner path reads the
card-draw or mana links), so its first `impact` over a tree pays the record's build too, up to
about 6.3 s more over the whole pool, once a process (the card-reads sidecar's persisted leave
links spare a warm run).

**What reads the record now.** `deaths`, `draws`, `mana` and `legacy` import `terms`; the
numbers, `bodies` and `labels` reach it only through them (a test), and so does everything that
reads a leave link (`need_reads`, the lanes over `labels`, the card reads). The signals index's
code key covers `terms` and `legacy` and changes with this slice (the index is rebuilt in the
scoring run); the card-reads sidecar's (`card_reads._READERS` holds the leave links) covers
them; the tree store's covers neither. No lane value moved.

### The record, slice 4, fix round 1 (2026-12-04): every card the bulk holds

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-terms-4.md`) proved the
slice on every card the bulk holds, not only the Commander-legal ones, and found a link fact
that moved on a card the tuner serves: Outfitted Jouster (legal in Historic Brawl, Competitive
Brawl, Historic and Timeless): "If damage would be dealt to Outfitted Jouster while it's
equipped, prevent that damage. When damage is prevented this way, sacrifice an Equipment
attached to Outfitted Jouster." Its sacrifice link went from `conditional` True to False while
its count-once words still said "a condition". The old reading took the ability's own
condition (phase's `OnlyIfStatic`, "while it's equipped") from its root
(`reads.effect_conditional`): a prevention effect (CR 615.1a: "Effects that use the word
“prevent” are prevention effects"), which phase writes as a replacement; the record keeps a
condition it cannot place on the ability's own record (`unplaced`) and carries to the
ability's instructions only the conditions it places.
That is row L28b (1 card, none Commander-legal), blocked by the gap. From this round on, a
removal or use row's `cards` and every proof cover every card `CardPool.by_name` holds (35,454,
one an oracle id), against main: the whole-bulk facts dump (the review's `facts.py`: every field
of every leave, death, card-draw, mana and body link, every wait and the labels) differs, after
this round's fixes, on 0 cards in every family.

**The count-once words keep their order.** A row of `legacy.USES` added its word after the
record's, where the whitelist wrote each word in its cost leaf's order; on Mijo, the Bull (legal
nowhere), whose first cost leaf phase could not parse, the words went from ('unimplemented',
'effectcost') to ('effectcost', 'unimplemented'). A use row's word now carries its leaf's key
and takes that leaf's place (`legacy._in_cost_order`): on every activated ability of the bulk,
with and without the mana number's `any_land_type`, the record's words with the rows' equal
`supplies.cost_blockers`' walk word for word and in order (26,024 readings,
`impact/terms-4-fix1/wordsorder.py`; before the fix, Mijo's two differed).

**A row whose deletion would read one text twice says so.** On four rows that named no blocker,
a fact kept outside the record already reads the same text, so deleting the row would count it
twice or give a condition the text does not have; each now has a `blocked_by` naming that fact
and what must be settled first (which one owns the text), pinned by
`test_the_removal_rows_a_gap_blocks`. Measured on the Commander board with the row removed
(the review's `probe.py`, re-run at `impact/terms-4-fix1/out/probe-fix3.txt`, the removal
number theirs): L8b, Hydroblast ("Destroy target permanent if it's red.") is narrowed to red by
`deaths._target_check` and would also be conditional, 0.590 to 0.413; L8, Martial Coup ("If X
is 5 or more, destroy all other creatures.") waits for the X by `x_needed` and would also be
conditional, 7.153 to 5.007; L3, Ancient Hellkite ("Activate only if this creature is
attacking.") is used at the attack rate by `attacked` and would also be conditional, 0.181 to
0.127, and Greater Gargadon ("Activate only if this card is suspended.") would carry the
restriction word and "a condition" (yours 0.728 to 0.509); L13, Mythos of Nethroi ("Destroy
target nonland permanent if it's a creature or if {G}{W} was spent to cast this spell.") would
be conditional on a creature too, which always meets "if it's a creature", 0.790 to 0.553: a
link holds one condition for every permanent it names.

**L8c was two shapes.** Its reason, an "instead" phase types with no base form beside it that
stands for the instruction either way, is true of Cut Propulsion alone ("Target creature deals
damage to itself equal to its power. If that creature has flying, it deals twice that much
damage to itself instead.": one `DealDamage` under `TargetHasKeywordInstead`, beside only the
target it names); there deleting the row would make the damage conditional (0.790 to 0.553), so
L8c is now that one card, blocked by the gap. On the other 14 cards (Consign to Dream, Dark
Temper, Divine Smite, Expel from Orazca, Golden Demise, Grey Knight Paragon, Kellan's
Lightblades, Marsh Casualties, Rona's Vortex, Sweep Away, Toxic Stench, Twinstrike, Wildfire
Howl, Withering Curse; 15 links) the moved link is the "instead" result, whose base form is
another instruction of the unit under another verb ("Dark Temper deals 2 damage to target
creature. If you control a black permanent, destroy the creature instead."), which the old
reading's count of instructions of the same verb missed: row L8e, no blocker, deleted with
nothing once it is ruled on (the record reads the result conditional).

**L17b was two shapes.** Its reason, a punisher sacrifice is another player's decision, is true
where another player sacrifices (Braids, Arisen Nightmare's and Fandaniel's "each opponent
may", Braids's Frightful Return's and Rakdos, Patron of Chaos's "target opponent may", Pillar
Tombs of Aku's "that player may" on each player's upkeep, Innocent Traveler's "any opponent
may", and Star Athlete's "Its controller may sacrifice it", whose blocker stays). On Yawgmoth
Demon ("At the beginning of your upkeep, you may sacrifice an artifact. If you don't, tap this
creature and it deals 2 damage to you.") and Devouring Sugarmaw ("At the beginning of your
upkeep, you may sacrifice an artifact, enchantment, or token. If you don't, tap this
creature.") the option is the controller's own, as the record reads it: row L17c (2 cards, no
blocker), the record's "you may" on the clause over permanents named as the controller's
(`reads.filter_controller`), which Star Athlete's "it" (phase's `ParentTarget`) is not. L17b
keeps 6 cards (Innocent Traveler's link it holds on and does not move: the record already
reads another player's option there) and its `delete_with` L25.

The table after the round: `DEATH` 30 rows, `USES` 2; with `DEATH` emptied the 668 differences
on 291 cards are each named by a row whose removal alone moves exactly its stated cards, and the
pair scan over the whole bulk finds no pair of closures that gives a fact neither reading has
(`impact/terms-4-fix1/out/scan-all-*.txt`).

**A loose link raises on the tuner's own path.** A leave, death, card-draw, mana or body link
with no record at its key raises `LookupError` (`deaths._record_facts`,
`deaths.use_record_facts`, `draws`, `mana`), and nothing catches it: one loose link would stop
`extract_signals` for its card (the lanes over `labels` read the leave links), with it the
signals-index build, and every `deck-tune` whose pool holds the card. There are 0 on the whole
bulk today (every link of the five kinds on all 35,454 cards, the review's `facts.py`, re-run
on this round's code); card trees move only with a phase pin bump or a correction-layer edit,
and the pin bump's regeneration steps (the signals index over the whole pool) are where a new
one would show (`docs/phase-pin-bump.md`'s report sections). `test_no_link_of_the_snapshot_is_loose`
walks every card of the test snapshot.

**Citations.** `legacy._cost_rider` (moved from main's `deaths._conditional`) called Baleful
Mastery's "If the {1}{B} cost was paid" a kicker's, CR 118.9. CR 118.9 is alternative costs ("a
cost ... that its controller may pay rather than paying the spell's mana cost"), which Baleful
Mastery's "You may pay {1}{B} rather than pay this spell's mana cost" is; a kicker is an
additional cost (CR 118.8: "a cost listed in a spell's rules text ... that its controller must
pay at the same time they pay the spell's mana cost"; CR 702.33a: "'Kicker [cost]' means 'You
may pay an additional [cost] as you cast this spell.'"). The docstring now cites each for what
it is.

**Four questions for the owner, undecided** (each an unblocked row whose deletion would be a
ruling; the backlog lists them with the cards' text): L4, is a reflexive "when you do" after a
mandatory instruction a condition (Auron, Venerated Guardian; Back for More; Kraven's Last
Hunt)? L37, does an opponent splitting piles decide whether a creature dies, or only which (Make
an Example; Boneyard Parley)? L16c, is a parked self-sacrifice on a card that is no creature (an
Equipment's granted "Sacrifice [this]": Blazing Torch, Ninja's Kunai) a condition? L12, is a
mode chosen as the permanent entered (a Siege's "choose Khans or Dragons") a condition of the
mode's instructions?

## Amendment, 2026-12-03: the Commander floor's stopgap

**The ruling** (Dan, 2026-12-03). Commander's removal floor (`Board.removal_floor` on
`COMMANDER`) goes back where it sat among the printed precons, as a stopgap until it is
re-derived. When the floor of 5 was set (2026-11-28), 22 of the 55 printed Commander precons sat
under it, median 5.6. The removal number has been corrected since, mostly downward: at 6449f81b
the same precons hold a median of 4.16 and 42 sit under 5. This supersedes "Dan kept 5
(2026-11-29)" in "what the reviews found, and review as a standing step" ("The floor's anchor
moved"). The two-player floor (2, on `LIMITED`, which Brawl and Historic Brawl read), the
removal line, the wipe line and the row's logic do not change.

**The definition.** The floor is the level under which 22 of the 55 printed precons fall on the
removal number at 6449f81b, read as the tuner's own row reads it: each deck's interaction and
board-wipe cards' `roles.removals_a_game` times `Board.cards_seen` over the deck's size,
unrounded (`budgets.slot_budgets` over `hd.expanded(zones=("cards",))`, with
`budgets._removal_floor_row` wrapped in memory to read its events). It is the midpoint of the
22nd and 23rd lowest, to two decimals: Sultai Arisen 3.753968 and Blood Rites 3.760028, midpoint
3.756998, so **3.76**. That leaves 22 under by construction (the row's test of short is events
under the floor). To one decimal no value would do it: 3.7 leaves 21 under and 3.8 leaves 23.
The value is STATED. Script and output: `~/mtg/tuner-work/cause-graph/impact/floor-stopgap/`
(`f1_floor_rows.py`, the fact-finder's `grill-facts-2026-12-02/f1_precon_floor.py` recording
the row's `min` beside its events; `rows-6449f81b.json`, `rows-stopgap.json`,
`sorted-6449f81b.txt`, `table.txt`).

**Before and after.** The 55 printed precons, at the floor of 5 (6449f81b) and at 3.76. `min`
is the card count at which one more cut leaves the deck short: where it is under the cards held
the deck has removal to spare, and where it is above, the row asks for more. The expected
removals do not move.

| # | Precon | Expected removals a game | Under 5 | Under 3.76 | Cards held | `min` at 5 | `min` at 3.76 |
|---|---|---|---|---|---|---|---|
| 1 | CallForBackup_MOC | 1.5416 | yes | yes | 10 | 33 | 25 |
| 2 | MarduSurge_TDC | 2.1674 | yes | yes | 9 | 25 | 18 |
| 3 | QuickDraw_OTC | 2.3186 | yes | yes | 8 | 23 | 16 |
| 4 | SilverquillInfluence_SOC | 2.3598 | yes | yes | 11 | 26 | 19 |
| 5 | VirtueAndValor_WOC | 2.5021 | yes | yes | 7 | 21 | 14 |
| 6 | ExplorersOfTheDeep_LCC | 2.5288 | yes | yes | 10 | 24 | 17 |
| 7 | TyranidSwarm_40K | 2.6997 | yes | yes | 9 | 22 | 15 |
| 8 | MostWanted_OTC | 2.7996 | yes | yes | 10 | 22 | 16 |
| 9 | BlameGame_MKC | 3.1772 | yes | yes | 13 | 23 | 17 |
| 10 | GrandLarceny_OTC | 3.2071 | yes | yes | 10 | 20 | 13 |
| 11 | PartyTime_CLB | 3.2110 | yes | yes | 11 | 21 | 14 |
| 12 | DeathToll_DSC | 3.2770 | yes | yes | 12 | 22 | 15 |
| 13 | PeaceOffering_BLC | 3.2872 | yes | yes | 10 | 20 | 13 |
| 14 | EldraziIncursion_M3C | 3.3410 | yes | yes | 14 | 23 | 17 |
| 15 | AvengersAssemble_MSC | 3.4099 | yes | yes | 10 | 19 | 12 |
| 16 | AnimatedArmy_BLC | 3.4167 | yes | yes | 11 | 20 | 13 |
| 17 | LoreholdSpirit_SOC | 3.4504 | yes | yes | 9 | 18 | 11 |
| 18 | TinkerTime_MOC | 3.4522 | yes | yes | 13 | 22 | 15 |
| 19 | SliverSwarm_CMM | 3.6238 | yes | yes | 8 | 16 | 9 |
| 20 | DesertBloom_OTC | 3.6238 | yes | yes | 12 | 20 | 13 |
| 21 | TrickyTerrain_M3C | 3.6593 | yes | yes | 11 | 19 | 12 |
| 22 | SultaiArisen_TDC | 3.7540 | yes | yes | 9 | 16 | 10 |
| 23 | BloodRites_LCC | 3.7600 | yes | no | 10 | 17 | 10 |
| 24 | RidersOfRohan_LTC | 3.8561 | yes | no | 13 | 20 | 13 |
| 25 | CavalryCharge_MOC | 3.9075 | yes | no | 11 | 17 | 11 |
| 26 | DeepClueSea_MKC | 4.0323 | yes | no | 6 | 12 | 6 |
| 27 | CreativeEnergy_M3C | 4.0382 | yes | no | 7 | 13 | 7 |
| 28 | RevenantRecon_MKC | 4.1591 | yes | no | 14 | 19 | 13 |
| 29 | AbzanArmor_TDC | 4.2140 | yes | no | 10 | 15 | 9 |
| 30 | DanceOfTheElements_ECC | 4.2358 | yes | no | 14 | 19 | 13 |
| 31 | CounterIntelligence_EOC | 4.2677 | yes | no | 9 | 13 | 8 |
| 32 | TemurRoar_TDC | 4.3028 | yes | no | 17 | 21 | 15 |
| 33 | DeadlyDisguise_MKC | 4.3346 | yes | no | 11 | 15 | 10 |
| 34 | EternalMight_DRC | 4.3848 | yes | no | 11 | 15 | 10 |
| 35 | SquirreledAway_BLC | 4.5032 | yes | no | 16 | 19 | 14 |
| 36 | LivingEnergy_DRC | 4.5464 | yes | no | 11 | 14 | 10 |
| 37 | NecronDynasties_40K | 4.6005 | yes | no | 9 | 12 | 8 |
| 38 | FoodAndFellowship_LTC | 4.7953 | yes | no | 11 | 13 | 9 |
| 39 | JeskaiStriker_TDC | 4.8063 | yes | no | 15 | 17 | 12 |
| 40 | EnduringEnchantments_CMM | 4.8523 | yes | no | 12 | 13 | 10 |
| 41 | QuandrixUnlimited_SOC | 4.8677 | yes | no | 12 | 13 | 10 |
| 42 | VelociRampTor_LCC | 4.8867 | yes | no | 16 | 17 | 13 |
| 43 | WitherbloomPestilence_SOC | 5.1346 | no | no | 16 | 16 | 12 |
| 44 | AhoyMateys_LCC | 5.2430 | no | no | 11 | 11 | 8 |
| 45 | EldraziUnbound_CMM | 5.3110 | no | no | 22 | 21 | 16 |
| 46 | WorldShaper_EOC | 5.4189 | no | no | 17 | 16 | 12 |
| 47 | PrismariArtistry_SOC | 5.4249 | no | no | 14 | 13 | 10 |
| 48 | BlightCurse_ECC | 5.5067 | no | no | 26 | 24 | 18 |
| 49 | FamilyMatters_BLC | 5.6913 | no | no | 16 | 15 | 11 |
| 50 | PlaneswalkerParty_CMM | 5.7926 | no | no | 15 | 13 | 10 |
| 51 | GraveyardOverdrive_M3C | 5.9102 | no | no | 17 | 15 | 11 |
| 52 | TimeyWimey_WHO | 5.9699 | no | no | 13 | 11 | 9 |
| 53 | MultiverseReforged_FRC | 6.0374 | no | no | 13 | 11 | 9 |
| 54 | FaeDominion_WOC | 6.0939 | no | no | 15 | 13 | 10 |
| 55 | EndlessPunishment_DSC | 6.2958 | no | no | 19 | 16 | 12 |

- **Printed decks:** under the floor 42 to 22; a removal card to spare (`min` under the cards
  held) 11 to 28; removal cards short in all 327 to 97.
- **The same decks with their upgrade guides' swaps** (`impact/e27-decks/`, the `guide` files):
  under the floor 48 to 30; a card to spare 6 to 20; cards short in all 441 to 171.
- No per-card number moves: `impact` (theirs), `mana_made`, `bodies`, `cards_gained` and both
  row labels for a seeded 2,000 Commander-legal cards on the three boards are byte-identical
  before and after (`pool_sample.py`, `pool-check.txt`).

**What the proper re-derivation will do**, once the misread slices settle (the backlog's
"The Commander removal floor, re-derived"):
- re-read limited's win-rate curve at its knee on the corrected number;
- read again what the precons hold;
- re-read the row's line (half a plain kill spell) with it;
- take the ten real-removal cards the count-once ceiling took out of the row as its test cards
  (the slice 2c amendment's "Real removal a player counts on").

## Amendment, 2026-12-03: one summoning-sickness read

**The cause** (the review of slice 2c, finding 1). CR 302.6: "A creature's activated ability
with the tap symbol or the untap symbol in its activation cost can't be activated unless the
creature has been under its controller's control continuously since their most recent turn
began. A creature can't attack unless it has been under its controller's control continuously
since their most recent turn began." The removal and card-draw numbers waited only for a
trigger on the card's own attack, and not even that for a creature with vigilance, which only
keeps attacking from tapping it (CR 702.20b: "Attacking doesn't cause creatures with vigilance
to tap."). Haste is the exception (CR 702.10b, 702.10c).

**The read.** `deaths.summoning_sick` is the one read, and `impact.sick_wait` turns it into
`use_turns`' wait for all three numbers and `bodies` (the mana number since the fix round, on
the unit each link is read from: `ManaLink.sick`). A use waits a turn when the card is a
creature without haste and the use is a {T} or {Q} ability of its own, one a static of its own
gives it (the card alone, or a group the card is in: "All Slivers have '{T}: …'" on a Sliver,
`crosswalk.filter_takes_in_card`; CR 113.10: an effect that adds an ability states that the
object "has" it), or needs its own attack (`deaths.needs_its_attack`): a trigger on its own
attack, vigilance or not, narrowed or not ("attacks while saddled", CR 702.171b); on another
event of its own attack ("attacks and isn't blocked", CR 509.3g; afflict's "becomes blocked",
702.130a; enlist, 702.154a; becoming renowned, 702.112a); on an event of its own combat that its
attack sets off (becomes blocked, exerted, combat damage to a player); or a boast ("Activate
only if this creature attacked this turn", CR 702.142a; "while it is attacking" alike). A
keyword's own attack trigger read as a link with no unit (mobilize, CR 702.181a; decayed;
firebending, 702.189a) waits the same way (`deaths.keyword_trigger_sick`). Mobilize's trigger is
also a unit, which makes the tokens: phase types it as an `attacks` trigger watching nothing,
as it types "Whenever you attack" (which asks nothing of the card's own attack and does not
wait), so it is read off the card's Mobilize keyword and its tokens entering attacking
(`deaths._mobilize_trigger`), and its tokens wait as its sacrifice does. Combat damage to a
player does not wait on a card with ninjutsu or sneak (CR 702.49a, 702.190b): put onto the
battlefield attacking it is unblocked (CR 508.4, 508.4d) and can deal that damage the turn it
arrives; its controller picks the route and a free choice reads the outcome best for the thing
counted (the standing ruling; wrong, since the route has a cost: the amendment "a card that can
enter attacking has two routes, weighed" replaces it). It never "attacked" (CR 508.4), so its attack trigger still
waits (`deaths._enters_attacking`, read off `ConceptTree.card_alt_costs`). A Vehicle waits for
the same uses, since crewed it becomes an artifact creature (CR 301.7, 702.122a), as before for
its attack trigger. An event its block sets off as well (attacks or blocks, blocks or becomes
blocked, combat damage to a creature) waits only as far as its attack goes: a blocker asks no
time under its controller's control (CR 509.1a), so on the round the card arrives the use comes
at its block's share of the round's rate (`Board.combat_rate(event, attacking=False)`,
`use_turns`' `arrival_share`). An Aura's or Equipment's trigger on its creature's combat does
not wait: the creature it is on need not have arrived with it (the review's what-if wrongly
touched Laccolith Rig and Trailblazer's Torch). Nothing outside the shared walks is read; no
number is typed.

**A one-shot that waits** goes off the turn after each copy arrives (`impact.once_after`): the
copy's arrival share times the board's reach of that turn and, where the number reads what the
card is, the share of such copies still out by then (the repeating path's first weight; the
loyalty ultimate's reading). It is never above the use with no wait. It replaced a card one mana
dearer (`once(mana_value + wait)`), which read above the no-wait share for every limited six-drop
and not at all past mana value six, where the arrival rows stop. A one-shot whose own mana is
asked later still waits for that mana.

The stand-in survives in two branches of `use_turns`, both counted by the fix round's
verification (`drafts/verify-slice-sickness-fix1.md`, findings V2 and V3;
`verify-slice-sickness-fix1/oneshot-b2eb78b2.txt`):
- **An ability that asks at least one mana more than its card** (`asked >= mana_value + wait`)
  still reads `once(asked)`, with no stay: 83 cards, 138 rows a board (Akki Scrapchomper, Cruel
  Sadist, Denethor, Draconic Disciple). It is a cliff: Dismissive Pyromancer ({1}{R}), "{2}{R},
  {T}, Sacrifice this creature: It deals 4 damage to target creature", reads 0.7475 on limited,
  where the same card with an {R} ability would read 0.5079 by `once_after`.
- **A one-shot at a step the cast turn has passed, and a landfall one-shot** (no sickness, `wait`
  0) keep `once(mana_value + passed)`: 219 cards, 332 rows a board. Ten limited rows on six
  six-drops read above their own no-wait value (Child of Gaea, Cosmic Horror, Drifting Djinn,
  Thopter Assembly, Ratcatcher, Aesi, Tyrant of Gyre Strait: 0.6149 against 0.5937); seven-drops
  and up never wait.

Both are consistency fixes the rules support, for a later slice ("a one-off use is counted where
its card is still out", the backlog), not rulings.

**The mana number on the one read** (the fix round). The first commit kept the mana number's
own wait (`mana_impact._waits`, `_ATTACKING_EVENTS`), reporting that the one read would move it
on 44 cards. The independent review (`drafts/review-slice-sickness.md`, section "The mana
number's 44 cards, adjudicated") found that account wrong on 3 and adjudicated the rest by CR
302.6 (it binds a creature's {T} ability, a granted one included, and nothing binds a
noncreature): read on the unit, not on the link's applied facts, Orochi Merge-Keeper, Mul Daya
Channelers and Honored Hierarch were no disagreement (the one read waits for them too). The
duplicate is deleted: each link carries the one read on its unit (`ManaLink.sick`) and
`mana_impact._wait` keeps only the waits that are no sickness (an activation of a card that
enters tapped, CR 614.1d; one asking mana, stated). The mana number moved, against the commit
before, on 30 cards:
- **down on 15:** a creature's {T} that makes a mana token, whose token link described the
  token's own {T} (Black Market Tycoon 2.771 to 1.939 on limited, Glittermonger, Kibo, Svella,
  Fain, Sanar, Undercity Scrounger); a Vehicle's own combat (Aerial Surveyor 2.115 to 1.400,
  Careening Mine Cart, Colossal Plow, Rocketeer Boostbuggy, The Belligerent, Hoard Hauler, RMS
  Titanic); Gilded Ghoda's saddled attack;
- **up on 15:** the holder is no creature or the card has haste (Goldspan Dragon 1.694 to 2.137,
  Galazeth Prismari, Mm'menon, Nexos, Old-Growth Troll, Harold and Bob, Hydro-Man, Princess Yue,
  Ozai, the Phoenix King 1.927 to 2.924, Emrakul, the Exigent Doom's land); the grant leaves
  the card out, so holders already there tap at once (Esika, Thranduil the Strategist, Jaheira,
  Brightcap Badger); Llanowar Mentor (below);
- **not moved:** the group grants the card is in (Gemhide and Manaweft Sliver, Citanul
  Hierophants, Enduring Vitality, Inga and Esika, Battery Bearer, Ambulatory Reactor, Clement,
  Sachi, Joraga Treespeaker, Rok-Tahk), Orochi Merge-Keeper, Mul Daya Channelers, Honored
  Hierarch, and Rishkar, Peema Renegade, whose "each creature you control with a counter on it"
  the shared filter read takes in Rishkar (its own enters trigger can put the counter on it).

**What moved** (`~/mtg/tuner-work/cause-graph/impact/slice-sickness/`: `pool.py`,
`pool-base.json`, `pool-new.json`, `sickunits.py`, `compare.py`, `compare.txt`). Over the
32,573 Commander-legal cards on the three boards (limited / Brawl / Commander):

| number | movers | direction |
|---|---|---|
| removal, opponents' side | 99 / 98 / 98 | down, but one cell |
| removal, your side | 58 / 57 / 57 | down |
| cards | 155 / 157 / 155 | down |
| bodies | 37 / 37 / 37 | down |
| mana | 0 / 0 / 0 | |

306 cards move, every one with a use the read newly holds back: combat damage to a player 186,
becomes blocked 54, an attack trigger on a vigilance creature 15, boast 11, blocks or becomes
blocked 10, combat damage to a creature 10, attacks or blocks 8, exert 4, a Vehicle's combat
damage 3, two of these 5. Examples, limited (Commander): Saprazzan Heir 0.8292 to 0.5802 cards;
Dromar, the Banisher 0.4554 to 0.2556 (2.4150 to 1.5185) creatures; Oros, the Avenger 0.2842 to
0.1595 (1.1679 to 0.7343); Yennett, Cryptic Sovereign 1.1267 to 0.6449 (1.5747 to 1.0833)
cards, where the review's what-if (1.426) waited only the held-back reading and Yennett's draw
is not held back.

**The one cell up** in the first commit, Mordant Dragon on limited (0.4162 to 0.4310), came
from the dearer-card proxy; the fix round's `once_after` reads it 0.2184 / 0.2539 / 0.5095
(limited / Brawl / Commander). The review's 0.3357 / 0.3059 / 0.6793 left out the copy's stay
to the next turn.

**Rows.** The removal row loses 8 cards on limited (Ashmouth Hound, Evil Eye of Urborg, Laccolith
Warrior, Ornery Goblin, Shockmaw Dragon, Skewer Slinger, Swathcutter Giant, Sylvan Basilisk), 6
on Brawl (Acolyte of the Inferno, Electryte, Knight of the Mists, Laccolith Grunt, Laccolith
Titan, Laccolith Warrior) and 9 on Commander (Demon of Loathing, Dripping Dead, Electryte,
Engulfing Slagwurm, Grotesque Hybrid, Hapatra, Vizier of Poisons, Mephitic Ooze, Phage the
Untouchable, Spark Mage). The wipe row does not move.

**Lanes and tuner reads** (`lanes.py`, `lanediff.py`, `lane-guard.txt`: the 306 movers and 2,000
seeded with seed 11). Production `extract_signals` and the three labels differ on 0 cards. The
only link fact that changes is `sick` (143 leave links on 130 cards, 160 draw links, 37 body
links; no mana link); `BodyLink` gains `combat`. The tuner's reads of the removal number move
on movers only: `roles.removals_a_game` 265 card-board cells, `labels.creature_removals` 295,
`removes_for_a_row` 23, `issues._own_deaths_made` 160, `issues._sacrifices_made` 21.

**Tests.** `test_links_summoning_sickness.py`: Dromar, Oros, Yennett, Shadowmage Infiltrator,
Engulfing Slagwurm and Tuskeri Firewalker move, worked by hand; Glorybringer (haste), Trailblazer's
Torch (an Equipment) and Dark Confidant (an upkeep trigger) do not. Saprazzan Heir's test in
`test_links_count_once_ceiling.py` now pins the wait. With the old read in place, 26 of them fail
(`tests-oldread.txt`).

**The fix round** (`~/mtg/tuner-work/cause-graph/impact/slice-sickness-fix1/`, one commit a
finding, each pool run against the commit before: `compare-f1.txt`, `compare-f4.txt`,
`compare-f2.txt`, `compare-f3.txt`). F1, the missed own-attack shapes: 20 cards down (Ophidian
0.795 to 0.749 cards on limited, Bridled Bighorn 0.809 to 0.493 bodies). F4, the one-shot that
waits: 528 cards down, the removal row losing 8 / 4 / 26 more. F2, the mana number: the 30
above. F3, ninjutsu and sneak: 26 cards' damage triggers stop waiting; the 14 carrying one in a
number go back to their value before the slice exactly (Ninja of the Deep Hours 0.351 to 0.576
cards, Throat Slitter 0.240 to 0.413). The whole slice against be502fcf (`compare-slice.txt`):

| number | movers (limited / Brawl / Commander) | direction |
|---|---|---|
| removal, opponents' side | 213 / 197 / 235 | down |
| removal, your side | 228 / 262 / 237 | down |
| mana | 137 / 142 / 139 | down, but 14 up |
| bodies | 38 / 39 / 39 | down |
| cards | 242 / 285 / 262 | down |

779 cards move. The 14 above their value before the slice are the mana number's: the nine whose
holder is no creature or which have haste, the four whose grant leaves them out, and Llanowar
Mentor. The removal row loses 16 / 10 / 35 cards and gains none; the wipe row does not move.
Production `extract_signals`, the leave, mana and draw labels and `card_classify`'s card-only
answers differ on none of the 779 movers and 2,000 more (seed 1203; `guard-diff.txt`); the
tuner's reads of the removal number change on movers only.

**The second fix round** (its verification `drafts/verify-slice-sickness-fix1.md`, finding V1;
`~/mtg/tuner-work/cause-graph/impact/slice-sickness-fix2/`). Mobilize's tokens wait: the 13
Commander-legal cards with the keyword move, in `bodies` only and down on every board (Voice of
Victory 2.3275 to 1.6288 on limited, its hand value; Dalkovan Packbeasts 2.8616 to 1.8586); no
other number or row moves (`compare-fix1.txt`, `movers-fix1.txt`), nor `extract_signals` or the
labels on the 13 and 2,000 more (seed 1204, `guard-diff.txt`). With it the slice moves 792
cards, `bodies` on 51 / 52 / 52.

**Left as limits.** Llanowar Mentor's mana still RISES when its {T} waits (2.008 to 2.076 on
limited): `mana_impact._lasting` counts a token made on own turn t over the arrival rows of a
card of mana value t, so a token made late is credited turns before it was made, divided by
the reach of t; read at its root (the token arrives on t) 47 cards move, 17 up on limited
(`compare-f6x.txt`, an experiment), its own slice. Tokens a card makes itself are read as able
to tap at once under its own group grant (Thranduil the Strategist's Elves, Brightcap Badger's
Saprolings): the grant leaves the card out, and holders already there can. `bodies` applies the
flat event rate, not the combat rate, to a combat trigger's block share (Koma, World-Eater reads
58.7% above the review's hand value; older than the slice). "Enters or attacks" keeps the stated
event rate (its enters half needs no attack). Yennett, Cryptic Sovereign's two arms ("cast it",
"draw a card if you don't") add to 1.75 cards a use where they look exclusive (ruling R13); older
than the slice.

## Amendment, 2026-12-03: a one-off use is counted where its card is still out

**The cause.** A use that happens once, on a turn later than its card arrives, happens only in
the games that reach that turn and in which the card is still out. `impact.once_after` reads it
so: for each copy, its arrival share, times the board's reach of the turn of use, times the
copy's own stay to that turn (`_still_out`, by class, mana value and cast turn on limited). The
summoning-sickness amendment built it for a use that waits out sickness. Two branches of
`use_turns` still read a later one-off as "a card that costs as much as the ability asks"
(`once(asked)`, `once(mana_value + passed)`), which knows no stay and, past the arrival rows'
last mana value (7), no wait. This slice moves both onto `once_after` (one commit each). Scripts
and outputs: `~/mtg/tuner-work/cause-graph/impact/slice-one-off-timing/` (`pool.py`,
`compare.py`, `census.py`, `handwork.py`).

**The test of a mover** (the coordinator's ruling of 2026-12-03, replacing the brief's "every
mover goes down"): the use COUNT goes down or stays; no one-off use count is above the same use
with no wait; a number may rise only where the uses that drop out were worth less than nothing in
that number (the mana number nets the mana a use spends) and the use that remains is earlier,
and each such riser is listed.

**1. An ability that asks more mana than its card** (V2 of the sickness fix round's
verification). A one-off held back by a wait whose ability asks at least one mana more than its
card (`asked >= mana_value + wait`) read `once(asked)`. It now goes off on the first own turn
after each copy arrives that its wait is over and its own mana is there (`once_after`'s `ready`,
`board.arrival.first(asked)`: the stated rule of 2026-11-29, the later of the card's mana value
and the ability's mana), by reach and the copy's stay to that turn. Of the 83 cards' 138 rows a
board every one counts fewer uses but one, and none is above its no-wait share
(`census-p1.json`): Kaleidostone's mana use on limited rises from 0.6687 to 0.6836 (its
no-wait share is 0.8300; its mana number is 0 before and after, five mana in and five out, so
a comparison of the numbers does not show it; the slice's review, finding F1). Against 4014d9d3
(`compare-p1.txt`) 31 cards move: removal theirs 8 / 8 / 8, yours 25 / 25 / 25, cards 6 / 6 / 6,
bodies 3 / 3 / 3, mana 5 / 4 / 5 (limited / Brawl / Commander), every one through such a use
(read off the call's own arguments on both trees), every mover's use count down. Dismissive Pyromancer
("{2}{R}, {T}, Sacrifice this creature: It deals 4 damage to target creature") 0.7475 to 0.5286
creatures on limited, exactly the same card with an {R} ability (0.5286 at 4014d9d3; the
verification's 0.5079 does not reproduce there); Fire Shrine Keeper ({7}{R}) 0.7896 to 0.3649;
Shore Keeper 1.7525 to 0.8099 cards. One number rises: **Oashra Cultivator**'s mana on limited,
0.8756 to 0.9656 ("{2}{G}, {T}, Sacrifice this creature: Search your library for a basic land
card, put it onto the battlefield tapped, then shuffle", on a {G} creature). Its uses fall,
0.8372 to 0.6409, but the ones lost are late: the three-drop row it read cast on turns 7 and up,
where a tapped basic is worth less than the {2}{G} the use spends (2.884 mana on turn 3, 0.248 on
6, −0.331 on 7, −3.0 on 20); the use now falls on turn 3 (0.3128 of 0.6409). On Brawl and
Commander it falls (1.3893 to 1.1165, 2.1530 to 1.4177). The removal row loses Lightning-Core
Excavator on Commander (0.7230 to 0.4127); the wipe row does not move.

**2. A one-off at a step already passed, and a landfall one-off** (V3). A one-off with no wait
at a step of your own turn the cast has passed (your upkeep, draw step or first main phase; CR
500.1, 501.1) or on a land of yours entering read `once(mana_value + 1)`: above its own no-wait
share for ten limited rows on six-drops, and never later at all for a card of mana value seven or
more. It now goes off the turn after each copy arrives, by reach and stay (`once_after`, the
same composition). The 219 cards' 332 rows a board all count fewer uses; after it no row of
either branch reads above its no-wait share (`census-p2.json`; the 88 left are the no-wait
branch above). Against part 1's commit (`compare-p2.txt`) 209 cards move, all down, every use
count down, no number up: removal theirs 24 / 24 / 25, yours 98 / 98 / 99, mana 26 / 26 / 26,
bodies 3 / 3 / 3, cards 87 / 86 / 87. Child of Gaea and Thopter Assembly (their own leaving at
their first upkeep) 0.6149 to 0.3116 on limited, below the six-drop's no-wait 0.5937; Elder
Spawn ({4}{U}{U}{U}) 0.6149 to 0.3217; Seer's Sundial's landfall draw 0.4447 to 0.3392 cards.
The removal row loses Raka Sanctuary on limited, Guild Feud and Raka Sanctuary on Brawl, and
Biting Tether, Glistening Oil, Goblin Kaboomist, Guild Feud and Innocent Traveler // Malicious
Invader on Commander; the wipe row does not move. `once` is now used only for a one-off on the
turn its card arrives (and, with no wait, the dearer reading of one asking more mana, below).

**Left as they are** (the coordinator's ruling of 2026-12-03): a one-off that asks more mana than
its card with NO wait (a noncreature's or a land's spend-the-card ability) keeps
`once(max(mana_value, asked))`: 423 cards (649 rows a board). 88 limited rows already read above
their no-wait share (lands of mana value 0 with an {N} ability, Champion of Stray Souls, Soul of
Ravnica, Tomb Blade); the composition would raise the use count on 139 / 20 / 0 cards (the
Lockets 0.6888 to 0.7487, In the Trenches 0.5503 to 0.6638: a cheaper card's arrival row is cast
more often than a dearer one's) and lower it on 279 / 374 / 394 (`census-summary-4014d9d3.txt`).
These are the abilities the owner ruled wait for a measurement: the use-rate table's rows for
abilities costing four or more are re-measured first, then this comparison is run again. Also
left: the loyalty ultimate (`once(mana_value + loyalty_wait)` times the walker's stay), the mana
number's `ManaLink.delay` (Replicating Ring: its start shifted by the turns its counters take),
`transformed_once` (a card one mana dearer, stated) and `at_chapter` (a Saga's later chapter,
reach only, no stay).

**3. A made token's own lasting mana** (F6 of the sickness slice's review). `mana_impact._lasting`
priced a token made on own turn t over the arrival rows of a CARD of mana value t: a share of whose
seen copies are never cast and the rest cast later, so an early token read about half its turns,
and, the rows stopping at mana value 7, a late token was credited turns before it was made
(divided by the reach of t), so its lasting mana ROSE past turn 6 and Llanowar Mentor's mana rose
when its {T} was made to wait. A token made on turn t is in play from turn t: `_lasting` now
reads `impact.from_turn` (the reach of each later turn times the stay of what arrived that turn,
no arrival model), on the stay the board reads for a token (`_still_out` with no mana value:
`Board.stay_by_cast_turn`, E29's stay by class and cast turn, for a noncreature token on limited,
else `survives_other`; `survives_mana_creature` for a mana creature token). A land put onto the
battlefield was already read so (no arrival class: on curve) and does not move. `turn_weights`
and `arrival_profiles` share the same helper; no other number moves. Against part 2's commit
(`compare-p3.txt`) the mana number moves on 45 / 47 / 47 cards, every one through a made
token's lasting mana, its use counts unchanged: down on 28 / 44 / 44 (Llanowar Mentor 2.0763 to
1.4445 on limited, 2.9762 to 1.6434 on Brawl; Replicating Ring 23.84 to 14.36; Dyfed, the Guiding
Hand 12.92 to 6.02), up on 17 / 3 / 3. Every riser makes its token once and early, its use
counted on the card's arrival turn or soon after (`risers-p3.txt`, with each card's text and its
uses' worth by turn), where the new worth is higher: a tapped Powerstone made on turn 2 is 4.952
mana on limited (it read 2.411), on turn 4 3.315 (1.534). The 17 on limited: Arbalest Engineers,
Argothian Opportunist, David and Carol Marcus, Creators, Junkyard Genius and Thran Spider (a
token as each enters) and Urza, Powerstone Prodigy (on a discard, read once), 1.8905 to 2.2941;
Horned Stoneseeker and Wreck Hunter (as each enters) 2.0786 to 2.8396; Dora Milaje Elite 1.4550
to 1.9877; Stone Retrieval Unit 1.7372 to 1.8496; The Mana Rig (on a multicolored cast, read
once) 1.7937 to 2.0365; Ashnod, Flesh Mechanist (on its attack) 2.7816 to 2.8201; and Shuri's
Fabricator, The Brothers' War, Slagstone Refinery, Static Net and Vibranium Mining Mech (four-mana
cards, up 0.2% or less: their early gain all but matched by the late tail they lose). On Brawl
and Commander the lost late tail outweighs the gain on all but Dora Milaje Elite, Horned
Stoneseeker and Wreck Hunter (each up 1.2% or less). The rows do not move. Horned Stoneseeker's
"When this creature leaves the battlefield, sacrifice a Powerstone" is not read by the number (as
before).

**The whole slice** (4014d9d3 to the simplify pass, `compare-slice.txt`): 287 cards move, each
through one of the three reads (tagged off the call's own arguments on both trees). Removal
theirs 32 / 32 / 33 and yours 123 / 123 / 124, bodies 6 / 6 / 6 and cards 93 / 92 / 93, all down;
mana 76 / 77 / 78, up only on Oashra Cultivator (limited) and part 3's 17 / 3 / 3. The removal
row loses Raka Sanctuary on limited, Guild Feud and Raka Sanctuary on Brawl, and Biting Tether,
Glistening Oil, Goblin Kaboomist, Guild Feud, Innocent Traveler // Malicious Invader and
Lightning-Core Excavator on Commander; it gains none, and the wipe row does not move. No number
outside the movers differs from 4014d9d3, to the last bit. Production `extract_signals`, the
leave, mana and draw labels, `card_classify`'s answers and `roles.is_ramp` differ on none of the
287 and 2,000 more (seed 1205, `guard-diff.txt`); the tuner's reads of the removal number
(`roles.removals_a_game`, `labels.creature_removals`, `removes_for_a_row`,
`issues._sacrifices_made`, `issues._own_deaths_made`) change on movers only. No function the
slice changed is called outside `_analysis/links/`; they reach `roles`, `need_reads` and
`_tuner.issues` only through `impact`, `bodies` and the labels. The standing checks pass
(`standing-checks-1a67c12a.txt`); the draw check's rank agreement is 0.469 before and 0.470 after,
its median 0.909 and 0.908.

## Amendment, 2026-12-03: what a use is worth, four leftovers

Four small causes the last three reviews left (`drafts/review-one-off-timing.md` Q1 and Q3,
`drafts/review-slice-sickness.md` F5, `drafts/review-slice-2c.md` finding 7), one commit each,
none a ruling: each follows from the rules, the card's text or a standing ruling. Scripts and
outputs: `~/mtg/tuner-work/cause-graph/impact/slice-worth-leftovers/` (`pool.py` and
`compare.py`: every Commander-legal card on the three boards against the commit before, each
mover checked against its cause's structural tag; `handwork.py`: the tests' hand values from the
inputs alone).

**An optional activation is never worth less than nothing.** The mana number nets what a use
spends against what it makes over the turns left (`mana_impact._each_use`), so a late use of
Oashra Cultivator ("{2}{G}, {T}, Sacrifice this creature: Search your library for a basic land
card, put it onto the battlefield tapped") was worth 2.884 mana on turn 3 and -0.331 on turn 7.
Activating is its controller's choice (CR 117.1b: "A player may activate an activated ability
any time they have priority"), as is an optional trigger's (CR 603.5: "The choice is made when
the ability resolves"), and the standing ruling reads a free choice at the outcome best for the
thing counted: a player does not make a use that loses mana. So a use its controller chooses (an
activated or loyalty ability, a granted one, or a trigger they may decline: the new link fact
`ManaLink.optional`, an optional trigger or an optional instruction of theirs at or before the
mana instruction, "you may sacrifice another creature. If you do, add …" — Fire Lord Ozai) is
worth at least what declining it leaves, turn by turn (`mana_impact.chooses`, `_declined`): 0,
save for a land's ability that taps it, whose worth is already past the land drop, so declining
leaves the land's best other use of the same tap that asks nothing more and is there every turn
("{T}: Add {C}", 0 — Nykthos, Shrine to Nyx), or a land that makes nothing, minus the drop, where
it has none (Cabal Coffers: "{2}, {T}: Add {B} for each Swamp you control"; fix round 1 of the
review, `drafts/review-worth-leftovers.md` finding 1). A token a land's ability makes by tapping
the land spends that tap, so its worth too is past the land drop, as the land's own mana is
(`mana_impact._land_drop`; older than the floor, which turned the omission into value): The Great
Mound ("{T}: Add {C}. {3}, {T}: Create a tapped Vibranium token …") reads 0.0660 / 0 / 0.7969 and
Hall of Tagsin 0 on every board, the review's hand values; a use they do not choose (a
mandatory trigger, a spell's own cost: Culling Ritual) keeps its sign. 208 / 208 / 207 cards
(limited / Brawl / Commander) carry a chosen use on a turn it would lose mana, none an optional
trigger. The mana number rises on 46 / 46 / 47 of them and moves nothing else; of the rest, 158 /
158 / 156 read 0 either way (a fetch land's tapped land is worth less than the land it gives
up), and in 4 another way of the same ability or card is the larger (Pyramid of the Pantheon,
Genesis Device, Savvy Profiteer, Careful Cultivation). Oashra Cultivator reads 1.0916 / 1.1834 /
1.5053 (signed 0.9656 / 1.1165 / 1.4177): the review's positive part after the one-off slice,
whose 1.0953 before it means the slice, floored, lowers it. The largest riser is Nykthos,
Shrine to Nyx (3.165 to 6.415 on Commander), a counted ability whose early uses cost more than
they made and are declined for its free {C}. As first built the slice also raised Cabal Coffers
(8.860 to 10.804) and The Great Mound (0 to 3.470), which was overstatement, not value (the
review's finding 1): the floor at 0 sat past the land drop, so it read Coffers declined as a
land as good as a basic, and The Great Mound's token use took off none of the {C} its tap gives
up. Since fix round 1 (`~/mtg/tuner-work/cause-graph/impact/slice-worth-leftovers-fix1/`) they
rise only to 9.066 and 0.797, the review's hand values; against the commit before the slice the
floor now moves 41 / 40 / 41 cards (the five depletion lands, The Great Mound on Brawl and Hall
of Tagsin on Commander back where they were). A Lander's own use
("{2}, {T}, Sacrifice this token: …", the text CR 111.10u gives the token) is an activated
ability, its controller's choice (CR 117.1b) even where the trigger that made the token is
mandatory, so it too is worth no less than leaving the token unused, 0 (fix round 1): Galactic
Wayfarer, whose enters trigger is mandatory, reads 1.7379 / 2.2751 / 3.0655 (signed 1.7129 /
2.2653 / 3.0542); 19 cards make a Lander, each up by at most 0.052.

**A token that leaves with its maker lasts as long as its maker.** The one-off slice gave every
lasting mana token a noncreature token's stay from the turn it is made, which Horned
Stoneseeker's text does not support: "When this creature enters, create a tapped Powerstone
token. … When this creature leaves the battlefield, sacrifice a Powerstone." Where the card's
own text removes the token it made as the card leaves, read off the tree through the shared
leave walk (`deaths.leave_links`: a trigger on the card's own leaving, of a permanent of yours,
as an effect that does not bring it back, whose types and narrowing the token meets), the new
link fact `ManaLink.leaves_with_maker` says so and the token's lasting mana reads the card's own
stay from the turn it is made (`mana_impact._lasting`'s `mana_value`: on limited the per-copy
stay of a card of that class and mana value cast on that turn). Horned Stoneseeker is the one
card with the structure among lasting mana tokens: 2.8396 / 2.9738 / 3.4130 to 1.9390 / 2.3376 /
1.9255 (down: a creature leaves sooner than an artifact token). In any number three cards have
it: Day of the Dragons ("sacrifice all Dragons you control") and Greed's Gambit ("sacrifice three
creatures", which names no token) make creature tokens, whose stay no number reads (`bodies`
counts the tokens made); so does Shaun, Father of Synths ("When Shaun leaves the battlefield,
exile all Synth tokens you control"), on which the check, run in fix round 1, reads a Synth
artifact creature token as leaving with it. Nothing else moves. Left: a token made later than the card arrives
would read the stay of a card cast on that turn, not the rest of the card's own stay (no card
has the structure today).

**A supply caps a trigger's rate; it does not multiply it.** On a sacrifice for mana or for a
land the mana number used a link at half the rate creatures arrive (Dan's decisions of
2026-11-30, "Half the arriving creatures"), multiplying whatever `use_turns` gave. For an
activation that is its rate: it has none of its own (Ashnod's Altar, "Sacrifice a creature: Add
{C}{C}", unchanged at 1.8916 / 2.7709 / 5.0170). A trigger has one, and multiplying the two read
Fire Lord Ozai ("Whenever Fire Lord Ozai attacks, you may sacrifice another creature. If you do,
add …") at the attack rate times the supply, 0.42 × 0.28 a turn on limited. The supply of
creatures to give up caps a trigger's own rate instead, as it caps the same sacrifice everywhere
else: `use_turns`' new `cap`, no more than that many uses a turn, which the mana number passes
for a trigger (`mana_impact.uses`). Ozai's repeating reading is min(0.42, 0.28) a turn, 0.5197
uses on limited, under its once reading 0.5706; on Brawl and Commander the capped reading
(0.7912, 1.1347) is above once, which the ceiling keeps. Its mana number rises from 0.2183 /
0.3323 / 0.6241 to 0.5197 / 0.6220 / 0.6746. Ozai is the one card in the pool with the structure
(a repeating trigger giving up creatures for mana or a land); nothing else moves. Left: on the
turn a creature that can't attack yet arrives, a trigger its block sets off as well is weighed by
that turn's share before the cap, not after (no card has both today).

**`bodies` reads the combat rate for a combat event.** The token count passed no rate for a
trigger on the card's own combat, so it read the stated `Board.event_rate` (0.5) where the
removal and card-draw numbers read the measured one (`Board.combat_rate`, E20): Koma,
World-Eater ("Whenever Koma deals combat damage to a player, create four 3/3 …") read 58.7% above
the hand value. One read of a combat event's rate for every number: `bodies` passes
`board.combat_rate(body.combat)`, as `uses_by_turn` does. 37 cards make creature tokens on their
own combat; `bodies` moves on 35 / 36 / 35 of them (Kathari Bomber's trigger sacrifices it, a
one-off every number counts once with no rate; Misfortune Teller's enters token is its larger
link on limited and Commander), 32 / 33 / 32 down (combat damage to a player 0.42 × 0.75 = 0.315 a turn,
a block 0.10) and 3 up (an attack or block, min(1, 0.42 + 0.10) = 0.52: Elder Gargaroth, Jedit
Ojanen of Efrava, The Restoration of Eiganjo's Architect of Restoration). Koma, World-Eater reads
0.9199 / 1.5666 / 1.6452 (1.4601 / 2.4867 / 2.6114 before), the review's hand value. No other
number moves. `bodies` has two readers outside `_analysis/links/`: `need_reads.death_impact`
adds it to a commander's death need whose page takes tokens as bodies (121 such needs among
3,790 commanders; on the 36 movers 4,235 of 4,356 cells change, each by exactly the card's
`bodies` change on the Commander board), and `impact()` reads it as a cap for a link waiting for
creatures its own tokens are (`watched_made`: 4 cards, none a mover, none changes).

## Amendment, 2026-12-03: a card that can enter attacking has two routes, weighed

**The fault.** The summoning-sickness amendment let a trigger on a card's own combat damage to a
player skip the wait on a card with ninjutsu, commander ninjutsu or sneak, on the ground that
its controller picks the route and a free choice reads the outcome best for the thing counted
(`drafts/rules-audit-2026-12-03.md`, section 1). The mechanics hold: such a creature "enters the
battlefield as an unblocked creature" when put onto it attacking during the declare blockers
step (CR 508.4d) and can deal combat damage that turn; it is "attacking" but "for the purposes
of trigger events and effects, they never 'attacked'" (CR 508.4), so "Whenever [a creature]
attacks" abilities "won't trigger if a creature is put onto the battlefield attacking" (CR
508.3a). The route is not free. CR 702.49a: "'Ninjutsu [cost]' means '[Cost], Reveal this card
from your hand, Return an unblocked attacking creature you control to its owner's hand: Put this
card onto the battlefield from your hand tapped and attacking.'" CR 702.49d gives commander
ninjutsu the same cost from the hand or the command zone, and CR 702.190a gives sneak "paying
[cost] and returning an unblocked creature you control to its owner's hand rather than paying
this spell's mana cost". The number also mixed two routes: the hard cast's arrival (its mana
value, where CR 302.6 holds) with the ninjutsu route's no-wait reading.

**The ruling** (the owner, 2026-12-03): weigh the two routes as a kicker is weighed. The
route's cost is one the board does not price, so it is paid at the board's one condition value
(`Board.conditional`, 0.70, read from the board): a use that needs the card's combat damage to a
player reads condition value × its reading with no wait + (1 − condition value) × its reading
that waits as any hard-cast creature's does, in every number that reads the wait.

**Built at the link.** `deaths.wait_skipped_by` says, for a trigger on the card's own combat
damage to a player (`_DAMAGE_TO_A_PLAYER`; renown too) of a card that can enter attacking by its
own ability (`card_alt_costs`: ninjutsu, commander ninjutsu, sneak), what the other route costs
(`RETURNS_AN_UNBLOCKED_ATTACKER`); `needs_its_attack` no longer exempts the use, so it waits on
the hard cast (`sick`). The use facts carry it (`deaths.event_facts`' `skip_wait`, on
`DeathLink`, `ManaLink` and `BodyLink`); the card-draw link reads it off its own unit
(`draw_impact._skip_wait`, since `draws.py` was being changed on another branch). One read
weighs: `impact.wait_routes` gives a link's routes, the link with no wait at the condition value
and itself at the rest, and each number reads the link as its routes' values at their weights at
its per-link entry (`impact.card_link_impact`, `bodies`, `mana_impact.link_mana`,
`draw_impact.link_draws`), each route with its own count-once ceiling. A trigger on the card's
attack still waits on both routes. **Carried:** the route's own arrival (its cost and timing:
cast for its ninjutsu or sneak cost on a turn with an unblocked attacker) is not read; both
routes take the card's own, the hard cast's.

**What moved** (`~/mtg/tuner-work/cause-graph/impact/slice-ninjutsu-routes/`: `pool.py` over
every Commander-legal card on the three boards against 7a2bf757, `compare.py` against the
audit's two readings re-run on the branch's starting source, `before-asis.json` and
`before-noexempt.json`): exactly the audit's 14 cards, each down and equal to the weighed sum of
its two readings within 0.0001 (the readings' rounding): Ninja of the Deep Hours 0.5761 / 0.8011
/ 0.7714 cards to 0.5086 / 0.7297 / 0.6921 (limited / Brawl / Commander), Throat Slitter 0.4128 /
0.4540 / 0.7424 removals to 0.3611 / 0.4112 / 0.6642, Oroku Saki, Shredder Rising 0.6796 /
0.8952 / 0.8144 cards to 0.6082 / 0.8166 / 0.7335; the removal number on Dokuchi Silencer and
Mistblade Shinobi, the your-side removal number on Biting-Palm Ninja, `bodies` on Dark Leo &
Shredder, Mist-Syndicate Naga and Moonblade Shinobi, cards on Higure, the Still Wind, Karai,
Future of the Foot, Moon-Circuit Hacker, Nashi, Moon Sage's Scion and Spring-Leaf Avenger. No
card crosses the removal or the wipe row's line; no signal key, label or `card_classify` answer
changes. A card whose trigger is on another Ninja's damage (Yuriko, the Tiger's Shadow) has one
route and does not move.

**Left** (backlog): whether the board's combat shares (an attack on 0.42 of a creature's turns,
blocked 0.25 of the time) could price "an unblocked attacker" as a supply in place of the
condition value; the route's own arrival; and Karai, Future of the Foot, whose "If her sneak cost
was paid this turn, instead return that card to the battlefield" is an "instead" on the route
itself, whose arms the number weighs at the condition value on either route (the ruling does
not settle it, so it is left as it is).

## Amendment, 2026-12-03: the evening's rulings

The owner's rulings of the evening of 2026-12-03, each put to him by the picker after the
coordinator's own lookups of the rules and cards it rests on (an audit that day found the
coordinator had been deciding mechanics questions from reasoning and other agents' citations:
`~/mtg/tuner-work/cause-graph/drafts/rules-audit-2026-12-03.md`).

- **A card that can enter attacking** (ninjutsu, commander ninjutsu, sneak) weighs its two
  routes like a kicker: the amendment above.
- **Exploit and exert are optional costs**, priced by the ruling on costs. Exploit is "When
  this creature enters, you may sacrifice a creature" (CR 702.110a), and the creature
  "exploits a creature" when its controller "sacrifices a creature as that ability resolves"
  (702.110b): a creature given up, read by the creature supply, which is never empty while
  the exploit creature is on the battlefield (the ruling on Vulturous Aven: "You can sacrifice
  the creature with exploit if it's still on the battlefield. This will cause its other
  ability to trigger."). Exert is "an optional cost to attack" (CR 701.43d: "'You may exert
  [this creature] as it attacks' is an optional cost to attack"; 701.43a: "you choose to have
  it not untap during your next untap step"), read by its halved attack rate, which the
  numbers already do, with no further condition value. For the table step: the card-draw row
  L10c is deleted as a cost with its supply, never as a plain "you may".
- **A vote is read by the vote ruling alone**: the smaller outcome, and in a two-player game
  the card's tie rule (either player alone forces the tie outcome: CR 701.38a, "each player,
  starting with a specified player and proceeding in turn order, chooses one of those
  choices", and the rulings that a player must vote and sees the votes before theirs). It is
  not also "another player decides": no view reads a vote's voters as a decider, and no
  further condition value is taken (Coercive Portal).
- **The use-rate measurement (E43)** may test the costly row fitted without lands' abilities
  as a candidate under the usual bar (a land / nonland split is thereby allowed as a kind for
  that table); the "competes with a spell" model stays information only.
- **A trigger at each upkeep in the token count is held.** By the rules it goes off on every
  player's turn (CR 500.1: "Each of these phases takes place every turn"; 603.2b), where
  `bodies` reads it once a round. Built and reviewed (`overhaul/timing-leftovers`, 2c40ab0b;
  `~/mtg/tuner-work/cause-graph/drafts/review-timing-leftovers.md`), it raised 34 cards two
  times on the two-player boards and four times on Commander's, 22 of them on a trigger whose
  condition `bodies` does not read: those took 652 of the 1,210 top-ten places of the 121
  commander pages and changed 20 swaps (N102). The owner's ruling: hold it until the token
  count reads a trigger's condition and the shared step count no longer counts the card's own
  upkeep on the turn it arrives (it read Koma, Cosmos Serpent 28% / 22% / 11% high); each is
  its own slice, and the count on every player's turn lands on top of them. Until then these
  cards stay under-counted.
- **Karai, Future of the Foot** stays as built: her "If her sneak cost was paid this turn"
  sits on a repeating trigger on her alone of the three cards that carry the condition, and
  one card is under the bar for a reading of its own.

## Amendment, 2026-12-03: two timing leftovers

Two small timing faults the worth-leftovers reviews left (`drafts/verify-worth-leftovers-fix1.md`
item 1, `drafts/review-worth-leftovers.md`), one commit each, neither a ruling. Only the first
is merged: the second, a trigger at each upkeep in the token count, is held by the owner's
ruling (the amendment above, "the evening's rulings"). Scripts and
outputs: `~/mtg/tuner-work/cause-graph/impact/slice-timing-leftovers/` (`pool.py` and
`compare.py`: every Commander-legal card on the three boards against the commit before;
`probe.py` and `c1_list.py`: each cause's structure, card by card; `handwork.py`: the tests'
hand values from the board's inputs alone).

**A land cannot pay for its own tap ability.** CR 107.5: "The tap symbol in an activation cost
means 'Tap this permanent.' A permanent that's already tapped can't be tapped again to pay the
cost." So a land's ability that asks N mana and its own {T} is paid from N other lands, first on
N + 1 lands, where the mana number read N: The Great Mound's "{3}, {T}: Create a tapped
Vibranium token" from turn 4, not 3. `mana_impact._taps_its_land` says it (an activation that
asks mana, of a land, with the land's {T} in its cost: `tap` on a link of the land's mana or
lands, the ability key `tap` on a token link, whose own `tap` is the token's), and
`impact.use_turns`' `own_tap` holds the use one land past its mana: a one-shot is not ready
before turn N + 1, a repeatable one waits a turn past its mana, a wait it shares with one held
for another reason rather than adding to it. A mana ability that asks mana was already held a
turn past its mana (`mana_impact._wait`), so Cabal Coffers ("{2}, {T}: Add {B} for each Swamp
you control") and Nykthos, Shrine to Nyx ("{2}, {T}: Choose a color. …") were timed right and
do not move; a nonland source's own tap takes none of the turn's mana on curve, which counts
lands alone (`Arrival.first`), so Wayfarer's Bauble does not move. 93 lands carry the
structure; four move, all down: The Great Mound 0.0660 / 0 / 0.7969 mana to 0 / 0 / 0.1441
(limited / Brawl / Commander), Krosan Verge and Myriad Landscape 3.8617 / 4.0670 / 5.4262 to
2.8722 / 3.0735 / 4.4365, Blighted Woodland ("{3}{G}, {T}, Sacrifice this land") 0 / 0.1195 /
1.4608 to 0 / 0 / 0.4665; 85 read 0 before and after; no other number moves. **Left**: a land
whose ability taps and sacrifices it to make a token (the five Anomalies, Treasure Vault,
Volatile Fault, Spawning Bed: ability key `ends`, the land's {T} on no link fact) is not held,
and reads 0 either way; `bodies` and the removal and card-draw numbers time a land's costed {T}
ability by the measured use rate (E28: Castle Ardenvale's token, `use_kind` `mana_tap`), which
this cause does not touch.

## Amendment, 2026-12-03: a card has already missed its own upkeep on the turn it arrives

One timing cause, the second prerequisite of the held count of a trigger at each upkeep in the
token count (the amendment "the evening's rulings"; `drafts/review-timing-leftovers.md`,
finding 2). Not a ruling. Scripts and outputs:
`~/mtg/tuner-work/cause-graph/impact/slice-arrival-upkeep/` (`pool.py` and `compare.py`: every
Commander-legal card on the three boards against the commit before, each mover checked against
a structural tag read off its links; `handwork.py`: the tests' hand values from the board's
inputs alone; `probe_unmoved.py`, `probe_lookalikes.py`).

The numbers cast a permanent in its controller's main phase (CR 302.1, and 301.1 and 303.1
alike: "A player who has priority may cast a creature card from their hand during a main phase
of their turn when the stack is empty"). CR 500.1: "A turn consists of five phases, in this
order: beginning, precombat main, combat, postcombat main, and ending." CR 501.1: "The
beginning phase consists of three steps, in this order: untap, upkeep, and draw." CR 603.2b:
"When a phase or step begins, all abilities that trigger 'at the beginning of' that phase or
step trigger." So on the turn it arrives a permanent has already missed its controller's own
upkeep and draw step. For a trigger at "your upkeep" the numbers knew it (`PASSED_STEPS`,
`own_turn_step`: the first use a turn later). For one at a step of every player's turn (`turns`
`each`: Verdant Force's "At the beginning of each upkeep", with its ruling "triggers at the
beginning of each upkeep, not just each of your upkeeps") the removal number (`_turns`) and the
card-draw number (`_step_rate`) multiplied every own turn out, the arrival turn's included, by
the uses a round. **The fix**, one shared read, `impact.passed_step_share`: at a step
`PASSED_STEPS` names, a round's uses in the round the card arrives are its uses less your own,
passed to `use_turns` as the arrival turn's share (`(n - 1) / n`), so the count is the uses a
round times the turns out less the arrival turn's own step: your own upkeep from your next
turn, each opponent's from the arrival turn on. A round with no turn of yours in it (a link
that takes the active player's creature, read on the opponents' side: The Abyss on theirs; one
that fights in one combat a round at most) loses nothing, nor does a step the arrival turn has
not passed (the end step, the beginning of combat: CR 506.1, "The combat phase has five steps,
which proceed in order: beginning of combat, ..."), nor a trigger on each opponent's turns or
one player's. `bodies`, which reads such a trigger once a round, does not read it (its count on
every player's turn stays held); neither does `mana_made`, nor the counter placements
`own_counters` reads (once a round, as `bodies`).

**Movers** (32,573 Commander-legal cards; limited / Brawl / Commander; all down, every one
carrying the tag, no row crossing): the removal number on the opponents' side, 1 card (Magmatic
Force, "At the beginning of each upkeep, this creature deals 3 damage to any target": 2.1796 /
2.3222 / 8.3121 to 1.7040 / 1.9024 / 7.5120); on your side, 11 (11 / 11 / 10 cells): Defiler of
Souls (-44% / -34% / -37%), Ruthless Winnower, Braids, Cabal Minion, Magus of the Abyss, Sunken
Hope, Call to the Grave, Blood Clock, Smokestack, The Abyss (2.0811 / 1.9968 / 3.0173 to
1.4731 / 1.4759 / 2.3332), Doom Foretold, and Magmatic Force (limited and Brawl; capped by the
creatures ever there on Commander); the card-draw number, 1 (Baleful Force, "At the beginning
of each upkeep, you draw a card and you lose 1 life": 2.4894 / 3.6649 / 8.0959 to 1.9383 /
3.0136 / 7.3123). The active player's side of an edict at each player's upkeep moves only on
your side, where the round's one use is your own. Every other card with the structure counts it
once (the conservative rule, by the reasons its links carry: a condition, an upkeep cost, an
opponent's choice, a transform) or,
for card draw, already waits a turn (the active player gains: Howling Mine) or reads 0 (Oath of
Scholars). `bodies` and `mana_made` do not move.

**Left** (backlog): the opponents' turns after your last own turn are counted at your turn's
reach. Read at your next own turn's reach instead, the bound, the uses fall by at most 13.6% to
24.8% on five cards (Magmatic Force and Baleful Force 15.9 / 13.6 / 15.2%, The Abyss on the
opponents' side 21.4 / 18.6 / 15.8%, Sheoldred, Whispering One 24.8 / 22.3 / 18.3%, Call to the
Grave 23.1 / 20.1 / 17.2%); the truth lies between none and that bound, by when in a round
games end, which the board does not hold. Read with your next turn's stay as well (the card may
leave before their turns), the bound is 21.6% to 44.3%.

**What the reading assumes** (the review, `~/mtg/tuner-work/cause-graph/drafts/review-arrival-upkeep.md`:
merge). The arrival is placed in the controller's main phase. A permanent with flash, or one
that arrives at another time by its own text, is read the same way; nothing in today's pool
is affected: no mover has flash, the one flash card with the structure (Dictate of Kruphix,
"At the beginning of each player's draw step, that player draws an additional card") gives
the active player the card and so already waited a turn, and Kuon's Essence, which arrives by
transforming, is counted once.

## Amendment, 2026-12-04: rulings for the table step

The owner's rulings of 2026-12-04, by the picker, each after the coordinator's own lookups;
they settle every table-step question the three refactor slices' reviews had left for him.

- **"Do X. When you do, Y" with X mandatory is no condition.** Brokers Hideout ("When this
  land enters, sacrifice it. When you do, search your library for a basic Forest, Plains, or
  Island card ..."), Back for More ("Return target creature card from your graveyard to the
  battlefield. When you do, it fights up to one target creature you don't control"), Primal
  Witchstalker, Kraven's Last Hunt. CR 603.12: reflexive triggers "trigger based on whether
  the trigger event or events occurred earlier during the resolution"; X is no choice and is
  read as occurring. Today's reading stands: a view says a wait on a mandatory instruction is
  no condition, and the L4 rows of the mana and removal tables go with no number moving.
- **An event's qualifier keeps the condition value until the event's rate reads it** ("except
  the first one each draw step", "this and at least two other creatures attack"; rows L48 of
  the three tables, about 90 cards). Dropping it would raise a number on a limit nothing
  reads, which the count-once ceiling's rule forbids. The rows stay, blocked on the event
  rate reading the qualifier. A state condition written on a trigger stays a condition for
  good (Regal Behemoth's "while you're the monarch"; CR 725.3: "Only one player can be the
  monarch at a time").
- **Piles are certain; the other player shapes how many.** Make an Example ("Each opponent
  separates the creatures they control into two piles. For each opponent, you choose one of
  their piles. Each opponent sacrifices the creatures in their chosen pile"), Do or Die. No
  "another player decides" and no condition value; how many leave is the amount's business
  (about half), to be checked with the reads outside the record. Row L37 goes by a view that
  does not read a pile's splitter or picker as deciding WHETHER.
- **A link with no record fails loudly.** No degraded reading: an error naming the card; the
  phase pin bump's checklist and `test_no_link_of_the_snapshot_is_loose` are the gate.
- **An Equipment's carried ability keeps the condition value** (Blazing Torch: "Equipped
  creature has '{T}, Sacrifice Blazing Torch: Blazing Torch deals 2 damage to any target.'";
  two cards, row L16c) until an Equipment's carrier is read as a supply.
- A mode chosen as the permanent enters, on a removal link (row L12 of `legacy.DEATH`), is
  covered by the earlier ruling that such a mode is a free choice, like a modal spell's.

**Every nothing-moves proof covers the whole bulk from here on.** The proofs of slices 2 and
3 covered Commander-legal cards only; slice 4's review found a link fact moved on Outfitted
Jouster, legal in Historic Brawl. Checked afterwards on all 35,454 cards the bulk holds
(`~/mtg/tuner-work/cause-graph/impact/whole-bulk-check-2026-12-04/`): slice 2 moved none;
slice 3 moved one, Mad Science Fair Project ("{T}: Roll a six-sided die. On a 3 or lower,
target player adds {C}. Otherwise, that player adds one mana of any color they choose"), a
card legal in no format, whose mana link went from conditional to unconditional: the die-roll
outcome the mana link holds no fact for (row L5's gap) in a shape its predicate does not
catch. It is left, as a card no tool can reach, and listed in the backlog.

## Amendment, 2026-12-04: four more rulings for the table step

The plan for deleting the tables' rows (`~/mtg/tuner-work/cause-graph/drafts/plan-table-step.md`:
every row of the four tables classified, each ruled deletion measured on the whole bulk)
left four questions no ruling settled. The owner's answers, by the picker, after the
coordinator's lookups:

- **An activation restriction on a state is a condition in every number; one on timing is
  none.** Infected Vermin's "Activate only if there are seven or more cards in your
  graveyard" takes the condition value (3.108 to 2.176 on Commander); Desert's "Activate only
  during the end of combat step" is its controller choosing when, and takes none. The
  card-draw links read a restriction as a condition and the removal links only held it to
  one use: one reading now, in the four numbers.
- **A level, a station tier or "Solved" is a condition for now.** The ability a card has only
  from a level (Enclave Cryptologist's "LEVEL 3+ ... {T}: Draw a card", after three "Level
  up {1}{U}") waits on a payment made earlier that the numbers do not price: the condition
  value, by the ruling on a cost the board cannot price (0.625 to 0.437 cards on Commander).
  Pricing it as a delay is left for later.
- **"Do X. If you do, Y" with X mandatory is a cost priced by its supply.** CR 118.12: "The
  action [do something] is a cost, paid when the spell or ability resolves." Giving up the
  card itself is always payable and is no condition (Mystery Key: "sacrifice this Equipment.
  If you do, draw three cards", 1.750 to 2.500); a land, a creature or the card's own
  counters are read by that supply (The First Eruption's "Sacrifice a Mountain. If you do,
  ..."; Dawn of a New Age's "remove a hope counter from this enchantment. If you do, draw a
  card"); what the board cannot price keeps the condition value. An "If they do" that is
  another player's choice is not this shape (Divert Disaster, Tainted Specter: record errors
  to fix first).
- **The count-once ceiling is one rule in the four numbers.** A conditional repeating use
  reads the smaller of once and the condition value times its repeating reading, in the
  token count (which read no condition: Georgiou, Terran Emperor 22.261 to 5.785 on
  Commander) and for a conditional mana ability (which read every turn: Mul Daya Channelers
  5.966 to 0.973) as in the removal and card-draw numbers, until the measurement of
  conditions by what they ask replaces it for all four at once.

Left as built, one card each and under the bar for a reading of its own: Fiery Gambit's
flips until a loss (row L9 stays).

## Amendment, 2026-12-04: who gains: the trigger's player and the defending player

The table step's B2 (S-WHO), not a ruling: a read fault, the prerequisite of deleting the
card-draw rows L2 and L25 (another). Scripts and outputs:
`~/mtg/tuner-work/cause-graph/impact/table-b2/` (`pool_all.py` and `compare.py`: every card the
bulk holds on the three boards against the commit before, each mover checked against
`structure.py`'s cards; `handwork.py`: the tests' hand values from the board's inputs alone).

phase writes "defending player may draw a card" (Harbor Guardian, Sibilant Spirit) as a draw
by `Controller` under the wrapper's `player_scope: DefendingPlayer`, and "The first player may
return a creature card from their graveyard to their hand" (Oath of Ghouls) under
`player_scope: TriggeringPlayer`. `reads.instruction_player` read neither wrapper actor and fell
to the `Controller` slot: yours. **The fix**, in that shared read: under a wrapper naming the
defending player a `Controller`-relative instruction is an opponent's, as the slot
`DefendingPlayer` already was (CR 506.2: "During the combat phase of a two-player game, the
nonactive player is the defending player"; CR 506.2a: in a multiplayer game the attacking
player "chooses one of their opponents"); under one naming the trigger's player it is that
player, by the read the slot already had (`_trigger_player`). For a trigger at every player's
step (phase's `valid_target: Player`) that player is the active player, any player
(`reads._every_players_step`: each phase "takes place every turn", CR 500.1, and "The active
player is the player whose turn it is", CR 102.1), so the gain is `each`: yours on your own
upkeep, as Howling Mine's. Oath of Scholars ("The first player may discard their hand and draw
three cards") has its draw with no actor of its own after the discard's "may"; the second half
of the trigger's player's optional clause takes that actor (`reads.optional_clause_actor`, the
read the card-advantage lane already used for "Each player may discard their hand and draw
seven cards"), so both halves are the first player's. "Defending player may have you draw a
card" (Shakedown Heavy, an `OriginalController` slot) stays yours: who decides it is the decider
slices' (B1, C3), not this one's.

**Movers** (35,454 cards, every one the bulk holds; limited / Brawl / Commander; all in the
card-draw number, all down; 43 cards carry the structure): Oath of Ghouls 0.7885 / 0.8106 /
0.8334 to 0.5916 / 0.6069 / 0.6355 (one card on your first upkeep after each copy arrives, at
the delivered share; an optional trigger counts once), Harbor Guardian 0.4342 / 0.5888 / 0.5770
and Sibilant Spirit 0.2873 / 0.4822 / 0.5202 to 0 (the card is the defending player's, outside
the gaining label). Oath of Scholars's link reads `each` for `yours` and its number stays 0 (the
discarded hand still nets against the three cards). No other link fact, label, signal key,
`card_classify` answer, removal, mana or body number moves; the other 39 cards with the structure
have no card-draw link (33 mana triggers on "that player", which the mana links read
elsewhere; Mtenda Lion's and Shrouded Serpent's payment; Archfiend of Depravity, Oath of Druids,
Oath of Lieges, Oath of Mages). The terms record's decider of the Oaths' "may" (Druids, Ghouls,
Lieges, Mages, Scholars) reads `each_player` for `either_player`, moving no link. Deleting DRAW
L25 or L20b's closure no longer moves Harbor Guardian and Sibilant Spirit (20 to 18 number
movers), nor L2's closure (61 to 59); with L2 deleted Oath of Ghouls reads 2.981 on Commander,
not 14.423.

## Amendment, 2026-12-04: who receives the land, the token or the mana

A read fault, not a ruling: the mana links read who receives what a card makes with their own
code, and cards were wrong by their text (the backlog's "facts kept outside the record that are
wrong by the text", and item (a) of the review of B2). Scripts and outputs:
`~/mtg/tuner-work/cause-graph/impact/mana-who-receives/` (`who.py`: every mana link of every
card the bulk holds against the shared read of the instruction it is built from;
`chain.sh`: the whole-bulk proofs; `compare.py` and `factdiff.py`: the movers).

**The measure** (`out/who-074c60d5.txt`, on the commit before): of 3,915 mana links on 35,454
cards, 3,864 are built from an instruction, and on 82 links of 80 cards `whose` differs from
what `reads.instruction_player` answers for it. 47 cards are an ability handed to another
object (an Aura's land, a Sliver, a token's own ability): the link reads the holder's
controller, the shared read, given the handed-out body, the ability's controller, and the
holder read is the one that fits. 14 are the enchanted-land Auras ("Whenever enchanted land is
tapped for mana, its controller adds an additional {G}" — Wild Growth), where the shared read
answers `each` and the links `either` with `chosen` (the review's item (d), no decision taken).
2 are a delayed trigger ("Until end of turn, whenever a player taps an Island for mana, that
player adds an additional {U}" — High Tide), where the shared read does not see the trigger the
spell sets up and answers `any`. These are kept. The rest are the two causes below and the
cards left.

**Cause 1: a search, a reveal and a put read their player with their own code.** A land search
was `yours` whatever its searcher (`mana._search_link`), another player's search read its
wrapper's actor itself (`_others_search_link`), a unit kept one search link whatever its
searches were, and a revealed land was `either` unless you revealed it. Now a search that has
a link is its searcher's, the shared read of its `target_player` under its wrapper
(`mana._searcher_whose`, `mana._player_whose`; the controller of an object the ability names by
that object's side). A search by the controller of an object the ability names has a link only
where the same unit also holds a search of your own library (Demolition Field); with no such
search it has no link, before this slice and after it (see "Left"). A
search by another player than the unit's first is a link of its own, one player's alternative
searches (a kicker's "instead") staying one link; a found land the searcher puts "under your
control" (phase's `enters_under: You`) is a link of yours taken out of the search
(`mana._given_land`); a revealed land that enters under your control is yours, else its
revealer's; and a put's wrapper actor is the shared read's (`_land_put_whose`). CR 110.2: "A
permanent's controller is, by default, the player under whose control it entered the
battlefield." The texts and rulings (`scryfall-lookup`, `rulings-lookup`):

- Oath of Lieges: "At the beginning of each player's upkeep, that player chooses target player
  who controls more lands than they do and is their opponent. The first player may search their
  library for a basic land card, put that card onto the battlefield, then shuffle." Ruling
  2004-10-04: "The land card enters under the current player's control." Now `each` (yours on
  your own upkeep, CR 102.1 and 500.1, as the card-draw links read Oath of Ghouls). The number
  counts uses on your own turns only and does not move: 2.1217 / 2.3922 / 2.8318.
- Demolition Field: "{2}, {T}, Sacrifice this land: Destroy target nonbasic land an opponent
  controls. That land's controller may search their library for a basic land card, put it onto
  the battlefield, then shuffle. You may search your library for a basic land card, put it onto
  the battlefield, then shuffle." The first search now reads `theirs`, and the second, which
  phase parses as a second `SearchLibrary` (no parse fault), is a link of yours. Its number
  stays 0: the land the activation sacrifices nets against yours.
- Rootweaver Druid: "When this creature enters, each opponent may search their library for up
  to three basic land cards. They each put one of those cards onto the battlefield tapped under
  your control and the rest onto the battlefield tapped under their control." Ruling
  2020-11-10: "If they find only one, they put it onto the battlefield tapped under your
  control." Each opponent who searches puts one land under your control. The link now reads
  one land yours and up to two theirs, so it counts one opponent (see the movers); phase writes
  the put of "the rest" with
  `enters_under: You` too, onto a tracked set no land read reads, so it moves nothing.
- Sméagol, Helpful Guide: "Whenever the Ring tempts you, target opponent reveals cards from the
  top of their library until they reveal a land card. Put that card onto the battlefield tapped
  under your control and the rest into their graveyard." Now yours.
- "Each player searches" (Field of Ruin), "Each player who controls four or fewer lands may
  search" (Natural Balance) and Scholarship Sponsor's "each player who controls fewer lands"
  read `each` for `yours`; Tempt with Discovery's "Each opponent may search their library for a
  land card and put it onto the battlefield" is a link of theirs beside yours. None moves a
  number: `each` counts as yours, `theirs` not at all.

**Movers** (limited / Brawl / Commander, `mana_made`): Rootweaver Druid 0 to 2.3711 / 2.8121 /
3.3997 (one tapped land as each copy arrives, at the condition value 0.70: `legacy.MANA` L7b
reads the opponents' option as a condition, unchanged here; on limited and Brawl, one opponent,
one land is the text's; on Commander, three opponents, 3.3997 is a stated reading that counts
one opponent, not the text's, which gives one land for each opponent who searches: 3 × 3.3997 =
10.1991 with each opponent's choice at the board's one condition value, not built), Sméagol,
Helpful Guide 0 to
3.3873 / 4.0173 / 4.8567 (one tapped land, counted once: its event has no rate the board
reads). Rootweaver Druid enters the mana family's label (`labels.makes_mana`), by its text.

**Cause 2: a token or a mana instruction under a wrapper naming who makes it.** The token links
read only "each player" off the wrapper (`player_scope`), so "each opponent may create a
Treasure token" (Tempting Contract: "At the beginning of your upkeep, each opponent may create
a Treasure token. For each opponent who does, you create a Treasure token.", ruling
2021-04-16: "Each opponent in turn order decides whether or not to create a Treasure token")
read yours; a `Mana` instruction read none ("{R}, Sacrifice Rafi: Each player adds {R}{R}{R}"
— Rafi, Retro Racer; Yurlok of Scorch Thrash: yours). Under a wrapper naming every player or
the opponents (`mana._NAMED_ACTORS`) both now take the shared read: the opponents' Treasure is
theirs (CR 111.2: "The player who creates a token is its owner"), "Each player adds" is
`each`. Phase types "target opponent may have you create two Lander tokens" (Terrapact
Intimidator) field for field as "each opponent may create", so the shared read alone would
give its Landers to the opponent: the correction layer writes the token's `owner` as phase's
`OriginalController`, its form for the same option on a draw ("target opponent may have you
draw a card" — Palantír of Orthanc), where the clause grammar reads the option
(`misparsed_shapes._opponent_option_tokens`, `clause_grammar.opponent_has_you_create`, one
card; `test_opponent_option_token_canary`), and the Landers stay yours, the opponent
deciding. No number moves: Tempting Contract's two Treasures are one ability, whose best link
(yours) the number already took (1.1012 / 1.4633 / 1.8014), and `each` counts as yours. The
opponents' option on Tempting Contract stays read as a condition and another player's
decision (`legacy.MANA` L7b, L7h: the table step's).

**Proofs** (`out/`, every card the bulk holds, the commit before against both causes):
the numbers (`compare-074c60d5-final.txt`) move on Rootweaver Druid's and Sméagol's
`mana_made` alone, every removal, card-draw, body and row answer the same; the link facts
(`factdiff-074c60d5-final.txt`) differ on the mana links of the eleven cards named above alone,
waits and labels the same, no loose link; the lanes (`lanediff-074c60d5-final.txt`) move on no
card. The table scan (`scan-final.txt`) finds every row's count its recount once MANA L57's
stated count is 34 for 33: Demolition Field's new "You may search" link, an activated
ability's option, is the row's (its predicate unchanged). `legacy`'s docstring counts of who
receives are recounted on the 3,671 Commander-legal mana links (`whosecount-final.txt`,
`legacycounts-final.txt`).

**Left, by cause** (`out/who-final.txt`, after; 72 cards, 74 links where the link and the shared
read still differ, the kept shapes above among them): the token links' own read of a
trigger's player (`reads.token_creator_side`, which the token lanes read): "Whenever a player
attacks one or more of your opponents, that attacking player creates a Treasure token" (Jolene,
the Plunder Queen) and "Whenever a player casts their first spell each turn, they create a
Treasure token" (Pain Distributor) read yours where the shared read gives `each`, "Then choose
a third player to create two Treasure tokens" (Gluntch, the Bestower) `each` where it gives a
chosen player; none moves a number (`each` and a chosen player count as yours). Master of
Ceremonies ("For each player who chose money, you and that player each create a Treasure
token") reads both Treasures yours; the shared read gives `each` and a chosen player, wrong for
both by the text, and fixing it there moves the card-draw links of the same card ("you and
that player each draw a card"), outside this slice. Curse of Opulence's "Each opponent
attacking that player does the same" is a wrapper actor the shared read does not name (it
answers you); the mana links keep it theirs (`_OPPONENT_MAKERS`). A granted trigger on a
creature you gain control of (Grilka, Widowed Warrior; Furnace Reins) and a mana ability on a
token or permanent the card makes yours (Glimpse the Impossible's Eldrazi Spawn, Vraska, the
Silencer's Treasure) read the holder by its target filter, not its controller after the
effect: the holder read's, outside this slice. The number of a land or Treasure an opponent
gives you for each opponent (Rootweaver Druid, Tempting Contract) counts one opponent: on
Commander it is a stated reading, not the text's (the movers).

A land search by the controller of an object the ability names has a link only on Demolition
Field. `mana._search_link` takes only searches of your own library, and
`mana._others_search_link` skips a search with no wrapper, so such a search with no wrapper
falls between the two (Demolition Field's is read only because its unit also holds "You may
search"). 21 cards have such a search that puts
a land onto the battlefield and no land link, before this slice and after it, so no number of
theirs moved (`impact/review-mana-who-receives/out/rowreach-head.txt`): Assassin's Trophy,
Avengers Disassembled, Boseiju, Who Endures, Cleansing Wildfire, Dire-Strain Rampage, Erode,
From the Ashes, Geomancer's Gambit, Ghost Quarter, Krenko's Buzzcrusher, Magmatic Hellkite,
Murasa, Path to Exile, Price of Freedom, Sandworm, Settle the Wreckage, Sundering Eruption,
Volatile Fault, Wave of Vitriol, White Orchid Phantom, Winds of Abandon. Some give you a land by
their text (`scryfall-lookup`):

- From the Ashes: "Destroy all nonbasic lands. For each land destroyed this way, its controller
  may search their library for a basic land card and put it onto the battlefield." Every
  player's nonbasic lands, yours included.
- Wave of Vitriol: "Each player sacrifices all artifacts, enchantments, and nonbasic lands they
  control. For each land sacrificed this way, its controller may search their library for a
  basic land card and put it onto the battlefield tapped." Each player's, yours included.
- Krenko's Buzzcrusher: "When this creature enters, for each player, destroy up to one nonbasic
  land that player controls. For each land destroyed this way, its controller may search their
  library for a basic land card, put it onto the battlefield tapped, then shuffle." Each
  player's, yours included.
- Settle the Wreckage: "Exile all attacking creatures target player controls. That player may
  search their library for that many basic land cards, put those cards onto the battlefield
  tapped, then shuffle." A target player.
- Ghost Quarter ("{T}, Sacrifice this land: Destroy target land. Its controller may search their
  library for a basic land card, put it onto the battlefield, then shuffle.") and Path to Exile
  ("Exile target creature. Its controller may search their library for a basic land card, put
  that card onto the battlefield tapped, then shuffle."): the target's controller, and the text
  names no controller for the target.

## Amendment, 2026-12-04: who gains: every player's own optional wheel

The table step's B1-2, not a ruling: a read fault, a prerequisite of the decider rule (B1-3).
Scripts and outputs: `~/mtg/tuner-work/cause-graph/impact/table-b1-2/` (`census.py`: the
structure on every card the bulk holds; `chain.sh`: the whole-bulk dumps on the commit before and
after; `compare.py`, `factdiff.py`, `lanediff.py`, `recsdiff.py`; `handwork.py`: the tests' hand
values from the board's inputs alone).

phase writes "Each player may discard their hand and draw five cards" (Snort) as an optional
`Discard` under `player_scope: All` whose `sub_ability` holds the `Draw` with no actor of its
own. `reads.instruction_player` took the optional clause's actor (`reads.optional_clause_actor`)
for that second half only where it was the trigger's player (Oath of Scholars), so the draw read
as yours and the hand each player gives up, read as each player's, never netted against it.
**The fix**, in that shared read: an every-player actor is taken too, so the draw is each
player's (`each`), yours on your own share. Both halves are one choice each player makes for
themselves (Ruin Grinder's ruling: "Players decide and announce in turn order, starting with the
active player, whether or not they want to discard their hand. Then, all players who chose to do
so discard their hands and draw seven cards"; CR 101.4). Who decides the "may" is the record's,
unchanged (B1-3's).

**Movers** (35,454 cards; limited / Brawl / Commander; all in the card-draw number, all down;
20 cards carry the structure): Snort and Will of the Jeskai 3.5057 / 3.6419 / 3.9976 to 1.3755 /
1.3681 / 1.6052; Raphael's Technique 4.3746 / 4.5344 / 5.2935 to 2.7374 / 2.8472 / 3.3797;
Variable Chaser // Arc of Fortune 5.5676 / 5.8254 / 5.9934 to 2.4936 / 2.4822 / 2.6553; Ruin
Grinder 1.7542 / 1.9327 / 3.1052 to 0.9431 / 1.0817 / 1.7303; Imposing Grandeur 0.6407 / 0.6914 /
0.7764 to 0. Each equals the cards drawn less the hand at the turn of use (`hand_by_turn`, less
the wheel cast from it) at the delivered share over the board's turns of use. Imposing Grandeur
draws a count no board holds ("the greatest mana value of a commander they own"), read at the
stated one card, so its link reads below nothing (-1.1430 / -1.2946 / -1.3686) and the card 0.
Sail into the West's embark and Wheel of Potential read `each` and do not move (a vote reads its
smaller outcome, return's two cards; Wheel of Potential's hand is exiled, not discarded, and is
not netted). Only those eight cards' draw links change (`whose`, and the hand facts that follow
it); no terms record, removal, mana or body number, label (`gains_cards` takes `each`), signal
key or `card_classify` answer moves, and every table row's count holds.

## Amendment, 2026-12-04: the table step, phase A

The plan for deleting the tables' rows (`~/mtg/tuner-work/cause-graph/drafts/plan-table-step.md`,
section 4) splits the work into three phases: A deletes or splits rows with no per-card number
moving, B fixes the record, keys and numbers that block rows, C deletes the ruled rows from the
smallest effect up. This section is phase A, one commit a slice. Each slice was proved against
the commit before it on every card the bulk holds (35,454, one an oracle id; scripts and outputs
in `~/mtg/tuner-work/cause-graph/impact/table-a/`): the removal number theirs and yours,
`mana_made`, `bodies` and `cards_gained` on the three boards and the removal and wipe row
answers are equal on every card (`poolall.py`, the Commander-legal `terms-1/pool.py` widened to
the whole bulk; `pooldiff.py`); every field of every leave, death, card-draw, mana and body link
moves only on the slice's cards, in the facts the slice names, and every wait and label is
unchanged (the review's `facts.py`, `factdiff.py`); no lane value moves (`terms-1/lanes.py`,
`lanediff.py`); and the tables still hold (`tablescan.py`, the four tables over the whole bulk:
every difference of the table from the literal views is explained by a row whose removal
alone moves it (but one card-draw atom on Tarnation, legal nowhere, which two rows, L25 and
L45b, each set, so neither alone moves it), each row's removal alone moves exactly its stated
cards, every row's closure and every pair of closures gives no fact
that is neither the table's nor the record's).

### A1: whose a condition is (rows deleted: DRAW L9b, L53, L41, L54; DEATH L8d, L36)

**The ruling** ("one value for every condition", 2026-12-02): every condition reads one value
whoever's it is, and "the link facts (`own_condition`, `gives_up`, `Branch.own`) stay as facts;
nothing reads them for a value." The six rows set whose a condition is against the record, so
they go, and the record's own reading stands.

**What moved** (`table-a/out/factdiff-A1.txt`), exactly the plan's 9 cards: `own_condition` on
Repeating Barrage (L9b; "Raid — {3}{R}{R}: Return this card from your graveyard to your hand.
Activate only if you attacked this turn.", now the controller's own), Curse of Chaos, Gix,
Yawgmoth Praetor and Unifying Theory (L53; "that attacking player may discard a card. If the
player does, they draw a card.", now no own condition), Pick Up the Pace (L41; "You may play
cards exiled with this enchantment as long as you attacked this turn.", own), Lord Skitter's
Butcher (L54; its mode "You may sacrifice another creature. If you do, scry 2, then draw a
card.", own, on the scry and the draw), Fraying Line and Tunnel of Love (L36; Fraying Line's
"At the beginning of each player's upkeep, that player may pay {2}. ... Otherwise, exile this
artifact and each creature without a rope counter on it", no own condition, the record reading
no "otherwise" arm as an own condition; on Tunnel of Love, "You may exile the chosen creatures.
... Otherwise, the chosen creatures fight each other.", the option is the controller's own,
which `own_condition` False does not say: the fix round's backlog entry); and on Devastating
Mastery (L8d; "You may pay {2}{W}{W} rather than pay this spell's mana cost. If the {2}{W}{W}
cost was paid, an opponent chooses up to two nonland permanents they control and returns them
to their owner's hand.") the return is now conditional, and the controller's own, as the plan's
row scan measured: the one fact of the slice that is not whose, on a link no number reads for
that card (the destroy-all of the same ability is the larger). No number moved on any card;
no count-once word, label, wait, lane or commander need page moved. The tables hold DRAW 25
rows, MANA 29, DEATH 28, USES 2; every remaining row's recount equals its stated cards.

### A2: an option is no condition (rows deleted: DRAW L10b, L10d; MANA L55, L57, L58, L58b; L59 deleted and put back, below)

**The ruling** (the same amendment): "A choice the controller makes ("you may") is NOT a
condition: an optional effect reads as unconditional." Each row set the link's `optional`
against the record's reading of the option the text writes; none is deleted with another row
(none names a `delete_with`, and no row names one of them).

**What moved** (`factdiff-A2.txt`), exactly the plan's 98 cards as the slice was built (with
L59 put back, 95 on main 074c60d5, and 96 on main 0e718855, where Demolition Field's second
search, a link main added, sits under L57: the fix round's `table-a-fix1/out/fix0-a2count.txt`),
in `optional` alone: false to
true on 37 cascade cards (L10b: "You may cast it without paying its mana cost", the keyword's
own record; CR 702.85a: "You may cast that card without paying its mana cost if the resulting
spell's mana value is less than this spell's mana value") and 18 dredge or "you may ...
instead" replacements (L10d: Life from the Loam's "Dredge 3 (If you would draw a card, you may
mill three cards instead. ...)"; CR 702.52a: "“Dredge N” means “As long as you have at least N
cards in your library, if you would draw a card, you may instead mill N cards and return this
card from your graveyard to your hand.”"), on 2 options inside a mode or a die's row (L55: Scaretiller's "choose one — • You may put a land card from your hand onto the
battlefield tapped.") and on 33 spells', activated and delayed abilities' "you may" (L57:
Aminatou's Augury's "You may put a land card from among them onto the battlefield."); true to
false on the 3 links an option earlier on the trigger's chain does not reach (L58: Vaan, Street
Thief's "You may cast it. If you don't, create a Treasure token.", the Treasure no option of
its own), the 2 whose option is another player's or each player's (L58b: Smothering Tithe's
"that player may pay {2}. If the player doesn't, you create a Treasure token.", an opponent's;
Snowfall's "its controller may add an additional {U}", each player's, the controller's own on
their own Islands, which now reads as nobody's option: the backlog) and the 3 whose creature given up is
a cost the record prices (L59: Fire Lord Ozai's "you may sacrifice another creature. If you
do, add an amount of {R} equal to the sacrificed creature's power"; the owner's ruling "an
optional creature cost is a cost"). No number, count-once word, leave or death link, label,
wait or lane moved (the need pages read no card-draw or mana link). The tables hold DRAW 23
rows, MANA 24, DEATH 28, USES 2.

### A3: a condition the counted cast or its sentence settles (rows deleted: DRAW L34; MANA L7e; DEATH L26, L61, L62)

**The rulings**: the amendment "a condition is read where the text puts it" (a condition gates
the clause it opens and what that clause goes on to do in the same sentence, and a condition on
the zone the card was cast from is settled by the cast counted, from the hand) and "one value
for every condition". Each row read a condition the record settles or places, so they go.

**What moved** (`factdiff-A3.txt`), exactly the plan's 25 cards, in `conditional` and
`own_condition`, and the count-once word "a condition" that reads `conditional`: five card-draw
links whose condition the counted cast never meets, now `cast_elsewhere` alone and no open
condition too (L34: Increasing Ambition's "If this spell was cast from a graveyard, instead
search your library for two cards"); Apex of Power's mana, whose condition the counted cast
always meets (L7e: "If this spell was cast from your hand, add ten mana of any one color.");
three cost sacrifices no longer under the condition written on the effect (L26: Lyzolda, the
Blood Witch's "{2}, Sacrifice a creature: Lyzolda deals 2 damage to any target if the
sacrificed creature was red."; Edge of Autumn, Roadside Reliquary); the planeswalker and
battle damage of six cards now under the condition the text states, as their creature damage
already was (L61: Cursed Scroll's "If that card has the chosen name, this artifact deals 2
damage to any target."; Rose Room Treasurer's turns the controller's own condition to none);
and ten abilities the cards hand out, whose cost and planeswalker and battle damage now read the
record's terms (L62: Spare Dagger's granted "you may sacrifice Spare Dagger. When you do, this
creature deals 1 damage to any target."). The card-level labels are unchanged (the outlet links
of Alchemist's Talent, Gourmand's Talent and Lyzolda carry their moved facts, the same three
cards are outlets); no number, row answer, lane or commander need page moved (the need pages
compared with A1's: A2 moved no leave or death link). The tables hold DRAW 22 rows, MANA 23,
DEATH 25, USES 2.

### A4: piles are certain (row deleted: DEATH L37; the view `terms.decided` changed)

**The ruling** ("rulings for the table step", 2026-12-04): "Piles are certain; the other player
shapes how many. ... No "another player decides" and no condition value ... Row L37 goes by a
view that does not read a pile's splitter or picker as deciding WHETHER." `terms.decided` now
reads no decider whose `how` is `splits_pile` (the record's splitter of a `SeparateIntoPiles`);
the picker is the record's `pile` choice, which no view reads as a decider. With the view, L37
(which dropped the splitter for the removal links) turned nothing, so it goes.

**What moved**: nothing. Every field of every leave, death, card-draw, mana and body link is
equal on all 35,454 cards (`factdiff-A4.txt`: Make an Example's and Boneyard Parley's links
were already certain by L37, and no card-draw or mana link's record holds a pile's splitter),
and so are the numbers, row answers, labels, waits, lanes and commander need pages. The tables
hold DRAW 22 rows, MANA 23, DEATH 24, USES 2.

### A5: the rows that held two shapes, split (no row deleted)

Each split row's predicate is cut in two by the record's decider or wait, so the two rows
together turn exactly what the one did (the reads compose in table order); each new row has its
own reason, count (`tablescan.py`, each removal alone), `blocked_by` and `delete_with`.

- **DRAW L25** (39 Commander-legal cards, the plan's census): **L25**, another player's "may"
  on the clause, a target opponent's, each opponent's or each other player's, the defending
  player's (15 cards since the fix round below: Shakedown Heavy's "defending player may have you
  draw a card"; Tempt with Bunnies's "Then each opponent may draw a card"), blocked by nothing:
  on main since the amendment "who gains: the trigger's player and the defending player", Harbor
  Guardian's and Sibilant Spirit's "Whenever this creature attacks, defending player may draw a
  card." is the defending player's draw (`whose` "theirs"), so no decision of theirs reaches the
  controller's number (the fix round's `table-a-fix1/out/l25-ff0ceabd.txt`: deleted alone today,
  L25 moves one number, Shakedown Heavy's `cards_gained` from 0.492 / 0.625 / 0.595 to 0.344 /
  0.438 / 0.416 on the limited, Brawl and Commander boards, as another player's decision at the
  one condition value; that deletion is the plan's C3); and **L25c**, the "may" of a player who
  may be the controller, each player, either player, a player the controller picks or the
  controller of an object the ability names (`legacy.MAY_BE_YOU`; 24 cards since the fix round:
  Weird Harvest's "Each player may search their library for up to X creature cards"; Arcane
  Denial's "Counter target spell. Its controller may draw up to two cards ...", whose countered
  spell may be its controller's own), blocked by that decider, never resolved against the
  link's player (as L25b). Five of L25c's cards are there by a record error, not their text:
  Kuroki, Thief of Talents; Phelddagrif; Questing Phelddagrif; Soldevi Heretic and Tataru Taru
  write "target opponent may draw", which the record names `chosen_player` (a player the
  controller picks); the next slice, B1, fixes the record.
- **DEATH L25** (3): **L25**, a "may" the record gives another player (1 since the fix round:
  Chain of Vapor's "Then that permanent's controller may sacrifice a land of their choice.",
  there by a record error, `another` where the text names the controller of the returned
  permanent, which may be the controller's own; blocked by it); **L25c**, a player who may be
  the controller (2 since the fix round: Curse of the Cabal's "At the beginning of each player's
  upkeep, if this card is suspended, that player may sacrifice a permanent of their choice.";
  Chain of Silence's "That creature's controller may sacrifice a land of their choice."; blocked
  as DRAW L25c). L17b names both in `delete_with`: it undoes L25 on four cards and L25c on Pillar
  Tombs of Aku, whose "that player may sacrifice" is each player's (with L25 alone in its
  closure, 4 facts on Pillar Tombs are neither reading's: `out/scan-A5-l17b-only-L25.txt`).
- **DEATH L43** (2): **L43**, Breaking Point's "Any player may have Breaking Point deal 6
  damage to them. If no one does, destroy all creatures." (1; any player's, which the plan
  places with another player's: the creatures are destroyed only if no player takes the damage,
  and each opponent may take it, so it is never the controller's choice alone); **L43c**, Pillar
  Tombs of Aku's "If that player doesn't, they lose 5 life and you sacrifice this enchantment."
  (1, blocked as L25c; it also holds on Mind Whip, whose "that player" is the enchanted
  creature's controller, without moving it).
- **DEATH L4** (25): **L4**, a "when you do" after a mandatory instruction (23: Caldera
  Breaker's "When Caldera Breaker enters, exile all Mountain cards from your library. When you
  do, Caldera Breaker deals that much damage to target creature or planeswalker an opponent
  controls.", Back for More); **L4x**, after an optional action of the controller's that gives something up, which
  `reads.reflexive_holds` takes as no choice (2: Ambergris, Agent of Tyranny's "you may discard
  your hand and draw two cards. When you do, target creature an opponent controls gets -X/-X";
  Gilded Ambusher's "you may sacrifice another nonland permanent. When you do"). The plan's C5
  deletes L4 by the owner's ruling on a mandatory "when you do", its C10 L4x by the ruling on
  costs.

**What moved**: nothing (`factdiff-A5.txt`, `pooldiff-A5.txt`, `lanediff-A5.txt`: every link
field, number, row answer, label, wait and lane equal on all 35,454 cards). The tables hold DRAW
23 rows (eight blocked: L25's blocker went in the fix round below), MANA 23, DEATH 27 (fifteen
blocked since the fix round), USES 2; every row's recount equals
its stated cards and every closure and pair of closures gives no fact that is neither reading's
(`scan-A5.txt`).

### MANA L59 put back

CI's suite, run after A5, found what the per-slice tests of the table did not:
`test_a_may_before_the_mana_is_the_controllers_choice` (the amendment on what a use is worth)
pins Fire Lord Ozai's "Whenever Fire Lord Ozai attacks, you may sacrifice another creature. If
you do, add an amount of {R} equal to the sacrificed creature's power." as its controller's
choice: `mana_impact.chooses` reads the link's `optional` (a use its controller may decline is
worth no less than declining it). A2 deleted L59, which set that `optional`, so the record's
reading (the creature a cost the record prices, no option) took over on its 3 cards. No number
moved on any card either way, but two readings now disagree on the fact a number reads, which
is the owner's to settle (the plan's C10 deletes L59 with the ruling on costs), so L59 is back
as it was, with a note saying why. The tables hold DRAW 23 rows, MANA 24, DEATH 27, USES 2.

### The wording the verification of slice 4's fix round left (its own commit)

L17b's reason says its reading is removal's before slice 4, and that on Pillar Tombs of Aku ("At
the beginning of each player's upkeep, that player may sacrifice a creature of their choice.")
the option on the controller's own upkeep is the controller's, which that reading does not tell
apart; L17c's says its reading is removal's before slice 4; L28b's reason, its predicate's
docstring and the sentence above (slice 4's fix round 1) call Outfitted Jouster's ability a
prevention effect (CR 615.1a: "Effects that use the word “prevent” are prevention effects"),
which phase writes as a replacement, where they said "a replacement's". No code moved.

### Fix round 1 (the review's findings, `drafts/review-table-a.md`)

Proofs in `~/mtg/tuner-work/cause-graph/impact/table-a-fix1/`. The branch was rebased onto main
0e718855 before the round; on it, against that main, no number or row answer moves on any of
the 35,454 cards (`out/pooldiff-main0e71-vs-ff0ceabd.txt`), the link facts move on 130 cards,
the review's 129 and Demolition Field, whose second search ("You may search your library for a
basic land card, put it onto the battlefield, then shuffle.", a link main added) A2's deletion
of MANA L57 turns optional (`out/fix0-cards.txt`, `out/demolition-main0e71.txt`), and every
row's recount equals its stated cards (`out/scan-ff0ceabd.txt`).

- **DRAW L25 is blocked by nothing.** Its `blocked_by` named who gains, which main has read
  since the amendment "who gains: the trigger's player and the defending player"; the blocker,
  and every statement of it, went. Deleted alone today it moves Shakedown Heavy's
  `cards_gained` only (`out/l25-ff0ceabd.txt`); the deletion is the plan's C3.

- **The split follows who can be the controller** (the decider design, `drafts/design-b1-decider.md`
  §2: "any player may" is another player's decision on every share, rule 3; each player, either
  player, a player the controller picks and the controller of an object the ability names are
  deciders who may be the controller, rule 4). `legacy.MAY_BE_YOU` now holds
  `target_controller`, so its "may" moves from the base rows to L25c: DRAW L25 18 to 15
  Commander-legal cards and L25c 21 to 24 (70,000 Light-Years from Home, Arcane Denial, Vex),
  DEATH L25 2 to 1 and L25c 1 to 2 (Chain of Silence); L43 and L43c hold no such decider and
  stay. Chain of Vapor stays in DEATH L25, its "that permanent's controller" recorded
  `another`, a record error named in the row, which is now blocked by it (DEATH: fifteen rows
  blocked). Breaking Point's L43 says why any player's option is another player's decision;
  DRAW L25c names its five "target opponent may draw" cards as a record error. Every row keeps
  one shape; the `delete_with` rows are unchanged (`out/scan-wip2.txt`). No fact moves.

- **The docs say what is true**: DEATH L4's example is Caldera Breaker, a card of the row
  (Brokers Hideout is MANA L4's); A2's heading keeps L59 and its count is given as measured now;
  CR 702.52a is quoted whole; A1 and A2 name the two facts the review found reading against the
  text, Tunnel of Love's `own_condition` and Snowfall's `optional`, and the backlog holds them
  with DRAW L53's three cards (`out/probe-fix4-head.txt`; no number reads those facts there).

## Consequences

- A dispute over this family becomes "is this what the rule says", settled once per
  row.
- Every parse gap still reaches the read; the correction layers and their canaries
  stay.
- Known gaps, each a generic shape and none a card: emblems, a sacrifice phase types
  with no subject (ten cards), and nodes phase leaves unparsed. (A sacrifice paid as an
  alternative or keyword cost and "its controller sacrifices it" were gaps until
  2026-11-29; the fifth amendment has them.) A wait read from one clause of a multi-clause
  trigger (Syr Konrad, the Grim) opens no need yet, as before. "Sacrifice an artifact"
  is read as killing no creature, though an artifact creature would die. A wait for a
  noncreature permanent ("sacrifice an enchantment") keeps the old table.
- A "leaves the battlefield" wait keeps its hand table: leaving is a wider family.
- The links do not rank. Relevance past the stated order waits on a score
  (the findings document's yardsticks).
