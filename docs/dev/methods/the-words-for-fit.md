---
title: How the readout says each kind of pairing in plain words
files:
  - mtg-utils/src/mtg_utils/data/fit_words.json
kind: table
verdict: pending
---

## WHAT IT DOES

A row a kind of pairing (`fit_kinds.json` names the kinds: life gained and what waits for it, creature types and the cards
that ask for one, and so on): the sentence the value readout prints for a card that wants it ("4 cards here gain life for
it") and for a card that brings it. Written by hand, one row a kind, never a row a card. Read by the readout alone
(`deck-tune --values`); no number and no choice of the tuner reads it.

## WHY NOTHING WE HAVE CAN DO IT

`fit_kinds.json` holds the kinds by the names the code uses, which are no sentences; the glossary explains words to
builders. The presets and lanes have labels of their own for other groupings (searched: `data/`, `theme_presets`,
`value_readout`). A sentence cannot be derived from a kind's name.

## WHAT THE OWNER SAID ABOUT IT

Fit is said in plain words with its number and its cause, of the form "fit +1.2: six cards here gain life for it" (184).
Plain words first in everything he reads.

## HOW IT ENDS

It does not, while the readout speaks: a new kind of pairing adds its row with the kind. A list with no words of
its own is said by its kind's general sentence; a kind with no row at all is an error, and a test holds that the kinds
said here are the kinds that are counted.
