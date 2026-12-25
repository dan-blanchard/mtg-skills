---
title: The further files of our own parser, each named after the file of phase's it would go to
files:
  - mtg-utils/src/mtg_utils/_card_ir/oracle/oracle_cost.py
  - mtg-utils/src/mtg_utils/_card_ir/oracle/oracle_effect/become_copy_except.py
  - mtg-utils/src/mtg_utils/_card_ir/oracle/oracle_effect/mana.py
  - mtg-utils/src/mtg_utils/_card_ir/oracle/oracle_modal.py
  - mtg-utils/src/mtg_utils/_card_ir/oracle/oracle_replacement.py
  - mtg-utils/src/mtg_utils/_card_ir/oracle/oracle_special.py
  - mtg-utils/src/mtg_utils/_card_ir/oracle/oracle_static.py
kind: parser
verdict: allowed
by: method-checker
date: 2026-12-24
why: Decisions 238 and 260 ask for it: printed words and phase's parse in, phase's own nodes out, by pattern. Own searches: no file of oracle/ reads the 'except' clause of a copy, an instruction beside a choice of modes, a replacement, a static line, a cost, mana or a table of dice; clause_grammar, misparsed_shapes and recovery find pieces or act on one frame and retire arm by arm. Each named card holds its form in v0.148.0's records, and each file has its like in phase's source. It covers what the table says and no more: a sentence outside it goes to the file phase keeps it in, a form no record shows stays unread, and the changes an object gets are one list in subject.py, which become_copy_except and oracle_static ask.
---

## WHAT IT DOES

Seven more files of the package `our-own-parsers-core.md` describes, under the same rules: a whole
printed sentence and phase's parse go in, phase's own nodes come out, or nothing. None of them
is a new way of reading. The package files its rules by phase's own source files, so that each
can be offered to phase, and these are the files the rules of the one-card plan (its slices 4 to
7) need next. A file is made by the slice that writes its first arm, not before.

| our file | the sentences | the form it writes | a card phase writes that form for |
|---|---|---|---|
| `become_copy_except` | the "except" clause of a copy, and nothing else | `additional_modifications` on `BecomeCopy`, `CopyTokenOf` | Coiling Rebirth |
| `oracle_modal` | a choice of modes with an instruction beside it | the instruction as a body before the modes | The Cobra King |
| `oracle_replacement` | as it enters; if this would happen, that instead; prevent this damage | a replacement with its event, its amount and what is done instead | Doubling Season, Angel of Suffering |
| `oracle_static` | a group gets, has, can't; during your turn it is this large; cards you may cast from a graveyard, how often, at what price | a static definition for each mode, `GraveyardCastPermission` among them | Cooped Up, Snowmelt Stag, Festival of Embers |
| `oracle_cost` | a cost of several parts, or one of two | `OneOf` and the leaves phase has | Bushy Bodyguard |
| `mana` | add mana of a chosen colour; when it is spent on this, do that | `Mana` with `ChosenColor`, or with `TriggerOnSpend` | Heraldic Banner, Path of Ancestry |
| `oracle_special` | the table of a roll of dice, and nothing else | `RollDie` with its results | Farideh's Fireball |

They must not be asked for a form phase does not hold in that field: such a line stays unread and
is named to phase. Static lines and replacements are reached only once the package's way in goes
there (the slice `parser-0b`, in `walk.py` and `doc.py`, which stand).

## WHY NOTHING WE HAVE CAN DO IT

Searched in the code, the pages, phase's source, the data files and the history for
`copy ... except`, `modal`, `replacement`, `instead`, `prevent`, `static`, `as long as`, `cast from`,
`permission`, `additional cost`, `OneOf`, `ChosenColor`, `spend`, `roll`, `d20`:

- `_card_ir/clause_grammar.py` comes near for three: `replacement_token` (what `oracle_replacement`
  is to read), `static_token` and `two_armed_static` (`oracle_static`), `parked_mana` (`mana`). Each
  finds a piece of a sentence, by an expression or a word count, and gives a token or a flag. None
  reads the sentence whole, none builds phase's node. They retire into the arms written here.
- `_card_ir/misparsed_shapes.py` turns such flags into nodes, a frame at a time: `_parked_typed_adds`
  retires into `mana`, `_parked_escape_triggers` into `oracle_replacement`.
- `recovery.py` (`_unparsed_cost`) names what KIND of cost was parked, for the signals, and retires into
  `oracle_cost`; `paid_costs.py` lays a card out with its optional cost paid and not paid;
  `crosswalk/cost_text.py` gives a keyword's printed cost as text. None reads a cost phase left out.
- Near by name, and NOT these files' business: a copy with no "except" (`copies_each_chosen`,
  `_parked_copies_exiled`) is `token.py`'s; a card cast out of an exiled group (`_unlimited_single_casts`)
  is an instruction, `imperative.py`'s; `die_result_counters` counts results without a table, which the
  pinned release has no form for, and `_modal_heading` counts a heading's words for another reader:
  both stay where they are.
- The files of `oracle/` that stand could hold the arms. They would then be filed where phase does
  not have them, and the largest (`imperative.py`) would take everything. Phase keeps dice tables in
  `oracle_special.rs`, so there is no file for dice here. Two more were asked for and need none (the
  checker's first ruling, 2026-12-24): one choice for each opponent is written already by
  `sequence._PER_PLAYER` and `imperative.for_each`, and takes arms there; a card cast from another zone
  (`CastFromZone`) is an instruction, an arm of `imperative.py`.
- `crosswalk/reads.py` and the links read phase's nodes, not words: they are who reads the result.
- Taken out before: the hand-made tables that said such lines in other words (decision 238). No file
  of this kind was found in the history.

## WHAT THE OWNER SAID ABOUT IT

- Decision 238 (2026-12-23): our own parser takes the printed words and what phase made of them and
  gives phase's right structure, so that it can be handed on; no table that says a card's words
  otherwise. These files hold none.
- Decision 239 (2026-12-23): phase's own guides for its agents are to be learned from. Its rules
  stand by file and by dimension; ours follow.
- Decision 240 (2026-12-23): the forms are those of the pinned release.
- Decision 260 (2026-12-24): the fixes that act on one card each become rules of this parser now,
  ahead of the rules that serve many cards. These files are where slices 4 to 7 put them.
- Searched the decisions for `replacement`, `static`, `copy`, `modal`, `dice` and `cost` too: nothing
  that speaks against it.

## HOW IT ENDS

Arm by arm. When phase reads a sentence itself, its node stands where the parked one stood, the arm
finds nothing to do, and its `retirement_canary` fails at the next move of the pin and says so. A
file goes with its last arm.
