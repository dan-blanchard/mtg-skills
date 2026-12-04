## Amendment, 2026-12-03: what a use is worth, four leftovers

Four small causes the last three reviews left (`drafts/review-one-off-timing.md` Q1 and Q3,
`drafts/review-slice-sickness.md` F5, `drafts/review-slice-2c.md` finding 7), one commit each,
none a ruling: each follows from the rules, the card's text or a standing ruling. Scripts and
outputs: `~/mtg/tuner-work/cause-graph/impact/slice-worth-leftovers/` (`pool.py` and
`compare.py`: every Commander-legal card on the three boards against the commit before, each
mover checked against its cause's structural tag; `handwork.py`: the tests' hand values from the
inputs alone).

**An optional activation is never worth less than nothing.** The mana number nets what a use
spends against what it makes over the turns left (`mana_impact._each_use`), so a late use of
Oashra Cultivator ("{2}{G}, {T}, Sacrifice this creature: Search your library for a basic land
card, put it onto the battlefield tapped") was worth 2.884 mana on turn 3 and -0.331 on turn 7.
Activating is its controller's choice (CR 117.1b: "A player may activate an activated ability
any time they have priority"), as is an optional trigger's (CR 603.5: "The choice is made when
the ability resolves"), and the standing ruling reads a free choice at the outcome best for the
thing counted: a player does not make a use that loses mana. So a use its controller chooses (an
activated or loyalty ability, a granted one, or a trigger they may decline: the new link fact
`ManaLink.optional`, an optional trigger or an optional instruction of theirs at or before the
mana instruction, "you may sacrifice another creature. If you do, add …" — Fire Lord Ozai) is
worth at least what declining it leaves, turn by turn (`mana_impact.chooses`, `_declined`): 0,
save for a land's ability that taps it, whose worth is already past the land drop, so declining
leaves the land's best other use of the same tap that asks nothing more and is there every turn
("{T}: Add {C}", 0 — Nykthos, Shrine to Nyx), or a land that makes nothing, minus the drop, where
it has none (Cabal Coffers: "{2}, {T}: Add {B} for each Swamp you control"; fix round 1 of the
review, `drafts/review-worth-leftovers.md` finding 1). A token a land's ability makes by tapping
the land spends that tap, so its worth too is past the land drop, as the land's own mana is
(`mana_impact._land_drop`; older than the floor, which turned the omission into value): The Great
Mound ("{T}: Add {C}. {3}, {T}: Create a tapped Vibranium token …") reads 0.0660 / 0 / 0.7969 and
Hall of Tagsin 0 on every board, the review's hand values; a use they do not choose (a
mandatory trigger, a spell's own cost: Culling Ritual) keeps its sign. 208 / 208 / 207 cards
(limited / Brawl / Commander) carry a chosen use on a turn it would lose mana, none an optional
trigger. The mana number rises on 46 / 46 / 47 of them and moves nothing else; of the rest, 158 /
158 / 156 read 0 either way (a fetch land's tapped land is worth less than the land it gives
up), and in 4 another way of the same ability or card is the larger (Pyramid of the Pantheon,
Genesis Device, Savvy Profiteer, Careful Cultivation). Oashra Cultivator reads 1.0916 / 1.1834 /
1.5053 (signed 0.9656 / 1.1165 / 1.4177): the review's positive part after the one-off slice,
whose 1.0953 before it means the slice, floored, lowers it. The largest riser is Nykthos,
Shrine to Nyx (3.165 to 6.415 on Commander), a counted ability whose early uses cost more than
they made and are declined for its free {C}. As first built the slice also raised Cabal Coffers
(8.860 to 10.804) and The Great Mound (0 to 3.470), which was overstatement, not value (the
review's finding 1): the floor at 0 sat past the land drop, so it read Coffers declined as a
land as good as a basic, and The Great Mound's token use took off none of the {C} its tap gives
up. Since fix round 1 (`~/mtg/tuner-work/cause-graph/impact/slice-worth-leftovers-fix1/`) they
rise only to 9.066 and 0.797, the review's hand values; against the commit before the slice the
floor now moves 41 / 40 / 41 cards (the five depletion lands, The Great Mound on Brawl and Hall
of Tagsin on Commander back where they were). A Lander's own use
("{2}, {T}, Sacrifice this token: …", the text CR 111.10u gives the token) is an activated
ability, its controller's choice (CR 117.1b) even where the trigger that made the token is
mandatory, so it too is worth no less than leaving the token unused, 0 (fix round 1): Galactic
Wayfarer, whose enters trigger is mandatory, reads 1.7379 / 2.2751 / 3.0655 (signed 1.7129 /
2.2653 / 3.0542); 19 cards make a Lander, each up by at most 0.052.

**A token that leaves with its maker lasts as long as its maker.** The one-off slice gave every
lasting mana token a noncreature token's stay from the turn it is made, which Horned
Stoneseeker's text does not support: "When this creature enters, create a tapped Powerstone
token. … When this creature leaves the battlefield, sacrifice a Powerstone." Where the card's
own text removes the token it made as the card leaves, read off the tree through the shared
leave walk (`deaths.leave_links`: a trigger on the card's own leaving, of a permanent of yours,
as an effect that does not bring it back, whose types and narrowing the token meets), the new
link fact `ManaLink.leaves_with_maker` says so and the token's lasting mana reads the card's own
stay from the turn it is made (`mana_impact._lasting`'s `mana_value`: on limited the per-copy
stay of a card of that class and mana value cast on that turn). Horned Stoneseeker is the one
card with the structure among lasting mana tokens: 2.8396 / 2.9738 / 3.4130 to 1.9390 / 2.3376 /
1.9255 (down: a creature leaves sooner than an artifact token). In any number three cards have
it: Day of the Dragons ("sacrifice all Dragons you control") and Greed's Gambit ("sacrifice three
creatures", which names no token) make creature tokens, whose stay no number reads (`bodies`
counts the tokens made); so does Shaun, Father of Synths ("When Shaun leaves the battlefield,
exile all Synth tokens you control"), on which the check, run in fix round 1, reads a Synth
artifact creature token as leaving with it. Nothing else moves. Left: a token made later than the card arrives
would read the stay of a card cast on that turn, not the rest of the card's own stay (no card
has the structure today).

**A supply caps a trigger's rate; it does not multiply it.** On a sacrifice for mana or for a
land the mana number used a link at half the rate creatures arrive (Dan's decisions of
2026-11-30, "Half the arriving creatures"), multiplying whatever `use_turns` gave. For an
activation that is its rate: it has none of its own (Ashnod's Altar, "Sacrifice a creature: Add
{C}{C}", unchanged at 1.8916 / 2.7709 / 5.0170). A trigger has one, and multiplying the two read
Fire Lord Ozai ("Whenever Fire Lord Ozai attacks, you may sacrifice another creature. If you do,
add …") at the attack rate times the supply, 0.42 × 0.28 a turn on limited. The supply of
creatures to give up caps a trigger's own rate instead, as it caps the same sacrifice everywhere
else: `use_turns`' new `cap`, no more than that many uses a turn, which the mana number passes
for a trigger (`mana_impact.uses`). Ozai's repeating reading is min(0.42, 0.28) a turn, 0.5197
uses on limited, under its once reading 0.5706; on Brawl and Commander the capped reading
(0.7912, 1.1347) is above once, which the ceiling keeps. Its mana number rises from 0.2183 /
0.3323 / 0.6241 to 0.5197 / 0.6220 / 0.6746. Ozai is the one card in the pool with the structure
(a repeating trigger giving up creatures for mana or a land); nothing else moves. Left: on the
turn a creature that can't attack yet arrives, a trigger its block sets off as well is weighed by
that turn's share before the cap, not after (no card has both today).

**`bodies` reads the combat rate for a combat event.** The token count passed no rate for a
trigger on the card's own combat, so it read the stated `Board.event_rate` (0.5) where the
removal and card-draw numbers read the measured one (`Board.combat_rate`, E20): Koma,
World-Eater ("Whenever Koma deals combat damage to a player, create four 3/3 …") read 58.7% above
the hand value. One read of a combat event's rate for every number: `bodies` passes
`board.combat_rate(body.combat)`, as `uses_by_turn` does. 37 cards make creature tokens on their
own combat; `bodies` moves on 35 / 36 / 35 of them (Kathari Bomber's trigger sacrifices it, a
one-off every number counts once with no rate; Misfortune Teller's enters token is its larger
link on limited and Commander), 32 / 33 / 32 down (combat damage to a player 0.42 × 0.75 = 0.315 a turn,
a block 0.10) and 3 up (an attack or block, min(1, 0.42 + 0.10) = 0.52: Elder Gargaroth, Jedit
Ojanen of Efrava, The Restoration of Eiganjo's Architect of Restoration). Koma, World-Eater reads
0.9199 / 1.5666 / 1.6452 (1.4601 / 2.4867 / 2.6114 before), the review's hand value. No other
number moves. `bodies` has two readers outside `_analysis/links/`: `need_reads.death_impact`
adds it to a commander's death need whose page takes tokens as bodies (121 such needs among
3,790 commanders; on the 36 movers 4,235 of 4,356 cells change, each by exactly the card's
`bodies` change on the Commander board), and `impact()` reads it as a cap for a link waiting for
creatures its own tokens are (`watched_made`: 4 cards, none a mover, none changes).
