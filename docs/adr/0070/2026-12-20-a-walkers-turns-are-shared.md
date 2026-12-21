## Amendment, 2026-12-20: a walker's turns are shared

SUPERSEDED 2026-12-21 by the amendment "a choice counts as its best option" (`2026-12-21-a-choice-counts-as-its-best-option.md`; the owner's decision 122): the equal shares below are gone from the code.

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

## Merged (2026-12-20)

- The merge gate on `2409215af` (on main `148b8ddf3`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 20 cards; events on 5 cards; theirs on 5 cards; yours on 9 cards; need pages (Commander board): 312 in order, 316 in values, 0 needs on one side only; need pages (Historic Brawl board): 187 in order, 189 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 20, events 5, gained 27, mana 12, theirs 5, yours 9
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 26448; body 2856, boost 10917, death 6254, draw 8008, labels (link facts under a label only) 1258, leave 9888, mana 3445; loose or errored: 0
  - LINK VALUES: cards differing 56; body 21, draw 30, mana 13, removal 10; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 60; arrivals 1 cards, 3 cells (moved 1); boosts 4 cards, 24 cells (changed status 4, moved 4); card draw 27 cards, 81 cells (moved 27); effect events 9 cards, 27 cells (moved 9); graveyard 2 cards, 6 cells (changed status 2, moved 2); life 8 cards, 27 cells (gained a figure 1, lost a figure 1, moved 8); mana 13 cards, 67 cells (changed status 13, moved 13); mill 2 cards, 9 cells (changed status 1, moved 2); removal 13 cards, 41 cells (changed status 13, changed word 1, moved 11); tokens 21 cards, 60 cells (changed status 21, moved 20); cards whose readout raised: base 4, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 312; per-card values changed 316; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 187; per-card values changed 189; commanders' need lists differ False
  - source stamp: equal (a99061cd018e)
- CI's checks (run the way CI sees the machine): 9 suites done, 23228 tests passed (19750, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 58.0% (6,461), the land drop 0.3% (33), partly 36.1% (4,020), unread 5.6% (628), other 0.0% (0)
  - nonland, play-weighted: covered 63.5%, the land drop 1.8%, partly 30.1%, unread 4.6%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.3% (503), partly 26.0% (189), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.2%, partly 11.4%, unread 2.1%, other 0.0%
  - nonland: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
- Independent review (Opus) against 240 played walker faces read from their printed lines: MERGE AFTER FIXES, three text fixes, no code (the coordinator's round, the review's words). Scored N220 against N219: three changed swaps over 111 decks, each a walker with two shared abilities losing a slot (Chandra, Acolyte of Flame; Tevesh Szat, Doom of Fools; Grist, the Hunger Tide re-paired); no Brawl deck changed.
