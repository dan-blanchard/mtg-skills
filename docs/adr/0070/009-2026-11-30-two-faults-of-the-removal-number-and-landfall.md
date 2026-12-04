## Amendment, 2026-11-30: two faults of the removal number, and landfall

Dan ruled on four things on 2026-11-30, built as one change.

**The empty last turn.** A quarter of the 17Lands games end on the opponent's turn with the
user on the draw. The replay files then show the user one more turn: no hand, no lands,
nothing spent. It is no turn of the user's. The survival tables counted it as a turn on which
everything had left, and five other measured inputs read it as a turn too. All of them are
measured again without it, through one shared test (`impact/replay_turns.py`). A creature
still out one turn later is now 0.741 (was 0.711); five turns later, 0.356 (was 0.330). Any
other permanent: 0.824 and 0.601 (were 0.794 and 0.555). Limited games last 8.9 of your own
turns, not 9.2. An opponent has 1.61 creatures at the end of your turn (was 1.56), you have
2.10 (was 2.04), and 0.56 creatures arrive a turn (was 0.55). A creature able to attack does
so on 0.42 of its controller's turns (was 0.40: the creatures able to attack on that empty
turn counted as staying home). The opponent has the same empty last turn when the user is on
the play and the game ends on the user's turn (52% of those games); dropped too, a creature
blocks on 0.10 of an opponent's turns (was 0.09), and the other combat shares hold. Brawl and Commander keep their engine-measured creature
curves and game lengths, and take limited's other-permanent curve and attack rate, as before.
The toughness and narrowing shares, the land, rock and mana-creature curves and
the spare-land shares do not move: the first three never read that turn, and the scripts
behind the last four already dropped it. Limited's removal line (0.2) and wipe line (0.75)
still fit the measured counts, and the two-player floor of 2 still sits where the win rate
turns (`e18`'s curve, re-run).

**A step that has passed.** A permanent is cast in a main phase, so the cast turn's upkeep,
draw step and first main phase are over. A trigger at one of those steps of your own turns
now first goes off on the next turn, for the removal number and the mana number alike: one
code path (`impact.use_turns`). A step on an opponent's turn, or on each player's turn, comes
round after the cast and does not wait in the removal number. Twenty-five Commander cards
move, by a median of 10% (Anowon, the Ruin Sage 9.41 to 6.41; Tetravus 2.17 to 1.42).
Sheoldred, Whispering One does not: her edict is on each opponent's upkeep.

**Landfall.** A trigger on a land of yours entering, with nothing more asked of the land
(`deaths.watches_your_land_entering`: no land of a type, no second land in a turn, no land
from a named zone, no "if", working from the battlefield), goes off at the measured share of
your turns on which you play a land: 1.0 on turns one and two, 0.87 on turn four, 0.54 on
turn seven, 0.41 by turn ten (`Board.land_drop`, `impact/land_drop.py`; Brawl and Commander
take limited's), from the turn after the cast: the card is cast on curve, so that turn's
land paid for it. Lands your other cards put onto the battlefield are not added, which is a
limit. Both numbers, and `bodies`, now repeat such a trigger. Lotus Cobra's mana goes from
1.0 to 3.2, and Caustic Crawler's kills from 0.68 to 0.77 in Commander. For a dear card the
rate counts less than the one use it was given before: Admonition Angel 0.97 to 0.88, Omnath,
Locus of Rage 1.19 to 0.66 (its Elementals are fewer). A trigger that asks more of the land
still counts once (Valakut, the Molten Pinnacle; Faldorn, Dread Wolf Herald's land "from
exile").

**A face reached by transforming counts once.** Dan confirmed the reading. Nothing changes.

Of 6,161 cards with a removal link, 276 move by more than 2% in Commander, 344 in Brawl and
2,067 in limited. Six Commander cards reach the removal line, each at 0.47 before (Swathcutter
Giant by the attack rate; Ashmouth Hound and four more whose trigger is a block or combat
damage to a creature, by the block share), and
nine cross the wipe line upward, the sweeps of tapped or attacking creatures (the attack
rate). In Brawl ten reach the removal line. In limited nineteen reach it, one drops under
it, and one reaches the wipe line. None fall under either Commander line. The full diff is
`impact/removal-fixes-diff.txt`.
