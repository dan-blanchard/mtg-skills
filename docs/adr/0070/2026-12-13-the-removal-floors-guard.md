## Amendment, 2026-12-13: the removal floor's guard: the tuner's own swaps never make it worse

A tuner decision, recorded here because the removal row's floor in events is this ADR's
(the amendment "the removal row is a floor in events, and each format has its board",
2026-11-28, and "the Commander floor's stopgap", 2026-12-03).

**The fault** (`~/mtg/tuner-work/cause-graph/drafts/explain-n160.md`). The swap loop
protected removal cards by CARD COUNT while the row's floor is in EXPECTED REMOVALS a game:
`job_room["interaction"]` is `min + 1 - current` cards, `count_jobs` moves it by one per add
or cut whatever the card is worth, and `slot_full` kept a removal card's slot only while that
room was above zero. So a weak interaction add "filled" a card of room and a strong removal
card's slot went to the theme. On main (scoring run N159) six precons start at or over the
floor and end under it by the tuner's own swaps (Blood Rites 3.760 to 3.622, Abzan Armor
4.214 to 3.306, Deep Clue Sea 3.982 to 3.394, Squirreled Away 4.503 to 3.623, Dance of the
Elements 4.236 to 3.451, Quandrix Unlimited 4.868 to 3.394).

**The ruling** (the owner, 2026-12-13, `drafts/rulings-digest.md`, "THE REMOVAL FLOOR'S
GUARD: NEVER MAKE IT WORSE"): "track expected removals as swaps land; a removal card can't
be cut, or swapped for a weaker one, if that would take the deck under the floor or, for a
deck already under, lower than it started; it does NOT force extra removal adds (the 3.76
floor is a stated stopgap, due to be re-measured)."

### What is built

- **One read.** `budgets.removal_worth(record, roles, board)` is what one copy adds to a
  deck's expected removals before the row's scaling: `removals_a_game` where the card holds
  a removal role (`REMOVAL_ROLES`), else nothing, counted once whatever roles it holds.
  `slot_budgets` sums it (no value moves), and the events row now also carries
  `events_exact` (its `events` unrounded) and `seen` (the share of the deck a game sees that
  scales a card's worth into it).
- **The running count.** `_tuner/removal_guard.RemovalGuard.of(budgets, deck_mana)` starts
  at the row's `events_exact` and is booked in `swaps.count_jobs`, the one place every add
  and cut is booked (a commit's cut and add, the recheck's drop and return, the settle-up's
  rebooking), at `removal_worth` times `seen`. `None` where the interaction row is not in
  events (no measured board): those formats run exactly as before.
- **The guard.** `RemovalGuard.refuses(lost, gained)`: never when the swap keeps or raises
  the count; else when the count would fall under the floor from at or over it, or, for a
  deck that started under the floor, under its start. `swaps.lowers_removal(cut, roles,
  add)` asks it where a swap is weighed. No rule adds removal to a short deck.

### Every site where a removal card can lose its slot or its worth (`_tuner/swaps.py` at the slice's commit)

| Site | What it did | What the guard does now |
|---|---|---|
| An upgrade's move onto the theme (`slot_full`, 1182; the move, 2391-2420) | a full job's slot went to the theme's add when no dearer than the job's; a removal card was kept only while the interaction row had card room | the move is not taken when the guard refuses it; the slot is left to the job's own add, weighed next |
| An upgrade's own add, in row or by a tribe's or need's fallback; a trim of an over-full row (a board wipe is removal too) (2433) | made whatever it was worth (Utter End to Path to Exile; Vona, Butcher of Magan to Tragic Slip) | refused: the cut is passed over, as a cut with no add is; a trim tries its next cut |
| A cut taken for an add already found: a fill for another row, the dead-weight drain, a closer, a combo piece, a meta core card (`take_cut` 1015, called at 2495; `take_lane_ok_cut` 1054, at 2498) | any cut the pools offered (Blood Rites' Vona for a ramp fill) | a refused cut is passed over; `take_cut` puts it back for a later issue, as it puts back a fill's skipped cuts |
| The recheck's repick for a dropped add (2630) | the next fuelled add from the same search | refused: the cut stays in the deck |
| The settle-up (`settle`, 2692; check at 2729) | could take a card ranked ahead that removes fewer | the card is refused as an unfuelled one is, and the next card ahead is tried |
| The fixing pass (`cut_ok`, 2196-2203) | could cut a land with a removal role (Boseiju, Who Endures) | the cut is read alone, as for an add of no removal: the pass picks its add after its cuts are allowed |
| The old land pass (2248) | cuts mana-only lands and basics only, so never a removal card | checked all the same |
| The fill pass (`take_fills`, 2524-2593) | pure adds | nothing to guard: an add only raises the count |
| Size cuts for an over-sized deck (`cuts.size_cuts`, called at `tune.py` 608) | a legality cut, before the loop, from the same cut queue | not guarded: a legality fix, not a swap (the backlog) |

### What stays a card count, and why

`job_room` (the row's `min + 1 - current`) still decides when the interaction job is full,
so when an upgrade's slot may be weighed for the theme, and `slot_full` still keeps a
removal card's slot while that room is above zero. Once the guard exists the count can no
longer make the deck's removal worse: whatever it lets through, the guard weighs in events.
Reading "full" in events as well (past the floor by the worth of the card leaving) would
let more removal slots go to the theme than today, a release the ruling did not ask for;
dropping the count's protection likewise. The smaller change keeps both and adds only
refusals.

### Order effects

The guard is checked as swaps land, against the count as it then stands, so an early cut
can be refused that a later add would have allowed. The loop does not revisit a cut it
passed over in the upgrade drain or a trim (those pools are consumed, as a cut with no add
is today); a cut passed over for an add already found is put back in its pool and offered
to the next issue, as a fill's skipped cuts always were. No second pass was built. The
recheck's drop of an unfuelled add can lower the count after later swaps were weighed with
it (an unfuelled add is no add); that drop is not refused (the backlog).

### The proof

- Tests (`tests/mtg-utils/test_tuner_removal_guard.py`), real cards on Commander's board and
  the public `propose_swaps`, each guarded result beside the loop's with the guard switched
  off: a weak interaction fill (Shock) then a theme move of Murder at the floor; an in-row
  downgrade under the floor (Murder to Shock); a deck under the floor refused Murder to Path
  to Exile alone and allowed it after a raise; a deck far over the floor still moves Murder
  onto the theme; an over-full wipe row's trim of Damn; a card-draw fill taking a lane slot;
  the settle-up; a format with no events row making the same swaps either way.
- Replay of main's recorded swaps (N159) on the six decks, no tuning
  (`~/mtg/tuner-work/cause-graph/impact/removal-floor-guard/replay_guard.py`,
  `replay-table.txt`): the guard starts at each row's own sum (the explain's starts) and
  refuses Blood Rites #3 (Vona for Black Market Connections), Abzan Armor #9 (Expel the
  Interlopers for Dusk // Dawn), Deep Clue Sea #24 (Organic Extinction for Cyclonic Rift),
  Squirreled Away #22 and #29, Dance of the Elements #1 (Shatter the Sky for Season of
  Weaving) and Quandrix Unlimited #22 and #25; with every other recorded swap made, the
  decks end at 3.8101, 4.0374, 3.8837, 3.9311, 4.0915 and 3.7701, each over the floor. What the
  loop then does instead is the coordinator's scoring run.
- The per-card values: the proof kit's full dump (this slice touches `budgets.py`), against
  main's baseline: see the slice's `verdict-*.txt` in the outputs folder.

### The review, the scoring run and two readings the owner ruled (2026-12-14)

Scoring run N161 (`~/mtg/tuner-work/w-2026-11-27/RUNS.md`; the tuner on the 55 precons with
the guard, against N159 = main) and the independent review
(`~/mtg/tuner-work/cause-graph/drafts/review-removal-floor-guard.md`), which rebuilt every
deck's rows before any swap and re-read them after all of a run's swaps: on main six final
proposals broke the ruling (Abzan Armor 4.214 to 3.306, Blood Rites 3.760 to 3.622, Deep
Clue Sea 3.982 to 3.394, Squirreled Away 4.503 to 3.623, Dance of the Elements, Quandrix
Unlimited); with the guard none of the 55 does. Nine decks' swaps change; they end at:
Abzan Armor 4.037, Blood Rites 3.895, Deep Clue Sea 3.942, Squirreled Away 3.992, Avengers
Assemble 4.144, Dance of the Elements 4.092, Deadly Disguise 4.335, Most Wanted 3.989,
Quandrix Unlimited 4.234. Guide cuts fall by five and guide adds by two (reported, never a
gate). A deck far over the floor still trims (Deadly Disguise cuts Dusk // Dawn where main
cut Fell the Mighty). The guard's running count equals the rows re-read on every deck, and
the rows themselves are unchanged on all 55.

The owner ruled two readings on that run (the rulings digest, "THE REMOVAL FLOOR'S GUARD,
TWO READINGS RULED", 2026-12-14):
- An upgrade to another card of the SAME job is refused like any other swap when the
  replacement reads fewer expected removals and the deck would end under the floor: Deep
  Clue Sea keeps Organic Extinction (6.48 opposing creatures a game on Commander) and does
  not add Cyclonic Rift (3.88); Fumigate stays and Wrath of God is not added.
- A deck that started under the floor and has been raised past it is held at the floor, not
  at its start: Most Wanted (2.80, raised to 4.15 by one added removal card) keeps Hex,
  since Hex for Swords to Plowshares would leave it at 3.75.

Knock-on cuts (the review): a refused cut is used up in the upgrade drain, which then
reaches deeper into its pool (Squirreled Away cuts Bastion of Remembrance and Maskwood
Nexus; Avengers Assemble cuts Kindred Discovery).

