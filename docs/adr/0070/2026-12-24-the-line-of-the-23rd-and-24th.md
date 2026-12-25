# The line of 2026-12-23 and 24: what was joined, and what the joining settled

Status: accepted. Date: 2026-12-24.

Amends ADR-0070. Some thirty slices were built side by side on the move to phase v0.148.0 and joined one after another. Each has its
own amendment; this one says what holds for the whole and is in none of them.

## What it holds

- **A word is no answer.** An effect beside a counted one is answered by a figure on that line, a zero that is the number's own,
  a learned kind that names it, or a word on a closed list that says who counts it
  ([0073's amendment](../0073/2026-12-23-a-word-is-no-answer.md), [who carries whom](2026-12-24-who-carries-whom.md)). The meter
  fell by this, and six slices of figures raised it again: pumps before bites, a Spawn's mana, life on combat damage, what an
  opponent gets, small boosts, Roles, tokens of a counted size, haste for a turn, fights a spell starts, pumps of a whole team.
- **The counts of the third batch**, made twice, each blind to the other: land types, dungeons, doors, copies,
  backs, adventures and Omens, gifts, tapped and cracked lands, looks at the top of a library.
- **What a card's own lines bring** to its own triggers, whom a condition is asked of, whose hits a creature of a kind brings.
- **A body's worth by its power and toughness**, point by point, in the place of bands
  ([its amendment](2026-12-24-a-body-is-worth-its-size-point-by-point.md)).
- **Our own parser's way in, and its first three rounds of rules**: a rule reads the printed sentence and may write one field over
  a node phase typed. Which object a word stands for ([its amendment](2026-12-24-which-object-a-word-stands-for.md)), the "if" of a
  sentence ([its amendment](2026-12-24-conditions-read-as-sentences.md)), and what an amount counts and what deals the damage
  ([its amendment](2026-12-24-what-an-amount-counts.md)) are read by their patterns now; eighteen fixes that each served one card
  are gone.
- **A card cast free saves its mana** as well as being a card, once it is really cast: discovered, cascaded, plotted, played from
  under a hideaway land ([its amendment](2026-12-24-a-free-cast-saves-its-mana.md)).
- **A carrier holds its own sentence alone**: a word that says who counts an effect no longer covers a second effect beside it, one
  attack is counted once, and a pile given up is the rest of the pile
  ([its amendment](2026-12-24-a-carrier-holds-only-its-own-sentence.md)).
- **The skills' pages are held to the code** by a test.

## What the joining settled

- A token's size has one home. The slice of counted sizes and the slice of the body curve both read it; the functions that say how
  large a token is, whether it lives and how long stand in `links/token_counts.py`, and `token_body_impact.py` asks them. A 0/0 that
  lives by its counters is read by its kind, one with a counted size by the curve.
- A figure two slices both move is worked out anew by hand on the joined code. Neither slice's own pin was right there.
- A check of the whole source (who may name whom, which file must be listed where) can turn red by a joining alone. Fifty-two such
  tests are run at each joining now.
- Two lines that each add a helper of one name join without a conflict, and the later one takes the earlier one's place: eleven
  cards lost a reading so, and the parser's comparison file showed it. The joining looks for names bound twice now. One name with
  two meanings, a field each line had added for another thing, is found by nobody but a reader: the parser's context holds
  `moved` (between which zones the event moved its object) and `moved_as` (what the instruction before did to the one it moved).
- What an event's object is asked may not be dropped in silence: four reads of the joined line did
  ([its amendment](2026-12-25-what-an-events-object-is-asked.md)), and the last look sent it back for them.
- The mix of what a deck plays is counted by kind of copy: plain creatures, adventurers and Omens are cast at different rates, so a
  check that compares a plain creature with the average of all has to put the kinds together first.

## What stands open

- Cards whose lines are known to be misread stay on a list by name and do not count as read. How many, by play, is said with every
  figure of the coverage, beside an estimate of the hidden ones.
- The token's step on the second and third turn and a body whose size changes with the turn: in the backlog, each with the way it
  errs.
- The token count still keeps only a card's best maker, also where two of its abilities each make one, and the parts of one ability
  that all happen at once are still compared and not added. Both are known, both are the next slices' work.

### Merged (2026-12-25)

- The merge gate on `48be8f824aadaaecb864c3c3b5639f6bc2b37e1f` (on main `68529f68f`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 2188 cards; events on 2412 cards; removal_row on 162 cards; theirs on 2808 cards; wipe_row on 4 cards; yours on 3995 cards; label booleans on 6 cards; lanes on 58 cards; need pages (Commander board): 160 in order, 160 in values, 638 needs on one side only; need pages (Historic Brawl board): 18 in order, 18 in values, 380 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 2188, events 2412, gained 4882, mana 1646, removal_row 162, theirs 2808, wipe_row 4, yours 3995
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 27482; body 2856, boost 11168, death 6278, draw 8415, labels 6, labels (link facts under a label only) 1258, leave 9827, mana 3470, protection 2408; loose or errored: 0
  - LINK VALUES: cards differing 11933; body 2183, draw 5246, mana 1681, removal 4620; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 26656; arrivals 831 cards, 2991 cells (changed word 125, gained a figure 67, lost a figure 23, moved 756); bodies made (no token) 453 cards, 1445 cells (changed word 5, gained a figure 12, lost a figure 4, moved 440); boosts 6257 cards, 14501 cells (changed status 117, changed word 934, gained a figure 227, lost a figure 30, moved 5919); card draw 5543 cards, 9618 cells (changed status 160, changed word 617, gained a figure 107, lost a figure 60, moved 5423); cost changes 702 cards, 2916 cells (changed status 9, changed word 201, gained a figure 203, lost a figure 1, moved 469); counterspells 11 cards, 50 cells (changed word 5, gained a figure 1, moved 7); creature body 19238 cards, 58480 cells (changed status 3409, changed word 15, gained a figure 35, lost a figure 2, moved 19223); creature tokens' bodies 2781 cards, 8328 cells (changed word 284, gained a figure 17, lost a figure 14, moved 2761); creatures taken 101 cards, 422 cells (changed word 41, gained a figure 30, moved 62); effect events 1892 cards, 3063 cells (changed word 291, gained a figure 24, lost a figure 12, moved 1848); flash ambush 424 cards, 1595 cells (moved 424); graveyard 421 cards, 586 cells (changed word 27, gained a figure 1, lost a figure 3, moved 418); life 3190 cards, 6019 cells (changed status 18, changed word 435, gained a figure 120, lost a figure 16, moved 3058); locks 97 cards, 315 cells (changed word 3, gained a figure 4, moved 94); mana 1765 cards, 5093 cells (changed status 27, changed word 209, gained a figure 96, lost a figure 34, moved 1674); mill 451 cards, 797 cells (changed status 22, changed word 46, gained a figure 9, lost a figure 8, moved 439); protection 1215 cards, 9292 cells (changed status 16, changed word 69, gained a figure 53, lost a figure 4, moved 1145); removal 5989 cards, 21066 cells (changed status 16, changed word 1503, gained a figure 1071, lost a figure 134, moved 5166); second cast 215 cards, 881 cells (changed word 6, gained a figure 30, lost a figure 36, moved 193); taps 503 cards, 889 cells (changed status 27, changed word 62, gained a figure 17, lost a figure 2, moved 486); tokens 2192 cards, 3539 cells (changed status 10, changed word 238, gained a figure 15, lost a figure 13, moved 2171); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 58 ['Alex Wilder, Runaway', "All Hallow's Eve", 'Ashiok, Wicked Manipulator', 'Become Brutes', 'Bounding Felidar', "Chandra's Flame Wave", "Chandra, Flame's Fury", 'Concord with the Kami', 'Darigaaz Reincarnated', 'Deathforge Shaman', 'Decomposition', 'Earth Rumble Wrestlers', 'Elephant Guide', 'Ennis, Debate Moderator', 'Grand Entryway // Elegant Rotunda', 'Green Dragon', 'Greener Pastures', 'Gremlin Infestation', 'Griffin Guide', 'Guff Rewrites History', 'Harrowing Swarm', 'Illuminator Virtuoso', 'Impatience', 'Lich Lord of Unx', 'Mercadian Atlas']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 505 needs; needs on one side only 638; pages changed in order 160; per-card values changed 160; commanders' need lists differ True
  - NEED PAGES (Historic Brawl board): 344 needs; needs on one side only 380; pages changed in order 18; per-card values changed 18; commanders' need lists differ True
  - source stamp: equal (4a813770c160)
- CI's checks (run the way CI sees the machine): 9 suites done, 30459 tests passed (26981, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - READ (nonland): 75.8% of play (8,087 of 11,142 cards)
  - PRICED (nonland): 60.0% of play (6,134 of 11,142 cards)
  - OWED (nonland): 0.1% of play (31 of 11,142 cards)
  - READ (lands): 90.4% of play (606 of 726 cards)
  - PRICED (lands): 84.1% of play (541 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 94.1% of play (5,819 of 6,832 cards)
  - limited: PRICED (nonland): 76.8% of play (4,446 of 6,832 cards)
  - limited: OWED (nonland): 0.0% of play (2 of 6,832 cards)
  - limited: READ (lands): 98.9% of play (364 of 394 cards)
  - limited: PRICED (lands): 93.7% of play (329 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 837 cards changed class (8.51% of play weight); covered +816 (8.34%), -16 (0.16%)
  - lands: 14 cards changed class (1.42% of play weight); covered +14 (1.42%), -0 (0.00%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
- Scoring run N241 against N236 (main), on the line without its last commit, which moves no figure: 14 of the 95 decks get other swaps. The commanders' need lists are the same: a wait's record gained two fields at their defaults, which renames 638 need pages on the Commander board and 380 on Brawl's. Compared without them, 78 cards came to a page or left one, sixteen of them on more than two, each of these read (in: Rankle, Pitiless Trickster, Zenith Flare, Morgue Burst, Spiked Pit Trap, Warchanter Skald, Tangled Colony, Notorious Throng, Predatory Advantage, White Glove Gourmand; out: Runesword, Dreadmaw's Ire; Green Dragon went from your creatures' deaths to theirs). 58 cards' signals moved, each judged with its slice.
