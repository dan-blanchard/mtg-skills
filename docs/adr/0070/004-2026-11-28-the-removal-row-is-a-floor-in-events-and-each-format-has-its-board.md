## Amendment, 2026-11-28: the removal row is a floor in events, and each format has its board

Dan's fourth grilling of the day. The question was his own idea from the morning: judge a
template row by what its cards are expected to produce, not by how many there are.

**The measurement** (`~/mtg/tuner-work/cause-graph/e18-removal-target.md`). A deck's expected
removals a game is the sum of its cards' impact numbers times the share of the deck a game
sees. Over 4,912,879 17Lands games from six sets, comparing decks at the same player skill:
a deck expecting under one removal a game loses 0.6 to 1.5 points of win rate in every set,
the gain is in by two (+0.6), and in no set does more removal lose. So there is a floor and
no ceiling.

**Dan's decisions.**

- The removal row is a floor only. Nothing is trimmed, and no add is held back, for holding
  more removal.
- The floor is 2 expected removals a game in two-player formats, where it is measured, and 5
  in Commander, where it is scaled (two for each of three opponents is six; the printed
  precons hold a median of about five).
- The board-wipe row stays as built.
- Past the floor, an upgrade of a removal card may spend its slot on the plan (2026-11-29).
  The old ceiling also marked the row full, and a full job's upgrade moves onto the theme.
  With no ceiling at all that stopped, and plan-consistent adds fell by 24, 19 and 7 on the
  three precon sets. Dan's rule: the slot may go to the plan once the deck's expected removals
  are over the floor, whatever the card count; at or under the floor it never does.
- A counterspell, an Aura that neutralizes a creature in place, and removal of a permanent
  that is no creature each count as one removal toward the floor, until they have numbers of
  their own.

**What is built.** On a format with a measured board the interaction row reads
the board's floor (`Board.removal_floor`: Commander 5, Brawl 2, limited 2): the deck's interaction and
board-wipe cards' removals (`roles.removals_a_game`) times `Board.cards_seen` over the deck's
size, against the floor. The row keeps its card fields so every reader still works: `current`
is the card count, `min` the cards held plus the single removal spells that would close the
gap, `max` no ceiling (`budgets.NO_CEILING`), and `measure: "events"` / `events` /
`events_floor` carry the measure (`budgets.events_row` is the one test for such a row).
A wipe or a repeatable kill closes a gap faster than a kill spell. 22 of the 55 printed
precons sit under Commander's floor. `min + 1` is the card count from which the deck is past
the floor (the cards held, less the ones it could lose and still expect the floor, each
counted as the row's average member, plus one); `swaps.job_room` reads it. (Until
2026-11-29 it was a separate `plenty` field. The average is now taken over the row's own
members, but in Commander every sweep the board-wipe row counts also passes the
interaction row's label, so every wipe is a member too and the average is the same as
before; whether a wipe belongs in the interaction row is the owner's open decision.)

**A board for each format with one** (`impact.BOARDS`, `Format.board`). Commander's is the
measured engine board (E16: 199 four-player games for the boards, 1,339 for length). Brawl's
is new (E17: 216 two-player engine games between nine Competitive Brawl ladder lists; eleven
of the twenty lists could not be played and the pilot is weak): 9.2 own turns, 1.9 creatures
on your side, 1.4 on the opponent's. Brawl and Historic Brawl read it; Competitive Brawl has
no role rows and reads none. Sealed and draft read limited's.

**Each board carries its row lines** (`Board.removal_line`, `Board.wipe_line`). Commander's
are Dan's: 0.5 of a removal, a sweep of two creatures. Limited's are fitted to the measured
per-cast counts, as Dan asked (`impact/fit-limited-lines.txt`): 0.2, because every card
players evidently use as removal (111 of 116 measured above the per-cast noise) has a number
of 0.21 or more, and 0.75, because the sweeps measured to take about two creatures have 0.78
or more where the narrow ones have 0.42. Brawl takes limited's lines: on a board where an
opponent has 1.4 creatures no sweep reaches two.

**Stated, not measured:** the cards a Commander or Brawl game sees (scaled from limited's
draws), Commander's floor, and the one-removal count for answers the number does not reach.

**Measured against the guides** (reported, never a gate), plan line and guide adds on the 25,
the held-out twenty and the fresh ten. Before the floor (N51): 522, 417, 169 and 120, 109, 50.
The floor with no ceiling of any kind (N52, N53): 497, 398, 162 and 119, 103, 49. With the
slot rule (N55, what shipped): 508, 409, 163 and 123, 108, 49. Only 8, 9 and 5 swaps are the
floor being filled; the rest is removal slots that used to go to the plan and now stay.
