# What the second slots of our own count as

Five more facts phase's types have no place for stand in slots of our own (`oracle.slots`; the page
`docs/plans/phase-upstream-issues/our-own-slots.md`), and two stand in phase's own form. What the numbers make of each, all our own
decisions:

**A double-faced card** (`card_kinds.double_faced`): its share of a set's nonland cards is counted, set by set, from the decks the
other shares of `data/kinds_by_set.json` come from; a set nobody counted takes the plain mean of the sets. Overgrown Pest finds a
land or such a card .97 of the times it enters.

**A look at a face-down creature** (`ability_classes.LOOK_AT_FACE_DOWN`): information alone (N18), as a look at the top card is.

**The unlocked doors** (`how_many.DOORS`): one, a floor, for the count is asked as one of them is unlocked (CR 709.5c). Misty
Salon's Spirit is 1/1 at least.

**What a player did this turn**: a count of what no file holds and a turn may hold none of (an Attraction visited: Black Hole's
other targets, Squirrel Squatters' tokens) has no size and says so (`how_many.NOBODY_COUNTS`). Storybook Ride counts the visit that
sets it off ("including this one"), so one card, a floor. "Each player who tapped a land for mana this turn" is the player whose turn
it is, STATED (LOW: a land may be tapped on another's turn): Desolation takes one land of each player's a round. Its damage, to "each
player who sacrificed a Plains this way", phase reads as every player's, so it has no number and a word
(`opened.WHICH_OF_THEM`). A discard "unless" a permanent entered face down or was turned face up is a loss under the one condition
value: Oblivious Bookworm draws 1.25 / 1.17 / 1.08 (limited, brawl, commander), as before the move to v0.148.0.

**Since your last turn** (`reads.since_your_last_turn`): no reader of a count of this turn answers a count since your last one.
Marchesa, Resolute Monarch's "if you haven't been dealt combat damage since your last turn" is a condition over more turns than
any figure of a condition is of, so her card and her 1 life have no number, with the word for it (`gates.SINCE_YOUR_LAST`).

**A card for each color pair** (`draws.ONE_OF_EACH`) needs no slot: Niv-Mizzet Reborn's ten choices from the cards it shows, one a pair
(CR 105.5), are phase's `ChooseFromZone`, and what was chosen and the rest its `ChangeZoneAll`. How many pairs a deck's ten cards hold
is the deck's: UNSIZED on every board, with its word.

**How many color pairs** needs no slot either. Permanents of exactly two colors that differ in their colors differ in their pair, so
it is phase's `ObjectCountDistinct` of their colors.

**An amount that can be none is never read as one** (`links.least`). "One, the least the text can mean" stands for an amount no file
holds only where its least IS one: "that much" of the event that sets the ability off or of what the instruction just before did a
printed number of, a count the card itself or a token just made is one of, "one plus ...", a speed, an intensity, a creature's
toughness, counters it entered with, the card set aside as this one came ("return the exiled card"), what is left of a printed
number shown ("the other"). Any other has no number and a word: the life (`life_impact.UNREAD_AMOUNT`, `ITS_OWN`), the cards
(`draw_impact.MAY_BE_NONE`, and `GIVES_UP_SOME` for a counted discard beside them) and the damage of a source that repeats
(`families.SIZE_UNREAD`). So Niv-Mizzet, Guildpact's damage, draw and life, whose color pairs may be none, and Concert Kaboomist's,
the noncreature spells since your last turn began, read nothing; so do Golden Ratio's and Syphon Mind's draws, which stood at one.
What such an amount is paid for with is given up all the same: a price as often as the ability is used, though nobody knows how much
it buys (`paid.bought`: Necrodominance's life), a hand for the cards that come in its place (`draw_impact.link_draws`: Memory Jar).
Whether an opponent who may do something does is a condition, not an amount (Tempt with Bunnies), and how many copies of its own a
deck holds is counted (Gathering Throng). What stands beside such an amount in one ability has no figure of its own either, for the
registry reads the other effects only beside one that is counted (`families.effect_event_links`: Lost Legacy's search, Coveted
Falcon's gift); so it was for every amount without a size. What the rule cannot tell reads as none: too low, never too high. A kill
made ONCE by damage of a counted size is read as one of any size still (G691, G727).
