## Amendment, 2026-12-14: a parked same-name rider is narrowed and sized as the typed one is

Two cards say "… and each other creature with the same name as that creature": Homing
Lightning ("deals 4 damage to target creature and each other creature with the same name as
that creature") and Izzet Staticaster ("{T}: This creature deals 1 damage to target creature
and each other creature with the same name as that creature."). Phase parks the clause, and
the slice "before the board-wipe lanes become labels" gave the link recovered from it the
rider (`DeathLink.rider` `same_name`, by `recovery.SAME_NAME_AS_TARGET`), which took both out
of the wipe rows; but their removal NUMBERS still counted every opposing creature, with no
amount (4.141 and 4.434 opposing creatures a game on Commander), where Bile Blight ("Target
creature and all other creatures with the same name as that creature get -3/-3 until end of
turn."), whose rider phase types (`SameNameAsParentTarget`), reads 1.323. The coordinator's
ruling G147: a same-name rider's number is narrowed as the typed form of the rider is. This
slice does that and nothing else. Outputs:
`~/mtg/tuner-work/cause-graph/impact/same-name-numbers/`. Card texts and rulings are `uv run
proof-kit card` (`cards.txt`); rule texts `rules-lookup` on the 2026-06-19 rules file
(`rules.txt`).

### The rules

- CR 201.2: "A card's name is always considered to be the English version of its name,
  regardless of printed language."
- CR 201.2a: "Two or more objects have the same name if they have at least one name in
  common, even if one or more of those objects have additional names. An object with no name
  doesn't have the same name as any other object, including another object with no name."
- CR 704.5g: "If a creature has toughness greater than 0, it has damage marked on it, and the
  total damage marked on it is greater than or equal to its toughness, that creature has been
  dealt lethal damage and is destroyed. Regeneration can replace this event."
- CR 120.6: "Damage marked on a creature remains until the cleanup step, even if that
  permanent stops being a creature. If the total damage marked on a creature is greater than
  or equal to its toughness, that creature has been dealt lethal damage and is destroyed as a
  state-based action (see rule 704). …"
- The rulings (Homing Lightning 2013-01-24, Izzet Staticaster 2012-10-01, Bile Blight
  2014-02-01): each "has only one target. Other creatures with that name are not targeted."

So the rider's creatures are those sharing a name with the target (201.2a), each dealt the
stated damage, and one dies where that damage reaches its toughness (704.5g, 120.6): the
amount sizes the rider as Bile Blight's -3/-3 sizes its own.

### How Bile Blight's number is made

Bile Blight has two links in its one ability: the targeted creature (shrink, reach one,
targeted, amount 3) and the rider (shrink, reach all, amount 3, `narrowed`
`("SameNameAsParentTarget",)`, the token `deaths._narrowing` writes for that predicate, its
tag). `impact.impact` takes the better of a card's links within one ability
(`sum_by_ability`), so the target is counted once: the rider's count already takes every
creature with the name, the target among them, and the two are never added. The narrowing
has no reading of its own on any board (`Board.reads` is False), so `Board.names` gives it
`Board.other_narrowing`, 0.5, STATED ("the true remainder" in "the stated values,
measured"), on Commander, Brawl and limited alike; for the same reason the rider is no timed
sweep (`impact._timed_sweep`) and is read linear in the mean of opposing creatures.

### The fact (commit 0d2cd24a)

`deaths._recovered_link`: where the recovered reading is a sweep with the recovery's
`SAME_NAME_AS_TARGET` mark (the same condition that gave the rider), the link now also carries
`narrowed` `(SAME_NAME_PREDICATE,)` (`reads.SAME_NAME_PREDICATE`, phase's
`SameNameAsParentTarget` tag, the token the typed form's link writes; `reads.sweep_rider` reads
the same constant) and, on a damage route, `amount` `_recovered_amount(cnode)` (the shared
`clause_grammar.stated_damage`: Homing Lightning's 4, Izzet Staticaster's 1). The targeted half
(`_recovered_target_half`, which already read the amount) is cleared of the narrowing as it was
of the rider. No card name, no oracle-text match in a card read, no number in code.

Why the amount was missing: `_recovered_amount` was written for the wider walk
(`_recovered_wider_link`) and the targeted half; main's older recovered links
(`_recovered_link`'s) read no amount, left so by the link-gaps slice's fix round 1 ("changes
only the slice's links": the backlog, "Main's older recovered damage links read no amount").
This slice reads it on the same-name rider only, so no other recovered link moves.
`_recovered_held` (a clause opening on a trigger event of its own) is consulted by the wider
walk, the fights and the planeswalker links, not by `_recovered_link`; neither clause opens on
an event, so it holds neither.

### The census (`census.py`, `census.txt`; the quick dump `quick-0d2cd24a/` against the baseline at main 98ebe08f)

Whole bulk, 35,447 cards. Link facts differ on 2 cards, these two: Homing Lightning's rider
link `amount` None → 4, `narrowed` () → `("SameNameAsParentTarget",)`; Izzet Staticaster's
`amount` None → 1, the same narrowing, and its count-once word "an amount counted off the
board" gone (it keeps "a recovered reading"). No shape-mate: the recovered same-name mark is on
these two only (`riders.py`, `riders.txt`: every card with a `same_name` rider on the bulk;
the typed ones, Bile Blight, Echoing Decay, Maelstrom Pulse, Detention Sphere, the Echoing
cycle, Banishment, Declaration in Stone and the rest, keep their links, numbers, rows and
lanes). Lanes: 0 cards change. Rows: none move: both cards stay out of every wipe row and in
every removal row (Izzet Staticaster's 1 damage keeps it in each, at 0.522, 0.446 and 0.358
on Commander, Brawl and limited). The job read (`jobread_dump.py`, copied unchanged, `jobread-movers.txt`):
Homing Lightning 0.30 and Izzet Staticaster 0.25 before and after, no feature moving.

Removal numbers (theirs / yours / events), before → after:

| card | Commander | Brawl | limited |
| --- | --- | --- | --- |
| Homing Lightning | 4.141 / 2.298 / 4.141 → 1.656 / 0.919 / 1.656 | 1.043 / 1.472 / 1.043 → 0.651 / 0.714 / 0.651 | 1.188 / 1.550 / 1.188 → 0.659 / 0.728 / 0.659 |
| Izzet Staticaster | 4.434 / 2.460 / 4.434 → 0.522 / 0.436 / 0.522 | 1.191 / 1.682 / 1.191 → 0.446 / 0.517 / 0.446 | 1.348 / 1.758 / 1.348 → 0.358 / 0.422 / 0.358 |
| Bile Blight (unchanged) | 1.323 / 0.734 / 1.323 | 0.658 / 0.723 / 0.658 | 0.657 / 0.730 / 0.657 |

Homing Lightning's number is its rider link (the targeted half reads 0.745 on Commander);
Izzet Staticaster's is now its targeted half (0.522; its 1-damage rider reads 0.510). The
quick dump's need pages move on 278 Commander and 166 Historic Brawl pages in order, by these
two cards' places (the kit's clean-card sample differs on none). No scored precon holds either card (`decks.txt`: 55 decks).

### The hand recomputation (`hand-recomputation.txt`, `hand_inputs.py`, `hand-inputs.txt`)

Commander, opposing creatures: the rider link is cast_by(4) 0.8416 (the arrival table's row
for an instant or sorcery of mana value 4, E29, measured on limited and modelled for
Commander, stated) × 3 opponents × 1.64 creatures each (measured, E16) × 0.5 named (stated) ×
0.80 with toughness 4 or less (measured, `toughness_tail.py`; CR 704.5g) = 1.65627; the code
1.6562688, inside the range [1.60, 1.71]. Bile Blight by the same arithmetic: 0.86717 × 4.92 ×
0.5 × 0.62 (toughness 3 or less; CR 704.5f) = 1.32261; the code 1.3226077. The range rules out
the narrowing dropped (3.31 by this arithmetic; the code reads 4.95, the rider then being a timed sweep; 4.14 with no amount either, the state before), the amount dropped (2.07),
a second 0.5 for a `DistinctFrom` token (0.83) and the kill level on the sweep (1.52).

### Proof

Tests (`tests/mtg-utils/test_links_same_name_numbers.py`, commit 90066454, through the
testkit; no snapshot name new): both cards' rider links carry the narrowing and their amount,
the targeted half neither; the rider reads as Bile Blight's typed one on reach, rider,
narrowing, target, side and types; Bile Blight is unchanged; Incite Rebellion's parked "each
creature that player controls" damage sweep keeps no narrowing and no amount; the Commander
number is the better of the card's own built links (`counted_links`), inside a range around
the hand value. With the fix removed 6 of 9 fail; the fix over-reaching to every swept
recovered link fails the Incite Rebellion test; the predicate misnamed fails the typed-form
and Bile Blight tests (`mutations.txt`). The quick dump (`quick-verdict.txt`): numbers move on
these 2 cards only (events, theirs, yours), link facts differ on 2, loose or errored 0, lanes
0, table scan 31 rows ok. The standing checks (`standing-checks-90066454.txt`): PASS (a/b 40
PASS, c PASS); they write beside the script by design (`impact/standing-checks-90066454.txt`,
`standing-tree-90066454.json`), a copy is in the slice's folder. Ruff, format and `ty`
clean; the whole mtg-utils suite 16,144 passed, 973 skipped, and the whole deck-forge suite
3,023 passed, under an empty HOME and cache (`pytest-mtg-utils.txt`, `pytest-deck-forge.txt`).
A full dump and a scoring run are the
coordinator's.

### What stays known wrong

- The same-name share is the stated catch-all, 0.5 of the opposing creatures on every board,
  for the typed riders and these two alike: no input measures how often a creature shares a
  name with the one targeted (tokens of one kind do: CR 201.2a, the rulings' "Soldier Token").
- Izzet Staticaster's {T} ability still counts once: its links keep the count-once word "a
  recovered reading" (the conservative rule for a parked clause), and the board has no reading
  of the same-name narrowing that would let a repeating use of the rider repeat.
- Main's other older recovered damage links still read no amount (the backlog entry: now 19
  cards stating a fixed amount, Chandra Nalaar, Razor Boomerang, Shuriken, Trailblazer's
  Torch, …).
- The typed "other" riders differ among themselves: Maelstrom Pulse, Echoing Ruin, Detention
  Sphere and Banishment carry a `DistinctFrom` token beside the same name, which `Board.names`
  reads at another stated 0.5; Bile Blight, Echoing Decay and Echoing Truth carry none. These
  two read as Bile Blight's (the odd offer below).

### Odd offers (both readings; settled after the review by the coordinator's G148: both as built; the stated share is the next question)

- **Homing Lightning's rider reads as Bile Blight's, without a `DistinctFrom` token.** Reading
  one (as built): the typed form of a damage or -N/-N same-name rider, Bile Blight's and
  Echoing Decay's, carries the same name alone, though their words say "all other creatures"
  as Maelstrom Pulse's say "all other permanents" (the `DistinctFrom` split is phase's
  typing, not the text's): 1.656 on Commander. Reading two: "each other
  creature" is read as Maelstrom Pulse's "all other permanents", with `DistinctFrom` too: the
  rider 0.828, still over the targeted half (0.745), so 0.828 on Commander; Izzet Staticaster
  0.522 either way.
- **The rider outweighs a single kill on Commander.** Reading one (as built, G147): the rider
  link at the stated 0.5 share is Homing Lightning's number, 1.656, as Bile Blight's is 1.323.
  Reading two: a same-name rider adds nothing over the target until its share is measured, so
  the number is the targeted half: Homing Lightning 0.745, Bile Blight 0.727 (a change to the
  typed cards too, not this slice's).

### The independent review, the scoring run and the merge

- The review (`~/mtg/tuner-work/cause-graph/drafts/review-same-name-numbers.md`, a fresh
  agent): MERGE AFTER TEXT FIXES (applied above; its readings are the coordinator's G148).
  The new condition is the one that already gave the rider, so exactly the two cards
  with a recovered rider reach it; no other recovered link's amount moves; each link
  re-run on the frozen code (Commander, opposing creatures): Homing Lightning target
  0.745 and rider 1.656, Izzet Staticaster target 0.522 and rider 0.510, Bile Blight
  target 0.727 and rider 1.323, each card taking the better link and never the sum; the
  mutation (no narrowing) fails 6 of 9 tests.
- Its hand recomputation of Homing Lightning: 0.8416 (the cast share, E29, measured on
  limited and carried) x 4.92 (three opponents x 1.64 creatures, E16) x 0.5 (STATED) x
  0.80 (the measured share of opposing creatures with toughness 4 or less) = 1.65627
  (the code: 1.6562688).
- For the owner: the stated half means 2.46 opposing creatures share the target's name
  on every cast; on a singleton board only tokens and copies do (the measured token
  share is 0.29 on Commander), so Homing Lightning (1.656) and Bile Blight (1.323) read
  above Murder (0.790). Replacing that share for every same-name rider is a question
  for the owner and its own slice; Izzet Staticaster's {T} ability still counts once.
- Scoring run N188 against N186 (the 55 precons): 0 changed pairs; no precon holds a mover.
- The coordinator's run on the frozen head 270aaf71: lint, format and types clean; the
  whole mtg-utils suite 16,144 passed and the whole deck-forge suite 3,023 passed, under
  an empty HOME and cache.
- The merge gate: ONE full dump of the head from main's checkout against main's baseline
  `fd8caed5…` (`~/mtg/tuner-work/cause-graph/impact/same-name-numbers/dump-d15b7031/`,
  `verdict-mine-d15b7031.txt`): numbers, link facts and link values on the two cards and
  no others, none loose or errored; lanes and card basics none; need pages by the two
  cards' values.

