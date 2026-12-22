## Amendment, 2026-12-22: a bestowed casting, and a loss of power on their side

The first half of batch B4c of the road to 90%: two rows of `data/quick_pass.json`, both QUICK PASS.

1. **BESTOW (B4.7).** "As you cast this spell, you may choose to cast it bestowed" (CR 702.103a): a card
   with two castings. The body's own figure (its creature casting) stands as it was. The attached line now
   reads what the bestowed casting is worth ABOVE it (`boost_impact._bestowed`): on each own turn the card is
   cast, where your mana pays the bestow cost and you have a creature, the Aura's statics on your average
   creature (the attached reading's stock) and the printed body from the turn that creature leaves
   (CR 702.103f: unattached, it ceases to be bestowed and stays; its target gone as it resolves, it
   resolves as a creature, CR 702.103e and 608.3b), less the body cast that turn, never below 0.
   So the two figures together are the better casting, never both (decisions 156 and 167). Where the answer
   is 0 it is a zero answer with its own word, and it counts the unit on every board (G504 R3), beside the
   word of a keyword the line grants. That 0 is LOW: in MH3, counts only and no result read
   (`impact/last-boosts/review/bestow_all.txt`), the user's own-turn casts of Indebted Spirit are bestowed
   45% of the time (19,019 casts) and of Triton Wavebreaker 59% (5,311), both read 0 on every turn; a choice
   is not a worth, and casts with no creature to enchant are in the base. Above 0: flying, first strike,
   vigilance, double strike or plain +2/+2 given to a creature (Nimbus Naiad 1.12 beside 7.67).
   The keyword's own line is counted on the attached line it unlocks (N11).
2. **A LOSS OF POWER (B4.8).** "Target creature an opponent controls gets -2/-0" (`boost_impact.shrinks`,
   `_shrunk`): what the creature reached is worth less to ITS controller, the band step of a body's measured
   rent on their side, at each use's turn: a whole round until your next turn or under a static, half a round
   until end of turn. One creature, or every one they have.
   An Aura of the same kind whose own ability destroys its creature (`DeathLink.on_host`: Cryoshatter,
   Dwindle) reads nothing: that creature is the removal number's, a zero answer. True where the removal is a
   full kill's (Cryoshatter, Dwindle, Morgul-Knife Wound); for De-evolve (a threshold; removal 0.532) and
   Shattered Ego ({3}{U}{U}; 0.612) the shrink also works until the removal comes, so 0 is LOW there.

Still open, each with its word: a boost by the counters on the Aura or by a count (Nyxborn Hydra, Glyph
Elemental, Nighthowler), a bestow cost of more than mana (Detective's Phoenix), reconfigure, an attached lock
(Trickster's Elk); a shrink under a condition no file answers (Mindwhisker), on each attack until your next
turn (the Tamiyos, Jace), on a creature you take (Duskmourn's Domination); a static on itself by a count.

### BEFORE ANYTHING READS THIS NUMBER

- LOW: your average creature is enchanted, and not the best one; no turn is waited for so as to bestow. The
  bearer's attack on the turn of the cast is unread, as for every attached boost (CR 302.6 binds a new
  creature, not the one enchanted): half a round there would take Mogis's Warhound from 0.289 to 0.78
  (`impact/last-boosts/review/`), about three times the excess now. It waits for the slice `own-turns`.
  The boost's stock is not cut by the bearers gone on the turn of the cast. A shrink reaches their average creature,
  and not the one you would pick; the block it wins you is unread; a creature left at 0 power still reads as a
  small body; of several shrinks in one ability the best is read (Blue Dragon); "those creatures" read as one
  (Sabotage Strategist); "loses flying" beside it is unread (Fear of Falling).
- HIGH: an Aura is never destroyed by itself; any creature of theirs is there to be weakened when the trigger
  resolves, whether it would have fought or not.
- NOTHING: a granted ability with no measured column (mentor, afterlife, "can't be blocked").
- Brawl and Commander: their own turns and creatures, limited's worth carried. The mix of THEIR creatures is
  yours: the same decks.
- Excesses under 0.001 are the rents' unevenness on the first and the last turns, not a reason to bestow;
  they count the card as covered, as a 0 does.

### Merged 2026-12-22

`slice-kit census 174be97a9`, the played pool (11,868 cards): only `boosts` moves, on 16 cards a board (limited
24 cells, 8 gained, none lost; Brawl 23, 7 gained; Commander 24, 8 gained). On limited, points a seen copy:
Waker of Waves 1.96, Mouth of the Storm 1.26, Behold the Unspeakable 1.16, Beyeen Veil 0.55, Nyxborn Unicorn
0.25 to 0.54, Genestealer Locus 0.22 to 0.42, Nebelgast Intruder 0.23; Boon Satyr and Celestial Archon under
0.003. Zero answers: Candletrap, Cryoshatter, De-evolve, Indebted Spirit, Morgul-Knife Wound, Triton
Wavebreaker. The review's fix for the turn of the cast, over all 37,036 cards against the slice's first head:
17 bestow cards and no other (Nimbus Naiad 0.95 to 1.12, Mogis's Warhound 0.143 to 0.289).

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
