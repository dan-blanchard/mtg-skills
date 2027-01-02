# Card fit is derived from causes and waits, one event family at a time

A lane says "these cards do X" and a serve table says "this lane wants cards from that
set". Both are hand-written per key (393 served keys, 305 lane functions), and 75 of
182 recent fixes moved a card across one of those boundaries. The commander-need read
(ADR-0061) derives what a commander waits for and hand-wrote what supplies it, for
about 20 of phase's 115 trigger kinds. A commander that waits for a creature dying was
fed `sacrifice_outlets`, `edict_makers` and the token makers, whoever's creature it
watched: Toxrill, the Corrosive, which watches creatures you don't control, was offered
your own sacrifice outlets and tokens.

The 2026-11-27 exploration (`docs/plans/cause-graph-exploration-2026-11-27.md`) built
the supply side for one family, "a creature dies", from the trees: a table of rules
steps and phase effect names, no card names. It reached about 97% of the lanes' true
members, and what it added were rules-true links the lanes had dropped as relevance
calls.

**Decision** (Dan, grilled 2026-11-28):

1. **A card's fit with another card is a link.** One card's instruction causes an
   event another card's trigger waits for. Links are read from the trees by shared
   reads and a table of rules steps, each row one rule checked with `rules-lookup`.
   `mtg_utils/_analysis/links/` holds them, one module per event family.
2. **A link carries facts, never a verdict**: the route and its rule, certain or
   needing a big enough number, whose object, one or all, cost or effect, how it is
   delivered, repeatable. No card is ruled in or out of a family. Phase's effect
   vocabulary is closed, so a family's tables are gated on it: every effect is a route,
   is known to make the event by a route not yet read, or is known not to. A new phase
   effect fails the test until someone classifies it.
3. **Relevance is a condition on facts.** Where a consumer needs fewer cards than the
   family holds, it says so as a condition on a link's facts ("repeatable", "certain"),
   never as a card name. Dan's past rulings on a lane become such conditions when the
   lane moves; one that will not fit goes back to him.
4. **The end state is lanes as labels.** Membership moves to links one family at a
   time. A lane's name stays, as a label computed from link facts, and its hand-written
   code is deleted in the commit that moves it.
5. **A family ships on correctness.** A link ships when the rules say it is true and
   every difference from what it replaces is explained. The upgrade guides' scores are
   reported with it and never block. A family stops and comes back to Dan if more than
   about 5% of its members need an exception over the definition (not a parse fault),
   or if it needs more hand-written rows than it deletes.
6. **Order among links is stated, not fitted**: a repeatable link before a one-shot
   one, a link that reaches every creature before one that reaches one, a cheaper card
   before a dearer one, with today's play-rate and card-quality blend inside a tier.

## The first family: a creature dies (CR 700.4)

`links/deaths.py`. Six routes, each ending in "is put into a graveyard from the
battlefield": destroy (CR 701.8a), sacrifice (CR 701.21a), a direct move, lethal damage
(CR 704.5g), a fight (CR 701.14a) and toughness 0 or less (CR 704.5f). The first three
are certain; the last three need a big enough number. Fifteen phase effects map to a
route; four keywords carry a sacrifice in their own rule (exploit CR 702.110a, devour
CR 702.82a, casualty CR 702.153a, bargain CR 702.166a); 22 effects can kill by a route
not read yet and are listed as such; 204 cannot. A wait is a trigger watching a death
or a sacrifice, with whose creature it watches. `feeds(link, wait)` is the one test: a
destroyed creature was not sacrificed; a creature of yours has to die for a wait that
watches yours.

**Step 1, shipped here: the commander's death need.** `commander_need` builds a "dies",
"sacrificed" or "exploited" need from the trigger's own waits:

- A card **supplies** the need when one of its links feeds the wait for certain and
  repeatably. Three conditions on facts narrow that, each the read's own line:
  a link that kills only when a number is big enough, or when another player chooses,
  is no supplier; where a creature of yours has to die, a link you would have to aim
  at your own creature is none either (a sacrifice and a link that reaches every
  creature are); and a card that kills itself for certain counts as a body that needs
  no outlet, where the wait could be watching that card (not a token-only wait, CR
  111.1; not another creature type).
- A need is named for whose creature it watches ("creatures that dies", "opponents'
  creatures dying", "the commander dying"), so a commander with two death triggers has
  two needs.
- Any other feeding link makes the card a **weak supplier** (`Need.weak`): on the
  need's page after the suppliers, counted nowhere else (not in the broad line, not in
  what the deck has, not by `satisfies`).
- The page leads with the stated order (`Need.strength`, the tuner's `_lead`).
- Bodies to kill, the token makers, are still read off their keys, and only where the
  wait watches creatures of yours and not only nontoken ones (any token, whatever its
  creature type). A card that makes the objects another card's cost
  or filter needs is a second kind of link, not built.

Step 2, not in this commit: the family's lanes (sacrifice outlets, edicts, removal,
board wipes) become labels over the links.

## Measured

- **The read against its prototype** (32,573 Commander-legal cards): the same links and
  waits on 31,485 cards. The other 1,088 fall into eight classes, and in each the
  shipped read is the rules-true one: an ability whose own cost sacrifices its card
  does not repeat (368; CR 701.21a, CR 113.6); a destroy or damage that names no
  controller can hit either side (332); who sacrifices is read per player, so "target
  opponent sacrifices" is an opponent's creature (109; CR 701.21a); a counted "-1/-1
  for each Swamp" is a toughness reduction (64); creature types come from CR 205.3m
  (78); a Saga chapter does not repeat (66; CR 715.2b); a sacrifice another player
  decides is not certain (15); an Equipment's creature is yours and an Aura's follows
  its enchant restriction (87; CR 702.6a, CR 303.4a).
- **The need against the table it replaces** (34,858 Commander-legal nonland cards):

  | commander's wait | old table | suppliers now | in both | weak now |
  |---|---|---|---|---|
  | another creature you control dies (Meren of Clan Nel Toth) | 4,774 | 4,365 | 3,936 | 3,633 |
  | a creature token dies (Grismold, the Dreadsower) | 4,774 | 3,768 | 3,560 | 3,883 |
  | a creature you don't control dies (Toxrill, the Corrosive) | 4,774 | 323 | 144 | 3,816 |
  | the commander itself dies (Kokusho, the Evening Star) | 4,774 | 725 | 656 | 3,820 |
  | an opponent sacrifices a creature (Legate Lanius, Caesar's Ace) | 4,774 | 111 | 108 | 206 |

  The old table was one set for every wait. For Meren, the 838 cards only the old table
  held: 385 feed it once and are weak now; 182 never sacrifice a creature (the lane is
  wider than this event: artifacts, lands, payoffs); 120 make only opponents sacrifice;
  31 kill only when a number is big enough or another player decides; 117 mention a
  creature sacrifice with no link, mostly cards that only reward a sacrifice, with
  about fifteen real gaps (alternative costs and back-references, each a one-shot).
  The 429 cards only the links supply: 360 sacrifice or destroy themselves by a
  trigger or a cost, the same kind of card as the self-sacrificers the old table held;
  the rest reach every creature or sacrifice a creature of yours by a trigger. No
  difference was a dispute over the definition.
- **The upgrade guides** (reported, not a gate; baseline N36, run N39): 53 of 55 precon
  tunes are identical.
  - Dance of the Elements (Ashling, the Limitless: "Whenever you sacrifice a nontoken
    Elemental") went from 6 guide adds to 10. Its page now offers the Elementals that
    sacrifice themselves (evoke, CR 702.74a): Grief, Solitude and Subtlety were won,
    with Ashling's Command, Roaming Throne and Ygra, Eater of All; Cavalier of Night
    and Rottenmouth Viper were lost.
  - Fae Dominion (Tegwyll, Duke of Splendor) went from 7 guide adds to 6 (Kindred
    Discovery lost) and its plan line from 17 to 14. Its death need used to be
    broad (over a tenth of its pool under the old table) and opened no page; the
    suppliers alone are under the line, so the page opens and takes four adds
    (Viscera Seer among them).
  - Totals: the 25, 727 swaps / 342 guide cuts / 120 guide adds (121 before), plan
    496 (499); held-out 20, 562 / 264 / 115 (111), plan 412 unchanged; the fresh ten
    unchanged.

## Amendments

Each amendment is its own file under [`0070/`](0070/), in the order it was written. A new
amendment is a new file there, named `YYYY-MM-DD-<title>.md` and opening with its
`## Amendment, <date>: <title>` heading; code and docs refer to an amendment by that title.
The files numbered `001` to `046` are this ADR's text as it stood on 2026-12-04, moved
unchanged (joined in order they are byte for byte the old section).

- 2026-11-28: [the rules gate, Dan's rulings on suppliers, the engine as a check](0070/001-2026-11-28-the-rules-gate-dan-s-rulings-on-suppliers-the-engine-as-a-check.md)
- 2026-11-28: [one read for "a permanent leaves the battlefield", and labels over it](0070/002-2026-11-28-one-read-for-a-permanent-leaves-the-battlefield-and-labels-over-it.md)
- 2026-11-28: [the impact number](0070/003-2026-11-28-the-impact-number.md)
- 2026-11-28: [the removal row is a floor in events, and each format has its board](0070/004-2026-11-28-the-removal-row-is-a-floor-in-events-and-each-format-has-its-board.md)
- 2026-11-29: [the first lane is a label (sacrifice outlets), and its payoffs split off](0070/005-2026-11-29-the-first-lane-is-a-label-sacrifice-outlets-and-its-payoffs-split-off.md)
- 2026-11-29: [what the reviews found, and review as a standing step](0070/006-2026-11-29-what-the-reviews-found-and-review-as-a-standing-step.md)
- 2026-11-29: [the combat shares and the engine's creature stay, measured (E20)](0070/007-2026-11-29-the-combat-shares-and-the-engine-s-creature-stay-measured-e20.md)
- 2026-11-30: [the mana number (E21)](0070/008-2026-11-30-the-mana-number-e21.md)
- 2026-11-30: [two faults of the removal number, and landfall](0070/009-2026-11-30-two-faults-of-the-removal-number-and-landfall.md)
- 2026-12-01: [what the review of the measured values found, who picks the moment, the removal line as a share of a plain kill, decision 3 on hold](0070/010-2026-12-01-what-the-review-of-the-measured-values-found-who-picks-the-moment-the.md)
- 2026-12-01: [Dan's decisions of 2026-11-30 on the third review's measurements](0070/011-2026-12-01-dan-s-decisions-of-2026-11-30-on-the-third-review-s-measurements.md)
- 2026-12-01: [the fourth review's fixes](0070/012-2026-12-01-the-fourth-review-s-fixes.md)
- 2026-12-01: [narrowed timed kills, measured by kind](0070/013-2026-12-01-narrowed-timed-kills-measured-by-kind.md)
- 2026-12-01: [the fifth review's fixes (arrival pending)](0070/014-2026-12-01-the-fifth-review-s-fixes-arrival-pending.md)
- 2026-12-01: [unmeasured narrowings on the curve (Dan's ruling on M7)](0070/015-2026-12-01-unmeasured-narrowings-on-the-curve-dan-s-ruling-on-m7.md)
- 2026-12-01: [the sixth review's fixes](0070/016-2026-12-01-the-sixth-review-s-fixes.md)
- 2026-12-01: [measured presence for identity kinds, and the arrival seam](0070/017-2026-12-01-measured-presence-for-identity-kinds-and-the-arrival-seam.md)
- 2026-12-01: [arrival in all three numbers (E29 v1.1), and the use rate finished](0070/018-2026-12-01-arrival-in-all-three-numbers-e29-v1-1-and-the-use-rate-finished.md)
- 2026-12-01: [the arrival round's remaining checks (round 17)](0070/019-2026-12-01-the-arrival-round-s-remaining-checks-round-17.md)
- 2026-12-01: [the seventh review's fixes (arrival read by real cards)](0070/020-2026-12-01-the-seventh-review-s-fixes-arrival-read-by-real-cards.md)
- 2026-12-01: [the eighth review's fixes](0070/021-2026-12-01-the-eighth-review-s-fixes.md)
- 2026-11-30: [the stated values, measured](0070/022-2026-11-30-the-stated-values-measured.md)
- 2026-12-01: [the measured level of a timed kill](0070/023-2026-12-01-the-measured-level-of-a-timed-kill.md)
- 2026-12-01: [the stay per copy (E32)](0070/024-2026-12-01-the-stay-per-copy-e32.md)
- 2026-12-01: [the card family's links](0070/025-2026-12-01-the-card-family-s-links.md)
- 2026-12-02: [the card-draw number](0070/026-2026-12-02-the-card-draw-number.md)
- 2026-12-02: [one general formula for every effect](0070/027-2026-12-02-one-general-formula-for-every-effect.md)
- 2026-12-02: [one value for every condition](0070/028-2026-12-02-one-value-for-every-condition.md)
- 2026-12-02: [how often and when (slice 2a)](0070/029-2026-12-02-how-often-and-when-slice-2a.md)
- 2026-12-02: [a condition is read where the text puts it (slice 2b)](0070/030-2026-12-02-a-condition-is-read-where-the-text-puts-it-slice-2b.md)
- 2026-12-02: [counting once is a ceiling; an optional creature cost is a cost (slice 2c)](0070/031-2026-12-02-counting-once-is-a-ceiling-an-optional-creature-cost-is-a-cost-slice-2.md)
- 2026-12-03: [a ruling reaches its reason, and the terms of an instruction (the seventh grilling)](0070/032-2026-12-03-a-ruling-reaches-its-reason-and-the-terms-of-an-instruction-the-sevent.md)
- 2026-12-03: [the Commander floor's stopgap](0070/033-2026-12-03-the-commander-floor-s-stopgap.md)
- 2026-12-03: [one summoning-sickness read](0070/034-2026-12-03-one-summoning-sickness-read.md)
- 2026-12-03: [a one-off use is counted where its card is still out](0070/035-2026-12-03-a-one-off-use-is-counted-where-its-card-is-still-out.md)
- 2026-12-03: [what a use is worth, four leftovers](0070/036-2026-12-03-what-a-use-is-worth-four-leftovers.md)
- 2026-12-03: [a card that can enter attacking has two routes, weighed](0070/037-2026-12-03-a-card-that-can-enter-attacking-has-two-routes-weighed.md)
- 2026-12-03: [the evening's rulings](0070/038-2026-12-03-the-evening-s-rulings.md)
- 2026-12-03: [two timing leftovers](0070/039-2026-12-03-two-timing-leftovers.md)
- 2026-12-03: [a card has already missed its own upkeep on the turn it arrives](0070/040-2026-12-03-a-card-has-already-missed-its-own-upkeep-on-the-turn-it-arrives.md)
- 2026-12-04: [rulings for the table step](0070/041-2026-12-04-rulings-for-the-table-step.md)
- 2026-12-04: [four more rulings for the table step](0070/042-2026-12-04-four-more-rulings-for-the-table-step.md)
- 2026-12-04: [who gains: the trigger's player and the defending player](0070/043-2026-12-04-who-gains-the-trigger-s-player-and-the-defending-player.md)
- 2026-12-04: [who receives the land, the token or the mana](0070/044-2026-12-04-who-receives-the-land-the-token-or-the-mana.md)
- 2026-12-04: [who gains: every player's own optional wheel](0070/045-2026-12-04-who-gains-every-player-s-own-optional-wheel.md)
- 2026-12-04: [the table step, phase A](0070/046-2026-12-04-the-table-step-phase-a.md)
- 2026-12-04: [two rulings for either/or outcomes](0070/2026-12-04-two-rulings-for-either-or-outcomes.md)
- 2026-12-04: [the table step, B1: a decider who may be the controller](0070/2026-12-04-the-table-step-b1-a-decider-who-may-be-the-controller.md)
- 2026-12-04: [the table step, phase C, part one](0070/2026-12-04-the-table-step-phase-c-part-one.md)
- 2026-12-04: [the table step, phase C, part two](0070/2026-12-04-the-table-step-phase-c-part-two.md)
- 2026-12-04: [the table step, B1-3: the share, turned on](0070/2026-12-04-the-table-step-b1-3-the-share-turned-on.md)
- 2026-12-04: [the table step, phase C, part three](0070/2026-12-04-the-table-step-phase-c-part-three.md)
- 2026-12-05: [the "any" side: each share on its own, added](0070/2026-12-05-the-any-side-each-share-on-its-own.md)
- 2026-12-05: [the table step, phase C, part four](0070/2026-12-05-the-table-step-phase-c-part-four.md)
- 2026-12-05: [a move a player must make of their own permanent is an edict, whatever the verb](0070/2026-12-05-a-forced-move-is-an-edict-whatever-the-verb.md)
- 2026-12-05: [either/or outcomes: the shared fact and the shared weighing](0070/2026-12-05-either-or-outcomes-the-shared-fact-and-weighing.md)
- 2026-12-05: [costs, part one: what a card makes its controller give up on resolution](0070/2026-12-05-costs-part-one-what-is-given-up-on-resolution.md)
- 2026-12-05: [either/or outcomes: each arm its own link, and a random mode](0070/2026-12-05-either-or-outcomes-each-arm-its-own-link.md)
- 2026-12-05: [costs, part two: a cost paid as an ability resolves is priced as an activation cost is](0070/2026-12-05-costs-part-two-priced-as-an-activation-cost-is.md)
- 2026-12-05: [record fixes, part one: a delayed trigger's wait, a gift's delivery, hideaway's key](0070/2026-12-05-record-fixes-part-one.md)
- 2026-12-05: [either/or outcomes: dice, "otherwise", votes and coin flips, weighed](0070/2026-12-05-either-or-outcomes-dice-otherwise-votes-and-flips.md)
- 2026-12-06: [record fixes, part two: eight one-card gaps in the record](0070/2026-12-06-record-fixes-part-two.md)
- 2026-12-06: [either/or outcomes: "instead" and "if you don't", weighed](0070/2026-12-06-either-or-outcomes-instead-and-if-you-dont.md)
- 2026-12-06: [five rulings built: escape, the active player's decision, a card's own exit, a label's never-outcome, a shuffled card](0070/2026-12-06-five-rulings-built.md)
- 2026-12-06: [an optional trigger is no count-once reason](0070/2026-12-06-an-optional-trigger-is-no-count-once-reason.md)
- 2026-12-06: [small fixes, part one: an escape-only trigger, "leaves as it enters", an Equipment's own trigger](0070/2026-12-06-small-fixes-part-one.md)
- 2026-12-06: [a free "you may" and what waits on it](0070/2026-12-06-a-free-you-may-and-what-waits-on-it.md)
- 2026-12-07: [record fixes, part three: one owner per text, and four one-card gaps](0070/2026-12-07-record-fixes-part-three.md)
- 2026-12-07: [costs, part three: a cost the card supplies itself is a delay, and the kinds other rulings price](0070/2026-12-07-costs-part-three-a-delay-and-priced-kinds.md)
- 2026-12-07: [record fixes, part four: outcomes the record lacked, deciders it could not name, and granting conditions](0070/2026-12-07-record-fixes-part-four.md)
- 2026-12-08: [the token links read the record](0070/2026-12-08-the-token-links-read-the-record.md)
- 2026-12-08: [record fixes, part five: whose turn, whose gain, and six more one-card gaps](0070/2026-12-08-record-fixes-part-five.md)
- 2026-12-08: [the token count, slice 0: the machinery, and the rows that move nothing](0070/2026-12-08-the-token-count-the-machinery.md)
- 2026-12-08: [record fixes, part six: a misread exile, a ruled cost, and six more one-card gaps](0070/2026-12-08-record-fixes-part-six.md)
- 2026-12-08: [the token count keeps its event rate (the token yardstick)](0070/2026-12-08-the-token-count-keeps-its-event-rate.md)
- 2026-12-08: [the token count, slice 1: the small rows](0070/2026-12-08-the-token-count-the-small-rows.md)
- 2026-12-08: [the token count, slice 2: the condition rows](0070/2026-12-08-the-token-count-the-condition-rows.md) (with the owner's ruling of 2026-12-09: the token count has no one-use cap)
- 2026-12-10: [the token count, slice 3: the outcome rows](0070/2026-12-10-the-token-count-the-outcome-rows.md)
- 2026-12-10: [the token count, slice 4: a token maker that cannot repeat does not repeat](0070/2026-12-10-the-token-count-makers-that-cannot-repeat.md)
- 2026-12-11: [the token count, slice 5: the costs already ruled (a self-supplied cost is a delay; measured shares)](0070/2026-12-11-the-token-count-the-ruled-costs.md)
- 2026-12-11: [before the edict lane becomes a label: four link misreads fixed at their cause](0070/2026-12-11-four-link-misreads-before-the-edict-label.md)
- 2026-12-11: [the token count, slice 6: a cost in a measured supply, every player's upkeep, and a Saga's chapter at its turn](0070/2026-12-11-the-token-count-supplies-every-upkeep-and-chapters.md)
- 2026-12-11: [the edict lane is a label](0070/2026-12-11-the-edict-lane-is-a-label.md)
- 2026-12-12: [the blocked rows of the token table: the record fixes that release them](0070/2026-12-12-the-token-table-blocked-rows.md)
- 2026-12-12: [the edict walk reads the links](0070/2026-12-12-the-edict-walk-reads-the-links.md)
- 2026-12-12: [the graveyard-fill need reads the links](0070/2026-12-12-the-graveyard-fill-need-reads-the-links.md)
- 2026-12-13: [the removal labels: two facts and a view per key](0070/2026-12-13-the-removal-labels-facts-and-views.md)
- 2026-12-13: [the board-wipe row: a planeswalker's ultimate and a rider are no board wipe](0070/2026-12-13-the-wipe-row-ultimates-and-riders.md)
- 2026-12-13: [before the removal lanes become labels: the link gaps the census found](0070/2026-12-13-link-gaps-before-the-removal-labels.md)
- 2026-12-13: [the removal floor's guard: the tuner's own swaps never make it worse](0070/2026-12-13-the-removal-floors-guard.md)
- 2026-12-13: [the removal row: a planeswalker's ultimate is no removal for the template](0070/2026-12-13-the-removal-row-ultimates.md)
- 2026-12-13: [before the blink lanes become labels: the link gaps the census found](0070/2026-12-13-link-gaps-before-the-blink-labels.md)
- 2026-12-14: [the removal lanes become labels, part one: the two exile keys and the fight key](0070/2026-12-14-the-removal-keys-part-one.md)
- 2026-12-14: [four phase misparses the exile-removal key exposed](0070/2026-12-14-four-misparses-the-exile-key-exposed.md)
- 2026-12-14: [the removal lanes become labels, part two: the land-removal subjects and the bounce key](0070/2026-12-14-the-removal-keys-part-two.md)
- 2026-12-14: [the removal keys' part two: its odd offers fixed at their cause](0070/2026-12-14-the-removal-keys-part-two-odd-offers.md)
- 2026-12-14: [a put from among the milled cards is read as the card says](0070/2026-12-14-a-put-from-among-the-milled-cards.md)
- 2026-12-14: [a put of milled cards is a card leaving your graveyard](0070/2026-12-14-a-put-of-milled-cards-leaves-the-graveyard.md)
- 2026-12-14: [before the removal key switches: the link misreads its recount found](0070/2026-12-14-the-removal-key-misreads.md)
- 2026-12-14: [the blink labels: three facts and a view per key](0070/2026-12-14-the-blink-labels-facts-and-views.md)
- 2026-12-14: [the blink lanes become labels: the maker key and the self-blink key](0070/2026-12-14-the-blink-keys.md)
- 2026-12-14: [the blink family: the floor's oracle-text mark is deleted](0070/2026-12-14-the-blink-floor-mark-is-deleted.md)
- 2026-12-14: [the removal lanes become labels, part three: the removal key](0070/2026-12-14-the-removal-keys-part-three.md)
- 2026-12-14: [the crimes page reads targeting, by the rule](0070/2026-12-14-the-crimes-page-reads-targeting.md)
- 2026-12-14: [the removal preset's toughness arm reads its view](0070/2026-12-14-the-removal-presets-toughness-arm.md)
- 2026-12-14: [four targeted shrinks get their links](0070/2026-12-14-four-targeted-shrinks-get-their-links.md)
- 2026-12-14: [the interaction job read reads the links](0070/2026-12-14-the-interaction-job-read-reads-the-links.md)
- 2026-12-14: [a delayed trigger's check of its own object reaches its link](0070/2026-12-14-a-delayed-triggers-check-of-its-own-object.md)
- 2026-12-14: [an exile returned under your control is removal](0070/2026-12-14-an-exile-returned-under-your-control-is-removal.md)
- 2026-12-14: [the job read's "unconditional": a fight is none](0070/2026-12-14-the-job-reads-unconditional.md)
- 2026-12-14: [before the board-wipe lanes become labels: seven link misreads fixed at their cause](0070/2026-12-14-before-the-board-wipe-lanes-become-labels.md)
- 2026-12-14: [a parked same-name rider is narrowed and sized as the typed one is](0070/2026-12-14-a-parked-same-name-rider-is-narrowed-and-sized.md)
- 2026-12-14: [a sweep of the card's own combat is no board wipe](0070/2026-12-14-a-sweep-of-the-cards-own-combat-is-no-board-wipe.md)
- 2026-12-14: [a same-name rider reads the token share on singleton boards](0070/2026-12-14-a-same-name-rider-reads-the-token-share.md)
- 2026-12-14: ["each player keeps N, the rest go": the kept count and the chooser's side](0070/2026-12-14-each-player-keeps-n.md)
- 2026-12-14: [the board-wipe labels: a view per key](0070/2026-12-14-the-board-wipe-labels-a-view-per-key.md)
- 2026-12-14: [the board-wipe lanes become labels, part one: the mass-bounce and population-shrink keys](0070/2026-12-14-the-board-wipe-keys-part-one.md)
- 2026-12-14: [a card that only removes tokens it made itself removes nothing of anyone's](0070/2026-12-14-own-token-cleanups.md)
- 2026-12-14: [a sweep of one other creature's combat is no board wipe](0070/2026-12-14-one-creatures-combat.md)
- 2026-12-14: [the board-wipe lanes become labels, part two: the mass-removal keys](0070/2026-12-14-the-board-wipe-keys-part-two.md)
- 2026-12-14: [a sweep of a creature type the card itself makes is a cleanup, not a board wipe](0070/2026-12-14-self-type-cleanups.md)
- 2026-12-14: [a kill of one combat's creatures is served as removal](0070/2026-12-14-one-combats-kills-are-removal.md)
- 2026-12-14: [a same-name rider that takes one player's permanents counts one player](0070/2026-12-14-a-riders-one-player.md)
- 2026-12-14: [a same-name rider typed with "other than the target" reads like the others](0070/2026-12-14-distinct-from-beside-the-same-name.md)
- 2026-12-15: [the life family's links](0070/2026-12-15-the-life-familys-links.md)
- 2026-12-15: [a "that player" sweep after a target an opponent controls takes nothing of yours](0070/2026-12-15-that-players-side.md)
- 2026-12-15: [the board-wipe job read's population reads the views](0070/2026-12-15-the-board-wipe-job-reads-population-reads-the-views.md)
- 2026-12-15: [the board-wipe job read scores "each player sacrifices all"](0070/2026-12-15-the-board-wipe-job-read-scores-each-player-sacrifices-all.md)
- 2026-12-15: [a sweep of "one or more colors" is not narrow, and the commander checks read colour](0070/2026-12-15-a-sweep-of-one-or-more-colors-is-not-narrow.md)
- 2026-12-15: [a double-faced card's colours are its front face's, in every read](0070/2026-12-15-a-double-faced-cards-colours-are-its-front-faces.md)
- 2026-12-15: [an adventure card's colours are its creature half's alone](0070/2026-12-15-an-adventure-cards-colours-are-its-creature-halfs.md)
- 2026-12-15: [before the ramp lanes become labels: three small link gaps](0070/2026-12-15-before-the-ramp-lanes-become-labels-three-link-gaps.md)
- 2026-12-15: [a sweep that spares "total power 4 or less" reads what real players lost](0070/2026-12-15-a-power-bound-keep.md)
- 2026-12-15: [link code reads the tree, never a clause's text](0070/2026-12-15-link-code-reads-the-tree.md)
- 2026-12-15: [before the ramp lanes become labels: the parked mana and land clauses](0070/2026-12-15-before-the-ramp-lanes-become-labels-the-parked-clauses.md)
- 2026-12-15: [the life number](0070/2026-12-15-the-life-number.md)
- 2026-12-15: [the counter family's links](0070/2026-12-15-the-counter-familys-links.md)
- 2026-12-15: [the counter links: the review's faults fixed at their cause](0070/2026-12-15-the-counter-links-the-reviews-faults.md)
- 2026-12-15: [the enters family's links](0070/2026-12-15-the-enters-familys-links.md)
- 2026-12-15: [the enter links: the review's faults fixed at their cause](0070/2026-12-15-the-enter-links-the-reviews-faults.md)
- 2026-12-15: [the graveyard-moves family: its links and its number](0070/2026-12-15-the-graveyard-moves-family.md)
- 2026-12-15: [the cost-change family's links](0070/2026-12-15-the-cost-change-familys-links.md)
- 2026-12-15: [the body presence of a creature card](0070/2026-12-15-the-body-presence-of-a-creature-card.md)
- 2026-12-10: [record fixes, part seven: a recovered discard, a keyrune's animation, a Goblin given up, and the facts logged known wrong](0070/2026-12-10-record-fixes-part-seven.md)
- 2026-12-16: [the cost links: the review's faults fixed at their cause](0070/2026-12-16-the-cost-links-the-reviews-faults.md)
- 2026-12-16: [the measured keywords of a creature's body](0070/2026-12-16-the-measured-keywords-of-a-creature-body.md)
- 2026-12-16: [the cost-change number](0070/2026-12-16-the-cost-change-number.md)
- 2026-12-16: [the counterspell number: its inputs and the limited read](0070/2026-12-16-the-counterspell-number-the-limited-read.md)
- 2026-12-16: [haste, the arrival-turn attack](0070/2026-12-16-haste-the-arrival-turn-attack.md)
- 2026-12-16: [the price of a land entering tapped](0070/2026-12-16-the-price-of-a-land-entering-tapped.md)
- 2026-12-16: [haste reads its measured arrival rates](0070/2026-12-16-haste-reads-its-measured-arrival-rates.md)
- 2026-12-16: [the cost-change number reads your own casts as measured](0070/2026-12-16-the-cost-number-reads-your-casts-as-measured.md)
- 2026-12-16: [the arrivals number: the graveyard supply and one-shot reanimation](0070/2026-12-16-the-arrivals-number-one-shot-reanimation.md)
- 2026-12-16: [the count of noncreature removals](0070/2026-12-16-the-count-of-noncreature-removals.md)
- 2026-12-16: [haste on Brawl and Commander: own timing, carried worth](0070/2026-12-16-haste-on-brawl-and-commander-own-timing.md)
- 2026-12-16: [a tapped land is priced as played, and a shock land pays its life](0070/2026-12-16-a-tapped-land-is-priced-as-played-and-a-shock-land-pays-life.md)
- 2026-12-16: [a noncreature removal is held for a target](0070/2026-12-16-a-noncreature-removal-is-held-for-a-target.md)
- 2026-12-16: [mana that had a use: rocks, mana creatures and lands put onto the battlefield](0070/2026-12-16-mana-that-had-a-use-rocks-and-ramp.md)
- 2026-12-16: [the counterspell number lifted](0070/2026-12-16-the-counterspell-number-lifted.md)
- 2026-12-16: [a tapped land's turn one is measured](0070/2026-12-16-a-tapped-lands-turn-one-is-measured.md)
- 2026-12-16: [mana that had a use: tokens and rituals](0070/2026-12-16-mana-that-had-a-use-tokens-and-rituals.md)
- 2026-12-17: [mana that had a use: restricted mana](0070/2026-12-16-mana-that-had-a-use-restricted-mana.md)
- 2026-12-17: [the arrivals number: repeating reanimation](0070/2026-12-16-the-arrivals-number-repeating-reanimation.md)
- 2026-12-17: [the boost links](0070/2026-12-17-the-boost-links.md)
- 2026-12-17: [the protection links](0070/2026-12-17-the-protection-links.md)
- 2026-12-17: [the boost number: +1/+1 counters](0070/2026-12-17-the-boost-number-counters.md)
- 2026-12-17: [the boost number: anthems and lasting keyword grants](0070/2026-12-17-the-boost-number-anthems-and-keyword-grants.md)
- 2026-12-18: [the protection number: a body's own keyword](0070/2026-12-18-the-protection-number-a-bodys-own-keyword.md)
- 2026-12-18: [the boost number: Auras and Equipment](0070/2026-12-18-the-boost-number-auras-and-equipment.md)
- 2026-12-18: [Brawl's game length from the data](0070/2026-12-17-brawl-game-length-from-the-data.md)
- 2026-12-18: [the hold's level fitted to real play](0070/2026-12-17-the-holds-level-fitted-to-real-play.md)
- 2026-12-18: [the boost number: one-turn boosts](0070/2026-12-18-the-boost-number-one-turn-boosts.md)
- 2026-12-18: [the protection number: grants to others](0070/2026-12-18-the-protection-number-grants-to-others.md)
- 2026-12-18: [the count of blinks](0070/2026-12-18-the-blink-events.md)
- 2026-12-18: [the boost number: one-turn boosts delivered by abilities](0070/2026-12-18-the-boost-number-one-turn-boosts-delivered-by-abilities.md)
- 2026-12-18: [the count of taps](0070/2026-12-18-the-tap-events.md)
- 2026-12-18: [the flash ambush: a flash creature's arrival on the opponent's turn](0070/2026-12-18-the-flash-ambush.md)
- 2026-12-18: [the digital draws](0070/2026-12-18-the-digital-draws.md)
- 2026-12-19: [the protection number: one-shot protection instants](0070/2026-12-19-the-protection-number-one-shot-instants.md)
- 2026-12-19: [the parked conjures typed](0070/2026-12-18-the-parked-conjures-typed.md)
- 2026-12-19: [the mill events](0070/2026-12-18-the-mill-events.md)
- 2026-12-19: [the boost number: narrowed groups a card prints](0070/2026-12-18-the-boost-number-narrowed-groups-a-card-prints.md)
- 2026-12-19: [can't be countered: the countered share; ward by the direct figure](0070/2026-12-19-cant-be-countered-and-ward.md)
- 2026-12-19: [extra land plays: the land lead](0070/2026-12-19-extra-land-plays-the-land-lead.md)
- 2026-12-19: [the quick pass: the one condition value](0070/2026-12-19-the-quick-pass-the-one-condition-value.md)
- 2026-12-19: [the quick pass: second casts](0070/2026-12-19-the-quick-pass-second-casts.md)
- 2026-12-19: [the quick pass: an opponent's cards lost](0070/2026-12-19-the-quick-pass-an-opponents-cards-lost.md)
- 2026-12-19: [the quick pass: the arrivals](0070/2026-12-19-the-quick-pass-the-arrivals.md)
- 2026-12-19: [the quick pass: one-turn boosts by rule](0070/2026-12-19-the-quick-pass-one-turn-boosts-by-rule.md)
- 2026-12-19: [the quick pass: bodies no number read](0070/2026-12-19-the-quick-pass-bodies-no-number-read.md)
- 2026-12-19: [the quick pass: lasting boosts on itself and keywords](0070/2026-12-19-the-quick-pass-lasting-boosts-on-itself-and-keywords.md)
- 2026-12-19: [the quick pass: cast locks](0070/2026-12-19-the-quick-pass-cast-locks.md)
- 2026-12-19: [the quick pass: the generic events family](0070/2026-12-19-the-quick-pass-the-generic-events-family.md)
- 2026-12-19: [the quick pass: narrowed and returning counters](0070/2026-12-19-the-quick-pass-narrowed-and-returning-counters.md)
- 2026-12-19: [the quick pass: a card's own cost cut](0070/2026-12-19-the-quick-pass-a-cards-own-cost-cut.md)
- 2026-12-19: [the quick pass: one-shot mana and sweeps](0070/2026-12-19-the-quick-pass-one-shot-mana-and-sweeps.md)
- 2026-12-19: [the quick pass: prowess and the counter verbs](0070/2026-12-19-the-quick-pass-prowess-and-counter-verbs.md)
- 2026-12-19: [the quick pass: locked and blanked creatures](0070/2026-12-19-the-quick-pass-locked-and-blanked-creatures.md)
- 2026-12-19: [the quick pass: counted boosts (the counts the board carries)](0070/2026-12-19-the-quick-pass-counted-boosts.md)
- 2026-12-19: [the quick pass: every lifted link carries its condition](0070/2026-12-19-the-quick-pass-every-lifted-link-carries-its-condition.md)
- 2026-12-19: [a body reads the board's own cast timing](0070/2026-12-19-a-body-reads-the-boards-own-cast-timing.md)
- 2026-12-20: [a walker's turns are shared](0070/2026-12-20-a-walkers-turns-are-shared.md)
- 2026-12-20: [a saved mana that had a use](0070/2026-12-20-a-saved-mana-that-had-a-use.md)
- 2026-12-21: [a choice counts as its best option](0070/2026-12-21-a-choice-counts-as-its-best-option.md)
- 2026-12-21: [one of the exiled cards](0070/2026-12-21-one-of-the-exiled-cards.md)
- 2026-12-22: [a loss you choose is not a loss](0070/2026-12-21-a-loss-you-choose-is-not-a-loss.md)
- 2026-12-22: [bodies with no number](0070/2026-12-21-bodies-with-no-number.md)
- 2026-12-22: [the card's own cast made cheaper](0070/2026-12-21-its-own-cast-made-cheaper.md)
- 2026-12-22: [bodies made, and bodies locked](0070/2026-12-21-bodies-made-and-bodies-locked.md)
- 2026-12-22: [what a card brings](0070/2026-12-22-what-a-card-brings.md)
- 2026-12-22: [one-turn boosts the runs left out](0070/2026-12-22-one-turn-boosts-the-runs-left-out.md)
- 2026-12-22: [the life a counted-kill ambush keeps](0070/2026-12-22-the-life-a-counted-kill-ambush-keeps.md)
- 2026-12-22: [answers of a kind](0070/2026-12-22-answers-of-a-kind.md)
- 2026-12-22: [what grows](0070/2026-12-22-what-grows.md)
- 2026-12-22: [face down, and tapped](0070/2026-12-22-face-down-and-tapped.md)
- 2026-12-22: [saves an ability brings, shield counters and wards paid otherwise](0070/2026-12-22-saves-an-ability-brings-shield-counters-and-wards-paid-otherwise.md)
- 2026-12-22: [answers, the second half](0070/2026-12-22-answers-the-second-half.md)
- 2026-12-22: [whom a boost reaches and when it holds: the chance that you have a kind](0070/2026-12-22-whom-a-boost-reaches-and-when-it-holds.md)
- 2026-12-22: [cards the link code read wrongly](0070/2026-12-22-misread-links.md)
- 2026-12-22: [hard to block, and slow to untap](0070/2026-12-22-hard-to-block-and-slow-to-untap.md)
- 2026-12-22: [whom a boost reaches and when it holds: saddled, kinds that enter, lands by number](0070/2026-12-22-whom-a-boost-reaches-second-half.md)
- 2026-12-22: [sentences the parser parks, typed in the tree](0070/2026-12-22-sentences-the-parser-parks.md)
- 2026-12-22: [sentences the parser parks, the second half; damage by several creatures](0070/2026-12-22-sentences-the-parser-parks-second-half.md)
- 2026-12-22: [one-turn boosts, the other half](0070/2026-12-22-one-turn-boosts-the-other-half.md)
- 2026-12-22: [the creature on the back face](0070/2026-12-22-the-creature-on-the-back-face.md)
- 2026-12-22: [a condition turn by turn, and counted boosts](0070/2026-12-22-a-condition-turn-by-turn-and-counted-boosts.md)
- 2026-12-22: [the long tail, first sweep: twenty small classes of line](0070/2026-12-22-the-long-tail-first-sweep.md)
- 2026-12-22: [the counted inputs of the ways to cast](0070/2026-12-22-the-counted-inputs-of-the-ways-to-cast.md)
- 2026-12-22: [a size by the cards in graveyards](0070/2026-12-22-a-size-by-the-cards-in-graveyards.md)
- 2026-12-22: [a ledger of parked clauses](0070/2026-12-22-a-ledger-of-parked-clauses.md)
- 2026-12-22: [narrowed boosts, and conditions by the counted chance](0070/2026-12-22-narrowed-boosts-and-counted-conditions.md)
- 2026-12-22: [a bestowed casting, and a loss of power](0070/2026-12-22-a-bestowed-casting-and-a-loss-of-power.md)
- 2026-12-22: [a card cast for less comes down earlier](0070/2026-12-22-a-card-cast-for-less-comes-down-earlier.md)
- 2026-12-22: [a permanent that becomes a creature](0070/2026-12-22-a-permanent-that-becomes-a-creature.md)
- 2026-12-22: [a save paid for, a mode, a group and a granted ward](0070/2026-12-22-a-save-paid-for-a-mode-and-a-granted-ward.md)
- 2026-12-22: [a creature put into play has a body](0070/2026-12-22-a-creature-put-into-play-has-a-body.md)
- 2026-12-22: [a creature taken](0070/2026-12-22-a-creature-taken.md)
- 2026-12-22: [a card cast for more is two ways](0070/2026-12-22-a-card-cast-for-more-is-two-ways.md)
- 2026-12-22: [clauses said in words phase knows](0070/2026-12-22-clauses-said-in-words-phase-knows.md)
- 2026-12-22: [the long tail, second sweep: eight small classes of line](0070/2026-12-22-the-long-tail-second-sweep.md)
- 2026-12-22: [one use, one payment](0070/2026-12-22-one-use-one-payment.md)
- 2026-12-22: [on which turn a boost and an attack count](0070/2026-12-22-on-which-turn-a-boost-and-an-attack-count.md)
- 2026-12-22: [what stands beside it](0070/2026-12-22-what-stands-beside-it.md)
- 2026-12-22: [a card with more ways than two](0070/2026-12-22-a-card-with-more-ways-than-two.md)
- 2026-12-22: [a two-faced card's lines by the counted turning](0070/2026-12-22-a-two-faced-cards-lines-by-the-counted-turning.md)
- 2026-12-22: [sentences the parser parks, the third part; a parked clause a read weighs](0070/2026-12-22-sentences-the-parser-parks-third-part.md)
- 2026-12-22: [lands, tokens, artifacts and life given up](0070/2026-12-22-lands-tokens-artifacts-and-life-given-up.md)
- 2026-12-22: [spells cast from a graveyard, counted mills](0070/2026-12-22-spells-cast-from-a-graveyard-counted-mills.md)
- 2026-12-22: [counts and conditions still unread](0070/2026-12-22-counts-and-conditions-still-unread.md)
- 2026-12-22: [energy pays a card's own uses](0070/2026-12-22-energy-pays-a-cards-own-uses.md)
- 2026-12-22: [which attack a later counter reaches](0070/2026-12-22-which-attack-a-later-counter-reaches.md)
- 2026-12-22: [read wrongly without a word](0070/2026-12-22-read-wrongly-without-a-word.md)
- 2026-12-22: [a card paid for by giving something up](0070/2026-12-22-a-card-paid-for-by-giving-something-up.md)
- 2026-12-22: [silent clauses](0070/2026-12-22-silent-clauses.md)
- 2026-12-22: [read wrongly, second part](0070/2026-12-22-read-wrongly-second-part.md)
- 2026-12-22: [what a trigger asks before it is a use](0070/2026-12-22-what-a-trigger-asks-before-it-is-a-use.md)
- 2026-12-22: [wordings that follow a pattern](0070/2026-12-22-wordings-that-follow-a-pattern.md)
- 2026-12-22: [events beside a counted effect](0070/2026-12-22-events-beside-a-counted-effect.md)
- 2026-12-22: [a made token has a size, and what it can do](0070/2026-12-22-a-made-token-has-a-size.md)
- 2026-12-22: [cards for later](0070/2026-12-22-cards-for-later.md)
- 2026-12-22: [a counter on each target, and a walker's own uses](0070/2026-12-22-a-counter-on-each-target-and-a-walkers-own-uses.md)
- 2026-12-22: [read wrongly, third part](0070/2026-12-22-read-wrongly-third-part.md)
- 2026-12-22: [a walker's ultimate, at its own turn](0070/2026-12-22-a-walkers-ultimate-at-its-own-turn.md)
- 2026-12-22: [how many of a kind you have](0070/2026-12-22-how-many-of-a-kind-you-have.md)
- 2026-12-22: [the last second effects](0070/2026-12-22-the-last-second-effects.md)
- 2026-12-22: [the lines no pattern reaches](0070/2026-12-22-the-lines-no-pattern-reaches.md)
- 2026-12-22: [the last owed numbers](0070/2026-12-22-the-last-owed-numbers.md)
- 2026-12-22: [removals that end, and returns that need a card](0070/2026-12-22-removals-that-end-and-returns-that-need-a-card.md)
- 2026-12-22: [a permanent becomes a creature for a while](0070/2026-12-22-a-permanent-becomes-a-creature-for-a-while.md)
- 2026-12-22: [an exile until the card leaves](0070/2026-12-22-an-exile-until-the-card-leaves.md)
- 2026-12-22: [a creature returned to its owner's hand](0070/2026-12-22-a-creature-returned-to-its-owners-hand.md)
- 2026-12-22: [which creature a boost reaches, and when](0070/2026-12-22-which-creature-a-boost-reaches-and-when.md)
- 2026-12-22: [read wrongly, fourth part](0070/2026-12-22-read-wrongly-fourth-part.md)
- 2026-12-22: [a use needs its price at once](0070/2026-12-22-a-use-needs-its-price-at-once.md)
- 2026-12-22: [how many tokens a card makes](0070/2026-12-22-how-many-tokens-a-card-makes.md)
- 2026-12-22: [the small families' open lines](0070/2026-12-22-the-small-families-open-lines.md)
- 2026-12-22: [a quality, and a counter held in play](0070/2026-12-22-a-quality-and-a-counter-held-in-play.md)
- 2026-12-22: [a return of what was chosen, and one card under a bound](0070/2026-12-22-a-return-of-what-was-chosen.md)
- 2026-12-23: [searches, looks and returns that need their card](0070/2026-12-22-searches-looks-and-returns-that-need-their-card.md)
- 2026-12-23: [that many, the event again, and one target's two halves](0070/2026-12-22-that-many-the-event-again-and-one-targets-two-halves.md)
- 2026-12-23: [the counter an explore and a connive place](0070/2026-12-22-the-counter-an-explore-and-a-connive-place.md)
- 2026-12-23: [what the tenth found on removal](0070/2026-12-22-what-the-tenth-found-on-removal.md)
- 2026-12-23: [the card's own end and its losses](0070/2026-12-22-the-cards-own-end-and-its-losses.md)
- 2026-12-23: [the read-through's unfixed misreadings are opened](0070/2026-12-22-the-read-throughs-unfixed-misreadings-are-opened.md)
- 2026-12-23: [a pick the removal guard refuses falls through to the next candidate](0070/2026-12-22-a-pick-the-removal-guard-refuses-falls-through.md)
- 2026-12-23: [limited's owed lines are read](0070/2026-12-22-limiteds-owed-lines-are-read.md)
- 2026-12-23: [lines read wrongly that no row could open](0070/2026-12-23-lines-read-wrongly-that-no-row-could-open.md)
- 2026-12-23: [lands as played](0070/2026-12-23-lands-as-played.md)
- 2026-12-23: [a conditional token maker fires once, in the count too](0070/2026-12-23-a-conditional-token-maker-fires-once.md)
- 2026-12-23: [bodies, bases, copies and tokens the read-through found misread](0070/2026-12-23-bodies-bases-copies-and-tokens-misread.md)
- 2026-12-23: [a fight's own creature, a put creature gone again, dread's other card, and everyone's draw](0070/2026-12-23-a-fights-own-creature-dread-and-everyones-draw.md)
- 2026-12-23: [prepared spells on their own turns, energy paid as it resolves, a quoted rule by its own mode](0070/2026-12-23-prepared-spells-and-energy-paid-as-it-resolves.md)
- 2026-12-23: [the life a card counts](0070/2026-12-23-the-life-a-card-counts.md)
- 2026-12-23: [the pairing lists after a blind check](0070/2026-12-23-the-pairing-lists-after-a-blind-check.md)
- 2026-12-23: [the pairing lists after a second reading](0070/2026-12-23-the-pairing-lists-after-a-second-reading.md)
- 2026-12-23: [lands that fight, and lands found tapped](0070/2026-12-23-lands-that-fight-and-lands-found-tapped.md)
- 2026-12-23: [boosts by a count and a narrowing](0070/2026-12-23-boosts-by-a-count-and-a-narrowing.md)
- 2026-12-23: [conditions on boosts, a doubling and a land's own boost](0070/2026-12-23-conditions-on-boosts-a-doubling-and-a-lands-own-boost.md)
- 2026-12-23: [keywords given, a Role that grows, and lands that stay creatures](0070/2026-12-23-keywords-given-and-lands-that-fight-on.md)
- 2026-12-23: [a hand's losses under their conditions, an explore's land, both ends of one trigger](0070/2026-12-23-a-hands-losses-under-their-conditions.md)
- 2026-12-23: [a counted size is a kill of any size, and an 'or' of targets reads its creatures](0070/2026-12-23-a-counted-size-is-a-kill-of-any-size.md)
- 2026-12-23: [parked and misread clauses, fifth part](0070/2026-12-23-parked-and-misread-clauses-fifth-part.md)
- 2026-12-23: [our parser reads the line, or nobody does](0070/2026-12-23-our-parser-reads-the-line-or-nobody-does.md)
- 2026-12-23: [misread lines: whose life, a Role's end, an Adventure's two halves](0070/2026-12-23-misread-lines-whose-life-and-the-ways-a-card-is-cast.md)
- 2026-12-23: [the second round, by family](0070/2026-12-23-the-second-round-by-family.md)
- 2026-12-23: [what the new parser's shapes read](0070/2026-12-23-what-the-new-parsers-shapes-read.md)
- 2026-12-23: [what the numbers learned from the new parser's lines](0070/2026-12-23-what-the-numbers-learned-from-the-new-parsers-lines.md)
- 2026-12-23: [a card's own lines beside its event's count](0070/2026-12-23-a-cards-own-lines-beside-its-events-count.md)
- 2026-12-23: [a count its own card feeds, a back nobody turns, one choice taken once](0070/2026-12-23-a-count-its-own-card-feeds-and-a-back-nobody-turns.md)
- 2026-12-23: [a counted amount comes at every use](0070/2026-12-23-a-counted-amount-comes-at-every-use.md)
- 2026-12-23: [a land's other abilities are counted](0070/2026-12-23-a-lands-other-abilities-are-counted.md)
- 2026-12-23: [a small removal spell is held for its size](0070/2026-12-23-a-small-removal-spell-is-held-for-its-size.md)
- 2026-12-23: [a word is no figure: a pump before a bite, a Spawn's mana, the mana they get](0070/2026-12-23-a-word-is-no-figure-pumps-before-bites-spawns-and-their-mana.md)
- 2026-12-23: [figures where a card had only a word: life on combat damage, the cards they draw](0070/2026-12-23-figures-where-a-card-had-only-a-word.md)
- 2026-12-23: [a wait for combat is for one use, and a price is asked once](0070/2026-12-23-mend-next-2.md)
- 2026-12-23: [mends after the review of shapes-4 and p4-effects](0070/2026-12-23-mends-after-shapes-4-and-p4-effects.md)
- 2026-12-23: [that player, and that permanent: whose life a second instruction moves](0070/2026-12-23-that-player-and-that-permanent.md)
- 2026-12-23: [the readout says which way a count errs, and what the two readers left](0070/2026-12-23-the-readout-says-which-way-a-count-errs.md)
- 2026-12-24: [a body is worth its size, point by point](0070/2026-12-24-a-body-is-worth-its-size-point-by-point.md)
- 2026-12-24: [a carrier holds only its own sentence, one attack is counted once, and the pile given up is the rest](0070/2026-12-24-a-carrier-holds-only-its-own-sentence.md)
- 2026-12-24: [a card cast without paying saves its mana](0070/2026-12-24-a-free-cast-saves-its-mana.md)
- 2026-12-24: [a land kept till it is cracked is counted](0070/2026-12-24-a-land-kept-till-it-is-cracked.md)
- 2026-12-24: [a Role on the creature named before, a token's counted size, and haste for the turn](0070/2026-12-24-a-role-on-the-creature-named-before-a-tokens-counted-size-and-haste-for-the-turn.md)
- 2026-12-24: [a rule of our own parser may write one field over a node phase typed](0070/2026-12-24-a-rule-may-write-one-field-over-phase.md)
- 2026-12-24: [backs counted on their own card](0070/2026-12-24-backs-counted-on-their-own-card.md)
- 2026-12-24: [damage to a battle, and a word beside a figure](0070/2026-12-24-battles-and-words.md)
- 2026-12-24: [both halves of an Adventure or an Omen are counted, and they add](0070/2026-12-24-both-halves-of-an-adventure-or-an-omen-are-counted.md)
- 2026-12-24: [damage that may hit a planeswalker or a battle](0070/2026-12-24-damage-that-may-hit-a-planeswalker.md)
- 2026-12-24: [gifts, their choice, and a discard you may make](0070/2026-12-24-gifts-their-choice-and-a-discard-you-may-make.md)
- 2026-12-24: [one chance a question: whom it is asked of, and which families ask](0070/2026-12-24-one-chance-a-question.md)
- 2026-12-24: [small boosts beside another effect](0070/2026-12-24-small-boosts-beside-another-effect.md)
- 2026-12-24: [the counts of batch 3: land types, dungeons, doors, copies and backs](0070/2026-12-24-the-counts-of-batch-3-land-types-dungeons-doors-copies-and-backs.md)
- 2026-12-24: [the sets that ask, and three more things a card's own lines bring](0070/2026-12-24-the-sets-that-ask-and-the-ways-to-feed-a-trigger.md)
- 2026-12-24: [what a card's own lines bring](0070/2026-12-24-what-a-cards-own-lines-bring.md)
- 2026-12-24: [who carries whom](0070/2026-12-24-who-carries-whom.md)
- 2026-12-24: [your own creature in a fight, and a pump of all your creatures](0070/2026-12-24-your-own-creature-in-a-fight-and-the-pump-of-all.md)
- 2026-12-24: [conditions read as sentences' patterns, and who a trigger's "if" asks](0070/2026-12-24-conditions-read-as-sentences.md)
- 2026-12-24: [the line of 2026-12-23 and 24: what was joined, and what the joining settled](0070/2026-12-24-the-line-of-the-23rd-and-24th.md)
- 2026-12-24: [what an amount counts, what is done for each of several, and what deals the damage](0070/2026-12-24-what-an-amount-counts.md)
- 2026-12-24: [which object or player a word stands for, in our own parser](0070/2026-12-24-which-object-a-word-stands-for.md)
- 2026-12-24: [a card's token makers that both happen are added](0070/2026-12-24-token-makers-that-both-happen-are-added.md)
- 2026-12-24: [a card's own counts](0070/2026-12-24-a-cards-own-counts.md)
- 2026-12-24: [what cannot both happen, and who is in the group](0070/2026-12-24-what-cannot-both-happen-and-who-is-in-the-group.md)
- 2026-12-24: [what one ability does at once is added](0070/2026-12-24-what-one-ability-does-at-once-is-added.md)
- 2026-12-25: [what an event's object is asked](0070/2026-12-25-what-an-events-object-is-asked.md)
- 2026-12-25: [a card reads its own sets, and each effect of a line its condition](0070/2026-12-25-a-card-reads-its-own-sets-and-a-line-its-condition.md)
- 2026-12-25: [a card that lets you take more than one mode](0070/2026-12-25-a-card-that-lets-you-take-more-than-one-mode.md)
- 2026-12-25: [a condition is asked once, and of its own line](0070/2026-12-25-a-condition-is-asked-once-and-of-its-own-line.md)
- 2026-12-25: [a counted card is cast as its own copies were](0070/2026-12-25-a-counted-card-is-cast-as-its-own-copies-were.md)
- 2026-12-25: [a counted kill had its target, and was paid for each time](0070/2026-12-25-a-counted-kill-had-its-target.md)
- 2026-12-25: [a counted line is used as often as it was](0070/2026-12-25-a-counted-line-is-used-as-often-as-it-was.md)
- 2026-12-25: [a counted maker makes as often as it did](0070/2026-12-25-a-counted-maker-makes-as-often-as-it-did.md)
- 2026-12-25: [a creature put into its owner's library](0070/2026-12-25-a-creature-put-into-its-owners-library.md)
- 2026-12-25: [a group is all of it, and an event is only what it asks](0070/2026-12-25-a-group-is-all-of-it.md)
- 2026-12-25: [a land of a named type, cards exiled off your own library, outlaws counted, and a dearer way of casting](0070/2026-12-25-a-land-of-a-named-type-and-a-dearer-way.md)
- 2026-12-25: [a price is paid where its payer is, at one rate, on the line that asks it](0070/2026-12-25-a-price-is-paid-where-its-payer-is.md)
- 2026-12-25: [a price comes with what it buys, and a card's own count before the pooled one](0070/2026-12-25-a-price-with-its-purchase-and-a-cards-own-count.md)
- 2026-12-25: [a pump keeps by its toughness and deals by its power](0070/2026-12-25-a-pump-keeps-by-its-toughness-and-deals-by-its-power.md)
- 2026-12-25: [a rule of our own parser may write the few fields that say one thing together](0070/2026-12-25-a-rule-may-write-the-fields-of-one-form.md)
- 2026-12-25: [a trigger handed to the creature it is on goes off as often as that creature's event comes](0070/2026-12-25-a-trigger-handed-to-the-creature-it-is-on.md)
- 2026-12-25: [an event that waits for a creature type of yours, on Brawl and Commander](0070/2026-12-25-an-event-that-waits-for-a-type-of-yours.md)
- 2026-12-25: [every price is charged by somebody, as often as it is paid](0070/2026-12-25-every-price-is-charged-by-somebody.md)
- 2026-12-25: [one of several kinds a target may be, and what an object is to another](0070/2026-12-25-one-of-several-kinds-and-what-an-object-is-to-another.md)
- 2026-12-25: [saves, and keywords for a turn](0070/2026-12-25-saves-and-keywords-for-a-turn.md)
- 2026-12-25: [sets no two alike, a card put there this turn, and a modal spell's own modes](0070/2026-12-25-sets-no-two-alike-and-what-was-put-there-this-turn.md)
- 2026-12-25: [an X at a planeswalker, a permanent that leaves and comes back, small carriers, and creatures that fight as they arrive](0070/2026-12-25-sizes-returns-and-creatures-that-fight-as-they-arrive.md)
- 2026-12-25: [small kinds and single cards, the second half](0070/2026-12-25-small-kinds-and-single-cards.md)
- 2026-12-25: [the most played lines that nobody answered for](0070/2026-12-25-the-most-played-open-lines.md)
- 2026-12-25: [the small arms beside another effect](0070/2026-12-25-the-small-arms-beside-another-effect.md)
- 2026-12-25: [what a card makes itself belongs to the group and the amount its own lines name](0070/2026-12-25-what-a-card-makes-itself.md)
- 2026-12-25: [what a counter adds is measured on the same creature](0070/2026-12-25-what-a-counter-adds-is-measured-on-the-same-creature.md)
- 2026-12-25: [what a look, a permission or a return holds of its kind](0070/2026-12-25-what-a-look-holds-of-its-kind.md)
- 2026-12-25: [what one use gives to one creature is read together](0070/2026-12-25-what-one-use-gives-to-one-creature-is-read-together.md)
- 2026-12-25: [what the counted casts left beside them](0070/2026-12-25-what-the-counted-casts-left-beside-them.md)
- 2026-12-25: [what the first slots of our own count as](0070/2026-12-25-what-the-first-slots-of-our-own-count-as.md)
- 2026-12-25: [what the review of the split pumps found](0070/2026-12-25-what-the-review-of-the-split-pumps-found.md)
- 2026-12-25: [what the second slots of our own count as](0070/2026-12-25-what-the-second-slots-of-our-own-count-as.md)
- 2026-12-25: [where two token makers of one card do not simply add](0070/2026-12-25-where-two-token-makers-do-not-simply-add.md)
- 2026-12-26: [an offer is taken as often as what it gives is seen, and a size nobody counted is no "no"](0070/2026-12-26-an-offer-is-taken-as-often-as-what-it-gives-is-seen.md)
- 2026-12-26: [max speed is counted, and a kill spell had its target](0070/2026-12-26-max-speed-counted-and-a-kill-had-its-target.md)
- 2026-12-26: [small faults the last looks left](0070/2026-12-26-small-faults-the-last-looks-left.md)
- 2026-12-26: [the line of 2026-12-25 and 26: what was joined, and what the joining settled](0070/2026-12-26-the-line-of-the-25th-and-26th.md)
- 2026-12-26: [a rule may read a whole line, an event, a chapter and an otherwise](0070/2026-12-26-a-rule-may-read-a-whole-line-and-an-event.md)
- 2026-12-26: [a second cast as often as it was counted, a counted line's boosts, and what is done instead, otherwise or unless](0070/2026-12-26-the-line-of-the-26th.md)
- 2026-12-26: [a counted line's boosts, and the stay of what is no body](0070/2026-12-26-a-counted-lines-boosts-and-the-stay-of-what-is-no-body.md)
- 2026-12-26: [a second cast comes as often as it was counted](0070/2026-12-26-a-second-cast-comes-as-often-as-it-was-counted.md)
- 2026-12-26: [what is done instead, otherwise, or unless somebody does something else](0070/2026-12-26-done-instead-otherwise-or-unless.md)
- 2026-12-26: [a second half, a second line, and a cost: seventeen patterns phase cuts short](0070/2026-12-26-a-second-half-a-second-line-and-a-cost.md)
- 2026-12-26: [how often a line comes](0070/2026-12-26-how-often-a-line-comes.md)
- 2026-12-26: [the counted lines of a card add: they are shares of the same copies](0070/2026-12-26-the-counted-lines-of-a-card-add.md)
- 2026-12-26: [the most-played lines no number answered](0070/2026-12-26-the-most-played-lines-no-number-answered.md)
- 2026-12-26: [what a use costs you beside its mana](0070/2026-12-26-what-a-use-costs-you-beside-its-mana.md)
- 2026-12-26: [whom a line takes, how many and how large](0070/2026-12-26-whom-a-line-takes-how-many-and-how-large.md)
- 2026-12-26: [what a number leaves out](0070/2026-12-26-what-a-number-leaves-out.md)
- 2026-12-26: [what a sheet never said, or said of one arm alone](0070/2026-12-26-what-a-sheet-never-said-or-said-of-one-arm.md)
- 2026-12-27: [what popular cards' lines cost, how often they come and whom they take](0070/2026-12-27-what-popular-cards-cost-how-often-and-for-whom.md)
- 2026-12-27: [what a line's count holds, how large one use is, and the average deck's share of what it asks for](0070/2026-12-27-a-line-that-asks-for-others-is-read-at-the-average-decks-share.md)
- 2026-12-27: [how large one use of a line is](0070/2026-12-27-how-large-one-use-of-a-line-is.md)
- 2026-12-27: [the sizes, after their review](0070/2026-12-27-the-review-of-the-sizes-mended.md)
- 2026-12-27: [the silent halves of the most played lines](0070/2026-12-27-the-silent-halves-of-the-most-played-lines.md)
- 2026-12-27: [the most played cards still read wrong](0070/2026-12-27-the-most-played-cards-still-read-wrong.md)
- 2026-12-27: [what a granted ability names, and ten more patterns phase cuts short](0070/2026-12-27-what-a-granted-ability-names-and-ten-more-patterns.md)
- 2026-12-28: [when a Case is solved, and twelve more patterns phase cuts short](0070/2026-12-28-when-a-case-is-solved-and-twelve-more-patterns.md)
- 2026-12-28: [what the second full reading found](0070/2026-12-28-what-the-second-full-reading-found.md)
- 2026-12-28: [the numbers sixty cards were missing](0070/2026-12-28-the-numbers-sixty-cards-were-missing.md)
- 2026-12-28: [what the review of the second full reading's mends asked](0070/2026-12-28-what-the-review-of-reading-b-asked.md)
- 2026-12-28: [a line your attack sets off is read by its own count](0070/2026-12-28-a-line-your-attack-sets-off-is-read-by-its-own-count.md)
- 2026-12-28: [who kept the card, costs in words, and six more patterns](0070/2026-12-28-who-kept-the-card-and-costs-in-words.md)
- 2026-12-28: [the heaviest open rows whose number is wrong, limited alone](0070/2026-12-28-open-top-numbers.md)
- 2026-12-31: [what a boost's life is paid with, and which way the sheet's stated figures err](0070/2026-12-31-what-a-boosts-life-is-paid-with.md)
- 2026-12-31: [what a boost finds: its own tokens, tapped attackers, a turn's lifelink, toughness alone](0070/2026-12-31-open-top-2a.md)
- 2026-12-31: [what the logs say of the heaviest open rows, limited alone](0070/2026-12-31-open-top-counts.md)
- 2026-12-31: [the third packet of the heaviest open rows: how lines add up, bodies, sweeps, halves](0070/2026-12-31-the-third-packet-of-the-heaviest-open-rows.md)
- 2026-12-31: [what a card's own lines bring each other, and mana nobody waited for](0070/2026-12-31-what-a-cards-own-lines-bring-each-other.md)
- 2026-12-31: [events once for each thing taken, a coin's side in the sum, an Equipment that is a Vehicle](0070/2026-12-31-events-once-for-each-thing-taken.md)
- 2026-12-31: [what a line asks, whose sweep waits, and the tokens a token leaves](0070/2026-12-31-open-top-3a.md)
- 2026-12-31: [what a card eats of its own, and effects read on no more than they reach](0070/2026-12-31-what-a-card-eats-of-its-own.md)
- 2026-12-31: [what your own sweep takes of yours, three lines counted anew, and an Adventure's halves](0070/2026-12-31-what-your-own-sweep-takes.md)
- 2026-12-31: [counters already there, and the state a body or a line is in](0070/2026-12-31-counters-there-and-a-bodys-state.md)
- 2026-12-31: [counted bounds, a kind counted as its kind, and what an opponent loses](0070/2026-12-31-open-top-4b.md)
- 2026-12-31: [what ends a token your card made, what it is made as, and what a card brings back of itself](0070/2026-12-31-what-ends-a-made-token-and-comes-back.md)
- 2027-01-01: [the last mends of round 3 before the blind check](0070/2026-12-31-the-last-mends-of-round-3.md)
- 2027-01-01: [phase v0.155.0: what it says itself now, and what reads worse](0070/2027-01-01-phase-v0-155-0.md)
- 2027-01-01: [Two slices laid together: a log counts an untap's uses, a handed trigger draws what its creature is, a learned line says its unit](0070/2027-01-01-mend-next-93.md)
- 2027-01-01: [six shapes a blind check found](0070/2027-01-01-mend-found-six.md)
- 2027-01-01: [the learned lines: nothing counted twice, each mode apart, each event where it can happen](0070/2027-01-01-mend-learned-rows.md)
- 2027-01-01: [saves by the turns they are there, a group's lock, and mills the library decides](0070/2027-01-01-unread-5u.md)
- 2027-01-01: [thirteen more patterns the parser reads, and a token that is made by a card's name](0070/2027-01-01-xmage-trial.md)
- 2027-01-02: [Two kickers of two colours: how often both colours stand, by the set's counted land types](0070/2027-01-02-two-kickers-of-two-colours.md)

## Consequences

- A dispute over this family becomes "is this what the rule says", settled once per
  row.
- Every parse gap still reaches the read; the correction layers and their canaries
  stay.
- Known gaps, each a generic shape and none a card: emblems, a sacrifice phase types
  with no subject (ten cards), and nodes phase leaves unparsed. (A sacrifice paid as an
  alternative or keyword cost and "its controller sacrifices it" were gaps until
  2026-11-29; the fifth amendment has them.) A wait read from one clause of a multi-clause
  trigger (Syr Konrad, the Grim) opens no need yet, as before. "Sacrifice an artifact"
  is read as killing no creature, though an artifact creature would die. A wait for a
  noncreature permanent ("sacrifice an enchantment") keeps the old table.
- A "leaves the battlefield" wait keeps its hand table: leaving is a wider family.
- The links do not rank. Relevance past the stated order waits on a score
  (the findings document's yardsticks).
