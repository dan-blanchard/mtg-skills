# Backs counted on their own card (2026-12-24)

A two-faced card is read a face at a time, by the counted share of turns it stands turned
over, one curve for each kind of turning. 105 backs turn in a way no kind holds (seven
lands, a hand discarded, a Saga that exiles itself, a god that dies) and were opened with a
word. Thirty of them were played in limited often enough to be counted ALONE, each on its
own card. Those thirty are read now, and one more by rule; the other 74 keep their word.

UNIT: of the casts of that one card, by own turns after the cast (`back_faces.json`,
`cards`; the method note "How often the back of one card is up"). Limited is measured;
Brawl and Commander carry it. The rows are quick pass C3E.stays and C3E.again: the count
is the card's, but the stay beside it is the board's.

- **A back that stays (16).** The share of the copies still out with the back up, as a
  kind's curve is read. The front's lines lose those turns, the back's lines have them. A
  land behind is one land MORE than your land drops, so its "{T}: Add" counts
  (`deaths.played_as_a_land`). A seen copy of Dowsing Device has its land up 1.46 of its
  3.11 own turns out, .42 mana that had a use; Serah Farron's body falls from 6.5 points
  to 3.9 and its crystal's anthem gives .5.
- **A back that leaves again (14).** The share of casts whose back comes for the first
  time on each own turn, and how it leaves (`back_face.stands`). A Saga is out to its last
  chapter, each chapter read on the turn it happens (Huatli's two 3/3 tokens .44 times a
  seen copy, Sheoldred back as a creature .05 times). Whether the front comes back is read off
  the card: the praetors return, Huatli and the two spells do not. A god that dies is a
  land until it turns again, and one that dies again is a land again; its body is worth
  more than one stay (Ojer Taq 10.3 points, 9.2 before).
- **A chapter comes as often as the Saga was counted to get there** (`chapters` in the
  cell; the coordinator's ruling G760). A game in which the back came ends sooner than the
  board's games: of Elesh Norn's comings .67 get to chapter II and .22 to III, where the
  board's reach let .82 and .64 through. Every line of a chapter reads it, and so do the
  Saga's own turns out and the front's return after its last chapter.
- **One copy stands on one face.** A god leaves by the board's stay and comes back as its
  land by the count: it now leaves at least as often as the land comes, on the turn it
  comes. Before, front and land of one copy passed one in 14 of 978 card and board pairs
  (Ojer Kaslem's 1.22 on Brawl). Two of 981 still do, by .001: Garland on Brawl and
  Commander, for the copies that die and come back on the turn they are cast
  (`impact/mend-counts-e/overone.after.txt`).
- **Out of the graveyard (Esper Origins, Startled Awake, Garland).** Counted over copies
  cast from the hand, first comings alone: .85, .46 and .26 of the casts. Such a coming
  takes no turn of the front's, which had left before. Persistent Nightmare goes home as
  it hits: .81 own turns a seen copy, 2.4 points.
- **Once, not twice.** The body of Garland, Knight of Cornelia and of Startled Awake was an
  arrival from the graveyard at a stated rate. It is now on the body's line, and the
  arrival counts the comings alone, .22 and .43 a seen copy (the games .22 and .34; the
  board casts a four-mana card in more games than this one was). A flashback of Esper Origins reads its front only, for the cell holds
  every coming of its back.
- **The price of a turning comes as often as the turning** (G760 (3)): Elesh Norn's three
  creatures are given up on every counted coming, .79 creatures a seen copy (.32 at the
  ability's stated rate).
- **By rule, with no count.** Wedding Announcement puts a counter on itself at each of your
  end steps and turns at the third (`nth_event.at_your_end_steps`): of the copies still
  out none, none, then all, and Wedding Festivity counts from the turn after. Three end
  steps at most: 1.40 Humans and .39 cards a seen copy (2.20 and .65 while it never
  turned), and 3.2 points of +1/+1.
- **The card's own return answers for itself alone.** Sheoldred's last chapter puts every
  graveyard's creatures onto your battlefield and then brings Sheoldred back: the figure
  of the second answered for both. Other cards put there beside the card's own return are
  an effect of their own (`answers.BESIDE_ITS_OWN`), nobody reads them, and the line is
  silent: Sheoldred is partly read.
- The tuner's removal count (`roles.removals_a_game`) takes an answer on such a back as
  often as it comes: Elesh Norn .08 a game (.095 creatures counted in the games), .05 on
  Brawl and .22 on Commander.

30 of limited's 7,226 cards move, the thirty and no other; Wedding Announcement is of a set
that pool leaves out.

## Before anything reads these numbers

- COUNTED TWICE: all thirty cells, by two people from scripts of their own (the method
  note says where they part). Once: Garland's comings in their present form, how often
  Persistent Nightmare goes home, Jin-Gitaxias's chapters.
- The `share` cells are of casts on own turns 1 to 11: later ones change a share by .021
  at most.
- TWO FAULTS THAT CANCEL: the fights Vorinclex's chapter III hands out are read once on
  every coming, not on the .28 of them that get to III, where the games have several on
  that turn: .133 creatures a game read, .12 counted. Neither is mended alone.
- LOW: what a front does as it enters is not read again when a praetor or a god comes
  back.
- HIGH: a front exiled in time is read as exposed as before; the mana that turns an
  artifact or an enchantment (Tarrian's Journal {2}, Matzalantli {4}) is on no line, as a
  crafted card's; Ojer Kaslem's front reads .63 to .69 of its casts up, .56 to .58 counted.
- The other 74, by kind: disturb, a second cast (25); a robot that converts (14); a
  planeswalker behind (3); a land in front (2); turned by its own death or leaving (2); a
  count, a price or a condition of its own in a set nobody counted (26); two whose kind
  of turning IS counted and whose back no kind reads: Welcome to . . ., a land behind a
  Saga (`opened.SAGA_BEHIND`), and Curse of Leeches, a creature that night turns up
  behind an Aura (owed by name).
