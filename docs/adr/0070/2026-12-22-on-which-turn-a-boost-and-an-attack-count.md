# On which turn a boost and an attack count

### The slice's own census

Census over the played pool against `d127188b8` (all three boards; only boosts, protection and the
second cast move, nothing in removal, tokens or body): boosts 1,634 cards on limited, 1,562 on Brawl,
1,558 on Commander; protection 24; second cast 13. On limited's points (boosts and protection
together) 1,439 cards rise, 211 fall, none becomes negative. Largest up: Don Andres +2.6,
Overwhelming Encounter +2.4; largest down: Soul of New Phyrexia -0.7, Pathbreaker Ibex -0.5.

The owner's coordinator's rulings G484 A, G486, G487 (2), G504 R1 and G508 B: conventions of
the boost numbers set right before the refit. Each is settled by what the measured tables count
and by the rules, never by a result.

### The round (nothing new: said once)

A ROUND `u` is the opponent's turn `u`, then your turn `u + 1`: the two turns that start with the
card out. The use rates (`data/ability_boost_rates.json`, `meta.what`) count use-turns per such
round, and the rent `rho(u)` is what one more creature at the END of your own turn `u` is worth
until the end of your turn `u + 1` (`data/body_presence.json`, `meta.per`). Both tables name the
same two turns, so a use on your turn `u + 1` reads `rho(u)`: an activated or attack-triggered
boost keeps the turn it had (Brokers Initiate: the hand that read `u + 1` read the round after).

### What changed

1. THE BAND STEP IS NEVER BELOW 0 (`boost_impact.risen`). On own turns 2 and 3 the measured rents
   fall with size: they tell who casts a big creature early. A grown creature can do all it could
   before, so it is worth the most any body on its way is: no boost is worth less than none, nor
   than a smaller one. A keyword that comes with the size is read AT each kind on the way, and the
   best kind is the best of the worth and the keyword together: +1/+1 and trample is never worth
   less than trample alone, nor than +1/+1 alone. The same for counters, anthems, attached and one-turn boosts and growth's
   cap; a granted keyword's rent has the same floor (`keyword_step`), but for defender (CR 702.3b).
2. A USE THAT WAITS OUT SUMMONING SICKNESS (`BoostLink.sick`: its own attack, its own {T}) has none
   on the turn the card arrives (CR 302.6).
3. YOUR OWN TURN'S COMBAT IS THE SECOND HALF OF THE ROUND BEFORE: a use on the arrival turn `a`, an
   entering boost and a chapter's read `rho(a - 1)` on the creatures you had as that round
   began, never the card's own body without haste; an event of your own turn `t`, counted a
   turn at a time, reads `rho(t - 1)`. On turn 1 there is none.
4. THE TURN AN ATTACHED BOOST COMES (`boost_impact._the_turn_it_comes`): the creature was there
   before, so it may attack at once (CR 302.6): half of `rho(a - 1)`; an Equipment only where the
   mana pays its cost and its cheapest equip (CR 702.6a) together, or its own arrival attaches it.
   Bestow's better of two castings reads it too. An Equipment that brings its first creature adds
   nothing: that creature is new.
5. A FREE SAVE covers the round its creature arrives in; one that asks mana or {T} does not
   (`save_impact._ready`), for itself and for others alike.
6. THE TURN AN ANTHEM OR A COUNTER COMES (G518 (c), `boost_impact._own_turns_attack`): the
   creatures there before it may attack, so half the rents of round `a - 1` on them; a counter
   where the card's own coming puts it (its spell, its entering, a Saga's chapter) on another
   creature of yours or a group, never its own body or a creature that enters with it. A Role
   token's creature reads it as any Aura's does. An anthem that cannot be on as its card comes has
   none: a back face, a Class's next level, a static that asks counters on its own card.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: an Aura is read as cast before you attack; a boost whose event comes after combat counts;
  a step's trigger and prowess count your next turn without the chance the creature dies on
  the opponent's turn before it. Size is P+T alone: +3/-1 reads as +2, and the lost toughness is
  unread.
- LOW: a flash Aura cast on the opponent's turn; an Equipment that brings a creature and could move
  to an older one; the combat step of the turn a card with a "beginning of combat" trigger comes;
  exalted, "whenever you attack" and haste on the arrival turn, whose rate pools cards that cannot
  attack as they come with cards that can.
- NOTHING: the turn's own half of a counter a LATER own turn's event or activation puts on a
  creature that could already attack (a repeating trigger, an ability, a growth on the card's own
  body) is unread: the same rule, built only for the coming of the card.

## Merged (2026-12-22)

- The merge gate on `a49638d82` (on main `5c6bbcce3`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 18 cards; events on 48 cards; removal_row on 12 cards; theirs on 54 cards; yours on 49 cards; label booleans on 1 cards; lanes on 2 cards; need pages (Commander board): 3 in order, 3 in values, 638 needs on one side only; need pages (Historic Brawl board): 1 in order, 1 in values, 380 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 18, events 48, gained 1, mana 1, removal_row 12, theirs 54, yours 49
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 10984; body 1, boost 10982, death 1, draw 1, labels 1, leave 1, mana 1; loose or errored: 0
  - LINK VALUES: cards differing 3; body 1, draw 1, mana 1, removal 1; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 6173; arrivals 9 cards, 63 cells (changed word 3, gained a figure 3, lost a figure 4, moved 6); bodies made (no token) 1 cards, 6 cells (gained a figure 1, lost a figure 1); boosts 4860 cards, 14736 cells (changed status 15, changed word 46, gained a figure 61, lost a figure 15, moved 4815); card draw 52 cards, 247 cells (changed status 19, changed word 1, gained a figure 30, lost a figure 16, moved 33); cost changes 3 cards, 24 cells (changed word 1, gained a figure 2, lost a figure 2); counterspells 4 cards, 12 cells (changed status 4, changed word 2, moved 2); creature body 52 cards, 16 cells (changed status 39, changed word 1, moved 14); effect events 12 cards, 66 cells (gained a figure 9, lost a figure 8, moved 3); graveyard 11 cards, 45 cells (changed status 6, gained a figure 6, lost a figure 5, moved 4); life 46 cards, 270 cells (changed status 13, gained a figure 30, lost a figure 21, moved 24); mana 26 cards, 195 cells (changed status 3, changed word 15, gained a figure 21, lost a figure 9, moved 14); mill 8 cards, 27 cells (changed status 8, changed word 1, gained a figure 1, moved 8); protection 106 cards, 894 cells (changed status 4, changed word 22, gained a figure 22, lost a figure 3, moved 86); removal 1311 cards, 8059 cells (changed status 20, changed word 11, gained a figure 1221, lost a figure 1180, moved 127); second cast 27 cards, 96 cells (gained a figure 5, lost a figure 5, moved 22); taps 2 cards, 9 cells (changed word 1, gained a figure 1, lost a figure 1, moved 1); tokens 40 cards, 169 cells (changed status 11, gained a figure 19, lost a figure 11, moved 27); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 2 ['Beastie Beatdown', 'Drowner of Truth // Drowned Jungle']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 638; pages changed in order 3; per-card values changed 3; commanders' need lists differ True
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 380; pages changed in order 1; per-card values changed 1; commanders' need lists differ True
  - source stamp: equal (f461a02cdb96)
- CI's checks (run the way CI sees the machine): 9 suites done, 24624 tests passed (21146, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 70.9% (7,900), the land drop 0.3% (38), partly 25.2% (2,803), unread 3.6% (401), other 0.0% (0)
  - nonland, play-weighted: covered 73.1%, the land drop 1.8%, partly 22.2%, unread 2.9%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 72.0% (523), partly 23.4% (170), unread 3.2% (23), other 0.0% (0)
  - READ (nonland): 75.0% of play (7,938 of 11,142 cards)
  - PRICED (nonland): 63.1% of play (6,428 of 11,142 cards)
  - OWED (nonland): 0.5% of play (111 of 11,142 cards)
  - READ (lands): 87.9% of play (533 of 726 cards)
  - PRICED (lands): 83.5% of play (480 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 91.4% of play (5,563 of 6,832 cards)
  - limited: PRICED (nonland): 77.9% of play (4,497 of 6,832 cards)
  - limited: OWED (nonland): 1.8% of play (102 of 6,832 cards)
  - limited: READ (lands): 92.3% of play (315 of 394 cards)
  - limited: PRICED (lands): 86.8% of play (292 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 30 cards changed class (0.15% of play weight); covered +30 (0.15%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- Merged with five others as the sixth stack; the scored run N224 against N223 changed no swap on the 95 decks.
- CLOSED by the amendment "which attack a later counter reaches": the attack of the turn a later
  counter is placed.
