# The card's own end and its losses

**What was read wrongly.** `impact.best_by_ability` took the better of a card's stay and an ability that ends it, so what had already happened by then was lost: Futurist Forge read 1.31 cards, the sacrifice's two without the card drawn as it entered. A dies trigger was not read at the card's own sacrifice (Terrarion, .34 cards). A loss was a worse arm and was passed over: Ob Nixilis Reignited's plus draws a card and read no life lost. A Saga creature's body stayed past its last chapter (Summon: Fenrir, 10.28 points).

**The reading now** (limited / Brawl, a copy seen).

1. **What stands beside a sacrifice of the card itself.** Only what REPEATS over the stay is the alternative now: the card's own entering has resolved by then (Futurist Forge, 2.10 / 1.84 cards), its own leaving comes with the end (Yavimaya Elder), a token it made is a permanent of its own (Tough Cookie's Food). `impact.beside_its_end`.
2. **A dies trigger goes off at the card's own sacrifice** (CR 700.4, 701.21a). `leave_turns` reads the more of the share that leaves and the share its own ability sacrifices (`impact.own_end`, `Board.ends_itself`), no more often than the removal that ability buys finds something to take. Cards, life and mana read it (Nutrient Block and Terrarion, .79 / .74 cards). Stated.
3. **A loss is a price, no worse arm.** Life alone (`losses_stay`): a choice reads its best gain and its heaviest loss, for a player takes the costly arm for what another number counts (Ob Nixilis Reignited, 0 to -1.71 / -1.09 life). At most one loss a choice. A life cost of the ability that ends the card is read too (a fetch land, -0.80 on limited).
4. **A Saga creature is out until its last chapter** (CR 715.4, 704.5s, 715.2d, 715.3c): the body's rents stop at the end of the turn before that chapter's (Summon: Fenrir, 6.01 / 4.82 points). The loss of the creature is read on that chapter's turn by the pages that want it dead (Fenrir's `impact` yours, .84 to .65 on limited), and stands in none of the card's own figures.
5. **Koya, Death from Above's line is open**: an exile that is for good if mana is paid at the next end step. So is Aetherflux Reservoir's "Pay 50 life", a payment of life it may not have (CR 119.4: only with a life total of at least 50). Its life figures stay .65 / .55 (yours, no aimed part), and the line's creature removal (.064 theirs on limited) goes with it.

Census over the played pool against the stack's head `38058ad39`, cards that move (limited / Brawl / Commander): card draw 19 / 19 / 19, creature body 15 / 15 / 15, life 38 / 36 / 36, mana 1 / 1 / 1, protection 2 / 2 / 2, removal 24 / 24 / 24 (the Saga creatures' own end leaves the card's figures; Aetherflux Reservoir's opened line), second cast 1 / 1 / 1 (Esper Origins' flashback reads its back face's end the same way). 15 of the life cards were in no earlier count: twelve fetch lands, Priest of Fell Rites, Sinister Concoction and Outpace Oblivion.

### BEFORE ANYTHING READS THIS NUMBER
- HIGH: a token made each turn stands beside the end that stops it (Midnight Snack; Ginger, Queen of Sweets); an own sacrifice that buys nothing but the dies trigger is read at the plain rate of its cost (Hopeful Vigil's three mana for scry 2); a loss is charged in full although another arm may be used that turn (Staff of Compleation).
- HIGH: a gain repeated over the whole stay stands beside the end's price and its cards, all in full (Sinister Monolith .74).
- HIGH: an optional price is charged at its own rate, above its effect's (The Kingpin of Crime: .91 payments, .67 effects).
- LOW: the card's two leavings (its own sacrifice and the share that leaves anyway) are not joined, the larger is read; a repeating use before the end stays the better of the two with the end (Compulsion), so one of them is lost.
- WRONG STILL, lowered only: five of the two-faced cards whose back face is a Saga creature exile themselves at the last chapter and come back, so they never leave for good.
- NOTHING: a trigger that sacrifices the card (the Ordeals, Cacophony Scamp), blitz and evoke, a permanent of yours returned to your hand for its own sake.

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
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
- Merged with five other slices of the eleventh stack, scored once: no deck's swaps change. Limited's meter goes from 92.7% to 91.6% of play read, since a line known to be misread no longer counts (decision 218).
