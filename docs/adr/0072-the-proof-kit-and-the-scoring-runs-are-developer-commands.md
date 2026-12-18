# The proof kit and the scoring runs are developer commands

Every change to the tuner's numbers is checked the same two ways (CLAUDE.md, "an independent
review before merging anything that changes a number or a tune"): a whole-pool dump of every
per-card value the tuner reads, before and after, with a verdict on what moved (the PROOF
KIT); and, when something the tuner reads moved, the tuner run on the 55 precon decks with the
changed swaps listed against a base run (the SCORING RUNS). Over ten days both grew as scripts
outside the repo (`~/mtg/tuner-work/cause-graph/impact/kit/`, `impact/terms-1/run.sh`,
`~/mtg/tuner-work/w-2026-11-27/go-quick.sh` / `go-full.sh` / `diffswaps.py`). They named one
session's temporary folder, another worktree's virtualenv and the owner's home; their safety
rule (never run a tree's code against the real card cache) lived in agents' briefs and was
broken twice; their wait for another dump was a process-name pattern.

**The owner's decision (2026-12-14).** Both move into the repo as developer commands, like
`bump-phase-pin` and `arena-crosscheck`: a package in `mtg-utils`, CLI entry points, never run
in CI, documented, with their own tests; dumps and baselines stay outside the repo. The move
is a port: behaviour, file formats and results stay the same.

**Decision.**

- **Two commands, declared in `mtg-utils/pyproject.toml` only** (no skill re-declares them):
  `proof-kit` (`dump`, `baseline`, `verdict`, `quick`, `quick-verdict`, `cmp`, `duck-build`,
  `duck-diff`, `duck-query`, `duck-proof`, `adopt`, `cleanup`, `card`, `kithash`; and, since
  the amendment of 2026-12-17 below, `gate` and `land`) and
  `precon-score` (`quick`, `full`, `diff`; and, since the amendment of 2026-12-18 below, `brawl-set`). The code is `mtg_utils/_proof_kit/` (orchestration,
  verdicts, scoring) with the CLIs `proof_kit.py` and `precon_score.py`; nothing in production
  imports it (a test checks). `diffswaps.py` moves beside `misses.py` and `scoreboard.py` in
  `docs/plans/precon-audit/`, which the scoring runs drive.
- **One work root per tool**, from `--root`, `$MTG_SKILLS_PROOF_KIT_DIR` /
  `$MTG_SKILLS_PRECON_SCORE_DIR`, else `~/mtg-skills-work/proof-kit` / `.../precon-score`.
  Outside the repo (a dump is about 400 MB and durable, the decks and guides are private) and
  outside `~/.cache/mtg-skills` (a cache may be cleared, and the kit's cache must never be the
  user's); a root inside the repo is refused, and so is one that is, lies in or HOLDS the
  real cache (`/`, the home folder, `~/.cache` included), recognised by device and inode
  whatever the spelling, before anything is made.
- **A private cache, refused when unsafe.** A worker runs a tree's code over the whole pool,
  and that code writes caches beside the card data it is given. So every worker runs under
  the root's own `cache/`, the card data LINKED in (hard links, else symbolic), and a worker
  refuses to start, before it imports `mtg_utils`, when its cache is unset; when the cache
  or any folder the card data is linked into (`mtgjson/`, `phase/`, `phase/card-data/`,
  `phase/known-tokens/`, `card-ir/`) is a symbolic link or holds one the kit did not make,
  or is, holds or lies in the real cache (the real cache found from `$HOME` and from the
  password database, and RECOGNISED BY WHAT IT IS: a path, or any existing folder on its
  way up, spelled or resolved, with the device and inode of a real cache root or of its
  card-data folders; so a case variant, a firmlink and a changed `HOME` are caught); when it holds no `PROOF-KIT-PRIVATE-CACHE` marker (written
  only by the kit into a cache it made, never into one holding card data it did not link);
  when it lacks the bulk (the loader would fall back to the real one); or when it holds the
  bulk as a sole regular file (somebody's own download). The rule is code
  (`workers/_kit_guard.py`), shared by the command's own check and the scoring runs' cache;
  the same real-cache test runs, before any folder, marker, link or file is made, in every
  command that writes (on its root, a dump's output folder and `duck-build`'s database), and
  `prepare` refuses a private cache holding any symbolic link below it but its own.
- **A dump never downloads.** It refuses, before any worker starts, a private cache
  without phase's card-data for the target's `PHASE_TAG` (read by parsing the target's
  `_phase.py`), or without its known-tokens file where the target ships no committed
  fallback; its workers run with the network closed.
- **The target's code, the kit's checkout.** A worker is a plain script run by path with the
  checkout's Python and `PYTHONPATH` set to the target tree's `mtg-utils/src` only; it checks
  that the `mtg_utils` it imported is the target's. The stamps stay (`SRCHASH`, `KITHASH`,
  `DATA`, `COMMIT`, `DONE`, `QUICK`, `MADE`) with every refusal the scripts made.
- **Orchestration in Python, one lock per account.** The steps' tracks and the need-page
  processes run as before (measured under the owner's 7 GB for a dump). An exclusive
  `flock` replaces the `pgrep` guard: `proof-kit.lock` (taken by `dump`, `quick`,
  `baseline`, `adopt`, `cleanup`) and `precon-score.lock` (a scoring run), one file each
  for the user account whatever the work root, in the real mtg-skills cache root; every
  worker inherits the lock's descriptor, and the command never unlocks it (it closes its
  descriptor), so the lock is free when the last worker exits, whatever stopped the
  command. An interrupt (Ctrl-C, or `SIGTERM`, turned into one) starts no further step:
  a stop flag every track and step checks, the running workers ended as a group, a
  non-zero exit and no `DONE` (`proof-kit`'s; `precon-score` runs its steps in its own
  process group, so a `SIGTERM` to the command alone lets a foreground step's own process
  run on to its end, holding the lock, and the three scoreboards are waited for, not
  ended; no further step starts and the command exits 130). A scoring run and a dump may
  overlap.
- **`cleanup` stays in the work root.** It refuses any folder outside it (no override),
  removes only folders holding the kit's own stamps and no `KEEP` file, removes a baseline
  only when named, takes the dump lock, and lists by default.
- **`KITHASH` covers what can change a dump's bytes, and only that**: the nine workers,
  `dump.py` and `quick.py`; not the guard, the cache or the lock, whose fixes must not
  invalidate every baseline. Two constants outside it can change a dump's bytes and are in
  neither `KITHASH` nor `DATA`, `cache.NO_NETWORK` and `LINKED`; a change to either needs a
  new same-bytes proof. The verdicts are outside it, so the merge-gate verdict is run
  from main's checkout, never from the slice's.
- **DuckDB stays out of the package.** The four DuckDB scripts are PEP 723 scripts shipped in
  `_proof_kit/duck/` and run with `uv run --script`; `duckdb`, `polars` and `pyarrow` are no
  dependency of this package (which every skill installs), and nothing imports the scripts.
- **Old baselines are adopted, not re-dumped.** Moving the scripts changed `KITHASH`, so a
  verdict refuses an old baseline against a new dump. One proof per old kit is enough:
  `adopt --prove` compares an old kit's full dump with this kit's of the same tree, file for
  file once decompressed, and records the stamp pair; `adopt` then copies an old baseline
  whose stamps are a recorded pair and whose files `MADE` verifies.

**Consequences.**

- *Why a private cache.* The rule that kept a tree's code from writing beside the user's card
  data was a sentence in a brief; now a worker cannot start without it. The installed
  runner's cache never held the bulk, so its workers had read the real one: that is closed.
- *Why dumps stay outside.* A full dump is about 400 MB, a baseline is kept per merged main,
  and the decks behind the scoring runs are private; the repo holds the code that makes and
  reads them, and the doc of what one row of each file is.
- *Why the quick mode is no merge proof.* It patches the baseline's need pages for the cards
  whose dumped values moved; a change that moves a page row without moving any dumped value
  (ten blind spots, `docs/proof-kit.md`) passes unseen unless the seeded clean-card sample
  happens to hold such a card. One full dump stays the gate before every merge, and every
  baseline is a full dump.
- *Why DuckDB is kept out.* The skills install this package; three large libraries for a
  developer's queries would ride along in every skill's environment. `uv run --script` gives
  the scripts their own environment, and the package's import path never sees them.
- The tests (`tests/mtg-utils/test_proof_kit.py`, `test_proof_kit_quick.py`) run in CI on
  small synthetic dumps and a stub `mtg_utils`: the real workers need the card pool and
  phase's card data, which CI does not have. The DuckDB round trip is skipped where `duckdb`
  is not importable.
- While the installed kit is still in use, its guard does not see a `proof-kit` dump and
  its dumps do not take the new lock: run its guard, with `proof-kit|precon-score` in its
  pattern, before a `proof-kit` dump until it is retired.
- *The review's fix round 1 (2026-12-14).* The independent review found the guard checked
  only the bulk's own path (a private cache whose `mtgjson/` or `phase/` was a link to the
  real folder passed, and the target's sidecars landed in the real cache), found the real
  cache from `$HOME` alone, let `cleanup` delete under any folder named, and kept the lock
  per root; each is fixed above and pinned by a test that fails on the review's mutation.
  A source that does not exist, or holds no `mtg_utils` package, is refused before any
  stamp, and a dump whose `SRCHASH` names no file is no proof (`verdict`, `baseline`).
- *Fix round 2 (2026-12-12).* The verifier found the real cache still recognised by a
  case-sensitive path (on macOS `~/.Cache/MTG-skills/kit` was accepted and filled), checked
  only after folders were made, and not at all by `adopt` and `cleanup`; and Ctrl-C freed
  the lock at once (an explicit unlock of the shared description) while the tracks went on
  starting workers without it. Both are fixed above; the folder list the tests use is a
  literal, and the tests run under a fixture that keeps every one away from the real
  cache, the real card data and the real workers.
- *The coverage rows (2026-12-15; `docs/proof-kit.md`, "Coverage").* Coverage, the owner's
  finish line for the value's data sources (every ability of every played card has a link
  with a number in some family, or is on the reviewed no-value list), is a query over every
  full dump: a worker (`workers/coverage.py`) writes one row per ability unit beside a
  finished dump (`coverage.jsonl.gz`, its own stamp `COVERHASH`), a pure function in the kit
  classifies the rows, and `proof-kit coverage` prints the headline, the work list and a
  diff against another dump. The rows are a readout, so they sit OUTSIDE `KITHASH` and the
  verdict: adding them changed no stamp and no file of a dump, every baseline stays
  comparable, and a change to the rows' worker invalidates none. The families are one
  registry (`FAMILIES` in the worker), so a new family is one row.
  Proof (`~/mtg/tuner-work/cause-graph/impact/coverage-rows/`): a full dump of the branch
  with the rows, `verdict` against main's baseline `504513d5…`: nothing the tuner reads
  moved; the rows cost about 70 s after the dump's 624 s; the census's rules on the rows
  reproduce its headline within 36 cards, each attributed (`known-answer/c-explained.md`).

**Proof (2026-12-12, `~/mtg/tuner-work/cause-graph/impact/proof-kit-in-repo/`).** A full dump
of main 3d47b695 by `proof-kit dump` equals the installed kit's baseline of the same tree
(`b5c6922c…`) file for file once decompressed, and its `SRCHASH` is the same
(`same-bytes-3d47b695.txt`; 1,108 s); `verdict` prints the installed `verdict.py`'s lines,
byte for byte, on three pairs (`verdict-*.txt`); `duck-build` and `duck-proof` pass on that
dump and the ten worked queries run (`duck-3d47b695.txt`, `readme-queries.txt`); `proof-kit
quick` on the installed kit's pair (a), 407ede97 against main b0eb92c6 re-dumped as this kit's
baseline, writes need pages equal byte for byte to the full dump's
(`quick-407ede97.compare.txt`: 62 dirty cards, the sample 0 of 300 per format, as before);
`precon-score quick K1 3d47b695 N167` shows 0 changed pairs on all three sets in 616 s (N167
by `go-quick.sh`: 9 min 59 s). After the review's fix round 1 (`KITHASH 2db322af…`, which no longer covers the guard or
`cache.py`), the fixed kit's `proof-kit baseline 22af7594` equals the installed kit's baseline
of that tree (`cec3182a…`) file for file once decompressed (`fix1/same-bytes-22af7594.txt`;
1,107 s, 2.6 GB peak for the orchestrating process), and `verdict` on the installed pair
`ef04…` to `dd20…` prints the installed lines byte for byte (`fix1/verdict-fix1-ef04-dd20.txt`). After fix round 2 (`KITHASH 4de16ef8…`: `dump.py` changed), `proof-kit baseline 985080ad`
equals the installed kit's baseline of that tree (`ca88c48a…`) file for file once
decompressed (`fix2/same-bytes-985080ad.txt`; 1,090 s, 2.6 GB peak for the orchestrating
process), `adopt --prove` recorded the pair, and `verdict` on `ef04…` to `dd20…` again prints
the installed lines byte for byte (`fix2/verdict-fix2-ef04-dd20.txt`).

**Amendment (2026-12-17): the dump holds every family's figures, and the merge gate is a kit
command.** The dump held five families' numbers and no boost or protection link fact, so a
merge gate's verdict said nothing about the life, countering, graveyard, cost, presence,
haste, boost, protection or noncreature numbers, and each builder wrote a throwaway census.
(1) A new dump file, `values.jsonl.gz` (`workers/values.py`, in every full and quick dump),
holds one row per figure of every family in the registry (`links/families.py`, through the
value readout `_analysis/value_readout.py`), with its status and the words of what a family
leaves at 0; a family added to the registry appears with no kit change. (2) `facts.jsonl.gz`
holds the boost and protection links, read through the registry's `built` entry. (3) The
verdict prints one more block, `FAMILY VALUES` (cards and cells moved, figures gained or
lost, statuses and words changed), which is NOT part of what the tuner reads (ADR-0073's
amendment "the value readout"): the VERDICT line's rule is unchanged, and the five families
the older lines count are "printed, not counted again". A registry fact one side lacks is
"not compared", never invalid. (4) The DuckDB build holds the table `family_values` and the
two new fact families. (5) The coordinator's merge gate and the step after a merge, two
untested shell scripts (`gate.sh`, `adopt.sh`), become `proof-kit gate` and `proof-kit land`
(`_proof_kit/gate.py`): the same steps, order and refusals, each step's output saved as
before, plus `gate-<head>.json`; tests cover each refusal, the step order, a failing step,
the lock retry and the JSON's shape. The kit's files changed, so `KITHASH` changed and
every registered baseline is refused until main is dumped again by the new kit (or an
older kit's baseline is adopted: `adopt --prove` takes the two new facts keys off the new
dump's rows and compares no values file). Nothing under `_analysis/`, `_card_ir/` or
`_tuner/` changed, so no card value moved.

**Amendment (2026-12-18): the Brawl scoring set.** The scoring runs measured the three
precon sets only, so a change to the tuner said nothing about a Brawl deck. (1) `precon-score`
gains `brawl-set [<lists folder>] [--replace]`, which builds an optional fourth set,
`<root>/roots/brawl/`, from a lists folder (by default the 40 lists committed under `docs/plans/precon-audit/brawl-set/`: the owner's own and the published top lists of the most-played commanders): every list must be
named by the folder's `SHA256SUMS` and match its digest, name a format and pass the legality
audit, or the set is refused whole, before anything is written; it runs under the scoring
lock. (2) A run tunes the set too when it exists (`--sets brawl` names it alone), each deck
in its own format on the Arena (digital) medium, nothing owned, on one fixed wildcard purse
(`brawl_set.PURSE`) and with Commander Spellbook closed; the purse lives in the scoring
tool, never in the tuner. (3) The tune goes through `_proof_kit/score_tune.py`, a shim that
loads each commit's own `misses.py` and wraps `tune` (the Brawl params replaced; the
scorecard's template rows saved for every set, the precon sets' params untouched), so an
older commit scores the same way and `misses.py` is not edited. (4) The set is REPORTED,
never a gate: a Brawl tuning process that fails is skipped with its reason in the run's last
lines, and the precon sets' diffs and exit code are as without it. (5) Every set's diff
ends with a floor line: the decks under the removal floor, counted on the decks as
submitted (the scorecard is built before the swaps), the base run's count beside this
run's. Nothing under `_analysis/`, `_card_ir/` or `_tuner/` changed, so no card value
moved; the precon sets' swaps are checked unchanged by a run against the last scored one.
