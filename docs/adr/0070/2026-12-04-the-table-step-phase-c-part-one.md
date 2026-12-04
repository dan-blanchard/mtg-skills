## Amendment, 2026-12-04: the table step, phase C, part one

Phase C of the table step (`~/mtg/tuner-work/cause-graph/drafts/plan-table-step.md`, section 4)
deletes the rows of `links/legacy.py`'s tables the owner has ruled on, from the smallest effect
up; unlike phase A, each deletion moves per-card numbers. Part one is six slices, one commit
each, each proved against the commit before it on every card the bulk holds (35,454, one an
oracle id) with the proof kit (`~/mtg/tuner-work/cause-graph/impact/kit/`: `dump.sh`,
`verdict.py`; outputs in `~/mtg/tuner-work/cause-graph/impact/table-c1/<commit>/`). Every mover
is named card by card with its number before and after on the limited, Brawl and Commander
boards; each mover's new number is pinned through the public entry against a value worked by
hand from its text (`tests/mtg-utils/test_links_table_step_c.py`), and each deleted row's test
became a test of the record's answer on a real card of the row
(`test_links_legacy.py::test_a_deleted_rows_card_reads_the_record`). Card texts are the
repository's own lookups (`kit/card.sh`); rules are `rules-lookup` on the 2026-06-19 rules file
(`table-c1/rules.txt`).

### C1: a condition gates what its sentence says (row deleted: MANA L7g)

**The ruling** (the amendment "a condition is read where the text puts it"): "A condition gates
what its sentence says it gates (...) a condition gates the clause it opens and what that clause
goes on to do in the same sentence, and no more." CR 608.2c: "The controller of the spell or
ability follows its instructions in the order written." L7g read a condition on a clause after
the link's own instruction as gating the link (the mana family's chain walk reads the chain to
the first instruction of its own verbs, and a reveal-until is none); the record places the
condition on the clause it opens, so the row goes.

**What moved**: Recross the Paths alone ("Reveal cards from the top of your library until you
reveal a land card. Put that card onto the battlefield and the rest on the bottom of your library
in any order. Clash with an opponent. If you win, return Recross the Paths to its owner's
hand."): its land's mana link is no longer `conditional`, and its `mana_made` rises by 1/0.70,
2.347 / 2.726 / 3.295 to 3.352 / 3.895 / 4.707 on the limited, Brawl and Commander boards (the
plan's 3.295 to 4.707 on Commander). By hand: one land put onto the battlefield untapped, once,
on the turn the sorcery is cast, worth one mana each later turn it stays; on Commander, 0.0933 x
8.454 + 0.0909 x 7.462 + 0.1143 x 6.469 + 0.1200 x 5.593 + ... = 4.707 (the per-turn inputs in
`table-c1/probe-c1-worktree.txt`). The mana number has no reader outside `_analysis/links/`, so
nothing the tuner reads moved: no removal number, row answer, lane or label (the need pages
were not dumped for this slice, which touches only the mana links). The tables hold DRAW 23
rows, MANA 23, DEATH 27, USES 2.

### C2: the controller's own "you may" is no condition (no row deleted: DEATH L17c stays, blocked)

**The ruling** ("one value for every condition", 2026-12-02): "A choice the controller makes
("you may") is NOT a condition: an optional effect reads as unconditional." L17c read the
controller's own punisher option ("you may sacrifice ... If you don't, ...") as another
player's decision (the link not `certain`, so the removal number took the condition value and
held the repeating trigger to one use, "an opponent's choice"); the record reads the
controller's "you may", no other player's decision.

**Why the row stays.** Deleted, it moves one number, Devouring Sugarmaw's ("At the beginning of
your upkeep, you may sacrifice an artifact, enchantment, or token. If you don't, tap this
creature."; a nontoken Creature — Horror whose adventure, Have for Dinner, makes a Human token
and a Food), the removal number on your side, 0.320 / 0.434 / 0.425 to 1.173 / 1.882 / 1.695 on
the limited, Brawl and Commander boards (the plan's 0.425 to 1.695; Yawgmoth Demon, the row's
other card, moves no number: it sacrifices an artifact, no creature). Worked by hand
(`table-c1/probe_leave.py`, `probe-c2-before.txt`, `probe-c2-after.txt`): after, the trigger
goes off at each of your upkeeps the card is out (Commander: 0.0847 + 0.2073 + 0.2525 + 0.2553
+ 0.2302 + 0.1872 + 0.1495 + ... = 1.695 uses), and each use takes one creature of yours with
certainty (`impact.per_use` 1.000 on every turn), capped by every creature you have over the
game (5.566 on Commander: 2.730 on the battlefield and 2.836 arriving over its 2.578 turns
out); before, the trigger counted once (0.607 uses, the share of games that reach its first
upkeep), each use at the condition value: 0.607 x 0.70 = 0.425. The new value takes a creature at every upkeep because the link holds
no narrowing for "an artifact, enchantment, or token" (`narrowed` is empty; its `types` name
artifact, enchantment and permanent) and `per_use` counts the card itself among the creatures
of yours a use can take (its `out`: on the turns a creature card of yours is out, one of your
creatures is there), though a nontoken Horror is none of the three. By the text a creature of
yours leaves only when the controller picks an artifact or enchantment creature or a creature
token, and the controller may pick a noncreature one (the Food). That value cannot be justified
from the card's text, so, as the brief for this part requires, the row is not deleted: it is
back, with a `blocked_by` naming the gap (the link reads no narrowing for the kinds of permanent
a sacrifice names, and the number counts the card itself), and the gap is pinned by
`test_the_removal_rows_a_gap_blocks`. Nothing moved: the commit changes no code a fact or a
number reads. The tables hold DRAW 23 rows, MANA 23, DEATH 27 (sixteen blocked), USES 2.

### C4: a free decline is no condition (row deleted: MANA L7d)

**The ruling** (the amendment "a condition is read where the text puts it", fix round 1,
2026-12-02): "An "if you don't" after the controller's own free option is no condition (the
owner's ruling, "No condition: a free choice")." L7d read such an "if you don't" on the unit's
clause chain as a condition of every link the unit delivers; the record reads it as none
(`reads.free_decline`), so the row goes.

**What moved**: the plan's two cards, in `conditional` and the count-once word "a condition"
that reads it, and their `mana_made`, each up by 1/0.70 on the limited, Brawl and Commander
boards. Vaan, Street Thief ("Whenever one or more Scouts, Pirates, and/or Rogues you control
deal combat damage to a player, exile the top card of that player's library. You may cast it.
If you don't, create a Treasure token."): 0.586 / 0.613 / 0.631 to 0.837 / 0.876 / 0.901 (the
plan's 0.631 to 0.901); by hand, a Treasure, one mana once, made once (the trigger's event has
no measured rate) in the share of games reaching each turn after the 3-drop arrives: on
Commander 0.0866 + 0.2082 + 0.1212 + 0.0988 + ... = 0.901. Kellan, the Kid ("... you may cast a
permanent spell with equal or lesser mana value from your hand without paying its mana cost. If
you don't, you may put a land card from your hand onto the battlefield."): 0.466 / 0.530 /
0.536 to 0.666 / 0.757 / 0.766 (the plan's 0.536 to 0.766); by hand, a land played early, the
share of the turn a spare land is in hand times its mana over the turns counted: on Commander
0.0866 x 1.799 + 0.2082 x 1.423 + 0.1212 x 1.015 + 0.0988 x 0.682 + ... = 0.766 (the per-turn
inputs in `table-c1/probe-c1-worktree.txt`). The land's own "you may" is an option, no
condition. Nothing the tuner reads moved (the mana number has no reader outside
`_analysis/links/`). The tables hold DRAW 23 rows, MANA 22, DEATH 27, USES 2.
