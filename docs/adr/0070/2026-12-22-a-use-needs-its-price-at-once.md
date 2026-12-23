# Amendment to ADR-0070: a use needs its price at once (2026-12-22)

"Sacrifice three other creatures" was held only to a game's creatures divided by three (Akul the Unrepentant: 0.658
uses a seen copy on limited), a price of several artifacts, tokens or permanents to nothing at all (Glass-Cast Heart's
thirteen Blood: 0.806 uses), and WATERBEND {N} read as free. A player can't pay a cost without having the resources to
pay it fully (CR 118.3).

THE READING (`links/at_once.py`). An activation cost that asks two or more of something, or a waterbend, is a supply of
the link ("at once:..." in `spends`), read by every family in the one place they share (`impact.paced`):

- on each own turn the copy is out, a use comes at the family's own rate times the share of boards that hold the whole
  price THAT turn; the uses so far of the copies still out never pass the whole prices the best board so far held (each
  use gives N up; a copy that left takes its own uses with it);
- a use that comes once comes on the first turn its price is there;
- counted: your creatures (`Board.spread`; "other" leaves the card out), artifacts (`ways_to_cast.json`), nonland
  permanents and noncreature kinds (`board_counts.json`: Food, Treasure, Clue; limited only). A creature kind (three
  Rats) is held to your creatures: a bound, HIGH, QUICK PASS (row AO.1, `at_once.NARROWER_KIND`). No file counts
  Blood, four tokens or two enchantments by number: nothing is read, and the line says so (`at_once.NO_COUNT`);
- RULING (A): a kind ANOTHER ability of the card makes (Sai's Thopters, Samwise's and Peregrin Took's Food, Magda's
  Treasure, The Gold Saucer's) reads NOTHING with `at_once.OWN_MAKING`: the average deck's count is a figure for
  something else (the owner's rule of 2026-12-16). Two cases are not this: a price of PLAIN CREATURES keeps the board's
  count, and a card that BRINGS its whole price as it enters keeps its figure (Breya, Etherium Shaper .365 on the
  removal number; Feasting Troll King: a certain supply is a delay);
- what the card's own text makes at a rate the board has stays a delay (`supplies.Refill`), as it was;
- WATERBEND {N}: your lands and your untapped artifacts and creatures reach N (CR 701.67a: each pays one generic), on
  the turn the card arrives less its own mana. It still counts once (its word stays): LOW for one used every turn.

A price of one permanent, of mana alone, and a tap of several are unmoved.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: what taps for a waterbend neither attacks nor blocks; an artifact creature helps twice; a creature whose own
  cost is {T} still counts among the helpers of its own waterbend (Yue, the Moon Spirit, North Pole Patrol: by 2 to 3%);
  a creature kind is held to all your creatures; the uses keep the family's own turns, though only later turns can pay. Teysa (white), Preston
  (Illusion copies) and Sekki (Spirits by a replacement) make their own kind in a way ruling (A)'s test misses and stay
  in the row.
- LOW: a price of plain creatures on a card that makes more of them (Westvale Abbey, Turntimber Sower, Grim Reaper's
  Scythe) reads the average deck's creatures; so does a deck built to feed a price; a waterbend used each turn;
  creatures given up are missed for the rest of the game.
- NOTHING: a price the card's own other ability makes; Blood, tokens and enchantments by number; a noncreature kind on
  Brawl and Commander. An optional payment of energy the card never gives (Suppression Ray) is not mended here.
- NOT READ by this price: (a) a one-turn boost by an ability (`ability_boost_impact`: Ruthless Waterbender {2} stays
  .421); (b) a card that puts ITSELF back (`arriving_bodies.returns`: Sekki stays .995 on limited with .0004 uses, and
  reads 0 on Brawl); (c) a face turned by its price (the counted turning).

## Merged (2026-12-22)

- The merge gate on `38058ad39` (on main `d72f1250d`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 162 cards; events on 330 cards; removal_row on 146 cards; theirs on 539 cards; wipe_row on 1 cards; yours on 108 cards; label booleans on 2 cards; lanes on 1 cards; need pages (Commander board): 314 in order, 319 in values, 0 needs on one side only; need pages (Historic Brawl board): 186 in order, 188 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 162, events 330, gained 23, mana 2, removal_row 146, theirs 539, wipe_row 1, yours 108
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 20091; body 2860, boost 11039, death 6267, draw 33, labels 2, labels (link facts under a label only) 1257, leave 9808, mana 3, protection 23; loose or errored: 0
  - LINK VALUES: cards differing 290; body 167, draw 24, mana 2, removal 107; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1691; arrivals 112 cards, 379 cells (changed status 1, changed word 99, gained a figure 27, lost a figure 5, moved 54); boosts 157 cards, 331 cells (changed status 14, changed word 130, gained a figure 52, lost a figure 12, moved 30); card draw 23 cards, 69 cells (changed word 13, lost a figure 12, moved 12); cost changes 1 cards, 0 cells (changed word 1); counterspells 20 cards, 116 cells (changed word 19, gained a figure 17); creature body 1 cards, 3 cells (changed word 1, lost a figure 1); creature tokens' bodies 507 cards, 1023 cells (changed word 347, lost a figure 61, moved 304); creatures taken 1 cards, 9 cells (changed word 1, lost a figure 1); effect events 132 cards, 381 cells (changed word 14, gained a figure 109, lost a figure 5, moved 4); flash ambush 23 cards, 36 cells (changed status 1, changed word 22, gained a figure 9, moved 1); life 5 cards, 18 cells (changed word 3, lost a figure 3, moved 2); mana 2 cards, 9 cells (changed word 1, lost a figure 1, moved 2); protection 150 cards, 1737 cells (changed status 5, changed word 139, gained a figure 141, moved 16); removal 695 cards, 2151 cells (changed status 2, changed word 104, gained a figure 2, lost a figure 110, moved 579); second cast 17 cards, 69 cells (changed word 2, gained a figure 1, moved 15); taps 4 cards, 10 cells (changed word 3, gained a figure 2, moved 2); tokens 162 cards, 432 cells (changed status 1, changed word 2, lost a figure 1, moved 161); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 1 ['Run Away Together']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 314; per-card values changed 319; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 186; per-card values changed 188; commanders' need lists differ False
  - source stamp: equal (5ed7901cbd4d)
- CI's checks (run the way CI sees the machine): 9 suites done, 25623 tests passed (22145, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 70.0% (7,801), the land drop 0.4% (41), partly 26.2% (2,915), unread 3.5% (385), other 0.0% (0)
  - READ (nonland): 73.6% of play (7,842 of 11,142 cards)
  - PRICED (nonland): 59.7% of play (6,103 of 11,142 cards)
  - OWED (nonland): 0.2% of play (42 of 11,142 cards)
  - READ (lands): 87.1% of play (517 of 726 cards)
  - PRICED (lands): 81.2% of play (456 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 92.7% of play (5,612 of 6,832 cards)
  - limited: PRICED (nonland): 77.4% of play (4,399 of 6,832 cards)
  - limited: OWED (nonland): 0.2% of play (14 of 6,832 cards)
  - limited: READ (lands): 89.7% of play (308 of 394 cards)
  - limited: PRICED (lands): 84.1% of play (283 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 128 cards changed class (1.14% of play weight); covered +91 (0.89%), -35 (0.24%)
  - lands: 2 cards changed class (0.06% of play weight); covered +1 (0.00%), -0 (0.00%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
