## How many of a kind you have (slice `board-counts`)

Census against `9ec5338f0`, 6,832 played limited cards' pool: 82 cards move. By family: boosts 50, a creature's body 19, bodies made 5, cost
changes 5 (with card draw 2, tokens 1, mana 1, second cast 1, counterspells 1 through the card's earlier cast), removal 2 (words only), lines no
family read before 11, creature tokens' bodies 8: Cloak and Phaser, and the creature token worth of 7 more, a token whose size no count of the board
gave: Hallowed Haunting, Karn, Scion of Urza, Mordenkainen, Pack Rat, Simulacrum Synthesizer, Urza's Command, Urza, Lord High Artificer. The count
of creature tokens moves for Cloak and Phaser alone. Every one is a card with a count.

**One call.** `links/how_many.py`: `key_of(quantity)` names what a quantity of the tree counts, `levels(key, board, turn, out=, itself=)`
gives its spread by own turn, and `answered(key, board)` says whether a file or a stated reading answers it. A count another module read before
keeps its key and its figure. The boosts (statics, counters, pumps), a creature's own star size, the made bodies, the cut of a card's own cost
and X counters ask it; the token count and the token's own size follow.

**Itself.** A permanent that counts a kind it is itself of counts itself: a Shrine among your Shrines (Southern Air Temple, 6.73 on limited: its
X is at least 1), a Construct token among your artifacts, by the body's own types, the token's or the animated permanent's (Karn 7.17 / 6.25,
Simulacrum Synthesizer 11.38 / 9.89, Urza, Lord High Artificer 6.90 / 5.27, limited / Brawl, each by hand and by the code alike).

**Made bodies.** An incubate's or earthbend's counted N is read level by level (`how_many.levels_of`), each level its own size, a 0/0 nothing
(CR 704.5f). The card counts itself where it is a creature out and of the kind (The Boulder). By hand 18 / 12.5 (Glistening Dawn, limited /
Brawl), code 17.75 / 12.90; The Boulder by hand 3.15 / 3.45, code 3.40 / 3.62. A spell's mana value is counted by nothing.

**A card's own cut.** Differently named lands, the life the opponent lost, your creatures of power 4 or greater, Caves you control (the Cave cards
in the graveyard unread, LOW), the instant and sorcery cards in your graveyard (cards with an Adventure unseen, LOW). On turn 5, by hand 2.6 names
(Fungal Colossus), code 2.6. HIGH: the turn's whole life loss, for a spell cast before combat.

**X counters.** `how_many.x_paid`, the reading a body's X size already had: the mana you have that turn less the cost's other mana, over its
{X}; an ability's cost for an ability, the face's for a spell. Stature by hand 4.6 / 3.9, code 5.43 / 3.91 (the limited hand was rough; three
counters on every turn give 5.78 / 4.17). HIGH for a turn whose mana other spells want.

**Counted** (`data/board_counts.json`, 24 limited sets, own turns 1 to 12, every deck of them): nonland permanents, cards in hand, names among
your lands, cards drawn this turn, the life the opponent lost this turn, your creatures that died this turn, noncreature permanents of a subtype
(Food, Shrine), tokens in. A subtype is answered on limited alone (G471 (2)); the others are carried to Brawl and Commander, stated.

**Stated.** "A creature with a +1/+1 counter": each of your creatures at `Board.with_counter`, apart from each other. "That many" of anything is ONE
(events, life gained, damage dealt and damage prevented alike): a floor, the least the text can mean, and the part says so. Another creature's power is a creature's mean power. All QUICK PASS, by the rows Q6.1 (a counted boost) and B1's counted size.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a count at the END of the turn, where the text asks as a spell is cast or an ability resolves (creatures that died this turn, for a
  creature cast before combat); hand size and nonland permanents of Brawl, carried from limited.
- HIGH: X counters read the MEAN mana split between two levels, not your mana's spread by turn.
- LOW: "that many" at one, far under for damage and life; "your creatures that died this turn" (a token's death is almost never filed); the Food the card itself made (Welcome to Sweettooth's second chapter) is not known to be there; a creature that is also
  a Food; a spread cut at its last counted number; counters that pile up by a +1/+1 counter's own card.
- NOTHING: a shrink by a count (Spontaneous Mutation: the count is known, no number reads an opposing body's shrink), a kind of permanent on Brawl,
  Fathomless card types, mana values in a graveyard, equipment attached, a list of what was tapped or exiled.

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
