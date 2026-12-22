### Merged (2026-12-22): one-turn boosts the runs left out

The trick run (M-T) measured an instant's fixed pump on one creature, the ability run (M-T2) a plain ability on one creature or a group. Batch
B6 of the road to 90% on limited (decisions 146, 151) reads what stood just outside them, each as a QUICK PASS row of
`data/quick_pass.json` (decisions 74, 75, 79, 80; G434), and moves no figure the runs gave.

**Spells** (`trick_impact._wide`), in the trick's three parts, never added:
- B6.1 a sorcery: the instant's row. HIGH: the opponent sees it before blocks.
- B6.2 two targets: the row for what one of them gets (the total over the targets where each is named apart), times the creatures reached: as
  many as it names, at most a pump-all's.
- B6.3 an X, counted or doubled amount: the run's row over all sizes; no count is read.
- B6.4 a keyword alone, or with a pump under the lowest band: its keyword's row, only what that keyword brings: first strike kills
  and keeps (CR 702.7b), double strike also brings damage (CR 702.4b), deathtouch kills (CR 702.2b), flying, menace and trample bring damage. Lifelink, vigilance, firebending: nothing.
- B6.5 a power shrink: your creature kept, as by a pump of that size; its other parts left out (low).
- A pump-all with a rider on some of them, on "attacking creatures" or on "each other creature" reads Q2.7's formula; the riders are left out.
- A mode is one of the card's options at its full figure (decisions 122, 125); on the whole card it keeps Q2.6's share, as before.

**Abilities** (`ability_boost_impact._ALONE_ROWS`, `use_rule`), in points of win chance:
- A cost that gives up two or more permanents ("{T}, Sacrifice four Foods") keeps its word: the rates are of costs that give up one
  (`BoostLink.permanents_given`, `reads.permanents_given_up`).
- B6.6 beside another family's effect (a creature sacrificed, life paid, a card discarded, its cost cut): the boost alone at the measured rate of
  its own cost's kind; the other effect stays its own family's.
- B6.7 two targets (one effect that chooses two, never the targets of separate effects or modes added up): one creature's worth, and
  again where a second is out. B6.8 an attack trigger on a noncreature: the attack triggers' rate over
  the card's own turns out. B6.9 "target attacking creature" on an attack trigger: some creature attacks whenever it happens.
- B6.10 turned face up: one use a copy at the one condition value (0.7); with the same boost on entering, the better of the two, once. B6.11
  "enters or attacks": one use as it enters and an attack trigger's uses after (high).
- B6.12 a prowess whose one cast crosses no band: each cast its share of the fewest that cross one together. A band is a step of our table,
  not of the game. (CR 702.108a: each cast is a trigger of its own.)

Known answers, by hand from the raw files (`impact/one-turn-boosts/hand.py`): Rush of Battle 0.088 creatures removed, 0.182 kept, 0.352 life;
Widow's Bite 0.051 removed (its mode 0.103); Sepulcher Ghoul 0.355 points (Brawl 0.313); Ingenious Skaab 0.496 (0.426), under Monastery
Swiftspear's 1.030; Smelted Chargebug 0.357; Efreet Weaponmaster unmoved at 0.377. Kagha, Shadow Archdruid reads 0.3287 again, its figure
before the mill count stood beside it.

The census on the played pool against the base (`559d34ca4`): only `boosts` (167 cards; on each board 272 cells gained, 0 lost, 13 from
stated to quick pass) and `second cast` (4 cards, 10 cells gained) move.

Double strike's damage, limited (life per seen copy; each card's kills and kept unmoved by it): Assault Strobe, Dual-Sun Technique,
Practiced Offense (its flashback too), Quill-Blade Laureate, Temur Battle Rage and Two-Handed Axe 0.437; Akroma's Will, Rustler Rampage,
Savage Beating and Twinferno 0.218; Boros Charm 0.146; Kayla's Command 0.109. Stingerquill Charm (first strike and deathtouch) keeps its
0.091 of your creatures kept.

**BEFORE ANYTHING READS THIS NUMBER.** No row is measured. On limited a pump-all and a two-target pump reach ONE creature (0.88 attackers, floored
at one): low for Overrun. A sorcery reads as its instant sister: high. A bare keyword reads its parts from a pump's run: high. "Enters
or attacks" is two readings added: high. An X or counted pump reads the run's row over all sizes, no count read. A boost paid for by a creature or a card does not charge it here.
