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

BEFORE ANYTHING READS THIS NUMBER: the X of a use is all the mana the lands leave that turn,
HIGH where other spells want it; an X that artifacts and creatures may help to pay (CR
701.67a) is read from the lands alone, LOW. The hand's chance knows no deck built for the
card, LOW. Not read: a look's second keep, a base size set for good, tokens a target player
makes, and the rest of the backlog's entry "The numbers must learn what phase now writes
right".
