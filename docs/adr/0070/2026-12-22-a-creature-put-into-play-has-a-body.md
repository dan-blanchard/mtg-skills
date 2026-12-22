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
| a return given to another creature; a watched card; an Aura's return when the enchanted creature dies | AB.6 | your average creature kept | 0.7505 (instant), 0.326 (arrival), 1 (watched), 0.6266 (attached: Fungal Fortitude, `count_attached.py`) |
| a put from hand, library or graveyard; an animated card | AB.7 | your average graveyard creature; from the hand, minus one card beside it | |

Three facts on `EnterLink`, read in the tree: `gives_up`, `pays`, `returns_as`. A delayed
bounce and a granted "sacrifice it at your end step" now set `lasts` (Nahiri, the
Harbinger; Terminal Velocity). The five Enduring creatures return as no creature
(CR 205.1a) and are learned as "put into play", not owed a body.

## What reads no body (the review's fixes and G514)

- A return as no creature, typed in the tree (`ReturnAsAura`, `SetCardTypes`, a face-down
  profile with no creature body): Old-Growth Troll and Bronzehide Lion (Auras), Princess Yue
  and Yedora (lands), Vraska, the Silencer (a Treasure). Learned as "put into play".
- A return face down (Ashcloud Phoenix): owed.
- A card that begins the game in play (Quicksilver, Brash Blur): its body is the body
  number's already; not owed.
- An emblem's put (Kaito Shizuki, Garruk, Unleashed, Garruk, Caller of Beasts): nothing counts the ultimate; owed.
- A put whose condition nobody counts (`EnterLink.nobody_counts`: a trigger that asks two or
  more sacrifices this turn, or a cost of two or more permanents of one subtype, for a card
  other than itself): Briarbridge Patrol, Magda, Brazen Outlaw; owed. A borrowed condition
  value fifty times too high (0.52 puts a seen copy against 0.023 a game with a cast) is no
  reading. A card's own return keeps its counted share (Falkenrath Forebear, Feasting Troll
  King).
- A creature mode of a spree card (Smuggler's Surprise): it waits for the mode's own cost
  (CR 702.172a); owed.

A put that reads its body no longer says "the put card's worth unread".

## Craft

Craft (CR 702.167a) returns the card transformed, so its body is the back face's. An
artifact is cast as artifacts are (G505): the casts are the board's arrival at the card's
own class ("other permanent"), a return can be asked from the next own turn, at the
craft's mana, and the counted share and wait are 0.864 and 2 (eight cards, spread 0.46 to
1.38). Oteclan Landmark reads 7.47 points on limited (7.53 on Brawl), its mana -0.67. The
order's figure (9.32, share 0.501) had modelled the casts on curve and is struck. The
materials exiled are not charged: the number reads high, and says so.

Still owed on limited (21 of the order's 109 cards):

- a body that leaves the same turn (11): Molten Gatekeeper, Push // Pull, Balduvian
  Atrocity, Whip of Erebos, Ayara, Kheru Lich Lord, Coalstoke Gearhulk, Cityscape Leveler,
  Sneak Attack, Terminal Velocity, Nahiri, the Harbinger;
- a return as another face (3): Garland, Startled Awake, Vincent Valentine;
- a body nothing reads (3): Geralf's Masterpiece (-1/-1 for each card in your hand: no
  count of cards in hand is read), Saheeli's Lattice and Sunbird Standard (the back face's
  size is set by the materials exiled);
- the review's (4): Ashcloud Phoenix (face down), Briarbridge Patrol (its condition),
  Smuggler's Surprise (its spree mode's cost), Garruk, Caller of Beasts (an emblem).

## Merged (DATE)

Census against `0af690c6d` over the played pool (11,868 cards): the arrivals number moves on
136 cards on each board (177 figures gained, none lost; 131 cards gain points). Outside it, only two numbers that
read the arrivals' figures move: the second cast (Perigee Beckoner, Nature's Rhythm) and the
"can't be countered" reading in protection (Balustrade Wurm, Howlpack Piper, Last March of
the Ents).

The review's fixes, against the first build (played pool and limited's pool): only the
arrivals figures move (and the second cast's words). Lost: the points of the cards in "What
reads no body". Lower: the Aura returns (Kaya's Ghostform 8.50 to 5.33, Fungal Fortitude and
Changing Loyalty 7.29 to 4.57; Minion's Return, Unholy Indenture, Gift of Immortality and
Journey to Eternity 6.69 to 4.19).

The ten largest of these rows' figures on limited (points / creatures put, per seen copy):
Esika, God of the Tree 13.86 / 1.40, Arni Metalbrow 12.18 / 1.11, Web of Life and Destiny
11.62 / 1.30, Earth's Mightiest Heroes 10.28 / 1.06, Tooth and Nail 9.28 / 1.00, Cabaretti
Revels 8.17 / 0.77, Neoform 8.11 / 0.74, Kinscaer Sentry 7.98 / 0.77, Spawning Pod 7.76 /
0.82, Eldritch Evolution 7.51 / 0.72. Each is 8.9 to 10.9 points a creature put, beside 8.85
for a plain two-mana 2/2.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a craft (the materials are not charged); a return for three discarded cards (the cards are not charged); Phoenix Chick;
  every persist card (Obstinate Gargoyle: its -1/-1 counters); Unstoppable Slasher (two stun
  counters); Arni Metalbrow (1.11 puts, its {1}{R} each time not charged, "smaller than the
  attacker" read as any creature); Esika, God of the Tree
  (the back face's colours unread, and it is instead of the front's body, never beside it);
  a put from your hand at hold share 1.
- LOW: a return's repeats (one a copy); counters a creature returns with; a search's best
  card; Shadowfax's puts; Brilliance Unleashed's 3/3 flier read as your average creature.
- NOTHING (still owed): a body that leaves the same turn (its attack is the worth); a
  return as another face; a return face down (Ashcloud Phoenix); an emblem's put (Kaito
  Shizuki; Garruk, Unleashed; Garruk, Caller of Beasts); a condition nobody counts; a spree mode; a star or
  self-shrinking body.
