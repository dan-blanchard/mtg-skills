## Amendment, 2026-11-30: the stated values, measured

Dan decided what each stated input of the two numbers becomes, the inputs were measured from
six sets of 17Lands replays (E25, `~/mtg/tuner-work/cause-graph/e25-measured-values.md`) and from
the engine's Commander and Brawl games (E24, `e24-engine-measurements.md`), each measurement was
reviewed independently (`drafts/review-e25.md`, `drafts/review-e24.md`), and a value is used only
as far as its review allows. E15's per-cast check was corrected on the way (its rule dropped every
cast whose own trigger went off) and E19 re-measured. The twelve decisions were built one at a
time, each with a dump of both numbers over every Commander-legal card with a link on the three
boards and a diff explaining every move (`impact/measured-values-diff-01.txt` to `-12.txt`).

**What reads what.**

1. *Conditions*: a condition its controller meets (a cost paid or a way the card was cast;
   raid's "if you attacked this turn"; "if you do" or "when you do" after a "you may" of theirs
   under no condition of its own) is priced at 0.9, any other at 0.5
   (`reads.effect_condition_owned`, `DeathLink.own_condition`, `ManaLink.own_condition`).
2. *Narrowings*: the catch-all splits into the shares E25 measured.
3. *Abilities that ask mana* are used at the measured rate for what they ask (`Board.activated`),
   not on half your mana.
4. *A trigger on your own creature dying or leaving* goes off at the measured rate a round
   (`rate_event`); a "leaves the battlefield" trigger on your creatures is now priced.
5. *Supplies* a cost spends are measured flows (graveyard, spare cards) and stocks past a reserve
   (lands past five, life above the winners' lower quartile).
6. *The spread of creature counts* replaces every Poisson reading (`Board.none_named`,
   `at_least`, `past_kept`); a creature in combat with the card is there whenever the use comes,
   and an ability of a creature card that is out counts your creatures with it among them.
7. *A planeswalker* stays on its own curve (`stays_as` "planeswalker").
8. *"With a counter on it"* takes the creatures the card marks itself where it places that
   counter (`deaths.counter_placements`, `impact.own_counters`).
9. *A card's number* is the best link within one ability and the sum over separate abilities
   (`sum_by_ability` over `deaths.ability_key`): a spell's modes, abilities that sacrifice the
   card as they are paid, its {T} abilities (CR 107.5), an Aura's abilities on the creature it
   enchants, and a trigger phase reads twice each share one key; a use from the hand (cycling,
   channel) is the alternative to casting. The hundred largest movers were read against their
   text; two residual double counts are in the backlog.
10. *Counts the board did not carry*: an opponent's hand, your lands, your lands of one basic
    type, the greatest power, by turn; devotion and the colours among your permanents by a stated
    proxy.
11. *Combat shares*: limited's on every board, Dan's decision after seeing the engine's.
12. *E15 corrected*: a kill of no fixed size 1.00, a fight 0.83.

**Every board input** (L limited, B Brawl, C Commander; "measured" names its script and output
under `~/mtg/tuner-work/cause-graph/impact/`; E25's are `e25_measure.py` pooled by `e25_pool.py`,
E24's `e24_measure.py`):

| input | L | B | C | source | decision |
|---|---|---|---|---|---|
| `reaches` (games lasting N own turns) | 8.9 turns | 9.2 | 10.5 | measured: `board_counts.py`; E17 `inputs-brawl-engine.json`; `reaches.py` | 2026-11-30 (phantom turn) |
| `survives_creature` | followed, 0.741 at 1 | steady 0.17 a turn | steady 0.25 | measured: `survival.py`; E20 `engine_survival.py` | 2026-11-29 |
| `survives_other` | 0.824 at 1 | L | L | measured (L); stated (B, C) | 2026-11-29 |
| `survives_planeswalker` | KM 0.774 / 0.643 / 0.531 / 0.446 / 0.382, then 0.14 a turn | KM 0.674 / 0.469 / 0.357 / 0.271 / 0.181 (rough) | L, stated | E25 item 9, `e25-09-planeswalkers.txt`; E24 H2 | **7** |
| `survives_rock` / `_mana_creature` / `_land` | measured | L | L | `rock_stay.py`, `land_stay.py`; stated (B, C) | 2026-11-30 |
| `creatures` / `your_creatures` | 1.61 / 2.10 | 1.36 / 1.92 | 1.64 / 2.73 | measured: `board_counts.py`; E17; E16 | 2026-11-29 |
| `arrivals` | 0.56 | 0.71 | 1.10 | measured: `arrivals.py`; E17; E16 | |
| `your_spread` / `their_spread` | by turn and pooled, 0 to 10+ | by turn (rough), 6+ at 7.0 | by turn (rough), 6+ at 7.0 | E25 item 8; E24 dumps, every count (`e24_spread_full.py`), the 6+ bin at limited's measured mean; `links/spreads.py` by `measured-values-tools/spread_tables.py` | **6**, review |
| `toughness_at_most` | measured | measured | measured | `toughness_tail.py` | |
| `cards_seen` | 16.8 | 16.8 | 18.8 | measured (L); scaled, stated (B, C) | 2026-11-28 |
| `removal_fraction` (line) / `wipe_line` / `removal_floor` | 0.2 (line 0.20) / 0.75 / 2 | 0.2 (0.20) / 0.75 / 2 | 0.5 (0.50) / 2 / 3.76 | the line a share of a plain kill spell with no level (`plain_kill`, timed: 1.00 a cast; the plain kill spell itself takes `kill_level`, but the line does not move with it: Dan's ruling B of 2026-12-01): Dan's 0.5 (C); the fitted 0.2 (L, B: the coordinator's reading); wipe as before; Commander's floor a stated stopgap ("the Commander floor's stopgap"), the two-player floor as before | 2026-12-03 |
| `timed_sweep` / `timed_sweep_delay` / `modal_sweep_share` | 1.233 / 2.79 turns / 0.747 (held out 1.261 / 2.87) | L | L | `cast_board.py` (26 sets, the corrected tidy tables: unchanged), rule C, read only inside the measured population (`_timed_sweep`); `modal_sweeps.py` (18 cards); delay unscaled, stated (B, C) | Dan, 2026-11-30 |
| `kill_level` | a timed single-target removal of an opposing creature, on every reading it has: 0.915 removed a cast, own turn with no attack (every cast pooled 0.937, biased up about 0.02 by attack turns). MEASURED on spells; CARRIED from kill spells to every other timed delivery (the card's own enters trigger, whose one clean card, Fear of Abduction, read 0.891 a cast, 0.947 of it; an ability counted once, a planeswalker's minus among them; an Aura on its host; a Saga chapter; a granted one-shot; a delayed, face-up or cast trigger); never a sweep, an edict or an untimed use | L, carried | L, carried | MEASURED, E31: `e31_kill_level.py` → `e31-kill-level.json` / `.txt`, cards in `e31-card-lists.txt` (35 clean card-sets, 32 cards, 20 sets, 302,655 casts; bootstrap 0.908 to 0.922; held out 0.989 number over measured); re-derived independently, `review-e31/rederive_e31.py` | Dan, 2026-12-01 |
| `spell_fight_share` | a fight spell's and a bite spell's share of `kill_level`: 0.96 (fights 0.960 on 13 cards and 190,948 casts; bites 0.956 on 23 cards and 665,198 casts; fight minus bite -0.025 to +0.045); a bite by the link's own facts, damage a creature deals itself none (`deaths._bites`: Cut Propulsion) | L, carried | L, carried | MEASURED, E31 (the same) | Dan, 2026-12-01 |
| `timed_bite` / `timed_fight` | a fight or a bite no spell delivers: 1.0 (a plain kill) / 0.867 of a plain kill per castable game; with the level carried, save by the card's own enters trigger (no level) | L | L | `per_game_casts.py`, `per-game-casts.txt` (bite 0.993, fight 0.652 / 0.751 per game, measured on spells), CARRIED; E31's enters-fight class (5 cards, 0.813 of the level) failed its held-out test and keeps this | Dan, 2026-11-30; 2026-12-01 |
| `arrival` (limited) | the share of seen copies cast in each round of own turn 1..21, by class (creature, other permanent, instant or sorcery, single-target creature removal spell, timed creature sweep; adventure spell faces tabled) and mana value 0..7+ | MEASURED (E29 v1.1, 25 sets, 246M seen copies; the removal and sweep rows E29 v1.2) | — | `e29_measure.py`, `e29_pool.py` → `e29-arrival.json`; `e29_board_tables.py` → `data/arrival.json` | Dan, 2026-11-30 / 12-01 |
| `arrival` (Brawl, Commander) | the same, MODELLED from each board's reaches, cards seen and mana with limited's hold carried (the point of a band: no hold / limited's / twice; mana value 7+ limited's measured row) | — | STATED (modelled) | `e29_pool.py` `model_boards`, `e29_board_tables.py` | Dan, 2026-12-01 |
| `stay_by_copy` | limited's COPIES of a creature or another permanent whose own cast stint is in play at the end of own turn s + k, among those cast on own turn s whose game reaches it, by class, mana value 0..7+ and s (cost-feature cards and Rooms left out; a mana value under 200,000 seen copies pooled toward 3: other 0 / 1 and 6 / 7; null under 200 copies reaching); mana creatures, rocks and planeswalkers keep their curves; tokens and lands (`other_land`) keep E29's stay and, for lands, the other-permanent arrival (not a land's own) | MEASURED (E32's stay; 25 sets, 99.4M creature and 20.5M other seen copies, 3,844 and 1,233 card-sets); creature mana value 0 CARRIED from 1 (no copies) | — (their own stays) | `e32_stay_table.py` over the fact tables (`card_groups.e89d2565`) → `data/stay.json`, `e32-stay-table.txt` / `.json`; every cell the review's (`review-e32/out/alt.json`) to 1e-6 | Dan, 2026-12-01 |
| `stay_by_cast_turn` | E29's stay by class (the card's id, pooled over mana value): since 2026-12-01 read only where `stay_by_copy` has no cell, for a token a card makes, and for a land read as another permanent | MEASURED | its own curves | `e29-arrival.json` `after_arrival.stay_by_cast_turn` | E29 v1.1; Dan, 2026-12-01 |
| `your_mana` (limited) | lands and mana permanents, E24's definition (start of turn N + 1) | MEASURED (E29 section D) | E24 | `data/arrival.json` `limited_mana` | E29 v1.1 |
| `presence` | a narrowed timed kill of what a creature IS (colour, colour count, type, keyword, supertype, card type, an or of them, measured as the or): the share of games the opponent has a matching creature in play from the kill's cast on over any creature (87 tokens; 1 at 0, a card of the sets meeting it; Goblin-or-Orc, Reflection, Sliver, horsemanship absent from the 26 sets: main's share) | L, `1 - (1 - p)` | L, `1 - (1 - p)^3` (stated) | `m9_presence.py`, `m9-presence.txt`, `data/narrowing_presence.json` (every game, `strict_only`, E29-weighted) | Dan, 2026-12-01 ("Measured presence for identity kinds") |
| `sacrifice_conditional` | an own condition that gives up a creature of yours (`DeathLink.gives_up`), 0.768 of the reading with the condition at 1 (the rest of the own group 0.88); read divided by `kill_level` where the kill takes it (superseded on 2026-12-02 by the one condition value, the amendment "one value for every condition"): the field is deleted | L (carried) | L (carried) | STATED since 2026-12-01: first measured by `sacrifice_kinds.py`, `sacrifice-kinds.txt` (10 cards, 66,493 casts) on the own rule's biased count; E31 could not measure it again (Q2b failed leave-two-out and its held-out test) | the sixth review; Dan, 2026-12-01 |
| `counted_sweep_share` | a sweep sized by a count the board has no figure for, 0.817 of a plain full sweep per cast | L (carried) | L (carried) | `counted_sweeps_measure.py`, `counted-sweeps-measure.txt` (5 cards, 21,516 casts) | the fifth review, 2026-12-01 |
| `timed_named` / `timed_named_k` | a narrowed timed kill's kind's per-game figure over a plain kill, read at most 1 (20 kinds; flyer-only's 0.334 confounded, not read); any other kind the curve `1 - (1 - s)^k`, k 6.62 FITTED, not measured (least squares on 17 kinds with s from 0.177 up, three kinds of five cards setting it, five at a stated s; an extrapolation below 0.177); INTERIM: where s rests on a stated default (`names_stated`) main's share, no curve; several narrowings the smaller; more opponents `1 - (1 - s)^(k x P)` and `1 - (1 - f)^P` (stated); combat-only kills and the combat narrowings (`BlockingSource`, `DealtDamageThisTurn`) keep main's reading | L (curve on its own s) | L (curve, raised for three opponents) | `narrow_kinds.py`, `narrow-kinds.txt`; `m7_m8.py`, `m7-m8.txt` (fitted) | Dan, 2026-11-30 ("Measured by kind"; M7); interim rule, the sixth review |
| `token` | 0.18 | 0.26 | 0.29 | measured: `narrowing_shares.py`; E17; E16 | |
| `one_colour`, `flying`, `legendary`, `mana_value_at_most`, `power_at_most` | measured | L | L | `narrowing_shares.py`; stated (B, C) | 2026-11-29 |
| `artifact` | 0.094 (was 0.101) | L | L | E25 item 2, `e25-02-narrowing.txt` | **2** |
| `colourless` / `multicoloured` | 0.188 / 0.098 | L | L | E25 item 2 | **2** |
| `even_mana_value` | 0.632 (a chosen parity: the larger, stated) | L | L | E25 item 2 | **2** |
| `historic` / `enchantment` | 0.177 / 0.044 | L | L | E25 item 2 | **2** |
| `entered_this_turn` / `_yours` / `controlled_since_turn_began` | 0.348 / 0.024 / 0.652 | L | L | E25 item 2 (the opponent's turn; yours, for a use at sorcery speed) | **2**, review |
| `one_subtype` | 0.05 | 0.05 | 0.05 | stated | **2** (kept) |
| `other_narrowing` (the true remainder) | 0.5 | 0.5 | 0.5 | stated | **2** |
| `with_counter` | 0.2, or the card's own placements | same | same | stated; own placements read | **8** |
| `victim_creature` | 0.25 | 0.25 | 0.25 | stated | 2026-11-29 |
| `blocked` / `blocks` / `attacking_in_an_attack` / `blocking_in_an_attack` | 0.25 / 0.10 / 0.69 / 0.21 | L | L | E20 `combat_shares.py`; stated (B, C; E24's measure the pilot) | **11** |
| `attack_rate` | 0.42 | L | L | E20; stated (B, C) | **11** |
| `unsized` / `fight` | 1.00 / 0.83 | same | same | E15 corrected: `kills_per_cast_v2.py`, `e15-recheck.txt` | **12** |
| `own_conditional` / `conditional` | 0.86 / 0.67; read divided by `kill_level` where the kill takes it, so a conditional kill does not move (superseded on 2026-12-02 by the one condition value, the amendment "one value for every condition"): `own_conditional` is deleted, `conditional` 0.70 multiplies the level | same | same | STATED since 2026-12-01: first measured by `cond_kinds.py`, `cond-kinds.txt` (26 sets, the own rule's casts, a count since found biased: 17lands-tidy `TRAPS.md`); E31's condition classes failed its rule (one card each, or Q2b's spread) | Dan, 2026-11-30; 2026-12-01 |
| `spare_mana` | 0.5 | 0.5 | 0.5 | stated. Superseded for activated abilities by the use rate (the `use_grid` row below, Dan's rulings of 2026-11-30); still read by an X in the cost, a land's {T}-only ability and activations from the hand | as before |
| `activations` (recorded, read by neither number) | 0.193 / 0.134 / 0.162 / 0.139 / 0.088 (rough) | L x 0.213 / 0.138 | L x 0.276 / 0.138 | `measured_activations.py`, `measured-activations.txt` ({T} kept, one population); E24 G2 | **3**: superseded by E28's use rate (the `use_grid` row below); recorded, unread |
| `use_grid` / `use_free` / `uses_when_used` (the use rate) | a repeatable activated ability's turns with a use by mana cost and mana left; a cost with no mana by kind; uses on a used turn (one where the cost holds {T}, CR 107.5) | L, CARRIED (stated) | L, CARRIED (stated) | MEASURED for limited on E28 v5.1's population, `e28_use_grid.py` (pumps, draws, equip, crew and the like); for removal CARRIED: none of the 26 sets has a creature with a repeatable {T}-only kill, so Visara, Royal Assassin and Masticore read a rate pooled from other abilities | Dan, 2026-11-30 |
| `second_copy_seen` | a cost discarding another card of the same name (grandeur): 0.029 of games see a second copy (uncommons; rares 0.010, mythics 0.005, Skoa 0.024); none in a singleton deck | — (singleton) | — (singleton) | MEASURED: `second_copy.py`, `second-copy.txt` (17Lands strict games, 26 sets) | the eighth review, 2026-12-01 |
| `event_rate` (any other trigger event) | 0.5 | 0.5 | 0.5 | stated | **4** (kept) |
| `your_deaths` / `your_leaves` | by turn, 0.313 / 0.397 a round pooled | 0.202 / 0.307 | 0.473 / 0.593 | E25 item 4, `e25-04-own-creatures-leaving.txt`; E24 D (fit) | **4** |
| `graveyard_per_turn` | by turn, 0.62 a round (rough) | 1.09 | 1.04 | E25 item 5; E24 F (fit) | **5** |
| `spare_cards` | by turn, 0.27 a turn (land cards past five) | L | L | E25 item 6 (owner's rule); stated (B, C) | **5** |
| `your_lands` / `lands_kept` | by turn / 5 | by turn / 5 | by turn / 5 | E25 item 10; E24 I (fit); 5 stated | **5**, **10** |
| `your_life` / `life_kept` | by turn / 10 | by turn (rough) / 12.5 | by turn (rough) / 20 | E25 item 7 (winners' lower quartile 10); E24 E; half the starting life stated (B, C) | **5** |
| `spare_land`, `_two`, `_three` | measured | L | L | `land_stay.py`; stated (B, C) | 2026-11-30 |
| `land_drop` | measured | L | L | `land_drop.py`; stated (B, C) | 2026-11-30 |
| `their_artifacts` / `_enchantments` / `_lands` | measured | measured | measured | `opponent_permanents.py` | 2026-11-30 |
| `their_hand` | by turn | by turn (rough) | by turn (rough) | E25 item 10; E24 F | **10** |
| `your_greatest_power` / `all_greatest_power` (turns with a creature) | by turn | 2.96 / 3.36 (rough) | 4.42 / 5.47 (rough) | E25 item 10 (printed power); E24 I; the turns with none from the spread unless the card is a creature that is out | **10**, review |
| `devotion_per_land` | 0.5 x your lands x colour share | same | same | stated, for the owner | **10** |
| colours among your permanents | the card's own colours | same | same | stated | **10** |
| `tapped_land_cost` / `tapped_land_net` | 1.09 / 0.95 | L | L | E25 item 11a, `e25-11a-tapped-land-turn.txt` (read by nothing yet) | recorded |
| `TRIBE_SHARE`, `SACRIFICE_SHARE`, `EXTRA_LAND_TURNS`, `UNCOUNTED`, `X_COST_VALUE` | 0.5, 0.5, 2, 1, 3 | same | same | stated | 2026-11-29 / 30 |

**How much moved** (Commander, the removal number on opponents' creatures, cards moving by more
than 2%; the removal line and the wipe line crossed up / down): 1 conditions 130, +50 / 0 and +7 /
0; 2 narrowings 35, +1 / 0 and 0 / -3; 3 activations 190, 0 / -56; 4 own creatures 7; 5 supplies
17, 0 / -1; 6 spread 3,773, +4 / -87 and +2 / 0; 7 planeswalkers 8; 8 own counters 6; 9 sums 92,
+2 / 0; 10 counts none (the mana number: 13 cards); 11 none; 12 unsized and fight 261. Over all
twelve, 4,711 Commander-legal cards counted toward Commander's removal row and 4,624 do now; the
wipe row went from 627 to 633. The five precons the removal fixes were checked on read 3.60,
3.84, 5.55, 2.75 and 3.40 expected removals a game before and 3.58, 3.83, 5.29, 2.74 and 3.38 now,
against the floor of 5. The largest falls are priced activations (Shattergang Brothers 9.51 to
2.93, Contested Cliffs 6.07 to 1.10); the largest rises, abilities added (Eye of Singularity 4.92
to 9.83, Festering Evil 3.65 to 6.69), conditions of one's own (Desolation Giant 2.46 to 4.42) and
a narrowing now read (Defiler of Souls 0.27 to 3.34).

**Stated for the owner, and limits**: the backlog's "What the measured values left".
