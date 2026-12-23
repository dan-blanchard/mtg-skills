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

### Merged (DATE)
<CENSUS>

### BEFORE ANYTHING READS THIS NUMBER
By which way the CARD reads:
- HIGH, every fight spell (Savage Punch, Tail Swipe): the loss of your own creature is a word, not a figure. The count wanted: per cast of a fight spell on limited, how often a creature of the caster's dies that turn in excess of a quiet turn (`casts` and the kills rule's `control` macro).
- HIGH, a draw for everyone cast with the emptier hand on your side (Vision Skeins, Memory Jar), which is when it is cast: the opponents' half is understated.
- LOW, Commander's multiple of three on the opponents' half where an opponent's gift rarely reaches all three.
- NOTHING reads the milled card's worth.
