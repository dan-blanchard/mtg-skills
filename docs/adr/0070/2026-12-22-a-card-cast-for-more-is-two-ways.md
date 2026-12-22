## Amendment: a card cast for more is two ways that share out one cast (slice W-C, first part)

Census against `7a229d11d`, the played pool (`census.txt` of the slice): the families with moved cards are tokens
(19 on limited), card draw (15), removal (11), boosts (8), mana (7), arrivals (4), life (3), counterspells, effect
events (2), mill and taps; the creature body, protection and most mana rows move in status alone (two ways are read
on their turn: stated). All of them are cards with one payment in mana. PROVISIONAL (counts as on the base).

A card with one optional extra cost in mana (kicker, CR 702.33a; offspring, CR 702.175a) is two cards (decision
167): its record with "if it was kicked" answered no, and answered yes (`_card_ir/paid_costs.settled`), each read
by every family as any card is, on its own share of the printed card's casts (`links/ways.card_ways`). The two
ways' figures add, part by part; what both do is not moved. The share by own turn (`paid_shares`): the lands for
both costs given the card's own; a colour the card does not ask for by the joint count of lands and colour, in
limited alone (CR 903.4, 903.5c: a commander's deck always holds it); an instant or a sorcery times the counted
share of the casts with that mana on which it was paid. STATED on counted inputs; Brawl and Commander carried.

A number that reads its own curve of casts, not the arrival's table (the counterspells'), takes each way's share of
it (`Arrival.of_casts`), and a save's likewise: neither reads the whole cast twice. An "instead" phase leaves unread
keeps the plain line. A bigger way whose own effect no number reads (Maddening Cacophony: half a library) never takes
the card below itself: the casts that pay read the plain card (`families.floored`), a floor.

Owed by name, as printed: a cost in colourless mana (Sowing Mycospawn, Voidpouncer, Depth Defiler: CR 107.4c, {C}
takes colourless mana alone and no deck's colourless sources are counted) or with {X} (Thieving Skydiver), and a
card whose settled record still asks about its payment (the three Inscriptions' limit on modes, Vigorous Charge,
Spellchain Scatter).

Not read, as printed: a cost paid more than once (multikicker, squad, replicate), two kickers, a mode's own cost
(spree, tiered, escalate, entwine), a limit on modes under a kick, a cost that gives something up, gifts.

### BEFORE ANYTHING READS THIS NUMBER
- HIGH: a creature's extra mana spent on a second spell; Brawl's and Commander's colour always there.
- LOW: Maddening Cacophony's kicked casts (the plain eight stand for half a library).
- LOW: an off-colour instant or sorcery in a deck that holds it for its kicker (Tolarian Geyser: fit); a kicked
  creature by players' counts (0.47 against 0.50 to 0.59); a kicker waited for; a line with a parked clause keeps
  its words, and so its condition value.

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
