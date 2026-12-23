# A hand's losses under their conditions, an explore's land, both ends of one trigger (slice road-draws)

### The slice's own census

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

## Merged (2026-12-23)

- The merge gate on `6afb2296d2903202bb2d66959aeaecd2c8e0656c` (on main `18986d390`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 4 cards; events on 19 cards; removal_row on 8 cards; theirs on 42 cards; yours on 43 cards; label booleans on 3 cards; lanes on 27 cards; need pages (Commander board): 326 in order, 329 in values, 0 needs on one side only; need pages (Historic Brawl board): 193 in order, 196 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 4, events 19, gained 143, mana 4, removal_row 8, theirs 42, yours 43
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 25457; body 3, boost 11137, death 6271, draw 8119, labels 3, labels (link facts under a label only) 1257, leave 9811, mana 3446, protection 1; loose or errored: 0
  - LINK VALUES: cards differing 204; body 3, draw 152, mana 5, removal 46; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1155; arrivals 1 cards, 6 cells (lost a figure 1); bodies made (no token) 42 cards, 246 cells (changed word 1, gained a figure 41); boosts 306 cards, 1097 cells (changed status 45, changed word 237, gained a figure 150, lost a figure 10, moved 77); card draw 214 cards, 655 cells (changed status 1, changed word 62, gained a figure 70, lost a figure 7, moved 131); cost changes 1 cards, 6 cells (lost a figure 1); counterspells 1 cards, 0 cells (changed word 1); creature body 3 cards, 12 cells (changed word 2, gained a figure 3); creature tokens' bodies 5 cards, 15 cells (changed word 1, gained a figure 1, lost a figure 2, moved 2); effect events 23 cards, 75 cells (changed word 9, gained a figure 11, lost a figure 10, moved 2); graveyard 4 cards, 15 cells (gained a figure 2, lost a figure 2, moved 1); life 9 cards, 27 cells (changed word 2, gained a figure 3, lost a figure 3, moved 2); mana 7 cards, 24 cells (changed status 1, changed word 3, gained a figure 3, lost a figure 1, moved 2); mill 1 cards, 6 cells (gained a figure 1); protection 1 cards, 15 cells (gained a figure 1); removal 583 cards, 301 cells (changed word 538, gained a figure 7, lost a figure 5, moved 41); second cast 5 cards, 12 cells (changed word 2, gained a figure 1, moved 3); tokens 4 cards, 12 cells (gained a figure 1, lost a figure 1, moved 2); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 27 ['Aegar, the Freezing Flame', 'Ashiok, Wicked Manipulator', 'Bitter Work', 'Case of the Locked Hothouse', 'Coram, the Undertaker', 'Critical Hit', 'Desert Were-Worm', 'Ephara, God of the Polis', 'Flourishing Bloom-Kin', 'Goblin Maskmaker', 'Invasion of Arcavios // Invocation of the Founders', 'Luxurious Locomotive', 'Merry, Esquire of Rohan', 'Narset Transcendent', 'Niv-Mizzet, Guildpact', 'Ochre Jelly', 'Officious Interrogation', 'One Ring to Rule Them All', "Rogues' Gallery", 'Runescale Stormbrood // Chilling Screech', "Sage's Reverie", 'Sonar Strike', 'Tangled Colony', 'Thran Portal', 'Titania, Rugged Rumbler']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 326; per-card values changed 329; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 193; per-card values changed 196; commanders' need lists differ False
  - source stamp: equal (1e846e79fbb6)
- CI's checks (run the way CI sees the machine): 9 suites done, 26632 tests passed (23154, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 69.3% (7,724), the land drop 0.4% (42), partly 26.5% (2,953), unread 3.8% (423), other 0.0% (0)
  - READ (nonland): 73.5% of play (7,766 of 11,142 cards)
  - PRICED (nonland): 59.4% of play (6,012 of 11,142 cards)
  - OWED (nonland): 0.1% of play (32 of 11,142 cards)
  - READ (lands): 89.0% of play (573 of 726 cards)
  - PRICED (lands): 83.0% of play (509 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 92.0% of play (5,546 of 6,832 cards)
  - limited: PRICED (nonland): 75.9% of play (4,307 of 6,832 cards)
  - limited: OWED (nonland): 0.0% of play (2 of 6,832 cards)
  - limited: READ (lands): 97.1% of play (349 of 394 cards)
  - limited: PRICED (lands): 92.7% of play (320 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 106 cards changed class (1.01% of play weight); covered +79 (0.81%), -25 (0.19%)
  - lands: 48 cards changed class (3.95% of play weight); covered +46 (3.80%), -0 (0.00%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- No figure the tuner reads for its decks moved a swap: the scoring run changed 0 of 85 decks (N234 against N232). Merged in the thirteenth stack, one gate for its seven slices and the fit lists.
