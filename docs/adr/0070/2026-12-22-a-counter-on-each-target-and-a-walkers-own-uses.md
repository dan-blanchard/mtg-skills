# A counter on each target, and a walker's own uses (slice `boosts-tail`; QUICK PASS row TL.1)

A counter on EACH of several targets, a loyalty ability's own uses, counters one a card discarded, increment's line.

- "A +1/+1 counter on each of up to two target creatures" read one creature. `BoostLink.each_of` is the number of targets that each get the count; a second (third) is reached where as many creatures are out, for two other targets one more beside the creature itself. "Each of up to X target creatures" reads one (X unread). Counters DIVIDED among targets (`distribute`, CR 601.2d) stay one creature's.
- A minus loyalty ability was read on every turn the walker was out. The boost links now carry the loyalty cost and the wait (`deaths.ability_cost`): a plus or a zero each turn out (CR 606.3), a minus once, an ultimate after the turns of plus that pay for it, as the removal family reads them.
- A one-turn boost by a loyalty ability had no number for want of that cost: row TL.1 reads it by the same uses, half a round each (QUICK PASS). A use on your own turn fights in the second half of the round before it, as the event rule reads it.
- "Put that many +1/+1 counters" on your discards: one a card, at the counted rate of cards discarded, not of turns with a discard.
- A creature that died is never its own target (CR 109.2, 400.7): a death or leave trigger that puts counters on "target creature" reads another creature. The reading is one for every card, so 17 cards this slice had not moved fall with it: Elder Cathar, Goblin Assault Team, Guul Draz Mucklord, Hunting Moa, Jugan, the Rising Star, Lawless Broker, Marker Beetles, Momo, Playful Pet, Naya Sojourners, Reputable Merchant, Servant of the Scale, Seven-Tail Mentor, Sparring Construct, Spinal Centipede, Steadfast Sentry, Zoo Escapees, and one playtest card. Jet, Freedom Fighter, moved already, falls too.
- The keyword Increment is carried by its own trigger (CR 702.191a), whose counters were already read.

Census against the base (the played pool and the rest, `slice-kit census --all`, limited / Brawl / Commander): only the boost family moves (127 cards), with the second cast of Elspeth, Sun's Nemesis, Predictive Preparations, Travel Preparations and Weftblade Enhancer, and one silent line now listed (Vraska, Scheming Gorgon: a player loses the game). No family the tuner's decisions read imports the boost links. Open lines on limited's pool: 11.92% to 11.89% of nonland play on limited (READ 88.08 to 88.11), 12.48% to 12.45% on Brawl (87.52 to 87.55).

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: an ultimate (Ajani Unyielding 5.93 / 2.36, by hand 2.55 / 1.02): the shared rule reads it on the cast turns of a card of the walker's mana value plus the wait, which come as early as the walker's own; Elspeth, Undaunted Hero's too. A walker's plus on every turn, though only one ability is used a turn.
- LOW: the discards of an average deck only (Marauding Mako's own deck discards more); "any number of targets" read as two; "each of up to X targets" read as one; a second pick of a kind the held file does not count.
- NOTHING: an emblem's boost; a loyalty ability of a back face; a target's own best use.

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
- The slice itself is declared unscored; the verdict above is the whole stack's, and the stack was scored.
- Merged as one of the eleven slices of the ninth stack: the gate's figures are the whole stack's. The stack's scoring run is told in "removals that end, and returns that need a card".
