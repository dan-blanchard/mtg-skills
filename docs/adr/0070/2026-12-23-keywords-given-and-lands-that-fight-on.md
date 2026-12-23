## Amendment, 2026-12-23: keywords given, a Role that grows, and lands that stay creatures

The first part of slice 8 of the road to an honest 95% (the owner's decision 227): five shapes the boost family left with a word. Four quick-pass rows, R8.1 to R8.4, and one repair.

### The facts

- A LAND'S OWN ATTACK TRIGGER (Restless Prairie, Restless Ridgeline, Restless Vinestalk; row R8.1). The land is a creature only while its own ability makes it one, and the shared use machinery already reads how often such a permanent attacks (`BoostLink.animation`, `impact.use_turns`). The boost number now asks it, and reads half a round of the boost each such turn. The mana stands with the body the ability makes.
- A LAND THAT BECOMES A CREATURE FOR GOOD (Soulstone Sanctuary; row R8.2, `animated.LAND`). Each new share of the copies that have paid the mana is one more creature of its size from that turn on, with a creature's stay and not a land's. Row BF.1 reads an artifact with its own stay; a land's is nearly the whole game, so a creature that dies would have been read as living on. Its keyword is the body's (`boost_impact._its_body`), no boost beside it.
- A YOUNG HERO ROLE (CR 111.10r; row R8.3): one +1/+1 counter on your average creature from the turn after the Role.
- A CHOICE AMONG KEYWORDS (Rattleback Apothecary, Manifold Mouse, Wingnut, Steel Seraph, Butcher of the Horde; row R8.4): each keyword read alone, the best of them the line's number, as every other choice is (decision 125).
- WHOSE ATTACKERS. "Attacking creatures get +1/+0" in the trigger of your own attacker names your creatures: only the active player's attack (CR 508.1a). `boosts._side_of` said each side's, so Targ Nar, Wingnut and every battle cry read nothing. A single target of such a trigger ("target attacking creature") is yours too, where it read either side's (22 cards, Restless Ridgeline among them).
- A KIND NAMED ON THE TARGET STEP ("target Mouse you control", Manifold Mouse) stays on the keyword phase puts on "it".
- COUNTERS THE CARD ENTERED WITH ("you may remove an oil counter ... When you do", Atraxa's Skitterfang): a step's use a turn, no more turns of each copy's than the counters pay for.
- OPENED: Agrus Kos, Wojek Veteran's white creatures (no link reads them); Mardu Charm's first strike on its two new Warriors, whose boost reading is out.

### BEFORE ANYTHING READS THIS NUMBER

- Reads HIGH: the paid curve of R8.2 is that of double-faced cards, carried, and the land lost with its creature is not charged; a Young Hero Role on a creature of toughness 4 or more, or one that never attacks; the condition value (.696, row Q1.3) under battalion (General Thunderbolt Ross, .290) and "total power 6" (Targ Nar, .267), which a one- or two-drop seldom meets.
- Reads LOW: a Young Hero Role on a small creature that lives (it grows two or three times); a choice made anew at each use; haste among a choice on the turn the card comes, which is Butcher of the Horde's best use; the turn a player picks to wake a land; the tokens Hero of Bladehold's trigger makes under its own battle cry.
- Reads nothing: haste among a choice for a creature already out; "all creature types"; a Cursed Role; a Role bought with a payment the trigger asks (Merry Bards). Brawl and Commander carry limited's rents.

### The slice's own census

Census against the stack (`slice-kit census`, played cards), limited / Brawl: boosts 22 / 22 cards, creature body 1 / 1 (Soulstone Sanctuary), effect events 1 / 1 (Restless Ridgeline's untap, read beside its counted boost), removal 1 / 1 (Butcher of the Horde's own creature given up, .658 to .489 on limited: its ability's use is now counted by the boost). Over every card: boosts 58 / 58, the other three unchanged.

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
