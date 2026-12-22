# On which turn a boost and an attack count

### Merged (DATE)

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
