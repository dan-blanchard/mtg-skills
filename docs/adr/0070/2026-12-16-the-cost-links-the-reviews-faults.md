## Amendment, 2026-12-16: the cost links: the review's faults fixed at their cause

The cost-change family's links ("the cost-change family's links") were merged with a
list of faults to fix before any number reads them. The independent review is
`drafts/review-cost-links.md`; the coordinator's readings G184 of its six odd offers
are in the first amendment's last section. This slice fixes that list at its cause.
The links are still read by nothing. The quick comparison against main's baseline
`1387e990…` shows nothing the tuner reads moved.

**The rules** (`rules-lookup`):
- CR 702.48a, offering: "As an additional cost to cast this spell, you may sacrifice a
  [quality] permanent. If you chose to pay the additional cost, this spell's total cost
  is reduced by the sacrificed permanent's mana cost".
- CR 702.119a, emerge: "its total cost is reduced by an amount of generic mana equal to
  the sacrificed creature's mana value".
- Strive is an ability word (CR 207.2c lists it: no rules meaning of its own). Its text
  "This spell costs [cost] more to cast for each target beyond the first" is a cost
  increase under CR 601.2f.
- CR 508.1h: the costs to attack are determined as attackers are declared ("the
  active player determines the total cost to attack"). They are no cost of a spell or
  ability.
- CR 118.12: "[A player] may [do something]. If [that player] [does, doesn't …],
  [effect]": the action is a cost paid as the ability resolves.

**The fixes, each at its cause** (commits on `overhaul/cost-link-fixes`):
1. *Offering and emerge are reductions* (G184 on odd offer 4: `14cda414`). Each has a
   link: `what` itself, `direction` reduce, `amount_kind` `sacrificed`, `counts`
   `SacrificedManaValue`, `optional`, and `spends` `sacrifice:<quality>` (Patron of the
   Kitsune `sacrifice:Fox`, Elder Deep-Fiend `sacrifice:Creature`). Emerge is narrowed
   `AlternativeCost:Emerge`, since it reduces its alternative cost. Strive is a link
   read off the phase record's `strive_cost`: itself, raise, counted
   `TargetsBeyondFirst` (Ajani's Presence {2}{W}). Six offerings, 15 emerges and 22
   strive cards (Fireball and Twinflame among them) gain a link.
2. *The keyword roster is a gate* (`14cda414`). Every keyword in phase's schema and
   card data is classified:
   - `KEYWORD_READS`: 7 (affinity, undaunted, offering, emerge, convoke, delve,
     improvise).
   - `UNREAD_COST_KEYWORDS`: the alternative costs (CR 118.9: bestow, dash, evoke,
     flashback, spectacle, surge, prowl …), the additional costs (CR 118.8: kicker,
     buyback, escalate, bargain, casualty …), assist, fuse and waterbend, each with
     why.
   - `NO_COST_KEYWORDS`: 140.

   A test fails on any keyword of the schema, or of a snapshot card's phase record,
   that is left unclassified. The affinity link now reads a subtype filter's word
   (Allies at Last `ObjectCount:You:Ally`; 32 affinity `counts` gain their subtype).
3. *An Aura's or Equipment's change is the attached object's alone* (`147f2f7e`). A
   `ReduceAbilityCost` whose filter names the attached object
   (`reads.names_attached_object`) is that one permanent's: `whose` by the shared host
   read `deaths.host_side`, else `attached`, narrowed `Attached`. This fixes Power
   Artifact and Oppressive Rays.
4. *Phase's catch-alls are unread* (`3a75a635`). The static modes `Other` and
   `Unknown` move to `UNREAD_COST_STATIC_MODES` ("a cost change can hide there").
   Census: 38 cards have a static `Other` and 1 has `Unknown` (Combadge); none of their
   descriptions names a cost.
5. *The views by G184* (`bb6a478a`, `57b45218`):
   - `CostLink.symmetric` is a change to every player's alike. Such a reducer leaves
     `reduces_your_costs` for `reduces_everyones_costs` (Helm of Awakening, Arcane
     Melee, Heartstone).
   - A symmetric tax stays in `taxes_opponents`.
   - `taxes_you` is a raise on your own other spells or abilities (the Leeches,
     Derelor, Geist-Fueled Scarecrow).
   - `CostLink.permitted_side` reads a casting permission's player off the ability: the
     owner of cards it took from an opponent (a player target an opponent's, or an
     opponent scope). A permitted raise joins `taxes_opponents` where that player is an
     opponent (Elite Spellbinder, Lightstall Inquisitor, Zero, Incorporeal Sensate,
     Invasion of Gobakhan).
   - Two cards stay out of every view, pinned with no link by a test:
     - Ghostly Prison is a cost to attack (CR 508.1h), no cost of a spell or ability.
     - Smothering Tithe's "that player may pay {2}. If the player doesn't" is a
       punisher whose payment is a cost paid as its trigger resolves (CR 118.12). It
       changes no spell's cost.
6. *"Unpriced"* (`46141ce1`). `self_read`'s docstring now says what it means:
   `commander_cost` does not price this discount. The link still carries its own
   `amount`, `counts` and `condition`.

**The census, before (main 33fbdbc9) and after** (`cost-link-fixes/cmp.txt`,
`census-before/`, `census-after/`):
- **Links:** 962 before, 1,005 after. 43 are added (offering 6, emerge 15, strive 22)
  and none is gone.
- **Facts changed on 34 cards:** 32 affinity `counts` gain their subtype or an Equipment
  word, and Power Artifact and Oppressive Rays turn `attached`. `symmetric` holds on
  41 cards.
- **Every played `ModifyCost` unit is still linked:** `Reduce` 291 units on 288 cards,
  `Raise` 25 on 25.

| view | before | after |
|---|---|---|
| `reduces_your_costs` | 279 (174 played) | 265 (171) |
| `reduces_everyones_costs` | — | 14 (3) |
| `discounts_itself` | 431 (229) | 452 (234) |
| `taxes_opponents` | 52 (24) | 55 (28) |
| `taxes_you` | — | 8 (0) |
| `pays_instead` | 159 (62) | 159 (62) |

The movers, read from text:
- `reduces_everyones_costs` takes the 14 symmetric reducers out of
  `reduces_your_costs`: Arcane Melee, Esper, Feeding Grounds, Heartstone, Helm of
  Awakening, Spellwild Ouphe, Turri Island, Urza's Filter, Urza's Incubator, three
  Un-cards, The Dining Car, and Captain Eberhart. Eberhart is wrong: its "you drew" is
  a filter phase drops (listed).
- `discounts_itself` gains the offerings and emerges.
- `taxes_opponents` gains the four permitted raises. Trinisphere, Thalia and the
  symmetric taxes stay.
- `taxes_you`: Alabaster, Andradite, Jade, Ruby and Sapphire Leech; Derelor;
  Geist-Fueled Scarecrow; and Teferi's Contingency. Teferi's Contingency is wrong: its
  granted raise is on the countered spell's controller's cards, read as yours (listed).

**The proof.**
- 27 tests in `test_links_cost_changes.py`, one or more for each fault. 14 scripted
  mutations, each failing its test (`cost-link-fixes/mutate.py`, `mutations.txt`).
- Lint, format, ty, the guard and the duplicate-bindings test; both whole suites; the
  quick comparison (`quick-verdict.txt`) and the standing checks
  (`standing-checks.txt`).

**What stays known wrong** (the backlog):
- The parse gaps the first amendment lists.
- Captain Eberhart read as symmetric.
- A granted "This spell costs …" read as yours, whoever owns the cards (Teferi's
  Contingency).
- Two affinity filters read phase's own words (`Historic permanent`; Sojourner's
  Enforcermite's `Affinity`).
- `counts` is still the family's own token.

## The verification, the merge gate and the merge (the coordinator, 2026-12-16)

The reviewer of the links slice, not the fixer, verified this one
(`~/mtg/tuner-work/cause-graph/drafts/review-cost-links.md`, "Fix slice verification"): MERGE
AFTER TEXT FIXES. Offering, emerge and strive right on the ten cards read (the rule quotations
match; strive is listed in CR 207.2c); the keyword roster a real gate (a mutation leaving one
keyword unclassified fails `test_every_keyword_is_classified`); Power Artifact and Oppressive
Rays right; the views right, Ghostly Prison (a cost to attack, CR 508.1h) and Smothering Tithe
(a punisher, CR 118.12) rightly out. The commit ids above are the rebased ones.

Added to what stays known wrong (and to the backlog):
- Offering's `counts` is `SacrificedManaValue`; CR 702.48a reduces by the sacrificed permanent's
  mana COST, colour included.
- Strong Back's "target enchanted creature" reductions still read as covering every equip
  ability.
- A link whose `whose` is `attached` (Oppressive Rays) sits in no view.
- A test gap: nothing pins emerge's `AlternativeCost:Emerge` narrowing (the reviewer's mutation
  M3 survived).

The merge gate on `af007322` (this slice rebased onto main `b1e81d10`): the whole pool compared
with main's baseline: no number, link fact, link value, lane or need page moved on any of 35,447
cards (no scoring run); the source stamp equal; CI's checks passed.
