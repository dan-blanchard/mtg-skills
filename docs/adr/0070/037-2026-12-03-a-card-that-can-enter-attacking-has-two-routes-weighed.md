## Amendment, 2026-12-03: a card that can enter attacking has two routes, weighed

**The fault.** The summoning-sickness amendment let a trigger on a card's own combat damage to a
player skip the wait on a card with ninjutsu, commander ninjutsu or sneak, on the ground that
its controller picks the route and a free choice reads the outcome best for the thing counted
(`drafts/rules-audit-2026-12-03.md`, section 1). The mechanics hold: such a creature "enters the
battlefield as an unblocked creature" when put onto it attacking during the declare blockers
step (CR 508.4d) and can deal combat damage that turn; it is "attacking" but "for the purposes
of trigger events and effects, they never 'attacked'" (CR 508.4), so "Whenever [a creature]
attacks" abilities "won't trigger if a creature is put onto the battlefield attacking" (CR
508.3a). The route is not free. CR 702.49a: "'Ninjutsu [cost]' means '[Cost], Reveal this card
from your hand, Return an unblocked attacking creature you control to its owner's hand: Put this
card onto the battlefield from your hand tapped and attacking.'" CR 702.49d gives commander
ninjutsu the same cost from the hand or the command zone, and CR 702.190a gives sneak "paying
[cost] and returning an unblocked creature you control to its owner's hand rather than paying
this spell's mana cost". The number also mixed two routes: the hard cast's arrival (its mana
value, where CR 302.6 holds) with the ninjutsu route's no-wait reading.

**The ruling** (the owner, 2026-12-03): weigh the two routes as a kicker is weighed. The
route's cost is one the board does not price, so it is paid at the board's one condition value
(`Board.conditional`, 0.70, read from the board): a use that needs the card's combat damage to a
player reads condition value × its reading with no wait + (1 − condition value) × its reading
that waits as any hard-cast creature's does, in every number that reads the wait.

**Built at the link.** `deaths.wait_skipped_by` says, for a trigger on the card's own combat
damage to a player (`_DAMAGE_TO_A_PLAYER`; renown too) of a card that can enter attacking by its
own ability (`card_alt_costs`: ninjutsu, commander ninjutsu, sneak), what the other route costs
(`RETURNS_AN_UNBLOCKED_ATTACKER`); `needs_its_attack` no longer exempts the use, so it waits on
the hard cast (`sick`). The use facts carry it (`deaths.event_facts`' `skip_wait`, on
`DeathLink`, `ManaLink` and `BodyLink`); the card-draw link reads it off its own unit
(`draw_impact._skip_wait`, since `draws.py` was being changed on another branch). One read
weighs: `impact.wait_routes` gives a link's routes, the link with no wait at the condition value
and itself at the rest, and each number reads the link as its routes' values at their weights at
its per-link entry (`impact.card_link_impact`, `bodies`, `mana_impact.link_mana`,
`draw_impact.link_draws`), each route with its own count-once ceiling. A trigger on the card's
attack still waits on both routes. **Carried:** the route's own arrival (its cost and timing:
cast for its ninjutsu or sneak cost on a turn with an unblocked attacker) is not read; both
routes take the card's own, the hard cast's.

**What moved** (`~/mtg/tuner-work/cause-graph/impact/slice-ninjutsu-routes/`: `pool.py` over
every Commander-legal card on the three boards against 7a2bf757, `compare.py` against the
audit's two readings re-run on the branch's starting source, `before-asis.json` and
`before-noexempt.json`): exactly the audit's 14 cards, each down and equal to the weighed sum of
its two readings within 0.0001 (the readings' rounding): Ninja of the Deep Hours 0.5761 / 0.8011
/ 0.7714 cards to 0.5086 / 0.7297 / 0.6921 (limited / Brawl / Commander), Throat Slitter 0.4128 /
0.4540 / 0.7424 removals to 0.3611 / 0.4112 / 0.6642, Oroku Saki, Shredder Rising 0.6796 /
0.8952 / 0.8144 cards to 0.6082 / 0.8166 / 0.7335; the removal number on Dokuchi Silencer and
Mistblade Shinobi, the your-side removal number on Biting-Palm Ninja, `bodies` on Dark Leo &
Shredder, Mist-Syndicate Naga and Moonblade Shinobi, cards on Higure, the Still Wind, Karai,
Future of the Foot, Moon-Circuit Hacker, Nashi, Moon Sage's Scion and Spring-Leaf Avenger. No
card crosses the removal or the wipe row's line; no signal key, label or `card_classify` answer
changes. A card whose trigger is on another Ninja's damage (Yuriko, the Tiger's Shadow) has one
route and does not move.

**Left** (backlog): whether the board's combat shares (an attack on 0.42 of a creature's turns,
blocked 0.25 of the time) could price "an unblocked attacker" as a supply in place of the
condition value; the route's own arrival; and Karai, Future of the Foot, whose "If her sneak cost
was paid this turn, instead return that card to the battlefield" is an "instead" on the route
itself, whose arms the number weighs at the condition value on either route (the ruling does
not settle it, so it is left as it is).
