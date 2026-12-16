## Amendment, 2026-12-16: mana that had a use: rocks, mana creatures and lands put onto the battlefield

Slice M1 of `drafts/design-mana-that-had-a-use.md`. It gives the mana family its number
in the owner's unit, and leaves `mana_made` as it was beside it. Read by nothing the
tuner uses; not scored.

### The owner's decisions it builds

From the rulings digest, "THE OWNER'S THIRTEEN DECISIONS OF THE MORNING" and "THREE
MORE DECISIONS" (2026-12-16):

- 3: "THE MANA FAMILY'S UNIT IS MANA THAT HAD A USE. Rocks and ramp (`mana_made` counts
  mana MADE, two to three times what players spent) are to be scaled by a measured use
  share in a later slice (a measurement to plan); until then the two are never added."
- 13: "A BORROWED FIGURE IS UNSIZED WHEN KNOWN WRONG: a figure is used only for the kind
  of card it was measured on; a card outside it reads nothing (not covered) until its own
  condition is read or a deliberate stated reading is chosen."
- 14: "ON COMMANDER: OWN TIMING, CARRIED WORTH: how often something happens is read on
  Commander's own board; only the worth of each event is carried from limited."
- 17: "THE MANA USE SHARE IS MEASURED BY TURN AND AMOUNT: one measurement on limited: the
  share of mana beyond the land drops that was spent, by turn and by how much extra was
  available; rocks and ramp are then scaled by it; carried to Brawl and Commander,
  marked."

The glossary (`deck-forge/CONTEXT.md`): "Mana that had a use: the mana family's unit:
mana a player would have spent."

### The measurement, and its re-derivation

`~/mtg/tuner-work/cause-graph/impact/mana-use-share/report.txt`: `share_j(t, k)`, the
share of the user's own turns t with k mana beyond the land drops (1, 2, 3 or more) on
which at least the land drops' worth plus j was spent, over the turn and the opponent's
turn after. Population: 26 sets of limited's 17Lands replays, every strict game, with no
ritual, restricted or unsized source; play and draw pooled; cells under 2,000 turns
pooled with the adjacent turn. It was re-derived blind and reconciled exactly (the blind
0.423591, the run's 0.424933 before the out-rule fix, 0.424836 after;
`impact/rederive-mana-use-share/answer.txt`). The seam with the tapped-land price is
exact: use(4) = 0.612784 = 7,427,724 of 12,121,275.

### The file

`data/mana_use_share.json` (sha256 `575e6874…7063`, pinned by
`test_links_mana_use_share.py`). It is written by
`impact/mana-use-share/mana_inputs.py` from the run's own outputs, each named with its
sha256 (the design's six digests, checked; and `report.txt`'s). It holds:
- the share cells, verbatim from `mana_use.json`;
- the play and draw rows, the rituals' cells and the run's INFO (the within-deck
  increment, the out-of-table turns, the mana creatures that attacked: 0.184): none of
  them read.

Its five known answers pass:
1. `share_1(5, 1)` = 0.424836 (822,335 of 1,935,655);
2. every cell falls with j and lies in [0, 1];
3. the cells equal `share.csv`'s pooled rows (173 cells, 4.98e-07 at most);
4. `tapped_land_price.json`'s use(4) equals the run's seam;
5. turn 1 holds no cell at k of 2 or more.

It is loaded by `impact.mana_use_input()`.

### The number, and its record

`links/mana_use.py`: `mana_with_a_use(card, board, deck=None) -> ManaUsed`, with these
parts, never summed (a test pins the fields; none of them is a total):
- `yours`: the extra mana that had a use;
- `theirs`: 0, slice M4's;
- `tapped_entry`: the as-played price, negative, unchanged, its own part;
- `made`: `mana_made` less the tapped entry, INFO, in mana made;
- `status`: the worst input read;
- `left`: each link read at 0, with its word.

**When the mana comes** is `mana_made`'s own reading, called, never copied. A hook,
`mana_impact.UseShare`, is passed to `link_mana`, `_each_use` and `_lasting`. The
combination over abilities and faces is extracted from `mana_impact` as
`links_combined`. With no share, every path is the one it was.

**The formula, by kind:**
- **A rock, a mana creature or an Aura on a land** (a repeatable `mana` link): each use's
  net on its turn (`_each_use`'s own net: the amount, less what a use asks, less a land's
  own tap) at `sum over j = 1..min(m, 3) of share_j(t, k = m)`. A card alone is the extra
  (the design's own-value rule). A rock counts the turn it arrives; a mana creature the
  next (CR 302.6, as `mana_made` reads it).
- **A land put onto the battlefield** (Rampant Growth, Cultivate, Explosive Vegetation):
  the lands it nets past the lands the same use gives up, `kept`. It reads from the turn
  after it arrives, tapped or not, because the run counts out a land that arrived that
  turn. Each turn it stays (`survives_land`) is read at `share_j(t, k = kept)`. The mana
  a use asks (Burnished Hart's {3}) is taken off in full, and each turn of a use its
  controller chooses is floored at 0.
- **The count-once rule and the ceiling** are taken on mana that had a use. A land's
  other use of its tap (`_declined`) reads nothing here, so a land's plain tap borrows no
  share from its restricted or extra mana (Eldrazi Temple).
- **A land's own mana** that nets nothing past its land drop is the land drop, whatever
  restricts its spending (Cavern of Souls), and keeps that word.

**The edges, each said:**
- Turn 1 at k of 2 or more has no cell, so it reads turn 2's cell, which is itself pooled
  with turn 3. This is stated. It reaches 34 cards on limited, 7 on Commander, at most
  0.20 of a card's value (Sol Ring).
- Turns 11..20 are the run's INFO rows, read as measured.
- Past turn 20 would read turn 20's cell, stated; no board reaches past it (a test pins
  that).
- A counted amount's k is the nearest whole mana, stated (Priest of Titania).
- The fourth extra mana and beyond is unsized: "unmeasured: the fourth extra mana and
  beyond", noted while the link stays sized by its first three (Avatar Roku, Reshape the
  Earth).
- An untapped land put reads nothing on its arrival turn (the run counts out the lands
  that arrived that turn, so the table has no cell for it), and the record says so:
  "unmeasured: an untapped land's mana on the turn it arrives" (G196; Nature's Lore).
- An X or an open amount reads 0 with its word. This departs from the design, whose 2.10
  offered a stated net: no measured share fits an X, whose size the player picks to the
  mana they have, so a share measured on fixed amounts would be borrowed (G196). Three
  cards carry the word; one is played (Nissa, Who Shakes the World, 0.0006 of play
  weight, whose link is an open count): 0.122 / 0.246 (limited / Commander) if read.
- **Brawl and Commander** read their own arrival, reaches and stays, and the share is
  carried from limited, marked `carried`.
- The status is the worst input read: one cast weighted 1e-5 on turn 1 makes Gilded Lotus
  stated on limited, as the tapped-entry price marks a land stated by its turn 1.

**What reads 0, each with its slice's word** (`mana_use.link_word`; the owner's decision
13):

| link | word |
|---|---|
| a mana token | "a mana token: slice M2's" |
| a ritual or another one-shot (Lotus Petal) | "a ritual or other one-shot mana: slice M2's" |
| an extra land play or a land from the hand | "...: slice M3's" |
| a symmetric source | "a symmetric source: slice M4's" |
| restricted mana (Delighted Halfling's legendary-only mana) | "unsized: restricted mana: not in the table" |
| combat-only mana (firebending, CR 702.189a) | "unsized: combat-only mana: not ramp (the owner)" |
| opponent-turn mana | "unsized: made only on an opponent's turn: not in the table" |
| an X or open amount (the design's 2.10 offered a stated net; G196, above) | "an X or open amount: not in this slice" |
| a land's own extra (Ancient Tomb, Gaea's Cradle, Nykthos, Eldrazi Temple's {C}{C}) | "a land's own extra mana: slice M5's" |
| a card whose own text takes lands (bounce lands, Lotus Field) | "a land taken as it enters: its net is slice M5's" |
| a land swapped for a land (Crop Rotation, Knight of the Reliquary) | "a land given up for each land put: no extra land" |
| lands put for one turn (Will Riker) | "a land put for one turn: not in the table" |

A land's own plain mana keeps the land drop's word.

### Hand values beside `mana_made` (the public entry; tests within 0.5% of the designer's arithmetic)

| card | limited: had a use / made | Commander: had a use / made |
|---|---|---|
| Sol Ring | 2.834 / 8.504 (stated: turn 1) | 3.206 / 10.346 |
| Mind Stone | 1.110 / 3.779 | 1.316 / 4.842 |
| Arcane Signet | 1.110 / 3.779 | 1.316 / 4.842 |
| Llanowar Elves | 0.901 / 2.945 | 0.990 / 3.500 |
| Rampant Growth | 0.744 / 2.899 | 0.945 / 4.151 |
| Cultivate | 0.627 / 2.590 | 0.836 / 3.851 |

Every figure equals the design's section 6. Gilded Lotus is 2.323 and 3.518, also equal.
A test recomputes Sol Ring, Mind Stone and Gilded Lotus from `mana_impact.uses` and the
table's cells, to 1e-9.

### The census (`~/mtg/tuner-work/cause-graph/impact/mana-with-a-use-m1/census.csv`, `census_tables.txt`)

Every card with a mana link (3,420 in the baseline's coverage rows; 1,948 played):
- **Limited:** 2,009 make mana; 1,088 read mana that had a use; 921 read 0 here, each
  with a word or a real 0 (the asked mana, below).
- **Commander:** 2,011, 1,089 and 922.
- **The ratio** (had a use over made, where both are above 0):

  | board | 5% | 25% | median | 75% | 95% | weighted by play |
  |---|---|---|---|---|---|---|
  | limited | 0.161 | 0.260 | 0.287 | 0.310 | 0.360 | 0.281 |
  | Brawl | 0.159 | 0.255 | 0.283 | 0.304 | 0.360 | 0.271 |
  | Commander | 0.150 | 0.242 | 0.268 | 0.289 | 0.345 | 0.257 |

  That is "two to three times what players spent" read off the other way.
- **The largest on Commander:** Horizon Boughs 4.85 (made 16.11), Thran Dynamo 3.82,
  Gilded Lotus 3.52, Sol Ring and Mana Crypt 3.21.
- **The absurd list, for the owner:**
  - Ratios under 0.1: a land put by a use that asks mana (Burnished Hart 0.39 of 4.27,
    Wayfarer's Bauble 0.05 of 1.87, Krosan Verge, Myriad Landscape, Frontier Guide 0);
    Reshape the Earth (ten lands, of which three are read); Replicating Ring (its copies
    are tokens: slice M2's).
  - The back faces reached by transforming, counted once, read 0.46 to 0.49 of what
    they make (one turn's share).
  - The census's first run found seven Auras or grants on a land reading more mana that
    had a use than mana made. That was a copied net without the land's own tap, fixed by
    reading `_each_use`'s own net. None remain.
  - The first coverage run took 27 lands off "covered (the land drop)": a restricted
    land mana that nets nothing past the drop (Cavern of Souls). That is now the land
    drop, read first.

### The proof that `mana_made` did not move

- Every existing test of `mana_made` passes unchanged.
- A test reads `link_mana` with and without `share=None` on four cards.
- The quick comparison against main `122fef1c`'s baseline (the pool dump's `mana` column,
  every card and board), `quick-verdict.txt`:
  - "NUMBERS: 35447 cards, 850728 cells; cards moved per value: none";
  - LINK FACTS, LANES and both boards' NEED PAGES: 0 changed; the clean-card samples
    differ on 0 cards;
  - "UNVERIFIED (changed from the baseline: impact.py): QUICK READING: nothing the tuner
    reads moved, as far as a quick dump can see". The change to `impact.py` is the new
    loader only.

  The standing checks pass (`standing-checks-65e8788b.txt`: a/b PASS 40, c PASS).

### Tests and mutations

- `test_links_mana_use_share.py` (24 tests), `test_links_mana_use.py` (76), the coverage
  rows' (9) and the readout's.
- Seventeen mutations, each CAUGHT (`mutations.txt`):
  - only the first extra mana;
  - a narrower cell on turn 1;
  - the fallback not stated;
  - restricted mana read;
  - a land's restricted plain mana not the land drop;
  - a swap read as a land put;
  - a token read;
  - a land put counted the turn it arrives;
  - the asked mana not paid;
  - the tapped entry summed into `yours`;
  - no share on a land's later turns;
  - `_declined` borrowing the land's other tap;
  - the coverage value as mana made;
  - a counted k not stated;
  - the fourth mana not noted;
  - the readout dropping "had a use";
  - an Aura's land tap not taken off.

### BEFORE ANYTHING READS THIS NUMBER

1. **A card alone reads k = its own mana.** In a deck with many sources each further
   mana is used less: that is plan value's (the design's section 3, the deck's arrival
   order). The share is of extra mana as played by the decks that have it: "a deck built
   to use more mana spends more of it". For ten rocks, the own value over-reads the later
   ones.
2. **Brawl and Commander carry limited's share**, direction not known.
3. A mana creature that attacked keeps its mana in k, so its share reads LOW (0.184 of
   their turns), stated.
4. **Spending is a total** ("u_mana_spent includes mana spent on abilities; what it paid
   for is not seen").
5. **Tokens, rituals, extra land plays, restricted and symmetric sources, X amounts, a
   land's own extra and lands taken read 0** with their words until slices M2 to M5.
6. Never added to `mana_made` (the owner's decision 3).
7. **An untapped land put under-reads**: its arrival turn reads nothing, with its word.
   Nature's Lore reads 0.744 / 0.945 (limited / Commander); with its arrival turn read at
   `share_1` it would read 0.998 / 1.211, +34% on limited. The table has no cell for that
   turn, so reading it would borrow a figure (G196).

### What stays known wrong

- **The asked mana of a land put is taken in full.** The design's 2.2 formula names no
  cost, and the filter's net (2.1) is netted before the share. Readings offered (the
  owner's), on 21 played cards of 0.0081 play weight:
  - (a) in full, as built: Burnished Hart 0.395 limited, 0.785 Commander; Wayfarer's
    Bauble 0.048, 0.140;
  - (b) none (2.2 as written): 2.167, 2.817; 0.972, 1.242;
  - (c) at the seam use(t), stated: 0.893, 1.432; 0.198, 0.399.

  (`probe_asked.txt`.)
- A status is the worst input, however small its weight (Gilded Lotus, stated on
  limited by a 1e-5 cast on turn 1).
- A land put untapped reads nothing on its arrival turn (the run's definition), where
  `mana_made` counts it: BEFORE item 7, with its word.
- `ManaUsed.status` is one for the record. The readout gives the tapped entry its own
  status, and "had a use" the record's: on a card with both (Krosan Verge) the worse of
  the two.

### Coverage

The mana row's value is now the link's mana that had a use on the Brawl board
(`mana_use.link_used`, its inputs noted). A link the new unit leaves unsized reads 0 with
its word, even where `mana_made` sized it (the owner's rule).

`proof-kit coverage --summary --against` main `122fef1c`'s baseline, on the played pool
(`mana-with-a-use-m1/coverage-summary.txt`, `leavers.txt`):

| side | covered after | leave covered | play weight | enter covered |
|---|---|---|---|---|
| nonland | 33.8% of cards (3,769), 39.1% of play weight | 193 cards | 2.63% | 0 |
| lands | covered 1.2%, the land drop 63.8% of cards (82.4% of play weight) | 18 cards | 2.06% | 0 |

The nonland leavers are the unit's honest cost, each with its word:
- the heaviest twenty: Delighted Halfling (restricted), Dark Ritual (ritual), Exploration
  (an extra land play), Arboreal Grazer, Burgeoning, Smothering Tithe (a token), Jeska's
  Will, Spiteful Banditry, The Mightstone and Weakstone, Seething Song, Goldspan Dragon,
  Crop Rotation (a swap), Herd Heirloom, Warren Soultrader, Professional Face-Breaker,
  Pyretic Ritual, Prosperous Innkeeper, Old Gnawbone, Replicating Ring, Culling the Weak.
- The lands that leave are those whose own extra mana is slice M5's: Nykthos, Castle
  Garenbrig, Phyrexian Tower, Cabal Stronghold, Three Tree City, Eldrazi Temple and the
  Urza lands.

The readout (`deck-tune --values`) shows the mana family as three figures, never added:
- "had a use" in mana that had a use, with the worst input's status;
- "tapped entry" in mana that had a use, with its own status;
- "made" in mana made, INFO.
