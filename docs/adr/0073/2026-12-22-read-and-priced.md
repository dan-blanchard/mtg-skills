# Read and priced: the code

2026-12-22. The code half of "no line is worth nothing by decree" (the owner's decisions 159 to 170; the coordinator's
rulings G465 and G470).

## What is built

- A line is filed as COUNTED ELSEWHERE (class N, its carrier named) or LEARNED (class W, its kind, group, side and measure in
  `data/learned_lines.json`). A kind filed in neither raises.
- Three states of a read line. PRICED: it has a worth. LEARNED: the refit takes it from games, by kind; seven groups (taps things
  down; your own graveyard; limits the opponent; gives you extra effects; more to spend; bends the rules for you; a
  drawback of its own), each of 40 set-cards or more of the twelve sets but the drawbacks ("more to spend" stood in
  "extra effects" while it had 34; the first sweep brought it to 49), and a few kinds in none. OWED: a number of our own is known how to make, so it stands in no group: the extra cost, the earlier cast
  (convoke and kin), the worth of a creature put into play, and a back creature.
- The owner LOCKED the seven groups on 2026-12-22, before anything was fitted (decision 171): Taps things down, Your own
  graveyard, Limits the opponent, Gives you extra effects, More to spend, Bends the rules for you, Drawbacks. A kind found
  later joins the group its effect fits and is shown to him.
- A creature put into play is owed its body even where another link of the same line has a worth. An arrival is typed by
  what arrives: a card that returns transformed to a creature face, or is made a creature, is a creature arrival.
- A back creature is owed whatever turns the card; where no line turns it by itself, the line that turns or defeats it
  is the one marked.
- A line keeps every unpriced kind it has, one learned line a kind and a unit of measure.
- Your own graveyard is cut by what the card does (G480 (b)): a card put back into your library stays there; an exile of
  your own cards that the same ability or another of the card builds on is its price, counted elsewhere; a move of every
  graveyard limits the opponent; an exile of yours with nothing on the card built on it is a drawback.
- A raised-damage line whose source and target the tree both leaves out stays open (no side is guessed).
- "Must be blocked" and "can't be blocked by more than one creature" limit the opponent; "can block only some
  creatures" is a drawback; all by the turns in force.
- The coverage meter prints READ, PRICED and OWED; the gate prints them for the played pool and for limited's.
- `links/learned.py` gives each learned line its amount for the refit: turns in force, one a card, or the family's events.

No card's figure moves (the census over the played pool and limited's rows). No lane and no need page reads any of it: the
classes are imported by the registry, the readout, the coverage query and the card probe.

### BEFORE ANYTHING READS THIS NUMBER

- Casualty's copy is learned until the extra cost is priced (slice W-C); then it leaves the list.
- Open, for batch P's parse repairs: Obosh's and Goldnight Castigator's second damage line (the tree leaves out who
  deals and who takes it); Void Winnower's blocking line.
- Nothing: five cards whose creatures hit a creature (Moonlight Hunt, Graceful Takedown and kin) are still counted as events
  alone, in no group: a fault of the removal links.
- A group's amounts are not yet scaled or fitted: no worth exists until the refit.
