# A card that lets you take more than one mode (2026-12-25)

The options of ONE choice are compared, each at its full number, and the best one counts (the owner's
decisions 122 and 125). Where a card lets one use take more than one of them for its one price, as many
count as it lets you take (decision 263). `links/taken_together.py` is the one place that says how many
and adds them; `choices.Option` carries what the card prints.

**How many, by what the card says.**

- **"Choose one or both", "choose two", "one or more"** (CR 700.2d): the best modes first, that many, each
  at the figure it has alone, which already holds the chance that it has something to do. Decoy Ploy .22 to
  .41 cards, Scour for Scrap .70 to .79. "Up to two" of four stays two: Call Damage Control .69 to .81,
  not the .93 of all four.
- **More under a condition** ("if you control a Wizard as you cast this spell, you may choose two instead"):
  the further modes on the counted share of the uses that meet it (`gates.share_asked`; on limited a Wizard
  .16, delirium .36, descended .30, eight cards in an opponent's graveyard .11). A condition nobody counts,
  a commander you control, adds none: LOW (the twenty Wills).
- **"Up to five {P} worth of modes"** (CR 700.2i) **and "you may choose the same mode more than once"**: the
  best purchase. A link of such a mode holds what the whole budget buys of it (`choices.as_often`), so its
  line says so too. Season of the Burrow .67 to 3.37 tokens, Season of Weaving .63 to 3.13 cards.
- **"Choose one that hasn't been chosen"**: each mode once in a game, over the uses the ability is seen to
  have. A counter so placed is one counter and no growth: Gollum, Riddle Master 1.93 to .69 counters.

**Never more than there is to take.** Two modes that aim at one kind of creature are read as two
instructions of one spell are ("what one ability does at once is added"): the second needs a second
creature. Added to that reading: two sweeps with no creature in both are two groups (every legendary
creature and every other one: Invasion of Fiora .80 to .89), there is one spell on the stack to copy or
answer (Choreographed Sparks stays at .55), and an artifact creature is taken once by "exile all artifacts"
and "exile all creatures" together (Farewell). A modal sweep reads on the .747 of the casts of a "choose one"
that take it (`Board.modal_sweep_share`); one that is taken beside the other modes is given up for nothing,
so it reads whole (Avengers Disassembled 1.05 to 1.41 creatures). "Choose two" of four with a sweep among
them reads as if the sweep were always one of the two (Austere Command, Gix's Command, Incendiary Command,
Ashling's Command; none of limited's): HIGH by up to a third, for nobody counted how often it is.

**A modal pump at its full number.** The boost family alone divided a one-turn pump by the number of its
spell's modes. It no longer does. The modes of a trick are compared as wholes, each with its kills, its
creatures kept, its damage and its life, in one unit since "what one use gives to one creature is read together"
(here the creatures decided first, then the life points). What each pump gives is read by its power, its toughness and its
keyword ("a pump keeps by its toughness and deals by its power"). Epic Fight .05 to .09 creatures killed,
.33 to .66 damage;
Akroma's Will reads flying and double strike, and its lifelink, the other mode, on that option alone.

**A choice inside one instruction of a spell** ("gains your choice of double strike or lifelink": Practiced
Offense, Orcish Medicine) is a choice like any other: its keywords are options, no longer read side by side.
An ability's own ("{2}: ... gains your choice of ...") read its best keyword already (`BoostLink.picked`).

**A second keyword under a condition** in a later line of the same spell adds what it adds (Violent Urge's
double strike with delirium: .44 life points beside the first strike's .13), at the condition's counted
chance.

**What it is not.** Modes with a cost each, or a cost for each mode more (spree, escalate, tiered, entwine),
are ways to cast the card and read there (`ways.card_casts`); a turn takes one loyalty ability (CR 606.3); a
choice another player makes takes none.

**The page and the readout say it.** `value_readout.OptionReadout.taken` and the readers' page: "taken
together: 2 in one use", "... on 0.16 of the uses", "at most 5 times in one use", "one after another, each
once".

**What moved.** 49 of the 7,226 cards of limited's pool, .143 of its nonland play, and the same 49 on Brawl.
33 are pumps and keywords of a modal spell now at their full number (Widow's Bite .057 creatures killed to
.113); Violent Urge gains its double strike under delirium (.44 damage); the others take more than one mode:
removal (Avengers Disassembled 1.05 to 1.41), cards (Call Damage Control .69 to .81, Decoy Ploy .22 to .41,
Scour for Scrap .70 to .79), and the Seasons' and Confluences' purchases. Two fell: Gollum, Riddle Master
(4.95 to 2.98 points, each mode once a game) and Practiced Offense, whose lifelink is no longer added to its
double strike.

## Before anything reads these numbers

- Each family stands at its own best modes: a Season's cards and its tokens are both shown at five {P}, and no
  use has both. What a card is worth over modes that do different things needs one unit for them, as for every
  other choice (decisions 125 to 128).
- A mode whose own amount is counted, one that gives a keyword, and one that makes a creature of a land you
  have (Cosmium Confluence: nobody counted the second Cave) are read once however often they are bought: LOW.
- Moment of Reckoning lets you choose up to four modes; phase's `max_choices` holds two, so two are read: LOW.
