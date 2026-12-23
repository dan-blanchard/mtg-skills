## Amendment, 2026-12-23: the wants and the supplies

The owner's decision 205; the fit track's item F1 (rulings G661). FACTS ONLY: no number, nothing the tuner, a lane, a
label or the coverage meter reads. Unscored.

### What was decided

The pairing test found fourteen kinds of card pairing and one clash that win or lose limited games, on lists its own
reader made outside the repo. `links/wants.py` reads the same lists from the corrected tree, so a card of any set can
be asked what it WANTS (`WantLink`: a trigger that watches, an if, a count, a group it helps, a target it needs, a cost
it pays, a return from the graveyard) and what it SUPPLIES (`SupplyLink`: it is one, makes one, puts one into the
graveyard, does it). The kinds are rows of `data/fit_kinds.json`; `kind_lists(card)` says which lists a card stands in
and on which side. A card that wants a thing is no supplier of that list; a land is in none.

### The check

The test's frozen lists (`kinds.frozen.parquet`, sha256 `cf1f60b4...`), name by name, 3,337 cards of twelve sets, by
`impact/fit-wants/compare.py`: 31 list places differ, 18 cards, each read from its text. The test's reader was wrong or
blind on 16, phase on one (Skeletal Swarming's subtype "Each Skeleton"), and one is a question of meaning (Bonds of
Faith: a boost for a Human, a lock for any other creature).

### BEFORE ANYTHING READS THIS NUMBER

There is no number here: a linked pair's worth is F4's, counted by F2's `linked_pairs(deck)`. What the facts get wrong:

- TOO WIDE, on purpose, since this is a mirror (each its own later slice, F3a to F3g): Dead Weight and Unable to Scream
  count as Auras for your own creature; a storied card wants artifacts and nobody hears its legendaries and Sagas; a
  basic land put into the hand counts as mana for X; Thalia wants noncreature spells; Tetsuko Umezawa wants any creature.
- TOO NARROW: "target player gains life"; a pump of "creatures target player controls"; "if that creature is an Ally".
- NOTHING: a condition phase drops from its line, a type its player chooses, how much a payoff pays, and a clause phase
  leaves unparsed (the recovered concepts are not asked).

The independent review found more, which the frozen lists cannot show. Both classes below are slices to come; this one
changes no rule of who stands in a list. Outside the twelve sets 9 of 60 seeded cards are wrong on their text (15%; 12 of
270 list places; the seed is 20261223), and the errors that count a pair that is none outnumber the others five to one.
53% of limited's nonland play lies outside the sets the lists were compared on.

What no card of the frozen lists shows (cards, and their share of the play of the cards outside the twelve sets; together
137 cards, 4.3%):

- Connive draws then discards, and fills no graveyard here: 25 cards, 1.05%. Pairs missed.
- A land back face's own mana ability supplies mana for X, though it is the land drop: 46 cards, 1.21%. Pairs that are
  none.
- Behold a Dragon wants no Dragon: 5 cards, 0.51%. Missed.
- "Creatures there" and "go wide" asked of a narrowed group (artifact creatures for Krang, modified ones for
  Temperamental Oozewagg, land, enchantment, power above base): 19 cards, 0.29%. No pair, and the card is lost as a
  supply.
- A land granted a colour (Masked Bandits, Glamorous Outlaw) supplies mana: 5 cards, 0.28%. A pair that is none.
- A Case's "To solve" condition is not read: 12 cards, 0.20%. Missed.
- "If you descended this turn" is not read: 11 cards, 0.19%. Missed.
- Exploit is no outlet: 5 cards, 0.12%. Missed.

Faults of the mirror itself, which the frozen lists share, so the comparison agrees:

- "Each opponent discards a card" is read as your graveyard filled (Burglar Rat, Virus Beetle, Hopeless Nightmare,
  Nezumi Informant): about 13 cards of the frozen lists and 11 outside, as supplies of all three graveyard lists.
- A spell that copies itself wants instants and sorceries (Lumaret's Favor, Social Snub, Shattering Spree): 21 outside
  cards (0.48%) and 3 frozen; 14 of the 21 are themselves instants or sorceries and so are lost as supplies of that list.
- "As long as it's untapped" is a want of tapped creatures (Paradise Druid, Iymrith, Archangel of Tithes, Dragonlord
  Ojutai, Reservoir Kraken).
- "If an opponent controls more creatures than you" is a want of creatures (Beza, Linvala, Emeritus of Truce), and so is
  each player sacrificing all other creatures (Bringer of the Last Gift).
- A cycled card goes to the graveyard and is no supply of it: 61 outside cards (2.3%) and 27 frozen. The table's choice.
- Every "less than" comparison is dropped, so Tainted Indulgence's want of a graveyard is missed.

Casts are read twice, here and in `waits.py`: the two agree on 369 cards of limited, with 22 in `waits.py` alone and 38
here alone.

## Merged (2026-12-23)

- The merge gate on `3d80934e61048c1112a76b6dec2b0e97d8231eae` (on main `ae478989f`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 190 cards; events on 8 cards; removal_row on 3 cards; theirs on 6 cards; yours on 9 cards; need pages (Commander board): 311 in order, 316 in values, 0 needs on one side only; need pages (Historic Brawl board): 185 in order, 189 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 190, events 8, mana 38, removal_row 3, theirs 6, yours 9
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 17913; body 2860, boost 52, death 6267, draw 8103, labels (link facts under a label only) 1257, leave 9808, mana 38; loose or errored: 0
  - LINK VALUES: cards differing 214; body 176, mana 38; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1606; arrivals 14 cards, 36 cells (changed word 10, gained a figure 4, lost a figure 4, moved 1); bodies made (no token) 2 cards, 0 cells (changed word 2); boosts 69 cards, 239 cells (changed word 50, gained a figure 9, lost a figure 17, moved 16); card draw 150 cards, 483 cells (changed word 1, gained a figure 138, lost a figure 21, moved 3); cost changes 4 cards, 0 cells (changed word 4); creature body 3 cards, 9 cells (changed status 3, moved 3); creature tokens' bodies 72 cards, 221 cells (changed word 12, gained a figure 6, lost a figure 18, moved 50); creatures taken 1 cards, 9 cells (lost a figure 1); effect events 18 cards, 51 cells (changed word 1, gained a figure 1, lost a figure 14, moved 2); flash ambush 1 cards, 6 cells (moved 1); graveyard 3 cards, 12 cells (gained a figure 1, lost a figure 3); life 889 cards, 2451 cells (changed status 498, changed word 373, gained a figure 17, lost a figure 365, moved 402); mana 38 cards, 114 cells (changed status 7, gained a figure 31, moved 7); mill 36 cards, 108 cells (changed word 2, gained a figure 34, lost a figure 2); protection 1 cards, 0 cells (changed word 1); removal 238 cards, 715 cells (changed word 227, gained a figure 4, lost a figure 209, moved 18); second cast 13 cards, 39 cells (changed word 1, gained a figure 4, lost a figure 5, moved 4); tokens 193 cards, 561 cells (gained a figure 6, lost a figure 18, moved 172); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 311; per-card values changed 316; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 185; per-card values changed 189; commanders' need lists differ False
  - source stamp: equal (26b91b3b750d)
- CI's checks (run the way CI sees the machine): 9 suites done, 26084 tests passed (22606, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 68.8% (7,671), the land drop 0.4% (41), partly 27.0% (3,011), unread 3.8% (419), other 0.0% (0)
  - READ (nonland): 72.9% of play (7,712 of 11,142 cards)
  - PRICED (nonland): 58.8% of play (5,965 of 11,142 cards)
  - OWED (nonland): 0.1% of play (31 of 11,142 cards)
  - READ (lands): 84.5% of play (511 of 726 cards)
  - PRICED (lands): 78.7% of play (453 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 91.6% of play (5,502 of 6,832 cards)
  - limited: PRICED (nonland): 75.6% of play (4,269 of 6,832 cards)
  - limited: OWED (nonland): 0.0% of play (1 of 6,832 cards)
  - limited: READ (lands): 89.6% of play (306 of 394 cards)
  - limited: PRICED (lands): 86.3% of play (284 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 91 cards changed class (0.54% of play weight); covered +16 (0.11%), -69 (0.42%)
  - lands: 10 cards changed class (3.35% of play weight); covered +5 (0.84%), -9 (3.35%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- stack 12, gate N232
