## Amendment, 2026-12-22: what grows: a repeating trigger's counters at its event's count

A creature that puts +1/+1 counters on itself again and again (a repeating trigger, evolve,
increment) reads how often the event happens to the average deck, and a conditional counter
that adds nothing either way reads its zero. Quick pass, rows B4.5 and B4.6 of
`data/quick_pass.json`; nothing the tuner reads moves.

### The owner's decisions it builds
29 and 30 (band differences), 74 and 75 (quick readings, marked), 79 (the stated event rate),
80 (the one condition value), 146 (the road to 90% on limited), G434 (6), G450 (RULE 1: one
trigger, one rule, so the growth reading replaces the one-counter reading a card had).

### The facts (`BoostLink`, boost links alone)
`event_row` (the row of `data/event_rates.json`, or `cast:<kind>` of `own_cast_rates.json`,
that counts the trigger's event; empty where neither does; `none` for a third card or spell in
a turn, a cast from another zone and a spell you do not own; `theirs:` / `any:` for an opponent's
or any player's casts), `event_once` (one firing a turn at most: "only once each turn", and "one or
more", whose turn limit is this lane's own reading, CR 603.2c saying only once each time the event
occurs), `event_after` (the opponent's turn alone) and `event_narrowed`. Effect
events, mill and taps share the walk that sets them and take none.

### The readings
- B4.5: from each arrival, turn by turn, the number of counters already on it kept as a
  distribution; new ones at the event's count a round (your turn and the opponent's after it;
  the arrival turn counts only the opponent's). The band is a step, so past the top band a
  counter adds nothing. A condition or an uncounted narrowing: the one condition value.
- The event the card names: an opponent's or any player's casts from the cast file's other side;
  a spell "that targets" as an instant or sorcery at the one condition value (the Auras are in no
  row); "during an opponent's turn" the opponent's turn alone; magecraft by the casts; a
  multicoloured spell by its row; a discard, yours or (by symmetry) an opponent's, by the counted
  discards. A condition on another player's cast and a "modal spell" take no row.
- The reading is capped at what the body can gain: the top band's rent less its own on each turn
  after it arrives.
- Two growth triggers on one card: the larger, not the sum (reads a little low).
- B4.6: evolve (CR 702.100a) counts your entering creatures with a greater power or toughness;
  increment (CR 702.191a) your casts of mana value above the lesser of the two, mana value
  standing for mana spent. Both against the body as it has grown.
- An event no table holds (forage, a crime, a scry, becoming a target, an explore, turned face
  up, a graveyard left, a sacrifice not of an artifact): `Board.event_rate`, stated.

### What the count is, and is not
`impact/growth/event_counts.py`: per ROUND, over every own turn of the user in every strict game
of 26 sets, every deck; counts only, no result read. It is the AVERAGE deck's rate, not a rate
given the card: a deck built round the event does it oftener, which is fit, not strength. It is
a floor where the tables hide an event (life gained and lost in one turn; a draw on the
opponent's turn; a sacrificed card or creature). Brawl and Commander are carried. The review re-derived
the four events asked for and cards drawn within 0.0001, and counted the discards of own turns 1 to
8 (`impact/growth/discarded.py` asserts its figures).

KNOWN ANSWERS: own turns a game 8.96 (8.9). Your casts a turn, counted by the definition of
`own_cast_rates.json` (casts of ids you held, 25 sets, STX out), equal the pinned figure on
turns 2 to 10 (`impact/growth/event_rates.py` asserts it). A first count of every cast read
above the pinned one (1.128 against 1.103 at turn 6): casts of ids never held. A spell cast
that way is still cast, so `second_spell` keeps every cast: 0.200 of own turns 3 to 9 against
0.190 counting held copies only.

### HIGH and LOW
- HIGH (marked on the part): a narrowing no row counts reads the whole kind times the one
  condition value: T'Challa (every artifact cast, for artifacts of mana value 4 or more: 0.075 a
  turn against 0.03 counted) and heroic (every instant or sorcery).
- HIGH: an event no table holds, where it is rare. Black Widow (an opponent's second draw) reads
  yours, fair by symmetry; Krang (any player's) reads yours alone, half.
- LOW: the floors above; the arrival turn's own turn; Soulherder (its own end step exiles a
  creature every turn you have another, against the stated 0.5).

### Still unread
A watched creature type (Valley Mightcaller, Earth King's Lieutenant, Sokka), a third card or
spell in a turn, a card that spends its own counters (Experiment One), counters put on ANOTHER
creature by such a trigger (still read once). Shrinks, granted abilities, bestow and the Cursed
and Young Hero Roles are the other half of the batch.

### The census
The review fixes, over the whole pool (`slice-kit census`, `boosts`, against the first build): 49
cards move on each board. Largest rises: Mold Adder 1.40 to 4.69, Managorger Hydra 1.08 to 4.35,
Titania's Chosen 0.65 to 3.75, Taurean Mauler 2.33 to 5.33 (limited, points). Largest falls:
Brineborn Cutthroat 3.97 to 0.95, the heroic creatures (Hero of Iroas 3.94 to 1.80), Arius 1.90 to
0.06. Memory Worm and Thieving Aven lose their figure (no row).

### The last round (the coordinator's ruling G460)
- A named colour that alone narrows a cast is read at its counted share, in place of the one
  condition value: 298,196,320 casts of nonland cards, both players, 25 sets; one colour 0.217
  (mean of five), either of two 0.420 (mean of ten pairs); the five single shares sum to 1.085.
  "During your turn" counts your turn alone. Mold Adder 4.69 to 2.28, Witchstalker 2.93 to 0.21,
  Titania's Chosen 3.75 to 1.37, K'rrik 1.75 to 0.66 (limited).
- A kicked-spell trigger is unsized (Vine Gecko, Hallar).
- So is a counter on a cast from another zone or of a spell you do not own where the card gives
  no permission to cast one (Neerdiv, both halves of its line; The Thirteenth Doctor; Fire Lord
  Zuko), and on a spell with {X} (Zimone). Where the card gives the permission itself (Rocco,
  Kami of Celebration, Vaan, Nita, Uvilda) the count-once reading stays: its own event. So do
  "a spell other than your first" (Arcbound Tracker) and "your first spell during each
  opponent's turn" (Arena Trickster), which the average deck does.

### BEFORE ANYTHING READS THIS NUMBER
- It is the average deck's count: a lifegain or kicker deck does far more, which is fit.
- A growth trigger on an event no table holds still reads the stated rate.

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
