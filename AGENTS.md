# AGENTS.md

Guidance for every coding agent that works in this repository, whatever program runs it. Claude Code loads it through
`CLAUDE.md`, which adds what only Claude Code needs. Keep it short: every agent reads it on every turn. A rule's full text
lives in the document its line points to.

## What this is

Skills for Magic: The Gathering work. All code is ONE Python package, `mtg-utils/src/mtg_utils/`; every other skill's `src/` is
a symlink to it, so a file edited through any of them is the one copy. Each skill's `pyproject.toml` declares only the commands
it ships. Python 3.12 or later, everything through `uv`.

- **mtg-utils**: the package: every command, the shared modules, the Card IR correction layers (`_card_ir/`), the `_analysis`
  core, the tuner. `_phase.PHASE_TAG` pins phase-rs, whose parse of the cards we read (currently `v0.155.0`).
- **deck-wizard**, **cube-wizard**: build and tune decks and cubes. **deck-forge**: the deckbuilder in the browser (a FastAPI
  hub, a committed Svelte page). **deck-strat**: a strategy guide for a finished deck. **twohg-guide**: a Two-Headed Giant sealed
  sheet for one set. **rules-lawyer**: rules questions from the Comprehensive Rules and the rulings. **lgs-search**: a card list
  across local stores and one marketplace. **proxy-printer**: printable proxies.

## Commands

```bash
cd mtg-utils
uv sync
uv run pytest ../tests/mtg-utils/ -v          # one file; one test: <file>::<name>; by words: -k "moxfield and sideboard"
uv run ruff check src/ ../tests/
uv run ruff format src/ ../tests/
uvx ty check src/                             # types; unpinned by design
uv run download-mtgjson                       # the card data, first run only (about 609 MB; ADR-0033)
```

Every other skill: `cd <skill> && uv sync && uv run pytest ../tests/<skill>/ -v`. deck-forge also has `uv run deck-forge` (the hub
and the page) and its page (`cd frontend && npm install && npm run build`; the built bundle is committed); lgs-search needs
`uv run playwright install chromium` once. `.github/workflows/ci.yml` is the source of truth for what must pass; the tests run there in parts (`tests/ci_parts.py`).

The tools of this repo's own development, NEVER in CI (they need card data CI has not):

| tool | what it is for | described in |
|---|---|---|
| `slice-kit` | the everyday tools of a change: `card`, `sample`, `census`, `mutate`, `prove`, `pre-review`, `measure`, `merge` | `docs/slice-kit.md` |
| `proof-kit` | dumps of the whole card pool, `coverage`, the merge `gate`, `land` | `docs/proof-kit.md` |
| `precon-score` | the tuner over the precon decks against a base run | `docs/proof-kit.md` |
| `dev-guards` | the guards: `check`, `status`, `selftest`, a method's `verdict` | `docs/dev/guards.md` |
| `xmage-kit` | another engine's reading of a card beside ours: `examples` of a class (before you write a parser rule), `draft` of a card, `compare` of two trees | `docs/xmage-kit.md` |
| `bump-phase-pin <tag>` | moves the pin, writes one report to work through | `docs/phase-pin-bump.md` |
| `build-card-snapshot` | the committed snapshot the tests read real cards from | `docs/dev/testing.md` |
| `arena-crosscheck`, `arena-log-export` | Arena's game logs against phase's parse; the shared log corpus | ADR-0064, ADR-0067 |

## What a program refuses

Checked at every commit (git's hook), in the test suite, at the merge and by GitHub; in Claude Code before the step runs. A
refusal says what is missing and what mends it. Nobody goes round one, and only the owner switches one off (`docs/dev/guards.md`).

- A new file under `data/` with no method note (`docs/dev/methods/`).
- A parser rule that holds one card's sentence, matches plain text, or says a card's words otherwise.
- Handing back work before `slice-kit pre-review` passed on that very commit in a clean tree.
- A rule number or a card in a hand-back or a ruling that was not looked up.
- A merge without an independent reviewer's verdict on that version, or before GitHub is green on it.
- Deletes outside our folders, stopping programs by name, `git stash`, a push outside `slice-kit merge`, skipping the commit check.

Outside Claude Code, turn git's hook on once a clone: `git config core.hooksPath mtg-utils/src/mtg_utils/_guards/githooks`.

## What you hold yourself

Each line's reasons and its full text: `docs/dev/conventions.md`.

1. **The game's rules come from the rules, a card from its printed text**, never from memory: `uv run rules-lookup --rule <n>`
   (or `--term`, `--grep`), `uv run rulings-lookup --with-rules --card "<name>"`, from `mtg-utils/`; interactions through the
   rules-lawyer skill. The repo cites ONE release, 2026-11-06; in a worktree `rules-lookup` needs `--rules-file` with main's copy
   (`rules-lawyer/comprehensive-rules-20261106.txt` of the main checkout; the file is untracked). An ability word has no rules text (CR 207.2c). What the rules do
   not say is our own decision and is called that.
2. **Code reads the tree, never a card's words.** Only our parser reads words, by a rule for a sentence's pattern that phase
   could take over; a line nobody reads stays unread and says so. A misread is mended once per shape, in `_card_ir/`.
3. **Every workaround for phase retires itself**: a ledger row, or a canary test that fails once phase reads it.
4. **Look for the shared read before you write a walk**: `_card_ir/crosswalk/reads.py` and `core.py`; `_analysis/links/terms.py`,
   `how_many.py`, `having.py`, `gates.py`.
5. **A number says for each input whether it is measured, carried or stated**, and a figure is used only for the kind of card it
   was counted on; anything else is UNSIZED, with a word. No numeric literal but 0 and 1 in number code.
6. **A measurement's plan is checked before it runs, its result re-derived by someone else before anything reads it.** What the
   replay data's columns mean, and the fact tables to ask: `docs/dev/conventions.md`.
7. **Whoever reviews did not write it.** They read real cards and work a sample by hand; fixes are checked by someone other than
   the fixer. One decision, one slice.
8. **A test of a number takes the path real cards take**: the public entry, real cards from `mtg_utils.testkit`, the real boards, a
   two-sided range worked by hand (`docs/dev/testing.md`).
9. **CI has no card data**: run its checks under an empty HOME and `MTG_SKILLS_CACHE_DIR` before you push.
10. **Read `docs/plans/backlog.md` before you propose work** (its settled half is not to be suggested again); an entry goes in the
    commit that ships it.
11. **An amendment to ADR-0070 or ADR-0073 is a new file** under `docs/adr/0070/` or `0073/`; whoever merges adds its index line.
12. **This repo is public**: no account names, addresses or tokens, and no quoting the owner.

## Where to start

| your job | read first |
|---|---|
| build or mend a slice | `docs/dev/rules.md`, then `docs/dev/map.md` by `grep -n` |
| a rule of our parser | `.claude/skills/parser-rules/SKILL.md` |
| a new way of reading cards, or a table by hand | `.claude/skills/new-method/SKILL.md`, `docs/dev/methods/README.md` |
| the links and the card numbers | `docs/dev/links-map.md`, by the module's name |
| review a slice | `docs/dev/rules.md`, `docs/dev/review-brief-template.md` |
| tests and their cards | `docs/dev/testing.md` |
| every command, with its options | `docs/dev/commands.md` |
| what a module or script does | `docs/architecture.md`, by `grep -n` for its name; a change to it updates its paragraph there |
| a word you do not know | `docs/dev/glossary.md` |
| why something is as it is | `docs/adr/` |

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
| timeless | 60 | 4 (restricted=1) | 15 | Yes | timeless |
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

## Agent skills

### Issue tracker

Specs and tickets live as GitHub Issues on `dan-blanchard/mtg-skills`, which is public; `docs/plans/backlog.md` stays the list of follow-ups from the tuner work. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default roles, each label named like its role. See `docs/agents/triage-labels.md`.

### Domain docs

Multi-context: `GLOSSARY-MAP.md` at the root points at one `GLOSSARY.md` per area, and every decision is in `docs/adr/`. See `docs/agents/domain.md`.
