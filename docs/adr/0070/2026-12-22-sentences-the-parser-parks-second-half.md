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

### Merged (DATE)
<CENSUS>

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
