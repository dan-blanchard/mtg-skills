# What an event's object is asked

A scoring found triggers that went off far too often: part of what their event asks was let go, and no word said so.

**One object's leaving comes once.** "When enchanted creature dies" goes off as that one creature leaves, and the Aura goes with
it (CR 303.4c, 704.5m): as often as a creature that came in the Aura's turn leaves (`impact.leave_turns`; HIGH for "dies": exiles
and bounces are in it). A return to the battlefield keeps its own counted share (`returns.json`). An Aura that comes back
(Traveling Plague) reads its first creature alone (LOW). An Equipment stays (CR 704.5n) and keeps ruling G73: no rate.

**Where from, where to, whose.** "Enters from your graveyard" is the ladder's step for a card leaving a graveyard, on your side,
with the card's own return (undying) beside it. "Is returned to your hand", "is put into exile": no count by zone, the least step.
Each arm of an "or" stands on its own side; an opponent's attack, or a player dealt damage, is not the card's own.

**A spell with a quality phase drops** ("with {H} in its mana cost") is not any spell. Our parser says only that the event's words
hold more than phase typed (`oracle_trigger.asked_of_the_spell`): the least step (LOW), or one colour for a chosen one.

**The rest narrows.** What every arm asks, and neither row nor narrowing was read from, narrows the event (`how_often.let_go`):
flash or haste, equipped, modified, "3 or more damage". **A card of two halves** is asked for the wipe row half by half.

**BEFORE ANYTHING READS THESE:** the least step is a stated .1 a turn, LOW for "a spell with one or more targets".
