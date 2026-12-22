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

### Merged (DATE)

### BEFORE ANYTHING READS THIS NUMBER

- **HIGH**: exile from a graveyard is not taken off. CN.2 reads the END of the cast turn.
- **LOW**: mill, surveil and discards on the other player's turn are unseen; past 20 cards
  reads 20; what a card gains after it enters is unread; "each creature and/or artifact"
  is the creatures; CN.3 for a deck of counters (Badgermole's earthbend).
- **Nothing**: the quantities of the backlog's entry.
