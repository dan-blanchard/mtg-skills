## Amendment, 2026-12-22: a size by the cards in graveyards

A creature whose power or toughness counts the cards in a graveyard ("power is equal to the
number of instant and sorcery cards in your graveyard": Haughty Djinn, CR 604.3) had no body
at all: "star or X size". It reads its size turn by turn now (batch BB, second part; rows BD.1
and BD.2 of `data/quick_pass.json`, quick pass).

WHAT IS COUNTED: yours, your opponents' or all graveyards; every card, or the creature, land,
instant and sorcery, permanent, or noncreature and nonland cards; a count narrowed any further
(Detritivore's nonbasic lands) keeps its word. `data/graveyard_counts.json` holds the mean of
each at the end of own turn 1 to 20. It is the graveyard supply's rebuild over the same 24
limited sets, run again with two changes (`impact/bodies-2/gy_recount.py`; no result read): a
land that leaves on the turn it is played is in the graveyard, and an Adventure, Omen or
prepared spell cast puts no card there (CR 716.3d, 721.3d; a prepared spell is a copy). The
creature row is the supply's own, unchanged. Against the review's blind count, on your own
turns 4, 6 and 8: lands .111, .201, .319 (its .112, .204, .326) and spells .480, 1.217, 2.048
(its .478, 1.211, 2.036). The mean is split between the two whole counts around it, as every
other count of a size is, and the rent is read at each. On Brawl and Commander the means are
carried; every opponent's graveyard counts.

A printed 0/0 raised by such a count (Nighthowler) reads the same way. Its line also raises the
creature it is attached to, so the line itself stays the boost family's to read.

TOPH, THE BLIND BANDIT counts the +1/+1 counters on your lands; her own enters trigger
earthbends 2 (CR 701.66a), so she is read as the 2/3 she makes of herself (row BD.2).

A MORPH TURNED UP BY SHOWING A CARD ("Morph—Reveal a black card in your hand": Ruthless
Ripper) asks no mana (CR 702.37e: its cost is paid, then it is turned up). Row B5.1's better of two
castings reads it with that cost met at the board's one condition value on every turn. No body
moves: each of the five on limited is worth more cast face up. What moves is the keyword's
line, read now.

### Merged (2026-12-22)

The census, the whole card pool against the batch's base (`fee989b42`), the same cards on each
board. Creature body: 32 cards, 31 of them read now that had a word (the sizes by a graveyard;
the creatures whose counters as they enter count one: Academy Elite, Golgari Grave-Troll,
Golgari Raiders, Drakestown Forgotten, Undergrowth Scavenger, Zombie Mob; Toph, the Blind
Bandit), and Bloodsworn Squire, whose back face counts one (8.61 to 8.73 on limited). Protection:
2 cards (Dragonfly Swarm, Mortivore). Boosts: 6 cards, the word alone (the six above). No removal,
mana, draw or token figure moves.

Made again after the review, against the first build: the counts (Terravore 2.59 to 3.43 on
limited, Haughty Djinn 12.15 to 12.03, Melek 8.39 to 8.14, Dragonfly Swarm 10.79 to 10.61) and
Detritivore, which keeps its word again.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a copy cast while its toughness would be 0 (Cruel Somnophage on turn 2) is read as
  waiting, not as dead: on limited it reads 10.55, against 11.23 for a player who holds it until
  the count is 1 (6% LOW) and 6.10 for one who casts it on curve and loses it (1.7 times HIGH);
  Brawl 8.90, 9.62 and 4.77. Cards exiled from a graveyard are not taken off; Toph once her land has
  died; the mean where the size sits in the middle of a band.
- LOW: a card that fills its own graveyard (Uurg's surveil, the Lhurgoyf's kicked mill), and any deck
  built on the count: that is fit. The counts do not see mill or surveil, a noncreature permanent
  cast and gone on the same turn, or an Adventure or Omen spell countered into the graveyard.
- NOTHING: the greatest mana value in a graveyard (Monstrous War-Leech), the number of card types
  there (Tarmogoyf), cards in hand, exile, an opponent's life; a morph turned up for life.

## Merged (2026-12-22)

- The merge gate on `5227e8f75` (on main `e6ebecc18`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 10981; boost 10981; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1059; boosts 497 cards, 1394 cells (changed status 5, changed word 375, gained a figure 255, lost a figure 2, moved 105); cost changes 40 cards, 0 cells (changed word 40); creature body 271 cards, 969 cells (changed status 178, changed word 30, gained a figure 149, moved 150); effect events 254 cards, 753 cells (changed word 21, gained a figure 163, moved 77); mana 5 cards, 0 cells (changed word 5); protection 5 cards, 27 cells (changed status 2, changed word 3, gained a figure 2, moved 2); second cast 4 cards, 30 cells (changed word 4, gained a figure 4); cards whose readout raised: base 6, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (85bb61af480c)
- CI's checks (run the way CI sees the machine): 9 suites done, 24203 tests passed (20725, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 68.6% (7,646), the land drop 0.3% (35), partly 27.2% (3,027), unread 3.9% (434), other 0.0% (0)
  - nonland, play-weighted: covered 71.3%, the land drop 1.8%, partly 23.7%, unread 3.2%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 71.9% (522), partly 23.6% (171), unread 3.2% (23), other 0.0% (0)
  - READ (nonland): 73.1% of play (7,681 of 11,142 cards)
  - PRICED (nonland): 60.1% of play (6,050 of 11,142 cards)
  - OWED (nonland): 2.6% of play (344 of 11,142 cards)
  - READ (lands): 87.6% of play (532 of 726 cards)
  - PRICED (lands): 83.2% of play (479 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 89.0% of play (5,375 of 6,832 cards)
  - limited: PRICED (nonland): 73.1% of play (4,187 of 6,832 cards)
  - limited: OWED (nonland): 4.8% of play (291 of 6,832 cards)
  - limited: READ (lands): 92.3% of play (314 of 394 cards)
  - limited: PRICED (lands): 86.8% of play (291 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 215 cards changed class (1.46% of play weight); covered +199 (1.40%), -3 (0.01%)
  - lands: 1 cards changed class (0.00% of play weight); covered +1 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Gated as one stack of seven slices (B6b, BB's back faces, B8c, the first sweep, the ways' counted inputs, bodies-2, the ledger): the figures above are the stack's. A separate check compared every figure of the played pool with the slice it came from: the stack is the sum of its slices. Read no longer, on purpose: Traitorous Blood (its pump lands on the stolen creature), Saurian Explorer and Svella, Ice Shaper (a permanent that taps for mana later is no filter).
