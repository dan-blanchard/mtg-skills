## Amendment, 2026-12-16: the cost-change number reads your own casts as measured

The cost-change number (`links/cost_impact.py`, `mana_saved(card, board, deck=None)`;
the amendment "the cost-change number") sized YOURS and TAX_YOURS on the cast-TRIGGER
groups' rates, carried to a population they were not measured on, and left THEIRS and
TAX_THEIRS unsized with no opposing cast rate. This slice reads a measurement of the
casts themselves, yours and the opponents', by kind of spell. It closes the first item of
that amendment's "BEFORE ANYTHING READS THIS NUMBER". Nothing reads the number, so the
slice is not scored. Commits `f74e9bb6` (the inputs file), `b75826c4` (the number),
`6beb678a` (coverage), `db035553` (a rule number) and this amendment's; after the review,
`71f6afb5` (the deck's colour share), `5d870d86` (a static line of an instant or
sorcery) and the review's wording (below, "After the review").

### The measurement and its re-derivation

The measurement is planned in `drafts/plan-own-cast-rates.md` and checked in
`drafts/check-plan-own-cast-rates.md`. Its pauses are ruled in
`drafts/check-stops-own-cast-rates.md` and face-down casts by the coordinator's G189. It
was run over 17Lands replays: 25 sets, every strict game, with STX out because it has no
`seen`. Its report is `impact/own-cast-rates/report.txt`.

The figure was re-derived blind and equal: YOURS' mean casts of a creature spell with at
least one generic mana, on own turn 5, pooled play and draw, is 0.597104 (10,071,839 of
16,867,816).

What the measurement is not:
- It counts held copies' casts (the default), so free casts are mostly outside it.
- Casts a reducer makes possible are not in it.
- A reducer's own deck casts more of its kind (selection): the rate reads low for it.
- THEIRS on your turn is a floor, because the opponent's flash permanents are unseen.
- Brawl and Commander are CARRIED from limited.

### The file

`mtg-utils/src/mtg_utils/data/own_cast_rates.json` is written by
`~/mtg/tuner-work/cause-graph/impact/own-cast-rates/cost_inputs.py` from the run's own
files only: `casts.csv`, `colour_stand.csv`, `arrival_turn.csv` and `own_cast_rates.json`,
each named with its sha256. Its own digest, `300fcb6a…4d32`, is pinned by
`test_links_cost_inputs.py`.

It holds, per side (`yours`, `theirs`) and whose turn (`own`, `other`):
- for each of the 25 measured kinds, the mean casts a turn for turns 1 to 20;
- `save` 1 to 4, the mean of min(a, generic) a turn: what a reducer of amount a saves;
- each pooled row, and each split with the USER on the play or on the draw (every row
  is labelled by the user's side, as the turn check reads it);
- `play_share`, the user's own turns on the play by turn;
- the no-deck colour stand-in `colour[C]`: casts of colour C a turn in decks of that
  colour;
- the arrival turn's upper figure, as INFO only;
- the board marks (limited measured, Brawl and Commander carried), the README lines and
  the known answers.

The tests check the known answer, the identities (creature + noncreature = all;
instant + sorcery = instant_sorcery; save rising in a), and that the play/draw splits
pool back to the whole row by `play_share`.

### The formula, per part

Let a card be out on own turn t, by the shared `impact.use_turns` (the turns it is out
after the turn it arrives) and its arrivals by turn.

- **Your casts over its stay.** On your own turn t, your casts of kind K, `yours/own`.
  The turn the card ARRIVES reads 0 there (the measurement's rule; the upper figure is
  INFO). Then the opponent's turn that follows: their own turn t when you are on the
  play, t + 1 on the draw (`report.txt` choice 5). That reads `yours/other` split play
  and draw, weighted by `play_share`. It counts on the arrival turn too: a reducer works
  on any cast (CR 601.2f), so flash and instants are in.
- **YOURS**, a reduction of amount a: `save_a` of K over those turns. The cap by each
  spell's generic mana is in the measure (CR 118.7a to 118.7c).
- **TAX_YOURS**, a raise: −a × the mean casts of K (a raise is no ceiling). A floor is
  unsized (`MINIMUM`).
- **THEIRS and TAX_THEIRS**: the same reading on the opponents' casts. `theirs/other` is
  on your turn (a floor) and `theirs/own` on the opponent's turn that follows. It is
  multiplied by `Board.opponents`: on Commander three opponents, each casting on their
  own turn, which is carried by arithmetic on limited's two-player rates.
  - A tax on opponents is TAX_THEIRS: Thalia's opponents' share, Grand Arbiter
    Augustin IV.
  - A symmetric reducer's gift to opponents is THEIRS, negative to you: Helm of
    Awakening.
  - Both are KEPT AS THEIR OWN PARTS, never netted against yours (odd offer 3 of the
    first amendment stays open: both are printed).
- **A whose-turn window** (the new `CostLink.turns`, read by structure: phase's
  `DuringYourTurn` is `own`, its `Not` is `other`) keeps only the turns it names. It is
  no state condition, so no condition value. Geyser Drake reads your casts on the
  opponent's turns only; Tithe Taker reads the opponents' casts on your turns only. On
  the carried cast-trigger reading, which has no whose-turn split, the window keeps the
  one condition value as before.
- **A state condition** multiplies by the one condition value (0.70), as before.
- **An amount above 4**: the file holds save 1 to 4 and the README says "above 4,
  stated", so it is unsized (`ABOVE_FOUR`). Only Aang, Master of Elements's five shards
  hit this, and they are known wrong already.
- **A colour**:
  - with `deck=`, the deck's own share of its spells (nonland cards) of the colour,
    times every spell's reading (`DECK_COLOUR`);
  - with no deck, the measured stand-in (`COLOUR_STAND_IN`) on your own turns only, as
    the stand-in has no other-turn row (a floor). A reduction's saving per cast is every
    spell's (`save_a / mean` of `all` that turn): CARRIED (`COLOUR_SAVE_CARRIED`);
  - an opponent's colour share is unread: their part unsized (`NO_OPPOSING_COLOUR`).

### The kinds

A link's kind is read by structure (`cost_impact.kind`):
- its card types alone (creature, artifact, enchantment, planeswalker, battle, instant,
  sorcery, instant-or-sorcery);
- one narrowing token that is a measured kind (`Non:Creature` noncreature, `Historic`,
  `ColorCount:EQ:0` colourless, `ColorCount:GE:2` multicoloured, the mana-value bands
  `Cmc:GE:n` and `Cmc:EQ:n` the file holds);
- a "non-" token as every spell less its kind (`Non:Artifact` = all − artifact, and the
  same for enchantment, planeswalker, instant and sorcery). This is a sum over casts, so
  it is exact; it is built from the file's rows turn by turn;
- a single colour (`HasColor:<colour>`);
- `all` with no narrowing.

Anything else is no measured kind: a creature type, a chosen name or type, the Nth spell
each turn, a zone, "targets", two kinds at once, or a type with a narrowing. These keep
today's carried cast-trigger group reading with its `RATE_POPULATION` word. They are
STATED, because the group's rate exists and was ruled the reading until a kind is
measured. Where no group places them (`Targets`, `Granted`, `CastThisWay`) they stay
unsized (`NO_GROUP`).

The counts of cards by reading, over spell links on the whole bulk (`kindcount.txt`;
played cards in brackets):
- **a measured kind: 156 cards (89).** All 61 (25); instant-or-sorcery 23 (17); a colour
  20 (10); creature 16 (9); noncreature 15 (10); artifact 8 (5); enchantment 4 (4);
  planeswalker 3 (3); colourless 2 (1); historic, multicoloured, nonartifact and sorcery
  1 each.
- **the carried cast-trigger group (narrow), stated: 128 cards (83).** By narrowing
  head: a subtype 40, the Nth spell each turn 20, an "either" of two subtypes 19, a
  colour beside another token 10, a supertype 5, a type with a narrowing, a chosen type,
  face-down, a zone, a keyword.
- **unsized: 27 cards (12).** A narrowing no group places 9, two kinds at once on the
  opponents' side alone 16, a counted amount, coloured mana alone.
- **held: 3 cards (2).**

### The structural holds

A change the link cannot place is unsized on every part (yours, the opponents', a
reduction or a tax), each with its word:
- **(a) A card-name choice.** The card makes one (phase's `Choose` of `CardName`, the new
  `CostLink.names_a_card`), and the link holds no name narrowing (`NAMED_CARD`):
  Disruptor Flute, Anointed Peacekeeper, Curse of Silence.
- **(b) An Aura on a player.** The card is an Aura that enchants a player (its enchant
  filter is a player; CR 702.5d: "Auras that can enchant a player can target and be
  attached to players"; the new `CostLink.on_a_player`), so the change's spells are those
  cast by, or targeting, the enchanted player (`ON_A_PLAYER`): Curse of Silence (spells
  the enchanted player casts); Accursed Witch // Infectious Curse (spells you cast that
  target the enchanted player: nothing is taxed there).
- **(c) A line of an instant or sorcery read as a static** (after the review,
  `5d870d86`). An instant's or sorcery's abilities "usually function only while that
  object is on the stack" (CR 113.6): a spell has no stay. The new
  `CostLink.on_a_spell` (the face's own card types) holds such a change unsized, with the
  word "unsized: a line of an instant or sorcery read as a static: a spell has no stay
  (CR 113.6); its change works on the stack or is a one-shot the link misreads"
  (`ON_A_SPELL`). Three cards move, and no other (`compare-round.txt`):
  - Kaervek's Torch (TAX_THEIRS 14.53 and TAX_YOURS −3.82 on Commander before): its
    change works on the stack;
  - Sparks Ablaze (YOURS 2.616): "the next planeswalker spell you cast costs {1} less",
    a one-shot the link misreads;
  - Stonehide Ancient // Warning Tremor (YOURS 2.336, its sorcery Omen face): "The next
    Dragon spell you cast costs {2} less to cast", a one-shot the link misreads.

  Teferi's Contingency's link is held too, unsized before and after: only its word
  changes. A permanent face whose other face is a spell is never held (Glamdring,
  Foe-hammer; Beluna Grandsquall: a test).

The holds reach the opponents' parts too, because those are now sized and the same text
is unplaced there. Membership in every view is unchanged by the three new facts (the
census: 273, 15, 453, 59, 8 and 160 links before and after). The cost family is not in the
kit's facts dump, so the census is the proof of the facts.

**Defense Grid** ("Each spell costs {3} more to cast except during its controller's
turn"):
- phase drops the exception;
- phase has no condition on the casting player's own turn (its cost conditions are
  `DuringYourTurn` and its `Not`, both about the card's controller);
- a row writing two statics in the Tithe Taker and Geyser Drake forms would be exact only
  for two players: on Commander an opponent's spell on another opponent's turn is taxed
  too.

So no tree row types it as phase types a like card. It stays known wrong, pinned by
`test_defense_grid_is_known_wrong`, which fails once the link carries a window:
on Commander TAX_THEIRS 38.456 (the reviewer's 38.5) and TAX_YOURS −10.717.

### Carry marks

The status is `measured` on limited and `carried` on Brawl and Commander (the file's
board marks). The carry words are:
- `KIND_MIX`: a type kind off limited reads limited's creature-heavy mix.
- `ONE_OPPONENT_TURN`: on Commander, YOURS reads one opponent's turn of your casts a
  round. Your mana untaps once a round, so three opponents' turns do not triple your
  off-turn casts; carried, likely low. It is not given on the colour stand-in, which
  reads no opponent's turn at all (`COLOUR_STAND_IN` says it is a floor).
- `OPPONENTS_CARRIED`: THEIRS times three opponents.
- `THEIRS_FLOOR`.

### The hand values, beside the first review's ranges

The first review's ranges were the reviewer's ASSUMED rates, not a test (the
coordinator's G191: the measurement supersedes them). The values below are the file's
rows over each card's turns out, recomputed by hand (`impact/cost-number-2/hand2.py`,
`hand-values.txt`) and equal to the public entry. The tests hold them inside ±0.5%
ranges.

| card, part (Commander) | before | now | the first review's range | its assumed rate against the measured one |
|---|---|---|---|---|
| Ruby Medallion, YOURS | 1.139 | 1.262 | 1.40 to 2.08 | a red share of 0.6 to 0.9 of a red deck's spells; the stand-in's red share is about 0.49 of all casts (limited's two-colour decks). With a deck of red share 0.6 / 0.75 / 0.9 it reads 1.84 / 2.30 / 2.76 |
| Lodestone Golem, TAX_YOURS | −0.69 | −1.865 | −1.1 to −1.4 | a nonartifact share of 0.7 to 0.9; measured nonartifact casts about 0.95 a turn (own turn 5), and your casts on the opponent's turn count |
| Thalia, Guardian of Thraben, TAX_YOURS | −1.80 | −0.995 | −1.1 to −1.7 | noncreature casts 0.5 to 0.8 a turn; measured about 0.35 on limited (limited's kind mix, carried: low for Commander) |
| Sphere of Resistance, TAX_YOURS | −2.77 | −3.572 | −2.7 to −4.0 | 0.8 to 1.2 spells a turn; measured about 1.07 on own turn 5 |
| Highspire Bell-Ringer, YOURS | 0.736 | 0.736 | 0.41 to 0.68 | unchanged: the Nth spell is no measured kind (carried narrow group) |
| Goblin Warchief, YOURS | 0.736 | 0.736 | 0.60 to 0.86 | unchanged: a creature type is no measured kind |
| Helm of Awakening, YOURS | 2.772 | 3.069 | 2.3 to 2.8 | generic on about 85% of spells; measured save1 of all about 0.93 a turn on own turn 5, plus the opponent's turn |
| Helm of Awakening, THEIRS | unsized | −11.014 | (none) | three opponents' saves, kept apart |
| Grand Arbiter Augustin IV, TAX_THEIRS | unsized | 8.436 (Brawl 2.985) | (none) | three opponents (one on Brawl), their own casts |
| Grand Arbiter Augustin IV, YOURS | 1.387* | 1.423 | (none) | white and blue stand-ins |
| Racers' Scoreboard, YOURS (conditional) | 2.55 | 1.785 (limited 1.122, measured) | (none) | every spell's save1 × the condition value 0.70 |

\* GAA's YOURS before was the carried narrow group (stated).

Limited, measured:

| card, part | value |
|---|---|
| Ruby Medallion, YOURS | 0.966 |
| Lodestone Golem, TAX_YOURS | −1.322 |
| Lodestone Golem, TAX_THEIRS | 1.926 |
| Thalia, TAX_YOURS | −1.004 |
| Sphere of Resistance, TAX_YOURS | −2.728 |
| Helm of Awakening, YOURS | 2.343 |
| Helm of Awakening, THEIRS | −2.903 |
| Grand Arbiter Augustin IV, TAX_THEIRS | 2.118 |

Computing the parts on your own turns only is a candidate that was offered and not built.
Without the opponent's turn: Sphere −3.122, Lodestone −1.566, Thalia −0.721, Helm 2.705.

### The census (whole bulk; played pool from `played.json`)

`impact/cost-number-2/census-before/`, `census-after/`, `compare.txt`,
`movers-commander.tsv`, `kindcount.txt`.

- **Who moves.** Of 981 cards with a cost link, 128 move on each board (71 played). By
  part:
  - YOURS 100: 98 stated → carried, 2 → unsized;
  - TAX_YOURS 24: 22 stated → carried, 2 → unsized;
  - TAX_THEIRS 19 unsized → carried;
  - THEIRS 9 unsized → carried.
- **YOURS where sized both ways** (98, Commander):
  - median −0.364, 46 up and 52 down, from −3.524 to +0.699;
  - instant-and-sorcery reducers fall about threefold (Goblin Electromancer 1.799 →
    0.574): limited casts few, carried and likely low on Commander;
  - Blood Funnel 5.544 → 2.020, Arcane Melee 4.303 → 1.168;
  - creature reducers rise (Heartless Summoning 2.278 → 2.962).
- **TAX_YOURS** (22): median −0.161, 6 up and 16 down. Squeeze, Thorn of Amethyst,
  Charitable Levy and Thalia move toward 0 (noncreature taxes: limited's kind mix);
  Defense Grid moves −8.316 → −10.717.
- **Newly unsized**: Avatar Aang (an amount above 4), Disruptor Flute and Curse of Silence
  (holds), Accursed Witch // Infectious Curse (an Aura on a player).
- **Played cards (Commander)**: every part sized 128 → 137, partly 13 → 6, nothing sized
  117 → 115.

**The twenty largest, and the absurd beside their text, for the owner (legal cards):**
- TAX_THEIRS:
  - Defense Grid 38.46 (its exception dropped: pinned known wrong);
  - The Five Stages of Grief 20.88: chapter I's "until your next turn, noncreature spells
    cost {2} more" is read as a static on every spell. Its duration and narrowing are
    dropped by the link (phase's Saga chapter); TAX_YOURS −5.50;
  - Monastery Siege 17.19: "Spells your opponents cast that target you or a permanent you
    control cost {2} more"; the "target" narrowing is dropped, so every spell at the mode
    value;
  - Kaervek's Torch 14.53 (TAX_YOURS −3.82): "As long as Kaervek's Torch is on the stack,
    spells that target it cost {2} more". The target narrowing is dropped; only the
    stack condition is read, at 0.70;
  - God-Pharaoh's Statue 18.22 and Sphere of Resistance 12.82, as written;
  - Captain Eberhart 8.92 and THEIRS −7.67 ("cards you drew this turn" dropped).
- YOURS:
  - Fortune Teller's Talent 3.643 and Advanced Reconstruction 2.905 ("from anywhere
    other than your hand" dropped);
  - Turri Island 3.129 and Helm 3.069 as written;
  - Chatzuk, Council of the Absolute and The Countering Runner (dropped filters, as
    before).
- THEIRS: Turri Island −11.60, Helm −11.01, Ladies' Knight and Minnea, Planar Tourist
  −7.26: three opponents' savings, kept apart.

### The proof

- Both suites pass under an empty HOME and cache: mtg-utils 17,065 passed and 973
  skipped; deck-forge 3,023 passed.
- One quick comparison against baseline `42e2fc85…` (`quick-verdict.txt`): every
  number, card basic, link fact, lane (35,447 cards, 0 changed) and need page on both
  boards is equal, so nothing the tuner reads moved. Its "PROOF NOT VALID" is the quick
  dump's own (no DONE: no merge proof).
- The standing checks pass (40 PASS, 0 known fail, 0 fail; c PASS:
  `standing-checks.txt`).
- 18 mutations, each failing its test (`mutations.txt`).

### BEFORE ANYTHING READS THIS NUMBER (rewritten for what is now true)

1. FIRST, the kind mix and the colour.
   - The kind rates are limited's, a creature-heavy mix, CARRIED to Brawl and Commander.
     With no deck, a noncreature or instant-and-sorcery reading is LOW there (Thalia
     −0.995, Goblin Electromancer 0.574) and a creature reading HIGH (`KIND_MIX`).
   - Colour reads the deck's own share with `deck=`. With none it reads the stand-in,
     limited's two-colour decks: about half, so LOW for a mono-coloured deck (Ruby
     Medallion 1.262; with a deck it reads 1.84 to 2.76).
   - The next step is a TYPE kind's share from the deck's own spells, as colour does now
     (one decision a slice: not built here).
2. Commander's round: YOURS reads one opponent's turn of your casts a round, carried
   from limited (`ONE_OPPONENT_TURN`, likely low). THEIRS is three opponents on limited's
   two-player rates (`OPPONENTS_CARRIED`), and a floor on your turn (`THEIRS_FLOOR`).
3. Settle odd offer 3 (net or apart). As built, apart: Helm YOURS 3.069, THEIRS −11.014
   on Commander. The other reading, the reviewer's net per opponent (YOURS − THEIRS /
   opponents): −0.60 on Commander (3.069 − 3.671), −0.60 on Brawl (2.659 − 3.255) and
   −0.56 on limited (2.343 − 2.903). A plain sum (−7.9 on Commander) treats three
   opponents' mana as one player's.
4. The dropped filters read as every spell, now on the opponents' side as well:
   - Defense Grid (pinned);
   - The Five Stages of Grief and Monastery Siege (each a tree-row slice later; below);
   - Captain Eberhart, Fortune Teller's Talent, Advanced Reconstruction, Council of the
     Absolute, The Countering Runner, Chatzuk.
5. The narrowings no kind measures stay on the carried cast-trigger groups, STATED: a
   creature type, the Nth spell, a zone, two kinds together.
6. ABILITIES unsized; counted amounts unsized; an amount above 4 unsized.
7. The measurement's own limits: held copies only, selection (a reducer's deck casts more
   of its kind), and casts a reducer makes possible, all unread.

### What stays known wrong

- Defense Grid: its "except during its controller's turn" dropped; pinned. TAX_THEIRS
  38.456 on Commander (the reviewer's 38.5), TAX_YOURS −10.717.
- The Five Stages of Grief, TAX_THEIRS 20.881 (TAX_YOURS −5.502). Its text: "I Denial —
  Until your next turn, noncreature spells cost {2} more to cast." Phase gives chapter I as
  a static with no "until your next turn" duration and no noncreature narrowing, so the
  link reads every spell on every turn the Saga is out. A `misparsed_shapes` row, a slice
  later.
- Monastery Siege, TAX_THEIRS 17.192. Its text: "Dragons — Spells your opponents cast that
  target you or a permanent you control cost {2} more to cast." The "that target you or a
  permanent you control" narrowing is dropped (phase has a `Targets` form: Accursed Witch's
  link carries one), so every spell, at the mode's condition value. A tree row, a slice
  later.
- Tithe Taker's abilities link reads whose "each" (symmetric), where its text says "your
  opponents": from an older slice. Abilities are unsized, so no number moves.
- A spell // land modal double-faced card counts as a land in a deck's colour share (its
  type line holds Land), neither spell nor colour (ten Shatterskull Smashing give no
  spells, so Ruby Medallion falls back to the no-deck 1.2624).
- Teferi's Contingency's perpetual tax reads whose yours (its perpetual grant falls on
  the countered spell's controller).
- The other dropped filters in list item 4 above.
- Blood Funnel's drawback.
- Aang's five shards (now unsized).
- The colour stand-in's other-turn casts are unread (a floor).
- `this_turn` and `next_spell` one-shots keep their earlier reading.

### The list for the owner (the review's wording)

- With no deck, a noncreature tax reads low and a creature reducer high, because the kind
  mix is limited's. Thalia −0.995 on Commander; Goblin Electromancer 1.799 → 0.574.
- Ruby Medallion reads 1.26 with no deck (the stand-in is a two-colour deck's red, your own
  turns only). With a mono-red deck it reads 3.07.
- Helm gives three opponents 11.0 mana against your 3.07: about −0.6 per opponent.
- Absurd until fixed:
  - Defense Grid TAX_THEIRS 38.5 (pinned as known wrong);
  - The Five Stages of Grief 20.9 (a one-turn chapter read as static, with no
    noncreature narrowing);
  - Monastery Siege 17.2 ("that target you" dropped);
  - Kaervek's Torch 14.5 (a sorcery read as a permanent; held since `5d870d86`);
  - Sparks Ablaze YOURS 2.62 ("the next planeswalker spell" read as every spell, every
    turn; also held since `5d870d86`).
- Before the deck fix (`71f6afb5`), a transform card in your deck was no colour for Ruby
  Medallion and its kin. The deck's colour share now asks `card_colours.card_colours`.

### After the review (the review of slice 2, `drafts/review-cost-number-2.md`)

- **The deck's colour share** (`71f6afb5`): it read a record's own `colors`, so a transform
  card was no colour (ten Kruin Outlaw gave Ruby Medallion 0.0 where ten Shock gave
  3.069). It now asks the shared `card_colours.card_colours` (a double-faced card's front
  face). A test with Kruin Outlaw in the deck fails under the old read. No census card
  moves (the census reads no deck).
- **A static line of an instant or sorcery** (`5d870d86`): the hold (c) above; three cards
  move, each to unsized.
- **Words:**
  - `ON_A_PLAYER` now says "the change's spells are those cast by, or targeting, the
    enchanted player" (Infectious Curse taxes nothing);
  - `NO_OPPOSING_CASTS` now says "unsized: the opponents' casts of this kind are
    unmeasured" (there is an opposing rate; what is missing is the kind);
  - `ONE_OPPONENT_TURN` is dropped on the colour stand-in, which reads no opponent turn;
  - `CostLink.on_a_player`, its test and this text cite CR 702.5d.
- 4 more mutations, each failing its test (`mutations-round.txt`).

### Coverage

What newly counts:
- the opponents' parts are sized (19 TAX_THEIRS and 9 THEIRS cards on the whole bulk),
  so a tax on opponents alone of a measured kind leaves Z;
- the colour reducers are measured through the stand-in.

The status words: measured on limited; carried on Brawl, the query's board (so every
newly sized part is noted "carried"). The census's coverage query (a full `--noneeds`
dump of this tree against the baseline, `coverage-summary.txt`): nonland covered 33.5%
of cards (3,730) and 39.3% of play weight. Four cards change class (0.09% of play
weight):
- partly → covered: God-Pharaoh's Statue; Thalia, the Survivor;
- unread → partly: Paladin Class;
- covered → partly: Curse of Silence (held: it counted as covered on a value known
  wrong).

A tax on opponents of two kinds at once stays a Z with its word (13 played cards:
Elite Spellbinder, Aven Interrupter).

### Merged (2026-12-16)

- The independent review (`drafts/review-cost-number-2.md`) with nine hand recomputations
  from the file, each equal to the code's (Commander, no deck: Ruby Medallion 1.262;
  Lodestone Golem -1.865; Thalia, Guardian of Thraben -0.995; Sphere of Resistance -3.572;
  Highspire Bell-Ringer 0.736; Goblin Warchief 0.736; Helm of Awakening 3.069 and THEIRS
  -11.014; Grand Arbiter Augustin IV's tax on opponents 8.436, Brawl 2.985; Racers'
  Scoreboard 1.785), and its verification of the fix round, by a reviewer who did not write
  the slice: NOT YET (a deck's colour share read a double-faced card as no colour; an
  instant's or sorcery's static line was read over a stay), then MERGE AFTER TEXT FIXES,
  the wording and a permanent-face test applied.
- The coordinator's G191: the measurement supersedes the first review's ranges, which
  rested on assumed cast rates (judged fair by the reviewer).
- The owner's decision of 2026-12-16: a symmetric effect keeps its parts apart (yours;
  theirs), never netted into one figure (Helm of Awakening's two parts stand as built).
- The measurement behind the file (`impact/own-cast-rates/`): planned, its plan
  independently checked, run (two known answers that stopped it were ruled by the check's
  author; the coordinator's G189 on face-down casts), and its figure re-derived blind and
  equal (0.597104 = 10,071,839 of 16,867,816).
- The merge gate on `db7140c9` (on main `91cee327`): the whole pool compared with main's
  baseline: no number, link fact, link value, lane or need page moved on any of 35,447
  cards (no scoring run; the cost family is not in the proof kit's link-facts dump: its
  facts are compared by the census before and after); the source stamp equal; CI's checks
  passed.
- Coverage (`proof-kit coverage --summary --against` main's baseline, the rows made with
  this slice's own kit): 40.0% of played nonland weight covered by a number, as before;
  six cards change class: Curse of Silence, Sparks Ablaze and Stonehide Ancient // Warning
  Tremor leave covered (held: each counted on a value known wrong), God-Pharaoh's Statue
  and Thalia, the Survivor enter it; carried inputs 0.3 to 0.9 points of the covered
  weight, stated 22.8 to 22.1.
- Nothing reads `mana_saved`.

