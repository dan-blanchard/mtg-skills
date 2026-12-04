## Amendment, 2026-12-03: two timing leftovers

Two small timing faults the worth-leftovers reviews left (`drafts/verify-worth-leftovers-fix1.md`
item 1, `drafts/review-worth-leftovers.md`), one commit each, neither a ruling. Only the first
is merged: the second, a trigger at each upkeep in the token count, is held by the owner's
ruling (the amendment above, "the evening's rulings"). Scripts and
outputs: `~/mtg/tuner-work/cause-graph/impact/slice-timing-leftovers/` (`pool.py` and
`compare.py`: every Commander-legal card on the three boards against the commit before;
`probe.py` and `c1_list.py`: each cause's structure, card by card; `handwork.py`: the tests'
hand values from the board's inputs alone).

**A land cannot pay for its own tap ability.** CR 107.5: "The tap symbol in an activation cost
means 'Tap this permanent.' A permanent that's already tapped can't be tapped again to pay the
cost." So a land's ability that asks N mana and its own {T} is paid from N other lands, first on
N + 1 lands, where the mana number read N: The Great Mound's "{3}, {T}: Create a tapped
Vibranium token" from turn 4, not 3. `mana_impact._taps_its_land` says it (an activation that
asks mana, of a land, with the land's {T} in its cost: `tap` on a link of the land's mana or
lands, the ability key `tap` on a token link, whose own `tap` is the token's), and
`impact.use_turns`' `own_tap` holds the use one land past its mana: a one-shot is not ready
before turn N + 1, a repeatable one waits a turn past its mana, a wait it shares with one held
for another reason rather than adding to it. A mana ability that asks mana was already held a
turn past its mana (`mana_impact._wait`), so Cabal Coffers ("{2}, {T}: Add {B} for each Swamp
you control") and Nykthos, Shrine to Nyx ("{2}, {T}: Choose a color. …") were timed right and
do not move; a nonland source's own tap takes none of the turn's mana on curve, which counts
lands alone (`Arrival.first`), so Wayfarer's Bauble does not move. 93 lands carry the
structure; four move, all down: The Great Mound 0.0660 / 0 / 0.7969 mana to 0 / 0 / 0.1441
(limited / Brawl / Commander), Krosan Verge and Myriad Landscape 3.8617 / 4.0670 / 5.4262 to
2.8722 / 3.0735 / 4.4365, Blighted Woodland ("{3}{G}, {T}, Sacrifice this land") 0 / 0.1195 /
1.4608 to 0 / 0 / 0.4665; 85 read 0 before and after; no other number moves. **Left**: a land
whose ability taps and sacrifices it to make a token (the five Anomalies, Treasure Vault,
Volatile Fault, Spawning Bed: ability key `ends`, the land's {T} on no link fact) is not held,
and reads 0 either way; `bodies` and the removal and card-draw numbers time a land's costed {T}
ability by the measured use rate (E28: Castle Ardenvale's token, `use_kind` `mana_tap`), which
this cause does not touch.
