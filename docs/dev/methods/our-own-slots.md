---
title: Slots of our own, where phase's types have no place for what a card says
files:
  - mtg-utils/src/mtg_utils/_card_ir/oracle/slots.py
kind: parser
verdict: allowed
by: method-checker
date: 2026-12-25
why: Decision 264 (2026-12-25) asks for it, 238 and 260 stand. Own six searches: no home but shapes.py, whose check asks under one field, holds no bare word and ends a row by a record alone. Eight of the 33 facts by lot (DoubleFaced, PlayerActionKind, TurnWindow, SourceIsSolved, TurnedFaceUpThisTurn, the perpetual types and colours, SetManaCost, OnePerCategory): no value, field, form or composition in the pinned types or those of 2026-12-25. My own walk over 36,409 records finds no slot today; 14 of 18 records I made with a slot in it set a search off, the other four lie in places no search names, which the note leaves to a reader. The first ruling's three points are met. One sentence is wrong: the parser's core note does name shapes.py as the home of a shape phase has no type for (our-own-parsers-core.md, lines 35 and 82); slots.py takes that over, so that note, the text of shapes.py and the word NEITHER in its test change with the first slot. Holds for single words and example nodes without a card; every row still owes steps 1 to 3 in its hand-back and a second search by its reviewer, and slot_lines.json is read by tests and the bump report alone.
---

## WHAT IT DOES

`slots.py` is one table, a row for each FACT that cards print and phase's type definitions have no
place for, neither in the pinned version (v0.148.0) nor in the source of 2026-12-25. Two examples: how
many creatures a permanent devoured as it entered (Skullmulcher: "draw a card for each creature it
devoured"), and that a spell was cast for its madness cost (Grave Scrabbler).

**A place** is a value, a field or a form of phase's, or several of them put together, that says the
fact and is right on every board. A free text of phase's (`FilterProp::Other`, `Unrecognized`) is none.
So a fact that can be put together leaves the table, or never enters it. The least of two amounts
("+1/+1 for each of its creature types, to a maximum of 10") is their sum less the greater,
`Difference { Sum, Max }`: that form is written, and there is no row for it (how many creature types
one creature has is another fact, and that one has a row).

What stands where:

- **In `slots.py`**, a row a slot: its name; whole example nodes, one for every field our rules write
  it under, so that the mirror takes the record (none for a bare word, since the mirror takes any
  word); and how phase's records are searched for it (last section). Its texts are single words.
- **On a page for phase**, `docs/plans/phase-upstream-issues/our-own-slots.md`, a heading a slot, by
  its name: the words on a card, the declaration as phase's own code would hold it with its rule
  number, what a record without it means, what phase writes for the line today with the nearest form
  and why that one fails, and where and by which words the place was searched for. The list of our rules
  for phase points to the heading. A test holds the headings and the rows equal, one for one.
- **In a file beside the tests**, `tests/fixtures/slot_lines.json`: for each slot its cards, each with
  the sha256 of phase's own node for that line. It says nothing of what a line means.

Two checks stand over a file of this kind, and neither is loosened. The commit check lets no text of
more than four words into `_card_ir/oracle/`, but for a file's own comments: that is why the long texts
are on the page.
`test_no_words_said_otherwise.py` lets typed nodes stand only in the files its list `WRITES_NODES`
names: `slots.py` gets a line there, as `shapes.py` has one, and needs none of the exceptions
`shapes.py` has.

The table is data: it reads no card and writes nothing. The parser's existing files write the slot, by
a rule for the sentence's pattern. `mirror/build.py` reads the nodes beside phase's records, so that the
loader takes ours. The shared reads use a slot like any form of phase's. The record carries no mark that
the slot is ours: the table alone says so.

It must never hold a fact phase has a place for and only leaves unread or types wrongly: that one is
written into phase's own place. And it never holds a card's sentence.

## WHY NOTHING WE HAVE CAN DO IT

1. By name in the code (`slot`, `shape`, `ours`, `NEITHER`): `oracle/shapes.py` is nearest. It lists
   example nodes that phase's types allow and no record shows, and its text also allows a node of ours.
   Three things keep the slots out of it. Its check asks whether phase's records FIT the example under
   the one field the row names: phase using the same name with other fields, or under another field,
   goes unseen. It holds nodes, and some facts are a bare word inside a field phase has (a way of
   casting, a turn's window, a player's action): the loader takes any word there, so nothing would tell
   ours from phase's. And its rows end when a record shows the shape, where a slot must also end when
   phase says the fact by another name. `shapes.py` keeps phase's forms without a record; the lines
   about nodes of ours leave its text.
2. By meaning in the pages (`form of our own`, `no form`, `proposal`): the parser guide forbids a form
   beside phase's, which stays true wherever phase has a place. The method notes of the parser name no
   home for a fact without one.
3. By its opposite (what says a line is NOT read): `data/open_lines.json` keeps the lines nobody reads
   rightly, by the same sha256 of phase's reading. A line leaves it when its slot is written; the helper
   that makes the sum (`open_lines.reading`) is used, not copied.
4. As a parameter or a data key: `assembly.WRITES_OVER` says which wrong value of phase's a rule may
   replace. A slot's rule is a line there where phase writes a weaker form; that table does not know
   which form is phase's and which ours, nor how either ends.
5. In phase, read as text in the pinned source and in the source of 2026-12-25 (the crates `phase-ast`
   and `phase-parser`):
   - for each fact its own words in the types it could stand in, variants and comments (for devour:
     `devour`, `convoked`, `crewhistory` in `QuantityRef`);
   - for each fact, whether phase's amounts, filters and conditions put together say it. Six facts left
     the list by that question on 2026-12-25, the least of two amounts among them, each with its form;
   - for a list of missing forms: "no relation represents" (1 place), "not representable" (9), "cannot
     represent" (48), "no variant" (4), "no typed" (46). They are comments beside single functions, no
     list. One of them names a slot of ours as the way: `oracle_target.rs:8283` (8188 in the pinned
     source), a block's partner said as a kind of creature, "a filter-subject relation could represent
     it";
   - for a name it has already: its parser calls one of our windows `SinceYourLastTurnEnded`
     (`oracle_nom/condition.rs:9084`) and refuses the cards drawn in it (10072), because the type it
     writes has no such value;
   - its guide for a new variant (`add-engine-variant`: does it exist under another name, should a type
     take a parameter instead, does it stay inside one section of the rules). The slots were chosen by
     these questions: a value before a field, a field before a form.
6. Tried before (history, backlog, the list for phase): these facts were left open, or held by a helper
   or a ledger row for one card. The backlog names some as having no form. No table was ever made.

## WHAT THE OWNER SAID ABOUT IT

- Decision 264 (2026-12-25), the latest: where phase truly lacks a place, and its definitions were read
  to confirm it, our parser makes one in phase's conventions, ready for the day phase has its own.
- Decision 238: printed words and phase's parse in, the right typed structure out, by pattern, in a
  form that can be offered upstream.
- Decision 260: the fixes that name one card become rules.

## HOW IT ENDS

A row ends when phase can say the fact. How that is noticed, and by whom:

- **Under our name, a program stops the work.** The build of the mirror searches phase's own records,
  before ours are added, and ends with an error when it finds a slot there. Many of our names are words
  phase uses elsewhere today (`AddType` stands in 873 nodes, `Madness` is a keyword on 61 faces), so
  each row says how it is looked for, in one of three ways:
  1. **by the name anywhere**, as a tag, a key or a bare word, where phase uses that word nowhere:
     `DevouredCount`;
  2. **by the parent**, the field and the kind of node that holds it: `Madness` only under `variant` of
     `CastVariantPaid` and its two sisters; `AddType` only under `modifications` of `GrantAbility`; the
     field `window` only on `BattlefieldEntriesThisTurn`;
  3. **by the kind of value**, where phase has the field and holds a plain number or a bare word in it,
     and ours holds a node: `power` and `toughness` of `SetBasePowerToughness`.

  Run on 2026-12-25 for every planned slot over all 36,409 records of v0.148.0: 64 searches for 33
  slots, not one finds anything, and each finds the made-up record with its slot in it. In the
  repository a test makes such a record for every search of every row, and another runs the searches
  over the phase records of the tests' card snapshot, so GitHub does too.
- **Under another name, on the witness, a program stops the work.** The witness is the one card of the
  slot its tests are built on. A test marked `retirement_canary` fails when phase's node for the
  witness's line is no longer the one whose sum the file beside the tests keeps, and prints the new node.
- **Under another name on another card, or under our name in a place no search names, a program LISTS
  and a person reads.** The report of a pin bump prints, for all cards of every slot, phase's old and
  new node where they differ, and the members added to all of phase's types. It decides nothing: most
  changes of a node are no fact of ours. The bump's steps hold the reading.
- **By a second look.** Whoever builds a slot, and whoever reviews it, asks once more whether phase's
  forms put together say the fact. If they do, the row goes, or is never written.

The rule then writes phase's form, the reads that knew our name follow, and the row goes with its
heading and its lines. When the last row goes, the file does.
