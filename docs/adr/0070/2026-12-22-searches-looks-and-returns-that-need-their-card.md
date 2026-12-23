# Searches, looks and returns that need their card

Census on the played pool, cards that moved (the same count on limited, Brawl and Commander): card draw 188, mill 36
(every one a new link: 31 with a figure, 4 unsized with their words, 1 at 0 with no word (Search for Blex: any number may be kept, read as all)), arrivals 5, second cast 5, mana 1 (Mind Roots, opened).
Of the 188 draws: 123 search for a kind, 32 return a kind, 24 return after their own mill, 2 take by a mana value or "legendary",
7 return a creature-or-other card (now the creature card's own row) or are opened (Falco Spara).

The read-through's tenth found cards read as sure of a card their deck may not hold. Quick pass, four rows.

- **SL.1, a search for a kind of card** (Transit Mage): the chance the library holds it, by the average limited deck's
  share of the kind over the cards left (CR 100.2b, 103.5, 701.23a, 903.5a), earlier uses' finds counted out (Captain Sisay).
  A search that may take a land stays sure. A card named, a keyword, a colour, no abilities: unsized.
- **RK.1, a return of a kind no graveyard was counted by** (Lotus-Eye Mystics): the graveyard's creature cards, other nonland
  permanents and spells the turn before, each times the kind's share of such cards. "A creature or planeswalker card" reads the creature cards'.
- **RM.1, a return after the ability's own mill** (Pothole Mole; CR 608.2c): there the turn before, or among the cards milled.
- **LR.1, the rest of a look** (Gurmag Nightwatch): the cards not kept go to your graveyard: a mill family link, the mill's learned line.
- "Search for up to two creature cards, put those cards onto the battlefield" (Defense of the Heart) puts two.
- Opened: Mind Roots (by shape), Choco, Seeker of Paradise and Falco Spara, Pactweaver (`data/open_lines.json`).

Figures, cards gained a copy seen, limited / Brawl: Pothole Mole .665 / .517 (.795 limited before); Lotus-Eye Mystics
.047 / .027 (.749 limited before); Defense of the Heart's arrivals .678 / .542 (.339 limited before); Fang-Druid Summoner unsized;
Diabolic Tutor .701 / .497, unmoved.

### BEFORE ANYTHING READS THIS NUMBER

- A search made once has no search before it; a repeating one finds less each time (the earlier uses are counted over all games, too few for a card that is out:
  the figure errs HIGH). Call the Gatewatch reads .020 / .049, Transit Mage .202 / .377 (limited / Brawl).
- HIGH: SL.1 where a kind's cards come together in few decks.
- HIGH: the legendary share is one for every type.
- HIGH: "return target creature card" narrowed by a mana value or a subtype still reads every creature card.
- LOW: SL.1 and RK.1 for a deck built round the kind (decision 77: fit).
- LOW: RK.1 and RM.1 read no waiting.
- EITHER: LR.1. LOW: a player may keep none; HIGH: a second instruction's put (a land onto the battlefield) is not taken off,
  nor a kept card of a kind nothing reads.
- Subtypes joined by 'or' are added, capped at 1: HIGH where one card holds two of them (an outlaw that is both a Rogue and an
  Assassin).
- NOTHING: a card searched for by name (Gathering Throng); the pile you do not take (Atris, Sauron's Ransom).

What would size SL.1: how often a main deck that plays the search holds a card of its kind.

## Merged (2026-12-23)

- The merge gate on `046a117cfc8178ab78b87e34a323fadd2f83e3ef` (on main `1445cfdde`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 4 cards; events on 8 cards; removal_row on 6 cards; theirs on 10 cards; yours on 42 cards; need pages (Commander board): 0 in order, 0 in values, 638 needs on one side only; need pages (Historic Brawl board): 0 in order, 0 in values, 380 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 4, events 8, gained 547, mana 1, removal_row 6, theirs 10, yours 42
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 8117; boost 99, death 30, draw 8103, leave 29; loose or errored: 0
  - LINK VALUES: cards differing 597; draw 553, mana 1, removal 45; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 896; arrivals 7 cards, 15 cells (changed word 4, moved 3); boosts 106 cards, 492 cells (changed word 23, gained a figure 79, lost a figure 4, moved 2); card draw 565 cards, 1647 cells (changed status 311, changed word 176, gained a figure 11, lost a figure 158, moved 383); creature body 22 cards, 66 cells (moved 22); creature tokens' bodies 4 cards, 12 cells (lost a figure 4); effect events 5 cards, 15 cells (lost a figure 5); life 99 cards, 383 cells (gained a figure 73, lost a figure 31, moved 25); mana 4 cards, 21 cells (changed word 1, lost a figure 3, moved 1); mill 75 cards, 201 cells (changed word 8, gained a figure 67); protection 2 cards, 27 cells (moved 2); removal 48 cards, 199 cells (changed word 10, lost a figure 38, moved 8); second cast 10 cards, 33 cells (gained a figure 5, lost a figure 2, moved 4); taps 1 cards, 6 cells (moved 1); tokens 4 cards, 12 cells (lost a figure 4); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 638; pages changed in order 0; per-card values changed 0; commanders' need lists differ True
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 380; pages changed in order 0; per-card values changed 0; commanders' need lists differ True
  - source stamp: equal (4e88d6fde47b)
- CI's checks (run the way CI sees the machine): 9 suites done, 25726 tests passed (22248, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 69.3% (7,724), the land drop 0.4% (41), partly 26.7% (2,975), unread 3.6% (402), other 0.0% (0)
  - READ (nonland): 73.2% of play (7,765 of 11,142 cards)
  - PRICED (nonland): 59.1% of play (6,013 of 11,142 cards)
  - OWED (nonland): 0.2% of play (42 of 11,142 cards)
  - READ (lands): 87.0% of play (515 of 726 cards)
  - PRICED (lands): 81.2% of play (454 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 91.6% of play (5,524 of 6,832 cards)
  - limited: PRICED (nonland): 75.9% of play (4,295 of 6,832 cards)
  - limited: OWED (nonland): 0.2% of play (14 of 6,832 cards)
  - limited: READ (lands): 89.7% of play (308 of 394 cards)
  - limited: PRICED (lands): 84.1% of play (283 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 77 cards changed class (0.46% of play weight); covered +0 (0.00%), -77 (0.46%)
  - lands: 2 cards changed class (0.03% of play weight); covered +0 (0.00%), -2 (0.03%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- Merged with five other slices of the eleventh stack, scored once: no deck's swaps change. Limited's meter goes from 92.7% to 91.6% of play read, since a line known to be misread no longer counts (decision 218).
