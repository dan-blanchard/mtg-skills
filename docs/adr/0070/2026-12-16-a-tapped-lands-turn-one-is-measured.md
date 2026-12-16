## Amendment, 2026-12-16: a tapped land's turn one is measured

The follow-up to "a tapped land is priced as played, and a shock land pays its life". It
builds the owner's decision 23 of 2026-12-16: on own turn 1, the as-played price of a land
that enters tapped reads the MEASURED share in place of the forced ceiling `use(1)`. One
decision, one slice: the file and the number; nothing the tuner reads moves (nothing reads
`mana_made`'s tapped entry or `mana_with_a_use`).

**The measurement** (the rulings digest, "THE TURN-1 TAPPED-LAND MEASUREMENT: RE-DERIVED
AND EQUAL"; plan `drafts/plan-turn1-tapped-land.md`, its check
`drafts/check-plan-turn1-tapped-land.md`; run `impact/turn1-tapped-land/`, blind
re-derivation `impact/rederive-turn1-tapped-land/answer.txt`). Of turn-1 tapped land
drops, the share that cost a mana with a use: the player held a one-drop the land could
have paid for, and players holding that kind of hand with an untapped land spent the mana.
For a land that always enters tapped (K1) **0.118565** with the plan's thin-cell pooling,
the number the file reads (0.118171378 = 345,851.58 / 2,926,695 without it: re-derived
equal to nine places by a second agent, the known answer in the file), against the forced
`use(1)` 0.241617 it replaces. Eight conditional kinds, each on its own hand mix (each
clears 2,000 drops with hands; none reads the pooled mix): `sub_any` 0.0936, `other_ge`
0.0974, `reveal` 0.2153, `basic_any` 0.0741, `leg_cre` 0.2290, `mount_vehicle` 0.1301,
`equip` 0.0699, `life_le` 0.1521.

**Measured, carried, stated.**
- The hand mix is MEASURED: the hands players held when they played a tapped land on turn 1.
- The spend rate is CARRIED: it comes from basic (untapped) drops in the same set, seat and
  hand stratum, a different population applied to the tapped drops (the file's own
  definition of carried). Each turn-1 cell is `status: carried`, its parts `hand_mix:
  measured`, `rate: carried`. So a price whose turn 1 reads a measured cell is CARRIED on
  limited too (not measured, not stated), and carried on Brawl and Commander as before.
- STATED as before: `use(1)` itself, the forced ceiling; a kind's turn 1 where the file has
  no cell would read it (none today); the kinds with no turn-1 tapped drop (the fast lands
  `other_le`, the creature lands `if_other_ge`) do not weigh turn 1 at all; a shock land's
  turn-1 life reads `use(t)` (the plan: it can enter untapped, so it is played on any land
  drop and pays on the drops whose mana had a use, the forced share).

**As built.**
- The file (`data/tapped_land_price.json`, sha256 `465e935f…d53f`, re-pinned) is written by
  `impact/tapped-turn1-measured/tapped_land_inputs.py`, which runs the saved script of
  `impact/tapped-land-price/` unchanged (imported; neither hashed folder touched) and adds:
  `price.as_played_turn1` (K1: pooled, play, draw, drops, status, parts, mark); each of the
  eight kinds' `conditional_as_played.<kind>.by_turn."1"` `a` (with `mark` "turn 1:
  hand-weighted", `status`, `parts`, `hand_drops`); `known_answers.as_played_turn1_K1`;
  six provenance shas (the run's `turn1.json`, `turn1.csv`, `report.txt`,
  `land_colours.parquet`, the re-derivation's `answer.txt`, the old script); and
  `as_played_turn1_note`. Every other key and value is byte for byte the old file's: the
  script removes what it adds, puts the eight old turn-1 cells back and asserts the old
  text returns (the line diff: 19 lines out, 96 in, all of them the new keys, the eight
  cells and three trailing commas). The old texts that say "turn 1 reads use(1)"
  (`reads.as_played`, `conditional_as_played_note`) stay byte for byte, superseded by the
  new note.
- `mana_impact.tapped_price_on(1, "as_played")` reads `price.as_played_turn1.pooled`; a
  conditional kind's turn 1 reads its cell's `a` (`_turn_one_price`, `use(1)` where `a` is
  null). `tapped_price_on(turn, "use")`, the forced seam the asked-mana price and a shock
  land's life read, is unchanged: a test reads it against the file's `use` table on every
  turn, a mutation that lets it read the turn-1 cell fails that test and the shock land's
  life, and the census below finds no nonland card and no land's mana beyond its tapped
  entry moved.
- `tapped_entry_status`, as played: the worse of the price's status and its own turn 1's
  where it weighs turn 1 (`_turn_one_status`, which replaces `_reads_turn_one`: the cell's
  own status where it reads a measured cell, stated where it would read `use(1)`). The
  registry's note in `links/families.py`, `docs/proof-kit.md` and the pinned readout and
  coverage rows follow (Azorius Guildgate's and Glacial Fortress's input: carried).

**The numbers** (mana that had a use a game, the same on every board: the as-played price
reads no board; hand values from the file, `impact/tapped-turn1-measured/hand-values.txt`):

| card (kind) | before | after |
|---|---|---|
| Azorius Guildgate (always tapped) | -0.339692 | -0.292460 |
| Glacial Fortress (check land) | -0.077616 | -0.047626 |
| Port Town (reveal land) | -0.193847 | -0.187331 |
| Deserted Beach (slow land) | -0.074775 | -0.032587 |
| Spirebluff Canal (fast land) | -0.138541 | -0.138541, to the last digit |
| Hallowed Fountain's life (limited, life points) | -1.017229 | unchanged (reads `use(t)`) |

**The census** (`impact/tapped-turn1-measured/census.txt`, `census_values.py` on main
`2dcbb452` and on the branch, every card of the bulk's `by_name`, 35,447): 578 lands moved,
every one by its tapped entry only; no nonland card moved (`mana_made`, `mana_with_a_use`
and the tapped-entry statuses equal on all three boards).

| kind | lands moved | mean move (every board) | status before -> after (limited; Brawl) |
|---|---|---|---|
| always tapped | 490 | +0.047232 | stated -> carried; stated -> carried |
| `sub_any` | 25 | +0.029989 | the same |
| `reveal` | 21 | +0.006516 | the same |
| `other_ge` | 15 | +0.042188 | the same |
| `life_le` | 10 | +0.036997 | the same |
| `leg_cre` | 6 | +0.005067 | the same |
| `basic_any` | 5 | +0.014728 | the same |
| `mount_vehicle` | 5 | +0.038843 | the same |
| `equip` | 1 | +0.055733 | the same |

Unmoved, their statuses too: the fast lands (11), the creature lands (5), the lands that
pay to enter untapped (28, the shock lands among them), and the kinds with no as-played row (unsized with their word) or no price.

**Proofs** (`impact/tapped-turn1-measured/`). Ruff, format and `ty` clean. The whole
mtg-utils suite 17,532 passed, 973 skipped; deck-forge 3,023 passed (an empty HOME and
cache). Tests (`test_links_tapped_turn_one.py`): the four lands above through `mana_made`
inside two-sided ranges around the hand values on all three boards, each also outside its
old value's range where it moved; the fast land equal to the file's formula digit for
digit; the forced seam against the file's `use` table on every turn; the shock land's life;
the statuses. Six mutations, each caught (`mutations.txt`: K1's turn 1 back to `use(1)`, a
kind's turn 1 back to `use(1)`, the forced seam reading the turn-1 cell, a kind's first
turn read as turn 1, the turn-1 status always stated, the status ignoring turn 1). The
quick comparison against main `2dcbb452`'s baseline: "QUICK READING: nothing the tuner
reads moved, as far as a quick dump can see" (`mana` moved on 578 cards, the census's;
link facts, lanes and need pages unmoved). The standing checks PASS (a/b 40, c).
Coverage (`coverage-summary.txt`: this slice's own full `--noneeds` dump, `proof-kit
coverage --summary --against` main's baseline): no card changed class, nonland or land
(nonland 34.6% of cards, 40.7% of play weight covered by a number; lands 82.4% of play
weight on the land-drop line); only the tapped entries' input statuses move, stated to
carried.

**BEFORE ANYTHING READS THIS NUMBER.**
- 97.8% of K1's turn-1 tapped drops had another land in hand that would have entered
  untapped: the figure prices tapped lands as players timed them, on turns their one-drops
  could wait, a choice, not a deck forced to lead with one. It says nothing about a hand
  with no other land, and a deck with many tapped lands drifts toward the forced price (a
  per-deck reading for plan value, later).
- The rate is an upper reading in the main (borrowed from basic drops with the same kind of
  hand), with one counter-direction sized beside in the run's report (a land of two or more
  colours pays for more one-drops).
- The two-strata reading (0.154 for K1: hands split only by whether they held a one-drop) is
  the alternative, printed beside in the run's output and in the file's note, never read.
- Limited's figure on every board: on Brawl and Commander it is carried twice over (its
  spend rate from basic drops, then the whole figure from limited's 25 sets, STX having no
  hands), direction not known.
- The weights are the first run's: a kind's turn-1 weight `r_k(1)` and its tapped share
  still come from `conditional_played.csv`; only its turn-1 `a` is the new run's (the
  `reveal` lands: 16,451 turn-1 tapped drops there, 5,550 with hands here; the first run's
  turn-1 `reveal` cells read an empty hand on the play: the backlog).

### Merged (2026-12-16)

- The owner's decision 23 ("measure it now") is built. The measurement: planned
  (`drafts/plan-turn1-tapped-land.md`), checked before it ran and ruled at each stop by the
  check's author (`drafts/check-plan-turn1-tapped-land.md`), run, and re-derived blind: the
  run and the re-derivation equal to nine places (0.118171378 = 345,851.58 / 2,926,695
  without thin-cell pooling) after two rulings on which bottomed copies count as held; the
  file reads the plan's pooled value 0.118565, the unpooled figure beside it as the known
  answer. Two new traps in the data's TRAPS.md.
- The independent review (`drafts/review-tapped-turn1-measured.md`), by a reviewer who did
  not write the slice: MERGE AFTER ONE TEXT FIX, applied. The saved script reproduces the
  file byte for byte; the old file comes back byte for byte with the new keys removed; four
  hand values equal the code's to six places (Azorius Guildgate -0.292460 from -0.339692);
  five mutations fail named tests; the forced seam unmoved (Burnished Hart 0.893339 on main
  and on the branch).
- The merge gate on `cc77877da` (on main `2dcbb452`): the whole pool compared with main's
  baseline: `mana_made` moved on 578 cards, all lands with a tapped entry; no link fact, lane
  or need page moved (no scoring run: nothing reads it); the source stamp equal; CI's checks
  passed.
- Coverage (`proof-kit coverage --summary --against` main's baseline, the rows made with
  this slice's own kit): no card changes class (40.7% of played nonland weight by a number;
  lands 82.4% on the land-drop line). The tapped entry's price is CARRIED where it was
  stated; a land's covered status is unchanged (its worst input elsewhere).
- Nothing reads the tapped entry but the coverage row and the readout.

