# A body is worth its size, point by point (2026-12-24)

A creature's body was read by its KIND: flying, reach or neither, and one of three bands of
power plus toughness (up to 4, 5 to 7, 8 and more). A 1/1 was worth a 2/2, a 7/7 a 5/5, and a
0/4 fell a whole band short of a 2/3. The bodies are read on a curve now; the boosts are not
(the next slice), and nothing of theirs moves here.

**What was measured** (`impact/run-body-sizes/`, mended in `impact/mend-body-sizes/`): what one
more creature of yours, or one fewer of theirs, is worth at the end of each own turn 1 to 12, as
a slope in power and one in toughness for each class, on the end-of-turn states of 24 limited
sets, by the two routes the bands were measured by. Where the routes part, the smaller is read
and the figure is STATED. The curve was recounted blind from the saved tables
(`impact/rederive-body-sizes/`), its two mends (a body of power 0; the counter's own step) by
another reader (`drafts/check-mend-body-sizes.md`): all of it stands. The file
(`data/body_presence.json`) gained the blocks `curve` and `step`; its older blocks are byte for
byte what they were.

**One reader** (`links/body_presence.py`): `rent_of` and `stock_of`, what a body of this power,
toughness and class is worth on an own turn, a turn out or for good; `size_worth` where only the
two together are known; `figures_of` with the status of each part. The list at the size (power
and toughness together, past 14 one step more a point), power less toughness times its own
slope, and for a body of power 0 its own step, its toughness read to 4 at most. A token (`token`)
reads the line solved on its class's mean stay, its reader knowing no mana value, and the token's
own step below a card's.

**Who reads it.** A creature card, a Vehicle and a Spacecraft against creatures of the very size
they tap, a card put face down, a land or an artifact that becomes a creature, a back face, a new
shape, a creature returned or put onto the battlefield, a creature taken or locked at the size the
card sets: a card's line. A made token, an Army, an incubated Phyrexian, a token given to an
opponent: a token's. A measured keyword reads the rent fitted beside the curve (trample 1.20 for
2.01 on own turn 6: the band's had size in it). "Can't be blocked" is worth what flying adds to a
body of the SAME size, times the share of the blocks it avoids over the share flying avoids.
A creature that enters with -1/-1 counters is its size less them (CR 122.1a). What the words of
a permanent that becomes a creature for good add to its stock is a share of all the turns it is
still out (`back_face.said_over`): a share of one turn's rent, as before, says nothing where that
rent stands near 0, as a bare body's does on own turn 1.

**What stays by kind, and why.** What mixes kinds and holds no size: the average creature brought
back, saved, tapped or locked, the first attack of haste, the shares of blocks and of removal by
kind, another size on your own turn. And what is weighed beside a boost, which still counts by a
band's step: a card's two castings with bestow, and a 0/0 token that lives by its +1/+1 counters.

**What moved** (limited; Brawl alike): 4,433 of 7,226 cards, 4,381 on Brawl. A creature card's
body 3,991 cards, weighed by play 9.4 to 10.7 points; a card's tokens 741, 5.8 to 4.6; other made
bodies 188; protection, a share of the body, 207; no boost. A 2/2 for two mana is worth 11.7
points where it was 8.9, a 1/1 for one 11.3 as before.

**What its review mended** (the same day). A body's status on the measured board is the status of
its largest part: most fliers and reach creatures read stated, their lines being stated. The crew's
price had been a plain CARD's rent, its text included. Defender's rent, and every keyword's, is read
at the size the body is read at (a body of power 0 to toughness 4), so no wall reads below a smaller
one.

## BEFORE ANYTHING READS THESE NUMBERS

- LOW: a 0/1 by about a point early on; a flier of yours past size 6, by about half a point a
  point of size, if the other route is right.
- HIGH: a body of power 0 with toughness 8 and more (one plain card stands there); a 0/4 by about
  one. A wall past toughness 4 reads as a 0/4: what its own text does with its toughness is not here.
- The step from size to size holds the card (rarity, other text): a BODY reads it, a boost never.
- A turn's rent may fall with size on own turns 1 to 3 (the file names where): the rents are solved
  so that a whole stay gives the stock back, and no stock falls.
- Until the boosts read the curve too, a body and the counters on it are on two scales.
- A Vehicle or a Spacecraft is worth what it has over the cheapest plain creatures that tap for it,
  at their own size and at a token's rents (a tapped creature keeps its text): a 4/4 with crew 4
  (Esika's Chariot) reads what a card's rent holds over a token's there; LOW where the crew would
  have stayed home, HIGH for crew 1 and for crew 4 and more, where no set of yours adds up to N.
- HIGH: a token made on own turns 1 to 3, by 1.4 to 3.5 points (the file says where).
- "Can't be blocked" leans on flying's line, which holds a flier's blocks: HIGH for a body that only
  attacks.
- Brawl and Commander carry limited's figures.
