## Amendment, 2026-12-22: sentences the parser parks, the second half; damage by several creatures

Four more shapes typed by `_card_ir/parked_sentences.py`, two readings mended in the links
that those shapes need, and three dropped words typed by `_card_ir/misparsed_shapes.py`. Every lane sees the typed node, so this slice is SCORED with the first
half ("sentences the parser parks, typed in the tree").

### The rows
| shape | written as | cards |
|---|---|---|
| an "instead" an optional additional cost buys | `AdditionalCostPaidInstead` (Voltage Surge), the damage the beheld card's `Power` | Dragon's Fire |
| an "instead" on the target's counters | `ConditionInstead` over `TargetMatchesFilter` with phase's `Counters` | Bring Low |
| "that creature" chosen before several creatures' damage, typed as a trigger's object | `Shared` over `ParentTarget` (Missy) | Moonlight Hunt, Case of the Gateway Express, Kamahl's Will, Nissa's Judgment, The Bears of Littjara |
| a parked line that sizes one creature | Snowmelt Stag's static; an Equipment's `AddPower` / `AddToughness` | Circle of the Moon Druid, +2 Mace |

The ledger row `bring_low_counter_condition_parked` is retired with them.

Nissa's Judgment's choice comes after "Support 2", and only a chain that opens on the choice is
followed: `boosts._anaphora` now reads the shared recipient of the damage as what the effect acts
on, so its creature is a named object and the bite has a link (limited 0.656, Brawl 0.409,
Commander 0.498).

### Three dropped words (`misparsed_shapes`, each with its canary)
| card | what phase dropped | written as (phase's own form, where it reads it right) |
|---|---|---|
| Obosh, the Preypiercer | the damage's source | `damage_source_filter`: `controller: You` (City on Fire) with `ManaValueParity` (Void Winnower's cast lock) |
| Goldnight Castigator | "to this creature" in the second replacement | `valid_card: SelfRef` (Swans of Bryn Argoll; phase has no `damage_target_filter` for the card itself) |
| Void Winnower | whose creatures can't block: typed on the card itself | `affected`: the opponents' creatures of even mana value (Spitting Dilophosaurus's shape) |

### The links
- **An "instead" never reads under the arm it replaces** (`impact.floored_upgrades`). The two arms
  were already added, 0.3 of the plain one and 0.7 of the better one; where the number sizes the
  better one lower (Dragon's Fire: the greatest power you have by the turn it is cast, 0.37
  against 3 damage's 0.651) the sum fell to 0.455. "A card never reads below what it does with
  no condition met" (the owner's G57, on repeating abilities) now holds for one use too.
- **Damage several creatures of yours deal to one creature is one bite** (`deaths._bites`; CR
  120.3e, 704.5g): phase's `EachDealsDamageEqualToPower` and the `EachSourceDealsDamage` by power.
  Sources of a creature type ("that's a Wolf or a Werewolf") are its controller's own condition;
  1 damage each (Case of the Gateway Express) is as much damage as you have creatures.

### What moved
Dragon's Fire and Bring Low FALL, and the lower figure is the right one: parked, their riders
read as damage of no known size (`Board.unsized`), and that won as the best of the two. Dragon's
Fire is now exactly Lightning Strike (0.651, was 0.722), Bring Low between its two arms (0.653,
was 0.684; 3 damage alone is 0.615, 5 damage 0.670). Desolation Giant's loss of your own
creatures RISES (1.37 to 1.66): kicked or not, all your others die. Bartz and Boko, Sarkhan the
Masterless and Signature Slam fall a little: a bite, or a creature of a kind, is needed.

### BEFORE ANYTHING READS THIS NUMBER
- LOW: Dragon's Fire is worth 3 damage and no more: how often a Dragon is held, and how strong it
  is, nothing measured says.
- HIGH: Bring Low's 5 damage at a condition's 0.7 (a creature with a +1/+1 counter is rarer).
- LOW: a bite by several creatures reads as one creature's (Graceful Takedown, Allies at Last,
  Common Goal), a floor. HIGH: Moonlight Hunt at 0.7 in a deck with few Wolves.
- LOW: Case of the Gateway Express reads the board's average count of your creatures (2.1), one damage
  each, whatever the turn it is cast.
- LOW: Dragon's Fire's beheld power is read on turn 2, its mana value (1.14), not on the turns it is
  cast (6.1 on average).
- HIGH: The Bears of Littjara: "power 4 or greater" is no condition here, and the token must live two
  turns.
- NOTHING: Circle of the Moon Druid's 4/2 on your turn (its printed 2/4 is read, as Snowmelt
  Stag's printed 2/5 is), and its Bear type, which is not written.

## Merged (2026-12-22)

- The merge gate on `c8c5502ce` (on main `a70eb0dd8`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): events on 30 cards; removal_row on 11 cards; theirs on 32 cards; yours on 15 cards; label booleans on 12 cards; lanes on 26 cards; need pages (Commander board): 499 in order, 502 in values, 0 needs on one side only; need pages (Historic Brawl board): 338 in order, 340 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: events 30, gained 1, removal_row 11, theirs 32, yours 15
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 26; boost 6, death 18, draw 1, labels 12, leave 19, protection 1; loose or errored: 0
  - LINK VALUES: cards differing 20; draw 1, removal 19; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 47; bodies made (no token) 1 cards, 6 cells (gained a figure 1); boosts 3 cards, 6 cells (changed word 3, gained a figure 1); card draw 1 cards, 3 cells (moved 1); effect events 9 cards, 27 cells (lost a figure 9); life 2 cards, 6 cells (gained a figure 2); locks 4 cards, 24 cells (changed word 2, gained a figure 2); mill 2 cards, 6 cells (gained a figure 2); protection 1 cards, 6 cells (moved 1); removal 36 cards, 135 cells (changed word 9, gained a figure 11, lost a figure 1, moved 24); cards whose readout raised: base 6, head 6 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 26 ['+2 Mace', 'Absolving Lammasu', 'Allies at Last', 'Band Together', 'Bonds of Faith', 'Bring Low', 'Case of the Gateway Express', 'Common Goal', 'Dog Umbra', "Dragon's Fire", 'Friendly Rivalry', 'Graceful Takedown', 'Hold for Ransom', "Jetmir's Fixer", "Kamahl's Will", "Krydle of Baldur's Gate", 'Lithomantic Barrage', 'Moonlight Hunt', 'Nasty End', "Nissa's Judgment", 'Paragon of Modernity', 'Psychic Pickpocket', 'Stubborn Burrowfiend', 'Tangled Skyline', 'The Bears of Littjara']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 499; per-card values changed 502; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 338; per-card values changed 340; commanders' need lists differ False
  - source stamp: equal (e8122dd7fddd)
- CI's checks (run the way CI sees the machine): 9 suites done, 23981 tests passed (20503, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 66.4% (7,397), the land drop 0.3% (35), partly 29.2% (3,250), unread 4.1% (460), other 0.0% (0)
  - nonland, play-weighted: covered 69.5%, the land drop 1.8%, partly 25.4%, unread 3.3%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 70.0% (508), partly 25.3% (184), unread 3.3% (24), other 0.0% (0)
  - READ (nonland): 71.3% of play (7,432 of 11,142 cards)
  - PRICED (nonland): 59.2% of play (5,930 of 11,142 cards)
  - OWED (nonland): 2.8% of play (348 of 11,142 cards)
  - READ (lands): 87.0% of play (518 of 726 cards)
  - PRICED (lands): 83.2% of play (479 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 86.2% of play (5,159 of 6,832 cards)
  - limited: PRICED (nonland): 71.4% of play (4,066 of 6,832 cards)
  - limited: OWED (nonland): 5.0% of play (298 of 6,832 cards)
  - limited: READ (lands): 92.2% of play (312 of 394 cards)
  - limited: PRICED (lands): 86.8% of play (291 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 4 cards changed class (0.04% of play weight); covered +3 (0.03%), -1 (0.01%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
- Both halves gated as one slice, alone on main, with three dropped words the learned groups found (Obosh's damage source, Goldnight Castigator's damage to itself, Void Winnower's blockers). Scored: N222 against N221 over the 55 precons and the 40 Brawl decks: one changed swap: Blood Rites' upgrade for Dusk Legion Zealot is Reckoner's Bargain and no longer Nasty End, whose "draw three instead" had been read as always true: right.
