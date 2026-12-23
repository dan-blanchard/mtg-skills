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
