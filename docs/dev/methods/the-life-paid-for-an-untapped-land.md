---
title: How often a player pays the life of a land that else enters tapped
files:
  - mtg-utils/src/mtg_utils/data/land_life.json
kind: measured
script: outside the repo, beside the measurement under impact/: left-rest-1/land-life/count.py (one set at a time), left-rest-1/land-life/write.py
sha256:
  - 055896ca401c7e1bffd24137fe7f0749c1cad9e013186cf7ad0ea18778e929d3
---

## WHAT IT DOES

One share for each amount of life asked (2 or 3), counted over limited's recorded games; no result of a game is read. Of the own
turns on which such a land was the one land played, those that lost exactly that much life, less what the same own turn of any
other land loses. 3 life: .325 of 130,913 plays (ten lands of one set); 2 life: .215 of 32,599 plays (five lands of another). The
mean life lost gives the same shares (.329, .216). `_analysis/links/life_impact.py` (`entry_payment`) reads the share on limited
alone, for the life the land costs in a game.

`taps` (reading-b-1/pain-lands/count.py, write.py; 2026-12-28): the life a land costs over a game it stands in where it taps for {C}
freely or for a colour at 1 life. Counted on the own turns that lost exactly 1 life with one such land out, less the same own turns of
games with none: .50 to .66 for the six painlands of DMU (45,123 games, .587 together: `any`), .51 for Starting Town, .26 for Great Hall
of the Biblioplex, whose coloured mana casts instants and sorceries alone; three painless duals of DMU give .03, -.05 and -.05. A turn
that lost more than 1 is not seen (low). The plain mean loss is not used: it moves by a third of a life with the colours of the land's
decks, on the painless duals too. A land with no free tap (Mana Confluence) is not read by it, nor one that asks more than 1 life.

## WHY NOTHING WE HAVE CAN DO IT

`tapped_land_price.json` says on how many land drops all the mana had a use (.51): it was read as the share that pays, and players
pay on a third to two thirds of those. No other file under `data/` counts life paid (searched: life, shock, land_uses, land_lead).

## WHAT THE OWNER SAID ABOUT IT

Decision 2 of 2026-12-16 states a rule for lands nobody had counted: the life is paid when the mana has a use. It stays the
reading on Brawl and Commander. Counted before stated, and used only for the kind of thing it was counted on.

## HOW IT ENDS

A count over more sets replaces the file; an amount of life no set has asked yet keeps the stated rule until it is counted.
