# The life a card counts

### The slice's own census

the life family (306 played cards), `second cast` (Gravitic Punch), `effect events` (Cecil), `silent` (Valakut Exploration), and the removal family on three cards (Arek and Broadside Bombardiers in words only).

A gain or a loss of as much life as the card COUNTS ("equal to its power", "for each creature you
control", "equal to that card's mana value") was one life, whatever it counted, and once a game. It is now
read at what it counts, or reads nothing with a word.

**One function.** `how_many.amount_key` names what an instruction counts: the key every family already asks
(`boosts._count_key`), and an object's own amounts, by the tree: another creature's toughness, a mana value by
where the object comes from (the instructions before it: a card revealed or exiled from a library's top, one put
back from a graveyard, a permanent aimed at with its printed bound, the spell a cast trigger names, what a cost
gave up), the excess of a fixed damage. `how_many.amount_on` gives its mean on an own turn. The life link carries
the key (`LifeLink.amount_key`, `amount_times`, `amount_made`: the artifacts the same ability made just before).
A repeating ability whose amount is read is counted at its own rate, no longer once.

**The readings** (QUICK PASS, row LA.1): counts at the levels the boards hold; its own printed power or toughness,
also as it dies or sacrifices itself (counters unread); another creature's, the board's average creature's; mana
values: 3.0 for a nonland card (a spell, what a cost gave up), 1.7 for a library's top card revealed, exiled or looked
at (a land's is 0, CR 202.3a; the land share is `Board.hand_land_share`, stated for a held hand: a loan), 2.0 to 3.0
for a creature card in a graveyard by turn, 2.75 for a permanent aimed at (2.15 at three or less); X paid, a multiple
or half of it, at the stated X of 3; half YOUR life at `Board.your_life`; a creature's colours .91 (1 less .188
colourless plus .098 multicoloured); damage a creature was dealt, a creature's power. "That much" of any other event is
ONE, a floor (row LA.2).

**The card itself counted.** Where no file holds the count and the card is one of what is counted, it reads ONE times
the printed multiple, a floor: a Shrine off limited, your party, a creature type in common, Locus, an attacking Elf.
Your colourless permanents are at least your lands (CR 105.2c).

**Your own step.** A loss of "the life that player lost this turn" on each end step is counted on your own step alone:
the loss read is the one of your turn. The other turns' loss is uncounted (LOW).

**Nothing, with a word.** `UNREAD_AMOUNT`: no file holds the count (speed, an opponent's life total, counters other
than its own +1/+1 on arrival, cards exiled or discarded this way, nonbasic lands). `YOUR_LOSS`: "that much" life of
yours, for a floor of a loss reads the card better than it is. `ITS_OWN`: the card makes what it counts (Smaug's
Treasures), which an average deck's count does not answer.

**The census against the base** (`046a117cf`), a number the tuner reads among it: the life family (306 played cards), `second cast` (Gravitic Punch), `effect events` (Cecil), `silent` (Valakut Exploration), and the removal family on three cards (Arek and Broadside Bombardiers in words only). Ayara, Widow of the Realm
moves in the REMOVAL family, accepted by name (the coordinator's ruling on the review's F1): with her line read she is a
sacrifice outlet, so `_tuner/issues._sacrifices_made` and `_own_deaths_made` go from 0 to .257 (Brawl .239, Commander
.222) and `impact(.., "yours")` from .244 to .501 on limited, and the registry gets `yours: paid` .192 and
`paid artifact` .065. The stack is scored.

### BEFORE ANYTHING READS THIS NUMBER

- WHERE THE LIFE IS YOURS TO LOSE OR THEIRS TO GAIN, "LOW" MEANS THE CARD READS BETTER THAN IT IS (Swords to
  Plowshares, Solitude, Condemn, Emeritus of Truce, Feed the Swarm, Reanimate, Dire Tactics, Orzhov Charm): you choose
  the best victim, whose power or mana value is above the average read. The figure stands (the base was twice as wrong
  the same way).
- HIGH: the VICTIM's own pick (Tribute to Hunger takes the least toughness); a sacrificed TOKEN of the card's own
  (Wick's Snail is 1/1 and grows, read 2.22); an artifact or Equipment given up (a token's mana value is 0); a
  noncreature spell's mana value; a nonland card exiled "this way" (Hidetsugu, Devouring Chaos: no share for the lands
  exiled, and filed as what a cost gave up); a permanent given up read at a nonland card's mana value; a drain that
  counts your small creatures counts them on every attack; X with two or three {X} in the cost (Crackle with Power);
  a card cast face up that reads its turned-over trigger (Pyrotechnic Performer); an opponent who may sacrifice or
  discard instead (Osseous Sticktwister); a token given up (Ayara).
- LOW: a removal aimed at the best creature gives its controller more than the average's power or mana value (where
  the life is theirs to lose); a creature's power without its counters; a count a deck is built round; growth unread;
  the kicked cast's wider target; an event nobody rates counts once; the other players' turns of an each-end-step loss;
  a loss under "you may reveal" (Sorin the Mirthless, like Dark Confidant right a use) is held to one use, and as a loss
  of yours that reads the card better than it is.
- The life lost by the player it is aimed at and the life you pay stay apart, as before.
- An "any target" damage of a counted size is read here in life; the removal number's own reading of the same size
  is not changed.

## Merged (2026-12-23)

- The merge gate on `3d80934e61048c1112a76b6dec2b0e97d8231eae` (on main `ae478989f`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 190 cards; events on 8 cards; removal_row on 3 cards; theirs on 6 cards; yours on 9 cards; need pages (Commander board): 311 in order, 316 in values, 0 needs on one side only; need pages (Historic Brawl board): 185 in order, 189 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 190, events 8, mana 38, removal_row 3, theirs 6, yours 9
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 17913; body 2860, boost 52, death 6267, draw 8103, labels (link facts under a label only) 1257, leave 9808, mana 38; loose or errored: 0
  - LINK VALUES: cards differing 214; body 176, mana 38; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1606; arrivals 14 cards, 36 cells (changed word 10, gained a figure 4, lost a figure 4, moved 1); bodies made (no token) 2 cards, 0 cells (changed word 2); boosts 69 cards, 239 cells (changed word 50, gained a figure 9, lost a figure 17, moved 16); card draw 150 cards, 483 cells (changed word 1, gained a figure 138, lost a figure 21, moved 3); cost changes 4 cards, 0 cells (changed word 4); creature body 3 cards, 9 cells (changed status 3, moved 3); creature tokens' bodies 72 cards, 221 cells (changed word 12, gained a figure 6, lost a figure 18, moved 50); creatures taken 1 cards, 9 cells (lost a figure 1); effect events 18 cards, 51 cells (changed word 1, gained a figure 1, lost a figure 14, moved 2); flash ambush 1 cards, 6 cells (moved 1); graveyard 3 cards, 12 cells (gained a figure 1, lost a figure 3); life 889 cards, 2451 cells (changed status 498, changed word 373, gained a figure 17, lost a figure 365, moved 402); mana 38 cards, 114 cells (changed status 7, gained a figure 31, moved 7); mill 36 cards, 108 cells (changed word 2, gained a figure 34, lost a figure 2); protection 1 cards, 0 cells (changed word 1); removal 238 cards, 715 cells (changed word 227, gained a figure 4, lost a figure 209, moved 18); second cast 13 cards, 39 cells (changed word 1, gained a figure 4, lost a figure 5, moved 4); tokens 193 cards, 561 cells (gained a figure 6, lost a figure 18, moved 172); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 311; per-card values changed 316; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 185; per-card values changed 189; commanders' need lists differ False
  - source stamp: equal (26b91b3b750d)
- CI's checks (run the way CI sees the machine): 9 suites done, 26084 tests passed (22606, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 68.8% (7,671), the land drop 0.4% (41), partly 27.0% (3,011), unread 3.8% (419), other 0.0% (0)
  - READ (nonland): 72.9% of play (7,712 of 11,142 cards)
  - PRICED (nonland): 58.8% of play (5,965 of 11,142 cards)
  - OWED (nonland): 0.1% of play (31 of 11,142 cards)
  - READ (lands): 84.5% of play (511 of 726 cards)
  - PRICED (lands): 78.7% of play (453 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 91.6% of play (5,502 of 6,832 cards)
  - limited: PRICED (nonland): 75.6% of play (4,269 of 6,832 cards)
  - limited: OWED (nonland): 0.0% of play (1 of 6,832 cards)
  - limited: READ (lands): 89.6% of play (306 of 394 cards)
  - limited: PRICED (lands): 86.3% of play (284 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 91 cards changed class (0.54% of play weight); covered +16 (0.11%), -69 (0.42%)
  - lands: 10 cards changed class (3.35% of play weight); covered +5 (0.84%), -9 (3.35%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- stack 12, gate N232
