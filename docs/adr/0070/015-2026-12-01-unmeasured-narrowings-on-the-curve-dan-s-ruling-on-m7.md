## Amendment, 2026-12-01: unmeasured narrowings on the curve (Dan's ruling on M7)

Dan's ruling of 2026-11-30 on M7 replaces the measured kinds' average (0.9384) of the earlier
"Measured by kind" ruling. It covers narrowed timed kills (`Board.timed_names`):

- **A kind with no measurement of its own** takes the curve `1 - (1 - s)^k`. Here s is its share
  of the opposing creatures on that board (`Board.names`), and k is 6.62: fitted on the measured
  kinds, each capped at 1, weighted by castable games (`m7_m8.py`, `m7-m8.txt`).
- **Flyer-only takes the curve.** Its 0.334 is recorded as confounded and not read
  (`TIMED_NAMED_CONFOUNDED`): both its cards have a use from the hand that is not a cast.
- **A measured kind keeps its figure**, capped at 1.
- **With more than one opponent**, the opponents' creatures are taken together: the curve becomes
  `1 - (1 - s)^(k x opponents)`, and a measured figure f becomes `1 - (1 - f)^opponents`. That
  never puts a measured kind below its one-opponent figure. This replaces
  `1 - (1 - f) * n^(P-1)` and is stated for Commander.
- **Stated shares.** Where s is itself a stated default (`one_subtype`, `other_narrowing`), the
  result is stated too: `Board.names_stated` gives it, and the row-cause file marks it "[s stated]".
- **Unchanged:** combat-only kills and untimed narrowed links.

The thirty kinds with the most cards, with their s and their figure on each board, are in
`m7_kinds_table.py` / `m7-kinds-table.txt`.

Against main (`impact/measured-values-diff-18-review.txt`, which still holds round 11's partial
use rate):

| Board | Removal row | Wipe row |
|---|---|---|
| Commander | 4,711 to 4,781 | 627 to 645 |
| Brawl | 4,815 to 4,874 | 572 to 600 |
| limited | 4,847 to 4,867 | 657 to 614 |
