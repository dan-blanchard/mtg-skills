## Amendment, 2026-12-05: a move a player must make of their own permanent is an edict, whatever the verb

The removal number (`impact.impact(card, board, side)`) read "Each opponent sacrifices a
creature of their choice" as one creature of each opponent's, picked by them, and the same
sentence with "exiles" or "returns ... to its owner's hand" as one creature of either side,
once. This slice makes the reading follow the sentence, not the verb: the side (item 2), the
count of every player the sentence names (item 3), and an older fault beside it, a card
counted as its own victim though its filter excludes it (item 4).

Scripts and outputs: `~/mtg/tuner-work/cause-graph/impact/edict-moves/` (card text and
rulings from `kit/card.sh`, `cards-*.txt`; rules from `rules-lookup` on the 2026-06-19 rules
file, `rules.txt`; the item 1 measurement `measure.py` and its table `table.py`, `item1/`;
one kit dump per code commit with its `verdict-*.txt`).

Rules quoted (`rules.txt`): CR 701.21a: "To sacrifice a permanent, its controller moves it
from the battlefield directly to its owner's graveyard. A player can't sacrifice something
that isn't a permanent, or something that's a permanent they don't control." CR 701.13a:
"To exile an object, move it to the exile zone from wherever it is." CR 101.4: "If multiple
players would make choices and/or take actions at the same time, the active player (...)
makes any choices required, then the next player in turn order (...)", with its example
"Each player sacrifices a creature." CR 115.10: "Spells and abilities can affect objects and
players they don't target. In general, those objects and players aren't chosen until the
spell or ability resolves."

### Item 1: the measurement (before anything was built)

`measure.py` walks every card the bulk holds (35,454, `CardPool.by_name`) and takes every
effect that moves a permanent off the battlefield by another verb than sacrifice (phase's
`ChangeZone` / `ChangeZoneAll` to a zone other than the battlefield, `Bounce`, `BounceAll`,
`PutAtLibraryPosition`, `PutOnTopOrBottom`) where the record says a player moves a permanent
they control and pick: a selection on resolution of the scoped or triggering player's
permanents (`deaths._picked_on_resolution`), a filter the wrapper's scoped player chooses
from (`deaths._chosen_by_a_scoped_player`), a player `actor` on the node, a filter with no
controller chosen on resolution under a player scope, or a move of what a `TargetOnly` the
scoped players choose on resolution named. Each is joined to the card's counted leave links
and read on the three boards as built and as the sacrifice form of the same sentence (a probe
in memory, `dataclasses.replace`: route `sacrifice`, `each_player` where every player of an
opponent or every-player scope makes it, `whose` `theirs` for opponents, `either` for every
player or a vote label). A text cross-check of the oracle text (in the script only) listed
the cards the structure did not take, sorted by hand. Phasing out is no leave (CR 702.26d: "The phasing
event doesn't actually cause a permanent to change zones or control"): no card has a player
phase out a permanent they pick; Disciple of Caelus Nin's `PhaseOut` (of the
permanents not chosen) has no leave link.

Commander, "yours" / "theirs" / "any", as built → the sacrifice form of the same sentence
(limited and Brawl in `item1/table-by-shape-09ce6592.txt`):

| shape | cards | link today | examples (Commander) |
|---|---|---|---|
| 1 each opponent moves one of their own | 4 | one take; Olórin either, the others theirs | Olórin's Searing Light 0.639 / 0.770 / 0.784 → 0 / 1.832 / 1.832; Sothera, the Supervoid 0 / 1.585 → 0 / 3.871; Gilded Ambusher's link 0 / 0.386 → 0 / 0.667; Dispersal 0 / 0.189 → 0 / 0.411 |
| 2 each player moves one of their own | 3 | one take, either | Curfew 0.856 / 0.783 / 0.856 → 0.619 / 1.863 / 2.483; Words of Wind 1.226 / 0.331 / 0.334 → 1.226 / 0.813 / 2.039; Foreboding Steamboat 0.723 / 0.763 / 0.809 → 0.523 / 1.526 / 2.050 (one each; its text says two) |
| 3 each foe (a friend-or-foe label: can be you) | 1 | one take, either | Zndrsplt's Judgment 0.837 / 0.766 / 0.837 → 0.606 / 1.822 / 2.428 |
| 4 target opponent moves one of their own | 6 | one take, either | Strategic Betrayal 0.865 / 0.791 / 0.865 → 0 / 0.865 / 0.865; Blot Out, End of the Hunt, Debt to the Kami, Doomfall, Azula, Cunning Usurper alike |
| 5 a target or chosen player (can be you) | 3 | one take, either | Linessa, Zephyr Mage's grandeur, Multiple Choice, This Is How It Ends ("they shuffle another creature they own"): theirs 0.770 → 0.841, yours 0.841 → 0.609 |
| 6 that player, on each player's upkeep | 3 | the active player's, read by share already | Sunken Hope, Blood Clock, Umbilicus: equal |
| 7 that player, on one player's event | 1 | one take, theirs | Blizzard Specter: equal |
| not the shape | 7 | | "For each player, exile up to one target ... that player controls" (Battle at the Helvault, Unexplained Absence, Vault 13: Dweller's Journey: you pick each player's); the owner or controller of what you name (Livio, Oathsworn Sentinel, Inferno Hellion, Living Library); a move of all (The Great Aurora) |
| no leave link | | | Summon: Valefor's chapter I ("Each opponent chooses a creature with the greatest mana value among creatures they control. Return those creatures to their owners' hands."): a `Bounce` of a `TrackedSet` after a `TargetOnly` with no leave link; Teferi, Temporal Pilgrim's −12, an `Unimplemented`; lands only (Mana Breach, Overburden, Confounding Conundrum, Planar Overlay) and Debt to the Kami's and Early Winter's enchantment modes name no creature |
| legal nowhere (listed, not counted) | 5 | | Tradewind Rider Avatar, Yet Another Night in Vegas, Grand Ossuary, Bounce Chamber, Oni of Wild Places Avatar |

What the reads differ in. The side: every move in shapes 1 (Olórin's Searing Light) and 4
reads either side, so "yours" counts a creature of yours the text never moves. The count:
shapes 1 to 3 read one take where each player named gives one up (Commander's three
opponents: per use 0.915 → 2.18 on Olórin's link). The read of each such use is the edict's
(`impact._edict_takes`: no kill level, timed for one opponent and the others at the pooled
share), so the sacrifice form's "yours" of an every-player move falls (Curfew 0.856 → 0.619:
your own creature at the spread of your boards, as "Each player sacrifices a creature" reads
it, not aimed). Shape 4's "theirs" differs too (0.791 → 0.865 on Strategic Betrayal: the
target-opponent edict reads one creature whenever the opponent has one, no kill level).
