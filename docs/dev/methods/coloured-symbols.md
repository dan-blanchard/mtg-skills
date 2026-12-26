---
title: How many coloured mana symbols the cards of a limited deck show
files:
  - mtg-utils/src/mtg_utils/data/coloured_symbols.json
kind: measured
script: outside the repo, impact/join-left-numbers-3/coloured_symbols.py, over the play weights of impact/limited-build/limited-pool.jsonl
sha256:
  - edeaaf704ea8d8b45270a3d29c48df6a3b424a257236fba184c3b27cbe456cf1
---

## WHAT IT DOES

The share of the nonland cards in limited's main decks whose mana cost shows at least one, two, three ... coloured symbols, each card by its play
weight over 25 sets that weigh the same. Hybrid and Phyrexian symbols are coloured ones (CR 107.4e, 107.4f); a split card's cost is both halves'
(CR 709.4b), any other card's its front face's. `rare_conditions.chance` reads it, times the nonland share of a deck, for a condition on a card
looked at ("if it has three or more colored mana symbols in its mana cost").

## WHY NOTHING WE HAVE CAN DO IT

Searched `data/` for symbols, pips, colours: `card_kinds.json` holds types, subtypes and mana values of the same cards, `kinds_played.json` how many
COLOURS a card has on Brawl, `two_way_hybrid.json` what a hybrid symbol costs. None holds how many symbols a cost shows. The step of the ladder that
stood in its place, .1, was four times too high.

## WHAT THE OWNER SAID ABOUT IT

Counted before stated (the standing rule on inputs), and a figure only for the kind of card it was counted on: Brawl and Commander carry it, and the
file says so. No decision speaks of symbols; searched "symbol", "pip", "devotion".

## HOW IT ENDS

The next build of the limited pool runs the script again. A card that asks another number of symbols reads the row of that number.
