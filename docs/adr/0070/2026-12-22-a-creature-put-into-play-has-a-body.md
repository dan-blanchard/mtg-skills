# A creature put into play has a body (2026-12-22, `arriving-bodies`)

The arrivals number read most quick puts as events alone, so the line stayed owed. Those
events now carry the body of the creature that arrives, in points of win chance, beside
the events and never added to them. Every figure is QUICK PASS; Brawl and Commander use
their own timing with limited's worth and limited's counted shares carried
(`links/arriving_bodies.py`; `data/returns.json`; the decision is G500).

## The rule

A body arriving on own turn t is worth the sum, over the own turns from t, of the games
going on times the share of such creatures still out times its rent; one that enters
tapped loses row B5.2's share of its first turn's rent.

| reading | row | what is read | counted share, wait |
|---|---|---|---|
| dies and returns | AB.1 | own body, from the turns it leaves play | 0.981, 0 |
| returns for mana | AB.2 | own body, once a copy; its mana as its own negative figure | 0.838, 1 |
| returns for a discard or sacrifice | AB.3 | the same | 0.716, 2 |
| returns by a trigger | AB.4 | the same, the trigger's payment charged | 0.787, 2 |
| craft | AB.5 | the back face's body, from the turn after the cast; its mana as its own negative figure; materials not charged | 0.864, 2 |
| a return given to another creature; a watched card; an Aura's return when the enchanted creature dies | AB.6 | your average creature kept | 0.7505 (instant), 0.326 (arrival), 1 (watched), 0.6266 (attached: Fungal Fortitude, `count_attached.py`) |
| a put from hand, library or graveyard; an animated card | AB.7 | your average graveyard creature; from the hand, minus one card beside it | |

Three facts on `EnterLink`, read in the tree: `gives_up`, `pays`, `returns_as`. A delayed
bounce and a granted "sacrifice it at your end step" now set `lasts` (Nahiri, the
Harbinger; Terminal Velocity). The five Enduring creatures return as no creature
(CR 205.1a) and are learned as "put into play", not owed a body.

## What reads no body (the review's fixes and G514)

- A return as no creature, typed in the tree (`ReturnAsAura`, `SetCardTypes`, a face-down
  profile with no creature body): Old-Growth Troll and Bronzehide Lion (Auras), Princess Yue
  and Yedora (lands), Vraska, the Silencer (a Treasure). Learned as "put into play".
- A return face down (Ashcloud Phoenix): owed.
- A card that begins the game in play (Quicksilver, Brash Blur): its body is the body
  number's already; not owed.
- An emblem's put (Kaito Shizuki, Garruk, Unleashed, Garruk, Caller of Beasts): nothing counts the ultimate; owed.
- A put whose condition nobody counts (`EnterLink.nobody_counts`: a trigger that asks two or
  more sacrifices this turn, or a cost of two or more permanents of one subtype, for a card
  other than itself): Briarbridge Patrol, Magda, Brazen Outlaw; owed. A borrowed condition
  value fifty times too high (0.52 puts a seen copy against 0.023 a game with a cast) is no
  reading. A card's own return keeps its counted share (Falkenrath Forebear, Feasting Troll
  King).
- A creature mode of a spree card (Smuggler's Surprise): it waits for the mode's own cost
  (CR 702.172a); owed.

A put that reads its body no longer says "the put card's worth unread".

## Craft

Craft (CR 702.167a) returns the card transformed, so its body is the back face's. An
artifact is cast as artifacts are (G505): the casts are the board's arrival at the card's
own class ("other permanent"), a return can be asked from the next own turn, at the
craft's mana, and the counted share and wait are 0.864 and 2 (eight cards, spread 0.46 to
1.38). Oteclan Landmark reads 7.47 points on limited (7.53 on Brawl), its mana -0.67. The
order's figure (9.32, share 0.501) had modelled the casts on curve and is struck. The
materials exiled are not charged: the number reads high, and says so.

Still owed on limited (21 of the order's 109 cards):

- a body that leaves the same turn (11): Molten Gatekeeper, Push // Pull, Balduvian
  Atrocity, Whip of Erebos, Ayara, Kheru Lich Lord, Coalstoke Gearhulk, Cityscape Leveler,
  Sneak Attack, Terminal Velocity, Nahiri, the Harbinger;
- a return as another face (3): Garland, Startled Awake, Vincent Valentine;
- a body nothing reads (3): Geralf's Masterpiece (-1/-1 for each card in your hand: no
  count of cards in hand is read), Saheeli's Lattice and Sunbird Standard (the back face's
  size is set by the materials exiled);
- the review's (4): Ashcloud Phoenix (face down), Briarbridge Patrol (its condition),
  Smuggler's Surprise (its spree mode's cost), Garruk, Caller of Beasts (an emblem).

### The slice alone, before the stack

Census against `0af690c6d` over the played pool (11,868 cards): the arrivals number moves on
136 cards on each board (177 figures gained, none lost; 131 cards gain points). Outside it, only two numbers that
read the arrivals' figures move: the second cast (Perigee Beckoner, Nature's Rhythm) and the
"can't be countered" reading in protection (Balustrade Wurm, Howlpack Piper, Last March of
the Ents).

The review's fixes, against the first build (played pool and limited's pool): only the
arrivals figures move (and the second cast's words). Lost: the points of the cards in "What
reads no body". Lower: the Aura returns (Kaya's Ghostform 8.50 to 5.33, Fungal Fortitude and
Changing Loyalty 7.29 to 4.57; Minion's Return, Unholy Indenture, Gift of Immortality and
Journey to Eternity 6.69 to 4.19).

The ten largest of these rows' figures on limited (points / creatures put, per seen copy):
Esika, God of the Tree 13.86 / 1.40, Arni Metalbrow 12.18 / 1.11, Web of Life and Destiny
11.62 / 1.30, Earth's Mightiest Heroes 10.28 / 1.06, Tooth and Nail 9.28 / 1.00, Cabaretti
Revels 8.17 / 0.77, Neoform 8.11 / 0.74, Kinscaer Sentry 7.98 / 0.77, Spawning Pod 7.76 /
0.82, Eldritch Evolution 7.51 / 0.72. Each is 8.9 to 10.9 points a creature put, beside 8.85
for a plain two-mana 2/2.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: `data/returns.json`'s `trigger` share (0.787) took a logged "you may pay ... If you do" trigger for a paid one; five of its
  seven cards have such a price (a check of 2026-12-22, provisional: 0.70 with two of them mended, about 0.57 if the rest pay
  alike). To be counted again before the refit (backlog, slug `priced-triggers`).
- HIGH: a craft (the materials are not charged); a return for three discarded cards (the cards are not charged); Phoenix Chick;
  every persist card (Obstinate Gargoyle: its -1/-1 counters); Unstoppable Slasher (two stun
  counters); Arni Metalbrow (1.11 puts, its {1}{R} each time not charged, "smaller than the
  attacker" read as any creature); Esika, God of the Tree
  (the back face's colours unread, and it is instead of the front's body, never beside it);
  a put from your hand at hold share 1.
- LOW: a return's repeats (one a copy); counters a creature returns with; a search's best
  card; Shadowfax's puts; Brilliance Unleashed's 3/3 flier read as your average creature.
- NOTHING (still owed): a body that leaves the same turn (its attack is the worth); a
  return as another face; a return face down (Ashcloud Phoenix); an emblem's put (Kaito
  Shizuki; Garruk, Unleashed; Garruk, Caller of Beasts); a condition nobody counts; a spree mode; a star or
  self-shrinking body.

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
