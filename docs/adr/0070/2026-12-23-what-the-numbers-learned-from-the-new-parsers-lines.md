# What the numbers learned from the new parser's lines (2026-12-23)

Phase v0.148.0 types some lines the older parser left unread. Three of those forms are read
now; eleven limited cards' figures moved. Nothing here was counted anew: each reading takes
the counted files that stand, and each is QUICK PASS.

- **A card of your own hand exiled, or plotted** (`draws.exiles_your_own`, row
  `R2D.hand.l0148`): one card, at the chance the hand holds one of the kind that turn.
  Exiled for good it is a card given up (Chrome Mox, Ugin's Labyrinth); plotted it is one
  card cast later without its cost (CR 702.170d; Kellan Joins Up, Jace Reawakened: an event
  of the learned kind of a free cast). What the card's other ability does with the exiled
  card (CR 607.2a), the return or the second mana, comes as often as the exile
  (`draw_impact.exiled_with_it`).
- **Cards gathered in exile from several zones, one of them cast** (Crabomination), and **a
  pick from your graveyard, whoever makes it** (Tasigur, the Golden Fang): one card, not one
  a zone (`draws._gathered`).
- **A base power and toughness set to an amount** (`boosts.base_of_its_own`,
  `BoostLink.base_x`, row `B6b.3`): the X that is paid (Minsc, Beloved Ranger; Mirror Entity;
  Katara, Water Tribe's Hope) or the printed size of the permanent whose ability it is
  (Galion, Elvenking's Butler), with the X counters the same ability puts on it first (Sita
  Varma, Masked Racer). Each size among your creatures is read at its own rise; a creature
  as large or larger gains nothing.

**The X that sets the size is the X that is paid** (the coordinator's ruling G750;
`ability_boost_impact._x_paid`, one answer for the three). On each own turn the X is all the
mana the lands leave past the cost's other mana; the use costs that other mana and that X; its
use rate is read at the mana band of the mean cost over the turns the source is out; and a turn
holds one such use. A waterbend X costs that same X and reads the mana ability's row, never the
row of a cost that asks something past mana. Katara, limited: 2.085 points for no mana before,
.943 for .471 now; Minsc's mana .166 to .828, Mirror Entity's .139 to .650 (points unmoved).

**"That creature" is no player's** (Searing Blaze): in a conditional arm, where an earlier
instruction of the same kind already hits the player named before, or the arm's "otherwise" is
for a creature, the life number reads no player from it (life theirs on Brawl 2.621 before,
1.398 now; a copy can do at most 1.75 at its casts).

BEFORE ANYTHING READS THIS NUMBER: the X of a use is all the mana the lands leave that turn,
HIGH where other spells want it; an X that artifacts and creatures may help to pay (CR
701.67a) is read from the lands alone, LOW. The hand's chance knows no deck built for the
card, LOW. Not read: a look's second keep, a base size set for good, tokens a target player
makes, and the rest of the backlog's entry "The numbers must learn what phase now writes
right".
