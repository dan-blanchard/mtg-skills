# A line that asks for others is read at the average deck's share

Status: accepted. Date: 2026-12-27.

Amends ADR-0070 (the amendments "a card's own counts" and "a counted line is used as often as it was"). Limited alone: no figure
of another board moves.

## What was wrong

A line's own logged count marked `ceiling` could lower our figure and never lift it, since the players who hold the card build for
what the line asks for: a creature to tap, an artifact to give up, a legendary creature out. That is right only where they do have
more of it than anyone. Most have not: 145 of the 540 such lines ask for something the average deck has just as much of, and
stood at our own figure under a count that was good. Sunshot Militia's two tapped permanents: 2.90 uses a copy logged, .67 read.

## What holds now

- **The count times a share.** The share is what the average deck of the card's sets has of the thing asked for, over what the decks
  that hold the card have, both counted by one script in one unit on the line's own turns, what the card itself brings added to both
  (`average` in `data/own_counts.json`; the count: `docs/dev/methods/a-cards-own-counts-in-limited.md`). A chance is scaled where the
  line asks whether, a number where each use takes some away. Rivendell: .635 uses logged, a legendary creature out in .475 of the
  average deck's turns and .517 of its holders', so .58.
- **At .95 and over the count itself stands.** The holders have no more than anyone, so the line is their own (145 lines).
- **Where the holders have less than anyone** (26 lines, most of them cards that eat what they ask for), their count is the least that
  is read and the product the most, and our own figure stands between the two: nobody saw what the average deck would do with more.
  Never past the printed uses.
- **The price goes with what it buys.** Both read one count, so a card is given up as often as the line is used.
- **A target of a kind the card itself is, is no request**: "target creature you control" on a creature is the card's own line.
  Not where the line says "another", the card is given up for it or has left, or a spell says it.
- **What nobody can count stays a cap, and says LOW** where it reads under half (144 lines): a graveyard's size and kinds, energy, evidence,
  a second spell of a turn, one mode of several.
- **A line other cards set off (`printed only`) stays at the average deck's rate.** Its fit reads the rest.

## What moves

320 limited cards. Up: Sunshot Militia .66 to 2.75 life, Skullport Merchant .51 to 1.13 cards, Detective's Satchel .52 to 1.63
Thopters, Bonders' Enclave .27 to .72 cards. Down, where the holders do build for it: Lilypad Village .26 to .13 cards (a Bird, Frog, Otter or
Rat came on .26 of the average deck's turns and .53 of its holders'), Lake-town .24 to .12 points.

## Before anything reads it

- The shares are one script's count, to be made again by someone who did not write it.
- They compare decks at the end of each own turn. What was there and gone within a turn is not seen, on either side alike.
- A share says how often the thing asked for is there, never whether the average player would use it for this.
- The product over 1 is an upper end, not a figure of anybody's games.

What is left is in the backlog.

## Merged (2026-12-27)

- The merge gate on `bf2eadfa347e19adf4d50241a13b27a7f5196d27` (on main `b5024288d`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 39 cards; events on 30 cards; removal_row on 9 cards; theirs on 32 cards; yours on 136 cards; label booleans on 5 cards; lanes on 5 cards; need pages (Commander board): 359 in order, 360 in values, 0 needs on one side only; need pages (Historic Brawl board): 216 in order, 218 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 39, events 30, gained 174, mana 15, removal_row 9, theirs 32, yours 136
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 23897; body 7, boost 11166, death 6258, draw 8447, labels 5, labels (link facts under a label only) 1253, leave 9843, mana 45, protection 1; loose or errored: 0
  - LINK VALUES: cards differing 317; body 36, draw 177, mana 15, removal 136; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1075; arrivals 33 cards, 46 cells (changed word 32, gained a figure 2, moved 23); bodies made (no token) 14 cards, 27 cells (changed word 12, gained a figure 1, moved 13); boosts 222 cards, 452 cells (changed status 23, changed word 196, gained a figure 38, lost a figure 2, moved 127); card draw 220 cards, 290 cells (changed status 7, changed word 185, gained a figure 46, lost a figure 2, moved 130); cost changes 11 cards, 56 cells (changed word 2, gained a figure 9, moved 1); counterspells 11 cards, 38 cells (changed word 7, gained a figure 9, moved 1); creature body 98 cards, 242 cells (changed status 2, changed word 17, gained a figure 16, moved 75); creature tokens' bodies 71 cards, 112 cells (changed word 50, gained a figure 8, moved 49); effect events 104 cards, 236 cells (changed word 41, gained a figure 64, lost a figure 2, moved 32); graveyard 5 cards, 9 cells (changed status 1, changed word 5, moved 5); life 279 cards, 679 cells (changed status 2, changed word 117, gained a figure 22, lost a figure 1, moved 242); mana 50 cards, 78 cells (changed word 45, gained a figure 9, moved 15); mill 3 cards, 8 cells (changed word 2, moved 3); prices 11 cards, 21 cells (gained a figure 5, moved 6); protection 3 cards, 11 cells (moved 3); removal 271 cards, 633 cells (changed status 2, changed word 201, gained a figure 58, lost a figure 10, moved 175); second cast 4 cards, 10 cells (gained a figure 1, lost a figure 1, moved 2); taps 15 cards, 26 cells (changed word 8, gained a figure 7, moved 5); tokens 55 cards, 61 cells (changed word 46, moved 39); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 5 ['Angrath, the Flame-Chained', 'In Thrall to the Pit', "Momo's Heist", 'Slave of Bolas', 'Spinal Embrace']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 505 needs; needs on one side only 0; pages changed in order 359; per-card values changed 360; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 344 needs; needs on one side only 0; pages changed in order 216; per-card values changed 218; commanders' need lists differ False
  - source stamp: equal (4d9bb008d05b)
- CI's checks (run the way CI sees the machine): 9 suites done, 34125 tests passed (30647, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - READ (nonland): 78.4% of play (8,322 of 11,142 cards)
  - PRICED (nonland): 61.2% of play (6,233 of 11,142 cards)
  - OWED (nonland): 0.1% of play (38 of 11,142 cards)
  - READ (lands): 90.5% of play (614 of 726 cards)
  - PRICED (lands): 84.2% of play (544 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 97.1% of play (6,088 of 6,832 cards)
  - limited: PRICED (nonland): 78.8% of play (4,604 of 6,832 cards)
  - limited: OWED (nonland): 0.1% of play (6 of 6,832 cards)
  - limited: READ (lands): 99.1% of play (367 of 394 cards)
  - limited: PRICED (lands): 93.7% of play (329 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 93 cards changed class (0.67% of play weight); covered +90 (0.62%), -1 (0.00%)
  - lands: 2 cards changed class (0.08% of play weight); covered +2 (0.08%), -0 (0.00%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- The joined line of 2026-12-27: the most played known misreads, lines that had no number, and a line's own count read at the average deck's share of what it asks for. Limited alone was worked out; the only tuner labels that move stand on five cards that steal a creature.
