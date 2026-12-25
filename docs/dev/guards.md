# TO SWITCH THEM OFF (the owner alone)

In a plain terminal, not through Claude. It needs neither `uv` nor this repo's code to work. In a session that is
running, `/hooks` shows whether they are gone; a new session starts without them:

```bash
cp ~/mtg-skills-work/guards/settings-before.json ~/repos/mtg-skills/.claude/settings.local.json; git -C ~/repos/mtg-skills config --unset core.hooksPath
```

`dev-guards install` keeps that copy of the settings and prints this same line, with your paths, as its last words.
What it costs: a permission granted since the install is asked for once more. Nothing else is lost; `dev-guards
install` switches them on again. Two things need no switching off:
- **Every step is refused with "THE GUARDS BROKE" and the name of `config.json`:** that file is damaged. Mend it, or
  move it away: the limits in the code hold then.
- **"the guards' files are not in the checkout":** main's checkout is on a commit older than the guards. Every step
  goes through, unguarded; `git -C ~/repos/mtg-skills checkout main` brings them back.

# The guards

Programs that stop a step before it runs, only where it could make card numbers wrong without anyone noticing, or
destroy what cannot be made again (decision 265). They live in
`mtg-utils/src/mtg_utils/_guards/` and are run by Claude Code's hooks, by git's own commit hook and by `slice-kit merge`.
They hold DEVELOPMENT sessions of this repo alone: a session becomes one when it launches a slice agent or runs one of
the kits (`slice-kit`, `proof-kit`, `precon-score`, `tools/box/`). In any other session every hook ends at once. Nobody
but the owner switches one off.

## What each one refuses, and why it is there
1. **Launch** (`launch.py`; an agent, a message to a stopped one, a workflow). A launch begins
   `SLICE: <name> TREE: <checkout or none>`, a reviewer's adds `VERDICT: <path>`, and it names its order file. Refused:
   a name used before, a tree other than its order's, the merge gate's folder, the main checkout for a kind that
   writes, a tree where another works (two readers may share one), a message that starts a stopped agent whose tree
   another has by now, a `model` or `isolation` argument, an effort that is
   not the kind's, a ninth agent, usage at the owner's line, a nearly full disk. Agents had been sent into each
   other's trees, and two into the gate's while it ran.
2. **Files** (`files.py`; every commit, hand-back and merge). A new file under `data/` without a method note that counts
   ([`methods/README.md`](methods/README.md)); a parser rule that searches in words or holds a whole sentence; a card's
   structure in a table; one of the three tables that said by hand what a card does (`misread_abilities.json`,
   `reworded_clauses.json`, `parked_ledger.json`), with a note neither. A branch begun before they went: rebase it.
3. **Hand-back** (`handback.py`). For an agent with commits of its own: its tree is clean, the file checks pass,
   `slice-kit pre-review` ended 0 on this very commit (documents alone need none), and each card and rule number new
   to the repo was looked up by this agent. A reviewer leaves the verdict file its launch named. Agents handed back
   work they had not checked, and wrote card texts and rule numbers from memory. An agent at its limit begins its
   message with `NOT DONE:` and goes through; that commit cannot be merged. An agent whose launch no hook saw and
   whose transcript shows no prompt is asked for the first line of its launch, and is then checked like any other.
4. **Ruling** (`rulings.py`). `note.py ruling` ends with `Cards looked up: <names; ...>` and
   `Rules looked up: <numbers, ...>` (or `none, because <why>`), each looked up in this session in the last day; every
   card and rule number in the text stands in those lines. The digest is written by no other way.
5. **Merge** (`slice-kit merge`). A reviewer's MERGE on the gated head, no other reviewer whose last word on it is
   something else, GitHub green on that very commit, then main. A commit made by hand on main is named and stops it. A
   slice that changes no program needs no gate run. What a slice changes of the guards, the agents' pages and GitHub's
   jobs is printed. Once main has moved it runs the clean-up the settings name (`after_merge`). In full:
   [`slice-kit.md`](../slice-kit.md).
6. **Commands** (`commands.py`). Judged by its own words, those of `sh -c "..."`, and what `env`, `nohup`, `timeout`,
   `xargs` or `room.py run ... --` starts: never by a script, a here-document or Python.
   - DELETES of folders (`rm -r`, `find ... -delete`, `xargs rm -r`, `rsync --delete`) are free in a WORK FOLDER (`clean`
     in `config.json`; `.venv`, `node_modules`, `dist`, `build` in a worktree; a tool's cache anywhere), whoever made it,
     but for the KEEP LIST (`keep`) and what holds some of it. Elsewhere the main session asks the owner, an agent names
     it in its hand-back. Refused to all: a path the command does not tell (write it in full), `/`, `~`, a work folder.
   - A DELETE BY A PATTERN (`rm <glob>`, `unlink`, `find ... -name <x> -delete`, `xargs rm`) is refused to all on the
     keep list and outside the work folders and our worktrees (main's checkout counts as outside): name the full path.
     A file named whole goes anywhere.
   - MAIN'S CHECKOUT is changed by the merge alone. The main session may set it back to GitHub's version, in two steps:
     `git -C <main> branch stray/<a name> main`, then `git -C <main> reset --keep origin/main` (after a `fetch`).
   - ASKED: a delete of folders outside the work folders or on the keep list; `uv cache clean` and `prune`;
     `gh pr merge <n>`; `dev-guards install --settings`; a write to Claude Code's settings, the guards' memory, or a new
     file among their code in the main checkout (one git tracks there is refused outright; reading is free). The main
     session alone asks, by ONE plain command (no `;`, `&&`, pipe, `$(...)` or redirect): what happens, how big it is,
     whether it can be made again. Where one line holds what is asked and what is refused, it is refused.
   - REFUSED: stopping a program by its name; `git stash`, `gc`, `prune`, `fsck --lost-found`; any `git push`; a `gh api`
     that writes, `gh repo edit` and `delete`; moving `main` from elsewhere; skipping git's commit check; `deck-tune` and
     `build-signals-index` without a cache of their own.

## A refusal, and a false alarm
A refusal says what is missing and the command that mends it. It has a number. If it is wrong, launch a
`method-checker` with the number: it alone may run `dev-guards pass <number> "<why the guard is wrong here>"`, and that
exact step goes through once. A command and a merge are passed by nobody: tell the owner. Each is kept.

## How they are run
- `dev-guards install [--session <id>] [--settings <file>] [--dry-run]` writes the hooks into the main checkout's
  `.claude/settings.local.json` and points git at `_guards/githooks`; `--settings` lays a JSON file of limits and paths
  over `config.json`. The coordinator alone runs it; with `--settings` the owner is asked.
- `dev-guards status`: is every hook there, word for word? `dev-guards selftest`: each guard is fed a step it must
  refuse and one it must not. A session's start and every merge run it too.
- The hooks run the MAIN checkout's code, so a change to a guard counts once it is merged.
- What they remember is in `~/mtg-skills-work/guards/`: `state.sqlite`, `config.json` (paths and limits: change a limit
  there), `names.txt` (the card names guards 3 and 4 look for; without it they say nothing about names).
- The hand-back guard prints a `slice-kit pre-review` to paste. Its work root and pool are `kit_root` and `pool` of
  `config.json`, else `$MTG_SKILLS_SLICE_KIT_DIR` and `$MTG_SKILLS_PLAYED_POOL`, else the usual two places.
- Three settings to know: `clean`, the work folders (`*` is any one name); `keep`, what in them cannot be made again (the
  paths stand in `config.json` alone: until they do, all of our own folders are kept); `after_merge`, the commands that
  clear finished work away once main has moved, each a list of words (one that fails is named, the merge stands).
- A guard that breaks refuses in a development session (`onFailure: block`) and lets every other session go, with a
  line that says so. With its memory broken it still judges commands.

## A reviewer's verdict file
At the path its launch named: `{"slice": "...", "head": "<the 40 letters of the commit>", "verdict": "MERGE", "cards_read":
[...], "rules_read": [...], "report": "<path>"}`.
A reviewer launched with `TREE: none` (a blind recount) may say `"head": "none"`; such a verdict counts for no merge. Where no card was read, `cards_read` is `[]` and `"no_cards"` says
why. The other verdicts: `MEND FIRST`, `SEND BACK`, `STANDS`,
`STANDS WITH MENDS`, `DOES NOT STAND`.

## Adding one
After real harm only. A module with `GUARD` (its name), `guard(event, state, settings) -> Refuse | Ask | None` and
`EXAMPLES`, named in `hook.GUARDS` for its tools and in `selftest.MODULES`. Before it is merged, run it over what agents
really did in the last days: one right step refused is a fault of the guard. A hook may take no more than 100 ms.

## What hangs on Claude Code's own files
The following is read from files or fields whose form nobody promised us. After an update of Claude Code, run
`dev-guards selftest` and look at one launch.
- An agent's transcript, `subagents/agent-<id>.jsonl` beside its session's: its first record of type `user` is the
  prompt. Read only for an agent whose launch no hook saw. Not found: it is asked who it is, never let through.
- The time that file was last changed tells a silent agent from a working one. Gone: the agent counts as silent after
  90 minutes, and its tree is free.
- The `agentId` in the answer to a launch ties a launch to its agent. Gone: the oldest launch of its kind
  that no agent has claimed is taken for it.
- The file a long answer is kept in (`persistedOutputPath`): a look-up whose answer is there still counts.
- `/private/tmp/claude-<number>/<the project's path with dashes>/` tells our sessions' scratch from another project's.

## What the guards do not hold
Open, and after each line who holds it instead.
- A session that launched no slice agent and ran no kit: a new one, one after `/clear`, a phase bump, "push this".
  GitHub's rule on `main`.
- `git cherry-pick`, `merge` and `rebase` in a worktree run no commit check. The merge and the tests on GitHub.
- A method note that says `measured` with a script that measured nothing. The review.
- A card's words in Python outside the parser's folder, among the drawings, in a `.jsonl`; phase's typed nodes under
  another key than `type`. The review.
- In our own parser: a comparison with a few whole words or a table of them, `in` on a name without a type, `.replace`,
  a slice of the text, `match`, a card's `.name`, `operator.contains`, `re` or a reader taken from another module; a new
  file of one card's words. The review.
- `TREE: none` with a tree named in the text; an order that is another slice's; an `Explore` told to build. Nobody.
- `claude -p` from the shell, with settings of its own or none; a workflow counts once, however many agents it
  starts, until they begin. Nobody.
- No reading of the usage at all lets a launch go. The owner's own look at it.
- That a card was looked up is seen, not that it was read; a verdict's `cards_read` is compared with nothing. The review.
- Card names in JSON files, names of one word that are rules words too, a name without its capitals, a ruling written
  down as a finding. The review.
- A commit made by a program in a tree the launch did not name, and what an amend keeps of an older author. The review.
- What a script, a here-document or Python does (a delete, a push, a write into main's checkout or the guards' memory):
  on purpose, for reading them misjudged too much. Its writer; for main's checkout the merge, which takes a clean one.
- Files named whole and deleted one by one; a pattern under a folder or variable the command does not tell; a folder
  moved to `/tmp` and deleted there; what somebody else
  still needs in a work folder and the keep list does not name; `git worktree remove --force`. Nobody.
- A reviewed slice that weakens a guard. The review, and what the merge prints.
- An edit, `reset --hard` or `checkout -B` in ANOTHER agent's tree. Nobody.
- A reviewer that edits or commits in the tree it judges. The merge, for a commit that changes more than text.
- An agent that just ends, without a hand-back or a pre-review. The review.
- `note.py decision` with a ruling of one's own in it. The owner, who reads it.
- `tools/box/github_checks.py off`, for the owner's word only; `curl` to GitHub, `gh workflow disable`; `trash`, `mv` to
  the Trash; `kill $(lsof ...)`, `kill -9 -1`. Nobody.
- A row of one of the three tables taken out and another card's put in: the count alone is held. The review.

**Main's checkout, once dirty, is the owner's alone to put right.** A formatter, a card snapshot or a lock file run
there goes through, and every way back (`restore`, `checkout --`, `stash`, `cp` over the file) is refused, so the
merge says "not clean". Run nothing there that writes.

**Once GitHub's rule on `main` is on**, a push straight to `main` from ANY session or terminal, the owner's own too,
is refused until the commit's checks are green. Push it to a branch of its own first.

Two right steps they refuse, on purpose: a branch rebased after its review needs a new review; a contributor's
`table` note stays red until our checker has ruled on it.
