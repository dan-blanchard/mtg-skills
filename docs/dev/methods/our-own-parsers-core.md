---
title: Our own parser's core, by the grammar and with phase's parse beside it
files:
  - mtg-utils/src/mtg_utils/_card_ir/oracle/__init__.py
  - mtg-utils/src/mtg_utils/_card_ir/oracle/assembly.py
  - mtg-utils/src/mtg_utils/_card_ir/oracle/context.py
  - mtg-utils/src/mtg_utils/_card_ir/oracle/doc.py
  - mtg-utils/src/mtg_utils/_card_ir/oracle/oracle_condition.py
  - mtg-utils/src/mtg_utils/_card_ir/oracle/oracle_effect/__init__.py
  - mtg-utils/src/mtg_utils/_card_ir/oracle/oracle_effect/body.py
  - mtg-utils/src/mtg_utils/_card_ir/oracle/oracle_effect/imperative.py
  - mtg-utils/src/mtg_utils/_card_ir/oracle/oracle_effect/sequence.py
  - mtg-utils/src/mtg_utils/_card_ir/oracle/oracle_effect/subject.py
  - mtg-utils/src/mtg_utils/_card_ir/oracle/oracle_effect/token.py
  - mtg-utils/src/mtg_utils/_card_ir/oracle/oracle_effect/zone_change.py
  - mtg-utils/src/mtg_utils/_card_ir/oracle/oracle_nom.py
  - mtg-utils/src/mtg_utils/_card_ir/oracle/oracle_target.py
  - mtg-utils/src/mtg_utils/_card_ir/oracle/oracle_trigger.py
  - mtg-utils/src/mtg_utils/_card_ir/oracle/shapes.py
  - mtg-utils/src/mtg_utils/_card_ir/oracle/walk.py
kind: parser
verdict: allowed
by: method-checker
date: 2026-12-24
why: Decision 238 (2026-12-23) asks for exactly this: printed words and phase's parse in, phase's typed nodes out, by pattern. Own searches: clause_grammar.parse_clause and recovery name a kind and build no node; supplement.py finds words anywhere and writes the old compat card; parked_sentences holds one frame each; none carries what a pronoun means. No row holds a card's reading (shapes.py is a schema example). Read: the changed cards, their printed text looked up for six; 782 of its tests pass.
---

## WHAT IT DOES

`oracle/` takes a card's record as phase gives it, words and parse, and gives it back with some
of what phase left unread typed in phase's own nodes. Phase's parked fragment only says WHERE a
sentence stands; the sentence is read from the printed line, whole, by productions named after
phase's files (`oracle_nom`, `oracle_target`, `oracle_condition`, `oracle_trigger`,
`oracle_effect/`), so that each can be offered to phase. `trees.corrected_record` calls it once
(`read_own_words`), and so every lane and link sees the result. A shape phase has no type for is
declared in `shapes.py`. A rule that reads a line of the work list (`data/open_lines.json`, which
has a note of its own, `the-work-list-of-misread-lines.md`) takes its row away.

It must not be asked to settle what the words leave open. "It", "that creature", "that player"
and "other" are given only where a closed table (`context.EVENTS`) or the instruction before names
exactly one such object; else the line stays unread. Nor may a rule hold one card's line: the
guard `tests/mtg-utils/test_no_words_said_otherwise.py` refuses one, and says in its own lists
what stands today.

Known limits: "another target" behind a target stays unread though phase has a form for it; an event is
read only in the wordings `oracle_trigger.EVENT` holds; an adjective in front of "X or Y" is laid
on both; of a turn inside a list of events only the lists `event_end` knows are refused.

## WHY NOTHING WE HAVE CAN DO IT

Searched in the code, the pages, phase's source and the history for `parser`, `combinator`,
`sentence`, `printed words`, `unread`, `unparsed`, `refuse`, `reword`, and phase's `oracle_nom`:

- `_card_ir/clause_grammar.py` (`parse_clause`, `scan_clause`) is nearest: it reads a clause phase
  parked and names what KIND of thing it is, or marks a fact on the node. It finds words anywhere in
  a clause, by regular expressions in its last part, and builds no node of phase's. The core cannot
  be a value of it: "whole sentence or nothing" is the opposite rule. Its expressions move here
  slice by slice (`PARKED_EXPRESSIONS` may only shrink).
- `_card_ir/_combinators.py`: the pieces. The core is written in them and adds no second set.
- `_card_ir/misparsed_shapes.py`, `parked_sentences.py`, `dropped_conditions.py`: each corrects a
  shape of phase's tree, or one frame of a sentence. None carries what "it" is from one instruction
  to the next, which is what the core adds.
- Phase, v0.148.0 and its source of 2026-12-23: the same files by name, in Rust. They leave these
  sentences unread, which is why a rule is written here first.
- Taken out before: `reworded_clauses.py`, `reworded_clauses.json` and `misread_abilities.json` said
  a card's words in other words for phase to read. The core replaces them and has no such table.

## WHAT THE OWNER SAID ABOUT IT

- 2026-11-09, 12-15 and 12-22: a gap in the parse is closed in the tree by our supplemental
  parser and not by a pattern search in link code.
- Decision 238 (2026-12-23), the latest on the method: the parser takes the printed words and phase's
  parse and writes the right structure, so that a shortcoming can be offered upstream; no table says
  a card's words otherwise. This is what he asked for.
- Decision 240 (2026-12-23): the pin moves to v0.148.0 and the rules follow that release's forms.
- Decisions 241 and 243 (2026-12-23): a program refuses what a rule of ours may not hold, and no new
  rule comes before the guards are on. The mends this note comes with add none.

## HOW IT ENDS

A rule ends when phase reads its sentence: phase's node then stands where the parked one stood, the
rule finds nothing, and its test marked `retirement_canary` fails at the next pin bump, which says to take it
out. A shape of ours ends when phase's schema has it (`test_oracle_shapes.py`).
