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
  hundredth of each other, as their measured counts nearly do.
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
play, each held back by a limit the parse shows weakly (a condition, a counter the target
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
