## Amendment, 2026-12-15: the cost-change family's links

"A spell's or ability's cost is changed": a cost reduction and its mirror, a tax. The
coverage census ranks it ninth (phase's static `ModifyCost`: `Reduce` on about 280
played cards, `Raise` on about 25). This slice builds FACTS ONLY. Nothing reads them;
the number is the next slice.

**The rules** (`rules-lookup`):
- CR 601.2f: "The total cost is the mana cost or alternative cost …, plus all
  additional costs and cost increases, and minus all cost reductions." It is "{0}" if
  reduced to nothing, and "can't be reduced to less than {0}".
- CR 602.2b: an activated ability's "analog to a spell's mana cost (as referenced in
  rule 601.2f) is its activation cost". The same changes apply.
- CR 118.7: a cost "may be changed or reduced by effects".
  - 118.7a: a generic reduction touches only the generic component.
  - 118.7b–118.7d: a coloured or colourless reduction the cost doesn't ask for
    reduces generic mana.
  - 118.7e: a hybrid symbol's half is chosen.
- CR 118.8: an additional cost is paid "at the same time they pay the spell's mana
  cost".
- CR 118.9: an alternative cost is paid "rather than paying the spell's mana cost"
  ("You may cast [this object] without paying its mana cost"). CR 601.2b: "A player
  can't apply two alternative methods of casting or two alternative costs to a single
  spell."
- The cost keywords:
  - affinity (CR 702.41a: "This spell costs {1} less to cast for each [text] you
    control") and undaunted (CR 702.125a: "for each opponent you have");
  - convoke (CR 702.51a), delve (CR 702.66a) and improvise (CR 702.126a): "rather
    than pay that mana", tap a creature, exile a card from your graveyard, or tap an
    artifact;
  - emerge (CR 702.119a): an alternative cost "reduced by … the sacrificed creature's
    mana value";
  - assist (CR 702.132a): another player helps pay.

**The boundary with alternative costs.** A change to a cost (an increase, a
reduction, an additional cost) is this family's. An ALTERNATIVE cost (CR 118.9) is
not: it replaces the mana cost rather than changing it. It stays with
`ConceptTree.card_alt_costs` / `card_curve_costs` and with the static modes and
effects the roster gate lists unread with a reason. Left out, by card (`left.txt`):
- the static modes `CastWithAlternativeCost` 20, `CastFromHandFree` 10 (Omniscience)
  and `AlternativeKeywordCost` 6;
- the effects `FreeCastFromZones` 2, `MadnessCast` 61 and `CastCopyOfCard` 21;
- the keywords emerge 15 and assist 17;
- the casting permissions (`GraveyardCastPermission` 78, `TopOfLibraryCastPermission`
  53, `ExileCastPermission` 19);
- `CastWithKeyword` 68 (a keyword granted to spells);
- the `card_alt_costs` kinds (flashback 219, morph 153, suspend 73, madness 63,
  foretell 52 and the rest).

A cost to attack or block is not this family either. Counted only (`attack.py`):
`CantAttack` under an `UnlessPay` condition 18 (Ghostly Prison), `CantAttackOrBlock`
5, `CantBlock` 1.

**The links** (`links/cost_changes.py`; `costs.py` is taken by `_analysis/costs.py`).
`CostLink` has one link per way a card's own text changes what a spell or ability
COSTS, by structure:
- the static modes `ModifyCost`, `ReduceAbilityCost`, `ReduceActionCost`,
  `DefilerCostReduction` and `ImposeAdditionalCost`, including a static an effect
  grants (`GrantStaticAbility`);
- an activated ability's own `cost_reduction` ("This ability costs {1} less to
  activate for each …");
- the one-shot `ReduceNextSpellCost`;
- a casting permission's `cast_cost_modifier` ("Spells cast this way cost {2} more");
- the cost keywords of the phase record.

Its facts:
- `what`:
  - `itself`: the card's own spell;
  - `spells`;
  - `abilities`;
  - `ability:<keyword>` (equip, cycling, ninjutsu …);
  - `its_ability`: the card's own activated ability;
  - `action:<action>` (plot).
- `whose`: `yours`, `theirs` (an opponent's: a tax when it raises), `each` (every
  player's, from a filter naming no controller), or `permitted` (the player a casting
  permission names).
- `direction`: `reduce`, `raise`, `minimum` (Trinisphere), or `pay_instead` (convoke,
  delve, improvise).
- The amount:
  - `amount`: generic mana a unit;
  - `shards`: coloured symbols;
  - `amount_kind`: `fixed`, `counted` or `spent`;
  - `counts`: the counted amount's kind, the quantity's tag with its objects
    (`ObjectCount:You:Artifact`, `ObjectCount:any:Creature`,
    `PropertyAggregate:Max:Power`, `Opponents`);
  - `floor`: the mana the change can't take a cost below (Training Grounds' 1);
  - `extra`: a non-mana cost added (Terror of the Peaks' `life:3`).
- `narrowed` and `types`: what the change applies to. They use the removal links'
  narrowing tokens (`HasColor:Red`, `Non:Creature`, `Subtype`, `Targets`, `Cmc`).
  Three new tokens:
  - `From:<zone>`: the zone a spell is cast from, by the shared
    `reads.filter_inzone_zones`;
  - `CastThisWay`: a permission's spells;
  - `Granted`: the cards an effect hands "This spell costs {1} less" to (Richlau,
    Headmaster; Scalar Scholar), which are not the card's own spell.
- `condition`: a state condition, as its tag (`QuantityComparison` for "the second
  spell you cast each turn"; `DuringYourTurn`).
- `lasts`: `static`, `this_turn` (a static an effect grants until the turn ends),
  `granted`, `next_spell`, `cast_this_way`, `its_cast`, `its_activations` or
  `keyword`.
- `delivery`, `repeatable`, and the terms facts of a one-shot instruction
  (`conditional`, `own_condition`, `cast_elsewhere`, `optional`,
  `opponent_decides`, `branch`).
- `spends`: what a keyword pays with (`untapped_creature`, `graveyard_card`,
  `untapped_artifact`), from its rule.
- `self_read`: below.

**The boundary with what already reads a card's own discount.** `commander_cost`
prices a commander's affordable turn. `links/cast_turn.py` reads it for the turn a
timed sweep is cast. Both read the first `ModifyCost{Reduce}` over `SelfRef`
through `commander_cost.read_self_discount`.

That read's node pricing is now public, `commander_cost.discount_from_node`. It is
the same function, which `read_self_discount` still calls, so no value moves. The
self-discount link carries its result as `self_read` (`count:Creature`,
`sum:Power`, or the status `unmodelled (…)`), so the link is built on the same read
and cannot contradict it.

Census (`census.txt`, "boundary"):
- 6 cards are priced by `commander_cost` and agree with the link: Blasphemous Act,
  Vanquish the Horde, Ghalta, Primal Hunger, Volcanic Salvo, The Lord of the Eagles,
  The Pride of Hull Clade.
- Of these, `cast_turn` reads 2 as a creature count: Blasphemous Act and Vanquish the
  Horde. Both links read `ObjectCount:any:Creature`.
- 255 self-discount links are left unpriced by `commander_cost`: a condition, a
  fixed amount, or a quantity it does not price. That is no disagreement.
- No card is priced with no link, has several own discounts, or has a link whose
  reading differs.

**The roster gate** (`test_links_cost_changes.py`):
- Phase's 241 effects: read 3 (`ReduceNextSpellCost`; `CastFromZone` and
  `GrantCastingPermission` by their `cast_cost_modifier`), unread with a reason 5
  (`FreeCastFromZones`, `MiracleCast`, `MadnessCast`, `CastCopyOfCard`, `PayCost`),
  no cost change 233.
- Phase's 67 data-carrying static modes (the schema's `mode` variants): read 5,
  unread with a reason 10 (the alternative costs, the casting permissions,
  `CastWithKeyword`, `PayLifeAsColoredMana`, `CantPayCost`,
  `SpendManaAsAnyColor`), none 52.
- The cost keywords: read 5 (affinity, undaunted, convoke, delve, improvise),
  unread 2 (emerge, assist).

**The views** (`labels.py`):
- `reduces_your_costs`: your other spells or abilities, yours or every player's, by a
  static or a repeatable effect.
- `discounts_itself`: the card's own spell or ability.
- `taxes_opponents`: a raise or a floor on theirs or every player's.
- `pays_instead`: convoke, delve, improvise.

**The census** (whole bulk and the played pool of 11,868; `census/`):
- **Links:** 962 links on 938 cards (899 legal, 496 played). By verb: `ModifyCost`
  571, convoke 106, an ability's own 87, affinity 80, `ReduceAbilityCost` 41, delve
  30, improvise 24, and 23 others. By what: itself 509, spells 323, its ability 87,
  abilities 23, named abilities and actions 20. By whose: yours 884, each 46, theirs
  27, permitted 5. By direction: reduce 730, pay_instead 160, raise 71, minimum 1. By
  amount kind: fixed 485, counted 317, spent 160.
- **Views:** `reduces_your_costs` 279 cards (174 played), `discounts_itself` 431
  (229), `taxes_opponents` 52 (24), `pays_instead` 159 (62).
- **The played units:** every played card's `ModifyCost` unit is linked: `Reduce` 291
  units on 288 cards, `Raise` 25 units on 25 cards, none listed.
- **The lane keys against the views.** Text samples are in `lane-samples.txt`.
  - `cost_reduction|you|` (326) against `reduces_your_costs` (279): 47 key-no-view,
    0 view-no-key. Of the 47:
    - 10 are linked and out by their facts: a Saga's or a battle's one-turn change
      is no repeatable effect (Armor Wars, Ballad of the Black Flag, The Eleventh
      Hour, The Legend of Arena, Invasion of the Giants); a casting permission's
      spells are the permitted player's (Urianger Augurelt); a discount handed to
      other cards (Richlau, Headmaster; Scalar Scholar).
    - 37 have no link: phase leaves the clause `Unimplemented` or drops it. Examples:
      Kaza, Roil Chaser; Maelstrom Muse; Draconic Debut; Xho Cai; Tezzeret, Betrayer
      of Flesh; Will Kenrith; Cunning Nightbonder; and Thryx, whose
      `CantBeCountered` alone is typed. Catalyst Stone and Warbringer have no tree at
      all.
  - `stax_taxes|opponents|` (305) against `taxes_opponents` (52): the key is stax
    (can't-cast, can't-gain-life, enters-tapped …), 258 key-no-view by that. 5
    view-no-key: Trinisphere, Suppression Field, Terror of the Peaks, Oppressive Rays,
    Skyseer's Chariot.
  - `affinity_type|you|` (87) against the affinity links (80): 7 key-no-view, cards
    that grant affinity to spells (`CastWithKeyword`, unread).
  - `convoke_makers|you|` (118) against `pays_instead` (159): 12 key-no-view (a
    convoke grant or a convoke payoff), 53 view-no-key (delve and improvise).
- **Parse gaps** (the backlog):
  - the 37 no-link cards above;
  - 68 `spells` links naming no narrowing (`gap-texts.txt`), where phase drops the
    spell filter: "from anywhere other than your hand" (Bilbo, Thief in the Night;
    Savvy Trader), "with the chosen name" (Anointed Peacekeeper, Curse of Silence),
    "you don't own" (Gonti, Canny Acquisitor), "face-down" (Goblin Maskmaker), "the
    next planeswalker spell" (Sparks Ablaze), and Accursed Witch's back face's
    "that target enchanted player".
  - The rest of the 68 are true unnarrowed changes (God-Pharaoh's Statue, Helm of
    Awakening), or narrowed by a condition the link carries ("the second spell you
    cast each turn").

**The proof:**
- 16 tests on real cards, covering:
  - the two roster gates;
  - a Medallion, a typed reducer and a symmetric reducer;
  - a for-each self-discount priced by `commander_cost`'s read;
  - affinity, convoke and delve;
  - a tax, a one-shot next-spell reduction, and an ability-cost reducer with its
    floor;
  - a named ability with its activator, and an ability's own discount;
  - a granted discount, the zone cast from, and Omniscience (no link).
- 19 scripted mutations, each failing its test (`cost-links/mutate.py`,
  `mutations.txt`).
- `test_links_terms`' reader gate names the module.
- The quick comparison against main's baseline `e4c19091…` moved nothing the tuner
  reads (`quick-verdict.txt`).

**What stays known wrong:**
- The parse gaps above.
- `counts` is this family's own token: the mana links' `_counts` takes a `Ref`, and
  the coordinator kept `mana.py` untouched. Unifying them is for the number slice.
- A granted "This spell costs less" is read `whose` yours, `lasts` `granted`, without
  the cards' own narrowing (Scalar Scholar's "{X} in its mana cost").
- Defiler-style links read `amount` 0 with the coloured shard.
- `ReduceActionCost` reads plot and unlock door as actions with no narrowing.

**Odd offers (both readings; nothing decided).**
1. *A symmetric reduction (Helm of Awakening, Heartstone) in `reduces_your_costs`*:
   - (a) as built: in, since it lowers yours;
   - (b) out, since it lowers every opponent's equally.
2. *A one-turn change from a Saga chapter or a battle*:
   - (a) as built: not `reduces_your_costs` (no repeatable effect);
   - (b) in, as a reduction while it lasts.
3. *Convoke, delve and improvise as this family*:
   - (a) as built: links with `direction` `pay_instead` and what they spend;
   - (b) a family of their own. By CR 601.2f they are no reduction: they pay part
     of the total cost another way.
4. *Emerge*:
   - (a) as built: left with `card_alt_costs`, an alternative cost;
   - (b) a reduction link: its total is reduced by the sacrificed creature's mana
     value (CR 702.119a).
5. *A tax on every player (Thalia, Guardian of Thraben; Trinisphere) in
   `taxes_opponents`*:
   - (a) as built: in;
   - (b) only `theirs`, with a symmetric tax its own view.
6. *A raise on your own spells (the Leeches)*:
   - (a) as built: no view;
   - (b) a `taxes_you` view, a drawback.

**What the number will need** (do NOT build or measure):
- A reduction of your own spells is mana: the amount times how many matching spells
  you cast while the card is out. The board's measured cast rates by group
  (`DrawLink.spells`, broad / narrow, `reads.cast_trigger_breadth`) fit a broad
  reducer ("spells you cast") and a type-narrowed one only where a group matches.
  Colour, subtype, mana value and zone narrowings have no measured cast share. The
  amount is capped by the matching spells' generic mana (CR 118.7a).
- An ability-cost reducer needs the use rate of the abilities it touches
  (`Board.use_rate` by cost), which today is per card, not per group.
- A self-discount changes WHEN the card arrives, not mana made. That is
  `impact.Arrival` and `cast_turn`'s reading, extended to every counted kind.
- A tax is the opponents' mana: what they lose is the tax times their matching casts.
  No board measures an opponent's casts by group, so it would be carried from yours,
  and marked carried.
- Convoke, delve and improvise spend creatures, cards and artifacts the board
  measures as supplies (`Board.supply`); their worth is the mana they stand for.

## The review, the merge gate and the merge (the coordinator, 2026-12-16)

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-cost-links.md`) read about
sixty cards, roughly 600 facts, over every class: MERGE AFTER TEXT FIXES. The rules' quotations
and descriptions match; no alternative-cost card is linked; the shared change is a rename
(`commander_cost.discount_from_node`). "Unpriced" above means only that `commander_cost` does
not price the card's own discount: the link still carries its own amount.

Added to what stays known wrong, TO BE FIXED BEFORE A NUMBER READS THE LINKS (the next slice):
- Offering (CR 702.48a) reduces a total cost by a sacrificed permanent's mana value, as emerge
  (702.119a) does: it is a reduction, not an alternative cost, and has no link (Patron of the
  Kitsune); strive has none (Ajani's Presence); neither is in the keyword roster, which is no
  gate: a new cost keyword would pass silently.
- Power Artifact's "enchanted artifact" reads as every artifact.
- `Other` and `Unknown` (phase's catch-all static modes) are classed "no cost change"; they
  are unread.
- Elite Spellbinder's `permitted` raise, Ghostly Prison and Smothering Tithe sit in no tax view.

The coordinator's readings of the six odd offers (G184, the reviewer's recommendations): a
symmetric reducer keeps its link and gains a `symmetric` fact, out of `reduces_your_costs` as a
player reads it (Helm of Awakening, Arcane Melee); a one-turn change stays a link, its `lasts`
read by the number; the pay-instead keywords stay in this family with their own `direction`
(CR 601.2f keeps them out of "reductions"); emerge and offering are reductions with what they
sacrifice; a symmetric tax stays in `taxes_opponents` (the number reads `whose`); a tax on your
own spells gets a `taxes_you` view, a drawback, and a `permitted` raise joins `taxes_opponents`
where the permitted player is an opponent. The view and roster changes are code: next slice.

"What the number will need" gains: an ability reducer needs which abilities the DECK has (a deck
fact) beside the use rate; a floor (Training Grounds) or a minimum (Trinisphere) needs the cost
spread of the spells or abilities it touches; a self-discount's counted amount needs the board
count on its cast turn.

The review's two mutations each failed a named test. The merge gate on `2d5b2732`: the whole
pool compared with main's baseline: no number, link fact, link value, lane or need page moved
on any of 35,447 cards (no scoring run); the source stamp equal; CI's checks passed.
