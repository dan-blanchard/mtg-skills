# Both halves of an Adventure or an Omen are counted, and they add (2026-12-24)

A card with an Adventure or an Omen is cast as its permanent or as its spell. The permanent was read as if
it came out as often, and as early, as a plain creature of its cost, though its other half is cast too: far
too high. The spell half read a counted row, but one that held Adventures and Omens together. And two
numbers gave only one half of the card: removal and creature tokens the better one, and every number of an
Omen card the larger one, so the other half's casts were thrown away.

## What is counted
The share of the copies SEEN that come out, by own turn: as the permanent, by the permanent's mana value,
and as the spell, by the spell's (limited, 25 sets; two counts that agree to four places;
`data/arrival.json`, block `halves`).

| Comes out as | Mana value | Copies seen | Share | Read before |
|---|---|---|---|---|
| a creature with an Adventure | 2 / 3 / 4 / 5 / 6 | 562,403 / 574,785 / 661,924 / 268,496 / 219,460 | .745 / .721 / .645 / .591 / .518 | .872 / .838 / .789 / .730 / .594 |
| a creature with an Omen | 4 / 5 / 6 | 40,259 / 285,455 / 165,860 | .513 / .396 / .308 | .789 / .730 / .594 |
| another permanent with an Adventure | 5 / 7 | 19,282 / 10,875 | .569 / .430 | .669 / .549 |
| an Adventure | 1 / 2 / 3 / 4 | 623,644 / 1,100,007 / 480,032 / 57,226 | .672 / .594 / .531 / .392 | .644 / .563 / .514 / .340 |
| an Omen | 2 / 3 | 350,225 / 40,773 | .467 / .310 | .563 / .514 |
| the Adventure of a land | any | 41,277 (five lands) | .347 | the Adventure's row |

An Omen is cast less often than an Adventure of its cost: it is shuffled into the library and its creature
with it (CR 721.3d), where a card cast as an Adventure is exiled and may still be played from there
(CR 716.3d).

## How it is read
- **The halves add, in every number.** Each share is of the same copies seen, so nothing is counted twice:
  few copies of an Omen card gave both halves (.04 to .06), three in ten to a half of the creatures with an
  Adventure did.
- **A cell of one card is that card's** (Smaug, the Great Calamity; Sagu Wildling's and Marang River
  Regent's Omens; Glamdring, Foe-hammer; My Precious; An Unexpected Party). Every other card of that mana
  value, and a mana value nobody counted, reads the plain row times its kind's pooled share by turns since
  the card could first be cast.
- **The plain rows are written again without these cards**, so every plain creature moves up: .902 to .904
  at one mana, .838 to .840 at three, .730 to .745 at five, .594 to .606 at six; plain noncreature
  permanents by less than .002 but at seven mana (.549 to .558).
- **Brawl and Commander**: carried. The board's own plain row, times limited's share of that row on each own
  turn.

## By hand
Shrouded Shepherd's body reads 6.73 points (8.85 before). By hand off the counted turns, the stay of such a
copy and the rent of each turn it is out: 6.729. A hand reading that gives every turn the same rent says
7.11 and is wrong: a creature of two is worth most on own turn 2 (5.9 points against about 3 later), and
that is the turn an adventurer is seldom out on. Smaug 5.42 (11.14), Dirgur Island Dragon 5.51 (10.84), its
Omen .443 cards (.535), Charring Bite .410 creatures removed (.495), Midgar's Adventure .462 cards (.683).

## What moves
On limited 90 cards with two halves: a creature with an Adventure's figures to .92 of what they were (median),
one with an Omen's to .56, a land's Adventure to .68; a card whose both halves do the same job rises (an
Adventure's spell is read a little higher than before, and it is added). The other 4,446 cards that move are
the plain permanents, up .5% (median; .7% the mean; a creature of five to seven mana 2 to 3%). A figure that sets one mana
value's casts against another's (a flash creature with convoke, a discard of the hand that shrinks by the turn)
goes down by as little.

On Brawl the same cards with two halves (89 of them move), and 107 creatures with flash, whose ambush figure
goes down 1 to 2%: it reads limited's measured ambush at the board's casts over limited's of the same mana
value, and limited's went up.

## BEFORE ANYTHING READS THIS NUMBER: what it does not reach
- An Adventure on Brawl and Commander still reads the board's plain spells whole: HIGH: on
  limited an Adventure of one to three mana is cast .70 to .86 as often as a plain spell of its cost.
- A half's casts go with the other half's cost too (the Omens of two mana: .23 and .32 beside creatures of
  four, .49 to .55 beside creatures of six), and the row holds the spell's cost alone. The Adventures of the
  Virtues, at .84 to .87, read .594: LOW.
- A land with an Adventure is played as a land on .784 of the copies seen. No number reads that: its tapped
  entry is priced a land drop, as every land's.
- An Omen that counters a spell keeps that card's own counted casts, as every counterspell with a count.
