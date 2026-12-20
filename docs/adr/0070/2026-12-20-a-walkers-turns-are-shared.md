## Amendment, 2026-12-20: a walker's turns are shared

A planeswalker's turns out are shared EQUALLY among the plus and zero loyalty abilities of
its face, each read at its share by every family; each minus ability is read once, as
before, and takes no turn from them; the shared reading is STATED (the owner's decision 113,
2026-12-20). Before it, `impact.use_turns` read one loyalty ability a turn but each ability
on its own, so the families added them: Chandra, Torch of Defiance read two plus abilities
on every turn it was out. Slice walker-turns; scored: the removal, mana, token and card-draw
numbers the tuner reads move on the walkers that have two or more such abilities.

### The owner's decisions it builds

113 (the turns shared equally among the plus and zero abilities; each minus once; stated);
25 (a family's figure takes its worst input's status); the "best of one ability's links"
rule of 2026-11-30 (`impact.sum_by_ability`) is kept (odd offer 1 below).

### The fact (`loyalty_sharers`)

`deaths.loyalty_sharers(tree, unit)`: for a plus or zero loyalty ability, the plus and zero
loyalty abilities of its face (k), read from the tree's typed loyalty costs
(`deaths.loyalty_of`, over `supplies.loyalty_cost`); 1 for a minus ability, for any ability
that is not a loyalty ability, and on a face with no mana cost of its own (a face reached by
transforming: its reading is the transformed face's slice). A static or triggered ability
shares nothing; an ability no family sizes still takes its share (Gideon, Ally of
Zendikar's +1, which no family sizes, halves its 0's Knight tokens). `deaths.AbilityCost`
carries it, so every link class that carries the use facts carries it
(`DeathLink`, `ManaLink`, `DrawLink`, `LifeLink`, `BodyLink`, `EnterLink`,
`GraveyardLink`, `CounteringLink`, `BoostLink` and the classes built on its use facts,
`TapLink`, `MillLink`, `LockLink`, `EffectEventLink`; `deaths.CounterPlacement`); the
boost links take it as a unit fact (`boosts._unit_facts`), since their delivery is
`activated` where the unit's is `loyalty`.

### The formula

`impact.use_turns` (the one place every family's uses are counted): a REPEATING use of a
link with `loyalty_sharers` k > 1 is the whole reading over k, turn by turn, whatever the
delivery's own reading is (the loyalty route's turns out; the boost family's, which reads a
walker's ability as an activated one). A use read once (a minus, a held-back link, a plus or
zero that ends its walker) keeps its one use. Brawl and Commander: the same rule on their own
turns out. Status: a family's figure that counts a shared link takes the worse of its own
status and stated (`families.shares_turns` / `family_shares_turns`, the readout's
`_figures`), and so does the link's coverage row input (`families.link_rows`).

### The rules

| CR | what `rules-lookup` returned | read here as |
|---|---|---|
| 606.2 | "An activated ability with a loyalty symbol in its cost is a loyalty ability." | a loyalty ability is an activated unit with a loyalty cost leaf |
| 606.3 | "... only if no player has previously activated a loyalty ability of that permanent that turn." | one loyalty ability of the walker a turn: its turns are shared |
| 606.4 | "The cost to activate a loyalty ability of a permanent is to put on or remove from that permanent a certain number of loyalty counters ..." | plus (put on), zero, minus (remove) from the typed cost |
| 202.3b | "The mana value of the back face of a nonmodal double-faced permanent ... is calculated as though it had the mana cost of its front face." | a face with no mana cost of its own is a face reached by transforming |
| 712.6d | "While a nonmodal double-faced permanent has its back face up, it has only the characteristics of its back face. However, its mana value is calculated using the mana cost of its front face." | as 202.3b |

How evenly a player shares the turns is the owner's decision, not a rule: stated.

### Built from the shared reads, extended, never cloned

`deaths.ability_cost` (one more field); `deaths.USE_FACTS` (one more key);
`impact.use_turns` / `times` (one more argument, passed by `impact.uses`, the token
count, the counter placements, `draw_impact.uses`, `life_impact.uses`, `mana_impact.uses`).

### The census

Planned on main `148b8ddf3`, the plan's `impact/walker-turns/` (the builder's census
replaces it): 236 played cards with a loyalty ability (3.87% of nonland play weight); 49
with a face of k >= 2 (1.02%; k = 3: one card); 45 cards move a figure (0.98%), every one
of them a k >= 2 walker; a moved figure halves (a third at k = 3) but for parts beside an
unshared ability, and but where a family keeps a shared link at its once reading (held for
a target on limited; the count-once ceiling, taken per unit) or a cap follows: Tezzeret,
Artifice Master's draw x0.82, Kaito, Bane of Nightmares' x0.71, Sorin, Imperious
Bloodlord's and Garruk Relentless's Brawl removal x0.80, Chandra, Legacy of Fire's Brawl
mana that had a use x0.973 (the review's probes). 46 cards change a cell, the 46th (Ajani,
Strength of the Pride) its status only; no card without a loyalty ability moves.

### The hand examples

T(mv, board): the walker's turns out (hand.py). Elspeth, Storm Slayer tokens T(5)/2:
limited 0.8980, Brawl 0.5722 (was 1.7960, 1.1443). Chandra, Flameshaper tokens T(7)/2
0.6588 / 0.4711, mana made 3 T(7)/2 1.9763 / 1.4134. Chandra, Torch of Defiance mana made
2 T(4)/2 = 1.9544 / 1.3401 (was 3.9088 / 2.6803). Liliana, Dreadhorde General (one plus)
unchanged: tokens 1.3830 / 0.9966.

### Odd offers, as decided

1. A family still reads the BEST of a walker's loyalty abilities (the ability key
   `<face>|loyalty`, kept): five played cards (0.12%) have two shared abilities sized in
   one family, read at the better one's share; Chandra, Torch of Defiance's life on limited
   is now its -7 emblem's (aimed 3.27) and no longer its +1's.
2. A face reached by transforming keeps its unshared reading (three played cards, 0.06%:
   Ajani, Nacatl Avenger; Arlinn, the Moon's Fury; Gideon, Battle-Forged).

### Left out

Which ability players pick (unmeasured: 17Lands' loyalty cells are thin); a transformed
face (its own slice); a minus taking a turn from the plus abilities (it does not, as
before); the boost family reading a walker's minus as an activated ability (its links carry
no loyalty cost: before this slice and after).

### BEFORE ANYTHING READS THIS NUMBER

1. The equal share is STATED (decision 113), not measured.
2. A family reads the best of a walker's loyalty abilities (odd offer 1): two shared
   abilities in one family read the better one at its share, not the two shares added.
3. A transformed walker's face is unshared (odd offer 2) and read as reached (the
   diagnosis's item 2).
4. The boost family reads a walker's ability as an activated one (no loyalty cost on its
   links): its plus and zero abilities take the share; its minus abilities are still read
   every turn.
5. A family's status turns stated on any counted shared link, even where its figure comes
   from another ability or from the shared link read once (on limited and Commander six
   removal cards, on Brawl four; one mana, one tokens: Chandra,
   Flameshaper's removal, whose best is its minus, among them).

### Merged (DATE)

(the merger's `slice-kit merge-text` section)
