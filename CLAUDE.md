# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

### mtg-utils

```bash
cd mtg-utils
uv sync                              # Install dependencies
uv run pytest ../tests/mtg-utils/ -v  # Run tests
uv run ruff check src/ ../tests/mtg-utils/  # Lint
uv run ruff format src/ ../tests/mtg-utils/  # Format
uvx ty check src/                    # Type check (CI runs it; unpinned by design, see ci.yml)
uv run download-mtgjson              # Card-data source: MTGJSON AllPrintings + AllPricesToday (ADR-0033; ~609MB; first-run only)
uv run build-card-snapshot           # Regen the committed test card snapshot (gated; needs local MTGJSON bulk + phase card-data — auto-fetched via the phase release-server manifest, no cargo; NEVER CI)
uv run bump-phase-pin <tag>          # The scripted phase-rs pin bump (ADR-0049): edits PHASE_TAG + the generated Effect rosters, regenerates substrate / fixtures / snapshot / sidecar / signals index, writes one triage report (work it with docs/phase-pin-bump.md; step 7 fails when a card loses a concept tree; step 10 diffs arena-crosscheck's per-pin report, ADR-0064); --from-step N resumes; NEVER CI
uv run arena-crosscheck               # Arena's game logs (the /Users/Shared/mtg-arena-logs archive + live Player.log) against phase's parse, both ways (ADR-0064); --no-save-report leaves the baseline alone; keeps <archive>/reports/<PHASE_TAG>.json, the pin-bump baseline; NEVER CI
uv run arena-log-export --corpus <fork clone> --dry-run  # Archived Arena sessions → sanitized corpus files (ADR-0067): scrub + second pass + fail-closed checks, verdict table; drop --dry-run to write, --commit for one unsigned local commit (never pushes); --install-scrub once; --verify-only <dir>; --resanitize-inherited (the corpus's own files); NEVER CI
uv run proof-kit dump <source> <out>   # whole-pool dump of one tree; baseline/verdict/quick/quick-verdict/cmp/duck-*/adopt/cleanup/card (ADR-0072, docs/proof-kit.md); root $MTG_SKILLS_PROOF_KIT_DIR; NEVER CI
uv run proof-kit coverage <dump> [--pool P] [--against <dump>] [--attribute] [--summary]   # covered (a number counts it) / the land drop / partly / unread, stated and carried apart; links no number counts (by family and word) and families with no number on their own lines; work list; per-card class diff (ADR-0072); rows beside every full dump, `coverage-rows <source> <dump>` adds them to older ones; NEVER CI
uv run proof-kit gate <head> <outputs> <baseline> [--score <run> <base run>]   # the merge gate (was tools/box/gate.sh): frozen copy, dump, verdict, coverage, CI; writes coordinator-gate-<head>.txt and gate-<head>.json; NEVER CI
uv run proof-kit land <gated head> <outputs> [--remove <old baseline>]   # after the merge and push (was adopt.sh): the gate's dump becomes main's baseline; NEVER CI
uv run precon-score quick|full <run> <commit> <base>   # the tuner on the precon decks, and an optional Brawl set on Arena wildcards (`brawl-set <lists folder>` builds it), vs a base run; diff = diffswaps.py; root $MTG_SKILLS_PRECON_SCORE_DIR; NEVER CI
uv run slice-kit card|sample|values|census|mutate|pre-review|repin|tune-diff|rebase|tokens|merge-text|merge|measure ...   # the everyday tools of a slice (ADR-0074, docs/slice-kit.md): a scratch copy of a tree run with the network closed; `pre-review` exits 3 (`SEND BACK`) on a hard finding; work root $MTG_SKILLS_SLICE_KIT_DIR, pool $MTG_SKILLS_PLAYED_POOL; NEVER CI on real data
```

### deck-wizard

```bash
cd deck-wizard
uv sync                              # Install dependencies (follows symlink to mtg-utils/src)
uv run pytest ../tests/deck-wizard/ -v  # Run smoke tests
```

### cube-wizard

```bash
cd cube-wizard
uv sync                              # Install dependencies (follows symlink to mtg-utils/src)
uv run pytest ../tests/cube-wizard/ -v  # Run smoke tests
```

### rules-lawyer

```bash
cd rules-lawyer
uv sync                              # Install dependencies (follows symlink to mtg-utils/src)
uv run pytest ../tests/rules-lawyer/ -v  # Run smoke tests
```

### deck-strat

```bash
cd deck-strat
uv sync                              # Install dependencies (follows symlink to mtg-utils/src)
uv run pytest ../tests/deck-strat/ -v  # Run smoke tests
```

### lgs-search

```bash
cd lgs-search
uv sync                              # Install dependencies (follows symlink to mtg-utils/src)
uv run playwright install chromium  # First-run only; downloads Chromium
uv run pytest ../tests/lgs-search/ -v  # Run smoke tests
```

### proxy-printer

```bash
cd proxy-printer
uv sync                              # Install dependencies (follows symlink to mtg-utils/src)
uv run pytest ../tests/proxy-printer/ -v  # Run smoke tests
```

### deck-forge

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

### twohg-guide

```bash
cd twohg-guide
uv sync                              # Install dependencies (follows symlink to mtg-utils/src)
uv run pytest ../tests/twohg-guide/ -v  # Smoke tests (module tests live in tests/mtg-utils/)
uv run twohg-scan --set FRA          # The 2HG card scan: ×2 cards, partner hits, CR 805.4d step triggers, removal reach
uv run limited-stats --set FRA       # Untapped.gg Arena card stats: Sealed + Premier Draft pooled view first (--event for one format; --premium-sealed / --premium-draft / --premium-json for browser-saved Premium payloads)
uv run thread-extract <saved.html>   # A Cmd+S-saved Reddit thread → comments + deck-photo paths
uv run twohg-template <out.html>     # The empty cheat-sheet spine; then guide-card-hovers <out.html> --set FRA --out <dir>
```

### Running a single test

```bash
cd mtg-utils
uv run pytest ../tests/mtg-utils/test_parse_deck.py -v            # one file
uv run pytest ../tests/mtg-utils/test_parse_deck.py::test_name -v # one test
uv run pytest -k "moxfield and sideboard" ../tests/mtg-utils/ -v  # filter
```

### Python / tooling

- Requires Python 3.12+ (`requires-python = ">=3.12"` in `mtg-utils/pyproject.toml`).
- All nine `pyproject.toml` files use `uv` as the install/runtime driver.
- CI (`.github/workflows/ci.yml`) runs the exact commands listed above — it is the authoritative source of truth for which invocations must pass.

## Working conventions

- **Ground rules claims in the rules, not memory: use the rules-lawyer skill.** Any rules-boundary decision (is X ramp, a blink, an edict, a sacrifice outlet?), any claim about how a specific card behaves, and any CR number written into code, comments, tests, ADRs or commit messages goes through `/rules-lawyer` or its CLIs first. The skill checks both sources: the Comprehensive Rules (statute) and the per-card rulings MTGJSON ships (case law).
  - For a claim about a named card, run `rulings-lookup --card "<name>"` first, then resolve any CR numbers its rulings cite with `rules-lookup --rule <n>`.
  - For a bare rule number, `rules-lookup --rule <n>` (or `--grep`) is enough; batch the lookups.
  - For interactions, layers or timing, invoke the skill itself, which escalates past a single lookup.

  The repo's rule numbers are those of ONE release, the Comprehensive Rules of 2026-11-06 (`comprehensive-rules-20261106.txt`, in `rules-lawyer/` on the working machine; untracked): look every number up in that file and no other copy (cites written against three releases had to be renumbered site by site, 2026-12-19: a release inserts sections and every later number moves). A newer release is adopted in one slice that renumbers every cite, never by one agent for its own numbers.

  Cite what the CLI returned, and check your *description* of what a rule or keyword does against its text, not just the number. Write from the defining subrule (`rules-lookup --rule 702.NNa`). An ability word has no rules text of its own (CR 207.2c), so describe it from what its cards share. When the rule text doesn't support the claim, call it the lane's own decision instead of borrowing a rule number. Numbers recalled from memory are often wrong. Tell parallel agents the same, and spot-check their citations.
- **Review before committing.** For a change built by several parallel agents, or one touching many signal lanes, run `/simplify` over the combined diff, then `/code-review` against the uncommitted tree, fix, and only then commit. A review after the commit means an amend and a second pass.
- **An independent review before merging anything that changes a number or a tune.** A change to the derived links, the impact or mana numbers, a template row, a measured `Board` input or the swap loop (ADR-0070, ADR-0071) is reviewed by someone who did not write it before it merges, against real cards read from their oracle text, with a hand recomputation of a sample; a measurement's script is reviewed as code and one figure of it re-derived independently; each round of fixes is verified by someone other than the fixer. Every number called measured names a saved script and output, and anything else says stated. Tests and CI alone passed every fault these reviews found (Dan's standing rule, 2026-11-30).
- **Plan a measurement before running it, and have the plan checked first.** A number bound for a `Board`, a link or a template row is specified before any script runs: what it is per (a cast, a castable game, a copy seen, a turn out, a card's life), the population it covers (which cards, which turns, whose), and what it will be compared against, with the same unit and the same cards on both sides. Someone who will not write the script checks that statement first: a mismatched comparison found after the run costs a whole round (2026-12-01: a once-a-game use set against a per-turn rate, three cards' kills against 51 cards' firings and per cast against per game each produced an error that did not exist). A figure is applied only inside the population it was measured on; anywhere else it is marked carried or stated, and counted. A card whose own condition that population cannot answer reads NOTHING (unsized, with a word naming the unread condition; not covered) until its condition is read or a stated reading is chosen on purpose for its kind: a borrowed figure known to be for something else is never kept as "stated" (the owner's rule of 2026-12-16: Dispel, which counters instants only, must not read a creature counter's stop rate; a reanimation of "cards put there this turn" must not read the whole graveyard). On Brawl and Commander, how often a thing happens is read on that board's own timing and only the worth of each event is carried from limited (his "own timing, carried worth" of the same day). Nothing is built and no decision is put to Dan on a measurement until it has had its independent re-derivation (the rule above), and until then every mention of it says provisional.
- **Coverage is the finish line's meter, printed at every merge.** The owner's finish line (ADR-0073; 2026-12-15): every ability of every PLAYED card has a link with a number that counts it in some family, or is on his no-value list (restrictions on the card itself, a card ending its own stay and a mandatory tuck into its library among them; kicker and additional-cost lines, bargain, casualty, replicate, gift and waterbend among them; a spell's own "Exile this card" line; madness's discard-replacement half; an Aura's Enchant line; "as it enters, choose"; the card turning to its other face, a daybound card's day and night among them; a "perpetually gains prismatic" rider on a card the same ability conjured; its own cost paid another way or cut by a count the curve cap prices; combat-only mana; fuel for its own ability; a step that unlocks its abilities; its own colour or type; partner or companion; becoming prepared; no maximum hand size; a choice another unit reads); a stated number counts, counted apart; a quick-pass reading (its own status, worse than stated) counts, counted apart on its own line; a zero answer (0 as the number's own answer) counts as stated. `proof-kit coverage` reads one row per ability unit that every full dump writes (`_proof_kit/coverage.py` over the registry `_analysis/links/families.py`, one declaration a family; a creature's printed body is a row of its own; a land's tap-for-mana is "the land drop", covered on its own line; a type's own rule is excused: a Saga's lore counter, CR 715.3a; a Siege's exile, CR 310.12b) against the played pool (`~/mtg/tuner-work/cause-graph/coverage/out/pool.parquet`, private, outside the repo). A merge's notes carry `proof-kit coverage --summary --against <the previous baseline>`; a new link family or number adds its declaration to `links/families.py` in the same slice; a family's number says for each input whether it is measured, carried or stated (the removal, mana and token numbers do not yet: the backlog). First figures (main `b1e81d10` with the body presence): 29.2% of played nonland cards and 35.5% of play weight covered by a number, of which about half rests on a stated or unrecorded input.
- **Know what the data's columns record.** The replay tables' traps are listed in `~/mtg/tuner-work/cause-graph/17lands-tidy/TRAPS.md` (a death during the combat phase is filed as a combat kill whatever caused it; a flash permanent cast on the opponent's turn looks never cast; turns that happened without a record; what "seen" and "castable" mean). A measurement's brief links it, a new trap goes in with the card that showed it, and a new script first reproduces one of the file's known answers (a plain sorcery-speed kill spell removes about 0.94 creatures a cast).
- **A measurement over the replay data is a query over the fact tables.** `~/mtg/tuner-work/cause-graph/17lands-facts/` (its README says what ONE ROW of each table is and ends with a "before you query" list; `replay_tidy.facts()` opens them) holds what every measurement used to rebuild for itself: `turn_state` (one turn), `casts` (one card cast, with its timing and what the opponent lost), `stints` (one copy's stay on a battlefield), `seen` (one copy a player held), `events` (one side in one turn), the views `in_play`, `draws` and `ability_uses`, and the `control(...)` macro the kills rule subtracts. Built once and verified cell for cell against the base tables (2026-12-01), they turn a 20-minute Python pass into seconds: the standing checks' measured side went from about 58 minutes to 7 seconds with every figure equal. A script that walks rows in Python says why SQL could not do it. What comes from the tuner's own code (a card's removal group, its link facts) is read from a `card_groups.<sha>.parquet` named explicitly, never baked into a fact table. Throwaway scripts share one inline dependency block, identical to the byte (`duckdb`, `polars`, `pyarrow`), so `uv` keeps one environment and not one per script.
- **A check goes through the path real cards take.** A check of a number calls the public entry (`impact(card, board, side)`, `mana_made`, `bodies`) on real cards from the testkit, on the real boards, inside a two-sided range around a value computed by hand; a test that pins a board to a simplified instance tests mechanics only and proves nothing about a card. The standing checks (`~/mtg/tuner-work/cause-graph/impact/standing_checks.sh`: the absolute readings a plain kill, a permanent's turns out and an ability's use rate must reproduce, and the per-seen-copy comparison with real removals) run before a hand-back, and their output goes with it.
- **One decision, one slice.** A change to a number is built, checked, reviewed and merged for one decision at a time; a review's findings and a new ruling open the next slice instead of growing the branch (the measured-values block took nineteen rounds as one branch). A fresh agent takes each slice from a written state, not from a long history.
- **Run CI's checks the way CI sees the machine before pushing.** CI has no card data. Your local MTGJSON bulk and phase cache hide failures that only appear without them, such as a test that silently reads the bulk or a memo that only fills correctly when phase data exists. Run every step in `.github/workflows/ci.yml` (ruff, `uvx ty check src/`, every pytest suite in ci.yml, the frontend checks), with the test suites under `HOME=<empty dir> MTG_SKILLS_CACHE_DIR=<empty dir>`. Keep `UV_CACHE_DIR` pointing at the real uv cache so `uv` still works.
- **Extend the shared walks; don't clone them.** A read over phase's Card IR first checks `_card_ir/crosswalk/` (`reads.py`, `core.py`) for an existing walk and parameterises it, rather than writing a lane-local copy. When briefing parallel agents, say so explicitly: each one can't see the helpers the others are writing.
- **A slice follows `docs/dev/rules.md`** (ADR-0074): numbered by work order, its words in `docs/dev/glossary.md`, where things live in `docs/dev/map.md` (a test keeps it current), its tools `slice-kit` (`docs/slice-kit.md`): `card`, `sample`, `census`, `mutate`, `repin`, `pre-review` (it can send a slice back), `tokens`, `merge-text`, `measure`. Read the rules and the map before you build or review.
- **Check the backlog before proposing work.** `docs/plans/backlog.md` lists open follow-ups and the verdicts past reviews already reached ("don't re-suggest"). Add what you find but don't finish. Delete or update an entry in the same commit that ships its fix, including `docs/plans/*.md` items it closes. Before acting on an entry, re-check it against the code, since entries have gone stale before.
- **An amendment to ADR-0070 is a new file.** Its amendments live one to a file under `docs/adr/0070/` (the ADR itself keeps the decision, an index and the consequences). A slice writes its section as a new file there, named `YYYY-MM-DD-<title>.md`, and never appends to another slice's file; code and docs refer to an amendment by its title. At merge, whoever merges adds the amendment's line to the ADR's index; CLAUDE.md's `_analysis/links/` MAP below changes only when a module, a public entry or a unit changes (since 2026-12-16: CLAUDE.md loads into every agent's context, so the merge-by-merge history lives in the amendment files, not here).
- **A parse gap is closed in the tree; family code never reads a clause's text.** Links and lanes read phase's typed tree by the shared reads. A clause phase leaves unparsed is read ONCE, by the correction layer under `_card_ir/`, which puts what it reads into the tree: first choice a structure-keyed `misparsed_shapes` row that writes phase's own typed form (with its `retirement_canary`); where phase has no form, a mark the recovery stage sets on the node when the tree is built (`recovery._with_parked_facts`: `ConceptNode.opens_on_event`, `stated_damage`, `discard_count`, `unless_discard`, `bare_reading`; an unparsed cost's `crosswalk.core.UNPARSED_COST_ATTR`); link code calling a clause-grammar reader on a clause's text is the pattern that was removed (the owner's steer of 2026-12-15; ADR-0070's amendment "link code reads the tree, never a clause's text"). `test_links_read_the_tree_guard.py` fails on any binding of `clause_grammar` or `recovery`, a name from `recovery` outside its pinned list, or a `.raw` / `.description` read under `_analysis/links/`, and pins every other module's sites (358, most of them in the lanes) in an allowlist that may only shrink. A slice that types a parked clause changes what every lane sees and is scored; a brief never forbids a tree change to keep a slice small.
- **Every phase-misparse workaround can retire itself.** It is either a bridge-ledger row (ADR-0048) or code guarded by a `retirement_canary`-marked test that fails once phase fixes the parse. `bump-phase-pin`'s graduation step runs both. Fix a misread once per shape, keyed on phase's structure, in the correction layer under `_card_ir/` (`field_corrections`, `overlay_corrections`, `recovery`, `dropped_keywords`, `dropped_clauses`; a misparsed shape every lane must see rewritten on the raw face records by `misparsed_shapes`; a renamed shape too many reads key on is written back in its old form by `shape_compat`, with a canary for when phase reverts), so every lane sees the corrected tree; keep ledger rows for one card's oddity.

## Architecture


Mono-repo for MTG-related Claude Code skills. Each skill lives in its own directory matching the `name` field in its SKILL.md frontmatter.

**Source layout.** The canonical source lives in `mtg-utils/src/mtg_utils/`. `deck-wizard/src`, `cube-wizard/src`, `rules-lawyer/src`, `deck-strat/src`, `lgs-search/src`, `proxy-printer/src`, `deck-forge/src`, and `twohg-guide/src` are **symlinks** to that directory. Editing a file through any skill's `src/` edits the shared source — there is exactly one copy. Each skill's `pyproject.toml` re-declares only the CLI entry points it ships; the Python package is installed once per skill `.venv` but all eight point at the same files.

**Where the descriptions are.** What each script, shared module and skill does, in full, is in
[`docs/architecture.md`](docs/architecture.md) (one paragraph a script or module, as this section used to hold
them): read the part you need there, by `grep -n` for the module's name. A change to a module, a public entry
or a behaviour updates its paragraph THERE; this file changes only when a command, a convention, the links map,
a testing rule or a format row changes. The skills, each in its own directory:

- **mtg-utils**: the shared Python package (`mtg_utils`): every CLI script, the shared library modules, the Card IR correction layers, the `_analysis` core, the tuner; `_phase.PHASE_TAG` pins phase-rs (currently `v0.133.0`) for the playtest binaries and the Card IR card-data.
- **deck-wizard**: builds and tunes decks in every format (a 13-step pipeline).
- **cube-wizard**: builds and tunes cubes (a 10-step pipeline).
- **rules-lawyer**: answers rules questions from the Comprehensive Rules and per-card rulings.
- **deck-strat**: writes a Strategy Guide for a finished Commander-family deck.
- **lgs-search**: sources a card list across local stores and one marketplace.
- **proxy-printer**: renders printable PDF proxies for a deck and its tokens.
- **twohg-guide**: builds a Two-Headed Giant sealed cheat sheet for one set.
- **deck-forge**: the collaborative browser deckbuilder: a FastAPI hub over the deterministic core, a committed Svelte SPA.

### The `_analysis/links/` map

- **`_analysis/links/`** — Links derived from the rules and the parsed cards, one event family at a time (ADR-0070), and the per-card NUMBERS built on them. A link is one way a card's own text makes something happen, with facts and never a verdict; a number says how much, per seen copy over a game, in its own unit, in parts that are never summed across units, each part with a status (measured, carried, stated) and a word where it is unsized. THE HISTORY is not here: `docs/adr/0070-card-fit-is-derived-from-causes-and-waits.md` indexes one amendment file a slice under `docs/adr/0070/` (the paragraph this map replaced is kept whole at `docs/adr/0070/claude-md-links-paragraph-2026-12-16.md`); known faults are in `docs/plans/backlog.md` and in each amendment's "BEFORE ANYTHING READS THIS NUMBER". The map:
  - `deaths.py` (`DeathLink`; `card_leave_links(card, share)`, `card_death_links`, `feeds(link, wait)`): a permanent leaves the battlefield, a creature dies; `death_rules.py` gates it against the Comprehensive Rules. `labels.py`: the named views over the links that the lanes and rows read (`removes`, `removes_for_the_row`, `sweeps_for_the_row`, `edicts`, `blinks_others`, the `KEY_VIEWS`).
  - `impact.py`: the REMOVAL number `impact(card, board, side)` (creatures removed); the measured `Board` (`LIMITED`, `BRAWL`, `COMMANDER`: every input marked); the shared machinery every number calls (`uses`, `use_turns`, `paced`, the count-once ceiling, `Board.arrival`, the one condition value); `bodies` (creature tokens, links in `bodies.py`; bodies that are no token, an earthbend's land and a face-down 2/2: `made_body_impact.made_bodies(card, board)`, points of win chance, QUICK PASS, links `bodies.MadeBodyLink`, read by nothing the tuner reads). `noncreature_impact.permanents_removed` (opposing artifacts, enchantments, planeswalkers, battles and lands removed, as events, no worth yet; on limited a timed single-target removal is HELD for a target, unsized on the other boards; on Brawl and Commander a sweep of the opponents' artifacts, enchantments or lands reads the board's own count of them, QUICK PASS).
  - `mana.py` / `mana_impact.py` / `mana_use.py`: `ManaLink`; `mana_use.mana_with_a_use(card, board)` is the family's number, in MANA THAT HAD A USE (the owner, 2026-12-16): a rock's, a mana creature's and a land put's net mana at the measured use share by turn and amount (`data/mana_use_share.json`), mana an ability asks for counted against it as far as it had a use, a land's tapped entry priced AS PLAYED (a shock land instead pays its life, in `life_moved`); a ritual at its measured pooled share and a Treasure-like token by a held stock; one-shot mana a permanent adds (its own enters, a chapter, a once-only trigger, an ability that spends its own permanent) at the ritual's share, QUICK PASS; restricted mana at that share times the share of your casts the restriction allows (stated; `ManaLink.spend_on`); X and bounce lands are unsized with their slice's word until the later mana slices (`drafts/design-mana-that-had-a-use.md`); an extra land play or a land put from the hand reads the LAND LEAD (`mana_impact.lead_kind`, `data/land_lead.json`: the land lead's lands that had a use (FDN and MKM; measured on the play's own turn only), per made play or per turn a static is out, STATED with a printed range, MIRROR the upper end; Brawl and Commander carried), a conditional, repeating, event-opened or paid one, or one on a card that gives lands up, unsized with its word. `mana_impact.mana_made(card, board)` (mana MADE beyond the land drops, two to three times what was spent) stays beside it as information and is never added to it.
  - `draws.py` / `draw_impact.py`: `DrawLink` (a `discard` route: a card a hand loses); `cards_gained(card, board, deck=)` (cards); `cards_lost(card, board)` (QUICK PASS, two parts never added to each other or to the cards gained: an opponent's cards lost, your cards given up).
  - `life.py` / `life_impact.py`: `LifeLink`; `life_moved(card, board)` (life points: yours, theirs, everyone's, aimed).
  - `countering.py` / `counter_impact.py`: `CounteringLink`; `spells_stopped(card, board)` (opposing spells stopped: measured, inferred and stated parts; on Brawl and Commander LIFTED for the kinds the model fits, stated, the one-opponent reading beside it as an unread lower end, `data/counter_lift.json`; counters on permanents and cost-feature cards unsized there). A narrowed counter (a kind the cast-rate file has a row for) and one that returns the spell to the library's top read the plain counter's stops, QUICK PASS; one that returns it to the hand or exiles it with a return is a delay and stays unsized. Ward and "becomes the target" counters are PROTECTION, never stops.
  - `enters.py` / `arrivals_impact.py`: `EnterLink`; `arrivals(card, board)` (cards put onto the battlefield without being cast, as events, the arriving creatures' worth beside them in points); eight of its unsized words read by the quick pass's rows (`quick_reading`, marked quick pass).
  - `graveyard_moves.py` / `graveyard_impact.py`: `GraveyardLink`; `graveyard_cards_moved(card, board)` (cards moved out of a graveyard).
  - `cost_changes.py` / `cost_impact.py`: `CostLink`; `mana_saved(card, board, deck=)` (mana a cost change moves: yours, a tax on you, the opponents' parts apart; a card's own cut the curve cap does not price, the mana its one cast saves, QUICK PASS).
  - `creature_body.py` / `body_presence.py`: `presence(card, board, side)` (points of win chance: a rent per turn on the battlefield by kind of body and measured keyword; on Brawl and Commander on the board's own cast timing with limited's rent carried, `profiles`); `arrival_attack` (haste, in an opponent's life points, kept apart).
  - `boosts.py` (`BoostLink`; `card_boost_links(card)`, `card_left_out`, `link_word`): what a card does to a creature's body (power / toughness, a keyword; held by a counter, a static, an attachment, one turn; on itself, one creature, a group, the bearer), as facts. `boost_impact.py`: `boosted(card, board)` (points of win chance, counters placed beside as events): the number for +1/+1 COUNTERS (the band difference of the body's rent on the creature the counter lands on; a card that spends its own counters is unsized), for ANTHEMS (a static P/T boost of your creatures: the source's turns out x the creatures its group reaches x the band difference) and for LASTING KEYWORD GRANTS to a group (the keyword's measured rent x the share of bodies printing without it), all STATED (the owner's decisions 29, 30 and 32); haste and reach grants, conditional and narrowed-with-no-cell statics are unsized with their words; for AURAS AND EQUIPMENT (a boost held by an attachment: an Equipment rents while it is out and its equip ability mirrors that worth, counted once; an Aura is a stock from its cast, gone with its bearer; the equips' mana its own negative figure in mana that had a use, never added; an Equipment that brings its own first creature, bestow and reconfigure unsized), all STATED. `trick_impact.py`: `link_trick(link, card, board)`: the number for a ONE-TURN BOOST cast as an instant on one creature (a plain pump, with a non-protective keyword, or with a draw), from the trick measurement (`data/trick_inputs.json`): three parts never added: opposing creatures removed, YOUR CREATURES KEPT (a unit of its own) and the opponent's life points, per seen copy (stated), Brawl and Commander by the board's arrival casts over limited's; a modal spell's pump mode, a pump-all of your creatures and a pump beside another effect read alone, QUICK PASS; every other one-turn boost (a keyword-only grant, a shrink, an X or counted amount, a multi-target pump) has NO NUMBER YET (the design: `drafts/design-boosts.md`; a number reads the link's `held`, never its coverage word). The lanes are not switched. QUICK PASS (batch Q3): a static on the card's own body under a condition (its rents on its own body, added beside the card's other abilities), keyword counters (the keyword's stock where it lands) and the counters your creatures enter with; a static's haste under a condition and a haste grant stay unsized. Also QUICK PASS: a printed prowess at your noncreature casts a turn, adapt's counters once, endure's counter arm; a COUNTED boost of a lasting kind at the count the board carries (your creatures by their spread, lands, a basic type, devotion), level by level. `ability_boost_impact.py`: `ability_boosts(card, board)` / `link_ability_boost(link, card, board)`: the number for a ONE-TURN BOOST DELIVERED BY AN ABILITY (activated, attack-triggered; the M-T2 use rate per round out, `data/ability_boost_rates.json`, times half a round of the lasting reading, the arrival turn's uses beside; its mana the boost family's "abilities' mana", never added); a triggered one read BY RULE (decision 79: one use an arrival or chapter turn, one a turn for a step, `Board.event_rate` a turn for any other event, half a round each) and a thin cell read anyway, both QUICK PASS; loyalty abilities unsized until their cost is on the link; the rest STATED, Brawl and Commander carried.
  - `protection.py` (`ProtectionLink`; `card_protection_links(card)`): what a card's text protects (itself, a chosen permanent, a group, the bearer, a spell, you), from which kinds of answer (`stops`, with what `passes`: the keyword-to-answers table is the Comprehensive Rules'), aimed by whom, for how long, at what cost, as facts. `protection_impact.py`: `protected(card, board)` (points of win chance; the busy-turn split, the redirected answer and the answers stopped beside it as parts never added): the number for a LASTING KEYWORD ON THE CARD'S OWN CREATURE BODY (hexproof, shroud, "can't be the target", indestructible), the share of each step's departures the keyword stops (the measured cause table `data/protection_inputs.json`) turned into extra turns of the body's presence; combat deaths stopped by indestructible are a stated step; Brawl and Commander carried (the owner's decisions 37 to 40). LASTING GRANTS TO OTHERS (the grants' slice): a static's grant to a group of your creatures (the source's turns out x the creatures it reaches x the share of their departures the keyword stops, counted to the first order, the repeat saves beside as information), an Equipment's to its bearer (the board's average creature; its equip ability mirrors that worth, counted once; the equips' mana counted once across the boost and protection families) and an Aura's (from its cast, gone with its bearer), all STATED on carried inputs. A noncreature, protection from a quality, a conditional or back-face grant, a grant aimed by the opponent and one-shots have NO NUMBER YET (`drafts/design-protection.md`). Ward and "becomes the target" counters are cited from `countering.py`. "CAN'T BE COUNTERED" (`uncounterable_impact.py`: `kept(card, board)`): the spell keeps `p_c` (the countered share, measured on permanents, inferred on instants and sorceries) of each of its own numbers in their own units, its points added, a group's counters dodged as events; carried on Brawl and Commander. WARD {1} to {3} on the card's own creature: a hexproof that works the share of aimed casts lost unpaid (stated, quick pass; deterrence unread), the opponents' tax beside as INFO; other wards unsized with their words. A CAST LOCK ("your opponents can't cast spells during your turn"): the opposing casts it forbids, events in answers stopped, QUICK PASS, never added.
  - `taps.py` (`TapLink`; `card_tap_links(card)`): what a card's text does to another permanent's tapped state, as facts (taps one, a group or an Aura's bearer; keeps it down by a next-untap-step rider, stun counters or an Aura's lock; makes permanents enter tapped; whose and how many, one board for a target or defending player). `tap_impact.py`: `permanents_tapped(card, board)` (EVENTS per seen copy, no worth, decision 67): opposing permanents TAPPED, untap steps KEPT DOWN, opposing permanents made to ENTER TAPPED, three units never added; stated but for a repeating, unconditional creature tap and an "enter tapped" static on limited; own, noncreature, stolen, granted, X-counted, tapped-target and conditional-lock taps unsized with their words. Read by the registry alone.
  - `mill.py` (`MillLink`; `card_mill_links(card)`): a card's mills as facts (whose library: yours, an opponent's, each player's, a target player's; how many; a later take from the milled cards; granted). `mill_impact.py`: `cards_milled(card, board)` (EVENTS per seen copy, no worth: cards milled from your library and the opponents', never added, a target player's aimed at your own beside; no library cap; X, counted, half-library, replacement, opponent-decided and granted mills, and a mill whose player an event names with no target, unsized). Read by the registry alone.
  - `locks.py` (`LockLink`; `card_lock_links(card)`): a static that keeps another creature from attacking or blocking, or removes its abilities, as facts. `lock_impact.py`: `creatures_locked(card, board)` (EVENTS per seen copy, no worth: opposing creatures KEPT FROM ATTACKING, KEPT FROM BLOCKING, BLANKED, and the TURNS an Aura's lock holds, never added); an Aura's lock one event a cast held for a target, stated (Brawl and Commander quick pass); a group's static, a tax, a condition, yours, a boost Aura's rider, a lock the removal number already reads and bestow unsized with words; one-shot locks build no link. Read by the registry alone.
  - `effect_events.py` (`EffectEventLink`; `card_effect_event_links(card)`) / `effect_events_impact.py`: `events(card, board)` (EVENTS per seen copy, QUICK PASS, one part per effect and side, never added): the effects NO family reads (decision 82), only on units the coverage classes leave unread without it, read from the registry at call time (`families.effect_event_links`); the kinds in and out, and one unsized (meld), in `data/effect_events.json`; statics and replacements stay open ("a static no family reads").
  - `ambush_impact.py`: `ambush(card, board)`, the card family `ambush` ("flash ambush", decision 66): a FLASH CREATURE's arrival on the opponent's turn, events per seen copy in three units never added: opposing creatures killed, your creatures kept (0: inside the control's error), your life kept; by the printed body's band and whether the opponent attacked (M-F, `data/flash_ambush.json`), all STATED; Brawl and Commander carried, times the board's casts. In: a front creature face printing Flash, no counted kill of theirs on limited, no countering link (ward too); the rest unsized with words; a life link of its own reads no life kept.
  - `terms.py` (the terms of an instruction: who decides, what is given up, conditions, exclusive outcomes) with `legacy.py` (the tables of departures, which may only shrink), `outcomes.py`, `supplies.py`, `spreads.py`, `cast_turn.py`.
  - `quick_pass.py`: THE QUICK PASS's one home (the owner's decisions 74, 75 and 80): the table `data/quick_pass.json` (one row a kind: its reading, why, which way it errs; the `out` keys a quick reading never takes) and the calls every number makes (`admits`, `factor`, `row_for`, `reread`, `lifted`): a part a row reads has the status QUICK PASS (worse than stated, the readout's `q`, its own line on the meter). A card's SECOND CAST (flashback, escape, harmonize and kin; decision 83) is the card family `second cast` (`families.SECOND_CAST`): the card's own numbers again, each in its own unit, at the second cast's cost and turn (`cast_turn.second_cast`).
  - `families.py`: THE REGISTRY, one declaration a family (its links, its number's entry, its units, how its inputs stand), read by `proof-kit coverage` and by the READOUT `_analysis/value_readout.py` (`deck-tune --values`, `tune(values=True)`: every card's numbers by family beside the swaps, off by default; ADR-0073's amendment "the value readout"; the tuner's decisions never read it). `ability_classes.py`: an ability unit's class for the coverage rows. A SECOND CAST (decision 83): the card family "second cast" reads every family's figures again on `impact.cast_again(board, cost)` (the arrival moved to the turn after the first cast, at the second cast's cost), its own parts, QUICK PASS; mayhem and disturb read nothing with their words.
  - Inputs are pinned files under `mtg_utils/data/` (`general_inputs.json`, `board_length.json`, `arrival.json` (its `level` block: Brawl's and Commander's cast-given-seen level fitted to Historic Brawl play, limited's shape kept), `stay.json`, `body_presence.json`, `haste_arrival.json`, `counterspell_inputs.json`, `graveyard_supply.json`, `noncreature_supply.json`, `own_cast_rates.json`, `tapped_land_price.json`, ...), each written by a saved script beside its measurement under `~/mtg/tuner-work/cause-graph/impact/` and its digest pinned by a test; a number's module holds no numeric literal but 0 and 1.
  - Standing rules of the owner's that every number follows: a figure is used only for the kind of card it was measured on, else UNSIZED with a word (see "Plan a measurement" above); a symmetric effect keeps its parts apart; on Brawl and Commander own timing, carried worth; a new family or number adds its coverage registry row in the same slice.

## Supported Deck Formats

| Format | Deck Size | Copy Limit | Sideboard | Arena | Legality Key |
|--------|-----------|------------|-----------|-------|-------------|
| commander | 100 | 1 (singleton) | No | No | commander |
| brawl | 60 | 1 (singleton) | No | Yes | standardbrawl |
| historic_brawl | 100 | 1 (singleton) | No | Yes | brawl |
| competitive_brawl | 100 | 1 (singleton) | No | Yes | competitivebrawl (`restricted` = banned as a commander) |
| standard | 60 | 4 | 15 | Yes | standard |
| alchemy | 60 | 4 | 15 | Yes | alchemy |
| historic | 60 | 4 | 15 | Yes | historic |
| timeless | 60 | 4 | 15 | Yes | timeless |
| pioneer | 60 | 4 | 15 | Yes | pioneer |
| modern | 60 | 4 | 15 | No | modern |
| premodern | 60 | 4 | 15 | No | premodern |
| legacy | 60 | 4 | 15 | No | legacy |
| vintage | 60 | 4 (restricted=1) | 15 | No | vintage |
| sealed | 40 (minimum) | none | the unused pool | Yes | pool containment (no key) |
| draft | 40 (minimum) | none | the unused pool | Yes | pool containment (no key) |

## Supported Cube Formats

| Format | Default Size | Card Pool | Rarity Filter | Commander Pool |
|--------|-------------:|-----------|---------------|----------------|
| vintage | 540 | Full eternal | — | No |
| unpowered | 540 | Full eternal (Power 9 banned) | — | No |
| legacy | 540 | Legacy-legal | — | No |
| modern | 540 | Modern-legal | — | No |
| pauper | 540 | Full eternal | commons only | No |
| peasant | 540 | Full eternal | commons + uncommons | No |
| set | 360 | Single set | — | No |
| commander | 540 | Commander-legal | — | Yes |
| pdh | 540 | Full eternal | commons (main) | Yes (uncommons) |

## Testing

Tests live in `tests/mtg-utils/` (package tests), `tests/deck-wizard/` (deck skill smoke tests), `tests/cube-wizard/` (cube skill smoke tests), `tests/rules-lawyer/` (rules-lawyer skill smoke tests), `tests/deck-strat/` (deck-strat skill smoke tests), `tests/lgs-search/`, `tests/proxy-printer/`, `tests/deck-forge/`, and `tests/twohg-guide/` (twohg-guide smoke tests), outside the skill directories so they aren't installed. Use `unittest.mock` for HTTP calls. No real network calls in tests.

**Tests never touch the real caches.** `tests/conftest.py` sets `MTG_SKILLS_TREE_STORE=none`, `MTG_SKILLS_CARD_IR_SPANS=none` and `MTG_SKILLS_SIGNALS_INDEX=none` (the whole-pool signals index beside the bulk, which a tuner test under a real HOME would otherwise rebuild and rewrite with the worktree's code: `signals_index.load_signals_sidecar` then reads, builds and writes nothing), and an autouse fixture detaches every write-back sidecar (`write_back.detach_all`) and redirects the lazy phase-records sidecar. A test of one of these stores builds its own in a tmp dir. A new persisted cache follows the same rule: off or redirected under tests, keyed on the code it depends on. A module-level name bound twice in `_analysis/links/`, `_analysis/lanes/` or `_card_ir/crosswalk/` fails `test_no_duplicate_bindings.py` (the second binding silently wins at import: it has zeroed a label's reads once and changed a constant's value once).

**Deck-CLI tests and the acquisition seam (ADR-0046).** A deck CLI test exercises the tool by passing a small Scryfall-shaped bulk JSON via `--bulk-data` (the `sample_bulk_data` fixture from `tests/mtg-utils/conftest.py`) alongside a deck JSON, rather than constructing a hand-built hydrated-card list — `HydratedDeck.acquire` does the join and sidecar bookkeeping itself, the same seam production uses.

**Real-card test fixtures (ADR-0056).** Every test that needs a real card's data — oracle text, type line, keywords, cost, P/T, legalities — gets it by name from `mtg_utils.testkit`, never by typing it in. Only per-printing facts the snapshot omits (rarity, set, `games`, prices, ownership) are written by hand, overlaid on the real record (`{**test_card("Forest"), "rarity": "common", "games": ["arena"]}`). Synthetic records are for testing machinery only and use obviously fictional names. A new name is a literal `test_card("…")` argument plus a `build-card-snapshot` run. Signal tests evaluate the SAME Card IR real cards parse into — not a hand-built `_ir(Ability(...))` shape that drifts from production. `mtg_utils.testkit` serves `test_card(name)` (minimal Scryfall record), `test_card_ir(name)` (the compat `Card`, built on demand from the snapshot's stored raw phase face records — the same shape `ir_for` serves in production), `test_signals(name)` (the production `extract_signals`, with the concept-tree memo pre-seeded from those records), and `test_phase_records(name)` (the raw phase face records themselves, for a test of the strict-load / overlay / correction layer below the trees — the crosswalk suites' old `crosswalk_fixture_cards.json` merged in here) from a committed snapshot at `tests/fixtures/card_snapshot.json` (schema 2) — so real crosswalk trees run in CI with **no** sidecar/bulk/phase/network. The snapshot is usage-derived: `build-card-snapshot` AST-scans the tests (and their `conftest.py` modules) for testkit usage — direct literals, `parametrize` columns, literal loop tuples, `_REAL_CASES` name-table values, and any module-local wrapper that forwards a name into the testkit core (derived per module, never hand-listed) — plus every theme preset's `should_match` / `should_not_match` name read straight from the registry (a preset fixture is proven against the snapshot's real record, never hand-typed oracle text) and every bridge-ledger pin, resolves each name to its gameplay printing, stores its minimal Scryfall record plus its raw phase face records (the INPUT, never a baked IR), and self-validates that the minimal record loses no signal vs the full bulk record. It carries the `crosswalk_sidecar_version` and `phase_tag` it was captured at; loading asserts both match, so a schema / compat / phase bump fails loudly until the snapshot is regenerated. The card-data source is MTGJSON: `build-card-snapshot` sources the minimal records from the MTGJSON-backed `bulk_loader`; the stored phase records are phase's own parse either way. The flagship consumer is `tests/deck-forge/test_signal_keys_real_cards.py` (every served key proven against a real card via `_REAL_CASES`, plus a corpus test asserting every emitted key is manifest-served).
