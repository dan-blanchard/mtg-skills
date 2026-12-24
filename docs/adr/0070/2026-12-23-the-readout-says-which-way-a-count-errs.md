# The readout says which way a count errs, and what the two readers left (2026-12-23)

The reader of events (`links/how_often.py`) and the reader of conditions (`links/gates.py`,
`links/holds.py`) read a line at a count. Where the count is known to be a little off for a
kind of line, the readout now says so beside the figure.

- **HIGH, LOW, STATED** (`links/errs.py`; eighteen rows `R2E.*.j2` of
  `data/quick_pass.json`, each with the keys it covers under `asks`): void as a card is
  cast HIGH, in play LOW; an opponent with more lands HIGH, its mix of before and after the
  land drop STATED; pack tactics' mean attacker STATED; a kind of card in the average deck,
  a filled graveyard, speed, raid, a creature tapped by its attack LOW; "dies" at every
  leaving HIGH; an opponent's event mirrored, an event narrowed by what nobody counts, what
  a target is STATED. An event nobody counted names the ladder's row. A negated condition
  errs the other way.
- It moves no figure and no status, and nothing the tuner decides on reads it.
- **ONE TRIGGER, ONE RATE FOR EACH OF ITS EFFECTS.** A counter for each use of a creature
  asks the reader of conditions as the line's other effects do (Sahagin: its counter .309 a
  seen copy, "can't be blocked" .325, the same count before what is delivered; it read .657
  and .18 before). A token's condition asks the same reader first (Rat King, Verminister:
  tokens and counters on the share of end steps of TMT something of yours left before), and
  so does "if there are seven cards in your graveyard" on a draw. A card that MAKES the kind
  it asks for, by a token or by adding the type, is not the average deck's.
- **A LINE THAT COUNTS WHAT ITS OWN USES PUT** (`links/growing.py`): "put a counter on this,
  then draw a card for each counter on it" is one on the first use, two on the second: by
  the uses of the turns before, at the line's own rate (Savanti Romero, Time's Exile 3.55
  cards and life, by hand 3.74 x .95; The One Ring 2.65; Assemble the Legion 2.65 Soldiers).
  Only counters the line itself puts: counters another line puts stay as they were read.
- **COUNTERS ON THE CARD ITSELF COME AS OFTEN AS ITS OWN LINES PUT THEM** (`fed.puts_on_it`):
  "whenever one or more +1/+1 counters are put on this" goes off at the uses of the card's
  own adapt or trigger (CR 122.6, 701.46a), and seldom beside them (one more step of the
  ladder), no more at the flat step for every such card. Basking Broodscale .826 tokens a
  seen copy (.632 adapts and a tenth of 1.94 turns; the replay log of MH3 .81), Evolution
  Witness .65 firings (log .65), Fetid Gargantua .37 (log .42), Emperor of Bones .83 (log
  .65). An own line's event on the turn the card came is worth what an arrival's is.
- "Whenever you sacrifice another creature" and "becomes the target of a spell or ability an
  opponent controls" were checked against the log and stay: the first is never below the
  card's own outlet (Body Dropper .63 against .36 uses of its ability: the outlet's rate is
  the ability's, not the trigger's), the second reads .10 a turn out where the log has .18
  to .20 (low).
- **EACH SENTENCE OF A LINE WAITS ON ITS OWN CONDITION** (`gates._of_its_sentence`, over the
  shared walk `reads.gating_wrappers`; CR 608.2c): where several sentences state one each
  and none asks about another, the first no more gates the rest (Beza, the Bounding Spring:
  2.10 life and .52 cards at their own "if", .64 and .16 at the lands' before; Tellah, Great
  Sage: the damage at eight mana spent, not four). An "if you do", an "otherwise" and a
  condition on the whole trigger (CR 603.4) gate as they did. 133 lines of the pool state
  several, 40 of them in sentences apart, 3 cards move.
- **ON A BOARD OF SEVERAL OPPONENTS EACH OF THEM BRINGS THEIR EVENT** (`how_often.sides`):
  "whenever an opponent casts a spell", "whenever a creature an opponent controls dies" and
  an opponent's half of "whenever a creature dies" come from each (`Board.opponents`), as a
  symmetric effect was read already; "once each turn" is once on each of their turns. What
  they aim or send at you they share among the players: one player's rate still. Limited
  and Brawl do not move; on Commander Sheoldred, the Apocalypse's 2 life a draw reads 12.9
  for 4.3, Morbid Opportunist 2.8 cards for 1.4. A card that gives itself up goes off once whoever
  brings it (Standstill 2.32 cards, never over its three: `how_often.first`).
- **THE REST OF AN ARM A FILE COUNTS** (`gates.arm_reached`), in taps: "if it's tapped, put a
  stun counter on it. Otherwise, tap it" (Shackle Slinger) taps at .58 of its uses. No
  generic event of the pool sits in such an arm.
- NOT DONE: a permanent whose own text ends its stay (vanishing, CR 702.63a: Dreamtide
  Whale) still reads its other lines over the ordinary stay.
- **FAULTS THE RED TESTS SHOWED**, each worked by hand from the card's text: the share of
  attacks taken twice of a survival line's event (Cynical Loner .34, now .81); a survival
  line going off on the turn its creature came, when it cannot have attacked (CR 302.6; ten
  cards; House Cartographer 1.11 cards, now .77, the log .83 firings;
  `deaths._asks_that_it_attacked`); the land on top read twice (Traveling Botanist .19, now
  .44); the turn it came left out twice of "your second card each turn" in the generic
  events (Jaded Analyst); the two arms of a graveyard count at two shares (Accumulate Wisdom
  1.77, now 1.23); a haste "as long as it is equipped" at the Equipment held, with no mana
  for its equip cost (CR 702.6a; Fireblade Charger: unread, with its word).
- The other pins that turned red with the two readers were right and are re-pinned beside
  their hand figures (an artifact held, two attackers, a second draw or spell after the card
  came, seven cards buried, a creature that did not attack).
