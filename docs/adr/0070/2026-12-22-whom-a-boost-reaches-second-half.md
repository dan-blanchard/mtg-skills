# Whom a boost reaches and when it holds, second half (batch B8)

Five readings, each QUICK PASS, and one correction:

1. NO CELL BY A CARD'S NAME. "Another Faerie" is any other Faerie the average deck of its set holds, a second copy of the card too: the general count, not the count
   without the card's copies (Barrow Naughty 0.089 to 0.104).
2. BRAWL AND COMMANDER READ A COMPOSITION OF THEIR OWN (G471 (2)): `data/kinds_played.json`, the share of played creature cards of a kind; a noncreature kind is a Poisson
   count beside the creatures out. Commander's is Brawl's, carried (G479 (d)): the precons and guides off the ladder hold about 0.1% of the play weight. Limited's pooled
   share is read there by nothing in `having.py`. A changeling is every creature type and no other subtype (CR 702.73a), here and in `data/kinds_held.json`.
3. YOUR LANDS BY NUMBER: `data/turn_counts.json`, the counted share of own turns with N or more (Scorpion Sentinel, Sylvan Advocate).
4. "WHILE SADDLED" (row B8.3; CR 702.171b): the plain attack trigger on 0.608 of its attacks, the counted share of Mounts' attacks made after their own saddle ability (one Mount an activation).
5. ONE TRIGGER, ONE RULE: a one-turn boost waiting on an event reads that event's counted rate on your turn and on the opponent's, as the growth reading does, your own
   turn from the one after the card arrives (a step keeps the arrival turn); the flat `Board.event_rate` only where no file holds the event. A kind of creature entering is
   counted by kind, a flier among them: a creature type's sets weighed by its own entries, any other kind by turns (G479 (e), (f)). Balmor 1.81 to 1.06, Erratic
   Apparition 1.07 to 0.21, Ogre Battledriver 0.44 to 0.47.
6. A KEYWORD YOUR COUNTERED OR MODIFIED CREATURES HAVE (row B8.4; CR 700.9): on the creatures the card itself puts counters on, landing with the counter; a counter its own
   body gets repeatedly brings it at the first landing only, on the counter's own rate, not on the arrival turn where the use waits out summoning sickness (CR 302.6).

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a creature that outlives the card keeps the keyword (6); a repeating counter is a fresh creature each time (Training Regimen); the creatures tapped to saddle are not
  counted as a cost (4); an entering changeling is counted under its printed types alone (5, LOW). LOW: every "N or more lands" row (3; the average share of turns
  times the average worth: Sylvan Advocate 0.842 where turn by turn gives 2.358; batch B8c).
- LOW: other cards' counters, Auras and Equipment (6); Brawl's artifacts stay longer than its creatures (2); limited's lands carried to Brawl and Commander (3).
- NOTHING: counters on a made body or an earthbent land, Rooms unlocked, counted boosts, seven cards in a graveyard, N attackers.

Census of the fix round (limited, played pool, against the reviewed head): 80 boosts cells on 79 cards differ, none gained or lost.

## Merged (2026-12-22)

- The merge gate on `e7f7e0923` (on main `8c9cbc4ef`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 13879; boost 10935, mana 3445; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1268; arrivals 23 cards, 117 cells (changed word 1, gained a figure 17, lost a figure 22); boosts 666 cards, 1958 cells (changed status 46, changed word 308, gained a figure 199, lost a figure 5, moved 383); creature body 499 cards, 1497 cells (changed status 482, changed word 1, gained a figure 1, moved 498); graveyard 12 cards, 72 cells (gained a figure 12, lost a figure 12); life 1 cards, 6 cells (gained a figure 1, lost a figure 1); mana 88 cards, 54 cells (changed word 88, gained a figure 18); protection 16 cards, 114 cells (changed status 10, moved 16); second cast 3 cards, 15 cells (changed word 1, gained a figure 2, moved 1); cards whose readout raised: base 4, head 6 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (3411f8bd2a7e)
- CI's checks (run the way CI sees the machine): 9 suites done, 23963 tests passed (20485, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 66.4% (7,395), the land drop 0.3% (35), partly 29.2% (3,252), unread 4.1% (460), other 0.0% (0)
  - nonland, play-weighted: covered 69.5%, the land drop 1.8%, partly 25.4%, unread 3.3%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 70.0% (508), partly 25.3% (184), unread 3.3% (24), other 0.0% (0)
  - nonland: 123 cards changed class (0.49% of play weight); covered +118 (0.46%), -3 (0.03%)
  - lands: 2 cards changed class (0.03% of play weight); covered +2 (0.03%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Gated as one stack of six slices: see "answers, the second half" for the stack's own note and the cards read no longer.
