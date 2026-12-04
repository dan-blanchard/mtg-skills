## Amendment, 2026-12-04: who gains: every player's own optional wheel

The table step's B1-2, not a ruling: a read fault, a prerequisite of the decider rule (B1-3).
Scripts and outputs: `~/mtg/tuner-work/cause-graph/impact/table-b1-2/` (`census.py`: the
structure on every card the bulk holds; `chain.sh`: the whole-bulk dumps on the commit before and
after; `compare.py`, `factdiff.py`, `lanediff.py`, `recsdiff.py`; `handwork.py`: the tests' hand
values from the board's inputs alone).

phase writes "Each player may discard their hand and draw five cards" (Snort) as an optional
`Discard` under `player_scope: All` whose `sub_ability` holds the `Draw` with no actor of its
own. `reads.instruction_player` took the optional clause's actor (`reads.optional_clause_actor`)
for that second half only where it was the trigger's player (Oath of Scholars), so the draw read
as yours and the hand each player gives up, read as each player's, never netted against it.
**The fix**, in that shared read: an every-player actor is taken too, so the draw is each
player's (`each`), yours on your own share. Both halves are one choice each player makes for
themselves (Ruin Grinder's ruling: "Players decide and announce in turn order, starting with the
active player, whether or not they want to discard their hand. Then, all players who chose to do
so discard their hands and draw seven cards"; CR 101.4). Who decides the "may" is the record's,
unchanged (B1-3's).

**Movers** (35,454 cards; limited / Brawl / Commander; all in the card-draw number, all down;
20 cards carry the structure): Snort and Will of the Jeskai 3.5057 / 3.6419 / 3.9976 to 1.3755 /
1.3681 / 1.6052; Raphael's Technique 4.3746 / 4.5344 / 5.2935 to 2.7374 / 2.8472 / 3.3797;
Variable Chaser // Arc of Fortune 5.5676 / 5.8254 / 5.9934 to 2.4936 / 2.4822 / 2.6553; Ruin
Grinder 1.7542 / 1.9327 / 3.1052 to 0.9431 / 1.0817 / 1.7303; Imposing Grandeur 0.6407 / 0.6914 /
0.7764 to 0. Each equals the cards drawn less the hand at the turn of use (`hand_by_turn`, less
the wheel cast from it) at the delivered share over the board's turns of use. Imposing Grandeur
draws a count no board holds ("the greatest mana value of a commander they own"), read at the
stated one card, so its link reads below nothing (-1.1430 / -1.2946 / -1.3686) and the card 0.
Sail into the West's embark and Wheel of Potential read `each` and do not move (a vote reads its
smaller outcome, return's two cards; Wheel of Potential's hand is exiled, not discarded, and is
not netted). Only those eight cards' draw links change (`whose`, and the hand facts that follow
it); no terms record, removal, mana or body number, label (`gains_cards` takes `each`), signal
key or `card_classify` answer moves, and every table row's count holds.
