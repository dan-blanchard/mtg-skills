## Amendment, 2026-12-18: the boost number: Auras and Equipment

Slice B3 of `drafts/design-boosts.md` sizes the static an Aura or an Equipment gives the
creature it is attached to (`held == attached`, `who == bearer`), on your average creature,
in points of win chance, STATED. An Equipment reads as rents while it is out, and its equip
(the attach of the card itself to a creature it names) mirrors that worth, counted once on
the statics (`EQUIP_MIRROR`). An Aura reads as a stock from its cast. An Equipment's equips'
mana that had a use is a second figure beside it, negative, never added to the points. 421
played cards gain a boost figure on each board (469 cards change their boost cells). Coverage:
+147 played cards to covered (+0.85% of nonland play weight, none lost; `coverage-summary.txt`, against the baseline `ea4d4da2`). Nothing reads the number (`test_nothing_reads_the_number`); no data file
changes, so there is no inputs script. B1's counters and B2's anthems are unchanged (the
refactors are pure).

### The owner's decisions it builds on

29 and 30 (the band difference, the printed keyword's figure, stated); 13 (a borrowed figure
is unsized: offers 3 and 4); 14 and 18 (own timing, carried worth); 24 (asked mana at the
seam's forced share); ruling 10 (the average creature); G210, G211, G212 (haste and reach
grants unsized; a symmetric or opposing half apart; unread keywords as marks); G216 (the six
odd offers below, decided as recommended).

### The unit and the formula

Points of win chance per seen copy (`families.WIN_POINTS`); the equips' figure is mana that
had a use (`families.MANA_WITH_A_USE`). Notation: `u`, `t` an own turn; `key(t) = str(min(t,
12))`; side `yours`; `MIXb_t` the BOARD-weighted P+T x fly mix (one creature picked, as B1's
"another"); `P1(t)` your chance of at least one creature.

An Equipment stays when its creature leaves (CR 301.5c: an Equipment that equips an illegal or
nonexistent permanent becomes unattached but remains on the battlefield; the state-based action,
CR 704.5n) and is equipped again: rents while it
is out.

    E     = share * sum_u w(u) * P1(u) * G_rent(u)
    asked = c * sum_u P1(u) * [ f * a(u) + h * (w(u) - a(u)) ] * use(u)

An Aura goes with its creature (CR 704.5m): a stock from its cast.

    Au = share * sum_t A(t) * P1(t) * G_stock(t)

    G_x(t) = sum_{f in flying,neither} sum_s MIXb_t(s,f) * [ x(k'(s,f), t) - x(k(s,f), t)
             + sum_j without_t(j | k(s,f)) * x_j(k'(s,f), t) ]
             + MIXb_t(reach) * sum_j without_t(j | reach) * x_j(reach, t)

(B2's `cell_gain`; rents for an Equipment, stocks for an Aura.)

| input | what | read by | file / key | status (limited / Brawl, Commander) |
|---|---|---|---|---|
| `w(u)` | the Equipment's turns out (a static's weight) | `boost_impact._profile` (B2's) | the board | own timing everywhere (14) |
| `A(t)` | the Aura's cast turns, per seen copy | `arrivals_impact.arrival_rows` | the board | own timing |
| `P1(t)` | one creature of yours to carry it | `_count(board, t)["p_at_least_1"]` | `boost_inputs.json` `count`; `Board.at_least` off limited | measured / stated |
| `MIXb_t` | the board-weighted mix | `boost_inputs()["mix"]["board"]` | `boost_inputs.json` | measured / carried |
| `rho`, `r` | a kind's rent / stock | `bp.rent`, `arrivals_impact.stock` | `body_presence.json` `rent`, `kinds` | measured / carried |
| `rho_j`, `R_j` | a keyword's rent on a kind / its stock | `bp.keyword_rent`, NEW `bp.keyword_stock` | `keyword_rent`, `keywords.yours[j].turns[t].r` | measured cells; cautious ones stated (`CAUTIOUS`) |
| `k`, `k'` | kind before, after (P+T + gain; a flying grant to a flier, CR 702.9c) | `_kind`, `_grown_kind` | `meta.bands` | rule |
| `without_t(j|k)` | share of kind k not printing j (offer 5) | B2's | `boost_inputs.json` `kw` | measured / carried |
| `share` | the delivered share | `life_impact.chance` | `general_inputs.json` 0.95 | stated |
| `c` | the equip's mana | link fact `mana_in` | | |
| `f` | 0 where the card's own arrival attaches it to a creature of yours, else 1 | `_asked` | | stated |
| `h` | one turn's creature hazard, `1 - survives_creature[1]` (L 0.259, Brawl 0.17, C 0.25) | `_asked` | `Board.survives_creature` | stated (M-E) |
| `use(u)` | one mana's use, the seam's forced share (24) | `mana_impact.tapped_price_on(u, "use")` | `tapped_land_price.json` `price.use` | stated |

Status of a sized part: stated. Inputs: Equipment `RENT_BAND` stated + `RENTS`; Aura `BAND`
stated + `STOCKS`; `KEYWORD_READ` stated + `KEYWORD_RENTS` (Equipment) or NEW
`KEYWORD_STOCKS` (Aura) + `KEYWORD_SHARE`; `CAUTIOUS`, `TAIL` where met; NEW `ON_AVERAGE`
stated (the creature it is attached to read as your average creature, ruling 10); `MIX`,
`COUNT`; `delivered_share`. The mirror adds NEW `EQUIPS` and `EQUIP_PRICE`, both stated, where
it asks mana. Marks: B2's (`REACH_SHARE`, `UNREAD_PROTECTION`, `UNREAD_HASTE`,
`UNREAD_NO_COLUMN`); B1's `EITHER` for `side == "either"` ("enchant creature" read as aimed
at your own); NEW `EQUIP_MIRROR` on a mirror, NEW `EQUIP_ASKED` where it asks. The card:
`boosted` adds its sized statics (separate statics add, `sum_by_ability`) and skips the
mirrors; `Boosted.asked` is the cheapest equip's (`min` over parts with `asked`; Commander's
Plate's "Equip commander {3}" over "Equip {5}"). The registry's `read` gives a third figure,
`Figure("equips", -asked, MANA_WITH_A_USE, "stated" or None, (EQUIPS_INFO,))`: spent mana,
negative, never added. Brawl and Commander: `w`, `A`, `P1`, `h` on the board's own figures;
rents, stocks, mix and `kw` carried; `use(u)` limited's; nothing lifted for three
opponents. No new number is typed (`board.survives_creature[1]` is the only index, a literal 1).

### The rules (`rules-lookup` output, `plan/rules.txt`)

| CR | text |
|---|---|
| 301.5 | Some artifacts have the subtype "Equipment." An Equipment can be attached to a creature. It can't legally be attached to anything that isn't a creature. |
| 301.5a | The creature an Equipment is attached to is called the "equipped creature." The Equipment is attached to, or "equips," that creature. |
| 301.5c | An Equipment that's also a creature can't equip a creature unless that Equipment has reconfigure (see rule 702.151, "Reconfigure"). An Equipment that loses the subtype "Equipment" can't equip a creature. An Equipment can't equip itself. An Equipment that equips an illegal or nonexistent permanent becomes unattached from that permanent but remains on the battlefield. (This is a state-based action. See rule 704.) An Equipment can't equip more than one creature. If a spell or ability would cause an Equipment to equip more than one creature, the Equipment's controller chooses which creature it equips. |
| 704.5n | If an Equipment or Fortification is attached to an illegal permanent or to a player, it becomes unattached from that permanent or player. It remains on the battlefield. |
| 303.4 | An Aura enters the battlefield attached to an object or player; what it can be attached to is defined by its enchant keyword ability (702.5). |
| 303.4a | An Aura spell requires a target, which is defined by its enchant ability. |
| 704.5m | If an Aura is attached to an illegal object or player, or is not attached to an object or player, that Aura is put into its owner's graveyard. |
| 702.5a | Enchant is a static ability, written "Enchant [object or player]." The enchant ability restricts what an Aura spell can target and what an Aura can enchant. |
| 702.6a | Equip is an activated ability of Equipment cards. "Equip [cost]" means "[Cost]: Attach this permanent to target creature you control. Activate only as a sorcery." |
| 702.92a | Living weapon is a triggered ability: when this Equipment enters, create a 0/0 black Phyrexian Germ creature token, then attach this Equipment to it. |
| 702.163a | For Mirrodin! is a triggered ability: when this Equipment enters, create a 2/2 red Rebel creature token, then attach this Equipment to it. |
| 702.103a, 702.103b | Bestow: as you cast the spell, you may cast it bestowed; as a bestowed spell is put on the stack it becomes an Aura enchantment with enchant creature. |
| 702.151a, 702.151b | Reconfigure: two activated abilities; attaching an Equipment with reconfigure to a creature makes it stop being a creature until it becomes unattached. |
| 702.3b | A creature with defender can't attack. |
| 702.9c | Multiple instances of flying on the same creature are redundant. |
| 611.3a | A continuous effect generated by a static ability isn't "locked in"; it applies at any given moment to whatever its text indicates. |
| 613.4c | Layer 7c: effects and counters that modify power and/or toughness (but don't set it to a specific value) are applied. |
| 613.1f | Layer 6: ability-adding effects, keyword counters, ability-removing effects, and effects that say an object can't have an ability are applied. |

### Built from the shared reads, extended, never cloned

`cell_gain` (its `keyword` parameter, defaulting to the rent it read), `_static_word` (B2's
`_anthem_word` tail), `_static_rows` (B2's rows, with stocks), `group_reach`'s `_count`,
`body_presence.keyword_stock` (beside `keyword_rent`), `mana_impact.tapped_price_on`,
`arrivals_impact.arrival_rows`, `_profile`.

### The registry and the coverage words

The boost row's units gain `MANA_WITH_A_USE` (the equips' figure, negative, the readout drops
a 0 figure). Five new words (`MOVES_ANOTHER`, `OWN_BEARER`, `OPPONENTS_BEARER`,
`NOTHING_HELD`, `CREATURE_OR_ATTACHED`) and four new inputs (`KEYWORD_STOCKS`, `ON_AVERAGE`,
`EQUIPS`, `EQUIP_PRICE`). `EQUIP_MIRROR`: an equip's unit counts as covered because it reads
its statics' worth, the card counting it once (offer 1). The equips' figure appears in the
census under the family `boosts`, part `equips`, unit "mana that had a use".

### The census (`impact/boost-number-b3/census.txt`, `coverage-summary.txt`; played pool, nonland)

Census against `0f7abcd6b` (`census.txt`, `census_boost.txt`): only the family `boosts` moves, on
each board: 469 cards differ (421 gain a figure, none lose one; 657 word changes). The equips'
mana appears under the same family, part `equips`, unit "mana that had a use" (Shadowspear
-1.111 limited / -0.733 Brawl / -1.026 Commander; its points 4.348 / 4.3 / 6.046). Top movers:
Lightning Greaves and Swiftfoot Boots (a haste grant, word only), Shadowspear. Coverage
(`coverage-summary.txt`): 250 cards changed class (1.37% of play weight), covered +147
(0.85%), none lost. Unsized by word (plan's probe of the 509 played cards with an attached
link; played cards, weight): a haste grant 2 (0.458%); attaches a card whose statics change
nothing 30 (0.228%); a creature or attached (bestow, reconfigure) 30 (0.221%); a counted boost
28 (0.198%); brings its own first creature 45 (0.185%); moves another Aura or Equipment 29
(0.163%); protection 20 (0.156%); a token's, unread 25 (0.151%); a shrink 16 (0.057%); a
conditional static 9 (0.048%); a narrowing, no column, whom unread, lowers, X 16 (0.045%);
attached to an opponent's creature 2 (0.005%).

### The hand examples (`plan/hand.py`, `hand.txt`; limited / Brawl / Commander)

| card | hand | turn 5 (limited): x * P1 * G |
|---|---|---|
| Bonesplitter | 1.9573 / 1.8553 / 2.7192; asked 0.5553 / 0.3663 / 0.5130 | 0.3729 x 0.9433 x 1.0300 = 0.3623 |
| Basilisk Collar | 2.4734 / - / 3.9575; asked 1.1107 / - / 1.0261 | 0.3729 x 0.9433 x 0.6238 = 0.2194 |
| Rancor | 2.4684 / 1.7478 / 1.8675 | 0.1062 x 0.9433 x 4.1459 = 0.4152 |
| Angelic Destiny | 6.4523 / - / 6.8956 | 0.1134 x 0.9433 x 10.8322 = 1.1584 |
| Iron Man Armor | 6.3198 / - / 7.9686; asked 0.3839 / - / 0.4759 | 0.3342 x 0.9433 x 2.1062 = 0.6640 |
| Eater of Virtue | 1.9573 (its +2/+0 alone) / - / - | as Bonesplitter |

### BEFORE ANYTHING READS THIS NUMBER

1. Every part is STATED: a printed kind's rent or stock read for a body grown by an
   attachment (decisions 29, 30), on your AVERAGE creature (ruling 10); the deck's real
   carriers (an Equipment on its best attacker) are plan value, later.
2. The equips are stated (M-E): a first equip on the turn it arrives when a creature is there,
   one more for each turn's first-turn creature hazard; the seam's forced share of each mana
   (decision 24). The cheapest equip only. Never added to the points. A copy that arrives with no creature of
   yours pays no first equip, though its later turns with a creature are counted: an
   under-charge (about a fifth of a 1-drop's limited arrivals).
3. An Equipment's and its equip's links each read the same worth: summing link values across
   an Equipment's units counts it twice; read `boosted` (the card) for its total.
4. An Aura's stock carries its creature's future (it goes with its creature, CR 704.5m);
   removal aimed at the Aura alone is not read; a returning Aura's later casts (Rancor,
   Angelic Destiny) are read by nothing (the return is no boost link: the backlog). An Aura cast on a turn
   with no creature of yours reads nothing (`P1(t)`; it cannot be cast without a target, CR
   303.4a, and is held): 24% of a 1-mana Aura's casts on limited, 40% on Commander (7% and 23%
   at 3 mana); the held copy's later cast is not read: an under-read.
5. "Enchant creature" Auras that raise are read as aimed at your own (B1's `EITHER`).
6. An Aura's keyword stock is the keyword's one figure on its own kind mix (not by kind),
   times your mix's share without it (offer 5).
7. Separate statics of one card add (`sum_by_ability`); the band is a step on P+T and cannot
   tell +2/+0 from +1/+1 (the design's 8.2).
8. Brawl and Commander carry every worth and the mix; their creature counts are rough.
9. An equip's mana is its printed cost: a reduction it carries (Dragonfire Blade) is unread, and
   an "Equip commander" (Commander's Plate, the cheapest taken) is read on your average
   creature.

### Odd offers, as the coordinator decided them (G216)

All six take the recommended reading.

1. Where an Equipment's worth sits: (a) the bearer static and every attach of the card itself
   to a creature it names read the statics' worth, counted once on the statics
   (`EQUIP_MIRROR`); the equip's ability unit is covered.
2. The equip's mana: (a) priced, `asked` in mana that had a use, stated, its own figure,
   negative, never added; the cheapest equip of several.
3. An Equipment that brings its own first creature (living weapon, For Mirrodin!): (a) every
   attached link unsized, `OWN_BEARER` (decision 13).
4. A creature card attached only sometimes (bestow, reconfigure): (a) unsized,
   `CREATURE_OR_ATTACHED` (the body family prices its printed body; the two forms exclude each
   other).
5. An Aura's granted keyword: (a) the keyword's stock times the share of the creature's kind
   not printing it (Rancor 2.4684 limited).
6. A defender grant from "enchant creature": (a) a drawback, read as a shrink (`SHRINK_WORD`;
   CR 702.3b).

### Left out

Living weapon and its kin (offer 3), bestow and reconfigure (offer 4), haste and protection
grants (their slices), counted amounts (B5), one-turn boosts (Jitte's), the opposing half
(shrinks, opposing Auras), token Auras (Roles), a returning Aura's later casts.

### Merged

Left for the coordinator.

## Merged (2026-12-18)

- The merge gate on `fb06ca972` (on main `e810947ba`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 0; none; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1388; boosts 1388 cards, 3411 cells (changed word 1388, gained a figure 774, moved 1); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (5082c4ddecd7)
- CI's checks (run the way CI sees the machine): 9 suites done, 21466 tests passed (17988, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 40.5% (4,508), the land drop 0.3% (29), partly 49.1% (5,476), unread 10.1% (1,129), other 0.0% (0)
  - nonland, play-weighted: covered 46.0%, the land drop 1.7%, partly 42.6%, unread 9.7%, other 0.0%
  - lands, cards (726): covered 1.2% (9), the land drop 64.7% (470), partly 30.3% (220), unread 3.7% (27), other 0.0% (0)
  - lands, play-weighted: covered 0.9%, the land drop 82.9%, partly 14.0%, unread 2.1%, other 0.0%
  - nonland: 250 cards changed class (1.37% of play weight); covered +147 (0.85%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Built from a work order (`drafts/work-order-boosts-b3.md`), reviewed independently (six faults: two under-reads of
  the formula and one card reading disclosed above and in the backlog (G217), one link fault for the backlog, one test
  gap closed, one of text), a fix round by a third agent, verified by the reviewer ("merge").
