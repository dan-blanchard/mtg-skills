## Amendment, 2026-12-19: "can't be countered" by the countered share; ward by the direct figure

Two more kinds of line in the protection family get a number (slices P4 and P5; one code change
because they share `protection_impact.py`, `families.py` and four test files).

P4, "this spell can't be countered": a spell that cannot be countered keeps the share `p_c` that a
counter takes from spells of its kind and cost (run 3's main part, `data/countered_share.json`),
of each of its OWN numbers, in that number's own unit; the parts in points of win chance are
added to the protection family's "yours", every other unit stays apart as an INFO part. A static
that gives a group of your spells the same line (Rhythm of the Wild, Chimil, Hexing Squelcher,
Frenzied Baloth, Prowling Serpopard, Surrak Dragonclaw) counts the counters its spells dodge, as
events in "answers stopped". Module `links/uncounterable_impact.py` (entry `kept(card, board)`,
`link_value`), dispatched from `protection_impact.link_protected`.

P5, ward: a printed ward paid in MANA, {1} to {3}, on the card's own creature body reads the
share of aimed casts lost unpaid (`data/ward_share.json`, the direct figure) as a hexproof that
works that share (the P1 stay formula, `protection_impact.shares`); the opponents' tax is beside
it as an INFO part ("ward's tax on them", mana saved), never added. Every other ward stays
unsized with its word. Both numbers are read by nothing the tuner uses
(`test_nothing_reads_the_number`); not scored.

### The owner's decisions it builds on

16, 80, 86, 87, 88, 13, 25, 39 (ward unsized until its slice; this is that slice), and the
coordinator's rulings G254, G258 and G261. 80: the one condition value (Banefire, Exquisite
Firecraft); 86: Brawl and Commander carry limited's `p_c`; 88: each odd offer (a); 13: a figure
only inside the population it was measured on; 25: a status is its worst input; G258: ward's
input is stated, the quick-pass word "deterrence unread" (main holds no quick-pass status yet);
G261: the stay-ends drop is not used.

### The facts (`ProtectionLink`)

`ProtectionLink.types` and `.narrowed` carry a group's spell filter (read by
`cost_changes._spell_filter_facts`). The `CANT_BE_COUNTERED` word is reworded to "can't be
countered: the countered share (M-U)".

### The rules (from rules-lookup)

- 101.2: when an effect allows something and another states it can't happen, the "can't" wins.
- 113.6g: an object's ability stating it can't be countered functions on the stack.
- 701.6a: to counter a spell or ability is to cancel it, removing it from the stack; it doesn't
  resolve; a countered spell goes to its owner's graveyard.
- 702.21a: ward is a triggered ability: counter that spell or ability unless that player pays
  the cost.

### Built from the shared reads, extended, never cloned

`cost_changes._spell_filter_facts` (the group's filter), `cost_impact._measured` and
`cost_impact.kind_of` (the casts of a kind, the kind a filter maps to), `draw_impact._condition`
(decision 80's one condition value), `families.FAMILIES` (every other family's non-INFO figure F
of the card, `uncounterable_impact.own_figures`), the stay's arrival profiles (ward's phi).

### The registry and the coverage words

`families.py`: `PROTECTION_UNITS` gains MANA_SAVED; the protection row's units are those then
every other unit; `_protection_read` adds "ward's tax on them" and each kept part outside points
as INFO. `"ward"` joins `protection_impact.SIZED`. Words (0 with a word): `NO_NUMBER`,
`SYMMETRIC`, `FOR_A_TURN`, `UNREAD_KIND`, `BACK_FACE`, `A_LAND` (`uncounterable_impact.WORDS`);
`WARD_TAX` (life, discard, sacrifice, compound, waterbend), `WARD_ABOVE` (ward 4 or more),
`GRANTED_WARD`, `ON_TARGET` (a becomes-target counter that is not ward), `NONCREATURE`
(protection_impact; `WARD` is replaced by these four plus the existing ones). Coverage, as the full dump measured it (`impact/p4-ward/coverage.txt`): 56 nonland played
cards go partly to covered (0.73% of play weight) and one (Rhythm of the Wild) unread to partly;
lands 0; nonland covered 4,894 to 4,950. The plan predicted 32 (0.620%): the 32 it named are all
covered, and 24 ward creatures (`coverage_extra.txt`) become covered besides, which the plan did
not expect (it held that each ward creature carries another unread ability).

### The inputs files

`data/countered_share.json` (`p_c` by kind creature / other / instant or sorcery and band 0-2,
3-4, 5+ of the printed mana value, X = 0; measured on permanents, inferred on instants and
sorceries; the casts; the busy, permanent-counter and hidden-flash parts and the three-opponent
figure are in the file and NOT read) and `data/ward_share.json` (`ward.N.drop` for N = 1, 2, 3:
0.085 over 20 forced casts, 0.024 over 389, 0.073 over 45; `mana_per_cast` 0.82, 2.29, 2.80;
1 and 3 thin, both sides pooled). Written by `countered_share_inputs.py` and
`ward_share_inputs.py` beside the measurement; digests pinned by tests.

### The census

Only the protection family moves (`slice-kit census --played`: 2,166 differing cells of 98,990).
Played cards losing the old "can't be countered" word: 57, of which 42 hold a kept part, against
the plan's 56 (the extra is Destiny Spinner, a word change only: unsized with its new word);
ward cards with a tax part: 71 against the plan's 74 (Famished Worldsire, Harmonious
Grovestrider and Zoanthrope are sized links but their bodies are unread, so they read 0 with
"an unread body").
Seven noncreature ward cards change their word to a noncreature's protected stay. Names:
`impact/p4-ward/census-names.txt`.

### The hand examples

Supreme Verdict (limited / Brawl / Commander) 0.00970386, 0.00711380 / 0.00462130, 0.00414058 /
0.02280399, 0.00735586; Toski yours 2.377415 (from 2.3107, body 0.06669186, draw 0.00927494);
Rhythm of the Wild dodged 0.01363480 / 0.01154572 / 0.01534164; Roaming Throne (ward 2) yours
0.061292, stops 0.003781, tax 0.360757; Armored Armadillo (ward 1) 0.097407, 0.011344, 0.109434.
Hand script: `impact/p4-ward/plan/hand.py`, output `hand.txt`. Carnage Tyrant 1.8504 to 1.9881.

### Odd offers, as the coordinator decided them (each (a), decision 88)

1. The run's other parts (busy, permanent counters, hidden flash): not read.
2. The base is `number x p_c`, not `p_c / (1 - p_c)`.
3. The kept points are added to the family's points (Toski +2.9%, Carnage Tyrant +7.4%; 32 cards).
4. The three-opponent reading on Commander is printed in the file, no readout figure.
5. A group's kind is the kinds `kind_of` returns; a colour or two-type group is unsized
   (Allosaurus Shepherd, Destiny Spinner).
6. Ward 4 or more: unsized `WARD_ABOVE`.
7. A granted ward: unsized `GRANTED_WARD`.
8. A becomes-target counter that is not ward: unsized `ON_TARGET`.

### Left out

The run's busy / permanent / hidden-flash parts; the three-opponent figure; granted ward; ward 4
or more; life, card and sacrifice wards; a colour group; a back-face "can't be countered"; a
noncreature's ward.

### BEFORE ANYTHING READS THIS NUMBER

1. P4 reads LOW off limited: opposing counter supply on Brawl and Commander is not measured
   (carried, decision 86); Commander's three-opponent reading (about x1.3) is printed in the
   data file, never read.
2. `p_c` is the share a COUNTER stops, never "the share that never resolve"; for instants and
   sorceries it is INFERRED.
3. `p_c` is what OTHER spells of the kind and cost suffer: the 57 cards were out of its
   denominators.
4. P4 reads the run's main part only: the busy, permanent-counter and hidden-flash parts (about
   +10% on permanents) are in the file, not read.
5. The protection family's own points are not among a card's kept numbers: Carnage Tyrant's
   hexproof worth is not multiplied by `p_c`.
6. P5 reads LOW: deterrence unread (a tax never makes an opponent aim more; every indirect
   reading pointed about 8 to 10 times higher, inside the name noise).
7. Ward 1 and ward 3 are THIN (20 and 45 forced casts, both sides pooled); ward 2 is yours over
   389.
8. The stay-ends drop is NOT used (M-P2 stopped at KA5, G261).
9. Ward's tax is INFO, stated (answers met at it from the stops over the drop), never added.
