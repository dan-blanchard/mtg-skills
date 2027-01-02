# `slice-kit`: the everyday tools of a slice

A developer command (ADR-0074) beside [`proof-kit`](proof-kit.md), which stays the merge proof
and nothing else. It holds what builders, reviewers and the coordinator used to run from
scripts outside the repo, now tested here. It reads private data, writes only under its own
work root, and never runs in CI on real data. Run it from `mtg-utils/` as
`uv run slice-kit <subcommand>`. The process it serves is in [`dev/rules.md`](dev/rules.md),
its words in [`dev/glossary.md`](dev/glossary.md).

`<src>` below is a worktree directory (read in place) or a commit (a scratch copy by
`git archive`, removed after). Every probe of a tree's code runs the same way: the copy, an
empty HOME, the network closed, the real uv cache kept, and, for a probe that reads real
cards, the work root's own `cache/` with the card data linked in read only (`proof-kit`'s
`prepare`, refusals included). The index files beside that data (`*.pkl`) are hard linked
from the default root's cache where it holds them for the same data file, so a root of its
own takes a few MB of disk and not a quarter of a GB (`du` of that root alone says far more: it counts the
files it shares). Nothing is downloaded.

## Subcommands

- `init <name> --base <commit> --outputs <dir> [--proof]`: writes the slice's declaration
  skeleton, and with `--proof` a commented `proof.toml` beside it.
- `prove <proof.toml> --worktree W --out O`: a work order's proof and build in one command;
  see below.
- `card <src> "<name>" ... [--board limited|brawl|commander] [--family F]`: a card's text, its
  coverage class, every family's number as the value readout shows it, the abilities no
  number reads; with `--family`, that family's built links field by field.
- `sample <src> --word W | --family F [--n 8] [--seed N]`: played cards drawn by play weight
  from the newest finished baseline's coverage rows, each shown as `card` shows it.
- `values <src> [--played | --all] [--out FILE]`: every family's figures for the whole pool,
  one parquet row per figure, cached by the tree hash of `mtg-utils/src` under
  `<root>/values/` (a dirty worktree is refused). One row a key: a card read once a name
  (flavour names, faces) holds equal rows, kept once with the pool name's weight; two rows
  of one key that differ are refused by name (`duck/one_row.py`, which `census` and
  `pre-review` read through too, so an older cached file works).
  The table's name carries the pool's digest (names and weights). `--limited FILE` (or
  `$MTG_SKILLS_LIMITED_POOL`; JSON lines of `name`, `play_weight`), taken by `values`,
  `census` and `pre-review`'s census, adds limited's own cards (in the played pool under
  neither name nor front face; play weight 0) and a column `limited_weight`, which
  `census` prints beside the played weight. `census --dumps` does not read it.
- `census <A> <B> [--family F] [--board B] [--played|--all]`: what moved between two trees (or
  values parquets): per family and board, cells compared and differing, cards, median and
  largest change, gained / lost / status / word changes; `--family` adds the top movers and a
  seeded random 10. `census --dumps <A> <B>` does it over two proof-kit dumps, from the
  `family_values` table of a dump of the kit from 2026-12-17 (and the five-family `cells`). It exits 2 when a side cannot be built or the census fails.
- `mutate <src> (--patch F.diff | --sed EXPR --file PATH) --tests "..."`: applies a change in
  a scratch copy (the source, the tests, `docs/`, `AGENTS.md`, `CLAUDE.md` and `.claude/`) and runs the tests: FAILED tests, or `SURVIVED`. `--file` is relative to the
  repo root; an absolute path, a `..` or a path resolving outside the scratch copy is refused
  (exit 2), and only the scratch copy is ever changed.
- `pre-review <head> <base> --slice slice.toml`: the mechanical pre-review; see below.
- `repin <worktree> --marker "..."`: rewrites failing tests' expected values from the code's
  real values, keeping each test's form; lists what it cannot; names a test or a row marked
  `xfail` and leaves its value alone (today's reading there is a known fault); `--dry-run`, `--rounds N`. It
  runs the WORKTREE's own code (`<worktree>/mtg-utils/src` first on the path), never that of
  the checkout the kit runs from. It also reads `assert helper(actual, expected)` when the
  helper is a module-level pure comparison of its two arguments (a range built around one of them,
  `pytest.approx`), or a helper that applies one such to each pair of a
  tuple (`all(h(v, e) for v, e in zip(...))`): the capture plugin re-evaluates the call's
  arguments in the failing frame (the test file is never edited to capture) and rewrites the
  EXPECTED side (which of the two arguments that is, first or second, is read from the helper's
  body: the one its range is built around or `approx` is given; where the body does not say,
  as in `abs(a - b) < tol`, the test is LISTED; an actual that is an inline literal is never
  rewritten), keeping the literal's decimals (more only if the helper's range then
  rejects the actual): a literal in a parametrize row (a scalar, an element of a tuple by
  the subscript the call used, `hand[0]` or `hand[board]`, or, for a tuple helper, each
  failing element), or one parameter under a constant factor (`3 * p`, `p / 2`: the
  parameter is set to actual / factor, and every other assert of the same helper on the same
  literal must still accept its actual or the test is LISTED). A literal that also feeds a
  passing case is LISTED, never split, and so is a value in a module-level parametrize list that
  another test function also reads ("parametrize list shared with another test"); an expression of anything else, or an impure helper,
  is LISTED as before. A plain assert `E * a < x < E * b` (the same E both sides: a literal,
  which is rewritten at both places, a parameter, or the element of a `for ... in zip(...)`
  over a parameter's tuple) is rewritten the same way. A parametrized literal that a SECOND assert of
  the same test also reads is rewritten only when that assert was checked in the same round (a
  call of the same helper whose actual evaluated); when the test stopped at the first failure so
  the second could not be evaluated, or it is another form (`== pytest.approx(unit)`), the row is
  LISTED, "another assert on this value was not checked". `--rounds N` does not change that: a round
  decides each row on what it evaluated, so only a sibling reached in the same round counts (a
  value behind a failure on ANOTHER literal is reached in the next round, after that one is rewritten).
- `merge <gated-head> <outputs-dir> <branch> --review <verdict.json> [--review ...] [--remove <old baseline> ...] [--main <checkout>]`:
  the guarded merge, the ONLY way to main (nobody types `git push`). It takes as long as GitHub's checks
  do, up to 45 minutes: run it in the background. It asks the following in this order, and REFUSES
  (exit 2, one line, main as it was) at the first that is not so:
  1. THE GATE: `<outputs-dir>/gate-<gated-head>.json` exists, its own `head` is that commit, and it says the
     merge gate passed (`ok` true, `exit` 0, no `failed_step`). A slice that changes no program (`mtg-utils/src`,
     every `pyproject.toml` and `uv.lock` as on main) and has no such file needs none, and `proof-kit land` is left out.
  2. THE BRANCH: main's checkout is on `main` and clean, and holds no commit that origin's main lacks (one made there
     by hand is named; a main that is only behind comes up by itself); `<branch>` (read to one sha at the start, which every
     check and the merge use) contains the gated head and differs from it only in `AGENTS.md`, `CLAUDE.md` and in
     `*.md` files under `docs/` (the scoring step runs `docs/plans/precon-audit/*.py`; a rename counts as a
     delete and an add); main and origin's main fast-forward to it. The kit that merges is main's own: run
     it from main's checkout, not from the slice's.
  3. THE GUARDS: `dev-guards selftest` passes and the hooks are on in main's checkout.
  4. THE REVIEW: every `--review` (one is needed) is a verdict file that says `MERGE`, that the guards saw a
     `slice-reviewer` hand back, on the gated head, or on a commit before the tip that differs from it only in
     `*.md` files under `docs/`, `AGENTS.md`, `CLAUDE.md` and `tests/fixtures/card_snapshot.json`. No other
     reviewer's last word on any commit from the gated head, or from a reviewed one before it, to the tip, seen by the
     guards or lying in `<outputs-dir>`, is anything but `MERGE` or `STANDS`. A `SEND BACK` or `MEND FIRST` ends where
     one of the `--review` files says `MERGE` on a later commit that holds it and changed something since, handed back
     after it.
  5. THE FILES: main's own `dev-guards check` finds nothing in the tip, the list of old files and the three tables of
     cards said otherwise did not grow, what the tip changes of the guards, the agents' pages, the skills and GitHub's
     jobs is printed, and each method note new in the tip is `measured`, or was allowed by a method checker on its text as it
     stands ([`dev/methods/README.md`](dev/methods/README.md)). Each new note is printed, a line each.
  6. GITHUB: the tip is pushed to `candidate/<the outputs folder's name>` and the check runs of that very commit
     are asked for every 30 seconds. Every job must be green, and the two required ones (`test`, which stands for lint and every
     part of the tests, and `deck-forge-dist`) must have run. A
     red job is named with its address; so is a job still running when the time is up. Of two runs of one job
     that this push started, one red is red. A red run of an earlier push of the same commit (a flaky
     test, a merge cut short) is waited past, never counted green: the same command again is how to retry.

  Then main moves, each step's last line printed: `git merge --ff-only`, `git push origin main` (never forced), the
  candidate branch deleted, `uv sync`, `proof-kit land <head> <outputs-dir> --remove ...`, and each command of `after_merge` in the guards'
  `config.json` ([`dev/guards.md`](dev/guards.md)): the clean-up after a merge, ten minutes at most each. The candidate branch is
  deleted however the command ends; one left by a killed run goes at the next. No other branch is ever deleted. A
  step that fails after the merge began (the push, `sync`, `land`, a clean-up) exits 1 naming the step and the state main is left in
  (merged locally and not pushed: mend the cause and run the same command again; or merged and pushed with `land` to run by
  hand). One merge runs at a time. Exit codes: 0 done, 1 a step failed once the merge began (main is unchanged only if the
  merge step itself failed, and the message says so), 2 refused. `--main` defaults to the repository's primary checkout.
- `tune-diff <A> <B> <deck.json>`: the tuner's swaps on one deck at two commits, by the
  scoring kit's machinery (its lock, its private cache); about five minutes; never run in a test.
- `rebase <worktree> [pattern] [--slice slice.toml]`: replays a slice on main, keeping both sides
  of a conflict in `docs/plans/backlog.md` and stopping on any other; then the neighbouring tests,
  lint, format and types. With `--slice`, then `census <main> <worktree> --played`, written beside
  the declaration as `census-rebased.txt` (the one a merge cites) and printed, and the
  declaration's `base` set to main's tip. `keep-both <file>` resolves a file's conflict blocks the same way.
- `tokens <tasks dir> --slice NAME | --match RE [--log table.tsv] [--declaration slice.toml]`:
  per agent, turns, largest context and token-reads; `--log` appends a row an agent; with the
  declaration, a line a role against its budget (`review 12.4M of 15M`, `plan 38.2M of 35M:
  OVER`). The slice and role come from the FIRST LINE of an agent's launch prompt,
  `SLICE: <name>  ROLE: plan|build|review|fix|tool`; an agent without it is matched by `--match`.
- `merge-text <gate json> <slice.toml> [--note T]`: PRINTS the amendment's `### Merged` section (the
  merge gate's verdict lines, CI's counts, the coverage move) and the ADR index line. With
  `--write --worktree W` it appends the section to the declared amendment as `## Merged (<date>)`
  (refused if the file holds a `## Merged` heading) and inserts the index line after the ADR's
  last `- YYYY-MM-DD: [` line (refused if already there); it commits nothing. `--note` adds a bullet.
- `wait (--pid P | --file F [--contains T] | --gone F) [--timeout 540] [--every 10]`: waits for
  a pid to end, a file to appear (its tail holding T), or a path to go; one line, exit 0 done,
  4 timeout, 2 bad arguments. No work root, no name matching.
- `measure template OUT.py | twice SCRIPT --sets A,B | compare OLD NEW | lint-sql SCRIPT`: the
  scaffold a replay-data measurement starts from. `template` copies the runnable skeleton
  (the plain kill's rate by set, a test of the scaffold); `twice` runs a script twice and
  compares every output, with the interpreter you give by `--python PATH` or
  `$MTG_SKILLS_MEASURE_PYTHON` and any extra script arguments by a repeatable `--script-arg=--part=a` (a value is split like shell words), so each `--part` of a script is checked by one command (refused with a one-line message when neither is set; the kit's
  own Python has no duckdb, and `uv run <script>` would build and cache one environment per
  script name, so name one shared environment, for example
  `~/mtg/tuner-work/cause-graph/tools/pyenv/.venv/bin/python` on the owner's machine); `compare` diffs two result JSONs; `lint-sql` (by pattern, not by type) also flags arithmetic on a line with a narrow integer (`Int8`/`Int16`/`UInt8`/`UInt16`, `TINYINT`/`SMALLINT`: it overflows before a later widening cast) and any narrow cast as a LOOK; it points at picks that need
  a total order and at float sums. A measurement script outside the repo imports the scaffold
  from the checkout it runs with:
  `PYTHONPATH=<checkout>/mtg-utils/src <shared python> my_measurement.py ...` and
  `from mtg_utils._slice_kit.measure import scaffold as sc`.

## The roots (nothing private is typed in)

| what | option | variable |
|---|---|---|
| the work root: values caches, scratch copies, pre-review outputs, the private cache | `--root` | `$MTG_SKILLS_SLICE_KIT_DIR`, else `~/mtg-skills-work/slice-kit` |
| the played pool (parquet or CSV with `name`, `play_weight`) | `--pool` | `$MTG_SKILLS_PLAYED_POOL` |
| limited's own pool (JSON lines), optional | `--limited` | `$MTG_SKILLS_LIMITED_POOL` |
| the replay fact tables | | `$MTG_SKILLS_REPLAY_FACTS` |
| the folder holding the module that opens them (`replay_tidy.py`) | | `$MTG_SKILLS_REPLAY_TIDY` |
| the scoring root, for `tune-diff` | `--scoring-root` | `$MTG_SKILLS_PRECON_SCORE_DIR` |

The work root alone has a default, `~/mtg-skills-work/slice-kit`: one for every builder and
reviewer, so a values table, the card cache and its indexes are made once. Give a root of
your own only for a reason. It is refused inside any git worktree, or when
it is, lies in or holds the real card cache (the proof kit's refusal, by device and inode). A
missing path is one line naming the variable. The proof kit's baselines (`sample`'s coverage
rows, `census --dumps`) come from its own root, as `proof-kit` takes it.

## The declaration

`slice.toml`, one a slice, kept OUTSIDE the repo in the slice's outputs folder; `init` writes
it commented. Keys: `name`; `base` (a commit); `moves` (the families, or `family/board`, the
slice declares it moves, by the census's own names, checked at load against the kit's registry plus the head's (`pre-review` reads its head; `merge-text --head W`, or `--worktree` with `--write`: the head's `families.py` is read in a subprocess, never imported into the kit; a family only the head has is refused without one), `leave` read as `removal`; empty means none); `scored` (a scoring run is needed); `amendment`
(its file under `docs/adr/0070/`) and `adr_title` (its line in the ADR's index); `[budgets]`
(millions of token-reads: plan 35, build 8, review 15, fix 8, tool 5).

## `prove`: a work order's proof and build

    slice-kit prove <proof.toml> --worktree W --out O [--baseline FOLDER]
        [--commit BRANCH --trailer FILE] [--from STEP | --only STEP,...] [--coverage-pool P]

`proof.toml` lies outside the repo beside `slice.toml`. It names `slice`, `diff`, `sha256`,
`message`, `force_add`, `targeted`, `standing_script`, `standing_base`, a `[[mutation]]` table
each (`id`, `file`, `sed`, `fails`: how many tests fail; `among`: a text one of them holds, or a list of such texts; `tests`, else
the targeted ones) and `[expect]` (`mtg_utils` and `deck_forge`: pytest's count without its
time; `quick`: regular expressions, each matching a line of the quick verdict;
`census_families`; `census_names`, optional: a file of the only cards that may move;
`classes_changed`). Paths are relative to the file; test paths to the repo root.

The steps, in order, by number or name: 1 `base` (MUST: W clean, at the declaration's base,
not the main checkout, BRANCH absent or at the base), 2 `apply` (MUST: sha256, `git apply`),
3 `checks` (MUST: ruff, format, ty), 4 `targeted` (MUST), 5 `commit` (MUST), 6 `mutations`,
7 `suites` (mtg-utils under the machine's `suite.lock`, then deck-forge), 8 `quick` (the
slice's own `proof-kit`; the dump is deleted), 9 `census` (the played pool), 10 `standing`
(equal but for the commit's name), 11 `coverage` (rows for W alone, no whole dump), 12
`pre-review`. A MUST that fails stops the run; any other step that differs is recorded and
the run goes on. `--from` and `--only` choose steps; `base`, `apply` and `commit` always run.
Steps 8 and 11 need `--baseline`.

Without `--commit` the commit is made on a detached HEAD and W is put back at the base,
detached and clean, whatever happened. With it the commit stays on BRANCH with the trailer,
and when every step ran and nothing differs, the amendment's `<CENSUS>` line becomes the
census's table in a second commit. A `--commit` run cannot be resumed on its own commit
(remove the branch and put W back first).

`O` gets `<nn>-<step>.txt` whole, `proof.json`, `page.txt` (also printed: at most 30 lines),
`pid` and `DONE` (for `slice-kit wait --file O/DONE`). Exit 0 all as expected, 3 something
differs, 1 a MUST failed, 2 refused (nothing done). It never pushes or merges.

## The hard findings

`pre-review` ends with exit 0 (2 when a check of it could not run or broke, or when refused: with no played pool, `--pool` / `$MTG_SKILLS_PLAYED_POOL`, it does not start), or with exit 3 and a first line `SEND BACK: ...` on:

- (a) a new or changed test that still passes on the base's code. Changed means its parsed
  code differs (`ast.dump` of the function and of the module-level names it reads; comments,
  docstrings and marker comments ignored). The copy holds the head's `docs/`, `AGENTS.md`,
  `CLAUDE.md` and `.claude/`, so a test that reads a page fails there for its words. A test with `# invariant:` on or above its `def` is
  exempt and listed apart. An import ERROR on the base proves nothing and is listed apart.
- (b) a family or board moving in the census (head against base, played pool) that the
  declaration's `moves` does not name.
- (c) a changed file under `mtg_utils/data/` whose sha256 no test pins.
- (d) the slice reads files git does not track: files in the head WORKTREE that are
  untracked or ignored and sit DIRECTLY in a directory the diff touches (not below it), or are named by a path
  string in an added line (a test's `Path("...")`, a `SHA256SUMS` line), build artefacts
  aside (`__pycache__`, `.venv`, `*.egg-info`, `.ruff_cache`, `.pytest_cache`,
  `node_modules`, and files ending `.lock`, `.pkl`, `.pyc`). A file in a touched directory that
  is older than the base commit and that no added line names is a `LOOK` pointer (a leftover),
  not a hard finding; one an added line names is hard whatever its age. The repo ignores `*.json` and `.claude/`, so a test can pass on the
  builder's disk and fail in a clean checkout. A head given as a commit has no disk: the
  section says `NOT CHECKED`.
- (e) a type error on the head: `uvx --offline ty check src/`, as CI runs it.
- (f) where a `.py` file of the package or of the tests changed: a failing test of those that
  read the WHOLE source (their body, or a helper of their file that they call, looks through
  `*.py`). A comment can turn one red though the slice never touched the test. They are found
  by what they do, on every run; no list names them.
- (g) a page that says what is not there: `test_guides_are_true.py`, `test_dev_map.py` and
  `test_skills_are_true.py`, on every slice, one of documents alone too: a guide goes wrong by
  its own change, or by a module that moved under it.
- (h) a function, a class or a constant bound twice in one module or class of the package or the
  tests: two joined slices that each brought a helper of one name meet no conflict, ruff is
  silent where the first is used in between, and the second replaces the first. An overload, a
  setter, a registration, the arms of an `if` and a constant made from itself are none.
- (i) a lint or format finding on the head: `ruff check` and `ruff format --check` over `src/`
  and `../tests/`, as CI runs them.
- (j) where the slice touches `_card_ir/` or the list itself: a card our own parser changes that no
  rule's row of `docs/plans/phase-upstream-issues/our-parser-rules.tsv` names. The parser runs over every card record of the card data at hand (about a
  minute, one worker), where the repo's test sees the committed snapshot alone. A head that takes away
  the list its base has is sent back. Where neither has it,
  nothing is asked: the report and its NOT CHECKED line say so, and the exit code is as it
  would be.
- (k) a red test in a test file the slice changed (`tests/mtg-utils/test_*.py`), run whole on the
  head's own code: (a) asks them of the base's code alone. It is named with its first line. A test
  (f) already tells of is told there.

A census table (b) that is not cached takes about five minutes to build: a line says so before
it starts and names the `values` command that builds it beforehand.

(e) to (k) run on a checkout of the head in scratch, four processes at a time beside (a)'s, before
the census: about a minute.

A type error, a whole-source test, a page test or a changed test that is red on the head is asked of the base too
(its own tests on its own code, in a checkout of it). A type error the base has too, and a test
that is red there and SAYS THE SAME there, is told as "red on the base as well: <name>", a LOOK:
it does not send the slice back. A test says the same where its `E` lines (asked with `-vv`) and
the lines of its own file that raised them are the same on both, the checkout's folder and line
numbers aside. Where they differ it is the
head's, hard: "red on the base too, but it says something else there".

Everything else (tuner-read code changed, house-rule greps on added lines, docs) is a LOOK
pointer the reviewer reads first. A check that could not run (no pool, no card data) says
`NOT CHECKED` in the header; it is never a pass.

Section 15, where a slice touches `_card_ir/` or the phase pin: what it newly reads otherwise than
the XMage engine does (`xmage-kit compare <base> <head>`, [`xmage-kit.md`](xmage-kit.md)). Always a
LOOK, never hard, for XMage is wrong about as often as we are; without XMage's text it is
`NOT CHECKED`. It takes about fifteen seconds.

## What it never does

No network and no download. No CI run on real data (nothing here runs in CI but its tests).
It does not run `proof-kit baseline`, `adopt`, `land`, `gate` or `cleanup`, the tuner, or a
signals index. `merge-text` writes only with `--write`, and never commits; `mutate` and the probes change no
worktree, and scratch is removed. The proof kit does not import it and its hash does not
stamp its files.
