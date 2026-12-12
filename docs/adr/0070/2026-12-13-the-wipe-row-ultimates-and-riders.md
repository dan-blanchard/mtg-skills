## Amendment, 2026-12-13: the board-wipe row: a planeswalker's ultimate and a rider are no board wipe

On a format with a measured board the template's board-wipe row counts a deck's sweeps by
the strict label over the leave links (`labels.sweeps_for_a_row`; its search is the
`board-wipe` and `sweep-label` presets filtered by the same answer, `roles.ROLE_SEARCH`).
The board-wipe census (`~/mtg/tuner-work/cause-graph/drafts/design-wipe-label.md`, section
5, "already live"; `impact/wipe-label/`) found two shapes the row counted that are no board
wipe, and the owner ruled both. This slice builds those two rulings on the ROW and its
search and nothing else: no key, no lane, no job read, no removal-row answer, no number.
Outputs: `~/mtg/tuner-work/cause-graph/impact/wipe-rows/` (the light checks `rowcheck.py`
and `ultremoval.py`, the pure comparisons `moves.py` and `decks.py`, the kit's full dump of
the last code commit and its verdict against main 7c2d7936's baseline
`kit/baselines/8b0be99d…`). Card texts are `kit/card.sh`; rule texts `rules-lookup` on the
2026-06-19 rules file.

### The decisions it builds (quoted from the rulings digest, "THE BOARD-WIPE FAMILY'S BOUNDARIES")

- "(1) A PLANESWALKER'S ULTIMATE IS OUT OF THE BOARD-WIPE ROW (Liliana, Death's Majesty's
  [-7]; Elspeth Tirel's [-5] ...): the card stays in the label. His words: "Out of the row
  (Recommended)"."
- "(2) A SAME-NAME OR ATTACHED-TO-IT RIDER MAKES NO BOARD WIPE (Echoing Ruin, Echoing Calm,
  Echoing Truth; Turn to Slag; Hakim; Witchbane Orb): single-target removal by their main
  effect; out of the wipe row's noncreature arm and the wipe searches. His words: "No:
  single-target removal (Recommended)"."

Rulings (3) (one combat's creatures) and (4) (own-token cleanups) of the same entry belong
to the key slices and are not built here.

### The row's test (26c69760, 3c4a3082)

`labels.sweeps_for_the_row(link)`: a sweep (`labels.sweeps`, unchanged) that is not made by
a planeswalker's ultimate (the link's `ultimate` fact, `reads.is_ultimate`: a loyalty
ability whose cost takes more loyalty than the card's printed loyalty; CR 306.5b, "A
planeswalker has the intrinsic ability "This permanent enters with a number of loyalty
counters on it equal to its printed loyalty number."", and CR 606.4, "The cost to activate
a loyalty ability of a permanent is to put on or remove from that permanent a certain
number of loyalty counters") and is no rider (the new fact below). `sweeps_for_a_row` reads
it in both arms (the noncreature arm counted by the label alone, and the arm measured by
the number against `Board.wipe_line`), and the `sweep-label` preset's concept arm reads it,
so the search follows the row. The label, `sweeps`, keeps both shapes: the facts dump's
label booleans do not move.

### The fact `DeathLink.rider` (3c4a3082)

Whether the permanents a link takes are only a rider on one object, read by structure from
the instruction's filter in one shared read, `reads.sweep_rider`: `same_name` where the
filter carries phase's `SameNameAsParentTarget` ("Destroy target artifact and all other
artifacts with the same name as that artifact" — Echoing Ruin), `attached` where it
carries an `AttachedTo` whose `to` is one object or player: a declared target ("Destroy all
Equipment attached to that creature" — Turn to Slag), the card itself ("Destroy all Auras
attached to Hakim"), a player ("destroy all Curses attached to you" — Witchbane Orb), a
recipient, or a `Host` whose filter is a reference ("and all Equipment attached to that
creature" — Eaten by Spiders: `Host{ParentTarget}`). An Equipment or an Aura is attached
to one object (CR 301.5c: "An Equipment can't equip more than one creature"; CR 303.4d:
"An Aura can't enchant more than one object or player"). A `Host` whose filter is a
population (`Host{Typed}`: End Hostilities' "all permanents attached to creatures") is no
rider, and an `Or` is a rider only where every arm is: End Hostilities' "Destroy all
creatures and all permanents attached to creatures" sweeps every creature, so it is no
rider (on main its link reaches one, `AttachedToHost`; the link-gap slice in review reads
it as reaching all, and the row then counts it). Filled where an instruction's link is
built (`deaths._death_link`'s `rider`), the one change to `deaths.py`.

On the whole bulk (3c4a3082): 41 links carry a rider, every one of the two shapes: 16
same-name sweeps (Echoing Ruin, Echoing Calm, Echoing Truth, Echoing Decay, Bile Blight,
Maelstrom Pulse, Detention Sphere, Declaration in Stone, Legion's End, ...), 6 attached
sweeps (Turn to Slag, Blastfire Bolt, Fires of Mount Doom, Awaken the Sleeper, Hakim,
Loreweaver, Witchbane Orb), and 19 attached links that reach one (Eaten by Spiders, Soul
Nova, Word of Undoing, Orzhov Charm): a fact only, no row reads a link that reaches one as a
sweep.

### What moved (the kit's full dump `wipe-rows/3c4a3082/`, `verdict-3c4a3082-vs-main.txt`)

Only `wipe_row` answers, on 23 cards, every one from in to out; no number, no removal-row
answer, no lane, no need page; the link facts differ on 9,850 cards and on 0 with `rider`
dropped (`facts-but-rider.txt`); the table scan 31 rows ok.

| board | ultimates out | riders out | total |
|---|---|---|---|
| Commander | 10 | 9 | 19 |
| Brawl | 12 | 8 | 20 |
| limited | 13 | 9 | 22 |

ULTIMATES (each read with `kit/card.sh`; each sweep its walker's ultimate by the read):
Liliana, Death's Majesty [-7] (loyalty 5), Elspeth Tirel [-5] (4), Gideon, Champion of
Justice [-15] (4), Gideon, the Oathsworn [-9] (4), Nicol Bolas, God-Pharaoh [-12] (7), Ral,
Caller of Storms [-7] (4), Sivitri, Dragon Master [-7] (4), Space Beleren [-5] (3) on every
board; Ajani, Nacatl Avenger [-4] (3) on Commander and limited; Chandra Nalaar [-8],
Chandra, Bold Pyromancer [-7], Chandra, Flame's Fury [-8], Chandra, Pyrogenius [-10] on
Brawl and limited; Angrath, Minotaur Pirate [-11] (5) on Commander only. TWO STAY by another
sweep: Liliana, Dreadhorde General ([-4] "Each player sacrifices two creatures of their
choice", loyalty 6) on every board, and Angrath on Brawl and limited by his [+2] ("1 damage
to target opponent or planeswalker and each creature that player ... controls"), which
does not take Commander's line (the design counted him as staying there: 9, not 10). Dakkon,
Shadow Slayer's misread [-3] is no sweep and in no wipe row: no effect.

RIDERS: Echoing Ruin, Echoing Calm, Turn to Slag, Blastfire Bolt, Fires of Mount Doom,
Awaken the Sleeper, Hakim, Loreweaver and Witchbane Orb on every board, by the noncreature
arm; Echoing Truth on Commander and limited (it was in no Brawl row), by the arm the number
measures (it can name a creature). Awaken the Sleeper, Blastfire Bolt and Fires of Mount
Doom are not named in the ruling and are its attached-to-it shape. Simple's "Destroy all
Auras and Equipment" is no rider and stays.

THE SEARCH: the `sweep-label` preset's membership, computed from the dumped facts with the
concept arm's own test, goes from 1,186 to 1,151 cards: the 23 movers' and the label's other
ultimates and riders in no row (Ajani Vengeant's land sweep, Maelstrom Pulse, Detention
Sphere, Bile Blight). Every row leaver is out of the preset but Angrath, whose [+2] keeps
him there; the search's filter (`is_board_wipe`, the row) drops him on Commander.

THE REMOVAL ROW is unchanged, as the ruling asks; for the record
(`ultimates-removal-row-main.txt`), of the 27 cards with an ultimate removal link, 14 are in
the limited and Brawl removal rows only by it and 12 in Commander's (Elspeth Tirel, Gideon
Blackblade, Liliana, the Necromancer, Lord Windgrace, Sorin, Lord of Innistrad, Dakkon's
misread among them): the backlog.

THE SCORING DECKS (`decks-3c4a3082.txt`, read only): two hold a mover, both Liliana, Death's
Majesty: Graveyard Overdrive (M3C) 5 to 4 row cards, Eternal Might (DRC) 4 to 3; the
Commander row's flat band is (3, 4), so neither goes under its floor (a control shape's
(5, 7) was already unmet by Eternal Might). Graveyard Overdrive was OVER its flat band by one
(5 against (3, 4); its last saved scorecard, 2026-10-26, infers midrange) and now sits at its
top, so its "Board wipes over by 1" issue and its band-trim cut candidates go. Eternal Might
stays inside the flat band. Shape inference's "wipes >= 3" term does not move for either deck.
The interaction row counted in events does not move either: every mover keeps its removal row
on each board it left.

TWO SAME-NAME RIDERS THE RULING NAMES BY SHAPE STAY IN EVERY WIPE ROW (the review's finding;
the backlog's (e)): Homing Lightning ("deals 4 damage to target creature and each other
creature with the same name as that creature") and Izzet Staticaster ("{T}: ... 1 damage to
target creature and each other creature with the same name as that creature"). Phase leaves
the clause `Unimplemented`, and the recovered link reads it as damage to every creature (reach
`all`, no `rider`): Commander 4.141 / 4.434 opposing creatures, in the Commander, Brawl and
limited rows. Ruling (2) reaches them once the recovered read keeps the same-name filter.
Light of Judgment's "Destroy up to one Equipment attached to that creature" is read as a
reach-`all` destroy with no types. It is in the `sweep-label` preset but in no row.

READINGS THE RULINGS' WORDS DO NOT SETTLE, LEFT AS BUILT (the review): a planeswalker's top
ability that is no ultimate by `reads.is_ultimate` stays in the row (The Eternal Wanderer's
-4, Ajani, Strength of the Pride's 0, Ugin, the Spirit Dragon's -X: each can be paid the turn
the walker arrives); Maelstrom Pulse and Detention Sphere, same-name riders by the ruling's
words, were in no wipe row on main and leave only the preset.

### Scoring

Run N157 (`~/mtg/tuner-work/w-2026-11-27/RUNS.md`; base N155, main): the 25 precons 727 swaps,
339 guide cuts, 119 guide adds; the held-out 20 and the fresh set unchanged. Twenty-one pairs
change, in three decks, each by Liliana, Death's Majesty no longer counting as a board wipe:
Death Toll (DSC) now adds her as a theme upgrade; Graveyard Overdrive (M3C) is no longer one
board wipe over its band, keeps Final Act, and its freed swap re-deals the others (Abrade,
Assassin's Trophy and Formidable Speaker out as adds; Fauna Shaman, Victimize and Detritivore
in); Multiverse Reforged (FRC) pairs the same four adds with different cuts.

### Proof

The kit's full dump and verdict above ("VERDICT: TUNER-READ VALUES MOVED (scoring run
needed): wipe_row on 23 cards"): a scoring run follows (the coordinator's). Tests
(`tests/mtg-utils/test_links_wipe_row.py`, through the testkit; Echoing Ruin, Echoing Truth,
Turn to Slag and Pure // Simple added to the snapshot): an ultimate sweep is out of the row
and the preset, the card's other sweep still counts (Liliana, Dreadhorde General); each
rider shape is out; End Hostilities' filter is no rider, nor its attached arm alone, and its
link reaching all would count; Simple counts. Each fails with its fix removed (the ultimate
test without `not link.ultimate`, the rider tests without `not link.rider`, the End
Hostilities test with a `Host{Typed}` read as one object).
CI's checks the way CI sees the machine (`ci-3c4a3082.txt`): ruff, format and `ty` clean;
mtg-utils 15,058 passed, 963 skipped, every skill's suite passed. The standing checks
(`standing-checks-3c4a3082.txt`, moved into the slice's folder): PASS (a/b 40 PASS, c PASS).
