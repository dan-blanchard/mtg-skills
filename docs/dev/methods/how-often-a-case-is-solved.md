---
title: How often a Case is solved, by the attackers you make while it is out
files:
  - mtg-utils/src/mtg_utils/data/solved_cases.json
kind: measured
script: outside the repo, under impact/mend-unread-top-parser-3 (case_solved.py counts, make_solved.py writes the table; case_solved.json is what the count printed)
sha256:
  - 461e9a70578cf05c4634f4981c4ef8d0a3f1708f0e13d2704e9419e8f0d3b1e2
---

## WHAT IT DOES

A Case is solved at the end step of a turn of yours on which what it asks was so, and stays solved (CR 720.3a, 720.3b). Counted for
the one Case solved by three or more creatures that attacked in a turn, over the 39,810 recorded MKM games with one copy of it cast:
of the attackers its player makes on their own turns, by the turn it was cast on (2 to 8, and 8 and later) and by the turns since, the share
for which the Case was out and solved before. Never on the turn it is cast. Over all its turns .350 of 219,799 attackers, over the
turns after the one it was cast on .510; of plain turns .306 and .414.

| cast on own turn | 1 turn later | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| 3 | .04 | .09 | .29 | .43 | .52 | .60 |
| 5 | .53 | .55 | .59 | .61 | .66 | .68 |
| 7 | .50 | .52 | .53 | .57 | .54 | .65 |

`boost_impact.once_solved` reads it, for every ability of a Case solved so, whether a static or a triggered one. On Brawl and Commander it is carried.

It is counted on the attackers of the decks that play the Case, who hold it for a turn on which they attack with three: they do on .32 of their own fifth turns
with it out, the average deck on .07. The points stand on the average deck's attackers, which are fewer (3.3 a copy while it is out, 5.5 counted): LOW for the
decks that hold it. A second count, by the review of the slice before, has .349 of 41,695 copies' attackers and .306 of the turns.

## WHY NOTHING WE HAVE CAN DO IT

`turn_events.json` holds how often three or more creatures of yours attack in one turn, in the average deck. Read as one chance a turn, each apart
from the others, it gives .154 of the same attackers (.225 of those after the turn it was cast on): under half of what was counted, for the
reason above. `nth_event.reached` asks for the Nth event at a rate a turn and has the same fault; `class_levels.json` and `max_speed.json`
hold other states that stay. Searched in `data/` and `_analysis/links/` for "solve", "Case", "attackers", "at_least".

## WHAT THE OWNER SAID ABOUT IT

Rates are measured where they can be, and a figure is used only for the kind of card it was counted on. So a Case solved by anything else reads its
own row, or the condition value once for each thing it asks (row R2B.G3 of `quick_pass.json`), as before.

## HOW IT ENDS

Another set with Cases gives rows of its own, by what solves them; the same script writes them. A card's own count of what its solved ability does, where
the log lists one, replaces it for that card.
