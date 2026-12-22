# Counts and conditions still unread: a graveyard's cards, lands of a type, what the card states

Slice `counts-tail` (decisions 74 to 81, 87, 159; G471, G477, G479, G481, G540). Every
reading is a QUICK PASS.

## What is read

- **A graveyard's cards**, a count or a bar, yours or an opponent's, all or of a kind, and
  how many graveyards hold seven or more: counted at the end of each own turn
  (`data/graveyard_levels.json`). Your creature cards keep `buried:Creature`.
- **What the card states**: its printed power or toughness, the counters it enters with
  (scavenge, CR 702.97a; modular, CR 702.43a).
- **Attackers**: "the number of attacking creatures", all or the others, where any attacks.
  "Each creature and/or artifact" counts the creatures alone.
- **Lands of a type** (Desert, Gate, Town, Cave): counted in the sets that play them
  (`data/kinds_of_land.json`), limited's alone: unsized on Brawl and Commander (G471 (2)).
- **Row CN.1, the chosen type**: the type most of the deck's creature cards have, its share
  of your creatures by turn. Limited's alone: unsized on Brawl and Commander (G549).
- **Row CN.2, a cut "if you control a ..."**: the mana the one cast saves times the counted
  chance on the cast turn.
- **Row CN.3, "with a +1/+1 counter"** on a card that puts none on a creature: the board's
  stated share of such creatures (`Board.with_counter`).

**A counted chance replaces the one condition value wherever a file holds it** (G540), so
cards already read fall (Magmatic Channeler 5.81 to 0.93, Elvish Reclaimer 3.00 to 0.06,
Bolt Bend's saving 1.55 to 0.68, its paid second cast's 0.86 to 0.42).

## Checked by hand (limited)

Billowing Shriekmass 0.94 (code 0.90), Outcaster Greenblade 2.62 (2.49), Cactarantula 0.377,
Truck Toss 0.334, Bannerhide Krushok's scavenge 2.04 (2.13; its reinforce, 3.34, is the
alternative that wins, so the card's figure does not move), Glaive of the Guildpact 4.95
(4.72), Patchwork Banner as Glorious Anthem times the chosen share (2.77; 2.74), Badgermole
0.615 (0.615). The graveyard means sit at most 0.0018 under `graveyard_counts.json`'s (turn 19,
42,330 states, standard error of the mean 0.020): the counts are capped at 40 cards.

Rubblebelt Raiders agrees at 1.35 (1.25 on Brawl) since the review: counters its own body goes
on getting by a count are drawn inside ONE walk, each attack placing that turn's count (read
level by level, each from the printed body, they summed to 1.64, past the same counters
placed every time).

## What moves (played pool, limited, against the base)

Boosts: 156 figures on 74 cards, 79 gained, none lost. Cost changes: 44 on 17 cards, 20 gained.
Brawl and Commander: boosts 138 figures on 74 cards, 61 gained; cost changes 42 on 17
cards, 18 gained.
No other family moves (no removal, mana, draw or token figure the tuner reads). The largest:
Ouroboroid 0 to 10.9, Halana and Alena (+6.6), Chronicle of Victory 0 to 6.0, Magmatic
Channeler 14.7 to 9.8 (all its figures together). Read: 91.4% to 92.0% of limited's play.

### BEFORE ANYTHING READS THIS NUMBER

- **HIGH**: exile from a graveyard is not taken off. CN.2 reads the END of the cast turn.
- **LOW**: mill, surveil and discards on the other player's turn are unseen; past 20 cards
  reads 20; what a card gains after it enters is unread; "each creature and/or artifact"
  is the creatures; CN.3 for a deck of counters (Badgermole's earthbend).
- **Nothing**: the quantities of the backlog's entry.

## Merged (2026-12-22)

- The merge gate on `ae99d60f1` (on main `65339d781`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 10 cards; events on 30 cards; removal_row on 2 cards; theirs on 38 cards; yours on 135 cards; lanes on 9 cards; need pages (Commander board): 497 in order, 499 in values, 0 needs on one side only; need pages (Historic Brawl board): 339 in order, 341 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 10, events 30, gained 47, removal_row 2, theirs 38, yours 135
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 23679; body 29, boost 10982, death 6265, draw 8049, labels (link facts under a label only) 1257, leave 9899, mana 6; loose or errored: 0
  - LINK VALUES: cards differing 134; body 10, draw 50, removal 74; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1481; arrivals 60 cards, 195 cells (changed word 39, gained a figure 18, lost a figure 2, moved 3); bodies made (no token) 2 cards, 3 cells (changed word 1, gained a figure 1); boosts 554 cards, 1720 cells (changed status 13, changed word 216, gained a figure 170, lost a figure 2, moved 358); card draw 79 cards, 268 cells (changed status 2, changed word 12, gained a figure 30, lost a figure 9, moved 37); cost changes 30 cards, 176 cells (changed word 30, gained a figure 21, moved 9); counterspells 6 cards, 31 cells (changed status 6, changed word 1, moved 6); creature body 17 cards, 37 cells (changed status 17, moved 14); effect events 20 cards, 63 cells (changed word 1, gained a figure 1, lost a figure 19); flash ambush 1 cards, 2 cells (moved 1); graveyard 5 cards, 15 cells (changed status 3, changed word 1, lost a figure 2, moved 3); life 29 cards, 90 cells (changed word 5, gained a figure 3, lost a figure 8, moved 18); locks 4 cards, 2 cells (changed word 3, moved 1); mana 5 cards, 18 cells (changed status 2, changed word 1, moved 3); mill 141 cards, 252 cells (changed status 2, changed word 8, gained a figure 7, moved 134); protection 36 cards, 222 cells (changed word 1, gained a figure 1, moved 35); removal 580 cards, 2447 cells (changed status 8, changed word 128, gained a figure 464, lost a figure 121, moved 133); second cast 16 cards, 47 cells (changed word 2, gained a figure 2, moved 14); taps 5 cards, 16 cells (changed status 1, changed word 2, moved 4); tokens 10 cards, 30 cells (changed word 2, gained a figure 1, lost a figure 6, moved 3); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 9 ['Bounding Felidar', 'Crashing Wave', 'Dark Salvation', 'Hide in Plain Sight', 'Hollow Marauder', 'Invasion of Regatha // Disciples of the Inferno', 'Meathook Massacre II', 'Soul of Emancipation', 'Starving Revenant']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 497; per-card values changed 499; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 339; per-card values changed 341; commanders' need lists differ False
  - source stamp: equal (06b295015809)
- CI's checks (run the way CI sees the machine): 9 suites done, 24848 tests passed (21370, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 71.4% (7,959), the land drop 0.4% (40), partly 24.6% (2,739), unread 3.6% (403), other 0.0% (1)
  - nonland, play-weighted: covered 73.4%, the land drop 1.9%, partly 21.9%, unread 2.8%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 72.0% (523), partly 23.4% (170), unread 3.2% (23), other 0.0% (0)
  - READ (nonland): 75.3% of play (7,999 of 11,142 cards)
  - PRICED (nonland): 63.4% of play (6,470 of 11,142 cards)
  - OWED (nonland): 0.4% of play (94 of 11,142 cards)
  - READ (lands): 87.9% of play (533 of 726 cards)
  - PRICED (lands): 83.5% of play (478 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 92.4% of play (5,623 of 6,832 cards)
  - limited: PRICED (nonland): 79.1% of play (4,560 of 6,832 cards)
  - limited: OWED (nonland): 0.8% of play (63 of 6,832 cards)
  - limited: READ (lands): 92.3% of play (315 of 394 cards)
  - limited: PRICED (lands): 86.8% of play (292 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 115 cards changed class (0.66% of play weight); covered +85 (0.48%), -24 (0.16%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- Merged with six others as the seventh stack; the scored run N225 against N224 changed no swap on the 95 decks.
