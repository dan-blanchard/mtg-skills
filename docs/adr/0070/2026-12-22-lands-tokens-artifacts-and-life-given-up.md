# lands, tokens, artifacts and life given up

2026-12-22, slice `given-up`, on top of "one use, one payment". The coordinator's ruling G535.

A price is a cost (CR 118.1, 601.2h, 602.2b) or what an "if you do" waits on (CR 118.12). Before this
slice only a creature or a card given up had a figure, and "pay N life" read the ability's own rate.

## What is read

- A permanent of yours that is no creature, sacrificed (CR 701.21a) or exiled for good: `links/paid.py`
  `given`, one part a kind in the removal family's noncreature unit: `yours: paid land`, `yours: paid
  token`, `yours: paid artifact`, `yours: paid enchantment`. Status stated.
- How often: the smaller of the payment's own uses and the uses of what it buys, times what one use gives
  up (`DeathLink.gives`: the cost's own count; an X or "any number" reads one).
- A token is a price that asks for a token, or for a subtype the supply counts as one.
- In "A or B" the arm that is no creature keeps its own narrowing (`DeathLink.arm`): "another creature
  or a Treasure" is paid with a Treasure or a creature, "a token or a land" with a token or a land. An
  arm with no supply column (a Vehicle) keeps the creature's reading.
- A land beside an extra land play (Hearthhull) is charged: the mana number gives that play no figure,
  so nothing there takes the land off.
- A creature or something else: the something else goes where the board holds one on the turn of the use
  (the measured share of your side), else the creature; `yours: paid` falls by what the other takes.
- A price any permanent can pay takes a land where nothing cheaper is there, never a creature.
- "Pay N life" (CR 119.4) as an activation cost or on resolution is paid as often as what it buys
  (`paid.of_a_life`), and buys nothing itself.

## Ruled out

The card's own end; a token given up for its own granted ability (the maker's number holds it); a land the
mana number already takes off what the use brings; a spell's own cost; a permanent returned to hand.

## Before anything reads this number

HIGH: cards whose effect hands over no uses keep their own rate; a price an average deck cannot pay counts
the effect too often and the payment follows it. LOW: an X or any number is one; the artifact's share in a
deck of artifacts; Brawl's and Commander's shares are floors. NOTHING: a narrowing the supply has no column
for (a Vehicle's arm; "one or more artifacts": Radiant Lotus, Fabrication Foundry; Transmutation Font;
"sacrifice an artifact or land, or discard a card": K'un-Lun Warrior, Vision of Love, Chandra, Spark
Hunter, Highway Robbery); granted abilities; the card's own end; lands netted in the mana; costs of a
spell. How often a price can be paid at all, several permanents at once, and waterbend, are a later slice
(the backlog, `use-costs`). The refit must hold a token given up
apart from a permanent paid.

Nothing the tuner reads moves.

## Census (played pool, limited, against 7a845320f)

Moved: removal (170 cards), life (2: Necropotence, War Room), second cast (1: Dread Return); no other
family. The creature paid falls on 39 cards and reaches 0 on 4 (Braids, Arisen Nightmare; Vraska,
Golgari Queen; West Wind Avatar; Witherbloom Charm); it rises on Bolas's Citadel, Izoni, Center of the
Web and Mondrak, Glory Dominus (the cost's own count). Largest new figure: Glass-Cast Heart, 10.47
tokens (about 0 by hand: the slice `use-costs`, not to reach the refit).

## Two questions of the build, settled by the coordinator

- A price of several creatures is several creatures for a spell's own cost too (G526): Delraich's aimed figure 0.266 to
  0.799, Dread Return's with it. How often the dearer way is taken stays with the slice `ways-give`.
- "Another creature or a token" (Old Man Willow, Ice Cream Kitty; G542) is split by the supply as "a token" is
  (Shire Shirriff): a token where you have one, else a creature.

## Merged (2026-12-22)

- The merge gate on `ae99d60f1` (on main `65339d781`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 10 cards; events on 30 cards; removal_row on 2 cards; theirs on 38 cards; yours on 135 cards; lanes on 9 cards; need pages (Commander board): 497 in order, 499 in values, 0 needs on one side only; need pages (Historic Brawl board): 339 in order, 341 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 10, events 30, gained 47, removal_row 2, theirs 38, yours 135
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 23679; body 29, boost 10982, death 6265, draw 8049, labels (link facts under a label only) 1257, leave 9899, mana 6; loose or errored: 0
  - LINK VALUES: cards differing 134; body 10, draw 50, removal 74; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1481; arrivals 60 cards, 195 cells (changed word 39, gained a figure 18, lost a figure 2, moved 3); bodies made (no token) 2 cards, 3 cells (changed word 1, gained a figure 1); boosts 554 cards, 1720 cells (changed status 13, changed word 216, gained a figure 170, lost a figure 2, moved 358); card draw 79 cards, 268 cells (changed status 2, changed word 12, gained a figure 30, lost a figure 9, moved 37); cost changes 30 cards, 176 cells (changed word 30, gained a figure 21, moved 9); counterspells 6 cards, 31 cells (changed status 6, changed word 1, moved 6); creature body 17 cards, 37 cells (changed status 17, moved 14); effect events 20 cards, 63 cells (changed word 1, gained a figure 1, lost a figure 19); flash ambush 1 cards, 2 cells (moved 1); graveyard 5 cards, 15 cells (changed status 3, changed word 1, lost a figure 2, moved 3); life 29 cards, 90 cells (changed word 5, gained a figure 3, lost a figure 8, moved 18); locks 4 cards, 2 cells (changed word 3, moved 1); mana 5 cards, 18 cells (changed status 2, changed word 1, moved 3); mill 141 cards, 252 cells (changed status 2, changed word 8, gained a figure 7, moved 134); protection 36 cards, 222 cells (changed word 1, gained a figure 1, moved 35); removal 580 cards, 2447 cells (changed status 8, changed word 128, gained a figure 464, lost a figure 121, moved 133); second cast 16 cards, 47 cells (changed word 2, gained a figure 2, moved 14); taps 5 cards, 16 cells (changed status 1, changed word 2, moved 4); tokens 10 cards, 30 cells (changed word 2, gained a figure 1, lost a figure 6, moved 3); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 9 ['Bounding Felidar', 'Crashing Wave', 'Dark Salvation', 'Hide in Plain Sight', 'Hollow Marauder', 'Invasion of Regatha // Disciples of the Inferno', 'Meathook Massacre II', 'Soul of Emancipation', 'Starving Revenant']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 497; per-card values changed 499; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 339; per-card values changed 341; commanders' need lists differ False
  - source stamp: equal (06b295015809)
- CI's checks (run the way CI sees the machine): 9 suites done, 24848 tests passed (21370, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 71.4% (7,959), the land drop 0.4% (40), partly 24.6% (2,739), unread 3.6% (403), other 0.0% (1)
  - nonland, play-weighted: covered 73.4%, the land drop 1.9%, partly 21.9%, unread 2.8%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 72.0% (523), partly 23.4% (170), unread 3.2% (23), other 0.0% (0)
  - READ (nonland): 75.3% of play (7,999 of 11,142 cards)
  - PRICED (nonland): 63.4% of play (6,470 of 11,142 cards)
  - OWED (nonland): 0.4% of play (94 of 11,142 cards)
  - READ (lands): 87.9% of play (533 of 726 cards)
  - PRICED (lands): 83.5% of play (478 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 92.4% of play (5,623 of 6,832 cards)
  - limited: PRICED (nonland): 79.1% of play (4,560 of 6,832 cards)
  - limited: OWED (nonland): 0.8% of play (63 of 6,832 cards)
  - limited: READ (lands): 92.3% of play (315 of 394 cards)
  - limited: PRICED (lands): 86.8% of play (292 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 115 cards changed class (0.66% of play weight); covered +85 (0.48%), -24 (0.16%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- Merged with six others as the seventh stack; the scored run N225 against N224 changed no swap on the 95 decks.
