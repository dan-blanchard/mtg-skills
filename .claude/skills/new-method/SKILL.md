---
name: new-method
description: The checks before anything new is added to this repo's own code and data - a parser file, a hand-made table, a status, a word, a new way of saying what a card does. Read it before writing or judging a method note. For developers of the repo, never for building decks.
metadata:
  internal: true
---

# Before anything new

Most new things turned out to be old things under another name, or things the owner had already said no to. So a new thing is
looked for first, then asked for, then built. Adapted, in our own words, from the phase-rs project's guide for a new engine form
(MIT or Apache-2.0).

Commands run from the repo's root. Outside the repo, on the working machine, they read two copies of phase's source, the digest
of rulings and the coordinator's memory folder; without those, say that steps 1.5 and 4 were not done, and by whom they are.

## What needs what

| the new thing | what it needs |
|---|---|
| a file under `mtg-utils/src/mtg_utils/_card_ir/`; a table made by hand under `mtg-utils/src/mtg_utils/data/` | steps 1 to 4, a method note, a verdict; until then the commit is refused |
| a new way of saying what a card does, wherever it stands (a table, a python dict, a field, a mark on a node) | the same |
| a table a script wrote from counts | a note of the kind `measured` that names the script and the output; no verdict; step 3 (c) holds |
| a status, a word of the glossary, a field, a key of a table | steps 1 to 3, what they found in two lines of the hand-back; a note only where step 3 refuses it or step 4 leaves a doubt |
| a table that says by hand what a card does, in other words or in phase's form (three stood here until 2026-12-23, and `mtg-utils/src/mtg_utils/_guards/files.py` names them; the owner had such tables taken out three times) | nothing lets it in, a note neither: those three are refused at the commit, the hand-back and the merge, a new one is refused by the method checker. A card phase reads wrongly is read by a rule of our parser |
| an arm or a production in a file that stands, a row more in a table that stands | no note: the guide `parser-rules`, or the file's own rules |

If you cannot say which row it is, take the first.

## Step 1. Do we have it already?

Write down three words for the thing first: ours, phase's, and the one a player would use. Then run ALL SIX, for each word. One
search that finds nothing proves nothing: the thing usually stands there under another word.

```
PHASE=$(ls -dt ~/mtg/tuner-work/engines/phase-main-* | head -1)   # the newest, but three of its crates alone
WHOLE=~/mtg/tuner-work/engines/phase                              # every crate, of an older version: git -C $WHOLE describe --tags
# 1. by its name, in the code
git grep -niE '<word>|<word>' -- mtg-utils/src/mtg_utils ':!*/generated/*' | cut -c1-160 | head -40
# 2. by its meaning, in our own pages
git grep -niE '<word>|<word>' -- docs/dev docs/architecture.md docs/adr AGENTS.md | cut -c1-200 | head -40
# 3. by its opposite, and by what turns a thing into its opposite
git grep -niE '<the opposite>' -- mtg-utils/src/mtg_utils | cut -c1-160 | head -20
git grep -nE 'denied|negated|"Not"|yours: bool' -- mtg-utils/src/mtg_utils/_card_ir ':!*/generated/*' | cut -c1-160 | head -20
# 4. as a parameter or a row of something we have: the nearest thing's own fields, and the keys of the data files
git grep -nE '^(def|class) .*<word>' -- mtg-utils/src/mtg_utils | head -40
git grep -liE '<word>' -- 'mtg-utils/src/mtg_utils/data/*.json'
# 5. in phase: its types and its parser as they are now, then every crate, and the form its records reach us in
grep -rniE '<word>' $PHASE/crates/phase-ast/src/types $PHASE/crates/engine/src/types $PHASE/crates/phase-parser/src/parser | cut -c1-200 | head -40
grep -rniE '<word>' --include='*.rs' $WHOLE/crates | cut -c1-200 | head -40
git grep -niE '<word>' -- mtg-utils/src/mtg_utils/_card_ir/mirror/generated | cut -c1-160 | head
# 6. tried before, and taken out or turned down
git log --all --oneline -i -E --grep='<word>' | head -20
git log --all --oneline --diff-filter=D --name-only -- '*<part of a file name>*' | head -20
git grep -niE '<word>' -- docs/plans/backlog.md | cut -c1-200 | head
```

OPEN what each search finds, the nearest thing above all, and read its signature and its docstring. Then say one of these:

- **We have it.** Name the file and the line. Stop: use it.
- **We have it under another name.** The same. Add your word to the glossary's entry if people will look for it.
- **It is a value of something we have.** Step 2.
- **It was there and was taken out.** Read the commit and the ruling that took it out. It comes back only if the reason is gone.
- **It is not there.** Say which searches ran and what the nearest thing lacks.

## Step 2. Should it be a value of a thing that stands?

It should, when any of these is so. WHY: the second of a kind costs nothing, the tenth has to be mended in ten places.

- Its name shares a root with one we have, and differs in WHOSE, HOW MANY, WHERE, WHEN or in a comparison. One reader with a
  parameter: `oracle_condition.Compare` holds the comparison as a value, and one class serves "at least", "at most" and "none".
- It is the opposite of one we have: a flag on that one, as `oracle_condition.YourTurn` has it.
- It says for one place what another says for its own: read once, written for each, as `oracle_condition.lower` does.
- It is a function beside like functions: a row in their table, as a new player's verb is in `imperative._BY_A_PLAYER`.
- It is a table whose rows are sentences with the same frame: that is a pattern, and a pattern is a rule of the parser.
- It is a second list of what a list already holds: one of the two reads the other.

It should NOT, when the two differ in what the rules make of them. Losing life and damage are two sections of the Comprehensive
Rules, and so are two things; look the sections up (`rules-lookup --rule <n>`). Nor is a unit ever a value: numbers in different
units stand apart and are not added.

## Step 3. What is refused outright

No note mends these, however rare the card and however good the reason.

- **(a) A card's words said otherwise**, in any form: other words for a sentence, a structure typed in for a card, a stand-in card,
  an entry "read this line as that one". In a data file, in python, in a test's helper, under any field name. Our parser reads the
  printed words by a rule, or the line stays unread (decision 238). The test is what the row SAYS: a row that says WHICH line is
  unread, and why, is no answer; a row that says WHAT the line does is one.
- **(b) A card-by-card table where a pattern would do.** Three cards with one sentence frame are a rule. One card alone is no
  reason for a table either: it waits, unread, with its word.
- **(c) A figure used for a kind it was not measured on**, or a default put where nothing was read. Such a card reads nothing, with a
  word that names what is missing (the owner's rule of 2026-12-16). The test is one question: which cards were counted? A card
  that is none of them does not read the figure.

The name is not looked at. A thing refused under one name is refused under the next.

## Step 4. Has the owner spoken on it?

```
D=~/mtg/tuner-work/cause-graph/drafts/rulings-digest.md
MEMORY=~/.claude/projects/-Users-danblanchard-repos-mtg-skills/memory
grep -nE '^## .*(DECISION|OWNER)' $D | grep -iE '<word>|<word>' | cut -c1-200     # his decisions, by their headings
grep -niE '<word>|<word>' $D | cut -c1-220 | tail -40                             # everywhere; then read the whole section
grep -rniE '<word>|<word>' $MEMORY --include='*.md' | cut -c1-260 | head -40      # what was written down of his wishes
```

- **Search in HIS words.** He speaks plainly and not in the repo's vocabulary: "card text", "parser", "guess", not "reworded clause".
- **Only his words are his.** A heading `DECISION n (the owner, ...)` and a passage in quotes with his name or "his words" are. A
  heading `G<n> (the coordinator's, ...)` is the coordinator's own call, and so is the reading a note gives of what he said. A
  coordinator's call never stands against his word: the two tables he had taken out rested on two such calls.
- **A later word of his overrides an earlier one.** Read to the end of the digest, which is in the order of time, and take the last.
  Quote number and date of both when they differ. (His rates for a cast trigger of 2026-12-02 gave way to decisions 103 to 106 of
  2026-12-20.)
- **His word covers a KIND of thing**, not only the thing he spoke of. What he said of a table of sentences holds for a table of
  structures. Ask what he wanted to be rid of, or to have, and whether this brings it or keeps it.
- **What he asked for is allowed**, as far as he asked for it. Say which part of the new thing goes past his words.

It GOES TO THE OWNER when, after this, one of two things is so: it goes against something he said, and the maker still thinks it
right; or nothing he said covers its kind. That it is large, clever or hard to judge is no reason: that is the checker's own work.
Refused outright (step 3) comes first: such a thing is not taken to him as a question.

## The note

`docs/dev/methods/<slug>.md`, half a page, from the template beside it. The repo is public: say what the owner decided in your own
words with the decision's number, never his sentence, and no card's text. Its head names the `files:` it stands for and its `kind:`
(`parser`, `table` or `measured`). Four parts:

1. **WHAT IT DOES.** What goes in, what comes out, who reads it. One thing it will be asked to do and must not.
2. **WHY NOTHING WE HAVE CAN DO IT.** The six searches, the words used, what each found; the nearest thing by file and line, and
   what it lacks. Search 5 names the folders of phase's source it read (`~/mtg/tuner-work/engines/phase` and the newest): the
   word "allowed" is not written on a note that read only folders without phase's parser under their crates.
3. **WHAT THE OWNER SAID ABOUT IT.** Decision numbers and dates, the latest last, each in a line of your own words. "Nothing found"
   with the words you searched for is an answer.
4. **HOW IT ENDS.** What takes it out again: a canary, a count that may only shrink, a slice that is named. "It stays" needs a
   reason.

## The three verdicts

The verdict is the method checker's alone; nobody writes it for them, and the maker of a note never judges it.

- **allowed**: nothing we have does it, it is no value of a thing we have, step 3 does not touch it, and his words cover it. The
  verdict holds for the files the note names and for what the note says they do.
- **refused**: one of the steps stops it. Say which step, the evidence by file and line or by decision number, and what to do
  instead: the thing to use, the thing to widen, or "it stays unread".
- **ask the owner**: step 4's two cases. Say the question in two plain sentences, with what he said before and the choices.

A note that leaves a search out is refused as unfinished, without judging the thing.
