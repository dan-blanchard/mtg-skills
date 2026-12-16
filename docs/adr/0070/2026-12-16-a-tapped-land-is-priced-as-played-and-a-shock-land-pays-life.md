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

**The file** (`data/tapped_land_price.json`, re-pinned, sha256 `bd10c47b…216f`). It is
written by `tapped_land_inputs.py` from the same run outputs, and now holds:
- `read` `as_played`;
- `tapped_drop_share` q(t): the K1 tapped-land drops on the held-out cut, by own turn
  1..20, over their sum (q(1) 0.3838, q(2) 0.0794, q(3) 0.0825, q(4) 0.0943, …).

Every measured figure is as before; the known answer use(4) = 0.612784 is unchanged.

**The as-played price** (`mana_impact.tapped_entries_price`, `TAPPED_PRICE_READ`
`as_played`, read when a price is computed, no longer bound at import).

For a land that ALWAYS enters tapped (key `ALWAYS`):

    price = - sum_t q(t) x as_played(t)

| input | what it is | status |
|---|---|---|
| q(t) | the turns tapped lands were really played on | measured on limited, carried to Brawl and Commander |
| as_played(t) | of tapped-land drops on own turn t, the share spending every mana the other lands made (two turns), the held-out cut | measured on limited, carried |
| own turn 1 | the file's as-played is 1 by construction (L(1) - 1 = 0); the number reads use(1) = 0.2416, the forced share | stated, the ceiling |

The price is -0.3397 mana on every board; it would be -0.2469 with turn 1 read at 0.

The weights are q(t), not P(t). As-played is what tapped lands cost on the turns players
chose, so it belongs with those turns (the review, C). The forced price, use(t) over P(t),
the spread of every land drop, is the no-choice ceiling. It stays computable
(`read="use"`) and is printed beside every value below.

**A conditional land: STOPPED, unsized.** The as-played share was measured only on lands
that always enter tapped. A conditional land's tapped drops are not that kind of card
(decision 13), and the run's tables cannot answer for them:
- the per-set `agg` tables give a kind's `asp` over its met and unmet drops pooled;
- the `cond` tables hold no spending.

The proposed formula, which does not multiply the chance twice:

    price_k = - sum_t r_k(t) x (1 - u_k(t)) x a_k(t)

| input | what it is | in the file? |
|---|---|---|
| r_k(t) | the kind's own drops by own turn, as played | yes (`conditional.drops_by_turn`) |
| u_k(t) | the kind's measured untapped share on those drops | yes |
| a_k(t) | the as-played share on the kind's own UNMET (tapped) drops | NO: one more pass of `tl.py` |

The proposal with K1's as_played(t) standing in for a_k(t), shown and NOT built:

| land | proposal | forced ceiling, limited |
|---|---|---|
| check land | -0.0781 | -0.1023 |
| fast land | -0.1602 | -0.2483 |
| slow land | -0.0587 | -0.1504 |
| reveal land | -0.1817 | -0.2338 |
| Den of the Bugbear | -0.2049 | -0.3582 |

Until then, every land whose tapped entry has a condition or a rule carries
`mana.AS_PLAYED_WORD` and reads 0 as played. That is the check, fast, slow, reveal and
creature lands, the bond lands, Starting Town, the starting-player lands and the 26 lands
read as always tapped.

**The shock land's life** (`life.ENTRY_PAYMENT`, `life_impact.entry_payment`). The rules:
- CR 119.4: a player may pay life "only if their life total is greater than or equal to the
  amount of the payment", and "the payment is subtracted from their life total";
- CR 614.1d: the payment is a replacement effect.

The link:
- one `pay` link of surface `replacement` per land-drop face whose tapped entry the player
  may skip by paying life (`reads.life_to_enter_untapped`: a `MayCost` replacement whose cost
  is a fixed `PayLife`, the amount read from the tree, and whose decline taps the land);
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
tapped-land-number-2/census.txt`): 26 cards, all played.

| cards | life paid | life a game, limited / Brawl / Commander |
|---|---|---|
| the ten shock lands (Hallowed Fountain, Watery Grave, Godless Shrine, Steam Vents, Sacred Foundry, Breeding Pool, Stomping Ground, Blood Crypt, Temple Garden, Overgrown Tomb) | 2 | -1.0172 / -1.0059 / -0.9752 |
| The Black Gate and 15 modal double-faced lands (Witch-Blessed Meadow, Fell Mire, Soporific Springs, Agadeem, the Undercrypt …) | 3 | -1.5258 / -1.5089 / -1.4628 |

No nonland has the shape. The life number moved on 25 of the 26: Disciple of Freyalise //
Garden of Freyalise reads its front face's gain, the better face (the shared summing
rule). It moved on no other card of the bulk.

**The census** (`census.txt`; scripts beside it). 690 lands have a link.
- **As played:** 490 are sized at -0.3397 on every board. They are the lands that always
  enter tapped, less 18 bounce lands at 0 with their word. Played: 280 lands, 15.01% of land
  play weight. The other 200 read 0.
- **Forced ceiling:** unchanged from the first slice (a Guildgate -0.5086 / -0.5030 /
  -0.4876).
- **`mana_made`** moved on 645 cards, every one with a link, all toward 0. A K1 land moves
  from the forced to the as-played price; a conditional land moves to 0.

**Hand values** (`hand-values.txt`: by hand from the file and the boards' `land_drop` and
`reaches`, not the number's code; the code equal to six places). As played on every board,
with the forced price beside on limited / Brawl / Commander:

| land | as played | forced (the ceiling) |
|---|---|---|
| Azorius Guildgate | -0.3397 | -0.5086 / -0.5030 / -0.4876 |
| Glacial Fortress (check) | 0, its word | -0.1023 / -0.1012 / -0.0936 |
| Spirebluff Canal (fast) | 0, its word | -0.2483 / -0.2447 / -0.2517 |
| Deserted Beach (slow) | 0, its word | -0.1504 / -0.1491 / -0.1362 |
| Port Town (reveal) | 0, its word | -0.2338 / -0.2306 / -0.2303 |
| Raging Ravine (creature land) | -0.3397 | -0.5086 / -0.5030 / -0.4876 |
| Den of the Bugbear | 0, its word | -0.3582 / -0.3538 / -0.3513 |
| Hallowed Fountain | mana 0; life -1.0172 / -1.0059 / -0.9752 | 0 |

The review asked what the Guildgate's as-played price is on q(t): -0.3397. It was -0.3804
on P(t).

**The proof.** Everything below is in `~/mtg/tuner-work/cause-graph/impact/tapped-land-number-2/`.

- **Code checks.** Lint, format and `uvx ty check src/` are clean.
- **The read is unchanged.** The whole-bulk `enters_untapped` proof was re-run
  (`read_proof.txt`): 354,470 answers, 0 differences, the outputs byte-identical (the first
  slice's digest).
- **Suites.** Whole mtg-utils suite: 17,196 passed, 973 skipped. One proof-kit
  lock-interrupt timing test failed under machine load and passed alone. Whole deck-forge
  suite: 3,023 passed. Both ran under an empty HOME and cache.
- **Tests and mutations.** 14 mutations, each caught by its named test (`mutations.txt`).
- **The quick comparison** against baseline `bd63a37f` (`quick-verdict.txt`):
  - "NUMBERS: 35447 cards, 850728 cells; cards moved per value: mana 645";
  - "LINK FACTS: cards differing 182; mana 182" (the conditional lands' new word);
  - "LANES: … changed 0";
  - both need boards "per-card values changed 0";
  - the clean samples differ on 0;
  - "QUICK READING: nothing the tuner reads moved".
- **The life number** is in no dump. The census compares it on every card of the bulk: it
  moved on the 25 shock and 3-life lands and on no other card.
- **The standing checks** (`standing-checks-46fcd374.txt`): a/b PASS (40), c PASS.

**BEFORE ANYTHING READS THIS NUMBER.**
- The as-played figure comes from limited decks with one to three tapped lands. A deck with
  many cannot always find an idle turn, so its cost drifts toward the forced price: a
  per-deck reading for plan value, later.
- The unit is mana that had a use, while the rest of `mana_made` counts mana MADE. Until
  rocks and ramp are scaled by a measured use share, the two are never added (the owner's
  decision 3).
- q(t), as_played(t) and use(t) are limited's, carried. On Commander, the owner's decision
  14 asks for its own timing, which is unmeasured for tapped drops.
- Turn 1 reads the forced share (stated). A conditional land reads 0 until the next pass.

**What stays known wrong.**
- Every conditional land is unsized as played (the stop above).
- Multiversal Passage ("choose a basic land type. Then you may pay 2 life. If you don't, it
  enters tapped") is a shock land the read misses: its tap is not the `MayCost` decline's
  own. It has no life link and no tapped-entry link.
- The 15 modal double-faced 3-life lands pay in full, though they are spells some of the
  time.
- The first slice's known wrongs stand (Captivating Crossroads, the bounce lands, the
  battle lands' share, the typed-three 'never' lands).

**Coverage.** Run with this tree's kit over a full `--noneeds` dump
(`coverage-summary.txt`), against `bd63a37f`.

- **Lands:** 117 cards changed class (21.65% of land play weight).
  - +10 covered (7.14%): the shock lands, whose replacement is now A by the life number,
    input stated.
  - -105 (14.46%): the conditional lands, whose tapped entry is unsized as played (Deserted
    Beach, Shattered Sanctum, Shipwreck Marsh, Arena of Glory, Castle Garenbrig).
  - Net: -7.32% of land play weight.
- **Nonland:** +9 covered (1.00% of nonland weight): the modal double-faced 3-life lands.
- **Lands now:** covered 2.2% / the land drop 54.3% / partly 41.7% / unread 1.8% of cards
  (1.0% / 69.0% / 27.5% / 2.5% of play weight).

The conditional lands return to covered once the run's next pass gives their own as-played
share.
