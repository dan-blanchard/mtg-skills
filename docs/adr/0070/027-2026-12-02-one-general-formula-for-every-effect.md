## Amendment, 2026-12-02: one general formula for every effect

**The owner's rulings** (the sixth grilling, 2026-12-02; the backlog entry "One general
formula for every effect: the plan from here" states them in full and is the record; the
numbers below are the ones the slice C brief gives). *The model* (G1): every per-card number
is the times an ability goes off (by how it is delivered only) x a general share of its text
one use delivers x the amount on the card or a count off the board x the chance of a branch
or condition. An effect keeps a measured input of its own only where a second decision comes
later (a Clue, a Treasure) or its size depends on the opponents' board (removal, sweeps);
life gained, extra phases, dice and coins get none. *The bar for a new measured input*: the
general value shown wrong by about 1.5 times or more on at least 20 cards in both halves of
the sets; below it the general value, marked carried. *A kind, never a card*: the tuner reads
values for a kind of card; a card's own record is a check, never an input. G5: the card-draw
number's special inputs are replaced by general ones, and a Clue keeps one figure, the share
cracked. G6: one delivered share, 0.95, for every effect that is not removal (the owner's
stated value, between the measured 0.97 of a cast-delivered draw and 0.92 / 0.95 per use of a
draw ability). Cast triggers (after the re-derivation): the broad and narrow rates and their
arrival-round rates stay, a general input about how a trigger is delivered that every effect
on such a trigger will read, marked as resting on few cards. G12: a count the player chooses
reads the best for the thing counted (Yusri, Fortune's Flame: five flips; the damage a lost
flip deals is a cost fact). Conditions are not changed here: the draw family's measured 0.78
/ 0.498 / 0.90 stay until one pooled measurement of what a condition is worth over every kind
of effect (plan E39) lands as its own slice, with a scoring run since it moves the removal
and mana numbers (it did: the amendment "one value for every condition", below). *The order, settled*: (1) this simplification and E39, and an ablation of
the count-once rule; (2) the older misread links; (3) the card-draw row and its search gap;
(4) a generic "is or makes this kind of object" link; (5) the event tail by one generic
table, a group at a time; then the ramp row and the lanes as labels. Pages keep sorting by
the exact number for now.

**Why** (`~/mtg/tuner-work/cause-graph/ablation-draw-inputs.md`, re-derived independently in
`drafts/rederive-ablation-draw.md`, which equals it wherever both exist). Swapping every
special input for a general one (V9) moved the fit to measured play by +0.007 in mean
absolute log error (interval -0.002 to +0.016) against a spread of 0.53 already there, and
the rank agreement by -0.034 (-0.056 to -0.014); the one share alone (V1) by +0.003 (+0.002
to +0.005) and -0.018 (-0.027 to -0.010). The general inputs are slightly worse in places
and better nowhere: where the change is detectable (the size of one-shots, which the one
share lowers where they already read under measured; the ordering of all rows and of carried
repeatables) it is worse, and the one point in their favour (measured repeatables' error,
-0.019) has an interval spanning 0. Every amount is far under the owner's bar. Only dropping
conditions altogether (V4) is clearly worse (+0.019, and +0.083 on the rows that read one).

**What slice C replaced and deleted.** `data/draws.json` (E37's 3,956-line, 108,715-byte file)
is deleted; the number reads `data/general_inputs.json` (368 lines, 16,676 bytes, written by
`impact/general_inputs.py` from E37's re-derived `impact/e37/draws.json`, a test pinning its
digest and that `draw_impact` holds no number but 0 and 1), a file with a general name that
other families will read: `delivered_share` 0.95 (stated, G6; the measured cast-delivered
groups 0.968 / 0.967 / 0.976 / 0.969 and the cards per use 0.921 / 0.951 kept beside it as
checks), `token_cracked` 0.698 (the crude share of 1,983,208 limited Clues cracked, every turn
and board; carried to Blood and Map, each crack still by its token's rule), `cycled` 0.3125
for a nonland card (plain cycling and typecycling pooled at {2}, carried to every cost) and
0.060 for a land, `cast_trigger` as it was, and the condition values, the hand by turn, the
stated quarter and impulse windows and the crack rules as they were. Deleted with the old
file: the Clue table's composition with the game's length (`clue_cracks`), the cards per use
split by whose turn it is (`_opponents_turns`), the cast-delivered test (`_cast_delivered`),
cycling by route, and the `input_status` populations that no longer had an input to mark (the
flat cast share's four groups, the cards per use's ability shape); `input_status` still marks
a cast-trigger group outside its card-sets, the nonland cycled share at a cost other than {2}
and the share cracked on a Blood or a Map as carried. `draw_impact.py` lost 194 lines and
gained 90 (848 to 744; most of the gain its docstrings). Two rulings came with it: G12 in the shared `reads.flip_count` (the
most a "choose a number" allows: Yusri's five flips, 0.285 to 1.471 on limited), and R14 on
an "otherwise" arm (`draws._top_in_other_arm`: a search whose card goes to a hand in one arm
and on top of the library in the other is a tutor to the top there, one filtered card:
Loyal Inventor 0.417 to 0.511, as the second verification worked it).

**Before and after** (local main 59676a3e against the branch; `impact/slice-c/`).
Against measured play (`draw_check.py`, 756 rows; `fit.py` for the error and a paired
bootstrap over 745 card-sets, 2,000 resamples):

| form | rows | rank agreement | predicted / measured, median (25th to 75th) | off > 2x | mean abs. log error |
|---|---|---|---|---|---|
| one-shot | 136 | 0.677 to 0.677 | 0.900 (0.861 to 0.965) to 0.882 (0.843 to 0.945) | 1 to 1 | 0.136 to 0.150 |
| one-shot by use | 133 | 0.447 to 0.430 | 1.744 (0.901 to 2.742) to 1.745 (0.930 to 2.829) | 57 to 58 | 0.790 to 0.802 |
| repeatable | 413 | 0.312 to 0.307 | 0.890 (0.570 to 1.395) to 0.907 (0.579 to 1.422) | 128 to 129 | 0.599 to 0.597 |
| token maker | 74 | 0.636 to 0.594 | 0.952 (0.852 to 1.228) to 0.942 (0.835 to 1.228) | 11 to 11 | 0.382 to 0.389 |
| all | 756 | 0.426 to 0.407 | 0.930 (0.707 to 1.406) to 0.936 (0.726 to 1.447) | 197 to 199 | 0.528 to 0.532 |

The error rose by +0.004 (+0.002 to +0.006) and the rank agreement fell by -0.018 (-0.027 to
-0.010): about V1's, and smaller than V9's +0.007 / -0.034, as expected, since V9 also swapped
the conditions and the cast-trigger rates, which this slice keeps. Over the Commander-legal
pool (32,573 cards, 6,826 with a counted link), cards moved by more than 5% / 10% / 25%: 299 /
248 / 1 on limited, 271 / 245 / 1 on Brawl, 406 / 329 / 1 on Commander (the one is Yusri;
Loyal Inventor moves 23%); the movers are Clue, Blood and Map makers (the one share cracked in
place of the composed table: Thraben Inspector 0.736 to 0.622 on Commander) and cycling cards
(plain cycling 0.274 to 0.3125, landcycling 0.328 to 0.3125); every other card moves by the
0.97 or 0.921 / 0.951 to 0.95 alone, under 5%. The top 40 keeps 36 on limited, 39 on Brawl and
38 on Commander, its head unchanged (Tenuous Truce, Jin-Gitaxias, Curse of Obsession: the link
misreads the next slice fixes). `impact`, `mana_made` and `bodies` are byte-identical to main's
on the three boards for every Commander-legal card (`impact/slice-b/numbers_identity.py`).
