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

## Merged (2026-12-19)

- The merge gate on `14d104d4c70fa56df9578510ad27c7d9f22f005e` (on main `4c7813da1`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 12576; death 6254, draw 64, labels (link facts under a label only) 1258, leave 9888, mana 3445; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 8; mana 2 cards, 6 cells (changed word 2, lost a figure 2); protection 5 cards, 0 cells (changed word 5); removal 1 cards, 2 cells (lost a figure 1); cards whose readout raised: base 4, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (6e3dd13df8c9)
- CI's checks (run the way CI sees the machine): 9 suites done, 23110 tests passed (19632, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 58.0% (6,461), the land drop 0.3% (33), partly 36.1% (4,020), unread 5.6% (628), other 0.0% (0)
  - nonland, play-weighted: covered 63.5%, the land drop 1.8%, partly 30.1%, unread 4.6%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.3% (503), partly 26.0% (189), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.2%, partly 11.4%, unread 2.1%, other 0.0%
  - nonland: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Merged stacked on the rules refresh (the repo's rule numbers follow the Comprehensive Rules of 2026-11-06), gated once on 14d104d4c against main 4c7813da1: nothing the tuner reads moved, so no scoring run. Reviewed alone (review-quick-pass-conditions: one test and text), its fix round verified by the coordinator (the surviving mutation rerun).
