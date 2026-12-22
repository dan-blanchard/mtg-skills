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

### Merged (DATE)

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
