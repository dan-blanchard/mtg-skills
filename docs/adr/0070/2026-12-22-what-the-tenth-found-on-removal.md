# What the tenth found on removal

The read-through's first tenth found removal and taps readings that were wrong. Two shapes are read now and one card's line is opened; no module and no public entry is new.

- **A trigger on the card's own cast is added to its other abilities** (`impact._unrated_trigger`). "When you cast this spell" goes off on every cast, so it is no alternative to the attack or the enters trigger beside it, as an event with no counted rate is. Creatures removed, a copy seen (limited / Brawl / Commander): Cityscape Leveler .274 / .152 / .301 to .836 / .458 / .717; Ulamog, the Infinite Gyre .179 / .087 / .262 to .742 / .393 / .678. "Whenever you cast" another spell is untouched (Kozilek's Return).
- **"Red or green" is one narrowing** (`taps._creatures_named`): an "or" of creature kinds writes the one `Either:` token the removal links write, never both colours at once. Tidebinder Mage taps .091 to .571 on limited and .083 to .487 on Brawl; the untap steps kept down move with it.
- **A price in counters you may not have opens the line** (`data/open_lines.json`): Retribution of the Ancients removes +1/+1 counters from among your creatures, which the average deck's boards are not known to hold. Its removal number (.806 / .687 / .774 before) is unsized with the word `counters it may not have`, and it leaves the removal row on all three boards.

### BEFORE ANYTHING READS THIS NUMBER

1. HIGH, a little: the second kill is read on a board the first has already thinned; the sum is capped only at the creatures ever there (Cityscape Leveler, Ulamog). The attack's own rate already counts the turns the creature is out (.550 attacks for .615 casts a copy seen, limited, mana value 8), so its survival is in the figure.
2. Titans' Vanguard, LOW: its attack reads .290 counters a copy seen though the card is itself colourless and attacks .678 times (`_counts_itself` answers None; older than this slice).
3. "Red or green" errs as the presence table of colours does.
4. LOW: Cityscape Leveler's attack after its unearth has no link. HIGH, older, seen now because it is added: Rory Williams's search for the one card named Amy Pond reads a sure find (.828).
5. NOTHING: the shapes not planned (the backlog's entries from this slice), and Retribution of the Ancients.

## The census

Over the played pool, base `38058ad39` against this slice, limited / Brawl / Commander:

removal 3 / 3 / 3 cards (Cityscape Leveler and Ulamog, the Infinite Gyre rise; Retribution of the Ancients loses its figures); boosts 2 / 2 / 2 (Titans' Vanguard's counters .306 to .719 on limited; Retribution loses its X word); card draw 1 / 1 / 1 (Rory Williams .828 to 1.406 on limited: its investigate and its partner's search now add); taps 0 / 0 / 0 (Tidebinder Mage is not in the played pool). No other family moves. Outside the played pool two cards move on your own side, both rightly: Lashweed Lurker .615 to 1.230 and The Master, Formed Anew .035 to .906 (limited). In the removal row nothing enters and Retribution leaves.

## Merged (2026-12-23)

- The merge gate on `046a117cfc8178ab78b87e34a323fadd2f83e3ef` (on main `1445cfdde`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 4 cards; events on 8 cards; removal_row on 6 cards; theirs on 10 cards; yours on 42 cards; need pages (Commander board): 0 in order, 0 in values, 638 needs on one side only; need pages (Historic Brawl board): 0 in order, 0 in values, 380 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 4, events 8, gained 547, mana 1, removal_row 6, theirs 10, yours 42
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 8117; boost 99, death 30, draw 8103, leave 29; loose or errored: 0
  - LINK VALUES: cards differing 597; draw 553, mana 1, removal 45; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 896; arrivals 7 cards, 15 cells (changed word 4, moved 3); boosts 106 cards, 492 cells (changed word 23, gained a figure 79, lost a figure 4, moved 2); card draw 565 cards, 1647 cells (changed status 311, changed word 176, gained a figure 11, lost a figure 158, moved 383); creature body 22 cards, 66 cells (moved 22); creature tokens' bodies 4 cards, 12 cells (lost a figure 4); effect events 5 cards, 15 cells (lost a figure 5); life 99 cards, 383 cells (gained a figure 73, lost a figure 31, moved 25); mana 4 cards, 21 cells (changed word 1, lost a figure 3, moved 1); mill 75 cards, 201 cells (changed word 8, gained a figure 67); protection 2 cards, 27 cells (moved 2); removal 48 cards, 199 cells (changed word 10, lost a figure 38, moved 8); second cast 10 cards, 33 cells (gained a figure 5, lost a figure 2, moved 4); taps 1 cards, 6 cells (moved 1); tokens 4 cards, 12 cells (lost a figure 4); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 638; pages changed in order 0; per-card values changed 0; commanders' need lists differ True
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 380; pages changed in order 0; per-card values changed 0; commanders' need lists differ True
  - source stamp: equal (4e88d6fde47b)
- CI's checks (run the way CI sees the machine): 9 suites done, 25726 tests passed (22248, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 69.3% (7,724), the land drop 0.4% (41), partly 26.7% (2,975), unread 3.6% (402), other 0.0% (0)
  - READ (nonland): 73.2% of play (7,765 of 11,142 cards)
  - PRICED (nonland): 59.1% of play (6,013 of 11,142 cards)
  - OWED (nonland): 0.2% of play (42 of 11,142 cards)
  - READ (lands): 87.0% of play (515 of 726 cards)
  - PRICED (lands): 81.2% of play (454 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 91.6% of play (5,524 of 6,832 cards)
  - limited: PRICED (nonland): 75.9% of play (4,295 of 6,832 cards)
  - limited: OWED (nonland): 0.2% of play (14 of 6,832 cards)
  - limited: READ (lands): 89.7% of play (308 of 394 cards)
  - limited: PRICED (lands): 84.1% of play (283 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 77 cards changed class (0.46% of play weight); covered +0 (0.00%), -77 (0.46%)
  - lands: 2 cards changed class (0.03% of play weight); covered +0 (0.00%), -2 (0.03%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
- Merged with five other slices of the eleventh stack, scored once: no deck's swaps change. Limited's meter goes from 92.7% to 91.6% of play read, since a line known to be misread no longer counts (decision 218).
