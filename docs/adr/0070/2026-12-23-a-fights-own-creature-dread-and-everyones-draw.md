## A fight's own creature, a put creature gone again, dread's other card, and everyone's draw (slice `read-faults-3`; the read-through)

Four readings the read-through's judges found missing or wrong. No number the tuner reads moves. **Merge only after `read-tenth-F`**: Turn Inside Out's "when it dies this turn, manifest dread" is read at every cast here until that slice opens it.

1. **A fight with a creature you don't control is not aimed at your own.** `DeathLink.whose` stays `either` for a fight:
   a creature of yours deals and takes damage in it (CR 701.14a) and may die, which a death trigger of yours may want.
   But the registry read that side as a second aim ("yours, if aimed at your own", .76 creatures for Savage Punch): an
   aim the card does not have. The link now says why it is `either` (`fights_theirs`), and the registry gives the side
   its own part, `yours: your creature in the fight`, 0 with the word "how often your creature dies in its fight is
   uncounted". The kill is unmoved. A fight with "another target creature" keeps the aim. "Those creatures fight each
   other" after two choices reads the last choice also where phase holds both as one set (Longstalk Brawl).
2. **Manifest dread puts the other card into your graveyard** (CR 701.62a: two looked at, one manifested). A mill link
   (`mill.DREAD`), one card a use, events with no worth, as the rest of a look is. Its status is its uses' own. The library is the manifesting player's: "the exiled card's owner manifests dread" (Unidentified Hovership: phase types the owner beside the effect) is an opponent's. Where phase drops "its controller" (Fear of Impostors, Unwanted Remake; no other wording makes phase type it) the line is opened in `data/open_lines.json` with the mill out. "Manifest dread X times" (Valgavoth's Onslaught) is X, unsized with the mill number's word for X.
3. **A draw for everyone has the opponents' half.** "Each player draws a card", or "that player draws a card" on every
   player's step or land: the part `theirs: cards gained`, your cards by symmetry for each opponent, net of what the
   same instruction takes from a hand (Step Between Worlds), never netted against yours. QUICK PASS, row EV.1. A draw
   handed to a permanent (`granted:`) is its controller's alone and has no such half, though its link says `each`. The half is what your own side reads of those same lines (Memory Jar's return beside its draw; a net loss, Dark Deal, reads 0 on both sides), so a token only you make beside the draw (Innocuous Researcher's Clue, Storm Fleet Negotiator's Map) is yours alone. Where the event's victim is one of your opponents ("deals combat damage to one of your opponents", "a player attacks one of your opponents"; `DrawLink.of_opponents`), a lone opponent can never be the one who does it (CR 506.2), so the half is for the others alone: 0 on limited and Brawl (Gix, Edric, Breena).

4. **A creature its own ability put there and takes away again is no loss of yours.** Whip of Erebos, Sneak Attack,
   unearth ("Exile it at the beginning of the next end step", CR 702.84a): the arrival already lasts that long
   (`EnterLink.lasts`), and the registry counted its delayed exile or sacrifice beside it as a creature of yours lost
   (Whip .69 beside .27 arrivals; Cityscape Leveler .61). That side reads 0 with the word "the creature its own ability
   put there goes again: nothing of yours lost". The link itself stays, and so do the tuner's reads of it (the
   sacrifices and the deaths a card makes, `_tuner/issues.py`): the creature does die, and a death trigger sees it.

Two opened lines close with nothing built, because the tables already answer them. "If that creature would die this
turn, exile it instead" (Ob Nixilis's Cruelty; 21 limited cards print it): the removal link's `to` is `exile`, so it feeds
no death and no return, as an exile spell's does, and what exiling is worth over killing is said of no removal. A
creature type added to a bearer (Bard's Bow; 31): `effect_events.json` holds it as a step of its line.

### BEFORE ANYTHING READS THIS NUMBER
By which way the CARD reads:
- HIGH, every fight spell (Savage Punch, Tail Swipe): the loss of your own creature is a word, not a figure. The count wanted: per cast of a fight spell on limited, how often a creature of the caster's dies that turn in excess of a quiet turn (`casts` and the kills rule's `control` macro).
- LOW, a hand replaced for everyone (Wheel of Fortune, Step Between Worlds, Memory Jar), which is used with the emptier hand on your side: the player with the fuller hand nets fewer cards, so the opponents' half is overstated.
- NOTHING reads the milled card's worth.

## Merged (2026-12-23)

- The merge gate on `3d80934e61048c1112a76b6dec2b0e97d8231eae` (on main `ae478989f`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 190 cards; events on 8 cards; removal_row on 3 cards; theirs on 6 cards; yours on 9 cards; need pages (Commander board): 311 in order, 316 in values, 0 needs on one side only; need pages (Historic Brawl board): 185 in order, 189 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 190, events 8, mana 38, removal_row 3, theirs 6, yours 9
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 17913; body 2860, boost 52, death 6267, draw 8103, labels (link facts under a label only) 1257, leave 9808, mana 38; loose or errored: 0
  - LINK VALUES: cards differing 214; body 176, mana 38; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1606; arrivals 14 cards, 36 cells (changed word 10, gained a figure 4, lost a figure 4, moved 1); bodies made (no token) 2 cards, 0 cells (changed word 2); boosts 69 cards, 239 cells (changed word 50, gained a figure 9, lost a figure 17, moved 16); card draw 150 cards, 483 cells (changed word 1, gained a figure 138, lost a figure 21, moved 3); cost changes 4 cards, 0 cells (changed word 4); creature body 3 cards, 9 cells (changed status 3, moved 3); creature tokens' bodies 72 cards, 221 cells (changed word 12, gained a figure 6, lost a figure 18, moved 50); creatures taken 1 cards, 9 cells (lost a figure 1); effect events 18 cards, 51 cells (changed word 1, gained a figure 1, lost a figure 14, moved 2); flash ambush 1 cards, 6 cells (moved 1); graveyard 3 cards, 12 cells (gained a figure 1, lost a figure 3); life 889 cards, 2451 cells (changed status 498, changed word 373, gained a figure 17, lost a figure 365, moved 402); mana 38 cards, 114 cells (changed status 7, gained a figure 31, moved 7); mill 36 cards, 108 cells (changed word 2, gained a figure 34, lost a figure 2); protection 1 cards, 0 cells (changed word 1); removal 238 cards, 715 cells (changed word 227, gained a figure 4, lost a figure 209, moved 18); second cast 13 cards, 39 cells (changed word 1, gained a figure 4, lost a figure 5, moved 4); tokens 193 cards, 561 cells (gained a figure 6, lost a figure 18, moved 172); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 311; per-card values changed 316; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 185; per-card values changed 189; commanders' need lists differ False
  - source stamp: equal (26b91b3b750d)
- CI's checks (run the way CI sees the machine): 9 suites done, 26084 tests passed (22606, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 68.8% (7,671), the land drop 0.4% (41), partly 27.0% (3,011), unread 3.8% (419), other 0.0% (0)
  - READ (nonland): 72.9% of play (7,712 of 11,142 cards)
  - PRICED (nonland): 58.8% of play (5,965 of 11,142 cards)
  - OWED (nonland): 0.1% of play (31 of 11,142 cards)
  - READ (lands): 84.5% of play (511 of 726 cards)
  - PRICED (lands): 78.7% of play (453 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 91.6% of play (5,502 of 6,832 cards)
  - limited: PRICED (nonland): 75.6% of play (4,269 of 6,832 cards)
  - limited: OWED (nonland): 0.0% of play (1 of 6,832 cards)
  - limited: READ (lands): 89.6% of play (306 of 394 cards)
  - limited: PRICED (lands): 86.3% of play (284 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 91 cards changed class (0.54% of play weight); covered +16 (0.11%), -69 (0.42%)
  - lands: 10 cards changed class (3.35% of play weight); covered +5 (0.84%), -9 (3.35%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- stack 12, gate N232
