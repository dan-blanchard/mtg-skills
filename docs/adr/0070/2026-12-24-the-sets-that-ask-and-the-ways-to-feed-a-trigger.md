# The sets that ask, and three more things a card's own lines bring (2026-12-24)

An independent review read the rates of the events cards wait for (`how_often`) and what
their own lines bring of them (`fed`, the amendment "what a card's own lines bring"). Its
findings, mended:

**A card's own lines.** They bring three things more, each read off the typed tree.

- CONNIVE draws a card and discards one (CR 701.50a): the second card drawn in a turn, a
  discard. Madame Masque .16 to .89 Villains, Kang, Temporal Tyrant .19 to .66 life.
- A TOKEN it creates enters: Rosie Cotton of South Lane .33 to .94 counters, Mighty
  Mutanimals .96 to 1.71, Slash, Reptile Rampager 1.52 to 2.26 life points.
- EVIDENCE it collects and a FORAGE it makes (CR 701.59a, 701.61a), as often as they can be
  paid: the counted chance for evidence, three cards in the graveyard for a forage. Beside
  its own, what others bring of these reads the ladder's least step. Corpseberry Cultivator
  .42 to .82 counters, Surveillance Monitor .35 to .44 Thopters; Detective's Phoenix 1.55 to
  1.05 points, its bestow now asking the evidence.

**The counts.**

- What dies on EITHER side is one count (`board_counts.json`'s `died_any`), never two
  sides' shares added; "one or more" of several events is the turns that bring one of them.
  Morbid Opportunist 1.26 to .95 cards, Great Fierce Bee .32 to .24.
- A LIFE GAINED is counted in the sets that print cards asking for it, for a trigger and for
  a condition alike (`having.event_curves`, one read for every family): 43 cards of
  limited's pool, about 1.36 times what every set together gave.
- A SPELL OF A KIND ONLY SOME SETS HAVE (artifact, colourless, enchantment, historic,
  multicoloured) is cast as often as in the sets that print cards waiting for it, each set by
  those cards' play: `data/casts_by_set.json`, one query over the replay facts. PROVISIONAL:
  nobody has re-derived it; all 25 sets added give `own_cast_rates.json` back. Ravenous
  Robots .21 to .50 tokens, Hallowed Haunting .14 to .52, Mage Tower Referee .25 to .64
  counters. A cost change's saving still reads the count over every set.
- A CREATURE OF YOURS THAT HITS A PLAYER (CR 510.1) is counted (`turn_events`' `hits_player`):
  "a creature you control" the hits, "one or more" the turns with one. Elegy Acolyte .75 to
  .49 cards, Bident of Thassa .65 to 1.01, Ongoing Investigation .53 to 1.20.

## BEFORE ANYTHING READS THIS NUMBER

HIGH: a hit by a kind nobody counted (a Warrior, a creature with a counter)
is seven in ten of them; a card that returns itself at each hit is not asked to be cast again
(Killian's Confidence). LOW: a connived +1/+1 counter, a populate, and a card put back that is
no token, feed nothing; a Clue cracked on your own turn is no second draw. Events joined by "or" that no
file counts together are taken as independent.
