# A hand's losses under their conditions, an explore's land, both ends of one trigger (slice road-draws)

### Merged (DATE)

86 cards over both pools (16 of them only limited's) moved in card draw in the first part (1 of them in its second cast too, Winternight Stories), and 39 in the review's fixes; no other family moves.

What the card-draw number (`cards_gained`, `cards_lost`) reads since this slice. Limited's figures, a seen copy.

- **An explore with no deck given** finds a land at the stated land share (`stated/hand_land_share`, .425) instead of never: River Herald Scout .21 to .47 (CR 701.44a: the land goes to the hand).
- **A loss from the hand under a condition of its own** (`DrawLink.loss_if`: "Then discard a card unless you control another creature with power 2 or less", Errand-Rider of Gondor's put-back) is charged at the one condition value; under "unless five or more mana was spent" (`spent_under`) at the share of a deck's instants and sorceries that cost less; "unless you discard an artifact card" (`unless`) charges one card where the hand after the draw holds one of the kind, by the deck's share of it.
- **"When this enters or leaves the battlefield, draw a card"** is two draws, one at each end (`_comes_and_goes`): Cryogen Relic .79 to 1.58, Mephitic Draught to 1.04. An event of the card's own beside its own attack stays one key.
- **A play under the exile's condition** ("If you control an outlaw, exile the top card … you may play that card") takes the condition value; "if five or more mana was spent" the share of instants and sorceries that cost it (`spent_least`), and the trigger is then not counted once a game as well: Elemental Mascot 1.00 to .11.
- **A look that keeps X cards, or every card**, keeps them (Stargaze, Accumulate Wisdom's second arm); every card only in an arm whose condition the link carries, never for "any number of them" (See the Truth .74, Search for Blex .80: one card).
- **A condition that asks three or more of a kind you have** (`DrawLink.threshold`, row R2.4) reads its counted chance turn by turn where a file counts the kind (Gaea's Courser, Cephalid Coliseum's seven cards in the graveyard, Cryptic Caves' five lands, Seven of Nine's differently named lands and Shoreline Looter's graveyard on a loss: `loss_unless`), and the one condition value once for each asked where none does (Accumulate Wisdom's three Lessons: .343, 1.90 to 1.50). A trigger read at its counted chance is not counted once for the condition as well.
- **A discard its player may refuse** (The Death of Gwen Stacy) is made at the rest of the condition value, as the life number charges the refusal at the value (.20 a side). **A whole hand made good** card for card (Chaos Balor) is no loss. **A card exiled from an opponent's hand and returned** (Tidehollow Sculler, Mesmeric Fiend) goes to its owner (CR 400.3): no card of yours.
- **"Unless you discard a creature card with flying"** (Steamcore Scholar) takes flying's share of the creatures that enter on the turn (`boost_inputs.json`); a narrowing no file holds the one condition value. The card itself is not in the hand it asks.
- **A granted draw** is its target's controller's, not each player's (`_held_by`).
- **Row R2.1**, a counted discard: half a hand, a whole hand, or two colours of mana. An opponent's discard in one of two arms reads the arms at the one condition value and adds them. **Row R2.3**, "for each opponent who can't, you draw a card": how often a hand is empty at the end of an own turn (`board_counts.json`); `opened.py` no longer opens that shape (Refurbished Familiar .75 theirs and .04 yours, Aclazotz .37 and .04). The Deck of Many Things' line is opened for this family: a die less the cards in your hand.
- **A revealed hand's floor** ("with mana value 3 or greater") is the rest of the opposing cast mix; phase's subtype named `A` is the bare "a card".
- **A spell's own discard price** with no draw beside it (Ruthless Disposal) is a card of yours, given up at every cast; one of two prices, X or any number is not read.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a relic that never leaves (Cryogen Relic and Experimental Synthesizer count their second card at every copy cast, though the Synthesizer's sacrifice asks three mana at sorcery speed); a whole hand discarded; Lord Xander's half a hand is not rounded down; "unless C" is charged as if C held .7 of the time: Errand-Rider of Gondor, Tainted Indulgence.
- LOW: Search for Blex keeps one card at 3 life, where a player keeps one or two; "unless C" where C is easier: Splitskin Doll (.39 for about .6), Chart a Course, Kaito; the Thirsts and Alpharael in a deck built for the kind they ask (the average deck's share is read), and a threshold in a deck built for it (Accumulate Wisdom, Inventors' Fair).
- STATED, borrowed: an explore's land share (.425) was stated for an opponent's hand.
- LOW: Elemental Mascot and Muse Seeker in the set whose spells ask five mana; Binding Negotiation's own "you may" at the condition value; the hand's emptiness late in a game of Brawl (limited's count, carried).
- NOTHING: a discard "unless" phase parks (Oblivious Bookworm); a price that is a choice (Bitter Triumph, Souls of the Lost); a search for a named card, a defender, a creature with no abilities or of a toughness; a colour in a revealed hand; five colours of mana asked by an ability (Courier's Briefcase still reads 1.91).
