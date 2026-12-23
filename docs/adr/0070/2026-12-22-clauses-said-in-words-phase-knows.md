## Amendment, 2026-12-22: clauses said in words phase knows

**OVERTURNED 2026-12-23 by the owner** (the amendment "our parser reads the line, or nobody does"): the two tables
of words said otherwise this section describes are deleted. What it says of a card's reading stands as a target for a
rule; what it says of the tables is history.

phase's parser parks a clause it cannot read ("that player loses 1 life and mills a card") and reads
the same thing said plainly ("that player loses 1 life. That player mills a card."). For a card whose
parked clause one of our numbers should price, `_card_ir/reworded_clauses.py` puts the ability phase
makes of our words in the parked one's place, before any other correction.

### The rows (`data/reworded_clauses.json`)

A row is one ability: the list it stands in, its printed words and the clauses phase parks in it (the
key, by equality), our words, why they mean the card's, what they leave out (`errs`, LOW or HIGH), and
the typed ability. The typed side is phase's own output, written by a tool, never by hand; the tool
first checks that its build reads the printed card as the pinned card data does. It refuses a row whose
new ability still parks a clause, that phase warns it read short, whose mode phase cannot name, that
moves another field of the record, or whose key two different abilities of the pool share.

The typed ability keeps the printed words, in its descriptions and its mode texts: ours are shown
nowhere. A card phase learns to read fails
`test_reworded_canary` and its entry goes; at a parser bump the whole table is made again
(`test_the_table_is_the_pinned_parsers`).

23 rows, 22 cards. No other record of the pool (36,406) holds any of their keys.

### What the words may do

They mean what the card says. "Target creature gets A; if it is Q, B instead" is two modes, A on any
creature or B on one that is Q (Éowyn, Lady of Rohan). "Each player" is read for one opponent (LOW).
A clause whose condition phase drops, or whose typed form a lane or a number reads wrongly, gets no
row: the backlog names each. Words that mean the same can still give a node that does not: a row is
right only when its node was read beside the card. Two rows came out after review. "As this creature
enters" is no trigger (CR 603.6d, 614.1c; Monstrous War-Leech), and a prevention said as a granted
ability gives the creature an ability the card does not (Old Fat Spider Can't See Me).

### The lanes

Each row's lanes were read off and on. Repulsive Mutation gains `counter_control`; Requiem Monolith
`card_draw_engine` and `lifeloss_makers`; Glimpse the Impossible `mass_token_makers`; Genku and Glimpse
`permanent_etb`; Ballroom Brawlers `keyword_grant_target` and `lifegain_makers`; Holy Frazzle-Cannon
`counter_distribute`; Misty Salon a Room reference; Lord
Skitter's Blessing `creatures_matter` and `voltron_matters` (its condition asks for an enchanted
creature). Squee, Dubious Monarch loses `permanent_recast`, as every escape creature has none (Woe
Strider). Two bridge rows retire: `face_up_creature_pump_parked` (Trail of Mystery) and
`shares_a_type_parked` (Holy Frazzle-Cannon) are served by the typed node.

### The census

Every family's figures for the whole pool, three boards, against `b9aa1a3b6`: 95 of 269,734 cells differ,
all on the rows' own cards. Limited, per seen copy:

- New figures: Repulsive Mutation stops 0.486 spells measured and 0.101 inferred; Old Man Willow removes
  0.493 creatures (0.457 more if aimed at your own); Requiem Monolith 0.765 cards and as much life;
  Lord Skitter's Blessing 0.414 cards and as much life; Glimpse the Impossible 0.763 tokens; Genku 0.963
  tokens; Smoky Lounge // Misty Salon 0.549 tokens; Ballroom Brawlers 0.402 points of boost; Botanical
  Brawler 2.968 points and 0.921 counters; Trail of Mystery 0.738 points; Squee's second cast.
- Moved: The Legend of Yangchen's creatures removed 0.469 to 0.611 (its noncreature parts stated to quick
  pass); Volshe Tideturner's mana with a use 0.806 to 0.101 (now quick pass, restricted mana).
- Words only: Holy Frazzle-Cannon, Inventive Wingsmith, Outlaw Stitcher, Éowyn, Dancing Sword.

The lanes over the whole pool (35,447 cards, tree store off) are as the section above says.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: Conduit of Storms and Conduit of Emrakul (the node has neither "next" nor "this turn": a
  trigger at any phase of your main phases; unsized today); Dancing Sword (still an Equipment in the
  tree, CR 301.5c).
- LOW: Glimpse the Impossible (one Spawn a cast, the count unread; 0.76 where about 1.14 by hand) and
  Lord Skitter's Blessing (a conditional trigger reads one use; 0.41 where about 1.5 by hand), both
  the families' readings; Botanical Brawler (once a turn, the card once a turn for each permanent); Misty Salon (a Room
  with both doors unlocked counts one); Volshe Tideturner (kicked spells unread); Flotsam // Jetsam and
  The Legend of Yangchen on Commander (one opponent of several; a target where the card chooses).
- NOTHING: Conduit of Storms, Dancing Sword, Inventive Wingsmith and Éowyn
  stay partly read, each now with the family's own word in place of "parked clause". Outlaw Stitcher's
  counters are typed and their count unread.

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
