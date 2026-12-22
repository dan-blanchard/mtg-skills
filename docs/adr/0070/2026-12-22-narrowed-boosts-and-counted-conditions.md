# Narrowed boosts and counted conditions (batch B8d)

### The slice alone, before the stack

Played pool against the base (`slice-kit census`): only `boosts` moves; on each board 81 cards, 72 cells gained, 8 lost. On limited 77 change value: 55 up (48 from nothing), 16 down, 6 to nothing (Case of the Shattered Pact 3.79, Overclocked Electromancer 3.78, Aetherstorm Roc 1.01, Conduit Goblin 0.33, Eddytrail Hawk and Riddle Gate Gargoyle 0.13). Largest up: Blade Historian and Raphael, the Nightwatcher 3.97, Berserkers' Onslaught 3.82, Bow of Nylea 1.16 to 3.81, Gruul War Chant 2.80, Ferocity of the Wilds 2.49.

Every reading is QUICK PASS and reuses the un-narrowed boost's own reading.

- B8.5: a static on ATTACKING creatures: the same static on those creatures at all times, times the board's attack share (ruling G256).
- B8.6: a spell or trigger that changes EACH attacking creature: the counted attackers of a turn on which any attacks (`turn_counts.json`).
- B8.7: ONE attacking creature picked: on an attack trigger it is there (G256). Mentor (CR 702.134a, "power less than this creature's power"): the chance that one of the counted attackers beside it is that small. "Another" attacking creature: the chance that a second creature attacks. At any other time, the attack share.
- B8.8: one creature picked in a state no file counts (modified, with a +1/+1 counter): any creature, at the one condition value.
- B8.9: "as long as this creature entered this turn, creatures you control have haste": its own arrival attack.
- B8.2 also reads "if it's a Bear" and "instead if it's a Mount" on the target as a pick of one of the kind (only a creature the ability targets, not the one that entered); the "instead" arm is no longer weighed a second time.
- B8.1 also reads "attacks while you control", "a Goblin or Orc", and what happened THIS TURN (a kind entered, you gained life): the mean of your own turn's counted share and the opponent's turn's (a boost on an attack, and haste, ask your own turn's share alone). A haste under a counted condition reads the chance on its arrival turn.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: B8.6 for a spell (held for an attack); B8.7's lesser power (small creatures attack less often than they enter); this turn's events (read as if they came first); a unit that gives one colour more reads it on all (Tori D'Avenant); Inti's discard, read as paid at 0.7 with the card not charged here; Landroval's two attackers, read at 0.7 where the count is 0.31 to 0.46; Fervent Champion's another Knight.
- LOW: B8.5 for a keyword that works on the attack alone, and for tokens the card itself makes attack; B8.9 for the creatures beside it; a life-gain or typed deck beyond the average (fit); a base counter beside its "instead" arm (the better of the two, not their mix); A Killer Among Us (it makes its own tokens; Brawl reads 0); Wilderland Scrounger (its first counter meets its own condition).
- NOTHING: a triggered boost that asks energy for each use (Guide of Souls and eight others: what the card's own energy pays for is a count of its own, later); a suspected creature (an average deck has none); a solved Case's ability (Case of the Trampled Garden: phase's tree drops "Solved" from the trigger; its enters counters are still read); "with a +1/+1 counter" where the card places none by a boost of its own (Badgermole's land, Amass's Army), a chosen type or colour, face-down, tapped or enchanted creatures, "if you don't" counters, seven cards in a graveyard, an enduring story.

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
