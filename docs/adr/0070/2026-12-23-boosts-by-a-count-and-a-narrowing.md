# Boosts by a count and by a narrowing (`road-boost-counts`)

### The slice's own census

Cards that move, on the played pool and limited's together: boosts 28 (21 gain a figure); life 1 (Valley Rotcaller);
second cast 1 (Mightform Harmonizer). Removal and tokens do not move. Counted from the census of the Brawl and
Commander pool and the review's run of the limited cards it lacks, less Thrakkus the Butcher, opened in the fix round.

A long tail of boosts gave no figure because one count was "unread", while the count was in a pinned file or was
the sum of two that are. No file was counted again; no measured input moved.

1. **A choice of creature types no file counts as one kind** ("target Bear, Spider, or Wolf": Mirkwood):
   `having.type_arms`. The chance of one is the types apart from each other, `1 - (1 - a)(1 - b)(1 - c)`; the share of
   your creatures is their sum. A choice the files do count ("a Goblin or Orc") keeps its count; "a Squirrel or Food"
   is no choice of creature types and stays unread.
2. **Creatures of several types that entered this turn** (Oakhollow Village) and **tapped creatures you control**
   (Aang and La: your counted attackers) join `boost_impact._state_share` (row NB.3).
3. **Enchanted creatures, on a card that brings its own Aura** (Syr Armont's Role): the average deck's Auras and the
   one it brings. An Equipment it makes is still left unread (equipped at a cost, at a turn no count gives).
4. **Creatures of the chosen colour** (Heraldic Banner): one of a deck's two colours, half of your creatures (row R7.2).
5. **A doubled power, or power and toughness, until end of turn** (CR 701.10b: "+X/+0, where X is that creature's
   power"): a pump counted by the creature's power: its printed one on itself, your average creature's on another
   (`how_many.POWER`). The link says `counted`, no longer `multiplied`; a doubling of COUNTERS is as it was.
6. **"Whenever you fully unlock a Room"** (eerie's second half): an event row of its own, `unlocks` (row R7.1): the
   growth of the counted Rooms in play, one turn later, at the one condition value.
7. **The two events of one eerie line add** ("whenever an enchantment you control enters and whenever you fully unlock
   a Room": Erratic Apparition, Cult Healer, Dashing Bloodsucker): two triggers that do the same thing, one of them the
   unlock, both read by rule, are two sets of uses (`ability_boost_impact._events_added`); every other pair of triggers
   with no rate keeps the best of the two.

Thrakkus the Butcher's line is opened (`data/open_lines.json`): counting a card in a group of its own type moves more
than ten cards (the lords that do not say "other"), and left out of "each Dragon you control" the figure is wrong.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: Syr Armont's own Role is read on every turn Syr Armont is out, though it goes with its creature.
- HIGH: tapped creatures are read as the attackers, a vigilant one among them.
- HIGH: a land's own ability is read at a nonland permanent's rate (G688): Mirkwood is used from own turn 4 on, though
  {2}{B}{G} and its own {T} ask five lands; the land given up and the mana are not charged.
- LOW: a creature you choose to double is your largest, not your average one; a second doubling in a turn adds the same
  again, not twice as much.
- LOW: on Brawl and Commander the chosen colour is still half, though Caged Sun is played in decks of one colour.
- LOW: a creature card whose group of its own type does not say "other" (a lord) is not counted as always there.
- LOW: a choice of types is read over the average deck of the sets that play each type, never a deck built round
  them; two or more of a choice are read as two of ONE of its types.
- LOW: the chosen colour is the commoner one; a doubled toughness reads the power; a counter on the doubled creature
  is unread.
- EITHER: how often a Room's second door opens is stated.
- NOTHING: War-Trained Slasher (its attack on a BATTLE is no condition the tree's reader knows: the line is opened); a
  shrink of power by an Aura, fixed or counted (Spontaneous Mutation, Disturbing Conversion, Song of Stupefaction);
  a reach grant (Longshot Squad); face-down creatures' share (Secret Plans); a dungeon completed (Cloister Gargoyle).

## Merged (2026-12-23)

- The merge gate on `6afb2296d2903202bb2d66959aeaecd2c8e0656c` (on main `18986d390`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 4 cards; events on 19 cards; removal_row on 8 cards; theirs on 42 cards; yours on 43 cards; label booleans on 3 cards; lanes on 27 cards; need pages (Commander board): 326 in order, 329 in values, 0 needs on one side only; need pages (Historic Brawl board): 193 in order, 196 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 4, events 19, gained 143, mana 4, removal_row 8, theirs 42, yours 43
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 25457; body 3, boost 11137, death 6271, draw 8119, labels 3, labels (link facts under a label only) 1257, leave 9811, mana 3446, protection 1; loose or errored: 0
  - LINK VALUES: cards differing 204; body 3, draw 152, mana 5, removal 46; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1155; arrivals 1 cards, 6 cells (lost a figure 1); bodies made (no token) 42 cards, 246 cells (changed word 1, gained a figure 41); boosts 306 cards, 1097 cells (changed status 45, changed word 237, gained a figure 150, lost a figure 10, moved 77); card draw 214 cards, 655 cells (changed status 1, changed word 62, gained a figure 70, lost a figure 7, moved 131); cost changes 1 cards, 6 cells (lost a figure 1); counterspells 1 cards, 0 cells (changed word 1); creature body 3 cards, 12 cells (changed word 2, gained a figure 3); creature tokens' bodies 5 cards, 15 cells (changed word 1, gained a figure 1, lost a figure 2, moved 2); effect events 23 cards, 75 cells (changed word 9, gained a figure 11, lost a figure 10, moved 2); graveyard 4 cards, 15 cells (gained a figure 2, lost a figure 2, moved 1); life 9 cards, 27 cells (changed word 2, gained a figure 3, lost a figure 3, moved 2); mana 7 cards, 24 cells (changed status 1, changed word 3, gained a figure 3, lost a figure 1, moved 2); mill 1 cards, 6 cells (gained a figure 1); protection 1 cards, 15 cells (gained a figure 1); removal 583 cards, 301 cells (changed word 538, gained a figure 7, lost a figure 5, moved 41); second cast 5 cards, 12 cells (changed word 2, gained a figure 1, moved 3); tokens 4 cards, 12 cells (gained a figure 1, lost a figure 1, moved 2); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 27 ['Aegar, the Freezing Flame', 'Ashiok, Wicked Manipulator', 'Bitter Work', 'Case of the Locked Hothouse', 'Coram, the Undertaker', 'Critical Hit', 'Desert Were-Worm', 'Ephara, God of the Polis', 'Flourishing Bloom-Kin', 'Goblin Maskmaker', 'Invasion of Arcavios // Invocation of the Founders', 'Luxurious Locomotive', 'Merry, Esquire of Rohan', 'Narset Transcendent', 'Niv-Mizzet, Guildpact', 'Ochre Jelly', 'Officious Interrogation', 'One Ring to Rule Them All', "Rogues' Gallery", 'Runescale Stormbrood // Chilling Screech', "Sage's Reverie", 'Sonar Strike', 'Tangled Colony', 'Thran Portal', 'Titania, Rugged Rumbler']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 326; per-card values changed 329; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 193; per-card values changed 196; commanders' need lists differ False
  - source stamp: equal (1e846e79fbb6)
- CI's checks (run the way CI sees the machine): 9 suites done, 26632 tests passed (23154, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 69.3% (7,724), the land drop 0.4% (42), partly 26.5% (2,953), unread 3.8% (423), other 0.0% (0)
  - READ (nonland): 73.5% of play (7,766 of 11,142 cards)
  - PRICED (nonland): 59.4% of play (6,012 of 11,142 cards)
  - OWED (nonland): 0.1% of play (32 of 11,142 cards)
  - READ (lands): 89.0% of play (573 of 726 cards)
  - PRICED (lands): 83.0% of play (509 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 92.0% of play (5,546 of 6,832 cards)
  - limited: PRICED (nonland): 75.9% of play (4,307 of 6,832 cards)
  - limited: OWED (nonland): 0.0% of play (2 of 6,832 cards)
  - limited: READ (lands): 97.1% of play (349 of 394 cards)
  - limited: PRICED (lands): 92.7% of play (320 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 106 cards changed class (1.01% of play weight); covered +79 (0.81%), -25 (0.19%)
  - lands: 48 cards changed class (3.95% of play weight); covered +46 (3.80%), -0 (0.00%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- No figure the tuner reads for its decks moved a swap: the scoring run changed 0 of 85 decks (N234 against N232). Merged in the thirteenth stack, one gate for its seven slices and the fit lists.
