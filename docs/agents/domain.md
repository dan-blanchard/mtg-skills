# Domain Docs

How the engineering skills should consume this repo's domain documentation when exploring the codebase.

## Before exploring, read these

- **`GLOSSARY-MAP.md`** at the repo root: it points at one `GLOSSARY.md` per context and says how the contexts relate. Read each one relevant to the topic.
- **`docs/adr/`**: read ADRs that touch the area you're about to work in. All decisions are here; the contexts have no ADR folders of their own.
- **`docs/dev/glossary.md`**: the words of this repo's development process (slice, work order, gate). Read it when you build or review a slice.

`deck-wizard` and `rules-lawyer` have no `GLOSSARY.md` yet. **Proceed silently**: don't flag the absence or suggest creating one upfront. The `/domain-modeling` skill (reached via `/grill-with-docs` and `/improve-codebase-architecture`) creates one when a term actually gets resolved, and adds it to the map.

## File structure

```
/
├── GLOSSARY-MAP.md
├── docs/
│   ├── adr/                    ← all decisions
│   └── dev/glossary.md         ← the development process's words
├── mtg-utils/GLOSSARY.md       ← the shared package
├── cube-wizard/GLOSSARY.md
├── deck-forge/GLOSSARY.md
├── deck-strat/GLOSSARY.md
├── lgs-search/GLOSSARY.md
├── proxy-printer/GLOSSARY.md
└── twohg-guide/GLOSSARY.md
```

## Use the glossary's vocabulary

When your output names a domain concept (in an issue title, a refactor proposal, a hypothesis, a test name), use the term as defined in the context's `GLOSSARY.md`. Don't drift to synonyms the glossary explicitly avoids.

If the concept you need isn't in the glossary yet, that's a signal: either you're inventing language the project doesn't use (reconsider) or there's a real gap (note it for `/domain-modeling`).

## Flag ADR conflicts

If your output contradicts an existing ADR, surface it explicitly rather than silently overriding:

> _Contradicts ADR-0033 (MTGJSON as the card-data source), but worth reopening because…_
