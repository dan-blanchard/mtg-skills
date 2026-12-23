---
title: What a linked pair and a deck's shape are worth, learned from limited games
files:
  - mtg-utils/src/mtg_utils/data/fit_average_deck.json
  - mtg-utils/src/mtg_utils/data/fit_shape.json
  - mtg-utils/src/mtg_utils/data/fit_worths.json
kind: measured
script: impact/fit-number/data_files.py and impact/fit-number/average_deck.py, with the measurements outside the repo
sha256:
  - 87025fd7bc5cfa6f4b483c2212bf8de1d140c955fd5003722569acebd23813a6
  - 4e5120d78d422151922a405880039f1607e13e8d06dfb81169fbdf8c8e854d69
  - a94e907f5066289879a6433000ca24cc0946c8df19ffb05e96b2d166bfc0d725
---

## WHAT IT DOES

The worth of a pair of cards that ask for each other, by kind of pairing, in points of win chance; what the next card of a
group (a land, a cheap creature, a removal spell) is worth given the cards seen; and the average deck's own count of such
pairs, so that a card's fit counts only what this deck has beyond it. Learned on the draws and opening hands of twelve
practice sets and foretold for sets never opened. Read by `_analysis/links/fit.py`, on limited alone.

## WHY NOTHING WE HAVE CAN DO IT

`plan_value.py` calculates the same from triggers that wait on casts and deaths; it failed its test on real games and is
paused. `pairs.py` lists the pairs and says no worth. No other file says what two cards are worth together.

## WHAT THE OWNER SAID ABOUT IT

Fit is learned from games before the switch, whole decks judge it, no worse than half a point is enough (173 to 187);
the sizes were relearned one last time and the results column stays closed after that (228); two sizes, first partner and
each further one (229); one rule for every kind (236); outside limited the pairs are named and no size is given (233).

## HOW IT ENDS

The refit of the card numbers, when the coverage goal is met, may learn the shape and the pairs beside the card worths;
then these three files are written again by it or go.
