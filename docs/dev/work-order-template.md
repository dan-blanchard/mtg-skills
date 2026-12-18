# Work order: <slice name> (<one line of what it numbers or changes>)

Planner's work order, <date>, from main `<commit>`. For a mechanical builder (Sonnet): every
step is a command or a transcription; no reading decision is left to you. Where a step says
STOP, stop and report. Before you start, the coordinator decides the ODD OFFERS in section 8;
the code below builds the RECOMMENDED reading of each. If an offer is decided the other way,
the coordinator gives you the changed lines; do not work them out yourself.

Folders: name the plan's folder, the outputs folder and the tools. Your WORKTREE, BRANCH,
BASELINE and OUTPUTS come from your launch message. The first line of your launch prompt reads
`SLICE: <name>  ROLE: build`. Read [`rules.md`](rules.md) once; this order overrides it where
they differ.

Everything here was checked before you got it: say what was applied to a scratch copy of the
base (never a worktree), which hand values equal the code to how many places, which suites
pass there, that lint, format and types pass, that every mutation FAILS a test, and what did
not move. So a difference you meet means your base moved: STOP.

---

## 1. Scope

- **Sized:** the links the number counts, as a predicate on their facts.
- **Unsized, 0 with a word:** each word, with the played cards it covers and their share of
  nonland play weight.
- **Expected coverage:** how many played cards gain a part, their share of play weight, and
  the most the coverage headline can rise.
- **What does not move:** the families, lanes, rows and need pages that read nothing here.

## 2. The formulas

Notation, the unit, and the formula in symbols, then a table: each input, what it is, the
function that reads it, its file and key, its status on limited and on Brawl and Commander
(measured, carried, stated). The status of a sized part and its inputs. No new number is typed.

## 3. The edits

The whole change is one diff (its path and sha256, `git apply --check` clean on the base):
transcribe it by applying it. A table: file, change. No card name, no clause text, no numeric
literal but 0 and 1 in the code. Whether CLAUDE.md changes (only for a new module, public
entry or unit).

## 4. The tests

The hand values and the script that made them. A table: test, card (boards), hand value, its
largest term, the neighbouring wrong readings the range excludes, the mutation that fails it.
The range each test asserts. Every card already in the snapshot, or the `build-card-snapshot`
run.

## 5. The checks, in order

Numbered commands from `mtg-utils/` of the worktree: the base commit and the diff apply; the
inputs script and what it prints; the pinned digest; the targeted tests; lint, format, types;
the commits (each with its message); the census against the plan's; the mutations (each block
needs a `FAILED:` line and no `SURVIVED`); `df -h /System/Volumes/Data`; the whole suites; the
quick comparison and its expected lines; the standing checks; the coverage; list your shells.

## 6. Stop conditions (stop, report the command and its output; decide nothing)

Each: a step whose result differs from what is printed above, a moved base, a hand value
outside its range, a link lacking a fact the formula reads, a census count that differs, a
surviving mutation, a quick verdict naming a moved value, a suite failing outside the files
of this order, disk under 8 GB free.

## 7. Docs

The amendment: a NEW file `docs/adr/0070/YYYY-MM-DD-<title>.md`, its headings and the fact
each states (the opening paragraph, the owner's decisions it builds on, the unit, the formula,
the rules table from `rules-lookup`, the shared reads extended, the registry and the coverage
words, the census, the hand examples, `BEFORE ANYTHING READS THIS NUMBER` as numbered lines,
the odd offers as decided, what is left out). The backlog entries to change. The ADR index
line's title (the merger adds it). CLAUDE.md: no change, or what.

## 8. Odd offers (decided BEFORE the builder starts; the code builds each recommendation)

Numbered; each with the cards it touches and their weight, (a) RECOMMENDED, (b) the other
reading with what it changes.

## Appendix: the plan's files

Each file of the plan's folder in one line: the scripts, the diff, the dry-run inputs, the
checks' outputs, the rules text.
