# Every command, with its options

The short list is in [`AGENTS.md`](../../AGENTS.md).

### mtg-utils

```bash
cd mtg-utils
uv sync                              # Install dependencies
uv run pytest ../tests/mtg-utils/ -v  # Run tests
uv run ruff check src/ ../tests/  # Lint
uv run ruff format src/ ../tests/  # Format
uvx ty check src/                    # Type check (CI runs it; unpinned by design, see ci.yml)
uv run download-mtgjson              # Card-data source: MTGJSON AllPrintings + AllPricesToday (ADR-0033; ~700MB on disk; first-run only)
uv run build-card-snapshot           # Regen the committed test card snapshot (gated; needs local MTGJSON bulk + phase card-data — auto-fetched via the phase release-server manifest, no cargo; NEVER CI)
uv run bump-phase-pin <tag>          # The scripted phase-rs pin bump (ADR-0049): edits PHASE_TAG + the generated Effect rosters, regenerates substrate / fixtures / snapshot / sidecar / signals index, writes one triage report (work it with docs/phase-pin-bump.md; step 7 fails when a card loses a concept tree; step 10 diffs arena-crosscheck's per-pin report, ADR-0064); --from-step N resumes; NEVER CI
uv run arena-crosscheck               # Arena's game logs (the /Users/Shared/mtg-arena-logs archive + live Player.log) against phase's parse, both ways (ADR-0064); --no-save-report leaves the baseline alone; keeps <archive>/reports/<PHASE_TAG>.json, the pin-bump baseline; NEVER CI
uv run arena-log-export --corpus <fork clone> --dry-run  # Archived Arena sessions → sanitized corpus files (ADR-0067): scrub + second pass + fail-closed checks, verdict table; drop --dry-run to write, --commit for one unsigned local commit (never pushes); --install-scrub once; --verify-only <dir>; --resanitize-inherited (the corpus's own files); NEVER CI
uv run proof-kit dump <source> <out>   # whole-pool dump of one tree; baseline/verdict/quick/quick-verdict/cmp/duck-*/adopt/cleanup/card (ADR-0072, docs/proof-kit.md); root $MTG_SKILLS_PROOF_KIT_DIR; NEVER CI
uv run proof-kit coverage <dump> [--board B] [--pool P] [--against <dump>] [--attribute] [--summary]   # covered (a number counts it) / the land drop / partly / unread, stated and carried apart; links no number counts (by family and word) and families with no number on their own lines; work list; per-card class diff (ADR-0072); rows beside every full dump, `coverage-rows <source> <dump> [--board B]` adds them to older ones, or another board's (the gate writes Brawl's and limited's); NEVER CI
uv run proof-kit gate <head> <outputs> <baseline> [--score <run> <base run>]   # the merge gate (was tools/box/gate.sh): frozen copy, dump with CI beside it (`--ci-after`, `--suite-file F`), verdict, coverage; writes coordinator-gate-<head>.txt and gate-<head>.json; NEVER CI
uv run proof-kit land <gated head> <outputs> [--remove <old baseline>]   # after the merge and push (was adopt.sh): the gate's dump becomes main's baseline; NEVER CI
uv run precon-score quick|full <run> <commit> <base>   # the tuner on the precon decks, and an optional Brawl set on Arena wildcards (`brawl-set <lists folder>` builds it), vs a base run; diff = diffswaps.py; root $MTG_SKILLS_PRECON_SCORE_DIR; NEVER CI
uv run slice-kit prove|card|sample|values|census|mutate|pre-review|repin|tune-diff|rebase|tokens|merge-text|merge|measure ...   # the everyday tools of a slice (ADR-0074, docs/slice-kit.md): `prove <proof.toml>` runs a work order's checks and build (exit 0 as expected, 3 differs, 1 a MUST failed); a scratch copy of a tree run with the network closed; `pre-review` exits 3 (`SEND BACK`) on a hard finding; work root $MTG_SKILLS_SLICE_KIT_DIR (else ~/mtg-skills-work/slice-kit), pool $MTG_SKILLS_PLAYED_POOL (limited's own cards too: $MTG_SKILLS_LIMITED_POOL); NEVER CI on real data
uv run xmage-kit examples <piece> [--n N] [--unread] [--shapes] [--width W]   # the XMage engine's card files, read as text, beside our records (ADR-0076, docs/xmage-kit.md): every card that uses one of its classes, with the printed paragraph, XMage's tree and our record; `draft "<card>" [--all] [--json]`: the abilities we leave unread as drafts with holes, checked by nobody; `compare <tree>` or `compare <base> <head> [--piece P]`: every ability made of mapped pieces beside ours, exit 3 where some differ; $MTG_SKILLS_XMAGE names its folder; exit 2 where nothing was looked at; NEVER CI on real data
uv run dev-guards status|selftest|check   # the programs that refuse a wrong step of a development session (ADR-0075, docs/dev/guards.md): launches, files, hand-backs, rulings, merges, commands; the coordinator alone runs `install`, only the owner switches one off
```

## deck-wizard

```bash
cd deck-wizard
uv sync                              # Install dependencies (follows symlink to mtg-utils/src)
uv run pytest ../tests/deck-wizard/ -v  # Run smoke tests
```

## cube-wizard

```bash
cd cube-wizard
uv sync                              # Install dependencies (follows symlink to mtg-utils/src)
uv run pytest ../tests/cube-wizard/ -v  # Run smoke tests
```

## rules-lawyer

```bash
cd rules-lawyer
uv sync                              # Install dependencies (follows symlink to mtg-utils/src)
uv run pytest ../tests/rules-lawyer/ -v  # Run smoke tests
```

## deck-strat

```bash
cd deck-strat
uv sync                              # Install dependencies (follows symlink to mtg-utils/src)
uv run pytest ../tests/deck-strat/ -v  # Run smoke tests
```

## lgs-search

```bash
cd lgs-search
uv sync                              # Install dependencies (follows symlink to mtg-utils/src)
uv run playwright install chromium  # First-run only; downloads Chromium
uv run pytest ../tests/lgs-search/ -v  # Run smoke tests
```

## proxy-printer

```bash
cd proxy-printer
uv sync                              # Install dependencies (follows symlink to mtg-utils/src)
uv run pytest ../tests/proxy-printer/ -v  # Run smoke tests
```

## deck-forge

```bash
cd deck-forge
uv sync                              # Install deps (FastAPI/uvicorn; follows symlink to mtg-utils/src)
uv run pytest ../tests/deck-forge/ -v  # Run backend tests
uv run download-mtgjson              # First-run only; card-data source (MTGJSON AllPrintings, ADR-0033). loader auto-discovers it
uv run deck-forge                    # Launch the backend hub + open the browser UI
uv run deck-forge-phase-crosscheck <cards.json>  # Read-only audit: diff detectors vs phase-rs parse (auto-fetches phase card-data via the pinned-PHASE_TAG release-server manifest — no cargo)
# Frontend (only to develop the UI; the built bundle is committed under frontend/dist):
cd frontend && npm install && npm run build
```

## twohg-guide

```bash
cd twohg-guide
uv sync                              # Install dependencies (follows symlink to mtg-utils/src)
uv run pytest ../tests/twohg-guide/ -v  # Smoke tests (module tests live in tests/mtg-utils/)
uv run twohg-scan --set FRA          # The 2HG card scan: ×2 cards, partner hits, CR 805.4d step triggers, removal reach
uv run limited-stats --set FRA       # Untapped.gg Arena card stats: Sealed + Premier Draft pooled view first (--event for one format; --premium-sealed / --premium-draft / --premium-json for browser-saved Premium payloads)
uv run thread-extract <saved.html>   # A Cmd+S-saved Reddit thread → comments + deck-photo paths
uv run twohg-template <out.html>     # The empty cheat-sheet spine; then guide-card-hovers <out.html> --set FRA --out <dir>
```

## Running a single test

```bash
cd mtg-utils
uv run pytest ../tests/mtg-utils/test_parse_deck.py -v            # one file
uv run pytest ../tests/mtg-utils/test_parse_deck.py::test_name -v # one test
uv run pytest -k "moxfield and sideboard" ../tests/mtg-utils/ -v  # filter
```

## Python / tooling

- Requires Python 3.12+ (`requires-python = ">=3.12"` in `mtg-utils/pyproject.toml`).
- All nine `pyproject.toml` files use `uv` as the install/runtime driver.
- CI (`.github/workflows/ci.yml`) runs the lint, format, type and test commands above and deck-forge's frontend checks; it is the authoritative source of truth for which invocations must pass. The tests run there in parts side by side: `tests/ci_parts.py` finds every test file under `tests/` and puts each in one part, and the job `test` is green only when lint and every part are. A command marked NEVER CI runs only on a machine with the card data.
