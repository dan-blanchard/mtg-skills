# Read wrongly, fourth part: counters on a returned creature, what a bearer must be, a card already gone

### The readings

Slice `misreads-4`: shapes the answer key's first judging and one agent's reading found.

- **The counters a creature comes back with** (`EnterLink.counter_amounts`; `arriving_bodies.arrives_with`). They were
  handed to the boosts, which build no link for them. The card's own body returns grown (Infernal Vessel, a 2/1 back as
  a 4/3) or, by a -1/-1 counter, smaller; your average creature gains the counter number's own step on the turn it
  lands (Feign Death, Evil Reawakened). A stun counter takes one untap step (CR 122.1d): the body reads nothing on as
  many own turns (Unstoppable Slasher). Finality, keyword and counted counters keep their mark.
- **What an attached line asks of its creature** (`BoostLink.bearer_is`; `boost_impact.bearer_fits`): "as long as
  equipped creature is a Human" is phase's filter on the bearer, and no link carried it. The line reads times the share
  of your creatures that are of the kind, by turn, by the group's own files (limited counted; Brawl and Commander their
  own played cards for a creature type and for "legendary", groups of yours included). Its reading is a QUICK PASS (row
  FM.2). A kind with no cell is unsized, and so is a colour asked of the bearer (the pooled share is every deck's).
- **A card that has already left** (`deaths.already_left`): "when this creature dies, you may exile it" moves a card from
  the graveyard (CR 700.4, 400.7); the removal number charged a creature of yours (Flitting Guerrilla, Cavalier of Gales).
- **A card that lowers itself** (`deaths.lowers_itself_by_choice`): "{1}: this creature gets +1/-1" was a creature of
  yours, "if aimed at your own". You stop before it dies (CR 602.2, 704.5f): 0. The link stays. Its boost, power for
  toughness, leaves the two together as they were, which is what the bands read: 0 by a quick reading (LOW, row FM.1).
- **A creature exchanged as it enters** (`creature_body.CHANGES_HANDS`; CR 701.12b): Volatile Stormdrake's body is the
  opponent's; unread, and its line is opened by name (`open_lines.json`).

Census: whole bulk, limited: arrivals 41 cards, boosts 21, removal 72, effect events 6, second cast 1 (Generous
Revival), body 1; no other family moves. Then, over the played pool: "legendary" on Brawl and Commander moves 13 cards
(boost and protection parts; limited none), and ten hybrid Auras that ask a colour of their bearer read nothing (nine of
them in no pool; Shield of the Oversoul played off limited).

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a stun-counted body is read as untapped on the turn after its last counter goes, as counted; a return's counters
  on your average creature are read at its stay, though the returned one is often your best.
- LOW: you choose the bearer, and a deck with an Equipment for Humans attaches it to one; the share is your average
  creature's. +1/-1 for a turn wins fights and adds damage: read 0.
- NOTHING: the swapped creature of Stormdrake; "as long as enchanted creature is ..." in the protection and life
  families (Combat Research's ward, .083 points, reads as always there).

## Merged (2026-12-22)

- The merge gate on `38058ad39` (on main `d72f1250d`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 162 cards; events on 330 cards; removal_row on 146 cards; theirs on 539 cards; wipe_row on 1 cards; yours on 108 cards; label booleans on 2 cards; lanes on 1 cards; need pages (Commander board): 314 in order, 319 in values, 0 needs on one side only; need pages (Historic Brawl board): 186 in order, 188 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 162, events 330, gained 23, mana 2, removal_row 146, theirs 539, wipe_row 1, yours 108
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 20091; body 2860, boost 11039, death 6267, draw 33, labels 2, labels (link facts under a label only) 1257, leave 9808, mana 3, protection 23; loose or errored: 0
  - LINK VALUES: cards differing 290; body 167, draw 24, mana 2, removal 107; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1691; arrivals 112 cards, 379 cells (changed status 1, changed word 99, gained a figure 27, lost a figure 5, moved 54); boosts 157 cards, 331 cells (changed status 14, changed word 130, gained a figure 52, lost a figure 12, moved 30); card draw 23 cards, 69 cells (changed word 13, lost a figure 12, moved 12); cost changes 1 cards, 0 cells (changed word 1); counterspells 20 cards, 116 cells (changed word 19, gained a figure 17); creature body 1 cards, 3 cells (changed word 1, lost a figure 1); creature tokens' bodies 507 cards, 1023 cells (changed word 347, lost a figure 61, moved 304); creatures taken 1 cards, 9 cells (changed word 1, lost a figure 1); effect events 132 cards, 381 cells (changed word 14, gained a figure 109, lost a figure 5, moved 4); flash ambush 23 cards, 36 cells (changed status 1, changed word 22, gained a figure 9, moved 1); life 5 cards, 18 cells (changed word 3, lost a figure 3, moved 2); mana 2 cards, 9 cells (changed word 1, lost a figure 1, moved 2); protection 150 cards, 1737 cells (changed status 5, changed word 139, gained a figure 141, moved 16); removal 695 cards, 2151 cells (changed status 2, changed word 104, gained a figure 2, lost a figure 110, moved 579); second cast 17 cards, 69 cells (changed word 2, gained a figure 1, moved 15); taps 4 cards, 10 cells (changed word 3, gained a figure 2, moved 2); tokens 162 cards, 432 cells (changed status 1, changed word 2, lost a figure 1, moved 161); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 1 ['Run Away Together']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 314; per-card values changed 319; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 186; per-card values changed 188; commanders' need lists differ False
  - source stamp: equal (5ed7901cbd4d)
- CI's checks (run the way CI sees the machine): 9 suites done, 25623 tests passed (22145, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 70.0% (7,801), the land drop 0.4% (41), partly 26.2% (2,915), unread 3.5% (385), other 0.0% (0)
  - READ (nonland): 73.6% of play (7,842 of 11,142 cards)
  - PRICED (nonland): 59.7% of play (6,103 of 11,142 cards)
  - OWED (nonland): 0.2% of play (42 of 11,142 cards)
  - READ (lands): 87.1% of play (517 of 726 cards)
  - PRICED (lands): 81.2% of play (456 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 92.7% of play (5,612 of 6,832 cards)
  - limited: PRICED (nonland): 77.4% of play (4,399 of 6,832 cards)
  - limited: OWED (nonland): 0.2% of play (14 of 6,832 cards)
  - limited: READ (lands): 89.7% of play (308 of 394 cards)
  - limited: PRICED (lands): 84.1% of play (283 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 128 cards changed class (1.14% of play weight); covered +91 (0.89%), -35 (0.24%)
  - lands: 2 cards changed class (0.06% of play weight); covered +1 (0.00%), -0 (0.00%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
