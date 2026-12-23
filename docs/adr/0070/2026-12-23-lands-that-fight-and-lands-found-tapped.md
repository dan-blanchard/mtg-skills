## Amendment, 2026-12-23: lands that fight, and lands found tapped

The first part of the lands' slice of the road to an honest 95% (the owner's decision 227). Lands first, by land play. Three quick-pass rows, one learned kind, one answer row, and two repairs of where a link stands.

### The facts

- A LAND THAT FIGHTS FOR A TURN (Restless Cottage, Den of the Bugbear, Creeping Tar Pit: 64 noncreature cards of limited's pool hold an animation, nearly all lands). `bodies._animates_itself`: a land's own activated ability that makes that land a creature of a printed size until end of turn is a `MadeBodyLink` of kind `ANIMATED` with `itself`. It is a creature that turn (CR 613.4b sets its size) and it taps as it attacks (CR 508.1f), so the number asks the land's own mana beside the ability's. Row R6.3: half a round of its band's rent a use, as row BC.2.
- THE TOKEN ITS ATTACK MAKES (`MadeBodyLink.brings`, Den of the Bugbear): a body of its printed size from the turn of the use, on the same half. No removal, token or death number reads it.
- A LAND FOUND TAPPED THAT THE SAME USE UNTAPS (Fabled Passage, Elven Passage): it had no price and its untap stood as an event. `ManaLink.untaps_with` and `mana.UNTAPS_WORD`: the price of a land found tapped (Evolving Wilds) on the turns it stays tapped. Four lands or more read the counted lands by turn (row R6.1); anything else the one condition value (row R6.2). The mana family folds the untap, so the event is gone.
- THE CARD SHOWN FOR A LAND (Fortified Village, Temple of the Dragon Queen: 2.6% of land play). The measured price of the reveal lands (`tapped_land_price.json`, `conditional_as_played.reveal`) already holds how often a card is shown; the `answers` table now says so (`RevealFromHand`, by the mana family's link of that verb).
- WHICH {T} ABILITY A LINK STANDS ON (`families._mana_units`). Every {T} ability of a face shares one key. A Treasure stood on "{T}: Add {R}" (Mines of Moria, Fountainport) and a land type's own mana on an ability whose cost only names mana (The Lonely Mountain, Mistveil Plains). A link goes first to the unit that makes that token or that effect.
- A COMBAT KEYWORD ON A LAND NOTHING OF ITS OWN MAKES A CREATURE (Rumble Arena's vigilance; Secret Tunnel's "can't be blocked"): learned, kind N26 of the group "Gives you extra effects", by the turns it is out. Creatures attack and block (CR 508.1a, 509.1a), so it waits for another card.

### Left out

An X size (Lair of the Hydra), a boost the animated land carries or gives (Great Hall of the Biblioplex, Lavaclaw Reaches, Wandering Fumarole, Raging Ravine, Restless Prairie, Restless Ridgeline, Restless Vinestalk), a printed keyword granted beside "all creature types" (Soulstone Sanctuary), a land's own extra mana. The lands whose token has a static of its own, not read. Hostile Desert's land card is now asked at the counted share (row R6.4), its count at the end of the turn.

### BEFORE ANYTHING READS THIS NUMBER

- Reads HIGH: a land that fights is read used as often as the shared machinery expects, though a spell often wants the same mana; its loss in a fight is not charged; an activation condition is read at the one condition value (Cavernous Maw's three Caves: as much as a 4/4 without one); a 1/1 flier reads the average small flier's rent. A land does not attack on the turn it arrives (CR 302.6, 508.1a).
- Reads LOW: ward, hexproof and menace while it fights; that a sorcery does not answer it; lifelink, deathtouch, first and double strike, trample, "can't be blocked" and infect while it fights; one with vigilance keeps its own mana (charged all the same); the price of Temple of the Dragon Queen (its condition was met less often than the basic-type lands', 18% against 50%, provisional, one set each); Fabled Passage's untap (the lands counted are over all own turns, and one a land is played on holds more).
- Reads nothing: the lands left out above. The learned kind N26 has no worth until the refit. On Brawl and Commander the rents and the lands by turn are limited's, carried.

### The slice's own census

Played cards that move, limited / Brawl: bodies made (no token) 28 / 28 (all lands; Crawling Barrens' word alone), mana 2 / 2 (Fabled Passage, Elven Passage), effect events 1 / 1 (Theorist's Sanctum, a link moved to its own ability), silent lines 20 / 20 (18 lines answered, one new each on Lavaclaw Reaches and Raging Ravine, whose lines were unread before).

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
