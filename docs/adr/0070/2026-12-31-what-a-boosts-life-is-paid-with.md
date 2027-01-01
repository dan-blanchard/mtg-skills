# What a boost's life is paid with, and which way the sheet's stated figures err

What two reviewers of the joined line of open-top-2 found, limited alone. Every figure is a seen copy's; the ranges in
`tests/mtg-utils/test_links_open_top_2_mended.py` stand round sums by hand.

- **A price is held under its points only where points are all it buys** (`prices._gains_life`). Civil Servant taps another
  creature for +1/+0 and lifelink; the tapped creature's block, .42 points, was cut to the .05 points beside the .77 life.
- **Energy paid at the beginning of combat is paid for that combat.** Where a card's own creature is what gains the lifelink, its
  uses are attacks (`ability_boost_impact._bought_as_it_attacks`), not the average creature's .42 a turn; a payment of the turn the
  card comes, when it cannot attack (CR 302.6), stands for the next combat on the share of copies still out. Voltstorm Angel 1.13
  life. OPEN: by its own energy curve .27 of .69 payments a cast copy are made on that turn. Read as attacks they give 1.42, left
  out .77; no log says what they were kept for.
- **Two who gain it add up, two options of one choice do not.** "This creature and up to one other target creature both gain
  your choice of ..." reads each recipient of the picked branch (Ballroom Brawlers 2.65); two targets of one instruction gain it
  on as many as attack (Tale of Tinúviel .47). Of a choice of keywords the better option alone is read at every use, and a haste
  left out is named in the figure's word (Butcher of the Horde 2.21 life, or its attacks, .97). `BoostLink.either` names the branch of
  every keyword a choice gives; it was empty for all but the first reader of it.
- **A choice says so.** Life that is one option of a choice is "one of N options ...: at most" (decision 125, ruling G808), and the
  row of another option prints that option's own number: Ezrim's vigilance .11 points, no longer the lifelink's 2.04 life. A
  lifelink's row is in life points, not in points of win chance.

## Words that say which way a figure errs

No figure moves by these. Each is found by what the link does (`errs._read_by_the_average`), never by a card's name.

| what is read | word | measured against |
|---|---|---|
| a mana ability handed to a kind, on the card alone | stated, LOW | Great Divide Guide .90 read, 1.4 spent beyond the lands |
| one mana more at the tap of a token the card makes | HIGH | Roxanne .90 read, .61 spent |
| a permanent made a creature at each combat | HIGH | Synthesizer Labship 3.5 read, 1.6 to 2.4 by hand |
| a spell that takes all attackers, at the average attack | LOW | Settle the Wreckage .80 read, 1.1 to 1.2; Aetherize .50, .85 |
| a copy of what another line exiled, where it may exile nothing | HIGH | Mardu Siegebreaker, not counted |

Beside them: a count that comes with nothing to aim at too is said at the share that is read of it (Labship: .62 of 2.53, not .94);
half of the cards another line exiles are said to be taken as played (Tinybones); and a payment of life on its line is the share of
it that the card's figure counts (Call of the Ring -4.28, where the line printed -6.18).

## BEFORE ANYTHING READS THESE NUMBERS

Of limited's 7,226 cards six move (`impact/mend-next-90/moved.tsv`): Civil Servant in `prices`, Voltstorm Angel, Ballroom
Brawlers, Butcher of the Horde and Tale of Tinúviel in `boosts`, Iridescent Tiger in `mana` (the amendment of what a card's own
lines bring each other). Brawl and Commander were not compared. No signal, lane or preset moves.

Stated: that a payment of the turn a creature comes is kept for its next combat (either); that the better option of a choice is
picked at every use (HIGH); that the average creature stands for the second one Ballroom Brawlers' player picks (LOW).

## Merged (2026-12-31)

- The merge gate on `8ffeeeeb5515cb166a307e24b376c000fbab8cc3` (on main `aa2e7fffa`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 4 cards; events on 15 cards; removal_row on 2 cards; theirs on 15 cards; wipe_row on 2 cards; yours on 6 cards; need pages (Commander board): 148 in order, 148 in values, 0 needs on one side only; need pages (Historic Brawl board): 82 in order, 82 in values, 0 needs on one side only.
  - NUMBERS: 35566 cards, 853584 cells; cards moved per value: bodies 4, events 15, gained 44, mana 37, removal_row 2, theirs 15, wipe_row 2, yours 6
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 18067; body 3, boost 11212, death 1, draw 8481, leave 1, mana 27; loose or errored: 0
  - LINK VALUES: cards differing 164; body 7, draw 65, mana 76, removal 17; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 401; bodies made (no token) 3 cards, 4 cells (changed word 3, moved 2); boosts 238 cards, 987 cells (changed status 20, changed word 29, gained a figure 88, lost a figure 35, moved 200); card draw 43 cards, 56 cells (changed status 20, changed word 9, gained a figure 1, moved 40); creature body 1 cards, 1 cells (moved 1); creature tokens' bodies 6 cards, 9 cells (changed word 3, moved 5); effect events 13 cards, 27 cells (changed word 8, moved 11); life 11 cards, 36 cells (changed word 1, gained a figure 10, lost a figure 1, moved 1); mana 60 cards, 93 cells (changed status 3, changed word 53, gained a figure 27, moved 13); prices 2 cards, 6 cells (changed word 1, moved 2); removal 26 cards, 49 cells (changed word 19, gained a figure 7, moved 19); second cast 11 cards, 6 cells (changed word 9, moved 2); tokens 4 cards, 12 cells (changed word 2, gained a figure 2, moved 2); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35566 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 507 needs; needs on one side only 0; pages changed in order 148; per-card values changed 148; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 344 needs; needs on one side only 0; pages changed in order 82; per-card values changed 82; commanders' need lists differ False
  - source stamp: equal (a7a164621417)
- CI's checks (run the way CI sees the machine): 9 suites done, 34901 tests passed (31423, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - READ (nonland): 78.9% of play (8,360 of 11,142 cards)
  - PRICED (nonland): 61.3% of play (6,246 of 11,142 cards)
  - OWED (nonland): 0.1% of play (39 of 11,142 cards)
  - READ (lands): 91.4% of play (616 of 726 cards)
  - PRICED (lands): 84.2% of play (543 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 97.8% of play (6,141 of 6,832 cards)
  - limited: PRICED (nonland): 79.1% of play (4,630 of 6,832 cards)
  - limited: OWED (nonland): 0.1% of play (8 of 6,832 cards)
  - limited: READ (lands): 99.1% of play (368 of 394 cards)
  - limited: PRICED (lands): 93.7% of play (328 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 6 cards changed class (0.11% of play weight); covered +6 (0.11%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- Read instead of scored: on Commander's and Historic Brawl's need pages the figures of four cards move, and three of them change place (Mardu Siegebreaker up, its copies are sacrificed; The Cloning of Shredder up, three tokens; The Misty Mountains Cold down; Soul Foundry's copies now carry a figure), each looked up and right. No lane changed. Thousand Winds on Commander falls from .50 to .31 creatures removed, the wrong way (three opponents' attackers stay tapped): known, waits for Commander's own step.
