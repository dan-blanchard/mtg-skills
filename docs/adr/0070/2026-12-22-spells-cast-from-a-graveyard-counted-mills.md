## Amendment, 2026-12-22: spells cast from a graveyard, counted mills

Batch CT's second part, first half (rulings G511, G519). Four kinds of line get a reading; all are QUICK PASS or counted elsewhere.

### The readings

- **A spell cast from a graveyard** (row CG.1: Quistis Trepe, Vohar, Daring Waverider, Seifer Almasy). An instant or sorcery card its ability casts from a graveyard is a card gained, as Archaeomancer's return is, at the stated share of a card outside the hand that is played in time: 0.5 for this turn or as the ability resolves, 0.75 cast free (`general_inputs.json`). Cast from a graveyard, a card is still cast (CR 601.2a puts it on the stack "from where it is"). Creature cards, permanent cards and casts from a hand are not this kind and stay open. The use is read times the chance, by own turn, that the graveyard the card's typed filter names holds an instant or sorcery as the turn starts: "your graveyard" yours alone, "a graveyard" any (yours and each opponent's, by the board's count of opponents); `data/graveyard_counts.json`'s means, read as Poisson's (stated; G543, G545). Limited / Brawl: Quistis Trepe 0.216 / 0.143, Daring Waverider 0.287 / 0.189. The reviewer's hand figures (0.228 / 0.150, 0.302 / 0.198) left out the 0.95 delivered share, which stays, as on every such read; Quistis's by hand reads any graveyard. A return to hand (Archaeomancer) reads no such chance yet: a scored slice's.
- **A back that is no creature** (Jace, Vryn's Prodigy's -3): no figure, with a word, since no turning of such a card is counted (G527); the front's loot keeps its 0.188.
- **The mana a free one saves** (row CG.2): the same casts times the mean mana value of the instants and sorceries at or under the bound (limited's composition, carried). Information beside the cards, never added.
- **A counted mill** (row CM.1; CR 701.17a): the count on the turn it is used: the creature itself where it has the keyword counted (Coral Colony), its printed power (Veteran Ice Climber), your lands (Lasyd Prowler), the named player's graveyard (Riverchurn Monument). A count nobody carries (Master Pakku's Lessons, a life total, life gained) stays unsized.
- **Two lines the removal number carries.** N23: "When this leaves the battlefield, return the exiled card" (Journey to Nowhere, Fiend Hunter), read only where the exile's own link says it ends when the card leaves: the one-line form's reading (Banisher Priest; CR 610.3). N24: what an Aura leaves on a permanent it ends as a creature (Minimus Containment), read only where the removal number counts that permanent gone.

### The census

Against `39d291a53` over the played pool, limited: arrivals (16 cards: the returns, and 37
cells that change a word), card draw (15 cards), mill (3), two lock words, a mana word and a
removal word. No removal or token figure moves. READ 91.4% to 91.6% (rows of limited's pool;
a gate's dump is the merge's figure). Against the head the review read (`c50aded54`) the
review's fixes move, and nothing else: Gravecrawler and Oathsworn Vampire (their counted
conditions) and Tenacious Underdog (one turn's body) in arrivals; Arcane Heist, Chandra,
Daring Waverider, Diviner of Mist, Dreadhorde Arcanist, Emet-Selch, Finale of Promise, Halo
Forager, Impulsivity, Mavinda, Quistis Trepe, Sword of Once and Future, The Dawning Archaic,
Torrential Gearhulk and Vohar (the graveyard's chance; no mana figure under an unsaid bound
on Arcanist, Finale and Forager) and Jace (no -3) in card draw. None of these figures is read
by the tuner.

### The second half: a creature cast from your own graveyard

A creature's own "you may cast this card from your graveyard" (CR 601.2) is a return of
itself at the counted "paid" share (`data/returns.json`): the mana value, or its blitz cost;
a stated condition a file counts (`having`: a Zombie, life gained this turn) is read from it on the turns it holds (Gravecrawler 0.051, Oathsworn Vampire 0.074), and one no file counts delivers the board's condition value. Cards discarded and life paid are
parts of their own; a permanent sacrificed is a word. An extra cost of exiled cards or removed
counters, a bestow cast and a cast from exile are no return. Tenacious Underdog's blitzed body is one turn's (CR 702.152a): still HIGH (that
rent includes blocking), LOW for the card it draws and for its repeats. A free cast under a bound no number says (X, a power) saves no mana figure. A card found by name and an opponent's discard of
Loxodon Smiter carry a word for what nobody counts.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a graveyard with no instant or sorcery in it is unread on the return to hand; the printed bound on a cast's mana value (Waverider's 4) and a permission for an instant alone are unread; Minimus Containment leaves them a Treasure nobody counts, and the removal reads any nonland permanent as a creature.
- LOW: Coral Colony counts itself alone; a raised power and the card's own earlier mills are unread; the dearest spell under a bound is chosen, not the mean one.
- NOTHING: Princess Takes Flight, Fear of Abduction, Kitesail Larcenist, Zul Ashur, Tinybones, a card that casts itself.

## Merged (2026-12-22)

- The merge gate on `ae99d60f1` (on main `65339d781`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 10 cards; events on 30 cards; removal_row on 2 cards; theirs on 38 cards; yours on 135 cards; lanes on 9 cards; need pages (Commander board): 497 in order, 499 in values, 0 needs on one side only; need pages (Historic Brawl board): 339 in order, 341 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 10, events 30, gained 47, removal_row 2, theirs 38, yours 135
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 23679; body 29, boost 10982, death 6265, draw 8049, labels (link facts under a label only) 1257, leave 9899, mana 6; loose or errored: 0
  - LINK VALUES: cards differing 134; body 10, draw 50, removal 74; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1481; arrivals 60 cards, 195 cells (changed word 39, gained a figure 18, lost a figure 2, moved 3); bodies made (no token) 2 cards, 3 cells (changed word 1, gained a figure 1); boosts 554 cards, 1720 cells (changed status 13, changed word 216, gained a figure 170, lost a figure 2, moved 358); card draw 79 cards, 268 cells (changed status 2, changed word 12, gained a figure 30, lost a figure 9, moved 37); cost changes 30 cards, 176 cells (changed word 30, gained a figure 21, moved 9); counterspells 6 cards, 31 cells (changed status 6, changed word 1, moved 6); creature body 17 cards, 37 cells (changed status 17, moved 14); effect events 20 cards, 63 cells (changed word 1, gained a figure 1, lost a figure 19); flash ambush 1 cards, 2 cells (moved 1); graveyard 5 cards, 15 cells (changed status 3, changed word 1, lost a figure 2, moved 3); life 29 cards, 90 cells (changed word 5, gained a figure 3, lost a figure 8, moved 18); locks 4 cards, 2 cells (changed word 3, moved 1); mana 5 cards, 18 cells (changed status 2, changed word 1, moved 3); mill 141 cards, 252 cells (changed status 2, changed word 8, gained a figure 7, moved 134); protection 36 cards, 222 cells (changed word 1, gained a figure 1, moved 35); removal 580 cards, 2447 cells (changed status 8, changed word 128, gained a figure 464, lost a figure 121, moved 133); second cast 16 cards, 47 cells (changed word 2, gained a figure 2, moved 14); taps 5 cards, 16 cells (changed status 1, changed word 2, moved 4); tokens 10 cards, 30 cells (changed word 2, gained a figure 1, lost a figure 6, moved 3); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 9 ['Bounding Felidar', 'Crashing Wave', 'Dark Salvation', 'Hide in Plain Sight', 'Hollow Marauder', 'Invasion of Regatha // Disciples of the Inferno', 'Meathook Massacre II', 'Soul of Emancipation', 'Starving Revenant']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 497; per-card values changed 499; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 339; per-card values changed 341; commanders' need lists differ False
  - source stamp: equal (06b295015809)
- CI's checks (run the way CI sees the machine): 9 suites done, 24848 tests passed (21370, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 71.4% (7,959), the land drop 0.4% (40), partly 24.6% (2,739), unread 3.6% (403), other 0.0% (1)
  - nonland, play-weighted: covered 73.4%, the land drop 1.9%, partly 21.9%, unread 2.8%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 72.0% (523), partly 23.4% (170), unread 3.2% (23), other 0.0% (0)
  - READ (nonland): 75.3% of play (7,999 of 11,142 cards)
  - PRICED (nonland): 63.4% of play (6,470 of 11,142 cards)
  - OWED (nonland): 0.4% of play (94 of 11,142 cards)
  - READ (lands): 87.9% of play (533 of 726 cards)
  - PRICED (lands): 83.5% of play (478 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 92.4% of play (5,623 of 6,832 cards)
  - limited: PRICED (nonland): 79.1% of play (4,560 of 6,832 cards)
  - limited: OWED (nonland): 0.8% of play (63 of 6,832 cards)
  - limited: READ (lands): 92.3% of play (315 of 394 cards)
  - limited: PRICED (lands): 86.8% of play (292 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 115 cards changed class (0.66% of play weight); covered +85 (0.48%), -24 (0.16%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- Merged with six others as the seventh stack; the scored run N225 against N224 changed no swap on the 95 decks.
