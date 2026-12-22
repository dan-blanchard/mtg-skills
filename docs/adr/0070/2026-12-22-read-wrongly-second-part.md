## Read wrongly, second part (slice misreads-2, 2026-12-22)

A second reading of the played cards against their text found 39 more cards read wrongly with no flag (the first part:
"read wrongly without a word"). Four of its shapes are mended here,
the heaviest first; the rest is in the backlog, by name.

**1. A death replaced is no second loss** (`deaths._leaves_nothing`). "If this creature would die, exile it instead"
(Possessed Skaab, Wildwood Escort) read as a creature of YOURS lost, 0.73 a copy, as much as a sacrifice. The replaced event
never happens (CR 614.6), and what ended the creature is counted where it is: a card's own `Moved` replacement whose event
goes to the graveyard builds no leave link. Progenitus and its kin (shuffled in instead) are the same shape; the first part's
test that kept Progenitus's link is turned round.

**2. A card taken into the hand from the cards just milled** (row MT.1; `DrawLink.milled`, `takes_filter`). "Mill three cards.
You may put a land card from among them into your hand" had no draw link and no word. It is one card gained times the chance
that one of its kind is there, `1 - (1 - s) ** n`, the form a revealed hand is read by: s the stated land share of a deck
(0.425) for a land, else the rest of the deck times the kind's share of a limited deck's nonland cards (`data/card_kinds.json`),
carried to Brawl and Commander. No reading of "among the top N" existed to reuse: a typed look (`Dig`) is still read as found
(fix G, 2026-12-02). An "if you don't" beside it is not weighed again: the chance is the doing's own.

**3. Counters on the token just made** (row BT.1; `BoostLink.on_made`). Phase's `LastCreated` target was left out as "the
token count's", and the token count holds no size. The counters are now a boost of that token: the band step of the body's
rent from its printed size to its size with them, over its stay, with the counters placed beside it as events. A fixed number is read; an
X or a counted number is open with its word (Snarl Song, Outlaw Stitcher, Emil, Wild Hypothesis).

**4. A replacement of life you would gain** (`life_impact.MORE_LIFE`) has no number: with no other gain nothing is gained (CR
119.10). Its word says so (Knight of Dawn's Light, Phial of Galadriel, The Wind Crystal, Leyline of Hope, Cleric Class).

| limited, a seen copy | before | by hand | after |
|---|---|---|---|
| Possessed Skaab, yours lost | 0.73 | 0 | none |
| Ainok Wayfarer, cards | none | 0.810 x 0.95 x 0.872 = 0.671 | 0.670 (Brawl 0.579) |
| Town Greeter, cards | none | 0.891 x 0.828 = 0.738 | 0.737 (Brawl 0.637) |
| Patient Naturalist, cards | none | 0.810 x 0.95 x 0.836 = 0.643 | 0.644 |
| Fallaji Archaeologist, cards | none | 0.54 x 0.828 = 0.45 | 0.452 |
| Additive Evolution, counters placed | none on the token | 3 x 0.669 x 0.95 = 1.91 | 1.91, 2.6 points |
| Knight of Dawn's Light, life | 0.828 | 0 without a gainer | open |

**After the review** (G568, G576). An arm of a milled card's filter that asks two types at once ("an artifact creature card",
Szarekh, the Silent King) is read as `_one_core_type` reads it: open, never either type. "If this creature would die, exile it
instead" on the card's own body is a LEARNED line, "goes to exile, not to a graveyard" (group drawbacks, one a card): the
body number does not hold where the card goes. It is told by the replacement's shape (its own body, a graveyard-bound move, an
exile with no counters; CR 614.6), so a back face's "would be put into a graveyard from anywhere" is that shape too; Darigaaz
Reincarnated, exiled with egg counters to return, is not. Rosheen's milled take, which drops "with {X} in its mana cost", is open
by a row of `data/open_lines.json`.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a "you may" is read as taken; the Treasure of Patient Naturalist and the counter of Ostrich-Horse still read the one
  condition value, where the land is missed one time in five.
- LOW: "up to two" (Silvan Rally, Rickety Gazebo, Smuggler's Surprise, Transwarp Hub: phase drops the number) reads one, 0.89
  for 1.48 by hand on the first; "any number" (Vivien on the Hunt, 1.15) and "and/or" (Sludge Titan) the same; a named creature
  type beside other kinds (Free the Fae's Faerie); the best of several takes no more than one; a 0/0 token's counters read its
  step from the lowest band, not from nothing; Fractal Tender's counters are read on 0.49 tokens (one use, held back) where
  the token count says 1.13 made: LOW by about 2.3 times.
- UNREAD: Fallaji Archaeologist's counter where the take misses (0/3 to 1/4 crosses a band), 1.65 points on limited and 1.42
  on Brawl, on a unit the meter calls covered.
- BESIDE ITS SISTERS: a typed look (Contagious Vorrac 1.39) counts its find as certain and the cards it puts back as filtered, so it
  stands high beside a mill that takes a land (Town Greeter 0.737).
- NOTHING: a counted number of milled cards (Nashi); X and counted counters on a new token.

### The slice's own census

Against `ae99d60f1`, the whole bulk on three boards (`slice-kit census --all`), 456 of 276,002 cells differ: removal, 19
cards lose a "yours lost" figure and 12 more a word; card draw, 45 (37 gain a figure); life, 17 (16 fall open); boosts,
Additive Evolution and Fractal Tender gain figures and 37 gain a word; second cast, Retrieve the Esper. The review's fixes
move one figure (Szarekh, to its word) and add the learned line on 28 cards (Possessed Skaab, Wildwood Escort, Gloomshrieker and 25 disturb
back faces): 0.064% of limited's play, 0.086% of the Brawl and Commander pool. Limited's READ, by quick
rows: 92.427 to 92.388 (Knight of Dawn's Light, Cleric Class, Phial of Galadriel and The Wind Crystal fall open).

## Merged (2026-12-22)

- The merge gate on `77d687022` (on main `e72db804a`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 1 cards; events on 3 cards; theirs on 5 cards; yours on 21 cards; lanes on 14 cards; need pages (Commander board): 365 in order, 368 in values, 0 needs on one side only; need pages (Historic Brawl board): 204 in order, 208 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 1, events 3, gained 42, theirs 5, yours 21
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 17706; body 2, boost 11015, death 7, draw 8093, labels (link facts under a label only) 1, leave 43, protection 2; loose or errored: 0
  - LINK VALUES: cards differing 79; body 1, draw 50, removal 28; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1699; arrivals 36 cards, 252 cells (changed word 15, moved 35); boosts 796 cards, 2770 cells (changed status 1, changed word 70, lost a figure 21, moved 731); card draw 50 cards, 129 cells (changed status 2, changed word 6, gained a figure 39, lost a figure 1, moved 3); effect events 740 cards, 2130 cells (changed word 60, gained a figure 684, moved 3); life 21 cards, 60 cells (changed word 18, gained a figure 2, lost a figure 16, moved 2); mill 3 cards, 6 cells (changed word 1, gained a figure 2); protection 10 cards, 30 cells (changed word 2, gained a figure 8, moved 1); removal 105 cards, 312 cells (changed word 36, gained a figure 3, lost a figure 34, moved 56); second cast 9 cards, 33 cells (gained a figure 8, moved 1); tokens 1 cards, 3 cells (gained a figure 1); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 14 ["Chandra, Flame's Fury", 'Daxos the Returned', 'Emrakul, the World Anew', 'Monstrous War-Leech', 'Rise and Shine', 'Shaile, Dean of Radiance // Embrose, Dean of Shadow', 'Shatterskull Charger', 'Simian Sling', 'Smoldering Stagecoach', "Tormentor's Helm", 'Unstable Experiment', 'Urborg Lhurgoyf', 'Ursine Monstrosity', 'Venerable Warsinger']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 365; per-card values changed 368; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 204; per-card values changed 208; commanders' need lists differ False
  - source stamp: equal (cc7b4e3c22c5)
- CI's checks (run the way CI sees the machine): 9 suites done, 25060 tests passed (21582, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 67.9% (7,567), the land drop 0.4% (39), partly 28.1% (3,132), unread 3.6% (403), other 0.0% (1)
  - READ (nonland): 71.6% of play (7,606 of 11,142 cards)
  - PRICED (nonland): 58.9% of play (5,965 of 11,142 cards)
  - OWED (nonland): 0.4% of play (91 of 11,142 cards)
  - READ (lands): 86.0% of play (514 of 726 cards)
  - PRICED (lands): 81.5% of play (458 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 90.3% of play (5,416 of 6,832 cards)
  - limited: PRICED (nonland): 75.5% of play (4,269 of 6,832 cards)
  - limited: OWED (nonland): 0.8% of play (60 of 6,832 cards)
  - limited: READ (lands): 89.6% of play (306 of 394 cards)
  - limited: PRICED (lands): 84.2% of play (284 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 398 cards changed class (3.57% of play weight); covered +10 (0.01%), -388 (3.56%)
  - lands: 19 cards changed class (1.94% of play weight); covered +0 (0.00%), -19 (1.94%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
