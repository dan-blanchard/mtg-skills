# A land's other abilities are counted (2026-12-23)

A land whose ability asks the land itself ("{4}, {T}, Sacrifice this land: Draw a card") was read as used
the first turn it could be paid: two thirds of the copies seen. Counted on limited's games, a player keeps
the land for its mana and gives it up late: a quarter to a third of the copies, most on turns 7 to 10.

## What is counted
Uses a seen copy by the own turn they fall on (`data/land_uses.json`, over the share of games that reach
the turn), from `impact/measure-land-abilities` (17Lands replays, 24 sets) and `impact/shapes-lands`.

| Cell | Lands | Uses a copy seen |
|---|---|---|
| 0 to 2 mana beside the land | 16 | .355 |
| 3 or 4 mana | 20 | .240 |
| 5 mana and more | 7 | .352 |
| the other way beside a fetch (Escape Tunnel) | 1 | .048 |
| given up with a legendary artifact (Mount Doom) | 1 | .032 |

The last is a cell of its own because no file counts how often you have a legendary artifact; it is the
lands' own count, 94 uses of 2,964 copies, with no error figure. Mount Doom stays inside the 5-and-more
cell too, which it moves by less than .003. Lands cycled from the hand are counted apart, by what the land is.

## How it is read
`links/land_uses.py` puts the cell on the use kind, so every family that reads its uses through
`impact.use_turns` reads it. The land given up is charged as `yours: paid land`, as often as it is used. A
land that destroys a land for no mana (Strip Mine) goes at once. Two ways that end one land add up to no
more than the one used most alone (stated).

## What a land outside the file reads
Its cell: the mana it asks, or the second permanent it gives up. A second permanent with no cell (a
creature: Great Hall of Starnheim) keeps the mana cell. Brawl and Commander carry limited's curve by their
own turns.

## Left
- The error inside a cell is .10 to .45 by the land. A narrowed target reads low: the average deck's chance
  stands beside a count of the decks that hold the card (Mirkwood .034 uses, counted .17).
- Not counted: a mana ability that gives the land up (Crystal Vein); lasting bodies and counters read low
  and surveil or scry high (a split of the 5-and-more cells by what stays is owed); a token maker hands no
  uses to `paid.bought` (Castle Doom); the free cast's mana of the Hidden lands is on no figure.
