## Amendment, 2026-12-22: face down, and tapped

A creature card with morph, megamorph or disguise can be cast two ways, and its body is now the BETTER of the two; a creature that enters
tapped loses half its first turn's rent. Both QUICK PASS, rows B5.1 and B5.2 of `data/quick_pass.json`.

### The owner's decisions it builds

156 (face down: the better of its two castings), 125 (a choice's options keep their full numbers, never added), 87 (ward's figure), 14 (own
timing, carried worth), 74, 75 and 88 (the quick pass).

### The readings

| row | the reading | rules | errs |
|---|---|---|---|
| B5.1 | FACE UP, the printed body at its mana value; or FACE DOWN, a 2/2 for {3} at mana value 3's arrival and stay, which takes its printed body from the turn its turning cost fits the mana you have (the mean by own turn, split between the two whole amounts around it; on the turn it is cast, less {3}) | CR 702.37a, 702.37e, 702.168a, 702.168d, 708.2a | high: the turning's mana is not charged |
| B5.1, disguise | ward {2} keeps its own share of aimed casts from the copies still face down; a kept copy then rents as the body it is on each later turn | CR 702.168a | either; under 0.03 points |
| B5.2 | half the rents of the own turn it arrives on taken off (no block on the opponent's next turn); nothing for a body that can't block | CR 509.1a | either |

"Can attack as though it didn't have defender" (CR 702.3b) was read already, by the defender rent at one less the condition value (G186): the
meter now gives that ability to the body, stated where it is under a condition.

### The castings are options

`choices.CASTINGS`: `<face>|cast`, option 0 face up, option 1 face down. "When this creature enters" (CR 708.8) and "this spell can't be
countered" (CR 702.37c, 708.4) are the first's alone, what happens when or as it is turned face up the second's alone; a trigger on either and
every other ability happen whichever is chosen. A tie between the two bodies is face up. `value_readout.option_readouts`
gives each casting its own body and none beside them. No family's number moves by the mark. The body's own figure keeps the status of the
casting it reads; the keyword's row on the meter is quick pass always. The number lives in its own module, `links/face_down.py`, because
ward's figure is `protection_impact`'s, which reads `body_presence`: the other families still read the printed body ("can't be countered" keeps the
face-up casting's body).

### The census

Every family over the 37,036 cards, base `2b43bf838`. Creature body alone moved: 188 cards on some board (limited 171, Brawl 186, Commander
188), 141 with a face-down casting and 47 that enter tapped; 35 are in the played pool. One card loses its arrival attack (Rampaging
Ursaguana, read face down). No other family moved a cell: Akroma, Angel of Fury's "can't be countered" keeps the face-up body's figure.

### Left out

A turning cost that is no mana (Zombie Cutthroat), a printed body with no presence or that enters with counters, a noncreature (Gift of Doom);
"enters tapped with a stun counter", "unless", a noncreature; "can't be blocked", whole or by some creatures: the measurement counted those
creatures and solved no rate for them, so there is no thin row to read (the backlog).

### BEFORE ANYTHING READS THIS NUMBER

1. The whole-card figures of a morph add across its castings: Dog Walker's body is read face up (10.15) while its Dogs come only when it is
   turned face up. A total must take the figures BY OPTION, never the whole card's.
2. The numbers of "when it is turned face up" are timed at the card's mana value, not at the turn it is turned up: high for a cheap card.
3. The rents are those of creatures cast face up: no face-down 2/2 was in the population (the measurement left them unread).
4. `Board.your_mana` is a mean over games: a deck short of the turning cost's colours turns it up later.
5. The choice compares the two BODIES alone: what a casting's abilities add (Dog Walker's Dogs, Bubble Smuggler's counters) never sways it.

### Merged 2026-12-22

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
