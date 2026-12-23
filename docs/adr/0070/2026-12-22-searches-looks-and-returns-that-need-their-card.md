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
