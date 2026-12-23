## Amendment (2026-12-22): how many tokens a card makes

The coordinator's G592 (3). The token count (`impact.bodies`, which the tuner reads) took an X or a counted number of
creature tokens as ONE, and a repeating maker under any condition at the owner's one condition value, seven turns in ten.

- **A number the text counts** is its mean on the own turn the tokens are made (`how_many.levels_of`, by
  `token_counts.number_on`): the tokens are as many as the count, so the mean is the whole answer. A permanent's own
  ability counts the card itself where it is of the kind and out; a spell does not. An `{X}` paid (CR 107.3) is the mana
  you have that turn less the card's other cost, on the turns a card of its printed value is cast (`printed_value`).
  "For each opponent" is the board's opponents.
- **A repeating maker's condition** holds at its counted share of turns (`token_counts.holds`): life gained, a permanent
  of yours left, a second spell, an attack this turn, a kind entered, creatures of yours died, cards in a graveyard, what
  you control. A step of each player's turn adds both turns' shares. A price its trigger asks first is counted by nobody.
- **What nothing counts, in POINTS** (the coordinator's G613 and G616; the COUNT the tuner reads is unmoved by all of
  it: the owner's condition value and one token, 2026-12-08 and 2026-12-09, so no maker leaves a page of the tuner's):
  - a repeating maker under a condition no file counts goes off ONCE, at the one condition value, never above its
    repeating reading (`token_counts.as_read`, the rule removal, mana and card draw follow; row `TK.4`);
  - a number no file counts reads ONE token (row `TK.5`); the count already did;
  - a price a trigger asks first (`NO_RATE`), and a number of the card's own OTHER COPIES ("creatures you control named"
    itself: `OWN_COPIES`; the deck's to say), have no points and an open line. The count of the copies card keeps one
    token, as for any number.
- **A permanent counts itself** among what it counts where it is of the kind and out: a Shrine for "each Shrine you
  control", the one rule a body's size asks too (`how_many.counts_itself`); a spell does not.
- **An arm of an exclusive choice** is weighed by the outcomes' chance alone, never also by a counted condition
  (Scouring Swarm).
- **Own supply** (the owner's rule of 2026-12-16): where a condition or a number is one the card's own text brings about
  (its lifelink or other life gain for "if you gained life"; a token subtype it makes for "for each Food"), the average
  deck's figure is not used and the line reads as its kind reads an uncounted one.

### BEFORE ANYTHING READS THIS NUMBER

1. HIGH: an X takes all the mana of its turn, whatever else you would cast; late tokens are many of them (Secure the
   Wastes).
2. HIGH: an event "this turn" is read as if it came before what asks for it.
3. LOW: counters, power and cards the card gains after it enters are not counted; a deck built round the kind holds more
   (fit).
4. EITHER: one use for an uncounted condition (LOW in a deck built to meet it, HIGH for one seldom met) and ONE token
   for an uncounted number (LOW where large, HIGH where often none).
   LOW: Hidden Stockpile (its own sacrifice) and Rat King, Verminister bring part of their own condition and stay
   counted.
5. Brawl and Commander carry limited's counts but for your creatures, your mana and the opponents.

## Merged (2026-12-22)

- The merge gate on `38058ad39` (on main `d72f1250d`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 162 cards; events on 330 cards; removal_row on 146 cards; theirs on 539 cards; wipe_row on 1 cards; yours on 108 cards; label booleans on 2 cards; lanes on 1 cards; need pages (Commander board): 314 in order, 319 in values, 0 needs on one side only; need pages (Historic Brawl board): 186 in order, 188 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 162, events 330, gained 23, mana 2, removal_row 146, theirs 539, wipe_row 1, yours 108
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 20091; body 2860, boost 11039, death 6267, draw 33, labels 2, labels (link facts under a label only) 1257, leave 9808, mana 3, protection 23; loose or errored: 0
  - LINK VALUES: cards differing 290; body 167, draw 24, mana 2, removal 107; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1691; arrivals 112 cards, 379 cells (changed status 1, changed word 99, gained a figure 27, lost a figure 5, moved 54); boosts 157 cards, 331 cells (changed status 14, changed word 130, gained a figure 52, lost a figure 12, moved 30); card draw 23 cards, 69 cells (changed word 13, lost a figure 12, moved 12); cost changes 1 cards, 0 cells (changed word 1); counterspells 20 cards, 116 cells (changed word 19, gained a figure 17); creature body 1 cards, 3 cells (changed word 1, lost a figure 1); creature tokens' bodies 507 cards, 1023 cells (changed word 347, lost a figure 61, moved 304); creatures taken 1 cards, 9 cells (changed word 1, lost a figure 1); effect events 132 cards, 381 cells (changed word 14, gained a figure 109, lost a figure 5, moved 4); flash ambush 23 cards, 36 cells (changed status 1, changed word 22, gained a figure 9, moved 1); life 5 cards, 18 cells (changed word 3, lost a figure 3, moved 2); mana 2 cards, 9 cells (changed word 1, lost a figure 1, moved 2); protection 150 cards, 1737 cells (changed status 5, changed word 139, gained a figure 141, moved 16); removal 695 cards, 2151 cells (changed status 2, changed word 104, gained a figure 2, lost a figure 110, moved 579); second cast 17 cards, 69 cells (changed word 2, gained a figure 1, moved 15); taps 4 cards, 10 cells (changed word 3, gained a figure 2, moved 2); tokens 162 cards, 432 cells (changed status 1, changed word 2, lost a figure 1, moved 161); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 1 ['Run Away Together']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 314; per-card values changed 319; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 186; per-card values changed 188; commanders' need lists differ False
  - source stamp: equal (5ed7901cbd4d)
- CI's checks (run the way CI sees the machine): 9 suites done, 25623 tests passed (22145, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 70.0% (7,801), the land drop 0.4% (41), partly 26.2% (2,915), unread 3.5% (385), other 0.0% (0)
  - READ (nonland): 73.6% of play (7,842 of 11,142 cards)
  - PRICED (nonland): 59.7% of play (6,103 of 11,142 cards)
  - OWED (nonland): 0.2% of play (42 of 11,142 cards)
  - READ (lands): 87.1% of play (517 of 726 cards)
  - PRICED (lands): 81.2% of play (456 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 92.7% of play (5,612 of 6,832 cards)
  - limited: PRICED (nonland): 77.4% of play (4,399 of 6,832 cards)
  - limited: OWED (nonland): 0.2% of play (14 of 6,832 cards)
  - limited: READ (lands): 89.7% of play (308 of 394 cards)
  - limited: PRICED (lands): 84.1% of play (283 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 128 cards changed class (1.14% of play weight); covered +91 (0.89%), -35 (0.24%)
  - lands: 2 cards changed class (0.06% of play weight); covered +1 (0.00%), -0 (0.00%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
