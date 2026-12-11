## Amendment, 2026-12-12: the graveyard-fill need reads the links

A commander's need for cards of a type "reaching your graveyard" (Sefris of the Hidden
Ways, Meren of Clan Nel Toth, Mirko, Obsessive Theorist) read the lane key `edict_makers`
whole for a creature card: an edict only OTHER players make (Grave Pact, Cruel Edict)
counted as filling YOUR graveyard. CR 701.21a, as `rules-lookup` returned it: "To
sacrifice a permanent, its controller moves it from the battlefield directly to its
owner's graveyard"; CR 404.1: "Any object that's countered, discarded, destroyed, or
sacrificed is put on top of its owner's graveyard". A first fix (read only the key's
`each` scope) was built in the slice "the edict lane is a label", reviewed and taken out:
it also dropped the edicts the controller may aim at themself ("Target player sacrifices a
creature" — Diabolic Edict), against the owner's standing "keep own-target uses"
(2026-12-01). This slice reads the LINKS. The design and its census are
`~/mtg/tuner-work/cause-graph/drafts/design-edict-walk.md`, Part B, and
`impact/edict-walk/fill-census.txt`; this slice's outputs are in
`~/mtg/tuner-work/cause-graph/impact/fill-need/` (the census re-run on main 4c80fd2b,
`census-4c80fd2b.txt`; the kit's full dump of the code commit, `d9904e85/`, and its
verdict against main's baseline `kit/baselines/ca4a1fa3…`). Card texts are the
repository's own lookups (`kit/card.sh`).

### The decisions it reads

- The owner's "keep own-target uses" (2026-12-01): a card you may aim at your own
  permanents stays findable; narrow a view, never drop the link.
- G117 (the coordinator's): "An edict that names only artifacts or enchantments does not
  feed "a creature card reaching your graveyard" (...) the need reads the death family's
  own test (`deaths.feeds` for "your own nontoken creature dies": the link's `creature`
  fact), as the commander's death need already does; an artifact creature can be the
  artifact given up (CR 300.2), but the link names no creature."

### The read (d9904e85)

`labels.edicts_your_creature_card(link)`: an edict (`labels.edicts`: a giver, by an
effect, not a blink, to the graveyard) that `deaths.feeds` accepts for one stated wait, a
nontoken creature of yours dying (CR 700.4: "The term dies means "is put into a graveyard
from the battlefield.""; nontoken, as a token is no card, CR 108.2 and 111.1). `feeds`
asks of it `to` graveyard, the `creature` fact, not `tokens_only`, and `whose` yours or
either: a giver `each`, a targeted player or a chosen player who may be you stays; each
opponent or a target opponent (`theirs`) leaves. `labels.card_own_creature_edict_links`
reads the card's leave links on the controller's own share (`side_share("yours")`), the
per-card memoized read the death need's link reads use (`deaths.card_leave_links`); no
whole-pool pass, no lane key. `need_reads.edicts_your_creature_cards` is the need's
predicate, and `need_builders._graveyard_fill_need` drops `edict_makers` from a creature
page's keys and adds it. (Fix round 1, below, renames the two card reads
`labels.card_own_edict_links` and `need_reads.edicts_your_cards` and gives them the need's
own card types; the creature test is this one.)

The need's other arms are untouched: `mill_makers`, `discard_makers`, `discard_outlet`
(every fill page), `sacrifice_outlets` (a creature page) and `land_sacrifice_makers` (a
land page) are read by key as before; a page of no creature type gets no predicate. The
dump proves it: every renamed need's keys are main's less `edict_makers` and the rest of
its identity is equal (`fill_compare.py`), and no card the predicate does not reach left.

One structural difference: `commander_needs` keeps one predicate need per label, where it
kept one keyed need per key set, so two creature-fill pages of different labels on one
commander would now both be kept. No commander builds two (`fill_labels.py` over every
Commander and Historic Brawl commander on main: one commander builds two fill labels with
one key set, Estrid, the Masked, Auras and enchantments, which carry no predicate); the
dump's commanders carry the same needs as main's once the fill keys are renamed.

### What moved

The kit's full dump of d9904e85 against main's baseline (`verdict-d9904e85-vs-main.txt`):
numbers none (35,447 cards), link facts none, lanes none, the table scan clean (31 rows,
none not ok); need pages: 0 changed in order or values among the needs both sides hold,
and the fill needs' identities alone differ (13 on Commander, 10 on Historic Brawl: the
renamed key set and the predicate). Matched by label (`fill-compare-d9904e85.txt`):

| board | pages | commanders | cards before → after | out | in |
|---|---|---|---|---|---|
| Commander | 13 | 104 | 2,270 → 2,101 | 169 | 0 |
| Historic Brawl | 10 | 83 | 1,188 → 1,110 | 78 | 0 |

The kit dumps a page over the cards with a leave, death or body link; on the real page
Choice of Damnations and Desolation leave too (below), so 171 on Commander. Every page
loses exactly the census's cards (`census-4c80fd2b.json`, re-run on main 4c80fd2b, equal to
the design's), the cards that stay keep their order and values, and every other need page
and every commander's list of needs is equal to main's. What leaves, by class (Commander /
Historic Brawl):

| class | count | examples (texts from `kit/card.sh`) |
|---|---|---|
| opponents only, each opponent | 102 / 56 | Grave Pact ("each other player sacrifices a creature of their choice"), Agent of the Fates |
| opponents only, a target opponent | 33 / 21 | Cruel Edict ("Target opponent sacrifices a creature of their choice"), Archon of Cruelty |
| own side, lands only | 24 / 0 | Argothian Wurm ("any player may sacrifice a land"), Feast of Worms, Din of the Fireherd |
| own side, artifacts or enchantments only (G117) | 8 / 1 | Molder Slug ("that player sacrifices an artifact"), Abzan Advantage, Pir's Whim, Dromoka's Command |
| own side, "noncreature, nonland permanent" | 1 / 0 | Maarika, Brutal Gladiator |
| no edict link (the key by a ledger row) | 1 / 0 | Malik, Grim Manipulator ("you and target opponent each secretly choose a creature that player controls") |

Of the 39 target-player edicts the first fix dropped, 32 stay on every Commander fill page
(`r39-stay-check.txt`: Angrath's Rampage, Celestial Flare, Chainer's Edict, Consecrate //
Consume, Consuming Vapors, Custodi Lich, Dead Drop, Devour Flesh, Diabolic Edict, Dispense
Justice, Entrapment Maneuver, Exile into Darkness, Far // Away, Foul-Tongue Invocation,
Gatekeeper of Malakir, Geth's Verdict, Grave Exchange, Hit // Run, Incriminate, Inevitable
End, Invasion of Azgol // Ashen Reaper, Misguided Rage, Odds // Ends, Sporogenic Infection,
Sudden Edict, To the Slaughter, Twisted Justice, Umbral Juke, Undercity Plague, Virtus's
Maneuver, Warren Weirding, Wing Shards) and 7 leave by type, not by side: Abzan Advantage,
Dromoka's Command, Pir's Whim, Structural Collapse (artifacts or enchantments: G117), Din
of the Fireherd, Feast of Worms, Land Equilibrium (lands).

Top 10 and top 25 (`topn-d9904e85.txt`, `edict-label-build/topn_by_label.py`; the dump's
key-page order is by name, the tuner's by play-rate, which the kit does not dump): on all
13 Commander pages, top 10 − Abzan Advantage + Ace, Fearless Rebel; top 25 − Abzan
Advantage, Agent of the Fates + Ahriman, Ainok Strike Leader. Historic Brawl: none.

Scoring decks (`decks.txt`, the w-2026-11-27 roots, read only): three of 55 have a
commander carrying a fill page, all in the held-out 20: AhoyMateys_LCC (Admiral Brass,
Unsinkable, "Creature Pirate"), CavalryCharge_MOC (Sidar Jabari of Zhalfir, "Creature
Knight"), RevenantRecon_MKC (Mirko, Obsessive Theorist, "Creature"). None of their deck
cards leaves. Whether their add pages change at all is the broad line's question (fix
round 1, below): by the review's approximation all three commanders' fill needs are broad
on main and on the build, so `swaps.need_avenues` opens no fill page for them either way.

### Choice of Damnations and Desolation

Both hold `edict_makers` by a ledger row and have no sacrifice link (the backlog's entry
on the four link misreads, (c)). The need now reads no edict for them (`ledger-kept.txt`:
`edict_makers|opponents|` and `edict_makers|each|`, no edict link, the need not met), and
both leave its pages; the kit's page dump does not hold them (no leave, death or body
link). Right for both by their text: Choice of Damnations's "Target opponent chooses a
number ... that player sacrifices all but that many permanents" fills an opponent's
graveyard; Desolation's "each player who tapped a land for mana this turn sacrifices a
land" is lands alone. A gap only where their sacrifices have no link: if either gained a
link, the read would take it as the others are taken.

### Two link misreads, left (the backlog)

- Din of the Fireherd: "Target opponent sacrifices a creature ... then sacrifices a land of
  their choice". The first instruction's link reads `whose` `theirs`, the second's
  `either`. The need reads the card out either way: its creature link is the opponent's and
  its land link names no creature. It is counted as "own side, lands only" where the text
  makes it opponents only; a read of a land link's side would be wrong. Land Equilibrium
  reads `either` the same way where only an opponent can be "that player".
- Make an Example: "Each opponent sacrifices the creatures in their chosen pile". Its link
  has no types and `creature` False; the need reads it out by its side (`theirs`), which is
  right whatever its types.

### Tests

`test_a_creature_card_fill_need_reads_the_edicts_that_can_take_yours` (real cards through
the testkit): Diabolic Edict ("Target player sacrifices a creature of their choice") and
Fleshbag Marauder ("each player sacrifices a creature of their choice") supply the need by
its predicate; Cruel Edict ("Target opponent ..."), Grave Pact ("each other player ..."),
Feast of Worms and Argothian Wurm (lands), Molder Slug ("that player sacrifices an
artifact", added to the card snapshot) and Abzan Advantage ("Target player sacrifices an
enchantment") do not. With main's read restored two tests fail: this one at its first
assertion (`fill.predicate is ...`: main's need has no predicate), and
`test_graveyard_arrival_from_anywhere_is_a_fill_need_not_a_death` (Sefris's keys hold
`edict_makers` again). Card by card (`old-read-restored.txt`, a probe of main's need): the
six negatives satisfy it by the key, and the two positives satisfy it by the key too, with
no predicate. Sefris's need no longer holds `edict_makers` among its keys.

### Checks

`ruff check`, `ruff format --check` and `uvx ty check src/` clean; CI's checks as CI sees
the machine (`ci-d9904e85.txt`: mtg-utils 14,977 passed, 952 skipped; every other suite
passed) and the standing checks (`standing-checks-d9904e85.txt`: a/b PASS 40, c PASS) on
d9904e85. A simplify pass over the diff found no behaviour problem; left as built, since
the code is the one the dump proves: the link view stays in `labels` beside the other edict
views, as the design asks; `satisfies` still runs a need's predicate before its keys (the
same answer; an order every need shares); the label dedup above, measured.

### Fix round 1: the need's own card types

The review (`~/mtg/tuner-work/cause-graph/drafts/review-fill-need.md`, finding 1) found the
edict arm reading "a creature card" on every fill page, where four commanders' fill needs
also ask for other cards (texts from `kit/card.sh`): Ayara, Furnace Queen ("return up to
one target artifact or creature card from your graveyard"), Gerrard, Weatherlight Hero
("all artifact and creature cards in your graveyard that were put there from the
battlefield this turn"), Excava, the Risen Past ("artifact, creature, or non-Aura
enchantment card") and Neva, Stalked by Nightmares ("target creature or enchantment
card"). A sacrificed artifact or enchantment goes to its owner's graveyard as a creature
does (CR 701.21a; CR 404.1: "Any object that's countered, discarded, destroyed, or
sacrificed is put on top of its owner's graveyard"), so an edict that can take one of
yours feeds those needs. G117 is about creature-card pages, and stands on them.

The read as it now is (787564e6, corrected by ddf04344) (commits before the rebase, kept on `backup/fill-need-pre-rebase`; on main 8195c115 they are 771a481d and 8cc41d31, with the same patch to the slice's code): the fill need's predicate is
`need_reads.edicts_your_cards` with the need's own types (`partial(..., types=...)`), over
`labels.card_own_edict_links` (the card's leave links on the controller's own share, as
before) and `labels.edicts_your_card(link, types)`: a creature by
`edicts_your_creature_card` exactly as built (the death family's `creature` test), and any
other type the need names by `deaths.feeds` for one more stated wait, a nontoken permanent
of yours of those types sacrificed (`_your_card_sacrificed`: `feeds` asks a sacrifice to
the graveyard, a type `deaths._types_meet` finds among them, not only tokens the card made,
and `whose` yours or either). The need's other types are read per arm of its filter, by
the shared walk `deaths._noncreature_arms` (the arms that admit a card with no creature;
a subtype names its card type; given an `untyped=` keyword, so an arm naming no permanent
type reads none here, where on the battlefield it reads any permanent): every arm of
Desdemona, Freedom's Edge's "target creature card in your graveyard that's an artifact or
that has mana value 3 or less" asks a creature card, so her page reads the creature test
alone. 787564e6 read the filter's core types flattened and returned Scrap Mastery and
Structural Collapse to her page, two pairs past the eight; ddf04344 corrects it. A need
that names no creature card still reads no edict, as on main (the backlog, (g)).

The kit's full dump of ddf04344 (`fix1-ddf04344/`; `verdict-fix1-ddf04344-vs-main.txt`):
numbers none (35,447 cards), link facts none, lanes none, the table scan clean (31 rows);
need pages: 0 changed in order or values among the needs both sides hold, the fill needs'
identities alone differ (13 Commander, 10 Historic Brawl), as for the build. By label
against main and the build (`fill_compare_fix1.py`, `fill-compare-fix1-ddf04344.txt`): every
other need is equal to main's and the build's, every commander carries the same needs, the
nine Commander pages that read the creature test alone (Desdemona's among them) and eight of
the ten Historic Brawl pages are the build's page for page and value for value, nothing enters a page main did
not have, nothing leaves against the build, and the cards kept hold main's order and values.
What returns, over every legal card of the board (the kit's page):

| page (board) | commanders | returned |
|---|---|---|
| Artifact Creature (Commander) | Ayara, Gerrard | Maarika, Brutal Gladiator; Molder Slug; Pir's Whim; Scrap Mastery; Structural Collapse; Wave of Vitriol |
| Artifact Creature Enchantment (Commander) | Excava | the six, and Abzan Advantage, Dromoka's Command, Simplify |
| Creature Enchantment (Commander) | Neva | Abzan Advantage, Dromoka's Command, Maarika, Pir's Whim, Simplify, Wave of Vitriol |
| Creature Planeswalker (Commander) | Liliana the Repentant, Nicol Bolas, the Ravager, Storrev, Devkarin Lich | Maarika ("a noncreature, nonland permanent": a planeswalker can be one) |
| Artifact Creature Enchantment, Creature Enchantment (Historic Brawl) | Excava; Neva | Dromoka's Command |

Inside each commander's colour identity and legal on the board, exactly the review's eight
card-page pairs return on Commander: Scrap Mastery and Structural Collapse ("Target player
sacrifices an artifact and a land of their choice") on Ayara's, Gerrard's and Excava's
pages, Abzan Advantage ("Target player sacrifices an enchantment of their choice") on
Excava's and Neva's; none on Historic Brawl (Dromoka's Command is green and white, Excava red
and white, Neva white and black). Maarika (black, red and green) is in no such commander's
identity. Nahiri, the Unforgiving's Historic Brawl page ("Creature Equipment") now reads
the artifact arm (an Equipment is an artifact), and no Historic Brawl-legal card returns
to it: it is the build's page.

Tests: `test_a_fill_need_for_artifact_cards_reads_the_artifact_edicts_that_can_take_yours`
(Gerrard's need: Molder Slug and Diabolic Edict supply it, Abzan Advantage, Feast of Worms
and Cruel Edict do not, and Molder Slug still supplies no part of Sefris's creature need) and
`test_a_fill_need_asking_a_creature_in_every_arm_reads_no_artifact_edict` (Desdemona: types
`("Creature",)`; Diabolic Edict supplies, Molder Slug does not); the Sefris test reads the
partial's types. Each fails with its part of the fix removed (`fix1-mutations.txt`, scratch
copies of the test file): with the other-type arm removed the Gerrard test fails; with the
types ignored (any edict of yours) the Sefris, Gerrard and Desdemona tests fail; with the
filter's core types flattened (787564e6's read) the Desdemona test fails. With main's read
restored on the build, the two tests named above fail and no other.

The broad line (the review's finding 3). `swaps.need_avenues` opens no page for a need over
`BROAD_SHARE` (0.10) of the identity's nonland pool unless it has an impact number; the
fill need has none and no `breadth`, so it is judged on every supplier. The pool is the
tuner's own identity search (`need_pages`' `_run_search`, play-rate ordered), which the
kit does not reproduce, so the shares below are the review's approximation (its `broad.py`
re-run read only on this dump: keys from main's lanes, the predicate from the dumped page,
the identity's nonland legal cards from the bulk; `broad-fix1-commander.txt`,
`broad-fix1-brawl.txt`), not the tuner's exact count. On Commander 77 of the 104
commander-need rows are broad on main and after the fix, and none crosses the line. The
three scoring decks' commanders read creature-only pages, which the fix leaves as built:
Admiral Brass, Unsinkable 0.143 → 0.135, Sidar Jabari of Zhalfir 0.115 → 0.110, Mirko,
Obsessive Theorist 0.146 → 0.139, broad before and after, so `need_avenues` opens no fill
page for them on main or on this branch and their add pages do not change by this slice.
The four commanders of this round: Gerrard (0.083 → 0.079) and Excava (0.083 → 0.079) stay
under the line, so their pages open with the returned cards; Ayara (0.145 → 0.136) and Neva
(0.109 → 0.102) stay broad. On Historic Brawl Betor, Ancestor's Voice and Nethroi, Apex of
Death (creature-only pages) cross under the line, 0.107 → 0.099 by this approximation (873 of 8,784 nonland cards against a line of 878: about five cards, so the tuner's exact pool decides), so a
fill page opens for them that main never had; no scoring deck carries either.

Checks on ddf04344: `ruff check`, `ruff format --check` and `uvx ty check src/` clean; CI's
checks as CI sees the machine (`ci-ddf04344.txt`: mtg-utils 14,979 passed, 952 skipped;
every other suite passed) and the standing checks (`standing-checks-ddf04344.txt`: a/b PASS
40, c PASS). The text points of the review are fixed above: `labels.edicts_your_creature_card`'s
docstring says the link's `creature` fact reads none for an edict of lands, or of artifacts
or enchantments, alone (`reads.filter_can_name_creature` over `NONCREATURE_CORE_TYPES`), and
that an artifact creature can be the artifact given up (CR 300.2: objects with more than one
card type "are subject to spells and abilities that affect either or all of those card
types"), which the links do not read; "Tests" names what fails with main's read restored;
"What moved" no longer says the scoring decks' add pages lose the 171. Nicol Bolas,
Planeswalker's −9 and Malik, Grim Manipulator's sacrifice link go to the backlog.

### What the verification of fix round 1 left (2026-12-12)

The independent verification (`~/mtg/tuner-work/cause-graph/drafts/verify-fill-need-fix1.md`)
compared the three dumps itself (main, the first build, the round): inside each
commander's identity exactly the eight pairs return on Commander and none on Historic
Brawl; nothing enters a page main lacked, nothing leaves against the build, the kept cards
keep main's order and values; every other need and every commander's list of needs equals
main's; Desdemona, Freedom's Edge's page equals the build's; the numbers, link facts, lanes
and table scan are byte-identical across the three; both mutations fail named tests. The
same code was rebased onto the edict walk (main 8195c115) and dumped again by the
coordinator (numbers none, link facts none, lanes none; only the fill needs differ), and
scoring run N155 on that head changed no pair. Low, for the backlog: `need_builders`
imports the private `deaths._noncreature_arms` from another module.
