# What a sheet never said, or said of one arm alone

Readers of the most played cards named lines whose figure left something out without a word, or read one arm of an "or" as the
whole. Eight shapes; each is mended where its kind is read, for every card that has it. Figures are limited's, a copy seen.

**A Food is eaten or given up, never both** (`token_counts.used_share`; `food_eaten`, method note `foods-eaten-in-limited.md`). Of
1.86 million Foods made in ten sets .42 were eaten, .25 (Outlaws of Thunder Junction) to .70 a set; in the decks that hold a card whose line gives
Foods up .31. A card's Foods gain life at the share of its own sets, that second one where a line of its own (or of its other half) gives
Foods up. Any other card reads the AVERAGE deck's (decision 259): the share in the decks that hold a card naming Foods to give up (forage
among them) and in those that hold none, each by its share of the set's decks, not of its Foods (Wilds of Eldraine .33, Bloomburrow .46, The
Lord of the Rings .52; `impact/mend-known-top/by_kind.py`). Nothing is taken off beside it: the count was made among those uses. Read as cracked as often as a Clue (.70), Sweettooth Witch
had 1.72 life, now .63; Hollow Scavenger 1.55, .57; Samwise Gamgee 1.76, .95; The Goose Mother 1.52, 1.11; Restless Cottage .99, .47. A
Treasure or Clue that another line of its card gives up keeps the share of every deck and says HIGH (`errs.GIVEN_BESIDE`), for a
Treasure's mana is in no log (CR 605.3b).

**A hand given up by choice is the hand its players held** (`own_counts.hand_given`, counted a use, on the casts of a spell half
too). Fugitive Codebreaker .55 cards for .41, Stoke Genius .63 for .54, Narset, Jeskai Waymaster .58 for none. Battlewing Mystic
stays at .35, its count beside our reading.

**As many as discarded** (`DrawLink.discards_as_many`). "Draw X, then discard X" takes X back; "discard any number, then draw that
many plus one" exchanges the cards its log shows (or puts on the bottom, half of the hand where nobody counted: Brass's Tunnel-Grinder
1.16 for .79). Horrid Shadowspinner .30 for none, Spymaster's Vault .24 for none, Colossus of the Blood Age .35 for .28. Where the count
is all that a logged, paid use gives, it is the count of the turns that have one: nobody pays for none (`how_many.one_use`). A counter that comes "when you do" comes as often as the discard (Inti, Seneschal of the Sun .93 for .65).

**A spell sent back from the stack** (CR 112.1) is the other arm of a target that names a spell or a permanent, or the whole of one
that names spells: one cast's delay, the learned kind "a spell returned", marked as the target's second option beside the
permanent's figure (`choices.on_the_stack`), a spell exiled that its owner may cast again among them (airbend, CR 701.65a). Sink into
Stupor, Aang, Swift Savior, Venser, Shaper Savant. A spell put into a library (Sudden Setback) is gone for the game and is counted with
the counters. Only the spell's arm carries the mark: the permanent's figure is what it was. Of a card with two halves it is a third
option: Sink into Stupor returns a permanent, returns a spell or is played as its land. `card_options` lists it.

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

**A removal row the order did not name**: Tiger-Tribe Hunter's sacrifice and the damage it deals are a removal row on limited (.152 to .234
creatures), right by its text.

**Two words more.** A Treasure made beside a card, a counter or an answer by a use that asks as much mana as it gives counts at every use
and says HIGH: nobody charges the mana (`errs.GROSS`, G805: Collector's Vault, Reckless Lackey, Boneyard Desecrator). What an instant or
sorcery does only if kicked with another colour says LOW (`errs.SELDOM_KICKED`, CR 702.33a; In Thrall to the Pit, Tolarian Geyser's life):
its kicker is read at the lands and colours of the turn, .25 of the casts at the mean of 22 such spells, and their own casts were kicked
.53 of the time (`impact/mend-known-top/kicked_spells.json`).

## BEFORE ANYTHING READS THIS NUMBER

- The counts of hands given up and cards exchanged (`own_counts.json`: `cards`, `exchanged`, `hand_given`) were made and read by one
  hand. Someone else derives them again (`impact/known-top-a/hands.py`, `eaten.py`).
- The Foods were counted and used by one hand: someone else counts the share again (`impact/mend-known-top/foods_eaten.py`). A set's share
  is LOW for a card that is its deck's one maker; a Food made and given up within one turn is in no list of the log. A Food that is one
  mode of a choice stands at its full number (decision 125), well over its log (Momo, Playful Pet 1.07 life, .14 logged).
- The spell's arm is read as often as the spell is cast. Counted, a permanent of theirs stayed on .16 to .27 of the casts: the two
  arms are a choice, never a sum.
- A craft's count is a copy SEEN by the decks that hold the card (.54 crafts, .58 a cast): whose count it is the sheet does not say. A line that asks for what else its player has is otherwise held below its count
  (G775); a craft follows the crafted creatures, whose own returns stand (G758).
- Bumi is read as one mode where there are two or three Lessons: LOW. So is Garna, Bloodfist of Keld: a third of the deaths are read on
  her player's own turn, and .71 of her single triggers fall there. Hercules, Prince of Power's mana line is HIGH by about .55 (four fifths
  of its uses fall on the turn he is cast) and the cost family gives .51 of it back.
