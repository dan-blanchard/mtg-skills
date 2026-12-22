## Amendment, 2026-12-22: a card cast for less comes down earlier

Slice W-B of the ways to cast (the owner's decision 167; the coordinator's G442 (3), G465, G472,
G475). A card whose own cost a count cuts was read at its printed mana value. On each own turn it is
now a card of the mana it asks for THAT turn, cast as often as a card of that mana value is then.

### The rule (`links/ways.py`)
`h(t) = sum of P(k | t) x max(h_(p - k)(t), h_p(t))`, `h_m(t)` the chance that a copy of mana value
`m` not cast yet is cast on `t` (the board's arrival rows). One way a card, so nothing is split: every
family is read on a board whose arrival is the card's own (`AsCast`), set once by `as_cast` in the
registry's row and readout, in `impact.impact`, `impact.bodies`, `cost_impact.mana_saved`,
`learned.learned_lines` and `plan_value`'s own copy. The flash ambush and trick numbers scale limited's
events by the card's casts over its printed ones.

A second cast's tricks scale by the second cast's own casts, on limited as on Brawl: it comes later
and less often. That moves 24 flashback and rebound cards with no cut of their own down on limited
(Bulk Up's creatures kept .2014 to .1709).

| what counts | rule | what it pays |
|---|---|---|
| convoke: your creatures | CR 702.51a | generic, and a coloured mana by a creature of its colour: no floor |
| delve: your graveyard's cards | CR 702.66a | generic alone |
| improvise: your nonland artifacts | CR 702.126a | generic alone |
| affinity for artifacts, for creatures | CR 702.41a | generic alone (CR 118.7a) |
| a printed "costs {1} less for each ..." a board counts | CR 118.7a | generic alone |

Limited's counts are `data/ways_to_cast.json`'s. On Brawl and Commander: creatures the board's own
spread, artifacts its own mean with limited's spread, graveyards limited's by own turn, all carried.

### Nothing counted twice
- the deck's curve cap (`costs.cast_costs`) is the DECK's score, read by no number here (Treasure Cruise);
- the mana saved (`cost_impact.own_cut`): only on the casts whose printed mana was there, `L(p, t)`
  over the chance of the mana asked (Tolarian Terror 1.006 to 0.649 mana);
- a sweep's own cast turn no longer takes the creatures off (Blasphemous Act, asked at 9);
- a board already read is returned as it is, so the registry's removal figure is `impact`'s own.

### The registry
Kind N8e, "read on its earlier casts": no longer OWED. Every line but a counterspell's is read on them. Emerge, affinity for another kind and a sum
(Ghalta) stay N8, OWED "the earlier cast".

### Left out
Emerge, evoke, blitz (W-D); kicker and kin (W-C); affinity for a subtype (Polliwallop's Frogs), a cut
with no board count: backlog.

### BEFORE ANYTHING READS THIS NUMBER
- HIGH: creatures tapped and graveyard cards spent are free here; a card of 7 or more reads rows such
  cards fill themselves (the design's check, (4)); a count known by its mean alone under a cap (Drag to
  the Underworld's devotion, 2.67 on turn 6, reads the full {2} off every time; The Great Henge);
  convoke's tapped creatures are not hit by Calamity of Cinders ("each untapped creature"), so its loss
  on your side is high.
- LOW: the token and artifact creatures of an average Brawl deck (its noncreature artifacts alone);
  graveyards on Brawl and Commander (limited's); a deck built for the cut is fit, not strength; a
  counterspell (Metallic Rebuke, Artistic Refusal) does not move on limited (that number reads no
  arrival) and stays unsized elsewhere as a cost-feature card; X paid by delve or convoke (Empty the
  Pits does not move); domain counted as the colours of the card's identity (Leyline Binding 1,
  Yavimaya Sojourner 1); the opponents' creatures are those at the end of your last turn (Blasphemous
  Act 0.594 casts, 0.602 with this turn's).
- NOTHING: a cut held for a condition, on the back face, or by a count no board carries.
- The rule itself is STATED, not measured: a figure read on the card's own arrival is no better than
  stated ("unrecorded" stays).

### The slice alone, before the stack
Census of every card against `0af690c6d` (`slice-kit census --all`), values that differ (cells /
cards), limited, Brawl, Commander: removal 181/53, 163/53, 163/53; creature body 140/134 on each;
boosts 54/29, 54/29, 56/30; card draw 42/42 on each; cost changes 299/250 on each (words alone
besides the saving); arrivals 8/6 on each; life 16/14 on each; protection 36/9, 40/9, 40/9; second
cast 65/25, 1/1, 1/1; flash ambush 9/5 on each; effect events 7/7 on each; mana 10/5 on each; mill
3/3 on each; counterspells 4/4 on limited alone (status); taps 9/5 on Brawl and Commander. No
number is gained or lost.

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
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
- Gated as one stack of ten slices (seven learned groups, B8d, B4c, cards cast for less, bodies-3, saves-2, creatures put into play, creatures taken, kicker's first part, reworded clauses, the second sweep): the figures above are the stack's. A separate check compared every figure of the played pool with the slice it came from: the stack is the sum of its slices, but for three cards two of them read together (Chord of Calling and Web of Life and Destiny by convoke, Keldon Overseer by its kicker). SCORED, N223 against N222: 5 of 95 decks change: Blasphemous Act is cast earlier now, so four decks need less removal added; Conqueror's Pledge makes fewer tokens (kicker) and leaves one. In one of them (LivingEnergy) the old matching gives up two energy cards of its guide in the reshuffle.
