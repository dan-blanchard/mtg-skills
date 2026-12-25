---
title: How often the back of one card is up, counted on that card
files:
  - mtg-utils/src/mtg_utils/data/back_faces.json
kind: measured
script: outside the repo, beside the measurements under impact/: back-faces/inputs.py (the kinds), counts3-e/add_backs.py with counts3-e/cells.py (the block `cards`), from the saved cells run-counts-3/back_faces.json and run-counts-3b/cells.json; then mend-counts-e/add_cells.py, from its own counts (count.py, count.<SET>.json); the rows `by_card` of a kind: left-numbers-2/add_own_shares.py from the same cells, mend-left-numbers-2/add_siege_shares.py from siege-backs/cells.MOM.json
sha256:
  - a340a210605e358f999633f8f1e220745ea0bf767f3c218d585981d306b0ede7
---

## WHAT IT DOES

The file held one curve for each KIND of turning. The block `cards` adds thirty cards whose turning is of no such kind
(four artifacts, seven lands, a hand discarded, a Saga that exiles itself, a god that dies), by oracle id, each read on
that one card and on no other. Counted over the user's copies in strict Premier Draft games of FIN, LCI, MOM and SIR in
which one front copy was cast; no result read. Limited is measured; Brawl and Commander carry it.

| cell | what a row is |
| --- | --- |
| `share` (16 cards) | of the copies still out, those with the back up, by own turns after the cast; such a back stays. Casts on own turns 1 to 11 alone: the later ones change a share by .021 at most |
| `came` (14 cards) | of the casts in games that reach the own turn so many after the cast, those whose back comes for the first time on it; such a back leaves again |
| `gone` | of the backs up at the end of an own turn, those gone by the end of the next (a Saga leaves after its last chapter instead, a creature with 0 here as your creatures do) |
| `chapters` (7 cards) | of the comings of a back that is a Saga, the share in which that chapter's own ability is in the game's log, on its own turn; the coming is the first |
| `counted`, `counted_again` | the counts as they were made: turned by that turn, ever, own turns up; the second one on the eight cards that have it |

A game in which a Saga came ends sooner than the board's games do: Elesh Norn's back came in .296 of its casts, and .671
and .222 of those comings got to chapters II and III, where the board's reach alone said more. `chapters` holds that.
Counted by two people from scripts of their own, over the same games:

| back of | II | III | IV | the other count |
| --- | --- | --- | --- | --- |
| Elesh Norn | .671 | .222 | | .72 .24, over the comings' games and every coming in them (1.056 each): .68 .22 |
| Sheoldred | .666 | .326 | | .68 .33 |
| Vorinclex | .665 | .276 | | .68 .28 |
| Urabrask | .673 | .358 | | .69 .36 |
| Huatli | .833 | .624 | .371 | .84 .62 .36 |
| Esper Origins | .650 | .412 | | .66 .42 |
| Jin-Gitaxias | .740 | .571 | | counted once |

The other count takes every coming of a card, this one the first. Errors .005 to .04 (Urabrask, 162 comings).

Three cards come back OUT OF THE GRAVEYARD (Esper Origins, Startled Awake, Garland), and their first count took the
wrong casts: a first cast that was the flashback of a card milled there (2,668 of 16,522 games), a back that was out
before the first cast (59 games); its `came` was the plain rise of a pooled share, which is no coming (Esper Origins'
made up .770 of an `ever` of .850). They are counted over the games in which ONE copy was cast from the hand, first
comings alone, over the games that reach the own turn. The comings make up `ever` (.852, .459; .246 of Garland's .256,
whose last tenth comes after the last cell):

| by own turns after the cast | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Esper Origins (13,396 casts) | .193 | .277 | .258 | .135 | .082 | .050 | .027 | .013 | .009 |
| the other count | .187 | .269 | .253 | .131 | .081 | .048 | .027 | .012 | .008 |
| Startled Awake (1,454 casts) | .054 | .380 | .132 | .132 | .086 | .041 | .087 | .019 | 0 |
| the other count | .055 | .380 | .131 | .134 | .086 | .041 | .087 | .019 | 0 |
| Garland (14,549 casts) | .001 | .037 | .039 | .036 | .051 | .101 | .094 | .101 | .086 |

Mine holds the comings on an opponent's turn and those gone by the turn's end too, Esper Origins' .85 for .83. Persistent
Nightmare goes home as it hits: `gone` .386 of those up at the end of an own turn.

`links/back_face.py` reads it (`counted`, `stands`), and through it `links/faces.py`: every family's lines of both faces.
`came` and `gone` of the other eleven are worked from the counted figures, never typed: the comings of all turns make up
`ever`, and the own turns the first back is up make up the counted stay. Checked against the first count's own shares of the same casts, a
face at a time, before `chapters` was counted: Sheoldred's back .15 .19 .11 on the first to third own turn after the
cast (.13 .15 .12 counted).

## WHY NOTHING WE HAVE CAN DO IT

The seven kinds of the same file are pooled over cards alike in what turns them; read on these thirty they would be a
figure borrowed from another kind. `turn_counts.json` and `event_rates.json` count a condition or an event by turn over all decks, and
these cards are played in decks built to meet theirs. Before, the backs were opened with a word and gave no number.

A card whose turning IS of one of the kinds reads its own row of the same count (`by_card` in the kind; ruling G758): of the same
copies and at the same turns, from 500 casts on, a row stopping before a cell of fewer than 100. For the Sieges whose back is no
creature the cells are casts by own turn of the cast (`meta.by_siege`): a cell of 500 copies or more is read, twelve of the
thirteen have enough of them, and Invasion of Arcavios, with two, keeps the pooled curve and says so.

## WHAT THE OWNER SAID ABOUT IT

A figure is used only for the kind of card it was counted on, else the card keeps a word (his rule of 2026-12-16). A
reading chosen on purpose is marked apart (decisions 74, 75 and 80): both rows are quick pass, for what they assume
beside the count. A count is made again by someone else before a number is leaned on: every one of the thirty was, in
two rounds (`counted_again` holds the first eight; the review of this file counted the other 22 blind: 16 agree within two
errors at every turn, Tarrian's Journal, The Everflowing Well, Throne of the Grim Captain and Garland are up to .021 apart
by the casts after own turn 11, and the two sorceries were of the wrong casts and are counted anew above). Garland's
comings, Startled Awake's `gone` and Jin-Gitaxias's chapters were counted once in this form.

## HOW IT ENDS

A count over more games replaces the block. A set that prints a kind of turning on many cards gives that kind a curve of
its own, and its cards leave the block. A card with no cell keeps its word (`opened.NO_TURNING`), which the coverage counts.
