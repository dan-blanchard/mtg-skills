# A card cast without paying saves its mana

An effect that casts a card without paying its mana cost gives a card and saves its mana (CR 118.9). The card was counted;
the saved mana had no figure. It has one now, in the cost family.

**The link.** `cost_changes.CostLink` with `what` `free_cast`, on every instruction that casts without paying, by phase's
typed effect (discover, a cast from a zone that says so, a copy cast, free casts from zones), by the cascade keyword
(CR 702.85a) and by another card made plotted, not one of your own hand (CR 702.170d). It holds the largest mana value the
card may have, whether that bound is an amount nothing sizes, the zone, the card types and whose it is.

**The figure** (`cost_impact.mana_saved`, quick pass row FC.1). The mean mana value of the nonland cards limited's decks
play at or under the bound (`data/card_kinds.json`) times the cards the card's own draw link reads as cast. A card cast
free is cast at the share of such cards that is played (stated, .75); a discovered card, which may be kept in hand, at the
same share, the card itself still counted whole; a cascade's share was already in its uses. The saving that had a use is
read at `mana_use.saved_share` on the turns the draw number uses the link, a plotted card a turn later.

**A hideaway's card** is played by the permanent's other ability alone. Where that play line is counted and comes less often
than the card is set aside, its count and turns stand (Clive's Hideaway). Where its condition is not counted (Fight Rigging,
Rabble Rousing, Wiretapping, Collector's Cage) the set-aside card's own count stands, and errs high.

**A land off the top is no spell** (CR 305.9). Where the cards are taken off a library's top as they lie and may only be
cast, the draw number leaves the lands out (stated, the hand's land share). Where they may be played, a land is a card and
saves no mana.

**Brawl and Commander** read limited's mean and share, carried, and the figure says so. Their uses are their own.

**One line for the saving.** The draw family's information figure for a free cast from a graveyard (row CG.2) is gone.

**What stays a word.** A bound that is X, the damage dealt or another spell's mana value; a cast no draw link counts (a
card from your hand, a card fetched by a search and cast only if a cost was paid); the card's own cast or other face. Such
a link is not built on the line (`cost_impact.figured_links`), so whoever read the line before still does.

A price in mana stands nowhere: Hidden Courtyard pays five to save 2.52 at most, and no line charges it.

## BEFORE ANYTHING READS THESE NUMBERS

- Quick pass, HIGH: a counterspell or a trick found is not always cast.
- The mana is beside the draw family's card, not a second card. What a payment buys leaves it out (`paid.bought`).
- A free cast the number sizes takes over its line from the events family (Evercoat Ursine, Windbrisk Heights).
- The bound's mean is of the cards limited's decks play, not of the deck's own.
- The land share is off a library's top as it lies; a mixed pool (Crabomination's three cards) takes none.
