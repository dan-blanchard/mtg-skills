## How many of a kind you have (slice `board-counts`)

### Merged (DATE)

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
