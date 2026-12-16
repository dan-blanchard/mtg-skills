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
  the adjacent turn with more turns joins it (a tie: the earlier). For example: own turn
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
  opponent's choice, as `mana_made`). They are held from the turn they are made. A
  token made on an opponent's draw (CR 504.1; `ManaLink.rated_by`; Smothering Tithe) is
  held from your next own turn. The tokens of every use are ONE stock (`_Shares.held`,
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
  - one-shot mana a permanent or an ability adds (Lotus Petal, Goldspan Dragon's granted
    "Sacrifice: add two"): `ONE_SHOT`. The run's rituals are spells only;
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
   Read by the Treasure stock instead (`probe_offers.txt`), they would be: Malevolent
   Rumble 0.529 / 0.599 (limited / Commander), Glaring Fleshraker 0.606 / 0.674, Lotus
   Petal 0.531 / 0.681. A Spawn is a body as well as mana; the run counted neither.
6. **Cabal Ritual reads its plain arm only**, at its outcome chance (0.219 limited). Its
   threshold arm keeps its word. `mana_made` weighs both arms (1.877).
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
