## Amendment, 2026-12-22: sentences the parser parks, the third part; a parked clause a read weighs

Two more shapes typed by `_card_ir/parked_sentences.py`, and a mark on the coverage rows. Every lane
sees the typed node, so this slice is SCORED.

### The rows
| shape | written as | cards |
|---|---|---|
| a trigger's "if <guard>, <instruction>" parked whole (CR 603.4) | the guard in the trigger's `condition` (`ManaSpentCondition` with its words, Boromir's; `SpellsCast` of the opponents, Veil of Summer's), the instruction its body (Basking Broodscale's token, Boughside Wanderers' `Dig`) | Drowner of Truth, Sandstalker Moloch |
| a chosen pair split off from what it does | one chain, each instruction on its slot of the pair (Hog-Monkey Rampage's chain) | Beastie Beatdown |

No other record of the whole pool changes (36,406 read). "Look at target face-down creature" (Smoke
Teller, Aven Soulgazer) stays the ledger's: phase's static would let you look again later, and the ruling
of 2014-09-20 says you may not. `mass_token_clause_parked` loses its pin on
Drowner of Truth.

### A parked clause a read weighs
The meter called a card open for a parked "Otherwise" between two typed arms and for a discard under an
"unless", though `reads.exclusive_arms` and `reads.parked_unless_discard` weigh both and the card's number
stands on them. `unit_text.parked_clauses` marks such a clause `parked_marks.READ_BESIDE`, and
`ability_classes` no longer counts it as parked; one the ledger files keeps its row alone (Portent Tracker).
No figure moves; a clause no read weighs keeps its word. Covered by it on limited: Grisly Sigil, Check for
Traps, Waterbending Lesson, Oblivious Bookworm, Bounty of the Deep, Bounty of the Luxa, Candles of Leng,
Gandalf, Westward Voyager, Hallowed Respite, Rose Room Treasurer, Timeline Inquiry, Vexing Arcanix,
Wonderscape Sage.

### BEFORE ANYTHING READS THIS NUMBER
- HIGH: Drowner of Truth's two Spawn (0.861 tokens on limited) take the general condition share, 0.7; the
  guard holds only as often as the deck makes {C}. Sandstalker Moloch's card (0.974) takes it too; its guard
  asks for a blue or black spell of an opponent's in that turn.
- HIGH: Beastie Beatdown's counters at that share for four card types in the graveyard.
- LOW: its bite is Bite Down's, the counters' two extra damage unread.
- NOTHING: Wumpus Aberration's gift to the opponent stays parked.
- UNREAD under a covered line: Gandalf's copy and the opponents' draw beside it (phase drops that draw), and
  Vexing Arcanix's 2 damage.

## Merged (2026-12-22)

- The merge gate on `a49638d82` (on main `5c6bbcce3`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 18 cards; events on 48 cards; removal_row on 12 cards; theirs on 54 cards; yours on 49 cards; label booleans on 1 cards; lanes on 2 cards; need pages (Commander board): 3 in order, 3 in values, 638 needs on one side only; need pages (Historic Brawl board): 1 in order, 1 in values, 380 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 18, events 48, gained 1, mana 1, removal_row 12, theirs 54, yours 49
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 10984; body 1, boost 10982, death 1, draw 1, labels 1, leave 1, mana 1; loose or errored: 0
  - LINK VALUES: cards differing 3; body 1, draw 1, mana 1, removal 1; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 6173; arrivals 9 cards, 63 cells (changed word 3, gained a figure 3, lost a figure 4, moved 6); bodies made (no token) 1 cards, 6 cells (gained a figure 1, lost a figure 1); boosts 4860 cards, 14736 cells (changed status 15, changed word 46, gained a figure 61, lost a figure 15, moved 4815); card draw 52 cards, 247 cells (changed status 19, changed word 1, gained a figure 30, lost a figure 16, moved 33); cost changes 3 cards, 24 cells (changed word 1, gained a figure 2, lost a figure 2); counterspells 4 cards, 12 cells (changed status 4, changed word 2, moved 2); creature body 52 cards, 16 cells (changed status 39, changed word 1, moved 14); effect events 12 cards, 66 cells (gained a figure 9, lost a figure 8, moved 3); graveyard 11 cards, 45 cells (changed status 6, gained a figure 6, lost a figure 5, moved 4); life 46 cards, 270 cells (changed status 13, gained a figure 30, lost a figure 21, moved 24); mana 26 cards, 195 cells (changed status 3, changed word 15, gained a figure 21, lost a figure 9, moved 14); mill 8 cards, 27 cells (changed status 8, changed word 1, gained a figure 1, moved 8); protection 106 cards, 894 cells (changed status 4, changed word 22, gained a figure 22, lost a figure 3, moved 86); removal 1311 cards, 8059 cells (changed status 20, changed word 11, gained a figure 1221, lost a figure 1180, moved 127); second cast 27 cards, 96 cells (gained a figure 5, lost a figure 5, moved 22); taps 2 cards, 9 cells (changed word 1, gained a figure 1, lost a figure 1, moved 1); tokens 40 cards, 169 cells (changed status 11, gained a figure 19, lost a figure 11, moved 27); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 2 ['Beastie Beatdown', 'Drowner of Truth // Drowned Jungle']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 638; pages changed in order 3; per-card values changed 3; commanders' need lists differ True
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 380; pages changed in order 1; per-card values changed 1; commanders' need lists differ True
  - source stamp: equal (f461a02cdb96)
- CI's checks (run the way CI sees the machine): 9 suites done, 24624 tests passed (21146, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 70.9% (7,900), the land drop 0.3% (38), partly 25.2% (2,803), unread 3.6% (401), other 0.0% (0)
  - nonland, play-weighted: covered 73.1%, the land drop 1.8%, partly 22.2%, unread 2.9%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 72.0% (523), partly 23.4% (170), unread 3.2% (23), other 0.0% (0)
  - READ (nonland): 75.0% of play (7,938 of 11,142 cards)
  - PRICED (nonland): 63.1% of play (6,428 of 11,142 cards)
  - OWED (nonland): 0.5% of play (111 of 11,142 cards)
  - READ (lands): 87.9% of play (533 of 726 cards)
  - PRICED (lands): 83.5% of play (480 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 91.4% of play (5,563 of 6,832 cards)
  - limited: PRICED (nonland): 77.9% of play (4,497 of 6,832 cards)
  - limited: OWED (nonland): 1.8% of play (102 of 6,832 cards)
  - limited: READ (lands): 92.3% of play (315 of 394 cards)
  - limited: PRICED (lands): 86.8% of play (292 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 30 cards changed class (0.15% of play weight); covered +30 (0.15%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
- Merged with five others as the sixth stack; the scored run N224 against N223 changed no swap on the 95 decks.
