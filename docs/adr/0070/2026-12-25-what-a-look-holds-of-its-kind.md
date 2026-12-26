# What a look, a permission or a return holds of its kind

**2026-12-25.** Shapes that cards judged by hand showed: a line that reaches cards of ONE kind was read as if it reached any card,
or its cards were counted twice or not at all. No new rate of ours: each reads what a deck of the card's own sets holds of the
kind (`card_kinds.in_its_sets`), which other lines read already.

**1. A standing permission for one kind of card** (`draw_impact._of_the_top`, `DrawLink.takes`). "You may cast artifact spells
from the top of your library" read the stated half a card a turn of a permission for ANY card. It reads that rate times what a
deck holds of the cards it admits over what it holds of spells, 1 at most. The rate is one of spells: a permission for lands alone
is .425 / .575 of it, and one for any card does not move. A kind by a keyword is the creatures that have it; one nobody counts
(flash) is left out, which reads low. A kind half read ("creature spells of the chosen type") is what is read of it times the
condition value, never above all creature spells: Realmwalker 1.14 to .48, where Vizier of the Menagerie, dearer and for any of
them, has .58. Assemble the Players 1.56 to .53 cards, Hakoda, Selfless Commander .97 to .30, Johann,
Apprentice Sorcerer .97 to .27, Mm'menon, the Right Hand .82 to .25, Errant and Giada 1.14 to .10, Ka-Zar of the Savage Land .82
to .61. A permission for a kind of card that the card's own ability exiles out of a graveyard (Intrepid Paleontologist) reads the
cards of the kind that come to your graveyard on each turn it is out: .62 to .09. The {2} of that exile is on no figure (high: a
card waits in the graveyard, and in exile, for the mana).

**2. A look that takes every card of its kind** (`draw_impact.link_cards`, `arrivals_impact._of_a_look`, `draws._dig_link`,
`_of_a_dig`, `_move_link`). "Put any number of permanent cards from among them onto the battlefield", "put all creature cards
revealed this way into your hand" and "put all Elf cards from among them into your hand" after a mill read one card a use. They
read the N cards looked at times the kind's share of a deck of the card's sets, and a look with a limit no more than the limit:
Genesis Ultimatum .41 to .86 creatures put and 0 to .40 cards to the hand, Garruk, Caller of Beasts 1.31 to 2.26 cards, Earth's
Mightiest Heroes .62 to 1.16 creatures, Collected Company .70 to .83; fewer where the kind is rare, Cantankerous Keepers .60 to
.08 (an Elf is .036 of a deck of its own set: `card_kinds.of_spells` reads a set's rows of the single subtypes where the set has
none for the line's own words). The LANDS that "permanent cards" puts beside them (Genesis Ultimatum: 2.1 a cast) are on no
figure, which its mark says. A put of one card from a look asks that one of the kind is there (Aang, at the Crossroads .71 to
.57). A look bounded by the cards' mana values together ("total mana value 4 or less": Ao, the Dawn Sky) takes one (low). A look
made each time a condition nobody prices is met keeps one card a use (Arthur, Marigold Knight: a little high). A bound by the lands
you control on an ability that asks for mana is that much mana (Loot, Exuberant Explorer: "mana value less than or equal to the
number of lands you control" for six, .97 of the creature cards: .093 to .085); any other bound nobody counts is the condition
value. Two readings of one look are one: of the "up to two creature and/or land cards" of Zimone's Experiment one is the land that
goes onto the battlefield, so one creature card goes to the hand: 1.79 to .90.

**3. The cards a look leaves** (`DrawLink.left_beside`, `draw_impact._others_that_fit`). The cards looked at less those taken are
the cards left, a quarter of a card each, and for a look that names a kind only the further cards of the kind (G721). A card taken
off the top is not left as well, and one put into your graveyard is the mill family's. Consult the Star Charts 1.02 to 1.71,
Pillage the Bog .74 to 2.45 (nine cards looked past, a quarter each by G721 (2): HIGH, as for every look past more than five),
Stargaze 1.92 to 2.40, Vivien's Grizzly .155 to .133, Cabaretti Ascendancy 1.20 to 1.02, Kellan,
Daring Traveler // Journey On .58 to .50. A number X is read at the stated three.

**4. A return of a narrower kind** (`draw_impact._narrow_return`, `_narrowed_find`). "Return target creature card with mana value
3 or less" asked for any creature card. The chance one is there is raised to the kind's part of the graveyard's creature cards,
that part read off a deck of the card's sets; but a bound on the mana value of the creature cards reads those that LIE there
(`_of_the_small`: `graveyard_supply.json`, `share_le` over `share`, by turn), for small creatures die first: at 3 or less .84, .79
and .75 of them on turns 5, 6 and 7 where a deck plays .65 to .71. A creature card "with no abilities" is the ladder's `seldom`
(4.4% of the creature copies in DFT's decks), any other term nobody counts ("historic", "that has an Adventure") the condition
value .7, as a search with one (row R2D.G4), which reads high for a rare one. Midnight Scavengers .65 to .61 (.62 in the logs),
Wayspeaker Bodyguard .70 to .50 (.56), Shepherd of the Clouds .56 to .53 (.67), Savior of the Small .34 to .30 (.46), Ashcoat of the
Shadow Swarm .41 to .04, Rise from the Wreck 1.54 to .93, Shreds of Sanity .86 to .64. A second kind beside the first ("artifact or
creature card") still reads the creature cards alone (low). When a line's own logged uses are read in place of these, this part is
to be lifted with its condition: a logged use had its target already (CR 603.3d).

What a card must NOT be is taken off the kind (`draws.TAKES_NOT`, `draw_impact._barred_share`): a subtype by its share of a deck,
"nonlegendary" by the legendary part of its spells. Hardly a card is left out, so the return stands near that for the whole kind:
Heliod, the Radiant Dawn 0 to .05 ("isn't a God"), Shigeki, Jukai Visionary 1.57 to 1.55, Dr. Leonard "Bones" McCoy .74, Extus,
Oriq Overlord .33, the second mode of Survivors' Bond .60 ("non-Human").

**5. The chance a line's own condition has.** A search that repeats once "if an opponent still controls more lands" is no
condition on the first search (`gates._stated`, `mana.ManaLink.again`): Claim Jumper reads the counted turns you are behind on
lands, .19, and the second search at `sometimes`, .25 for .13. What a spell does beside its own counter comes with a spell to
counter (`draw_impact._as_it_counters`): as often as the counter number has it stop one, so Refute draws .13 for .18 and Confirm
Suspicions .98 for 1.34. A counter narrowed by what that spell targets itself ("that targets you or a permanent you control") reads
the ladder's `even`: the counter number holds a part of such spells alone, and the card is drawn where the spell cannot be
countered. Hindering Light and Keep Safe .74 to .37 (.394 casts a copy in the logs, each with its target: CR 601.2c). HIGH for
Teferi's Response, which waits for a spell or ability aimed at a LAND. Where a card's own logged casts are read, each of them had
its spell and neither share is taken off (`counter_impact.each_had_its_spell`): Hindering Light .37 by its count, Refute .15 for
.13, Confirm Suspicions 1.06 for .98, the Treasures An Offer You Can't Refuse hands out .58 for .49.
Left out: a counter "unless its controller pays", for what stands beside it
comes when they pay as well; a counter no number sizes (Remand's, a delay), whose draw stays as it was; and another line or mode
of the spell. "If that card is a Hero card", asked of the card a line shows off the top, is a deck's share of the kind
(`gates.of_the_top`) and not a share of the creatures aimed at: Daredevil, Man Without Fear .07 to .22 points.

**6. An arrival is of the kind the object is as it stands there.** A put of a Saga is a creature's where most Sagas in the decks
of the sets that play its card are creatures as well (`arrivals_impact.as_it_stands`: Rydia, Summoner of Mist, not Tom Bombadil);
a creature that comes back as a land is none (`enters`, the profile's noncreature body: Yedora, Grave Gardener); a copy of "target
artifact token you control" on a card that makes an artifact creature token is that body, read once
(`bodies.copies_what_it_makes`: Oltec Matterweaver); a creature that begins the game in play is learned as that, not as a card
that is no creature (`learned_lines.json`, "begins in play": Quicksilver, Brash Blur).

**BEFORE ANYTHING READS THESE:** each kind's share is that of an average limited deck of the sets that play the card, so a deck
built round the kind finds more (LOW: Elves, Goblins, Equipment; how much more is the fit's to say), and off limited it is
carried, not counted. The condition value .7 for a term nobody counts and the ladder's `sometimes` for Claim Jumper's second
search are stated. The draw beside a counter is no better than the counter's own figure, which reads low for a counter of one
narrow kind of spell.
