---
title: How the readout says each kind of pairing in plain words
files:
  - mtg-utils/src/mtg_utils/data/fit_words.json
kind: table
verdict: allowed
by: method-checker
date: 2026-12-24
why: Decisions 184 and 233 ask for the pairs to be named as the reason; one row a kind, no card's words, no number. Apart from fit_kinds.json for a sound reason: that file's digest guards the pairs the sizes rest on, and a test holds both to the same kinds. One finding of the note is wrong: phase does have synergy, in crates it was not searched in (phase-ai/src/synergy.rs and features/, absent from the partial copy); it scores cards and holds no sentence for a player, so the ruling stands.
---

## WHAT IT DOES

A row a kind of pairing (`fit_kinds.json` names the 38 kinds: life gained and what waits for it, creature types and the cards
that ask for one, and so on): the sentence the value readout prints for a card that wants it ("4 cards here gain life for
it") and for a card that brings it. Written by hand, one row a kind, never a row a card. Read by the readout alone
(`deck-tune --values`); no number and no choice of the tuner reads it. It will be asked to say why a number is what it is,
and must not: it names a kind of partner, the counts and names beside it come from the deck.

## WHY NOTHING WE HAVE CAN DO IT

Searched (2026-12-24) for "fit words", "label" (our words), "synergy", "payoff" (phase's, or anybody's), "why it fits", "plain words" (a player's):

1. By name, in the code: the nearest thing is `SWEEP_LABELS` (`_analysis/_sweep_detectors.py:411`), a label and a line of advice a
   SIGNAL key, for the deck builder's avenues: what to look for, not what is here. It has other keys (no kind of pairing is a signal),
   no place for a count, and no two sides (what wants, what brings).
2. By its meaning, in our pages: ADR-0073's amendment "the fit number" asks for these words and names this file; nothing else.
3. By its opposite (a pairing that hurts): the one clash we count, a second copy of a legend, is a kind like the others and has its row here.
4. As a value of something we have: the sentences COULD be a field of the rows of `fit_kinds.json`, which has the same kinds. They are
   kept apart because the two files change for different reasons and are held differently. `fit_kinds.json` says which facts make a
   pair: it was compared with the frozen lists the pairing test was run on, the sizes in `fit_worths.json` were learned on those
   lists, and a test holds its digest, so that a change of it says "the pairs have changed, look at the sizes". A sentence mended
   for a reader must not raise that alarm, nor teach anyone to re-pin it unread. It is not a second list of the kinds: the
   keys are the kinds' names, and `test_links_fit.py` fails unless both files hold the same kinds in the same order.
5. In phase: "synergy" and "why it fits" stand nowhere in its source; "payoff" only in its parser's own comments. It plays decks and
   explains none.
6. Tried before: the words came with the mends after the fit number's review (86f9ad090); a test still holds that no kind's
   own name ("go wide") is printed in their place. Nothing of the kind was taken out before.

## WHAT THE OWNER SAID ABOUT IT

- 184 (2026-12-22): the screen shows strength and fit apart, with the cards that make the fit as the reason.
- 233 (2026-12-23, the latest): outside limited the pairs a deck holds are named in such a sentence with no size beside it. The form of the
  sentence (how many cards here do what for it) is taken from this one.
- Plain words first in everything he reads: his standing wish, in the coordinator's notes.

## HOW IT ENDS

It does not, while the readout speaks: a new kind of pairing adds its row with the kind. A list with no words of
its own is said by its kind's general sentence; a kind with no row at all is an error, and the test above holds it.
