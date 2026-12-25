# The slice kit is a second developer command, and a slice follows written rules

Every change to what the tuner reads goes through a slice: one decision, built on its own
branch, checked by the proof kit (ADR-0072), reviewed by someone who did not write it, merged.
Over three weeks the everyday tools around that (a card probe, a census of what moved, a
mutation runner, a repin of tests after a board input moved, a pre-review, a measurement
scaffold, a token table) grew as shell and Python scripts outside the repo, under
`~/mtg/tuner-work/cause-graph/tools/`, and the rules the agents follow lived in drafts beside
them. The scripts named one session's scratch folder and another worktree's virtualenv, ran
untested, and silently disagreed with each other; a pre-review that only printed pointers let
slices reach review with tests that passed on the old code, with a family moving that nobody
had declared, and with a data file no test pinned. Meanwhile CLAUDE.md, loaded into every
agent, had grown to carry the architecture and the process.

**Decision** (the owner, 2026-12-17, decisions 47, 48, 50, 51, 52, 55, 56, 57):

1. **A second command, `slice-kit`, beside `proof-kit`.** The everyday tools move into the repo
   as `mtg_utils/_slice_kit/` with a thin CLI `slice_kit.py`, declared in
   `mtg-utils/pyproject.toml` only: `card`, `sample`, `values`, `census` (two trees, or two
   proof-kit dumps), `mutate`, `pre-review`, `repin`, `tune-diff`, `rebase` (with
   `keep-both`), `tokens`, `merge-text`, `merge` (the guarded fast-forward, push and land), `init`, and `measure template | twice | compare |
   lint-sql`. `proof-kit` stays the merge proof and nothing else. `slice-kit` is outside the
   proof kit's hash (`STAMPED`): it cannot change a dump's bytes, so changing it invalidates
   no baseline; the proof kit does not import it, and nothing in production does (tests
   check). It runs no CI check on real data and runs no merge-gate step.
2. **Nothing private is typed in, and the isolation is one helper.** One work root from
   `--root` or `$MTG_SKILLS_SLICE_KIT_DIR` (amended 2026-12-25: else `~/mtg-skills-work/slice-kit`;
   refused inside a git worktree, or when it is, lies in or holds the real cache, by the proof kit's own refusal),
   the played pool from `--pool` or `$MTG_SKILLS_PLAYED_POOL`, the replay fact tables from
   `$MTG_SKILLS_REPLAY_FACTS` (and the folder of the module that opens them,
   `$MTG_SKILLS_REPLAY_TIDY`), the scoring root as `precon-score` takes it. What `_run.sh`
   did, a scratch copy by `git archive`, an empty HOME and cache, the network closed, the
   real uv cache kept, is one Python helper (`isolation.py`) every probe calls. DuckDB, polars
   and pyarrow stay out of the package's dependencies: a script that needs them declares them
   inline and runs by `uv run --script`, as the proof kit's do.
3. **The slice's declaration.** A small file per slice, kept outside the repo in the slice's
   outputs folder (`slice.toml`, written by `slice-kit init`): the name, the base commit, the
   families and boards the slice declares it moves (empty means none), whether it is scored,
   the amendment's file and its line in the ADR index, and the token budgets.
4. **The pre-review can send a slice back.** Three hard findings, exit code 3 and a first line
   `SEND BACK: ...`: a new or changed test that still passes on the base's code (changed means
   its parsed code differs, comments and docstrings ignored; a test marked `# invariant:` is
   exempt and listed apart; an import error on the base proves nothing and is listed apart);
   a family or board moving in the census that the declaration does not name; a changed file
   under `mtg_utils/data/` whose sha256 no test pins. Everything else stays a pointer for the
   reviewer. A check that could not run says `NOT CHECKED`.
5. **The process is written in `docs/dev/`.** The standing rules (`rules.md`), a one-page map
   of where things live (`map.md`, kept current by a test that fails on a stale `file:line` or
   a missing path), a work-order template, a review-brief template and a glossary
   (`glossary.md`: SLICE, WORK ORDER, PRE-REVIEW, MERGE GATE, BASELINE, BASE RUN, LAND, REPIN,
   CENSUS, SCORED SLICE, HARD FINDING, DECLARATION). Drafts, single briefs, the rulings
   digest and measurement plans stay outside the repo, private. CLAUDE.md keeps one command
   line and one convention bullet for it.
6. **Slices are numbered by work order.** A slice that adds or extends a number goes: plan
   (Opus, budget-capped, may prototype), build (Sonnet transcribes the plan), pre-review,
   review (Opus), fixes (Sonnet), verification. An Opus build is still right where a design or
   a measured board input changes: the plan cannot hold what is not yet known, and a
   transcription of a guess is a guess. A launch prompt begins `SLICE: <name>  ROLE:
   plan|build|review|fix|tool`, which `slice-kit tokens` reads.
7. **Budgets and a cap.** Token-reads per role, logged at each merge: plan 20M, build 8M,
   review 15M, a fix round 8M, a tool 5M; an overrun is reported with its reason, and an
   agent past twice its budget is stopped and replaced by a fresh one with a narrower brief.
   At most three Opus agents at once plus short mechanical Sonnet jobs, five in all; the count
   and the models are said at every launch.

**Considered and rejected.**

- *One command (more subcommands on `proof-kit`).* The proof kit's value is that its hash
  names exactly what can change a dump's bytes; every tool added to it would change the hash
  or have to be argued out of it. Two commands keep the merge proof small and the everyday
  tools free to change.
- *A private repository for the tools.* The scripts are not secret, only the paths and data
  they read; a private repo would have no tests in CI, no review with the code they check,
  and would put the same private paths in a second place. Options and variables do the job.
- *Scripts only, as before.* They had named a session's scratch folder, ran untested and
  disagreed with each other; each fault the reviews found in them cost a round.
- *A pre-review that only points.* Pointers were read as passes; the three findings are
  mechanical, have no judgement in them, and each was found by a reviewer late at a cost.

**Consequences.** The old scripts under `tools/box/` and `tools/measure/` are replaced by
pointers and stay until every agent that runs them has finished. New slices declare their
families before review and are sent back before a reviewer's tokens are spent; a test that
holds on the base on purpose says so with `# invariant:`. The map is a test's concern, so it
stays current at the cost of one line a moved name. The tools never run in CI on real data,
so their probes (`card`, `values`, `sample`, `tune-diff`, `measure template`) are proved by
an argument-and-refusal test and by one run by hand against the real roots when they move.
A merge gate fast path for a slice that touches nothing the dump reads is in the backlog.

## Amendment (2026-12-18): narrow agent types, and the plan budget

- **Agent types in the repo.** Measured: an agent with two tools starts at 55k tokens of
  context; the general-purpose agent at 78k (tool and skill listings a builder never
  uses). Three definitions live under `.claude/agents/` (`slice-builder` on Sonnet,
  `slice-reviewer` and `slice-planner` on Opus), each with shell, read, edit and write
  tools only and a few lines of standing instruction that point at `docs/dev/rules.md`.
  `.gitignore` keeps ignoring the rest of `.claude/`. Agent types load when a session
  starts, so a session begun before this change does not see them. The first agents
  launched with them are measured and the floor reported.
- **The plan budget.** A single work-order planner has cost 28 to 44 million token-reads
  (112 to 150 turns at an average context of 250 to 294 thousand): the 20 million of the
  decision above was not reachable for that job. The plan budget is 35 million until a
  split (scope and formulas in one agent; the prototype and hand values in a second) has
  been tried and measured against an estimate of 24 million.

