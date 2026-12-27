# What a sheet never said, or said of one arm alone

Readers of the most played cards named lines whose figure left something out without a word, or read one arm of an "or" as the
whole. Eight shapes; each is mended where its kind is read, for every card that has it. Figures are limited's, a copy seen.

**What is given up is no longer there** (`token_counts.given_beside`). A Food is eaten or given up, never both: the uses a card's
own lines are logged to spend of a token come off the uses its life is read at, the halves of one card together. Sweettooth Witch
.90 life for 1.72, Hollow Scavenger .71 for 1.55, Samwise Gamgee nothing for 1.76 (an answer, `life_impact.GIVEN_BESIDE`).

**A hand given up by choice is the hand its players held** (`own_counts.hand_given`, counted a use, on the casts of a spell half
too). Fugitive Codebreaker .55 cards for .41, Stoke Genius .63 for .54, Narset, Jeskai Waymaster .58 for none. Battlewing Mystic
stays at .35, its count beside our reading.

**As many as discarded** (`DrawLink.discards_as_many`). "Draw X, then discard X" takes X back; "discard any number, then draw that
many plus one" exchanges the cards its log shows. Horrid Shadowspinner .30 for none, Spymaster's Vault .15 for none, Colossus of
the Blood Age .35 for .28. A counter that comes "when you do" comes as often as the discard (Inti, Seneschal of the Sun .93 for .65).

**A spell sent back from the stack** (CR 112.1) is the other arm of a target that names a spell or a permanent, or the whole of one
that names spells: one cast's delay, the learned kind "a spell returned", marked as the target's second option beside the
permanent's figure (`choices.on_the_stack`), a spell exiled that its owner may cast again among them (airbend, CR 701.65a). Sink into
Stupor, Aang, Swift Savior, Venser, Shaper Savant. A spell put into a library (Sudden Setback) is gone for the game and is counted with
the counters. Only the spell's arm carries the mark: the permanent's figure is what it was.

**A Role's other text.** The Sorcerer's scry (CR 111.10n) is read at the attacks of the creature it is on, once a Role
(`boost_impact.role_fires`). Unassuming Sage .10 cards, Living Lectern .51 for .43. HIGH where one creature is given a second (CR 303.7a).

**An effect hidden behind another's figure.** A keyword with rents of its own beside a save is read as it is alone (Lotusguard
Disciple's lifelink .12 points); of a choice among keywords the best counts (Ezrim, Agency Chief .07). "Choose up to X" waits for one
of what X counts (`gates.of_its_modes`: Bumi, King of Three Trials' earthbend 4.85 points for 7.43) and says that one use may take
more. Mockingbird is the better of itself and what its X copies (8.26 points for 6.60). An emblem of "no maximum hand size" beside
another effect and a creature turned face up have no number: their words stand.

**A kind or a condition nobody asked.** A mode that gives a Horse of yours away asks a Horse (Bill Ferny, Bree Swindler .19 mana for
.40); a save on an attack "while saddled" comes on the counted share of a Mount's attacks (Unswerving Sloth .37 points for .61); Cid,
Timeless Artificer's boost says it holds the first of two counts.

**Options of one choice are marked on every row** (decisions 122 and 125): Orcish Medicine's save, the learned lines of a permanent
that enters choosing (`LearnedLine.option`). A creature taken from an opponent and then given up is a removal of theirs (In Thrall to the
Pit .12), and stays the outlet it was (`DeathLink.lent`, CR 701.21a). A creature of yours that died "attacking" died on your own turn, a third of a round's deaths (Garna, Bloodfist of Keld .26
cards for .52, .49 damage for .23). A crafted thing's own lines come as often as its craft is counted (Clay-Fired Bricks .94 Gnomes for .32).

## BEFORE ANYTHING READS THIS NUMBER

- The counts of hands given up and cards exchanged (`own_counts.json`: `cards`, `exchanged`, `hand_given`) were made and read by one
  hand. Someone else derives them again (`impact/known-top-a/hands.py`, `eaten.py`).
- The spell's arm is read as often as the spell is cast. Counted, a permanent of theirs stayed on .16 to .27 of the casts: the two
  arms are a choice, never a sum.
- A craft's count is of the decks that play the card. A line that asks for what else its player has is otherwise held below its count
  (G775); a craft follows the crafted creatures, whose own returns stand (G758).
- Bumi is read as one mode where there are two or three Lessons: LOW. Garna's third is every creature that left on your turn: HIGH.
