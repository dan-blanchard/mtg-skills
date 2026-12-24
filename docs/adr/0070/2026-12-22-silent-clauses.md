### The slice's own census


A line was READ as soon as one number counted it, whatever else it did. It is READ now only where EVERY effect its
tree types is answered for (G553): by a link of a family the table names for that kind (`data/effect_events.json`'s
`answers`: sized, or unsized with its word; since ADR-0073's "a word is no answer" a word answers only from the
closed list, with its carrier), by a link that folds it into its own number (`Family.folds`, from the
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

## Merged (2026-12-22)

- The merge gate on `77d687022` (on main `e72db804a`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 1 cards; events on 3 cards; theirs on 5 cards; yours on 21 cards; lanes on 14 cards; need pages (Commander board): 365 in order, 368 in values, 0 needs on one side only; need pages (Historic Brawl board): 204 in order, 208 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 1, events 3, gained 42, theirs 5, yours 21
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 17706; body 2, boost 11015, death 7, draw 8093, labels (link facts under a label only) 1, leave 43, protection 2; loose or errored: 0
  - LINK VALUES: cards differing 79; body 1, draw 50, removal 28; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1699; arrivals 36 cards, 252 cells (changed word 15, moved 35); boosts 796 cards, 2770 cells (changed status 1, changed word 70, lost a figure 21, moved 731); card draw 50 cards, 129 cells (changed status 2, changed word 6, gained a figure 39, lost a figure 1, moved 3); effect events 740 cards, 2130 cells (changed word 60, gained a figure 684, moved 3); life 21 cards, 60 cells (changed word 18, gained a figure 2, lost a figure 16, moved 2); mill 3 cards, 6 cells (changed word 1, gained a figure 2); protection 10 cards, 30 cells (changed word 2, gained a figure 8, moved 1); removal 105 cards, 312 cells (changed word 36, gained a figure 3, lost a figure 34, moved 56); second cast 9 cards, 33 cells (gained a figure 8, moved 1); tokens 1 cards, 3 cells (gained a figure 1); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 14 ["Chandra, Flame's Fury", 'Daxos the Returned', 'Emrakul, the World Anew', 'Monstrous War-Leech', 'Rise and Shine', 'Shaile, Dean of Radiance // Embrose, Dean of Shadow', 'Shatterskull Charger', 'Simian Sling', 'Smoldering Stagecoach', "Tormentor's Helm", 'Unstable Experiment', 'Urborg Lhurgoyf', 'Ursine Monstrosity', 'Venerable Warsinger']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 365; per-card values changed 368; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 204; per-card values changed 208; commanders' need lists differ False
  - source stamp: equal (cc7b4e3c22c5)
- CI's checks (run the way CI sees the machine): 9 suites done, 25060 tests passed (21582, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 67.9% (7,567), the land drop 0.4% (39), partly 28.1% (3,132), unread 3.6% (403), other 0.0% (1)
  - READ (nonland): 71.6% of play (7,606 of 11,142 cards)
  - PRICED (nonland): 58.9% of play (5,965 of 11,142 cards)
  - OWED (nonland): 0.4% of play (91 of 11,142 cards)
  - READ (lands): 86.0% of play (514 of 726 cards)
  - PRICED (lands): 81.5% of play (458 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 90.3% of play (5,416 of 6,832 cards)
  - limited: PRICED (nonland): 75.5% of play (4,269 of 6,832 cards)
  - limited: OWED (nonland): 0.8% of play (60 of 6,832 cards)
  - limited: READ (lands): 89.6% of play (306 of 394 cards)
  - limited: PRICED (lands): 84.2% of play (284 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 398 cards changed class (3.57% of play weight); covered +10 (0.01%), -388 (3.56%)
  - lands: 19 cards changed class (1.94% of play weight); covered +0 (0.00%), -19 (1.94%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
