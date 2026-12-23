# The life a card counts

### Merged (DATE)

the life family (306 played cards), `second cast` (Gravitic Punch), `effect events` (Cecil), `silent` (Valakut Exploration), and the removal family on three cards (Arek and Broadside Bombardiers in words only).

A gain or a loss of as much life as the card COUNTS ("equal to its power", "for each creature you
control", "equal to that card's mana value") was one life, whatever it counted, and once a game. It is now
read at what it counts, or reads nothing with a word.

**One function.** `how_many.amount_key` names what an instruction counts: the key every family already asks
(`boosts._count_key`), and an object's own amounts, by the tree: another creature's toughness, a mana value by
where the object comes from (the instructions before it: a card revealed or exiled from a library's top, one put
back from a graveyard, a permanent aimed at with its printed bound, the spell a cast trigger names, what a cost
gave up), the excess of a fixed damage. `how_many.amount_on` gives its mean on an own turn. The life link carries
the key (`LifeLink.amount_key`, `amount_times`, `amount_made`: the artifacts the same ability made just before).
A repeating ability whose amount is read is counted at its own rate, no longer once.

**The readings** (QUICK PASS, row LA.1): counts at the levels the boards hold; its own printed power or toughness,
also as it dies or sacrifices itself (counters unread); another creature's, the board's average creature's; mana
values: 3.0 for a nonland card (a spell, what a cost gave up), 1.7 for a library's top card revealed, exiled or looked
at (a land's is 0, CR 202.3a; the land share is `Board.hand_land_share`, stated for a held hand: a loan), 2.0 to 3.0
for a creature card in a graveyard by turn, 2.75 for a permanent aimed at (2.15 at three or less); X paid, a multiple
or half of it, at the stated X of 3; half YOUR life at `Board.your_life`; a creature's colours .91 (1 less .188
colourless plus .098 multicoloured); damage a creature was dealt, a creature's power. "That much" of any other event is
ONE, a floor (row LA.2).

**The card itself counted.** Where no file holds the count and the card is one of what is counted, it reads ONE times
the printed multiple, a floor: a Shrine off limited, your party, a creature type in common, Locus, an attacking Elf.
Your colourless permanents are at least your lands (CR 105.2c).

**Your own step.** A loss of "the life that player lost this turn" on each end step is counted on your own step alone:
the loss read is the one of your turn. The other turns' loss is uncounted (LOW).

**Nothing, with a word.** `UNREAD_AMOUNT`: no file holds the count (speed, an opponent's life total, counters other
than its own +1/+1 on arrival, cards exiled or discarded this way, nonbasic lands). `YOUR_LOSS`: "that much" life of
yours, for a floor of a loss reads the card better than it is. `ITS_OWN`: the card makes what it counts (Smaug's
Treasures), which an average deck's count does not answer.

**The census against the base** (`046a117cf`), a number the tuner reads among it: the life family (306 played cards), `second cast` (Gravitic Punch), `effect events` (Cecil), `silent` (Valakut Exploration), and the removal family on three cards (Arek and Broadside Bombardiers in words only). Ayara, Widow of the Realm
moves in the REMOVAL family, accepted by name (the coordinator's ruling on the review's F1): with her line read she is a
sacrifice outlet, so `_tuner/issues._sacrifices_made` and `_own_deaths_made` go from 0 to .257 (Brawl .239, Commander
.222) and `impact(.., "yours")` from .244 to .501 on limited, and the registry gets `yours: paid` .192 and
`paid artifact` .065. The stack is scored.

### BEFORE ANYTHING READS THIS NUMBER

- WHERE THE LIFE IS YOURS TO LOSE OR THEIRS TO GAIN, "LOW" MEANS THE CARD READS BETTER THAN IT IS (Swords to
  Plowshares, Solitude, Condemn, Emeritus of Truce, Feed the Swarm, Reanimate, Dire Tactics, Orzhov Charm): you choose
  the best victim, whose power or mana value is above the average read. The figure stands (the base was twice as wrong
  the same way).
- HIGH: the VICTIM's own pick (Tribute to Hunger takes the least toughness); a sacrificed TOKEN of the card's own
  (Wick's Snail is 1/1 and grows, read 2.22); an artifact or Equipment given up (a token's mana value is 0); a
  noncreature spell's mana value; a nonland card exiled "this way" (Hidetsugu, Devouring Chaos: no share for the lands
  exiled, and filed as what a cost gave up); a permanent given up read at a nonland card's mana value; a drain that
  counts your small creatures counts them on every attack; X with two or three {X} in the cost (Crackle with Power);
  a card cast face up that reads its turned-over trigger (Pyrotechnic Performer); an opponent who may sacrifice or
  discard instead (Osseous Sticktwister); a token given up (Ayara).
- LOW: a removal aimed at the best creature gives its controller more than the average's power or mana value (where
  the life is theirs to lose); a creature's power without its counters; a count a deck is built round; growth unread;
  the kicked cast's wider target; an event nobody rates counts once; the other players' turns of an each-end-step loss;
  a loss under "you may reveal" (Sorin the Mirthless, like Dark Confidant right a use) is held to one use, and as a loss
  of yours that reads the card better than it is.
- The life lost by the player it is aimed at and the life you pay stay apart, as before.
- An "any target" damage of a counted size is read here in life; the removal number's own reading of the same size
  is not changed.
