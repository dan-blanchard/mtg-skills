## Amendment, 2026-12-01: the arrival round's remaining checks (round 17)

### The floors (report only; `Board.removal_floor` unchanged)

**Why 22 under became 43 under.** E18's figure was 22 of the 55 printed precons under the
Commander floor of 5, median about 5.6. Today main reads a median of 3.85, with 43 under.
- `slot-budgets` prints the same as my sum: `events` 3.5 / 3.8 / 2.7 for Abzan Armor / Death Toll
  / Grand Larceny on main, against my 3.60 / 3.84 / 2.75. So main's truth today is the lower
  figure.
- I ran the same sum on commits along main (`precon_removals_55.py`):

  | Commit | When | Median | Under the floor |
  |---|---|---|---|
  | 4eea6992 | just after the floor was set | 5.21 | 23 |
  | d478e167 | — | 5.16 | 26 |
  | 797d2e57 | the conservative repeat rule | 3.85 | 41 |
  | 3eb42bdc | main | 3.85 | 43 |

- The drop is the conservative repeat rule (63f2917d / 797d2e57, Dan's decision of 2026-11-29). A
  repeatable ability counts every turn only where its whole cost is read. It landed after the floor
  was set; the empty-last-turn fix moved nothing.

**E18's fit on the new scale** (`target_refit.py`, `target-refit-main.txt` / `-now.txt`). Six sets,
4.9M games. The tidy tables carry no deck list, so the other twenty sets cannot be read this way.
- Win rate against same-skill decks crosses zero at about 1.75–2 expected removals a game, on main
  and now alike.
- It gains up to about 3.5–4 (+0.8 to +1.0 points).
- Past 4 the figures are within their noise (+0.1 ± 0.5; 5 or more −1.6 ± 2.2, 2,000 games). No
  band significantly loses, so "more removal never hurts" holds, within the noise at the top.
- Limited's knee stays at about 2.

**What each candidate rule would set:**
- **(i) E18's method re-applied.** Limited's knee is about 2. E18 scaled it to Commander as 2 for
  each of three opponents, 6, set at 5 beside the precons' median of about 5. Today the median is
  3.96, so the same reasoning sits between 4 and 6.
- **(ii) Keep 5 and 2.** 43 of 55 precons sit under 5. Of the 20 Brawl ladder lists, 4 sit under
  2 (main 3; median 3.02 → 3.13).
- **(iii) The same share under the floor as at its setting** (0.42). That gives a Commander floor
  of 3.66 now (`floors-precons-brawl.txt`, which also holds the histogram).

### The mana number against real play

E21 rerun (`mana_compare_v2.py`, `mana-compare-main.txt` / `-now.txt`, six sets, 124 card-sets).

**Per cast**, as E21 took it: the same on main and now. Rank +0.56. Rocks 3.0 / 2.9, dorks 2.4,
land ramp 2.3, Treasure 1.3 / 1.4.

**Per seen copy, absolute** (new):

| Kind | Main | Now |
|---|---|---|
| Rocks | 4.12 | 2.32 |
| Mana creatures | 3.53 | 2.23 |
| Land ramp | 3.28 | 1.87 |
| Treasure | 1.68 | 1.39 |
| Permanent's mana once | 1.47 | 1.50 |
| Rank | +0.55 | +0.53 |

The remaining excess is E21's: the mana is there but not spent. Land ramp's L, the lands present,
is as predicted; its B, the mana spent, is not. Rocks and mana creatures match on the turns just
after the cast and part on later turns. That points at the spend rate, not the stay: both stays
are measured.

### Check a's cost-2 cell

0.216 against 0.206 measured, where the held-out error is 0.002.
- Reading the mana as E29's distribution instead of its mean gives 0.213. Cost 2's grid row dips at
  mana left 1, so a mean read between 0 and 2 overshoots.
- E28's own grid, applied to the measured turns out, reads 0.209.
- The last 0.004 is the number's turn mix against E28's actual turns out.
- So: within the grid's own in-sample error (0.003) plus the mean-for-distribution read. Fine, and
  the distribution read is a candidate change.

### Adventure spell faces

Now read: the spell face's own mana value and E29's `adventure` row. A mana value the table lacks
reads the instant-or-sorcery row. Bonecrusher Giant's Stomp; Murderous Rider 0.51 in limited.
