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
