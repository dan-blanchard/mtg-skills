## Amendment, 2026-12-22: energy pays a card's own uses

A cost of a fixed amount of energy (CR 107.14) is paid by the card's own energy or not at all (G534,
G539, G546). `data/energy_uses.json` (MH3, counted, re-derived; written by
`impact/energy-uses/write_energy_uses.py`) holds own-paid uses by own turn out; `links/energy.py`
reads it, `supplies.Refill.counted` names the curve on every family's link and `impact.use_turns` turns
it into uses. Uses on opponents' turns are lifted in by each card's own share (STATED).

- A counted card reads its own curve. A trigger nobody counted, its energy given as it enters, reads its
  event's curve (row EN1.1, QUICK PASS; a lasting counter bought on it too). An uncounted activated
  ability keeps today's use rate held to its own energy.
- "If you do" is not weighed again: the count holds paid uses only.
- Energy by an event no read rates: where ONE happening pays for a use (Plasma Caster) it keeps ONE use
  over its stay (row EN1.2, QUICK PASS, LOW); where one does not (Aetherworks Marvel), nothing, with its
  word. A supply two abilities share stays counted once (Aethertorch Renegade's ping); a mode that asks
  more than the card ever gives at once, with no rated supply, reads nothing.
- A choice of two (Voltstorm Angel) reads the better, never the sum.
- The energy a line gives that the card's own uses do not pay is LEARNED: "energy left over", group
  "More to spend". A line with a number of its own that gives energy is then not wholly priced.

### After the review (G557)

- Energy left over is learned on a card that also asks for energy; one price is counted once a choice
  (Voltstorm Angel asks 2). A cell no copy weighs holds its source cards' value.
- An entering that gives "the greatest power among creatures you control" gives at least the card's own
  power: one use (Peema Aether-Seer). One that gives energy equal to your creatures: one use on the turn
  the card comes, times the counted share of that turn with the creatures still needed beside its own
  (Scurry of Gremlins, two; row EN1.3, QUICK PASS). Aetherwind Basker's own body pays its one.
- An event's curve is of the card's own attack: Assaultron Dominator (another creature's) reads nothing.
  Its counters placed had added its three choices: the branches of an "X or Y" are never added
  (`BoostLink.either`), which also moves Boot Nipper, Helica Glider, Grimdancer, Denry Klin, Elspeth
  Resplendent, Ferocious Tigorilla and Owen Grady.
- Taps paid by a count lifted for opponents' turns are STATED (Solstice Zealot, Bespoke Battlewagon).

### Merged (2026-12-22)

Played pool against `a49638d82`: 36 of 37,752 limited figures move. Cards to 0: Aetherflux Conduit,
Aetherworks Marvel, Era of Innovation; tokens to 0: Automated Assembly Line, Stone Idol Generator;
Phyrexian Ironworks' tokens .928 to .285 (Commander); Peema Trailblazer's cards .651 to .031;
Battlewagon .613 to .117; Aethertorch Renegade's life 2.49 to 0. No removal figure moves. READ on
limited's quick rows: 91.4% to 91.6%.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a trigger of another family that asks energy is read as if always paid (Cyclops Superconductor's
  damage, Aether Chaser, Aether Swooper, Robobrain, Aetherstorm Roc's tap). "Pay X {E}" (HELIOS One) and
  Inventor's Axe's equip are not moved.
- HIGH: energy left over is the ability's uses times its amount, "if you do" prices unweighed (Era of
  Innovation).
- LOW: the once-only reading (Plasma Caster; Aethertorch Renegade's four energy pays two pings and one
  is read); energy of a copy gone the turn it came; energy by a count no read carries, outside the two
  readings below, pays nothing, and none of it is left to learn.
- LOW: also 0, outside the played pool, one happening not paying: Gonti's Machinations (life 2.51),
  Consulate Turret (1.53; it pays itself every fourth turn), Demon of Dark Schemes (arrivals .204),
  Dr. Madison Li (cards .414).
- Nothing: energy other cards give is in no curve.

## Merged (2026-12-22)

- The merge gate on `ae99d60f1` (on main `65339d781`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 10 cards; events on 30 cards; removal_row on 2 cards; theirs on 38 cards; yours on 135 cards; lanes on 9 cards; need pages (Commander board): 497 in order, 499 in values, 0 needs on one side only; need pages (Historic Brawl board): 339 in order, 341 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 10, events 30, gained 47, removal_row 2, theirs 38, yours 135
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 23679; body 29, boost 10982, death 6265, draw 8049, labels (link facts under a label only) 1257, leave 9899, mana 6; loose or errored: 0
  - LINK VALUES: cards differing 134; body 10, draw 50, removal 74; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1481; arrivals 60 cards, 195 cells (changed word 39, gained a figure 18, lost a figure 2, moved 3); bodies made (no token) 2 cards, 3 cells (changed word 1, gained a figure 1); boosts 554 cards, 1720 cells (changed status 13, changed word 216, gained a figure 170, lost a figure 2, moved 358); card draw 79 cards, 268 cells (changed status 2, changed word 12, gained a figure 30, lost a figure 9, moved 37); cost changes 30 cards, 176 cells (changed word 30, gained a figure 21, moved 9); counterspells 6 cards, 31 cells (changed status 6, changed word 1, moved 6); creature body 17 cards, 37 cells (changed status 17, moved 14); effect events 20 cards, 63 cells (changed word 1, gained a figure 1, lost a figure 19); flash ambush 1 cards, 2 cells (moved 1); graveyard 5 cards, 15 cells (changed status 3, changed word 1, lost a figure 2, moved 3); life 29 cards, 90 cells (changed word 5, gained a figure 3, lost a figure 8, moved 18); locks 4 cards, 2 cells (changed word 3, moved 1); mana 5 cards, 18 cells (changed status 2, changed word 1, moved 3); mill 141 cards, 252 cells (changed status 2, changed word 8, gained a figure 7, moved 134); protection 36 cards, 222 cells (changed word 1, gained a figure 1, moved 35); removal 580 cards, 2447 cells (changed status 8, changed word 128, gained a figure 464, lost a figure 121, moved 133); second cast 16 cards, 47 cells (changed word 2, gained a figure 2, moved 14); taps 5 cards, 16 cells (changed status 1, changed word 2, moved 4); tokens 10 cards, 30 cells (changed word 2, gained a figure 1, lost a figure 6, moved 3); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 9 ['Bounding Felidar', 'Crashing Wave', 'Dark Salvation', 'Hide in Plain Sight', 'Hollow Marauder', 'Invasion of Regatha // Disciples of the Inferno', 'Meathook Massacre II', 'Soul of Emancipation', 'Starving Revenant']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 497; per-card values changed 499; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 339; per-card values changed 341; commanders' need lists differ False
  - source stamp: equal (06b295015809)
- CI's checks (run the way CI sees the machine): 9 suites done, 24848 tests passed (21370, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 71.4% (7,959), the land drop 0.4% (40), partly 24.6% (2,739), unread 3.6% (403), other 0.0% (1)
  - nonland, play-weighted: covered 73.4%, the land drop 1.9%, partly 21.9%, unread 2.8%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 72.0% (523), partly 23.4% (170), unread 3.2% (23), other 0.0% (0)
  - READ (nonland): 75.3% of play (7,999 of 11,142 cards)
  - PRICED (nonland): 63.4% of play (6,470 of 11,142 cards)
  - OWED (nonland): 0.4% of play (94 of 11,142 cards)
  - READ (lands): 87.9% of play (533 of 726 cards)
  - PRICED (lands): 83.5% of play (478 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 92.4% of play (5,623 of 6,832 cards)
  - limited: PRICED (nonland): 79.1% of play (4,560 of 6,832 cards)
  - limited: OWED (nonland): 0.8% of play (63 of 6,832 cards)
  - limited: READ (lands): 92.3% of play (315 of 394 cards)
  - limited: PRICED (lands): 86.8% of play (292 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 115 cards changed class (0.66% of play weight); covered +85 (0.48%), -24 (0.16%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
- Merged with six others as the seventh stack; the scored run N225 against N224 changed no swap on the 95 decks.
