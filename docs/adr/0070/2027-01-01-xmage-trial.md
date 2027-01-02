# Thirteen more patterns the parser reads, and a token that is made by a card's name

Limited is where the unread cards were picked; each rule holds for every card that prints its pattern. 28 cards changed, and all 28
were read against their printed words; eleven of the thirty cards the trial began with have nothing unread left.

- **What is under a condition**: a card cast from the graveyard for another cost (Glimpse the Cosmos), a replacement (Aether Revolt,
  Anthem of Rakdos, whose line was a static ability that changed nothing).
- **What is done to some**: mana of any color for some spells (Oath of Nissa), so many of those tapped this way (Suppression Ray), one
  and each other that shares a type with it (Holy Frazzle-Cannon), two named objects by one verb (Rescue from the Underworld, The Aesir
  Escape Valhalla).
- **What an event was of**: as many as the damage (Requiem Monolith), a card that was a creature and comes back as none (Tom, Bert, and
  William), one that had two counters or more, with half of them later (Ochre Jelly).
- **What a player gets more of** (Izzet Generatorium, Aether Refinery, Winding Constrictor). {E} is one energy counter (CR 107.14), and
  which counters are replaced stands in phase's own field for it, as Hardened Scales names +1/+1; "one or more counters" are of any kind
  and name none.
- **What is done in place of an untapping, in quotes** (Bewitching Leechcraft).
- **A note in brackets is read in one place alone**: behind "create a <card name> token". A token made by a name has what the card of that
  name has (CR 111.11), and the note tells it. A rule sees one card's record, so nothing is looked up under the other name; the tests hold
  each of the six tokens to phase's own record of that card. Every other note stays unread, and a predefined token (CR 111.10) is phase's.
- **One slot of our own more**: a Ring-bearer as a property of any permanent (CR 701.54b). Phase asks it of the source alone.

What followed from it outside the parser:

- **Each rule is made of parts that many cards print**, read one behind the other. Three of the whole sentences stand on one card (the exile
  behind Glimpse the Cosmos, "if ~ would untap" of Bewitching Leechcraft, the choice of Suppression Ray). Ochre Jelly's two sentences are
  four parts, each held to phase's own record of another card: the copy (Ondu Spiritdancer), the delay (Blood Frenzy), the counters a token
  enters with (Printlifter Ooze), and "half that many", which is half of what the condition counted and is read behind no other.
- **A word a rule reads and writes nowhere leaves the sentence unread.** A program held every sentence of the pool a new rule reads to the
  sentences that give the same record, and to itself with one word exchanged. A card that is returned later stays unread for this reason:
  phase tells which card, and from where, in several ways for the same words.
- **Five rows of the ledger retire**: their lines are read now (Dúnedain Rangers, Glimpse the Cosmos twice, Anthem of Rakdos, Izzet
  Generatorium).
- **More counters for a player are no more counters for a permanent**: one shared read tells the two apart for the labels, the list of cards
  that want +1/+1 counters and the learned rows, so the three cards make {E} and their lines double nothing on the battlefield. Such a line is
  learned under a kind of its own, more {E} or more of what you get, among the lines that give you more to spend.
- **A copy of what the card's own event was of is a copy of itself** (``token_copy_makers``, scope self). Eleven cards phase types so itself
  move with Ochre Jelly, Vaultborn Tyrant and Chronozoa among them.
- **A token that is its maker with half its counters is priced with half of them** (Ochre Jelly), not with all.
- **What is dealt damage is no source of that event**: "destroy it" behind "is dealt damage" is phase's target of the event (Hot Soup).
- **A word's parser is made once.** The new arms had made the parse slower by two thirds; that of 911 faces takes 1.05 s now, 1.45 s before
  this slice.

What was not done, and why: the table that writes over phase's typed fields holds single fields, and a line for fewer than three cards only
over a default. Eight cards of the trial are typed with another instruction, another cost or one instruction too few, and stay as they are
rather than that law being weakened. For a sweep that spares one creature of each player there is no right form: phase's chosen set is
made anew for each player.

"Another player" stays unread too: the gift behind it is typed to somebody else.

## BEFORE ANYTHING READS THESE NUMBERS

1. Requiem Monolith's cards (.78 on limited) are stated, and LOW beside the 2.42 uses a copy that are counted of it.
2. An {E} replacement is read by its turns in play and the one weight all lines of "more to spend" share; nobody counted how much more {E}
   it gave.
3. Ochre Jelly's token is its maker at half size, rounded down as printed. How many it makes is counted (.44 a copy on limited).
4. Mana that may be spent as any color for some spells has a form now and no number (``static:SpendManaAsAnyColor`` stays unread).
5. Ral and the Implicit Maze gains .38 creature tokens and 2.4 points on limited: the token of its third chapter is counted now, and it
   grows. By hand: .45 of a 2/2 that grows, 2.6 points.
