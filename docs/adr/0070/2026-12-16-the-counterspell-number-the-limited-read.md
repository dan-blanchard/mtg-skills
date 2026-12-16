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
file before and after the fix: `counter-number-c1/faces-fix-changes.txt`. The run json was
rewritten after the file was first written, when the report gained section 1h (the NARROWED
split by what a counter admits), with no value changed: the script re-run on it gives 0
numeric differences (`counter-number-c1/repin-round-2.txt`), its new sha256 and
`report.txt` in `meta.sources`, and `meta.narrowed_split` noting that slice C4 reads it.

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

Rule (a): a measured card with at least 2,000 seen copies reads its own curve (`own curve,
group's share`) (its casts; the stop shares are always the group's: at the floor a share
of seen copies is within ±0.022 at 95%, `meta.own_floor.sampling_error_95`, more with games
clustered); any other card its (group, mana value) cell where supported (HARD 3, MODAL 2 and 3,
NARROWED 2, SOFT 1 and 2), else its group's pooled curve (`carried`); the mana value is the
counter face's. PERMANENT reads its flash-trigger cards' own curves or their pooled curve
(98,272 copies). A NARROWED counter reads the group only as a creature counter
(`counter_impact.counters_creature_spells`, the review of C1, D): one of its spell arms
names Creature among its card types (Essence Scatter; Strix Serenade's "artifact, creature,
or planeswalker"; Stern Scolding). An arm naming no card type, whatever else it asks, is
not: nothing (Highly Illogical's kicked "counter target spell", a hard counter's
population), a mana value floor, ceiling or exact value (Disdainful Stroke's `Cmc:GE:4`:
the run's class by mana value reads 0.714 measured a cast and the card itself 0.718, where
the group's 0.910 read it 27% over, report section 1h; Spell Snare's `Cmc:EQ:2`, Minor
Misstep's `Cmc:LE:1`), a "non-" type (Negate's `Non:Creature`, Faerie Trickery's
`Non:Faerie`) or a target of the spell's own (Keep Safe's `Targets`); nor an arm of another
card type (Dispel's Instant): the link reads 0 with "unsized: narrowed arms (C4)", own curve
or not, since the share is the group's. Every kept card's own share in section 1h is within
about 7% of the group's. Then MEASURED = Σ opponent-turn casts × the group's measured share per
cast; INFERRED = Σ opponent-turn casts × the inferred share + Σ own-turn casts × the
own-turn inferred share (PERMANENT's 0). No delivered share; none for a cast elsewhere;
the one condition value for a condition of the link's own, or another player's decision,
on a carried curve (a cell's or the pool's casts are other cards'). Two stated rules (the
review of C1, G): an "unless" of the countered spell's controller is no condition (CR
118.12a; the MEASURED term is an outcome, an opposing permanent spell that never arrived,
so an opponent who paid is already a non-stop: a further ×0.70 would count it twice); and
a conditional card read on its OWN curve takes no condition value (its casts already hold
the condition). One cast stops at most one spell: a card reads its best counted link.

Words, each a link counted 0: "protection: the body family's (M-D)" (ward,
becomes-target), "no value: a restriction on the card itself" (its own spell or only
yours), "unread: names nothing on the stack", "unsized: an ability counter (C3)",
"unsized: a counter that returns the spell (C3)", "unsized: a counter used after its
permanent's cast (C3)", "unsized: narrowed arms (C4)", and on Brawl and Commander every link "unsized: lifted boards wait
on slice C2". An unmeasured adventure or split counter carries the design's mark
"two-faced: M1 counts the other face (runner's fix)" beside its carried read.

### The census (`counter-number-c1/census/`)

780 cards hold a counter link (757 legal, 360 played). Sized on limited: 295 (146 played,
0.021 of play weight): HARD 118 (median 0.424), SOFT 82 (0.486), MODAL 49 (0.299),
NARROWED 31 (0.570), PERMANENT 15 (0.268); own curves 69, cells 93, pooled 133. Unsized: 485
(OTHER 307, PERMANENT 95 used later, NARROWED 78 by its arms, RETURNING 5); words:
protection 273 cards, used later 95, narrowed arms 79, ability counter 25, no value 8,
unread 6, returning 5. Sized on Brawl: 0. The narrowed rule moved 78 cards from a value to
0 (`counter-number-c1/movers.txt` and `movers-round-2.txt`, each with its value before), 26
of them played, and no other card moved; of the 36 played narrowed counters 10 are kept
(Essence Scatter 0.658, Glorious Gale 0.597, Long River's Pull 0.569, Essence Capture 0.552,
Stern Scolding 0.519 on their own curves; Exclude, Hornswoggle, Trap Essence, Strix
Serenade, No Escape 0.570 on the pool) and 26 go unsized: Disdainful Stroke 0.480 (its own
curve; fix round 2), Tale's End, Dovin's Veto,
Spider-Sense, Highly Illogical, Bind to Secrecy, Keep Safe (0.579, the cell); Force of
Negation, Spell Snare, Swan Song, Unwind, Dispel, Machinist's Dismissal, Hypnotic Sprite //
Mesmeric Glare, Louisoix's Sacrifice, Minor Misstep, Faerie Trickery, Fierce Guardianship,
Not of This World, Rebuff the Wicked, Sapphire Dragon // Psionic Pulse (0.570, the pool);
Annul 0.501, Consign to Memory 0.462, Negate 0.377, An Offer You Can't Refuse 0.307,
Hindering Light 0.267 (their own curves): the review's two lists, with Disdainful Stroke
moved from the first to the second.

### The hand values (`counter-number-c1/hand.py`, from the file alone)

On limited, measured + inferred: Counterspell (own) 0.460885 + 0.146789; Essence Scatter
(own) 0.657901 + 0.028956; Mana Leak (SOFT mv 2 cell) 0.492050 + 0.099987; Dimir Charm
(MODAL mv 2 cell) 0.282757 + 0.128998; Hope-Ender Coatl (own, PERMANENT) 0.299202 +
0.049147; Force of Will (HARD pooled) 0.424226 + 0.152280. The code reads each inside
±1e-5.

### The proof

`test_links_counter_inputs.py`, `test_links_counter_impact.py` (the hand values, the words,
the narrowed rule on Dispel, Negate, Disdainful Stroke and Essence Scatter, the condition
value on Dispelling Exhale's own curve and on Pyroblast's pool, a synthetic cell for the
support rule, Lunar Force), the flash test in `test_links_countering.py`, the coverage
tests (the countering family now has a number). Two of the review's mutations survive: the
card threshold, which no real cell distinguishes, and a PERMANENT with no flash (Lunar
Force); each is pinned by a test. Twenty-three mutations, each failing its test, and the
mana value floor clause restored fails Disdainful Stroke's (`counter-number-c1/mutations.txt`). The quick comparison against the baseline `09dff1b6`
(main `402550f6`; `counter-number-c1/quick-verdict-3.txt`, after fix round 2): nothing the tuner reads moves
(numbers, card basics, lanes, need pages; LINK FACTS 0 cards, since the kit's facts worker
dumps the leave, draw, mana and token links, not the counter links). The counter links' own
facts, every field of every link on the whole bulk, main `402550f6` against this branch
(`counter-number-c1/linkfacts-compare.txt`): 816 links on 780 cards, no link added or lost,
the `flash` key the only one that moves (true on 25 links of 25 cards). The standing checks
pass (`counter-number-c1/standing-checks-*.txt`).

### BEFORE ANYTHING READS THIS NUMBER

1. 26 of the 36 played narrowed counters are unsized until slice
   C4, which reads the run's stop shares by what the counter admits (`report.txt` section
   1h: creature only 0.970, noncreature 0.244, by mana value 0.714, a noncreature permanent
   type 0.854, mixed 0.744, measured a cast).
2. On Brawl and Commander it reads 0 until slice C2 lifts limited's read (A7.1); the
   coverage headline gains nothing in C1, since a 0 is never covered.
3. MEASURED and INFERRED are separate parts; the inferred stops were never seen.
4. A measured card reads its own curve "as its decks cast it" (set speed, decks and pilots
   in it, not held); every other card is carried, at its group's average mana value where
   its cell is unsupported; the stop shares are the group's, never a card's own.
5. A narrowed counter reads the NARROWED group only where its arms admit creature spells
   (the group's measured population is about 89% creature-spell counters, its measured
   share 0.910). Every other narrowed counter is unsized until C4 (narrowed arms), own
   curve or not, since the share is the group's.
6. Remand and the returning counters (Memory Lapse, Delay) read 0 with their word, as do
   PERMANENT counters used after their permanent's cast: no measured figure (C3).
7. SOFT's share is carried where opponents hold more mana.
8. Hydroblast and Pyroblast ("Counter target spell if it's red" or blue, a mode) read
   MODAL's pooled curve at the one condition value (0.209); Pact of Negation (mana value 0)
   HARD's pooled 0.424, its payment unread.

### What stays known wrong

The narrowed counters of item 1 (C4); the two-faced mark's wording (written before the faces
fix: an unmeasured adventure or split counter is read at its counter face's mana value,
which the run now measures so); RETURNING, ability counters, repeating and later counters,
conditional counters' stated readings (C3); narrowed arms on the lifted boards (C4); ward
and becomes-target (C5); the exile from the stack (C6).

### Merged (2026-12-16)

- The independent review (`drafts/review-counter-number-c1.md`) with five hand
  recomputations (each equal to the code's), and its verification of two fix rounds, by a
  reviewer who did not write the slice: NOT YET twice (a narrowed counter read the
  creature-dominated group's stop share whatever it could counter: Dispel 0.570 measured
  stops of permanent spells it cannot counter; then a mana-value arm, Disdainful Stroke,
  27% over its own measured class), then MERGE AFTER TEXT FIXES, the wording applied.
- The design (`drafts/design-counter-and-arrivals-numbers.md`, Part A) was revised once,
  after the builder stopped at the inputs script's fourth known answer: the model for the
  other boards missed limited's own curve on 16 of 23 rows, so it became a LIFT on
  limited's figure (slice C2) and the limited read took a support rule. The run was fixed
  twice on the way (a two-faced card's creature-face casts counted as counter casts; the
  NARROWED group split by what a counter admits), each fix re-derived blind and equal
  (0.321060; 0.969846).
- The merge gate on `3659cec1` (on main `402550f6`): the whole pool compared with main's
  baseline: no number, link fact, link value, lane or need page moved on any of 35,447
  cards (no scoring run; the counter family is not in the proof kit's link-facts dump:
  the new `flash` key is shown by the builder's whole-bulk comparison of 816 counter
  links: the only key that moves, true on 25); the source stamp equal; CI's checks passed.
- Coverage (`proof-kit coverage --summary --against` main's baseline, the rows made with
  this slice's own kit): unchanged (39.4% of played nonland weight): the query's board is
  Brawl, where every part reads 0 until slice C2; the counter links move from "facts, no
  number" to "a link no number counts" with their words. On limited 373 cards are sized.
- Nothing reads `spells_stopped`.

