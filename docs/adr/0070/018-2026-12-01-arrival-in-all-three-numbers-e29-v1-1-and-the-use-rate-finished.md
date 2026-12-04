## Amendment, 2026-12-01: arrival in all three numbers (E29 v1.1), and the use rate finished

Dan's rulings of 2026-11-30 and 2026-12-01:
- Arrival is fixed for all three numbers in this branch.
- Commander and Brawl carry limited's holding, marked stated, with the band recorded.
- The removal floors are re-fitted on the new scale: reported here, his to decide.

**What `Board.arrival` reads** (`impact.Arrival`, `data/arrival.json` from `e29_board_tables.py`):
the share of seen copies cast in each round of own turn t.
- An instant or sorcery cast on the opponent's turn counts on t.
- A flash permanent counts from the next own turn.
- The table is by class: creature, other permanent, instant or sorcery. A card's class is read
  from what it is while out (`arrival_class`).
- It is by mana value, 7 standing for 7 or more.
- A land is played, not cast, and keeps on curve.

Every number is now per **seen** copy. A deck's figure stays each card's × `cards_seen` / deck size.

**Cost features.** A cost feature shifts the first castable turn, and that turn indexes the table
as a mana value (Blasphemous Act castable on turn 5 reads the 5 row). Suspend's resolution turn
indexes it the same way.

**Sweeps.** Rule C's `timed_sweep_delay` is replaced by the class's own distribution from the first
castable turn. Each cast turn finds its own board, with the measured same-turn ratio 1.233 kept
(`sweep_timing_arrival.py`, `sweep-timing-arrival.txt`, method d):

| Unseen sets | Board per cast (found) | Arrival | Rule C | Per game (measured) | Arrival | Rule C |
|---|---|---|---|---|---|---|
| Twenty | 3.13 | 3.11 | 3.23 | 1.63 | 1.77 | 1.82 |
| Thirteen held out | 3.25 | 3.17 | 3.34 | 1.61 | 1.99 | 2.00 |

A sweep with an unread cost no longer takes the mean sweep turn: it takes its printed cost and the
table.

**Stays.**
- The stay reads limited's creature / other-permanent table by cast turn.
- Rocks, mana creatures, lands and planeswalkers keep their own curves: E29 tables them with other
  permanents.
- Brawl's and Commander's stays are their own engine curves, not split by cast turn.

**Mana.** `LIMITED.your_mana` is E29's mana with mana permanents (section D).

**The commander** is not drawn. `impact.on_curve(board)` gives it the turn its cost allows and its
own stay. No number in the tree is computed for the commander as a card today: `slot_budgets`
leaves commanders out, and `board_under` reads its statics.

**The use rate** (E28 v5.1) reads the arrival's turns. On each arrival turn the card's own mana
value is taken from the mana left, as E28 defines it. This is E28's definition, not the on-curve
patch it replaces.

**Checks** (`tests/mtg-utils/test_links_arrival.py`):
- **a. Use rate, limited**, turns with a use per turn out by cost 1 / 2 / 3 / 4+: 0.284 / 0.216 /
  0.172 / 0.102, against E28's 0.275 / 0.206 / 0.159 / 0.090. That is within the grid's held-out
  error (mean 0.034). Brawl reads 0.297 / 0.238 / 0.217 / 0.157; Commander 0.301 / 0.243 / 0.228 /
  0.170 (superseded by the seventh review's modelled 7+ rows: Brawl 0.297 / 0.238 / 0.213 /
  0.146, Commander 0.300 / 0.243 / 0.225 / 0.162).
- **b. A plain kill on limited**, per seen copy by mana value 1 to 6: 0.781 / 0.782 / 0.763 / 0.738
  / 0.674 / 0.658. Pooled by seen copies it is about 0.75, against E29's measured 0.722. It was 1.0
  on curve.
- **c. Turns out per seen copy** are within 8% of E29 section F (iii).

**The band** for Brawl and Commander (`data/arrival.json` `band`; the ratio of turns out to on
curve, mana value 1 → 6):

| Board | Class | No hold | Limited's hold (the point) | Twice the hold |
|---|---|---|---|---|
| Commander | Creatures | 0.74–0.97 | 0.66–0.75 | 0.49–0.50 |
| Commander | Instants and sorceries | 0.74–0.97 | 0.47–0.67 | 0.33–0.46 |

The point is read; the band is recorded and not read.
