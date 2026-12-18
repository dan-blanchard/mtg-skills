## Amendment, 2026-12-18: the protection number: grants to others

Slice P2 sizes a lasting hexproof / shroud / indestructible grant to a group of your
creatures, an Equipment's bearer and an Aura's creature: 26 played cards, 0.62% of nonland
play weight (the census, `plan/census2.txt`). `links/protection_impact.protected(card, board)`
gains the grant parts. Read by nothing the tuner uses (`test_nothing_reads_the_number`, which
now names `protection.py` and `protection_impact.py` beside `families.py`); not scored.

### The owner's decisions it builds on

37-40; 13 (a borrowed figure is unsized: ward, qualities, noncreatures, unread narrowings);
14 and 18 (own timing, carried worth); 24 (equip mana); 25 (a grant's parts are stated);
32 (the average creature); G211.5 (a symmetric grant: your side sized, theirs marked, never
netted); G213 (P1's offers); G216 (Equipment); G217 (the Aura's under-read); section 8's six
odd offers as decided (G221, below).

### The unit and the formula

Points of win chance per seen copy, as P1's, with answers stopped beside, `split` and
`redirected` each its own figure. A group: for each own turn `u` of the source's presence
(`boost_impact._profile`), the group's creatures (`group_reach`, the entry-weighted mix) times
the chance the game goes on (`R[u+1]/R[u]`) times the cause shares' kept stay (M-P1's
`attributed` reading; tokens kept in the cell and never stopped) times the average creature's
remaining presence from the next own turn (`stock`), times the delivered share
(`life_impact.chance`, 0.95). An Equipment: the same on the board-weighted average creature
with one out (`P(N >= 1)`). An Aura: P1's step recursion on the bearer from the Aura's cast
(`arrival_rows`), the bearer read as fresh, `body_presence.rent`. The second order is INFO.
Several sized links of one unit take the union of their causes once; different units add.
Inputs: `data/protection_inputs.json`, `data/boost_inputs.json`, `data/body_presence.json`,
`data/general_inputs.json`, `data/tapped_land_price.json`; no new file, no new number.

### The rules

(`rules-lookup`)

- 702.11b. “Hexproof” on a permanent means “This permanent can’t be the target of spells or abilities your opponents control.”
- 702.18a. Shroud is a static ability. “Shroud” means “This permanent or player can’t be the target of spells or abilities.”
- 702.12b. A permanent with indestructible can’t be destroyed. Such permanents aren’t destroyed by lethal damage, and they ignore the state-based action that checks for lethal damage (see rule 704.5g).
- 611.2c. A continuous effect from a spell or ability that modifies characteristics fixes its set of objects when it begins (a spell's grant: `SPELL_GRANT`).
- 303.4c. An Aura enchanting an illegal object is put into its owner’s graveyard (it leaves with its creature).
- 702.6a. Equip is an activated ability of Equipment cards: “[Cost]: Attach this permanent to target creature you control. Activate only as a sorcery.”
- 301.5c. An Equipment that equips an illegal or nonexistent permanent becomes unattached but remains on the battlefield.
- 704.5m. An Aura attached to an illegal object, or to nothing, is put into its owner’s graveyard.
- 704.5n. An Equipment attached to an illegal permanent becomes unattached; it remains on the battlefield.
- 110.4. There are six permanent types: artifact, battle, creature, enchantment, land, and planeswalker. Instant and sorcery cards can’t be permanents.
- 702.21a (ward) and 702.16b (protection), for the unsized ward and qualities.

### Built from the shared reads, extended, never cloned

B2 / B3's helpers by name (`_profile`, `group_reach`, `_count`, `_narrow_cells`, `_asked`,
`boosted`, `boost_inputs`); P1's `shares` and its step recursion factored once (`kept_step`,
which `kept_stay` and the Aura both call); `boost_impact.bearer_word` (`_attached_word`'s
first six checks, public, both modules call it); a grant's boost static paired by unit.
Offer 1's mirror: `ProtectionLink.mirrors`, one copy of every lasting `attached` grant per
equip of a card (`_moves_on`: an equip, CR 702.6a, or its own trigger's attach), counted once
on the static; unsized Equipment (the Swords' qualities, ward Equipment, Eater of Virtue's
conditional) gain mirror links too, each reading its static's word.

### The registry and the coverage words

The protection row's units become answers stopped, win points and mana that had a use; its
read adds INFO figures `second order` (win points) and `equips` (mana that had a use, counted
in this family only where the boost number prices none: Swiftfoot Boots; `EQUIPS_BOOSTS` marks
Equipment whose equips B3 prices). Words (links / cards / nonland play weight, `plan/census2.txt`):
ward (`WARD`) 34 / 34 / 0.573%; qualities (`QUALITY`) 35 / 22 / 0.241%; B2's `NO_CELL` 18 / 17 /
0.111%; a conditional grant (`CONDITIONAL_GRANT`) 10 / 8 / 0.067%; a face other than the front
(`BACK_FACE`) 7 / 6 / 0.056%; a grant no cause share reads (`GRANT_NOT_READ`: damage shields,
umbra armor, regeneration) 22 / 22 / 0.057%; a grant to noncreature permanents
(`NONCREATURE_GRANT`) 5 / 5 / 0.033%; B2's `THIN` 6 / 6 / 0.011%; B3's `OWN_BEARER` 1 / 1 /
0.007%; a spell's grant (`SPELL_GRANT`) 1 / 1 / 0.001%; a chosen creature's grant
(`CHOSEN_GRANT`) 1 / 1 / 0.001%; `THEIRS_GRANT` (an opponent's creatures) no played card.

### The census

Sized: Equipment 9 / 0.535% (Lightning Greaves 0.263, Swiftfoot Boots 0.195, Mithril Coat
0.039), group 7 / 0.076% (Avacyn 0.039, Shalai 0.015), Aura 8 / 0.008% (Alpha Authority
0.007), a narrowed group with a cell 2 (Knight Exemplar, Scion of Oona): 26 cards, 0.619%
(Champion's Helm, 0.006%, is among them: offer 6). Coverage: Swiftfoot Boots and Lightning
Greaves reach covered with the mirror; the other sized cards move unread to partly or stay
partly (the coverage move is the merge gate's, recorded in the "Merged" section).

### The hand examples

Boots (limited): yours 1.5944, split 0.1319, redirected -1.3022, stops 0.1456, second order
0.9167, equips 0.6087 mana. Asceticism (limited): 2.5362 / 0.2096 / 0 / 0.2533 / 1.5141.
Avacyn: her own part 3.2822 and her grant 2.3247, total 5.6069. Alpha Authority (limited):
1.1688 / 0.1086 / -1.0632 / 0.1127. Shielded by Faith (an indestructible Aura): 2.3862. All
equal the prototype to 4 decimals (`proto_check.txt`: 90 rows, 0 differing); `hand.txt`.

### BEFORE ANYTHING READS THIS NUMBER

1. Every share rests on M-P1's attribution (P1's items 1-3: single-cast turns, combat read as
   lethal damage, your side seen worse: aimed shares lean low).
2. FIRST ORDER: a kept creature is worth its unprotected future; the second order is INFO, an
   upper end.
3. The stopped rate is pooled over the creatures' ages (steps); M-P1 has no by-turn table.
4. The group's creatures are the entry-weighted mix, the bearer the board-weighted average
   creature (decision 32); a narrowing without a cell reads nothing.
5. An Equipment is attached whenever a creature is out (stated until M-E); its equip mana is
   counted in one family only. G217's F2 and F3 apply to the equips' mana P2 now prices
   (an Equipment arriving with no creature pays no first equip; the printed equip cost);
   Mithril Coat's own attach trigger is read as a free first equip though it targets only a
   legendary creature.
6. An Aura's bearer is read as fresh at its cast; G217's under-read (no creature out) applies.
7. Tokens are protected and their unattributed departures never stopped (offer 2).
8. The body worth is GROSS (P1's item 4); a group "other permanents" counts its creatures only,
   the noncreature part is the noncreature stay's word.
9. Brawl and Commander: own timing, carried shares and worth (offer 5).
10. Unsized with their words: the list above (ward on others waits for ward's own slice).
11. Champion's Helm and Shield of the Oversoul are sized though phase drops their conditions
    ("as long as equipped creature is legendary"; "as long as enchanted creature is green";
    0.006% and under 0.001%): read as unconditional; a misparsed-shape row for each is its own
    slice (backlog).
12. Curator's Ward and Redemption Arc are read as protecting your own average creature.
13. On Commander the source's own timing raises a grant that stays out (Swiftfoot Boots 1.76
    against limited's 1.59; Asceticism 3.64 against 2.54) and lowers a late Aura (Alpha
    Authority 1.08 against 1.17).

### Odd offers, as decided (G221)

1a the equip's mirror link, counted once; 2a tokens kept in the cell, never stopped; 3a the
Aura on P1's recursion from its cast; 4a a group's redirect unsized; 5a own timing, carried
shares and worth; 6b Champion's Helm (and Shield of the Oversoul) stays sized and disclosed (item 11), no `misparsed_shapes`
row.

### Left out

Ward, qualities, noncreature stays, one-shots and granted saves (P3), conditional grants,
narrowings without a cell, the redirect of a group (offer 4), Champion's Helm's condition
(offer 6b).

Untested for lack of a snapshot card: `THEIRS_GRANT` (no played card), B2's `THIN` and
`GRANTED`, B3's `OWN_BEARER`, `CREATURE_OR_ATTACHED`, `OPPONENTS_BEARER`, a token-unread static.
`CHOSEN_GRANT` and `WHOM_UNREAD` are tested by `dataclasses.replace` on Swiftfoot Boots' link.
