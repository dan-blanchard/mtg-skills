## Amendment (2026-12-22): which creature a boost reaches, and when

Slice `boost-narrowings`. A boost whose narrowing or condition the number could not read
stayed unsized. Seven rows (`data/quick_pass.json`, NB.1 to NB.7) and two facts read the
heaviest shapes, each by a count a file already holds; every one is QUICK PASS.

1. **Another creature** (NB.1): "other than enchanted creature", "other than that
   creature": one more creature of yours, where a second is out.
2. **One arm of two** (NB.2): "target Mount or Vehicle" reads the Mounts.
3. **A state a count answers** (NB.3): "enchanted creatures you control" is the one creature
   wearing the Aura you have out, "equipped" the Equipment (the tree's own `kind`, each by
   its own count); a card whose other ability makes the attachment itself is unread; "that entered this turn" is the
   creatures counted as entering on your own turn.
4. **A Siege's choice** (NB.4): each mode at its full number, marked as an option (decisions 122
   and 125; CR 614.12c: `choices._entered_options`).
5. **A kind few decks play, on one of its own** (NB.5): the card itself alone.
6. **A keyword counter from a step's trigger** (NB.6): the keyword from the first turn the
   trigger happens on; a second counter adds nothing (CR 702.9c).
7. **A price paid by tapping another creature of a kind** (NB.7): `BoostLink.price_kind`,
   paid where you have another of the kind.
8. **Events**: "this creature or another Human you control enters" reads the counted
   entering of the others, beside its own arrival (`boosts._beside_itself`,
   `BoostLink.event_itself`); "your first instant or sorcery spell
   each turn" is that cast's count, once a turn.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a Siege (its other mode may be the one chosen; a counter on every creature each turn
  is added turn by turn, past the top band); a tap price (the other creature may have
  attacked); a first instant or sorcery (its mean, at most one, for its share of turns).
- LOW: a Mount or Vehicle pick (no Vehicle read); a kind few decks play (the others of the
  kind unread); a card that brings its own Citizens; a deck of the kind the
  card asks for (Auras, Humans, Mounts).
- NOTHING still: a card that makes its own Aura or Equipment (Syr Armont, Blacksmith's
  Talent: its own making is not the average deck's count); a counter on each of several kinds
  that entered this turn (Oakhollow Village); a granted ability on its holder, reach, a room fully unlocked, a Lesson cast,
  a completed dungeon, max speed, a Class's level.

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
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
