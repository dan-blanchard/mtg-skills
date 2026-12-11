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
page's keys and adds it.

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
cards leaves; their add pages lose the 171.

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
enchantment") do not. With main's read restored every one of the eight fails
(`old-read-restored.txt`: each negative satisfies the need by its key, no positive by a
predicate). Sefris's need no longer holds `edict_makers` among its keys.

### Checks

`ruff check`, `ruff format --check` and `uvx ty check src/` clean; CI's checks as CI sees
the machine (`ci-d9904e85.txt`: mtg-utils 14,977 passed, 952 skipped; every other suite
passed) and the standing checks (`standing-checks-d9904e85.txt`: a/b PASS 40, c PASS) on
d9904e85. A simplify pass over the diff found no behaviour problem; left as built, since
the code is the one the dump proves: the link view stays in `labels` beside the other edict
views, as the design asks; `satisfies` still runs a need's predicate before its keys (the
same answer; an order every need shares); the label dedup above, measured.
