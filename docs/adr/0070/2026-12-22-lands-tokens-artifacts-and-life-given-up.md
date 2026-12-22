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
