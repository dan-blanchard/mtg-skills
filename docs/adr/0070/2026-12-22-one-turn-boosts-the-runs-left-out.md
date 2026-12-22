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

## Merged (2026-12-22)

- The merge gate on `9e9076df6` (on main `f32f2024a`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 12248; body 5, boost 10935, death 8, draw 41, leave 21, mana 2, protection 2377; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 2083; boosts 1047 cards, 5226 cells (changed status 192, changed word 839, gained a figure 684, lost a figure 6, moved 239); card draw 29 cards, 57 cells (changed word 29, gained a figure 27); creature body 191 cards, 557 cells (changed status 191, lost a figure 1, moved 191); flash ambush 36 cards, 108 cells (changed word 36, gained a figure 36); mana 18 cards, 15 cells (changed word 18, gained a figure 15); protection 749 cards, 2137 cells (changed status 7, changed word 736, gained a figure 292, moved 8); removal 47 cards, 227 cells (changed word 14, gained a figure 46); second cast 14 cards, 96 cells (changed word 10, gained a figure 14); cards whose readout raised: base 4, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (e1a050179bfe)
- CI's checks (run the way CI sees the machine): 9 suites done, 23755 tests passed (20277, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 62.9% (7,013), the land drop 0.3% (35), partly 32.1% (3,582), unread 4.6% (512), other 0.0% (0)
  - nonland, play-weighted: covered 66.5%, the land drop 1.8%, partly 27.8%, unread 3.9%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.6% (505), partly 25.8% (187), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.6%, partly 11.0%, unread 2.1%, other 0.0%
  - nonland: 236 cards changed class (1.30% of play weight); covered +228 (1.22%), -3 (0.03%)
  - lands: 1 cards changed class (0.02% of play weight); covered +1 (0.02%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Gated as one stack of six half batches (B6, B10, B7, B4's growth half, B5, B9): the figures above are the stack's. A separate check compared every figure of the played pool with the batch it came from: the stack is the sum of its batches. Three cards are read no longer, each on purpose: Case of the Locked Hothouse and Case of the Lost Witness (a dropped permission is said to be unread), Fire Lord Zuko (casts no file counts).
