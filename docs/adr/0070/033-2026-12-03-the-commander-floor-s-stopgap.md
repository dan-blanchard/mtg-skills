## Amendment, 2026-12-03: the Commander floor's stopgap

**The ruling** (Dan, 2026-12-03). Commander's removal floor (`Board.removal_floor` on
`COMMANDER`) goes back where it sat among the printed precons, as a stopgap until it is
re-derived. When the floor of 5 was set (2026-11-28), 22 of the 55 printed Commander precons sat
under it, median 5.6. The removal number has been corrected since, mostly downward: at 6449f81b
the same precons hold a median of 4.16 and 42 sit under 5. This supersedes "Dan kept 5
(2026-11-29)" in "what the reviews found, and review as a standing step" ("The floor's anchor
moved"). The two-player floor (2, on `LIMITED`, which Brawl and Historic Brawl read), the
removal line, the wipe line and the row's logic do not change.

**The definition.** The floor is the level under which 22 of the 55 printed precons fall on the
removal number at 6449f81b, read as the tuner's own row reads it: each deck's interaction and
board-wipe cards' `roles.removals_a_game` times `Board.cards_seen` over the deck's size,
unrounded (`budgets.slot_budgets` over `hd.expanded(zones=("cards",))`, with
`budgets._removal_floor_row` wrapped in memory to read its events). It is the midpoint of the
22nd and 23rd lowest, to two decimals: Sultai Arisen 3.753968 and Blood Rites 3.760028, midpoint
3.756998, so **3.76**. That leaves 22 under by construction (the row's test of short is events
under the floor). To one decimal no value would do it: 3.7 leaves 21 under and 3.8 leaves 23.
The value is STATED. Script and output: `~/mtg/tuner-work/cause-graph/impact/floor-stopgap/`
(`f1_floor_rows.py`, the fact-finder's `grill-facts-2026-12-02/f1_precon_floor.py` recording
the row's `min` beside its events; `rows-6449f81b.json`, `rows-stopgap.json`,
`sorted-6449f81b.txt`, `table.txt`).

**Before and after.** The 55 printed precons, at the floor of 5 (6449f81b) and at 3.76. `min`
is the card count at which one more cut leaves the deck short: where it is under the cards held
the deck has removal to spare, and where it is above, the row asks for more. The expected
removals do not move.

| # | Precon | Expected removals a game | Under 5 | Under 3.76 | Cards held | `min` at 5 | `min` at 3.76 |
|---|---|---|---|---|---|---|---|
| 1 | CallForBackup_MOC | 1.5416 | yes | yes | 10 | 33 | 25 |
| 2 | MarduSurge_TDC | 2.1674 | yes | yes | 9 | 25 | 18 |
| 3 | QuickDraw_OTC | 2.3186 | yes | yes | 8 | 23 | 16 |
| 4 | SilverquillInfluence_SOC | 2.3598 | yes | yes | 11 | 26 | 19 |
| 5 | VirtueAndValor_WOC | 2.5021 | yes | yes | 7 | 21 | 14 |
| 6 | ExplorersOfTheDeep_LCC | 2.5288 | yes | yes | 10 | 24 | 17 |
| 7 | TyranidSwarm_40K | 2.6997 | yes | yes | 9 | 22 | 15 |
| 8 | MostWanted_OTC | 2.7996 | yes | yes | 10 | 22 | 16 |
| 9 | BlameGame_MKC | 3.1772 | yes | yes | 13 | 23 | 17 |
| 10 | GrandLarceny_OTC | 3.2071 | yes | yes | 10 | 20 | 13 |
| 11 | PartyTime_CLB | 3.2110 | yes | yes | 11 | 21 | 14 |
| 12 | DeathToll_DSC | 3.2770 | yes | yes | 12 | 22 | 15 |
| 13 | PeaceOffering_BLC | 3.2872 | yes | yes | 10 | 20 | 13 |
| 14 | EldraziIncursion_M3C | 3.3410 | yes | yes | 14 | 23 | 17 |
| 15 | AvengersAssemble_MSC | 3.4099 | yes | yes | 10 | 19 | 12 |
| 16 | AnimatedArmy_BLC | 3.4167 | yes | yes | 11 | 20 | 13 |
| 17 | LoreholdSpirit_SOC | 3.4504 | yes | yes | 9 | 18 | 11 |
| 18 | TinkerTime_MOC | 3.4522 | yes | yes | 13 | 22 | 15 |
| 19 | SliverSwarm_CMM | 3.6238 | yes | yes | 8 | 16 | 9 |
| 20 | DesertBloom_OTC | 3.6238 | yes | yes | 12 | 20 | 13 |
| 21 | TrickyTerrain_M3C | 3.6593 | yes | yes | 11 | 19 | 12 |
| 22 | SultaiArisen_TDC | 3.7540 | yes | yes | 9 | 16 | 10 |
| 23 | BloodRites_LCC | 3.7600 | yes | no | 10 | 17 | 10 |
| 24 | RidersOfRohan_LTC | 3.8561 | yes | no | 13 | 20 | 13 |
| 25 | CavalryCharge_MOC | 3.9075 | yes | no | 11 | 17 | 11 |
| 26 | DeepClueSea_MKC | 4.0323 | yes | no | 6 | 12 | 6 |
| 27 | CreativeEnergy_M3C | 4.0382 | yes | no | 7 | 13 | 7 |
| 28 | RevenantRecon_MKC | 4.1591 | yes | no | 14 | 19 | 13 |
| 29 | AbzanArmor_TDC | 4.2140 | yes | no | 10 | 15 | 9 |
| 30 | DanceOfTheElements_ECC | 4.2358 | yes | no | 14 | 19 | 13 |
| 31 | CounterIntelligence_EOC | 4.2677 | yes | no | 9 | 13 | 8 |
| 32 | TemurRoar_TDC | 4.3028 | yes | no | 17 | 21 | 15 |
| 33 | DeadlyDisguise_MKC | 4.3346 | yes | no | 11 | 15 | 10 |
| 34 | EternalMight_DRC | 4.3848 | yes | no | 11 | 15 | 10 |
| 35 | SquirreledAway_BLC | 4.5032 | yes | no | 16 | 19 | 14 |
| 36 | LivingEnergy_DRC | 4.5464 | yes | no | 11 | 14 | 10 |
| 37 | NecronDynasties_40K | 4.6005 | yes | no | 9 | 12 | 8 |
| 38 | FoodAndFellowship_LTC | 4.7953 | yes | no | 11 | 13 | 9 |
| 39 | JeskaiStriker_TDC | 4.8063 | yes | no | 15 | 17 | 12 |
| 40 | EnduringEnchantments_CMM | 4.8523 | yes | no | 12 | 13 | 10 |
| 41 | QuandrixUnlimited_SOC | 4.8677 | yes | no | 12 | 13 | 10 |
| 42 | VelociRampTor_LCC | 4.8867 | yes | no | 16 | 17 | 13 |
| 43 | WitherbloomPestilence_SOC | 5.1346 | no | no | 16 | 16 | 12 |
| 44 | AhoyMateys_LCC | 5.2430 | no | no | 11 | 11 | 8 |
| 45 | EldraziUnbound_CMM | 5.3110 | no | no | 22 | 21 | 16 |
| 46 | WorldShaper_EOC | 5.4189 | no | no | 17 | 16 | 12 |
| 47 | PrismariArtistry_SOC | 5.4249 | no | no | 14 | 13 | 10 |
| 48 | BlightCurse_ECC | 5.5067 | no | no | 26 | 24 | 18 |
| 49 | FamilyMatters_BLC | 5.6913 | no | no | 16 | 15 | 11 |
| 50 | PlaneswalkerParty_CMM | 5.7926 | no | no | 15 | 13 | 10 |
| 51 | GraveyardOverdrive_M3C | 5.9102 | no | no | 17 | 15 | 11 |
| 52 | TimeyWimey_WHO | 5.9699 | no | no | 13 | 11 | 9 |
| 53 | MultiverseReforged_FRC | 6.0374 | no | no | 13 | 11 | 9 |
| 54 | FaeDominion_WOC | 6.0939 | no | no | 15 | 13 | 10 |
| 55 | EndlessPunishment_DSC | 6.2958 | no | no | 19 | 16 | 12 |

- **Printed decks:** under the floor 42 to 22; a removal card to spare (`min` under the cards
  held) 11 to 28; removal cards short in all 327 to 97.
- **The same decks with their upgrade guides' swaps** (`impact/e27-decks/`, the `guide` files):
  under the floor 48 to 30; a card to spare 6 to 20; cards short in all 441 to 171.
- No per-card number moves: `impact` (theirs), `mana_made`, `bodies`, `cards_gained` and both
  row labels for a seeded 2,000 Commander-legal cards on the three boards are byte-identical
  before and after (`pool_sample.py`, `pool-check.txt`).

**What the proper re-derivation will do**, once the misread slices settle (the backlog's
"The Commander removal floor, re-derived"):
- re-read limited's win-rate curve at its knee on the corrected number;
- read again what the precons hold;
- re-read the row's line (half a plain kill spell) with it;
- take the ten real-removal cards the count-once ceiling took out of the row as its test cards
  (the slice 2c amendment's "Real removal a player counts on").
