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
  those cards' play: `data/casts_by_set.json`, one query over the replay facts. Ravenous
  Robots .21 to .50 tokens, Hallowed Haunting .14 to .52, Mage Tower Referee .25 to .64
  counters.
- A CARD WITH DEVOID IS COLOURLESS (CR 702.114a), whatever its mana cost holds: a colourless
  spell comes .22 times on your turn 6 where cards ask for one, not .07. Glaring Fleshraker
  .10 to .34 tokens, Echoes of Eternity .07 to .21 copies. `own_cast_rates.json` counted by
  the costs' colours: its colourless and multicoloured rows are read at the size of the true
  count (`cost_impact.casts_by_turn`; Consign to Memory .03 to .12 spells stopped, Sage of
  the Unknowable .03 to .17 mana, Ugin's Labyrinth).
- A COLOURLESS SPELL OF MANA VALUE 7 OR MORE is counted as that (the row `colourless|7`: .04 on
  your turn 6), never seven tenths of every colourless spell: Ugin's Binding, It That Heralds
  the End .09 to .06 mana.
- A CREATURE OF YOURS THAT HITS A PLAYER (CR 510.1) is counted (`turn_events`' `hits_player`):
  "a creature you control" the hits, "one or more" the turns with one. Elegy Acolyte .75 to
  .49 cards, Bident of Thassa .65 to 1.01, Ongoing Investigation .53 to 1.20.
- A HIT BY A KIND THE CARD ITSELF IS ("whenever a Dragon you control deals combat damage to a
  player" on a Dragon; `fed.hits_itself`, G764) is two parts that never overlap: its own body's
  hits whole, as "whenever this creature deals combat damage to a player" reads them (with haste
  on the turn it comes too), and the others', every counted hit of yours less its own times the
  share of your creatures that are of the kind on that turn (`kinds_beside.json`'s `share`;
  deathtouch, which no file counts, the ladder's "seldom"; another kind no file counts, the one
  condition value). "One or more" goes off on the turns its own hit comes, and on the rest where
  another's does; a double striker's own hit counts twice (CR 702.4b). Zurgo and Ojutai .75
  cards, Kastral, the Windcrested .29, Yuriko, the Tiger's Shadow .54, Fynn's hits .68.
- A LIFE GAIN: "whenever you gain life" goes off at each gain the card's own lines give you
  too (South Wind Avatar's drain .21 to .96) and, on a creature with lifelink, at each of
  its attacks and blocks (`Board.combat_rate`'s "attacks or blocks", .52 a later turn, a
  block's .10 on the turn it comes; CR 702.15b; `fed.drinks`): Aerith Gainsborough .40 to
  1.69 counters. A line that works from another zone alone feeds nothing (Oloro, Ageless
  Ascetic's gain from the command zone).
- GERALF, THE FLESHWRIGHT is open: phase drops "other than your first spell that turn", and
  every spell of yours made a Zombie (1.78 for about .35). His line gives no number until our
  parser reads the words; the test of the right figure waits in
  `tests/fixtures/waits_for_a_rule.tsv`.

## BEFORE ANYTHING READS THIS NUMBER

The file of casts by set: four rows counted by two people who did not see each other's figures;
colourless by the second count, now made again, `colourless|7` with it. HIGH: a hit by a kind
nobody counted (a Warrior, a legendary creature, a creature with a counter) is seven in ten of
them; a card that returns itself at each hit is not asked to be cast again
(Killian's Confidence). LOW: a connived +1/+1 counter, a populate, and a card put back that is
no token, feed nothing, nor does lifelink an attachment or a token has; a flier's own hits are any
body's; a Clue cracked on your own turn is no second draw. Events joined by "or" that no
file counts together are taken as independent.
