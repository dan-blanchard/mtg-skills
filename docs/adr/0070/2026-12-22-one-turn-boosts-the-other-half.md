# ADR-0070 amendment: one-turn boosts, the other half (batch B6b)

### Merged (2026-12-22)

Census against the base (86b23ee37, all 37,036 cards, after the review's fixes): boosts 199
cards a board (84 of them played; 212 cells gained, 2 lost, 4 status changes); second cast 3
cards; protection 1 card (Allosaurus Shepherd: "can't be countered" keeps a share of the boost
it now has). No other family moves. Lose Calm and Traitorous Blood lose the figure they had on
the base (a stolen creature's keywords read as yours): no row reads a theft.

Six readings, all QUICK PASS, rows B6b.1 to B6b.6 of `data/quick_pass.json` (written by
`~/mtg/tuner-work/cause-graph/impact/one-turn-boosts-2/rows.py`):

| row | reads | errs |
|---|---|---|
| B6b.1 | enlist (CR 702.154a): an attack trigger's measured uses, +X/+0 at the power (half the P+T) of each size of your creatures, times the counted chance that another is out | high |
| B6b.2 | haste given to your creatures, by a static or an activation (CR 702.10b): the counted creatures entering on each turn after the giver's arrival, each the attack all creatures make on their first able turn, unblocked, in ONE OPPONENT'S LIFE POINTS, a figure of its own, never added to the points; an activation on one creature counts one a turn, its mana beside | high |
| B6b.3 | a base power and toughness set for a turn by an ability (CR 613.4b): the rise from the body's own size, or from each size of your creatures | low |
| B6b.4 | the P/T half of a line that also saves (Foot Elite, Rampaging Spiketail): alone, the save the protection number's | either |
| B6b.5 | a spell that sets a base: the trick row of the rise on your average creature of its cast turns | low |
| B6b.6 | a pump whose only keyword is haste: its P/T's row | low |

The tree: a pump phase writes with no duration is held for the turn where it is enlist's
(the rule's "until end of turn") or a spell's own (a lasting one is `Permanent` in the
tree); a one-turn `SetPower` / `SetToughness` of two printed numbers is a link
(`BoostLink.base_set`), never one that makes a creature.

### The registry

The boosts family gains the figure "theirs, attacks of your creatures it gives haste"
(life points) beside "theirs, its own haste's arrival attack".

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: haste given by {T}: the giver's own attack is not taken off; a creature that would
  not have attacked; enlist: the helper's own attack, and a helper that is tapped or sick; haste an ability pays for, counted on a turn the mana was
  just spent on that creature; a spell that also takes every ability away (Gift of Tusks, Dance
  of the Skywise, Dragonshift).
- LOW: a static's haste on its own arrival turn; a set base on the average creature, not
  the smallest; power gained for toughness lost at the same size (Flexible Waterbender: 0);
  haste given to a reach or unread creature (about 8% of the mix: read as never attacking); a
  keyword beside a set base on a target (Creeperhulk's trample).
- NOTHING: reach for a turn (the reach rent pools every size), an artifact or enchantment
  made a creature for a turn (Tough Cookie), haste on the card's own body by an activation
  (Savage Knuckleblade), a stolen creature's haste, toughness as damage, a pump beside a
  fight in a second mode of one instruction (Savage Punch), a haste under a condition on its
  arrival turn (Goblin Tomb Raider); a pump on a creature a spell steals; a grant of more
  than one protective keyword (Akroma) or one paid for as it resolves (Campsite Cuisine); a base
  set on a cast whose spells the tree does not name (the five Mimics); an ability used once a
  game that gives haste (Audacious Knuckleblade); a base set on a back face (Chrome Host Hulk).
  A second pick is never summed with the first (Rookie Mistake).
