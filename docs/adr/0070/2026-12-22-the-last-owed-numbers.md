# The last owed numbers

ADR-0070 amendment; the coordinator's order `owed-last` (the owner's decisions 74, 75, 158, 161, 167).

### The slice's own census

Census against `0ba1a4be5`, limited, cards moved. On the played pool: removal 40 by the registry's figures (a creature to
give up: the kill is cast later), card draw 15, tokens 5, arrivals 41, creature body 13. On limited's own pool (the
played pool leaves 39% of limited's play out), beside those in the played pool: removal Improvised Club, Polliwallop,
Gate Colossus, Merciless Resolve, Rescue from the Underworld; card draw Travel the Overworld, Merciless Resolve,
Benevolent River Spirit, Cantankerous Keepers. Owed on limited: .936% of play to .183% (20 cards), the same on Brawl;
cards wholly read with nothing owed 89.56% to 90.19% on limited, 89.00% to 89.64% on Brawl (the review's measure; the
meter's READ after: 90.3% and 89.7%).

### What is read

- **A cost every cast pays** (CR 118.8; `ways.must_pay`). A creature to give up: the card is cast on a turn with the
  chance a card of its mana is, times the counted chance that a creature is there (`data/ways_given.json`; an
  enchantment beside it is left out: low). Six cards of your graveyard: the counted graveyard. A permanent of any kind,
  a card in hand, life: never missing, so nothing moves.
- **Creatures tapped for it** (waterbend, CR 701.67a; "tap four untapped artifacts, creatures, and/or lands"): N more
  mana, each of which one of your creatures or artifacts pays. An optional one is a kicker whose mana is so helped.
- **{C} in a kicker**: its own count on a measured board (`data/ways_to_cast.json` `colourless_kicker`): of 93,721 casts
  of the three {C} kickers (Depth Defiler, Sowing Mycospawn, Voidpouncer; Modern Horizons 3, strict games), the share
  kicked by own turn, .460 over all turns (Voidpouncer .38, Mycospawn .51; the review's lone casts, its own count, .39
  and .53). Brawl and Commander read their own lands, as for any kicker off the card's colours.
- **A cut by one kind** (affinity for Frogs, Gates, Towns, outlaws; CR 702.41a): the average deck's own count of it
  (`having.spread`).
- **A creature that stays one turn** (rows AB.8 and AB.9): that one turn's rent. **A return as the other face** (AB.10):
  the back's body. A back face a craft brings is counted by the arrivals number and is no longer called owed.
- **Emerge** (CR 702.119a; `ways.emerge_price`): a creature of the STATED mana value two is given up and takes that
  much off the emerge cost (`data/ways_given.json`). The registry keeps the plain card; the emerge way is handed out
  beside it (`value_readout.way_readouts`), with what it gives up.
- An ultimate's emblem, and a put whose condition nobody counts, wait for the games (learned), not for us.

### After the review

The readout and the coverage rows read a card on the board of the cost every cast pays; "exile X cards" bars no cast;
affinity for a basic land type counts your lands (Sapling Nursery, Tangle Golem and the other Golems); a two-faced card
reads no cost every cast pays (an adventure's cost is not the permanent's).

### BEFORE ANYTHING READS THIS NUMBER

HIGH: what is tapped, returned or exiled is not charged; each turn asks anew for the creature to give up; an artifact
creature helps twice; a return as the other face at a share counted on cheaper returns. The emerge way asks no colour
(high); `Sacrifice:Artifact+Creature` for emerge from artifact (high). Required costs nobody reads stay "always there"
(two creatures, an artifact, a land, a Goblin, a creature card in the graveyard): .096% of limited play, .165% of the
played pool. A {C} kicker's count is limited's: Brawl and Commander read their lands alone, as if {C} were always there.
LOW: affinity and the graveyard at the average deck's count, never the deck built for it (Abhorrent Oculus low, about
2.3 times on real copies). The creature-there row is limited's, carried on Brawl and Commander. BOTH WAYS: rows AB.8 and
AB.9 are called low (the returns and draws unread), yet read a whole turn's rent for a body that never blocks, where row
B5.2 takes half off (high). Nothing: the gift of Sazacap's Brew (its plain way is read), what an unearthed card's other
lines do on that turn.

## Merged (2026-12-22)

- The merge gate on `691254331` (on main `d2e17d77f`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 70 cards; events on 183 cards; removal_row on 31 cards; theirs on 236 cards; wipe_row on 4 cards; yours on 280 cards; label booleans on 9 cards; lanes on 16 cards; need pages (Commander board): 318 in order, 319 in values, 0 needs on one side only; need pages (Historic Brawl board): 188 in order, 190 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 70, events 183, gained 677, mana 15, removal_row 31, theirs 236, wipe_row 4, yours 280
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 23762; body 52, boost 11039, death 6267, draw 8103, labels 9, labels (link facts under a label only) 1257, leave 9807, mana 50, protection 1; loose or errored: 0
  - LINK VALUES: cards differing 905; body 62, draw 708, mana 15, removal 181; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 4458; arrivals 126 cards, 852 cells (changed word 87, gained a figure 92, lost a figure 18, moved 78); bodies made (no token) 181 cards, 435 cells (changed word 12, gained a figure 52, moved 124); boosts 299 cards, 1133 cells (changed status 20, changed word 193, gained a figure 110, lost a figure 2, moved 124); card draw 728 cards, 2171 cells (changed status 148, changed word 33, gained a figure 19, lost a figure 36, moved 670); cost changes 32 cards, 44 cells (changed word 31, gained a figure 7, moved 1); counterspells 5 cards, 0 cells (changed status 4, changed word 1); creature body 109 cards, 290 cells (changed status 36, changed word 49, gained a figure 48, lost a figure 1, moved 45); creature tokens' bodies 2874 cards, 8373 cells (changed word 117, gained a figure 2761); creatures taken 6 cards, 48 cells (moved 6); effect events 123 cards, 378 cells (changed word 3, gained a figure 71, lost a figure 4, moved 48); graveyard 8 cards, 33 cells (changed status 2, moved 7); life 79 cards, 266 cells (gained a figure 5, lost a figure 11, moved 68); locks 1 cards, 9 cells (changed word 1, lost a figure 1); mana 22 cards, 104 cells (changed status 5, changed word 2, lost a figure 1, moved 19); mill 14 cards, 49 cells (changed status 2, changed word 1, gained a figure 1, lost a figure 2, moved 11); protection 17 cards, 93 cells (changed word 7, gained a figure 4, moved 9); removal 377 cards, 2297 cells (changed status 21, changed word 82, gained a figure 50, lost a figure 10, moved 261); second cast 92 cards, 305 cells (changed word 3, gained a figure 71, lost a figure 1, moved 21); taps 7 cards, 30 cells (changed word 1, gained a figure 1, lost a figure 1, moved 5); tokens 70 cards, 209 cells (gained a figure 2, lost a figure 2, moved 66); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 16 ['Arwen, Mortal Queen', 'Enchantmentize', 'Fall of Cair Andros', 'Fear of Abduction', 'Galvanic Discharge', 'Harnessed Lightning', 'Imprisoned in the Moon', 'In Too Deep', 'Iron Fist, Living Weapon', 'Minimus Containment', 'Ms. Marvel, Kamala Khan', 'One with the Stars', "Outlaws' Merriment", 'Song of the Dryads', 'Sugar Coat', 'Tom, Bert, and William']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 318; per-card values changed 319; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 188; per-card values changed 190; commanders' need lists differ False
  - source stamp: equal (45895aeb3971)
- CI's checks (run the way CI sees the machine): 9 suites done, 25417 tests passed (21939, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 69.1% (7,700), the land drop 0.4% (41), partly 27.0% (3,007), unread 3.5% (394), other 0.0% (0)
  - READ (nonland): 72.6% of play (7,741 of 11,142 cards)
  - PRICED (nonland): 59.4% of play (6,071 of 11,142 cards)
  - OWED (nonland): 0.1% of play (39 of 11,142 cards)
  - READ (lands): 87.1% of play (516 of 726 cards)
  - PRICED (lands): 81.2% of play (456 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 92.1% of play (5,545 of 6,832 cards)
  - limited: PRICED (nonland): 77.1% of play (4,375 of 6,832 cards)
  - limited: OWED (nonland): 0.1% of play (11 of 6,832 cards)
  - limited: READ (lands): 89.6% of play (307 of 394 cards)
  - limited: PRICED (lands): 84.1% of play (283 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 254 cards changed class (2.64% of play weight); covered +190 (1.77%), -59 (0.83%)
  - lands: 4 cards changed class (1.21% of play weight); covered +3 (1.15%), -1 (0.06%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
- Merged as one of the eleven slices of the ninth stack: the gate's figures are the whole stack's. The stack's scoring run is told in "removals that end, and returns that need a card".
