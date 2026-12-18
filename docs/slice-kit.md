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
`prepare`, refusals included). Nothing is downloaded.

## Subcommands

- `init <name> --base <commit> --outputs <dir>`: writes the slice's declaration skeleton.
- `card <src> "<name>" ... [--board limited|brawl|commander] [--family F]`: a card's text, its
  coverage class, every family's number as the value readout shows it, the abilities no
  number reads; with `--family`, that family's built links field by field.
- `sample <src> --word W | --family F [--n 8] [--seed N]`: played cards drawn by play weight
  from the newest finished baseline's coverage rows, each shown as `card` shows it.
- `values <src> [--played | --all] [--out FILE]`: every family's figures for the whole pool,
  one parquet row per figure, cached by the tree hash of `mtg-utils/src` under
  `<root>/values/` (a dirty worktree is refused).
- `census <A> <B> [--family F] [--board B] [--played|--all]`: what moved between two trees (or
  values parquets): per family and board, cells compared and differing, cards, median and
  largest change, gained / lost / status / word changes; `--family` adds the top movers and a
  seeded random 10. `census --dumps <A> <B>` does it over two proof-kit dumps, from the
  `family_values` table of a dump of the kit from 2026-12-17 (and the five-family `cells`). It exits 2 when a side cannot be built or the census fails.
- `mutate <src> (--patch F.diff | --sed EXPR --file PATH) --tests "..."`: applies a change in
  a scratch copy and runs the tests: FAILED tests, or `SURVIVED`. `--file` is relative to the
  repo root; an absolute path, a `..` or a path resolving outside the scratch copy is refused
  (exit 2), and only the scratch copy is ever changed.
- `pre-review <head> <base> --slice slice.toml`: the mechanical pre-review; see below.
- `repin <worktree> --marker "..."`: rewrites failing tests' expected values from the code's
  real values, keeping each test's form; lists what it cannot; `--dry-run`, `--rounds N`. It
  runs the WORKTREE's own code (`<worktree>/mtg-utils/src` first on the path), never that of
  the checkout the kit runs from.
- `tune-diff <A> <B> <deck.json>`: the tuner's swaps on one deck at two commits, by the
  scoring kit's machinery (its lock, its private cache); about five minutes; never run in a test.
- `rebase <worktree> [pattern]`: replays a slice on main, keeping both sides of a conflict in
  `docs/plans/backlog.md` and stopping on any other; then the neighbouring tests, lint, format
  and types. `keep-both <file>` resolves a file's conflict blocks the same way.
- `tokens <tasks dir> --slice NAME | --match RE [--log table.tsv] [--declaration slice.toml]`:
  per agent, turns, largest context and token-reads; `--log` appends a row an agent; with the
  declaration, a line a role against its budget (`review 12.4M of 15M`, `plan 28.2M of 20M:
  OVER`). The slice and role come from the FIRST LINE of an agent's launch prompt,
  `SLICE: <name>  ROLE: plan|build|review|fix|tool`; an agent without it is matched by `--match`.
- `merge-text <gate json> <slice.toml>`: PRINTS the amendment's `### Merged` section (the merge
  gate's verdict lines, CI's counts, the coverage move) and the ADR index line, for the
  coordinator to paste. It writes nothing.
- `measure template OUT.py | twice SCRIPT --sets A,B | compare OLD NEW | lint-sql SCRIPT`: the
  scaffold a replay-data measurement starts from. `template` copies the runnable skeleton
  (the plain kill's rate by set, a test of the scaffold); `twice` runs a script twice and
  compares every output, with the interpreter you give by `--python PATH` or
  `$MTG_SKILLS_MEASURE_PYTHON` (refused with a one-line message when neither is set; the kit's
  own Python has no duckdb, and `uv run <script>` would build and cache one environment per
  script name, so name one shared environment, for example
  `~/mtg/tuner-work/cause-graph/tools/pyenv/.venv/bin/python` on the owner's machine); `compare` diffs two result JSONs; `lint-sql` points at picks that need
  a total order and at float sums. A measurement script outside the repo imports the scaffold
  from the checkout it runs with:
  `PYTHONPATH=<checkout>/mtg-utils/src <shared python> my_measurement.py ...` and
  `from mtg_utils._slice_kit.measure import scaffold as sc`.

## The roots (nothing private is typed in)

| what | option | variable |
|---|---|---|
| the work root: values caches, scratch copies, pre-review outputs, the private cache | `--root` | `$MTG_SKILLS_SLICE_KIT_DIR` |
| the played pool (parquet or CSV with `name`, `play_weight`) | `--pool` | `$MTG_SKILLS_PLAYED_POOL` |
| the replay fact tables | | `$MTG_SKILLS_REPLAY_FACTS` |
| the folder holding the module that opens them (`replay_tidy.py`) | | `$MTG_SKILLS_REPLAY_TIDY` |
| the scoring root, for `tune-diff` | `--scoring-root` | `$MTG_SKILLS_PRECON_SCORE_DIR` |

The work root is never defaulted. It is refused when unset, inside any git worktree, or when
it is, lies in or holds the real card cache (the proof kit's refusal, by device and inode). A
missing path is one line naming the variable. The proof kit's baselines (`sample`'s coverage
rows, `census --dumps`) come from its own root, as `proof-kit` takes it.

## The declaration

`slice.toml`, one a slice, kept OUTSIDE the repo in the slice's outputs folder; `init` writes
it commented. Keys: `name`; `base` (a commit); `moves` (the families, or `family/board`, the
slice declares it moves; empty means none); `scored` (a scoring run is needed); `amendment`
(its file under `docs/adr/0070/`) and `adr_title` (its line in the ADR's index); `[budgets]`
(millions of token-reads: plan 20, build 8, review 15, fix 8, tool 5).

## The hard findings

`pre-review` ends with exit 0 (2 when its census ran and failed; with no played pool the census is NOT CHECKED and the exit is 0), or with exit 3 and a first line `SEND BACK: ...` on:

- (a) a new or changed test that still passes on the base's code. Changed means its parsed
  code differs (`ast.dump` of the function and of the module-level names it reads; comments,
  docstrings and marker comments ignored). A test with `# invariant:` on or above its `def` is
  exempt and listed apart. An import ERROR on the base proves nothing and is listed apart.
- (b) a family or board moving in the census (head against base, played pool) that the
  declaration's `moves` does not name.
- (c) a changed file under `mtg_utils/data/` whose sha256 no test pins.

Everything else (tuner-read code changed, house-rule greps on added lines, docs) is a LOOK
pointer the reviewer reads first. A check that could not run (no pool, no card data) says
`NOT CHECKED` in the header; it is never a pass.

## What it never does

No network and no download. No CI run on real data (nothing here runs in CI but its tests).
It does not run `proof-kit baseline`, `adopt`, `land`, `gate` or `cleanup`, the tuner, or a
signals index. `merge-text` writes nothing into the repo, `mutate` and the probes change no
worktree, and scratch is removed. The proof kit does not import it and its hash does not
stamp its files.
