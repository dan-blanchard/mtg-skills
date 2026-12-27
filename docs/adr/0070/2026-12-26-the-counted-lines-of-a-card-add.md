# The counted lines of a card add: they are shares of the same copies

Status: accepted. Date: 2026-12-26.

Amends ADR-0070, after its amendments [a card's own counts](2026-12-24-a-cards-own-counts.md) and
[a counted line's boosts and the stay of what is no body](2026-12-26-a-counted-lines-boosts-and-the-stay-of-what-is-no-body.md). On
limited's counted board only; with the switch off no figure moves.

## The question

Two abilities of a card that take the same thing of it were alternatives: cast or cycled, tapped for this or for that, given up for one
of two effects. Of alternatives the better one counts. But where the logs say how often each was used, neither is an "or" any more. A
copy of Howler's Heavy is cast .19 times and cycled .60 times: those are two shares of the copies, and the better one alone loses the
other. And a line nobody counted cannot be read as if it had the copy to itself.

## Decision

- **Two counted lines add**, on two faces of a card that turns over too. A counted line stands under a key of its own
  (`shares.sum_keys`), so no alternative, no ceiling of one use and no better face is asked of it. So does a line whose count only caps our
  reading: what is read is no more than was logged. A lower bound ("at least") is no such share. Still compared: the options of one
  choice, an "instead", and an ability beside what the same card hands to another creature of it (backup, CR 702.165a): two readings of
  one thing.
- **A line without a count gets at most the rest** (`shares.rest`), where counted ones take the same of the copy:
  - thrown away from the hand (cycling): one copy less its casts and less the counted uses from the hand;
  - given up: the casts less the counted ends and less the copies **still out as the game ends**, which `own_counts.json` now says of
    each permanent that is no body and has one face (`still`; how it was counted: `docs/dev/methods/a-cards-own-counts-in-limited.md`);
  - tapped: turn by turn, the turns it could tap (CR 107.5, 302.6) less the counted taps.
  Of two such lines the better one gets it, as before, and it is added to what was counted. It is a ceiling: a reading below it stays. A
  line that has a count is no such line, whatever it hands to a token that does not read the count.
- **Mana is hardly ever logged**, so it is always such a line: it keeps our share of the turns the counted taps leave, and where it costs
  the permanent itself, at most what is left to end.
- **A count that is only a ceiling was used all the same.** It says that another deck may not do as much; the turns and copies its uses
  took are gone. Until now a ceiling took no turn from the mana beside it (Potioner's Trove read 4.6 turns of mana and 1.26 of life, over
  4.6 turns in play).
- **What brings the card back is no end**: a plotted card is cast later, one returned to the hand is cast again. Nothing is taken off for
  them.
- **A price that buys nothing any number sizes** is paid at most as often as its line was logged (`paid._logged`).

## One account a permanent

The value readout prints what the lines of a card take of the one permanent (`shares.accounts`):

    one copy: cast 0.88 = {2} search library 0.34 + {5} deal damage 0.39 + still out 0.15
    one tap: turns it could tap 2.77 = generic effect 0.75 + mana at most 2.02
    one copy: not counted: best of 2

A test adds them up over every card it can read: none may take more than 3% over what there is. Nine permanents do, each named there with
its reason: three untap themselves, three are walls that outstay the creatures of their cost, two are read as given up by an ability that
does so only sometimes, and for one its own three counts disagree by .05 of a copy.

## What it moves

62 of limited's 7,226 cards (.248 of nonland play, .014 of land play), by the points above; none on another board. The largest: the Food artifacts, whose
three life were read .85 times a copy though a third of them lay there to the end (2.5 to 1.5 life), and Lórien Revealed, cast or cycled
(1.23 to 1.56 cards).

**A cycling nobody counted** (G804, on limited). The copies not cast are not all cycled: a nonland card with counted casts and no count of
its cycling is cycled .3125 / (1 - .479) of what its casts and other counted uses leave in the hand, .479 being the cast share of the very
copies .3125 was measured on (`cycled.nonland.cast`, `impact/mend-hand-and-words/cast_share.py`). It replaces both the plain .3125 and
"at most the rest": Scrounging Skyray .17 to .10, Marauding Mako .20 to .12, Gallant Strike .31 to .21.
