---
title: How many of the Foods a player makes are eaten
files:
  - mtg-utils/src/mtg_utils/data/general_inputs.json
kind: measured
script: outside the repo, beside the measurements, impact/mend-known-top/foods_eaten.py (the count, one set a process) and by_kind.py (the two kinds of deck), and impact/mend-next-84/write_foods.py (which writes the entry `food_eaten` alone); the file's other entries are older than this note, and each names its own source
sha256:
  - 81eee19abbcc60ae506e0ee815f2a9fe63d9db176d61123724deba752c75de20
---

## WHAT IT DOES

The entry `food_eaten`: per Food made, how many its player ate (its own "{2}, {T}, Sacrifice this token: You gain 3 life") and how many
left otherwise, in each of the ten limited sets on file that make them (1,859,638 Foods). `payer` is the share in the decks that hold a
card with a line of its own that gives a Food up, by the typed reads. `all`, for a card that gives none up itself, is the AVERAGE deck of
the set (decision 259): the share in the decks that hold a card naming Foods to give up (those and the cards that forage, CR 701.61a, and
Nimble Hobbit) and in the decks that hold none, each by its share of the set's decks. A share of the Foods made alone would weigh the decks
that make most of them most. Eaten, `all`: .33 in Wilds of Eldraine (.256 beside a payer), .52 in The Lord of the Rings (.378), .46 in
Bloomburrow, .63 in Foundations. The user's side alone, strict games, real turns; no result of a game is
read. A game in which the user had a card, no token, with the same ability (Tough Cookie, Lembas) is left out. `token_counts.used_share` alone reads it:
a card that gives Foods up itself at `payer`, any other at `all`, each in the sets that play it (`card_kinds.sets_of`), else the sums over the
sets. It must not be read for another kind of token, nor beside anything that takes off the Foods given up: they are no part of it.

## WHY NOTHING WE HAVE CAN DO IT

Searched for "Food", "token_cracked", "eaten" and "sacrificed" in the code, the data files, the pages and the rulings. `token_cracked` in the same file
is the share of CLUES cracked (.698, 1,983,208 of them), which every other token borrowed; `own_counts.json` counts how often a card's own line gives a
Food up, never what became of the Foods it made. The same program run over the seven sets with Clues gives E37's figures again, set by set.

## WHAT THE OWNER SAID ABOUT IT

A figure measured on one kind of card is not kept for another kind; measured with its context, never pooled past it; limited alone is
worked out (decision 267). On Brawl and Commander the pooled share is carried, and marked so.

## HOW IT ENDS

A newer release of the replay tables replaces the entry by the same two programs. A set with Foods that is not on file reads the pooled share until it is counted.
