# Removals that end, and returns that need a card

Seven readings a review found wrong and left for one scored slice, each by the tree's typed shape.

- **A removal that ends by itself** (`deaths.CHAPTERS`, `impact._away_share`): what a Saga exiles and a later chapter returns counts for the own turns it is away over the turns the creature would have stayed (`Board.survives_creature`), by use turn. An exile that lasts until its card leaves (Banisher Priest) counts as one removal, as before.
- **A sweep of nonland permanents is timed as a sweep of creatures** (`impact._sweeps_creatures`); a sweep that takes lands too is not. On Brawl and Commander its artifacts and enchantments read the board's own count; planeswalkers and battles keep their word.
- **A card that turns over by a counted turning is read a face at a time by `impact.impact`** (`faces.reads`), as every family's figure is.
- **A return from your graveyard to your hand asks that the card is there** (`DrawLink.found`). One made as the card is cast (a spell's, or its own enters) that takes one creature card reads .926, one instant or sorcery card .965: the share of such casts whose graveyard held one (G605, `data/returns_at_the_cast.json`, counted on limited, carried on Brawl and Commander). HIGH by 11 to 13%: such cards are cast less often than a plain card. Every other return (two cards, X cards, all of them, a permanent, any card, a land, an ability used later, a repeating one) reads the share the graveyard held at the end of the turn before, Poisson's over `graveyard_counts.json`'s means.

### BEFORE ANYTHING READS THIS NUMBER

1. HIGH: the returned creature's enters ability, and that it returns untapped and free, are not charged; an exile until its card leaves is one whole removal though the card may leave. The artifact The Measure of a Man exiles is counted for good.
2. HIGH by 1 to 14%: a return whose own ability mills first (Grapple with the Past) is read as always there, as before this slice (it reads no graveyard count). A Saga that leaves before its last chapter never returns the creature.
3. HIGH: a bound on mana value, a subtype beside the card type, an instant alone; a kind the file does not count (an artifact card) is still read as always there.
4. Nothing: a back that is no creature, craft, a modal card: as before.
5. Brawl and Commander read limited's share at the cast, CARRIED: HIGH by 6 to 17% where their casts come earlier.
6. HIGH: a repeating return (nothing takes the returned card out: five upkeeps read 4.27 creature cards of the 2.96 there); modal and conditional returns, by 13 to 17%; a rebound's second cast.
7. A targeted spell's share at its cast is 1; what it loses is the wait, unread.
8. A sweep of noncreature nonland permanents (Filter Out, Blot Out the Sky) is read on Brawl and Commander by the quick-pass row Q5.5, off the board's own count; its creature number is 0.
9. A return's found share scales the cards gained, never a discard the same line makes AFTER the return (Macabre Waltz .705 / .552, Shreds of Sanity .855 / .667): that discard is made whatever was there. A discard paid as a COST, or made first as the return's price ("discard a card. If you do"), is given up only where the return has its card (targets are chosen before costs are paid: CR 601.2c, 601.2h, 602.2b): the whole use takes the found share, as before this slice (Tortured Existence, Undertaker, Toph, Hardheaded Teacher, Awaken the Honored Dead, Nostalgic Dreams, Restless Dreams: unmoved).

The census over the played pool, base `61b7e8c76` against the built tree (limited / Brawl / Commander):
card draw 160 / 160 / 160 cards; removal 34 / 37 / 37; second cast 6 / 6 / 6; locks 1 / 1 / 1 (Imprisoned
in the Moon, now the removal number's). The census reads two-faced cards a face at a time already, so reading 3's
third bullet shows in `impact.impact` alone: 20 of 561 two-faced cards of the pool move on limited or Brawl (18
down, Voldaren Pariah .997 to .165; The Legend of Yangchen .611 to .868 and Ill-Tempered Loner up, the back face's
own removal now added to the front's on the turns it is up: .611 front and .258 back).

**A walker's ultimate in a timed sweep.** A walker's sweeping ultimate comes on the turn, and as often, as the walkers' slice reads it (`use_turns`: the turns of plus, the walker still out, the counted share that uses it). A sweep of nonland permanents now reads the opponents' board of that turn times the timing of a sweep (`Board.timed_sweep`), as Chandra, Bold Pyromancer's did: Elspeth Tirel .133 to .242 (Brawl .067 to .111, Commander .338 to .591), the only walker that moves. HIGH by that timing (1.233), which was measured on sweeps held in hand: .196 on limited without it.

Added by the finishing build (each known answer met on limited and Brawl by the code):
a creature handed back as the exiler leaves is an exile until it leaves (Fear of
Abduction; the figure stays .543). An Aura that sets its creature's card types to others
removes it (route `retype`, CR 205.1a), and what the holder sacrifices is no creature
(Imprisoned in the Moon .737 / .615). An "instead" that asks for a counter on the target
is read at the board's count of that kind (Bring Low .626 / .435); a condition on colour
still reads the one condition value. "That much damage" of the energy a spell gives is that
much to its target (`misparsed_shapes`; Galvanic Discharge .650 / .531).
