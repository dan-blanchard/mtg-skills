# A required step is held by a program that refuses; a guide only advises

The slice process (ADR-0074) was written down as rules, briefs and commands, and it was followed
only as far as whoever did the work remembered to. Counted on 2026-12-23 over the 212 agents that
had committed code in three days: 51% ran the pre-review, 5% ran `slice-kit prove`, one in five
used neither the rules tool nor the card tool, and of the general-purpose builders, which get no
standing brief, 1% ran the pre-review. Three merges by the coordinator went round the merge
command. The owner had to correct the same misuse of the parser three times: each time a method
was invented that he had already ruled out, and nothing stood in its way. GitHub took a red
`main` without a word. He asked how to make sure the programs get run, and answered it
himself: by hooks, which run without being remembered.

**Decision** (the owner, 2026-12-23, decisions 241 to 249):

1. **A step that is required, or that the owner had to correct twice, is held by a guard**: a
   program that refuses the wrong step and says what is missing. Nobody has to remember to run
   it. The same checks stand in four places that do not depend on the agent: Claude Code's
   hooks (`mtg_utils/_guards/hook.py`), git's commit hook, `slice-kit merge`, and the test suite,
   which GitHub runs for every contributor whatever agent wrote the change. What each guard
   refuses is in [`docs/dev/guards.md`](../dev/guards.md).
2. **The first six**: starting an agent of the wrong kind, over the limits, or in a folder in
   use; a file that holds a card's words said otherwise, reads text by string search in our
   parser, or is a new parser file or hand-made table nobody approved; handing work back without
   the check having passed on that very commit; ruling on a card before the card and its rules
   were looked up; merging without an independent review of that commit, or while GitHub's
   checks are red; commands that destroy (mass deletes, a rewritten history, a shared cache).
   They hold development sessions only; a deck-building session never meets them.
3. **A new method is judged by someone else.** A new file of the parser or a new hand-made table
   brings a method note (`docs/dev/methods/`: what it does, why nothing we have can do it, what
   the owner said about it, how it ends), and a separate checking agent rules on it. The author
   and the coordinator never write that verdict. It goes to the owner when it goes against
   something he said or nothing he said covers it.
4. **A guide is know-how, never a check.** Phase's guides for its agents are adapted into ours in
   four groups (how a parser rule is written, what to check before something new, how to review
   and test a class of cards, a weekly count of the process), merged into our own rules and
   given to an agent whole when it starts, not left for it to look up. No step depends on a
   guide having been read.
5. **`main` on GitHub takes green commits only.** `slice-kit merge` pushes the commit to a
   temporary branch, waits for its checks, moves `main` forward, and deletes the branch.
6. **A false alarm** is let through once by the checking agent, written down and reported; never
   a merge, never a destructive command. Only the owner switches a guard off.
7. **A small change takes a short path**: one family, a few files, nothing new; a program decides.
   A builder and one independent review, no planner. A change to a number is still reviewed by
   someone who did not write it.
8. **The process is counted once a week** from the records of what ran: refusals by guard, the
   owner's corrections, the share of work spent on mending, the hours spent waiting, the cards
   newly read right. A change of the process that shows no gain in two weeks goes.
9. **`AGENTS.md` is the shared main file**, so that a contributor with another agent gets the same
   rules; `CLAUDE.md` loads it and adds what only Claude Code has. A rule a guard holds is one line
   there.

**What a guard cannot do.** It proves that a card was looked up, not that it was understood; that a
review was made of this commit, not that it was a good one. Judgement stays with the reviewer, and
the reviewer stays someone else.

**Tried first**: a guard that refused a command, a launch and a hand-back in a throwaway project,
in the main session, inside an agent and for a background agent; a crashed guard still refused.
What was considered and not taken: hooks that ask a model (they are experimental, and a model can
be talked round); records an agent writes to prove it did a step (phase's own project forbids
them: the record of commands and git are read instead); a guard that stops an agent from ending
its turn (an agent at its limit must be able to stop: it says NOT DONE, and the merge refuses).

**Amendment (2026-12-25, the owner's decision 265).** Counted over 27,000 steps, the guards had
stopped 42, and 15 of those were right or harmless. Since then a hook stops only what could make card
numbers wrong without anyone noticing, or destroy what cannot be made again; everything else goes
through. The command guard judges the command and no script; deletes are free in the work folders but
for a list of what is kept; the main session puts what only the owner allows to him as one question.
A method note is asked for data files alone, a ruling for card facts made by hand alone: a new parser
file is looked at by its review. Hooks and tools are worked on after real harm only.
