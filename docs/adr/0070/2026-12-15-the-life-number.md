## Amendment, 2026-12-15: the life number

The life family's links (the amendment "the life family's links") get their number, the
first piece of the coverage census's work list (`drafts/coverage-census.md` §3: class B1,
1,160 abilities on 1,090 played cards, 0.105 of play weight). `links/life_impact.py`,
`life_moved(card, board, deck=None)`: the life a card moves over a game, per SEEN COPY, in
LIFE POINTS, on the same `Board` and the same conservative rule as the removal, card-draw,
mana and token numbers. It is not turned into a chance of winning here (ADR-0073: a later
refit), and **nothing in the tuner reads it**: no row, search, need page or swap.

**The rules**, each looked up with `rules-lookup` (the 2026-06-19 Comprehensive Rules):

- CR 119.1: "Each player begins the game with a starting life total of 20. Some variant
  games have different starting life totals." 119.2: "Damage dealt to a player normally
  causes that player to lose that much life. See rule 120.3."
- CR 119.3: "If an effect causes a player to gain life or lose life, that player's life
  total is adjusted accordingly." 120.3a: "Damage dealt to a player by a source without
  infect causes that player to lose that much life."
- CR 119.4: "If a cost or effect allows a player to pay an amount of life greater than 0,
  the player may do so only if their life total is greater than or equal to the amount of
  the payment. If a player pays life, the payment is subtracted from their life total; in
  other words, the player loses that much life." 118.3: "A player can't pay a cost without
  having the necessary resources to pay it fully. For example, a player with only 1 life
  can't pay a cost of 2 life …"
- CR 702.15a: "Lifelink is a static ability." 702.15b: "Damage dealt by a source with
  lifelink causes that source's controller, or its owner if it has no controller, to gain
  that much life (in addition to any other results that damage causes)."
- CR 115.4: "any target" can be "creatures, players, planeswalkers, or battles". 601.2h and
  602.2b: a spell's or an activated ability's total cost is paid as it is cast or
  activated. 118.12: "[Do something]. If [a player] [does …], [effect]": the action is a
  cost, paid as the ability resolves. 603.2b: "When a phase or step begins, all abilities
  that trigger 'at the beginning of' that phase or step trigger."
- CR 509.1h: "An attacking creature with one or more creatures declared as blockers for
  it becomes a blocked creature"; 506.2 and 508.1b: the defending player, their
  planeswalkers and battles may be attacked. No two-headed case came up (810 not read).

**The three known-wrong facts, fixed at their cause** (commit 3e71188f; each a real-card
test that fails on main):

1. *Sylvan Library* ("choose two cards in your hand drawn this turn. For each of those
   cards, pay 4 life or put the card on top of your library"): the payment was one
   mandatory 4. It is now up to two payments (amount 8, `up_to`, by the node's own
   `count` and `life_payment`), `optional`, and `LifeLink.choice_arm`: one arm of a choice
   its payer makes, the other arm moving no life. The node's own type is the choice (no
   text read); the "if you do" before it stays no condition (the controller's own free
   option, `terms.free_choice`).
2. *Torment of Hailfire* ("Repeat the following process X times. Each opponent loses 3
   life unless …"): the repeat read kept the X and dropped the 3. `LifeLink.each` keeps one
   repetition's amount (3) beside the repeat's count, which the number multiplies.
3. *Rakdos Roustabout* ("Whenever this creature becomes blocked, it deals 1 damage to the
   player or planeswalker it's attacking"): `either`. Only an attacking creature becomes
   blocked (CR 509.1h); a new shared read `reads.attacking_player_side` (the attacking
   player on an attack, the watched creature's controller on its becoming blocked: the
   card itself is yours) makes it `theirs` with `any_target`. Read by the life links
   alone, so no other family moves.

**Facts the number reads, added to `LifeLink`** (life family only): `board_count` (a
counted amount's count where a board carries it, the mana and removal links' own read
`mana._counts`: Corrupt's Swamps, Gray Merchant's devotion); `rated_by` (a player drawing
a card, `reads.drawing_players`, CR 504.1; that read now takes `controller_is_you`, phase's
`Controller` player read as "you" for the life links only — Sheoldred, the Apocalypse's
"Whenever you draw a card" — while the card-draw and mana links keep `""` until a slice of
their own moves their numbers); `combat_damage` (a trigger on combat damage, phase's
`damage_kind` `Combat`, or on the card's own, CR 510.2); `made` (a predefined token's
count).

**The number.** Over a game, per seen copy: each link's uses (`life_impact.uses`, the
card-draw number's shape over `impact.use_turns` and `impact.paced`; a step trigger at
the rules' rate, a player drawing at `mana_impact.rules_rate`, the card's own combat at
`Board.combat_rate`, an activated ability at `Board.use_rate`), at what one use moves on
its turn (`link_life`), times the chance it happens (`chance`); counting once a ceiling on
the reading repeating at its own rate (`impact.repeat_reading`,
`impact.count_once_ceiling`, the owner's ruling of 2026-12-02); links of one ability unit
added, exclusive outcomes weighed by `outcomes.combine` part by part, the best of a unit's
modes by `Life.worth`; then over the card's abilities by the shared summing rule, now
`impact.best_by_ability` (`sum_by_ability`'s rule over a value of any kind;
`sum_by_ability` calls it with floats and reads as before), run with no floor so a
drawback is taken as it is. The record (`LifeMoved`) keeps four parts apart:

- **YOURS**: the life you gain, less the life you lose and the life you pay.
- **THEIRS**: the life your opponents lose, less the life they gain, ADDED over the
  opponents a use reaches. "Each opponent" reaches every opponent: 1 on a one-opponent
  board (limited, Brawl), 3 on the Commander board (`Board.opponents`). "Target opponent",
  an opponent's own loss ("they lose 2 life" — Sheoldred, the Apocalypse) and "target
  player" aimed at an opponent each reach one, on every board. `LifeMoved.reach` keeps the
  most opponents one counted use reaches, so a later reader can weigh the split.
- **EVERYONE'S**: a symmetric change to every player ("each player loses 1 life",
  "each player's upkeep … that player"), PER PLAYER, you among them: Sulfuric Vortex
  reads −5.570 on Commander, each player's 2 a round over its turns out.
- **AIMED**: "any target" and "target player or planeswalker" damage (CR 115.4). The
  removal number reads the same instruction as a creature it can kill (it counts
  creatures); the two are alternatives of ONE use. The rule built: the life number keeps
  this life out of THEIRS, so neither number's own reading changes and no sum of the two
  counts a use twice; a later reader takes one of the two for a use, never both.

The reading rules, each with its reason:

1. *A drain's two halves* (`LifeLink.pair`) are one use, counted once on each side: a gain
   of "the life lost this way" or "that much" takes the loss half's counted reading (its
   uses, its chance, what holds it back) and its amount over every player it reached
   (Kokusho: 5 × 3 opponents gained per use on Commander, YOURS = THEIRS = 6.654); a
   fixed gain beside a fixed loss is its own link of the same unit, the same uses.
2. *A payment* is negative for you. A cost (an activation's, a spell's additional,
   alternative or keyword cost, a play permission's) is paid in full at each use, no
   delivered share (CR 601.2h, 602.2b); one paid as the ability resolves (118.12) takes
   the delivered share as any effect. A payment that is the cost of an ability another
   family's number prices is counted HERE, once: the life number owns the life, the other
   number the card or creature it buys. Both read the ability's uses through the one
   `impact.paced`, which already holds them to the life the board can spare
   (`Board.supply`: life above the winners' lower quartile); the cap belongs to the uses
   and is never applied again (Greed: −2 × the card-draw number's own 1.193 uses).
3. *An optional use is worth no less than declining it* (`mana_impact.chooses`' rule): a
   payment one arm of its payer's choice (`choice_arm`) reads the arm that loses no life
   (Sylvan Library 0, as the card-draw number reads the put-back); a use its controller
   chooses (an activated or loyalty ability, or a "you may"), whose life is all it moves
   (no link of the card-draw, removal, mana or token families on its ability), is floored
   at 0 (Sewer Rats' "Pay 1 life: +1/+0": 81 cards on the whole bulk). Any other chosen
   use keeps its sign: a use that costs life buys something another number counts.
4. *A player the controller picks* reads the side best for the thing counted (the owner's
   ruling G12): a gain or a doubled total as yours, a loss as one opponent's; the
   controller of an object the ability names is yours where only your objects qualify,
   else an opponent (Swords to Plowshares' gain: THEIRS −0.817).
5. *An amount*: stated; repeated (`each` × the repeat's count); counted where the board
   carries the count (`mana_impact.count_on`, on the turn of each use); an X at the shared
   stated `costs.X_COST_VALUE`; any other count at the stated `mana_impact.UNCOUNTED`,
   which also adds the conservative rule's word "an amount counted off the board" (as the
   mana and card-draw numbers), so it counts once (The One Ring: −0.593).
6. *Combat-dependent life is not sized*: lifelink (702.15b) and a trigger on combat
   damage carry `COMBAT` and count 0 (the combat model is a separate design). A trigger on
   the card's own attack or block with a stated amount is sized at the measured combat
   shares, as the other numbers read it.
7. *Setting, exchanging or doubling a life total*: doubling your own total gains your life
   on that turn (`Board.your_life`, measured on limited by E25, rough on Brawl and
   Commander by E24); setting your own total to a stated number moves the difference;
   either goes off once (the word "a life total set or doubled again": a later use moves
   only what changed since, which no board carries). Setting a total counted off the game
   (a starting life total), setting or doubling another player's total, and every exchange
   are left, `UNSIZED`: the board carries no opponent's life total.

**The inputs**, each from the `Board` or `data/general_inputs.json` (`input_status`; no
new measured input, no number typed into code: a test holds the module to 0 and 1):
`delivered_share` 0.95 (stated, G6: every effect that is not removal); `condition` 0.70
(E39, measured on one-shot draws and searches: carried to every life link); `token_cracked`
0.6983 (measured on Clues: carried to a Food); `X_COST_VALUE`, `UNCOUNTED`,
`Board.event_rate` (stated); `Board.your_life`, `Board.arrival`, `Board.reaches`, the
stays (measured, as the Board marks them); `Board.use_rate` and `Board.combat_rate`
(measured on limited, carried to Brawl and Commander).

**The census** (`~/mtg/tuner-work/cause-graph/impact/life-number/census-out/`, the whole
bulk, 35,447 oracle cards; `census.txt`, `b1why.txt`, `precons.txt`): 5,277 cards hold a
life link (5,020 legal somewhere), no errors; 4,587 have every life link sized. Left, by
reason (cards): combat 563 (581 links); a player the parse names with no side 90;
another player's life total or an exchange 39; the payer's choice 1 (Sylvan Library). Of
5,488 sized links 1,570 read once (a count-once word on their counted reading). The parse
gaps: 607 cards with no life link whose phase text names life (532 legal), unchanged by
this slice (it adds no link), so the review's estimate of about 270 real gaps among them
stands. On the Commander board, over the 5,020 legal cards: YOURS nonzero on 2,318 (1,802
up, 516 down; p10 −0.437, p90 2.027, min −33.84, max 30.57), THEIRS on 1,157 (p90 2.451,
max 32.20), EVERYONE'S on 218 (206 down, min −28.89), AIMED on 963 (p90 1.186, max 41.28).
The twenty largest YOURS, THEIRS and most negative YOURS were read from their text
(`proof-kit card`); the absurd ones are in "What stays known wrong".

*Coverage*, the census's `classify.py` rules for the life class redone on its played pool
(read-only; choice K2, the Brawl board; A1: a unit is A where one of its links moves life
with no count-once word): of the 1,204 B1 abilities on 1,134 played cards (lands
included), 524 become A; 237 are keyword rows (lifelink: combat, left); the rest are
A-zero, read once (by an event the board has no rate for, a watched object, a counted
amount, a condition) or 0 (combat, no side, another's total). **Played cards that move
from read-without-a-number to covered: 205 nonland (play weight 0.0246) and 37 lands
(0.0162)**: Reanimate, Thoughtseize, The Meathook Massacre, Soul Warden, Blood Artist,
Massacre Wurm, the gain lands.

**The hand recomputations** on the Commander board (`recompute.txt`; each also a test
inside a two-sided range), inputs named: `Board.arrival` (E29, modelled with limited's
hold for Commander), `Board.reaches` (Commander's length, four-player engine games), the
stays (E29/E32), `delivered_share` 0.95 (stated), `condition` 0.70 (carried),
`Board.use_rate` (E28, carried).

| card | text | by hand | number |
|---|---|---|---|
| Sovereign's Bite (one-shot drain) | "Target player loses 3 life and you gain 3 life." | 3 × 0.8672 cast × 0.95 = 2.4714 each side | YOURS 2.4714, THEIRS 2.4714 |
| Fountain of Renewal (each upkeep) | "At the beginning of your upkeep, you gain 1 life." | 3.3762 upkeeps out after the cast turn × 0.95 = 3.2074 | YOURS 3.2074 |
| Greed (pay-life activated) | "{B}, Pay 2 life: Draw a card." | −2 × 1.1926 uses (use rate at cost 1 and the mana left, over turns out; a cost, no share) = −2.3852 | YOURS −2.3852 |
| Feed the Clan (either / or) | "You gain 5 life. Ferocious — You gain 10 life instead if you control a creature with power 4 or greater." | 0.8672 × 0.95 × (10 × 0.70 + 5 × 0.30) = 7.0024 | YOURS 7.0024 |

**The proof.** Tests on real cards through `life_moved` (`test_links_life_impact.py`,
17; `test_links_life.py` gains Roustabout and the fixed facts): one per reading rule, each
shown to fail with its condition removed by a mutation of `life_impact.py`
(`mutate.py`, `mutations.txt`, `mutations-2.txt`: 16 mutations, each failing its test);
a combat card reads 0 with its status. The first quick comparison (`quick-verdict.txt`) found four card-draw numbers, one removal number and 251 Commander need-page values moved in their last digits by the generic summing rule's left-to-right addition; fixed in 44ea984b (Python's `sum` for floats again), and the five cards re-read equal to main's to the last digit (`eq-main.txt`, `eq-head.txt`). The quick comparison of the final head bcbb4dac against main's baseline (`quick3-verdict.txt`): numbers on 35,447 cards, no card moved on any value; link facts 0 cards differing, 0 loose or errored; lanes 0 changed; need pages on both boards 0 in order and 0 in per-card values; "nothing the tuner reads moved, as far as a quick dump can see". The whole mtg-utils suite 16,603 passed, 973 skipped; deck-forge 3,023 passed (both under an empty HOME and cache); the standing checks PASS (a/b 40 PASS, c PASS: `standing-checks-bcbb4dac.txt`); lint, format and `uvx ty check src/` clean; the guard `test_links_read_the_tree_guard.py` passes.

**What stays known wrong** (the backlog):

- Read as absurd from the text, among the twenty largest: Fire Nation Turret's "Remove
  fifty charge counters: 50 damage to any target" (AIMED 41.3), Goblin Bomb's five fuse
  counters (AIMED 16.7), Glass-Cast Heart's "Sacrifice this artifact and thirteen Blood
  tokens" (THEIRS 32.2) and Bolas's Citadel's "Sacrifice ten nonland permanents" (THEIRS
  22.4): a cost of many counters or permanents is counted once and no supply caps it;
  Lux Artillery's thirty counters (THEIRS 16.6): a condition at the one value;
  Desolation's "2 damage to each player who sacrificed a Plains" (EVERYONE'S −28.9) and
  Aether Rift's "unless any player pays 5 life" (−13.9) read as every player every turn;
  Blood Clock's "that player … unless they pay 2 life" (YOURS −24.3) reads your payment on
  every player's upkeep; Elenda and Azor's "you may pay 4 life. If you do, create …"
  each end step (YOURS −33.8) reads paid every end step; Captive Audience and Witch Hunt
  enter or pass under an opponent's control and read as yours; Enduring Angel //
  Angelic Enforcer doubles your mean life, though it transforms only at 3 life (YOURS
  30.6); Illusions of Grandeur's "lose 20 life" when it leaves counts only in the games
  it leaves (YOURS 15.8 where cumulative upkeep makes it about 0); Force of Nature's
  "unless you pay {G}{G}{G}{G}" holds the 8 damage at the condition value (YOURS −10.6).
- The One Ring's burden loss counts once at the stated UNCOUNTED (−0.593): its counters
  climb each turn; a count of the card's own counters is not read.
- A Food a repeating maker makes is read once (the token link is not repeatable).
- Brimstone Volley's "instead" arm reads `either` (a parse gap of the "instead" link).
- The modes of a modal trigger are chosen for life alone (Glorious Sunrise gains 3 life
  every turn in this number; the card-draw number picks its draw mode): each number takes
  the best mode for the thing it counts.
- From the links' amendment, unchanged: parked clauses, lifelink on a made token or for a
  while, Mogis's payer, Dash Hopes' payer, an alternative cost's own mana.

**Odd offers (both readings; nothing decided):**

1. *Sylvan Library's payment.* (a) As built: 0, the arm that loses no life, consistent
   with the card-draw number reading the put-back (no card kept). (b) The payment counted
   (−8 a draw step at most), with the card-draw number then crediting the kept cards.
2. *A chosen use whose life buys what no number counts* (81 cards: Sewer Rats' pump, The
   Cauldron of Eternity's reanimation, Stromgald Cabal's counter). (a) As built: floored at
   0, worth no less than declining. (b) The payment counted, a cost of something no number
   reads yet.
3. *"Any target" life.* (a) As built: AIMED, apart, the alternative of the removal
   number's creature. (b) THEIRS, at a stated share of uses aimed at a player.
4. *A player the controller picks for a loss* ("target player loses 3 life"). (a) As
   built: one opponent. (b) EVERYONE'S or apart, since it can be you.
5. *EVERYONE'S per player.* (a) As built: what each player moves. (b) Added over the
   players, as THEIRS is added over the opponents.
6. *The controller of any creature* (Swords to Plowshares' gain, `target_side` `any`).
   (a) As built: an opponent (THEIRS −). (b) Unsized, no side.
7. *Sheoldred's "you draw"*: `drawing_players` reads phase's `Controller` as you for the
   life links only. (a) As built. (b) For every family, which would move card-draw and
   mana numbers (a slice of its own).
