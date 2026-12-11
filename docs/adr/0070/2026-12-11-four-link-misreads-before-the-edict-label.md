## Amendment, 2026-12-11: before the edict lane becomes a label: four link misreads fixed at their cause

The design of the edict label (`~/mtg/tuner-work/cause-graph/drafts/design-edict-label.md`,
its census in `impact/edict-label/`) found cards where today's edict lane is right and the
leave links misread the card (its class (b)). This slice fixes those misreads at their
cause and nothing else: no label, no `giver` fact, no lane change by design; the lanes move
only where a link fix moves them, each card named. Each built fix is one commit. Proofs with
the proof kit over every card the bulk holds (35,447 in `CardPool.by_name`), outputs in
`~/mtg/tuner-work/cause-graph/impact/edict-link-fixes/` (one `noneeds` dump per commit,
`verdict-<sha>-vs-<prev>.txt` against the commit before, main's baseline
`kit/baselines/53efd77c…` (f74ccb37) for the first; probes in `probe/`). Card texts are the
repository's own lookups (`kit/card.sh`, `cards/`); rules are `rules-lookup` on the
2026-06-19 rules file (`rules.txt`).

### The rulings used (quoted from the rulings digest, `drafts/rulings-digest.md`)

- ONE-VALUE: "Every condition in every per-card number reads ONE value, 0.70, whoever's
  the condition is: the controller's own (...), another player's choice (a loss an opponent
  may decline, `opponent_decides`), a state of the game, a count, a flip, a creature of
  yours given up."
- G58: "an "unless [you do something else]" of the controller's own is the controller's
  option, declined (CR 118.12a ...)".
- G59: "the "any" side is the controller's share read as the controller's own option plus
  every other player's share read as theirs (the one condition value, their pick)".
- THE EDICT LANE'S BOUNDARIES (2026-12-11): "PUNISHERS AND OFFERS ARE IN" and "THE LANE'S
  KEY IS A FORCED SACRIFICE ONLY". Nothing here anticipates them.

### Fix 1: a sacrifice the links read as your own (0f03bcbc)

Two causes, one misread, both in the census's L2.

"Choose two target creatures controlled by the same player. That player sacrifices one of
them of their choice." (Incriminate): phase types a `TargetOnly` of creatures (no
controller) and a `Sacrifice` of its `TrackedSet`. The shared actor read
(`reads._sac_actor_scope`, the rules reading `deaths` takes through `sacrificing_side`)
read the set's controller, which it has none of, as yours. CR 701.21a: "A player can't
sacrifice something that isn't a permanent, or something that's a permanent they don't
control", so the sacrificer is the targets' controller. The read now takes a sacrifice of
"those" from the instruction just before it where that instruction names them by a player
of its own (`reads._tracked_set_source`, `_tracked_set_actor`): a choice of targets names
their controller, any player's where its filter names none (CR 115.1: targets are chosen as
the spell is put on the stack; you can be that player); a sacrifice names its sacrificer.
Every `TrackedSet` sacrifice on the bulk was read (15, `tracked-main.txt`): a token, a
returned card or a pump before it (Thatcher Revolt, Wake the Dead, Tears of Rage) keeps the
old reading, rightly yours; Global Ruin's every-player scope is read before it; Malik, Grim
Manipulator's and Stick Together's parked heads are not reached. One more card moves, in
its link facts only: Gideon's Triumph's "that player sacrifices two of those creatures of
their choice instead" is the target opponent's (`whose` yours to theirs; the link names no
type, so no number reads it).

"Enchant creature / Enchanted creature has "At the beginning of your upkeep, sacrifice a
creature."" (Inevitable End): a granted ability's links were read as if the card's
controller held it. CR 109.5: "The words "you" and "your" on an object refer to the
object's controller"; CR 603.3a: "A triggered ability is controlled by the player who
controlled its source at the time it triggered"; the card's ruling: "the triggered ability
triggers at the beginning of the upkeep of the controller of the enchanted creature, and
that player chooses a creature to sacrifice". An effect in a granted ability is now read
from its holder's side (`deaths._held_by` over `_holder_side`): unchanged for a holder of
yours (the card itself, a token it made, an Equipment's creature, CR 702.6a, a filter you
control, or one naming only permanents you own, which you control by default, CR 110.2: "Commander creatures you own
have …" — Cultist of the Absolute, Far Traveler, Street Urchin, Clan Crafter); any
player's where the holder can be anyone's (an Aura that enchants any creature, CR 303.4a);
for a holder of another player's, theirs becomes yours-or-another's and yours theirs.

A COST in a granted ability is held at today's reading (yours): the holder's controller
pays it (CR 602.2: "Only an object's controller ... can activate its activated ability"),
but the removal number has no reading of a cost another player may choose to pay and would
count it as removal of their creatures. The trial build that read costs too
(`exp1/`, `verdict-exp1.txt`) moved four Auras' opposing number from 0 to: Fallen Ideal and
Animal Boneyard 0.737 / 0.764 / 0.795 (limited / Brawl / Commander), Lunarch Mantle 0.759 /
0.781 / 0.803, Consecrated by Blood 0.630 / 0.716 / 0.763, each out of
`sacrifice_outlets|you|`. They stay; the backlog names what they need.

Movers (verdict `verdict-0f03bcbc-vs-main.txt`: numbers on these two cards alone, link
facts on these and Gideon's Triumph, lanes on these two, the table scan clean, 38 rows ok):

| card | number | main | now | hand |
|---|---|---|---|---|
| Incriminate | theirs | 0 / 0 / 0 | 0.7890 / 0.8034 / 0.8650 | uses 0.7891 / 0.8034 / 0.8650 × 1.0 |
| Incriminate | yours | 0.6374 / 0.4865 / 0.6277 | 0.6429 / 0.4808 / 0.6261 | the same uses × your board's take 0.8148 / 0.5984 / 0.7238 |
| Inevitable End | theirs | 0 / 0 / 0 | 0.5648 / 0.4178 / 0.8087 | uses 0.8056 / 0.8352 / 0.8691 × take 0.7010 / 0.5003 / 0.9305 |

Incriminate now has Diabolic Edict's link facts and reads its numbers to the last digit:
one use, the arrival row's share of seen copies cast for a two-mana removal spell, each
taking one creature of the player's choice where there is one (an edict takes no kill
level). Inevitable End: a granted ability on another permanent counts once
(`deaths._link_blockers`' "an ability on another permanent or a token"), the arrival row of
a three-mana enchantment times the take of one creature of another player's choice on their
board; the minimum the enchanted creature's controller can give up is one creature (the
enchanted one, its Aura then put into the graveyard, CR 704.5m), so once is the text's own
floor. Both enter the removal row on every board (Incriminate as Diabolic Edict is; the
strict label: an opponent's permanent can leave by an effect) and leave
`sacrifice_outlets|you|` (the label `makes_you_sacrifice` reads a sacrifice of yours alone,
as Diabolic Edict's either-side link is no outlet). Their `edict_makers|opponents|` key is
unchanged.

### Fix 2: a granted combat-damage trigger read as either side (9ddfb94a)

"Lieutenant — As long as you control your commander, this creature gets +2/+2 and has
"Whenever this creature deals combat damage to a player, that player sacrifices a creature
of their choice."" (Demon of Wailing Agonies). The printed form reads another player's
(Demon of Loathing, Cabal Executioner: `sacrificing_side` with the trigger's unit, and
`deaths._the_damaged_players`, CR 506.2: "the nonactive player is the defending player";
CR 508.1b: in a game of more players each attacker attacks a player the active player
names). A trigger the card hands out was built with no unit, so the sacrificer fell back to
the sacrificed filter alone (`ScopedPlayer`, read as a targeted player, any player's).
`deaths._granted_links` now builds the granted trigger's own unit (`core.trigger_def_unit`,
as the lanes already read a granted trigger, CR 603.3a) and `_link` reads it, as `granted`,
for who sacrifices and for the damaged player only.

Only those two reads take it. A trial that passed the unit to every read of `_link`
(`x2/`, `verdict-x2.txt`) moved, besides the two cards below, five more by other causes:
Cruel Deceiver and Simic Basilisk (a granted "destroy that creature" typed off its event,
into every removal row, Simic Basilisk's own side above the opponents' where its printed
twin Serpentine Basilisk reads only theirs), Mirror Shield, Vraska, Swarm's Eminence (a
planeswalker typed without the creature, into every removal row with a number of 0) and
the blink of Far Traveler, Constricting Sliver's and Estrid's Invocation's returns. They
are no misread of whose; the backlog holds them.

Movers (verdict `verdict-9ddfb94a-vs-0f03bcbc.txt`: numbers, link facts on these two
cards alone; lanes 0; scan clean):

| card | number | before | now | hand |
|---|---|---|---|---|
| Demon of Wailing Agonies | yours | 0.5109 / 0.5599 / 0.6019 | 0 / 0 / 0 | its one link is another player's |
| Commando Raid | yours | 0.6453 / 0.4768 / 0.6248 | 0 / 0 / 0 | the same ("target creature that player controls") |

Their opposing numbers do not move (Demon 0.3581 / 0.2801 / 0.5600, the granted ability
counted once at the condition value, `test_links_table_step_c`; Commando Raid 0.5552 /
0.3986 / 0.8030): the "either" link already read the opposing side in full. Their
`edict_makers` keys do not move.

### Fix 3: a sacrifice the links do not see (nothing built)

- "At the beginning of each end step, each player who tapped a land for mana this turn
  sacrifices a land of their choice." (Desolation): phase parks the clause
  (`Unimplemented`, `unbound_subject`); the recovery stage reads a `sacrifice` concept of
  lands with an each-player scope, but `_recovered_link` reads creatures only and nothing
  holds the per-player condition ("who tapped a land for mana this turn"). A link would
  need the recovered path read for a land and that condition as a condition on each
  player's share; the label slice gives it a ledger row.
- "Target opponent chooses a number. You may have that player lose that much life. If you
  don't, that player sacrifices all but that many permanents of their choice." (Choice of
  Damnations; its ruling: "that opponent chooses that many permanents and then sacrifices
  the rest"): phase types the sacrifice as one permanent of no type under
  `ParentTargetController`, which names no creature and no permanent a link can type, so
  no link. Closing it is a `misparsed_shapes` row writing the keep-N (phase's
  `ChooseAndSacrificeRest` with the chosen count) under the "If you don't" exclusive
  outcome; a keep-N stays outside the edict key (the design's §6). A ledger row.

### Fix 4: a looped "it" names every object the ability repeats over (e4c9d96f)

"For each creature, its controller sacrifices it unless they pay X life." (Killing Wave;
its rulings: "A player may choose to pay life for some creatures and sacrifice the rest"
and "First, the active player chooses whether to pay X life for each creature they
control. Then each other player in turn order chooses for their creatures"). What the link
read: one sacrifice of an untyped object (`ParentTarget`), reach one, no creature, either
side, uncertain (each player's "unless", CR 118.12a), so no number read it: 0 on every
side and board, in no row. By the rulings it is wrong: each player decides for their own
creatures and each share is read on its own (G59); on your own side your "unless" is your
option, declined (G58); on another player's it is their choice at the one condition value
(ONE-VALUE). The cause is the link's target: the shared read `reads.looped_population`
(out of `_looped_object_controller`, which reads through it) gives the population an
ability repeats over where its instruction names each object as "it" (`repeat_for` an
`ObjectCount`, the target the `ParentTarget`), and `deaths._link` takes it as the target,
every one of them (reach all). No `giver` fact is added. Phase writes the life as `Fixed 0`
(the X dropped); no number reads the payment's size. Every card of the shape on the bulk
(`loops-main.txt`, 5): Killing Wave, Aetherspouts, Cut the Tethers and Cleansing move;
Parallel Evolution's copy is no leave.

| card | number | main | now | hand |
|---|---|---|---|---|
| Killing Wave | theirs | 0 / 0 / 0 | 1.3476 / 0.9682 / 4.3315 | 0.70 × Damnation's 1.9251 / 1.3831 / 6.1879 |
| Killing Wave | yours | 0 / 0 / 0 | 1.4113 / 1.2363 / 1.9960 | Damnation's, in full |
| Aetherspouts | theirs | 0 / 0 / 0 | 0.7492 / 0.6830 / 0.9248 | uses 0.6744 / 0.7278 / 0.8173 (mana value 5) × Aetherize's per use 1.1109 / 0.9384 / 1.1316 |
| Aetherspouts | yours | 0 / 0 / 0 | 0.9772 / 0.9642 / 1.5395 | the same uses × 1.4490 / 1.3248 / 1.8837 |
| Cut the Tethers | theirs | 0 / 0 / 0 | 0.0674 / 0.0484 / 0.2166 | 0.70 × its certain reading 0.0963 / 0.0692 / 0.3094 |
| Cut the Tethers | yours | 0 / 0 / 0 | 0.0706 / 0.0618 / 0.0998 | its certain reading, in full |

Killing Wave reads as Damnation ("Destroy all creatures.") does: the same timed sweep of
every creature at mana value 4 (X counted as `costs.X_COST_VALUE`). It enters the removal
and wipe rows on every board; Aetherspouts the removal row on every board and the wipe row
on limited and Brawl, as Aetherize ("Return all attacking creatures to their owner's
hand.") does; Cut the Tethers none. Cleansing ("For each land, destroy that land unless any
player pays 1 life.") gains a lands-only sweep link no number reads. Verdict
`verdict-e4c9d96f-vs-9ddfb94a.txt`: numbers on the three cards, link facts on those and
Cleansing, lanes 0, scan clean. What the label slice must add for Killing Wave: its
`giver` is `each` (every player for their own creatures; on the key's slice an
`edict_makers|each|` sacrifice, as today's lane has it).

### Item 5: an opponent's edict counted as filling your graveyard (measured, nothing built)

`need_builders._graveyard_fill_need` builds a commander's need for "<type> cards reaching
your graveyard" (a trigger on a card put into your graveyard, or an effect that takes a
typed card from it) with the keys `mill_makers`, `discard_makers`, `discard_outlet`, and
for a creature card `sacrifice_outlets` and `edict_makers`; `need_model.satisfies` matches
a card by key, whatever its scope. An `edict_makers|opponents|` card puts a creature into
ANOTHER player's graveyard (CR 701.21a: its controller moves it to its owner's
graveyard), so it supplies nothing. Measured (`probe/fill_need.py`, `fill-need.json`, the
pages' key arm against main's production signals in the kit's `lanes.json`, cards in the
commander's colour identity): 104 of the 3,785 Commander commanders carry such a need,
every one with suppliers that supply it only through an opponents-only edict, 19 to 169 a
page (median 103). Sefris of the Hidden Ways: by key match 2,119 suppliers, 125 of them only so
(Archon of Cruelty, Chainer's Edict, Breaker of Creation, Baleful Beholder, Blessed
Alliance …), 74 every-player edicts rightly in (All Is Dust, Barter in Blood, Abyssal
Gatekeeper …); on the baseline's own need page, cut to Commander-legal cards in identity,
124 of 1,320 (73 every-player edicts: the key match counts Choice of Damnations and
Desolation, which the page does not hold). Meren of Clan Nel Toth: by key match 1,519
suppliers, 114 only so, 65 every-player edicts; on the page 113 of 1,118 (64). The fix is the need's: read the key's scope (`each` only) or, after the label, the
links' `giver`; the backlog holds it.

### The simplify pass (f1f94c2c)

`_holder_side` folds its two "yours" answers into one test; `reads._tracked_set_actor`
reads the shared `OBJECT_FILTER_TAGS`. No value moves.

### The proof

The full dump of f1f94c2c against main (`verdict-final.txt`): numbers move on
Aetherspouts, Commando Raid, Cut the Tethers, Demon of Wailing Agonies, Incriminate,
Inevitable End and Killing Wave, the values the tables above give; the removal row on
Aetherspouts, Incriminate, Inevitable End and Killing Wave (in, every board), the wipe row
on Killing Wave (every board) and Aetherspouts (limited and Brawl); link facts on those and
Cleansing and Gideon's Triumph; lanes on Incriminate and Inevitable End alone, each losing
`sacrifice_outlets|you|` and nothing else; the table scan 38 rows, every one ok. Need pages:
481 of 503 Commander and 326 of 342 Historic Brawl pages change in order or value, none in
its top 10 on either board and none in its top 25 on Commander (`topn.txt`); in its top 25
on Historic Brawl one page, "opponents' creatures being sacrificed" (Tergrid, God of
Fright): Inevitable End enters, Witch of the Moors leaves (`topn-brawl.txt`). The token
count, the mana and card-draw numbers do not move.

### What is left (the backlog)

- A cost in an ability an Aura hands out is read as yours (fix 1; four Auras, both numbers
  above).
- A granted trigger's other reads have no unit (fix 2's trial: Cruel Deceiver, Simic
  Basilisk, Mirror Shield, Vraska, Swarm's Eminence, and the returns of Far Traveler,
  Constricting Sliver and Estrid's Invocation).
- Desolation and Choice of Damnations have no sacrifice link (fix 3): ledger rows in the
  label slice.
- The graveyard-fill need reads an opponents-only edict as filling your graveyard (item 5).
- Killing Wave's `giver` (`each`) is the label slice's.

### CI and the standing checks

On f1f94c2c: CI's checks the way CI sees the machine (`ci-f1f94c2c.txt`): ruff, format and
`ty` clean; mtg-utils 14,888 passed, 952 skipped, and every skill's suite passed. The
standing checks (`standing-checks-f1f94c2c.txt`, moved into the slice's folder): PASS (a/b
40 PASS, c PASS). Fix 1's commit (0f03bcbc) left one docstring line over the line limit;
fix 2's commit wraps it.

No `legacy` row is deleted, split or added: the tables hold what main's do.

### What the review left (2026-12-11)

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-edict-link-fixes.md`)
worked its hand values before reading the builder's (equal to the tables above cell for
cell), found numbers moving on seven cards and facts on nine (Gideon's Triumph and Cleansing
facts only), the lanes changing on Incriminate and Inevitable End alone, nothing of the
label anticipated, `looped_population` reaching four cards of the 130 "For each …, … it"
texts on the bulk, each read right, and each of three mutations failing named tests. Two
corrections to the text, made above (item 5's figures; CR 110.2's "by default"). Killing
Wave follows the rulings word for word: the opponents' side 0.70 x Damnation = 4.332 on
Commander (another player's decision at the one condition value), your own side Damnation
in full, 1.996 (the owner's G58: your own "unless" is your option, declined; he refused the
condition value there), the "any" side their sum (G59), X read as 3 for the cast turn and
the life paid unread; its wipe-row answer clears the line with the 0.70 in it. Open
readings, both numbers given and nothing decided (the backlog): Incriminate reads as an
edict, 0.865 on Commander, though its caster aims it (two creatures of one player, no
hexproof target): at the kill level 0.722 / 0.735 / 0.791; Inevitable End counts once by
the word for an ability on another permanent (repeating: 2.486 / 2.032 / 3.656), and its
take per use reads 0.701 / 0.500 / 0.930, below the text's own floor of one (the enchanted
creature is always a creature its controller has); Aetherspouts reads as its twin Aetherize
does on main: its own side (1.540 on Commander) is a cast on your own attack, which the
text allows, and its "any" side adds both sides (2.464) where one use takes only one
player's attackers (CR 508.1 by the reviewer's lookup): inherited from Aetherize, no
top-25 page moved; Shellshock, outside this slice and on main too, reads `whose` yours and
reach all (2.298 of your own creatures on Commander, none of theirs).
