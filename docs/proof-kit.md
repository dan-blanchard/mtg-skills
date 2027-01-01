# The proof kit and the scoring runs

Two developer commands (ADR-0072), like `bump-phase-pin` and `arena-crosscheck`: they read
private data (the whole card pool, the precon decks and their upgrade guides), write large
files outside the repo, and never run in CI; their tests do.

- **`proof-kit`** dumps every per-card value the tuner reads, for every card the bulk holds
  (35,447: `CardPool.by_name`, one per oracle_id), from ONE source tree; keeps one full
  dump per merged main (a *baseline*); and compares two dumps (`verdict`).
- **`precon-score`** tunes the precon decks at one commit and lists the swaps that changed
  against a base run (`quick`), with CI's checks and the guide scoreboards (`full`).

They serve the rule "an independent review before merging anything that changes a number
or a tune" (`docs/dev/conventions.md`): a dump says WHAT moved, card by card, so the
builder and the reviewer read the movers and nothing else; the verdict says whether a
scoring run is needed. **The kit proves what moved, not that a move is RIGHT**: a builder
still works each mover by hand from the card's text, and a reviewer still reads cards and
code and recomputes a sample.

Both were scripts outside the repo until 2026-12-14 (the kit:
`~/mtg/tuner-work/cause-graph/impact/kit/`; the scoring runs:
`~/mtg/tuner-work/w-2026-11-27/`). This is their port: the same steps, files, stamps,
refusals and results; what changed is listed at the end.

## Commands

```
cd mtg-utils
uv run proof-kit dump <source> <out> [--noneeds]   # a full dump (about 20 min; --noneeds: 7)
uv run proof-kit baseline <commit>                 # main's full dump, once per merge
uv run proof-kit verdict <base dump> <head dump>   # what moved; the VERDICT line
uv run proof-kit quick <source> <out> <baseline> [--tree <tree>]   # a QUICK dump
uv run proof-kit quick-verdict <baseline> <quick dump>
uv run proof-kit cmp pool|facts|lanes|needs <a file> <b file>   # detail, file against file
uv run proof-kit gate <head> <outputs> <baseline> [--score <run> <base run>] [--review-copy DIR] [--suite-file F] [--ci-after]  # the merge gate
uv run proof-kit land <gated head> <outputs> [--remove <old baseline>]...   # after the merge and the push
uv run proof-kit duck-build <dump> | duck-diff <a> <b> | duck-query <db> "SQL" | duck-proof <dump>
uv run proof-kit adopt --prove <old kit's dump> <this kit's dump of the same tree>
uv run proof-kit adopt <old kit's baseline> ...    # copied into this root's baselines/
uv run proof-kit cleanup <dir in the root>... [--baseline <tree>]... [--delete]
uv run proof-kit card "<name>" "<name>" ...        # oracle text and rulings (below)
uv run proof-kit kithash
uv run proof-kit coverage <dump> [--pool <pool>] [--against <dump>] [--attribute] [--summary]
uv run proof-kit coverage-rows <source> <dump>    # the coverage rows of a finished dump
# both take --board limited|brawl|commander (default brawl)
uv run precon-score quick <run> <commit> <base run>
uv run precon-score full <run> <commit> <base run> [--sb-base <run>] [--no-ci]
uv run precon-score diff <a misses.json> <b misses.json> [--keys k1,k2]
```

`gate` and `land` are the coordinator's `gate.sh` and `adopt.sh` as kit commands (below, "The
gate and the land").

`<source>` is a folder holding `mtg-utils/src` (a worktree, or a copy taken with `git
archive <sha> mtg-utils/src tests/fixtures/phase_mirror_schema.json`), or a git revision of
the checkout the command runs from, which is archived into `<root>/tmp/` for the dump and
removed after. A source that is neither (a folder that does not exist, a name git does not
know), or whose `mtg-utils/src` holds no `mtg_utils` package or no `.py` file in it, is
refused before any worker starts and before any stamp is written (its workers would import
some other `mtg_utils`, and its `SRCHASH` would hash no file). A dump folder that exists is
kept and finished, but only one stamped with this same source, kit and card data (below).

`proof-kit card` prints oracle text and rulings, read from the local card data first; a name
it lacks is asked of Scryfall (the normal tools, `scryfall-lookup` and `rulings-lookup`,
under your normal cache).

## The work roots

`proof-kit`'s root is `--root`, else `$MTG_SKILLS_PROOF_KIT_DIR`, else
`~/mtg-skills-work/proof-kit`; `precon-score`'s is `--root`, else
`$MTG_SKILLS_PRECON_SCORE_DIR`, else `~/mtg-skills-work/precon-score`. Both defaults lie
outside the repo (a dump is about 400 MB and durable; the decks and articles are private)
and outside the normal cache `~/.cache/mtg-skills` (a cache may be cleared, and the kit's
cache must never be the user's). **What a root may not be:** inside the repo; or a folder
that IS, LIES IN or HOLDS the user's real cache root, so `/`, the home folder and
`~/.cache` are no root either. The real cache is found both from `$HOME` and from the
password database (a changed `HOME` does not hide it) and recognised by what it is, not
by how its path is spelled: a path is refused when it, or any existing folder on its way
up (as spelled and resolved, links followed; for a folder not made yet, from its nearest
existing ancestor), has the device and inode of a real cache root or of one of its
card-data folders; so a case-variant spelling on a case-insensitive disk
(`~/.Cache/MTG-skills/kit`), a firmlink and a linked parent are all refused. A real cache
not made yet is matched from its nearest existing folder, the names still to come compared
without case (the safer reading). The same test (`_kit_guard.real_cache_refusal`) runs
BEFORE anything is made (a folder, the marker, a link, a file) in every command that
writes: `dump`, `quick`, `baseline`, `adopt` and `adopt --prove`, `cleanup`, `duck-build`
(the dump folder and `--out`) and `precon-score`, and on a dump's or quick dump's `<out>`.

| under the proof kit's root | what |
|---|---|
| `cache/` | the private cache every worker runs under (below); `cache/PROOF-KIT-PRIVATE-CACHE` is its marker |
| `baselines/<tree>/` | main's full dumps, `<tree>` = `git rev-parse <commit>:mtg-utils/src` (a docs-only commit reuses its parent's) |
| `tmp/` | source copies a dump archived, while it runs |
| `kit-equivalence.json` | the proofs `adopt --prove` recorded |

| under the scoring root | what |
|---|---|
| `roots/25/`, `roots/ho/`, `roots/fresh/` | the three sets: `decks/`, `articles/`, `budgets.json`, `spellbook-cache/` (private) |
| `cache-X/` | the scoring runs' private cache (the signals index is built here) |
| `trees/t-<run>/` | the run's detached worktree, removed at the end |
| `misses-<set>-<run>.json` / `.log`, `index-<run>.log`, `diff-<set>-<base>-<run>.txt`, `sb-<set>-<run>.json` / `.txt`, `sbtime-<set>-<run>.txt`, `ci-<run>.log` | a run's files |

The two lock files are NOT in a root: there is one of each per user account (below, "The
lock").

The installed kit's baselines are used by pointing nothing anywhere: adopt them (below).
The old scoring folder (`~/mtg/tuner-work/w-2026-11-27`) has this layout, but it is no root:
its `cache-X` was made by the old scripts and holds card data the kit did not link, so the
cache guard refuses it. A fresh root (the default, in use since 2026-12-14) takes copies of
that folder's `roots/` and of the base runs' `misses-<set>-<base>.json` (and
`sb-<set>-<run>.json` for a full run's scoreboard base); the first run makes the cache. A
trial of main against the last run of the old scripts in the fresh root changed no swap.

## How a dump runs

- **The target's code.** A worker (`_proof_kit/workers/*.py`: `poolall`, `facts`,
  `lanesall`, `tablescan`, `linkvals`, `poolx`, `needs`, `needs_merge`, `needs_quick`) is a
  plain script run by file path with the kit checkout's Python and `PYTHONPATH` = the
  TARGET's `mtg-utils/src` only, so `import mtg_utils` is the target's; the worker checks
  it is (`_kit_guard.check_target`). Nothing of the kit is imported from the target, and
  the kit's own code (the orchestration, the verdict) is the checkout's.
- **More processes for the two long steps.** `MTG_SKILLS_KIT_JOBS=N` (absent or 1: one
  process) has `values.py` and `coverage.py` (`coverage-rows`, and so the gate) share their
  cards out over N forked processes (`workers/_split.py`), the parent alone writing them in
  card order: the same bytes. No other worker reads it.
- **The private cache: the safety rule.** The target's code writes caches beside the card
  data it is given (the loader's index, the phase records, the signals index, the
  write-back sidecars). So every worker runs with `MTG_SKILLS_CACHE_DIR` = `<root>/cache`,
  into which the user's card data is LINKED (hard links, else symbolic): the MTGJSON bulk
  and its price file, phase's card-data and known tokens, the card-IR files, phase's
  `version.txt` copied. A file already there is kept (a new download is reported, not
  taken: remove the private copy to take it, and re-dump the baselines).
  `MTG_SKILLS_TREE_STORE=none`, `MTG_SKILLS_CARD_IR_SPANS=none`, `PYTHONHASHSEED=0` (set
  order is the same on every run, so two dumps compare raw). **A worker refuses to start**
  (`workers/_kit_guard.py`, also checked by the command before any step), before it
  imports `mtg_utils`, when: `MTG_SKILLS_CACHE_DIR` is unset; the cache directory, or one
  of the folders the kit links card data into (`mtgjson/`, `phase/`, `phase/card-data/`,
  `phase/known-tokens/`, `card-ir/`), is a symbolic link, or holds one that is not a link
  `prepare` makes (a `LINKED` file pointing at the real cache's file of its name: a
  planted `AllPrintings.json.idx.pkl.tmp` would be written THROUGH); or it is, lies in or
  holds the user's real cache root, by device and inode whatever its spelling (the test of
  "The work roots" above); the cache holds no marker file `PROOF-KIT-PRIVATE-CACHE` (written only by
  `cache.prepare` into a cache it made; the real cache never has one, and `prepare`
  refuses to mark a folder holding card data it did not link itself); the cache has no
  `mtgjson/AllPrintings.json` (the bulk loader would fall back to the real cache's bulk,
  or `/tmp`'s, and write beside it); or that bulk is a regular file with no other link
  (somebody's own download placed in the cache: this rule never protects the real cache,
  whose bulk has a second link as soon as any private cache links it; the folder checks
  do). `prepare` runs the folder checks before it makes anything, and refuses a private
  cache holding ANY symbolic link below it, in every folder, but the `LINKED` files' own.
  The scoring runs' cache is refused the same way (an existing one is marked, or
  refused, by `cache.mark`). A `sitecustomize.py` or `usercustomize.py` in a target's
  `mtg-utils/src` runs at interpreter start, before the guard; `MTG_SKILLS_CACHE_DIR` is
  already the private cache then, so the guard is a mistake-catcher, not a sandbox.
- **A dump never downloads.** Before any worker starts, the command reads the target's
  `PHASE_TAG` from its `_phase.py` (parsed, never imported) and refuses, naming the missing
  file, when the private cache lacks phase's `card-data-<tag>.json` (the target's code would
  download it), or lacks `known-tokens-<tag>.toml` while the target ships no committed
  fallback (`mtg_utils/data/known_tokens_fallback.toml`). Every worker also runs with the
  network closed (its proxy variables point at a port no connection reaches), so the
  target's `ensure_known_tokens` fails at once and reads that fallback: the real cache has
  never held `known-tokens-v0.131.0.toml` or `-v0.133.0.toml`, so every dump of those pins,
  the installed kit's included, has read the fallback; the dump prints a NOTE when it does.
- **Steps.** Two tracks side by side (threads running subprocesses): in a full dump
  lanes -> scan -> link values beside pool -> facts -> poolx; then the Commander need pages
  as two shares (`needs.py shard=I/2`, joined by `needs_merge.py`) beside the Historic
  Brawl pages. Each step writes into `<out>/.tmp/`, and only the step that made a file
  moves it into place and records it in `MADE` (name and sha256). Measured peaks (main
  fc83b18a): the first phase 4.9 GB, the need pages 6.2 GB; the owner's limit for a dump
  is 7 GB, and the lock keeps a second dump from starting on this account. Times (installed kit, main fc83b18a):
  first phase 394 s, need pages 718 s; `proof-kit dump` of main 3d47b695 on 2026-12-12:
  404 s and 704 s, 1,108 s in all, the first run in a new root included (it also built the
  private cache's bulk index and phase records, once). Since the impact memo
  (`impact.card_value`, 2026-12-14: a link's removal number and a card's cap kept per card
  in memory, so a need page asking one card's number under many waits computes each piece
  once) a full dump of that commit took 585 s in all, every dumped file equal to main's
  once decompressed (the `.gz` wrappers differ by their timestamps).
- **The lock.** One lock file per user account, whatever the root: `proof-kit.lock`, taken
  by `dump`, `quick`, `baseline`, `adopt` and `cleanup`, and `precon-score.lock`, taken by a
  scoring run (a dump and a scoring run may still run side by side). Both live in the user's
  real mtg-skills cache root as the password database names it (`~/.cache/mtg-skills/`;
  `$MTG_SKILLS_PROOF_KIT_LOCK_DIR` overrides the folder, for the tests); a lock file is no
  card data, and no worker sees that folder. An exclusive `flock` held for the whole
  command; a second command waits (`--wait`, default an hour) and prints who holds it; the
  file holds the holder's line while it is held (and after a killed run). EVERY WORKER
  HOLDS IT TOO: the lock's descriptor is passed to each subprocess, and a `flock` belongs
  to the open file description they share. The command NEVER UNLOCKS it: on the way out
  it closes its own descriptor, so **the lock is free when the last worker exits, whatever
  stopped the command** (a normal finish, Ctrl-C, `SIGTERM`, `SIGKILL`). It replaces the
  installed kit's `pgrep` guard, which watched process names.
- **An interrupt starts nothing.** Ctrl-C, or `SIGTERM` (which the two commands turn into
  the same interrupt), sets a stop flag every track and every step checks before it starts
  a worker; the running workers (each in its own process group) are sent `SIGTERM`, and
  `SIGKILL` after 30 s, and waited for; the command exits non-zero (130) having written no
  `DONE`. A `SIGKILL` of the command leaves its running workers to finish their step
  (holding the lock until they exit) and starts nothing more. This is `proof-kit`'s.
  `precon-score` runs its steps in its own process group: on Ctrl-C the terminal's signal
  reaches them too. On a `SIGTERM` to the command alone, a step running in the foreground
  has its `uv` killed and the step's own process runs on to its end, holding the lock,
  after the worktree is removed. The three scoreboards are waited for, not ended. No
  further step starts, and the command exits 130.

## Stamps and refusals

| file | what |
|---|---|
| `SRCHASH` | the source: `shasum` lines over every `*.py`, `*.json`, `*.toml` under `mtg-utils/src` (sorted `./` paths), hashed. The installed definition: the same tree stamps the same |
| `KITHASH` | the kit: sha1 over the bytes of what can change a dump's bytes, in this order: the eight workers that write a full dump's files (`poolall.py`, `facts.py`, `lanesall.py`, `tablescan.py`, `linkvals.py`, `poolx.py`, `needs.py`, `needs_merge.py`), `needs_quick.py`, `values.py`, `_split.py`, `_proof_kit/dump.py` and `_proof_kit/quick.py` (`proof-kit kithash`). NOT the guard, `cache.py`, `lock.py` or the CLI: a safety fix must not invalidate every baseline. Two constants outside it CAN change a dump's bytes and are in neither `KITHASH` nor `DATA`: `cache.NO_NETWORK` (the closed network decides that a worker reads the known-tokens fallback) and `LINKED` (the guard's table, `cache.LINKED`: which card-data and card-IR files a worker can read); a change to either needs a new same-bytes proof (an old and a new dump of one tree, compared). `verdict.py`, `quick_verdict.py`, `cmp.py`, `sources.py` and `duck/` are outside it too, so **the merge-gate verdict is run from main's checkout, never from the slice's** |
| `DATA` | the card data: one line `<size> <mtime ns> <path in the cache>` per file (the bulk, its price file, phase's card-data), links followed, hashed |
| `MADE` | each dump file a step moved into place, with its sha256 |
| `DONE` | a finished FULL dump (never written by a quick dump) |
| `QUICK` | a quick dump's report; its `KITHASH` is then `QUICK-not-a-full-dump:<kit hash>` |
| `COMMIT` | a baseline's commit (always written once the folder is stamped) |
| `COVERHASH` | the coverage rows' worker and what shares its cards out (`workers/coverage.py`, `workers/_split.py`), sha1 of their bytes, then the board (the row it writes is the target's `families.card_row`, covered by `SRCHASH`): the rows are a readout beside a finished dump, outside `KITHASH` (below, "Coverage") |
| `ADOPTED` | a baseline copied from an older kit, and the proof that allowed it |

A dump REFUSES: a source of no tree (above); a cache missing the target's phase data
(above); a folder holding files but no `SRCHASH`; a folder stamped with another `SRCHASH`,
`KITHASH` or `DATA` ("use a new folder"); a dump file `MADE` does not record with its
present sha256 (placed by hand, copied in, made by a quick dump, changed after); an unsafe
cache. `baseline` refuses a folder dumped by another kit (move it aside, or adopt it), and
one whose `SRCHASH` is empty or the hash of no file. `quick` refuses an output under `<root>/baselines/`, a non-empty output, a baseline
that is not a finished full dump (no `DONE`, a `QUICK` stamp, a quick `KITHASH`, a file
missing), a baseline folder named by no tree git knows (unless `--tree`), and a head whose
need code (`need_reads.py`, `need_model.py`, `need_builders.py`, `commander_need.py`)
differs from the baseline's. `verdict` says PROOF NOT VALID on a side with no `DONE`, a side whose
`SRCHASH` is missing, empty or the hash of no file (this port's or the installed shell's), a
`KITHASH` or `DATA` that differs, and the anomalies below.

## What each dump file is

| file | written by | one entry is |
|---|---|---|
| `pool.json` | `poolall.py` | one card: per board (`limited`, `brawl`, `commander`: `impact.BOARDS`) `theirs` / `yours` (`impact(card, board, side)`), `mana` (`mana_made`), `bodies`, `gained` (`cards_gained`), `removal_row` / `wipe_row` (`labels.removes_for_a_row` / `sweeps_for_a_row`), `events` (`roles.removals_a_game`, before the deck's scaling); `legal` (Commander); `facts` (diagnostic condition facts); `card` (type line, mana value, formats legal / restricted) |
| `facts.jsonl.gz` | `facts.py` | one card per line: every field of every leave, death, card-draw, mana and body link, the death / leave waits, the label views (a `LOOSE ...` / `ERR ...` string where a read raised), and the boost and protection links (keys `boost` and `protection`, read through the registry's `built` entry of each family, `links/families.py`; a tree without the registry or the family has no such key) |
| `values.jsonl.gz` | `values.py` (every dump, quick ones too) | one card per line, `{name, rows, errors}`: ONE ROW PER FIGURE of every family in the registry (`_analysis/value_readout.card_readout`, three boards): `[board, family, part, unit, value, status, info, words]`. `family` is the readout's label (removal, mana, card draw, ...); `value` the figure (a float, never 0: the readout leaves a zero out); `status` measured / carried / stated / inferred / unrecorded; `info` true where a word starts `INFO` (a figure printed beside a number, never added to it); one row more per word a family gives for what it leaves at 0, ALWAYS kept, also for a family that has a figure, so a link that comes, goes or changes its word beside an unchanged figure shows as a changed word (`value` null, `part` / `unit` / `status` empty, one word a row: unsized, "no number yet"); `errors` what the readout raised for the card. A family added to the registry appears with no change to the kit (a test adds a fake one) |
| `lanes.json` | `lanesall.py` | one card: production `extract_signals` (`key|scope|subject|confidence|text`), `card_classify`'s answers, two tuner reads |
| `scan.txt` / `scan.json` | `tablescan.py` | one `legacy.py` table: each row's recount against its stated count, closures, pairs, loose links |
| `linkvals.jsonl.gz` | `linkvals.py` (full dumps only) | one card per line: each COUNTED link's own number per board (removal per side), keyed by its index in `facts.jsonl.gz` (its docstring lists what only a private function reaches) |
| `poolx.json` | `poolx.py` (full dumps only) | one card: the removal number as the need reads call it, per board: `any`, `theirs_dies`, `yours_dies`, `any_dies`, `theirs_blinks`, `yours_blinks`, `any_blinks` |
| `needs.json.gz` / `needs-brawl.json.gz` | `needs.py` (+ `needs_merge.py`) | every Commander (Historic Brawl) commander's link needs, and per distinct need its page in order and every computed card's row `[satisfies, weak, strength, breadth, impact]` |
| `coverage.jsonl.gz` | `coverage.py` (after a finished dump; not compared by the verdict) | one card per line: one row per ability unit with the links each family builds from that unit's own instructions and each link's Brawl-board number and status (below, "Coverage") |

## The verdict

`proof-kit verdict <base> <head>` prints what moved (numbers per value; link facts per
family; lanes; need pages; table rows not ok) and ends with the line a scoring run is
decided on:

- `VERDICT: nothing the tuner reads moved (no scoring run needed)`
- `VERDICT: TUNER-READ VALUES MOVED (scoring run needed): ...`
- `VERDICT: PROOF NOT VALID: ...` (a dump missing or failed, the sides not comparable, a
  loose or errored link, an ERR in lanes, a table row not ok, the scan's own anomalies: an
  error, a pair atom, a closure-neither atom, a row missing from the scan, an unexplained
  atom the base does not have)

One more block is for every family's figures, `FAMILY VALUES` (`values.jsonl.gz`): per
family the cards moved, the cells moved, the figures gained or lost, the statuses and the
words that changed, and the cards whose readout raised on either side. It is NOT part of
what the tuner reads (the tuner's decisions never read the readout: ADR-0073's amendment
"the value readout"): the VERDICT line's rule is unchanged, and the five families the older
lines already count (removal, mana, card draw, bodies, arrivals' events) are not counted
again, as the `LINK VALUES` line says ("printed, not counted again"). The link facts of
the boost and protection families are in `LINK FACTS`, printed the same way; a registry
fact one side lacks (a tree without the family, a dump of an older kit) is `not compared
(held on one side only)`, never a difference and never not valid. Every dump of
this kit holds the file (a quick one too), so a side without it is an adopted older
baseline or a worker that failed: the block then prints `NOT CHECKED` (naming the side) and
the dump pair's `not checked` list gains it, on the VERDICT line too, never "no difference".

Tuner-read: the removal number on either side, the removal and wipe row answers, `events`,
the token count, the card basics, label booleans, waits, lanes, the need pages. The
card-draw and mana numbers, the need-read cells (`poolx.json`) and the link values are
printed, not counted. A side without tier b (a quick dump, or a dump made before kit v2)
is "not in head (quick)" / "not in base", never a difference; what NEITHER side holds is
`NOT CHECKED`, on its line and after ` || ` on the VERDICT line. A QUICK dump on either
side is said first and last. `proof-kit cmp` lists one file's differences in detail.

A need's key holds the whole repr of its records, so a record that gains a field renames keys.
Before the need pages are compared, a field that only one side's keys know, and that has one and
the same value wherever it stands, is taken out of that side's keys, and a line says which field
and how many keys. A field with two values stays a difference. Another line names the cards that
came to a page or left one, the twenty with the most pages.

## The gate and the land

`proof-kit gate <head> <outputs> <baseline> [--score <run> <base run>] [--review-copy DIR]`
is `tools/box/gate.sh`, step for step, and `proof-kit land <gated head> <outputs> [--remove
<old baseline>]...` is `adopt.sh` (the name `adopt` is the older-kit adoption above). The
two shell scripts are now two-line wrappers over them (outside the repo).

The gate, in order (a failed step stops it, says which and exits 1):

1. FREEZE the review copy (`--review-copy`, else `$GATE_REVIEW_COPY`, else
   `~/repos/mtg-skills-review-b`) at `<head>` (`git checkout --detach`); a copy that cannot
   be frozen, or a baseline that is no folder, REFUSES the gate (2) before anything is made.
2. DUMP `<head>` into `<outputs>/gate-dump-<head>` (its output saved as
   `gate-dump-<head>.log`), under the account's dump lock, retried
   while another run holds it (40 tries, 90 s apart, each said in the text file); a dump
   that failed after its folder was stamped is not retried.
3. VERDICT of the baseline against the dump, saved as `verdict-<head>.txt`.
4. SOURCE STAMP: the dump's `SRCHASH` against the frozen copy's own tree hash (a dump of
   another tree stops the gate; the script only printed the two).
5. COVERAGE ROWS and COVERAGE against the baseline, run as the frozen copy's own
   `proof-kit` (its registry rows), saved as `coverage-rows-<head>.log` and
   `coverage-<head>.txt`.
6. CI on the frozen copy (`score.ci_checks`: ruff, ty, every suite under an empty HOME and
   cache). It STARTS WITH THE DUMP, after `uv sync` in each skill folder, one after another
   (`score.ready`), and is waited for here; a gate stopped earlier still waits for it.
   `--ci-after` runs it here instead. The checks run side by side, at most `CI_WORKERS` (4)
   processes (`MTG_SKILLS_CI_WORKERS`), the mtg-utils suite in 4 parts of whole `test_*.py`
   files balanced by size; a part with no `passed`/`failed` line is a failure.
   `--suite-file F` takes the mtg-utils suite's result (`tools/box/suite_locked.py`) instead
   of running it: the name holds the head's first nine characters and the last line is a whole
   run's, `N passed ... (F files in C chunks, S s)`, with no `failed`, `error` or `only` subset
   and F every test file of the frozen copy, else the gate is REFUSED (a run that was stopped,
   or still runs, ends with a chunk's line, which says `N passed` too).
   A copy that moves while CI runs is named at the step that noticed it, which may be
   an earlier one than `ci`. The log, `ci-<head>.log`, is written in the old order when
   all are done; a command that exits non-zero is written
   `!! <command> FAILED (exit N)` with its last lines (ruff's "Found N errors."), and
   fails the step (`ci.failed` lists them, `ci.tests_failed` the suites' own counts); a
   line that says a check did not pass fails it too.
7. With `--score`, the quick scoring run (`precon-quick-<run>.log`).

**The frozen copy is checked after every step**: its HEAD, the length of its HEAD reflog
(both noted at the freeze) and `git status --short --untracked-files=no`. Another HEAD, a
longer reflog (switched away and back) or a changed tracked file fails the gate at that
step (`the frozen copy moved during <step>: <what>`; `frozen_copy_moved` in the JSON).

It writes `coordinator-gate-<head>.txt` (the verdict's lines, the coverage headline, CI's
pass counts, each step's `rc=`; ends `## done`, also after a stop) and `gate-<head>.json`:
`head`, `ok`, `exit`, `failed_step`, `baseline`, `outputs`, `review_copy`, `main`,
`free_at_start`, `free_at_end`, `steps` (each `name`, `rc`, `seconds`, `lines`),
`verdict` (the NUMBERS / CARD BASICS / LINK FACTS / LINK VALUES / FAMILY VALUES / LANES /
NEED PAGES / VERDICT lines as lists, `verdict_line`, `proof_valid`, `tuner_read_moved`,
`nothing_the_tuner_reads_moved`), `source_stamp`, `coverage` (`columns`, `headline` rows as
the summary's table has them, `against`) and `ci` (`passed`, `failed`, `tests_failed`, `suites_done`,
`bad_lines`). Exit 0 done, 1 a step failed, 2 refused, 3 every step ran and the verdict
reads PROOF NOT VALID. Run it in the background; it holds the lock only while a step
that needs it runs.

The dump of the gate is made by the kit that runs the command: from main's checkout it is
main's kit (as the script did), and a slice that changes the kit is dumped, and its
baseline made, by that slice's kit (below).

`land`, after `git merge --ff-only` and the push: REFUSES unless main's `mtg-utils/src`
tree is the gated head's (and the gate's dump exists, holds its `DONE` and this kit's
`KITHASH`, `gate-<head>.json` says exit 0, `baselines/<tree>` does not exist, and no
`--remove` names the tree just landed: each checked before anything is cloned or removed);
clones the dump in as `baselines/<tree>` (`cp -Rc` on macOS) and removes the gate's copy;
keeps `coverage-<head>.txt` as `w-2026-11-27/coverage-<main short>.txt`; `uv sync`;
registers it (`baseline main`: COMMIT, the coverage rows if stale); `duck-build`s it; and
removes ONLY the baselines named with `--remove` (a tree name or a folder in
`baselines/`, through the kit's own cleanup, deleting). A failed step stops it before
anything is removed.

### Gating a slice that changes the kit

A kit change moves `KITHASH`, so main's registered baseline is refused by the slice's kit
and by the verdict. Dump main's tree with the SLICE's kit and gate with that kit, from the
slice's worktree (`cd <worktree>/mtg-utils`): move main's old baseline aside (`mv
<root>/baselines/<tree> <root>/baselines/<tree>-oldkit`; `cleanup` removes it later),
`uv run proof-kit baseline main` (about 20 minutes: the slice's kit's full dump of main's
tree, with the coverage rows), then `uv run proof-kit gate <head> <outputs>
<root>/baselines/<tree>`. After the merge, run `land` from main's checkout: the kit it
dumps with is by then main's own.

## Baselines, and adopting an older kit's

`proof-kit baseline <commit>` dumps a merged commit once into `baselines/<tree>/`; it
reports "baseline exists" for a finished one and refuses one dumped by another kit.

`KITHASH` covers the kit's own files, so moving the scripts into the repo changed it, and a
verdict refuses two dumps of different kits. Rather than re-dump every kept baseline (20
minutes each), one proof per old kit is enough: `adopt --prove <old dump> <new dump>`
compares an old kit's full dump with this kit's full dump of the same tree, file for file
once decompressed (`pool.json`, `poolx.json`, `linkvals.jsonl.gz`, `facts.jsonl.gz`,
`lanes.json`, both need files, `scan.json`; `scan.txt` but for its first line, the import
path, and its `done Ns` line; the two `SRCHASH`), and on success records the pair of
(`KITHASH`, `DATA`) stamps in `kit-equivalence.json`. `adopt <old baseline>` then COPIES a
finished old baseline whose stamps are a recorded pair, and whose `MADE` records every
dump file with its sha256, into this root's `baselines/` with this kit's `KITHASH` and
`DATA` and an `ADOPTED` note (its `dump.duckdb` is not copied: rebuild it). `adopt` takes
the dump lock, and refuses an old folder holding `COMMIT` whose name is not the tree of that
commit's `mtg-utils/src` in the checkout (`git rev-parse <commit>:mtg-utils/src`). What it
assumes: an installed baseline's `DATA` never named the bulk (the installed runner's cache
held phase's card-data only, so its `DATA` hashed that alone), so `adopt` takes an old
baseline to have been dumped over the bulk the proof's new dump read, and writes that bulk
into the new `DATA`; it cannot tell a baseline dumped over another bulk (every kept one was
dumped after the real bulk of 2026-11-17 was downloaded). The workers'
statements are the old kit's, so the same code over the same card data writes the same
bytes; any later change to a worker changes `KITHASH` again, and no record names it until
a new proof is made.

Adopting an older kit's baselines under the kit that added `values.jsonl.gz` and the
`boost` / `protection` facts: `adopt --prove` compares `facts.jsonl.gz` with those two keys
taken off the new dump's rows (the older kit's bytes), and `values.jsonl.gz` is in no
comparison (the older dump has none); the adopted baseline then has no values and no
registry facts, and the verdict says "not compared" for them until a baseline is dumped by
the new kit. Whether one dump of main by the new kit (`baseline`, which refuses a folder
the old kit made: move it aside) or one proof is cheaper: one dump is needed either way
(the proof compares the old kit's dump with a new kit's dump of the same tree), so the
dump is the baseline, and adopting pays only when several old baselines are kept.

Two things a NEW root needs to know. It has no `kit-equivalence.json`, and `adopt` reads
only `<root>/kit-equivalence.json`: copy one that holds the proof (the slice root's below)
into the new root first, or `adopt` refuses. And an adopted baseline's `DATA` is the
proof's new dump's, which a root's private cache matches only while the card data is
unchanged: a new phase card-data file changes the `DATA` of every later dump in every
root (`prepare` links it in), and the next `download-mtgjson` (a new bulk or price file)
changes it in every root made after it, or whose old file is removed (an existing root
keeps the data it has); verdicts against an adopted baseline then refuse, as they should
(re-dump it with `proof-kit baseline`).

Reading a same-bytes comparison: `scan.txt`'s last line is the run's time (`done 71s`
against `done 69s`), which is NOT a difference; compare the file past its first line and
that run-time line (as `adopt --prove` does), never past its first line alone. The fix
round 1 file `fix1/same-bytes-22af7594.txt` printed "SAME BYTES: NO" for that line alone,
then explained it; its `adopt --prove` below it PASSED. Proved so far (2026-12-12, in
`~/mtg/tuner-work/cause-graph/impact/proof-kit-in-repo/`): the installed kit of `KITHASH
3e694e66…` (kit v2 as installed on 2026-12-12), so its baselines (`b5c6922c…` and later)
can be adopted. Proved again for the fix round's `KITHASH 2db322af…` (2026-12-12,
`proof-kit-in-repo/fix1/same-bytes-22af7594.txt`: the fixed kit's baseline of main 22af7594
against the installed kit's `cec3182a…`, every dump file identical once decompressed), and
for fix round 2's `KITHASH 4de16ef8…` (2026-12-12, `proof-kit-in-repo/fix2/same-bytes-985080ad.txt`:
the kit's baseline of main 985080ad against the installed kit's `ca88c48a…`, `SAME BYTES:
YES`, `scan.txt` compared past its first line and its run-time line); a
root's baselines adopted under an earlier `KITHASH` of this kit are adopted again from the
installed kit's folders. The installed kit's older baselines (`KITHASH 4a649c6e…`, dumped before
kit v2's tier b) cannot: the installed kit already refused them as baselines, and a
`proof-kit baseline` of their commit re-dumps them.

## The quick mode (in-between checks only; never a merge proof)

The owner's decision ("Changed cards only, full at merge"): IN-BETWEEN comparisons (a
builder's own check, fix rounds, rebases) may recompute the need pages only for the cards
whose dumped values changed against a baseline; ONE full dump stays the gate before every
merge, and every baseline is a full dump.

```
uv run proof-kit quick <source> <out> <root>/baselines/<tree>
uv run proof-kit quick-verdict <root>/baselines/<tree> <out>
```

`quick` runs the dump's first phase without tier b (two tracks: lanes -> scan beside
pool -> facts), then `needs_quick.py` for Commander and Historic Brawl side by side.
**When it pays:** its need step costs roughly `20 s + 2.7 s per need recomputed in full +
0.125 s per dirty linked card`, against about 680 s per Commander shard of a full dump.
Read the `[quick] format ... legal dirty cards N of which linked M linked in full L` line
of `needs.log`: M under about 20% of L pays; about 45% is break-even, and above it the
quick dump is SLOWER. A slice that ADDS a link field makes every linked card dirty (9,850
cards for the `rider` field): run the full dump.

**The guards.** Refused before any step when the head's need code differs from the
baseline's (git blob ids of the four files against the baseline's tree, its folder name
or `--tree`). A seeded sample of about 300 CLEAN linked cards per format (seed 20261212;
seed and size written into `QUICK`) is recomputed through the same statements as the
dirty cards and compared exactly with the baseline's rows: any difference makes the run
"QUICK NOT VALID: a clean card moved, run the full dump" (the stamp's first line;
`quick-verdict` says it first and last). It catches blind spots 1 to 6 below whenever a
change reaches more than a few cards; it cannot help when only a handful move.
UNVERIFIED (a warning, not a refusal): `_analysis/links/impact.py`, `bodies.py` or
`deaths.py` differ from the baseline's; `quick-verdict`'s QUICK READING line is prefixed
with it. `quick-verdict` refuses a quick dump patched from another baseline than the one
passed; its VERDICT line always reads PROOF NOT VALID (no DONE, a quick KITHASH, by
design), and the QUICK READING line under it gives that verdict with exactly those two
items taken out.

**Kept from being taken for a full dump:** it never holds `DONE`; its `KITHASH` is
`QUICK-not-a-full-dump:<kit hash>`, so `dump` and `baseline` refuse to adopt or finish it;
it holds `QUICK` (the baseline patched from, its `SRCHASH` and `COMMIT`, per format the
dirty card and commander counts, the needs recomputed in full and patched, the sample);
`needs_quick.py` refuses a baseline with `QUICK` or no `DONE`, and a `KITHASH` or `DATA`
that differs from the head's.

### How the quick pages are made (`needs_quick.py`)

- DIRTY CARDS: every card whose `pool.json` row (kit v2: with the removal floor's `events`
  and the card's basics), `facts.jsonl.gz` line or `lanes.json` row differs between the
  baseline and the head, or that is on one side only. Kit v2's tier b (`poolx.json`, the
  removal number as the need reads call it, and `linkvals.jsonl.gz`) is dumped by FULL dumps
  only, so a quick dump does not hold it and blind spot 2 below stands for a quick dump; the
  full dump at merge compares it. Together these hold
  every input a page entry reads from the card in today's need reads: its leave, death and
  body links (`facts`), its numbers (`pool`: `bodies`, the removal number), and its signal
  idents (`lanes`: `satisfies` reads `extract_signals`' `key|scope|subject`, the same call);
  its type line is card data (`DATA` must be equal).
- EVERY commander's list of needs is recomputed (`commander_needs`, about 15 s), so the
  commanders' need lists, the distinct needs and their idents are exact, not inferred.
- A DIRTY COMMANDER: its card is dirty or its list of needs differs from the baseline's.
- A need is recomputed IN FULL when the baseline does not hold it or a dirty commander has it;
  every other need is PATCHED: the baseline's rows for clean cards are carried, the dirty
  cards' rows recomputed (one that no longer supplies the need drops off; a new one enters),
  and the page re-ordered over the patched rows.
- No page logic is copied: the script parses `needs.py` and executes needs.py's OWN
  statements in one namespace (the prelude as written; the `linked` comprehension over the
  dirty cards; per function group the loop body's own `fvals`, `rest`, `vals`, `lead`, `sup`,
  `tail`, `page`, `entries` and output statements). The only thing put in between is the
  patch of `vals` before `lead` binds it. The page order reads nothing outside a page entry
  (`lead` is the row's impact, else its strength, then the name), so re-ordering the patched
  rows is exact. The structure of `needs.py` is asserted statement by statement; a change to
  it makes the quick step refuse. `linked` in full (the output's `computed`) is read off the
  head's facts dump (the same three calls), checked on the dirty cards against needs.py's
  own comprehension.
- A report `quick-<format>.json` names every dirty card and why, every dirty commander, and
  the needs recomputed in full.

### The blind spots: what a quick dump cannot see and a full run can

The quick mode assumes a card's need-page row is a function of its dumped values (facts,
numbers, lanes) under the need code of the BASELINE. Each of these breaks that, and the full
run catches each because it recomputes every row of every page from the head's code:

1. A change to what a need's functions return on a card (`need_reads`: `supplies_deaths`,
   `death_impact`, `death_strength`, `kills_gained`, ...; `need_model.satisfies`; the
   `strength` order) that leaves every dumped fact, number and lane alike: only the dirty
   cards' rows are recomputed under the new code; the full run recomputes all of them.
   (Changes to WHICH needs a commander has, or to a need's ident, ARE seen: every commander's
   needs are recomputed, and a need the baseline lacks is computed in full.) Now REFUSED when
   the change is in `need_reads.py`, `need_model.py`, `need_builders.py` or
   `commander_need.py` themselves; a change elsewhere that reaches them is left to the sample.
2. Numbers the pages read with arguments the pool dump never takes. The pool reads
   `impact(card, board, side)` plain; the need reads call `impact` with `blinks=True`, with
   `dies=True`, with `accepts=` a wait's feed test, on the `"any"` side (which goes through
   `impact._each_share`, each player's share added), and `kills_gained` on a board changed by
   the commander's statics (`board_under`). A change that moves only these readings leaves
   `pool.json` alike. Sharpest case: a card whose only counted links are BLINKS is 0 in every
   pool number, so it can NEVER become dirty through its numbers, whatever happens to its
   blink reading. The full run reads them on every card.
3. A board input read only through the need reads (a `Board` field or a `data/*.json` value
   that the three boards' unfiltered numbers do not reach): every card's row could move with
   no dirty card; the full run recomputes them. (An input the pool numbers do read makes the
   affected cards dirty.)
4. A card read that is in none of the three dumps: a need read that looks at a card's trees
   or a crosswalk read directly (need_reads imports `trees_for` and `crosswalk.reads`), not
   through a link, a number or a signal; or a link field `facts.py` dumps only as a `repr`
   that hides it. The full run reads the trees themselves.
5. A need ident (`needs.py`'s `ident`: the functions' names, `repr` of their arguments, keys,
   idents, types, label) that does not hold everything its functions close over: a changed
   argument with an unchanged repr keeps the key, and the clean rows are carried. needs.py's
   own grouping makes the same assumption, so the full run's grouping shares it, but the full
   run still recomputes every card under the head's arguments.
6. The baseline's own correctness: clean rows are carried from it as they are. A baseline from
   another kit or card data is refused; one dumped from a source that is not the true base of
   the change is not detectable here. The merge gate's full run does not depend on it.
7. The facts dump holds only the SHARE-LESS build of the leave links
   (`facts.py`: `card_leave_links(card)`), while the need reads build them for the `"you"` and
   `"another"` shares (`card_leave_links(card, share)`). A change that moves only a share's
   build is seen only where it also moves the plain yours / theirs numbers.
8. Code the page rows run that no dump records: `deaths.feeds(link, wait)` (and
   `need_reads._aimed`) decide which links feed a wait, but are no fact, number or lane. A
   change to them moves rows of clean cards (`deaths.py` differing marks the run UNVERIFIED;
   the sample may catch it).
9. The graveyard-fill need is not dumped at all, quick OR full: `needs.py` keeps only the link
   needs (`LINK_READS`: the death, sacrifice and leaves needs, the board need's kills gained,
   and the sacrifice-lane needs). A change to the fill need (`need_reads.edicts_your_cards`
   and the like) is seen by no kit dump; check it on its own.
10. Not a blind spot, by refusal: a change to `needs.py` (the page order, the rows) changes
   KITHASH, and `needs_quick.py` refuses a baseline dumped under another KITHASH; a change to
   its statement structure makes it refuse too. `needs_quick.py` and `quick.py` are in
   KITHASH since the in-repo kit's fix round 1: an edit to either changes it.


## Coverage (`proof-kit coverage`)

The owner's finish line for the value's data sources (2026-12-15): every ability of every
PLAYED card is COVERED, that is it has a link with a number in some family, its worth is
COUNTED ELSEWHERE, or the refit LEARNS it (decisions 159 to 170); a stated number counts,
counted apart. A one-off census
measured it once (`~/mtg/tuner-work/cause-graph/drafts/coverage-census.md`, checked by
`check-coverage-census.md`); this is that census as a query over every full dump.

**The rows.** After a finished dump (`dump`, `baseline`; or `coverage-rows <source>
<dump>` for a dump made before) the kit runs `workers/coverage.py` on the same source and
writes `coverage.jsonl.gz`, stamped `COVERHASH` and recorded in `MADE`.

**The board.** The numbers are read on the Brawl board; `--board limited|commander` on
`coverage-rows` writes a second file, `coverage-<board>.jsonl.gz` (stamp
`COVERHASH-<board>`), beside the same dump, and `coverage --board` reads it (and the
same board's file of `--against`). Each row and each stamp name the board; rows of another
board are refused (rows from before the stamp are Brawl's). The merge gate writes the
Brawl and limited files. Neither is in
`KITHASH`, and the verdict reads neither: a readout, so a change to the rows' worker
invalidates no baseline, and the existing files of a dump are untouched. One line per card
(every card the bulk holds), one row per ABILITY UNIT: an `AbilityUnit` of a face's
`ConceptTree` (one entry of phase's abilities, a spell's instructions or one mode of it, an
activated ability, a trigger, a static, a replacement, or a keyword's own payload), keyed
`<face>|<index in tree.units>`, the key the card-draw, life, countering and enters links
carry. A row holds the unit's phase tags (effects, statics, costs, every typed tag), its
static, trigger or replacement mode and event, its affected filter, its zone moves,
phase's "CR 702.N" marker of a unit built for a keyword, its parked clauses, phase's
unparsed conditions placed on it, its waits, and for each family the links built from that
unit's own instructions, each with its role (`cost` where it reads a payment of the
ability, else `effect` or a static's `static`), its number on the Brawl board, `state` (`sized`, `unsized` with the
family's word, `no number`), its first count-once word, and `input` (the worst input the
family's own note says the number read: card draw and life note theirs; the mana number
notes the inputs of mana that had a use (`mana_use.link_used`: the use share measured on
limited and so `carried` on the Brawl board, `stated` at an edge; a ritual's share pooled
over adjacent turns to 2,000 turns, carried; a token that spends itself `stated`, its stock
and the hazard's independence being stated; ADR-0070's amendment "mana that had a use:
tokens and rituals"; restricted mana `stated`, the use share times its kind's share of your
casts from `own_cast_rates.json`, while mana only for abilities or for a kind the file has
no row for stays `unsized` with its word: ADR-0070's amendment "mana that had a use:
restricted mana") and a land's tapped entry's, below; the removal and token numbers note none, so their
`input` is empty). A printed keyword is one more
ability of its face; a made token's links go to the unit that makes it; a link that names
no unit (a granted keyword's, a rule's) is listed as `unplaced`.

**The registry** is `FAMILIES` in `mtg_utils/_analysis/links/families.py` (moved out of
the worker on 2026-12-16, ADR-0073's amendment "the value readout", so `deck-tune --values`
reads the same declarations without importing the kit; the coverage rows were byte-equal
before and after the move): one `Family` row per family, its link function, its counted
links and number function (or none, each taking the board), its input reader, its unit
reader, its role reader and, for the value readout, its card-level `read` (the number's
parts, each a `Figure` in its own unit). The row of a card is `families.card_row`, the
TARGET tree's; the worker is its loop, and refuses a target older than the registry (its
rows are made by that checkout's own kit). The classification (`classify`, below) lives in
`_analysis/links/ability_classes.py`, imported by the query. The next family is one row,
e.g. `Family("graveyard", built=lambda card, _side: gm.card_graveyard_links(card))` for a
family whose links carry `unit` and have no number yet; its number joins the row as
`counted=`, `value=` and `read=`. Two families name no unit, so the row places them: a mana link by its ability
key (the key's units, the one typing its verb first), a token link by the units' own token
walk (`deaths.makes_creature_tokens`, the order `bodies.body_links` builds in). A mana link of
an activated ability on a card that itself enters tapped (`enters_tapped`, the wait
`mana_impact._wait` reads) is placed on its face's own unconditional tapped-entry
replacement too (`families._own_tapped_entries`: the tap alone; never on a land face), a
sized row with the word `OWN_ENTRY_WAIT` (ADR-0073's amendment "its own tapped entry").
The protection family (`links.protection`, ADR-0070's amendment "the protection links",
slice P0) has links and NO number (`read` is None: the value readout shows it with no
figure, "no number yet"): its row counts every link and reads it 0 with its kind's word
(`protection.link_word`: "lasting, its own body", "a grant", "one shot", "can't be
countered", "you", "parked clause"), each unsized until the measurement of how a stay ends
by cause (the owner's decision 37), so the uncounted-link table lists them by word; its
units are answers stopped and points of win chance, never added. Ward and the
becomes-target counters keep their countering links, read 0 with the word "protection: the
protection family's".

**The boost family** (ADR-0070's amendments "the boost links", slice B0, and "the boost
number: +1/+1 counters", slice B1) has a number for +1/+1 counters:
`Family("boost", units=(WIN_POINTS, COUNTERS_PLACED), counted=boost_impact.counter_links,
value=..., why=..., note=..., read=...)`. Every boost link is counted:
a counter link the number sizes (`boost_impact.link_boosted`: a counter on another creature
of yours, on each of a group, on itself, entering with them) reads `state` "sized" with its
points of win chance and its input "stated" (what each point adds to the same creature),
the inputs line each with its own status; every other link reads 0, `state` "unsized", with
its word: a counter link the number leaves unsized its own (`boost_impact.WORDS`: an X, a
counted or doubled amount, a keyword counter, a shrink, a move, a narrowed pick, a thin or
cell-less narrowing, a conditional placement, an Aura's or Equipment's bearer, a granted
ability's, each creature entering, an unread body, no creature), any other its word by kind (`boosts.link_word`: anthem, attached, keyword,
one turn (unsized until measured), protection, haste, a static on itself, a shrink,
perpetual, parked clause, held unread, a token's, other). A unit whose only links are
unsized boost links is class Z, its reasons ("boost: anthem") listed in "A link no number
counts, by family and status word". The readout shows the points (stated) and the
counters placed beside, INFO (`COUNTERS_PLACED`), never added.

**A land's tapped entry** (ADR-0070's amendments "the price of a land entering tapped" and
"a tapped land is priced as played, and a shock land pays its life"): the mana row's links
include each land-drop face's `tapped_entry` link, keyed to the replacement that taps the
land as it enters (its ability key, so the worker places it on that unit). Its number is
the AS-PLAYED price of one mana less than the land drop (negative; its size the row's
`value`), sized only for a land that always enters tapped, and the row notes its input
(`mana_impact.tapped_entry_status`: `carried` where the price reads own turn 1's measured
cell, a kind with a tapped drop on turn 1 (ADR-0070's amendment "a tapped land's turn one
is measured"), `stated` where it would read use(1); else measured on limited and so
`carried` on the Brawl board), so that replacement is A. A land whose tapped entry has a condition or a rule (a
check, fast, slow, reveal or bond land) reads 0 with the word "as played: measured only for
a land that always enters tapped", a land whose own text takes a land as it enters (a
bounce land: slice A4's) and a behold land with theirs: each such replacement is Z. A shock
land's mana link reads 0 with the owner's decision 2's word, and its replacement carries
the life family's sized `pay` link (surface `replacement`: `life_impact.entry_payment`,
input `stated`, the land-drop share being stated), so that replacement is A by the life
number. The land's {T} ability stays the land drop (G): a tapped dual or a shock land is
covered resting on the land drop.

**The count of noncreature removals** (ADR-0070's amendment of that name,
`noncreature_impact`): the leave row's counted links are the removal number's and, beside
them, the leave links it does not count because they name no creature
(`noncreature_impact.counted_links`: an opposing artifact, enchantment, planeswalker,
battle or land an effect can take, every narrowing one the supply reads), in the built
order. Such a link's value is its events on the Brawl board (every kind and the artifact
or enchantment creatures it takes, added), its input the part's status (`carried` off
limited's board, `stated` where one target is split over kinds the supply measures
apart, or a one-shot read at its ordinary cast turn: a floor); on the Brawl board a
sweep reads 0 with "unsized: a sweep's count is limited's alone" and a battle alone with
"carried: battles carry nothing"; an `Or` arm whose own narrowing the links drop
(`DeathLink.arms_dropped`) leaves its kinds, or the whole link, unread. Damage to a
planeswalker or battle and a narrowing the supply cannot read take its own word. Every
other leave link neither number counts says what it is by its own facts
(`families._leave_left`, the registry's `left`; ADR-0073's amendment "the leave words"):
the cleanup of the card's own tokens, the card turning to its other face, a blink (no
number yet), the card returned to its owner's hand, the card's own end, a permanent of
yours given up, takes nothing on this side, else "not counted"; each begins "not
counted: ". A link the removal number counts keeps its reading (its noncreature
alternative is no coverage of its own).

A family whose number reads the card as a whole is a row of `CARD_FAMILIES` (its name, a
reader of the card's row and its readout `read`). The first is the creature body (`body_presence.presence`, on the
Brawl board): a printed creature's body has no ability unit, so the card row carries it as
`body` (its face, its number, its status measured / carried / unread, its kind, why it is
unread, whether the kind reads flying or reach), and the classification makes it ONE row
of its own, kind `body`, per creature card (the front face: a vanilla creature is one
covered row), its family named `presence` (the token links are `body`). A sized body is A, its input the number's status (`carried` off limited's
board, printed apart as stated is); an unread body (a drawback, a star or X size, a
Vehicle) is Z with its reason word. The body's kind reads flying and reach, so a Flying or
Reach keyword row on the body's face is covered by the body where the body is sized. The
body number also prices the measured keywords (body slice 2: `body_presence.keyword_columns`,
the number's own set, carried by the card row as `body.keywords`, each with its input:
stated where a turn the copy can be out reads a "no rate offered" band at its cautious end,
else the body's status), so a Menace, Deathtouch, Trample, Vigilance, Lifelink, First
strike, Double strike or Defender row on a sized body is covered by the body too (printed
lifelink by the owner's "measured figure alone"; a lifelink the card grants is another unit's
row and stays the life family's). Printed haste on a sized body is covered by its
arrival-turn attack (body slice 4: `body_presence.arrival_attack`, in an opponent's life
points; since body slice 4b its input is the attack's own status: its measured arrival rates,
measured on limited and carried on the Brawl board the query reads (since body slice 4c
the rates carried on that board's own arrival: "own timing, carried worth"), stated for a
menace body, whose blocked share is a rule over two measured rows); so is a haste on a body left unread only
because it sacrifices itself after the attack (`body.arrival`). A haste that attack prices at 0
(defender, power 0, entering tapped) or leaves unread (infect; a sacrifice as it enters or on
its own attack) is Z with that rule's word, and every one of those keywords on an unread body is
Z with the body's reason word (`body.keyword_reasons`). A keyword the
card only names counts as printed: phase's keyword list is the record's and the tree cannot
tell them apart (the body slice 2 amendment's stop).

**The classification** (`_proof_kit/coverage.py`, `classify`: a pure function of one
card's rows) puts each ability in the first class that applies:
- **R** a rule of the card's type, no ability of its text: a replacement putting the
  counter its type's own rule gives on the card itself (CR 715.3a, "Each Saga without read
  ahead has the intrinsic ability 'This Saga enters with a lore counter on it.'"; 306.5b, a
  planeswalker's loyalty; 310.4b, a battle's defense); and a Siege's exile (CR 310.12b,
  "Sieges have the intrinsic ability 'When the last defense counter is removed from this
  permanent, exile it, then you may cast it transformed without paying its mana cost.'",
  the trigger phase builds for it). Excused; the chapters are the
  abilities. An Aura's Enchant line is not here: it is an ability of the card's text, on
  the no-value list (N5).
- **A** a sized link reading the ability's own effect (not a payment of it); a count-once
  number counts (`A-once`). Its input is the WORST of the sized links it rests on.
- **G** the land drop: the ability's only links are a land's own mana, which reads 0 by
  the mana number's definition (mana beyond the land drop): EVERY own-effect link of it is
  the land drop, and it types nothing beyond mana, a search, a move and a shuffle (Field of
  Ruin's destroy, Maze's End's win, an untap or counters make it Z). Told by the mana link's own
  facts: a `mana` link of a land face (`land_source`, no transformed back face), or a fetch
  land's `land` link whose same use gives up a land (`lands_lost` at least 1: the land
  found stands for the land given up; the coordinator's G185); either only where it reads
  0, a search netting a land beyond the drop being sized. Covered, its own column.
- **Z** a link no number counts yet: not counted, 0, or a status word (life's "combat: a
  later design"). Uncovered, its own line, and a table by family and status word with the
  top cards by play weight (the output's "A link no number counts").
- **L** links only of a family with no number yet. Uncovered, its own line per family.
- **B** a payoff wait with no link of its own (a wait on the card's own death or leaving
  is no payoff wait).
- **D** the parser: a parked clause, an unparsed quantity or condition, an empty unit, no
  trees.
- **W** learned: the refit takes its worth from games, by kind (`data/learned_lines.json`).
  A covered card is **READ**; **PRICED** when every line also has a worth today; a read line
  with none is learned or **OWED** (a number of our own to make: the extra cost, the earlier
  cast, the worth of a creature put into play, a back creature).
- **N** counted elsewhere (its carrier named in `COUNTED_ELSEWHERE`), from the old list (2026-12-15; N5 and N6 by his
  picker of 2026-12-16; N7 and N1's own end by decisions 62 and 63 of 2026-12-18; N17 by decision 71): N1 a
  restriction on the card itself (`CantAttack` / `MustBlock` and the like on a permanent
  itself, and defender; never evasion, never a spell's rule for the game; and the card
  ending its own stay, a unit whose leave links all say "the card's own end"); N2 a kicker
  or additional-cost line; N3 a spell's own "Exile this card" line; N4 madness's
  discard-replacement half; N5 an Aura's "Enchant ..." line (its keyword row); N6 "As it
  enters, choose ..." (a replacement that types nothing but the choice); N7 the card
  turning to its other face (a unit whose leave links all say so); N17 a conjured card's
  prismatic rider ("it / that card / the duplicate perpetually gains prismatic" after a typed
  conjure or draft of the same unit: the recovery mark `ConceptNode.no_value`). N7 and N1's own end
  hold only where the unit types nothing but that move (`ability_classes._only_the_move`:
  the links' verbs, the glue, a delayed trigger, an optional payment, a keyword's own
  counter; no parked clause); beside other links such a link is no reason of a Z.
- **U** needs a reading, uncovered in a class of its own: changeling (U3, waits on a
  plan-value reading). ("Can't be countered", U4 until slice P0, is a protection link
  now: class Z with its word.)
- **E** the rest, by phase's names; and one row for each other way to cast a face that no
  keyword names (phase's `casting_options`: Force of Negation's pitch cost), uncovered until
  a family reads it.

A card is COVERED when every ability is A, G, R or N, one is A or G, and no covered ability
holds a parked clause; "the land drop" where one rests on G; PARTLY with some A or G;
UNREAD with none. A parked clause is counted wherever it sits: in the parser's share, and
inside a covered ability it keeps the card from counting as covered (the work list's "D1 a
parked clause inside a covered ability"). A keyword is one ability: a duplicate phase lists
is dropped; a keyword its own unit carries gives that unit its links, the unit told by
phase's "CR 702.N" marker against CR 702's section (`KEYWORD_SECTIONS`), by a typed tag
naming it ("Cycling", "NinjutsuFamily", "GiftDelivery", "Plotted"), or, for a keyword left
over, by a unit phase built with no description and no mark (unearth, embalm, spree's modes,
level up; never a land's plain mana ability); partner with's own trigger (a search for the
named partner) and mobilize's attack trigger (its tokens and their delayed sacrifice, CR
702.181a) carry their keywords. Known still counted twice: escape (Escape Velocity:
phase gives the escape cost no unit of its own a structure can tell) and the other keywords
phase types with no unit and a description of their own. Reconfigure
stays three rows: CR 702.151a "Reconfigure represents two activated abilities", and the
702.151b static is the third (the tree marks only the static). `Rules.census()` is the
census's own definitions over the same rows.

**The meter.** The headline opens with three lines a side: READ, PRICED and OWED (share of
play and cards; OWED counts read cards holding an owed line). "Read and not priced" lists
the nonland kinds with their cards and play weight, the learned kinds first, then the owed
ones. The gate prints the same lines for the played pool and for limited's
(`--board limited` on limited's pool).

**The query.** `proof-kit coverage <dump> --pool <pool>` prints the headline (nonland and
lands apart: covered / the land drop / partly / unread / other, cards and play weight; the
covered cards by their WORST input, each ability the worst of the links it rests on, stated
apart; the line of the abilities whose link no number counts yet; and a line per family
with links and no number yet), the work list by class with its "alone"
counts (the cards this class alone keeps from covered), the parser's share, the abilities
by class, and the links on no unit. `--against <dump>` lists which cards changed class and
how much play weight (say it at every merge: the base's baseline against the merge's);
`--attribute` puts the census's rules beside the corrected ones and attributes each
difference: (c) the census's rules on these rows against the census's own classes (the
pool's `card_class` column), (a) the check's corrections and the lines counted elsewhere, (b)
the families landed since. The pool is private data (the census's `pool.parquet`, derived
from Untapped: `name`, `play_weight`, `is_land`) and stays outside the repo; a `.parquet`
pool is read by pyarrow where importable, else by a DuckDB script
(`duck/pool_rows.py`, by `uv run --script`); a `.jsonl` or `.csv` one needs neither. With no pool it reports over the whole bulk, each card weighted alike.

**What the families must expose.** Three things the rows need are not public in
`_analysis/links/`, so the worker works round them (and the backlog lists them for a links
slice): `ManaLink.unit` (a mana link names only its ability key, shared by every {T}
ability of a face: placed by key, verb and order) and `BodyLink.unit` (placed by repeating
the token walk the token links are built by); and an input note on the removal, mana and
token numbers (`note=`, as card draw's `link_draws` and life's `link_moved` take, or a
per-link status as `graveyard_impact.input_status`): without it their numbers are
`unknown` in the measured / stated split, which today covers card draw, life and graveyard
moves alone.

**A link no number counts yet; has facts, no number yet.** The headline's own lines for
classes Z and L: the cards holding a Z ability (their play weight, and how many would be
fully covered once their numbers counted them), and per family with links and no number
(cost changes, `cost_changes`) the same: what each pending number is
worth. The enters family has a number since the arrivals number's slice A1
(`arrivals_impact`): every enter link is counted, its value on the Brawl board the
arriving creatures' presence (points) where it has one, else its largest event part
(cards), its input the part's status (the supply carried, the presence stated: the kind
mix limited's, read low); a one-shot reanimation or each-player put from a graveyard is
sized, and since slice A2 (ADR-0070's amendment "the arrivals number: repeating
reanimation") a repeating one too, its uses by the shared machinery and capped by what
the graveyards hold (the supply's mean as each copy arrives plus its refill a round);
every other enter link reads 0 with its word (the card a trigger watched, a card
returning itself, its own exile, a leyline, a library put, a card in hand to put). The countering family has a number since the counter number's slice C1
(`counter_impact`): every counter link is counted, its value the MEASURED stops on the
census's Brawl board, each link the number does not size with its own word (protection, no
value, unread, an ability or returning counter, a counter used after its permanent's cast,
narrowed arms). Since slice C2 (ADR-0070's amendment "the counterspell number lifted") a
counter cast from the hand of the HARD, NARROWED (a creature counter), SOFT or MODAL group
reads limited's read LIFTED to Brawl and Commander by the model's ratio, its input stated; a
PERMANENT counter ("unsized: not lifted: a counter on a permanent (A2.1d)") and a card whose
first castable turn is not its mana value ("unsized: not lifted: its first castable turn is not
its mana value": convoke, a pitch, foretell, a cost reduction of its own) read 0 there. The cost family has a
number too (`cost_impact.mana_saved`): every cost link is counted, its value the largest of its
parts in mana on the census's Brawl board, the input noted by the part's own status: since
ADR-0070's amendment "the cost-change number reads your own casts as measured", a measured kind
of spell (yours, and the opponents' for a tax on them or a symmetric reducer's gift) reads the
own-cast file (`data/own_cast_rates.json`, measured on limited, so CARRIED on Brawl), a colour's
no-deck stand-in carried, a narrowing no kind measures the cast-trigger groups (stated); a link
it leaves at 0 gives `cost_impact.link_status`'s word (its own arrival, an ability's cost, a
card-name choice, an Aura on a player or a static line of an instant or sorcery held, a
kind the opponents' casts are not measured for). The Z and L lines overlap each other and sit inside partly and unread: never add
them to the table (the headline and `--summary` say so, with the overlap's count).
`--attribute` also breaks down the lands the
census's rules call covered and the corrected ones do not, by cause, ten lands each.
`--summary` is one screen for the merge log: the headline with its Z and L lines, the top
ten of the work list and, with `--against`, the cards and play weight that changed class
and the from-to table with its top cards.

**What it costs, and its known answer (2026-12-15, main c3e1054c's link code;
`~/mtg/tuner-work/cause-graph/impact/coverage-rows/`).** The rows add one step after a
full dump: about 70 s (35,447 cards, 53,421 units; its peak memory not measured), against 624 s for the dump's
two phases (400 s and 224 s, as the baseline's), and 3.3 MB (`coverage.jsonl.gz`) against
about 130 MB of dump files; `verdict` against main's baseline `504513d5…` says nothing the
tuner reads moved (`KITHASH` and `DATA` equal). `proof-kit coverage --attribute` with the
census's pool: the census's rules read off the rows give 26.8% of the played nonland cards
covered (2,986) and 35.3% of play weight, against the census's published 26.5% (2,958) and
35.0%; the 36 cards between (0.003 of play weight) are each named in
`known-answer/c-explained.md`: 22 a census coding fault (`(unit_index or -1)` read a leave
link on a face's first unit as no unit: 86 of its 113 unattributed links), 3 mana links
keyed `alt:` it placed nowhere, 2 links of the parked-mana slice landed since its baseline,
and 9 where the census's description-word test and the replica's structural one disagree
(in 7 of them the replica misreads: "lands you control enter untapped" and "creatures your
opponents control enter tapped" are no restriction on the card itself; the census's word
test was right). The corrected rules then (c3e1054c): 28.1% of cards (3,135) and 35.8% of
play weight covered; with the graveyard-moves family (r2, main d07f5675): 28.5% (3,179) and
36.3%; lands 51.9% (the census's 82.3%: "enters tapped" left the no-value list). Both
counted an ability with an unsized link as covered, and a land's own 0 mana: the fix round
of 2026-12-15 (classes Z and G), the owner's rulings of 2026-12-16 (fetch lands are the
land drop, the coordinator's G185; N5 and N6 on the no-value list) and the review's last
two fixes give, on main 33fbdbc9's link code (`r4/` rows): nonland covered by a number
26.5% of cards (2,950) and 33.6% of play weight (stated 17.7, unknown 15.7, carried 0.1
points); a link no number counts 882 cards (9.2%), facts and no number 1,184 (12.0%), 66
cards in both, all inside partly 40.0% and unread 26.4%. Lands: covered by a number 1.0%
of play weight, the land drop 49.9%, partly 46.3%, unread 2.9%. Each card that changed
class in the fix round is attributed to its item in `r3/attribution.txt`. With the creature body
(main b1e81d10, `r5/`): nonland covered 29.2% of cards (3,256) and 35.5% of play weight
(stated 18.7, unknown 16.6, carried 0.2 points), partly 51.1%, unread 13.4%; a link no
number counts 1,156 cards (10.9%), facts and no number 1,184 (12.0%), 80 in both. The body
covers 324 pool cards newly (274 of them with ladder weight; the body slice's own census
said 324), and takes 18 off covered: copies and shapeshifters whose printed body is 0/0 or
a star (Clone, Phantasmal Image, Death's Shadow), now Z with their reason word. Lands as
before.

## The DuckDB tables

One dump folder as DuckDB tables, so "which cards ...", "what moved ..." and "which pages
hold ..." are queries over facts already dumped, not a new script that loads the card
pool. Built from the dump's own files ONLY: no repo import, no card pool, no cache,
nothing re-derived. The scripts (`_proof_kit/duck/`) are PEP 723 scripts that `proof-kit`
runs with `uv run --script`, so `duckdb`, `polars` and `pyarrow` stay out of this
package's dependencies (ADR-0072). Each script names them at one exact version (a test holds all of them to it), since `uv`
fetches them the first time without asking.

```
uv run proof-kit duck-build <dump>              # -> <dump>/dump.duckdb (about 15 s, 2.5 GB peak, 61 MB)
uv run proof-kit duck-build --check <dump>      # does the database still match the dump's files?
uv run proof-kit duck-query <dump> "SELECT ..." # read-only; tables unqualified
uv run proof-kit duck-query a=<dump1> b=<dump2> "SELECT ... FROM a.cells x JOIN b.cells y USING (name, board, cell)"
uv run proof-kit duck-diff <dump1> <dump2>      # the verdict's counts and the detail behind them
uv run proof-kit duck-proof <dump>              # rebuild every dump file from the tables, compare bytes
```

`verdict` stays the gate: `duck-diff` reproduces its counts and shows what is behind them,
but the VERDICT line a scoring run is decided on is `verdict`'s. The database is built as
a temporary file beside the dump and renamed when complete; writing it into a dump folder
changes nothing the kit reads (no stamp reads it, `dump` re-runs only a step whose named
output is missing).

### Tables (row counts: baseline `dd208ce1…`, main 40cf5d5c)


Every card key is `name`: the key `pool.json`, `lanes.json` and the need pages use, and
`facts.jsonl.gz`'s `name` (`CardPool.by_name`, one card per oracle_id; a two-faced card is
`"Front // Back"`). Where each column comes from is the script that wrote it; read it there.

| table | ONE ROW is | rows | from |
|---|---|---|---|
| `cards` | one card of the dump | 35,447 | (kit v2) `type_line`, `mana_value` (the record's `cmc`), `legal_in` / `restricted_in` (the formats whose `legalities` entry is `legal` / `restricted`): `pool.json`'s `card` (`poolall.py`'s `basics`; NULL in a dump made before v2); `linkvals_line` (line in `linkvals.jsonl.gz`); `pool.json` `legal` (Commander legality only) and its diagnostic `facts` lists as `removal_facts` / `mana_facts` / `draw_facts` (`poolall.py`: condition facts its counted links carry); `facts_line` / `facts_legal` (line in and `legal` of `facts.jsonl.gz`); `lanes.json`'s `cc` list as `own_land_colors`, `mana_source`, `color_sources`, `is_land`, `is_creature`, `land_fetch_profile` and its `tuner` list as `makes_tokens_repeatedly`, `limited_closer_reason` (`lanesall.py`; `mana_source`, `land_fetch_profile` and `limited_closer_reason` are the `repr` text as dumped); `n_signals`; `in_pool` / `in_lanes` flags |
| `cells` | one card x board x cell | 744,387 (v1); 1,595,115 (v2) | `pool.json` (`poolall.py`): board `limited` / `brawl` / `commander` (`impact.BOARDS`); cell `theirs` / `yours` (`impact(card, board, side)[0]`), `mana` (`mana_made`), `bodies` (`impact.bodies`), `gained` (`cards_gained`) in `value` (DOUBLE), and `removal_row` (`labels.removes_for_a_row`) / `wipe_row` (`labels.sweeps_for_a_row`) in `answer` (BOOLEAN). Kit v2 adds `events` (`pool.json`, every dump: `roles.removals_a_game(card, board)`, the card's events toward the removal row's floor, BEFORE the deck's sum is scaled by the share a game sees) and, from `poolx.json` (`poolx.py`, FULL dumps only), the removal number as the need reads call it, `any` (`impact(card, board, "any")`), `theirs_dies` / `yours_dies` / `any_dies` (`dies=True`), `theirs_blinks` / `yours_blinks` / `any_blinks` (`blinks=True`) |
| `cells_wide` (view) | one card x board | 106,341 | `cells` pivoted: `theirs, yours, mana, bodies, gained, removal_row, wipe_row` and, in a v2 dump, the eight v2 cells (a database built from a dump made before v2 has only the seven) |
| `family_values` | one figure (or one unsized word) of a family on a board | (every dump; `values.jsonl.gz`, `values.py`) `ord` the row's place in the card's list, `board`, `family` (the readout's label), `part`, `unit`, `value` (DOUBLE, NULL on a word row), `status`, `info`, `words`; a card's `errors` are `dump_errors` rows (`file = 'values.jsonl.gz'`, `field` the error's place); `cards.values_line` its line. Example: what a family says on one board, `SELECT family, count(*) n, sum(value) total FROM family_values WHERE board = 'limited' AND NOT info AND value IS NOT NULL GROUP BY family ORDER BY family`; across two dumps, `duck-query a=<d1> b=<d2> "SELECT x.name, x.family, x.part, x.value, y.value FROM a.family_values x JOIN b.family_values y USING (name, ord) WHERE x.board = y.board AND x.value IS DISTINCT FROM y.value"` (the card's rows in the same order, so `ord` pairs them while no figure was gained or lost) |
| `link_values` | one COUNTED link x board x side | 95,844 (main fc83b18a) | (kit v2, FULL dumps only; empty for a quick dump) `linkvals.jsonl.gz` (`linkvals.py`, whose docstring names the function behind each cell): `family` `removal` / `draw` / `mana` / `body`; `side` `theirs` / `yours` on removal rows (the share the number builds them on, `impact.side_share`), NULL on the other families (their numbers have no side); `idx` the link's position in `facts.jsonl.gz`'s list of its family (`links.idx`; family `removal` is `links.family = 'leave'`), the same link where `aligned` (removal only: the share's build has the share-less build's length); `key_face` / `key_ability` (`impact.sum_key`: what `sum_by_ability` adds over; NULL on body rows); cells in DOUBLE columns, NULL where the family has no such cell: removal `value` (`impact.card_link_impact`), `once` / `again` (`impact.once_and_again`; `again` NULL where there is no repeating reading), `per_use` (`impact.card_per_use`), `uses` (`impact.uses` at `card_per_use`'s arguments: the PLAIN reading's count); draw `gained` / `taken` / `filtered` / `worth` (`draw_impact.link_draws`) and `uses` (the plain profile's sum); mana `value` (`link_mana`), `once` / `again` (`link_once_and_again`); body `value` (`impact.body_worth`), `chance` (`impact.body_chance`). `int_cells` names the cells whose dumped value was an int (for the byte-exact rebuild) |
| `links` | one link: card x family x index | 35,903 | `facts.jsonl.gz` (`facts.py`): `family` `leave` (`deaths.card_leave_links`), `death` (`card_death_links`), `draw` (`draws.card_draw_links`), `mana` (`mana.card_mana_links`), `body` (`bodies.card_body_links`), `boost` and `protection` (the registry's `built` entry of each, `links/families.py`; absent from a dump made before them: `meta` `facts.registry` lists the ones a dump holds); `idx` the position in that card's list; on leave rows `removes`, `sweeps`, `makes_you_sacrifice` (the `labels` functions of that name, per link). Then EVERY field of `DeathLink` (deaths.py), `DrawLink` (draws.py), `ManaLink` (mana.py), `BodyLink` (bodies.py), `BoostLink` (boosts.py), `ProtectionLink` (protection.py) as a column, typed (below) |
| `waits` | one wait: card x index | 1,754 | `facts.jsonl.gz` `waits`: `kind` `death` (`deaths.unit_death_waits`) / `leave` (`unit_leave_waits`), `pays_off_your_sacrifice` (`labels`), every field of `DeathWait` (deaths.py) |
| `labels` | one card | 35,447 | `facts.jsonl.gz` `labels`: `is_removal`, `is_sweep`, `is_sacrifice_outlet` (`labels.py`), and the counts of the two lists below |
| `labels_outlet_links` | one link `labels.card_outlet_links` lists | 1,301 | the same `DeathLink` fields as `links` (they repeat a card's leave links; NOT in `links`) |
| `labels_payoff_waits` | one wait `labels.sacrifice_payoff_waits` lists | 136 | `DeathWait` fields (they repeat `waits`; NOT in `waits`) |
| `link_fields` | one column of the four tables above | 247 | which field a column holds, its `kind` and SQL type, the `groups` (families, or wait kinds) it holds, and how many values / how many None |
| `lanes` | one card x distinct signal string | 196,362 | `lanes.json` `signals` (`lanesall.py`: `extract_signals`, `key|scope|subject|confidence|text`, a sorted set): `signal` (the whole string), `lane` (`key|scope|subject`, the repo's "signal key", e.g. `sacrifice_outlets|you|`), `key`, `scope`, `subject`, `confidence`, `text` (the split is at the first four `|`; the text can hold `|`); `idx` its position |
| `needs` | one need page: board x need | 845 (503 + 342) | `needs.json.gz` (board `commander`) and `needs-brawl.json.gz` (`historic_brawl`) (`needs.py`): `need_key` (the dump's own key, a JSON string: stable ACROSS dumps), `need_no` (its position in the file: stable only WITHIN one dump), `label`, the key's parts: `predicate` / `weak` / `strength` / `breadth` / `impact` (the need's function names, with `_args` / `_kwargs` as dumped), `keys`, `idents`, `types`, `key_label`; `page_len`, `n_values` |
| `need_pages` (view over `need_page_rows`) | one need x card with a values row | 2,862,608 | the page entry: `place` (1-based on the page; NULL off the page), `part` (`supplier`: satisfies; `weak`: the weak tail; NULL off the page), `satisfies`, `weak`, `strength` (list), `breadth`, `impact`, with `need_key` and `label` from `needs` |
| `commander_needs` | one commander x need, in its order | 1,822 (1,053 + 769) | the files' `commanders`: `board`, `commander`, `idx`, `need_key` |
| `meta` | one stamp or count | 17 | `SRCHASH`, `KITHASH`, `DATA`, `DONE`, `QUICK`, `COMMIT` (each present only if the file is; `value` stripped, `raw` exact), `needs.<board>.computed` / `.entries` / `needs.<board>` (`dumped` or `not dumped`), cards per file, `built_at`, `built_by` (the builder's sha256), `duckdb`, `dump_dir` |
| `files` | one dump file read | 11 | name, bytes, sha256, mtime (what `--check` compares) |
| `scan`, `scan_text` | one table x section x key of `scan.json`; one line of `scan.txt` | 170; 55 | `tablescan.py`, stored as written (JSON values); `verdict` stays their reader |
| `dump_errors` | one LOOSE / ERR value the dump holds instead of a list | 0 | `facts.py`'s `guard`, `lanesall.py`'s `safe`: card, file, field, message |

**How a link field is typed** (`duck_build.classify`; `link_fields.kind`). `facts.py` writes
every scalar of a link as its Python `repr` (`"'yours'"`, `"True"`, `"None"`, `"3"`), a list
or tuple as a list, a dataclass or named tuple as a dict, a set as a sorted list of reprs. The
build parses each repr back (only where re-`repr` gives the same text) and types each column:
`bool` / `int` / `float` / `str` (NULL is the dump's `None`), `list:<type>`, `num` (ints and
floats mixed: `lands_lost` and `lands_untapped` are a DOUBLE plus `<col>_is_int`), `json` (the
decoded value as JSON: `branch`, a list of `outcomes.Branch` dicts with their `group`;
`counter_uses`, None / an int / a string / a `supplies.Refill` dict; `spends`, a list of
`[supply, count]`; `animation`, None or `[mana, word]`), and `raw` (a value that is no Python
literal, kept as the dump's JSON text: none today). A field whose kind differs between families
gets one column per kind (`narrowed`: "Before you query" 13). Field names are kept; `cast`,
`to` and `window` are SQL keywords: write `"cast"`, `"to"`, `"window"`.


### Before you query

1. **One dump = one source tree.** `meta` names it (`SRCHASH`, `COMMIT` where the folder has
   one: the baselines `ef04…` and `dd20…` have none; they are main b0eb92c6 and 40cf5d5c). A
   question about another tree needs that tree's dump and its own `proof-kit duck-build` run. If the
   dump folder changed after the build (a quick dump finished, a file rewritten),
   `proof-kit duck-build --check` says STALE; rebuild.
2. **A card with no link has no `links` row; a card with no signal has no `lanes` row.** Count
   from `cards` with a LEFT JOIN when "no link" must count as a row.
3. **Need pages hold only the cards `needs.py` computed**: cards with a leave, death or body
   link (11,235 on Commander, 5,759 on Historic Brawl; `meta needs.<board>.computed`), and of
   those only the rows it kept: a card that satisfies, is weak, or has a non-zero impact. A
   card absent from a page has no row, not a zero. `place` NULL = a kept row that is on no
   page (an impact with neither satisfies nor weak): 56,492 rows on Commander. Each page holds
   only the Commander-legal cards (Historic Brawl-legal on its board); `cards.legal` is
   Commander legality only.
4. **A label is not a need.** 167 Commander needs share the label "token maker consumers".
   Key a page by `need_key` across dumps (`need_no` differs between dumps), by
   `(board, need_no)` within one.
5. **NULLs.** `cells.value` is NULL on the two row answers, `cells.answer` on the five
   numbers. In `links`, a column is NULL when the link's value was `None`, when the field
   does not exist in that family (`link_fields.groups`), or when the field is in the row's
   `absent` list. `absent` is NOT empty: on every one of the 35,903 `links` rows it lists
   exactly the fields of the OTHER families, the ones no link of the row's family has (64 on
   a leave or death link, 65 draw, 86 mana, 111 body, on `dd208ce1…`), so "`absent` is
   non-empty" picks every row and a field in it is NULL for the family reason already; test
   a field's presence with `link_fields.groups`, not with `absent`. `removes`, `sweeps`,
   `makes_you_sacrifice` are NULL on every non-leave row. `''` is a real value (no rider, no
   step), distinct from NULL. `need_pages.weak / strength / breadth / impact` are NULL where
   the need has no such function. `cards.n_signals` and the `cc` / `tuner` columns are NULL
   where `dump_errors` holds that card's error.
6. **`links.card` is the link's own field: the FACE name** (Aclazotz, Deepest Betrayal on
   "Aclazotz, Deepest Betrayal // Temple of the Dead"); `links.name` is the dump's card. They
   differ on 1,475 links; on 3 the face is not in the name (Artist Alley's links say
   "The Art of Magic").
7. **Links are compared by index**, as `proof-kit verdict` and `proof-kit cmp` do: a link inserted into a
   card's list shifts every later index, so a "changed" later link may be an unchanged one
   moved. `proof-kit duck-diff` reports `<added>` / `<removed>` beside the field changes.
8. **`labels_outlet_links` / `labels_payoff_waits` repeat links and waits** under a label;
   counting cards by link family, use `links` alone.
9. **`lanes` is one row per distinct signal string**: one card can carry one lane twice
   (`high` and `low`, or two texts). Count `DISTINCT name`.
10. **What the tables do NOT hold**: card text, colours, the concept trees, the scoring
    decks, anything a script computes beyond what the dump wrote. Since kit v2 they DO hold
    the type line, mana value and the formats a card is legal in (`cards`; NULL in a dump
    made before v2), the removal floor's events (`cells`), and each counted link's own number
    (`link_values`), but not every piece a number is built from: `linkvals.py`'s docstring
    lists what only a private function reaches (the "any" side per link, the weighing of
    outcomes over a card, the mana number's uses). `per_use * uses` equals a removal link's
    `value` only where the link has one plain reading (`uses` is the plain reading's count;
    the number reads the card's own stay, an X, a count, routes and the count-once ceiling). For card text use `proof-kit card`; for the rest,
    the code. A planeswalker shows only as links with a non-NULL `loyalty`.
11. **A page's order is `needs.py`'s lead, and it is often the NAME.** Suppliers first, then
    the weak tail, each by `impact` descending where the need has an impact function, else by
    `strength`, else by name: 336 of the 845 needs have neither, so their "top 10" is the
    first names in the alphabet (Q8's second query shows it: A Little Chat, Abhorrent
    Overlord, Abjure ...). Read `needs.predicate` / `impact` / `strength` before calling a
    place a rank. So a "top N" over all pages is no ranking: tell the ranked pages from the
    alphabetical ones first (`needs.impact` / `needs.strength` are the need's function names,
    NULL where it has none; on `dd208ce1…`: Commander 319 by impact, 184 by name; Historic
    Brawl 190 and 152; none by strength), and count places on the ranked pages only. Even on
    an impact page, rows of equal impact (often 0) are in name order. On D (the fence carries
    no `sql` tag, so a runner of the ```sql blocks runs only the worked queries):
```
SELECT board, CASE WHEN impact IS NOT NULL THEN 'impact' WHEN strength IS NOT NULL THEN 'strength'
                   ELSE 'name' END AS ordered_by, count(*) AS needs
FROM needs GROUP BY ALL ORDER BY ALL;
SELECT p.name, count(*) AS ranked_pages_top10 FROM need_pages p JOIN needs n USING (board, need_key)
WHERE p.board = 'commander' AND p.place <= 10 AND (n.impact IS NOT NULL OR n.strength IS NOT NULL)
GROUP BY p.name ORDER BY ranked_pages_top10 DESC, p.name LIMIT 8;
```
12. **DuckDB 2.x lambdas** are `list_filter(l, lambda x: x > 0)` (the old `x -> ...` is an
    error). Use `proof-kit duck-query` (2 GB, 4 threads) or set `memory_limit` yourself: every query
    below takes milliseconds.
13. **`narrowed` is two columns.** The field's kind differs between families, so it has one
    column per kind: `narrowed` is the leave / death links' LIST of narrowings
    (`['NotColor:Black']`, `[]`), and `narrowed__bool` the draw links' BOOLEAN; each is NULL
    on every other family (`link_fields` shows the split). A query over draw links that
    reads `narrowed` gets NULL everywhere; one over leave links that reads `narrowed__bool`
    likewise.
14. **Never join `need_pages` across two dumps on `need_key` (kit v2, tested 2026-12-12).**
    `need_key` is a long JSON string and each side holds about 2.86 million page rows, so a
    full join on `(board, need_key, name)` of D (`dd208ce1…`) and main fc83b18a
    (`d21db3a2…`) runs out of memory: at `duck-query`'s 2 GB in 0.7 s, and in a plain
    DuckDB connection given 4 GB and a spill directory as well (raising the limit is no fix,
    so `duck-query` keeps 2 GB). What works: match each need's key ONCE, in the small
    `needs` table, give the pair an integer id, and join the page rows on (id, name), as
    below (0.2 s, 435 MB; 209,533 rows differ, the count a direct read of the two need files
    gives, the installed kit's `kit-v2/` proof). For one card or one need, filter BEFORE the join
    (`WHERE name = '...'` or one `need_key` on each side): that is small whatever its keys.
```
WITH m AS (SELECT row_number() OVER () AS kid, board, x.need_no AS na, y.need_no AS nb
           FROM a.needs x FULL JOIN b.needs y USING (board, need_key)),
     xa AS (SELECT m.kid, r.name, r.place, r.impact, r.satisfies FROM a.need_page_rows r
            JOIN m ON r.board = m.board AND r.need_no = m.na),
     yb AS (SELECT m.kid, r.name, r.place, r.impact, r.satisfies FROM b.need_page_rows r
            JOIN m ON r.board = m.board AND r.need_no = m.nb)
SELECT count(*) AS rows_differing FROM xa FULL JOIN yb USING (kid, name)
WHERE xa.place IS DISTINCT FROM yb.place OR xa.impact IS DISTINCT FROM yb.impact
   OR xa.satisfies IS DISTINCT FROM yb.satisfies;
```


### Twelve worked queries

Each from a question asked during the links migration. The `-- db:` line names the
database(s), paths relative to the INSTALLED kit's folder
(`~/mtg/tuner-work/cause-graph/impact/kit/`), where the baselines they were written for
live: E = `baselines/ef0484687cd6b3721d2a3a9697232e2ad7f5bbd9` (main b0eb92c6), D =
`baselines/dd208ce1a18f9d7ba989f48b30afc0df234ae6ae` (main 40cf5d5c), B =
`baselines/8b0be99d7c4910a8ff1a26e747ff54620c90ce2a` (main 7c2d7936); adopted into a work
root, the same folders are `<root>/baselines/<tree>`. Q1 to Q10 were re-run through
`proof-kit duck-query` on 2026-12-12 with the answers the installed kit gave
(`proof-kit-in-repo/readme-queries.txt`); Q11 and Q12 name the installed kit's kit-v2
proof dumps.

**Q1. Every blink link, by whose permanent, reach and repeat** (`design-blink-label.md` §4:
162 cards, reach one 154 / all 8, repeatable 71 / one-shot 92).
```sql
-- db: baselines/ef0484687cd6b3721d2a3a9697232e2ad7f5bbd9
SELECT whose, reach, repeatable, count(*) AS links, count(DISTINCT name) AS cards
FROM links WHERE family = 'leave' AND back = 'blink'
GROUP BY ALL ORDER BY cards DESC;
SELECT count(DISTINCT name) AS cards,
       count(DISTINCT name) FILTER (reach = 'one') AS reach_one, count(DISTINCT name) FILTER (reach = 'all') AS reach_all,
       count(DISTINCT name) FILTER (repeatable) AS repeatable, count(DISTINCT name) FILTER (NOT repeatable) AS one_shot
FROM links WHERE family = 'leave' AND back = 'blink';
```

**Q2. A lane against a label** (§4: `blink_flicker|you|enabler` HIGH 218 cards; against "has a
blink link": both 162, lane only 56, label only 0).
```sql
-- db: baselines/ef0484687cd6b3721d2a3a9697232e2ad7f5bbd9
WITH lane AS (SELECT DISTINCT name FROM lanes WHERE lane = 'blink_flicker|you|enabler'),
     label AS (SELECT DISTINCT name FROM links WHERE family = 'leave' AND back = 'blink')
SELECT (SELECT count(*) FROM lane) AS lane_cards,
       count(*) FILTER (lane.name IS NOT NULL AND label.name IS NOT NULL) AS both_,
       count(*) FILTER (label.name IS NULL) AS lane_only, count(*) FILTER (lane.name IS NULL) AS label_only
FROM lane FULL JOIN label USING (name);
```

**Q3. Every card whose removal-row answer differs between two dumps, by board** (`verdict`
on E to D: removal_row on 38 cards).
```sql
-- db: a=baselines/ef0484687cd6b3721d2a3a9697232e2ad7f5bbd9 b=baselines/dd208ce1a18f9d7ba989f48b30afc0df234ae6ae
SELECT board, count(*) AS cards, count(*) FILTER (y.answer) AS entered, count(*) FILTER (NOT y.answer) AS left_
FROM a.cells x JOIN b.cells y USING (name, board, cell)
WHERE cell = 'removal_row' AND x.answer <> y.answer GROUP BY board ORDER BY board;
SELECT name, list(board ORDER BY board) FILTER (y.answer) AS entered_on, list(board ORDER BY board) FILTER (NOT y.answer) AS left_on
FROM a.cells x JOIN b.cells y USING (name, board, cell)
WHERE cell = 'removal_row' AND x.answer <> y.answer GROUP BY name ORDER BY name;
```

**Q4. The wipe-row movers of the wipe-row slice, by board** (`review-wipe-rows.md` A: 23
cards, Commander 19, Brawl 20, limited 22, every one from in to out; no other cell moved).
```sql
-- db: a=baselines/8b0be99d7c4910a8ff1a26e747ff54620c90ce2a b=baselines/ef0484687cd6b3721d2a3a9697232e2ad7f5bbd9
SELECT cell, board, count(*) FILTER (x.answer AND NOT y.answer) AS in_to_out,
       count(*) FILTER (NOT x.answer AND y.answer) AS out_to_in,
       count(*) FILTER (x.value IS DISTINCT FROM y.value) AS numbers_moved
FROM a.cells x JOIN b.cells y USING (name, board, cell)
WHERE x.answer IS DISTINCT FROM y.answer OR x.value IS DISTINCT FROM y.value
GROUP BY ALL ORDER BY ALL;
SELECT count(DISTINCT name) AS cards FROM a.cells x JOIN b.cells y USING (name, board, cell)
WHERE x.answer IS DISTINCT FROM y.answer OR x.value IS DISTINCT FROM y.value;
```

**Q5. Every planeswalker card in a removal row only by an ultimate** (`review-wipe-rows.md`
finding 3, on E: 14 in the limited and Brawl rows, 12 in Commander's; on D the same 14, the
13 movers of `review-removal-row-ultimates.md` B being these less Dakkon, whose ultimate that
slice reads differently).
```sql
-- db: baselines/ef0484687cd6b3721d2a3a9697232e2ad7f5bbd9
WITH removal AS (
  SELECT name, bool_and(ultimate) AS only_ultimate, count(*) FILTER (loyalty IS NOT NULL) AS loyalty_links
  FROM links WHERE family = 'leave' AND removes GROUP BY name)
SELECT board, count(*) AS cards, list(name ORDER BY name) AS names
FROM cells JOIN removal USING (name)
WHERE cell = 'removal_row' AND answer AND only_ultimate AND loyalty_links > 0
GROUP BY board ORDER BY board;
```

**Q6. Every rider link, by rider and reach** (`review-wipe-rows.md` C: 41 leave links, 16
same-name reaching all, 6 attached reaching all, 19 attached reaching one).
```sql
-- db: baselines/ef0484687cd6b3721d2a3a9697232e2ad7f5bbd9
SELECT family, rider, reach, count(*) AS links, count(DISTINCT name) AS cards
FROM links WHERE rider <> '' GROUP BY ALL ORDER BY ALL;
```

**Q7. The top 25 of one need page before and after** (`brief-review-removal-link-gaps.md` J:
"token maker consumers", Aether Membrane in, Akim out; `duck-diff` lists every page). The
label names 167 needs: the page is a `need_key`.
```sql
-- db: a=baselines/ef0484687cd6b3721d2a3a9697232e2ad7f5bbd9 b=baselines/dd208ce1a18f9d7ba989f48b30afc0df234ae6ae
WITH x AS (SELECT need_key, list(name ORDER BY place) AS top FROM a.need_pages
           WHERE board = 'commander' AND label = 'token maker consumers' AND place <= 25 GROUP BY need_key),
     y AS (SELECT need_key, list(name ORDER BY place) AS top FROM b.need_pages
           WHERE board = 'commander' AND label = 'token maker consumers' AND place <= 25 GROUP BY need_key)
SELECT md5(need_key)[:8] AS need, x.top AS before, y.top AS after,
       list_filter(y.top, lambda c: NOT list_contains(x.top, c)) AS enters,
       list_filter(x.top, lambda c: NOT list_contains(y.top, c)) AS leaves
FROM x JOIN y USING (need_key) WHERE x.top <> y.top;
```

**Q8. Every need page that holds a card in its top 25, with the commanders who carry it; the
cards most often in a top 10**
(the question behind `table-b1-3/topn.py`; checked by a direct read of the need files,
`kit-duck/check_independent.py`).
```sql
-- db: baselines/dd208ce1a18f9d7ba989f48b30afc0df234ae6ae
SELECT p.board, p.label, p.place, p.part, round(p.impact, 3) AS impact,
       (SELECT list(commander ORDER BY commander) FROM commander_needs c
        WHERE c.board = p.board AND c.need_key = p.need_key) AS commanders
FROM need_pages p WHERE p.name = 'Aether Membrane' AND p.place <= 25 ORDER BY p.board, p.place;
SELECT name, count(*) AS pages_top10 FROM need_pages
WHERE board = 'commander' AND place <= 10 GROUP BY name ORDER BY pages_top10 DESC, name LIMIT 8;
```

**Q9. The opponents' side of the removal number, both values, on Commander** (`verdict` E
to D: theirs on 33 cards; `brief-review-removal-link-gaps.md` F: Day of Black Sun 0 to 6.4247,
End Hostilities now equals Fumigate, 6.4962).
```sql
-- db: a=baselines/ef0484687cd6b3721d2a3a9697232e2ad7f5bbd9 b=baselines/dd208ce1a18f9d7ba989f48b30afc0df234ae6ae
SELECT name, round(x.value, 4) AS before, round(y.value, 4) AS after
FROM a.cells x JOIN b.cells y USING (name, board, cell)
WHERE board = 'commander' AND cell = 'theirs' AND x.value <> y.value ORDER BY y.value - x.value DESC;
SELECT name, round(value, 4) AS theirs FROM b.cells
WHERE board = 'commander' AND cell = 'theirs' AND name IN ('Fumigate', 'End Hostilities', 'Day of Black Sun');
```

**Q10. One card's whole record: its numbers by board, its links' main facts and its lanes**
(the owner's ruling of 2026-12-04: Possessed Portal "0.099 to 5.668 of your
creatures a game on Commander").
```sql
-- db: baselines/dd208ce1a18f9d7ba989f48b30afc0df234ae6ae
SELECT board, round(theirs, 3) AS theirs, round(yours, 3) AS yours, mana, bodies, gained, removal_row, wipe_row
FROM cells_wide WHERE name = 'Possessed Portal' ORDER BY board;
SELECT family, idx, ability, route, verb, whose, reach, giver, types, certain, repeatable, unpriced, removes, sweeps
FROM links WHERE name = 'Possessed Portal' ORDER BY family, idx;
SELECT lane, confidence FROM lanes WHERE name = 'Possessed Portal' ORDER BY idx;
```

**Q11 (kit v2). A card's events toward the removal floor by board, before and after**
(`review-removal-row-ultimates.md` D: Ral, Caller of Storms 6.374 to 0.760, Liliana of the
Veil 1.0 to 0.869, Liliana, Death's Majesty 6.028 to 0). The two v2 proof dumps: main
40cf5d5c (before the ultimates slice; `noneeds`) and main fc83b18a.
```sql
-- db: a=../kit-v2/proof-40cf5d5c-noneeds b=../kit-v2/proof-fc83b18a
SELECT board, count(*) AS cards, count(*) FILTER (y.value < x.value) AS down, count(*) FILTER (y.value > x.value) AS up
FROM a.cells x JOIN b.cells y USING (name, board, cell)
WHERE cell = 'events' AND x.value <> y.value GROUP BY board ORDER BY board;
SELECT name, round(x.value, 4) AS before, round(y.value, 4) AS after
FROM a.cells x JOIN b.cells y USING (name, board, cell)
WHERE board = 'commander' AND cell = 'events' AND x.value <> y.value ORDER BY name;
```
Answer (2026-12-12): 22 cards on Commander, 22 limited, 20 Brawl, every one down; on
Commander Ral 6.3738 to 0.7595, Liliana of the Veil 1.0 to 0.8691, Liliana, Death's
Majesty 6.028 to 0.0, and Getaway Car 0.7025 to 0.0 (the blink link gaps slice, merged
between the two).

**Q12 (kit v2). A planeswalker's number from its non-ultimate links alone** (the review's C:
the stayers' numbers computed per link). Each counted removal link's own value
(`link_values`) joined to its link (`links`, by `idx`, where `aligned`); within one ability
key the best link, added over the keys: `sum_by_ability`'s plain case (one face, no `hand:`
/ `alt:` / `graveyard:` / `ends` key, no outcome weighed). `every_link` equal to `theirs`
says the plain case holds for that card; where it does not, read the card in `impact.py`.
```sql
-- db: ../kit-v2/proof-fc83b18a
WITH lv AS (
  SELECT v.name, v.key_face, v.key_ability, v.value, l.ultimate
  FROM link_values v JOIN links l ON l.name = v.name AND l.family = 'leave' AND l.idx = v.idx
  WHERE v.family = 'removal' AND v.side = 'theirs' AND v.board = 'commander' AND v.aligned),
per_key AS (
  SELECT name, key_face, key_ability, max(value) FILTER (NOT ultimate) AS plain, max(value) AS every_link
  FROM lv WHERE name IN (SELECT name FROM lv WHERE ultimate) GROUP BY ALL)
SELECT p.name, round(sum(coalesce(p.plain, 0)), 4) AS without_ultimates, round(sum(p.every_link), 4) AS every_link,
       round(w.theirs, 4) AS theirs, round(w.events, 4) AS events, w.removal_row
FROM per_key p JOIN cells_wide w ON w.name = p.name AND w.board = 'commander'
GROUP BY p.name, w.theirs, w.events, w.removal_row ORDER BY p.name;
```
Answer (2026-12-12, `../kit-v2/q12-answer.txt`): 27 walkers with an ultimate link; `every_link`
equals `theirs` on all 27; `without_ultimates` is the review's per-link figure (Ral 0.7595,
Nicol Bolas, God-Pharaoh 0.7141, Liliana of the Veil 0.8691; Nicol Bolas, Planeswalker 0, in
the row by his noncreature [+3], so `events` 1.0) and equals `events` wherever that is under 1.


## The scoring runs (`precon-score`)

The tuner on the precon decks (25 + the held-out 20 + the fresh 10, the three `roots/`
sets) at one commit, against a base run. The decks and guide articles are private and
stay in the scoring root.

- `precon-score quick <run> <commit> <base>` (was `go-quick.sh`): a detached worktree of
  the commit (`trees/t-<run>`), the signals index built there into the private cache
  (`cache-X/`; refused as the proof kit's cache is), `docs/plans/precon-audit/misses.py`
  OF THAT COMMIT on each set (`misses-<set>-<run>.json` and `.log`), the changed-swap
  list against `misses-<set>-<base>.json` (`docs/plans/precon-audit/diffswaps.py` of the
  running checkout: `diff-<set>-<base>-<run>.txt`, its `TOTAL` line printed per set), the
  worktree removed. No CI and no scoreboard (the builder's saved CI output for the same
  commit is relied on; guide totals come from the full run that goes with the merge).
  About 10 minutes on the index code before 22af7594 (K1, main 3d47b695: 616 s, against
  N167's 9 min 59 s by `go-quick.sh`), about 6 after it.
- `precon-score full <run> <commit> <base> [--sb-base <run>] [--no-ci]` (was
  `go-full.sh`): the commit that gets merged, or main's daily backstop. CI's checks on the
  worktree first (`ci-<run>.log`: ruff, ty, every suite under an empty HOME and cache,
  the real uv cache kept; `--no-ci` when a saved CI output exists for this very commit),
  then as quick, then the three scoreboards side by side (`scoreboard.py`, each under
  `/usr/bin/time -l`: `sb-<set>-<run>.json` / `.txt`, `sbtime-<set>-<run>.txt`) against
  the last full run's `sb-<set>-<sb-base>.json`.
- `precon-score diff <a> <b> [--keys ...]` is `diffswaps.py`: per deck, the swaps only in
  A (-) and only in B (+), each add with the pages that held it.

- THE BRAWL SET (optional; the owner's decisions 53 and 54): `precon-score brawl-set
  [<lists folder>] [--replace]` builds `roots/brawl/` (`decks/<name>/deck.json` copies,
  empty `articles/`, `manifest.json` with each file's sha256, its group and the digest of
  the folder's `SHA256SUMS`) from the folder's `lists/historic_brawl/*.json`, `lists/competitive_brawl/
  *.json` and `own/*.json`; it refuses a list the legality audit fails (naming it), a sum
  that does not match, an existing set without `--replace`, and a root inside the repo.
  A run tunes it when `roots/brawl/decks/` exists and says "no brawl set: skipped" when it
  does not; `--sets 25,brawl` runs only the named sets. Each deck is tuned in its OWN
  format, DIGITAL, nothing owned, on ONE fixed wildcard purse (`brawl_set.PURSE`: 4
  mythic, 8 rare, 12 uncommon, 12 common; named in the scoring tool, never in the tuner),
  `max_swaps` as the precon sets use, Commander Spellbook closed (no network, no combos,
  at every commit). The tune is `_proof_kit/score_tune.py`, a shim that loads the
  COMMIT'S OWN `misses.py` and wraps `tune` (the params replaced, the scorecard's
  template rows saved), so an older commit scores the same way and `misses.py` is never
  edited; a deck whose tune raises is skipped with its reason in the diff's header. The
  diff, `diff-brawl-<base>-<run>.txt`: the header (purse, lists digest, decks tuned and
  skipped, a Competitive Brawl deck's "no role-row swaps by design"), per deck the swaps
  in A, in B and unchanged, each changed swap, the template rows that moved (current, min,
  target, events, events_floor), then `TOTAL {...}`, "decks with a changed swap: N of M
  (own k of n, historic h of n, competitive c of n: each group's real size)" and the floor line. A base run
  with no brawl file reads "no base: first run", never a refusal.
- WHERE THE SET LIVES: the 40 lists (20 `historic_brawl`, 10 `competitive_brawl` from
  Untapped.gg's public meta pages, and 10 of the owner's own) are COMMITTED under
  `docs/plans/precon-audit/brawl-set/` (`lists/`, `own/`, `SET.md` which says how each was
  chosen, `SHA256SUMS`); a test checks them. With no folder argument `brawl-set` builds
  from the RUNNING checkout's copy (the checkout `precon-score` is run from, as
  `diffswaps.py` is), never the worktree of the commit being scored; a folder argument
  works as before. The set is refreshed only when the owner asks or a set changes the
  format: re-fetch the lists, write the new `SHA256SUMS`, commit, then `brawl-set
  --replace` and a first run (no base).
- THE FLOOR LINE, in every set's diff file: "decks under the removal floor (the decks as
  submitted, before their swaps): base run X, this run Y of N", the decks whose
  interaction row is in events, the scorecard's `events` under its `events_floor`. The
  scorecard is built BEFORE the swaps, so both counts read the deck as submitted, each at
  its own commit's code; neither is the deck after its swaps. X is the base run's own
  scorecard (`scorecards-<set>-<run>.json`); "base run not recorded" for a base run from
  before they were kept. The run's last lines say each set's TOTAL and floor line (the
  gate tails them). All of it is REPORTED, never a gate: a Brawl set whose tuning process
  fails is skipped ("brawl: skipped: <reason>" in the last lines), the precon sets' diffs
  are written and the exit code is theirs alone.
- WHERE A RUN'S FILES ARE: in the scoring root (`~/mtg-skills-work/precon-score`, or
  `--root`), named by run: `misses-<set>-<run>.json` and `.log`, `scorecards-<set>-
  <run>.json`, `diff-<set>-<base>-<run>.txt`, `index-<run>.log` (a Brawl run's set is
  `brawl`). A run made for a proof copies those files into the proof's own outputs folder
  (the scoring root is not kept for long).
- `precon-score brawl-set` REFUSES a list the source folder's `SHA256SUMS` does not name
  and one whose digest differs (naming the file), saying how many files it found against
  how many lines; it never copies an unnamed file. It takes the scoring lock for its whole
  run, as a scoring run does.

`PYTHONHASHSEED=0` throughout. ONE scoring run at a time on this account
(`precon-score.lock`, beside `proof-kit.lock`; every process of the run holds it); a
scoring run and a dump may overlap. A run refuses a tag whose files exist, a base run with no
`misses-<set>-<base>.json`, a full run whose scoreboard base has no `sb-<set>-*.json`.

## What the port changed, and what it could not keep

- **Paths.** No path is written into the code: one work root per tool, from an option or
  an environment variable; the kit's code is the checkout's, the dump's code the target's.
- **The private cache now holds the card data.** The installed runner linked phase's
  data into its cache but not the MTGJSON bulk, so its workers loaded the REAL bulk (the
  loader falls back to `~/.cache/mtg-skills`) and wrote beside it; the safety rule now
  refuses that. Its `DATA` stamp hashed `ls -lL` lines that named the session's scratch
  path and, the bulk being absent, covered phase's card-data only; the new `DATA` covers
  the bulk, its price file and phase's card-data, by size, mtime and path in the cache.
  The two never compare equal: `adopt` maps one onto the other only through a recorded
  proof.
- **`KITHASH`** covers what can change a dump's bytes: the nine workers (`needs_quick.py`
  included), `dump.py` and `quick.py` (the installed one covered the eight workers,
  `dump.sh` and `run.sh`); not the guard, `cache.py`, `lock.py`, the verdicts, `cmp.py`,
  `sources.py` or `duck/`. The merge-gate verdict is run from main's checkout, never from
  the slice's (a slice branch could edit `verdict.py`).
- **The wait for another dump** is the account's one lock, not a `pgrep` pattern. The
  installed kit's dumps do not take it, and its guard does not see a `proof-kit` process
  (which is `python`, not `zsh dump.sh`): while both kits are in use, run the installed
  guard, with `proof-kit|precon-score` added to its pattern, before a `proof-kit` dump.
- **The memory budget** is the steps' schedule (two tracks, then three page processes,
  measured under 7 GB), as before: nothing measures or enforces it at run time.
- **`cleanup`** takes the folders to clean as arguments (the installed one named the
  coordinator's slice folders and its kept baselines in its code), and never leaves the
  work root: a folder given must resolve inside it and not be a link, with no option to
  override; a work root that is, lies in or holds the real cache (`/`, the home folder,
  `~/.cache`) is refused. It never walks the root's `cache/`, and checks each folder again
  just before removing it. It removes only dump folders, a folder holding the kit's own stamps `SRCHASH`,
  `KITHASH` and `MADE`, whole; never one holding a file named `KEEP`, never a loose file
  (the installed one also removed large files by name pattern), never through a link. A
  baseline goes only when named one by one (`--baseline <tree>`); there is no "every
  baseline not kept". It takes the dump lock. The dry run is the default and prints exactly
  what `--delete` would remove, with sizes.
- **A scoring run** removes its worktree whatever happens (the installed one left it after
  a failed step) and refuses to overwrite a run's files (the installed one overwrote
  them). Its CI step is ported from `tools/ci.sh`.
- **The workers** are the installed scripts with two guard lines each and their usage
  lines changed; `ruff format` re-wrapped them. Their statements are unchanged (an AST
  comparison with the installed scripts, docstrings and guard lines aside, is equal;
  `needs_merge.py`'s one import line is split in three), and the bytes they write are
  (the proof).
