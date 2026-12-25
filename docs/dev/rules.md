# Standing rules for the builder of a slice

Every builder's brief points here. Your launch message names your WORKTREE, your BRANCH,
the commit it starts from, the BASELINE for your one quick comparison, and your OUTPUTS
folder. Where your brief says otherwise, the brief wins. Words are in
[`glossary.md`](glossary.md); where things live is in [`map.md`](map.md); the tools are
`slice-kit <subcommand>` ([`../slice-kit.md`](../slice-kit.md)). A slice is numbered by work
order (ADR-0074): plan, build, pre-review, review, fixes, verification.

## Every launch

A launch prompt names its brief and nothing else; these hold for every agent.

- Repo commands by `uv run --offline`; a throwaway script runs by the one shared Python
  (below), which has no numpy. No network.
- Tests run under an empty HOME and cache. Never `git stash`, never `build-signals-index`,
  never `deck-tune` on the real cache.
- Look cards and rules up, never from memory. Read no result of a judged set.
- A rule of our own card-text parser is written by the guide `.claude/skills/parser-rules/`; anything
  new (a parser file, a hand-made table, a status, a word) is looked for first by
  `.claude/skills/new-method/`. A guide advises; what must happen is held by a guard
  ([`guards.md`](guards.md), ADR-0075).
- One heavy process at a time. No `pgrep -f` wait loops; leave nothing running.
- Read the number of tests that ran, never the exit alone: `pytest` given one file name that does not exist runs
  nothing, and a check that looked at nothing has found nothing. A check says how much it looked at, and refuses zero.
- Piece by piece. Read what the first item of your order needs, build it, prove it, commit it; then the next. An
  agent that read for all its items first had no room left to build half of them.
- After laying one branch over another, compare every row of every data table with its three versions, and look for
  names of phase's forms the data no longer holds: a joining without a conflict had lost two rows and kept two such
  names.
- Hand back ONCE. The report OPENS with a block "FOR THE COORDINATOR" of at most 25 lines:
  the verdict, the exact fixes, the figures, what is open.

## A work order's proof (`slice-kit prove`)

A work order's section 5 (the checks and their expected results) is its `proof.toml`
(`slice-kit init --proof`; [`../slice-kit.md`](../slice-kit.md)). The PLANNER proves the
diff with `slice-kit prove` in a free worktree; the COORDINATOR builds it with
`slice-kit prove --commit`. A build AGENT is launched only where the order leaves work to be
done by hand.

## Prove (before you hand back)

- Lint, format, `uvx ty check src/` (from `mtg-utils`).
- The WHOLE mtg-utils suite and the WHOLE deck-forge suite once each, under an empty HOME
  and cache with the real uv cache kept:
  `cd mtg-utils && T=$(mktemp -d); HOME=$T MTG_SKILLS_CACHE_DIR=$T/cache UV_CACHE_DIR=<the
  real uv cache> uv run pytest ../tests/mtg-utils/ -q -p no:cacheprovider; rm -rf $T` (the
  same from `deck-forge` over `../tests/deck-forge/`). Targeted files only in your inner
  loop.
- ONE quick comparison against the baseline your launch message names:
  `uv run proof-kit quick <your worktree> <out> <baseline>`, then
  `uv run proof-kit quick-verdict <baseline> <out>`. Report its lines as printed. Unless
  your brief says a number the tuner reads is MEANT to move, nothing the tuner reads may
  move.
- The standing checks (`~/mtg/tuner-work/cause-graph/impact/standing_checks.sh`), their
  output copied into your outputs folder.
- If your slice adds or changes a number: its COVERAGE REGISTRY ROW in the same slice
  (`mtg-utils/src/mtg_utils/_analysis/links/families.py`; `proof-kit.md`), with tests, and
  the coverage headline: an APFS clone copy of a full dump whose source hash your tree
  matches (or your own `--noneeds` full dump into your outputs folder),
  `uv run proof-kit coverage-rows <your worktree> <the copy>` with YOUR kit, then
  `uv run proof-kit coverage <the copy> --pool <the played pool> --against <the baseline>
  --summary`, its output saved in your outputs folder; delete the copy. A 0 or an unsized
  part never counts as covered, but for a zero answer (`ability_classes.ZERO_ANSWERS`: 0 as
  the number's own answer, counted stated).
- A test you add or change must FAIL on the base's code, or carry `# invariant:` on or above
  its `def` (what it asserts holds on the base on purpose). `slice-kit pre-review` sends the
  slice back otherwise.
- Take NO merge gate, NO CI run and NO scoring run: the coordinator's. Delete dump folders
  once their texts are saved.

## Read first, and use the tools

Agents were spending 44% of their tokens finding their way and 18% on scripts they wrote
themselves (the owner, 2026-12-17).

- READ [`map.md`](map.md) FIRST (one page: where a link family, a number, the board, an
  inputs file, the registry, the readout and the tests live). Explore only past what it says.
- A MEASUREMENT OVER THE REPLAY FACTS starts from `slice-kit measure template OUT.py` (known
  answer first, one set a fresh process, exact sums, outputs written once); then
  `slice-kit measure lint-sql` and `measure twice` before the full pass, and
  `measure compare` on a rerun.
- USE `slice-kit`; do NOT hand-write your own version of any of these:
  - `card <worktree-or-commit> "<card>" ... [--board B] [--family F]`: a card's text, every
    family's number, a family's link facts. Every probe of a card goes through it.
  - `sample <worktree-or-commit> --family F | --word "<coverage word>" [--n 8] [--seed N]`:
    played cards drawn by play weight, each printed as `card` prints it.
  - `census <A> <B> [--family F] [--board B] [--played|--all]`: what moved in EVERY family's
    numbers between two trees (`values` reads the registry's figures for the whole pool once
    per tree hash, cached); `census --dumps <A> <B>` between two proof-kit dumps (every
    family's figures from the `family_values` table of a dump of the kit from 2026-12-17).
  - `mutate <worktree-or-commit> --patch F.diff | --sed EXPR --file PATH --tests "..."`: a
    mutation in a scratch copy: FAILED tests or SURVIVED. (A worktree's HEAD, not its
    uncommitted edits.)
  - `repin <worktree> --marker "..."`: test values after a board input changed (the owner's
    decision 45); the coordinator runs it.
  - `pre-review <head> <base> --slice slice.toml`: the coordinator runs it before a review; a
    reviewer reads its `pre-review.md` FIRST and does not redo what it shows. It can SEND
    THE SLICE BACK (exit 3) on its hard findings, (a) to (k) in [`../slice-kit.md`](../slice-kit.md):
    among them files your tests read that git does not track, a type error, and a failing test
    of those that read the whole source or hold the guides to it.
  - `merge <gated-head> <outputs-dir> <branch> --review <verdict.json> [--remove <old baseline> ...]`:
    the ONLY way a slice reaches main. It refuses unless the merge gate passed for the gated head,
    the branch differs from it only in docs, `AGENTS.md` and `CLAUDE.md`, an independent reviewer's verdict file
    says `MERGE`, and GitHub's own checks are green on that commit. The coordinator runs it.
  - `dev-guards check`: what the commit hook, the hand-back, the merge and the test suite all ask
    of the files: a new file under `_card_ir/` or `data/` has a method note
    ([`methods/README.md`](methods/README.md): write it FIRST), our parser searches in no words, no
    table holds a card's structure.

## What git tracks

The repo ignores `*.json` and `.claude/`: add a data or snapshot file with `git add -f` and
check `git ls-files`; a reviewer checks what git tracks, not what is on disk.

## Reading (your cost is context size times steps)

Everything you read is re-read on every later step.

- Never Read a whole long file. `grep -n` for the heading or name, then Read that RANGE
  (offset / limit). The rulings digest, run `report.txt` files, `deaths.py`, `impact.py`,
  `labels.py`, `reads.py`, `17lands-tidy/TRAPS.md` and the designs are all long: read the
  sections named.
- Never print a big output into your context: send it to a file and print `tail`, `grep` or a
  count; a whole-suite run prints its last three lines; a census or diff is summarised by a
  script, never pasted.
- Analysis of data is a script that prints a small table; you judge the table.
- Stop when the brief's list is done. No extra exploration, no re-running what a file
  already records.

## Tokens (the owner's decision 55)

Budgets in millions of token-reads: plan 35, build 8, review 15, a fix round 8, a tool 5,
named in the slice's declaration. The first line of your launch prompt reads
`SLICE: <name>  ROLE: plan|build|review|fix|tool`; `slice-kit tokens` reads it. An overrun is
reported with its reason; an agent past twice its budget is stopped and replaced by a fresh
one with a narrower brief. At most three Opus agents at once plus short mechanical Sonnet
jobs, five in all (decision 50); the launch message says the count and the models.

## Rules

- DISK: the stop line is 8 GB FREE. Check `df -h /System/Volumes/Data` before every dump,
  whole suite or measurement pass; under 8 GB stop and report. Delete your dump folders as
  soon as their texts are saved.
- You work ONLY in your worktree on your branch. Outputs under your outputs folder; scratch
  under the session's scratchpad folder for your slice, removed before hand-back. Touch no
  other worktree. Do not push, merge or rebase. Never use `git stash`: stashes are shared by every worktree of the repo, so a stash or a pop in one worktree can take or drop another slice's work.
- `uv` only for repo commands; never pip or a hand-made venv. A THROWAWAY SCRIPT runs by the
  one shared environment (`~/mtg/tuner-work/cause-graph/tools/pyenv/.venv/bin/python`:
  duckdb, polars, pyarrow), NEVER `uv run <script>.py` (uv caches an environment per script
  name: 201 GB on 2026-12-15). A probe of repo code on real cards outside pytest and
  proof-kit goes through `slice-kit card` / `sample` (a scratch copy by `git archive`, an
  empty HOME and cache, the network closed). Never `load_signals_index`,
  `build-signals-index`, `deck-tune` or `seed_signal_key_index`; never a preset through its
  index-seeded arm.
- NEVER run `proof-kit baseline`, `adopt`, `land`, `gate` or `cleanup` (each is a heavy run on
  the shared kit, so it is the coordinator's). The kit takes its own lock: if another run
  holds it, WAIT inside a tool call. To wait for a job, use `slice-kit wait --pid <pid>` or
  `--file <result file>` inside a tool call; never a `pgrep -f` loop (it matches its own
  command line and never ends); start a long job with `&`, note its pid from `$!`, and wait
  on that.
- A 36 GB Mac shared with other agents: one heavy process at a time, under 3 GB.
- NO downloads of any kind; NO `uv cache` commands; no network.
- Every rules claim and CR number from `rules-lookup --rule <n>` (or `--grep`; in a worktree
  pass `--rules-file` the Comprehensive Rules text in your main checkout's `rules-lawyer/`),
  every card's text and rulings from `uv run proof-kit card "<name>" ...` (one call per
  batch), never memory.
- In repo code: no oracle-text matching in a card read, no card name, no number typed in
  (every figure from a pinned data file or the board; the module's pin test allows 0 and 1
  only). A parse gap is closed in the tree (a `misparsed_shapes` row with its
  `retirement_canary`, else a recovery mark), never by reading clause text in link or number
  code. Extend the shared walks (`_card_ir/crosswalk/reads.py`); do not clone them.
- A data file of measured inputs is written by a SAVED script from a run's output files (each
  source named with its sha256), and its digest is pinned by a test (the pattern of
  `data/body_presence.json` and `tests/mtg-utils/test_links_body_presence.py`).
- Tests use real cards through `mtg_utils.testkit` (`uv run build-card-snapshot` if a name is
  new); a check of a number calls the public entry on real cards inside a two-sided range
  around a value computed by hand; each test is shown to fail with its condition removed
  (`slice-kit mutate`; name the mutations).
- DOCS: your slice's amendment is a NEW file under `docs/adr/0070/` (named in your brief); the
  backlog updated in the same commit (delete what the slice closes). Do NOT edit `AGENTS.md`
  or the ADR's index: in your hand-back give the ADR index line's title, and a change to
  `docs/dev/links-map.md` ONLY if you added a module, a public entry or a unit.
- Each decision its own commit; end each commit message with the attribution lines your
  launch message gives you.
- Delete NOTHING outside your own scratch and outputs folders. A mechanical step is a plain
  command (no sub-agent). Skip Un-cards and playtest cards as examples. They/them for anyone
  whose pronouns are not stated. Contact no one.
- Before you hand back, list your own shells and stop every loop and timer of yours: LEAVE
  NOTHING RUNNING.
- NEVER end a turn with a plain text line while a job runs or a step is unfinished (the
  harness then forces an unfinished hand-back): wait INSIDE tool calls.
- If the design cannot be built as written, or a known answer misses, STOP on that point and
  report the candidates with the numbers each gives. Decide no odd offer yourself: list each
  with both readings.
