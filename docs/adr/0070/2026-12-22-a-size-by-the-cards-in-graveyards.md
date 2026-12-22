## Amendment, 2026-12-22: a size by the cards in graveyards

A creature whose power or toughness counts the cards in a graveyard ("power is equal to the
number of instant and sorcery cards in your graveyard": Haughty Djinn, CR 604.3) had no body
at all: "star or X size". It reads its size turn by turn now (batch BB, second part; rows BD.1
and BD.2 of `data/quick_pass.json`, quick pass).

WHAT IS COUNTED: yours, your opponents' or all graveyards; every card, or the creature, land,
instant and sorcery, permanent, or noncreature and nonland cards; a count narrowed any further
(Detritivore's nonbasic lands) keeps its word. `data/graveyard_counts.json` holds the mean of
each at the end of own turn 1 to 20. It is the graveyard supply's rebuild over the same 24
limited sets, run again with two changes (`impact/bodies-2/gy_recount.py`; no result read): a
land that leaves on the turn it is played is in the graveyard, and an Adventure, Omen or
prepared spell cast puts no card there (CR 716.3d, 721.3d; a prepared spell is a copy). The
creature row is the supply's own, unchanged. Against the review's blind count, on your own
turns 4, 6 and 8: lands .111, .201, .319 (its .112, .204, .326) and spells .480, 1.217, 2.048
(its .478, 1.211, 2.036). The mean is split between the two whole counts around it, as every
other count of a size is, and the rent is read at each. On Brawl and Commander the means are
carried; every opponent's graveyard counts.

A printed 0/0 raised by such a count (Nighthowler) reads the same way. Its line also raises the
creature it is attached to, so the line itself stays the boost family's to read.

TOPH, THE BLIND BANDIT counts the +1/+1 counters on your lands; her own enters trigger
earthbends 2 (CR 701.66a), so she is read as the 2/3 she makes of herself (row BD.2).

A MORPH TURNED UP BY SHOWING A CARD ("Morph—Reveal a black card in your hand": Ruthless
Ripper) asks no mana (CR 702.37e: its cost is paid, then it is turned up). Row B5.1's better of two
castings reads it with that cost met at the board's one condition value on every turn. No body
moves: each of the five on limited is worth more cast face up. What moves is the keyword's
line, read now.

### Merged (2026-12-22)

The census, the whole card pool against the batch's base (`fee989b42`), the same cards on each
board. Creature body: 32 cards, 31 of them read now that had a word (the sizes by a graveyard;
the creatures whose counters as they enter count one: Academy Elite, Golgari Grave-Troll,
Golgari Raiders, Drakestown Forgotten, Undergrowth Scavenger, Zombie Mob; Toph, the Blind
Bandit), and Bloodsworn Squire, whose back face counts one (8.61 to 8.73 on limited). Protection:
2 cards (Dragonfly Swarm, Mortivore). Boosts: 6 cards, the word alone (the six above). No removal,
mana, draw or token figure moves.

Made again after the review, against the first build: the counts (Terravore 2.59 to 3.43 on
limited, Haughty Djinn 12.15 to 12.03, Melek 8.39 to 8.14, Dragonfly Swarm 10.79 to 10.61) and
Detritivore, which keeps its word again.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a copy cast while its toughness would be 0 (Cruel Somnophage on turn 2) is read as
  waiting, not as dead: on limited it reads 10.55, against 11.23 for a player who holds it until
  the count is 1 (6% LOW) and 6.10 for one who casts it on curve and loses it (1.7 times HIGH);
  Brawl 8.90, 9.62 and 4.77. Cards exiled from a graveyard are not taken off; Toph once her land has
  died; the mean where the size sits in the middle of a band.
- LOW: a card that fills its own graveyard (Uurg's surveil, the Lhurgoyf's kicked mill), and any deck
  built on the count: that is fit. The counts do not see mill or surveil, a noncreature permanent
  cast and gone on the same turn, or an Adventure or Omen spell countered into the graveyard.
- NOTHING: the greatest mana value in a graveyard (Monstrous War-Leech), the number of card types
  there (Tarmogoyf), cards in hand, exile, an opponent's life; a morph turned up for life.
