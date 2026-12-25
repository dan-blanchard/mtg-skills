# Conditions read as sentences' patterns, and who a trigger's "if" asks

**2026-12-24.** Twenty cards had fixes of their own because phase left the condition of one of their sentences unread or dropped
it. Our parser (`_card_ir/oracle/oracle_condition.py`) now reads the condition by its pattern, in phase's own typed form.
Thirty-one cards more are read whole, and ten fixes are gone: nine rows of the ledger and `supplement._recover_tap_down`.

**What it reads now.** An object's state or kind ("it's equipped", "it's a creature", both joined by "or"); how many of a kind
a player controls, has in hand, in the graveyard, in exile; what happened this turn (died, left, entered, put into exile, spells
cast, lands played); X and the mana spent; the zone the card itself is in and the counters on it; who controls more of a kind
than each other player; where a spell was cast from. Each form is one a record of phase's own holds, value by value, but two
that phase's type allows and no record holds: `ControlsType` of the player whose step it is (`ScopedPlayer`: Spiritual Sanctuary,
Urborg Stalker), and the count of cards put into exile this turn from anywhere.

**The decisions in it** (the coordinator's order; the choices below are ours, where the rules leave a form open):

- **An "if" that asks for the card in exile or in a graveyard makes the trigger function there** (CR 113.6k): the reader
  writes `trigger_zones` with it, and what the instruction then moves, it takes from that zone.
- **"More than each other player" is "exactly one player attains the most".** The most of ALL players counts the player asked
  about, so that no "greater than" over it is ever true. Phase writes "more life than each other player" the same way.
  Where the words name a player ("that player controls more lands"), that player attains the most, too.
- **An "if" phase took off a parked instruction and kept nowhere is written on the trigger**, only where the parked instruction
  is the ability's first and no node of the ability holds a condition: two cards of the pool.
- **A static ability's condition phase left as text** (`Unrecognized`) is read whole or stays as it is.
- **"An opponent controls three or more lands" is refused.** Phase's count for "an opponent" adds up all of them.
- **A sentence that one or two cards print is not a pattern** and is not read (the guard's rule: three cards of the test
  snapshot), unless it is built of parts that others print (Kosei's three states, "from anywhere other than your hand", "that has an
  Adventure"). Gimli, Jin Sakai, Might Makes Right and Botanical Brawler keep their rows; each is a question to phase.

**What reads it.** A condition of one object an Aura or an Equipment is attached to ("as long as you control enchanted creature")
is no crowd of creatures: `lanes/board_and_ramp._creatures_matter_condition_filter` leaves it out, as it leaves out
Soulbond's partner. A trigger that puts its own card from exile into the graveyard happens once: no repeated cast.

**Signals that go, and rightly.** A trigger at the beginning of EACH player's or each opponent's step that does something to
that player under a condition is no payoff of your own step (`upkeep_triggers`, `end_step_triggers`), as on the cards phase
reads whole (Copper Tablet, Roiling Vortex); its loss of life is the opponents', not each player's. A card its strongest
player takes is not one you give away (Ghazbán Ogre has no `donate_makers`; Thoughtbound Primoc and Wild Mammoth had).
All Hallow's Eve is no `reanimator`: that lane is for a creature that returns creatures, never a spell, and Twilight's Call,
which phase reads, has none.

**BEFORE ANYTHING READS WHAT IS NEWLY READ:**
- The one condition value (.7) is high for two of these conditions: "if one or more cards were put into exile this turn" (Ennis, Debate Moderator:
  1.85 counters on limited, by hand about 1) and "if that player controls more lands than each other player" (Rivalry: one player at a time at most).
- Kosei's draw fell from 0.56 to 0.13 cards on limited: of the three states it asks, the Equipment is counted (.166 of the turns) and takes the place of the one
  value. Still HIGH: the Aura and the counter are asked beside it.
- Damage "to that player" at each player's step reads `lifeloss_makers` for the opponents alone where it is typed, for `each` where phase parks it.
