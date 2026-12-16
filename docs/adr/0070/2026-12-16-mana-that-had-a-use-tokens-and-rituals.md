## Amendment, 2026-12-16: mana that had a use: tokens and rituals

Slice M2 of `drafts/design-mana-that-had-a-use.md` (sections 2.4 and 2.5), after
"mana that had a use: rocks, mana creatures and lands put onto the battlefield" (M1).
`mana_use.mana_with_a_use` now also sizes MANA TOKENS and RITUALS, which read 0 with
"slice M2's" word before. `mana_made` is unchanged on every card. Read by nothing the
tuner uses; not scored.

### The owner's decisions it builds

From the rulings digest ("THE OWNER'S THIRTEEN DECISIONS OF THE MORNING" 3, 13, 14, 17;
"THE OWNER'S DECISIONS OF 2026-12-16, MIDDAY" 19 to 25):

- 21: "Rituals read their MEASURED share, pooled over adjacent turns to 2,000 turns,
  marked 'measured, pooled over turns', not the plan's fallback of 1."
- 24: "Mana an ability ASKS for counts against its gain only as far as that mana would
  have had a use" (M1's seam reading, reused for a token maker's asked mana).
- 13 (no borrowed figure), 14 (own timing, carried worth), 3 (never added to
  `mana_made`). Decision 20 (restricted mana) and 25 (the 1% status rule) are later
  slices: not built here.

### The inputs (`data/mana_use_share.json`, key `tokens_and_rituals`)

Added by a saved script, `~/mtg/tuner-work/cause-graph/impact/mana-with-a-use-m2/
mana_m2_inputs.py`, from the use-share run's own files (`rituals.csv`, `info.csv`,
`mana_use.json`, each named with its sha256). Every key M1 wrote is kept byte for byte:
the script reads M1's keys back and checks their digest (575e6874...), and
`data-diff.txt` shows the diff adds lines only. The file's pin is re-pinned
(77305762...). Its four known answers pass.

- **The rituals' pooled share.** `rituals.csv`'s k = 0 rows: a turn with a ritual (a
  one-shot mana link a spell delivers, cast as an instant or sorcery on the turn or the
  next row) and no other extra mana, and the share of them on which the whole net was
  spent. 3,447 such turns over own turns 1 to 18 (the run held 5,344 ritual turns out of
  the table). The pooling is the run's own thin rule (`tables.py`'s `merged`) applied to
  these counts until 2,000 turns: a turn's cell, and while the window holds under 2,000,
  the adjacent turn with more turns joins it (a tie: the earlier). The run's `merged` joins
  one neighbour once and marks a cell still thin; this slice repeats the join to 2,000 turns
  (decision 21). The share is pooled over the rituals' nets as well: 3,318 of the 3,447 turns
  are net 2 (2,844 of them SOS); net 1 reads 0.862 (58 turns), net 3 0.647 (34). A ritual of
  net 3 or more (Culling the Weak, Jeska's Will) reads a share measured almost wholly on
  net 2, stated. (The fix round, G202: a ritual now reads that share by its first two net
  mana only; the file carries the turns by net, `rituals.nets`, and `read_to_net`.) For
  example: own turn
  4: 0.9426 (2,214 turns, turns 4 to 7); turn 8: 0.9326 (2,583, 4 to 8); turn 10: 0.9053
  (2,354, 5 to 10). Past turn 20: turn 20's, stated.
- **The tokens.** No new figure. The design's 2.4 reads the share table already in the
  file. The block records the run's population line ("a Treasure is a token named
  Treasure (any id); Gold by name; a Powerstone restricted; a Treasure made and spent
  within one turn is not seen"), its 4,058,181 Treasure or Gold turns, and the stated
  rules.

### The number

- **A ritual** (`mana_use.is_ritual`: a non-repeatable `mana` link a spell delivers, no
  condition, no X) reads its net (what it adds less its own cost, `ManaLink.net`) on each
  turn it is cast. The timing is `mana_made`'s own (`uses`: the board's cast share). The
  net is multiplied by that turn's pooled share. Its status is measured on limited and
  carried to Brawl and Commander. A counted amount (Jeska's Will) is stated. The figure
  carries the mark "measured, pooled over turns" (`mana_use.POOLED`). A net below nothing
  keeps its sign, as `mana_made` keeps it: a spell's own cost is no use its controller
  chooses.
- **A token that spends itself** (a Treasure, Gold, an Etherium Cell, a Lotus:
  `mana_impact.holds_itself`). The tokens each use makes come from the delivery machinery
  `mana_made` reads (`uses`' profile, through a new hook, `mana_impact.HeldShare`, in
  `_route_reads`), each route at its chance (`Board.conditional` for Smothering Tithe's
  opponent's choice, as `mana_made`): the opponents' 'do not pay' is the board's one
  condition value, 0.7 on every board (the owner's ruling 'one value for every condition:
  another player's choice'), stated. They are held from the turn they are made. A
  token made on an opponent's draw (CR 504.1; `ManaLink.rated_by`; Smothering Tithe) is
  held from your next own turn. The tokens of every use are ONE stock (since the fix
  round, one stock a cast with a use's chance on the tokens put in: G199; `_Shares.held`,
  the design's "the stock is carried turn to turn"). On each own turn the expected held
  mana H spends `sum over j = 1..min(H, 3) of share_j(t, k = min(H, 3))`. A fractional H
  is read between the two whole rows. Past three held, the rest is held unspent that
  turn and noted ("the fourth extra mana and beyond"). What is left carries into the next
  turn in the games that reach it (`Board.reaches`).

  Less: the mana a use asks (an activation's mana, a land's tap) at the seam's forced
  share on the turn it is paid (decision 24, stated, as a land put's). A spell's own
  cost (Big Score's 4) is the curve's, as in `mana_made`. A use its controller chooses
  whose own tokens are worth less than it asks is declined: nothing.

  Status stated: the stock, and the hazard's independence of a held token's turns.
  The mark is "stated: mana tokens held as one stock" (`mana_use.HELD`).
- **A token that stays** (a Meteorite, a Replicated Ring, a mana creature token) reads
  as a source of mana (2.1). Each turn it is there (`_lasting`, its own stay, through
  `mana_impact._token_stay`, shared with `mana_made`), its mana is read at that turn's
  share, less what the use asks as above.
- **Unsized, read 0, each with its word** (`mana_use.link_word`):
  - a restricted token (a Powerstone): `RESTRICTED`, decision 20's slice;
  - a creature token sacrificed for mana (an Eldrazi Spawn or Scion): `CREATURE_TOKEN`.
    The run counts a Treasure or Gold token as extra mana, never such a body;
  - a Lander: `LANDER`, a land put, no slice's yet;
  - a mana token whose use gives lands up (Treasure Vault): `TOKEN_LANDS`;
  - a ritual under a condition (Cabal Ritual's threshold arm): `RITUAL_CONDITION`;
  - one-shot mana a permanent or an ability adds (Goldspan Dragon's granted "Sacrifice:
    add two"): `ONE_SHOT`. The run's rituals are spells only, and the run counted a
    Treasure, never a nontoken permanent that sacrifices itself for mana (Lotus Petal,
    whose ability is a Treasure's own, is read by the stock since the fix round, G200);
  - symmetric (Kibo's Bananas) and X tokens keep M1's words.

### Hand values beside `mana_made` (`hand_m2.txt`; tests within 0.5%)

`hand_m2.py` computes apart from `mana_use`. It reads the inputs straight from the data
file, with its own stock and pooled-share arithmetic; only the timing (`uses`) comes from
the repo. Every figure equals the entry to four places. Each cell is had a use / made.

| card | limited | Commander |
|---|---|---|
| Dark Ritual | 1.461 / 1.562 | 1.605 / 1.721 |
| Seething Song | 1.424 / 1.526 | 1.596 / 1.714 |
| Big Score | 0.904 / 1.476 | 1.087 / 1.683 |
| Smothering Tithe | 0.752 / 1.563 | 3.117 / 7.156 |
| Curse of Opulence (Gold) | 0.843 / 1.262 | 1.136 / 1.792 |
| Treasure Map | 0.959 / 1.162 | 1.066 / 1.228 |

Thran Spider's Powerstone reads 0 with its restricted word: `mana_made` 2.294 / 3.137.

### The census (`census.py`, `census.txt`: the coverage rows of this slice's `--noneeds` dump against the baseline's, main 3e3c2242)

- M1's sized mana links: 1,745 sized in the baseline; **0 differ** in this slice.
- Newly sized: 396 links stated (the Treasure and Gold stocks), 2.870% of played nonland
  weight (Ragavan, Black Market Connections, Tireless Provisioner, Fable of the
  Mirror-Breaker, Big Score, Smothering Tithe the heaviest); 34 links carried (the
  rituals and the staying tokens on the Brawl board), 0.617% (Dark Ritual, Seething
  Song, Roxanne, Pyretic Ritual, Replicating Ring, Irencrag Feat).
- Still unsized, with their words, in the played nonland pool: one-shot mana a permanent
  adds 53 cards (0.516%); a creature token sacrificed for mana 31 (0.122%); a Lander 17
  (0.073%); a ritual under a condition 3 (0.017%); a mana token that gives lands up 1
  (0.008%). No link carries a "slice M2's" word.
- `mana_made`: the quick comparison against the baseline (`quick-verdict.txt`): "cards
  moved per value: none", the `mana` cell included.

### Tests and mutations

`test_links_mana_use.py` holds the M2 tests:
- the hand values: six cards, two boards, each within 0.5%, with `mana_made` beside them;
- the marks and statuses;
- a ritual equals its net times its turns' pooled shares from the file;
- Smothering Tithe's Treasures are held from the next own turn;
- the stock spends by the wider rows;
- what stays unsized keeps its word.

`test_value_readout.py` checks the readout's marks. `test_proof_kit_coverage.py` checks
that the row sizes a ritual and a Treasure link, with their inputs noted.
`test_links_mana_use_share.py` checks the pooled cells and the re-pin. Seething Song and
Malevolent Rumble were added to the snapshot.

`mutations.txt` lists ten mutations, each caught:
- a ritual's share read as 1;
- no opponent-turn shift;
- tokens each alone at k = 1 (no stock);
- a creature token sized;
- a restricted token sized;
- a ritual under a condition read;
- a token's asked mana not paid;
- one-shot mana of a permanent read;
- the pooled mark dropped;
- the stock not stated.

### The proof (`~/mtg/tuner-work/cause-graph/impact/mana-with-a-use-m2/`)

- ruff, format and `uvx ty check src/` clean.
- The whole mtg-utils suite under an empty HOME and cache: 17,523 passed, 973 skipped,
  1 failed (`test_proof_kit.py::test_an_interrupt_keeps_the_lock_and_starts_nothing[2]`,
  a process-interrupt timing test; passed alone, `suite-mtg-utils-rerun.txt`).
- The deck-forge suite: 3,023 passed.
- The quick comparison against the baseline `59d96f30` (main `3e3c2242`): "QUICK
  READING: nothing the tuner reads moved, as far as a quick dump can see". Cards moved
  per value: none.
- The standing checks: PASS (a/b 40 PASS, c PASS).

### BEFORE ANYTHING READS THIS NUMBER

1. **The stock is the EXPECTED held count**, averaged over the games, those where the
   card is not yet cast included (the design's "the expected held count H(t)", read as
   written). Big Score's two Treasures then mostly read the k = 1 row, since the cast
   is spread over turns. Read instead as each use's own stock (linear over uses), Big
   Score would be 0.954 / 1.139 (limited / Commander) against 0.904 / 1.087 as built.
   Smothering Tithe would be 0.717 / 3.407 against 0.752 / 3.117. Both readings are in
   `hand_m2.txt`.
   Under the stated hazard model the expectation is per game, E[f(h)], not f(E[h]): for a
   maker used once that is each use's own stock (Big Score 0.954 / 1.139); for a repeated
   maker, each cast's stock (Smothering Tithe, roughly 0.77 / 2.75); neither builder
   reading is that for Tithe. And a use's chance multiplies the stock's output, not the
   tokens put into it: right for a per-game condition, not for a per-use choice. Tithe
   with its 0.7 inside the stock reads 0.734 / 3.483.
   **Fixed in the fix round (G199):** each cast's stock, a use's chance on the tokens put
   in (below).
2. **The ritual share is all-or-nothing.** It is the share of turns on which the whole
   net was spent. A ritual's net times it never credits a part spent. Pooling to 2,000
   turns spans four to sixteen turns: turn 1 reads turns 1 to 6, turns 4 to 7 read 4 to
   7, and turns 16 to 20 read windows from turn 5 (0.886 to 0.889).
3. A Treasure made and spent within one turn is not seen by the run. A held token's
   turns are independent in the hazard. Both are stated.
4. **Only an opponent's DRAW is placed on their turn.** Smothering Tithe is held from
   the next own turn. Every other maker is held from the own turn its use is counted
   under, an attack trigger on another player's turn included (Curse of Opulence on
   Commander, stated).
5. **A creature token sacrificed for mana and one-shot mana of a permanent read 0.**
   (The fix round, G200: a permanent with a Treasure's own ability, Lotus Petal, is now
   read by the stock; the rest stay 0.)
   Read by the Treasure stock instead (`probe_offers.txt`), they would be: Malevolent
   Rumble 0.529 / 0.599 (limited / Commander), Glaring Fleshraker 0.606 / 0.674, Lotus
   Petal 0.531 / 0.681. A Spawn is a body as well as mana; the run counted neither.
6. **Cabal Ritual reads its plain arm only**, at its outcome chance (0.219 limited). Its
   threshold arm keeps its word. `mana_made` weighs both arms (1.877).
   Cabal Ritual reads its plain arm only, at its outcome chance 0.3 (0.219 limited), though
   every cast adds at least its {B}{B}{B}. **Fixed in the fix round (G201):** the plain
   arm on every cast (0.732 limited).
7. Brawl and Commander carry limited's shares (M1's item 2). Never added to `mana_made`
   (the owner's decision 3).

### Coverage

`proof-kit coverage` with this slice's kit on its own `--noneeds` dump, `--against`
the baseline (`coverage-summary.txt`, `coverage-full.txt`, `entering.txt`): played
nonland covered **39.1% -> 40.4%** of play weight (cards 3,771 -> 3,862, +91); lands
unchanged (0.9%). 114 nonland cards changed class (71 partly -> covered, 20 unread ->
covered, 23 unread -> partly); **none left covered**. The twenty heaviest entering
covered: Dark Ritual, Smothering Tithe, Jeska's Will, Spiteful Banditry, Seething Song,
Warren Soultrader, Professional Face-Breaker, Pyretic Ritual, Prosperous Innkeeper, Old
Gnawbone, Replicating Ring, Culling the Weak, Smaug the Magnificent, Ancient Copper
Dragon, Gleaming Splendor, Academy Manufactor, Stable Wormhole, Generous Plunderer,
Magda, the Hoardmaster, Pitiless Plunderer.

### The fix round (G199 to G202; the review `drafts/review-mana-with-a-use-m2.md`)

The review's verdict was MERGE AFTER TEXT FIXES; the coordinator decided its four
readings (`drafts/rulings-digest.md` G199 to G202). Files:
`~/mtg/tuner-work/cause-graph/impact/mana-with-a-use-m2/fix-round/`.

- **G199, the stock per cast, a use's chance inside.** `mana_impact._held_by_cast`
  reads each cast turn of the card (`Board.arrival`) as one stock holding every use of
  that cast, on a board pinned to the cast (`_CastOn`, `_cast_on`: the copy out on that
  turn in every game that reaches it; a use waiting for more mana than the card's on the
  later of that turn and the first it can be paid, Dan's decision of 2026-11-29), weighted
  by the share of games that cast it then: the mean of the stock's spending, not the
  spending of the mean stock. A use's chance (the one condition value, an outcome's
  chance) scales the tokens PUT IN (`_held_tokens`' `chance`); a second copy's chance stays
  outside. One more change in the same reading, the model's own arithmetic: a token made
  on an opponent's turn is held only in the games that reach your next turn, as the
  carried stock is (the build added it to the next turn's stock unthinned, so the games
  that ended held it). Smothering Tithe per cast with the chance inside reads 0.768 /
  3.204; with that thinning, 0.613 / 3.147. The reviewer's rough 2.75 took Big Score's
  cast turns (an instant or sorcery's arrival row) and a Tithe that never leaves; with
  the Tithe's own row and stay my hand (`hand_fix.py`: the per-cast uses from the rate
  per copy out, `impact._still_out`, not through `_CastOn`) equals the code to four places.
  A maker of one token a use moves not at all: below one held token the spending is
  linear.
- **G200, Lotus Petal's kind.** `mana_impact.spent_as_a_treasure` reads the link's
  structure (activated, {T} and the permanent spending itself, one mana, no mana asked,
  nothing qualifying it, a noncreature front face) and `holds_itself` takes it: Lotus Petal
  0.531 / 0.681, stated, marked `HELD`. A creature that spends itself for mana (Goldhound,
  Simian Spirit Guide) keeps `ONE_SHOT`. The link facts cannot tell a sacrifice from an
  exile of the permanent itself: in the whole bulk one such card (Ether, "{T}, Exile this
  artifact: Add {U}", not played) reads the same; its mana is the same one-shot. The 53
  played cards that read `ONE_SHOT` (`item2_table.txt`):

| kind | cards | play weight | e.g. |
|---|---|---|---|
| on a face reached by transforming | 16 | 0.273% | Invasion of Zendikar // Awakened Skyclave, Aclazotz, Deepest Betrayal // Temple of the Dead, Tamiyo, Inquisitive Student // Tamiyo, Seasoned Scholar |
| a trigger or a delayed trigger | 16 | 0.105% | Outcaster Trailblazer, The Legend of Roku // Avatar Roku, Pyre Rhymer // Molten Tide |
| a filter: mana asked, net 0 or less | 7 | 0.032% | Chromatic Star, Chromatic Sphere, Omni-Cheese Pizza |
| a creature that spends itself (a body too) | 4 | 0.019% | Reckless Barbarian, Goldhound, Grinning Ignus |
| more than one mana (or counted) | 3 | 0.016% | Glittering Stockpile, Basalt Monolith, Lotus Bloom |
| an ability granted to another object | 2 | 0.066% | Goldspan Dragon, Alchemist's Talent |
| a Treasure's own ability: SIZED by the stock | 2 | 0.002% | Courier's Briefcase, Buried Treasure |
| other: a {T} one-shot that does not spend itself | 2 | 0.001% | Cryptolith Fragment // Aurora of Emrakul, Mox Tantalite |
| mana asked, more made | 1 | 0.002% | Loot, the Pathfinder |

- **G201, an "instead"'s plain arm on every cast.** Where mana that had a use combines a
  card's links (`mana_use._plain_in_full`, in `mana_with_a_use` and `link_used`), the plain
  arm of an "instead" whose upgrade arm is left unsized with its word reads with its arm's
  chance off (G57's "a card never reads below what it does with no condition met"). Cabal
  Ritual 0.219 -> 0.732 limited; the threshold's +2 keeps `RITUAL_CONDITION`. Over the
  whole pool this moves one link (Cabal Ritual's).
- **G202, a ritual's third net mana and beyond.** The inputs file carries the k = 0
  ritual turns by net (`rituals.nets`: 1: 58, 2: 3,318, 3: 34, 4: 37) and `read_to_net`
  (2, the net with the most turns), written by `fix-round/mana_m2_nets.py` from the run's
  26 per-set ritual tables (each sha256 in the file; M2's keys kept byte for byte; the
  file's digest re-pinned, `e17c7787...`). `_RitualShares` reads a ritual's net only to
  `read_to_net`; the rest is unmeasured, `RITUAL_BEYOND` ("unmeasured: a ritual's third
  net mana and beyond"), the link still read and covered (M1's `FOURTH` form). Culling the
  Weak 2.191 -> 1.461 limited. Played rituals by net (`item4_table.txt`):

| net | played rituals | play weight | with a part unsized (3rd net mana on) | e.g. |
|---|---|---|---|---|
| -1 | 1 | 0.007% | 0 | Rapturous Moment |
| -2 | 1 | 0.001% | 0 | Traitorous Greed |
| -3 | 1 | 0.004% | 0 | Sorceress's Schemes |
| 0 | 2 | 0.004% | 0 | Manamorphose, Apex of Power |
| 1 | 2 | 0.039% | 0 | Pyretic Ritual, Konstrari Charm |
| 2 | 3 | 0.397% | 0 | Dark Ritual, Seething Song, Blazing Firesinger // Seething Song |
| 3 | 2 | 0.057% | 2 | Irencrag Feat, Culling the Weak |
| counted | 8 | 0.100% | 1 | Jeska's Will, Culling Ritual, Summitfest Closing Ceremony |

- **The readout test** pins made's unit and its INFO word on the ritual and Treasure rows.

Hand values (`hand_fix.py`, mine, equal to the code to four places; tests within 0.5%),
mana that had a use, M2 build -> fix round (`before_after.txt`):

| card | limited: M2 build -> round | Commander: M2 build -> round | mana_made (unmoved) |
|---|---|---|---|
| Big Score | 0.9040 -> 0.9541 | 1.0868 -> 1.1388 | 1.4761 / 1.6832 |
| Smothering Tithe | 0.7515 -> 0.6133 | 3.1171 -> 3.1473 | 1.5633 / 7.1558 |
| Curse of Opulence | 0.8430 -> 0.8427 | 1.1361 -> 1.1354 | 1.2624 / 1.7920 |
| Treasure Map // Treasure Cove | 0.9590 -> 0.9962 | 1.0656 -> 1.1007 | 1.1619 / 1.2282 |
| Lotus Petal | 0.0000 -> 0.5305 | 0.0000 -> 0.6814 | 0.7955 / 0.8905 |
| Cabal Ritual | 0.2195 -> 0.7315 | 0.2427 -> 0.8089 | 1.8774 / 2.0812 |
| Culling the Weak | 2.1913 -> 1.4609 | 2.4081 -> 1.6054 | 2.3424 / 2.5815 |
| Dark Ritual | 1.4609 -> 1.4609 | 1.6054 -> 1.6054 | 1.5616 / 1.7210 |

**The census** (`census.txt`, `moves.txt`): M1's 1,745 sized mana links, 0 differ
(this round's `--noneeds` dump against the baseline's). Links moved by this round (per-link
value on the coverage board, the M2 build `83a4163b` against the round, each card put to
its item by its facts):

| item | links moved | cards | e.g. |
|---|---|---|---|
| 1 token stock per cast | 114 | 110 | Smothering Tithe, Pirate's Pillage, Rapacious Dragon, Black Market Connections |
| 2 a Treasure's own ability | 12 | 12 | Mimic, Dire Mimic, Ether, Archaeological Dig |
| 3 plain arm on every cast | 1 | 1 | Cabal Ritual |
| 4 a ritual past net 2 | 3 | 3 | Jeska's Will, Irencrag Feat, Culling the Weak |
link value before -> after (0 = unsized or 0): {('sized', 'sized'): 118, ('0', 'sized'): 12}
mana_made moved on 0 cards []

**The quick comparison** against `59d96f30` (`quick-verdict.txt`): "NUMBERS: 35447 cards,
850728 cells; cards moved per value: none"; "LINK FACTS: cards differing 0"; "QUICK
READING: nothing the tuner reads moved, as far as a quick dump can see". The
`ONE_SHOT` comment's wording (the review's J5) was set after it, a comment only.

**Coverage** (`coverage-summary.txt`, this round's kit on its own `--noneeds` dump,
`--against` the baseline): played nonland covered 40.4% of play weight, 3,864 cards
(the build: 3,862; + Courier's Briefcase and Buried Treasure); against the baseline 116
nonland cards changed class, covered +93 (1.30%), -0; lands unchanged.

**Tests and mutations** (`mutations.txt`; unmutated 285 passed): G199 the stock of every
cast as one (6 failed, the hand values), a use's chance on the stock's output (5, the
chance test and the hand values), an opponent's-turn token held in games that end (2);
G200 a creature that spends itself sized (3), no Treasure-structure permanent (3); G201
the plain arm at its arm's chance (2); G202 a ritual's whole net at the share (2); the
readout's INFO word dropped (4). Goldhound and Culling the Weak were added to the
snapshot.

### Merged (2026-12-16)

- The owner's decision 21 is built: a ritual reads its MEASURED share pooled over adjacent
  turns to 2,000 turns (0.94 at own turn 4, 0.91 at turn 10), not 1.
- The independent review (`drafts/review-mana-with-a-use-m2.md`), by a reviewer who did not
  write the slice: all 20 pooled cells re-derived and equal; five hand values equal the
  code's to four places; MERGE AFTER TEXT FIXES with four readings, decided by the
  coordinator (G199 the stock per cast with a use's chance on the tokens put in; G200 a
  permanent with a Treasure's own ability sized by the same stock; G201 a ritual's plain arm
  on every cast; G202 a ritual's third net mana and beyond unsized), built by a third agent
  and verified by the reviewer: MERGE (Big Score 0.954 / 1.139 on limited / Commander;
  Smothering Tithe 0.613 / 3.147; Lotus Petal 0.531 / 0.681; Cabal Ritual 0.732 / 0.809;
  Culling the Weak 1.461 / 1.605).
- The merge gate on `1af991687` (on main `f565b7bbf`): the whole pool compared with main's
  baseline: no number the tuner reads, link fact, lane or need page moved on any of 35,447
  cards (no scoring run); the source stamp equal; CI's checks passed.
- Coverage (`proof-kit coverage --summary --against` main's baseline, the rows made with
  this slice's own kit): played nonland by a number 40.7% -> 42.0% of play weight (91 cards
  enter, 1.30%: Dark Ritual, Smothering Tithe, Jeska's Will, Seething Song, Pyretic Ritual;
  none leave); the covered cards' stated input 25.3% -> 26.2%, carried 5.9% -> 6.4%.
- `mana_made` is unchanged on every card; none of slice M1's 1,745 sized links moved.
- Nothing reads `mana_with_a_use` but the coverage row and the readout.

