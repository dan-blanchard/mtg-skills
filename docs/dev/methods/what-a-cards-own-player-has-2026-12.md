---
title: How many of a thing a card counts its own player has as it counts them
files:
  - mtg-utils/src/mtg_utils/data/own_deck.json
kind: measured
script: outside the repo, beside the measurements, impact/mend-unread-top-numbers/own_deck.py (sha256 583ffa6400f985beb519283ef19676e83de1e7ef739d2426736fdeec987634e3)
sha256:
  - f7f532752ec460b2f7b413c8443c4509bc92a7c746c4b87956b2284ecff552bb
---

## WHAT IT DOES

For three cards, by own turn, the share of the card's own casts (or logged uses of the line that counts) on which its player had
one or more, two or more, ... eight or more of what it counts: Omega, Heartless Evolution's nonbasic lands (22,021 casts, 2.72 on
the mean), the copies of Take Inventory cast or discarded before the one cast (24,665 casts, .57), and Twisted Sewer-Witch's Rats
at the end of the turn her trigger resolved, the one it makes among them (26,627 uses, 1.94). The user's side alone, strict
games, real turns, each card's own release; no result of a game is read. A turn with fewer than 200 of them reads the nearest
that has as many. `own_deck.levels` alone reads it, on the board that reads a card's own counts (limited). It must not be read
for another card that counts the same thing, nor on Brawl or Commander: it is what the decks of that one card hold.

## WHY NOTHING WE HAVE CAN DO IT

Searched for "nonbasic", "copies in your graveyard", "Rat" and "own deck" in the code, the data files, the pages, the backlog and
the rulings. The nearest things: `own_counts.json` counts how often a card's lines are used, never how much was there;
`noncreature_supply.json` holds the average deck's nonbasic lands (about one on those turns), `kinds_beside.json` and
`kinds_by_set.json` the kinds an average deck, or an average deck of the card's sets, holds (`card_kinds.at_home`). None is the
deck of the card that asks. A card read at its own logged casts beside the average deck's count is two moments in one number
(G802). April O'Neil, Hacktivist's card types a turn were counted too and are not in the file: 1.41 a use against 1.4 read.

## WHAT THE OWNER SAID ABOUT IT

Decision 267: limited alone is worked out. Nothing else found (searched: nonbasic, Rats, graveyard, "own deck"). The rulings it
rests on are the coordinator's: G769 (on limited a card's own logged counts are read before its kind's), G738 (nonbasic lands are
to be counted by own turn) and G802 (a count of the card's own casts replaces the average deck's).

The first two were counted twice, by the slice's reviewer (2.72 and .554) and here before the review was read; the Rats too (1.94
against 1.96 at her casts).

## HOW IT ENDS

A newer release of the replay tables replaces the file by the same script; a card whose own player's board is in
`own_counts.json` some day leaves it.
