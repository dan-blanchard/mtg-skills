# Narrowed boosts and counted conditions (batch B8d)

### Merged (DATE)

Played pool against the base (`slice-kit census`): only `boosts` moves; on each board 81 cards, 72 cells gained, 8 lost. On limited 77 change value: 55 up (48 from nothing), 16 down, 6 to nothing (Case of the Shattered Pact 3.79, Overclocked Electromancer 3.78, Aetherstorm Roc 1.01, Conduit Goblin 0.33, Eddytrail Hawk and Riddle Gate Gargoyle 0.13). Largest up: Blade Historian and Raphael, the Nightwatcher 3.97, Berserkers' Onslaught 3.82, Bow of Nylea 1.16 to 3.81, Gruul War Chant 2.80, Ferocity of the Wilds 2.49.

Every reading is QUICK PASS and reuses the un-narrowed boost's own reading.

- B8.5: a static on ATTACKING creatures: the same static on those creatures at all times, times the board's attack share (ruling G256).
- B8.6: a spell or trigger that changes EACH attacking creature: the counted attackers of a turn on which any attacks (`turn_counts.json`).
- B8.7: ONE attacking creature picked: on an attack trigger it is there (G256). Mentor (CR 702.134a, "power less than this creature's power"): the chance that one of the counted attackers beside it is that small. "Another" attacking creature: the chance that a second creature attacks. At any other time, the attack share.
- B8.8: one creature picked in a state no file counts (modified, with a +1/+1 counter): any creature, at the one condition value.
- B8.9: "as long as this creature entered this turn, creatures you control have haste": its own arrival attack.
- B8.2 also reads "if it's a Bear" and "instead if it's a Mount" on the target as a pick of one of the kind (only a creature the ability targets, not the one that entered); the "instead" arm is no longer weighed a second time.
- B8.1 also reads "attacks while you control", "a Goblin or Orc", and what happened THIS TURN (a kind entered, you gained life): the mean of your own turn's counted share and the opponent's turn's (a boost on an attack, and haste, ask your own turn's share alone). A haste under a counted condition reads the chance on its arrival turn.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: B8.6 for a spell (held for an attack); B8.7's lesser power (small creatures attack less often than they enter); this turn's events (read as if they came first); a unit that gives one colour more reads it on all (Tori D'Avenant); Inti's discard, read as paid at 0.7 with the card not charged here; Landroval's two attackers, read at 0.7 where the count is 0.31 to 0.46; Fervent Champion's another Knight.
- LOW: B8.5 for a keyword that works on the attack alone, and for tokens the card itself makes attack; B8.9 for the creatures beside it; a life-gain or typed deck beyond the average (fit); a base counter beside its "instead" arm (the better of the two, not their mix); A Killer Among Us (it makes its own tokens; Brawl reads 0); Wilderland Scrounger (its first counter meets its own condition).
- NOTHING: a triggered boost that asks energy for each use (Guide of Souls and eight others: what the card's own energy pays for is a count of its own, later); a suspected creature (an average deck has none); a solved Case's ability (Case of the Trampled Garden: phase's tree drops "Solved" from the trigger; its enters counters are still read); "with a +1/+1 counter" where the card places none by a boost of its own (Badgermole's land, Amass's Army), a chosen type or colour, face-down, tapped or enchanted creatures, "if you don't" counters, seven cards in a graveyard, an enduring story.
