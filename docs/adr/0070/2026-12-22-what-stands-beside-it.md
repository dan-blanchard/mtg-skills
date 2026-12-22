## What stands beside it (slice own-kinds, 2026-12-22)

Four shares a boost or a protection reads were counted over the wrong turns, sets or lands. They are set right before the
refit (rulings G508 A and C, G492, G481; decision 77). No link changes, no line opens or closes; the tuner reads none of it.

**1. Another of its kind.** "As long as you control another Faerie", asked by a creature that is out, read the share of own
turns with one Faerie: turns whose one creature IS the Faerie among them (an Ally on own turn 2: 0.403, where any second
creature has 0.129). Now `having.creatures` with `out` reads `data/kinds_beside.json`: of the own turns on which you have a
creature card out, one of them taken as the asker, the share with N OTHERS of the kind (Ally, own turn 2: 0.062), never above
`Board.untapped_others`. The decks are all decks of the sets that play the kind.

The other reading, two of the kind over the turns with one, is NOT read. For a kind a whole set plays the two agree (Ally on
own turns 2, 3, 4, 5, 8: 0.064, 0.325, 0.501, 0.580, 0.660 against 0.062, 0.320, 0.502, 0.588, 0.676). For a kind one
archetype plays it picks the decks built round it (Rat, own turn 5: 0.362 against 0.118): that is why 44 cards rose in its
trial. Decision 77: "the higher share in decks built around the card is left to plan value, never counted twice".

**2. A lord's share of a creature type** (`having.group_share`): on limited the kind's share of your creatures in the sets
that play it, by its own entries (Dragon, own turn 5: 0.0056 over 24 sets); on Brawl and Commander that board's own played
creature cards (`kinds_played.json`, G471 (2)), as a pick of one already read. A kind with "token" keeps the carried share
there (that file holds cards alone); a colour, a keyword or a power band keeps the 24 sets' (every set prints it).

**A line that names several kinds is ONE kind** ("other Spiders, Boars, Bats ..."; G530 (A), G533): a creature of any of
them, once, counted over the 24 sets that play any of them, each set by the line's own entries (`beside.py --lines`, nine
kinds no count held). The line's one share is split between its arms as their own shares stand (`having.line_part`, from the
filter's arms, `BoostLink.line_kind`). Spider-Ham's eighteen: 0.387 of your creatures on own turn 5 (BLB alone 0.92), where the
eighteen added to 1.19; 3.746 to 1.232. The review's blind count was 0.48 over 14 of the sets (which, not recorded); its own
script over all 24 gives 0.392. Brawl and Commander read one composition and their sum stands.

**3. "For each Forest" on a one-coloured card** in limited: the counted lands of its type beside a one-coloured card of that
colour (2.06 on own turn 5; it read 0.6 of all lands, 2.80). A COLOURLESS card that counts one basic type reads the same
count, in a deck that plays the type (stated; G530 (B): Nightmare Lash 5.376 to 4.331). A card of two colours, and Brawl and
Commander, read as before.

**4. "Target creature you control with a +1/+1 counter on it"** (row OK.1): the chance that one of your creatures has one,
each at the board's stated 0.2, not 0.7. "Modified" keeps B8.8.

The inputs: `impact/own-kinds/beside.py` (24 sets, composition only), `make_inputs.py`; re-derived blind by the
review (`impact/own-kinds/review/blind.py`: Ally, Villain, Spy, Lemur, Mouse,
Otter: within 0.005 on own turns 2 to 8 by the same creature list, the history bucket left out). Hand figures: `hand.py` (`test_links_own_kinds.py`, `test_links_having.py`).

Census (played pool, base `d127188b8`): 273 cards move (0.7% of play weight), none gained or lost, no status or word: boosts 257
cards on limited, 201 on Brawl and Commander; protection 21, 18 and 18; creature body 4 (limited). Up on limited: Sokka's Charge
0.218 to 5.669 (Allies are 59% of your creatures in their set), Elvish Archdruid 0.095 to 0.173, At Knifepoint 0.334 to 0.737
(an outlaw is one token of five types, CR 700.12), Vihaan 0.234 to 0.510, Dragon's Disciple 0.006 to 0.038. Down: Blanchwood
Armor 3.865 to 3.067, Lashwrithe 6.324 to 4.751, Earth Kingdom Protectors 0.905 to 0.732, Sigardian Paladin 1.499 to 1.475.
The line of several kinds moves its twenty played cards (Spider-Ham 3.746 to 1.232, Death Baron 0.590 to 0.500).

### BEFORE ANYTHING READS THIS NUMBER

1. HIGH: a noncreature artifact that asks for "another artifact" still counts the turns its own place fills; one basic type of
   a one-coloured card on Brawl and Commander (0.6 of all lands).
2. LOW: a turn counts once whatever number of creatures it holds, as `Board.spread(out=True)` does: counted by creature the
   chance of another is higher (any creature in one set, own turn 2: 0.21 against 0.12). The board's convention, not this slice's.
3. LOW for a card only its own colours' decks can cast: all decks of its sets are counted (decision 77).
4. NOTHING: energy asked for each use of a trigger (`ENERGY_ASKED`); an activated one still reads as free (HIGH).
5. Bring Low (removal) still reads 0.7: a scored slice.
6. LOW: a line of several kinds is split between its arms by their own shares, so which arm's body mix weighs most is
   theirs, not a count of the creatures of any of them.
7. HIGH, up to 0.010: the asker is drawn from the creature LIST, tokens out: a land that is a creature at the turn's end counts as
   one (Ally, own turn 5: 0.588, 0.574 by card type). A set weighs by a kind's PRINTED cards: BLB's changelings add no set.
8. STATED: a colourless card's basic type is read as a one-coloured deck's lands of its colour (five colours as one).

## Merged (2026-12-22)

- The merge gate on `a49638d82` (on main `5c6bbcce3`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 18 cards; events on 48 cards; removal_row on 12 cards; theirs on 54 cards; yours on 49 cards; label booleans on 1 cards; lanes on 2 cards; need pages (Commander board): 3 in order, 3 in values, 638 needs on one side only; need pages (Historic Brawl board): 1 in order, 1 in values, 380 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 18, events 48, gained 1, mana 1, removal_row 12, theirs 54, yours 49
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 10984; body 1, boost 10982, death 1, draw 1, labels 1, leave 1, mana 1; loose or errored: 0
  - LINK VALUES: cards differing 3; body 1, draw 1, mana 1, removal 1; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 6173; arrivals 9 cards, 63 cells (changed word 3, gained a figure 3, lost a figure 4, moved 6); bodies made (no token) 1 cards, 6 cells (gained a figure 1, lost a figure 1); boosts 4860 cards, 14736 cells (changed status 15, changed word 46, gained a figure 61, lost a figure 15, moved 4815); card draw 52 cards, 247 cells (changed status 19, changed word 1, gained a figure 30, lost a figure 16, moved 33); cost changes 3 cards, 24 cells (changed word 1, gained a figure 2, lost a figure 2); counterspells 4 cards, 12 cells (changed status 4, changed word 2, moved 2); creature body 52 cards, 16 cells (changed status 39, changed word 1, moved 14); effect events 12 cards, 66 cells (gained a figure 9, lost a figure 8, moved 3); graveyard 11 cards, 45 cells (changed status 6, gained a figure 6, lost a figure 5, moved 4); life 46 cards, 270 cells (changed status 13, gained a figure 30, lost a figure 21, moved 24); mana 26 cards, 195 cells (changed status 3, changed word 15, gained a figure 21, lost a figure 9, moved 14); mill 8 cards, 27 cells (changed status 8, changed word 1, gained a figure 1, moved 8); protection 106 cards, 894 cells (changed status 4, changed word 22, gained a figure 22, lost a figure 3, moved 86); removal 1311 cards, 8059 cells (changed status 20, changed word 11, gained a figure 1221, lost a figure 1180, moved 127); second cast 27 cards, 96 cells (gained a figure 5, lost a figure 5, moved 22); taps 2 cards, 9 cells (changed word 1, gained a figure 1, lost a figure 1, moved 1); tokens 40 cards, 169 cells (changed status 11, gained a figure 19, lost a figure 11, moved 27); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 2 ['Beastie Beatdown', 'Drowner of Truth // Drowned Jungle']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 638; pages changed in order 3; per-card values changed 3; commanders' need lists differ True
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 380; pages changed in order 1; per-card values changed 1; commanders' need lists differ True
  - source stamp: equal (f461a02cdb96)
- CI's checks (run the way CI sees the machine): 9 suites done, 24624 tests passed (21146, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 70.9% (7,900), the land drop 0.3% (38), partly 25.2% (2,803), unread 3.6% (401), other 0.0% (0)
  - nonland, play-weighted: covered 73.1%, the land drop 1.8%, partly 22.2%, unread 2.9%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 72.0% (523), partly 23.4% (170), unread 3.2% (23), other 0.0% (0)
  - READ (nonland): 75.0% of play (7,938 of 11,142 cards)
  - PRICED (nonland): 63.1% of play (6,428 of 11,142 cards)
  - OWED (nonland): 0.5% of play (111 of 11,142 cards)
  - READ (lands): 87.9% of play (533 of 726 cards)
  - PRICED (lands): 83.5% of play (480 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 91.4% of play (5,563 of 6,832 cards)
  - limited: PRICED (nonland): 77.9% of play (4,497 of 6,832 cards)
  - limited: OWED (nonland): 1.8% of play (102 of 6,832 cards)
  - limited: READ (lands): 92.3% of play (315 of 394 cards)
  - limited: PRICED (lands): 86.8% of play (292 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 30 cards changed class (0.15% of play weight); covered +30 (0.15%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- Merged with five others as the sixth stack; the scored run N224 against N223 changed no swap on the 95 decks.
