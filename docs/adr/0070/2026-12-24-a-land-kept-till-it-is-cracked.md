# A land kept till it is cracked is counted (2026-12-24)

A land that taps for mana of its own till its player gives it up for a land that enters tapped
(Bountiful Landscape and the nine other Landscapes for no mana; Shire Terrace, Promising Vein and the
Panoramas for {1}) was read as cracked on the turn it is played or on the next one. Players keep it longer,
and six or seven cracks in ten come on the opponent's turn.

## What is counted
Two things, of copies played as a land (`data/land_uses.json`, `cracked_for_a_land`): the own turn the copy
goes on, and, of the cracks made on that turn, the share whose lost mana had a use (every mana the other
lands made was spent over that turn and the opponent's after it: the tapped land's own test).

| A crack asks | Copies played | Mana a land drop, read | Copy by copy | A second reader | Before |
|---|---|---|---|---|---|
| nothing | 619,234 (ten lands) | .083 | .075 | .081 | .152 |
| {1} | 98,771 (two lands) | .185 | .181 | .181 | .292 |

## How it is read
The price is the sum over own turns of the share that goes there times the cost of a crack there, once for
the land's own mana and once for each mana the crack asks (`mana_impact._played_price`,
`ManaLink.till_cracked`). On own turn 1 the test is always met and says nothing, so a tapped land's price on
own turn 1 is read. On own turn 2 a {1} crack meets it always too: there the count is of a card left in hand
that the lost mana would have cast. A crack on the OPPONENT'S turn costs nothing: the land stood untapped through its player's whole turn
and nobody used its mana. Limited: measured but for own turn 1, which is carried, so the figure says carried
as a tapped land's does; Brawl and Commander: carried, on the same turns.

## What it does not reach
- A crack that asks {2} or more (Urza's Cave, Warped Landscape) has no count and keeps row LP.1.
- A land with no mana ability of its own (Evolving Wilds) gives no mana till it is cracked: a tapped land.
- LOW, printed in the file and not read: tested like the others, the cracks on the opponent's turn would
  make a copy cost .25 to .30 for a free crack and .79 for a {1} crack.
- The colour the crack finds and the thinner library are on no figure, as before.
