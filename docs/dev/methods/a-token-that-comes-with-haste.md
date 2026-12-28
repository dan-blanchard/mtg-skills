---
title: How often a creature token attacks on the turn a spell makes it and gives it haste
files:
  - mtg-utils/src/mtg_utils/data/hasty_tokens.json
kind: measured
script: outside the repo, beside the measurement under impact/: left-rest-1/hasty/count.py (one set at a time), left-rest-1/hasty/write.py
sha256:
  - f0d3219436a57428e031821c41b95b49364327a2e81cb5f10379d2148d77cdf7
---

## WHAT IT DOES

Two shares by own turn, counted over limited's recorded games, both players; no result of a game is read: of the tokens a spell
makes and gives haste for the turn, how many attack on that turn, and how many of the attackers are blocked. Four spells of four
sets have the shape (384,761 casts with no token of the kind there before); each reads its own rows, any other such spell the four
together. `_analysis/links/boost_impact.py` (`_as_hasty_tokens`) reads both; on Brawl and Commander they are carried.

## WHY NOTHING WE HAVE CAN DO IT

`haste_arrival.json` counts the cards that PRINT haste (.56 of them attack as they come) and a creature's first able turn (.42 for
a small one). A spell that makes a few 1/1s and gives them haste is cast for that attack: .73 of its tokens attack, .43 to .94 by
card and turn. `haste_given.json` counts haste that has a price.

## WHAT THE OWNER SAID ABOUT IT

Counted before stated, and used only for the kind of thing it was counted on: a trigger's hasty tokens (Windcrag Siege) keep the
earlier reading and its word.

## HOW IT ENDS

A count over more sets replaces the file.
