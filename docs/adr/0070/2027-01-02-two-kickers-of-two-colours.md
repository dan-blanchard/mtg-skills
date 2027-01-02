# Two kickers of two colours: how often both colours stand, by the set's counted land types

A card kicked twice (CR 702.33b, 702.33d) asks two colours beside its own. The rarer kicker's own count was multiplied by a stated .3,
picked because the figure it gave looked right. The set's own count settles it where there is one.

- **The input**: `board_counts.json`'s `basic_types`: how many of the five basic land types (CR 305.6) stand among your lands at the end
  of your own turn t, counted in DMU, FDN, MOM and OTJ. MEASURED, for the average deck of the set.
- **The step** (`how_many.named_types`, `ways._all_of_them`): with n types there, one is taken for the card's own colour and the other
  n - 1 for any of the four left, EQUALLY LIKELY. A named one then stands on (n - 1)/4 of those turns, two named ones on
  (n - 1)(n - 2)/12; the share is the second over the first, over the turn's counted n. DMU: .33 on turn 3, .45 on turn 5, .54 on
  turn 8, .61 from turn 12.
- **What is ASSUMED**: that equal likelihood. Nobody counted which types stand. LOW: a deck takes up a colour for the card's sake, and
  a land that makes a colour without a basic type is not in the count.
- **A card of a set with no such count** keeps the stated step and says so (`errs.TWO_COLOURS_STATED`, HIGH: three sets of two-colour
  decks count .07 to .14 on turn 5). No figure of a card asks it today: Wastescape Battlemage's two lines ask one kicker each.

## BEFORE ANYTHING READS THESE NUMBERS

2 of limited's 7,226 cards (`impact/mend-next-94/moved.tsv`, each worked by hand), none on Brawl or Commander: Archangel of Wrath (removal
.337 to .379, life aimed .944 to 1.061) and Temporal Firestorm (creatures kept .100 to .106, points .566 to .596).

## Merged (2027-01-02)

- The merge gate on `3b918d5127b4699088539c95240a2b9a3b95ae39` (on main `1b2ccbca4`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 4 cards; events on 5 cards; removal_row on 2 cards; theirs on 6 cards; yours on 8 cards; lanes on 28 cards; need pages (Commander board): 328 in order, 334 in values, 0 needs on one side only; need pages (Historic Brawl board): 196 in order, 200 in values, 0 needs on one side only.
  - NUMBERS: 35566 cards, 853584 cells; cards moved per value: bodies 4, events 5, gained 8, mana 6, removal_row 2, theirs 6, yours 8
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 14205; body 3, boost 11210, death 8, draw 12, labels (link facts under a label only) 1, leave 11, mana 3499, protection 10; loose or errored: 0
  - LINK VALUES: cards differing 28; body 3, draw 12, mana 6, removal 7; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 486; arrivals 5 cards, 8 cells (changed word 3, moved 2); bodies made (no token) 7 cards, 21 cells (changed word 3, gained a figure 1, moved 6); boosts 41 cards, 182 cells (changed word 16, gained a figure 4, lost a figure 1, moved 32); card draw 12 cards, 22 cells (changed status 1, changed word 9, gained a figure 1, moved 7); cost changes 148 cards, 338 cells (changed word 8, gained a figure 23, moved 117); counterspells 17 cards, 51 cells (changed word 17, gained a figure 17); creature body 6 cards, 18 cells (moved 6); creature tokens' bodies 21 cards, 52 cells (changed word 11, gained a figure 3, moved 13); effect events 6 cards, 18 cells (changed word 1, gained a figure 4, moved 2); flash ambush 2 cards, 2 cells (changed word 2, gained a figure 1); graveyard 113 cards, 179 cells (changed word 22, moved 109); life 14 cards, 37 cells (changed status 1, changed word 12, gained a figure 5, lost a figure 1, moved 7); locks 13 cards, 45 cells (changed word 11, gained a figure 12, moved 1); mana 6 cards, 36 cells (changed status 1, changed word 2, gained a figure 3, moved 3); mill 17 cards, 51 cells (changed status 1, changed word 14, gained a figure 10, moved 3); prices 1 cards, 3 cells (changed word 1, moved 1); protection 61 cards, 297 cells (changed status 1, changed word 58, gained a figure 56, lost a figure 1, moved 3); removal 15 cards, 73 cells (changed word 11, gained a figure 3, lost a figure 2, moved 8); second cast 6 cards, 14 cells (changed word 2, gained a figure 2, moved 5); taps 8 cards, 24 cells (changed word 3, moved 8); tokens 5 cards, 12 cells (changed word 2, gained a figure 2, moved 2); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35566 cards; changed 28 ['Aether Revolt', 'Anthem of Rakdos', 'Arzakon', 'Case File Auditor', 'Chronozoa', "Feroz, Ulgrotha's Warden", 'Fortune, Loyal Steed', 'Galadriel, Elven-Queen', 'Ginger, Queen of Sweets', 'Greensleeves', 'Gruff Triplets', 'Heroes of Bloomburrow', 'Invasion of New Capenna // Holy Frazzle-Cannon', 'Lyzolda, the Blood Witch Avatar', 'Mutable Explorer', 'Ochre Jelly', 'Osgood, Operation Double', 'Ral and the Implicit Maze', 'Requiem Monolith', 'Skitterbeam Battalion', 'Sphinx of False Conclusions', 'The Good Gamers', 'The Majestic Duo', 'The Notary Hobbits', 'The Water Maro']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 507 needs; needs on one side only 0; pages changed in order 328; per-card values changed 334; commanders' need lists differ True
  - NEED PAGES (Commander board): 2 cards came to a page or left one: Greensleeves (came to 138, left 0); Conqueror's Galleon // Conqueror's Foothold (came to 18, left 0)
  - NEED PAGES (Historic Brawl board): 344 needs; needs on one side only 0; pages changed in order 196; per-card values changed 200; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 2 cards came to a page or left one: Conqueror's Galleon // Conqueror's Foothold (came to 15, left 0); Stalactite Stalker (came to 1, left 0)
  - source stamp: equal (1333f33310e7)
- CI's checks (run the way CI sees the machine): 9 suites done, 35219 tests passed (31741, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - READ (nonland): 79.2% of play (8,414 of 11,142 cards)
  - PRICED (nonland): 61.3% of play (6,264 of 11,142 cards)
  - OWED (nonland): 0.1% of play (39 of 11,142 cards)
  - READ (lands): 91.4% of play (617 of 726 cards)
  - PRICED (lands): 84.2% of play (543 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 98.1% of play (6,188 of 6,832 cards)
  - limited: PRICED (nonland): 79.2% of play (4,657 of 6,832 cards)
  - limited: OWED (nonland): 0.1% of play (8 of 6,832 cards)
  - limited: READ (lands): 99.1% of play (369 of 394 cards)
  - limited: PRICED (lands): 93.7% of play (328 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 43 cards changed class (0.27% of play weight); covered +38 (0.26%), -1 (0.00%)
  - lands: 1 cards changed class (0.04% of play weight); covered +1 (0.04%), -0 (0.00%)
- Unscored by the standing decision of 2026-12-25: every card whose row or value the tuner reads moved is read instead (Archangel of Wrath;
  Elspeth, Storm Slayer; Gumdrop Poisoner; Herd Baloth; Living Inferno; Polukranos; Raffine's Silencer; Ral; Ravenous Gigantotherium; Sorin of
  House Markov; Soul of Emancipation; Stalactite Stalker; Greensleeves).
- Labels: 28 cards differ. 22 were read one by one (19 right; Greensleeves, Ral and Ginger loosely worded); Galadriel, Elven-Queen keeps hers, one
  without the words it quoted; the other five are legal nowhere.
- Need pages: no first place changes. On Commander nobody enters or leaves a first twenty; on Historic Brawl Elspeth, Storm Slayer enters 12 and
  Stalactite Stalker 11 (Fireblade Artist leaves 11, By Elspeth's Command 10, Grist, the Hunger Tide 2).
