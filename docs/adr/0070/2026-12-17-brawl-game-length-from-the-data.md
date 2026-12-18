## Amendment, 2026-12-17: Brawl's game length from the data

Slice L of `drafts/design-brawl-length-and-hold.md` (sections 1.1 and 5). The BRAWL board's
game length is set to the UPPER BOUND real play allows (at most 8.225 own turns; the true length can only be shorter), and the arrival model is re-run at it. This CHANGES WHAT
THE TUNER READS on `brawl` and `historic_brawl` decks, on purpose (the owner's decisions 42
and 43): it is a SCORED slice, and the scoring is the coordinator's.

### What changed

- `data/board_length.json` (new), written by
  `~/mtg/tuner-work/cause-graph/impact/brawl-length/brawl_length.py`, each input's sha256
  recorded and the file's digest pinned (`test_links_brawl_length.py`). It holds one board,
  `brawl`: `reaches`, `turns`, `cards_seen`, the time scale, a status for each, and
  Competitive Brawl's figures as INFO.
- `impact.board_length(name)`: the one loader, by board name. BRAWL's `reaches` and
  `cards_seen` are read from it; nothing else of the board moves. Commander's length stays in
  `impact.py` until its own slice adds a `commander` entry (M4).
- `data/arrival.json`: the 46 Brawl rows re-modelled at the new length by copies of E29's
  `e29_pool.py` and `e29_board_tables.py` with only their paths substituted. The known answer
  came first: the unchanged boards reproduce main's `arrival.json` byte for byte. Limited's
  and Commander's rows, `stay_by_cast_turn` and `limited_mana` are equal (asserted); the
  file's digest is pinned. BRAWL's arrival is now "modelled at Untapped's length: limited's
  hold (stated)".

### The bound, and why it is a bound

Untapped's Historic Brawl queue (`Play_Brawl_Historic`) shows 14.725031 cards a game (per
copy seen x 99, pooled; re-derived 14.7259). A game over T own turns shows 7 + T - 0.5 cards
on the play / draw average if nothing draws an extra card, so T <= 14.725031 - 6.5 = 8.225.
Tutored cards and extra draws count as seen, so the true length can only be shorter: it is
the data's UPPER BOUND (decision 43), not 7.28 with limited's unmeasured extra-draw rate. The
shape is the engine's game-end curve (E17) squeezed in time: `reaches[t] = R(t / k)`, R the
old curve read linearly between whole turns and falling to 0 at turn 21, k = 0.908206 by
bisection, stored at 6 places (sum 8.225030; the first turn under half stays 9).

Status marks: `cards_seen` measured; `reaches` and `turns` stated (an upper bound, the
engine's shape squeezed); the arrival rows modelled, limited's hold carried (stated).
Standard Brawl (the 60-card `brawl` format) reads Historic Brawl's figures, carried.
Competitive Brawl (Brawl_Ladder, 15.503 seen, at most 9.003 turns) is INFO: it has no board.

### What moves, on which boards

| read on BRAWL | before | after |
|---|---|---|
| turns / cards seen | 9.115 / 16.8 | 8.225 (an upper bound) / 14.725 (measured) |
| cast share creature 2 / other 5 / spell 3 | 0.903 / 0.767 / 0.791 | 0.895 / 0.720 / 0.748 |
| Gilded Lotus, mana made | 9.420 | 8.036 |
| Phyrexian Arena, cards gained | 2.327 | 2.050 |
| Elvish Visionary, cards gained | 0.858 | 0.851 |
| Murder, creatures removed | 0.729 | 0.687 |

Every family that reads `reaches`, `turns`, `cards_seen` or the arrival rows moves on BRAWL;
body presence carries limited's total and does not. Limited and Commander do not move. The
tuner reads BRAWL through the removal and board-wipe rows (`roles.is_interaction`,
`labels.removes_for_a_row`, `sweeps_for_a_row`) and the need pages (`tune.py`'s
`need_board`); the removal line still reads 0.16 only by rounding: 0.2 x a plain kill 0.7772 = 0.1554 (0.1626 before); Goblin Sharpshooter, Judith, the Scourge Diva and Synth Eradicator fall under it, and Olivia's Wrath crosses the wipe line on a rounding (per use 0.7449 -> 0.7465).

Rises: the haste arrival attack (Goblin Guide 1.139 -> 1.182) and the tapped-entry and shock-land prices (2 to 7%): with fewer cards seen a seen copy is likelier an opening-hand card and cast earlier, and a land likelier an early drop.

### BEFORE ANYTHING READS THIS

- Every figure is provisional until the slice's review re-derives it (T = 14.725031 - 6.5;
  `reaches[7]` = 0.751 + 0.7075 x (0.605 - 0.751) = 0.6477; one row's sum against
  `cast_by`; Gilded Lotus from the code's own formula).
- The length is a bound, not a measurement; only a turn-level source can check it.
- The existing Brawl test values were REPINNED from the code after this board change (the owner's
  decision 45; `repin/repin-table.tsv` by the tool, `repin/rest-table.tsv` by hand edit), each
  marked `# repinned: Brawl length 8.225 (slice L)`; the review recomputed 12 of a 30-value sample
  by hand, all equal. Comments beside them that still give 9.115-turn figures are marked as such.
- Slice H (the hold's level fitted to Untapped's end-of-game share) is next and moves these
  rows again; Commander takes its factors there, never Brawl's length.
- Scored by the coordinator: the Brawl tune diff (Lord of the Eagles) and the precon run.

## Merged (2026-12-18)

- Merged together with "The hold's level fitted to real play" (the owner's decision 46:
  the two Brawl changes scored as one; decisions 58 and 59 on the floors and the merge).
  The merge gate, the scoring and the owner's decision are recorded in that amendment's
  "Merged" section.

