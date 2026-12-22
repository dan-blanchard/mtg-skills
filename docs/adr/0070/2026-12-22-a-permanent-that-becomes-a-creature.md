# A permanent that becomes a creature (batch BB, third part; QUICK PASS rows BF.1 to BF.3)

`links/animated.py` reads, by the tree's typed shape, a card of one face whose body is not the
one it prints, in front of `back_face.presence` in the registry's body row.

- FOR GOOD, for mana (BF.1): an activated ability whose cost holds mana alone (`Mana`,
  `Waterbend`), whose `GenericEffect` with no end adds the type Creature to the card (its size
  set, granted as a characteristic-defining ability, or printed, plus the +1/+1 counters the same
  ability lays); or a static that does so while the card holds counters its own ability lays for
  mana (War Balloon: three at {1}, so 3 mana). Each own turn it is what it is anyway (a crewed
  body, CR 702.122a, or nothing) plus the share of copies that have paid times what the
  creature's rents bring over that, never below 0. The paid curve is BB.1's, carried. The mana is
  its own negative figure ("waking's mana", a mana that had a use), never added.
- ON OTHERS' TURNS (BF.2): Midnight Mangler reads defender's rents, or on the turns it can be
  crewed the whole body less the crew's, where that is more.
- A COPY (BF.3): a creature of printed toughness 0 that enters as a copy of a creature reads the
  board's mix of creatures on the turn it is CAST at your average creature's rents, on the share
  of casts with one to copy ("you control": yours alone; "an opponent controls": theirs alone; else
  either side, each opponent's counted). A copy that always flies reads fliers. A copy that
  sacrifices itself (Phantasmal Image, Flesh Duplicate) reads "sacrifices itself", as a printed
  creature with that text does; one cast for X (Altered Ego) keeps a word; one that gains defender
  or sets its own size is unread.

Figures (limited / Brawl), each equal to the order's and the review's hand figures: Rangers'
Refueler 10.71 / 10.63; Rocketeer Boostbuggy 8.69 / 8.46; Invasion Submersible 5.45 / 5.24;
Ride the Shoopuf and Beorn's Hospitality 2.80 / 4.72; Haunted Screen 3.15 / 4.38; Midnight
Mangler 12.24 / 12.68; Clone 6.97 / 4.59; War Balloon 8.67 / 7.53; Malleable Impostor 7.01 / 3.61.

## BEFORE ANYTHING READS THIS NUMBER

HIGH: the paid curve was counted on double-faced cards; once awake it dies as a creature does,
while the stay used is another permanent's; BF.2's defender takes little off a large body; the creatures
a copy may choose are counted at the end of the cast turn, those cast that turn among them.
LOW: War Balloon's three {1} can be split over turns; a waterbend is charged in full; you copy the best creature there, not the average (about a
quarter low); Haunted Screen makes one of its own seven mana; a copied creature's abilities
are unread; Undercover Operative's shield counter is dropped by the parser and the body claims that
line whole. No card in the tests depends on BF.1's "never below 0" or on BF.2's crewing being
uncertain: both are untested.

Still unread: a creature for one turn that an ability makes, a cost of more than two colours,
copies of anything but a creature; see the backlog.

A copy that adds an ability nobody reads keeps its line open, whatever family counts the copy
(Progenitor Mimic, Copycrook, Pirated Copy, Evil Twin, Mocking Doppelganger, Phantasmal Image).
The census over the played pool against `f6ea323ff`: 13 cards gain a body figure (Ride the
Shoopuf, Beorn's Hospitality, Invasion Submersible and ten copies), and nothing else moves.
Rangers' Refueler, the Boostbuggy, Haunted Screen, War Balloon and Midnight Mangler are not in the
played pool. On Commander a copy of either player's creature counts each of the three opponents'.

## Merged (2026-12-22)

- The merge gate on `611817f6f` (on main `701b25ea0`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 59 cards; events on 64 cards; removal_row on 11 cards; theirs on 86 cards; yours on 93 cards; lanes on 13 cards; need pages (Commander board): 327 in order, 329 in values, 1 needs on one side only; need pages (Historic Brawl board): 194 in order, 196 in values, 1 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 59, events 64, gained 2, mana 1, removal_row 11, theirs 86, yours 93
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 12273; body 3, boost 10983, death 1, draw 14, labels (link facts under a label only) 1, leave 2, mana 3, protection 2391; loose or errored: 0
  - LINK VALUES: cards differing 8; body 3, draw 3, mana 1, removal 2; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 2331; arrivals 337 cards, 1957 cells (changed status 1, changed word 328, gained a figure 322, moved 203); boosts 1041 cards, 2936 cells (changed status 42, changed word 276, gained a figure 197, lost a figure 18, moved 793); card draw 99 cards, 290 cells (changed status 1, changed word 1, gained a figure 15, moved 83); cost changes 253 cards, 291 cells (changed word 253, moved 49); counterspells 12 cards, 24 cells (changed status 5, changed word 6, gained a figure 3); creature body 279 cards, 761 cells (changed status 241, changed word 27, gained a figure 30, moved 245); creatures taken 280 cards, 927 cells (changed word 155, gained a figure 126); effect events 67 cards, 197 cells (changed word 4, gained a figure 52, lost a figure 1, moved 12); flash ambush 7 cards, 37 cells (changed word 1, gained a figure 1, moved 6); graveyard 1 cards, 3 cells (changed status 1, moved 1); life 42 cards, 124 cells (changed word 2, gained a figure 2, moved 40); locks 1 cards, 3 cells (moved 1); mana 35 cards, 65 cells (changed status 11, changed word 22, gained a figure 2, lost a figure 1, moved 14); mill 4 cards, 9 cells (changed status 4, changed word 1, moved 3); protection 235 cards, 2218 cells (changed status 15, changed word 203, gained a figure 191, moved 28); removal 118 cards, 1035 cells (changed status 21, changed word 5, gained a figure 2, lost a figure 2, moved 116); second cast 34 cards, 146 cells (changed word 4, gained a figure 6, moved 29); taps 10 cards, 46 cells (changed word 3, moved 10); tokens 59 cards, 166 cells (gained a figure 3, moved 56); cards whose readout raised: base 4, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 13 ['Ballroom Brawlers', 'Botanical Brawler', 'Conduit of Storms // Conduit of Emrakul', 'Genku, Future Shaper', 'Glimpse the Impossible', 'Invasion of New Capenna // Holy Frazzle-Cannon', "Lord Skitter's Blessing", 'Outlaw Stitcher', 'Repulsive Mutation', 'Requiem Monolith', 'Smoky Lounge // Misty Salon', 'Squee, Dubious Monarch', 'Volshe Tideturner']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 1; pages changed in order 327; per-card values changed 329; commanders' need lists differ True
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 1; pages changed in order 194; per-card values changed 196; commanders' need lists differ True
  - source stamp: equal (e6050d9127ee)
- CI's checks (run the way CI sees the machine): 9 suites done, 24497 tests passed (21019, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 70.6% (7,865), the land drop 0.3% (37), partly 25.5% (2,839), unread 3.6% (401), other 0.0% (0)
  - nonland, play-weighted: covered 73.0%, the land drop 1.8%, partly 22.4%, unread 2.9%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 72.0% (523), partly 23.4% (170), unread 3.2% (23), other 0.0% (0)
  - READ (nonland): 74.8% of play (7,902 of 11,142 cards)
  - PRICED (nonland): 63.0% of play (6,397 of 11,142 cards)
  - OWED (nonland): 0.5% of play (110 of 11,142 cards)
  - READ (lands): 87.9% of play (533 of 726 cards)
  - PRICED (lands): 83.5% of play (480 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 91.0% of play (5,534 of 6,832 cards)
  - limited: PRICED (nonland): 77.6% of play (4,471 of 6,832 cards)
  - limited: OWED (nonland): 1.7% of play (102 of 6,832 cards)
  - limited: READ (lands): 92.3% of play (315 of 394 cards)
  - limited: PRICED (lands): 86.8% of play (292 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 220 cards changed class (2.04% of play weight); covered +195 (1.56%), -17 (0.44%)
  - lands: 1 cards changed class (0.28% of play weight); covered +1 (0.28%), -0 (0.00%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- Gated as one stack of ten slices (seven learned groups, B8d, B4c, cards cast for less, bodies-3, saves-2, creatures put into play, creatures taken, kicker's first part, reworded clauses, the second sweep): the figures above are the stack's. A separate check compared every figure of the played pool with the slice it came from: the stack is the sum of its slices, but for three cards two of them read together (Chord of Calling and Web of Life and Destiny by convoke, Keldon Overseer by its kicker). SCORED, N223 against N222: 5 of 95 decks change: Blasphemous Act is cast earlier now, so four decks need less removal added; Conqueror's Pledge makes fewer tokens (kicker) and leaves one. In one of them (LivingEnergy) the old matching gives up two energy cards of its guide in the reshuffle.
