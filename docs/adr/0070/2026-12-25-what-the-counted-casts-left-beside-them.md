# What the counted casts left beside them

**2026-12-25.** Mends to "a counted card is cast as its own copies were", on limited's counted board alone.

- **A card of several priced ways** (modes with a cost each, a gift) is shared out over them again: the counted casts are of
  the card, and a board that holds them does not stand on one way (`ways.is_read`).
- **A face-down card's lines** are read a casting at a time (`face_down.line_reads`): "when it enters" on the face-up casts
  alone (CR 708.8), "when it is turned face up" on the copies turned up alone (CR 702.37e), every other line on both, and the
  two added, as they are different copies of one count. Turnings that were counted are taken as they are: no stay and no
  game's end comes off them again.
- **Ambush.** A card's own casts are over the casts of the cards its row was counted on (flash cards, .70 a seen copy), no
  longer over its kind's (`flash_ambush.json`, `own_casts`).
- **A creature and its Adventure or Omen.** How often the creature follows its spell is what makes the permanent come as
  often as its own copies did, where the file holds its arrivals (`own_counts.arrivals`); else its kind's share over the
  kind's mean spell (`arrival.json`, `spell_casts`), no longer over the casts of a spell of this card's price.

## BEFORE ANYTHING READS THESE

Only the board with the counts on moves. A face-down line's figure is now one casting's: it is not to be laid against a
figure read before 2026-12-25 as the same quantity. `flash_ambush.json`'s `own_casts` and `arrival.json`'s `spell_casts`
are written over those files by `impact/mend-own-casts/`'s two scripts: a rerun of either measurement writes them again.
