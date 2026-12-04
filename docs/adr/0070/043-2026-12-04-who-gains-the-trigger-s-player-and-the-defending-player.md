## Amendment, 2026-12-04: who gains: the trigger's player and the defending player

The table step's B2 (S-WHO), not a ruling: a read fault, the prerequisite of deleting the
card-draw rows L2 and L25 (another). Scripts and outputs:
`~/mtg/tuner-work/cause-graph/impact/table-b2/` (`pool_all.py` and `compare.py`: every card the
bulk holds on the three boards against the commit before, each mover checked against
`structure.py`'s cards; `handwork.py`: the tests' hand values from the board's inputs alone).

phase writes "defending player may draw a card" (Harbor Guardian, Sibilant Spirit) as a draw
by `Controller` under the wrapper's `player_scope: DefendingPlayer`, and "The first player may
return a creature card from their graveyard to their hand" (Oath of Ghouls) under
`player_scope: TriggeringPlayer`. `reads.instruction_player` read neither wrapper actor and fell
to the `Controller` slot: yours. **The fix**, in that shared read: under a wrapper naming the
defending player a `Controller`-relative instruction is an opponent's, as the slot
`DefendingPlayer` already was (CR 506.2: "During the combat phase of a two-player game, the
nonactive player is the defending player"; CR 506.2a: in a multiplayer game the attacking
player "chooses one of their opponents"); under one naming the trigger's player it is that
player, by the read the slot already had (`_trigger_player`). For a trigger at every player's
step (phase's `valid_target: Player`) that player is the active player, any player
(`reads._every_players_step`: each phase "takes place every turn", CR 500.1, and "The active
player is the player whose turn it is", CR 102.1), so the gain is `each`: yours on your own
upkeep, as Howling Mine's. Oath of Scholars ("The first player may discard their hand and draw
three cards") has its draw with no actor of its own after the discard's "may"; the second half
of the trigger's player's optional clause takes that actor (`reads.optional_clause_actor`, the
read the card-advantage lane already used for "Each player may discard their hand and draw
seven cards"), so both halves are the first player's. "Defending player may have you draw a
card" (Shakedown Heavy, an `OriginalController` slot) stays yours: who decides it is the decider
slices' (B1, C3), not this one's.

**Movers** (35,454 cards, every one the bulk holds; limited / Brawl / Commander; all in the
card-draw number, all down; 43 cards carry the structure): Oath of Ghouls 0.7885 / 0.8106 /
0.8334 to 0.5916 / 0.6069 / 0.6355 (one card on your first upkeep after each copy arrives, at
the delivered share; an optional trigger counts once), Harbor Guardian 0.4342 / 0.5888 / 0.5770
and Sibilant Spirit 0.2873 / 0.4822 / 0.5202 to 0 (the card is the defending player's, outside
the gaining label). Oath of Scholars's link reads `each` for `yours` and its number stays 0 (the
discarded hand still nets against the three cards). No other link fact, label, signal key,
`card_classify` answer, removal, mana or body number moves; the other 39 cards with the structure
have no card-draw link (33 mana triggers on "that player", which the mana links read
elsewhere; Mtenda Lion's and Shrouded Serpent's payment; Archfiend of Depravity, Oath of Druids,
Oath of Lieges, Oath of Mages). The terms record's decider of the Oaths' "may" (Druids, Ghouls,
Lieges, Mages, Scholars) reads `each_player` for `either_player`, moving no link. Deleting DRAW
L25 or L20b's closure no longer moves Harbor Guardian and Sibilant Spirit (20 to 18 number
movers), nor L2's closure (61 to 59); with L2 deleted Oath of Ghouls reads 2.981 on Commander,
not 14.423.
