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
it brings may not (CR 302.6). Which way it errs: LOW for an attack; LOW for a hit under an Aura that helps its
creature through (menace, "can't be blocked"), which is not read; LOW for a spell cast later on the turn it
comes.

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
least`) for Sticky Fingers and Security Bypass, whose set has too few plain hits to tell that share. An offer
that is TAKEN is listed less often than the set's other attacks (Sunfire Torch .64 of them for .86, Spare
Dagger .69 for .85, Dire Blunderbuss .62 for .87), so there too the offers are a lower bound (1.17 a copy for
the Torch) and the share taken (.60) the most it can be; what was taken is all counted (CR 603.12), and the
number reads that, up or down (`Use.takes_counted`). A count is of all the card's casts together, so the
Treasures it makes are held once, from the turns they were made on, never once for each turn the card may be
cast on (`mana_impact._held_by_cast`: 1.22 mana that had a use of Diamond Pick-Axe's 1.98). What other cards
set off (Black Mage's Rod) comes down to its count and never up. A paragraph that hands out two
triggers has none: one count cannot tell them apart.

**Held to the counts** (14 cards, by play and use): .57 of them on our stay of the kind, 1.08 on the turns
these cards were really out. That 1.08 is a mean of unlike things. On the real stays the ATTACKS come to
1.06 to 1.34 of their counts (five cards); the HITS on a player are off both ways and cancel: too many for an
Equipment (Thief's Knife 1.64, Ninja's Blades 1.45), too few for an Aura (Curious Inquiry .73, Sticky Fingers
.65, Security Bypass .51); your spells .83 to 1.32 (three cards). The stay is wrong both ways too, counted as
own turns after the one it comes on at whose end it is out. An Equipment 4.0, 3.9, 3.1, 3.2 and 2.3 for mana
values 1 to 5 (3.2 million copies), where ours is one stay by mana value for every artifact and enchantment:
2.4, 2.6, 2.4, 2.0 and 1.3, too SHORT. An Aura that makes its creature better 1.3, 1.3, 1.2, 1.1 and 1.0
(818,000 copies), where ours gives Sticky Fingers 2.3 and Security Bypass 2.0, its creature's, too LONG. Neither
is changed here: every boost stands on them. Whoever mends a stay mends the rate of a hit with it.

The Young Hero Role's counter stays one a Role, a turn later (row R8.3): the log gives 1.05 for each Cut In
cast.

## BEFORE ANYTHING READS

Seventeen of the 22 counts of handed-on triggers (`handed`) were counted a second time, blind, by someone who
did not make them: as listed, each is the same within .1%; what that count found of the two offers is above.
The tuner reads nothing that moved: it asks for
removals and made bodies, and neither these nor a signal, a job or a preset changed.
