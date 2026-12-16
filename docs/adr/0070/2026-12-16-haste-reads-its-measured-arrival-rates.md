## Amendment, 2026-12-16: haste reads its measured arrival rates

Body slice 4b: the arrival-turn attack (ADR-0070's amendment "haste, the arrival-turn
attack", with its fix round 1) reads the attack and blocked shares MEASURED on the turn
printed-haste creatures are cast, in place of E20's pooled 0.42 attack rate and the body
file's all-turn blocked rows (the first item of that amendment's "BEFORE ANYTHING READS
THIS NUMBER"). Read by nothing: no lane, existing number, need page or swap moves, and it
is not scored.

### The measurement

`~/mtg/tuner-work/cause-graph/impact/haste-arrival-attack/` (`report.txt`, `haste.csv`,
`haste_arrival.json`), planned (`drafts/plan-haste-arrival-attack.md`), checked before the
run by someone who did not write it (`drafts/check-plan-haste-arrival-attack.md`: three
changes, made), run; its two stopped known answers ruled by the check's author
(`drafts/check-stops-haste-arrival.md`: "able" is a copy in `in_play`'s creature list at
both ends, E20's rule, reproducing 0.42249 and 0.245; the bias test is
`bias_max = (1 - s) x max(|A_exact - L_non|, |A_exact - U_non|)`, pooled 0.0071), and its
figure re-derived blind and EQUAL (`impact/rederive-haste-arrival/answer.txt`: 0.850317 =
945,592 of 1,112,046 neither-small casts on own turns 1 to 3, MOM in).

What a row is: per copy CAST of a creature printing haste (no Dash or Blitz), on the
caster's own turn of the cast, both sides pooled, 26 sets of limited's 17Lands replays, by
the body's kind (the body file's seven) and the caster's own-turn band (1-3, 4-6, 7-9,
10+), on the EXACT population (no copy of the id on the caster's side at the end of the
row before, one copy cast that row; about 95% of casts). A: the share that attacked that
turn, cast after combat included. B: of the exact attackers that were their id's only
attacker, the share blocked, by any number of blockers. What it is NOT: what an attack hit
(a player, a planeswalker or a battle; MOM printed apart, A 0.562 against the other 25
sets' 0.691), the damage dealt (INFO only), a blocked trampler's excess, nor the worth of
haste on any body. The selection sentence the check's author wrote for the owner: "This is
how often creatures that print haste attack on the turn they are cast, and get through,
as the decks that run them played them, mostly fast aggressive decks; it is the value of
those cards' haste, not of haste on any creature."

In short: printed-haste creatures attack on the turn they are cast at 0.65 to 0.68
(ground) and 0.76 to 0.79 (fliers) pooled over the bands, 0.85 on turns 1 to 3 for a
small ground body, and are blocked about half as often as on their later turns (small
ground 0.120 against 0.213).

### The file: `data/haste_arrival.json`, a file of its own

Written by `impact/haste-arrival-attack/haste_inputs.py` from the run's own files, each
named with its sha256 (`haste.csv`, the run's `haste_arrival.json`, `report.txt`, the
re-derivation's `answer.txt`, the script itself); its digest pinned
(`test_links_haste_arrival_inputs.py`). A NEW file, not a section of `body_presence.json`:
that file's digest is pinned and its script (`body-slice-2/body_inputs.py`) writes only
the body measurements' outputs; a section added by another script would break the pin or
make that script no longer the file's whole author.

It holds: `arrival` (kind -> band -> A, B, their counts, the run's status for each, the
bias mark, and `read`: what the number reads and where it came from); `kind_pooled` and
`all_kinds` (by band), pooled from the cells' own counts; `later` and `first` (printed
haste on its later turns; non-haste creatures on their first able turn: INFO, read by
nothing); `bands` (each band's turns); the `known_answers`, each recomputed by the script
from `haste.csv` and asserted (the re-derived 0.850317; the pooled arrival A 0.6806 and B
0.1507 over 5,022,831 casts; the report's by-kind and by-band tables); `boards`
(measured on limited, carried to Brawl and Commander).

THE THIN RULE: a cell the run calls thin (its own rule: A under 2,000 exact casts, B under
500 single attackers) or bias-marked (none of the arrival cells is) reads its kind's row
pooled over the bands; were that pooled row thin too, the band's all-kinds row (none is).
Marked (`POOLED_MARK`). Three reads move: flying medium 1-3's A (1,911 casts: 0.983 own,
0.772 pooled), reach 1-3's A and B (7 casts: 0.701 and 0.202 pooled). The run's own inputs
block merged them with 4-6 instead (odd offer 1).

### The formula (`body_presence.arrival_attack`)

Per seen copy, in ONE OPPONENT'S LIFE POINTS, over the own turns t a copy is cast on:

`life = sum_t arrived(t) x A(kind, band of t) x (1 - B(kind, band of t)) x power x strikes`

| input | source | status |
|---|---|---|
| `arrived(t)` | `Board.arrival` (E29), limited's; Brawl and Commander carry limited's total | measured on limited |
| `A(kind, band)` | the file's `arrival` cell's `read` | MEASURED on limited (a thin cell its kind pooled, marked) |
| `B(kind, band)` | the same | MEASURED on limited; with printed MENACE the smaller of it and the body file's measured menace row (0.137): a rule, STATED |
| power | printed, less the -1/-1 counters it enters with | the card |
| strikes | 2 for printed double strike (see CR 702.4b: a creature with double strike assigns combat damage in both combat damage steps, its effect), else 1 | the rules |

`Board.attack_rate` is no longer read by this part; nothing else that reads it changes.
The record (`ArrivalAttack`) keeps each turn's `(t, arrived, A, B)` in `by_turn`, and
`attack_rate` and `blocked` as their means weighted by `arrived` (INFO). Its `status` is
`measured` on limited and `carried` on Brawl and Commander (each body's limited total, as
merged), `stated` for a menace body. What is measured: A and B, on the cast turn of
printed-haste creatures. What is not: that the damage reaches a player (the lists do not
say what an attack hit), and a blocked attack's damage (read as 0; a blocked trampler's
excess is not counted). The run's kinds do not split menace, so a menace body keeps the
merged rule's stated reading on B. Double strike, the bodies that only sacrifice
themselves, defender, power 0, entering tapped, infect and the unread bodies read as
merged, save the two exclusions below.

### The two known-wrong sacrificers, excluded by structure

`CreatureBody.sacrificed_when` (`creature_body.own_sacrifice_moments`): for each sacrifice
of itself the card's own text forces, when it comes: `enters` (a trigger on an event in
`reads.ENTERS_EVENTS`, the unit's or, for a keyword's own trigger with no unit of its own,
its delivery's: champion, CR 702.72a), `attack` (`deaths.needs_its_attack`: a trigger only
its own attack or block sets off), else `later`. A body that only sacrifices itself makes
its arrival-turn attack only where no such sacrifice comes as it enters or on its own
attack (`body_presence.attack_unread`). The census's whole list moves two cards:

- Changeling Berserker (champion: "When this creature enters, sacrifice it unless you exile
  another creature you control"): 0.957 merged (2.084 on the new rates) to UNREAD, "sacrifices
  itself as it enters unless a choice keeps it (champion): unread". Its body is kept when it
  champions; the design gives no reading for that choice, so the conservative one is built
  (odd offer 2).
- Liberty Prime, Recharged (a sacrifice on its own attack or block): 1.418 merged (2.975 on
  the new rates) to UNREAD, "sacrifices itself on its own attack: unread".

The other 27 sacrificers read `later` (end step, echo, cumulative upkeep) and keep their
attack; Putrefax stays unread by infect.

### The census (whole bulk, 35,447 game cards; `body-slice-4b/census-out/census.txt`)

673 bodies print haste: 639 `measured`, 18 `stated` (menace), 16 unread; 647 priced (615
legal). Life points per seen copy on limited (legal, priced): min 0.334, median 1.287, p95
2.527, max 3.815 (merged: median 0.709, max 2.007). The ratio after over before on the 615
legal cards priced both times: min 1.273, p5 1.476, MEDIAN 1.873, p95 2.099, max 2.195; by
kind, flying large 1.953, flying medium 1.984, flying small 1.918, neither large 1.992,
neither medium 1.620, neither small 1.804, reach 1.966, the menace bodies 1.45 to 1.68.
Brawl and Commander equal limited on every card.

The largest on limited: Krang, Utrom Warlord 3.815 (mana value 9, 9/9 flier); Territorial
Hellkite 3.517; Hellkite Overlord and Smaug the Impenetrable 3.391; Hunted Dragon 3.179;
Odric, Blood-Cursed 3.062 (named keywords, known wrong); Clackbridge Troll 2.975; Darigaaz
Reincarnated and Karrthus 2.967; Blistering Firecat 2.918; Gigantic Big Bear 2.873; Ball
Lightning, Groundbreaker and Lightning Skelemental 2.676. The smallest ratios are the
five-drop small bodies (Kiki-Jiki, Mirror Breaker, Ankle Shanker: 0.469 to 0.597, 1.273):
a five-drop is cast late, and a small ground body cast on turns 4 to 6 attacks at 0.562.

For the owner, the absurd-looking ones: every haste body roughly doubles, so the arrival
attack is now a larger share of a cheap hasty body's worth than before (Goblin Guide 1.093
life points beside a presence of 11.3 win-chance points: the units are not comparable
until the value layer prices a life point); Hunted Dragon and Clackbridge Troll still read
their kind's B though they hand the opponent blockers as they enter; Chaos Dragon reads
the flying large 1-3 cell (A 0.956 there) as a three-drop 4/4 flier.

### The hand values (`body-slice-4b/hand-values.txt`; every input read from the data files by a script that does not call the number; equal to the code to 1e-9 on every board)

| card | before (merged) | after | the sum |
|---|---|---|---|
| Goblin Guide (2/2, mana value 1) | 0.579208 | 1.092613 | turn 1: 0.31367 x 0.8503 x (1 - 0.0487) + … , x 2 |
| Stormbreath Dragon (4/4 flier, 5) | 1.058619 | 2.119012 | flying large cells, x 4 |
| Zurgo Helmsmasher (7/2, 5) | 1.240421 | 2.603355 | neither large cells, x 7 |
| Broadside Bombardiers (2/2 menace, 3) | 0.606763 | 0.933703 | its cell on turns 1-3 (0.049), the menace row from turn 4, x 2 |
| Ball Lightning (6/1 trample, 3) | 1.428748 | 2.676133 | neither medium cells, x 6 |
| Lightning Runner (2/2 double strike, 5) | 0.937656 | 1.193283 | neither small cells, x 2 x 2 |

### The proof

- `ruff check`, `ruff format --check`, `ty check`: clean.
- The mtg-utils suite under an empty HOME and cache: 17,062 passed, 973 skipped and 1 failed, `test_an_interrupt_keeps_the_lock_and_starts_nothing[SIGINT]`, a kit-lock test untouched here that fails whenever the suite is launched as a shell background job (which ignores SIGINT: the same test launched with `&` alone fails, in the foreground its four cases pass); the deck-forge suite 3,023
  passed (`body-slice-4b/suite-*.log`).
- Tests: the file's pin, its known answers (the re-derived cell, the pooled row), a turn's
  band, every read cell own or kind pooled (`test_links_haste_arrival_inputs.py`); the
  hand values, the turn-by-turn product never `Board.attack_rate`, menace's smaller B,
  a flier with menace, the carried boards, a thin band, Ball Lightning, the two exclusions
  and their facts (`test_links_body_haste.py`); the coverage rows of Goblin Guide (carried),
  Broadside Bombardiers (stated) and the two exclusions (`test_proof_kit_coverage.py`).
  Seventeen mutations, each failing its test (`body-slice-4b/mutations.txt`): every turn
  read as one band, every kind as one, A dropped, `Board.attack_rate` for A, B dropped, a
  thin cell read as its own, menace ignored, menace always its row, a menace body measured,
  a carried board kept measured, the arrival not weighed by reach, the pooled mark lost,
  each exclusion priced, each moment of the fact dropped, the coverage word lost.
- The quick comparison against the baseline `835ac389…` (main `cfb40dba`;
  `body-slice-4b/quick-verdict.txt`): nothing the tuner reads moved (numbers, card basics,
  link facts, lanes, need pages on both boards: 0 changed; table scan 31 rows ok).
- The standing checks on `6fb254df`: PASS (a/b 40 PASS, c PASS;
  `body-slice-4b/standing-checks-6fb254df.txt`).

### BEFORE ANYTHING READS THIS NUMBER

- The UNIT: one opponent's life points per seen copy, never win-chance points; a reader
  prices a life point first (the value layer, with `life_scale` on Brawl and Commander).
- Later turns' attacks are already in the kind's rent: only the arrival turn is priced.
- The selection: "This is how often creatures that print haste attack on the turn they are
  cast, and get through, as the decks that run them played them, mostly fast aggressive
  decks; it is the value of those cards' haste, not of haste on any creature." A slow deck
  running a haste body would attack with it less.
- What is stated: that an unblocked attack's damage reaches a player (the lists do not say
  what an attack hit: a planeswalker or a battle may have taken it; MOM apart, its A
  0.562); a blocked attack as 0 (trample's excess); a menace body's B (the smaller of two
  rows); the starting-life scale. What is carried: the whole attack on Brawl and Commander,
  where three opponents and their blockers are another table.
- The exact population: the attack rate is read on the casts whose copy can be told apart
  (about 95%); the rest could move it by at most the printed amount, about one point
  pooled.
- The odd offers below.

### What stays known wrong

- The exclusion reads the sacrificing link's trigger unit: an own attack trigger that
  creates a delayed end-of-combat sacrifice would be excluded though its damage comes first
  (none among haste bodies today).
- The builder's `body-slice-4b/hand-values.txt` marks Two-Headed Hellkite "DIFF": its
  script's error, not the number's (the reviewer's hand value 2.102369 equals the code).
- A keyword the card only names reads as printed: Odric, Blood-Cursed reads haste, double
  strike and menace it does not print (3.062).
- A body that leaves at the end step reads its attack and a full presence (Viashino
  Sandsprinter, Lightning Shrieker, Archwing Dragon).
- Ichorid comes back from the graveyard rather than being cast, yet reads a cast arrival.
- Power that grows as it attacks (Rubblebelt Rioters) and attack triggers are not read.
- A forced attack ("attacks each combat if able": Zurgo Helmsmasher, Chaos Dragon) reads
  its kind's A; a forced attack is near 1.
- Hunted Dragon and Clackbridge Troll give the opponent blockers as they enter, read on
  their kind's measured B.
- A flash haste creature (Deathleaper, Samut) is often cast in an opponent's turn, where
  its haste does nothing: counted at its arrival as if cast in its own (the measured A is
  of own-turn casts).
- Arrival-turn lifelink and combat-damage triggers are unread here; haste's other effect,
  {T} abilities on the arrival turn, is read by the other numbers through
  `impact.sick_wait`.
- The inputs file's `blocked` status string in `body_presence.json` still says "held for
  slice 6" (only menace reads it now).
- Dash and granted haste are the grants family's (the run's dash / blitz and granted rows
  are INFO); Commander damage is unread.

### Odd offers (both readings; nothing decided)

1. A THIN CELL: its kind's row pooled over the bands (as built, the coordinator's rule for
   the slice: Mantis Rider 1.879), or the run's own merge with the 4-6 band (its inputs
   block: flying medium 1-3's A 0.841, Mantis Rider 1.932; reach 1-3 A 0.761, B 0.125).
2. CHAMPION (Changeling Berserker): unread (as built), or its ordinary attack at the one
   condition value (`Board.conditional`, 0.70: 2.084 x 0.70 = 1.459), the champion choice
   read as a condition.
3. A SACRIFICE ON ITS OWN ATTACK (Liberty Prime, Recharged: "sacrifice it unless you pay"
   on its attack or block): unread (as built), or its attack priced, the sacrifice coming
   after the damage on the turn it arrives (2.975), or at the one condition value (2.083).
   The attack trigger resolves before combat damage (CR 508.1m) and its energy ability
   needs {T}, so a priced attack (2.975) is wrong by the rules on its arrival turn.
4. MENACE: the smaller of its kind's arrival B and the body file's all-turn menace row (as
   built, stated: Broadside Bombardiers 0.934), or its kind's arrival B alone, measured
   (0.886: its cell 0.179 on turns 4 to 6 against the row's 0.137), or the kind's arrival
   B times menace's all-turn ratio to its kind (0.137 / 0.235: Broadside Bombardiers 0.949).

### Coverage

The registry's classes do not change (the haste keyword was already covered): against
main's baseline `835ac389…` (`cfb40dba`), 0 cards change class; 34.2% of played nonland
cards (3,807) and 40.0% of play weight covered, as before. What moves is the input: a haste
row's input is now its attack's own status (`measured` on limited, `carried` on the Brawl
board the query reads, `stated` for a menace body), where it was stated. Covered nonland
cards by their worst input: stated 2,470 (23.0% of play weight) to 2,444 (22.8%), carried
59 to 66, unknown 1,273 to 1,292 (another family's input now the worst): 26 cards leave the
stated share, the others keeping a stated input elsewhere (a keyword's cautious-end band,
the body's stated tail). Changeling Berserker's and Liberty Prime's Haste rows are Z with
their word; their bodies were unread, so no card changes class. (A full `--noneeds` dump of
`6fb254df` by this kit, its `SRCHASH` `9046c3cf…` the source's own; `coverage-rows` a
no-op; `body-slice-4b/coverage.txt`, the baseline alone `coverage-baseline-cfb40dba.txt`;
the dump deleted.)

### Merged (2026-12-16)

- The independent review (`drafts/review-body-slice-4b.md`), by a reviewer who did not write
  the slice: MERGE AFTER TEXT FIXES with no code change, the wording applied. Six hand
  values from the file equal the code's on every board (Goblin Guide 1.092613; Stormbreath
  Dragon 2.119012; Zurgo Helmsmasher 2.603355; Broadside Bombardiers 0.933703; Ball
  Lightning 2.676133; Lightning Runner 1.193283); the inputs script re-run writes the
  committed file byte for byte.
- The measurement behind the file (`impact/haste-arrival-attack/`): planned, its plan
  independently checked, run (two known answers that stopped it were ruled by the check's
  author), and its figure re-derived blind and equal (0.850317 = 945,592 of 1,112,046).
- The merge gate on `97af2672` (on main `8774b7af`): the whole pool compared with main's
  baseline: no number, link fact, link value, lane or need page moved on any of 35,447
  cards (no scoring run); the source stamp equal; CI's checks passed.
- Coverage (`proof-kit coverage --summary --against` main's baseline, the rows made with
  this slice's own kit): no card changes class (40.0% of played nonland weight covered by a
  number); of it, on a stated input 2,470 to 2,444 cards, carried 59 to 66.
- Nothing reads `arrival_attack`.

