# Lands as played

### The slice's own census


A land drop that gives no mana on the turn it is made pays the as-played price of a tapped
land (the owner's decision 1; `data/tapped_land_price.json`), and that price is per LAND DROP (a copy played as a
land), as every tapped land's is, not per copy seen. Until now only a land whose own
text says "enters tapped" paid it. Three more ways a land drop loses that mana are links of
the same kind, `mana.TAPPED_ENTRY`, in the same part ("tapped entry", mana that had a use):

- **A land given up for a land that enters tapped** (`mana._fetched_entry_links`: Evolving
  Wilds; Maestros Theater, sacrificed as it enters). Its {T} is spent on the search (CR 107.5)
  and the land found untaps in its controller's next untap step (CR 502.3): the WHOLE price,
  .292 mana, carried. Once a land, though Escape Tunnel has two abilities that sacrifice it.
- **The same land with a mana ability of its own** (row LP.1: the Landscapes, Shire Terrace,
  the Panoramas): it taps for mana till its player cracks it. Read as cracked on the turn it is
  played where that turn leaves its mana over, else on the next: `sum_t q(t) x as_played(t) x
  use(t + 1)` = .152, once more for each mana the crack asks, never above the whole price. QUICK
  PASS.
- **A land kept for a payment as it enters** (`mana._kept_entry_links`: Gateway Plaza; row LP.2:
  Command Bridge, Public Thoroughfare). "[Do something] unless [a player does something else]"
  means the player may do something else (CR 118.12a), so the land never ends itself: it costs
  the {1} at the chance the last mana the other lands made had a use, which is what
  `as_played(t)` counts. A permanent tapped instead reads as one land tapped, QUICK PASS. Nothing
  can be paid on own turn 1, so both the entry and the payment weigh own turns 2 on: .401 each,
  .802 in all, stated.

The weights are the turns tapped lands were played on, so limited and Brawl read the same
figure (carried there), as every tapped land does.

Two pools of twenty-five: the census moves 25 lands of the PLAYED pool; the 9.83% of play is 25 lands of LIMITED's
pool; 23 are in both. In the whole card data 38 lands move, and no card that is no land.

### What stays as it was

A land found untapped (Wooded Foothills: 0, its life in the life number), a found land untapped
under a condition (Fabled Passage, Elven Passage: unread), a land that goes back to the hand
(Thawing Glaciers), a shock land, and every conditional tapped land. Of the other payers of an
own sacrifice in limited's pool, Static Prison and Mystic Remora are asked every turn, and
Volatile Stormdrake, Bebop & Rocksteady and Satya sacrifice another permanent: not this reading.

### BEFORE ANYTHING READS THIS NUMBER

1. HIGH (too small a cost): a player who cracks a Landscape at once for its colour pays more
   than LP.1's half; the two turns are read as independent.
2. LOW (too great a cost): LP.1 for a player who waits longer or never cracks it (a window of three turns reads
   .077); Shire Terrace held to the whole price (and every crack that asks mana: Promising Vein, the Panoramas, and
   most of all Urza's Cave, whose {3} cannot be paid before own turn 4, though turns 1 to 3 hold .108 of its .292);
   LP.2, since a creature staying home or an artifact is tapped for less than a land.
3. How long a Landscape is held is in the replays (`stints`) and NOT counted.
4. NOTHING reads what a fetch brings beside: the colour it finds, the thinner library. For a land of row LP.1 that is
   LOW: its crack is an option nobody takes at a loss, and only its cost is counted here.
5. A land that makes only colourless mana, or asks {1} for a colour, still pays nothing here:
   colour is fit's.

## Merged (2026-12-23)

- The merge gate on `3d80934e61048c1112a76b6dec2b0e97d8231eae` (on main `ae478989f`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 190 cards; events on 8 cards; removal_row on 3 cards; theirs on 6 cards; yours on 9 cards; need pages (Commander board): 311 in order, 316 in values, 0 needs on one side only; need pages (Historic Brawl board): 185 in order, 189 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 190, events 8, mana 38, removal_row 3, theirs 6, yours 9
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 17913; body 2860, boost 52, death 6267, draw 8103, labels (link facts under a label only) 1257, leave 9808, mana 38; loose or errored: 0
  - LINK VALUES: cards differing 214; body 176, mana 38; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1606; arrivals 14 cards, 36 cells (changed word 10, gained a figure 4, lost a figure 4, moved 1); bodies made (no token) 2 cards, 0 cells (changed word 2); boosts 69 cards, 239 cells (changed word 50, gained a figure 9, lost a figure 17, moved 16); card draw 150 cards, 483 cells (changed word 1, gained a figure 138, lost a figure 21, moved 3); cost changes 4 cards, 0 cells (changed word 4); creature body 3 cards, 9 cells (changed status 3, moved 3); creature tokens' bodies 72 cards, 221 cells (changed word 12, gained a figure 6, lost a figure 18, moved 50); creatures taken 1 cards, 9 cells (lost a figure 1); effect events 18 cards, 51 cells (changed word 1, gained a figure 1, lost a figure 14, moved 2); flash ambush 1 cards, 6 cells (moved 1); graveyard 3 cards, 12 cells (gained a figure 1, lost a figure 3); life 889 cards, 2451 cells (changed status 498, changed word 373, gained a figure 17, lost a figure 365, moved 402); mana 38 cards, 114 cells (changed status 7, gained a figure 31, moved 7); mill 36 cards, 108 cells (changed word 2, gained a figure 34, lost a figure 2); protection 1 cards, 0 cells (changed word 1); removal 238 cards, 715 cells (changed word 227, gained a figure 4, lost a figure 209, moved 18); second cast 13 cards, 39 cells (changed word 1, gained a figure 4, lost a figure 5, moved 4); tokens 193 cards, 561 cells (gained a figure 6, lost a figure 18, moved 172); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 311; per-card values changed 316; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 185; per-card values changed 189; commanders' need lists differ False
  - source stamp: equal (26b91b3b750d)
- CI's checks (run the way CI sees the machine): 9 suites done, 26084 tests passed (22606, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 68.8% (7,671), the land drop 0.4% (41), partly 27.0% (3,011), unread 3.8% (419), other 0.0% (0)
  - READ (nonland): 72.9% of play (7,712 of 11,142 cards)
  - PRICED (nonland): 58.8% of play (5,965 of 11,142 cards)
  - OWED (nonland): 0.1% of play (31 of 11,142 cards)
  - READ (lands): 84.5% of play (511 of 726 cards)
  - PRICED (lands): 78.7% of play (453 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 91.6% of play (5,502 of 6,832 cards)
  - limited: PRICED (nonland): 75.6% of play (4,269 of 6,832 cards)
  - limited: OWED (nonland): 0.0% of play (1 of 6,832 cards)
  - limited: READ (lands): 89.6% of play (306 of 394 cards)
  - limited: PRICED (lands): 86.3% of play (284 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 91 cards changed class (0.54% of play weight); covered +16 (0.11%), -69 (0.42%)
  - lands: 10 cards changed class (3.35% of play weight); covered +5 (0.84%), -9 (3.35%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- stack 12, gate N232
