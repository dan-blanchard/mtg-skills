### Merged (2026-12-22): bodies made, and bodies locked (batch B3 of the road to 90%)

**Census** (`slice-kit census 559d34ca4 <head> --played`; `impact/bodies-made-locked/census-final.txt`): 106,485 cells
compared, 687 differ. Per family, the same on all three boards but for the cells of one card: bodies made 142 cards (92
cells gained a figure, 173 changed their words), locks 50 cards (49 cells gained), taps 2 and second cast 1. No cell lost a
figure; removal and tokens do not move.

The owner's decisions 74, 75 and 88 (the quick pass), 13 and 14; the coordinator's G434 (1) and (9). Every reading is
QUICK PASS, one row a reading in `data/quick_pass.json` (`B3.1` to `B3.6`). Hand figures: `impact/bodies-made-locked/hand.py`.

**Bodies made** (`made_body_impact`, points of win chance, by size; the token number the tuner reads does not move and
reads none of them: one body, one family).

- `B3.1` AMASS N (CR 701.47a). A card's first amass is one N/N body from the use's turn; each later one of the same card
  is N counters on it: the grown body's stock less the one before. No other card's Army is read (the average deck has
  none): high in a deck of them. The Army is read as staying: low. X that is the card's own power reads its printed power.
- `B3.2` INCUBATE N (CR 701.53a, 111.10i). An N/N body one own turn after the use, its {2} paid then; the mana that had a
  use stands beside, negative, and is never added. A little high: the {2} is not always paid. "Incubate 2 twice" is two bodies; a
  counted number of times ("3 X times") keeps the word.
- `B3.3` A creature token a TARGET PLAYER creates: a body of its printed size and flying class, yours. A target
  opponent's, or "that player's", keeps its word.
- `B3.4` A made body of any kind at another moment (a death, a chapter, an attack, a cast, an activation): each use the
  shared machinery expects, a body from its own turn, as `Q4.5` reads a later reanimation. This ends the word "a body made
  later than the card's arrival" but for a delayed trigger. "When this leaves the battlefield, the exiled card's owner
  manifests dread" keeps a word: that body is not yours.

The options of one choice are alternatives here too: the best alone (decision 125).

**Bodies locked** (`lock_impact.body_locked`, `B3.5`): an Aura that keeps an opposing creature from fighting takes THEIR
average body's stock on the turn of its cast: the rent of the turns that creature would have stayed
(`body_presence.json`, `kinds.theirs`), over the mix of a board (`boost_inputs.json`; yours, read as theirs), at a timed
kill's level (`Board.kill_level`) and a removal spell's arrival (such an Aura is held for a creature). All of that is
times `s`: a killed creature stays gone, a lock ends when its Aura does. No creature is REMOVED.

**The two counts** (G441, their rules fixed before the run; G451, G453; `impact/bodies-made-locked/counts/`, pinned in
`data/lock_auras.json`). `s` is the turn ends (both players') the Aura was still out over those from its cast to the
game's end, over the casts that LANDED of 24 lock Auras, every replay set but STX: 0.773 over 944,067 casts.

- Landed, because the kill level (0.915 creatures removed a CAST) already holds the casts that failed; a share over every
  cast would count them twice.
- Five Auras are out of `s`: Cooped Up, Path to Redemption, Stay Hidden, Stay Silent, Uneasy Alliance and Utter
  Insignificance. Each removes the creature itself, so its Aura leaving ends no lock. Those cards read the share as a
  LOWER END.
- The arrival is picked over every cast of all 29, 1,314,313: the casts' own turns by mana value against the two arrival
  classes, the sum over turns 2 to 10 of the differences of the cumulative shares: 0.141 for a removal spell's, 1.036 for
  an ordinary permanent's.

So Pacifism is worth 6.39 points on limited; a kill of the same average creature at its cost, 8.26.

- It can neither attack nor block, is kept tapped, or is no creature any more: the whole body.
- It is left smaller (Witness Protection's 1/1, Unable to Scream's 0/2): the average less a body of that size, less
  defender's measured stock where it can't attack or has power 0.
- It only can't attack: defender's measured stock. It only can't block, or only loses its abilities: no points, a word.
- Each kind of body is floored at 0: you choose what a lock goes on, so it is never worth less than not casting it
  (Kenrith's Transformation's 3/3 is above the average body).
- An Enchant line that narrows the creature beyond "creature" or who controls it ("without flying", "with power 3 or
  less", "red or green") reads no points, with a word. Phase gives no filter and no `Enchant` keyword for some of these
  lines (Runner's Bane), and then no node holds the restriction: the tree carries the mark
  `ConceptTree.card_enchant_unread`, read from the printed Enchant line where the tree is built, with a canary. The
  EVENTS are not narrowed (backlog).
- An Aura that only keeps its creature from untapping (Charmed Sleep) has a lock link `kept down`: no event of the locks
  family's (the taps family has it), so that its points are shown.
- A lock on a noncreature (Inertia Bubble) is not sized from the share of tapped creatures.
- The same card also removes it (Cooped Up): only the share the removal number does not already read.
- Kept down without a tap (Watery Grasp): at the chance of finding a tapped creature, 0.636 (each tapped 0.42). A stun
  counter on "target tapped creature" (Cryogen Relic) reads its event the same way. Stun counters and "doesn't untap
  during its next untap step" stay EVENTS: a turn or two is no lock.
- `B3.6` A second static on the locked creature (its activated abilities off, its size, types or colours set) is one event
  with the lock and adds nothing.

#### BEFORE ANYTHING READS THIS NUMBER

The lock reads the AVERAGE body where the player picks the best (low), and leaves unread the creature's abilities, its
sacrifice and an answer to the Aura (high); "{6}: Untap this creature" (Singing Bell Strike) is read as a full lock
(high). `s` reads low on the five Auras that remove the creature. A repeating amass takes each turn apart from the
others. An event with no rate of its own fires at the stated one a turn. An Equipment that brings its Army (Goblin Plate
Mail) has the body here and its boost still unread.

## Merged (2026-12-22)

- The merge gate on `22613223d` (on main `9b18b1d38`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 10935; boost 10935; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1992; bodies made (no token) 258 cards, 504 cells (changed word 162, gained a figure 141); boosts 1120 cards, 2235 cells (changed status 2, changed word 359, gained a figure 125, lost a figure 3, moved 748); cost changes 214 cards, 900 cells (changed word 134, gained a figure 150); creature body 528 cards, 1565 cells (changed status 11, changed word 457, gained a figure 492, moved 13); flash ambush 1 cards, 6 cells (moved 1); locks 134 cards, 375 cells (changed word 9, gained a figure 125); protection 11 cards, 129 cells (changed word 11, gained a figure 11); second cast 5 cards, 14 cells (changed word 1, gained a figure 3, moved 2); taps 30 cards, 78 cells (changed word 30, gained a figure 26); cards whose readout raised: base 4, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (7224d256f0a6)
- CI's checks (run the way CI sees the machine): 9 suites done, 23567 tests passed (20089, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 60.5% (6,742), the land drop 0.3% (33), partly 34.3% (3,826), unread 4.9% (541), other 0.0% (0)
  - nonland, play-weighted: covered 65.0%, the land drop 1.8%, partly 29.1%, unread 4.0%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.4% (504), partly 25.9% (188), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.6%, partly 11.0%, unread 2.1%, other 0.0%
  - nonland: 346 cards changed class (2.05% of play weight); covered +281 (1.53%), -0 (0.00%)
  - lands: 1 cards changed class (0.38% of play weight); covered +1 (0.38%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Gated as one stack of four batches (B1, B2, B3 and the first half of B4) with this week's tool fixes: the figures above are the stack's. A separate check compared every figure of the played pool with the batch it came from: the stack is the sum of its batches, no figure otherwise.
