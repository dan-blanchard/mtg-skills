# What a granted ability names, and ten more patterns phase cuts short

**2026-12-27.** Of 38 cards at the top of limited's unread list, or waiting on a request at phase that has stood still, sixteen are
read now, and a line of one more, by thirteen patterns of our own parser. Twenty-three faces of the whole pool read otherwise by them. Each pattern writes phase's own
form, proven by a record of phase's that holds it, or reads nothing; one stands in a slot of ours.

**Who an ability in quotes speaks of.** "Equipped creature has "{T}, Unattach Leonin Bola: Tap target creature."" names the Equipment,
"this creature" is who has the ability (CR 201.5a). Phase writes both as "~" and parks the line. Our parser takes the printed line
beside phase's and tells the two apart, so that Heartseeker, Leonin Bola, Surestrike Trident and Hold for Ransom are read whole:
boost, lock and ability. Who gave the Aura up draws the card: nobody controls it by then, so the draw is its last controller's (CR
608.2h), as phase has "its controller draws a card" of what was destroyed. Damage dealt BY the card that hands the ability out has no form (`DamageSource`), so Shuriken and Razor
Boomerang stay unread. A token's own activated ability is read by the same rule, its "unless" taken off the trigger that makes the
token (Mage's Attendant).

**What is asked of a thing named before.** The mana value of the card picked from a hand (Soul Search), the name a spell shares with a
card in its caster's graveyard (Dragonlord Kolaghan), what a card has "for as long as it remains exiled" (Monk Class): phase drops
the first two and gives the third to the Class. "Another spell" of a card that is not cast yet is one spell, not two.

**Two of a thing.** "~ and another target creature each get", "both gain your choice of": two objects under one duration, and one choice for
both. "Put one into your hand and the other into your graveyard" is one look. "A counter of that kind on either of those tokens"
is a choice among the tokens made, once for each kind.

**The main phase behind an attack** is a postcombat main phase (CR 505.1a), so that the mana of Conduit of Storms comes in the turn it
attacks.

**Cast from the graveyard by its keyword** (CR 118.9b). Phase writes "You may cast this card from your graveyard using its blitz ability"
as a permission that names the keyword, and leaves the same words of warp, sneak and mutate on purpose, for its engine has no such
cast. Our tree plays no game: it writes the permission with the keyword the card names (Timeline Culler, Brokkos, Apex of Forever;
Ninja Teen of the creature spells there, from its Class's third level on, CR 717.2a). The card's second cast by that keyword and the
line that allows it are one thing, counted once.

**What you next activate this turn** (Pit Automaton) is a delayed trigger that goes off once, at the next such event of that turn, with the
event and the copy phase has for Sala, Deck Boss. A copy of an ability is an ability and no spell (CR 707.10): the shared read says so now of every trigger on
an activation, so Sala no longer counts as a card that copies spells, and either multiplies a commander by its exhaust abilities alone.

**Tapped to pay a cost** (Agent Maria Hill) has no form in phase's types: `TriggerDefinition.tap_cause` is ours (`slots.py`), as
phase's own open request builds it, but for one key.

**Three older fixes are gone**, for the parser reads their sentences whole: the lock beside a parked grant (named in
`2026-12-22-sentences-the-parser-parks.md`), the "unless" on the wrong trigger, the boost beside a parked grant
(`_card_ir/misparsed_shapes.py`).

**A write-over's laws** now see a trigger's own fields as well as the instruction's, for one of the new lines takes a field off the
trigger.

**Left**: 22 of the 38 cards, each with its reason in the slice's list: no form in the types, a sentence no other card prints, or a
number and not the tree. The numbers the new trees show to be owed are in the backlog ("Numbers of lines our parser reads since
2026-12-27").

## BEFORE ANYTHING READS THIS NUMBER

- Hold for Ransom draws 0.20 cards on limited, as often as its {7} was logged: 21,698 times in 102,627 copies held. The enchanted creature's
  controller pays it (CR 602.2, its ruling), so no rate of what you use is read for it; on Brawl and Commander, where nobody counted it, it has no
  number and its word says so. One counter has counted it; the review reckoned 0.12 to 0.18 from the copies still out.
- Agent Maria Hill is counted on her own copies on limited (0.30). On Brawl and Commander her tap "to pay a teamwork cost" takes the step of
  an event nobody counted (0.21 and 0.18 cards), not that of any tap.
- Dragonlord Kolaghan's 10 life are counted on limited (0.03 times a copy). On Brawl and Commander such a deck holds one copy of a card, and how
  often an opponent's spell is one nobody counted: no figure, and a word.
- Pit Automaton copies 0.32 abilities a copy on limited, as often as its ability was logged; off limited its kind's figure times the step
  of an event nobody counted, LOW in a deck of exhaust abilities.
- A counter of each kind (Exotic Pets) has no number: its line says so.
- The mana of Conduit of Storms is counted where it has a use after combat (0.15), the mana made (0.82) beside it.
