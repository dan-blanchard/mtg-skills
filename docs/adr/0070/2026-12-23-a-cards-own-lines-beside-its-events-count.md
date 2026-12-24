# A card's own lines beside its event's count (2026-12-23)

One reader answers how often a trigger's event comes (`links/how_often.py`). Two other
answers stood beside it; both are now its own.

- **Fed by its own card.** A line that waits for you to sacrifice something goes off at the
  average deck's rate PLUS as often as the same card brings it: its own outlet's uses and
  the tokens it makes that sacrifice themselves (`fed.on`, `Event.beside`, a turn out).
  Every family's number asks `fed.on`. A card with no outlet of its own (Bloodbriar,
  Pirate Peddlers) reads the average deck's count alone.
- **A spell aimed at a creature.** Heroic, valiant and repartee are rows of the reader
  (`aimed.EVENTS`), so the turn a creature arrives counts only the opponent's turn after it.
  Phase drops the controller from "becomes the target of a spell you control"; the tree
  names it again (`misparsed_shapes`, with its canary).
- **Any player's event is both sides'.** "Whenever a player loses life", "a player casts
  their second spell", "an opponent draws": the average player's count, an opponent's with
  the turns' two halves swapped (`of_players`, `whose_event`; ruling G724.2). They read
  your side alone before. Where all the trigger does falls on the player whose event it
  was ("that player loses 1 life", "its controller"), each side has its own player's
  events alone (Oppression, Tainted Aether, Poisonbelly Ogre).
- **Its own discards, scries, Ring temptations and draws** bring its events as well
  (`fed.does_it`), as often as the line that holds them comes and under that line's own
  "if" (Sméagol, Zurzoth, Inti); from the hand (cycling) they bring nothing: the card is
  not out.
- **"Dies" is a share of what leaves** (`how_often.DYING`): the creatures of yours that die
  over those that leave, turn by turn, on the row that counts every leaving.
- **A creature's fights** answer "whenever this creature is dealt damage" (.205 a round;
  LOW: a spell's damage). It read the one stated .5 (Red Hulk, Ripjaw Raptor).
- **"Becomes tapped"** of a land is its being tapped for mana: the mana spent over the
  lands there are (City of Brass), never the attack rate.
- **A legendary permanent** has a row of its own; "a legendary creature enters" read
  every creature (Tinybones Joins Up 1.22 to .38 life). "This or another non-Human enters"
  keeps its narrowing (Sage of the Falls).
- **A card that brings a face-down permanent, or puts counters on another creature**, feeds
  its own trigger on them (Threats Around Every Corner, Earth Kingdom General); not where
  the card chose the one line or the other as it entered.
- **"This or another creature or artifact enters"** counts the card's own entering whatever
  number of kinds the "or" names (Haliya).
- **A warped permanent** sees the events of its own turn and none of the opponent's
  (CR 702.185a; HIGH: its own cast takes mana from the turn).
- **"If a Pirate and a Vehicle attacked"** reads the one condition value: only attackers of
  any kind are counted.
- **A legendary spell cast** is counted as a legendary permanent entering, as a cut on
  legendary spells already was.
- **A spell of two counted kinds** is cast no oftener than the rarest of them
  (`cost_impact.least_kind`): "a noncreature spell with mana value 3 or greater"
  (Jin-Gitaxias .76 to .37 cards); a mana value above the file's last band reads that band.
- **A sacrifice also leaves the battlefield** (CR 701.21a): a card's own outlet feeds its
  "dies" and "leaves" triggers too (Oni-Cult Anvil).
- **A spell of one subtype** ("a Lesson spell") is counted by its kind, no more as any spell;
  "a noncreature or Dragon spell" adds the two arms.
- **Plan value divides by the strength's own firings** (`plan_value._came`), so a firing is
  worth what the card says; what a card brings itself is in its strength, not in its plan.
- **Once.** A trigger that gives its own card up (`Event.single`) goes off at its event's first coming (`first`),
  not once a cast.
- **The first and the Nth spell of a turn** read the counted turns with that many
  (`turn_events`), an opponent's mirrored.
- **Two steps of the ladder** (row `R2E.G717.h4`, stated): a token of one kind given up,
  and a creature aimed at by an opponent, each "seldom", .1 a turn.

## Before anything reads these numbers

- The noncreature file counts to the THIRD spell of a turn; a fourth reads the third's
  share, which is high (The Fantasticar).
- A token a card makes and also gives to its own outlet may be counted twice (high).
- An outlet behind a level reads the level gate's stated share (Scavenger's Talent, high).
- The token count still reads a second spell or draw over the arrival turn too
  (`token_counts.second_in_a_turn`): Emrakul's Messenger .386, by hand .296 (high).
- An opponent's side is ONE opponent's on Commander (low), and a card with vanishing is
  read as if it stayed (Dreamtide Whale .84, high).
- A spell of two counted kinds takes the one share .7 for the second (Prompto Argentum,
  Jin-Gitaxias: high by a third).
- "Modified creature" stands at three shares: .2 in the made bodies, .7 in the tokens and
  the counters (Akki Ember-Keeper, high twice).
- A card's own refill is a delay at the mean rate (ruling G85): what asks for three spells
  in one stay reads far too low (Serum-Core Chimera).
- The turn a card's other face comes up counts no event of its own (The Legend of
  Yangchen's back, low by half).
- A trigger that waits in a graveyard is counted over the turns the card would be on the
  battlefield (Kozilek's Return): nobody counts the turns it lies there.
- Three deaths "this turn" as the card itself dies read any turn's chance of three
  (Inga Rune-Eyes, low).

## The pins, worked by kind

131 tests stood red at the join. Kinds worked by hand from the counted files, a card each:

- Right, the old pin at .5 a turn was wrong: instants and sorceries cast (Archmage of
  Runes .88 to .40 cards), noncreature and artifact spells, a kind of creature entering,
  artifacts and enchantments in their own sets (Ingenious Smith .31 to .95 points), a card
  discarded, "enters or attacks" (Yuma .58 to .84), four mana spent, the first spell of a
  turn, any creature dying or entering, and the ladder's steps (counters, a crime, a scry).
- Faults of the readers, mended: "five or more mana was spent" was asked twice (Elemental
  Mascot .008 to .047); "this creature or another with power 4 or greater" lost what the
  other arm asks (Warbeast of Gorgoroth 6.9 to 5.7); Humans read as a share of every
  creature though they are counted (Torgal 2.0 to 1.0); creature cards put into a
  graveyard from anywhere read as seldom (Robot Domination's Robots .01 to .28); a return
  from the graveyard counted once whenever the card had gone, whatever its event (Blood
  Speaker .42 to .05).
- The 44 pins of kinds nobody had worked, and those moved above, were worked blind on
  2026-12-23 (the slice's `hand2.tsv`): the figure from the card and the counted files
  first, the code's after.

**The cast trigger's two measured rates leave the draw number** (ruling G731): they were
measured on the decks that hold the card. The cost changes and the
refills read the one reader too.
