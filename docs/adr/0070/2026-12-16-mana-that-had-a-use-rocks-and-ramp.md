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

The glossary (`deck-forge/GLOSSARY.md`): "Mana that had a use: the mana family's unit:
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
  a use asks (Burnished Hart's {3}) counts against the gain only as far as it would have
  had a use (the owner's decision 24): each asked mana at the seam's forced share on the
  turn it is paid (`mana_impact.tapped_price_on(turn, "use")`, the read the tapped-land
  price makes), stated; each turn of a use its controller chooses is floored at 0. A
  source's asked mana is netted before its share, so a filter (Prophetic Prism, one in,
  one out) stays 0.
- **The count-once rule and the ceiling** are taken on mana that had a use. A land's
  other use of its tap (`_declined`) reads nothing here, so a land's plain tap borrows no
  share from its restricted or extra mana (Eldrazi Temple).
- **A land's own mana** that nets nothing past its land drop is the land drop, whatever
  restricts its spending (Cavern of Souls), and keeps that word.

**The edges, each said:**
- Turn 1 at k of 2 or more has no cell, so it reads turn 2's cell, which is itself pooled
  with turn 3. This is stated. It reaches 34 cards on limited, 7 on Commander, at most
  0.20 of a card's value (Heritage Druid, 0.149 of 0.730; Sol Ring 0.096 of 2.834).
- Turns 11..20 are the run's INFO rows, read as measured.
- Past turn 20 would read turn 20's cell, stated; no board reaches past it (a test pins
  that).
- A counted amount's k is the nearest whole mana, stated (Priest of Titania).
- The fourth extra mana and beyond is unsized: "unmeasured: the fourth extra mana and
  beyond", noted while the link stays sized by its first three (Reshape the Earth).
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
| combat-only mana: firebending (CR 702.189a), and mana a trigger of the combat phase adds that nothing keeps past it (CR 106.4, 506.1; G197, below) | "unsized: combat-only mana: not ramp (the owner)" |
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
   ones, and it under-reads a lone first source: at t=6, k=1's share_1 is 0.365, against
   k=3+'s 0.625 (the design's section 3).
2. **Brawl and Commander carry limited's share.** One part's direction is known: the
   run's window is one opponent turn, and Commander gives three to spend in at instant
   speed, so it reads low (stated).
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

- **The asked mana of a land put** was taken in full; the owner chose (c), at the seam
  use(t), stated (decision 24; the fix round, below). The readings, on 21 played cards of
  0.0081 play weight (`probe_asked.txt`):
  - (a) in full: Burnished Hart 0.395 limited, 0.785 Commander; Wayfarer's Bauble 0.048,
    0.140;
  - (b) none (2.2 as written): 2.167, 2.817; 0.972, 1.242;
  - (c) at the seam use(t), stated, as built now: 0.893, 1.432; 0.198, 0.399.
- An X or open amount reads 0 where the design's 2.10 offered a stated net: 3 cards
  (Nissa, Who Shakes the World: 0.122 / 0.246 if read).
- A status is the worst input, however small its weight (Gilded Lotus, stated on
  limited by a 1e-5 cast on turn 1). The owner's decision 25 (the worst input among
  those carrying at least 1% of the value) is its own slice, across every family.
- A land put untapped reads nothing on its arrival turn (the run's definition), where
  `mana_made` counts it: BEFORE item 7, with its word.
- `ManaUsed.status` is one for the record. The readout gives the tapped entry its own
  status, and "had a use" the record's: on a card with both (Krosan Verge) the worse of
  the two.

### Coverage

The mana row's value is now the link's mana that had a use on the Brawl board
(`mana_use.link_used`, its inputs noted). A link the new unit leaves unsized reads 0 with
its word, even where `mana_made` sized it (the owner's rule). The owner decided (19) that
the row switches now and the headline drops until the later mana slices size what this
one leaves: the old number is in mana made, the wrong unit, and no stated reading of the
new one. Restricted mana (decision 20: the unrestricted share times the share of your
casts the restriction allows, stated, counted apart) and rituals (decision 21: their
measured share, pooled over adjacent turns to 2,000 turns) are the NEXT slices; this
slice builds neither.

`proof-kit coverage --summary --against` main `122fef1c`'s baseline, on the played pool,
after the fix round (`mana-with-a-use-m1/fix-round/coverage-summary.txt`; the first
run's `coverage-summary.txt`, `leavers.txt`):

| side | covered after | leave covered | play weight | enter covered |
|---|---|---|---|---|
| nonland | 33.8% of cards (3,771), 39.1% of play weight | 191 cards | 2.63% | 0 |
| lands | covered 1.2%, the land drop 63.8% of cards (82.4% of play weight) | 18 cards | 2.06% | 0 |

The first run's 193 nonland leavers held two cards that were sized and read 0 because the
asked mana was charged in full: Greater Tanuki and Altanak, the Thrice-Called. At the
seam's share (decision 24) they read above 0 on the Brawl board (3.2e-6 and 0.0012) and
stay covered, by a number near 0.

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

### The fix round (the independent review, `drafts/review-mana-with-a-use-m1.md`)

- **G197, the review's fault.** Mana an attack trigger adds was read at the table's share:
  phase types its length "step" (and leaves "Until end of combat, you don't lose this
  mana" untyped), so the `lasts == "combat"` test fired only on firebending. The length is
  now read where it is read, by the trigger that delivers the mana (`mana._lasts`, over the
  shared `reads.trigger_fires_in_combat`: an attack, CR 508.3a; an attacker unblocked, a
  block, being blocked; an exert; combat damage dealt or received): it empties in the
  combat phase (CR 106.4, 506.1), so the link lasts "combat" and reads 0 with the combat
  word, unless a static of the card's own keeps unspent mana (`StepEndUnspentMana`:
  Fangorn, Tree Shepherd). A parked add keeps "step": when it is added is its clause's
  (Conduit of Storms, Pygmy Hippo: "at the beginning of your next main phase").
  Of every trigger-fired mana link of the 3,420 cards (`fix-round/trig_census.py`), four
  move, none played: Avatar Roku, Firebender (0.640 / 0.929 to 0), Fire Lord Ozai (0.135 /
  0.220 to 0), Tesak, Judith's Hellhound (0.185 / 0.220 to 0), and Radha, Heir to Keld,
  whose attack trigger takes the word while its figure stays its {T}: Add {G}'s (the
  combination keeps the larger). The other attack triggers already last the turn
  (Grand Warlord Radha, Savage Ventmaw, Brazen Collector) or carry another word.
- **The asked mana (decision 24)**: above, in the formula. Burnished Hart 0.893 / 1.432;
  the census's 25 cards move up (16 played, 0.0019 of play weight), the largest Burnished
  Hart, Skyserpent Seeker (0.008 / 0.131 to 0.292 / 0.742), Krosan Verge and Myriad
  Landscape (0 / 0.157 to 0.482 / 0.757), Diligent Farmhand (0.085 / 0.181 to 0.297 /
  0.481). Greater Tanuki reads 2.7e-5 / 1.5e-4 and Altanak, the Thrice-Called 0.008 /
  0.009: one land's gain past the turn a channel or a graveyard return is used is about
  its asked mana at the seam's share on every turn, so the floor keeps them near 0.
- **G196**: X stays 0 with its word; an untapped land put's arrival turn reads nothing
  with its word (49 cards carry it); both above.
- **`mana_made` is unmoved** on all 3,420 cards and three boards (`fix-round/census_moves.txt`),
  and the quick comparison against main `122fef1c`'s baseline reads "NUMBERS: 35447 cards,
  850728 cells; cards moved per value: none", LINK FACTS 4 (the four `lasts` above), LANES
  and both boards' NEED PAGES 0 changed, "QUICK READING: nothing the tuner reads moved, as
  far as a quick dump can see" (`fix-round/quick-verdict.txt`).
- **The census** (`fix-round/census_moves.py`, the first builder's `census.py` at the
  slice, after item 1 and at the round's head): item 1 moves 3 cards to unsized (9
  card-boards, none played; Radha's figure stays), item 2 moves 25 up (70 card-boards, 16
  played, 0.0019 of play weight), item 3 moves no number and puts the arrival word on 49
  cards.
- **Coverage after the round**: 191 nonland leavers (2.63% of play weight) and 18 lands
  (2.06%) against main's baseline, none entering (`fix-round/coverage-summary.txt`).
- **Tests and mutations** (`fix-round/mutations.txt`, twelve, each CAUGHT): no combat read;
  a retaining static ignored; attacks not a combat event; the unit's trigger not passed;
  the fourth mana not noted (now on Reshape the Earth); the asked mana in full, none, at
  the as-played price, not stated; a source's asked mana not netted (Prophetic Prism); no
  arrival word; the arrival word on tapped puts.

### Merged (2026-12-16)

- The owner's decisions built or recorded here: the mana family's unit is mana that had a
  use (3), measured by turn and amount (17); the coverage row switches now and the headline
  drops (19); mana an ability asks for counts against its gain only as far as it would have
  had a use (24). Decided, for the next slices: restricted mana stated at the share times
  the kind's cast share (20); rituals at their measured pooled share (21); a bounce land's
  second mana only on missed land drops (22); a status ignores inputs under 1% of the value
  (25, its own slice).
- The independent review (`drafts/review-mana-with-a-use-m1.md`), by a reviewer who did not
  write the slice: six hand values equal the code's to three places (Sol Ring 2.834 / 3.206
  on limited / Commander against 8.504 / 10.346 made); NOT YET for mana a combat trigger
  adds (now combat-only, by the trigger's own mode: the coordinator's G197), fixed with the
  asked-mana decision by a third agent and verified by the reviewer: MERGE (Burnished Hart
  0.893 / 1.432, the reviewer's hand value equal; a filter's net 0).
- The merge gate on `3a13f901` (on main `ab7d2a24`): the whole pool compared with main's
  baseline: no number the tuner reads, no lane and no need page moved; the mana link facts
  on 4 cards (the combat links); the source stamp equal; CI's checks passed.
- Coverage (`proof-kit coverage --summary --against` main's baseline, the rows made with
  this slice's own kit): played nonland by a number 41.8% -> 39.1% of play weight (191
  cards leave, 2.63%: none enter): rituals, restricted mana, Treasure and other tokens,
  extra land plays (Delighted Halfling, Dark Ritual, Exploration, Smothering Tithe), each
  unsized with its slice's word until slices M2 to M5; lands 84.4% -> 82.4% on the land-drop
  line (18 leave, 2.06%: Nykthos, Phyrexian Tower, Cabal Stronghold). The mana rows now
  record how their inputs stand: covered cards with an unrecorded input 16.7% -> 9.5% of
  play weight, carried 0.9% -> 5.9%.
- `mana_made` is unchanged on every card and stays beside the new number, never added.
- Nothing reads `mana_with_a_use` but the coverage row and the readout.

