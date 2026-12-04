## Amendment, 2026-12-01: what the review of the measured values found, who picks the moment, the removal line as a share of a plain kill, decision 3 on hold

*A card's figure in this amendment and the ones after it is the code of its round. A later round's
amendment replaces it; arrival (E29) moved most of them. The figures as merged are the eighth
review's amendment and the tests of `test_links_arrival.py`.*

An independent review (`~/mtg/tuner-work/cause-graph/drafts/review-build-measured.md`) held the
merge. Each finding is fixed at its mechanism (diff against main:
`impact/measured-values-diff-13-review.txt`; the sum rule's check: `impact/sum-check.txt`).

- **Summing (decision 9).** Abilities share a key, and are never added, where they share a
  resource: a walker's loyalty abilities (CR 606.3; an ultimate now waits on the walker's own
  stay); a trigger on the card's own attack and its {T} abilities (CR 508.1f, not with vigilance,
  CR 702.20b); one trigger phase types once per destination ("dies or is put into exile"); a
  counter the card places and the link that takes a creature with it (`deaths._chained_to_placements`;
  two {T} abilities that mark and take alternate, `own_counters`); a Saga's chapters keep their
  own keys (CR 714.2b). A trigger on an event the board has no rate for (Kozilek's Return's
  graveyard trigger) is the card's alternative best link, as a use from the hand is. Grandeur and
  any other second copy count nothing on a singleton board (`DeathLink.needs_copy`). The check
  over the pool: 54 cards summed, none sharing a resource.
- **The spread (decision 6), and who picks the moment** (Dan's rule, 2026-12-01: a use rate
  takes all the context of the use). A one-shot its player times (`impact.timed`: a spell; the
  card's own enters or cast trigger, its Saga chapter I, its own turning face up, becoming
  monstrous or exploiting, `DeathLink.own_moment`; an ability counted once, a loyalty minus
  included; whatever an Aura or Equipment does to the creature it is put on) is held until there
  is a target, so the creature it is aimed at is there (`Board.timed_takes`; the standing check,
  `impact/e15-check-measured-values.txt`, reads plain kill spells at 1.065 of what they removed
  per cast with a creature there and enters-trigger removal at 1.011). A narrowed timed spell, a
  bite and a fight read as main did (a Poisson of the board's mean) until the owner rules on the
  per-game measurement (`impact/per-game-casts.txt`; the third review, 2026-12-01). A sacrifice of several
  opponents' is timed for one of them, who has a creature (stated), and each other has one at the
  pooled share (Fleshbag Marauder in Commander: 1 + 2 x 0.59 = 2.18; Diabolic Edict 1). The
  spread applies where the player does not pick the moment or acts every turn: a repeatable use
  on each turn it is out (by-turn table), a trigger at a step or on another event (on its turn),
  a card's own leaving (on the turn it leaves), a forced effect, keep-N and counts; the wipe row
  reads a link on the turns it is used (`impact.card_per_use`). A sweep stays linear in the mean.
  Edicts not timed read the spread (`_edict_takes`). The engine's "6 or more" is read at
  limited's measured mean for that bin (7.0; the engine's own, 9.2, is its token-heavy boards).
  Greatest power counts the card itself where it is a creature; "entered this turn" takes your
  own turn's share for a use at sorcery speed.

  **The board a timed cast finds, measured** (`impact/cast_board.py`, `cast-board.txt`; 17Lands
  replays of twenty-six sets through the tidy tables, `17lands-tidy/`, `replay_tidy.py`, verified
  against the raw files; the per-turn inputs from one function, `turn_inputs.frame`, which gives
  FDN's per-cast counts exactly as the raw-file reader did: `turn-inputs-reproduce.txt`; the odd
  thirteen sets in release order measured, the even thirteen held out). **Sweeps** (a card whose
  every removal link reaches all, of creatures among its types, keeps none, neither modal nor
  two-faced): 42 cards, 114,181 casts; the cast found 1.233 times the same turn's mean (held out
  1.261) and 1.817 times the board's mean over every turn (held out 1.89). The number reads them
  only inside that population (`impact._timed_sweep`, the third review): every narrowing read by
  the board (not "with the same name": Bile Blight; not "blocking or blocked": Fight to the Death),
  an amount fixed or an X its player chooses (`DeathLink.chosen_amount`; not a count of a resource
  paid: Territorial Aetherkite's energy), not modal (`DeathLink.modal`, phase's card-root modes, CR
  700.2: Seeker's Folly), one face (`DeathLink.faces`), creatures among the types ("all artifacts
  and creatures": Beyond the Quiet). The threshold rule for the cast turn (since replaced by rule C) over-read on limited (the
  rule's turn 7.66 against the casts' 6.93, `sweep-turn-check.txt`); three readings are measured
  for the owner (`sweep-timing.txt`, below). **Narrowed spells, bites and fights**: the narrowing
  lifts and the bite and fight share `cast_board.py` measured are not read (the third review: the
  flying lift was 74% one modal spell; plain bites remove about one creature per cast); a timed
  narrowed spell, bite or fight reads as main did until the owner rules on the per-game measurement
  (`per-game-casts.txt`). Where a ruling fills `Board.timed_named`, the other opponents' boards
  count their measured share of no creature.

  **A use counted once on no known turn** (the coordinator's call, 2026-12-01): a use the
  conservative rule counts once whose turn the link's facts do not fix (a trigger on another
  creature entering, a spell cast, a combat event) reads every turn pooled, not the card's first
  turn out; a Saga's chapter N reads the board N - 1 of your turns after it enters
  (`DeathLink.chapter`, CR 714.3c); a trigger on the card's own leaving keeps the turn it leaves
  (`impact._turn_known`). **A supply-capped use** comes once its supply has built up
  (`_placed_by_supply`: each turn's uses no more than the supply gathered by then pays for);
  limited's graveyard flow is measured by turn, so Grim Lavamancer's uses move later there (1.26
  to 0.59 against main's pro-rata reading of a Poisson board), while Commander's and Brawl's flow
  is one flat fit from turn 1 (E24 F), which gives it a graveyard on turn 1 (backlog).

  **The standing check.** Every later change to the removal number must pass E15's per-cast
  check on the LIMITED board (`measured-values-tools/e15_recheck_tree.py <tree>` on main and on
  the branch, `e15_compare.py`, `e15_holders.py`): predicted over measured by group, the rank
  correlation on Foundations, on the five other sets and on the twenty sets added 2026-12-01, with
  ties as they fall and among the cards the number tells apart, and the cards whose agreement got
  worse; two-faced cards (17Lands logs one id for both faces) and combat-only removal (filed as
  combat kills) are listed apart, out of the groups. No group's agreement may get worse than on
  main without a stated reason. It stays independent of `cast_board.py`: that measures the board
  at the cast, the check the creatures removed. Its per-cast counts are `kills_per_cast_v2.py`'s
  through the tidy tables (`kills-tidy-vs-raw.txt`). On this change
  (`impact/e15-check-measured-values.txt`), predicted / measured, main to branch, six sets: plain
  kill 0.859 to 1.065, enters 0.809 to 0.996, conditional 0.458 to 0.978, narrowed 0.620 to 0.680,
  bites 0.881 to 0.892, fights 0.988 to 0.915, sweeps 0.566 to 0.813, all 0.788 to 0.978; twenty
  new sets: plain kill 0.855 to 1.058, narrowed 0.593 to 0.598, sweeps 0.580 to 0.812, all 0.776 to
  0.962. Rank, main to branch: FDN 0.716 to 0.725, the five other sets 0.496 to 0.440, the twenty
  new 0.411 to 0.369; among the cards the number tells apart 0.857 to 0.967, 0.567 to 0.551, 0.605
  to 0.462. What holds the rank: a plain timed kill reads 1.0 per cast while narrowed spells,
  bites and fights read as main did, far below the 0.85 to 1.0 they remove per cast; per game the
  narrow ones are cast less often (`per-game-casts.txt`), which the per-cast check does not see.
- **Conditions (decision 1).** The mana link reads whose a condition is as the removal link does;
  a cast timing (Sulfurous Blast), "attacks alone" (Nefarox) and a mode chosen as the card
  entered (Frontier Siege) are the controller's own. A resource the controller must have to pay
  (eight energy — Blaster Hulk; {C} — Bearer of Silence) is a cost they can pay: own.
- **Counts (decision 10).** `mana_made` takes a deck (`ManaDeck`: the deck's basic-type shares and
  colours); with none, a basic type's count is your lands x 0.6 (stated: about that share of a
  deck's lands carry a basic type) x one over the card's colours.
- **The activation figures** are measured by a saved script over one population ({T} kept):
  0.193 / 0.134 / 0.162 / 0.139 / 0.088.

**Decision 3 is on hold** (Dan, 2026-12-01: the rate comes mostly from utility abilities, and
whether a target exists is already counted in one use). An ability that asks mana is priced on
half your mana each turn, as on main; the measured table is recorded on the board and read by
neither number. Of the 595 cards decision 3 had moved, every priced activated link's uses equal
main's on every board (1,275 link-board pairs).

**The removal line is a share of a plain kill spell** (Dan's decision, 2026-12-01: "Half of what
a plain kill spell is worth"). A plain kill is "Destroy target creature an opponent controls" at
two mana, one target, no condition (`impact.PLAIN_KILL`, `plain_kill`); a card counts toward the
removal row where its removals, as a share of the plain kill's on the board, reach
`Board.removal_fraction` to two places. Timed, the plain kill reads 1.00 on every board. Commander
0.5 (line 0.50), Dan's ruling; the two-player boards 0.20 (line 0.20), the line fitted to
limited's measured counts (the coordinator's reading, 2026-12-01). The wipe line stays a number
of creatures.

**The second review's findings** (2026-12-01, `rev34/`). An end-step sacrifice of "that player"
(Archfiend of Depravity) is the active player's: one opponent's creatures past two each opponent's
end step, not all three at once (`DeathLink.active_player` from phase's `TriggeringPlayer`; 6.47
to 2.16). An edict of "the greatest power (or mana value) among creatures that player controls"
names one of each player's whenever they have a creature (Crackling Doom, Soul Shatter 1.56 to
2.18, back in the wipe row). A trigger with no rate on a card with a main effect counts once at the
stated `event_rate` and never above that main effect (Kozilek's Return's graveyard trigger, Ugin's
Binding's: 4.42 to 1.00). The legend rule takes only a legendary copy (CR 704.5j: City of Death's
token copies, dies 4.38 to 0.29). Uses that share what they spend are alternatives
(`impact.sum_key`): the {T} abilities an Aura or Equipment grants (Lavamancer's Skill), the links
on the creature an Aura is on (Crown of Suspicion), the card's own uses that cost mana or its tap
(Scourge of Kher Ridges, Harbinger of the Hunt, Cabal Patriarch: stated, each assumes the same
share of your mana), and an ability that ends the card against the rest (Festering Evil 7.78 to
4.13); `sum-check.txt` now keys as the number does and names those resources (40 cards summed, none
sharing one). Exploit's "when ~ exploits" (CR 702.110a), "when you cycle this card" (CR 702.29a)
and a permanent spell's own resolution (an escape's "when it enters this way") are timed.
Eye of Singularity (phase drops "with the same name") and Tombstone Stairwell and Dual Nature
(phase drops "created with ~") are misparses, backlogged; the timed sweep no longer reads them.

**The third review's findings** (2026-12-01, `drafts/review-build-measured-3.md`): the timed
sweep only inside its measured population (above); the narrowing lifts and the bite share not read;
Banewhip Punisher's counter and the kill that needs it one use (`impact.sum_key` keeps a chained
link's key; `sum_check.py` names a counter placement another link consumes as a shared resource);
heroic's "whenever you cast a spell that targets ~" and mutate's "whenever this creature mutates"
(CR 702.140d) are own moments; a Saga chapter on a transforming card's back face (CR 712.2:
Sheoldred // The True Scriptures) at the stated `event_rate`; a graveyard trigger with no rate is
no wipe of its own (Ugin's Binding); a "Then" sentence after a spell's conditional first sentence
is not under its condition (Wolf Strike, Burrog Barrage); exploit's and cycling's own triggers
cite CR 702.110b and 702.29c.

**Against main** (`impact/measured-values-diff-13-review.txt`, causes in
`impact/measured-values-rowcause.txt`): Commander's removal row 4,711 to 4,722 (67 in, 56 out),
its wipe row 627 to 638 (26 in, 15 out); Brawl's 4,815 to 4,828 and 572 to 661; limited's 4,847 to
4,859 and 657 to 726. Of Commander's removal row out: 17 triggers counted once on another event,
read on every turn pooled; 14 triggers on the card's own leaving, 14 repeatable activated
abilities and 7 repeatable triggers, each on its turn's board; 4 narrowed repeatable uses. Of the
wipes out, 7 "each opponent sacrifices a nontoken creature" (1.87 to 1.88, a true narrowing, for
Dan), 4 triggers counted once on another event (Ugin's Binding by the rule above), 2 narrowed
sweeps, 2 others.
