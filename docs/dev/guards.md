# The guards

Programs that refuse a wrong step before it runs. A rule in a document is forgotten when an agent is deep in its
work; a program is not. They live in `mtg-utils/src/mtg_utils/_guards/` and are run by Claude Code's hooks, by git's
own commit hook and by `slice-kit merge`. They hold DEVELOPMENT sessions of this repo alone: a session becomes one
when it launches a slice agent or runs one of the kits (`slice-kit`, `proof-kit`, `precon-score`, `tools/box/`). In
any other session every hook ends at once. Nobody but the owner switches one off.

## What each one refuses, and why it is there
1. **Launch** (`launch.py`; an agent, a message to a stopped one, a workflow). A launch begins
   `SLICE: <name> TREE: <checkout or none>`, a reviewer's adds `VERDICT: <path>`, and it names its order file. Refused:
   a name used before, a tree other than its order's, the merge gate's folder, the main checkout for a kind that
   writes, a tree where another works (two readers may share one), a `model` or `isolation` argument, an effort that is
   not the kind's, a ninth agent, usage at the owner's line, a nearly full disk. Agents had been sent into each
   other's trees, and two into the gate's while it ran.
2. **Files** (`files.py`; every commit, hand-back and merge). A new parser or hand-made table without an allowed method
   note.
3. **Hand-back** (`handback.py`). For an agent with commits of its own: its tree is clean, the file checks pass,
   `slice-kit pre-review` ended 0 on this very commit (documents alone need none), and each card and rule number new
   to the repo was looked up by this agent. A reviewer leaves the verdict file its launch named. Agents handed back
   work they had not checked, and wrote card texts and rule numbers from memory. An agent at its limit begins its
   message with `NOT DONE:` and goes through; that commit cannot be merged.
4. **Ruling** (`rulings.py`). `note.py ruling` ends with `Cards looked up: <names; ...>` and
   `Rules looked up: <numbers, ...>` (or `none, because <why>`), each looked up in this session in the last day; every
   card and rule number in the text stands in those lines. The digest is written by no other way.
5. **Merge** (`slice-kit merge`). A reviewer's MERGE on the gated head, GitHub green on that very commit, then main.
6. **Commands** (`commands.py`). On the command words alone, so a text may say anything. Refused: a recursive delete of
   what is neither temporary nor made since the agent began; stopping a program by its name; `uv cache clean`;
   `git stash`, `gc`, `prune`, `fsck --lost-found`; any `git push`; `reset --hard` and `clean` in the main checkout;
   skipping git's commit check; `deck-tune` and `build-signals-index` without a cache of their own. The app ASKS THE
   OWNER before a write to Claude Code's settings, the guards' memory, or their code in the main checkout. Each of
   these has cost a day's work here, or could.

## A refusal, and a false alarm
A refusal says what is missing and the command that mends it. It has a number. If it is wrong, launch a
`method-checker` with the number: it alone may run `dev-guards pass <number> "<why the guard is wrong here>"`, and that
exact step goes through once. A command and a merge are passed by nobody: tell the owner. Every refusal and pass is
kept, and the week's count shows which guard is wrong too often. Mend that guard, do not pass it each time.

## How they are run
- `dev-guards install [--session <id>] [--dry-run]` writes the hooks into the main checkout's
  `.claude/settings.local.json` and points git at `_guards/githooks`. The coordinator alone runs it. It can be run again.
- `dev-guards status`: is every hook there, word for word? `dev-guards selftest`: each guard is fed a step it must
  refuse and one it must not. A session's start and every merge run it too.
- The hooks run the MAIN checkout's code, so a change to a guard counts once it is merged.
- What they remember is in `~/mtg-skills-work/guards/`: `state.sqlite`, `config.json` (paths and limits: change a limit
  there), `names.txt` (the card names guards 3 and 4 look for; without it they say nothing about names).
- A guard that breaks refuses (`onFailure: block`). With its memory broken it still judges commands.

## A reviewer's verdict file
At the path its launch named: `{"slice": "...", "head": "<the 40 letters of the commit>", "verdict": "MERGE", "cards_read":
[...], "rules_read": [...], "report": "<path>"}`. The other verdicts: `MEND FIRST`, `SEND BACK`, `STANDS`,
`STANDS WITH MENDS`, `DOES NOT STAND`.

## Adding one
A module with `GUARD` (its name), `guard(event, state, settings) -> Refuse | Ask | None` and `EXAMPLES` (a step it
refuses, one like it that it lets go). Name it in `hook.GUARDS` for its tools and in `selftest.MODULES`. Before it is
merged, run it over what agents really did in the last days and read twenty refusals of each rule: one right step
refused is a fault of the guard. A hook may take no more than 60 ms.

## What stays open
What an agent could do by habit is closed. This is not, and a reviewer looks for it:
- **Launch.** A workflow is counted once however many agents it starts (they count as they begin). A `claude -p` from
  the shell is not seen. Whether the order named is this slice's own is not checked, and `Explore` needs no order.
- **Hand-back.** That a card was looked up is seen, that it was read is not. Card names in JSON files, and names of one
  word that are also rules words, are not looked for. A commit made by a program, not by `git commit`, in a tree the
  launch did not name is not seen, nor is what an amend keeps from an older author.
- **Ruling.** A name without its capitals; a ruling written down as a finding; a file name put together from pieces.
- **Commands.** Only what can be read before it runs: scripts and Python files over 32 KB, text built at run time,
  aliases and other languages are not followed. A folder moved to `/tmp` can be deleted there.
