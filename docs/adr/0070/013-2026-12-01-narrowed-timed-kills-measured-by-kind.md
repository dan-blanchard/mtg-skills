## Amendment, 2026-12-01: narrowed timed kills, measured by kind

Dan's ruling of 2026-11-30 on the fourth review's M5 ("Measured by kind") replaces the part of his
first decision that kept main's reading for a narrowed timed kill. A narrowed timed kill (a spell,
the card's own enters trigger, an ability counted once; one target) is a plain timed kill times
its kind's measured per-game figure over a plain kill (`Board.timed_named`, `narrowing_kind`;
`narrow_kinds.py`, `narrow-kinds.txt` and `.json`, re-run with `per_game_casts.py` on the tidy
tables, `strict_only`). The rules for reading it:

- A figure above 1 is read as 1. That is the lane's own reading: a narrowing cannot make a kill
  better than a plain one. Mana value at most N measured 1.082, mana value exactly N 1.124.
- The flyer-only figure, 0.334, is thinly measured: 2 cards, 1,649 casts.
- A kind with no measurement takes 0.9384 (`timed_named_carried`). That is the measured kinds'
  figures, as read, averaged by castable games (0.9606 before the cap). It is carried from the
  measured kinds, not measured.
- A card naming several narrowings takes the smaller figure, not the product. The one measured
  several-narrowing card (four "non-" creature types, 1,792 casts) measured 1.02, against the
  smaller's 0.94 and the product's 0.78.
- A token naming every creature is no narrowing.
- With more opponents the figure f is raised by the chance one of the others holds a creature
  the narrowing names: `1 - (1 - f) * n ** (P - 1)`. Here n is the chance an opponent's board
  holds none (`Board.none_named`, its measured empty-board share counted) and P is the number of
  opponents. On Commander's board flyer-only becomes 0.56.
- A kill only of a creature in combat (attacking, blocking, either) keeps main's reading. The
  kills rule cannot see it (`end-turn-check.txt`).
- Untimed narrowed links keep the share of creatures named.

Measured and not built (M6, `m6_combat_kills.py`, `m6-combat-kills.txt`): the combat-only kills
measured by the combat kills they add. On the cast turns, the opponent's creatures killed in
combat are compared with matched turns on which no instant or sorcery was cast: same player's
turn, turn number, attackers and blockers. Per game over a plain kill:

| Kind | Matched on attackers and blockers | Matched on attackers alone | Cards |
|---|---|---|---|
| attacking or blocking | 0.763 | 0.913 | 7 |
| attacking | 0.912 | 0.854 | 3 |
| blocking | 0.361 | 0.674 | 2 |

The figure depends on which turns are matched; blocking moves the most. Exiles in combat add no
combat kills, and the kills rule sees them already.

Against main (`impact/measured-values-diff-16-review.txt`, `impact/measured-values-rowcause.txt`):

| Board | Removal row | Wipe row |
|---|---|---|
| Commander | 4,711 to 4,825 | 627 to 612 |
| Brawl | 4,815 to 4,917 | 572 to 566 |
| limited | 4,847 to 4,921 | 657 to 582 |
