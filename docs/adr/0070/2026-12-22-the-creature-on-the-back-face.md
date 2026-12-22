## Amendment, 2026-12-22: the creature on the back face

A double-faced card that turns into a creature gets the worth of both its faces as ONE
permanent (batch BB; rows BB.1 to BB.7 of `data/quick_pass.json`, all quick pass). It stood
OWED (G470, G473): 96 of the 100 limited cards, 1.10% of play, are read now.

A card with two faces is one card, never two bodies at once (CR 701.27a; one that transforms
is no new object, CR 701.27c, one exiled to return is). So on the turns it stands turned over
the back's rents replace the front's. HOW OFTEN it stands so is counted in the games: which
face is up at the end of each own turn, over the players' copies in strict games in which the
front was cast exactly once, inferred flash casts too, whether or not it ever stood at a
turn's end; a Siege's own cast is in no list, so its copy is its one front arrival or, with no
front listed, its one back cast. No result is read (`impact/back-faces/count_turns.py`,
`inputs.py`; `data/back_faces.json`). One curve for each kind of turning, never a cell of one
card (G477):

| what turns it | cards | the share, one, two, three, four own turns on |
|---|---|---|
| mana (BB.1), counted from the turn the lands are there | 29 | .30 .46 .57 .64 |
| a turn without a spell (BB.2), from the cast | 10 | .17 .35 .39 .40 |
| its own trigger or count (BB.3), from the cast | 21 | .16 .27 .33 .40 |
| a back that is a Saga and leaves again (BB.7), from the cast | 6 | .25 .37 .28 .28 |
| a Siege defeated (BB.4), of ALL casts | 23 | .26 .33 .37 .38 (cast turn .13) |
| a Saga's last chapter (BB.5), of ALL casts | 5 | .00 .84 .48 .31 |
| another permanent (BB.6), of ALL casts | 4 | .04 .08 .10 .11 |

A turning paid for with mana starts on the first own turn the board's own mana fits it, so
Brawl and Commander read their own turn and carry the rest. A Phyrexian symbol is paid in
life (CR 107.4f): 1.8% of the copies stand turned over before the lands are there. A turning
under a condition ("activate only if", a counter threshold) is not paid for: it reads the
card's own count. A turning its controller chooses never takes the body below the front's.
A Siege, a Saga or another permanent has no body in front: the back's rents alone.

The mana a turning asks, where its cost holds mana with anything beside it, is its own
negative figure in mana that had a use (quick pass, never added to the points), as an
Equipment's equips are charged; a Phyrexian symbol's 2 life is a figure of its own.
Aetherblade Agent: -0.63 / -0.59 mana and -0.68 / -0.61 life (limited / Brawl).

A card that turns only by dying (Loyal Cathar) is owed "the creature it returns as" (an
arrival, not a share of the front's stay); a creature behind a land (Westvale Abbey, Hostile
Hostel) is owed "the creature behind a land".

By hand from the counted shares before the code (limited / Brawl, points of win chance):
Aetherblade Agent 12.07 / 10.72 (its front alone 10.41 / 9.16; its 3/3 with deathtouch cast
in its place 14.44), Order of the Mirror 10.76 / 9.54 (8.85, 12.79), Hinterland Logger 10.25 /
9.10 (8.85, 14.55), Ulvenwald Captive 7.93 / 7.75 (6.84, 15.04), Skyclave Aerialist 11.77 /
10.36 (9.61, 13.83), Invasion of Mercadia 5.62 / 5.97 (a 3/3 for two 12.79), The Legend of Roku
4.93 / 4.72 (12.62), Voldaren Pariah 10.08 / 7.32. A back equal to its front adds 0.

The review's round against the slice as first built (`66f1f4f3d`), played pool, the body
family: 108 cards move, every one two-faced; 141 cells a board, 37 gained (the turnings' mana
and life) and Westvale Abbey's body lost (a land in front). Limited, points: 73 up, 31 down;
the largest are the Sieges (Invasion of Dominaria 8.57 to 9.91, Invasion of Tarkir 9.65 to
10.80, Invasion of Zendikar 4.89 to 5.96).

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: the attacks spent on a Siege are not charged; a waterbend cost (Aang, Swift Savior) is
  not charged. The curve for mana is a pooled one over cards of different costs.
- EITHER WAY: a trigger or a count of its own (BB.3) and another permanent (BB.6) read ONE
  pooled share over cards that differ much. HIGH: Emet-Selch (.04 on the third turn), Avatar
  Aang (.00), Sidequest: Raise a Chocobo (.02). LOW: Town Gossipmonger (.83), Kuja (.90).
- Daybound reads the older Werewolves' count, borrowed: LOW. No daybound card is in it.
- NOTHING: haste on the back; a back that has a drawback or a size no board carries (Neo
  Exdeath, Werewolf of Ancient Hunger); craft (CR 702.167a; The Grim Captain); an instant or
  sorcery in front (Esper Origins); disturb. These stay owed.
- The other families go on reading the front's body, and an ability on the back once, on the
  turn after the front's mana value (`impact.transformed_once`), not on these counts.
- A Saga creature on the back that ends itself is still counted by the removal number as a
  creature of yours lost (Jecht, Crystal Fragments), beside a stay that already holds its end.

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
