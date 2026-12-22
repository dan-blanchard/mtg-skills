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
