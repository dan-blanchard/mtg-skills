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

### Merged (DATE)
