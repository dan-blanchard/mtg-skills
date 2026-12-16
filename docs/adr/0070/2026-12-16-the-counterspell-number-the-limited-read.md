## Amendment, 2026-12-16: the counterspell number: its inputs and the limited read

The first piece of the counter family's number (the design
`~/mtg/tuner-work/cause-graph/drafts/design-counter-and-arrivals-numbers.md`, PART A as
revised after C1's stop, slice C1): a pinned data file of measured inputs, the card-level
group, the link fact `CounteringLink.flash`, and `counter_impact.spells_stopped(card,
board)` on the LIMITED board. Read by nothing: no lane, existing number, need page or swap
moves, and it is not scored.

### The rule

CR 701.6a (`rules-lookup`): "To counter a spell or ability means to cancel it, removing it
from the stack. It doesn't resolve and none of its effects occur. A countered spell is put
into its owner's graveyard." A countered spell never becomes a permanent, so a stop is no
removal event: this number counts stops only, never a creature removed, a body, another
mode or a rider (Remand's draw, Fear of Impostors' manifest dread).

### The unit and the three terms

Opposing spells stopped per seen copy, over a game, kept as events, in three parts never
added (the coordinator's decision, rulings digest "TWO RE-DERIVATIONS THAT DID NOT MATCH AT
FIRST"):

- MEASURED: an opposing permanent spell that never arrived after a single counter cast on
  the opponent's turn, net of the matched quiet-turn control in its cell, at most one a
  counter. THE NUMBER READS THIS TERM.
- INFERRED, NOT MEASURED: the opponent's only spell that turn an instant or sorcery, on
  either player's turn (no control; never seen stopped). A part of its own.
- STATED: what the data cannot see. Nothing is sized there in C1: each link the number
  does not size carries its word in it.

### The file and its provenance

`mtg-utils/src/mtg_utils/data/counterspell_inputs.json` (sha256 `c9eb95ce…e24e13`, pinned
by `test_links_counter_inputs.py`), written by
`~/mtg/tuner-work/cause-graph/impact/counterspell-inputs/counter_inputs.py` from the
counterspell run's own output files only (the run json, `m1`–`m6.csv`, `stops.csv`,
`groups.csv`, the export `card_groups_counters.b1e81d10.parquet`, the 24 `cs_m1.SET.parquet`,
and both re-derivations' `answer.txt`), each named with its sha256 in `meta.sources`. Its
sections: `meta` (the three terms, the decision, the boards: limited measured, Brawl and
Commander "lifted (stated)"; the card-level group rule; `own_floor` 2,000 seen copies and
`cell_support` 3 cards, 2 effective cards, 20,000 seen copies, both STATED; C2's
`lift_tolerance`; status "re-derived"), `faces_fix`, `flawed` (empty), `groups` (per group:
the per-cast stop shares in two terms, the run's headline, the pooled curve, `by_mv` with
each cell's support, `by_card` for every measured card at or above the floor, the inflow
and by-own-turn pieces C2 reads, the INFO fields), `mix`, `not_measured`, `known_answers`.
A curve is casts per seen copy by own turn as `m1.csv` computes it (turn 21 holds 21 and
later; own turn 0 kept as INFO).

The faces fix. The runner applied the design's slice C0 to the run's files before this
file was written (the run's report section 1g): a counter cast is a cast of the face that
holds the counter. Only NARROWED moved (Runescale Stormbrood // Chilling Screech: its
creature-face casts are no longer counter casts, its copies read at its counter face's
mana value 2): its own-turn inferred share per cast 0.2030 to 0.3211, its headline
0.5640 + 0.0309 to 0.5698 + 0.0318. RE-DERIVED, EQUAL
(`~/mtg/tuner-work/cause-graph/impact/rederive-counterspell-faces/answer.txt`, blind: 3,793
of 11,814 = 0.321060). Nothing is held for the flaw; the file says so (`faces_fix`). The
file before and after the fix: `counter-number-c1/faces-fix-changes.txt`.

The script's six known answers all pass (`counter-number-c1/known-answers.txt`): (1) each
group's stops per seen copy from `stops.csv`, and as casts times shares, equal the run json
to 1e-9 (HARD 0.4242257 + 0.1522797), and the pooled curve from every seen copy equals
`stops.csv`; (2) the `by_mv` rows weighted by seen copies give each group's casts per seen
copy (HARD 0.6848345), own turn 0 out; (3) inflow + `past_21` + never castable = 1 for every
cell and card (HARD mv 2's never share 0.00101); (4) `by_card` summed over a cell's cards
gives the cell's curve to 1e-9; (5) the card-level roll-up on the export's link facts gives
its `grp` on all 292 ids; (6) the support columns reproduce the designer's table, NARROWED
mv 2 with the faces fix's move (695,516 seen copies, 9 cards, 34 ids; mv 4 gone). The
model's known answer (the first stop) is slice C2's.

### The group (`counter_impact.counter_group`)

A CARD's group, by the run's roll-up (`export_rows.py`), first that holds: OTHER (no link in
`labels.counters_a_spell`), PERMANENT (a delivery by no spell), MODAL (a mode), HARD
(`labels.counters_hard`), RETURNING (the spell comes back), SOFT (the first "unless" is of
mana), NARROWED. Its known answer, on today's links of every export id (a face id read as
the card that face is on): the export's `grp` on all 292 ids, no difference
(`counter-number-c1/census/census.txt`).

### The flash fact (`CounteringLink.flash`)

Whether the face the link is on has printed Flash (CR 702.8a), from the tree's own keyword
read (`ConceptTree.card_keywords`), never a permission another card grants. With the link's
delivery (`triggered:cast_spell`, `triggered:enters`, `triggered:exploited`) and `repeatable`
false it tells the run's measured PERMANENT delivery (a flash permanent whose counter goes
off as it is cast or enters: six cards) from a counter used later (an activation, a
repeating trigger, a turned-up morph, an emblem).

### The limited read

Rule (a): a measured card with at least 2,000 seen copies reads its own curve (`measured
(own)`); any other card its (group, mana value) cell where supported (HARD 3, MODAL 2 and 3,
NARROWED 2, SOFT 1 and 2), else its group's pooled curve (`carried`); the mana value is the
counter face's. PERMANENT reads its flash-trigger cards' own curves or their pooled curve
(98,272 copies). Then MEASURED = Σ opponent-turn casts × the group's measured share per
cast; INFERRED = Σ opponent-turn casts × the inferred share + Σ own-turn casts × the
own-turn inferred share (PERMANENT's 0). No delivered share; none for a cast elsewhere;
the one condition value for a condition of the link's own, or another player's decision
that is not the countered spell's controller's "unless" (CR 118.12a: the shares hold the
payments made). One cast stops at most one spell: a card reads its best counted link.

Words, each a link counted 0: "protection: the body family's (M-D)" (ward,
becomes-target), "no value: a restriction on the card itself" (its own spell or only
yours), "unread: names nothing on the stack", "unsized: an ability counter (C3)",
"unsized: a counter that returns the spell (C3)", "unsized: a counter used after its
permanent's cast (C3)", and on Brawl and Commander every link "unsized: lifted boards wait
on slice C2". An unmeasured adventure or split counter carries the design's mark
"two-faced: M1 counts the other face (runner's fix)" beside its carried read.

### The census (`counter-number-c1/census/`)

780 cards hold a counter link (757 legal, 360 played). Sized on limited: 373 (172 played,
0.028 of play weight): HARD 118 (median 0.424), NARROWED 109 (0.570), SOFT 82 (0.486),
MODAL 49 (0.299), PERMANENT 15 (0.268); own curves 76, cells 128, pooled 169. Unsized: 407
(OTHER 307, PERMANENT 95 used later, RETURNING 5); words: protection 273 cards, used later
95, ability counter 25, no value 8, unread 6, returning 5. Sized on Brawl: 0.

### The hand values (`counter-number-c1/hand.py`, from the file alone)

On limited, measured + inferred: Counterspell (own) 0.460885 + 0.146789; Essence Scatter
(own) 0.657901 + 0.028956; Mana Leak (SOFT mv 2 cell) 0.492050 + 0.099987; Dimir Charm
(MODAL mv 2 cell) 0.282757 + 0.128998; Hope-Ender Coatl (own, PERMANENT) 0.299202 +
0.049147; Force of Will (HARD pooled) 0.424226 + 0.152280. The code reads each inside
±1e-5.

### The proof

`test_links_counter_inputs.py`, `test_links_counter_impact.py`, the flash test in
`test_links_countering.py`, two coverage tests changed (the countering family now has a
number); sixteen mutations, each failing its test (`counter-number-c1/mutations.txt`). The
quick comparison against the baseline `c6f919ed` (`counter-number-c1/quick-verdict.txt`):
nothing the tuner reads moves (numbers, lanes, need pages; LINK FACTS 0 cards, since the
kit's facts worker dumps the leave, draw, mana and token links, not the counter links).
The counter links' own facts, every field of every link on the whole bulk, main
`85873c53` against this branch (`counter-number-c1/linkfacts-compare.txt`): 816 links on
780 cards, no link added or lost, the `flash` key the only one that moves (true on 25
links of 25 cards). The standing checks pass (`standing-checks-fcb5535b.txt`).

### BEFORE ANYTHING READS THIS NUMBER

1. On Brawl and Commander it reads 0 until slice C2 lifts limited's read (A7.1); the
   coverage headline gains nothing in C1, since a 0 is never covered.
2. MEASURED and INFERRED are separate parts; the inferred stops were never seen.
3. A measured card reads its own curve "as its decks cast it" (set speed, decks and pilots
   in it, not held); every other card is carried, at its group's average mana value where
   its cell is unsupported; the stop shares are the group's, never a card's own.
4. Narrow counters read the NARROWED group's level, which its creature counters set:
   Dispel ("Counter target instant spell") reads 0.570 MEASURED stops though that term
   counts permanent spells it cannot counter; Spell Snare, Swan Song 0.570; Tale's End,
   Keep Safe 0.579 (the mv 2 cell). Narrowed arms on limited too are a later slice's.
5. SOFT's share is carried where opponents hold more mana; an "unless" is no condition
   on top (built so; the other reading, ×0.70, gives Mana Leak 0.344).
6. PERMANENT counters used after their permanent's cast have no measured figure (C3).
7. Hydroblast and Pyroblast ("Counter target spell if it's red", a mode) read MODAL's
   pooled 0.209; Pact of Negation (mana value 0) HARD's pooled 0.424, its payment unread.

### What stays known wrong

The narrow counters of item 4; the two-faced mark's wording (written before the faces fix:
an unmeasured adventure or split counter is read at its counter face's mana value, which
the run now measures so); RETURNING, ability counters, repeating and later counters,
conditional counters' stated readings (C3); narrowed arms on the lifted boards (C4); ward
and becomes-target (C5); the exile from the stack (C6).
