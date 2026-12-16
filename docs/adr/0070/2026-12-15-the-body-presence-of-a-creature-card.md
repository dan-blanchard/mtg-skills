## Amendment, 2026-12-15: the body presence of a creature card

The first piece of the creature-body value (the design
`~/mtg/tuner-work/cause-graph/drafts/design-body-slices.md`, slice 1): a pinned
data file of measured inputs, and the number `presence(card, board, side)` for a
printed creature card by its KIND of body (size band; flying; reach). Read by
nothing: no lane, existing number, need page or swap moves, and it is not scored.

### The owner's decisions it builds on

- The model (2026-12-15 13:53, by picker): "Rent per turn on the battlefield": a
  body collects each turn it is out, sized so an average body collects exactly the
  rate over its stay; "Measure presence by kind of body"; "Association, not
  measured": body values carry "association, deck and pilot held"; "Carry limited's
  tables, scale opposing life" (Commander).
- The four decisions (2026-12-15 21:17): (1) haste is "the arrival-turn attack",
  never the measured haste rate; (2) where the three routes disagree, "The cautious
  end, marked stated": the smallest in magnitude of B, A, A' when they share a sign,
  else 0; (3) a printed lifelinker's own value is its measured keyword figure alone;
  (4) "Build gross now, net it out later": a kind's rate holds its creatures'
  average other text, built gross and marked.

### The unit

Points of a percent of the chance of winning, per seen copy: the sum over own turns
t = 1..20 of the kind's rent `rho_k(t)` times `w(t)`, the copy's chance of being on
the battlefield at the end of own turn t. The measured table `r_k(t)` is a STOCK
(what one more creature of kind k at the end of own turn t goes with, its future
included), so the rent is solved from it with the kind's stay `s_k(u | t)`:

    r_k(t) = sum over u >= t of rho_k(u) * s_k(u | t)
    rho_k(12) = r_k(12) / sum_{u=12..20} s_k(u | 12);  rho_k(u) = rho_k(12), u > 12 (STATED)
    rho_k(t) = r_k(t) - sum over u > t of rho_k(u) * s_k(u | t)

`w(t)` is `impact.turn_weights(printed_value(card), board, "creature")`: the
board's arrival (`Board.arrival`) and the creature stay (on limited
`Board.stay_by_copy` by cast turn and mana value, else the board's creature
curve), each times the share of games that reach t. The game's length is counted
ONCE, in `w`: the rent is solved with `s` alone, never with the stay's hazard, and
`w` is never multiplied by `s` again (the stay file's README).

### The file and its provenance

`mtg-utils/src/mtg_utils/data/body_presence.json`, written by
`~/mtg/tuner-work/cause-graph/impact/body-slice-1/body_inputs.py`, digest
`614474207ac6e51b05ce94028ce4cff9f750c0bf0108d7f6264ed1c59e20667a` pinned by
`test_links_body_presence_inputs.py`; loaded by `impact.body_presence_input()`.
Its sources, each named with its sha256 in `meta.sources`: the follow-up's
`lin2.json` (route B `fe`, route A' `lpm`, model L), `logit.L.json` (route A and
its states), `kw.json` (the 24-set row merges, the band floors, the keywords'
cells and kind mixes), `kw-table.csv`, `kw-rows.csv`, `kw-interactions.csv` and
`report.txt` (section 9's blocked shares, printed only there); the stay run's
`stay-inputs.json` and `stay-summary.csv`; the first cut's `kinds.json` (the band
edges), `dims.parquet` with the follow-up's 24 `idlevel.SET.parquet` (the largest
printed size measured), `fliers-vs-blockers.csv` and `report.txt`.

- `kinds`: side -> kind (7) -> own turn 1..12 -> `{r, r_B, se, A, A1, states_A,
  pooled_by, label, status, merged_with}`: model L's kind rate "with none of the
  keywords" (design section 1, double count 2: never S's kind plus L's keyword),
  route B, the two rows of an own turn pooled by route A's states. 162 cells held,
  6 thin (flying large yours 1-3, theirs 1-3), none not offered. One cell, theirs
  flying large at turn 1, has no A state in either row; it is pooled by the rows'
  own states, the first report's rule for that case (its section 6), and marked.
- `stay`: `s(u | t)`, u = t..20, from M-S; flying large at turn 1 (no entries of
  its own) takes its merged group's s (`meta.stay_from_group`); 20 null cells (u
  >= 18 of early t) add 0 (`meta.null_stay_cells`, stated).
- `rent` and `identity`: rho per side, kind and turn 1..12 and the identity's
  residual (worst 1.8e-15 points).
- `keywords` and `keyword_rent` (held for slice 2, read by nothing): the nine
  offered keywords by side and turn, 142 held, 72 stated (the cautious end), 2
  not identified; each keyword's kind mix and typical kind; its rent through every
  kind's stay. Haste is in the file and marked NOT READ (decision 1).
- `blocked` (slice 6), `info` (the menace and flier interactions, NOT READ),
  `not_offered` (fully unblockable, own partial evasion).
- `meta`: unit, label, `gross`, route, pooling, the 24 sets, `boards` (limited
  measured, Brawl and Commander carried), the band edges, the largest measured
  size (P+T 40), the tail rule, the not-offered rule, the statuses.

### The identity

`test_an_average_body_collects_its_kinds_rate`: on every side, kind and own turn
1..12, `sum_{u>=t} rho(u) s(u | t)` read from the file equals the file's `r(t)`
within 1e-9 points (exact algebra on the file's own numbers; the rounding of a
twenty-term sum of magnitude under 40 is about 1e-14). Past turn 12 the rent is
turn 12's, stated. A rent read at the first report's stated stay s = 1 misses by
more than a point (`test_the_identity_fails_for_a_rent_solved_as_if_the_body_stayed`).

### The facts and the number

`links/creature_body.py` (`CreatureBody`, `card_body`, memoized through
`card_read("creature_body")`, the module added to `card_reads._READERS`): the
front face's tree (CR 712.8a, 712.8d: a double-faced card has its front face's
characteristics outside the battlefield and while front face up), `is_type`
Creature, a Vehicle by its subtype, `ConceptTree.power` / `toughness` (None for a
`*` or X size), flying and reach among `ConceptTree.card_keywords`
(`reads.normalised_keyword_name`). A star or X size, a printed toughness of 0, a
Vehicle (no creature until crewed: CR 301.7b, 702.122a) and a front face that is
no creature have no presence, and say why.

`links/body_presence.py`: `band`, `kind_of` (flying by band, with or without reach;
else reach, one kind; else neither by band; CR 702.9b, 702.17b), `out_of_population`
(a size above the largest measured: read large, marked "carried size"), `rent`
(turn 12's past it), `rate_status`, `board_status`, `weights` and `presence`, which
returns `Presence(value, status, kind, parts, marks, unread)`: `status` measured
on limited, carried on Brawl and Commander, unread with none; `parts` the value by
the status of the rate cell each turn reads (held, thin, stated, "stated tail" past
turn 12); `marks` the label and "gross". `side` "theirs" reads the opposing table
(one FEWER), read by nothing. Neither module holds a number but 0 and 1. The token
count's tokens are not bodies here (slice 5, through the token-profile size on
`BodyLink`).

### The census (whole bulk, 35,447 game cards; `body-slice-1/census-out/census.txt`)

- 19,656 cards with a creature or Vehicle front face; 18,914 with a presence
  (18,134 legal somewhere), every one with a stated tail part; 1,006 (the flying
  large ones) read a thin cell; none is past the largest measured size.
- Unread: toughness 0 280, star or X size 264, Vehicle 198.
- By kind: neither small 7,029, neither medium 5,169, neither large 3,097, flying
  small 1,161, flying medium 1,022, flying large 1,006, reach 430.
- Limited, legal cards: min 3.518, median 8.853, p95 12.619, max 18.400, mean
  9.106 points. Commander: min 5.701, median 11.460, max 20.544, mean 11.458.
- The played pool (the coverage census's nonland pool, 11,142 cards): 5,853 creature
  cards with a presence (play weight 0.3995); NEWLY COVERED, every unread ability
  flying or reach or the card vanilla, 326 cards (flying 261, reach 41, vanilla 24;
  play weight 0.0200), the design's "about 326"; no card whose only unread rows are
  flying or reach is left without a presence.

### The hand values (`body-slice-1/hand-recomputation.txt`)

Each term the file's `rent["yours"][kind][min(t, 12)]` times `w(t)`, summed by hand;
the tests hold the code's value within 1e-5 of each.

| card | printed | kind | limited | Commander |
|---|---|---|---|---|
| Serra Angel | mv 5, 4/4 flying | flying large | 13.702217 | 20.445069 |
| Grizzly Bears | mv 2, 2/2 | neither small | 8.853464 | 8.957033 |
| Craw Wurm | mv 6, 6/4 | neither large | 8.303456 | 14.504685 |
| Giant Spider | mv 4, 2/4 reach | reach | 9.238818 | 12.114308 |
| Tarmogoyf | mv 2, `*`/`1+*` | none | unread | unread |

One rho cell by hand: rho(12) of yours flying large = r(12) / sum s(u | 12) =
15.878657 / 2.066025 = 7.685607 (the file's). The identity on yours flying large
at turn 6: r = 20.867118 = sum rho(u) s(u | 6).

### What this number is not

- An association, deck and pilot held, never a cause: nothing here says making a
  creature bigger or giving it wings causes the difference.
- GROSS of the creature's other text (the owner's decision 4): a kind's rate is the
  rate of the creatures limited decks ran of that kind, their abilities included;
  netted out once the value readout exists.
- Printed facts only: counters, pumps, Auras, Equipment, granted keywords and a
  characteristic-defining size are other families' and later slices'.
- Measured on limited's boards; Brawl's and Commander's values are limited's rents
  on their own `w`, carried unscaled.

### What stays known wrong

- Cheap bodies read more than big ones on limited (Llanowar Elves 11.31, Craw Wurm
  8.30): the early-turn rates are large and a one-drop arrives early; an
  association of a good curve, gross.
- A big printed body behind a drawback reads its size at its mana value (Phyrexian
  Dreadnought, Death's Shadow, Moonshadow, mv 1, the limited maximum 18.400; Wall of
  Shards, Stoic Ephemera as flying large).
- A body that enters with counters reads its printed size (Clockwork Beast 0/4,
  Prime Speaker Zegana 1/1, Phyrexian Devourer: small, the limited minimum 3.518).
- The board's arrival tops out at mana value 8 (Draco, mv 16, arrives as an
  eight-drop: 11.140 on limited), and mana value 0 arrives later than mana value 1
  (Memnite 7.349, below Llanowar Elves' 11.310).
- Negative rents where an earlier rate is below what the later rents collect:
  yours neither large at turn 2 (-0.44), yours flying large at turns 2 and 3 (-1.31,
  -1.79, thin), theirs neither medium at turn 1 (-4.25), theirs neither large at
  turn 2 (-7.51), theirs flying large at turn 2 (-11.57, thin).
- Commander reads large fliers about 1.8 times their limited value (Ziatora 10.84
  to 19.11): the longer game's `w` on limited's rents, unscaled (decision).
- A land creature (Dryad Arbor) reads a cast creature's arrival at mana value 0.
- The keyword table's labels are per own turn; 22 keyword cells differ from the
  follow-up's band labels (read by nothing until slice 2).

### Odd offers (both readings; nothing decided)

1. A null stay cell (fewer than 200 entries' games reach u, 20 cells at u >= 18):
   adds 0 (as built: s carries the reach, near 0 there), or carries the last
   measured s forward.
2. Theirs flying large at turn 1 (no route-A state in either row): pooled by the
   rows' own states (as built, 30.51, thin), or not identified, 0 (rent -20.84).
3. A modal double-faced card is cast as either face (CR 712.11b: its caster chooses the face): read its front
   face only (as built), or its creature face where only the back is one.
4. The out-of-population line: the largest printed P+T with any creature-turns (as
   built: 40, 28 creature-turns; no card is past it), or a size with a floor of
   creature-turns (a lower line: more cards marked carried size).
5. The mana value `w` reads: `impact.printed_value` (as built: an X in the cost
   at `costs.X_COST_VALUE`), or the bare mana value.
6. The keyword cells' "no rate offered": per own turn (as built, 72 stated), or by
   the follow-up's band labels (the owner's list was read off the band table).

### BEFORE ANYTHING READS THIS NUMBER

- The other text's double count (decision 4): subtract each kind's average
  other-text own value before a creature with text is valued as body plus text.
- Slices 2 to 7 (keywords, evasion, haste, tokens' bodies, blocked shares, Vehicles
  and transforming bodies) each add or replace a part; until slice 2 a keyworded
  creature reads its kind's rate "with none of the keywords".
- The six odd offers above, and the known-wrong list (the curve association, the
  arrival's top and bottom cells, the negative early rents).
- The Commander carry: the rents are a two-player limited game's; the value layer
  decides whether a four-player game reads them as they are.
