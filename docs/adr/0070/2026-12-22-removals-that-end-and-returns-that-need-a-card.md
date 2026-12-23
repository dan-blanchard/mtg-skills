# Removals that end, and returns that need a card

Seven readings a review found wrong and left for one scored slice, each by the tree's typed shape.

- **A removal that ends by itself** (`deaths.CHAPTERS`, `impact._away_share`): what a Saga exiles and a later chapter returns counts for the own turns it is away over the turns the creature would have stayed (`Board.survives_creature`), by use turn. An exile that lasts until its card leaves (Banisher Priest) counts as one removal, as before.
- **A sweep of nonland permanents is timed as a sweep of creatures** (`impact._sweeps_creatures`); a sweep that takes lands too is not. On Brawl and Commander its artifacts and enchantments read the board's own count; planeswalkers and battles keep their word.
- **A card that turns over by a counted turning is read a face at a time by `impact.impact`** (`faces.reads`), as every family's figure is.
- **A return from your graveyard to your hand asks that the card is there** (`DrawLink.grave_kind`, read by `draw_impact._found`). One made as the card is cast (a spell's, or its own enters) that takes one creature card reads .926, one instant or sorcery card .965: the share of such casts whose graveyard held one (G605, `data/returns_at_the_cast.json`, counted on limited, carried on Brawl and Commander). HIGH by 11 to 13%: such cards are cast less often than a plain card. Every other return (two cards, X cards, all of them, a permanent, any card, a land, an ability used later, a repeating one) reads the share the graveyard held at the end of the turn before, Poisson's over `graveyard_counts.json`'s means.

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

The census over the played pool, base `61b7e8c76` against the ninth stack's final head (the slice with its two
reviews' fixes; limited / Brawl / Commander): card draw 138 / 138 / 138 cards; removal 33 / 38 / 38; second cast
5 / 5 / 5; locks 1 / 1 / 1 (Imprisoned in the Moon, now the removal number's). The census reads two-faced cards a
face at a time already, so reading 3's third bullet shows in `impact.impact` alone (counted at the build, before
the reviews' fixes): 20 of 561 two-faced cards of the pool move on limited or Brawl (18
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

## Merged (2026-12-22)

- The merge gate on `691254331` (on main `d2e17d77f`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 70 cards; events on 183 cards; removal_row on 31 cards; theirs on 236 cards; wipe_row on 4 cards; yours on 280 cards; label booleans on 9 cards; lanes on 16 cards; need pages (Commander board): 318 in order, 319 in values, 0 needs on one side only; need pages (Historic Brawl board): 188 in order, 190 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 70, events 183, gained 677, mana 15, removal_row 31, theirs 236, wipe_row 4, yours 280
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 23762; body 52, boost 11039, death 6267, draw 8103, labels 9, labels (link facts under a label only) 1257, leave 9807, mana 50, protection 1; loose or errored: 0
  - LINK VALUES: cards differing 905; body 62, draw 708, mana 15, removal 181; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 4458; arrivals 126 cards, 852 cells (changed word 87, gained a figure 92, lost a figure 18, moved 78); bodies made (no token) 181 cards, 435 cells (changed word 12, gained a figure 52, moved 124); boosts 299 cards, 1133 cells (changed status 20, changed word 193, gained a figure 110, lost a figure 2, moved 124); card draw 728 cards, 2171 cells (changed status 148, changed word 33, gained a figure 19, lost a figure 36, moved 670); cost changes 32 cards, 44 cells (changed word 31, gained a figure 7, moved 1); counterspells 5 cards, 0 cells (changed status 4, changed word 1); creature body 109 cards, 290 cells (changed status 36, changed word 49, gained a figure 48, lost a figure 1, moved 45); creature tokens' bodies 2874 cards, 8373 cells (changed word 117, gained a figure 2761); creatures taken 6 cards, 48 cells (moved 6); effect events 123 cards, 378 cells (changed word 3, gained a figure 71, lost a figure 4, moved 48); graveyard 8 cards, 33 cells (changed status 2, moved 7); life 79 cards, 266 cells (gained a figure 5, lost a figure 11, moved 68); locks 1 cards, 9 cells (changed word 1, lost a figure 1); mana 22 cards, 104 cells (changed status 5, changed word 2, lost a figure 1, moved 19); mill 14 cards, 49 cells (changed status 2, changed word 1, gained a figure 1, lost a figure 2, moved 11); protection 17 cards, 93 cells (changed word 7, gained a figure 4, moved 9); removal 377 cards, 2297 cells (changed status 21, changed word 82, gained a figure 50, lost a figure 10, moved 261); second cast 92 cards, 305 cells (changed word 3, gained a figure 71, lost a figure 1, moved 21); taps 7 cards, 30 cells (changed word 1, gained a figure 1, lost a figure 1, moved 5); tokens 70 cards, 209 cells (gained a figure 2, lost a figure 2, moved 66); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 16 ['Arwen, Mortal Queen', 'Enchantmentize', 'Fall of Cair Andros', 'Fear of Abduction', 'Galvanic Discharge', 'Harnessed Lightning', 'Imprisoned in the Moon', 'In Too Deep', 'Iron Fist, Living Weapon', 'Minimus Containment', 'Ms. Marvel, Kamala Khan', 'One with the Stars', "Outlaws' Merriment", 'Song of the Dryads', 'Sugar Coat', 'Tom, Bert, and William']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 318; per-card values changed 319; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 188; per-card values changed 190; commanders' need lists differ False
  - source stamp: equal (45895aeb3971)
- CI's checks (run the way CI sees the machine): 9 suites done, 25417 tests passed (21939, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 69.1% (7,700), the land drop 0.4% (41), partly 27.0% (3,007), unread 3.5% (394), other 0.0% (0)
  - READ (nonland): 72.6% of play (7,741 of 11,142 cards)
  - PRICED (nonland): 59.4% of play (6,071 of 11,142 cards)
  - OWED (nonland): 0.1% of play (39 of 11,142 cards)
  - READ (lands): 87.1% of play (516 of 726 cards)
  - PRICED (lands): 81.2% of play (456 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 92.1% of play (5,545 of 6,832 cards)
  - limited: PRICED (nonland): 77.1% of play (4,375 of 6,832 cards)
  - limited: OWED (nonland): 0.1% of play (11 of 6,832 cards)
  - limited: READ (lands): 89.6% of play (307 of 394 cards)
  - limited: PRICED (lands): 84.1% of play (283 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 254 cards changed class (2.64% of play weight); covered +190 (1.77%), -59 (0.83%)
  - lands: 4 cards changed class (1.21% of play weight); covered +3 (1.15%), -1 (0.06%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
- Merged as one of the eleven slices of the ninth stack: the gate's figures are the whole stack's.

### The ninth stack's scoring run (N227 against N226; `~/mtg-skills-work/precon-score/diff-*-N226-N227.txt`)

The tuner's swaps, the stack against main, guide scores reported and never a gate:

- The 25 precons: 5 decks changed (50 pairs, 15 adds, 3 cuts). Death Toll: five adds change (Eternal Witness, The
  Mending of Dominaria, Evolution Witness, Umbral Collar Zealot and Terastodon for Go for the Throat, Bastion of
  Remembrance, Technomancer, Syr Konrad, the Grim and Artisan of Kozilek): returns from a graveyard have a number.
  Deep Clue Sea: Wrath of God and Cyclonic Rift come in as board-wipe upgrades (the overload is timed as a sweep), for
  Delighted Halfling and Chrome Mox. Grand Larceny now stands over the removal floor: Fierce Guardianship and An Offer
  You Can't Refuse are no longer added and Putrefy stays; Brotherhood Regalia, Sylvan Library, Chasm Skulker and Kotis,
  the Fangkeeper come in. Living Energy: Greenbelt Rampager, Aether Refinery and Izzet Generatorium for T-45 Power
  Armor, Counterspell and Bident of Thassa. Mardu Surge: Increasing Devotion for Liliana, Death's Majesty. Guide adds
  22 to 23 over the five decks, guide cuts 72 to 74; decks under the removal floor 11 to 10 of 25.
- The held-out 20: one deck (Dance of the Elements: Roaming Throne in, An Offer You Can't Refuse and Kindred Discovery
  out, 28 swaps to 27; guide adds 6 to 7, guide cuts 17 to 16); under the floor 7 of 20, unchanged.
- The fresh 10: no change; under the floor 4 of 10.
- Brawl's 40: two decks (Katara: the same cards paired otherwise; Sephiroth: Vampiric Rites for Culling the Weak);
  under the floor 14 of 26, unchanged.
