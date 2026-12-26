# A trigger handed to the creature it is on goes off as often as that creature's event comes (2026-12-25)

"Equipped creature gets +1/+1 and has 'Whenever this creature attacks, you gain 1 life'": what an Equipment
or an Aura hands its creature was counted ONCE a cast, under the word "an ability on another permanent or a
token". The recorded limited games list such a use as the creature's own: 1.88 life a copy for White Mage's
Staff (.87 read), 1.98 Treasures for Diamond Pick-Axe, 1.80 loots for Pirate Hat.

**The reading, on every board.** The trigger's event is read with the bearer as the card itself, whose
controller's ability it is (CR 113.8; `how_often.of_its_bearer`, kept on the link as `given_event`, where a
made token's own trigger already stood). It comes over the turns the card is on a creature, the very turns
its boost is read over (`boost_impact.bearer_turns`): an Equipment while it is out and you have a creature
(CR 301.5c), or on the one it brings while that stays; an Aura with its creature (CR 704.5m). An attack and
a hit come at the average creature's rate, "deals combat damage" at both (CR 510.1b to 510.1d; "to a player
or planeswalker" at a hit on a player), a step once each turn of the player who has the creature (CR 500.1),
a spell at the row of such casts. On the turn it comes the creature that was there before it may attack; one
it brings may not (CR 302.6). Which way it errs: LOW for an attack or a hit (a player puts it on the
creature that gets through, and what the card itself does for that is not read: menace, "can't be blocked"),
LOW for a spell cast later on the turn it comes.

Read so: life, cards, mana, counters and one-turn boosts (`impact.given_fires` is the one place), and the
prices paid at each use (`life_impact.card_use_turns` read the line without it). Red Mage's Rapier's +2/+0
and the counter of Security Bypass's connive had no reading at all.

**Once, as before:** a trigger whose use gives up the thing that hands it out ("you may sacrifice Sunfire
Torch") or its bearer (Morgul-Knife Wound's exile). Not read, and as it was: a trigger under a condition of
its own ("attacks alone", Voltaic Whip; "if you have ten or more cards in hand", Nerd Rage), one handed to a
land (Farmstead), one of a card that is a creature itself while it is on none (bestow, living weapon), an
amount the event brings ("that many counters", Light of Promise).

**On limited the card's own count takes its place** (G769). `data/own_counts.json` holds, beside a card's
`lines`, what a paragraph hands on (`handed`): the uses the log writes under the ability's own number, over
the copies of the card, raised by the share of such events the log lists. 22 cards; a lower bound (`at
least`) for Sticky Fingers and Security Bypass, whose set has too few plain hits to tell that share. What
other cards set off (Black Mage's Rod) comes down to its count and never up. A paragraph that hands out two
triggers has none: one count cannot tell them apart.

**Held to the counts** (14 cards, by play and use): .57 of them on our stay of the kind, 1.08 on the turns
these cards were really out. The rates are right; the stay is short. Ours is one stay by mana value for
every artifact and enchantment, 2.4, 2.6, 2.4, 2.0 and 1.3 own turns after the one it comes on for mana
values 1 to 5; an Equipment is out 4.0, 3.9, 3.1, 3.2 and 2.3 (3.2 million copies). It is not changed here:
every boost of an Equipment stands on it.

The Young Hero Role's counter stays one a Role, a turn later (row R8.3): the log gives 1.05 for each Cut In
cast.

## BEFORE ANYTHING READS

The counts of handed-on triggers (`handed`) wait for a second, blind count by someone who did not make them;
the reading on every board does not stand on them. The tuner reads nothing that moved: it asks for
removals and made bodies, and neither these nor a signal, a job or a preset changed.
