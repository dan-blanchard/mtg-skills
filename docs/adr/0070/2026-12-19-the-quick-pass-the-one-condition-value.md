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
condition another player decides, a weighed arm (`branch`), and the seven kinds the review's
ruling G291 adds (below: the source in another zone, an opponent's state, an otherwise arm / a use
count / a cap, an exiled card's keyword, a counted ritual, a creature type, a high count), read off
the typed tree by `reads.condition_reads` (carried on the boost and protection links as
`condition_reads`) and named in the table's `out` block, the bar a row of it (`threshold_at_least`: 7,
"the coordinator's stated bar, G291.7"). The status is `quick pass`, worst of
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
sized more lifted groups (the six: At Knifepoint, Borg Cube, Hangarback Assembler, Sylvan Advocate,
Tendershoot Dryad, Yuna, Hope of Spira, each read through B7a's narrowed share)), protection 26, mana
3, every other family unmoved. After the review's round (`q1/census-fix1.txt`, `slice-kit census
83578a160 <head> --played`): boosts 147 cards (from 179; 207 quick cards fall to 168), protection 19 (from 26), mana 2 (from
3), nothing gained, no other family moved; 39 cards left the quick set and Jetmir lost one link of
three (`q1/left-fix1.txt`). The coverage figures stay PREDICTED, lowered by the cards the review took
out (predicted, less 39 cards the review took out). After the verification's round (`q1/census-fix2.txt`,
`slice-kit census ee81ffe7a <head> --played`): boosts 147 to 145 cards a board (2 cards, 6 cells a board, 4
lost, none gained), no other family moved; Sarek and Nalia left (`q1/fix2/left-fix2.txt`), and the
recount (`q1/fix2/quick-links-fix2.tsv`) names no other card the two new kinds take. Predicted coverage
less 2 more cards.

### The hand examples

`q1/hand.py` on batch 0's code with no dispatcher; each inside 5% of the code: Scavenging Ooze (Q1.1)
2.019 / 1.917 / 1.794 (limited / Brawl / Commander); Mite Overseer (Q1.2) 0.560 / 0.435 / 0.568; Noble
Hierarch (Q1.3) 0.325 / 0.267 / 0.261; Paradise Druid (Q1.4) 0.829 on each; Bedrock Tortoise
(Q1.5; Eater of Virtue, the first example, is OUT since G291.4) 2.026 / 1.756 / 2.086; Yavimaya Bloomsage // Channel (Q1.6, signed) -0.549 / -0.429 / -0.448.

### Left out

OUT with their word: a parked or residue gate (Q1.1 1, Q1.3 2); another player decides (Q1.1 1:
Terrapact Intimidator); never met on the counted cast (Q1.1 8: escape and flashback); `WasCast` also keeps out three links
whose condition is ANOTHER creature's cast or entry (Celes, Kotis, Rapid Augmenter): own-board
conditions the tag cannot tell apart (backlog); a weighed arm (Q1.1
11); `Unrecognized` (Q1.2 2: Bonds of Faith, Sting); `WasCast` (Q1.1 3, Q1.4 1: The Tarrasque);
`SourceEnteredThisTurn`; `ChosenLabelIs`.

THE REVIEW'S SEVEN KINDS (G291; `review-quick-pass-1`, 66 sampled cards read, 43 right and 23 wrong;
each kind keeps the number's own word, or its new word, and reads 0; cards that left the quick set
by kind, `q1/left-fix1.txt`; Gift of Fangs is in two):
1. the source in ANOTHER ZONE (CR 113.6b: a static working from the graveyard): 2 cards (Wonder, Brawn);
2. an OPPONENT'S STATE (their poison, a quantity read on them or on the players, a presence filter
   an opponent controls; "you are the monarch" stays IN): 7 cards (Zealot's Conviction, Syr Ginger,
   Anya, Soaring Thought-Thief, Breena, Savage Gorger, Vampire Socialite);
3. a static's exclusive OTHERWISE ARM, a USE COUNT this turn, a CAP on the card's own counters: 5 cards
   (Hunter's Blowgun, Gift of Fangs; Belladonna Took, Captain Michael Burnham; Ayara's Oathsworn);
4. a keyword of a card EXILED WITH the source: 2 cards (Eater of Virtue, Urborg Scavengers);
5. a RITUAL whose amount is COUNTED: the counted word first (`mana_use.RITUAL_COUNTED`), no lifted
   reading: 1 card (The Last Agni Kai: its lifted reading charged the spell's {1}{R} against a count of 0);
6. a CREATURE TYPE in the condition's filter (decision 77 reads a narrowing at the average deck's
   share, so 0.7 is a figure known to be for something else): the word
   `quick_pass.TYPE_MATCH`, "a type match in the condition: the narrowed share's, a later row": 13
   cards (Essence Flux, Aunt May, Spinneret and Spiderling, Svyelun, Little Bear, Sorin, Packsong
   Pup, Greymond, Doc Ock, Multiclass Baldric, Evolved Sleeper, Zephyr Sentinel, Gift of Fangs); a
   core-type or supertype match stays IN (Tezzeret, Ancient Animus);
7. a HIGH THRESHOLD: a count of yours against a printed number at or above the bar (7): the word
   `quick_pass.HIGH_THRESHOLD`, "a high threshold: unread": 10 cards (Righteous Valkyrie, Leyline of
   Hope, Hallowed Haunting, Beastmaster Ascension, Fecund Greenshell, Voice of the Blessed, Deep
   Space 9, Borg Cube, Squadron Carrier, Nut Collector) and Jetmir's nine-creature link; six lands
   (Sylvan Advocate), a threshold of four and a Class's last level stay IN.

THE VERIFICATION'S TWO MORE KINDS (G296; `verify-quick-pass-1`: 83 of 84 cards read right; the
count of cards that left by kind, `q1/fix2/left-fix2.txt`), and the three latent threshold reads fixed (G296.4):
8. an EARLIER EFFECT'S AMOUNT compared with a number above one ("if you draw three or more cards this
   way", `PreviousEffectAmount`): a count of a counted effect the condition value cannot read (decision
   13): the word `quick_pass.EARLIER_AMOUNT`; 1 card (Sarek, Federation Ambassador: fifteen creature
   types, 16.92 on limited, the second largest quick figure); a comparison with one or less ("if you
   do") stays IN; no other played link is taken out;
9. a FULL PARTY (`PartySize` reaching the four types of CR 700.8, one each of a Cleric, a Rogue, a
   Warrior and a Wizard): a creature-type match, the word `quick_pass.TYPE_MATCH`; 1 card (Nalia
   de'Arnise, 8.65 on limited); no other played link is taken out; a smaller party's count stays a
   threshold;
G296.3: Coralhelm Commander stays IN (a level counter it pays for, as a Class's level).
G296.4, read through the same test from now on: "greater than N" is a bar of N + 1 (and "N less than"
on the left the same); an Or of thresholds takes its LOWEST arm (an And's arm its highest); a
threshold under a Not is not a bar. No played card moved by these three.

Lifted and still unsized, the condition's word kept: Q1.1 37
links, Q1.2 25, Q1.3 17, Q1.4 5, Q1.5 4.

### BEFORE ANYTHING READS THIS NUMBER

1. ONE STATED FACTOR FOR EVERY CONDITION ALIKE: 0.7 was measured on one-shot conditional draws and
   removals cast from the hand (E39); here it is carried to statics held for a stay, repeating
   placements and attack triggers, whatever the condition's own frequency.
2. Which way each row errs: Q1.3 LOW for an attack at a player (nearly every attack), EITHER for attacking
   alone or with two others (a choice); Q1.1, Q1.2, Q1.4, Q1.5, Q1.6 EITHER ("as long as it's untapped" reads low; "seven or
   more quest counters" read high: Beastmaster Ascension's +5/+5 anthem at 0.7, before G291.7; now OUT). HIGH, far past 0.7, wherever the
   condition was a high threshold, a Station of 9 or more, a Class's last level or a creature type the
   average deck seldom has: the bar takes the high thresholds and the Stations OUT and the type word
   the creature types (G291.6, .7), a Class's last level stays IN at 0.7 and reads HIGH (G291.8: the player pays to
   reach it), and so do six rare conditions (Solitary Defiance, Shimmer Dragon, Toby, Tom Bombadil,
   Vision, Riddle Gate Gargoyle: exactly one creature, four artifacts, tokens or lore, off-turn
   spells, one energy payment) read at 0.7: HIGH, named, 0.019% of play weight.
3. Upgradable by a measurement of a kind's own condition rate; until then every figure here is QUICK
   PASS and counted on its own line.
4. A card with a sized and a quick part in one family (10 cards, all boosts) is quick as a whole.
5. A ritual's quick mana can be negative (Yavimaya Bloomsage // Channel), as a read ritual's can; the
   card's entry floors at 0.
6. A condition is lifted whole: no family reads it twice (`unpriced` lifted with `conditional`;
   mutation M14).

### Notes from the verification (`verify-quick-pass-1`, no ruling asked)

- Evolved Sleeper's type match is its own type, which the player activates into: the word's "the
  narrowed share's, a later row" will not fit it.
- Savage Gorger and Vampire Socialite ("an opponent lost life") go OUT, while Knight of the Ebon
  Legion ("a player lost 4 or more life", threshold 4, not scoped to an opponent) stays IN: in play
  nearly the same condition.
- M'Baku: `IsMonarch` is read on the ATTACKED OPPONENT; G291.2 keeps "you are the monarch" IN, and
  M'Baku makes them monarch.
- The city's blessing (Tendershoot Dryad) is ten permanents (CR 702.131b), a threshold of ten in a
  form the bar does not test (quick 0.012); max speed (Hangarback Assembler, Tsagan) rises on turns
  when an opponent loses life (CR 702.179d).
- Inspirit, Flagship Vessel: `out_word` shows the threshold where the lifted grant would still be
  unsized as a grant to noncreature artifacts too; a row that later lowers the bar would not size it.
- The pin of status orders is found by name pattern: a tuple named outside it would escape.

## Merged (2026-12-19)

- The merge gate on `b80f45d5a` (on main `c90bbf260`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): need pages (Commander board): 0 in order, 0 in values, 638 needs on one side only; need pages (Historic Brawl board): 0 in order, 0 in values, 380 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: gained 10
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 18524; boost 10806, draw 8008, protection 2348; loose or errored: 0
  - LINK VALUES: cards differing 47; draw 47; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1608; boosts 464 cards, 2123 cells (changed status 29, changed word 461, gained a figure 392, moved 28); card draw 631 cards, 1418 cells (changed word 223, gained a figure 440, moved 1); mana 5 cards, 0 cells (changed word 5); protection 72 cards, 678 cells (changed status 2, changed word 72, gained a figure 56, moved 2); second cast 453 cards, 2075 cells (changed word 107, gained a figure 346); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 638; pages changed in order 0; per-card values changed 0; commanders' need lists differ True
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 380; pages changed in order 0; per-card values changed 0; commanders' need lists differ True
  - source stamp: equal (7c99a76cbecc)
- CI's checks (run the way CI sees the machine): 9 suites done, 22603 tests passed (19125, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 51.1% (5,694), the land drop 0.3% (30), partly 40.7% (4,538), unread 7.9% (880), other 0.0% (0)
  - nonland, play-weighted: covered 57.3%, the land drop 1.7%, partly 33.9%, unread 7.1%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 66.7% (484), partly 28.2% (205), unread 3.7% (27), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 83.8%, partly 12.8%, unread 2.1%, other 0.0%
  - nonland: 285 cards changed class (2.72% of play weight); covered +268 (2.61%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- Merged as ONE STACK of three batches (the one condition value, second casts, an opponent's cards lost) on one gate: the gate's coverage and verdict figures are the stack's, not this batch's alone. The verdict's 'needs on one side only' is a renamed key (a need's key holds its Board, which gained the field hand_land_share): every need page and every commander's need list is equal (impact/quick-pass/stack/needs_equal.py, output needs_equal-b80f45d5a.txt), and the scoring run N219 against N218 changed 0 swaps on every set.
