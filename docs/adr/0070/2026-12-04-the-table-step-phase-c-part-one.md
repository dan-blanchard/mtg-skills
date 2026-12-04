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
