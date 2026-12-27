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
