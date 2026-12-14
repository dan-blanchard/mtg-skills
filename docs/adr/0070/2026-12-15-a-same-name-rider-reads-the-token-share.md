## Amendment, 2026-12-15: a same-name rider reads the token share on singleton boards

A card that hits a creature "and each other creature with the same name as that creature"
(Bile Blight, Homing Lightning, Maelstrom Pulse and the Echoing cycle) carries a rider link
narrowed by `SameNameAsParentTarget` (`reads.SAME_NAME_PREDICATE`). Until now `Board.names`
had no reading of that token and gave it the stated catch-all `Board.other_narrowing`, one
half, on every board: on Commander, 2.46 opposing creatures shared the target's name on
every cast, and Echoing Truth (2.133), Homing Lightning (1.656) and Bile Blight (1.323) read
above Murder (0.790).

### The rules (`rules-lookup`, the rules file of 2026-06-19)

- 201.2a: "Two or more objects have the same name if they have at least one name in common,
  even if one or more of those objects have additional names. An object with no name doesn't
  have the same name as any other object, including another object with no name."
- 903.5b: "Other than basic lands, each card in a Commander deck must have a different English
  name. For the purposes of deck construction, cards with interchangeable names have the same
  English name (see rule 201.3)."
- 903.12a: "Brawl is an option for a different style of Commander game. Brawl games use the
  normal rules for the Commander variant with the following modifications." (No modification
  lifts 903.5b.)
- 111.4: "A spell or ability that creates a token sets both its name and its subtype(s). If the
  spell or ability doesn't specify the name of the token, its name is the same as its
  subtype(s) plus the word "Token." …" (its third example: a token copy takes the copied
  creature's name). The cards' rulings say the same ("a 1/1 Soldier creature token … is named
  "Soldier Token"").

So on a singleton board two creatures share a name only where they are tokens, copies, or cards whose own text lets a deck run any number of them (CR 101.1: Relentless Rats, Persistent Petitioners).

### The owner's ruling (rulings digest, 2026-12-15)

"Token share on singleton boards (Recommended)": on the Commander and Brawl boards the rider
reads the board's measured token share, marked as carried (an upper bound); limited keeps the
half until measured; the real share (creatures sharing the name of the one aimed at) is the
measurement stage's.

### The reading (commit c9fbaede; 4efc5d4c before the rebase)

`Board.names` gives a token it has no reading for `Board._unread_share(token)`: the board's
own `Board.token` share where the token is `SAME_NAME_PREDICATE` and the board is singleton
(`Board.singleton`, already set on `COMMANDER` and `BRAWL` for CR 903.5b, the board Historic
Brawl plays on too), else `other_narrowing` as before. No number is typed in: the share is the
board's field (0.29 on Commander, 0.26 on Brawl, measured in phase's engine games, E16's
`inputs-commander-engine.json` 0.286 and E17's `inputs-brawl-engine.json` 0.259). The mark:
`Board.names_carried(narrowed)` is True for it (the docstring and the field comment beside
`one_subtype` say carried, an upper bound), and `Board.narrowing_basis` returns
`(None, "carried")` for it where it returned `(None, "stated")`, so a timed single kill would
read it as before (main's share). `Board.reads` stays False for the token, so the count-once
whitelist (`_repeats`) and the timed sweep (`_timed_sweep`: "not 'with the same name'") are
unchanged; the rider stays linear in the mean of opposing creatures. On the controller's own
side (`yours`) the same share applies, as the half did. No output reports the mark; the
census counts it (13 cards on Commander, three own-side values on Brawl).

`DistinctFrom`: Maelstrom Pulse, Echoing Ruin, Echoing Calm, Wake of Destruction, Detention
Sphere and Banishment carry `DistinctFrom` beside the same name, still read at the stated
half, unchanged: their rider reads 0.29 × 0.5 = 0.145 on Commander (0.25 before), Bile
Blight's and Homing Lightning's 0.29 (0.5 before). The ratio between the two kinds of rider is
the one G148 settled (both as built), so the ruling's words cover both: the same-name token
reads the token share and nothing else moves. Maelstrom Pulse's rider now reads 0.611 on
Commander, under its targeted half (0.790, Murder's), which becomes its number.

### The census (`~/mtg/tuner-work/cause-graph/impact/same-name-share/`: `census.py`, `census.txt`, `movers.txt`; the quick dump `quick-046420da/` against the baseline at main 61268443)

Whole bulk, 35,447 cards. Link facts differ on 0 cards; lanes on 0; card basics on 0; rows on
0 (no card enters or leaves a removal or wipe row on any board). Numbers move on 13 cards,
all on Commander but three `yours` values on Brawl; the limited board moves on 0 cards (every
number and row of every card equal). Removal numbers of opposing creatures, Commander:

| card | Commander theirs | Commander yours | Brawl |
| --- | --- | --- | --- |
| Echoing Truth | 2.133 → 1.237 | 1.184 → 0.865 | 0.735 (unchanged) |
| Homing Lightning | 1.656 → 0.961 | 0.919 → 0.780 | 0.651 (unchanged) |
| Bile Blight | 1.323 → 0.767 | 0.734 → 0.724 | 0.658 (unchanged) |
| Deputy of Detention | 1.109 → 0.825 | 0.615 → 0.357 | 0.802; yours 0.420 → 0.219 |
| Isle of Vesuva (a plane, legal nowhere) | 1.095 → 0.829 | — | 0.437 (unchanged) |
| Detention Sphere | 1.069 → 0.727 | — | 0.377 (unchanged) |
| Declaration in Stone | 1.067 → 0.791 | — | 0.735 (unchanged) |
| Legion's End | 1.067 → 0.791 | 0.592 → 0.343 | 0.735; yours 0.390 → 0.203 |
| Maelstrom Pulse | 1.054 → 0.790 | — | 0.729 (unchanged) |
| Sever the Bloodline | 1.035 → 0.770 | — | 0.698 (unchanged) |
| Banishment | 1.026 → 0.763 | — | 0.716 (unchanged) |
| Echoing Decay | 0.875 → 0.645 | — | 0.595 (unchanged) |
| Legions to Ashes | 0.790 (unchanged) | 0.339 → 0.197 | 0.729; yours 0.198 → 0.103 |
| Murder (beside) | 0.790 | — | 0.729 |
| Chandra's Outrage (beside) | 0.745 | — | 0.651 |

The events row on Commander moves with `theirs` (capped at 1.0 for Banishment, Deputy of
Detention, Detention Sphere and Maelstrom Pulse, whose events were above 1). The brief's other
expected cards do not move: Echoing Calm, Echoing Ruin and Wake of Destruction take no
creature (enchantments, artifacts, lands); Izzet Staticaster's number is its targeted half
(0.522; its rider 0.510 → 0.296); Dual Nature's same-name link (tokens with the same name)
is not its number. On Brawl every rider falls under its card's targeted half, so no `theirs`
number moves there. Need pages (the quick dump, recomputed for changed cards only): 279
Commander pages change in order (282 in values) and 34 Historic Brawl pages, by these cards'
values; no need on one side only. Scored precons holding a mover (`decks.txt`, 55 decks):
GraveyardOverdrive_M3C and SquirreledAway_BLC, each Maelstrom Pulse.

The events count, which the removal floor's guard reads, moves on 12 of the 13 cards with
their numbers, and 279 Commander and 34 Historic Brawl need pages change order: "no row
moves" does not mean nothing the tuner reads moves.

### The hand recomputation (`hand-recomputation.txt`, `hand_inputs.py`, `hand-inputs.txt`)

Commander, opposing creatures, the rider link: cast_by(mv) (E29's arrival row for an instant
or sorcery, measured on limited, modelled for Commander: stated) × 3 opponents × 1.64
creatures (E16, measured) × 0.29 named (the token share, carried) × the share killed (CR
704.5g, 704.5f; measured). Homing Lightning: 0.8416 × 4.92 × 0.29 × 0.80 = 0.960636, the code
0.960635904, range [0.93, 0.99]. Bile Blight: 0.86717 × 4.92 × 0.29 × 0.62 = 0.767112, the
code 0.767112457, range [0.74, 0.79]. The ranges rule out the half kept (1.656, 1.323), the
targeted half (0.745, 0.727) and the share applied twice (0.279, 0.222). Brawl: 0.76671 ×
1.36 × 0.26 × 0.85 = 0.2304 and 0.81306 × 1.36 × 0.26 × 0.79 = 0.2271, the code the same,
both under the targeted halves (0.651, 0.658), which stay the numbers.

### Proof

Tests (`tests/mtg-utils/test_links_same_name_share.py`, commit bf5ab42a, 046420da before the rebase; the earlier
`test_links_same_name_numbers.py`'s Commander ranges moved to the new hand values), through
`impact` and `card_link_impact` on testkit cards and the real boards: the share on Commander
and Brawl is the board's `token`, carried, unread, `narrowing_basis` `(None, "carried")`;
limited keeps the half (stated); the riders inside ranges around the hand values on Commander
and Brawl; each card's number the better link (Commander the rider, Brawl and limited the
targeted half); limited's riders unchanged; Murder unchanged. With the reading removed 10 of
25 tests fail; with it on every board (the singleton test dropped) the 3 limited tests fail
(`mutations.txt`). The quick comparison (`quick-verdict.txt`): numbers move on the census's
13 cards and no others (events and theirs 12, yours 6), link facts 0, loose or errored 0,
lanes 0, card basics 0, table scan 31 rows ok, the clean-card samples equal. The standing
checks (`standing-checks-046420da.txt`, written beside the script by design, a copy in the
slice's folder): PASS (a/b 40 PASS, c PASS). Ruff, format and `ty` clean; the whole mtg-utils
suite 16,160 passed, 973 skipped, and the whole deck-forge suite 3,023 passed, under an empty
HOME and cache (`pytest-mtg-utils.txt`, `pytest-deck-forge.txt`). A full dump and a scoring run are the coordinator's.

### What stays known wrong

- The real share is unmeasured: the creatures that share a name with the one aimed at. The
  token share stands in for it and is likely above it (tokens of different kinds have
  different names), though not strictly a bound: a copy that is no token and an any-number
  card are left out. (The owner's ruling calls it an upper bound.)
- Limited keeps the stated catch-all half (a 40-card deck may hold several copies of a card).
- `DistinctFrom` still reads the stated half beside the same name (Maelstrom Pulse's kind), as
  before: one reading of "other" for both kinds of rider is still open.
- Izzet Staticaster's {T} ability still counts once (its "a recovered reading" word).

### Odd offers (both readings; settled after the review by the coordinator's G150: the own side as built; `DistinctFrom` as built for now, its reading 1 beside the share a question for the owner in a later slice)

- **`DistinctFrom` beside the token share.** Reading one (as built): it keeps its stated half,
  the typed "other" riders reading half of Bile Blight's kind, as before (Maelstrom Pulse's
  rider 0.611, its number the targeted half 0.790). Reading two: on a singleton board the token
  share already stands for the other creatures with the name, so `DistinctFrom` reads 1 beside
  it: Maelstrom Pulse's rider 1.222 by the same arithmetic, over its targeted half, its number
  1.222 (Detention Sphere, Banishment and Echoing Ruin's kind alike).
- **The controller's own side.** Reading one (as built): `yours` reads the same token share
  (Deputy of Detention 0.357 on Commander). Reading two: a share of your own creatures alone;
  the board's figure pools every board (E16, E17: "each creature on any board"), so it
  already covers yours.

### The independent review, the scoring run and the merge

- The review (`~/mtg/tuner-work/cause-graph/drafts/review-same-name-share.md`, a fresh
  agent): MERGE AFTER TEXT FIXES (applied above; its readings are the coordinator's G150).
  Only the same-name token changes, and only where `singleton` is set (Commander and
  Brawl; limited False); every other token on every board still reads `other_narrowing`;
  the token shares are the boards' own measured fields; `reads` staying False is right
  for a carried figure; the mutation (the share on every board) fails the three limited
  tests.
- Its hand recomputations match the code: Homing Lightning 0.8416 x 3 x 1.64 x 0.29 x 0.80
  = 0.96064 (0.960636); Bile Blight 0.86717 x 4.92 x 0.29 x 0.62 = 0.76711 (0.767112);
  Maelstrom Pulse's rider, with its second half for `DistinctFrom`, 0.61124 (0.611241),
  so the card reads its targeted half, 0.7897.
- For the owner: Homing Lightning (0.961) and Echoing Truth (1.237) still read above
  Murder (0.790); Maelstrom Pulse reads as Murder does, and would read 1.222 with
  `DistinctFrom` read as 1 beside the share (a later question); no output reports the
  "carried" mark yet.
- Scoring run N190 against N186 (the 55 precons): 0 changed pairs (two precons hold
  Maelstrom Pulse).
- The coordinator's run on the frozen head c8f5e517: lint, format and types clean; the
  whole mtg-utils suite 16,177 passed and the whole deck-forge suite 3,023 passed, under
  an empty HOME and cache.
- The merge gate: the branch rebased onto main a0fddfd5; ONE full dump of the rebased
  head from main's checkout against main's baseline `7f7d4e8e…`
  (`~/mtg/tuner-work/cause-graph/impact/same-name-share/dump-c8f5e517/`,
  `verdict-mine-c8f5e517.txt`): numbers on 12 cards' opposing side and 6 cards' own
  side, the events count on 12; link values on 15 cards, none loose or errored; link
  facts, lanes and card basics none; need pages 279 on the Commander board and 34 on
  Historic Brawl's, by these cards' values.

