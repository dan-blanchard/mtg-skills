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

### The fix round, counted

The fix round against the reviewed head (census over the whole card pool): card draw moved on about 53 cards a board, 23 of
them to no number (a kind no share says, or a counted number of cards), and Explore the Vastlands, which phase types as keeping
none, stays certain. Second cast 1 card (For the Ancestors, its draw now unsized); the events family no number reads loses one
entry (Dihada, Binder of Wills, whose line is now open on its draw). READ, limited's cards and play: 88.06 to
88.04 (Brawl's board 87.51 to 87.49; by Brawl's play 73.15 to 73.12), five cards opening (Doomskar Warrior, Invasion of
Ravnica, Radagast the Brown, Rip, You Meet in a Tavern) and none closing.

## Merged (2026-12-22)

- The merge gate on `691254331` (on main `d2e17d77f`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 70 cards; events on 183 cards; removal_row on 31 cards; theirs on 236 cards; wipe_row on 4 cards; yours on 280 cards; label booleans on 9 cards; lanes on 16 cards; need pages (Commander board): 318 in order, 319 in values, 0 needs on one side only; need pages (Historic Brawl board): 188 in order, 190 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 70, events 183, gained 677, mana 15, removal_row 31, theirs 236, wipe_row 4, yours 280
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 23762; body 52, boost 11039, death 6267, draw 8103, labels 9, labels (link facts under a label only) 1257, leave 9807, mana 50, protection 1; loose or errored: 0
  - LINK VALUES: cards differing 905; body 62, draw 708, mana 15, removal 181; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 4458; arrivals 126 cards, 852 cells (changed word 87, gained a figure 92, lost a figure 18, moved 78); bodies made (no token) 181 cards, 435 cells (changed word 12, gained a figure 52, moved 124); boosts 299 cards, 1133 cells (changed status 20, changed word 193, gained a figure 110, lost a figure 2, moved 124); card draw 728 cards, 2171 cells (changed status 148, changed word 33, gained a figure 19, lost a figure 36, moved 670); cost changes 32 cards, 44 cells (changed word 31, gained a figure 7, moved 1); counterspells 5 cards, 0 cells (changed status 4, changed word 1); creature body 109 cards, 290 cells (changed status 36, changed word 49, gained a figure 48, lost a figure 1, moved 45); creature tokens' bodies 2874 cards, 8373 cells (changed word 117, gained a figure 2761); creatures taken 6 cards, 48 cells (moved 6); effect events 123 cards, 378 cells (changed word 3, gained a figure 71, lost a figure 4, moved 48); graveyard 8 cards, 33 cells (changed status 2, moved 7); life 79 cards, 266 cells (gained a figure 5, lost a figure 11, moved 68); locks 1 cards, 9 cells (changed word 1, lost a figure 1); mana 22 cards, 104 cells (changed status 5, changed word 2, lost a figure 1, moved 19); mill 14 cards, 49 cells (changed status 2, changed word 1, gained a figure 1, lost a figure 2, moved 11); protection 17 cards, 93 cells (changed word 7, gained a figure 4, moved 9); removal 377 cards, 2297 cells (changed status 21, changed word 82, gained a figure 50, lost a figure 10, moved 261); second cast 92 cards, 305 cells (changed word 3, gained a figure 71, lost a figure 1, moved 21); taps 7 cards, 30 cells (changed word 1, gained a figure 1, lost a figure 1, moved 5); tokens 70 cards, 209 cells (gained a figure 2, lost a figure 2, moved 66); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 16 ['Arwen, Mortal Queen', 'Enchantmentize', 'Fall of Cair Andros', 'Fear of Abduction', 'Galvanic Discharge', 'Harnessed Lightning', 'Imprisoned in the Moon', 'In Too Deep', 'Iron Fist, Living Weapon', 'Minimus Containment', 'Ms. Marvel, Kamala Khan', 'One with the Stars', "Outlaws' Merriment", 'Song of the Dryads', 'Sugar Coat', 'Tom, Bert, and William']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 318; per-card values changed 319; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 188; per-card values changed 190; commanders' need lists differ False
  - source stamp: equal (45895aeb3971)
- CI's checks (run the way CI sees the machine): 9 suites done, 25417 tests passed (21939, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 69.1% (7,700), the land drop 0.4% (41), partly 27.0% (3,007), unread 3.5% (394), other 0.0% (0)
  - READ (nonland): 72.6% of play (7,741 of 11,142 cards)
  - PRICED (nonland): 59.4% of play (6,071 of 11,142 cards)
  - OWED (nonland): 0.1% of play (39 of 11,142 cards)
  - READ (lands): 87.1% of play (516 of 726 cards)
  - PRICED (lands): 81.2% of play (456 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 92.1% of play (5,545 of 6,832 cards)
  - limited: PRICED (nonland): 77.1% of play (4,375 of 6,832 cards)
  - limited: OWED (nonland): 0.1% of play (11 of 6,832 cards)
  - limited: READ (lands): 89.6% of play (307 of 394 cards)
  - limited: PRICED (lands): 84.1% of play (283 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 254 cards changed class (2.64% of play weight); covered +190 (1.77%), -59 (0.83%)
  - lands: 4 cards changed class (1.21% of play weight); covered +3 (1.15%), -1 (0.06%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
- Merged as one of the eleven slices of the ninth stack: the gate's figures are the whole stack's. The stack's scoring run is told in "removals that end, and returns that need a card".
