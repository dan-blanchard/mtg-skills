## Amendment, 2026-12-16: a tapped land is priced as played, and a shock land pays its life

The follow-up to "the price of a land entering tapped". It builds two of the owner's
decisions of 2026-12-16 (the rulings digest, "THE OWNER'S THIRTEEN DECISIONS OF THE
MORNING"):

1. "A TAPPED LAND'S PRICE IS THE AS-PLAYED ONE ('As played'): what tapped lands were
   measured to cost on the turns players really played them (a tapped dual -0.38), weighted
   by those turns; the forced price (-0.51) printed beside as the ceiling."
2. "A SHOCK LAND PAYS 2 LIFE WHEN THE MANA HAS A USE and never loses mana: the life number
   counts 2 life times the measured share of land drops with a use (about 1.0 life a game a
   shock land)."

It also applies decision 13 ("a figure is used only for the kind of card it was measured
on"). Nothing reads `mana_made` or `life_moved`, so no lane, row, need page or swap moves.
The review of the first slice (`drafts/review-tapped-land-number.md`, C, D and J) set how
the as-played price must be read.

**The file** (`data/tapped_land_price.json`, re-pinned, sha256 `9a6d26e2…05c9`). It is
written by `tapped_land_inputs.py` from the run's own outputs, and now holds:
- `read` `as_played`;
- `tapped_drop_share` q(t): the K1 tapped-land drops on the held-out cut, by own turn
  1..20, over their sum (q(1) 0.3838, q(2) 0.0794, q(3) 0.0825, q(4) 0.0943, …);
- `conditional_as_played`, from the run's section 8 (`conditional_played.csv`, sha256 in
  `provenance`), per conditional kind:
  - its tapped share T_k (tapped drops over drops, on the cut);
  - by own turn, r_k(t) (the turn mix of its TAPPED drops) and a(t), the as-played share the
    number reads, each cell marked.

The known answers: use(4) = 0.612784, unchanged; and a_k(4) for the life-total lands =
15,514 of 29,648 = 0.523273, re-derived blind and equal
(`rederive-tapped-conditional/answer.txt`, which prints it rounded up, 0.523274). The script
asserts both.

**The as-played price** (`mana_impact.tapped_entries_price`, `TAPPED_PRICE_READ`
`as_played`, read when a price is computed, no longer bound at import).

- **A land that always enters tapped** (key `ALWAYS`): `price = - sum_t q(t) x as_played(t)`.
- **A conditional kind with measured rows** (`card_classify.as_played_row`):

      price_k = - T_k x sum_t r_k(t) x a_k(t)

| input | what it is | status |
|---|---|---|
| q(t) | the turns unconditional tapped lands were really played on | measured on limited, carried to Brawl and Commander |
| as_played(t) | of those drops on own turn t, the share spending every mana the other lands made (two turns), the held-out cut | measured, carried |
| T_k | the kind's share of drops that entered tapped | measured, carried |
| r_k(t) | the turn mix of the kind's TAPPED drops | measured, carried |
| a_k(t) | the as-played share on the kind's tapped drops on own turn t | measured, carried |
| own turn 1, every kind | the as-played share is 1 by construction (L(1) - 1 = 0); the number reads use(1) = 0.2416, the forced share | stated |

**Why this form.** Its inputs are all the run's own section-8 rows, on one cut. The other
form the runner offers, `- sum_t q_k(t) x (1 - u_k(t)) x a_k(t)`, is the same number on the
same cut, since q_k × (1 − u_k) = T_k × r_k. But it would invite reading u_k from the board's
chance (`card_classify.untapped_on`, section 1b, over every drop), a second population.
r_k(t) already holds the chance of entering tapped, so (1 − u) is never multiplied in again.
A land that always enters tapped is the same form with T = 1 and r = q.

**Turn 1 is a stated reading.** The as-played share there is 1 by construction, so the number
reads the forced use(1). The other reading, 0 at turn 1, gives -0.2469 for an unconditional
land (against -0.3397). q(1) is 0.38 of the unconditional tapped drops, and r_k(1) is 0.92
of a slow land's and 0.69 of a check land's, so turn 1 weighs heavily. Turn 1 makes 27% of
an unconditional land's price, 63% of a check land's, 94% of a slow land's and 90% of a
basic-land land's; the fast and creature-land kinds have no tapped drop on turn 1. Their
status is stated (`tapped_entry_status`).

**A thin turn cell** (under 2,000 tapped drops, the run's line) reads the kind's a_k pooled
over its own turns 2..20 (marked "thin" in the file). The run's own merge rule, its pooled
a_k, counts turn 1's by-construction 1: for example 0.934 for the slow lands against 0.164
over turns 2..20. So it is printed beside and not read. A kind under 2,000 tapped drops in
all would be unsized; none of the ten measured kinds is.

Two kinds are thin even pooled, but marked and read:
- the slow lands: 1,134 tapped drops on turns 2..20;
- the "unless you control a basic land" lands: 349.

**Which kinds are sized.**
- **Ten conditional kinds read their own rows:** check (`sub_any`), fast (`other_le`), slow
  (`other_ge`), reveal, the creature lands' "if you control two or more other lands"
  (`if_other_ge`), a basic land, a legendary creature, an Equipment, a Mount or Vehicle, and a
  player at 13 or less life.
- **These have no row and read 0** with `mana.AS_PLAYED_WORD` (the owner's decision 13):
  - the battle lands;
  - the bond lands;
  - Starting Town;
  - the starting-player lands;
  - the 26 lands whose condition is read nowhere.

The forced price (P(t) × (1 − u(t)) × use(t)) stays computable as the ceiling
(`read="use"`) and is printed beside every value below.

**The shock land's life** (`life.ENTRY_PAYMENT`, `life_impact.entry_payment`). The rules:
- CR 119.4: a player may pay life "only if their life total is greater than or equal to the
  amount of the payment", and "the payment is subtracted from their life total";
- CR 614.1d: the payment is a replacement effect.

The link:
- one `pay` link of surface `replacement` per land-drop face whose tapped entry the player
  may skip by paying life (`reads.life_to_enter_untapped`: a `MayCost` replacement whose cost
  is a fixed `PayLife`, the amount read from the tree, and whose decline taps the land, in
  its own effect or along its `sub_ability` chain);
- keyed to the replacement's unit, read as yours, negative:

      life = - (life paid) x sum_t P(t) x use(t)

The pair differs from the tapped land's:
- **P(t) and use(t) here.** A shock land can enter untapped, so it is never held for an idle
  turn: it is played on any land drop (P(t), the board's land-drop share, stated). Its player
  pays exactly on the drops whose mana had a use: the forced share use(t), measured on
  untapped drops.
- **q(t) and as_played(t) for a tapped land.** That land is held for the idle turns its
  player picks.

Each input's status:
- P(t): stated, limited's land-drop rate on every board;
- use(t): measured, carried.

The shock land's mana link stays 0 with `mana.SHOCK_WORD`, which now says the life is
counted. A paid skip that is no life (Theorist's Sanctum's behold) has `mana.CHOICE_WORD`
and no life link.

**The cards the life link reaches** (`~/mtg/tuner-work/cause-graph/impact/
tapped-land-number-2/census.txt`): 27 cards, all played.

| cards | life paid | life a game, limited / Brawl / Commander |
|---|---|---|
| the ten shock lands (Hallowed Fountain, Watery Grave, Godless Shrine, Steam Vents, Sacred Foundry, Breeding Pool, Stomping Ground, Blood Crypt, Temple Garden, Overgrown Tomb) and Multiversal Passage | 2 | -1.0172 / -1.0059 / -0.9752 |
| The Black Gate and 15 modal double-faced lands (Witch-Blessed Meadow, Fell Mire, Soporific Springs, Agadeem, the Undercrypt …) | 3 | -1.5258 / -1.5089 / -1.4628 |

No nonland has the shape. **Multiversal Passage** ("As this land enters, choose a basic
land type. Then you may pay 2 life. If you don't, it enters tapped"): its replacement is
`MayCost` `PayLife` 2 whose `decline` repeats the basic-land-type `Choose` and taps the land
in its `sub_ability`. The second shape is small: `reads.taps_itself_entering` with
`declinable` now walks the decline's `sub_ability` chain. So the Passage takes the shock
land's life link and mana word; `enters_untapped` never reads the declinable path.

The life number moved on 26 of the 27. Disciple of Freyalise // Garden of Freyalise reads
its front face's gain, the better face (the shared summing rule). It moved on no other card
of the bulk.

**The census** (`census.txt`; scripts beside it). 690 lands have a link.
- **Sized as played:** 594 lands, of which 366 are played (30.48% of land play weight).
- **Unsized:** 36 played lands, no row for their kind.
- **Shock lands and bounce lands:** read 0, each with its word.

Mean as played on every board, with the forced on limited beside:

| kind | as played | forced, limited |
|---|---|---|
| K1 (with the 18 bounce lands at 0) | -0.3277 | -0.4906 |
| check land | -0.0776 | -0.1023 |
| slow land | -0.0748 | -0.1504 |
| fast land | -0.1385 | -0.2483 |
| basic land / matching | -0.2088 | -0.2752 |
| creature land | -0.2076 | -0.3582 |
| reveal land | -0.1938 | -0.2338 |
| life total | -0.2659 | -0.4130 |

`mana_made` moved on 645 cards, every one with a link, all toward 0 (the as-played price is
below the forced on every land). The life number moved on 26 cards and no other.

**Hand values** (`hand-values.txt`: by hand from the file's prices and the run's
`conditional_played.csv` rows read directly, not the number's code; the code equal to the
sixth place). As played on every board, with the forced price beside on limited / Brawl /
Commander:

| land | as played | forced (the ceiling) |
|---|---|---|
| Azorius Guildgate | -0.3397 | -0.5086 / -0.5030 / -0.4876 |
| Glacial Fortress (check) | -0.0776 | -0.1023 / -0.1012 / -0.0936 |
| Spirebluff Canal (fast) | -0.1385 | -0.2483 / -0.2447 / -0.2517 |
| Deserted Beach (slow) | -0.0748 | -0.1504 / -0.1491 / -0.1362 |
| Port Town (reveal) | -0.1938 | -0.2338 / -0.2306 / -0.2303 |
| Raging Ravine (creature land) | -0.3397 | -0.5086 / -0.5030 / -0.4876 |
| Den of the Bugbear | -0.2076 | -0.3582 / -0.3538 / -0.3513 |
| Hallowed Fountain, Multiversal Passage | mana 0; life -1.0172 / -1.0059 / -0.9752 | 0 |

**The proof.** Everything below is in `~/mtg/tuner-work/cause-graph/impact/tapped-land-number-2/`.

- **Code checks.** Lint, format and `uvx ty check src/` are clean.
- **The read is unchanged.** The whole-bulk `enters_untapped` proof was re-run at
  f8118aa1 (`read_proof.txt`): 354,470 answers, 0 differences, the outputs byte-identical.
- **Suites.** Whole mtg-utils suite: 17,200 passed, 973 skipped. One proof-kit
  lock-interrupt timing test failed under machine load and passed alone, as in the first
  round. Whole deck-forge suite: 3,023 passed. Both ran under an empty HOME and cache.
- **Tests and mutations.** 16 mutations, each caught by its named test (`mutations.txt`).
  Among them: the chance multiplied in twice, T_k dropped, turn 1 read at the file's 1, a
  conditional kind read at the unconditional price, and the decline chain cut to its first
  step.
- **The quick comparison** against baseline `bd63a37f` (`quick-verdict.txt`):
  - "NUMBERS: 35447 cards, 850728 cells; cards moved per value: mana 645";
  - "LINK FACTS: cards differing 79; mana 79; loose or errored: 0";
  - "LANES: … changed 0";
  - both need boards "per-card values changed 0";
  - the clean samples differ on 0;
  - "QUICK READING: nothing the tuner reads moved".
- **The life number** is in no dump. The census compares it on every card: it moved on the
  26 shock and 3-life lands and on no other card.
- **The standing checks** (`standing-checks-f8118aa1.txt`): a/b PASS (40), c PASS.

**BEFORE ANYTHING READS THIS NUMBER.**
- The as-played figure comes from limited decks with one to three tapped lands. A deck with
  many cannot always find an idle turn, so its cost drifts toward the forced price: a
  per-deck reading for plan value, later.
- The unit is mana that had a use, while the rest of `mana_made` counts mana MADE. Until
  rocks and ramp are scaled by a measured use share, the two are never added (the owner's
  decision 3).
- q(t), as_played(t) and use(t) are limited's, carried. On Commander, the owner's decision
  14 asks for its own timing, which is unmeasured for tapped drops.
- Turn 1 reads the forced share (stated; -0.2469 for an unconditional land with 0 there).
  The thin cells read their kind's pool over turns 2..20, and two kinds' pools are thin
  (the slow lands, the basic-land lands).

**What stays known wrong.**
- 36 played lands have no as-played row and read 0, each with its word (the owner's
  decision 13), by kind:
  - battle lands (10, "unless you control two or more basic lands"; no drop of the kind in
    the run's 26 sets): Canopy Vista, Cinder Glade, Eclipsed Steppe, Prairie Stream,
    Radiant Summit, Scorched Geyser, Smoldering Marsh, Sodden Verdure, Sunken Hollow, Vernal
    Fen;
  - bond lands (3, "unless you have two or more opponents"): Morphic Pool, Spectator
    Seating, Training Center;
  - starting-player lands (3): Captivating Crossroads, Desert Cenote, Potential Horizon;
  - Starting Town (1, the run's stated kind: no met test);
  - a condition the read places nowhere (19 played of the 26): Argoth, Sanctum of Nature;
    Dedicated, Innovative and Meticulous Commons; Fatehold and Konstrari Annex; Dwarven Mine,
    Gingerbread Cabin, Idyllic Grange, Mystic Sanctuary and Witch's Cottage (three other
    lands of a type); the eight Turbulent lands (an opponent's eight lands).
- The thin-cell rule: a cell under 2,000 tapped drops reads its kind's a_k pooled over turns
  2..20, not the run's pooled a_k, which counts turn 1's by-construction 1 (slow lands 0.934
  against 0.164). The slow lands' (1,134 tapped drops) and the basic-land lands' (349) pools
  are thin even pooled: marked, read.
- The 15 modal double-faced 3-life lands pay in full, though they are spells some of the
  time.
- The first slice's known wrongs stand (Captivating Crossroads, the bounce lands, the
  battle lands' share, the typed-three 'never' lands).

**Coverage.** Run with this tree's kit over a full `--noneeds` dump
(`coverage-summary.txt`), against `bd63a37f` (main).

- **Lands:** 45 cards changed class (8.81% of land play weight).
  - +10 covered (7.14%): the shock lands, covered by the life number.
  - -34 (1.30%): played lands with no as-played row (Starting Town, Mystic Sanctuary,
    Potential Horizon, Prairie Stream, Witch's Cottage …).
  - Multiversal Passage moved from unread to partly.
- **The 105 conditional lands** this follow-up's first round left unsized: 71 came back. The
  34 that did not are listed by kind above; two of the 36 were not covered on main.
- **Nonland:** +9 covered (1.00% of nonland weight): the modal double-faced 3-life lands.
- **Lands now:** covered 2.2% / the land drop 64.0% / partly 32.4% / unread 1.4% of cards
  (1.0% / 82.2% / 14.7% / 2.1% of play weight).

### Merged (2026-12-16)

- The owner's decisions of 2026-12-16 are built: a tapped land is priced as played, the
  forced price beside it as the ceiling (1); a shock land pays its life when the mana has a
  use and loses no mana (2); a kind with no measured row is unsized with its word (13).
- The independent review (`drafts/review-tapped-land-number-2.md`), by a reviewer who did
  not write the slice: the numbers right (eight hand values equal the code's to four
  places; the file's rows equal the run's section 8; three mutations caught; the
  `enters_untapped` read unchanged on 717 lands), NOT YET for four small items, fixed by a
  third agent and verified by the coordinator: the data file re-pinned to the report on
  disk (one line, the hash); a price that reads turn 1's stated `use(1)` is marked STATED
  (27% of an unconditional land's price, 63% of a check land's, 94% of a slow land's); a
  docstring; this file's wording.
- The merge gate on `0a9438f4` (on main `7256b05a`): the whole pool compared with main's
  baseline: `mana_made` moved on 645 cards and the mana link facts on 79, the slice's own;
  no lane and no need page moved (no scoring run: nothing reads `mana_made`); the source
  stamp equal; CI's checks passed.
- Coverage (`proof-kit coverage --summary --against` main's baseline, the rows made with
  this slice's own kit): played lands on the land-drop line 78.6% -> 84.4% of land weight
  (+10 lands covered, 7.14%: the shock lands; -34, 1.30%: the played lands whose kind has
  no as-played row, unsized by the owner's rule); played nonland +11 cards on the land-drop
  line (1.28%: the modal double-faced lands that pay 3 life); by a number 41.8%, unchanged.
- FOR THE OWNER (nothing built): turn 1 reads the forced `use(1)` as a ceiling, marked
  stated (the reviewer: keep it, or measure the share of turn-1 tapped drops made with a
  castable one-drop in hand); 36 played lands stay unsized with their word.
- Nothing reads either number.

