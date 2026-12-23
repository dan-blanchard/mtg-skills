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

### Merged (DATE)

<CENSUS>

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
