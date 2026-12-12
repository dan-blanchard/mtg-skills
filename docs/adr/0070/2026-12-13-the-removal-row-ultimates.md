## Amendment, 2026-12-13: the removal row: a planeswalker's ultimate is no removal for the template

On a format with a measured board the template's interaction row counts a deck's removal by
the strict label over the leave links (`labels.removes_for_a_row`), and holds the deck to a
floor in events (`roles.removals_a_game`, `Board.removal_floor`). The slice before this one
took a planeswalker's ultimate out of the BOARD-WIPE row (the amendment "the board-wipe row: a
planeswalker's ultimate and a rider are no board wipe"); the owner has ruled the same for the
removal row. This slice builds that ruling on the row, its events and its search, and fixes
the one known misread of the `ultimate` fact. No key, lane, job read or per-card number
moves. Outputs: `~/mtg/tuner-work/cause-graph/impact/removal-row-ultimates/` (the light
checks `walkers.py`, `decks.py` and `tops.py` with their outputs, the kit's full dump of the
last code commit and its verdict against main 40cf5d5c's baseline `kit/baselines/dd208ce1…`).
Card texts are `kit/card.sh`; rule texts `rules-lookup` on the 2026-06-19 rules file.

### The decision it builds (quoted from the rulings digest)

- "ULTIMATES ARE OUT OF THE REMOVAL ROW TOO (the owner, by picker, 2026-12-13: "Out of the
  removal row too (Recommended)"). A planeswalker's ultimate does not make a card count
  toward the removal row, matching the board-wipe row (...); the card stays in the label and
  the removal number; a walker whose non-ultimate ability removes still counts."

### 1. The row (0601033c)

`labels.removes_for_the_row(link)`: a removal link (`labels.removes`) that is no
planeswalker's ultimate (`DeathLink.ultimate`, `reads.is_ultimate`). It is the one test the
rows share: the wipe row's `sweeps_for_the_row` now reads it (a sweep, `removes_for_the_row`,
no rider), and so do the removal row's two arms, `creature_removals` (the number the row
judges against `Board.removal_line`: `impact(card, board, "theirs",
accepts=removes_for_the_row)`) and `takes_another_permanent` (a noncreature permanent taken
outright, counted by the label alone). All of a walker's loyalty abilities share one ability
key (`Name|loyalty`), so the number reads the best of the abilities that are left: the line
is judged on what still counts. The interaction search's filter is the row
(`roles.is_interaction`), so the search follows.

Cards leaving the row (the kit's `pool.json`, one card per oracle_id; each read with
`kit/card.sh`, each one's only removal link its ultimate, cost against printed loyalty):

| board | leave | cards |
|---|---|---|
| Commander | 11 | Elspeth Tirel ([-5]/4), Gideon Blackblade ([-6] "Exile target nonland permanent"/4), Gideon, Champion of Justice ([-15]/4), Gideon, the Oathsworn ([-9]/4), Liliana, Death's Majesty ([-7]/5), Liliana, the Necromancer ([-7]/4), Lord Windgrace ([-11]/5), Rowan, Scholar of Sparks // Will, Scholar of Frost (Will's [-7]/4), Sivitri, Dragon Master ([-7]/4), Sorin, Lord of Innistrad ([-6]/3), Space Beleren ([-5]/3) |
| Brawl, limited | 13 | the same, and Sorin the Mirthless ([-7] "13 damage to any target"/4) and The Royal Scions ([-8]/5), which were in neither Commander row |

The brief's 12 / 14 / 14 counted Dakkon, Shadow Slayer, whose [-3] is no ultimate after
item 3 (below): he stays in every row, as on main. Commander-legal: all of them.

THEY STAY by another removal link (the number from the non-ultimate links alone against the
board's line, Commander / Brawl / limited; the line about 0.434 / 0.163 / 0.156): Ajani
Vengeant ([-2] 3 damage: 0.701 / 0.641 / 0.574), Ajani, Nacatl Pariah // Ajani, Nacatl
Avenger ([0]: 0.528 / 0.460 / 0.425), Angrath, Minotaur Pirate ([+2]: 1.288 / 0.940 /
0.886), Chandra Nalaar ([-X]: 0.763 / 0.702 / 0.612), Chandra, Bold Pyromancer ([-3]: 0.661
/ 0.566 / 0.458), Chandra, Flame's Fury (2.203 / 0.862 / 0.994), Chandra, Pyrogenius (0.695
/ 0.587 / 0.491), Chandra, the Firebrand ([+1]: 2.058 / 0.727 / 0.811), Liliana of the Veil
([-2] "Target player sacrifices a creature.": 0.869 / 0.835 / 0.806), Liliana, Dreadhorde
General ([-4]: 2.748 / 1.075 / 0.888), Nicol Bolas, God-Pharaoh ([-4]: 0.714 / 0.581 /
0.502), Ral, Caller of Storms ([-2]: 0.760 / 0.566 / 0.458), and Nicol Bolas, Planeswalker by
the label alone ([+3] "Destroy target noncreature permanent.", number 0).

### 2. The events (ccc466a9)

`roles.removals_a_game` reads the same two arms: the card's `creature_removals`, and one
event for a card counting less than one whose `takes_another_permanent` holds. Both read
`removes_for_the_row` since item 1, so an ultimate adds no event and the card's other removal
links keep counting; item 2 adds no code beyond the docstring and a test. A card that left
the row also leaves the floor's sum, which counts only the cards in the interaction or
board-wipe role. The stayers' events fall on Commander: Ajani, Nacatl Pariah 1.877 to 0.528,
Angrath 2.213 to 1.288, Chandra Nalaar 0.827 to 0.763, Chandra, Bold Pyromancer 0.827 to
0.661, Liliana of the Veil 1.0 to 0.869 (her [-6] piles took noncreature permanents and gave
her the one event), Nicol Bolas, God-Pharaoh 2.050 to 0.714, Ral, Caller of Storms 6.374 to
0.760.

UNCHANGED: `impact(card, board, side)`, the removal number the need pages, the kit's `pool.json`
"theirs" and the label views read; `labels.is_removal` and the `removal-label` preset.

THE SCORING DECKS (`decks.py`, read only; budgets as the tuner builds them, commanders
excluded): three hold a mover, none holds a stayer whose events changed.

| deck | mover | row cards | events (floor 3.76) | `min` |
|---|---|---|---|---|
| Blood Rites (LCC) | Sorin, Lord of Innistrad | 10 to 9 | 3.76 to 3.57 | 10 to 10 |
| Graveyard Overdrive (M3C) | Liliana, Death's Majesty | 17 to 16 | 5.9 to 4.7 | 11 to 13 |
| Eternal Might (DRC) | Liliana, Death's Majesty | 11 to 10 | 4.3 to 3.2 | 10 to 13 |

Eternal Might now reads short of the floor (it was over it); Blood Rites sat at the floor
(3.76002, shown rounded down as 3.7, `min` = `current` = 10) and now reads short (3.57, 9
cards against `min` 10); Graveyard Overdrive stays over it. Karn, Living Legacy's events
also go to 0 (0.241 / 0.123 / 0.125 before, from its [-7] emblem); it is in no removal or
wipe row on either tree, so no deck's floor counts it.

### 3. Dakkon, Shadow Slayer's misread (363ef553)

"Dakkon enters with a number of loyalty counters on him equal to the number of lands you
control." (printed loyalty 0). CR 306.5b: "A planeswalker has the intrinsic ability "This
permanent enters with a number of loyalty counters on it equal to its printed loyalty
number." This ability creates a replacement effect (see rule 614.1c)."; CR 614.1c: "Effects
that read "[This permanent] enters with . . . ," ... are replacement effects." The read
compared his [-3] "Exile target creature." with the printed 0 and called it an ultimate.
`reads.is_ultimate` now answers no for every ability of a walker printed with no loyalty of
its own whose own replacement puts every loyalty counter on it as it enters
(`reads.entering_put`, moved unchanged from `links.supplies`, which now imports it): its
starting loyalty is no fixed printed number. On the whole bulk the read reaches two walkers:
Dakkon ([-3] and [-6]) and Jeska, Thrice Reborn, which had no ultimate before. A walker
printed above 0 that enters with ADDITIONAL counters keeps its ultimate (the review's
finding, the coordinator's G123): Ral, Monsoon Mage // Ral, Leyline Prodigy ([-8] "Exile the
top eight cards of your library. ...", printed 2, "Ral enters with an additional loyalty
counter on him for each instant and sorcery spell you've cast this turn.") needs six such
spells to pay it on arrival, so it is an ultimate by the read's own definition, as
`deaths.ability_cost`'s loyalty wait already reads him. Dakkon's row
answers are main's on every board (his -3 counted there before this slice; item 1 alone
would have taken him out).

### 4. The `removal-label` preset

It is the label's membership (`labels.is_removal`: any removal link), which the ruling keeps
("the card stays in the label"), and it is read only as the interaction search's prefilter
(`roles.ROLE_SEARCH`), whose filter is the row. Left as it is: an ultimate-only walker stays
in the preset and the filter drops it. (The `sweep-label` preset reads the row's test, as the
wipe slice built it.)

### 5. For the record, no change

The walkers in a removal row whose largest minus is no ultimate by the read and holds a
removal link the row counts (`tops-363ef553.txt`): 34 cards, on 31 of them the row needs
that ability on every board (The Eternal Wanderer's [-4], Ugin, the Ineffable's [-3],
Teferi, Time Raveler's [-3], The Wandering Emperor's [-2], Gideon Jura's [-2], Elspeth,
Storm Slayer's [-3], Kaya, Bane of the Dead's [-3], ...). Each can be paid the turn the walker
arrives, the read's own line.

### Proof

The kit's full dump of the last code commit (`363ef553/`) and its verdict against main's
baseline (`verdict-363ef553-vs-main.txt`): "VERDICT: TUNER-READ VALUES MOVED (scoring run
needed): removal_row on 13 cards", the cards of item 1's table, every one from in to out
(Commander 11, Brawl 13, limited 13); no number on any card or board, no wipe-row answer,
lanes 0 of 35,447 cards, need pages 503 (Commander) and 342 (Historic Brawl) with none
changed, the table scan 31 rows ok; the link facts differ on one card, Dakkon, Shadow
Slayer, whose [-3] exile link's `ultimate` goes from true to false. The light checks agree:
`walkers-0601033c.jsonl` equals by hand the row and events main's `walkers-main.jsonl`
computes with every ultimate link left out, and every per-card number is main's.

Tests (`tests/mtg-utils/test_links_removal_row_ultimates.py`, through the testkit, no new
snapshot name): a walker in the row only by an ultimate is out on every board and keeps the
label and its number (Sorin, Lord of Innistrad; Lord Windgrace; Elspeth Tirel); a walker
whose other ability removes stays (Liliana of the Veil; Nicol Bolas, Planeswalker); the
events floor counts no ultimate (Sorin, Lord of Innistrad; Liliana of the Veil); Dakkon,
Shadow Slayer has no ultimate and stays in the row, and Ral, Monsoon Mage // Ral, Leyline
Prodigy keeps his. With `removes_for_the_row`'s `not link.ultimate` removed, the first and
third fail; with `is_ultimate`'s entering-loyalty check removed, Dakkon's two fail; with its
printed-0 condition removed (any entering replacement), Ral's fails. ruff,
format and `ty` are clean. CI's checks the way CI sees the machine ran on the builder's last commit (`ci-e4112f6f.txt` in
the slice's folder) and again, with the review's fix, on 1e88c134 (scoring run N160's
`tools/ci-N160.log`: 15,172 passed, every skill suite passed); the standing checks on
e4112f6f (PASS).

The simplify pass (one reviewer) found the test's removal-link helper re-implemented
`labels.removal_links` (fixed) and that `deaths`' loyalty wait asks the starting-loyalty
question its own way (the backlog).

### The scoring run, the fault it exposed, and the rebase (2026-12-13 and 12-14)

Scoring run N160 on this slice (against N159 = main) changed four decks: Eternal Might (DRC)
and Blood Rites (LCC), which hold a walker in the row only by its ultimate, read short of
the floor; Death Toll (DSC), where Liliana, Death's Majesty is a proposed add that no longer
supplies removal; Sultai Arisen (TDC), by the interaction search's results. Blood Rites then
cut Damn for a theme card and ended at 2.50 expected removals against 3.76: not this
slice's fault but the swap loop's, which protected removal by card count
(`~/mtg/tuner-work/cause-graph/drafts/explain-n160.md`). The owner had the guard fixed first
(ADR-0070's amendment "the removal floor's guard: the tuner's own swaps never make it
worse", merged as main f4e5f213); this slice was then rebased onto it with no conflict.
The merge-gate dump of the rebased code against that main's baseline equals the slice's own
verdict (the removal row on 13 cards, Dakkon's `ultimate` the one link fact, nothing else),
and CI's checks pass on it (`ci-8424ac81.txt`: 15,181 passed, every skill suite passed).
Scoring run N163 (quick, against N162 = main with the guard): the same four decks change and
no proposal ends under the floor by the tuner's own swaps: Blood Rites, now short (3.5
against 3.76), adds Orcish Bowmasters for it, keeps Damn and upgrades Return to Dust in the
row (Generous Gift); Eternal Might adds Orcish Bowmasters and loses Roaming Throne and Cover
of Darkness to the two interaction swaps; Death Toll keeps Haywire Mite (Liliana, Death's
Majesty, an add there, supplies no removal now); Sultai Arisen upgrades Putrefy in the row.

