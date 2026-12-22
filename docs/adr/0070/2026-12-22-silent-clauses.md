### Merged (DATE)

<CENSUS>

A line was READ as soon as one number counted it, whatever else it did. It is READ now only where EVERY effect its
tree types is answered for (G553): by a link of a family the table names for that kind (`data/effect_events.json`'s
`answers`: sized, or unsized with its word), by a link that folds it into its own number (`Family.folds`, from the
link's facts: a loot's discard, an earthbend's counters, a tap's stun counters and "doesn't untap" rider, the untap of
a creature taken for a turn), by an ability of the card that spends it, its own line's too (counters, energy), or
because it is a step of its line. Anything else is SILENT: the line keeps its class and its figures, and the card is
open. A learned line is checked as a counted one is. A discard parked under an "unless" is read only where a link of
the line holds it. A gift to an opponent is read by no family yet: a gifted card or Treasure has a link with its
word, a gifted Food or Fish has none and opens the line. No number moves.

Nonland, by play, before and after (READ / PRICED / OWED; SILENT alone):

- limited (6,832 cards): 91.4 / 77.9 / 1.8 (5,563 read) to 86.5 / 74.2 / 1.7 (5,171 read); SILENT 4.9% (392 cards).
- the played pool on Brawl (11,142): 75.0 / 63.1 / 0.5 (7,938) to 69.6 / 58.7 / 0.5 (7,278); SILENT 5.3% (660).

The heaviest kinds on limited, and who should read them next: an untap beside another effect (0.91%, 51 cards), the
Ring (0.47%, 20) and "can't block" and kin for a turn (0.42%, 44): the events family, which reads a unit only whole;
a card put into a hand (0.45%, 24) and a card you may cast later (0.22%, 19): the draws family; a made token's own
ability (0.38%, 20) and counters (0.18%, 15): the bodies family.

A second review drew sixty more cards (30 silent, 30 read; thirty a side is rough): 2 false alarms of 30, both mended
by their kind (a "doesn't untap" rider the tap number counts; energy a line pays for itself), and 1 miss of 30
(Synapse Necromage's tokens "can't block": a token's own static is not among the typed effects).

A LEARNED KIND ANSWERS WHAT IT IS MADE OF (G568): its worth is learned whole, so only a second effect beside its own
is silent. The kind's row of `data/learned_lines.json` says it: `reads` (enters tapped or untapped, goes back into the
library, unspent mana kept, the abilities of other cards) or `hands_out` (a trigger handed to another card, answered
where the line types that one effect alone). That gave back the thirteen cards the checking of learned lines had
opened on limited (0.07%), 32 on Brawl. The review's hunk in `answers`' `_fuel` was dropped: it moved nothing.

### BEFORE ANYTHING READS THIS NUMBER

- READ is a little HIGH: an effect is answered by its KIND, so of two of one kind in a line, one read, the other passes;
  "exile it instead" and a replaced gain of life are answered by a link that reads them wrongly (`misreads-2`); a
  made token's own static is not typed.
- READ is a little HIGH too: a learned line that keeps unspent mana and does something else by the same kind of static
  would pass (a kind is answered by its name); no such line is known.
- Airbend is a TRUE alarm, not a false one: its owner may cast the card again for {2} (CR 701.65), and the exile reads
  as a full removal (Airbending Lesson's figure is Path to Exile's). The line stays open (`misreads-2`).
- Nothing: the tuner's decisions read no class. The refit must leave a silent line out.
