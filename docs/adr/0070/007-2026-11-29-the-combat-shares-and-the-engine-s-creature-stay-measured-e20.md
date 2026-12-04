## Amendment, 2026-11-29: the combat shares and the engine's creature stay, measured (E20)

Dan chose two stated inputs to measure next. The combat shares, from six 17Lands sets (68.1
million creature-turns): a creature able to attack does so on 0.40 of its controller's turns
(the code had stated 0.7), an attacker is blocked 0.25 of the time, and a creature blocks on
0.09 of an opponent's turns (one stated 0.3 had stood for both). A card that names an attacking
or blocking creature is held until there is an attack, and finds 0.69 of that player's
creatures attacking and 0.21 of the attacked player's blocking. `Board.attack_rate`, `blocked`,
`blocks`, `attacking_in_an_attack` and `blocking_in_an_attack` carry them; `in_a_state` is gone.
And the creature stay in the engine's games: of the creatures a player has at the end of their
own turn, about a quarter are gone by the end of their next in four-player Commander games and
about a sixth in two-player Brawl games (limited's followed first step is 0.29). The dumps carry
no identity, so the rate is a range by what is assumed of creatures that arrive and leave
between two counts (0.21 to 0.29, and 0.10 to 0.20); the boards take one steady rate, 0.25 and
0.17, the figures an independent re-derivation settled on.

The first version of both measurements was wrong (a leave rate divided by creatures that had
only just arrived; attackers set against a board without the turn's deaths; the any-moment
share used for a card held until an attack) and a review that re-derived the numbers from the
files caught it before it merged. The corrected scripts say what the first ones got wrong.

A kill that waits on combat now counts for what combat gives it: Sylvan Basilisk and Phage the
Untouchable fall under the removal row's line; Settle the Wreckage and Aetherize keep theirs.
