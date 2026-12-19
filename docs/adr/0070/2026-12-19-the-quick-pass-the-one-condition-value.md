## Amendment, 2026-12-19: the quick pass: the one condition value

An unread condition on a boost, protection or ritual link reads the board's one condition value
(0.7, `general_inputs.json`, `condition.value`) times the family's own reading of the link with its
condition lifted, marked `quick pass`, counted apart, upgradable by a later measurement of a kind's
own condition rate (the owner's decisions 74, 75, 80 and 88). Slice quick-pass-1 (batch Q1); not
scored: no lane, need page or tuner decision reads these numbers.

### The owner's decisions it builds

13 (no borrowed figure kept as stated), 25 (a card's family status is its worst input), 74 and 75
(the quick pass, counted on its own line), 80 (the one condition value for an unread condition),
88 (the odd offers of this batch); G258 and G265; the coordinator's ruling G274 (every odd offer of
the work order's section 8 decided as its (a)): offer 1, a "during your turn" static or self-grant is
IN at 0.7; offer 2, a weighed arm is OUT with its word; offer 3, a card with a sized and a quick part
is quick pass as a whole; offer 4, a lifted reading still unsized keeps the condition's word; offer 5,
a ritual's negative quick mana is read as the family reads a ritual (signed per link, the card floored
at 0); offer 6, "if you cast it" is OUT with its word.

### The table (`data/quick_pass.json`, `links/quick_pass.py`)

The formula `lifted`: `q(link) = R(L(link)) x c`; R the family's own per-link reading, L the link with
`conditional` False and `unpriced` minus "a condition" and "the text states a condition", c the one
condition value (every amount the reading carries: value, events, asked). The six rows:

| row | word | family | lift | errs |
|---|---|---|---|---|
| Q1.1 | `boost_impact.CONDITIONAL` | boosts (a counter placed under a condition) | conditional, unpriced | either |
| Q1.2 | `boost_impact.CONDITIONAL_STATIC` | boosts (anthem, keyword grant, attached static; an equip's mirror follows) | same | either |
| Q1.3 | `ability_boost_impact.CONDITIONAL` | boosts (one-turn boost by an ability) | every one-turn link of the unit; the trigger's condition gates dropped | low |
| Q1.4 | `protection_impact.CONDITIONAL` | protection (own body, P1's formula) | same | either |
| Q1.5 | `protection_impact.CONDITIONAL_GRANT` | protection (grants, P2's formula; the paired boost static lifted too) | same | either |
| Q1.6 | `mana_use.RITUAL_CONDITION` | mana (a ritual's pooled share) | same | either |

The `out` tags (a link with one of these keeps its word, 0): `Unrecognized`, `unless`, `WasCast`,
`CastViaEscape`, `SourceEnteredThisTurn`, `ChosenLabelIs`; also OUT: a parked or residue gate, a
condition another player decides, a weighed arm (`branch`). The status is `quick pass`, worst of
every status order. `links/quick_pass.py`: `admits`, `lifted`, `quick`, `reread`; the module holds no
number but 0 and 1.

CR text as printed by `rules-lookup` (comprehensive-rules-20260619): 603.4 (an intervening "if": the
ability triggers only if it is true, and checks again as it resolves); 611.3a (a static's continuous
effect is not locked in; it applies at any given moment to whatever its text indicates); 702.138c
("escapes with" applies only if the permanent escaped, never on a cast from the hand); 702.83a
(exalted: "Whenever a creature you control attacks alone"). The one value's kind reading is decisions
80 and 13's, no rule.

### Built from the shared reads, extended, never cloned

`BoostLink.condition` is `terms.condition_leaf`'s signature; the removal number's reading of a
condition is `Board.conditional` (`impact._chance`), the same value from the same entry. P1's formula
moved into `protection_impact._self_reading`, read by both the own path and the quick path.

### The registry and the coverage words

No registry row: the families' own status names note `quick pass` (a quick link's row has input
"quick pass"); `ability_classes.covered_input` takes the worst. The six words stay on the links the
quick pass leaves.

### The census

Predicted (the planner's `predict.txt`, on batch 0's first form): nonland covered 5,284 (54.278%) to
5,375 (54.940%), +91 cards, +0.662 points; lands 490 unchanged; lost 0; the quick-pass headline line
nonland 119 (0.908%); ceiling 5,420 (55.317%). All coverage figures here are PREDICTED; the merge gate
confirms them. Builder's census (`slice-kit census 2cbd42dc2 <head> --played`, `q1/census.txt`):
boosts 179 cards a board (predicted about 173: main's narrowed-pick sizing, `UNREAD_GROUP`, has since
sized more lifted groups), protection 26, mana 3, every other family unmoved.

### The hand examples

`q1/hand.py` on batch 0's code with no dispatcher; each inside 5% of the code: Scavenging Ooze (Q1.1)
2.019 / 1.917 / 1.794 (limited / Brawl / Commander); Mite Overseer (Q1.2) 0.560 / 0.435 / 0.568; Noble
Hierarch (Q1.3) 0.325 / 0.267 / 0.261; Paradise Druid (Q1.4) 0.829 on each; Eater of Virtue (Q1.5)
2.946 / 2.400 / 3.532; Yavimaya Bloomsage // Channel (Q1.6, signed) -0.549 / -0.429 / -0.448.

### Left out

OUT with their word: a parked or residue gate (Q1.1 1, Q1.3 2); another player decides (Q1.1 1:
Terrapact Intimidator); never met on the counted cast (Q1.1 8; Rapid Augmenter); a weighed arm (Q1.1
11); `Unrecognized` (Q1.2 2: Bonds of Faith, Sting); `WasCast` (Q1.1 3, Q1.4 1: The Tarrasque);
`SourceEnteredThisTurn`; `ChosenLabelIs`. Lifted and still unsized, the condition's word kept: Q1.1 37
links, Q1.2 25, Q1.3 17, Q1.4 5, Q1.5 4.

### BEFORE ANYTHING READS THIS NUMBER

1. ONE STATED FACTOR FOR EVERY CONDITION ALIKE: 0.7 was measured on one-shot conditional draws and
   removals cast from the hand (E39); here it is carried to statics held for a stay, repeating
   placements and attack triggers, whatever the condition's own frequency.
2. Which way each row errs: Q1.3 LOW (attacking a player, attacking alone are near-certain on the turn
   it matters); Q1.1, Q1.2, Q1.4, Q1.5, Q1.6 EITHER ("as long as it's untapped" reads low; "seven or
   more quest counters" reads high: Beastmaster Ascension's +5/+5 anthem at 0.7).
3. Upgradable by a measurement of a kind's own condition rate; until then every figure here is QUICK
   PASS and counted on its own line.
4. A card with a sized and a quick part in one family (10 cards, all boosts) is quick as a whole.
5. A ritual's quick mana can be negative (Yavimaya Bloomsage // Channel), as a read ritual's can; the
   card's entry floors at 0.
6. A condition is lifted whole: no family reads it twice (`unpriced` lifted with `conditional`;
   mutation M14).

### Merged

(by the merger)
