## Amendment, 2026-12-16: haste on Brawl and Commander: own timing, carried worth

Body slice 4c: the arrival-turn attack (ADR-0070's amendments "haste, the arrival-turn
attack" and "haste reads its measured arrival rates") reads, on Brawl and Commander, the
board's own timing and limited's worth of each event. Read by nothing: no lane, existing
number, need page or swap moves, and it is not scored.

### The owner's decision

The owner's decision 14 of 2026-12-16 (`drafts/rulings-digest.md`, "THE OWNER'S THIRTEEN
DECISIONS OF THE MORNING"): "ON COMMANDER: OWN TIMING, CARRIED WORTH: how often something
happens is read on Commander's own board; only the worth of each event is carried from
limited. Arrivals as built; HASTE IS TO BE CHANGED to match (it carries its whole limited
total today: this overturns the second reading of my G190)." It OVERTURNS the
coordinator's G190 (2) ("Brawl and Commander carry limited's arrival-turn attack", built
in "haste, the arrival-turn attack"'s fix round 1). The owner also confirmed G190 (3): a
body that only sacrifices itself still makes its arrival-turn attack. The arrivals number
(`arrivals_impact.py`) adds no haste attack of an arriving creature: not touched here.

### The formula (`body_presence.arrival_attack`)

On every board, per seen copy, in one opponent's life points:

`life = sum_t arrived_board(t) x A(kind, band of t) x (1 - B(kind, band of t)) x power x strikes`

| input | limited | Brawl and Commander |
|---|---|---|
| `arrived_board(t)`: the share of seen copies cast on own turn t (`Board.arrival`, E29) | measured | the board's own (modelled with limited's hold, as every number reads it): OWN TIMING |
| `A`, `B`: limited's measured ARRIVAL row for the kind and the band of t (`data/haste_arrival.json`) | measured | CARRIED (the worth of each event), marked `OWN_TIMING_MARK` |
| a menace body's `B` (the smaller of its arrival cell and the body file's menace row) | stated | stated |
| power, strikes | the card | the card |

"The own-turn band of a cast turn": the file's bands are limited's own turns (1-3, 4-6,
7-9, 10+). A Brawl or Commander turn t reads the band t falls in, carried; the last band
holds every later turn, so a Commander card cast on turn 14 reads limited's 10+ cell.
`life_scale` (20/25 on Brawl, 20/40 on Commander) stays only offered beside it, for the
value layer. Status: `measured` on limited, `carried` on Brawl and Commander (`stated` for a
menace body), as before; limited unchanged.

### The census (`body-slice-4c/census-out/census.txt`; 673 haste bodies, 615 legal and priced)

No card moves to or from 0. After over before (limited's total, which both boards read
until now): Brawl median 1.114 (1.032 to 1.302), Commander median 1.170 (1.019 to 1.434).
The ratio grows with mana value (Commander: 1.019 at mana value 1, 1.074 at 3, 1.188 at 5,
1.434 at 6, 1.343 at 7 and more): a dear card is cast more often in a long game. The largest
after on Commander: Krang, Utrom Warlord 5.093, Hellkite Overlord and Smaug the
Impenetrable 4.527, Territorial Hellkite 4.009. The largest ratios: six-drops (Bull
Cerodon, Carnival Hellsteed 1.435 to 2.058 on Commander). For the owner: a one-drop moves
by 2% and a six-drop by 43%, so the long-game boards now favour the dear haste bodies; with
`life_scale` 0.5 beside it every Commander attack is still worth half a limited one's life
point.

### The hand values (`body-slice-4c/hand-values.txt`; every input read from the data files by a script that does not call the number, the board's own arrival row and reach; equal to the code to 1e-9)

| card | limited | Brawl before / after | Commander before / after |
|---|---|---|---|
| Goblin Guide (2/2, mana value 1) | 1.092613 | 1.092613 / 1.138821 | 1.092613 / 1.113161 |
| Stormbreath Dragon (4/4 flier, 5) | 2.119012 | 2.119012 / 2.361520 | 2.119012 / 2.507020 |
| Ball Lightning (6/1 trample, 3; sacrifices itself) | 2.676133 | 2.676133 / 2.860713 | 2.676133 / 2.873452 |
| Broadside Bombardiers (2/2 menace, 3) | 0.933703 | 0.933703 / 0.999310 | 0.933703 / 1.012213 |

### The proof

- `ruff check`, `ruff format --check`, `ty check`: clean. The mtg-utils suite under an empty
  HOME and cache: 17,247 passed, 973 skipped; deck-forge 3,023 passed
  (`body-slice-4c/suite-*.log`).
- Tests (`test_links_body_haste.py`): the four cards on both boards inside a two-sided range
  of the hand value, each with its scale, status and mark; a late Commander turn reads the
  last band; limited carries no mark. Eight mutations, each failing its test
  (`body-slice-4c/mutations.txt`): limited's total carried again, the mark lost, the mark on
  limited, no band for a late turn, limited's arrival on every board, limited's reach on
  every board, the life scale lost, a carried board's status measured.
- The quick comparison against the baseline `22792b96…` (main `4f5d2eff`;
  `body-slice-4c/quick-verdict.txt`): nothing the tuner reads moved (numbers, card basics,
  link facts, lanes, need pages on both boards: 0 changed; table scan 31 rows ok).
- The standing checks on `bab04de3`: PASS (a/b 40 PASS, c PASS;
  `body-slice-4c/standing-checks-bab04de3.txt`).

### What stays known wrong

- Every item of the two earlier amendments' lists (the selection; what an attack hit;
  trample's excess; menace's stated B; named keywords; forced attacks; blockers handed to
  the opponent; flash haste creatures; Ichorid's arrival; Commander damage unread).
- Limited's A and B stand for a Commander board, where three opponents' blockers and a
  longer game change both: carried, unmeasured. Commander's late turns all read limited's
  10+ cell.
- The body's presence beside it still carries each body's whole limited total (the
  question below).

### ONE QUESTION FOR THE OWNER (both readings; nothing decided)

The body's PRESENCE itself still carries each body's whole limited total on Brawl and
Commander (his earlier decision, "Carry each body's total"). Under "own timing, carried
worth" it would read the board's own arrival and stay (`weights(card, board)`) with
limited's rents. A throwaway probe (`body-slice-4c/presence_probe.py`, nothing built:
`read_on` made to return the board itself for one process), in points of win chance per
seen copy:

| card | as built (limited's total, every board) | own timing, Commander | own timing, Brawl |
|---|---|---|---|
| Goblin Guide (2/2, mana value 1) | 11.310 | 9.743 | 11.393 |
| Shivan Dragon (5/5 flier, 6) | 10.839 | 19.109 | 18.446 |
| Charging Rhino (4/4, 5) | 10.612 | 15.755 | 16.004 |

Under the second reading the board's own arrival AND its stay are read; Commander has no
measured stay per copy (`stay_by_copy` is limited's alone), so its one creature-survival
curve (`survives_creature`) holds a six-drop as long as a one-drop. That, more than the
stated tail past turn 12 (about 8% of Shivan's 19.1), is why a dear body nearly doubles. A
third reading: Commander's own arrival with limited's stay per copy.

### Coverage

The registry is unchanged in code: a haste row's input is its attack's status on the Brawl
board the query reads, `carried` before (limited's total) and after (the board's own
arrival, limited's rates), `stated` for a menace body both times, and no card's attack moves
to or from 0 on Brawl (the census), so no class and no input should change. NOT PROVEN BY
THE KIT: the coverage dump was stopped at its start because the machine's free disk fell to
13 GB, under the standing rules' 15 GB line (`body-slice-4c/dump-stopped-low-disk.log`; the
fall was not this slice's: its quick dump had been deleted); the headline is the
coordinator's to take at the gate.

### Merged (2026-12-16)

- The owner's decision of 2026-12-16 ("own timing, carried worth") is built; it overturns the
  coordinator's G190 (2), which carried the card's whole limited total.
- The independent review (`drafts/review-body-slice-4c.md`), by a reviewer who did not write
  the slice: MERGE AFTER TEXT FIXES, the wording applied. Four hand values equal the code's
  (Brawl / Commander: Goblin Guide 1.138821 / 1.113161; Stormbreath Dragon 2.361520 /
  2.507020; Ball Lightning 2.860713 / 2.873452; Broadside Bombardiers 0.999310 / 1.012213);
  limited is bit for bit unchanged.
- The merge gate on `e4e3ac55` (on main `21bbbfe5`): the whole pool compared with main's
  baseline: no number, link fact, link value, lane or need page moved on any of 35,447 cards
  (no scoring run); the source stamp equal; CI's checks passed.
- Coverage (`proof-kit coverage --summary --against` main's baseline, the rows made with this
  slice's own kit): no card changes class (41.8% of played nonland weight by a number).
- FOR THE OWNER (listed above, nothing built): whether a body's lasting PRESENCE should
  follow the same rule on Brawl and Commander; the reviewer recommends keeping it carried
  until a Commander stay per copy is measured.
- Nothing reads `arrival_attack`.

