# A counted card is cast as its own copies were

**2026-12-25.** On limited's counted board a card players were logged with comes out as often, and on the own turns, as its
own copies did, no longer as a card of its class and mana value does. The counts are those of "a card's own counts"
(`data/own_counts.json`); `links/own_casts.py` puts them in the place of the kind's under every number at once, since every
number takes the card's board from `ways.card_ways`. With the counts off, on Brawl and on Commander nothing moves.

**Three depths.** From 3,000 seen copies on, the card's own curve by own turn; from 500 to 3,000 its own level on its kind's
turns; under 500, or with no entry, its kind. Howler's Heavy, a four-drop its players cycle, is cast .19 a seen copy for .80.

**What is in the count is not taken off again.** The file holds the first cast from the hand, however it was paid. So a cost
that a count cuts moves the turn no more (Tolarian Terror), while the mana it saves is still asked at the printed cost. A
cast for MORE mana than every cast is made for (the card held for its dearer way, an ability read as a card of its own
price) is nobody's count: the kind's curve at that mana, at the card's own level, so it comes no oftener than the card.
Another card read on this card's board (the yardstick of a kill) keeps its kind.

**A kicked, bargained or gifted cast.** Where the card has an ability that asks "if it was kicked", that line's count is the
share, by the arms of `own_counts.level` (a count in place, or a ceiling); else the share by lands as before. A card with
two kickers keeps the share by lands: its lines name one of two, and the count of each is no share of both.

**Several objects on one card share out one count (ours, stated).** The file does not say which was cast.
- A creature and its Adventure or Omen: turn by turn as often as each one's kind is cast from the hand on it. The creature
  cast from exile afterwards (CR 716.3d) is no first cast: it stands beside them, as often after its spell as counted on its
  kind (`arrival.json`, `both_halves`), on the turn after it or the first its mana is there. Elusive Otter // Grove's
  Bounty: .78 first casts in all, and the Otter .65 on the battlefield, from the hand or from exile.
- A Room's two doors: by the counted share of the door cast first, among permanents of each price. Glassworks //
  Shattered Yard: .89 from both.
- A creature cast face up or as the 2/2 for {3}: by the kinds of its mana value and of three mana, the cheaper of the two weighed
  by how readily its players cast it on the turns only it can be paid; and no fewer face down than were turned face up. Abzan
  Guide .33 face up and .52 face down; Dog Walker, seldom cast on turn 2, .14 and .77. The two castings are shares now, so
  the card's body is both together and no longer the better one, and a line it prints waits for the turning up.
- A spell with a land on its other side: the file holds the spell's casts alone (Akoum Warrior .27), and no play of the
  land, whose price stands as it was.

**Warp.** The count holds the first cast, not the one from exile. A copy cast before its printed mana is there was warped
and is gone as the turn ends (CR 702.185a), so the body's stay begins on the first turn of its printed mana. The second
cast keeps its estimate, over the own first casts. A plotted or suspended card's count holds its cast from exile.

**Lands.** A land's plays are its casts. What it does as it enters, the first turn of its abilities, the land it takes and
its price for coming tapped read them: Scoured Barrens gains .89 life for .76. A price counted a land drop with its kind's turns inside
(a land tapped under a condition, one cracked for another) is paid as often as the land is played.

**Tricks and saves.** Their rows are events a seen copy, so they hold the casts of the cards they were counted on. A counted
trick or save divides by those (`cast_share`, `cast_per_seen`) and not by its kind's: a cast's events, times its own casts.
The rows of a flash creature hold its arrivals on the opponent's turn and no count of all its casts; there its kind's
casts stand for them.

**Counterspells** were counted card by card before, on both turns; those of 67 cards stay. A counted card with no curve
there takes its group's turns at its own level. It is cast at a spell it takes (CR 601.2c), so the share of spells a narrow
one takes is in its casts: Disdainful Stroke stops .46 a seen copy for .18, Negate .46 for .22.

**Status.** The own casts are a count: a figure keeps its status. A share of them by one of the rules above is stated.

**The readout** says it beside the figures: `counted: 0.19 a copy, 72,888 copies, DFT (its kind: 0.80)`.

**What does not follow.** A count of permanents and an X are read at the card's mana value, not at its own mean turn
(`Arrival.read_turn`); the turn a planeswalker or a face that waits first acts, in games that reach it, is its kind's, though
no oftener than the card is cast.

**A Lander made too late.** Cast by their own copies, two cards make their Lander on no turn on which a land still gives
back the {2} its use asks. The number is 0, and that is a reading: such a token takes the word of a price that buys less mana
than it costs, a zero answer already; `LANDER` ("unsized") stays for one no count says is made.

## BEFORE ANYTHING READS THESE

Only the board with the counts on has them (`BOARDS["limited"]`); a figure limited lends to
another board is asked of `LIMITED`, and one worked by hand from the kinds of `BY_KIND`. How often an ability goes off is
still its kind's rate, now over the own turns the card is out, until its line's own count is read.
