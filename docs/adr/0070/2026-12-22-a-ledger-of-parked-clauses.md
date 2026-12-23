**Ended by the amendment of 2026-12-23** ("our parser reads the line, or nobody does"): a row said one card's clause by hand in our words, which is no reading; the table and its module are deleted and its clauses are unread again.

## Merged (2026-12-22)

- The merge gate on `5227e8f75` (on main `e6ebecc18`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 10981; boost 10981; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1059; boosts 497 cards, 1394 cells (changed status 5, changed word 375, gained a figure 255, lost a figure 2, moved 105); cost changes 40 cards, 0 cells (changed word 40); creature body 271 cards, 969 cells (changed status 178, changed word 30, gained a figure 149, moved 150); effect events 254 cards, 753 cells (changed word 21, gained a figure 163, moved 77); mana 5 cards, 0 cells (changed word 5); protection 5 cards, 27 cells (changed status 2, changed word 3, gained a figure 2, moved 2); second cast 4 cards, 30 cells (changed word 4, gained a figure 4); cards whose readout raised: base 6, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (85bb61af480c)
- CI's checks (run the way CI sees the machine): 9 suites done, 24203 tests passed (20725, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 68.6% (7,646), the land drop 0.3% (35), partly 27.2% (3,027), unread 3.9% (434), other 0.0% (0)
  - nonland, play-weighted: covered 71.3%, the land drop 1.8%, partly 23.7%, unread 3.2%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 71.9% (522), partly 23.6% (171), unread 3.2% (23), other 0.0% (0)
  - READ (nonland): 73.1% of play (7,681 of 11,142 cards)
  - PRICED (nonland): 60.1% of play (6,050 of 11,142 cards)
  - OWED (nonland): 2.6% of play (344 of 11,142 cards)
  - READ (lands): 87.6% of play (532 of 726 cards)
  - PRICED (lands): 83.2% of play (479 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 89.0% of play (5,375 of 6,832 cards)
  - limited: PRICED (nonland): 73.1% of play (4,187 of 6,832 cards)
  - limited: OWED (nonland): 4.8% of play (291 of 6,832 cards)
  - limited: READ (lands): 92.3% of play (314 of 394 cards)
  - limited: PRICED (lands): 86.8% of play (291 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 215 cards changed class (1.46% of play weight); covered +199 (1.40%), -3 (0.01%)
  - lands: 1 cards changed class (0.00% of play weight); covered +1 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Gated as one stack of seven slices (B6b, BB's back faces, B8c, the first sweep, the ways' counted inputs, bodies-2, the ledger): the figures above are the stack's. A separate check compared every figure of the played pool with the slice it came from: the stack is the sum of its slices. Read no longer, on purpose: Traitorous Blood (its pump lands on the stolen creature), Saurian Explorer and Svella, Ice Shaper (a permanent that taps for mana later is no filter).

## A ledger of parked clauses

About 160 limited cards held a clause phase leaves unparsed, nearly each its own. Where such a clause is no number of ours (cards, damage, counters, tokens, life, mana, removal, a counterspell, a body's keyword), one row of `data/parked_ledger.json` says what it is: a learned kind, or a step another line carries (decisions 159 to 170; G493). A row is found by EQUALITY on phase's own parked name and text, spaces normalised, never by a pattern or a card's name; a clause under four words ("Otherwise") is keyed on its ability's whole text too. The recovery stage sets the row on the node (`parked_ledger.mark_parked_lines`, `parked_marks.ParkedLine`); the coverage classes read it (`ability_classes._with_ledger`), and the learned lines ask them which kinds a line carries (`ability_classes.ledger_kinds`); nothing else does: a test pins the six files that name the mark or its reader.

A counted line with a marked clause stays counted and takes the clause's learned kind beside it. A line that is only the clause is filed by it. A step of its own line (N21) is read only where that line is counted or learned; else the clause stays parked. A learned events line reads its ability's own uses (`effect_events_impact.unit_uses`), a turns line the card's turns in force, times the one condition value where the row states a condition. The table's digest stands in `parked_ledger.py`, so a changed row changes the tree store's key. When phase types a clause, `test_phase_still_parks_the_clause_canary` fails and the row goes.

Three new kinds: "moves a battle's defense counters" and "one more counter each time, for a turn" (gives you more), "mana of any color for some of your spells or abilities" (bends the rules; CR 609.4b).

31 rows on 26 cards. No number's figure moves (`slice-kit census` against `512dc1899`: 109,491 cells of the played pool, 0 differ; `impact/parked-ledger/census-fix.txt`). On limited 23 nonland cards go from partly to covered, 0.34% of play weight (`rows_quick.py`, then `proof-kit coverage` against the same rows with the marks stripped; `cov-fix.txt`).

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: Reiterating Bolt's copy (one a cast; it needs three energy the card does not make); Triskaidekaphobia ("loses the game" at every upkeep at the one condition value, though it takes a player, either one, at EXACTLY 13 life); Portent Tracker (a battle is rarely there).
- LOW: Flywheel Racer's mana, counted once for its limit.
- NOTHING: what the clause does once more within a use (two counters moved, five defense counters); the clauses a number prices, which wait for a typed form.
