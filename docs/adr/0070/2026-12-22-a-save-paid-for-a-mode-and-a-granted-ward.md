### A save paid for, a mode, a group and a granted ward (batch B9, second half, first part)

### Merged (2026-12-22)

Census of the fix round against the branch before it, played pool: limited protection gains 9 (Fog Bank, Diamond
Weapon, Crystal Barricade, Tajic, Frodo, the Lion, Bear, Hyena and Snake Umbras), loses the 7 group saves of part of
your creatures, and moves Earth Kingdom Protectors (0.996 to 0.905); Wintermoor Commander barely. Boosts move on 21
cards by the kind cap alone (Yoshimaru 0.172 to 0.157; Mirkwood Spider UP, 0.116 to 0.121). Brawl: protection alone.
No other family. KNOWN FAULT: Frodo, Determined Hero (2.853) is HIGH: phase drops "During your turn".

The first half read a save an ability brings where it asks mana alone, an instant that saves one creature, and
a ward printed on the card. Five words are read now, each by the reading its free or single sister already has.
All QUICK PASS, points of win chance, rows B9.7 to B9.11 of `data/quick_pass.json`.

- **A save that gives something up (B9.7).** Row B9.2's reading (half a round, on the opponent's turn, at the
  share of the mana there), on the turns there is something to give: another creature by the board's spread
  (`Board.untapped_others`), a card at the board's one condition value, a land or the source itself always. A
  source that gives ITSELF up (`ProtectionLink.gives_itself`: Selfless Spirit) saves once: each turn is read on
  the copies that have not used it, and it is never among the creatures saved. WHAT IS GIVEN UP is its own
  family's cost (creatures of yours, cards given up) and is never taken off here; "yours, kept by a save" beside
  the points says how many uses the figure stands for. Such a save never reads more than the same one free. HIGH where
  the cost names a token or a Food (Prosperity Tycoon, Wicked Wolf, Gyome), read as "another creature"; LOW for a
  free save of the card ITSELF (Yahenni, Undying Partisan) on the round it arrives, which reads nothing (no mana went
  anywhere: the slice `own-turns`); a free save of another creature (Sylvan Safekeeper) reads that round.
- **A mode (B9.8).** The instant that has the mode alone, at its full number (CR 700.2a; decision 122: an option
  is never divided). Two options of one choice are never added: the larger counts (Restoration Magic).
- **A save of all your creatures (B9.9)** reads the one-creature instant's figure, as a pump of all reads one.
  HIGH for Everybody Lives! (the opponents' creatures are saved too). A save of PART of your creatures (a group
  narrowed on its boost link: Inspiring Call, Mutational Advantage, Silkguard, Smuggler's Surprise, And They Shall
  Know No Fear; a save from a quality alone: Veil of Summer; a save of no creature: Skyshroud Blessing) stays unread.
- **An adventure's or an omen's instant (B9.10)** (CR 716.3, 721.3) reads the one-creature instant's figure at
  the casts of its card.
- **A granted mana ward (B9.11).** The grants' reading at the printed ward's share of aimed casts lost
  (`data/ward_share.json`), carried by decision 13 as a marked reading. An Aura on an artifact stays unread.
- A pick narrowed to a KIND a file counts (`boost_impact.pick_kind`: Rattlechains, Earth Kingdom Protectors) is
  read by rows B9.1 to B9.3 and B9.7 at the chance one is there. That chance is never above the chance of that many
  creatures of any kind on the turn (G503), in every family that reads a counted kind (limited).
- **Hexproof on you, from a static** (CR 702.11c) is a LEARNED line (kind `your-hexproof`, group "Limits the
  opponent"): no play data counts what is aimed at a player.

### The second part: a shield, an armor

Read by the lasting keyword's own readings (slices P1 and P2), stated or measured as those are:

- **All damage, or all combat damage, prevented to the card itself** (CR 615.1; Fog Bank, Diamond Weapon): a
  `prevent_damage` link on `self` from a static replacement with nothing named beside it
  (`protection.whole_shield`), stopping what it prevents. By hand on limited and Brawl: Fog Bank 1.663 / 1.498,
  Diamond Weapon 1.281 / 0.704.
- **All noncombat damage prevented to your OTHER creatures** (Crystal Barricade): the grants' group reading on the
  aimed and sweep damage causes.
- **Umbra armor on an Aura's creature** (CR 702.89a; Lion Umbra): the Aura's grant, spent by the first destruction
  it stops. The bearer is the board's average creature, though Lion Umbra asks a modified one (HIGH), as the boost
  number reads it. LOW: an Aura is read as lost, not held, when no creature is out (Lion Umbra 2.50 to 2.12 on
  limited, before the share of grants delivered). A second hand agrees on both Umbras it worked, Crystal Barricade,
  Tajic and the Safekeeper (within 2%).

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a save whose use costs more than it keeps is counted like any other; a land given up a turn (Sylvan
  Safekeeper); a mode's and an adventure's save, read as if every cast took it; the chance of "another Ally" (capped at any
  other creature's, still over the counted chance of a second Ally: the slice `own-kinds`); a granted ward's opponents pay as they would a printed one.
- LOW: a group's save (a sweep or a combat takes more than one); an artifact or a token serves as what is given
  up; the own turn of every held save; an activation that asks no mana, on your own turn.
- THE COST'S PACE: the removal number counts the creatures such an ability gives up at a sacrifice outlet's own
  pace (Vanguard of the Rose 0.863 a seen copy), where the save it is read for needs 0.08 (its "kept by a
  save"). A reader that sets the cost against the points must take the second.
- NOTHING: a save paid in life or by a card of a kind (Adanto Vanguard, Soul of Windgrace), or by tapping another
  creature; protection or hexproof from a quality; armor under a condition the tree does not type (Dog Umbra:
  armor for yours, a lock for theirs, two options of one card); other shields on a bearer; a save on a back
  creature (Cecil, Venat, Yiazmat, Belligerent Regisaur: a front that is no creature has no stay for the save to
  lengthen, so the hazard and its start want a ruling); a pick among ATTACKING creatures (Old Hob, Ulrich's Kindred); a conditional mode (Efflorescence); shroud or protection for you.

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
