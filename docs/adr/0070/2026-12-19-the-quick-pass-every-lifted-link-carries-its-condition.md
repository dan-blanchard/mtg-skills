## Amendment, 2026-12-19: the quick pass: every lifted link carries its condition

A fault on main, fixed with no new reading and no new figure. `quick_pass.admits` keeps a link OUT
by the tags of its `condition` (the `terms.condition_leaf` signature) and by its `condition_reads`
(`reads.condition_reads`): the table's `out` block (G291, G296, G313, G317, G332, G336, G341). Only
the boost, protection, cost and generic events links carried the two facts, so a mana, countering
or leave link a row reads through `row_for(family, word, link)` was admitted whatever its
condition said. Now `ManaLink`, `CounteringLink` and `DeathLink` carry both, set where the link is
built by the shared `boosts._condition` / `boosts._condition_reads` (the wrapper's condition, the
trigger's intervening "if", the reflexive clause's), only on a `conditional` link. No number's
formula changes: `admits` applies the `out` block by itself. Read by nothing the tuner uses; NOT
SCORED.

### The decisions it builds on

80 and 88 (the quick pass and its table), the coordinator's G291 (an opponent's state, a creature
subtype, a count of yours at or above the bar of 7), G296, G313 (an opponent's loss of life). This
slice decides no reading: it makes the existing OUT kinds reach every link a row hands to `admits`.

### The facts (`ManaLink`, `CounteringLink`, `DeathLink`)

`condition: str` and `condition_reads: tuple[tuple[str, int], ...]`, empty unless `conditional`.
`ManaLink`: set in `mana._record_facts`; a search whose land a put decides takes the put's two facts
with its `conditional` (`mana._DECIDED`). `CounteringLink`: set in `countering._link`. `DeathLink`:
set in `deaths._record_facts` from the read's unit and node (every build path), passed by
`_death_link`, cleared by `_way` with `conditional`. No number, label or lane reads them.

| rule | text (from `rules-lookup`) | what it settles |
|---|---|---|
| CR 603.4 | "A triggered ability may read 'When/Whenever/At [trigger event], if [condition], [effect].' When the trigger event occurs, the ability checks whether the stated condition is true." | the trigger's own condition (`unit.node.condition`) is one the helper reads |
| CR 602.1b | "Such text may state which players can activate that ability, may restrict when a player can activate the ability ... This text is not part of the ability's effect." | an "Activate only if" restriction is not on the effect: the helper does not read it (left out, below) |

### Built from the shared reads, extended, never cloned

`boosts._condition` and `boosts._condition_reads` (themselves over `terms.condition_leaf` and
`reads.condition_reads`) are imported by `mana` and `countering`; `deaths`, which `boosts` imports,
reads them at call time through two forwarders of the same names. No walk is copied.

### The census

Played pool (`slice-kit census f564d14e2 <head> --played`): 104780 cells, 2 differ: Ajani, Strength
of the Pride's quick sweep (row Q5.5, "theirs: artifact, alternative to its creature") on Brawl
(0.1343) and Commander (1.155) goes to 0: its "[0]: If you have at least 15 life more than your
starting life total" reads `(threshold, 15)`, at or above the bar (G291.7 names "+7 life"). Nothing
else moves; nothing gains. Whole data on limited (the planner's `inventory.py`): Famished Foragers
(1.0322) and Flamecache Gecko (1.1443), both unplayed, lose row Q5.4's one-shot mana ("if an
opponent lost life this turn": an opponent's state, G313.2). PREDICTED coverage: no played card
leaves "covered" (NONLAND 0, LANDS 0): Ajani's coverage row (limited) is unchanged.

### Left out

1. A condition the shared helper does not reach keeps empty facts, and the link is admitted as
   before: an "Activate only if" restriction (CR 602.1b; 41 mana links, 27 leave links), a static (3
   mana, 17 leave), a quality of the target, an unless clause, an if/otherwise arm, a trigger's "if"
   over a chained effect or an unparsed one (the rest). Counts, whole data: 71 mana links (69 cards)
   and about 218 leave links (about 107 cards); 6 countering links too (5 of them Ward, refused by
   `opponent_decides`). One reads a quick figure today (Abyssal Lotus, unplayed: "Activate only if
   there are eight or more permanent cards in your graveyard").
2. The arrivals' rows (Q4) find their row by word alone and the made bodies' rows (A5) by id: no
   link reaches `admits`, so `EnterLink` and `MadeBodyLink` need nothing here (a reading for the
   coordinator: 45 conditional arrivals links on 44 played cards read a quick figure today).

### BEFORE ANYTHING READS THIS NUMBER

1. The new facts are read by `quick_pass.admits` alone; a reader elsewhere is a new decision.
2. Left out 1 and 2 stand: a conditional link with empty facts is admitted whatever its condition;
   the 44 played conditional arrivals (Q4) were not checked against the OUT kinds.
3. `admits` reads `opponent_decides`, which `ManaLink`, `DeathLink` and `ProtectionLink` lack: a
   choice another player makes is admitted on those classes (not sized).

### Merged (DATE)
