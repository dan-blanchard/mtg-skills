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
- EVERYONE'S: all graveyards, per player. (Fix round 1: gone; every graveyard's is
  THEIRS over the opponents plus YOURS.)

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
  - EVERYONE'S on 72, median 5.83, max 9.00 (before fix round 1, which reads every
    graveyard's as THEIRS plus YOURS).
- The twenty largest are in `census.txt`: Séance, Death in Heaven, Web of Inertia,
  Leyline of the Void, Rest in Peace, Dauthi Voidwalker, Anafenza, S.S. Botany Bay,
  Sanctifier en-Vec, Valgavoth, the Eldrazi shuffles. Eight legal cards with a link
  read zero, each an unsized replacement (listed): Draugr Necromancer, Dryad Militant,
  Kalitas, Traitor of Ghet, Lorcan, Warlock Collector, Rayami, First of the Fallen,
  Samurai of the Pale Curtain, The Darkness Crystal, Valentin, Dean of the Vein.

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
9. "Each opponent's graveyard" read as one opponent's (Soul-Guide Lantern, Dauntless
   Scrapbot, Ashiok, Dream Render, Kaya's Guile, Szat's Will). Fixed in fix round 1.
10. Valgavoth, Terror Eater's "a card you didn't control" is dropped from the
    replacement.
11. Soul-Guide Lantern's enters exile and Scrabbling Claws' exile are dropped by the
    summing rule, as Relic's is. Fixed in fix round 1.
12. A {1} activation's carried use rate: Withered Wretch and Scavenging Ooze read 0.88,
    against Ghost Vacuum's 2.33.

**The proof.**
- Twelve tests through the public `graveyard_cards_moved` and the links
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
- Kotose, the Silent Spider; Never // Return; Not Forgotten; Crabomination; Spellweaver
  Volute; Dermotaxi; Grip of Amnesia (no link; the review's, fix round 1).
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

### Fix round 1 (2026-12-15)

The independent review (`drafts/review-graveyard-moves.md`) said NOT YET. The
coordinator's readings G181 settle its odd offers. Commits fe6a5daa, b8093472 and
09ca7883. Nothing reads the number; the tuner's reads are unchanged (the quick
comparison below).

**What changed.**
1. *Each opponent's whole graveyard* (the blocker). A whole-graveyard move of cards an
   opponent owns is `per_player`. 16 links on 16 cards change, 14 of them legal:
   Ashiok, Dream Render; Assimilation Assessor; Author of Shadows; Dauntless Scrapbot;
   Disciple of Perdition; Elspeth's Nightmare; Espers to Magicite; Hedonist's Trove;
   Kaya's Guile; Mnemonic Betrayal; Phyrexian Scriptures; Release to Memory; Soul-Guide
   Lantern; Szat's Will (and Hag of Scoured Thoughts, Trash Panda, not legal). No other
   link's `per_player` moves.
2. *The summing rule*, inside this number only. An ability that ends the card is ADDED
   to the card's other abilities, which come before it; the best one is taken where
   several end it. The shared `impact.best_by_ability` is unchanged, so the other
   numbers are bit for bit (the quick comparison).
3. *The odd offers*, per G181:
   - (1) A "target player" or "a graveyard" use stays THEIRS, an aimed use.
     `may_refill_yours` is a fact of its own: a move to a library from a graveyard that
     can be yours (35 links not on your own graveyard, Gaea's Blessing among them).
     `refills_library` reads it.
   - (2) Every graveyard's reads THEIRS over the opponents PLUS YOURS. The EVERYONE'S
     part is gone.
   - (3) A replacement stays inside this family.
   - (4) Web of Inertia. Its zone is the trigger's player's, an opponent's (`theirs`).
     `their_own_cost` is another player's optional exile that a later effect of the
     ability waits on (CR 118.12a). It is out of `hates_graveyards` and gets no number,
     only a `left` reason.
   - (5) As item 2.
4. *Depletion.*
   - A repeating use takes at most what one game with the card out holds. Together the
     uses take no more than those games' graveyards: what each held as the card
     arrived, plus the flow each round it is out (`_held`, over
     `impact.turn_weights`).
   - A trigger on the card's own move to a graveyard is not depleted (Emrakul).
   - A Saga's later chapter that exiles a graveyard an earlier chapter exiled takes
     only what arrived since (CR 714.3c). A one-shot's uses on different turns are
     different games, so none depletes another.
   - The trigger's-player read takes only an opponents' side: Curse of Oblivion's
     enchanted player stays any graveyard.
5. *A status on the output.* `GraveyardMoved.status` is `carried` where any counted link
   reads your graveyard's flow for an opponent's, else `measured`.

**Stopped on.**
- Valgavoth, Terror Eater. Phase's replacement keeps only `Owned` Opponent, and phase
  has no filter form for "a card you didn't control" (no previous-controller
  property). A tree fix would need a new form. The narrowing excludes only cards you
  controlled, so the number is near right; listed.
- Death in Heaven's two milled cards (the mill a "then" adds): unread, listed.

**Movers** (census before at 9a7e0c34, after at 09ca7883: `graveyard-moves/cmp-fix1.txt`,
`attrib-fix1.txt`; on Commander THEIRS/YOURS/EVERYONE'S → THEIRS/YOURS). 114 cards move
on Commander (107 legal) and 100 on Brawl (94 legal):
- 1 alone, 13 cards (12 legal). Dauntless Scrapbot 5.13 → 15.40, Kaya's Guile 5.81 →
  17.44, Szat's Will 6.13 → 18.38.
- 1 with 2: Soul-Guide Lantern 4.49 → 14.31. 1 with 4: Ashiok, Dream Render 5.15 →
  10.67.
- 2 alone: Stone of Erech 6.05 → 10.88. 2 with 4, 5 cards: Scrabbling Claws 2.33 → 3.17,
  Phyrexian Furnace 2.33 → 3.17, Steamclaw 0.93 → 1.76.
- 3(2) alone, 66 cards (61 legal): each EVERYONE'S x → 3x THEIRS + x YOURS (Farewell 6.30
  → 18.89 + 6.30). With 2: Lantern of the Lost 4.49 → 14.31 + 4.49, Relic of
  Progenitus 4.49 → 15.79 + 4.49, Crook of Condemnation 4.83 → 15.69 + 4.83. With 4, 8
  cards: Kefka, Dancing Mad 6.55 → 12.05 + 4.02; Jace, the Living Guildpact 3.36 → 9.31
  + 3.10.
- 4 alone, 9 cards: Séance 12.16 → 4.81 YOURS, Curse of Oblivion 6.47 → 4.81, Agent of
  Erebos 5.53 → 3.49, Kroxa and Kunoros 5.28 → 3.85. Chapter: Death in Heaven 10.90 →
  6.20.
- 3(4): Web of Inertia 10.83 → 0.
- 4 unsized replacements' `reach` 3 → 0 (no counted link): Draugr Necromancer, Kalitas,
  The Darkness Crystal, Valentin.

Nine legal cards now read zero: the eight unsized replacements and Web of Inertia.

**Hand values** on Commander (`hand2.py`). Inputs: the uses by turn printed by the code's
machinery; flow 1.04 t; delivered share 0.95; 3 opponents. Summed over turns 1–16 by
hand. The code's tail past turn 16 explains the 1.5–3% gap.

| card | hand reckoning | hand | code | review's range |
|---|---|---|---|---|
| Soul-Guide Lantern | sacrifice Σ u·1.04t × 0.95 = 4.36, × 3; + enters Σ u·1 × 0.95 = 0.84 | 13.92 | 14.31 | 8.7–19.4 |
| Dauntless Scrapbot | Σ u·1.04t × 0.95 × 3 | 15.17 | 15.40 | 8.1–16.3 |
| Relic of Progenitus | {T} Σ u × 0.95 = 2.29, + exile all 4.36 × 3 THEIRS; 4.36 YOURS | 15.37 / 4.36 | 15.79 / 4.49 | — |
| Rest in Peace | enters Σ u·1.04t × 0.95 = 4.70; + replacement Σ w·1.04 = 4.10; per graveyard 8.80, × 3 THEIRS | 26.40 / 8.80 | 27.01 / 9.00 | 6.5–9.7 per graveyard |

**The proof.**
- 23 tests in `test_links_graveyard_moves.py`.
- 30 scripted mutations, each failing its test (`mutate.py`, `mutations.txt`).
- The guard, lint, format and ty; both whole suites.
- The quick comparison against `504513d5…` and the standing checks (`quick-verdict-fix1.txt`,
  `standing-checks-fix1.txt`).

**What the number will need** (the review's, added):
- the opponents' graveyard fill, measured (now carried from yours, and said so by
  `status`);
- the creature-card share of a graveyard (Séance, Deathrite Shaman's arms and typed
  exiles read one card a use whether or not the type is there);
- the mill a "then" adds (Death in Heaven);
- an output status for carried inputs (done: `status`).

**Still known wrong.**
- Grafdigger's Cage is no graveyard hate here: a "can't" moves no card.
- The review's seven gaps (no link): Kotose, the Silent Spider; Never // Return; Not
  Forgotten; Crabomination; Spellweaver Volute; Dermotaxi; Grip of Amnesia.
- Absurd 5, 6 (as the coordinator read it), 8 and 12. Absurd 4 with Valgavoth.
- Relic of Progenitus' {T} uses are counted over the card's whole stay, past its own
  exile: an upper bound, at most the {T} part (2.29 cards on Commander).

**BEFORE ANYTHING READS THIS NUMBER** (replacing the list above):
- the replacements whose narrowing phase drops (Sanctifier en-Vec, Anafenza, Valgavoth);
- Scavenging Ooze's and Withered Wretch's carried {1} use rate;
- the creature-card share of a graveyard, unmeasured;
- the opponents' graveyard fill, unmeasured (carried; `status`);
- the opening-hand arrival (Leyline of the Void);
- a repeated whole-graveyard exile read once (absurd 8);
- STATE the worth per card (the owner's decision: counted apart).

### Fix round 2 (2026-12-15)

The fix round 1 verification (`drafts/review-graveyard-moves.md`) found one fault that
round 1 exposed. Commit 13b72705.

**The fault.** A move from ONE player's graveyard was typed `zone_whose` `all`. This
happened when the filter names the graveyard by its owner as a target player, or as a
target's controller or owner, and no scope reads it:
- "Search target player's graveyard, hand, and library": `InAnyZone`, controller
  `TargetPlayer`;
- "Exile all creature cards from target player's graveyard": `Owned` `TargetPlayer`;
- "its controller's graveyard": `ParentTargetController`.

`_zone_whose` read only `DeclaredPlayer` as one aimed player, so these fell to the
fallback `all`. Round 1's every-graveyard rule then counted them about four times on
Commander, with a YOURS part the text does not have.

**The fix** is in this family's reading; no shared read changes. Those owner tags
(`_ONE_AIMED_OWNER`: a declared or target player, a target's controller or owner) are
`target_player`.

`zone_whose` census (`cmp-fix2.txt`): 21 links on 21 legal cards change.
- 19 go from `all` to `target_player`: Counterbore, Cranial Extraction, Crypt
  Incursion, Eradicate, Extirpate, Ghastly Conscription, Haunting Echoes, Identity
  Crisis, Legion's End, Necromancer's Covenant, Quash, Repopulate, Scour, Shadow of the
  Enemy, Shimian Specter, Sowing Salt, Splinter, Thought Distortion, Thought
  Hemorrhage.
- Two go from `any`: Drafna's Restoration, which gains `refills_library`, and Suffer the
  Past.
- No `per_player` changes.

**The Frostwielder class.** A replacement whose condition checks the replaced creature
("If a creature dealt damage by this creature this turn would die",
`DealtDamageThisTurnBySource`) now carries that check as a narrowing. No board flow
measures such a kind, so it is unsized (`NO_FLOW`, listed in `left`), and no number
rises on a condition. It covers six cards: Frostwielder, Incendiary Oracle, Kumano's
Pupils, Kumano, Master Yamabushi, Kumano's Blessing and Kumano Faces Kakkazan // Etching
of Kumano. Void Maw is not of this class: "If another creature would die" catches every
creature, so its rise in round 1 is right.

**Movers on Commander** (THEIRS + YOURS before → after). 25 cards move on each board,
all legal:
- the 19: Cranial Extraction 17.98 + 5.99 → 5.99; Counterbore 18.38 + 6.13 → 6.13;
  Shimian Specter 10.08 + 3.36 → 3.36;
- the six, to 0: Frostwielder 2.56 + 0.85, Kumano's Blessing 3.78 + 1.26, Etching of
  Kumano 4.24 + 1.41.

**Hand values** on Commander (`hand3.py`): the uses by turn printed by the code's
machinery, summed over turns 2–17 by hand.

| card | hand reckoning | hand | code |
|---|---|---|---|
| Cranial Extraction | Σ u·1.04t × 0.95, one graveyard (cast in 0.84 of games) | 5.92 | 5.99 |
| Crypt Incursion | Σ u·1.04t × 0.95, one graveyard (cast in 0.85 of games) | 5.74 | 5.81 |

Both are upper bounds: the chosen name and "creature cards" are not sized (the whole
graveyard is read).

**Relic of Progenitus** (item 3) is listed, not fixed. Its card-ending exile is read
at its arrival profile, as a use the moment it can be. Ending the {T} stay at that use
would zero the {T} part. A stay under an optional card-ending use needs a model of
when the player takes it, which the shared machinery does not have. Known wrong:
counted past its exile, at most 2.29 cards on Commander.

**The proof.**
- 28 tests; 32 scripted mutations, each failing its test (two new: the aimed owner
  tags, and the replaced object's check).
- Both suites, the quick comparison and the standing checks
  (`quick-verdict-fix2.txt`, `standing-checks-fix2.txt`).

**BEFORE ANYTHING READS THIS NUMBER** gains:
- a whole-graveyard exile of one name or one kind is read at the graveyard's size
  (Cranial Extraction, Crypt Incursion; the chosen-name share and the creature-card
  share unmeasured);
- Relic of Progenitus' {T} uses past its exile;
- the Frostwielder class unsized (a flow of creatures one source damaged,
  unmeasured).

## The reviews, the merge gate and the merge (the coordinator, 2026-12-15)

- The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-graveyard-moves.md`) said
  NOT YET twice and MERGE on the third reading. First: an exile of each opponent's graveyard
  counted one opponent on Commander (Soul-Guide Lantern 4.5 against a hand range of 8.7 to 19.4):
  fix round 1. Then, exposed by that round's every-graveyard rule: a move from ONE player's
  graveyard typed `all` and counted four times (Cranial Extraction 18.0 + 6.0): fix round 2. The
  reviewer's own hand ranges on Commander beside the code at the end: Faerie Macabre 1.62 to 1.81
  (1.712), Withered Wretch 0.55 to 1.05 (0.880), Ravenous Trap 4.15 to 6.6 (5.992), Dauthi
  Voidwalker 7.2 to 10.0 (8.875), Rest in Peace 19.5 to 29.1 theirs (27.01), Farewell 4.7 to 7.1
  (6.295), Soul-Guide Lantern 8.7 to 19.4 (14.31), Dauntless Scrapbot 8.1 to 16.3 (15.40), Cranial
  Extraction 3.3 to 6.6 (5.99), Counterbore 4.0 to 6.5 (6.13), Crypt Incursion 2.5 to 6.7 (5.81).
- The owner's decision behind the number (2026-12-15): graveyard hate counts the cards removed
  from an opponent's graveyard, its worth STATED later and counted apart: no worth is in this
  number. The coordinator's readings G181 on the five odd offers are built (fix round 1).
- Added to what stays known wrong: Drafna's Restoration's "any number" reads about one card
  (0.82). Relic of Progenitus' {T} uses past its own exile (at most 2.29 cards on Commander).
- The merge gate on `fd56895c` (fix round 2's head): the whole pool compared with main's
  baseline: no number, link fact, link value, lane or need page of any other family moved on any
  of 35,447 cards (no scoring run); the source stamp equal; CI's checks passed. The family's own
  links and number are not in the kit's dump: their proof is the builder's census and the
  reviews.
- Nothing reads `graveyard_cards_moved`. "BEFORE ANYTHING READS THIS NUMBER" above is the list a
  reader's slice must clear first.
