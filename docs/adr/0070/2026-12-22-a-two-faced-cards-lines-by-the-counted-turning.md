## Amendment, 2026-12-22: a two-faced card's lines by the counted turning

Batch BB counted how often a card that turns into a creature stands turned over
(`data/back_faces.json`) and read the BODY by it. Every other number still read the card by
the conservative rule of 2026-11-29: no ability of a card that transforms comes every turn.
So Ulvenwald Captive's "{T}: Add {G}" was one-shot mana, unsized; a line on a back was unread
or read as if its front were drawn, cast and turned at once.

THE READING (the coordinator's G522). A card that turns over is one permanent, one face up at
a time (CR 712.2, CR 701.27c). `links/faces.py` (`reads(card, board)`) gives its two faces,
each a card of its own with the board it is read on, as `impact.cast_again` does a second
cast; every family reads them by its own rules and none was changed.

- THE FRONT arrives as the card does and holds on the turns it is out and has NOT turned: its
  stay times one less `back_face.turned`. What happens as the card arrives is the whole
  card's. A one-shot that waits, and the front's own death, ask the share turned BEFORE that
  turn: the use that turns the card is the front's.
- THE BACK arrives on the turn it turns (`faces.TurnedOver`) and stays while it is up. A {T}
  ability or an attack waits for the turn after (CR 302.6, exact for a card that returned, a
  turn late for one that turned in place). No turn is counted for both.
- WHERE THE COUNT HOLDS ONLY: a back that is a creature, whether or not its body is read
  (`back_face.way`). A back that is no creature, craft, a land in front and a card that
  returns turned over as it dies keep their words.
- THE CONSERVATIVE RULE goes for the turn-over alone, on these reads alone
  (`deaths.turning_counted`): an upkeep cost, "doesn't untap", levels and crew hold.

A back's figure is its own part, "turned over: ...", never added to the front's; a figure that
differs from the card read whole is QUICK PASS. The learned lines take the same two boards:
the turns in force by face (`in_force_by_face`), the events by the face's own uses.

NOT SCORED: the labels, the need pages, the template rows and the swap loop read the card
whole (`card_mana_links`, `impact.impact`), whose links and figures do not move.

By hand first (`impact/back-lines/hand.py`, raw tables, no repo code), limited / Brawl:

| line | before | by hand | read |
|---|---|---|---|
| Llanowar Elves' mana (must not move) | 0.901 / 0.846 | 0.901 / 0.846 | 0.901 |
| Captive's front mana (unturned 0.806 / 0.697) | unsized | 0.724 / 0.572 | 0.724 |
| Captive's back mana, {C}{C} | unsized | 0.061 / 0.127 | 0.061 |
| Marchesa's turns (a Siege's back) | 1.451 / 1.397 | 0.538 / 0.496 | the same |
| Avatar Kyoshi's turns (a Saga's back) | 1.451 / 1.397 | 0.477 / 0.431 | the same |
| Heliod, the Warped Eclipse's learned line, turns | 1.925 / 1.757 | 0.623 / 0.656 | the same |

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a kind's pooled share for a card that turns seldom (row BB.3: twenty cards that differ
  much; The Emperor of Palamecia needs three counters, and his front's mana is LOW by it).
  The back of a card that turns back over is there again as a new arrival. A back's sweep on
  a chapter is read as a moment its controller picks.
- LOW: a back that turned in place waits a turn for its {T} ability and its attack. A back's
  mana reads the plain creature's stay, not a mana creature's (Captive 0.061; 0.107 by it).
  A Siege's or a Saga's back that leaves is its net loss, less than those that left.
- Brawl and Commander carry limited's shares; the turn a paid turning's mana is there is the
  board's own.
- NOTHING: a back that is no creature (Roar of the Fifth People, Itlimoc), craft (Sunbird
  Effigy), a modal back at its own cost (The Ringhart Crest). A card's second cast still reads
  the card whole; "can't be countered" reads the front alone (Howlpack Piper 0.080, 0.138 whole: LOW).
- A turn-over is no departure: hexproof on a front stops answers, not the turning (Avabruck Caretaker 1.126 limited,
  0.895 Brawl, by a second hand: a review's fix).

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
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- Merged with five others as the sixth stack; the scored run N224 against N223 changed no swap on the 95 decks.
