## Amendment, 2026-12-18: The boost number: one-turn boosts delivered by abilities (slice B5)

A one-turn boost that an activated, loyalty or attack-triggered ability delivers reads its
measured use rate (M-T2) times half a round of its lasting reading. A spell's one-turn boost
keeps the trick number (B4). Read by nothing the tuner uses (`test_nothing_reads_the_number`);
not scored.

### The owner's decisions it builds

Decisions 13, 14, 18, 24, 25, 29, 30, 32, 61, 65; G220, G223, G224; the ruling on KA7b.

### The unit and the formula

Unit: points of win chance per seen copy (`WIN_POINTS`); every sized part STATED.
`w(u)` = `impact.turn_weights(printed_value(card), board, stays_as(card))`; `A(a)` =
`arrivals_impact.arrival_rows(card, board)` (the arrival turns and their weights); round `u`
= the opponent's turn after own turn `u`, then own turn `u + 1`.

    B = sum_u w(u) c [f_own s_own G_own(u) + f_opp s_opp G_opp(u)] + sum_a A(a) f_own s_arr G_arr(a)
    c = min(1, 1 / (f_own s_own + f_opp s_opp))
    M = mana_in [sum_u w(u) (s_own kbar_own P(u + 1) + s_opp kbar_opp P(u)) + sum_a A(a) s_arr kbar_arr P(a)]

- `f` = `read.half_round[held]`: `turn` (1/2, 1/2); `next turn` (1, 1/2) (G223: a one-turn use
  is half a round; "until your next turn" a whole round, capped at 1 by `c`).
- `s_own`, `s_opp` = the cell's use-turns per ROUND out (G224); a sorcery-speed unit reads
  `s_opp = 0` (CR 602.5d; the ruling on KA7a/b: its cell cannot test it); a loyalty unit own
  turns only (CR 606.3; unsized now: L thin).
- `s_arr` = `arrival[row].per_arrival` (uses on the arrival turn per arrival, by row, pooled
  over bands and speeds; G224's arrival term, odd offer 9); its k shares `arrival[row].k`, 4+
  at the cell's own mean.
- `G(u)` (`_turn_worth`): stacked P/T `sum_k pi_k g(k d)` (CR 613.4c; 4+ at its mean,
  fractional k read linearly between whole counts); an attack trigger on ONE creature
  `kbar g(d)` (each fire a fresh attacker); a keyword `g` once (CR 702.2f, 702.9c, 702.19g:
  redundant instances).
- `g` (`_gain`): self = `bi.stock_gain(body, u, before, after, D, worth=_rent, to_kind)` plus
  each granted column the body does not print; one = `pick_reach x cell_gain` (1 for a
  creature card's own ability, `p_others_given_1` for "another", `p_at_least_1` otherwise; the
  board-weighted mix); group = `group_reach x cell_gain` (`_anthem`'s inner term).
- `P(t)` = `mana_impact.tapped_price_on(t, "use")` (decision 24); own uses priced on own turn
  `u + 1`, the opponent's on `u`; a trigger asks none. Reported as the boost family's figure
  "abilities' mana" (MANA_WITH_A_USE, negative, STATED, INFO "never added"), like B3's equips;
  the mana family reads nothing of it.
- A card: each ability unit once (two links of one unit read one worth: Shifting Ceratops),
  `sum_by_ability` over units, `asked` summed.

#### The inputs (statuses as each part's `inputs` prints them)

| input | read by | file / key | limited | Brawl, Commander |
|---|---|---|---|---|
| use-turns per round out | `ability_boost_rates()` | `rows.<key>.own|opp.rate` | measured | carried (decision 65) |
| k shares, 4+ mean | same | `rows.<key>.<side>.k`, `mean_k_4plus` (k_pooled under 200 use-turns: the row's) | measured | carried |
| arrival-turn uses | same | `arrival.<row>.per_arrival`, `.k` | measured | carried |
| half a round | same | `read.half_round` | stated (G223.1) | stated |
| turns out, arrival | `turn_weights`, `arrival_rows` | the board | measured | stated (own timing) |
| rents, mix, count, band difference | B1/B2 readers | `body_presence.json`, `boost_inputs.json` | as B2 | as B2 (count: the board's own, stated) |
| a use's mana | `tapped_price_on` | `tapped_land_price.json` `price.use` | stated | stated |

The inputs file `data/ability_boost_rates.json` (34 cells, 13 thin; sha256
`413d905cc677d8f8004f0ba076298b6ca55b5701b4da89d8c73fb2a1801b8c4e`) is written by the plan's
`make_inputs.py` from the re-derived run; `meta.lower_bound_rows` = T1 and T2.group (KA6; the
ruling on KA7b).

### Scope

Sized: a `BoostLink` held one turn whose trick word is `NOT_A_SPELL`, delivered by an activated
ability, a loyalty ability or `triggered:attacks`, aimed at your own creatures, fixed amount,
P and T >= 0, not parked, not conditional, whose rate cell exists and is not thin. Rows: A1 /
A2 / A3 (activated: self / one / group), K.act (keyword only), A.cost, L (thin: every loyalty
unit unsized), T1 (thin), T2.one, T2.group, K.trig. Unsized with a word (`ALL_WORDS`): event
triggers (`EVENT`, 260 played cards), counted (66), step triggers (`PHASE`, 50), thin cell
(`THIN`, 47), conditional (39), B2's narrowed words (32), opponents' (18), mixed with another
family (17), protective (16), no body (15), lowers (13), X (11), multi-target (9), attached (8),
noncreature attack trigger (7), `LAND` (a land's activated or loyalty boost: the rate was
measured on nonland permanents; A2's measured sets held 3 land card-sets of 14, T2.one 2 of
16, T2.group 1 of 11), and a few more. Reyav, Master Smith and Duskana read B2's
`NARROWED_PICK` (a filtered attack watch: offer 12 (b)).

### Rules (as `rules-lookup --rules-file comprehensive-rules-20260619.txt` returns them)

- 514.2: "all 'until end of turn' and 'this turn' effects end" in cleanup: a one-turn boost
  lasts its turn. 611.2a: an effect lasts as long as stated.
- 613.4c: "Effects and counters that modify power and/or toughness ... are applied": k uses stack.
- 613.4b: "Layer 7b: Effects that set power and/or toughness to a specific number or value are
  applied.": a unit that sets base power or toughness is an animation, not a boost (`ANIMATION`).
- 602.5b: "If an activated ability has a restriction on its use (for example, "Activate only
  once each turn"), the restriction continues to apply to that object even if its controller
  changes.": the restriction is the ability's own: one use a turn (`once_a_turn`).
- 602.5d: "Activate only as a sorcery" means the player must follow the timing rules for casting a
  sorcery spell: no use on an opponent's turn.
- 606.3: a loyalty ability only in a main phase of your turn with an empty stack, one a turn.
- 603.2 and 508.1m: "Any abilities that trigger on attackers being declared trigger."
- 603.4: an intervening "if" (the `CONDITIONAL` word).
- 702.2f, 702.9c, 702.19g: multiple instances of deathtouch, flying, trample are redundant: a
  keyword is counted once.
- The half round is the lane's own reading (G223), not a rule. Purphoros's rulings (2020-01-24)
  say a God's abilities function regardless of whether it is a creature.

### Built from the shared reads, extended, never cloned

`boost_impact.stock_gain` (was `_stock_gain`, a `to_kind` added) over `grown_body`;
`pick_reach` (was inside `_on_others`); `trick_impact.face_types`, `other_families(unit=)`;
`BoostLink`'s unit facts `sorcery_speed`, `other_cost`, `loyalty_ability`, `gates`,
`watch_narrowed`, from `reads.at_instant_speed`, `iter_cost_leaves`, `trigger_gates` and
`deaths._narrowing`.

### The registry and the coverage words

The boost family dispatches an ability link to B5; "abilities' mana" is a new Figure after
"equips"; `_boost_read` adds B5's `yours` to B1's.

### The odd offers as decided

1 (a) a B1 counter part and a B5 part of one card ADDED (7 cards' `yours` change after the fix round, 9 before); 2 (a) a
thin band reads its row over bands, marked; 3 (a) A2's k uses stacked on one creature; 4 (a) a
new module and the Figure; 5 (a) phase triggers unsized `PHASE`; 7 a `sorcery_speed` fact;
9 (a) the arrival-turn uses added at the row's per-arrival rate; 10 (a) T2.group a lower bound,
marked; 11 (a) Purphoros read as a creature card's own ability; 12 (b) a filtered attack watch
unsized with `NARROWED_PICK`; 13 (b) a land's activated boost unsized, `LAND`. Left out: every
unsized word above, enter / cast fires (G223: INFO), loyalty (thin), phase triggers (a step
fact later).

### The census

`slice-kit census 6352bf709 <head> --played`, only the boosts family moving, on each of
brawl, commander and limited: `cells 4634  differ 865  cards 728  gained 137  lost 0
status_chg 0  word_chg 800` (the first build read `differ 878  gained 150  word_chg 806`).
7 cards' `yours` change on each board (their B1 part plus their B5 part: Psychic Frog, Heliod,
Hardened Academic, Leonardo the Balance, Valiant Knight; and Baylen and Sandstorm Salvager,
whose one activation carries both a counter and a keyword); 72 cards gain a `yours` on
limited (78 before the fix round). Edgar, Ancient Bloodlord's and Body Dropper's B5 part is
out (MIXED): each keeps its B1 figure. The fix round against the first build
(`impact/boost-number-b5/fix-round/changed-cards.txt`): nine cards' figures change on each
board (Body Dropper 4.1845 -> 4.0743, Edgar 0.6871 -> 0.5738, Metalhead 0.1215 -> 0,
Dross Hopper 0.0742 -> 0, Turtle-Duck 0.1694 -> 0, Werewolf Pack Leader 0.1115 -> 0, Reptil,
Dinomorpher 0.2374 -> 0, Blazing Rootwalla 0.1277 -> 0, Snarling Wolf 0.4332 -> 0.2967;
limited); 35 more cards already at no figure change their word only (21 to ANIMATION:
fifteen manlands, four planeswalkers, Iron Suitcase, Nogi; 14 to MIXED). No trick (B4) card's figure moves.

### Hand examples (points / mana; largest term)

- Knight of Dusk's Shadow: limited 0.450954 / 0.729701 (own turn 5, 0.0791); Brawl 0.405726 /
  0.695183; Commander 0.383923 / 0.608381.
- Purphoros, God of the Forge: limited 0.203902 / 0.328613 (own turn 7, 0.0255); Brawl
  0.171048 / 0.305024; Commander 0.191922 / 0.304284.
- Dauntless Veteran: limited 1.220457 (own turn 6, 0.1743); Brawl 1.038282; Commander
  1.081133.
- Kagha, Shadow Archdruid (K.trig on itself, 1/4: deathtouch's measured rent on the kind
  neither medium): limited 0.328658; Brawl 0.282827; Commander 0.298721 (the reviewer's hand
  values, pinned in `test_an_attack_trigger_reads_its_fire_rate`).
- Snarling Wolf (once a turn, k = 1): limited 0.296680 / 0.616187 (`hand_once.txt`).

### The coverage line

The builder's own line (run before the fix round, against a dump of `6352bf709`) is superseded by the merge gate's, in "Merged" below: on the played pool 48 cards go from partly to covered, 0.32% of nonland play weight (Psychic Frog, Resplendent Angel, Vito, Thorn of the Dusk Rose, The Wind Crystal, Zookeeper Mechan); the rest of the cards that hold such a boost stay partly covered by another open unit, or are unsized here with a word.

### What the fix round changed (the review, G233)

Three population faults, each its own commit with a test and a mutation that fails it: (1)
`trick_impact.other_families` compares a link's unit through the registry's own unit read
(`fam.unit`), so a sacrifice cost on the pump's ability (a leave link, whose unit is an
index) reads MIXED (Body Dropper, Edgar, Metalhead, Dross Hopper); the function is shared with
the trick number, whose figures do not move; (2) an ability that sets base power or
toughness is an animation (`BoostLink.sets_base`, from the unit's `SetPower` /
`SetToughness` tags; CR 613.4b sets, 613.4c modifies): Turtle-Duck, Werewolf Pack Leader,
Reptil, Dinomorpher; (3) "Activate only once each turn" reads k = 1
(`BoostLink.once_a_turn`, the unit's `OnlyOnceEachTurn` restriction): the use-turns', the
arrival turn's and the mana's k shares are {1: 1} (Snarling Wolf, Blazing Rootwalla). A part
that crosses no band carries no mana (the review's hand value for Rootwalla's mana, 0.2794,
is not carried (G234: kept as the code has it). The K.trig row has its hand-valued test (Kagha).

### Left out

Every unsized word above; enter / cast fires (G223: INFO); loyalty (thin); phase triggers (a
step fact later); an ability beside another family's effect on the same unit (MIXED: a
sacrifice or other leave link, a token, mana); an ability that sets base power or toughness
(ANIMATION: the manlands, Turtle-Duck); a once-a-turn ability's stacked uses (now k = 1; the measurement run held such units, Mindful Biomancer,
Festerleech and Dire Wolf Prowler, in A1's k shares).

### BEFORE ANYTHING READS THIS NUMBER

1. Every part is STATED (a stated lasting reading times a rate; half a round is a reading).
2. Rates are pooled over game turns and the row's cards, by mana band and speed; a card's own
   rate is not read; thin bands read the row (marked).
3. T1 and T2.group are LOWER bounds (KA6; the ruling on KA7b).
4. The rate says how often, not what a use was worth (firebreathing's +1.234 life a use-turn is
   not a part).
5. Brawl and Commander carry limited's rate onto boards with more creatures (decision 65).
6. "Out at a turn's start" is read as `w(u)`'s stay (KA7c unchecked: stated).
7. The arrival term reads its row's rate pooled over bands and speeds.
8. A self-grower's band rate holds some of its own growth (gross, marked).
9. Haste a pump grants is the arrival attack (unread, marked).
10. A God (Purphoros, God of the Forge; Heliod, Sun-Crowned) is read as a creature card's own
    ability; a God's devotion condition is unread by every number that counts its body.
11. The lanes are not switched: nothing the tuner reads moves.
12. One activation that carries a +1/+1 counter (B1) and a one-turn keyword (B5): Baylen,
    the Haymaker and Sandstorm Salvager: is one event, its two parts' worth
    added, each part at its own number's rate (G233.1; the coordinator's ruling: kept as
    built; the backlog holds the line to read the B1 part at the measured ability rate when B1
    is next opened).
13. The ceiling with the arrival term (decision 61): a use on every turn may read above half
    the lasting reading by the arrival turn's measured half, since B2's lasting reading does not
    count that turn (G233.2: accepted).
14. T2.group's parts carry the `K_POOLED` mark although no wider pool exists for its opponent
    side (one use-turn): its k shares are then the cell's own, flagged all the same
    (harmless: that side's rate is 4e-6).
15. The animation fact reads every unit of the ability key; a planeswalker's loyalty abilities
    share one key, so Tezzeret the Schemer's -2 (+X/-X) reads ANIMATION from its -7 (unsized
    anyway). A once-a-turn part prints `K_SHARES` measured though its k is the restriction's
    {1: 1} (Snarling Wolf).

## Merged (2026-12-18)

- The merge gate on `8160dba09` (on main `0ca745351`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 10806; boost 10806; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 3039; boosts 3039 cards, 3099 cells (changed word 3039, gained a figure 548, moved 12); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (fa22ea45fea8)
- CI's checks (run the way CI sees the machine): 9 suites done, 21827 tests passed (18349, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 42.1% (4,695), the land drop 0.3% (29), partly 48.2% (5,376), unread 9.4% (1,042), other 0.0% (0)
  - nonland, play-weighted: covered 48.2%, the land drop 1.7%, partly 41.4%, unread 8.7%, other 0.0%
  - lands, cards (726): covered 1.2% (9), the land drop 65.2% (473), partly 29.9% (217), unread 3.7% (27), other 0.0% (0)
  - lands, play-weighted: covered 0.9%, the land drop 83.0%, partly 14.0%, unread 2.1%, other 0.0%
  - nonland: 50 cards changed class (0.32% of play weight); covered +48 (0.32%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Built from a split work order (two Opus planners, a Sonnet builder), pre-reviewed, reviewed by an independent Opus reviewer (nine faults: three population faults fixed in code by a Sonnet fixer, each with a test and a mutation; text), the fix round verified by a fresh Opus verifier (merge after text fixes: applied).
