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
- **AIMED**: "any target" damage (CR 115.4: "These targets may be creatures, players,
  planeswalkers, or battles"), the target its controller picks able to be a creature
  (`LifeLink.creature_target`, since fix round 1; "target player or planeswalker" is an
  ordinary target, CR 115.1, and no creature can be it, so it reads THEIRS). The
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
life link (5,020 legal somewhere), no errors; 4,587 have every life link sized ("sized":
a link the number reads, status `""`, whatever its value: Discreet Retreat is sized and
read 0 before fix round 1). Left, by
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
  30.6); Illusions of Grandeur's leave loss was dropped before fix round 1 (an unrated
  trigger is an `alt:` key; now added: YOURS 15.8 to 13.0, where cumulative upkeep makes
  the card's whole life about 0); Force of Nature's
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

Settled in fix round 1 by the coordinator's G175: reading (a) on every offer, save offer 3's
"target player or planeswalker" damage, read THEIRS (no creature can be its target).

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

## Fix round 1 (2026-12-15)

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-life-number.md`,
outputs `impact/review-life-number/`): NOT YET, for two reading rules the code did not
keep. The arithmetic (seven hand recomputations within 1%) and the summing refactor
(bit-identical for floats) stood. Each fix below is its own commit with a real-card test
shown to fail under its mutation (`mutate2.py`, `mutations-fix1.txt`: 8 mutations, 8
failing).

1. **The floor sees the token family** (the review's fault 1; commit 8ffa0821). `BodyLink`
   carries no ability key, so `_others_on` never saw a token link and a chosen payment
   that buys tokens was floored to 0. The life number now reads the token links by the
   ability key of the unit that makes them (`life_impact.body_links_by_ability`: each
   face's units walked as `bodies.body_links` walks them, `deaths.makes_creature_tokens`,
   `deaths.ability_key`); no `BodyLink` field is added, so no token link fact or token
   number moves. A link the number leaves unsized is now counted in no ability or face, so
   it never stands in for a sized one (Westvale Abbey's payment had lost to its back
   face's unsized lifelink). Test: G'raha Tia, Scion Reborn reads below 0; Westvale Abbey
   by hand.
2. **A mandatory drawback is never dropped** (fault 2; commit 5901db60). `impact.sum_key`
   files a trigger on an event the board has no rate for under `alt:`, an alternative the
   card's main effect; with no floor a value below zero never won and vanished.
   `best_by_ability` with no floor now adds such a drawback to its face (at the board's
   stated event share where the face has a main effect of its own); the scalar numbers'
   path (floor on) is untouched. Only a use the controller CHOOSES, whose life is all it
   moves, is floored (rule 3). Tests: City of Brass by hand; Illusions of Grandeur's leave
   loss below the gain (an unrated trigger, which Phyrexian Arena, a rated step, cannot
   show).
3. **Elenda and Azor** (the review's list E; commit 21d6c512): its payment was read at
   every end step while the token count holds the same ability at once a round
   (`BodyLink.once_a_round`). A life link of an ability whose every token link is held once
   a round is now read there too (`life_impact.counted_links`): YOURS −33.84 to −8.46 on
   Commander. **Blood Clock: STOPPED.** Phase types the "unless they pay 2 life" payer as
   `Controller` while the bounce it guards is the scoped player's; the fix is a
   `misparsed_shapes` row, which changes the tree every family reads (the bounce link's
   record, so the removal number) and needs a census of its shape: a slice of its own.
   It stays YOURS −24.3 (below).
4. **"Target player or planeswalker" is THEIRS** (the coordinator's G175; commit
   064b4731). `LifeLink.creature_target` (`life._can_be_a_creature`: "any target",
   an alternation with an arm that can be a creature, a typed target naming creatures or
   no type and no player): only such a use is AIMED. Goblin Bomb AIMED 16.67 to THEIRS
   16.67; 163 cards move from AIMED to THEIRS, the value unchanged. The review's
   recommendation (a) stands on the other odd offers.
5. **The two mutations that survived** (M2, M4; commit c446e471): Sulfuric Vortex's
   every-player upkeep, once a round per player, in a two-sided range (−5.7, −5.4); Snuff
   Out's alternative cost paid on every cast with no delivered share, by hand (−4 × 0.8416
   = −3.366).

**The movers** (`census-fix1-diff.txt`, before `census-before/`, after `census-fix1/`;
the whole bulk): 253 cards' life number changes (241 Commander-legal): 163 AIMED to THEIRS
(step 4), 87 YOURS or THEIRS lower (81 Commander-legal: the unrated drawbacks and the
token payments: City of Brass 0 to −0.846, Call of the Ring 0 to −1.667, Illusions of
Grandeur 15.85 to 13.03, Westvale Abbey 0 to −0.834, G'raha Tia 0 to −0.856, Tivash 0 to
−0.572, Cursed Recording 0 to −11.09, Grollub THEIRS 0 to −2.57), and Elenda and Azor
up. Glass-Cast Heart's pay-1-life maker stays an alternative of its drain (the two share
its tap: `impact.sum_key`'s `use`).

**The new hand values** (Commander board): City of Brass, "Whenever this land becomes
tapped, it deals 1 damage to you": a trigger with no rate, once, in the share of seen
copies cast (the board's arrival of a land, 0.8905) times the delivered share 0.95 =
−0.846. Westvale Abbey, "{5}, {T}, Pay 1 life: Create a 1/1 … token": its activation read
once, on the turn its five mana are there (the arrival at mana value 5, 0.8337), a cost
with no delivered share = −0.834.

## BEFORE ANYTHING READS THIS NUMBER

What stays known wrong and blocks a reader (each in the backlog):

- Costs never really paid, counted once at full value (the shared "an unmeasured cost:
  one use at full value"): Fire Nation Turret (fifty counters: AIMED 41.3), Goblin Bomb
  (five fuse counters by coin flips: THEIRS 16.7), Glass-Cast Heart (thirteen Blood
  tokens: THEIRS 32.2), Bolas's Citadel (ten nonland permanents: THEIRS 22.4), Bubbling
  Cauldron (a creature named Festering Newt: 10 each side).
- Desolation (EVERYONE −28.9: only a player who sacrificed a Plains) and Aether Rift
  (EVERYONE −13.9: one player's optional payment after a creature discard): conditions the
  link facts drop.
- Blood Clock (YOURS −24.3: "that player … unless they pay" read as you at every
  player's upkeep), stopped in fix round 1.
- Snuff Out's alternative cost paid on every cast, at mana value 4's arrival; Bolas's
  Citadel's pay-life casting read once at the stated UNCOUNTED (−0.79).
- From the review's sample of sized cards: Baneclaw Marauder's blocker's controller read
  as each player; Worms of the Earth's optional 5 damage read as certain; Pandemonium's
  opponents' creatures not read. Cursed Recording's twenty damage at seven counters read
  once at the condition value (−11.1).
- Shown by fix round 1's verification (2026-12-15): drawbacks whose SIDE the link facts
  misread, which the drawback fix now exposes: Emberwilde Captain (damage to the attacking
  opponent read as yours, −3.96), Bomb Squad (the fused creature's controller read as you,
  −3.36), Dash Hopes (any player's optional payment, −2.88). Westvale Abbey's payment is
  read once (−0.834) while the token count repeats the ability it pays for (0.743 uses: the
  verifier's hand value −0.743). An unrated drawback counts in full on a face with no other
  life (City of Brass −0.846, the verifier's hand value equal) and at the stated event
  share (0.5) beside a main effect, on top of a leave trigger's own leave share (Illusions
  of Grandeur's −5.633 × 0.5): one reading to settle before a reader.

## The reviews, the merge gate and the merge (the coordinator, 2026-12-15)

- The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-life-number.md`) said NOT
  YET on two code faults (the floor blind to tokens; a mandatory drawback on an unrated trigger
  dropped), with seven hand recomputations within 1% of the code (Blood Tithe, Celestial Force,
  Erebos, God of the Dead, Snuff Out, Toxic Deluge, Lightning Bolt, Flame Rift) and the shared
  summing refactor read as bit-identical. Fix round 1 answered both; the same reviewer, not
  the fixer, verified it (MERGE AFTER TEXT FIXES: the bullet above), with hand values for City
  of Brass (equal) and Westvale Abbey (−0.743 against −0.834, recorded above).
- The coordinator's reading G175: "target player or planeswalker" damage with no creature
  alternative is THEIRS, not AIMED.
- The merge gate on `be11181a` (the fix round's head, rebased onto main `a45ef99f`): the whole
  pool compared with main's baseline: no number, link fact, link value, lane or need page of
  any other family moved on any of 35,447 cards ("nothing the tuner reads moved": no scoring
  run); the source stamp equal; CI's checks passed (16,617 tests in the main suite). The life
  links and the life number are not in the kit's dump: their proof is the builder's census and
  the reviews.
- Nothing reads `life_moved`. The section above is the list a reader's slice must clear first.

