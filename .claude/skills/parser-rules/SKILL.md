---
name: parser-rules
description: How a rule of this repo's own card-text parser is written (mtg_utils/_card_ir/oracle). Read it before adding or changing a rule, a target phrase, a condition, an instruction or a shape there. For developers of the repo, never for building decks.
metadata:
  internal: true
---

# Writing a rule of our own parser

Phase (the parser we read cards through) leaves some printed sentences unread and drops a part of others. Our own parser reads
those, in the package `mtg-utils/src/mtg_utils/_card_ir/oracle/`. This page says how a rule there is written. Adapted, in our own
words, from the parser guide of the phase-rs project (MIT or Apache-2.0).

Paths outside the repo, on the working machine: `$WORK` is `~/mtg/tuner-work/cause-graph`, `$PHASE` is the newest copy of phase's
source under `~/mtg/tuner-work/engines/` (read as text, never run). Commands run from `mtg-utils/`.

## 1. What goes in, what comes out

- IN: the sentence as it is printed, and phase's record of the card. Phase's parked fragment says only WHERE the unread words
  stand: phase cuts words off it. `doc.standing_at` finds the place, `doc.sentences` gives the whole printed sentence, and that is
  what a rule reads.
- OUT: the same record, that sentence written in PHASE'S OWN typed form: its node names, its fields, its layout. A rule never
  invents a form of ours beside it where phase has a place, because every reader downstream knows phase's, and because the rule is
  to be offered to phase. A place is a value, a field or a form of phase's, or several of them put together. Where its type
  definitions, the pinned ones and the newest, have none, the fact has a slot of our own in `slots.SLOTS` (decision 264). A rule
  writes a slot that stands there and never makes one up: a new slot is a slice of its own.
- An instruction gives the whole BODY (`body.Body`), not the effect alone: how long, whether you may, how many targets and which
  player stand on the body beside the effect. A rule that returned the effect alone would lose them without a word.

## 2. The rules that are not broken

Each is an instruction, why it stands, and where our code shows it.

1. **The whole clause or nothing.** One word left over, and the sentence stays unread. WHY: an unread line is seen and counted as
   unread; a line read by half gives a wrong number that nobody sees. HERE: `sequence.sentence` gives nothing unless it reaches the
   full stop, and `assembly._accounts_for` refuses when phase's body holds a duration, a player or a limit that was not read.
2. **No guess at what "it" is.** Ask `ParseContext.it` or `ParseContext.that`; where they give nothing, the rule gives nothing.
   There is no default, not even the card itself. WHY: our first trial took "it" for the target on a card that had no target.
   HERE: `context.of_trigger` says what each event names, and `context.UNTOLD` marks "something was named and the words do not
   tell which".
3. **No estimate in the parse.** The parse says what the card says. What a number cannot count is estimated in the number, where it
   carries a status and a word. WHY: every reader takes the tree for the card's own words. HERE: `oracle_condition._had` gives
   nothing for a NUMBER of counters an object had, because phase's node holds none; it does not write "had one" instead.
4. **Combinators from the first line.** Build from `_combinators.py` and `oracle_nom.py`. No `re`, no `startswith`, `find`, `split`,
   `index` or `in` on a card's words, not even "for now". WHY: string searches read past commas, into quotes and out of longer
   words. HERE: `test_a_rule_reads_words_by_the_grammar_alone` fails the file for `re`, for the searches, for a phrase looked
   for with `in`, and for what skips words unread (`comb.scan`, `comb.bounded_scan`, `comb.take_until`, `comb.take_until_clause`, `comb.regex_word`):
   phase's own parser uses those often, so a rule brought over from it is written anew. `comb.find_word` may only give a reason
   to REFUSE, never a reason to read; no rule uses it today: a production reads every word in front, as `oracle_trigger._WHOLE`
   does, and refuses by reading nothing.
5. **A word ends where the printed word ends.** Use `oracle_nom.lit`, not a bare `comb.tag`, for a word. WHY: a bare tag reads the
   article off "any" and a number off "tenth". HERE: lists of words are closed too: `oracle_nom.COUNTER_KINDS` holds the kinds the
   pool prints, and an unknown kind is refused.
6. **Never a literal of a whole clause.** WHY: it reads one card, and its nearest neighbour, one word away, is missed or misread.
   HERE: `test_a_rule_holds_no_sentence_and_no_cards_name` fails a literal of more than four words. Cutting a sentence into
   four-word literals in a row is the same fault.
7. **Small pieces, one for each thing that varies.** Ask what can change in the sentence (who, verb, how many, which kind, where,
   when) and write one closed list for each; `oracle_nom.say` sets them in order. WHY: five lists of four read 1,024 sentences;
   a list of sentences reads the ones you typed. HERE: `oracle_condition._counters` is object, verb, how many, kind, place.
   THE SIGN of the fault: an `alt` whose arms begin and end alike.
8. **One home for each kind of phrase** (section 3). WHY: two readers of one phrase drift apart, and a card is read one way in a
   trigger and another in a spell. HERE: a condition is read once by `oracle_condition.condition` and written for each layer by
   `oracle_condition.lower`.
9. **What phase reads RIGHT is never written over. What it reads wrong is, by the rule for the sentence's pattern.** Look first
   whether phase reads the sentence (section 5, step 1). Then one of three:
   - Phase DROPPED a part: the rule adds that part, in the field phase keeps for it, and only where that field does not hold it.
     HERE: `oracle_trigger.type_the_part_left_out` writes nothing where `oracle_trigger.leaves_a_part` finds none missing; `assembly._agrees`
     wants phase's own neighbours to be what we read.
   - Phase typed the WRONG thing: our reading takes its place when our grammar reads the WHOLE printed sentence and the two agree in
     everything but the one field the pattern is about. The rule names that field. Every card it changes is read, and a canary
     fails when phase types one of them rightly. WHY: our parser is there to give the right structure (decision 238), and a
     rule that wrote over more than its one field would lay our mistakes over phase's right readings.
   - The two differ in MORE than that field: one of them is wrong and you cannot tell which. Write nothing, and name the card in
     the hand-back.
10. **A sentence pattern, never a card.** Name three cards the rule reads, or prove the pattern where one card prints it, as
    section 6 says for a slot of ours. A card that is read wrongly
    narrows the grammar; it never becomes an exception by name. WHY: the owner's decision 238. HERE: the same test as in 6
    fails a file that asks a record its name.
11. **No card's words said otherwise.** Not in a table, not in a literal, not in a comment that a later reader could take for the
    card (decision 238). If no rule can read the line, it stays unread.
12. **Every rule number is looked up**, and its text read, before it is written: `uv run --offline rules-lookup --rule 603.4`. WHY:
    numbers from memory are often one off, and a wrong one says "checked" where nobody checked.

## 3. Where a piece goes

The files are named as phase's, so that a rule can be handed to phase with the name of the file it goes into. Put a new piece in
the file phase would put it in; `$PHASE/crates/phase-parser/src/parser/` shows which.

| what | its one home |
|---|---|
| a number, an article, a bound, a colour, a keyword, a counter's kind, a subtype | `oracle_nom.py` (`oracle_nom.COUNT`, `oracle_nom.BOUND`, `oracle_nom.KEYWORD`, `oracle_nom.SUBTYPE`) |
| how long ("until end of turn") | `oracle_nom.DURATION` |
| which objects: target, each, all, up to, whose, with what | `oracle_target.py` (`oracle_target.one_thing`, `oracle_target.group`, `oracle_target.so_many`) |
| an object named before | `oracle_target.already_named`, which asks the context |
| a condition | an arm in `oracle_condition.KINDS`, and its case in `oracle_condition.lower` |
| whose turn, said in a trigger's event | `oracle_trigger._WHOSE` |
| whose turn, said as a condition | `oracle_condition._TURN` |
| who acts ("each opponent", "target player") | `imperative.who_acts` |
| an instruction | an arm in the `ARMS` of `oracle_effect/imperative.py`, `oracle_effect/zone_change.py`, `oracle_effect/subject.py` or `oracle_effect/token.py` |
| how instructions are joined ("then", "and", a condition behind) | `oracle_effect/sequence.py` |
| the words of an event, and the trigger's own fields they are | `oracle_trigger.py` (`oracle_trigger.EVENT`, `oracle_trigger.event_of`) |
| a printed line that is a static ability, or a replacement | an arm in `oracle_static.ARMS` (the whole line, the nodes it is), or in `oracle_replacement.ARMS` |
| a place phase parks a sentence in | `walk.places` |
| a node phase's types allow and no record of its shows | `shapes.SHAPES` |
| a fact phase's types have no place for | `slots.SLOTS`, with its heading on `docs/plans/phase-upstream-issues/our-own-slots.md` |
| a part phase dropped, or a wrong form, in one field (or the few fields of ONE form) of a sentence it typed itself | a line of `assembly.WRITES_OVER` (end of section 5), beside the arm that reads the sentence |
| a rule that is no arm of the above | the `RULES` of its file, joined in `oracle.RULES` |

A new FILE there needs no note. Look first whether one that stands can hold it (steps 1 and 2 of the guide `new-method`), and
say in your hand-back what you found.

## 4. Look before you write

`grep -n '^def \|^[A-Z_]* = ' src/mtg_utils/_card_ir/oracle/oracle_target.py` lists a file's pieces in a line each. The ones most
often written a second time:

- `oracle_nom.say` (parts with one space between), `oracle_nom.one_of` (a closed table, longest first), `oracle_nom.separated`
  (several with "and" or commas between), `oracle_nom.map_opt` (a value, or no reading), `oracle_nom.whole` (every word read).
- `imperative._said_of`: a verb of a player, named or not, first or third person. A new player's verb is a ROW in
  `imperative._BY_A_PLAYER`, not a function.
- `body.on`: an instruction on an object; it carries the number of targets to the body.

## 5. The steps

1. **Does phase read it?** Look at the newest phase source for the sentence's words, and at its record for a card that prints it.
   What the newest phase reads needs no rule: the pin moves first (decision 240). Then let our grammar read what phase reads:
   ```
   python3 $WORK/tools/box/oracle_run.py --tree <your tree> --echo --only <EFFECT>
   ```
   `--echo` prints every sentence both read, and where they differ. A new arm is right when it writes what phase writes where phase
   reads. Do this BEFORE you point the arm at a parked sentence, and explain every difference. XMage's reading of a sentence, beside ours: `uv run xmage-kit examples <piece>`.
2. **Write the test first**: the cards it must read, the near sentences it must refuse (section 6).
3. **Write the arm** from the pieces of section 3.
4. **Try sentences of your own**, the ones a next set could print:
   ```
   python3 $WORK/tools/box/oracle_run.py --tree <your tree> --sentence "<words>" [--trigger SelfRef|Creature|Player]
   ```
5. **Run the pool**, about half a minute, and keep the list:
   ```
   python3 $WORK/tools/box/oracle_run.py --tree <your tree> --out <your folder>/changed.tsv
   ```
   It gives each card that changes: the printed sentence, what stood there, what is written, whether every tree loads.
6. **Read by hand** every changed card against its own words, not against what you meant: who acts, on whom, how many, how long,
   when, "may", "another", "nontoken", "each". Over 150 cards: all that are played in limited and 60 others by lot. One wrong card
   narrows the rule and the pool is run again. A card whose trees do not load is lost whole: it keeps no signal and no number.
7. **A shape no record of phase's shows** goes into `shapes.SHAPES`: the node as it stands, the type of phase's that allows it with its
   file, one card that needs it. Where neither the pinned types nor the newest allow it, it is a slot of ours and goes into
   `slots.SLOTS`: one whole example for EVERY field it is written under, and how phase's records are searched for it. Then `uv run --offline build-card-ir-substrate`, with the cache
   your order names. A shape no card needs any more fails `test_a_shape_is_what_its_card_needs`.
8. **The line for phase**, in your notes: the file and the function it would go into, the type it writes, the sentence pattern. If
   you cannot write that line, the rule is not yet in phase's form.

**Where phase parked nothing: the table `assembly.WRITES_OVER`.** The arm reads the sentence; a LINE of the table lets it write over
phase's own node (rule 9). Nothing else may: no write of your own, in no file.

The same table reaches four places; in each the WHOLE text is read, and the node is found by where it stands:
- an instruction's sentence, and one step deeper a mode's, a Saga chapter's, an "Otherwise", a quoted ability's (`walk.places`);
- a static ability's line or a replacement's, its node named "static_abilities" or "replacements" (`oracle_dispatch.beside_lines`);
- a trigger's event, its node named "trigger" (`oracle_dispatch.beside_events`): the head alone, the body stays.

**Where phase parked a whole line, or an event.** No table, an arm is all: `oracle_dispatch.type_parked_lines` puts a whole line's nodes
in phase's place, `oracle_dispatch.type_the_events` an event's fields, where the body behind it is what its own words say.

- A line (`assembly.WriteOver`) has five parts, in this order: words in small letters, one of which the sentence prints (a few that
  stand together in a bracket of their own); phase's node, by its type or by where it stands (the two words bound above the table: an
  instruction's own fields, the trigger's); its one field; the form that belongs there; the wrong forms phase has in its place. One
  written out:
  ```
  WriteOver(("enchanted",), "Typed", "properties", "HasAttachment", ("EnchantedBy",))
  ```
  The node is the DEEPEST one that differs, here the filter. The same line with "Destroy" and "target" looks right and never writes.
- No wrong form named: the rule ADDS a part phase dropped, and leaves a field that holds anything else. Wrong forms named: it
  REPLACES a value that IS one of them. A form inside another (one half of an "And", a Class's level) is not it, and what the two
  forms share (a filter, a count, a player) must agree. `assembly.DROPPED` among the forms: both, for a pattern phase drops on one
  card and mistypes on another.
- A form that stands in SEVERAL fields is one line: `assembly.WriteOver.beside` names the other fields, `assembly.MOVED` one that another now says. All of them
  differ and nothing else does, or nothing is written.
- EMPTY IS NOT DROPPED. Before a line adds, count how often phase fills the field in that node: Earthbender Ascension's
  "GenericEffect" has no target beside "affected: ParentTarget". 238 nodes of v0.148.0 stand so and 587 hold "ParentTarget" in that
  very place: phase says it both ways, and an empty field there is no fault.
- Above the line, a comment with the cards it changes standing alone, and the day: "7 cards of the pool (2026-12-24)". Count them by
  the pool run, the rule "write_over_phase" alone, every card read. `test_a_line_of_the_table_is_a_pattern` asks the card snapshot,
  not the pool: the cards must stand in it (`build-card-snapshot` first).
- UNDER THREE CARDS, or with other fields beside it, a line stands on its words and on phase's own records, and the same test holds it to that
  (its list "OF_FEW"). It writes only over what phase writes for want of a better ("you", the event's object, one). Its words taken off, it
  changes no other card. Every card with its wrong form is named as right or misread. Two other cards show its form, and come back
  when they are spoiled. A line that breaks one of these is not written; its words are never fitted to the card.
- NOT COMPARED, so read it yourself on every card a line changes: when a target is chosen ("target_choice_timing"), the trigger's own
  condition, limit and "you may", a condition on the body of ANOTHER sentence.
- "differs in more: <fields>" in the pool run: our reading and phase's differ in more than the line names, and nothing was written.
  One of the two is wrong, or the field holds what the sentence does not say (a Class's level, an event's own condition). Read the
  card and name it in the hand-back: a listed card is a finding.

What this door CANNOT do. Such a row stays the ledger row it is, and you name it; nobody writes a write of their own for it:
- a trigger's "unless ... pays", a delayed trigger's instructions, an ability without its words (cycling, unearth): no way in;
- a line phase has FEWER nodes for than it prints: both are compared, and nothing is written, for no rule adds a node beside phase's;
- a line phase kept a part of, or that the card prints twice: whose node it is cannot be told;
- take a part OUT that no other field now says, add a whole instruction, or mend two faults that are no one form: "Equipped
  creatures you control" (Resistance Reunited) lacks the property and the player, and is listed;
- a value that is no form's name: true or false, a number, a least and a most;
- a LATER sentence of a line where phase opens more or fewer sentences than are printed (only the first is looked at there), a
  sentence of which phase parked a part, a sentence that has the faults of two lines of the table.

## 6. The tests

One test file a rule file, beside `tests/mtg-utils/test_oracle_assembly.py`. Real cards come from `mtg_utils.testkit`.

- **Two real cards an arm at least**, checked for what the card says (who, how many, which condition), not only that something was
  read.
- **Three near sentences it must refuse at least**, one word away from the pattern. The ones that found faults so far: "unless" for
  "if", "except" and "not" before the turn, a duration missing or added, another player, "another" and "an additional", a kind of
  counter nobody prints, two joined by "or", "next turn", a second sentence, the pattern inside quotes, "it" where two things were
  named. Take the list in `test_an_instruction_with_a_word_left_is_refused` as a start.
- **A refusal must be refused for its own reason.** Beside each, a sentence that differs in that one word and IS read. WHY: a
  sentence refused for a missing comma proves nothing about "unless".
- **A slot of ours** (`tests/mtg-utils/test_oracle_slots.py`), where often one card prints the pattern: the phrase that says the fact, four words at
  most; the witness's sentence with that phrase exchanged for the nearest form's, which phase or our grammar must read, or the line
  stays open; the phrase put into three real sentences phase reads, which gives phase's own node with that one part changed; the
  witness by the public entry, and every other card of the slot loading; three real sentences to refuse, and the nearest form's own
  sentence, which still gives that form.
- **An echo row** in `test_a_plain_sentence_is_written_as_phase_writes_it` for a new instruction: a card phase reads itself.
- **The changed cards** join `CHANGED` in `tests/mtg-utils/test_oracle_assembly.py`, so that every tree of theirs is built.
- **A `retirement_canary`** on a card phase parks or misreads today, as `test_parked_sentence_canary`: it fails when phase reads
  the sentence itself, and then the arm's note to phase is closed and the arm looked at again.

```
T=$(mktemp -d); HOME=$T MTG_SKILLS_CACHE_DIR=$T/cache UV_CACHE_DIR=<the real uv cache> uv run --offline pytest ../tests/mtg-utils/ -q -k "oracle or words_said_otherwise"
```

## 7. What a builder does not touch

`mtg-utils/src/mtg_utils/data/open_lines.json` (lines known to be read wrongly), with the digest pinned in its module: only the
coordinator edits it. WHY: every rule retires rows there, and several builders on one list spoil each other's work. Name in your
notes the rows your rule retires; the merge takes them out. The list may only shrink, and it never says what a card does: a line on it
reads nothing. The card snapshot is never edited by hand: `build-card-snapshot` writes it.

## 8. Before you hand back

Answer each in your notes. A wrong answer is mended first, not reported.

1. Did I write a piece that stands in the package already, or that belongs in another file's one home?
2. Would this read the same sentence with another number, kind, player and zone? Which three cards show it?
3. Did I widen a general piece, or write a case for one card?
4. Which sentence, one word away, does it refuse, and which test says so?
5. Did I read EVERY changed card against its printed words, and does every tree of each load?
6. Does `--echo` agree with phase wherever phase reads the sentence, and can I explain each difference?
7. Is there anything in the output that the card does not say, or anything it says that the output leaves out?
8. Could phase take this as it stands: the file, the type, the line for it?
9. Which rows of the two work lists does it retire?
