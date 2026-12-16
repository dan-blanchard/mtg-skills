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
The identity checks the solve on the file's own numbers; it cannot catch a wrong r
or s, since both come from the same script as rho. The rents' independent check is
the review's re-derivation from `lin2.json`, `logit.L.json` and the stay run's
aggregates, and (fix round 1) one rate cell and one stay cell recomputed in a test
from the runs' raw values (`tests/fixtures/body_presence_cells.json`).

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
(a size above the size line: read large, marked "carried size"), `rent`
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
- Measured on limited's boards; Brawl's and Commander's values are limited's,
  carried (fix round 1).

### What stays known wrong

- Cheap bodies read more than big ones on limited (Llanowar Elves 11.31, Craw Wurm
  8.30): the early-turn rates are large and a one-drop arrives early; an
  association of a good curve, gross.
- A big printed body behind a drawback reads its size at its mana value (Phyrexian
  Dreadnought, Death's Shadow, Moonshadow, mv 1, the limited maximum 18.400; Wall of
  Shards, Stoic Ephemera as flying large).
- As first built, the twenty largest on limited were all drawback bodies (an own
  sacrifice, a -X/-X of its own, can't attack or block); fix round 1 leaves them
  unread. A 0/1, a 1/1 and a 2/2 read alike (one band); every mv 1 small body reads
  11.31, above Shivan Dragon's 10.84.
- A body that enters with counters reads its printed size (Clockwork Beast 0/4,
  Prime Speaker Zegana 1/1, Phyrexian Devourer: small, the limited minimum 3.518).
- The board's arrival and stay rows top out at mana value 7, seven or more (Draco,
  mv 16, and every mv 7+ creature arrive and stay as one row; an eight-drop reads
  more turns out than a six-drop on limited, 1.310 against 1.283), and mana value 0
  arrives later than mana value 1 (Memnite 7.349, below Llanowar Elves' 11.310).
- Negative rents where an earlier rate is below what the later rents collect:
  yours neither large at turn 2 (-0.44), yours flying large at turns 2 and 3 (-1.31,
  -1.79, thin), theirs neither medium at turn 1 (-4.25), theirs neither large at
  turn 2 (-7.51), theirs flying large at turn 2 (-11.57, thin): merged, thin and
  out-of-population early cells, of about no weight on a printed card; marked before
  the enters family, tokens' bodies or opposing bodies read them. At t = 1 neither
  medium's r is merged with neither small, its s with neither large and reach.
- As first built, Commander read large fliers about 1.8 times their limited value
  (Ziatora 10.84 to 19.11) and one-drops less (Llanowar Elves 11.31 to 9.74), mostly
  because Commander's `w` reads one creature stay curve for every mana value (no
  stay by copy), so a six-drop stays as long as a one-drop; the flat tail is about 8%
  of a value. Replaced in fix round 1: Brawl and Commander carry each body's total.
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

- **THE TOP OF THIS RANKING IS WRONG.** All ten largest values on limited (16.6 to 18.2:
  Sleep-Cursed Faerie, Guardian of the Great Door, Benevolent River Spirit, Wall of Denial,
  Skaab Ruinator, Razor Demon, Rage Nimbus, Plumeveil, Master of the Feast, Indentured Djinn)
  are undercosted bodies whose price is in text no rule here reads (stun counters: the counters
  family; additional casting costs: the cost family; defender: slice 2; an opponent's gain).
  Nothing may rank creatures by this number or read its largest values until those are read.

- The other text's double count (decision 4): subtract each kind's average
  other-text own value before a creature with text is valued as body plus text.
- Slices 2 to 7 (keywords, evasion, haste, tokens' bodies, blocked shares, Vehicles
  and transforming bodies) each add or replace a part; until slice 2 a keyworded
  creature reads its kind's rate "with none of the keywords".
- Cheap against expensive: the owner's "Keep as measured" (fix round 1) stands until
  the final refit, which is his to revisit there.
- Mana value 0 arriving late and the mana value 7 cap are shared `Board` inputs
  every number reads.
- One band holds a 0/1, a 1/1 and a 2/2.
- The negative early rents, before the enters family (reanimation and cheats from
  turn 2), tokens' bodies or opposing bodies read them.
- The drawbacks still read (fix round 1's census): enters tapped with stun counters,
  doesn't untap, isn't a creature unless, must attack, an additional cost to cast,
  a symmetric gift to opponents; and the drawback bodies themselves, uncovered until
  their drawback is read.

## Fix round 1 (2026-12-15)

The independent review (`drafts/review-body-slice-1.md`: MERGE AFTER TEXT FIXES; three
file cells re-derived from the runs' own files, six creatures recomputed on both
boards to 2e-15) put its section E to the owner, who decided (rulings digest, "THE
FIRST BODY NUMBER: THREE DECISIONS OF THE OWNER'S", 2026-12-15 22:35):

1. Cheap above big: **"Keep as measured"**. The review's finding: a 1/1 for one mana
   reads 11.31 on limited, above Shivan Dragon's 10.84; its two causes: an earlier
   copy is out more turns (limited turns out: mana value 1 3.40, 6 1.28), and turns
   1-2 stand on the largest stocks (a creature out on turn 1 goes with a hand that
   curves out; route B holds the deck and pilot, not the draw), with one band holding
   a 0/1, a 1/1 and a 2/2. Nothing changes: turns 1 to 3 stay as measured; the final
   refit calibrates.
2. Commander: **"Carry each body's total"**: a body is worth on Commander (and Brawl)
   what it is worth on limited, marked carried, until that board has a measured stay.
3. Drawback bodies: **"Unread until its drawback is read"**: a creature whose own
   text sacrifices it as it enters or at upkeep, shrinks itself, or stops it
   attacking or blocking gets no body value for now, counted uncovered, by structure.

The coordinator's G182 on the odd offers: the out-of-population line by a
creature-turns floor; keyword labels by turn band at slice 2; the other four as
built.

### The fixes

- **The carry** (`body_presence.read_on`, `has_measured_stay`, `measured_board`): a
  board with a measured stay per seen copy (`Board.stay_by_copy` non-empty: a fact of
  the board's data, not its name) reads a body on its own arrival and stay; a board
  without one (Brawl and Commander today) reads it on the measured board's (the file's
  `meta.boards` "measured" entry: limited), so its value is limited's, status
  `carried`, marked "carried total". The per-turn rents on Commander's one survival
  curve are gone; a measured Commander stay would switch its own reading on by data
  (tested by giving Commander limited's stay).
- **Drawback bodies** (`creature_body.own_drawback`): by structure, through existing
  reads. *Sacrifices itself*: a leave link of the front face, `whose` self, the
  sacrifice route, delivered by its own trigger, a delayed trigger, a replacement or a
  static (never an activation or a granted ability), not under its own trigger's
  "you may", not under a condition its controller meets by choice (`own_condition`:
  evoke's, CR 702.74a), not a keyword of a cast its controller chooses (blitz, one of
  `card_alt_costs`, CR 702.152a): enters and upkeep sacrifices, "unless you pay",
  cumulative upkeep (CR 702.24a), echo (CR 702.30a), champion (CR 702.72a). *Shrinks
  itself*: a leave link of the toughness route on itself by the same deliveries (a
  -1/-1 counter it enters with included) or a static negative power or toughness
  change on itself. *Can't attack or block*: a combat restriction static on itself,
  unconditional or under a condition (CR 508.1c, 509.1b). The statics are one shared
  walk, `reads.own_static_handicaps`, which `reads.self_drawbacks` now reads too (its
  answers unchanged). Defender (CR 702.3b) is a keyword, not a drawback here.
- **The size line** (G182): the largest printed P+T whose read creatures hold at
  least the measurement's thin floor of creature-turns (20,000, read from the
  follow-up's `kw.py`): P+T 24 (28,714 creature-turns); `meta.size_line` replaces
  `largest_measured_size`, the file's digest re-pinned at
  `910e36aaed4590bef130213dd2a70565329a62fe789dbf6aa8ab08843cdca10e`, every other
  cell unchanged. Seven cards with a presence are now marked carried size (Ancient
  Adamantoise, Emrakul, the Aeons Torn, Emrakul, the Promised End, Impervious
  Greatwurm, The Walls of Ba Sing Se, Worldspine Wurm, and Emrakul and
  Chatterfang, legal nowhere); no value moves. A test holds the boundary (the review's surviving
  mutation M3).
- **The re-derivation test**: one rate cell (yours neither small, own turn 3, from
  model L's route-B coefficients and route A's states) and one stay cell (yours
  neither medium, t = 4, J / N) recomputed from `tests/fixtures/body_presence_cells.json`
  (written by `body-slice-1/extract_cells.py`, its sources with their sha256).
- The wording fixes of the review's section J, above (the mana value 7 cap; the
  Commander ratio's cause and its replacement; what the identity cannot catch; the
  negative early rents marked; the BEFORE list).

### The movers

- Limited: 602 cards lose their presence (the drawback bodies); every other card's
  value is equal bit for bit.
- Brawl and Commander: every card with a presence now reads its limited value
  (17,551 legal cards; Commander mean 11.40 to 9.05). Large fliers drop most
  (Adarkar Valkyrie 19.109 to 10.839), one-drops rise (Sleeper Agent 12.474 to
  14.485).

| card | limited (before, after) | Commander (before, after) |
|---|---|---|
| Serra Angel | 13.702217, 13.702217 | 20.445069, 13.702217 (carried) |
| Shivan Dragon | 10.839308, 10.839308 | 19.108700, 10.839308 (carried) |

### The drawback census (`body-slice-1/census-out/census.txt`)

- 602 cards lose their presence (583 legal somewhere): sacrifices itself 320, can't
  attack or block 214, shrinks itself 68. The sacrifices by delivery: a phase trigger
  (upkeep, end step) 82, enters 57, echo 48, cumulative upkeep 28, a state trigger 26,
  a delayed trigger 21, becoming a target 19, a counter removed 14, others 25; 215 by
  an enters, step, cumulative-upkeep or echo trigger alone, 105 by another.
- Every one of the first build's twenty largest on limited is unread now but three
  (Sleep-Cursed Faerie, Benevolent River Spirit, Guardian of the Great Door).
- The played pool: 97 drawback bodies, play weight 0.0064 (can't attack or block 55,
  sacrifices itself 23, shrinks itself 19; the most played Uro, Titan of Nature's
  Wrath; Skrelv, Defector Mite; Phlage, Titan of Fire's Fury; Topiary Stomper;
  Bloodghast). Newly covered: 316 cards (flying 251, reach 41, vanilla 24; play weight
  0.0197); ten flying cards are now drawback bodies (Quickling, Carnifex Demon).
- Who leads on limited now: Sleep-Cursed Faerie 18.212 (enters tapped with three stun
  counters), Guardian of the Great Door and Benevolent River Spirit 17.324 (an
  additional cost to cast), then 16.579 for a mana value 3 flying large body: Wall of
  Denial, Rage Nimbus, Plumeveil (defenders: slice 2), The Warring Triad (isn't a
  creature unless eight cards in the graveyard), Skaab Ruinator and Abhorrent Oculus
  (an additional cost), Master of the Feast and Indentured Djinn (gifts to
  opponents), Illusory Angel (a cast restriction), Dormant Gomazoa (doesn't untap),
  Chaos Dragon (must attack). A player would call most of these drawbacks; none is
  one of the three the owner named. They stay read, listed below.

### Still known wrong, and odd offers (both readings; nothing decided)

- Drawbacks not read: enters tapped with stun counters; doesn't untap (`CantUntap`);
  isn't a creature unless; must attack; an additional cost to cast; a gift to
  opponents; "can't attack or block alone" (`CombatAlone`).
- A self-sacrifice inside a payoff reads as a drawback (Tellah, Great Sage: "If eight
  or more mana was spent …, sacrifice Tellah and it deals that much damage"): unread
  (as built), or read where the sacrifice is conditional on a benefit.
- An "if you don't, sacrifice" after its own trigger's option reads as the option
  (Lim-Dûl's Paladin keeps its presence): as built, or a drawback.
- A Saga creature sacrificed after its last chapter (the Summon cards, a state-based
  action) keeps its presence: as built, or a drawback.
- A sacrifice by any own trigger (becoming a target, a spell cast, a state trigger)
  is counted with enters and upkeep (as built: 105 cards), or only enters, upkeep,
  echo and cumulative upkeep (the owner's words' examples: 215 cards).
- (The verifier's item 6, as found after fix round 1; settled in fix round 2, below.)
  Odd offer: "'Can't block' alone (122 of the 214 can't-attack-or-block bodies:
  Spineless Thug, Skrelv, Defector Mite): unread (as built, the owner's 'stops it
  attacking or blocking'), or keeping its presence, marked (an aggressive body; the
  measured kinds hold such creatures)". Known wrong: "An optional restriction reads as
  a drawback: unleash (Gore-House Chainwalker); Alexios, Deimos of Kosmos's 'can't
  attack its owner'"; "Cumulative upkeep paid other than in mana keeps its presence
  (Herald of Leshrac, Jötun Grunt, Karplusan Minotaur, Sheltering Ancient, Varchild's
  War-Riders) while 28 others are unread"; "A body that enters with -1/-1 counters is
  unread where its printed size less the counters is its body (the counters
  family's)"; "The Warring Triad's 'isn't a creature as long as' is a static on itself
  the drawback walk does not read". The carry: "The switch reads `Board.stay_by_copy`;
  a stay per copy measured on Commander for another family would switch this number
  to Commander's per-turn rents, which the owner declined (tie it to `meta.boards`
  before that)." The re-derivation test: "checks the file's copy and pooling against
  the runs' outputs, not the runs themselves, and no rent".

## Fix round 2 (2026-12-15)

The verifier of fix round 1 (`drafts/review-body-slice-1.md`, "Fix round 1
verification": MERGE AFTER TEXT FIXES; the carry, the shared read, the size line and
the tests right) put "can't block" alone to the owner, who decided (2026-12-15, by
picker): **"Keep its value, marked"**: a creature that ONLY "can't block" keeps its
body value, marked (an aggressive creature that attacks normally; the measured kinds
already include such creatures; a later slice subtracts the blocking part); a
creature that can't attack, or can't attack or block, stays unread.

### The fixes

- **"Can't block" alone** (`CreatureBody.cant_block`, `creature_body._blocks_never`):
  a creature whose only combat restriction on itself is "can't block", with or
  without a condition (unleash's, CR 702.98a: Gore-House Chainwalker), keeps its
  presence, its `marks` carrying "can't block: its blocking loss unread"; a
  "can't attack" or "can't attack or block" restriction stays unread, reason
  "can't attack". `reads.OwnHandicap` now carries the restriction's mode and whether
  it names one player it can't attack (`attack_defended`: Alexios, Deimos of
  Kosmos's "can't attack its owner", which holds nothing back and is no drawback).
- **Cumulative upkeep paid other than in mana** (CR 702.24a; champion, CR 702.72a):
  sacrifices itself by the keyword's own rule, read as `self_drawbacks` reads it
  (`reads.UPKEEP_COST_KEYWORDS`, now public): the five cards above are unread.
- **"Enters with N -1/-1 counters"** is the body's real size: read net of the
  counters (`supplies.entering_counters`, the existing read of the counters a card
  enters with; CR 614.1c, 122.1a), the shrink link that replacement makes no
  drawback; where the tree fixes no number (an X) or the counters reach its
  toughness, unread, reason "size" (four cards: Canker Abomination, Lichenthrope,
  Phyrexian Hydra, Spinal Parasite). Carnifex Demon reads a 4/4 flier, Gnarlbark
  Elm a 1/2; 34 cards read net.
- **"Isn't a creature as long as / unless"**: no existing read typed it, so the
  shared walk `reads.own_static_handicaps` reads it, a static `RemoveType` of
  `Creature` on itself (kind "not a creature"): unread, reason "not a creature" (The
  Warring Triad, Theros's and Amonkhet's gods, Arvinox), unless its condition is its
  controller's own choice (`OwnHandicap.chosen`: impending's cast, CR 702.176a, and
  reconfigure's attachment, CR 702.151b; 26 cards keep their presence: Lurker in the
  Deep, Cloudsteel Kirin). `self_drawbacks` reads only its own two kinds, so its
  answers and the lanes are unchanged (the quick comparison's lanes: 0 changed).
- **The carry switch** (`body_presence.has_measured_stay`) reads this number's
  inputs file (`meta.boards`: a board it marks measured), not `Board.stay_by_copy`,
  which other families own: a stay per copy measured on Commander for another number
  does not bring back the per-turn rents the owner declined. Tested both ways.
- **The re-derivation test** is labelled for what it checks: the file's copy and
  pooling of one rate cell and one stay cell against the runs' outputs; not the
  runs themselves, and no rent.

### The movers

No card that kept a presence moved (limited, Brawl, Commander: Serra Angel 13.702217
and Shivan Dragon 10.839308 on every board, as in fix round 1). 161 cards read a
presence again (127 that only can't block or whose restriction names one player, 34
that enter with -1/-1 counters), and 29 are newly unread (not a creature 23,
cumulative upkeep paid other than in mana 5, size 1).

### The unread census now (`body-slice-1/census-out/census.txt`)

- 18,418 cards with a presence (17,656 legal somewhere); unread: sacrifices itself
  325, toughness 0 280, star or X size 264, Vehicle 198, can't attack 87, shrinks
  itself 31, not a creature 23, size 4. 123 cards that only can't block keep their
  presence marked (`census-out/cant-block-alone.txt`; the verifier counted 122).
- The played pool: 67 drawback bodies, play weight 0.0049 (sacrifices itself 23, not
  a creature 21, can't attack 19, shrinks itself 4); newly covered 324 cards (flying
  259, reach 41, vanilla 24; play weight 0.0200), the design's "about 326".
- The top ten on limited now: Sleep-Cursed Faerie 18.212 (stun counters as it
  enters), Guardian of the Great Door and Benevolent River Spirit 17.324 (an
  additional cost to cast), then at 16.579 Wall of Denial, Rage Nimbus and Plumeveil
  (defender), Skaab Ruinator (an additional cost), Razor Demon, Master of the Feast and
  Indentured Djinn (gifts to opponents).

### Still known wrong (later slices')

- Stun counters as it enters (the counters family's), additional costs to cast (the
  cost family's), defender's blocking-only body and every "can't block" body's
  blocking loss (slice 2 and the blocking part the owner's decision leaves for a later
  slice), gifts to opponents, "doesn't untap", "must attack", "can't attack or block
  alone".

## The reviews, the owner's decisions, the merge gate and the merge (the coordinator, 2026-12-15)

- The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-body-slice-1.md`)
  re-derived three of the file's cells from the measurements' own files with its own code (a
  kind rate on all three routes, a stay cell, the rents they solve to: equal), recomputed six
  creatures by hand on both boards (equal to 2e-15), read the conversion as counting the game's
  length once, and judged whether the numbers are sensible (its section E). That section went to
  the owner.
- THE OWNER'S DECISIONS (2026-12-15, by picker; the rulings digest, "THE FIRST BODY NUMBER:
  THREE DECISIONS" and its refinement): the early turns stay AS MEASURED ("Keep as measured": a
  1/1 for one mana reads above Shivan Dragon on limited until the refit; the coordinator had
  recommended holding turns 1 to 3 at turn 4's rate); Commander and Brawl CARRY EACH BODY'S
  LIMITED TOTAL ("Carry each body's total"); a DRAWBACK BODY is UNREAD until its drawback is
  read; a creature that ONLY can't block KEEPS its value, marked ("Keep its value, marked").
  Earlier the same day (the design's questions): rents built gross and netted later; haste
  priced as the arrival-turn attack; disputed cells at the cautious end, stated; printed
  lifelink at its measured figure alone.
- Two fix rounds built those decisions; the same reviewer, not the fixer, verified each (MERGE
  AFTER TEXT FIXES both times: the first item of "BEFORE ANYTHING READS THIS NUMBER" above is
  its wording). Still known wrong beside the lists above: Varchild, Betrayer of Kjeldor carries
  the "can't block" mark for a restriction on its opponents' Survivors (a phase misparse to
  confirm; its value is right).
- The merge gate on `479b73c1` (fix round 2's head, on main `d07f5675`), and again on
  `de84b440` (the same changes rebased over the cost-change family's merge, main `33fbdbc9`):
  the whole pool compared
  with main's baseline: no number, link fact, link value, lane or need page moved on any of
  35,447 cards (so the shared `own_static_handicaps` walk left the lanes as they were; no
  scoring run); the source stamp equal; CI's checks passed.
- Nothing reads `presence`. The measurements behind the file: `impact/body-presence/`,
  `impact/body-followup/`, `impact/body-stay/` (each with its plan, its independent check and
  an independent re-derivation of one figure: +14.5417, +3.2003 and 0.239245).
