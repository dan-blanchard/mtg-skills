## Read wrongly without a word (slice forge-misreads, 2026-12-22)

**OVERTURNED 2026-12-23 by the owner** (the amendment "our parser reads the line, or nobody does"): the two tables
of words said otherwise this section describes are deleted. What it says of a card's reading stands as a target for a
rule; what it says of the tables is history.

A line we read wrongly counts as READ and teaches the refit a wrong worth. 61 limited cards were found so by hand from their
oracle text; read again on `a49638d82`, 18 are right now. This slice mends 18 more (25 are left): by SHAPE where one mend
serves every card that has it, and by the ability's own words where phase dropped or misread a clause.

**1. The card's own "~" that leaves nothing** (`deaths._leaves_nothing`). Three shapes read a creature as its own loss, on YOUR
side: a replacement's object is what the replaced event moves (CR 614.1a: Kalitas, Vren, Misery's Shadow, Liesa, Valentin,
Valgavoth: 0.62 to 0.87 creatures of yours); a creature that enters with -1/-1 counters enters that size (CR 614.12; Patched
Plaything, Moonshadow, Slumbering Walker, Reaping Willow, Noxious Hatchling, Heirloom Auntie: 0.73 to 0.90), a line its body
now says it reads; an ability that works only from the graveyard finds the card there (Loathsome Troll: 0.35).

**2. A second cast is a cast from the graveyard** (`paid_costs.FROM_THE_YARD`, a third way beside "paid" and "not paid"). "If
this spell was cast from a graveyard" was 0 on both casts; it holds on the second, an "instead" under it too: Nibelheim Aflame
draws, Ruthless Negotiation draws, Increasing Devotion makes ten, Plunder the Trollshaws draws two, Moment of Glory's counters.

**3. Tokens instead of tokens** (CR 614.6: a replaced event never happens) make none of their own: Jinnie Fay (0.837 to
nothing), Divine Visitation, Draconic Visitor, Fisher's Talent. Their lines are OPEN: no number reads what the change is worth.

**4. A payment another player is asked.** An ability given to an enchanted creature asks ITS controller (CR 109.5): Morgul-Knife
Wound's 2 life read as -5.91 of yours. The exile is counted in full, so the payment is no link beside it (one of the two happens).

**5. A discard only a player can make.** After damage to "any target", "that player discards" is conditional (Sonic Shrieker:
0.693 to 0.485).

**6. An ability phase reads in full, and wrongly** (`data/misread_abilities.json`, 13 rows on 12 cards, beside the reworded
clauses): phase's own parser reads the card once the clause is said in its words; the row's key is the ability's words AND
phase's whole reading of them. Phelia's "if it entered under your control" (2.80 to 1.96), Bounding Felidar's life, Starving
Revenant's draw beside its price, Hollow Marauder's draw, Invasion of Pyrulea's "if it's a land", Meathook Massacre II's
returns, Dark Salvation's tokens, Hide in Plain Sight's two cloaked bodies, Invasion of Regatha's damage, Tasigur's return,
Crashing Wave's stun counters, Soul of Emancipation's Angels (these two typed, read by no number yet).

**7. After the review.** `bodies.token_makers` is the one walk of a unit's token instructions (the life number raised on
five cards of tokens-instead). Hollow Marauder's draw waits on the card discarded (0.652 to 0.456). From Father to Son's
second cast keeps the plain line as its floor. A "they may pay" under a leave trigger is that permanent's controller
(Meathook Massacre II: theirs). Stun counters beside a tap, on creatures tapped already, have the tap family's word. Esper
Origins' back face ends on the second cast alone.

**8. Left open with a word.** By shape: a payoff at the Nth counter ("waits for the Nth counter": a CounterAdded trigger with a
threshold, no lore counter; no number; the card-draw links stay as facts, marked, and no number counts them; the
life, arrival, boost, graveyard and token reads build none), and a copy of a card that may be cast ("a copy cast for free"; its other numbers
stay). By phase's whole reading (`data/open_lines.json`): Nahiri's Wrath, Unstable Glyphbridge, Mikey & Don, Emrakul the
Promised End, Tamiyo Field Researcher, Consign // Oblivion.

**Also moved** (named for the census): From Father to Son, Vile Consumption (the payment is yours too where all creatures have
the ability), Increasing Savagery, Increasing Vengeance, Secrets of the Key, Tidings of War. No key view holds any of the
links the first fix drops, so the lanes are unmoved.

**Coverage, limited** (nonland): READ 91.4% to 91.3% (5,563 to 5,549 of 6,832), PRICED 4,497 to 4,486 cards. Fifteen cards fall
open: Political Triumph, Mikey & Don, Loathsome Troll, Robot Domination, Shiko, Roving Actuator, Jinnie Fay, Doom Reigns
Supreme, Rewrite History, Baron Helmut Zemo, Tamiyo Field Researcher, Nahiri's Wrath, Consign // Oblivion, Reenact the Crime,
Mizzix's Mastery. Invasion of Regatha becomes read.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: Sonic Shrieker (the discard happens only where no creature was shot: 0.693 - 0.496 = 0.197 by hand, against 0.485);
  Phelia (the one condition value: a player who exiles the opponent's permanent earns no counter); Tasigur (the opponent picks the card).
- LOW: Hollow Marauder (an opponent with no hand discards nothing, and you draw); From Father to Son (the second cast reads
  the search alone); Starving Revenant (one of two cards); Invasion of Pyrulea (a double-faced card draws too); Hide in Plain Sight (which two
  of five); The Final Days' second cast (a counted number of tokens reads one); Dark Salvation (Zombies already there).
- LOW: Midnight Clock's twelfth counter comes by itself (one an upkeep) and reads no number like the rest of its shape.
- LOW: the other aftermath second halves (phase writes no record for any of them) are unread with no word; an emblem beside a
  counted effect is silent but on Tamiyo.
- Still wrong, by shape, in the backlog's line "read wrongly without a word".

### The slice's own census

The census against base a49638d82, played pool: cells compared 111883, differ 228.

| family | board | cells differ | cards | median rel | max rel |
|---|---|---|---|---|---|
| arrivals | brawl | 2 | 1 | - | - |
| arrivals | commander | 2 | 1 | - | - |
| arrivals | limited | 2 | 1 | - | - |
| bodies made (no token) | brawl | 1 | 1 | - | - |
| bodies made (no token) | commander | 1 | 1 | - | - |
| bodies made (no token) | limited | 1 | 1 | - | - |
| boosts | brawl | 5 | 3 | 0.3 | 0.3 |
| boosts | commander | 5 | 3 | 0.3 | 0.3 |
| boosts | limited | 5 | 3 | 0.3 | 0.3 |
| card draw | brawl | 10 | 7 | 2 | 2 |
| card draw | commander | 10 | 7 | 2 | 2 |
| card draw | limited | 10 | 7 | 2 | 2 |
| effect events | brawl | 2 | 2 | - | - |
| effect events | commander | 2 | 2 | - | - |
| effect events | limited | 2 | 2 | - | - |
| graveyard | brawl | 1 | 1 | - | - |
| graveyard | commander | 1 | 1 | - | - |
| graveyard | limited | 1 | 1 | - | - |
| life | brawl | 4 | 3 | - | - |
| life | commander | 4 | 3 | - | - |
| life | limited | 4 | 3 | - | - |
| removal | brawl | 35 | 34 | 0.6411 | 0.641 |
| removal | commander | 35 | 34 | 0.6599 | 0.66 |
| removal | limited | 35 | 34 | 0.7725 | 0.772 |
| second cast | brawl | 10 | 9 | 1 | 2.833 |
| second cast | commander | 10 | 9 | 1 | 3.161 |
| second cast | limited | 10 | 9 | 1 | 2.97 |
| taps | brawl | 1 | 1 | 0 | 0 |
| taps | commander | 1 | 1 | 0 | 0 |
| taps | limited | 1 | 1 | 0 | 0 |
| tokens | brawl | 5 | 5 | - | - |
| tokens | commander | 5 | 5 | - | - |
| tokens | limited | 5 | 5 | - | - |

## Merged (2026-12-22)

- The merge gate on `ae99d60f1` (on main `65339d781`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 10 cards; events on 30 cards; removal_row on 2 cards; theirs on 38 cards; yours on 135 cards; lanes on 9 cards; need pages (Commander board): 497 in order, 499 in values, 0 needs on one side only; need pages (Historic Brawl board): 339 in order, 341 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 10, events 30, gained 47, removal_row 2, theirs 38, yours 135
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 23679; body 29, boost 10982, death 6265, draw 8049, labels (link facts under a label only) 1257, leave 9899, mana 6; loose or errored: 0
  - LINK VALUES: cards differing 134; body 10, draw 50, removal 74; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1481; arrivals 60 cards, 195 cells (changed word 39, gained a figure 18, lost a figure 2, moved 3); bodies made (no token) 2 cards, 3 cells (changed word 1, gained a figure 1); boosts 554 cards, 1720 cells (changed status 13, changed word 216, gained a figure 170, lost a figure 2, moved 358); card draw 79 cards, 268 cells (changed status 2, changed word 12, gained a figure 30, lost a figure 9, moved 37); cost changes 30 cards, 176 cells (changed word 30, gained a figure 21, moved 9); counterspells 6 cards, 31 cells (changed status 6, changed word 1, moved 6); creature body 17 cards, 37 cells (changed status 17, moved 14); effect events 20 cards, 63 cells (changed word 1, gained a figure 1, lost a figure 19); flash ambush 1 cards, 2 cells (moved 1); graveyard 5 cards, 15 cells (changed status 3, changed word 1, lost a figure 2, moved 3); life 29 cards, 90 cells (changed word 5, gained a figure 3, lost a figure 8, moved 18); locks 4 cards, 2 cells (changed word 3, moved 1); mana 5 cards, 18 cells (changed status 2, changed word 1, moved 3); mill 141 cards, 252 cells (changed status 2, changed word 8, gained a figure 7, moved 134); protection 36 cards, 222 cells (changed word 1, gained a figure 1, moved 35); removal 580 cards, 2447 cells (changed status 8, changed word 128, gained a figure 464, lost a figure 121, moved 133); second cast 16 cards, 47 cells (changed word 2, gained a figure 2, moved 14); taps 5 cards, 16 cells (changed status 1, changed word 2, moved 4); tokens 10 cards, 30 cells (changed word 2, gained a figure 1, lost a figure 6, moved 3); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 9 ['Bounding Felidar', 'Crashing Wave', 'Dark Salvation', 'Hide in Plain Sight', 'Hollow Marauder', 'Invasion of Regatha // Disciples of the Inferno', 'Meathook Massacre II', 'Soul of Emancipation', 'Starving Revenant']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 497; per-card values changed 499; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 339; per-card values changed 341; commanders' need lists differ False
  - source stamp: equal (06b295015809)
- CI's checks (run the way CI sees the machine): 9 suites done, 24848 tests passed (21370, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 71.4% (7,959), the land drop 0.4% (40), partly 24.6% (2,739), unread 3.6% (403), other 0.0% (1)
  - nonland, play-weighted: covered 73.4%, the land drop 1.9%, partly 21.9%, unread 2.8%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 72.0% (523), partly 23.4% (170), unread 3.2% (23), other 0.0% (0)
  - READ (nonland): 75.3% of play (7,999 of 11,142 cards)
  - PRICED (nonland): 63.4% of play (6,470 of 11,142 cards)
  - OWED (nonland): 0.4% of play (94 of 11,142 cards)
  - READ (lands): 87.9% of play (533 of 726 cards)
  - PRICED (lands): 83.5% of play (478 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 92.4% of play (5,623 of 6,832 cards)
  - limited: PRICED (nonland): 79.1% of play (4,560 of 6,832 cards)
  - limited: OWED (nonland): 0.8% of play (63 of 6,832 cards)
  - limited: READ (lands): 92.3% of play (315 of 394 cards)
  - limited: PRICED (lands): 86.8% of play (292 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 115 cards changed class (0.66% of play weight); covered +85 (0.48%), -24 (0.16%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
- Merged with six others as the seventh stack; the scored run N225 against N224 changed no swap on the 95 decks.
