## Amendment, 2026-12-03: a card has already missed its own upkeep on the turn it arrives

One timing cause, the second prerequisite of the held count of a trigger at each upkeep in the
token count (the amendment "the evening's rulings"; `drafts/review-timing-leftovers.md`,
finding 2). Not a ruling. Scripts and outputs:
`~/mtg/tuner-work/cause-graph/impact/slice-arrival-upkeep/` (`pool.py` and `compare.py`: every
Commander-legal card on the three boards against the commit before, each mover checked against
a structural tag read off its links; `handwork.py`: the tests' hand values from the board's
inputs alone; `probe_unmoved.py`, `probe_lookalikes.py`).

The numbers cast a permanent in its controller's main phase (CR 302.1, and 301.1 and 303.1
alike: "A player who has priority may cast a creature card from their hand during a main phase
of their turn when the stack is empty"). CR 500.1: "A turn consists of five phases, in this
order: beginning, precombat main, combat, postcombat main, and ending." CR 501.1: "The
beginning phase consists of three steps, in this order: untap, upkeep, and draw." CR 603.2b:
"When a phase or step begins, all abilities that trigger 'at the beginning of' that phase or
step trigger." So on the turn it arrives a permanent has already missed its controller's own
upkeep and draw step. For a trigger at "your upkeep" the numbers knew it (`PASSED_STEPS`,
`own_turn_step`: the first use a turn later). For one at a step of every player's turn (`turns`
`each`: Verdant Force's "At the beginning of each upkeep", with its ruling "triggers at the
beginning of each upkeep, not just each of your upkeeps") the removal number (`_turns`) and the
card-draw number (`_step_rate`) multiplied every own turn out, the arrival turn's included, by
the uses a round. **The fix**, one shared read, `impact.passed_step_share`: at a step
`PASSED_STEPS` names, a round's uses in the round the card arrives are its uses less your own,
passed to `use_turns` as the arrival turn's share (`(n - 1) / n`), so the count is the uses a
round times the turns out less the arrival turn's own step: your own upkeep from your next
turn, each opponent's from the arrival turn on. A round with no turn of yours in it (a link
that takes the active player's creature, read on the opponents' side: The Abyss on theirs; one
that fights in one combat a round at most) loses nothing, nor does a step the arrival turn has
not passed (the end step, the beginning of combat: CR 506.1, "The combat phase has five steps,
which proceed in order: beginning of combat, ..."), nor a trigger on each opponent's turns or
one player's. `bodies`, which reads such a trigger once a round, does not read it (its count on
every player's turn stays held); neither does `mana_made`, nor the counter placements
`own_counters` reads (once a round, as `bodies`).

**Movers** (32,573 Commander-legal cards; limited / Brawl / Commander; all down, every one
carrying the tag, no row crossing): the removal number on the opponents' side, 1 card (Magmatic
Force, "At the beginning of each upkeep, this creature deals 3 damage to any target": 2.1796 /
2.3222 / 8.3121 to 1.7040 / 1.9024 / 7.5120); on your side, 11 (11 / 11 / 10 cells): Defiler of
Souls (-44% / -34% / -37%), Ruthless Winnower, Braids, Cabal Minion, Magus of the Abyss, Sunken
Hope, Call to the Grave, Blood Clock, Smokestack, The Abyss (2.0811 / 1.9968 / 3.0173 to
1.4731 / 1.4759 / 2.3332), Doom Foretold, and Magmatic Force (limited and Brawl; capped by the
creatures ever there on Commander); the card-draw number, 1 (Baleful Force, "At the beginning
of each upkeep, you draw a card and you lose 1 life": 2.4894 / 3.6649 / 8.0959 to 1.9383 /
3.0136 / 7.3123). The active player's side of an edict at each player's upkeep moves only on
your side, where the round's one use is your own. Every other card with the structure counts it
once (the conservative rule, by the reasons its links carry: a condition, an upkeep cost, an
opponent's choice, a transform) or,
for card draw, already waits a turn (the active player gains: Howling Mine) or reads 0 (Oath of
Scholars). `bodies` and `mana_made` do not move.

**Left** (backlog): the opponents' turns after your last own turn are counted at your turn's
reach. Read at your next own turn's reach instead, the bound, the uses fall by at most 13.6% to
24.8% on five cards (Magmatic Force and Baleful Force 15.9 / 13.6 / 15.2%, The Abyss on the
opponents' side 21.4 / 18.6 / 15.8%, Sheoldred, Whispering One 24.8 / 22.3 / 18.3%, Call to the
Grave 23.1 / 20.1 / 17.2%); the truth lies between none and that bound, by when in a round
games end, which the board does not hold. Read with your next turn's stay as well (the card may
leave before their turns), the bound is 21.6% to 44.3%.

**What the reading assumes** (the review, `~/mtg/tuner-work/cause-graph/drafts/review-arrival-upkeep.md`:
merge). The arrival is placed in the controller's main phase. A permanent with flash, or one
that arrives at another time by its own text, is read the same way; nothing in today's pool
is affected: no mover has flash, the one flash card with the structure (Dictate of Kruphix,
"At the beginning of each player's draw step, that player draws an additional card") gives
the active player the card and so already waited a turn, and Kuon's Essence, which arrives by
transforming, is counted once.
