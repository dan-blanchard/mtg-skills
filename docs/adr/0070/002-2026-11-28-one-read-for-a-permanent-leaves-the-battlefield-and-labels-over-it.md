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
