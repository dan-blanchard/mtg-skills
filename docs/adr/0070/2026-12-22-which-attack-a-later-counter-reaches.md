## Which attack a later counter reaches (2026-12-22; the slice own-turns, second part; rulings G541, G544, G559)

A counter placed on own turn `t` before combat damage is worth its stock from round `t` on and half the
rents of round `t - 1`, on the creatures able to attack: those there as that round began (CR 302.6,
508.1a). One call says it, `boost_impact._own_turns_attack`, whatever put the counter there, and
`_before_you_attack` says by the event's place in the turn what share of the uses comes in time:

| the event | the first attack it reaches |
|---|---|
| your upkeep, draw step, first main phase, beginning of combat (CR 503.1a, 505.1, 506.1) | this turn's |
| a walker's ability (CR 606.3), a sorcery-speed activation (CR 602.5d), a land of yours entering (CR 305.1) | this turn's (a main phase, read as the first) |
| an activation that taps the creature it grows (outlast, CR 702.107a: a tapped creature is no attacker, CR 508.1a) | not this turn's: nothing moves |
| "enters or attacks": the counter lands before damage | this one |
| your attack (CR 508.3a) | this one |
| combat damage, your second main phase, your end step (CR 513.1) | the next: nothing moves |
| every player's step | your turn's share of the round's uses, 1 / (opponents + 1) |
| an opponent's step; a death, cast, entering, gain or discard; an instant-speed activation | nothing moves |

The card itself never attacks on the turn it comes; on later turns it may, and the share of a turn's
uses on which it came is never above 1 (its two tables are summed apart). On its own body a repeating
placement counts that half round on the turns after it arrived (`_walk`'s `early`).

A SAVE as its source comes on your own turn (a trigger as it enters, a Saga's chapter) reads the round
before, on the creatures there as it began, never the source itself; its games have reached that turn
already, so the game's end is not asked of it twice (a chapter's lag is read as before). A source that
prints Flash or is turned face up keeps the round it read. A save on another event of the game
(`EVENT_RULE`) reads the round before on the turns after its source came: on another creature it is
reached by no played card, by three of the whole bulk (Hero of Goma Fada, Spider-Man, Peter Parker,
Veilstone Amulet). No card of the bulk (37,036 legal somewhere) saves as it comes until your next turn:
that branch is gone.

A save on the card's own body by a trigger covers the first round it can: the round a source arrives in
holds your next turn too, where its attack is its first later use.

A save a counter pays for, put by one trigger and spent by the next (Immard, the Stormcleaver; Guile,
Sonic Soldier), can save only every second time and is read every time: marked HIGH.

An attack trigger that names the attack's target (`attack_target_filter`) counts no attack of this
turn: who attacks is not read. Right for Slumbering Dragon (a creature attacks you); LOW for Breena,
the Demagogue ("attacks one of your opponents") and for dethrone (Enraged Revolutionary, Marchesa, the
Black Rose). All four read 0 as before.

The planner's hand figures left out the delivered share (0.95), which the added attack takes as every
grant does: Innkeeper's Talent reads 6.910 / 4.975 (limited / Brawl), Ajani, Adversary of Tyrants 4.369 /
2.314.

Census against `a49638d82`, played pool (`slice-kit census`): boosts 160 cards move on limited, 158 on
Brawl and on Commander, none down; the largest are walkers' abilities, Ajani Unyielding 22.518 to 28.063
on limited. Protection 10 cards: up, Bark-Knuckle Boxer, Hercules, Luke Cage, Reigning Victor on limited,
Rodolf Duskbringer, The Vision, Weathered Sentinels and a back face's (Belligerent Regisaur); down,
Angelheart Protector 0.493 to 0.463, Song of Freyalise 1.101 to 1.050, Reigning Victor on Brawl. No
other family. READ on limited is unmoved: 91.4% of nonland play.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a save paid by a counter the trigger before it put; an "enters or attacks" counter's arrival
  share, perhaps a little.
- HIGH: a main phase's choice is read as made before the attack; a counter on a creature that stays
  home or blocks counts.
- LOW: a cast's, an entering's, a gain's or a death's counter; an instant-speed activation; a growth on
  the card's own body by such an event; the combat step's one-turn boosts on the turn their card comes.
- NOTHING: the arrival use rates still pool cards that cannot attack with those that can.

## Merged (2026-12-22)

- The merge gate on `ae99d60f1` (on main `65339d781`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 10 cards; events on 30 cards; removal_row on 2 cards; theirs on 38 cards; yours on 135 cards; lanes on 9 cards; need pages (Commander board): 497 in order, 499 in values, 0 needs on one side only; need pages (Historic Brawl board): 339 in order, 341 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 10, events 30, gained 47, removal_row 2, theirs 38, yours 135
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 23679; body 29, boost 10982, death 6265, draw 8049, labels (link facts under a label only) 1257, leave 9899, mana 6; loose or errored: 0
  - LINK VALUES: cards differing 134; body 10, draw 50, removal 74; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1481; arrivals 60 cards, 195 cells (changed word 39, gained a figure 18, lost a figure 2, moved 3); bodies made (no token) 2 cards, 3 cells (changed word 1, gained a figure 1); boosts 554 cards, 1720 cells (changed status 13, changed word 216, gained a figure 170, lost a figure 2, moved 358); card draw 79 cards, 268 cells (changed status 2, changed word 12, gained a figure 30, lost a figure 9, moved 37); cost changes 30 cards, 176 cells (changed word 30, gained a figure 21, moved 9); counterspells 6 cards, 31 cells (changed status 6, changed word 1, moved 6); creature body 17 cards, 37 cells (changed status 17, moved 14); effect events 20 cards, 63 cells (changed word 1, gained a figure 1, lost a figure 19); flash ambush 1 cards, 2 cells (moved 1); graveyard 5 cards, 15 cells (changed status 3, changed word 1, lost a figure 2, moved 3); life 29 cards, 90 cells (changed word 5, gained a figure 3, lost a figure 8, moved 18); locks 4 cards, 2 cells (changed word 3, moved 1); mana 5 cards, 18 cells (changed status 2, changed word 1, moved 3); mill 141 cards, 252 cells (changed status 2, changed word 8, gained a figure 7, moved 134); protection 36 cards, 222 cells (changed word 1, gained a figure 1, moved 35); removal 580 cards, 2447 cells (changed status 8, changed word 128, gained a figure 464, lost a figure 121, moved 133); second cast 16 cards, 47 cells (changed word 2, gained a figure 2, moved 14); taps 5 cards, 16 cells (changed status 1, changed word 2, moved 4); tokens 10 cards, 30 cells (changed word 2, gained a figure 1, lost a figure 6, moved 3); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 9 ['Bounding Felidar', 'Crashing Wave', 'Dark Salvation', 'Hide in Plain Sight', 'Hollow Marauder', 'Invasion of Regatha // Disciples of the Inferno', 'Meathook Massacre II', 'Soul of Emancipation', 'Starving Revenant']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 497; per-card values changed 499; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 339; per-card values changed 341; commanders' need lists differ False
  - source stamp: equal (06b295015809)
- CI's checks (run the way CI sees the machine): 9 suites done, 24848 tests passed (21370, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 71.4% (7,959), the land drop 0.4% (40), partly 24.6% (2,739), unread 3.6% (403), other 0.0% (1)
  - nonland, play-weighted: covered 73.4%, the land drop 1.9%, partly 21.9%, unread 2.8%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 72.0% (523), partly 23.4% (170), unread 3.2% (23), other 0.0% (0)
  - READ (nonland): 75.3% of play (7,999 of 11,142 cards)
  - PRICED (nonland): 63.4% of play (6,470 of 11,142 cards)
  - OWED (nonland): 0.4% of play (94 of 11,142 cards)
  - READ (lands): 87.9% of play (533 of 726 cards)
  - PRICED (lands): 83.5% of play (478 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 92.4% of play (5,623 of 6,832 cards)
  - limited: PRICED (nonland): 79.1% of play (4,560 of 6,832 cards)
  - limited: OWED (nonland): 0.8% of play (63 of 6,832 cards)
  - limited: READ (lands): 92.3% of play (315 of 394 cards)
  - limited: PRICED (lands): 86.8% of play (292 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 115 cards changed class (0.66% of play weight); covered +85 (0.48%), -24 (0.16%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- Merged with six others as the seventh stack; the scored run N225 against N224 changed no swap on the 95 decks.
