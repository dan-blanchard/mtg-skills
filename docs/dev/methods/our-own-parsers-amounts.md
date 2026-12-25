---
title: The amounts our own parser reads ("where X is ...", "equal to ...", "for each of those")
files:
  - mtg-utils/src/mtg_utils/_card_ir/oracle/oracle_quantity.py
kind: parser
verdict: allowed
by: method-checker
date: 2026-12-24
why: Decisions 238 and 260 ask for it: printed words in, phase's own node out, by pattern. Own searches: no file reads an amount; sequence.AMOUNTS (sequence.py:70) stands empty for these arms and imperative.damage reads a printed number alone; oracle_nom cannot hold them, since oracle_target imports it; recovery and clause_grammar only mark or cut off the words. Forms seen in v0.148.0's records for the named cards, with two corrections that bind: Expand the Sphere holds the set's size inside a Difference, so the plain repeat_for of a TrackedSetSize is proven by Sword-Point Diplomacy, not by it; Price of Progress proves Multiply alone, Balance a Difference in a count, Banshee a DivideRounded in damage. The head 'for each of those' stays a joint of sequence.py beside _PER_PLAYER; this file gives the size of the set. Any field not proven by a record stays unread.
---

## WHAT IT DOES

One more file of the package `our-own-parsers-core.md` describes, under the same rules. In: the
words of an amount inside a sentence the package already reads (behind ", where X is ", behind
"equal to", or "for each of those creatures" behind an instruction) and the `ParseContext` that
says what "it" and "that card" are. Out: phase's own node for that amount, or nothing, and then
the whole sentence stays unread. Three callers: `oracle_effect/sequence.py` (its table `AMOUNTS`,
empty today, waits for these arms by name), the damage arm of `oracle_effect/imperative.py`
(which reads a printed number alone today), and any later arm that counts.

What it is to read, each a small closed piece and each in a form a record of phase v0.148.0
holds in the field it goes to:

| the words | phase's node | a card phase reads itself |
|---|---|---|
| the number of <objects> | `ObjectCount` over the filter `oracle_target` reads | Chain Reaction |
| the number of <cards> in <zone>, in two zones | `ZoneCardCount`, a `Sum` of two | Crackling Drake |
| <its / that card's> power, toughness, mana value | `Power`, `Toughness`, `ObjectManaValue`, with the scope the context gives | Ambuscade |
| the power of the Army just amassed | `Power` with the scope `AmassedArmy` | Foray of Orcs |
| twice, half, the difference between two amounts | `Multiply`, `DivideRounded`, `Difference` | Price of Progress |
| for each of the objects the sentence before chose | `TrackedSetSize` | Expand the Sphere |

It must not be asked: to say how large an amount is (the parse says what the card counts, a
number estimates it); to write a node into a field no record of phase's holds it in (the
difference as a boost: Spry and Mighty's record does not load, so its row stays); to count what
phase has no node for (how many Goblins were devoured); to guess whose power "its" is where two
objects were named.

## WHY NOTHING WE HAVE CAN DO IT

Searched in the code, the pages, phase's source and the history for `quantity`, `amount`,
`count`, `where X is`, `equal to`, `for each`:

- `oracle_nom.py` is nearest: `COUNT`, `NUMBER`, `AMOUNT` and `X` read a printed number or the bare
  letter. An amount that counts objects needs the filters of `oracle_target.py`, which itself is
  built on `oracle_nom.py`; the arms cannot stand there without a circle.
- `oracle_condition.py` compares a count with a bound and holds the count inside its own kinds. It
  gives a condition, not an amount. A count both need is to be read once, here, and asked there.
- `clause_grammar.py` (`WHERE_X_BINDING_RX`, the pump frames) cuts the binding OFF: it finds where
  "where X is" begins and leaves the amount unread, and `misparsed_shapes` writes a bare X.
- `recovery.py` (`_FOR_EACH_RX`) and `supplement.py` mark that a clause counts something, by a
  pattern search, and say neither what nor how many.
- `crosswalk/reads.py` (`count_operand_qty`, `amount_factor`, `quantity_scope`) and
  `links/how_many.py` read phase's nodes, not words. They are who reads what this file writes.
- Phase: `oracle_quantity.rs` holds the entries and is closed to new wordings by its own head
  note; new ones go to `oracle_nom/quantity.rs`. Our `oracle_nom` is one file, so ours takes the
  name of the entries, and each arm's line for phase names `oracle_nom/quantity.rs`.
- Taken out before: no file or table of amounts was found in the history.

## WHAT THE OWNER SAID ABOUT IT

- Decision 238 (2026-12-23): the printed words and phase's parse in, phase's right structure out,
  by pattern; no table that says a card's words otherwise. This file holds none.
- Decision 240 (2026-12-23): the forms are those of the pinned release.
- Decision 260 (2026-12-24): the fixes that act on one card each become rules now. Eleven of them,
  on nine cards, are of this pattern or rest on it (rules Q1, Q2 and N16 of the plan).
- Searched the decisions for `quantity`, `counted amount` and `where X` too: nothing that speaks
  against it.

## HOW IT ENDS

An arm ends when phase reads its words: phase's node then stands where the parked one stood, the
arm finds nothing, and its `retirement_canary` fails at the next move of the pin and says so. The
file ends with its last arm.
