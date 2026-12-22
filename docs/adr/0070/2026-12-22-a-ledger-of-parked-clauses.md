### Merged (DATE)

## A ledger of parked clauses

About 160 limited cards held a clause phase leaves unparsed, nearly each its own. Where such a clause is no number of ours (cards, damage, counters, tokens, life, mana, removal, a counterspell, a body's keyword), one row of `data/parked_ledger.json` says what it is: a learned kind, or a step another line carries (decisions 159 to 170; G493). A row is found by EQUALITY on phase's own parked name and text, spaces normalised, never by a pattern or a card's name; a clause under four words ("Otherwise") is keyed on its ability's whole text too. The recovery stage sets the row on the node (`parked_ledger.mark_parked_lines`, `parked_marks.ParkedLine`); the coverage classes read it (`ability_classes._with_ledger`), and the learned lines ask them which kinds a line carries (`ability_classes.ledger_kinds`); nothing else does: a test pins the six files that name the mark or its reader.

A counted line with a marked clause stays counted and takes the clause's learned kind beside it. A line that is only the clause is filed by it. A step of its own line (N21) is read only where that line is counted or learned; else the clause stays parked. A learned events line reads its ability's own uses (`effect_events_impact.unit_uses`), a turns line the card's turns in force, times the one condition value where the row states a condition. The table's digest stands in `parked_ledger.py`, so a changed row changes the tree store's key. When phase types a clause, `test_phase_still_parks_the_clause_canary` fails and the row goes.

Three new kinds: "moves a battle's defense counters" and "one more counter each time, for a turn" (gives you more), "mana of any color for some of your spells or abilities" (bends the rules; CR 609.4b).

31 rows on 26 cards. No number's figure moves (`slice-kit census` against `512dc1899`: 109,491 cells of the played pool, 0 differ; `impact/parked-ledger/census-fix.txt`). On limited 23 nonland cards go from partly to covered, 0.34% of play weight (`rows_quick.py`, then `proof-kit coverage` against the same rows with the marks stripped; `cov-fix.txt`).

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: Reiterating Bolt's copy (one a cast; it needs three energy the card does not make); Triskaidekaphobia ("loses the game" at every upkeep at the one condition value, though it takes a player, either one, at EXACTLY 13 life); Portent Tracker (a battle is rarely there).
- LOW: Flywheel Racer's mana, counted once for its limit.
- NOTHING: what the clause does once more within a use (two counters moved, five defense counters); the clauses a number prices, which wait for a typed form.
