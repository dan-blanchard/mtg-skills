## Cards for later (slice cards-later, 2026-12-22)

**1. A look that names a kind finds it as often as it is there** (row LK.1, `draw_impact.cards_kept`; the ruling G576).
"Look at the top four cards of your library. You may reveal an artifact card from among them and put it into your hand"
(Ingenious Smith; CR 701.20e) was read as found, always: 0.83 cards a copy. It now reads the chance a milled take reads
(row MT.1): `1 - (1 - s) ** n`, 0.18 cards. Where it may keep several ("up to two", "any number") it reads as many as are
there, the sum over j of the chance of j or more. A look that keeps ANY card (Impulse) is certain, as it was.

`DrawLink.takes` holds the filter's arms, the words of one arm asked together: bare core types are one arm and bare subtypes
another, so a card of two is counted once. s is the arms' shares added: a core type and a mana value by the average deck
(`card_kinds.json`, the stated land share), a bound on the power by the share of a deck's creature CARDS inside it
(0.57 for power 2 or less, 0.80 for 3; on a board it is 0.68 and 0.86 on turn 5), a two-faced card by its front face's
power (CR 712.6a; the tidy `power` is empty on one, so it is read from `arena_power`: the review's count of .549 and .771 had
dropped these 2.6% of creature copies), and a SUBTYPE by the decks of the sets that
play it: a new count, `data/kinds_in_decks.json` (`impact/cards-later/kinds_in_decks.py`, then `fix/powers_lands.py`: the powers, and a basic land type's share over
every land that has the type, so that "a Plains card" finds a dual; decks
only, no result read). A mana value beside a subtype cuts its spells, never its lands (CR 202.3a). `kinds_held` and `kinds_beside` count permanents on a
board and hold no Lesson, Spacecraft or Saga, so they do not answer for a deck. Plain means over the 25 sets reproduce
`card_kinds.json` (Human 0.1646 for 0.1644). A milled take reads the same arms: a subtype alone is no longer unsized.

"Any number" counts the cards seen beside those kept, as every look does (Marina Vendrell: seven seen, 0.20 to 1.37). A card a
second instruction moves to the hand reads the look's kind (`draws._of_a_dig`: Whiskervale Forerunner, Break Out, Knight-Errant
of Eos, Zimone's Experiment). A look at as many cards as you have lands (Seismic Sense) is weighed over the lands you have by
turn (`turn_counts.json`, `having.lands_out`). A kind no share says (a colour, "historic", "colorless", a chosen type alone; a
kind phase loses: You Meet in a Tavern) has no number and the line opens (`draw_impact.LOOKED_KIND`; a counted number of cards
other than your lands, `LOOKED_X`).

**2. "If you didn't put a card into your hand this way, draw a card"** (Adventure Awaits, Inscribed Tablet) is drawn as often
as the look missed (`outcomes.combine`'s `found` is a chance): together always one card, as before.

**3. A card the same line sets aside for you to play** is a card gained (the ruling G572; CR 601.3 lets a player cast what
an effect allows): one card exiled from your graveyard (Practiced Scrollsmith), at the stated share played in its time
(this turn 0.5, by your next turn's end 0.75: `general_inputs.json`) times the chance the graveyard holds a card of the kind
it names (`graveyard_counts.json`: any, creature, permanent, noncreature and nonland, else instant or sorcery); the
cards just milled (Tablet of Discovery, Ark of Hunger; CR 701.17c) at the same shares.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a term nothing reads beside one that is read ("a creature card of the chosen type": Icon of Ancestry; Knight-Errant of
  Eos's mana value X) is dropped; two arms' overlap is added (an artifact land); a sorcery exiled from the graveyard reads the
  stock share though it also has to be paid for that turn.
- LOW: a deck built round artifacts, enchantments or a type holds more of them (fit's: decision 77); an arm phase drops
  from a choice is not read ("or double-faced card": Overgrown Pest; "or a card with {X} in its mana cost": Paradox Surveyor); "Equipment, instant, or sorcery" (Thor, God of Thunder) reads the instants and sorceries; the cards seen beside a look that misses are one more;
  "a creature card and/or a land card" keeps one where two may be kept (In the Presence of Ages).
- CARRIED: every share is limited's; Brawl and Commander read it as it is.
- BESIDE ITS SISTERS: the cards a look puts back stay counted as filtered (a quarter of a card each), so Ingenious Smith's
  0.80 is 0.18 found and 0.62 seen.
- NOTHING: "any number" of a kind with an unread term (Glacial Revelation), a
  static permission over your graveyard, airbend, an opponent's graveyard.

### Merged (2026-12-22)

The fix round against the reviewed head (census over the whole card pool): card draw moved on about 53 cards a board, 23 of
them to no number (a kind no share says, or a counted number of cards), and Explore the Vastlands, which phase types as keeping
none, stays certain. Second cast 1 card (For the Ancestors, its draw now unsized); the events family no number reads loses one
entry (Dihada, Binder of Wills, whose line is now open on its draw). READ, limited's cards and play: 88.06 to
88.04 (Brawl's board 87.51 to 87.49; by Brawl's play 73.15 to 73.12), five cards opening (Doomskar Warrior, Invasion of
Ravnica, Radagast the Brown, Rip, You Meet in a Tavern) and none closing.
