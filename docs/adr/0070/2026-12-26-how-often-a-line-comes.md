# How often a line comes (2026-12-26)

Status: accepted. Date: 2026-12-26.

Amends ADR-0070. A second read-through of limited's most-played cards named 27 lines whose figure came too often or not often
enough. Each was worked by hand first; each fault was then mended at the one place its shape is read, for every card of the shape.
The figures below are limited's, for one copy seen.

**A line that can come every turn is asked every turn.** Its supply holds it, not a word. A price of creatures or artifacts tapped is
paid again on the next turn (Sunshot Militia .51 to .66 life). One mana offered at each event is offered each time (extort, CR
702.101a: Basilica Screecher .59 to 1.52 life each way). Mana that comes on every turn is not one tap a game: Groundchuck & Dirtbag .20 to
1.89 mana that had a use, Enduring Vitality .23 to 1.91. A planeswalker's
mana is made as often as that ability was logged (Chandra, Flameshaper 1.10 to .30). A line that says when it holds stands only while its condition does
(`gates.while_it_stands`; Innkeeper's Talent's third level 3.32 to 1.60 turns).

**A card's own condition at its counted share.** Where a file counts it, the general .7 goes: a creature attacked this turn (Chart a Course
1.24 to 1.55 cards), an empty hand, a forage (CR 701.61a: three cards of the graveyard or a Food), the second land or creature of one turn
(Rumor Gatherer .59 to .37, HIGH by a third as every such count).

**Where the card's own log says how often its condition was met, that share goes before any deck's.** The logs name no such condition; four things
in them do. A second use on the same turn (Tannuk, Memorial Ensign: .24 of its landfalls, 1.53 to .53 cards; any land's second of a turn is .02 to
.03, and LOW without a count). A card more in the hand after an offer, or its "when you do" (a forage: Treetop Sentries .84 of its offers, .67 cards;
Curious Forager .77, .58). The hand of its player before the draw (Blood Scrivener empty on .13 of the turns that began with it out, .55 to .30
cards; Phial of Galadriel .19, .63, and .81 over its own copies' stay; the average deck's is on .05, and LOW). The use of what a line set up for the turn (the copy "when you next cast"
a spell: Jeong Jeong, the Deserter .66 of his uses, .24 copies). `own_counts.Use` holds each beside the line's uses.

**A logged use is not weighed again** by the chance of what it needed. Drossclaw's 1.58 logged attacks lost .7 for a condition it does not
have; a copy "when you next cast" a spell was paid with that spell in hand (Loki Laufeyson .09 to .40, .88 of the uses copied one); and X, "the number of permanents
you've sacrificed this turn", is at least 1 where the use's own price was one (Pyre-Sledge Arsonist .06 to .62).

**The card feeds its own event.** Its own death is whole beside the kind's share of the others' (Sultai Flayer .61 to 1.97 life); its own
arrival is the first of its turn (Master's Manufactory .057 to .106 Golems); a card it mills and plays leaves the graveyard (Ark of Hunger
.18 to 1.39 life). A card that puts itself back sets off "when this creature enters" again, a new object each time (CR 400.7): Haunted Dead
makes 1.24 Spirits for .80 (`own_counts._comings`: its casts and its returns).

**A line does what its words leave it.** Once a copy where it ends the state it asks for (Frantic Scapegoat 1.21 to .67). A search for the
card's own name finds the share left over ALL the looks its count holds, the found copies' too (Tempest Hawk .84 to .40, Gathering
Throng 1.09 to .67). A permission to cast later is the stated share of such a play, no cast (Hama, the Bloodbender .72 to .54, HIGH). "Whenever a
creature dies this turn" beside the card's own sweep is one for each it kills (Death Frenzy .50 to 1.39 life).

**A line handed on or set up for later goes off as often as its own event.** Backup hands on the card's own printed line, which the log
names by one ability: its count holds both, and nothing is added (Hangar Scrounger .39 to .19 cards, Scorn-Blade Berserker .86 to .77). No column
says whose the use was; the creature that went does. Where the effect asks its user's size, the count needs that size too (CR 702.165a:
Voldaren Thrillseeker's sacrifice is the other creature's on .34 of its uses, at its own power and the two counters: 2.93 a use, 1.88 to 2.12
life). "Whenever that creature deals combat damage to a player this turn" waits for the discard that names the creature and for a hit, which came
on .44 of the logged discards (Captain Howler, Sea Scourge .82 to .03 cards: the average deck's few discards, as for every line that other cards
set off; his own decks' 1.15 would make .51, and the sheet says LOW).

**What stays off by a quarter says which way** (`errs`, `own_counts.read_low`). A line that other cards set off says LOW in every family where it is
read a quarter or more below its holders' own count (Ark of Hunger: 3.38 logged, 1.47 read). A creature held back unless you control a kind of
creature is held back too often for the deck that plays it (Howlpack Wolf, HIGH). A card kept if you control a small creature (Splitskin Doll) and
mana that taps another permanent (Gene Pollinator, once a game) are LOW. A line read at its own count says no row of its kind's any more: Hangar
Scrounger is not "tapped by its attack alone".

**No line is lost from the total.** The sum by abilities kept a line as an alternative that is none: an Aura's trigger on the creature it is on, beside
the card's other removal (Sporogenic Infection .58 to .95 creatures); a way of playing the card with a logged count of its own (Magmakin Artillerist
.06 to .31 life); the casts an "instead" does not take (Exhibition Tidecaller 3.60 to 5.28 cards milled). Eighteen limited cards had one; what
turns face up stays an alternative of the cast.

What was left, card by card, and seven marks of the count file that read too low: `docs/plans/backlog.md`.

### BEFORE ANYTHING READS THESE NUMBERS

Every figure above was worked by its builder alone, and whoever reviews works a sample again; how often a card's own log shows a second use,
a forage, a small hand and a hit was counted twice, by a builder and by the review, neither having seen the other's (`docs/dev/methods/a-cards-own-counts-in-limited.md`).

On the three boards the tuner reads (`impact.BOARDS`: limited's holds the cards' own counts) no card's signals, jobs or presets change. Ten cards'
removal answers do, of 33,315 legal ones (creatures a game, before and after):

- **Off the removal row**: Keldon Megaliths on all three (limited .21 to .02, Brawl .22 to .02, Commander .36 to .07); Slaughterhouse Bouncer on limited
  (.25 to .02; it was on none elsewhere); Bloodhall Priest on Brawl alone (.30 to .04; Commander .33 to .08 was none before). Each asks for an empty
  hand: LOW in a deck that plays its own out. On limited Bloodhall Priest STAYS: its own .62 logged uses hold the condition, .45 before and after.
- **On it**: Pyre-Sledge Arsonist on limited (.01 to .27).
- **The figure alone**: Sporogenic Infection on all three (limited .58 to .95), Heart-Piercer Bow (.68 to .98), Hobgoblin Bandit Lord (.00 to .10) and
  Voldaren Thrillseeker (.38 to .33) on limited, Cackling Flames (limited .65 to .62) and Tragic Fall (.70 to .66) on all three.
