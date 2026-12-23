# Lands as played

### Merged (DATE)

<CENSUS>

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
