# CLAUDE.md

@AGENTS.md

## Claude Code only

- **The hooks** (`docs/dev/guards.md`) refuse a wrong step before it runs, in development sessions of this repo alone: a session
  becomes one when it launches a slice agent or runs one of the kits. `uv run dev-guards status` says whether each is in place. A
  wrong refusal goes to a `method-checker` agent with its number.
- **Agents**: the kinds are in `.claude/agents/`; each starts with the guide for its own job. A launch begins
  `SLICE: <a name no agent had> TREE: <the checkout, or none>`, a reviewer's adds `VERDICT: <path>`, and it names its order file.
- **Skills of this repo's own development** are in `.claude/skills/`: `parser-rules`, `new-method`. The other skills here are the
  product.
