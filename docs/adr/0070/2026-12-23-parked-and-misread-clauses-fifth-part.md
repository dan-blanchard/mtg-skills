# Parked and misread clauses, fifth part

**OVERTURNED 2026-12-23 by the owner** (the amendment "our parser reads the line, or nobody does"): the two tables
of words said otherwise this section describes are deleted. What it says of a card's reading stands as a target for a
rule; what it says of the tables is history.

### The slice's own census

Played cards that move, by family (limited): boosts 5, card draw 17, cost changes 1, counterspells 1, creature tokens' bodies 4, effect events 8, graveyard 3, life 7, mana 3, mill 1, protection 1, removal 9, silent 1, tokens 3.

A line of the parser's list (`road-parser`, the road to an honest 95) is said in words phase knows, or phase's own node is
put where its reading dropped it: 39 rows more in `data/reworded_clauses.json`, 22 in `data/misread_abilities.json`. A row
states what our words leave out (`errs`) and, where a node was put in, which (`put`: its place and its value). The rows
are written by a tool over phase's own parser, never by hand; each has its canary. Three lines of
`data/open_lines.json` are closed (Wild Slash, Runescale Stormbrood; Thorin's is opened again with its removal alone out)
and nineteen opened: Agent Maria Hill, Jolly Gerbils, Dragonlord Kolaghan (a dropped narrowing: no figure stands),
Dragonhawk (its life alone out), Grand Abolisher and Myrel (every figure stands, a floor: the lock on abilities is
missing), Aegar and Shanna (card draw out, G688), and ten whose row puts a condition in the tree no number reads, or
borrows an effect that reads the card better than it is: Critical Hit, Abyssal Harvester, Goblin Maskmaker, Dreadmaw's Ire
(every figure stands), Urabrask, Heretic Praetor (the opponent's card counted as yours), Zero Point Ballad (its return
alone out), Forge Anew, Evolving Door, Ashiok, Wicked Manipulator, Coram; and Surge of Salvation (its hexproof stands,
its prevention drops the black and red sources) and Break Out (one card, counted in the hand and in play).

Every row moves a figure of its card, or its line is opened, or it is pinned with what it does instead
(`test_every_row_is_read.py`: 11 of these rows, and 26 older ones, a list that may only shrink). An exile each opponent
makes of permanents they pick counts as many as the sentence names (Bane of Bala Ged's two, .121 as annihilator 2 reads).

A row may name one card (`only`, read by `reworded_clauses.reaches` for this table and for `open_lines.json`): Case of
the Ransacked Lab's and Wild Slash's words stand on other cards that are read rightly. No row where the old reading was
the better one: Karn, Living Legacy; Combustion Man; Gimli; Suppression Ray; Arrow Storm; Break Out; Turtles Forever;
The Great Work; See the Unwritten; Zariel, Archduke of Avernus; Thorin, Mountain-king; Outpace
Oblivion (each player's damage, not each opponent's); Timeline Culler (its warp keeps its 2 life); and five whose words
gave the lanes a fact the card does not have, or turned a line to read with an effect still missing (the second review):
Ghostfire Blade (its {1} equip is for a colorless creature alone), Mordenkainen, Urabrask, Heretic Praetor, Kaya,
Spirits' Justice's trigger, Plague of Vermin. An opened line is out at a second cast too.

A Case's "Solved" line carries the condition its Case asks (three creatures out, an empty hand, four spells in one
turn). Three creatures out and an empty hand are read turn by turn; four spells in one turn (the Ransacked Lab) at the
one condition value, HIGH: it hardly happens in limited. LOW once a Case is solved for good, HIGH where three creatures
out do not all attack.

### BEFORE ANYTHING READS THIS NUMBER

HIGH: the rows whose `errs` begins with HIGH, among them Titania's ward (a discard pays it too), the Ransacked Lab's draw. A strike at a tapped or an
attacking creature (Sonar Strike, Radiant Strike, Cut Short) reads about a plain kill's .72: how often such a target is
there is not counted. LOW: Rogues' Gallery (two colors), One Ring to Rule Them All (a bearer of power 2), Tangled Colony
(one Rat). NOTHING: the lines the backlog's block names.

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
