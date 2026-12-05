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

### What changed, per item (each its own commit)

2. The side (`deaths._chosen_by_a_scoped_player`, two more ways the record names the scoped
   player's own permanent). A filter with no controller chosen on resolution whose bound is
   over the scoped player's own (`deaths._bound_over_scoped`: phase's `PropertyAggregate`
   whose population filter's controller is `ScopedPlayer` — Olórin's Searing Light); and the
   scoped player named through the player the ability targets (phase's `actor`
   `ParentTarget`, read by `reads.effect_doer`, which now gives a player reference's own tag,
   with no wrapper scope: "theirs" where every player head is an opponent,
   `reads.targeted_players`, made public, the read `reads._sac_actor_scope` already gives a
   spell's "that player"). `verdict-30ab9e8e-vs-baseline.txt`: "yours" moved on exactly the
   seven cards, to 0 on every board (Commander before: Olórin's Searing Light 0.6388,
   Strategic Betrayal 0.8650, Blot Out 0.6554, End of the Hunt 0.6569, Debt to the Kami
   0.8631, Doomfall 0.8631, Azula, Cunning Usurper 0.7610; limited and Brawl in
   `item1/table-by-shape-57156486.txt`'s "moved" list); "theirs" on none; no row; link facts
   `whose` on those seven and Early Winter's enchantment mode (no creature, no number); no
   lane. Early Winter's "Exile target creature." stays either. This Is How It Ends ("Target
   creature's owner ... they shuffle another creature they own", phase's
   `ParentTargetOwner`: the owner can be you) and Linessa, Zephyr Mage's "Target player
   returns a creature they control" stay either: the player can be you.
3. Every player named is counted (`deaths._moved_by_each_scoped_player`: a move each player
   of an opponent or every-player wrapper scope makes of their own permanent, chosen as it
   resolves, phase's `selection: at_resolution` or `target_choice_timing: Resolution`). Such
   a link carries `each_player`, `amount` one ("a creature": a reach-one move takes one
   object) and the noncreature arms the player may give up instead (`spares`, as a
   sacrifice's), and `impact._edict` reads it as the sacrifice form: `_edict_takes`, no kill
   level, `_each_side` (the "any" side adds yours and theirs, the owner's ruling G59, by the
   path that exists: `per_use` and `link_impact` sum the sides of a link `_each_side`
   admits), `labels.sweeps` (the wipe row asks it of each use, `labels._one_per_opponent`
   keeps one creature of one opponent out of the two-player rows). The labels are unchanged:
   a return to hand or an exile is removal by `labels.removes` (no blink), and a link every
   player it names makes is a sweep by `labels.sweeps`, as before for a sacrifice. Not taken:
   "For each player, exile up to one target ... that player controls" (Unexplained Absence,
   Battle at the Helvault, Vault 13: you pick each player's target; no `Resolution` timing).
   Hand values (`hand3.py` → `hand3.txt`) equal the code on every mover to four places but
   Gilded Ambusher's link, where the hand file is wrong and the code right (the review, below).
   Olórin's "greatest power among creatures that player controls" names one creature of each
   opponent whenever they have one (`_edict_takes` drops the `:counted` bound, as it does for
   Crackling Doom): each opponent's pick is among their greatest, and the number counts one.
4. A card is not its own victim where its filter excludes it (an older fault; its own
   commit, and the follow-up commit with the review of the diff). On your side with the card
   out (a creature of yours), `impact._edict_takes` read every creature out, the card among
   them, as one the sacrifice can take, whatever the link's filter. `impact._its_own_victim`
   reads the card against the link's own narrowing (`deaths.card_meets_narrowing` over
   `deaths._card_check`, the read `_card_meets` already made for a sweep taking its own card,
   now also checking a colour token against the face's colours, `reads.COLOR_WORDS`); where
   the card is left out, each use takes one where one of your OTHER creatures out is one the
   filter names, E[min(number, Bin(count - 1, q))] over the spread given one or more. Today's
   reading is kept where the card meets its filter (Woebringer Demon's "a creature of their
   choice"), where a token can't be checked against the card, where the face is no creature,
   and where the creatures the filter names are the card's own tokens
   (`deaths.names_its_own_tokens`: Puppet Conjurer's "sacrifice a Homunculus", Palani's
   Hatcher's Egg, Celestine Cave Witch's Insect; the read of your creatures out does not count
   the tokens the card makes, so reading the card out of them would drop them to about a
   tenth: Commander 1.926 → 0.168, 0.602 → 0.056, 0.712 → 0.077; left as they were). Kuon's
   Essence is not this read: its link is on the flip card's enchantment face ("At the
   beginning of each player's upkeep, that player sacrifices a creature of their choice."; CR
   710.2: once flipped, "the alternative versions of those characteristics apply instead"),
   which is no creature, but `impact.stays_as` reads the card as its creature front face (a
   stated simplification read for its stay too), so the card is counted out among your
   creatures. Left; read with the face no creature (`kuon.txt`, stay "other", provisional)
   its "yours" would be about 0.656 / 0.500 / 0.629 against 0.837 / 0.876 / 0.901.

### Every mover

"Yours" / "theirs" / "any", limited / Brawl / Commander, before → after. Hand values
(`hand3.txt`, `hand4.txt`, `hand4b.txt`) equal the code to four places on every mover.

Item 2 ("yours" to 0 on every board, "theirs" and every row unchanged; `verdict-30ab9e8e-vs-baseline.txt`):

| card | yours before (L / B / C) | any before → after (C) |
|---|---|---|
| Olórin's Searing Light | 0.556 / 0.540 / 0.639 | 0.784 → 0.770 |
| Strategic Betrayal | 0.789 / 0.803 / 0.865 | 0.865 → 0.791 |
| Blot Out | 0.589 / 0.564 / 0.655 | 0.804 → 0.790 |
| End of the Hunt | 0.587 / 0.569 / 0.657 | 0.806 → 0.791 |
| Debt to the Kami | 0.792 / 0.797 / 0.863 | 0.863 → 0.790 |
| Doomfall | 0.792 / 0.797 / 0.863 | 0.863 → 0.790 |
| Azula, Cunning Usurper | 0.682 / 0.697 / 0.761 | 0.848 → 0.787 |

Item 3 (`verdict-57156486-vs-30ab9e8e.txt`; "theirs" on limited and Brawl rises where one
opponent's take loses the kill level, 0.915 a cast, an edict reading none):

| card | theirs | yours | any (C) |
|---|---|---|---|
| Olórin's Searing Light | 0.669 / 0.682 / 0.770 → 0.748 / 0.763 / 1.832 | 0 | 0.770 → 1.832 |
| Curfew | 0.723 / 0.726 / 0.783 → 0.790 / 0.793 / 1.863 | 0.790 / 0.793 / 0.856 → 0.644 / 0.474 / 0.619 | 0.856 → 2.483 |
| Zndrsplt's Judgment | 0.683 / 0.685 / 0.766 → 0.747 / 0.748 / 1.822 | 0.747 / 0.748 / 0.837 → 0.608 / 0.448 / 0.606 | 0.837 → 2.428 |
| Sothera, the Supervoid | C 1.585 → 3.871 (limited, Brawl equal to 1e-4) | 0 | 1.585 → 3.871 |
| Discovery // Dispersal | C 0.189 → 0.411 | 0 | 0.189 → 0.411 |
| Words of Wind | C 0.331 → 0.813 | equal | 0.334 → 2.039 (L 0.239 → 1.125, B 0.253 → 0.998) |
| Gilded Ambusher | its link 0.234 / 0.200 / 0.386 → 0.059 / 0.050 / 0.167 (the victim's pick of "a nonland, nontoken permanent"); the card's values unchanged (another link leads) | | |
| Tradewind Rider Avatar (legal nowhere) | C 0.152 → 0.331 | B 0.684 → 0.500, C 0.869 → 0.629 | |

Curfew's and Zndrsplt's Judgment's "yours" fall: your own creature is read at your boards'
spread, not aimed (the spell is timed for an opponent's), as "Each player sacrifices a
creature" reads it. Sothera's limited and Brawl "theirs" differ from before by 5e-5 (the
edict's sum over the spread against the one-take formula, one opponent).

Item 4 ("yours", and "any" by it; "theirs" unchanged):

| card | yours before → after | any (C) |
|---|---|---|
| Defiler of Souls | 0.720 / 1.419 / 1.400 → 0.548 / 0.812 / 1.032 | 6.342 → 5.975 |
| Ruthless Winnower | 0.924 / 1.653 / 1.551 → 0.770 / 1.059 / 1.213 | 7.319 → 6.981 |
| Anowon, the Ruin Sage ("each player sacrifices a non-Vampire creature", a Vampire) | 0.924 / 1.653 / 1.551 → 0.770 / 1.059 / 1.213 | |
| Dreadfeast Demon ("sacrifice a non-Demon creature", a Demon) | 1.310 / 1.929 / 2.130 → 1.089 / 1.241 / 1.695 | |
| Lowland Oaf ("Sacrifice that creature", a target Goblin; a Giant Warrior) | 0.789 / 0.843 / 0.883 → 0.058 / 0.059 / 0.083 | |
| Rakdos the Defiler ("Whenever Rakdos attacks, sacrifice half the non-Demon permanents you control, rounded up.", a Demon) | 0.302 / 0.596 / 0.588 → 0.253 / 0.384 / 0.470 | |
| Ravenous Demon // Archdemon of Greed ("At the beginning of your upkeep, sacrifice a Human.", a Demon) | 0.390 / 0.570 / 0.582 → 0.058 / 0.080 / 0.105 | |
| Ugin's Construct ("sacrifice a permanent that's one or more colors", colourless) | 0.789 / 0.843 / 0.883 → 0.498 / 0.445 / 0.561 | |
| Zodiark, Umbral God ("each player sacrifices half the non-God creatures they control", a God) | 0.730 / 0.800 / 0.860 → 0.493 / 0.452 / 0.577 | |

### Row crossings

The removal row: no card crosses on any board. The wipe row: four cards enter Commander's
(line 2 creatures a use), each now taking one creature of each of the three opponents (2.18
a cast; Sothera 2.40 a use): Olórin's Searing Light, Curfew, Zndrsplt's Judgment and
Sothera, the Supervoid, beside Liliana's Triumph's "Each opponent sacrifices a creature of
their choice". Right by the label: each is removal (`labels.removes`: another player's
creature leaves and does not come straight back; a return to hand is no blink) whose every
use takes from each player it names (`labels.sweeps`), unchanged. None enters a two-player
wipe row (one creature of one opponent is removal there, the owner's decision of
2026-11-30, `labels._one_per_opponent`, which reads the move's `amount` one).

### The proofs

One kit dump per code commit, each verdict against the commit before (main's baseline,
`kit/baselines/10a87707…`, for the first): `verdict-30ab9e8e-vs-baseline.txt` (item 2: "yours"
on its seven cards, link facts `whose` on eight, no lane), `verdict-57156486-vs-30ab9e8e.txt`
(item 3: its cards, the four Commander wipe-row entries, no lane), `verdict-242c3fb3-vs-57156486.txt`
(item 4: "yours" on twelve cards), `verdict-01a7bc03-vs-242c3fb3.txt` (the follow-up: Puppet
Conjurer, Palani's Hatcher and Celestine Cave Witch back to main's values; the review's
refactor moved nothing else; no link fact, no lane). The item 1 table re-run after each
(`item1/measure-<sha>.json`, `table.py`): after item 2 the seven cards' "yours", after item 3
its cards, items 4 and its follow-up nothing on the population.

The last commit's full dump against main (`verdict-01a7bc03-vs-baseline.txt`): "theirs" on 7
cards, "yours" on 20, the wipe row on 4 (Commander), link facts on 15 (leave), lanes 0, the
table scan 63 rows ok on both. Need pages (`topn-*-01a7bc03-vs-baseline.txt`,
`impact/table-b1-3/topn.py`):

- Commander, 285 of 505 needs change in order and values (the "any" and "yours" pages).
  Top 10: 15 needs (8 "creatures that dies", 5 "sacrificed", 2 "exploited"): Ruthless
  Winnower leaves 13 (its "any" 7.319 → 6.981), Slice and Dice enters 8, Josu Vess, Lich
  Knight 5; Elspeth, Sun's Champion, Anowon and Sheoldred, Whispering One move within. Top 25:
  16 needs (8 in membership): Sheoldred enters 8, Anowon leaves 8; Defiler of Souls and
  Ruthless Winnower move down within 14 each.
- Historic Brawl, 169 of 344 needs change. Top 10: 64 needs (60 "the commander dying", 4
  "sacrificed"): Dreadfeast Demon leaves all 64 ("sacrifice a non-Demon creature", a Demon:
  its "yours" 1.929 → 1.241 on Brawl), Daemogoth Woe-Eater enters 60, Redcap Gutter-Dweller
  4. Top 25: 169 needs (165 in membership), Dreadfeast Demon leaving 165, the rest moving up.

### Checks

CI's checks the way CI sees the machine (`tools/ci.sh` on fba8beb0, `ci-fba8beb0.txt`): ruff,
format and ty clean; mtg-utils 13,986 passed (952 skipped), every skill's suite passed. The
standing checks on fba8beb0 (`standing-checks-fba8beb0.txt`, moved into the slice's folder
with `standing-tree-fba8beb0.json`): PASS (a/b: 40 PASS, 0 known fail, 0 fail; c: PASS).

### Left, and why

- Target-opponent moves (shape 4) keep their "theirs": read as one target of either side
  aimed at a creature, at the kill level (Strategic Betrayal 0.722 / 0.735 / 0.791), where
  the sacrifice form ("Target opponent sacrifices", Diabolic Edict) reads one creature
  whenever the opponent has one, no level (0.789 / 0.803 / 0.865). No ruling covers a
  level for another player's pick by another verb; item 2 moved their side only.
- Foreboding Steamboat ("each player chooses two nontoken, non-Vehicle creatures they
  control. Exile them until this Vehicle leaves the battlefield."): its choice is a
  `TargetOnly` under `player_scope: All` with no count, then an exile of `ParentTarget`;
  reading it needs the count phase drops (two), not `each_player` (Commander 0.723 / 0.763 /
  0.809; one each as the sacrifice form 0.523 / 1.526 / 2.050). Summon: Valefor's chapter I
  has no leave link (a `Bounce` of a `TrackedSet`). Both need more than the edict read: the
  backlog.
- Shapes 5 to 7 (a target or chosen player who can be you; the active player at each upkeep,
  already read by share; one player's event) read as their sacrifice forms do already, or one
  take of whichever player.
- Kuon's Essence and the three cards that make their own victims (item 4, above).
- Tradewind Rider Avatar (legal nowhere) moves with Words of Wind.

### What the review left

`~/mtg/tuner-work/cause-graph/drafts/review-edict-moves.md`: merge after text fixes; the code
is right by the cards' text and the rulings in force. The reviewer's hand values equal the
code to four places on every mover worked (Commander theirs / yours / any): Olórin's Searing
Light 0.8413 x (1 + 2 x 0.5888) = 1.8319 / 0 / 1.8319; Curfew 1.8635 / 0.6194 / 2.4829;
Zndrsplt's Judgment 1.8221 / 0.6056 / 2.4278; Sothera, the Supervoid 3.8710; Dispersal
0.4110; Words of Wind 0.8134 / 1.2256 / 2.0390. Curfew's and Zndrsplt's Judgment's own side
falls because your own creature is read at your board's spread and no longer aimed, as "each
player sacrifices a creature" reads. The four cards entering Commander's wipe row are right
by the label: a return to hand already counted (Unsummon is in every removal row, Evacuation
in the Brawl and Commander wipe rows). Dreadfeast Demon's 1.310 / 1.929 / 2.130 to 1.089 /
1.241 / 1.695 is right (it cannot sacrifice itself, and its token copy is a Demon too).
Corrections and leftovers:

- **Gilded Ambusher's link in `hand3.txt`** is 0.286 on Commander by the builder's hand and
  0.1667 by the code, and the code is right: 0.6258 uses x 3 opponents x 0.5074 x 0.25 x
  0.70; the hand file left the condition out and used the turn-by-turn spread where the code
  pools it. The card's own value does not move.
- **Missed by the measurement: Bane of Bala Ged** ("Whenever this creature attacks, defending
  player exiles two permanents they control."): the measurement's actor test takes a scoped
  player or none, and "defending player" is neither, so "Shapes 5 to 7 read as their
  sacrifice forms do already" is not true of it. It reads 0.273 / 0.342 / 0.546 today
  (limited / Brawl / Commander) and 0.121 / 0.139 / 0.267 read as "defending player
  sacrifices two permanents", which would likely take it out of the removal rows. The
  backlog.
- **Nicol Bolas, Dragon-God's +1** ("Each opponent exiles a card from their hand or a
  permanent they control.") has no leave link: phase drops the "or a permanent they control"
  half. It belongs in the table's "no leave link" row. The backlog.
- **A target opponent's forced exile keeps the kill level, an each-opponent's reads none**
  (item 3), though on a one-opponent board the two are the same action: on Brawl, Olórin's
  Searing Light reads 0.763 and Blot Out 0.729. Read alike, Strategic Betrayal and End of
  the Hunt go from 0.722 / 0.735 / 0.791 to 0.789 / 0.803 / 0.865, Blot Out, Debt to the Kami
  and Doomfall to 0.792 / 0.797 / 0.863, and Azula, Cunning Usurper from 0.645 / 0.707 /
  0.787 to 0.672 / 0.693 / 0.741; no row moves. The owner's rule that a ruling reaches
  every case sharing its reason supports reading them alike: the next slice of this lane.
