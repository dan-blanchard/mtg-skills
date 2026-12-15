## Amendment, 2026-12-14: a same-name rider typed with "other than the target" reads like the others

The amendment "a same-name rider reads the token share on singleton boards" left one reading
of "other" open: phase types some same-name riders with a `DistinctFrom` token ("other than
the target") beside `SameNameAsParentTarget`, and that token, having no reading of its own,
took the stated catch-all half (`Board.other_narrowing`) on top of the same-name share. Those
riders read half of what the others read: Maelstrom Pulse's rider 0.611 opposing creatures a
game on Commander, under its targeted half, 0.790 (Murder's), which was its number.

### The owner's decision (rulings digest, "THREE DECISIONS OF THE OWNER'S", 2026-12-14, (2))

"Yes, read alike (Recommended)": the same-name riders typed with `DistinctFrom` read like the
others, with no second stated half beside the token share. It settles the later question of
the coordinator's G150.

The rule (`rules-lookup`, the rules file of 2026-06-19), 201.2a: "Two or more objects have the
same name if they have at least one name in common, …". Every such card says "all other …
with the same name as that permanent" (the eleven cards' text, `proof-kit card`,
`cards-text.txt`), whether phase types the "other" or not: the target is already the
targeted link's, and the same-name share stands for the others.

### The reading (commit 9d0faf7a)

`impact.as_read(narrowed)` leaves a `DistinctFrom` out of a narrowing that also holds
`SameNameAsParentTarget` (`reads.DISTINCT_FROM_PREDICATE`, beside `SAME_NAME_PREDICATE`), and
`Board.names`, `narrowing_basis`, `names_stated` and `reads` read the narrowing through it. A
`DistinctFrom` with no same name beside it is kept. No number is typed in, no card named.

What `DistinctFrom` reads, before and after (`hand-inputs-4836f371.txt`,
`hand-inputs-9d0faf7a.txt`):

| narrowing | Commander | Brawl | limited |
| --- | --- | --- | --- |
| `SameNameAsParentTarget` alone | 0.29 carried | 0.26 carried | 0.5 stated |
| with `DistinctFrom`, before | 0.145 carried and stated, basis "stated" | 0.13, basis "stated" | 0.25 stated |
| with `DistinctFrom`, after | 0.29 carried, basis "carried" | 0.26 carried | 0.5 stated |
| `DistinctFrom` alone, before and after | 0.5 stated | 0.5 stated | 0.5 stated |
| `DistinctFrom` + `SharesQuality`, before and after | 0.25 | 0.25 | 0.25 |

So the pair reads exactly as the same name alone on every board, the `names_carried` mark
included. On limited the pair went from 0.25 to the same name's stated 0.5: the decision's
"read alike" built on every board, listed below as an odd offer. The eight cards with a
`DistinctFrom` and no same name (Alpha Brawl, Breaking of the Fellowship, Cleansing Beam, Dire
Flail // Dire Blunderbuss, Fear, Fire, Foes!, Flames of the Raze-Boar, Mutiny, Wojek
Embermage) are unchanged: Alpha Brawl 1.939 and Mutiny 0.716 on Commander before and after.

### The census (`~/mtg/tuner-work/cause-graph/impact/distinct-from-share/`: `census.py`, `census.txt`, `movers.txt`; the quick dump `quick-3daac1ca/` against the baseline at main 4836f371, `8365c20e…`)

Whole bulk, 35,447 cards. ELEVEN cards carry the pair, not the six the decision names:
Maelstrom Pulse, Detention Sphere, Banishment, Echoing Ruin, Echoing Calm, Wake of
Destruction, and also Declaration in Stone, Deputy of Detention, Legion's End, Sever the
Bloodline and Isle of Vesuva (a plane, legal nowhere). The earlier amendment named six; the
other five carried the pair too, which its census did not list. The builder STOPPED on this
point and reports it: the reading is structural, so all eleven read alike; the five extra are
the coordinator's to accept or hold.

Link facts differ on 0 cards; lanes on 0; card basics on 0; rows on 0 (no card enters or leaves
a removal or wipe row on any board). Numbers move on 8 cards; Echoing Ruin, Echoing Calm and
Wake of Destruction take no creature and move on no board or side (their events too). The job
read (`jobread_dump.py`, copied unchanged, over the eleven and beside cards:
`jobread-diff.txt`) is unchanged on every one.

| card | Commander theirs | Commander yours | Brawl yours | limited theirs | limited yours |
| --- | --- | --- | --- | --- | --- |
| Maelstrom Pulse | 0.790 → 1.222 | 0.863 | 0.797 | 0.725 | 0.792 → 0.801 |
| Detention Sphere | 0.727 → 1.240 | 0.647 → 0.688 | 0.515 | 0.408 → 0.649 | 0.524 → 0.846 |
| Banishment | 0.763 → 1.190 | 0 | 0 | 0.630 | 0 |
| Declaration in Stone | 0.791 → 1.237 | 0.865 | 0.803 | 0.722 | 0.789 → 0.821 |
| Deputy of Detention | 0.825 → 1.286 | 0.357 → 0.714 | 0.219 → 0.437 | 0.766 | 0.440 → 0.879 |
| Legion's End | 0.791 → 1.237 | 0.343 → 0.687 | 0.203 → 0.406 | 0.722 | 0.411 → 0.821 |
| Sever the Bloodline | 0.770 → 1.201 | 0.841 | 0.763 | 0.684 | 0.748 → 0.775 |
| Isle of Vesuva (legal nowhere) | 0.829 → 1.271 | 0.645 → 0.705 | 0.522 | 0.558 → 0.640 | 0.648 → 0.835 |
| Echoing Truth (beside) | 1.237 | 0.865 | 0.803 | 0.722 | 0.821 |
| Murder (beside) | 0.790 | 0.863 | 0.797 | 0.725 | 0.792 |

Brawl's `theirs` moves on no card: every rider stays under its card's targeted half there
(Maelstrom Pulse's rider 0.140 → 0.280, the number 0.729). The events count on Commander
moves with `theirs` on all eight (Banishment, Deputy of Detention, Detention Sphere and
Maelstrom Pulse from the cap 1.0, the others from their earlier value). Need pages (the quick
dump, recomputed for changed cards only): 98 Commander pages change in order (100 in values)
and 20 Historic Brawl pages; no need on one side only. Scored precons holding a mover
(`decks.txt`, 55 decks): GraveyardOverdrive_M3C and SquirreledAway_BLC, each Maelstrom Pulse.

### The hand recomputation (`hand-recomputation.txt`, `hand_inputs.py`, `hand-inputs-9d0faf7a.txt`)

Commander, opposing creatures, the rider: cast_by(mv) (E29's arrival row, measured on
limited, modelled for Commander: stated) × 3 opponents × 1.64 creatures (E16, measured) × 0.29
named (the token share, carried) × 1.0 killed (a destroy, exile or bounce takes every creature
it names). Maelstrom Pulse: 0.8568 × 4.92 × 0.29 = 1.222482, the code 1.22248224, range [1.19,
1.25]. Echoing Truth by the same arithmetic: 0.86717 × 4.92 × 0.29 = 1.237278, the code
1.237278156 (they differ by cast_by alone, mana value 3 against 2). Detention Sphere, an
enchantment's enters trigger: 0.8691 (another permanent's cast_by(3)) × 4.92 × 0.29 =
1.240031, the code 1.24003188, range [1.21, 1.27]. The ranges rule out the second half kept
(0.611, so the card's 0.790), the share applied twice (0.355) and limited's half (2.108).

### Proof

Tests (`tests/mtg-utils/test_links_distinct_from_same_name.py`, commit 3daac1ca; Detention
Sphere added to the card snapshot): the pair reads as the same name alone on all three boards
(share, `names_carried`, `names_stated`, `reads`, `narrowing_basis`); on Commander and Brawl
it is the token share, carried, basis `(None, "carried")`; a `DistinctFrom` alone keeps its
stated half; Maelstrom Pulse and Detention Sphere inside the ranges above on Commander, each
the card's number; Maelstrom Pulse's rider on Brawl [0.27, 0.29]; Alpha Brawl and Mutiny
unchanged. With the reading removed 8 of 13 fail; with `DistinctFrom` read as 1 on every link
the 5 no-same-name tests fail (`mutations.txt`). The quick comparison (`quick-verdict.txt`):
numbers move on the census's 8 cards and no others (events 8, theirs 8, yours 7), link facts
0, loose or errored 0, lanes 0, card basics 0, table scan 31 rows ok, the clean-card samples
equal. The standing checks (`standing-checks-3daac1ca.txt`, written beside the script by design,
a copy in the slice's folder): PASS (a/b 40 PASS, c PASS), but check b MOVES against main's
run (86da45b3): the "enters" group's number per seen copy 0.997 → 0.998 (measured 0.650) and
the twenty new sets' mean rank 0.515 → 0.517, by one row, OTJ Detention Sphere on limited,
0.408 → 0.649 against its measured 0.771 (the limited reading below); the builder STOPPED on
this point and reports it. Ruff, format and `ty` clean; the
whole mtg-utils suite 16,358 passed, 973 skipped, and the whole deck-forge suite 3,023 passed,
under an empty HOME and cache (`pytest-mtg-utils.txt`, `pytest-deck-forge.txt`). A full dump and a scoring run are the coordinator's.

### What stays known wrong

- The real same-name share is unmeasured (the token share stands in, carried), and limited
  keeps the stated half; both as the earlier amendment left them.
- Deputy of Detention's and Legion's End's riders take only "that player"'s permanents, an
  opponent's, yet read a value on the controller's own side (`yours`), now doubled with the
  rest of the rider (Legion's End 0.343 → 0.687 on Commander): the rider link's whose, not
  this slice's reading.
- Declaration in Stone's investigate and Legion's End's exile from hand and graveyard are
  weighed by no number.

### Odd offers (both readings; settled at merge by the coordinator's G160: each as built)

G160: the five cards the brief did not name (Declaration in Stone, Deputy of Detention,
Legion's End, Sever the Bloodline, Isle of Vesuva) say "all other ... with the same name"
as the six do and read alike, by the owner's words; limited reads the pair at the
same-name token's stated half alone, which is what "read like the others" means on a
board with no token share. The standing check's move there (OTJ Detention Sphere 0.408 to
0.649, measured 0.771) is the rider standing in for an under-read targeted half, not
support for the stated half.

- **The five cards the decision did not name** (Declaration in Stone, Deputy of Detention,
  Legion's End, Sever the Bloodline, Isle of Vesuva). Reading one (as built): every card
  carrying the pair reads alike, as their text says "all other … with the same name" like
  the six: each rises on Commander to about 1.2 (table above). Reading two: hold them at
  the second half until the owner names them; that needs a structural mark they lack and the
  six have, and no such mark was found (the eleven links differ only in their route, their
  types and `Non:Land`).
- **Limited.** Reading one (as built): the pair reads as the same name alone on limited too,
  the stated half (0.25 → 0.5), so seven cards' limited numbers move, mostly on the
  controller's own side (Detention Sphere theirs 0.408 → 0.649, Isle of Vesuva 0.558 →
  0.640; `yours` on seven cards). Reading two: limited keeps 0.25 for the pair (the owner's
  words name the token share, a singleton-board reading), and the six read like the others
  only on Commander and Brawl.

### The independent review, the order of merging, the scoring run and the merge gate (the coordinator's, 2026-12-15)

- The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-distinct-from-share.md`):
  merge after text fixes, applied. Its hand recomputation of Maelstrom Pulse on Commander,
  0.8568 x 3 x 1.64 x 0.29 x 1.0 = 1.22248, equals the code's; its mutation fails 8 of 13
  tests. It found that three of the eight movers above (Declaration in Stone, Deputy of
  Detention, Legion's End) moved only by an older misread: their riders take ONE player's
  permanents by their text and the links counted every opponent's.
- So this slice was HELD and merged AFTER "a same-name rider that takes one player's
  permanents counts one player". On that base the census above changes: on the opposing
  side FIVE cards move, not eight (Commander: Maelstrom Pulse 0.7897 to 1.2225, Detention
  Sphere 0.7273 to 1.2400, Banishment 0.7631 to 1.1900, Sever the Bloodline 0.7697 to
  1.2008, and Isle of Vesuva, legal nowhere); Declaration in Stone, Deputy of Detention
  and Legion's End keep their targeted halves (0.7915, 0.8247, 0.7915: their riders now
  read 0.41 to 0.43, under them). The own side moves on seven cards, among them Deputy of
  Detention (0.3568 to 0.7135) and Legion's End (0.3433 to 0.6865), which their text never
  takes: the backlog ("A 'that player' sweep after an opponent's target reads your side
  too"). Two test expectations followed main (Alpha Brawl 0.6696; Declaration in Stone's
  rider 0.4124).
- The coordinator's G160 (the five cards the brief did not name read alike; limited as
  built).
- Scoring run N200 against N186 (the 55 precons), on the rebased head: 0 changed pairs
  (two precons hold Maelstrom Pulse).
- The merge gate: the branch rebased onto main 1a5a4828; ONE full dump of the rebased head
  d15f9506 (the merged head's source tree is equal to it; tests and text followed) from
  main's checkout against main's baseline `283c5ab4…`
  (`~/mtg/tuner-work/cause-graph/impact/distinct-from-share/dump-d15f9506/`,
  `verdict-mine-d15f9506.txt`): numbers on the opposing side and the events count of 5
  cards and the own side of 7; link values on 8 cards, none loose or errored; link
  facts, lanes and card basics none; need pages 98 on the Commander board and 20 on
  Historic Brawl's, by these cards' values. CI's checks pass on the merged head.

