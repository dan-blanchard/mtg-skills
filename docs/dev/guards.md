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

Programs that refuse a wrong step before it runs. A rule in a document is forgotten when an agent is deep in its
work; a program is not. They live in `mtg-utils/src/mtg_utils/_guards/` and are run by Claude Code's hooks, by git's
own commit hook and by `slice-kit merge`. They hold DEVELOPMENT sessions of this repo alone: a session becomes one
when it launches a slice agent or runs one of the kits (`slice-kit`, `proof-kit`, `precon-score`, `tools/box/`). In
any other session every hook ends at once. Nobody but the owner switches one off.

## What each one refuses, and why it is there
1. **Launch** (`launch.py`; an agent, a message to a stopped one, a workflow). A launch begins
   `SLICE: <name> TREE: <checkout or none>`, a reviewer's adds `VERDICT: <path>`, and it names its order file. Refused:
   a name used before, a tree other than its order's, the merge gate's folder, the main checkout for a kind that
   writes, a tree where another works (two readers may share one), a message that starts a stopped agent whose tree
   another has by now, a `model` or `isolation` argument, an effort that is
   not the kind's, a ninth agent, usage at the owner's line, a nearly full disk. Agents had been sent into each
   other's trees, and two into the gate's while it ran.
2. **Files** (`files.py`; every commit, hand-back and merge). A new parser or hand-made table without an allowed method
   note; one of the three tables that said by hand what a card does (`misread_abilities.json`, `reworded_clauses.json`,
   `parked_ledger.json` in the package's `data/`): they were taken out on 2026-12-23 and do not come back, with a note
   neither. A branch begun before they went is refused too: rebase it, and let them go.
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
6. **Commands** (`commands.py`). On the command words alone, so a text may say anything. Refused: a recursive delete of
   what is neither temporary nor made since the agent began, by `rm`, `find` or Python, and one whose folder the text
   does not settle (write its full path); stopping a program by its name; `uv cache clean`;
   `git stash`, `gc`, `prune`, `fsck --lost-found`; any `git push`, `gh pr merge`, a `gh api` that writes (reading is
   free), `gh repo edit` and `delete`, a change of its rules; every step that moves the main checkout's branch or changes a tracked file
   in it, or moves `main` from elsewhere: the merge alone does that; skipping git's commit check; `deck-tune` and `build-signals-index` without a cache of their own. The app ASKS THE
   OWNER before a write to Claude Code's settings, the guards' memory, or their code in the main checkout. Each of
   these has cost a day's work here, or could.
   Two of the refusals are a QUESTION TO THE OWNER instead, and only where the WHOLE typed command is one of two plain
   forms, from the main session in his own terminal window (`CLAUDE_CODE_ENTRYPOINT` is `cli`) in a mode that shows him
   a prompt (`default`, `acceptEdits`, `plan`, `auto`; never `bypassPermissions`), with no `PermissionRequest` hook, which
   would answer for him, in a settings file or an enabled plugin.
   - A delete: the word `rm`, options of `r R f d v` alone, then one to twenty paths, each written in full (`/…` or
     `~/…`) from letters, digits and `. _ - + / @ :` only. No `cd`, second command, pattern, variable, quote, `sudo` or
     `env`. Each path is there, is no link, lies below `~/mtg/`, `~/mtg-skills-work/` or `~/.cache/mtg-skills/` (with
     links and `..` followed), is none of those, neither is, holds nor lies in the guards' folder, holds no temporary
     folder of the sessions, and has no `.git` or bare repository in it or above it up to that place. Files count as
     folders do. One path that fails: the whole step is judged as if there were no question. The question names every
     path with its number of files, size and age.
   - A clean: `uv cache clean`, `--force` allowed, then package names (small letters, digits, dashes), nothing else.

   Every other step is judged as it was. What the check cannot see: a mod, a flag such as `--permission-prompt-tool`, or
   a program that starts `claude` from a window of the owner's and so hands on the same `CLAUDE_CODE_ENTRYPOINT`.

## A refusal, and a false alarm
A refusal says what is missing and the command that mends it. It has a number. If it is wrong, launch a
`method-checker` with the number: it alone may run `dev-guards pass <number> "<why the guard is wrong here>"`, and that
exact step goes through once. A command and a merge are passed by nobody: tell the owner. Every refusal and pass is
kept, and the week's count shows which guard is wrong too often. Mend that guard, do not pass it each time.

**Looking is free.** Python typed with its command that names the guards' folder or code and can be seen to open nothing
for writing and to start nothing (a list of what reads, `pycode.only_reads`; SQLite by `file:...?mode=ro` with
`uri=True`) asks nothing. Whatever is not on that list still asks.

## How they are run
- `dev-guards install [--session <id>] [--dry-run]` writes the hooks into the main checkout's
  `.claude/settings.local.json` and points git at `_guards/githooks`. The coordinator alone runs it. It can be run again.
- `dev-guards status`: is every hook there, word for word? `dev-guards selftest`: each guard is fed a step it must
  refuse and one it must not. A session's start and every merge run it too.
- The hooks run the MAIN checkout's code, so a change to a guard counts once it is merged.
- What they remember is in `~/mtg-skills-work/guards/`: `state.sqlite`, `config.json` (paths and limits: change a limit
  there), `names.txt` (the card names guards 3 and 4 look for; without it they say nothing about names).
- The hand-back guard prints a `slice-kit pre-review` to paste. Its work root and pool are `kit_root` and `pool` of
  `config.json`, else `$MTG_SKILLS_SLICE_KIT_DIR` and `$MTG_SKILLS_PLAYED_POOL`, else the usual two places.
- Two settings of `config.json` to know: `after_merge`, the commands that clear finished work away once main has moved,
  each a list of words (ten minutes each; one that fails is named, the others run, the merge stands); and `box`, the
  folder of the owner's own tools, whose programs are not asked what they delete.
- A guard that breaks refuses in a development session (`onFailure: block`) and lets every other session go, with a
  line that says so. With its memory broken it still judges commands.

## A reviewer's verdict file
At the path its launch named: `{"slice": "...", "head": "<the 40 letters of the commit>", "verdict": "MERGE", "cards_read":
[...], "rules_read": [...], "report": "<path>"}`. Where no card was read, `cards_read` is `[]` and `"no_cards"` says why. The other verdicts: `MEND FIRST`,
`SEND BACK`, `STANDS`, `STANDS WITH MENDS`, `DOES NOT STAND`. A reviewer launched with `TREE: none` (a blind recount) may
say `"head": "none"`; such a verdict counts for no merge, neither as a yes nor as a no.

## Adding one
A module with `GUARD` (its name), `guard(event, state, settings) -> Refuse | Ask | None` and `EXAMPLES` (a step it
refuses, one like it that it lets go). Name it in `hook.GUARDS` for its tools and in `selftest.MODULES`. Before it is
merged, run it over what agents really did in the last days and read twenty refusals of each rule: one right step
refused is a fault of the guard. A hook may take no more than 100 ms (measured
before a step with this Mac under full load: median 64 ms, 95th percentile 84; about 50 ms in a quiet one).

## What hangs on Claude Code's own files
The hooks are told which session, agent and tool a step belongs to; that is documented. The following is read from
files or fields whose form nobody promised us, and one of them has changed once already (a transcript used to begin
with the agent's prompt). After an update of Claude Code, run `dev-guards selftest` and look at one launch.
- An agent's transcript, `subagents/agent-<id>.jsonl` beside its session's: its first record of type `user` is the
  prompt. Read only for an agent whose launch no hook saw. Not found: it is asked who it is, never let through.
- The time that file was last changed tells a silent agent from a working one. Gone: the agent counts as silent after
  90 minutes, and its tree is free.
- The `agentId` in the answer to a launch ties a launch to its agent. Gone: the oldest launch of its kind
  that no agent has claimed is taken for it.
- The file a long answer is kept in (`persistedOutputPath`): a look-up whose answer is there still counts.
- The scratch folder of a session under `/private/tmp` and its job folder under `~/.claude/jobs`: they tell one
  session's own folders from another's. Gone: a folder there counts as temporary, whoever made it.

## What the guards do not hold
What an agent could do by habit is closed. This is open, and after each line stands who holds it instead.
A `git` that Python starts from a list kept apart (`[*g, "checkout"]`) is judged by the folder the list names, where
every `-C` in it is a whole path the text settles (a `tempfile` folder, a path under it) and no environment is handed
on: a copy of the repo is changed freely, main's checkout never. The list's name is given once in the whole file, by a plain
`name = [...]` with one target, and nothing else takes it (a star, a second target, a `case`, a `lambda`, a `def`, a
walrus) or changes it after,
and a script that speaks of a worktree, a symbolic link or `GIT_DIR` is not read this way, nor is a folder that is a
worktree on disk. Where the folder cannot be read the step is judged in the folder of the program that starts it, as
before.

- A session that launched no slice agent and ran no kit: a new one, one after `/clear`, a phase bump, "push this".
  GitHub's rule on `main`.
- `git cherry-pick`, `merge` and `rebase` in a worktree run no commit check. The merge and the tests on GitHub.
- A method note that says `measured` with a script that measured nothing. The review.
- A card's words in Python outside the parser's folder, in a new folder, among the drawings or the generated files, in
  a `.jsonl`; phase's typed nodes under another key than `type`. The review.
- In our own parser: a comparison with a few whole words or a table of them, `in` on a name without a type, `.replace`,
  a slice of the text, `match`, a card's `.name`, `operator.contains`, `re` or a reader taken from another module. The
  method checker and the review.
- `TREE: none` with a tree named in the text; an order that is another slice's; an `Explore` told to build. Nobody.
- `claude -p` from the shell, with settings of its own or none; a workflow counts once, however many agents it
  starts, until they begin. Nobody.
- No reading of the usage at all lets a launch go. The owner's own look at it.
- That a card was looked up is seen, that it was read is not; a verdict's `cards_read` is compared with nothing. The
  review, and whoever reads its report.
- Card names in JSON files, names of one word that are rules words too, a name without its capitals, a ruling written
  down as a finding. The review.
- A commit made by a program in a tree the launch did not name, and what an amend keeps of an older author. The review.
- Scripts and Python files over 32 KB, text built at run time, aliases, `make`, `perl`, `osascript`; files deleted one
  by one; a folder moved to `/tmp` and deleted there; `git worktree remove --force`. Nobody.
- What a program of the toolbox deletes. Its own checks, and its review.
- A reviewed slice that weakens a guard. The review, and whoever reads what the merge prints.
- An edit, `reset --hard` or `checkout -B` in ANOTHER agent's tree. Nobody.
- A reviewer that edits or commits in the tree it judges. The merge, for a commit that changes more than text; nobody,
  for an edit left lying.
- An agent that just ends, without a hand-back: the merge asks for no hand-back and no record of a pre-review. The
  review.
- `note.py decision` with a ruling of one's own in it. The owner, who reads it.
- `tools/box/github_checks.py off`, for the owner's word only, which any session may run. Nobody.
- `curl` to GitHub, `gh workflow disable`. Nobody.
- Deletes by `trash` or `node`, `mv` to the Trash, `kill $(lsof ...)`, `kill -9 -1`, `os.kill` over a `pgrep`. Nobody.
- A row of one of the three tables taken out and another card's put in: the count alone is held. The review.

**Main's checkout, once dirty, is the owner's alone to put right.** A formatter, a card snapshot or a lock file run
there goes through, and every way back (`restore`, `checkout --`, `stash`, `cp` over the file) is refused, so the
merge says "not clean". Run nothing there that writes.

**Once GitHub's rule on `main` is on**, a push straight to `main` from ANY session or terminal, the owner's own too,
is refused until the commit's checks are green. Push it to a branch of its own first.

Three right steps they refuse, on purpose: a branch rebased after its review needs a new review; a contributor's
`table` note stays red until our checker has ruled on it; an answer kept in a file since gone cannot say which folder a
`rm -r $(cat <file>)` means.
