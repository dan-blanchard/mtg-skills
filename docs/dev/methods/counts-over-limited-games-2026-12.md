---
title: Seven counts over limited's games and cards, each asked for by a card number
files:
  - mtg-utils/src/mtg_utils/data/aimed_casts.json
  - mtg-utils/src/mtg_utils/data/class_levels.json
  - mtg-utils/src/mtg_utils/data/enduring_story.json
  - mtg-utils/src/mtg_utils/data/five_colours.json
  - mtg-utils/src/mtg_utils/data/life_at_most.json
  - mtg-utils/src/mtg_utils/data/turn_events.json
  - mtg-utils/src/mtg_utils/data/two_way_hybrid.json
kind: measured
script: each file names its own (`script`, `scripts` or `written_by`, in its head or its `meta`), kept with the measurements outside the repo
sha256:
  - 13971dcffe7593732ef0e4ccd568b67364c8783ee6cd47bc101beac46f5d0cc2
  - 8112943ece32605629eff27569b5c26d2fea76bbe017bf96383683c37855ba6a
  - 47a4abb257efbe0bd37abb30ae24ad6456747270d3012e25b958d4f4a5abb465
  - 53810eb034c4e7a95c5541e39368c22bde67c3fe739716fc94e2e3ea08e7f3ca
  - 5245c2f666b1bc6afdb06f00211f09c731565f767527f6ff98f8dbb454039009
  - 921b1b87e80bc0b57fa0562badd8243e2932fd4a679a407877714a32bdc5fb3f
  - 3d33be6ab0a7a9e353a8d4b552814bbd4968476a0d3bb67e28042b67a7048d1e
---

## WHAT IT DOES

Each file answers one question a card's number asks and no file answered: how often a spell of yours is aimed at a
creature; by which own turn a Class stands at its later levels; how often an enduring story has its three; how often a
five-color ability gets used; how often your life stands at so much or less; how often an event a trigger waits for
happens on a turn, yours or the opponent's; what a player pays for a {2/C} symbol. Counted per own turn (or per cast)
over the recorded limited games of the sets each file names, or over the cards those games played. The link numbers under
`_analysis/links/` read them.

## WHY NOTHING WE HAVE CAN DO IT

The counts that stood before (`event_rates.json`, `turn_counts.json`, `kinds_held.json`, `board_counts.json`,
`use_turns`) were searched for each question: they hold what you have on the battlefield by turn and a rate per event for
your own turn alone. None holds the opponent's half of a round, a level reached, or a price paid.

## WHAT THE OWNER SAID ABOUT IT

Counted rates before stated ones, each measured against real chances to use it; a count is planned and checked before it
runs and re-derived by someone who did not write it before a number reads it (the measurement rules of 2026-12-01). A
figure is used for the kind of card it was counted on and for no other (2026-12-16).

## HOW IT ENDS

The next count of the same question over more games replaces the file, by the same script or a better one. A question no
card asks any more takes its file with it: who reads it is found by a search for the file's name under `_analysis/`.
