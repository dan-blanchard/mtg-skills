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
stated. Limited's are measured from 17Lands' public replay data for Foundations Premier
Draft (791,159 games): game length, each side's creatures by turn, the toughness of the
creatures on the battlefield. Commander's game length is measured from 1,339 four-player
engine games between printed precons; its boards are limited's later turns, scaled, since
no measured Commander boards exist. Stated and unmeasured: how often a condition holds or
a player declines (0.5), a fight kills (0.6), an X is big enough (0.75), an ability gets
half your mana, an event trigger goes off every other turn.

**New link facts it reads**: the fixed number of a damage or toughness route and how many
permanents a sacrifice asks of each player (`amount`), the mana an activated ability asks
each use (`mana`), whether every player a sacrifice names makes it (`each_player`),
whether the ability states a condition (`conditional`), how many modes a modal spell
offers (`modes`).

**Checked against two measured truths the tuner never reads** (result files in
`~/mtg/tuner-work/cause-graph/impact/`):

- *Measured events.* On the turns a Foundations player cast exactly one card, the opposing
  creatures that left the battlefield outside combat. For the 20 cards with a link that
  goes off at cast, the number orders them at 0.82 (Spearman; 0.98 linear: Day of Judgment
  3.43 against 3.24 measured, single removal 0.82 to 0.93 against 0.82 to 0.98). Today's
  blend of job read, play-rate and card quality orders the same cards at 0.05. One set,
  twenty cards, and the one constant measured here (how often a modal spell's removal
  mode is chosen) was measured on four of them.
- *Win rates.* Within the removal cards of six sets (207 cards), against each card's
  measured result (win rate with the card seen minus with it unseen): the number orders
  them at +0.11, today's blend at +0.23, play-rate alone at +0.30.

So the number counts events well and is no measure of how good a card is. Nothing reads
it yet. Where it leads and where today's blend stays is Dan's call (the backlog's open
item).

## Consequences

- A dispute over this family becomes "is this what the rule says", settled once per
  row.
- Every parse gap still reaches the read; the correction layers and their canaries
  stay.
- Known gaps, each a generic shape and none a card: a sacrifice paid as an alternative
  cost ("rather than pay"), "its controller sacrifices it" back-references, emblems,
  and nodes phase leaves unparsed. A wait read from one clause of a multi-clause
  trigger (Syr Konrad, the Grim) opens no need yet, as before. "Sacrifice an artifact"
  is read as killing no creature, though an artifact creature would die. A wait for a
  noncreature permanent ("sacrifice an enchantment") keeps the old table.
- A "leaves the battlefield" wait keeps its hand table: leaving is a wider family.
- The links do not rank. Relevance past the stated order waits on a score
  (the findings document's yardsticks).
