## Amendment, 2026-12-15: the graveyard-moves family: its links and its number

The design's slice 2 (`~/mtg/tuner-work/cause-graph/drafts/design-zone-moves.md` §3.2,
§4) has two parts. `links/graveyard_moves.py` gives one `GraveyardLink` per way a card's
own text moves cards out of a graveyard to exile or a library, or keeps them from one.
`links/graveyard_impact.py` gives its number, `graveyard_cards_moved(card, board)`, in
CARDS. The owner's decision of 2026-12-15 ("THE ZONE MOVES: THREE DECISIONS", item 3):
graveyard hate's number counts the cards it removes from an opponent's graveyard,
events on the measured graveyard supply, its WORTH STATED and counted apart. So the
number states no worth. **Nothing reads the links, the views or the number**: no lane,
row, need page, swap or other family's number moves (the quick comparison, below).

Two small enters fixes came first, one commit (the verifier's finds after the enter fix
slice):
- an enter link's `count` reads a target choice's `multi_target` only, never an earlier
  move's (Back for Seconds' put "instead of putting it into your hand" moves one card);
- a dig is pinned into `puts_from_library` (Collected Company).
- Back for Seconds' from-hand reading stays listed.

**The rules**, looked up with `rules-lookup` (the 2026-06-19 Comprehensive Rules):

- CR 404.1: "A player's graveyard is their discard pile."
- 406.1: "The exile zone is essentially a holding area for objects."
- 400.3: "If an object would go to any library, graveyard, or hand other than its
  owner's, it goes to its owner's corresponding zone."
- 400.7: a card that changes zones is a new object.
- 701.24a: "To shuffle a library … randomize the cards within it."
- 614.1a: "Effects that use the word 'instead' are replacement effects."
- 614.6: "If an event is replaced, it never happens. A modified event occurs instead".
- Costs, not links: 702.66a (delve: "you may exile a card from your graveyard rather than
  pay that mana"), 701.59a (collect evidence: "exile any number of cards from your
  graveyard"), 701.61a (forage: "Exile three cards from your graveyard or sacrifice a
  Food").

**The link** (`GraveyardLink`):
- `event`: `leaves` (cards move out of a graveyard) or `never_reaches`. A replacement
  exiles a card instead of a graveyard (Rest in Peace's static half, Leyline of the Void,
  Gisa's die replacement): by 614.6 the move to the graveyard never happens, so no card
  leaves one.
  - One link type carries both. They answer the same graveyard, but they are different
    events and the number counts them differently: the cards there, or the cards that
    would have arrived.
  - A replacement of the card's own fate (`valid_card` the card itself) is no link.
- `zone_whose`: `yours`; `theirs` (each opponent's where `per_player`); `target_player`
  (a player its controller picks); `any` (a card from any graveyard); `each` (each
  player's own); `all` (every graveyard). It is read by the shared filter reads: the
  owner and controller, the wrapper's player scope, the instruction's `actor`, the
  trigger's player for a watched card (`reads.triggering_actor_side`), and its owner's
  graveyard on the card's own trigger (CR 400.3).
- `reach` and `amount`: `one`, `up_to` N (a target choice's `multi_target`), `all` (a
  whole graveyard).
- `what` (card types) and `narrowed` (the removal links' tokens).
- `to`: `exile`, `library`, `library_top` or `library_bottom`.
- `random` and `targeted`.
- `then`: the same ability's other instructions, NAMED, never re-read. A play, a copy,
  a counter or a token is its own family's link (the design's G2/G3 plays belong to the
  card family's `play` route, a later slice).
- `delivery`, `repeatable` (a once-an-object own move does not repeat:
  `reads.triggers_once_an_object(own_moves=True)`), the use facts and the terms record's
  facts. A link with no record raises: none on the bulk.

Kept apart from its neighbours by the destination, all sharing the origin:
- to the battlefield: the enters family's;
- to a hand: the card family's `to_hand`;
- to exile or a library: this family's.
- A COST's exile from your graveyard (delve, escape, "Exile a card from your graveyard:")
  is the terms record's payment (`supplies.cost_spend`, `graveyard`). It is no
  instruction and gets no link and no number: the family reads instructions and
  replacements only.

**The roster gate** (`test_links_graveyard_moves::test_every_phase_effect_is_classified`):
- 3 read: `ChangeZone`, `ChangeZoneAll`, `PutAtLibraryPosition`.
- 21 unread, each with why: an unparsed clause; a grant for a while; collect evidence
  and forage, almost always costs; haunt's own exile; digital-only instructions; copies
  and control changes.
- 217 none.

**Three views** (`labels.py`), read by nothing:
- `hates_graveyards`: the link can remove an opponent's graveyard cards (zone theirs,
  target player, any, each or all).
- `exiles_own_graveyard`: leaves, to exile, yours.
- `refills_library`: leaves, to a library, a zone that can be yours.

**The number** (`graveyard_cards_moved`), per seen copy, in cards. Its parts are kept
apart:
- THEIRS: opponents' graveyards, added over the opponents a use reaches. A target
  player's and any graveyard's are read as an opponent's, an aimed use.
- YOURS: your own, by an effect.
- EVERYONE'S: all graveyards, per player.

How each use is sized:
- A one-card use moves one card (the most for "up to N"), never more than the graveyard
  holds on its turn.
- A whole-graveyard use moves the graveyard's accumulated size on your turn t:
  Σ_{k≤t} `Board.graveyard_per_turn` (1.04 a round on Commander, 1.09 on Brawl, limited's
  by turn).
- A continuing replacement counts the cards that would have arrived, each round the card
  is out (`impact.turn_weights`). Its flow is that board input for every card, or
  `Board.your_deaths` for creatures alone (0.473 a round on Commander, 0.202 on Brawl: a
  lower bound for "a creature card from anywhere").
  - Any other kind (a colour, "nontoken") is unsized and listed: Kalitas, Draugr
    Necromancer, The Darkness Crystal, Rayami.
  - THEIRS is counted over the opponents.

How often, and the sum:
- The life number's machinery, read through the use facts every family's link carries:
  `life_impact.uses` (over `impact.use_turns` and `paced`), the count-once ceiling
  `life_impact.reading`, `life_impact.chance` (the delivered share 0.95; the condition
  value 0.70).
- A static replacement takes no delivered share.
- A card's links are added within an ability unit, the best of its modes, then summed by
  `impact.best_by_ability`.
- No number is typed in. No shared summing or use-rate code was touched: every other
  family's number is bit for bit (the quick comparison's numbers and link values).

Inputs:
- `graveyard_per_turn` and `your_deaths`: MEASURED for your own graveyard (E25 on
  limited, E24 fit on Brawl and Commander); CARRIED where they are read for an opponent's
  or every player's (your graveyard's rate read for theirs: `graveyard_impact.input_status`).
- The delivered share and the condition value: as `data/general_inputs.json` states them,
  carried to this family.

**The census** (the whole bulk; `~/mtg/tuner-work/cause-graph/impact/graveyard-moves/census.py`,
output in `census/`):
- 674 links on 644 cards (618 legal); 0 loose, 0 errors.
- By event: leaves 633, never_reaches 41.
- By zone: any 249, yours 218, all 76, target_player 64, theirs 61, each 6.
- By reach: one 313, all 194, up_to 167.
- By destination: exile 518, library 75, top 49, bottom 32.
- Views: `hates_graveyards` 432 cards (416 legal), `exiles_own_graveyard` 114,
  `refills_library` 127.
- The number on Commander, legal cards:
  - THEIRS nonzero on 337, median 0.89, p90 5.57, max 10.90;
  - YOURS on 203, median 0.86, max 12.16;
  - EVERYONE'S on 72, median 5.83, max 9.00.
- The twenty largest are in `census.txt`: Séance, Death in Heaven, Web of Inertia,
  Leyline of the Void, Rest in Peace, Dauthi Voidwalker, Anafenza, S.S. Botany Bay,
  Sanctifier en-Vec, Valgavoth, the Eldrazi shuffles. No legal card with a link reads
  zero.

The design's G units (`split_units.csv`; `census/units.txt`):

| sub-kind | core | kin and other |
|---|---|---|
| G1 | 57 / 59 | 75 / 75 |
| G2 | 23 / 23 | 20 / 20 |
| G3 | 7 / 7 | — |
| G4 | 13 / 13 | 7 / 7 |

The two unlinked are phase misparses: Erebos's Intervention's "exile target card from a
graveyard" mode typed with an `Any` target and no origin, and Ashiok, Nightmare Weaver's
−10, whose "from all opponents' hands and graveyards" phase drops. Both are listed.

**The lane key against the view.** No `graveyard_hate` key exists. The nearest are
`graveyard_matters|opponents|` (468 cards) and `opponent_exile_makers|opponents|` (65).
Forty cards were read from text (`census/lane-sample-texts.txt`).

- `graveyard_matters|opponents|` against `hates_graveyards`:
  - Key, no view (308): the key is "opponents' graveyards matter", not hate. Of the
    twenty read:
    - 7 fill an opponent's graveyard (Coerced Confession, Bamboozle, Cellar Door,
      Angrath's discard);
    - 4 reanimate from it, the enters family (Dredge the Mire, Crime // Punishment,
      Assimilate the Wounded, Balthor);
    - 2 watch it (Compost, Cruel Calculations);
    - 2 exile from a library or hand (Elkin Lair, Etali);
    - 1 the stack (Aven Interrupter);
    - 4 graveyard moves this family misses (Clear, the Mind's and Archival Whorl's
      shuffles, Eradicate's search-and-exile, Endless Detour's card in a graveyard): gaps
      for the backlog.
  - View, no key (272): the twenty read are all graveyard hate the key does not hold
    (Decompose, Cremate, Cling to Dust, Deathrite Shaman, Digsite Conservator).
- Every `opponent_exile_makers|opponents|` card is in the view (0 key-no-view). The view
  is wider (367 more).

**Hand recomputations** (mine, from each card's text and the board's inputs named one by
one; `hand.py`). Inputs: delivered share 0.95; `graveyard_per_turn` 1.04 / 1.09;
opponents 3 / 1; `your_deaths` 0.473 / 0.202.

| card | text | board | hand reckoning | range | code |
|---|---|---|---|---|---|
| Cremate | "Exile target card from a graveyard. Draw a card." | Commander | cast in 0.80–0.90 of games × 1 card × 0.95 | 0.76–0.855 | 0.817 |
| Cremate | | Brawl | same | 0.72–0.85 | 0.765 |
| Ghost Vacuum | "{T}: Exile target card from a graveyard" | Commander | out about 2 to 3.5 turns, a card a turn, × 0.95 | 1.5–3.5 | 2.325 |
| Bojuka Bog | "exile target player's graveyard" | Commander | played on turns 3–7: size 1.04 t, × 0.89 of games played × 0.95 | 2.6–6.2 | 4.488 |
| Leyline of the Void | "If a card would be put into an opponent's graveyard from anywhere, exile it instead." | Commander | 1.04 × 3 opponents × 3.41 rounds out | 10.5–10.8 | 10.631 |
| S.S. Botany Bay | "{T}: Each opponent exiles a card … You may exile a card from your graveyard." | Commander | 2.18 uses × 1 card × 0.95: THEIRS × 3 opponents, YOURS × 1 | THEIRS 6.0–6.4, YOURS 2.0–2.2 | 6.212, 2.071 |
| S.S. Botany Bay | | Brawl | 1.88 uses × 0.95, one opponent | 1.7–1.9 each | 1.790, 1.790 |

All are inside their ranges.

**ABSURD NUMBERS** (mine, each with its cause; the backlog):

1. Death in Heaven 10.90 THEIRS: one graveyard exiled whole twice (chapters I and II),
   each at its full accumulated size. The second takes only what came since.
2. Séance 12.16 YOURS: four upkeeps a round against 1.04 cards a round. A repeated exile
   is not depleted, and creature cards are no share of the flow. An upper bound. (A
   supply cap at the last use's graveyard size bound nowhere, so it was removed.)
3. Web of Inertia 10.83 THEIRS: the opponent's own optional exile, a price they pay to
   attack, read as hate on each opponent's turn.
4. Sanctifier en-Vec 7.74 and Anafenza, the Foremost 8.49: phase drops the colour and the
   creature from the replacement's `valid_card`, so each reads every card, as Rest in
   Peace does.
5. Leyline of the Void 10.63: counted from its cast turn (mana value 4). Its opening-hand
   arrival at turn 0 is unread, an under-count.
6. Gaea's Blessing's and Scavenging Ooze's "target player" / "a graveyard" are read as
   an opponent's (aimed), though both are as often used on your own.
7. Relic of Progenitus: its repeatable {T} exile (2.32) is dropped by the shared
   summing rule. The sacrifice ability that ends the card (4.49) is weighed as its
   alternative.
8. A whole-graveyard exile repeated reads once (the count-once ceiling's "an amount
   counted off the board").

**The proof.**
- Thirteen tests through the public `graveyard_cards_moved` and the links
  (`test_links_graveyard_moves.py`).
- Seventeen scripted mutations, every one failing its test (`graveyard-moves/mutate.py`,
  `mutations.txt`).
- The two enters pins, each failing under its mutation (`enter-pins-mutations.txt`).
- `test_links_terms`' reader gate names `links.graveyard_moves`.
- The quick comparison against main's baseline `504513d5…`: nothing the tuner reads
  moved (`quick-verdict.txt`).

**What stays known wrong** (the backlog):
- The absurd numbers above.
- Erebos's Intervention, Ashiok's −10, Clear, the Mind, Archival Whorl, Eradicate,
  Endless Detour (no link).
- Replacements of a narrowed kind are unsized.
- The G2/G3 plays are the card family's later route.
- Back for Seconds' from-hand enter link.

**Odd offers (both readings; nothing decided).**

1. *"Target player's graveyard" and "a card from a graveyard"*:
   - (a) as built: THEIRS (aimed at an opponent);
   - (b) split by a measured share of self-targeting.
2. *Rest in Peace's "exile all graveyards"*:
   - (a) as built: EVERYONE'S per player, so a symmetric hate reads apart;
   - (b) THEIRS over the opponents plus YOURS.
3. *A replacement as this family*:
   - (a) as built: an event of its own kind, `never_reaches`, in the same module;
   - (b) a family of its own.
4. *Web of Inertia's opponent-chosen exile*:
   - (a) as built: THEIRS;
   - (b) the opponent's own cost, no number.
5. *An "ends the card" ability's exile weighed against the card's repeatable one by the
   shared summing rule* (Relic of Progenitus):
   - (a) as built;
   - (b) both added.

**BEFORE ANYTHING READS THIS NUMBER:**
- fix the double count of one graveyard (absurd 1);
- deplete repeated exiles against the flow (2);
- read the opponent's own choice (3);
- fix the two replacements phase misreads (4);
- read the opening-hand arrival (5);
- settle odd offers 1 and 5;
- measure the opponents' graveyard flow, now carried from yours;
- STATE the worth per card (the owner's decision: counted apart).
