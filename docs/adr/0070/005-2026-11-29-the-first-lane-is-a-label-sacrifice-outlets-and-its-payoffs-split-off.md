## Amendment, 2026-11-29: the first lane is a label (sacrifice outlets), and its payoffs split off

Dan's rulings of the fourth grilling: a lane is deleted only after what its text bridges
caught is read from structure, so no card is lost, with a ledger row for a single card's
oddity; and the sacrifice key, which mixed makers with payoffs, splits in two.

**Read from structure first.** phase types these sacrifices and nothing read them: one
paid as an alternative cost (CR 118.9: the Flares, Demon of Death's Gate, Fireblast's two
Mountains) and one that is a keyword's cost (Cabal Therapy's "Flashback—Sacrifice a
creature", Gift of Doom's morph, Phyrexian Soulgorger's cumulative upkeep; ward's cost is
the targeting player's and stays out). The crosswalk decorates each as a cost concept, so
every lane sees it. The links also read a keyword's sacrifice where the card hands the
keyword out: casualty given to spells you cast (Anhelo, the Painter), devour on a token
the card makes (Dragon Broodmother), and a devour phase left unparsed (Thromok the
Insatiable, through the recovery stage's concept).

**The label.** `labels.makes_you_sacrifice`: a link by sacrifice of another permanent of
yours, not only tokens the card made, and of something other than lands alone. Forced
sacrifices (Lord of the Pit), keyword sacrifices, the end-step sacrifice of a creature the
card lends you and sacrifices in abilities the card hands out are in: membership is the
strict reading, and how much one matters is the impact number's question. The lane
`_sacrifice_outlets` emits the key where the label holds, and its hand code is deleted.

**The payoffs' own key.** `sacrifice_payoffs|you|` (`labels.pays_off_your_sacrifice`): a
trigger that waits for a sacrifice of yours. The two keys share one spec, so either half
opens the sacrifice avenue; a reader that wants makers reads outlets, and the theme reads
both.

**A sacrificed "it" is three texts in one node.** phase writes "its controller sacrifices
it" (Arcum Dagsson), "sacrifice it" (Slave of Bolas) and a "sacrifice this creature" it
binds to the ability's target (Heart Wolf) as the same `Sacrifice` of `ParentTarget`. The
rules tell them apart: a player sacrifices only a permanent they control (CR 701.21a), so
"sacrifice it" is yours or nothing, and "its controller sacrifices it" is whoever controls
it. The recovery stage marks which the text says (`clause_grammar.sacrificed_it_reading`,
`ConceptNode.sacrificed_it`), as it marks a mass effect phase types as a targeted one,
and a retirement canary fails once phase tells them apart itself.

**Measured.** Over Commander-legal nonland cards the outlet key goes from 1,129 cards to
1,153 (the label's 1,151 and two ledger rows: Plumb the Forbidden, whose sacrifice phase
types with no subject, and Start // Finish, whose second half phase has no record of).
82 payoffs and 17 sacrifices another player makes leave; 59 forced, 21 keyword, 16
end-step and 15 handed-out sacrifices join. 124 cards hold the payoff key, 42 of them both.
Each moved card has its reason in
`~/mtg/tuner-work/cause-graph/families/outlet-differences.md`.

**Not done.** The card sacrificing only itself (`sacrifice_outlets|you|self`) is still a
hand walk. `links.deaths` imports `lanes._shared` for who sacrifices, so the two lanes
import the labels lazily. The edict, removal, board-wipe and blink lanes come next, in
that order.
