## Amendment, 2026-12-23: figures where a card had only a word: life on combat damage, the cards they draw

Some cards counted as read although one effect on them had a word and no figure. This slice gives two such effects their figure.

### Life on a creature's own combat damage

"Whenever this creature deals combat damage to a player, you draw a card and lose 1 life" is one trigger. The card-draw number read how often it comes; the life number said "a later design". Now both read the same rate: attacks a round times the share not blocked (.42 x .75), on the turns the creature is out and can attack, with a creature cast for its sneak or ninjutsu cost attacking as it comes (CR 510.2, 119.3, 120.3a; `life_impact._routes`, the draw's own `skip_wait`).

The same holds for the creature an Equipment or an Aura is on. The word stays for the keyword lifelink, whose life is the damage itself and stands in the body's number, and for damage by another creature, whose rate nobody counts.

A trigger with a condition no gate answers ("if you control five or more Ninjas") keeps a word of its own (`COMBAT_ASKS`): the one condition value is far too high for it. When a gate answers that condition, the figure appears by itself.

"They lose half their life" reads half of your own mean life total on that turn, for nobody counted theirs.

| card | hand | code |
|---|---|---|
| Oroku Saki, Shredder Rising | -.608 | -.608 (the draw: .608) |
| Jeskai Shrinekeeper | +.483 | +.483 (the draw: .483) |
| Barbed Servitor | -.351 | -.351 |

### The cards they draw

"Destroy target creature. Its controller draws a card" gives an opponent a card. It reads what the same line would draw for you, with the side turned, as a part of theirs, never taken from yours (row R2D.theirs.c3; CR 121.1). A Clue or a Map made for them is read at that token's own rate (CR 111.10f). Of the modes of one choice the best stands alone. A draw "for each card exiled from their hand" reads ONE.

| card | hand | code |
|---|---|---|
| Faller's Faithful | .837 x .95 x .7 x 2 = 1.114 | 1.114 |
| Zuko's Exile | .674 x .95 x .698 = .447 | .447 |
| Declaration in Stone | .782 x .95 x .698 = .519 | .519 |

### BEFORE ANYTHING READS THIS NUMBER: which way they err

- ONE for the cards exiled from a hand is HIGH: a hand seldom holds another copy.
- Faller's Faithful's condition (the creature was dealt no damage this turn) nearly always holds and reads .7: LOW.
- A Spree or pawprint card may take its mode twice: LOW (Season of the Burrow).
- The life of a trigger on two hits in one turn is one trigger's.

### Left with a word

Life on combat damage under a condition (Dark Leo & Shredder; Kain, Traitorous Dragoon). A player the line names with "that player", and damage that may hit a planeswalker or a battle, are the next slice's.
