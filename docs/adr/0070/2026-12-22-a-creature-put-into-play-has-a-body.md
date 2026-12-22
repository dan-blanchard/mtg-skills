# A creature put into play has a body (2026-12-22, `arriving-bodies`)

The arrivals number read most quick puts as events alone, so the line stayed owed. Those
events now carry the body of the creature that arrives, in points of win chance, beside
the events and never added to them. Every figure is QUICK PASS; Brawl and Commander use
their own timing with limited's worth and limited's counted shares carried
(`links/arriving_bodies.py`; `data/returns.json`; the decision is G500).

## The rule

A body arriving on own turn t is worth the sum, over the own turns from t, of the games
going on times the share of such creatures still out times its rent; one that enters
tapped loses row B5.2's share of its first turn's rent.

| reading | row | what is read | counted share, wait |
|---|---|---|---|
| dies and returns | AB.1 | own body, from the turns it leaves play | 0.981, 0 |
| returns for mana | AB.2 | own body, once a copy; its mana as its own negative figure | 0.838, 1 |
| returns for a discard or sacrifice | AB.3 | the same | 0.716, 2 |
| returns by a trigger | AB.4 | the same, the trigger's payment charged | 0.787, 2 |
| craft | AB.5 | the back face's body, from the turn after the cast; its mana as its own negative figure; materials not charged | 0.864, 2 |
| a return given to another creature; a watched card | AB.6 | your average creature kept | 0.7505 (instant), 0.326 (arrival), 1 (watched) |
| a put from hand, library or graveyard; an animated card | AB.7 | your average graveyard creature; from the hand, minus one card beside it | |

Three facts on `EnterLink`, read in the tree: `gives_up`, `pays`, `returns_as`. A delayed
bounce and a granted "sacrifice it at your end step" now set `lasts` (Nahiri, the
Harbinger; Terminal Velocity). The five Enduring creatures return as no creature
(CR 205.1a) and are learned as "put into play", not owed a body.

## Craft

Craft (CR 702.167a) returns the card transformed, so its body is the back face's. An
artifact is cast as artifacts are (G505): the casts are the board's arrival at the card's
own class ("other permanent"), a return can be asked from the next own turn, at the
craft's mana, and the counted share and wait are 0.864 and 2 (eight cards, spread 0.46 to
1.38). Oteclan Landmark reads 7.47 points on limited (7.53 on Brawl), its mana -0.67. The
order's figure (9.32, share 0.501) had modelled the casts on curve and is struck. The
materials exiled are not charged: the number reads high, and says so.

Still owed on limited (17 of the order's 109 cards):

- a body that leaves the same turn (11): Molten Gatekeeper, Push // Pull, Balduvian
  Atrocity, Whip of Erebos, Ayara, Kheru Lich Lord, Coalstoke Gearhulk, Cityscape Leveler,
  Sneak Attack, Terminal Velocity, Nahiri, the Harbinger;
- a return as another face (3): Garland, Startled Awake, Vincent Valentine;
- a body nothing reads (3): Geralf's Masterpiece (-1/-1 for each card in your hand: no
  count of cards in hand is read), Saheeli's Lattice and Sunbird Standard (the back face's
  size is set by the materials exiled).

## Merged (DATE)

Census against `0af690c6d` over the played pool (11,868 cards): the arrivals number moves on
145 cards on each board (191 figures gained, none lost). Outside it, only two numbers that
read the arrivals' figures move: the second cast (Perigee Beckoner, Nature's Rhythm) and the
"can't be countered" reading in protection (Balustrade Wurm, Howlpack Piper, Last March of
the Ents).

The ten largest new figures on limited (points / creatures put, per seen copy): Smuggler's
Surprise 16.31 / 1.48, Esika, God of the Tree 13.86 / 1.40, Arni Metalbrow 12.18 / 1.11, Web
of Life and Destiny 11.62 / 1.30, Magda, Brazen Outlaw 10.36 / 0.83, Earth's Mightiest Heroes
10.28 / 1.06, Tooth and Nail 9.28 / 1.00, Kaya's Ghostform 8.50 / 0.84, Cabaretti Revels
8.17 / 0.77, Kaito Shizuki 8.17 / 0.77. Each is 8.9 to 12.5 points a creature put, beside 8.85
for a plain two-mana 2/2. Journey to Eternity goes from 0.91 to 6.69: its aura's return now has
a body and is the larger of its two readings.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a craft (the materials are not charged); a return for three discarded cards (the cards are not charged); Phoenix Chick;
  Obstinate Gargoyle (its -1/-1 counters).
- LOW: a return's repeats (one a copy); counters a creature returns with; a search's best
  card; Shadowfax's puts; Brilliance Unleashed's 3/3 flier read as your average creature.
- NOTHING (still owed): a body that leaves the same turn (its attack is the worth); a
  return as another face; a return as a face-down or land body; a star or self-shrinking
  body.
