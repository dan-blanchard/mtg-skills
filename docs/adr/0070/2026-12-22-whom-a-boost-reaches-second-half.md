# Whom a boost reaches and when it holds, second half (batch B8)

### Merged (DATE)

Census of the fix round (limited, played pool, against the reviewed head): 80 boosts cells on 79 cards differ, none gained or lost.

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
