## Amendment, 2026-12-22: a creature taken, and a card exiled from their hand

Batch CT's first part. A creature that changes its controller was read by no number (Mind Flayer, Control Magic, Act of Treason), and
"target opponent exiles a card from their hand" (Skullcap Snail) by none beside the discard it equals (Ravenous Rats).

### The owner's decisions it builds

74, 75, 88 (the quick pass, marked), 13 and 14 (parts never added), 61 (one turn is half a round), 159 to 163 (learned lines); the
coordinator's G488 (c): two permanents SWAPPED are learned with "gives you extra effects", their amount the events printed.

### The rules

| rule | what it says here |
|---|---|
| CR 613.1b | layer 2: control-changing effects |
| CR 302.6 | a creature you have not controlled since your turn began can't attack: a theft for a turn needs haste (CR 702.10b) |
| CR 700.4 | "dies" is a graveyard from the battlefield: a creature taken did not die, no death link reads it |

### The facts (`TakeLink`)

`links/takes.py` reads phase's `GainControl` and an Aura's `ChangeController`: how long you hold it (`lasts`), whether it can fight for
you (`fights`: not barred from attacking and blocking, not kept tapped), `hasty`, the size an Aura sets (`left_size`), the narrowing.

### The number (`takes_impact.creatures_taken`)

Four parts per seen copy, never added: opposing creatures taken; THEIR body gone and YOUR body gained, in points (each side's measured
stock, for the share of its turns you hold it); a one-turn theft's single attack, in life points. Rows CT.1 and CT.2.

"Opposing creatures taken" is INFORMATION (the coordinator's G519): the same creature is already in the two point parts (their body
gone, yours gained), which are its worth, and the refit gives the count no column. By `plan-refit-v2.md`'s rule for a new unit, one
card of theirs gone is 9.426 AND the points are "other points": as a unit of its own the theft would be PRICED TWICE. A one-turn theft
also puts its events in that unit (Act of Treason 0.725, beside Mind Flayer's 0.668), though that creature goes home.

| per seen copy | limited: taken, gone, gained, life | Brawl |
|---|---|---|
| Mind Flayer | 0.668, 5.48, 5.02 | 0.468, 4.16, 3.79 |
| Control Magic | 0.684, 5.77, 5.28 | 0.474, 4.11, 3.75 |
| Tractor Beam | 0.684, 5.77, none | 0.474, 4.11, none |
| Possession Engine | 0.612, 5.59, none | 0.469, 4.40, none |
| Act of Treason | 0.725, life 0.58 | 0.546, life 0.43 |

A card exiled from their hand by its owner's choice is a card lost, at the discard's own reading: Skullcap Snail 0.828, as Ravenous Rats.

### The registry and the coverage words

A family "taken" (label "creatures taken"). The tap of a creature the same Aura takes rides with it (N22). Words for the unread: not a
creature alone, a narrowing, an unread duration, a Saga's hold, no haste.

### The census

Base `7a229d11d` against the head, every card of the two pools (14,284, limited board): 99 cards moved. Creatures taken 95; card draw 4
(Skullcap Snail, Unscrupulous Agent, Ruthless Negotiation, Perfect Intimidation); second cast 1 (Ruthless Negotiation); protection 1
(Caught Red-Handed, a counter dodged). No removal or creature-token figure moved. Scripts and output: `impact/again-and-taken/`
(`rows.fix.json`, `cmp.whole.txt`, `takes.json`).

| from, to | cards | limited, played (% of play) |
|---|---|---|
| unread to covered | 11 | 0.055, 0.019 |
| partly to covered | 21 | 0.065, 0.011 |
| unread to partly | 4 | 0.009, 0.002 |
| covered, stays covered | 18 | 0.056, 0.047 |

Whole cards newly covered: **0.120% of limited's play, 0.029% of the played pool** (the order's 0.22% of play counted open lines by
hand). Of 95 cards with a take link 43 are sized (0.261% of limited's play, 0.071% of the played pool). The largest left open:
Grishnákh (0.023, a narrowing), Infernal Captor (0.015, not simply a creature), The Super Hero Civil War (0.012, a Saga), Reptilian
Recruiter, Vodalian Mindsinger.

### Left out

Two creatures returned at once (Run Away Together): the removal number's, which the tuner reads: a scored slice. The rest of batch CT:
`drafts/work-order-again-and-taken.md`, section 4.

### BEFORE ANYTHING READS THIS NUMBER

- LOW: the best creature is taken and not the average one; a one-turn theft is always sent in, its blocker is gone that turn, and a
  sacrifice outlet keeps it from going home.
- HIGH: Duskmourn's Domination (its -3/-0 and lost abilities unread); a Vehicle or a Saga that stops fighting still holds it.
- Kitnap's three stun counters are unread: its body reads as fighting at once: HIGH where no gift was promised.
- NOTHING the tuner reads: the removal number counts no creature taken, so a theft still looks like no removal to it.
- Brawl and Commander: their own cast turns, limited's mix, stocks and attack carried.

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
