---
title: The list of lines phase reads wrongly that no rule of ours reads yet
files:
  - mtg-utils/src/mtg_utils/_card_ir/open_lines.py
kind: parser
verdict: allowed
by: method-checker
date: 2026-12-24
why: Decisions 218, 227 and 238 cover it: a misread line is counted out, and a row says which line and what is wrong, never what the line does. Own searches: links/opened.py tells by shape and reads this module; phase's confirmed_misparse marks a face, not a line. One figure of the note is too low: far more than 19 rows are a number's fault (46 of the 133 stand on cards the parser plan's rules.tsv sorts so, a few of them wrongly); those rows end in the numbers' slices, as the note says.
---

## WHAT IT DOES

`data/open_lines.json` names a line of a card by the digest of phase's own reading of it, with a word saying what is wrong.
This module loads it. A line named there counts as unread, and gives no number but in the families its row names under
`stands`, where the wrong word touches one effect of the line and the others are right (49 of the 133 rows; in 25 of
them every family's figure stands, a floor). It holds no reading, no structure and no sentence of a card said in other words: it takes a wrong reading away and puts nothing in its place.
It will be asked to say what such a line does, and must not: that is a rule of our parser's work.

## WHY NOTHING WE HAVE CAN DO IT

Searched (2026-12-24) for "open line", "misread" (our words), "misparse" (phase's), "read wrongly", "wrong reading" (a player's):

1. By name, in the code: `_card_ir/misparsed_shapes.py`, `_card_ir/branches.py` (`BRANCH_MISREADS`) and `_analysis/bridge_ledger.py`
   each MEND a line, so each must know what the line should be. This list is for the lines of which only the fault is known.
2. By its meaning, in our pages: `docs/phase-pin-bump.md:265`, phase's own mark `metadata.confirmed_misparse`: see 5.
3. By its opposite ("read right", "trusted", "verified"): nothing vouches for a line. The strict meter's silent line is
   another thing: an effect nobody answers for, not a wrong answer.
4. As a value of something we have: the nearest thing is `_analysis/links/opened.py`, which opens lines too, by a typed SHAPE. A
   fault that shows in the shape goes there and needs no row. A row is for a line whose shape other cards hold rightly:
   no shape tells the wrong ones from the right ones. `opened.py` reads this module, so the numbers ask in one place.
5. In phase: `phase-ast/src/types/confirmed_misparse.rs` marks a FACE with one of 13 classes, from a model's census of phase's
   parses (its own header: about 82.6% confirmed, about 6% missed). v0.148.0 marks 2,465 faces, 50 of this list's 130 cards
   among them. The mark reaches us without the line it means (the clauses stand in phase's source alone), knows nothing of what our
   correction layer has mended since, nor which families' figures are right all the same. It is a lead to lines for this list, not
   the list: a line it points at is read by a person or an agent, and then gets a rule, or a row until there is one.
6. Tried before: `misread_abilities.json`, `reworded_clauses.json` and `parked_ledger.json` said what such a line DOES and were taken
   out (3a29a6ea8, 08b8b0e1a). This list keeps of them only which line and what is wrong. `docs/plans/backlog.md` (the opened lines
   are work, not an end) says the same.

## WHAT THE OWNER SAID ABOUT IT

- 218 (2026-12-22): a card with a real misreading does not count as read until it is mended. This list is how that is held.
- 227 (2026-12-23): the 95% that starts the refit is read honestly, misread lines out, however long that takes.
- 238 (2026-12-23, the latest): gaps are closed by our own parser, from the printed words and phase's parse, by rules that could
  be offered to phase; a card's words are never said otherwise. So a row may name a line and its fault, never its meaning.

## HOW IT ENDS

A row ends in one of three ways, and a test allows the count only to shrink (`test_no_words_said_otherwise.py`):

- the fault is phase's reading: a rule of our parser reads the line's pattern and takes its rows out;
- the fault is a number's (19 of the 133 words: an amount or an event nobody counts, a narrowing with no figure): the family
  whose number it is reads it, and the row goes in that slice; no parser rule is owed;
- phase mends it: the reading's digest matches no line any more, and the test names the row.

When it is empty the module, its file and the opened lines' place in the numbers go together.
