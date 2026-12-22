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

### Merged (DATE)

<CENSUS>
