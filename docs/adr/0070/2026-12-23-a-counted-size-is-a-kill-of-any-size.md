# A counted size is a kill of any size, and an "or" of targets reads its creatures

Slice `road-removal`, an amendment to ADR-0070. Ruling G691: every counted size keeps G634 D1's "any size".

### The slice's own census

24 played cards move (43 of all legal cards), all in the removal number (limited, Brawl and Commander); no other family.
The six lines opened for a counted size are closed; two are opened again with another word (point 4).

### What changed

1. A removal of ONE creature by damage or -N/-N whose size is a count ("that much", a creature's power, your creatures or
   Equipment plus a number, a graveyard's cards) is read as a kill of any size, and now says so: row R3.2, QUICK PASS
   (`DeathLink.any_size`; an X its player chooses or pays is no counted size). No figure of these moves.
2. A sweep by the power of a targeted creature (Chandra's Ignition, Waltz of Rage) reads as Nibelheim Aflame's does; a
   sweep by a sum or an offset of counts takes the measured share of a counted sweep.
3. "Target artifact, enchantment, or creature with flying": the removal number asks the CREATURES the creature arm's own
   narrowing (`DeathLink.creature_narrowed`); never of a sacrifice pick or the card itself. `narrowed` keeps what every arm asks, so the lanes, the
   labels and the noncreature number read what they did. A bare "except ..." narrows nothing, and arms apart only in
   attacking and blocking add no `Either` (Puncturing Light).
4. Gumdrop Poisoner's and Stalactite Stalker's lines are opened, removal out: "a counted size that is mostly nothing:
   read as any size it is above a plain kill" (G690's limit).
5. Floodpits Drowner: the stun counter it puts on what it targets is its own placement (`own_counters`, the owner's
   decision of 2026-11-30), and the ability that shuffles the card away too gives it up, as a "Sacrifice this creature"
   cost does (a cost link on itself; the one card of the shape). As with such a cost, the body number is not shortened.

Tried and taken out (G691): reading a counted size at the levels of what it counts. A provisional count per CAST (not per
copy seen) has such spells within a tenth of a plain kill, and the levels read them a fifth low: the player holds the
spell until it kills.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: R3.2, whole (the count may never be large enough); two creatures' power where only one is tapped (Coordinated
  Clobbering).
- An "or" of targets: HIGH for the creatures removed (a copy spent on the artifact kills none) and LOW for the card's
  whole worth.
- A sweep by a sum has a direction by card (LOW for Drag to the Bottom, HIGH for Impending Flux).
- "Each other creature" on your own side reads HIGH: the creature dealing the damage is not spared.
- HIGH: Floodpits Drowner's theirs (the counter goes at its controller's next untap, CR 122.1d, and the {T} waits a turn,
  CR 302.6); its body stays at full worth.
- NOTHING: a bound on the mana value that is a count (Quag Feast, Drown in the Loch) still moves nothing.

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
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
- No figure the tuner reads for its decks moved a swap: the scoring run changed 0 of 85 decks (N234 against N232). Merged in the thirteenth stack, one gate for its seven slices and the fit lists.
