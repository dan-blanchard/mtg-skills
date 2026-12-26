# What a counter adds is measured on the same creature (2026-12-25)

A counter, an anthem, an Equipment and a pump were each worth the difference between two bands of size: what a creature of
the larger band is worth less one of the smaller. That difference holds the CARD (a 5/5 costs more, is rarer, and has other
text), it is paid whole by the one point that crosses the edge of a band, and it is 0 for every other point. So +1/+1 on a 2/2
was worth 3 to 5 points, on a 3/2, a 6/6 or any creature with reach nothing at all, and 150 limited cards were closed at 0 for that
reason.

**What was measured** (`impact/run-body-sizes/`, mended in `impact/mend-body-sizes/`, recounted by another reader): the same
creature with and without the points, at the end of each own turn 1 to 12, on 24 limited sets: the block `step` of
`data/body_presence.json`. One point of power and one of toughness, by class (neither, flying, reach) and side, as a turn's rent and as a
stock for good, and a `bend` for each point past size 6. All of it is STATED; Brawl and Commander carry it.

A +1/+1 counter for good, yours, on own turn 4: 2.16 points on a 1/1 and a 2/2, 1.59 on a 4/4; on own turn 6: 1.78, 1.78, 1.55. A
creature of theirs: 3.02 and 4.10 on turn 4. On the average creature of yours, by the sizes a board holds: 1.91 on own turn 3, 1.69 on
turn 6, 1.22 on turn 10; one own turn of an anthem .22, .63, .56 (the notes' 2.06 / 1.90 / 1.35 and .22 / .74 / .60 leave the bend out
and count no unread creature: both are in the reading, and take that much off).

**One reader** (`links/body_presence.py`): `step_of(side, body, power, toughness, turn, stock=)` for a body of known size, `step_at` for a
class and a size. Power by the point, toughness by the point, the points past size 6 with the bend; a point taken is the same point with
its sign, and no more is taken than there is; a body with no power gains by toughness as far as the curve reads it (to 4: CR 510.1a).
Never a difference of two bodies' rents.

**Who reads it.** A COUNTER at its stock from the turn it lands: on the card itself (its counters one after the other, on the body as
it then stands), on one creature or each, entering with it, on a token just made, on an Army, on a creature that comes back. An
ANTHEM, an EQUIPMENT and a static on the card itself by the turn, an AURA for good from its cast. A PUMP for a turn at half a
round of the rent, as before. A shrink of theirs by their side's points. The mix of your creatures is read at each size it holds;
creatures with reach got their sizes from the same count (`boost_inputs.json`, `reach_sizes`). Sizes of 8 and more stay one cell: past size
6 every point is worth the same, so nothing has to be counted again. What a granted flight adds is the curve's flying line less the
other at the same size, and a granted keyword is the rent fitted beside the curve.

Kept from before: no boost is worth less than none, nor than a smaller one (a turn's rent of a point is below 0 on own turn 1, and
of a flier's point past size 6 on turn 4).

**A counter taken off costs what it added** (`prices._counter`): the same step on the same creature, where the price was the difference of
two bodies too; the last counter of a 0/0 is the whole creature (Ulasht, the Hate Seed; HIGH, for it usually has more than one).

**The three answers of 0 are gone**: "crosses no band", "a body in the top band", "a reach body: one kind across sizes". One
word is left for a change that truly adds nothing (`boost_impact.NO_GAIN`; one limited card), and a trick's pump under
the smallest the run measured has a word of its own (`trick_impact.SMALL_PUMP`). With them went the ceiling on a creature that grows turn after turn, and the row B6.12 (two
casts of prowess that crossed a band together): each cast is worth its own two points.

**Beside it.** A 0/0 token that lives by its counters keeps its body by kind, and the counters count from the 1/1 the first of
them makes (Additive Evolution). A 0/0 its Equipment holds up is the whole token at the size it then has. Another size on your own
turn (Circle of the Moon Druid) reads the points it has more; one that trades power for toughness 0 as before. Spire Mechcycle's counters for each other
Mount or Vehicle are read (+.5). A Spacecraft's tier now holds the flying it gives all your creatures and its own raise (Squadron Carrier 0
to .53, Uthros Research Craft 0 to .48).

**What moved** (limited): the boosts of 1,846 cards, 324 of them up. Of the cards that had a figure, half now read .52 to .75 of it, the
middle one .66. A boost of power alone falls the most (.16 to .36 of what it was: Corpses of the Lost 2.98 to .49, Emissary Escort 3.92
to .64), for the bands paid a whole step where a point of power for one of your turns is about .3. What rises are counters on small
creatures (United Front 4.4 to 7.3) and on big ones (Magmablood Archaic 1.3 to 3.5). Of the 158 cards that held one of the three
answers of 0, 146 have a figure in that place now, the middle one .47; seven are pumps under the smallest measured, three hold theirs on another
face, Kraul Harpooner's change adds nothing on the turn it arrives, Boommobile is a counter on no creature. Bestowing (Nimbus Naiad, Detective's Phoenix) adds next to nothing beside casting the creature.
Bodies stand but for Spire Mechcycle, Squadron Carrier, Uthros Research Craft and Dancing Sword (2.5 to 3.3: the bonus it gives up as it
turns into a creature is smaller). Prices move on 35 limited cards: where they
are paid for a boost (one that bought an answer of 0 counted nothing before), and a counter taken off, smaller by about two fifths.

**A cap of our own**: no more power is added than a player has life at the start of a limited game, twenty (CR 104.3b). It is there for
Jumbo Cactuar's +9999/+0; the far ends of what some creatures grow to meet it too, for .2 points at most (Scute Mob).

## A price nobody would pay (mended after the review)

With the smaller steps some cards gave up more than their boost adds: Noose Constrictor .58 of a card for .15 of a point. Where the price may
be left out and ALL the line buys is points for a turn, a use that would lose is not made: the boost and the price both read 0, with a word
(`ability_boost_impact.ABOVE_ITS_WORTH`, asked of `paid.at_a_loss`; G770 (4), G793 (1)). It is one question for the line, not one a use.

**By which worth the two are compared**, in points of win chance, each the LEAST it can be, so that a use is only struck where it surely loses:

- a creature given up: a 1/1 token for good, of the turn it is given up (6.78 on own turn 4, 4.74 on turn 8), as one tapped to crew is read;
- a card from hand 6.437 and a point of life 1.398: the least of the measured worths on own turns 3, 6 and 10 (`data/general_inputs.json`,
  `given_up`; from the fit of `impact/state-value`, STATED: associations, deck and pilot held);
- a permanent that is no creature, an X of life, the card itself: nothing, for want of a figure. Such a line is never struck for it.

One turn of +2/+2 is .5 of a point, so no creature, card or pair of life is given up for it. The order named four cards (Noose Constrictor, Comet
Crawler, Cutthroat Contender, and the pump of Nemata, Primeval Warden, whose card draw keeps its own .12 of a creature); the same rule reaches
Sepulcher Ghoul, Nantuko Husk, Phyrexian Warhorse, Olivia's Dragoon, Desolation Prowler, Furyblade Vampire, Brawl-Bash Ogre, Stromkirk Condemned, one
line of Hardened Academic, Reaper of Flight Moonsilver and the back of Seraph of New Capenna. LOW for them all: a pump that wins its fight, or a
creature that was dying anyway, is worth the price now and then, and no use of that kind is counted apart.

A line with its own logged count is held to the same: Furyblade Vampire's discard was taken on .198 of its combats in the logs, and reads 0. LOW: who took it
had a fight to win by it. The count says how often a line is used, the step what one use adds; each is read once.

Left as they were: a line with a counter or another effect beside the boost (High-Society Hunter, Vito's Inquisitor, Butcher of the Horde), and one
whose price sets off another line of the card.

**Mirkwood Nurturer** returns "up to one other target permanent" to your hand: a land that is played again, or a creature that enters again. It
is no creature lost, so its price is 0, as Nurturing Pixie's.

**"As this enters or is turned face up"** (Crowd-Control Warden) is one line on two castings. Cast face down the card enters with no text (CR
708.3), so its own entering belongs to the face-up casting as an "enters" trigger does (`choices._casting_of`), and the boosts of two castings
of one card are not added: 4.06 to 2.03.

**The sums are kept.** The step at each size a board holds was summed anew for every link: `boost_impact` and `body_presence.step_at` keep
their sums by the plain numbers they are made of (never by a card).

## BEFORE ANYTHING READS THESE NUMBERS

- The double count of a small body grows: a 1/1 that puts counters on itself reads the curve's body, which already holds the
  average growth of such cards, and each counter whole. Decisions 4 and 97 stand: gross, said beside it, netted at the refit.
- HIGH: a creature that grows every turn has no ceiling now. The cards that put a counter on themselves every turn were left out of
  the count (their counters are their age), and more than six counters were counted as six.
- The factor every step is taken down by (.68 yours, .78 theirs) has an error of its own of about .15: LOW if the card's own step was
  the truer of the two ways it was counted. A 3/1 raised for a turn reads about a fifth low, a 1/3 about a quarter high (the file says so).
- LOW: a pump that wins its fight. The points a turn's size is worth here are the average turn's; who picks the moment gets more. The fight itself is the trick number's.
- A flier's points past size 6 lean on few cards: a turn's rent there falls below 0 on own turn 4, and is read as nothing.
- HIGH, likely: a boost far larger than what was counted is read straight on, point by point (Colossification's +20/+20 3.4 to 15.6, Colossus
  Hammer 6.2 to 11.2).
- A price against its boost is judged for one turn of a boost alone (below). A counter that lasts and costs more than it adds keeps both figures,
  and so does a boost bought with a permanent that is no creature: nobody has counted what an artifact or a Food is worth.
- "Power for toughness" on its own body (`KEEPS_ITS_SIZE`, row FM.1) still answers 0. Its reason was that the bands add the two; they are read
  apart now, so a unit of it could be sized as any pump. Nobody plays one on limited.
