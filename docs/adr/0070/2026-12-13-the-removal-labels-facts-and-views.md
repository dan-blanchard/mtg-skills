## Amendment, 2026-12-13: the removal labels: two facts and a view per key

The removal lanes become named views over the leave links, as the edict lane did
(2026-12-11). This slice is the design's steps 1 and 2
(`~/mtg/tuner-work/cause-graph/drafts/design-removal-label.md`, census
`impact/removal-label/`): two new link facts and one view per key the label will
replace. It changes no lane, no reader and no number; nothing reads the facts or the
views yet. Outputs: `~/mtg/tuner-work/cause-graph/impact/removal-facts/` (the
whole-bulk pass `views.py` → `views-<sha>.jsonl.gz`, the census `census.py` →
`census-<sha>.txt`, one kit dump per proven commit and its verdict against main
27d08fc9's baseline `kit/baselines/d246282c…`). Card texts are `kit/card.sh`; rule texts
`rules-lookup` on the 2026-06-19 rules file.

### The decisions it builds on (quoted from the rulings digest)

- The owner's, 2026-12-12, "THE REMOVAL FAMILY'S BOUNDARIES": "(1) UNTARGETED,
  COMBAT-TIED, DELAYED AND GRANTED KILLS ARE IN THE `removal` KEY AND SERVED in its avenue
  (...) they stay OUT of the crimes page (an untargeted kill commits no crime, CR 700.13)
  through a new `targeted` fact." "(2) DAMAGE THAT CAN ONLY REMOVE A PLANESWALKER IS OUT
  OF THE `removal` KEY AND ITS AVENUE (...) it stays in the wider label and in no row."
- The coordinator's G118: "a planeswalker's ultimate is in the label and OUT of the key and
  serves, by an `ultimate` fact, as the owner ruled for mass land denial on 2026-11-30
  (`crosswalk.is_ultimate`). Q6: `bounce_tempo` keeps its mass bounces until the
  board-wipe census."

### The fact `DeathLink.targeted` (9c29f811; fixes 71f31d79, 1e77da87, 519ac33c)

Whether the permanent that leaves is a target the link's controller chose. CR 115.1:
targets "are declared as part of the process of putting the spell or ability on the
stack"; 115.10a: "Unless that object or player is identified by the word 'target' in the
text of that spell or ability, or the rule for that keyword ability, it's not a target";
115.1b: "An Aura permanent doesn't target anything". One shared read,
`reads.effect_targets_object`, over `reads.effect_targets` (unchanged, read by other
families): the instruction's `target` field holds a target as a description of its own (a
filter, "any target") and the caller's resolved object is one too; or an "it" back to a
target (a mass verb over the targets chosen before it: Comet Storm); or the objects an
earlier clause targeted (`TrackedSet` through `reads.acts_on_earlier_result`: Twinstrike's
"Destroy those creatures instead"). Never the card itself, the object a trigger watched or
its event happened to (`TriggeringSource`, `EventTarget`: Aether Flash, Ohran Viper — which
`effect_targets` alone reads as targets), the player or planeswalker a creature attacks
(Hellrider), each object of a population the ability repeats over (Cleansing), an
overloaded spell's "each" (CR 702.96a: Cyclonic Rift), or the object an Aura or Equipment is
on (the link's own `on_host`: Kudzu). A recovered clause reads the recovery stage's
`TARGET_OBJECT` mark, never on a mass object (Bonfire of the Damned's creatures).

It is not `targets`, a count the number reads (`effect_target_count`), 1 wherever the
wrapper states none, target or not: Alaborn Zealot's and Ohran Viper's untargeted kills read
`targets` 1. On the whole bulk (519ac33c): 7,147 of 13,666 leave links on 4,837 cards are
targeted; of the 3,203 cards in the `removal` view 146 (140 legal) have no targeted kill.

Known misreads, left (the link itself is the misread, a links-gap question): 13 legal cards
read targeted where their text names no target (phase types the object as a target:
Suffocation, No Quarter, Mannichi, the Fevered Dream); about a dozen read untargeted
where the permanent was targeted (an "it" in a recovered "instead": Bring Low, Dragon's
Fire; "the other" of two targets: Retribution; a fight after two targets: Longstalk
Brawl; Master of the Wild Hunt's shared recipient).

### The fact `DeathLink.ultimate` (f4a99933)

Whether a planeswalker's ultimate makes the link, by the existing `reads.is_ultimate` (a
loyalty ability whose cost takes more loyalty than the card enters with, CR 306.5b, 606.4),
filled once per unit where `death_links` stamps each link's ability key, so a delayed or
reflexive link the ability sets up carries it. 37 links on 29 cards. Of the design's six,
all are ultimates by this read: Liliana, the Necromancer (loyalty 4, [−7]); Sorin, Lord of
Innistrad (3, [−6]); Lord Windgrace (5, [−11]); Sorin the Mirthless (4, "[−7]: Sorin deals
13 damage to any target"); The Royal Scions (5, "[−8]: Draw four cards. When you do, The
Royal Scions deals damage to any target", the reflexive damage in the same unit).
Aetherflux Reservoir's "Pay 50 life" is no ultimate: the lane drops it by `out_of_reach`'s
other half (a cost of more life than a player starts with), which G118 does not name.

### The views (270e9b1e; simplify 519ac33c)

At the end of `labels.py`, each `removes(link)` and one condition, with per-tree and
per-card forms (`key_view_links`, `card_key_view_links`, indexed by `KEY_VIEWS`):

| key | view | condition beyond `removes` |
|---|---|---|
| `removal` | `removes_one` | reach one; not lands alone; destroy, damage to a creature or a battle, a tuck, or a toughness change an effect hands out (phase's `GenericEffect`: Nameless Inversion); not `ultimate`; no `loyalty` link (decision 2: damage that can also remove a creature has a `damage` link of its own) |
| `exile_removal` | `exiles_one` | a move to exile, reach one, not lands alone |
| `exile_until_leaves` | `exiles_until_it_leaves` | to exile, `back == until_leaves`, any reach |
| `bounce_tempo` | `bounces` | a move to hand, any reach (G118, Q6) |
| `fight_makers` | `fights` | the fight route |
| `land_destruction` destroy / exile / bounce / tuck | `land_removal_kind` | `Land` among the types; destroy (also a destroy exiled instead), to exile, to hand, to a library |
| `removal` preset's `toughness_debuff` | `shrinks` | the shrink route but the handed-out toughness change |

One link is in at most one of `removes_one`, `exiles_one`, `bounces`, `fights` and
`shrinks`; an O-Ring exile of one permanent is also `exiles_until_it_leaves`; any that names
a land is also land destruction.

### The census (`census-519ac33c.txt`; all / legal anywhere / Commander)

| key | both | key only | view only | the design's expectation (legal) |
|---|---|---|---|---|
| `removal` | 3,034 / 2,906 / 2,859 | 239 / 213 / 211 | 169 / 159 / 158 | 3,039 / 80 / 172, less decision (2) and the ultimates |
| `exile_removal` | 454 / 437 / 426 | 8 / 7 / 7 | 27 / 23 / 23 | 437 / 7 / 23 |
| `exile_until_leaves` | 117 / 113 / 110 | 23 / 22 / 22 | 5 / 5 / 5 | 113 / 22 / 5 |
| `bounce_tempo` | 420 / 413 / 405 | 34 / 28 / 27 | 4 / 2 / 2 | 413 / 28 / 2 |
| `fight_makers` | 142 / 134 / 129 | 16 / 15 / 15 | 0 | 134 / 15 / 0 |
| `land_destruction` (d/e/b/t) | 221 / 215 / 214 | 1 / 1 / 1 | 11 / 11 / 11 | 215 / 1 / 11 |
| `toughness_debuff` | 589 / 576 / 566 | 37 / 29 / 27 | 29 / 28 / 27 | 576 / 29 / 28 |

Every one-sided card is in a class the design named. On `removal` the key-only side is the
design's 101 (80 legal) plus 138 (133 legal) today's key holds by damage that can only
remove a planeswalker (decision 2: 130 whose only removal link is that damage, Aether
Charge, Lava Axe, Boros Charm; 8 whose other links are another key's, Consuming Sinkhole's
exile, Witch Hunter's bounce, Breya, Etherium Shaper's -4/-4); the view-only side is the
design's 182 (172 legal) less Hellrider's eight and the five ultimates. Per land subject:
destroy 191 / 1 (Raiding Party) / 10; exile 17 / 0 / 1 (Decree of Annihilation); bounce 8 /
0 / 0; tuck 5 / 0 / 1 (Lluwen, Imperfect Naturalist, a misread milled card). The key-only
(b) cards are the link-gap slice's (design section 6, step 0): the parked damage and destroy
clauses and ledger rows, the "Choose any target" four, the side misreads, Multiply by
Zero, the parked exiles (Krond the Dawn-Clad, Stalking Leonin, Dispatch), the parked bounces
(Aether Membrane, Cowardice), the fights read as yours or parked (Aggressive Biomancy,
Gimli, Mournful Avenger), flanking and the parked shrinks (Agility), Raiding Party.

### What the key slices will change

Each key's lane becomes a thin emitter over its view, one key a slice in the design's
order (`exile_until_leaves`, `exile_removal`, `fight_makers`, the land subjects,
`bounce_tempo`, `removal`, the preset's `toughness_debuff`); each slice's lanes diff should
equal this census's one-sided cards less what the link-gap slice has closed. The crimes
serve moves onto `targeted` in the readers' slice.

### Proof

Part 1 (`9c29f811/`, `verdict-9c29f811-vs-main.txt`, dumped without the need pages):
numbers none on every card and board, lanes 0, the table scan 31 rows ok; the link facts
differ on 9,850 cards and on 0 with `targeted` dropped (`facts_but.py`, `facts-but.txt`).
The last code commit (`519ac33c/`, full dump, `verdict-519ac33c-vs-main.txt`): numbers
none, lanes 0, need pages 503 (Commander) and 342 (Historic Brawl) with none changed, the
table scan 31 rows ok, "VERDICT: nothing the tuner reads moved (no scoring run needed)"; the
link facts differ on 0 cards with `targeted` and `ultimate` dropped, and against part 1 on
0 with both dropped (the fixes after part 1 move only `targeted`; part 2 only `ultimate`).
CI's checks the way CI sees the machine (`ci-519ac33c.txt`): ruff, format and `ty` clean;
mtg-utils 15,045 passed, 961 skipped, every skill's suite passed. The standing checks
(`standing-checks-519ac33c.txt`, moved into the slice's folder): PASS (a/b 40 PASS, c
PASS).

### What the review left (2026-12-13)

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-removal-facts.md`)
recomputed every view from the dumped facts with its own code (equal to the builder's
per-card views on all 35,447 cards, and to the census on every key and all three counts),
found nothing but the two new fields differing from main, read a seeded sample of sixty
`targeted` links (59 right) and all 345 planeswalkers for `ultimate`, and had each of two
mutations fail named tests. CORRECTIONS to the text above (nothing reads these facts or
views yet, so no number or lane is concerned):

- THE `removal` VIEW's condition is "not the `loyalty` ROUTE" (the owner's decision (2)), not
  "no `loyalty` link": damage that can also remove a creature or a battle has a `damage`
  or `defense` link of its own, so Lightning Bolt stays in.
- `_hands_out_toughness`'s docstring (and this table) quote Bedeck's text as Nameless
  Inversion's. Nameless Inversion reads "Target creature gets +3/-3 and loses all creature
  types until end of turn" (phase's `GenericEffect`); phase types Bedeck's plain +3/-3 as a
  `Pump`, so Bedeck and Disfigure are `shrinks`. The line between the two views is
  phase's node, not the rules; it keeps today's lane. The docstring is corrected in the
  next slice that touches `labels.py`.
- ULTIMATES: the design named five, not six, and all five are ultimates by the read, whose
  definition is "costs more loyalty than the card's PRINTED loyalty". Dakkon, Shadow
  Slayer (printed loyalty 0; he enters with counters equal to your lands) has his [-3]
  "Exile target creature" marked an ultimate: a misread; no view drops it, since
  `exiles_one` does not read `ultimate`.
- KNOWN MISREADS OF `targeted` (the backlog has the lists): 13 legal cards read targeted on
  a removal link (8 more on links that take only your own permanents); a creature that a
  TARGET OPPONENT CHOOSES read as targeted (Imperial Edict, Wei Assassins; CR 115.10a by
  the reviewer's lookup); at least 15 legal cards read untargeted where the permanent is
  targeted (each source dealing damage to a target: Bartz and Boko, Signature Slam; an
  "it" after a heading target: Six-Sided Die, Inquisitor's Snare; recovered clauses with
  no target mark: Dead Ringers, Friendly Fire, Impact Resonance, Arcum's Whistle; "those
  creatures" after two targets: Malamet Battle Glyph, Longstalk Brawl; Alpha Brawl). On
  about a dozen of these the link is right and only `targeted` is wrong (the text above
  said "all on links that are themselves misread").

FOR THE KEY SLICES AND THE OWNER (each to be settled before the slice that reads it):

1. THE LAND VIEW ADMITS AN ULTIMATE: `land_removal_kind` has no `not link.ultimate`, so Ajani
   Vengeant ([-7]: destroy all lands target player controls) would enter the land key by
   his ultimate alone; today's key does not hold him. One line, in the land subjects'
   slice. The exile view also keeps two ultimates today's key already holds (Gideon
   Blackblade, Will): a ruling before they are dropped.
2. THE 133: by the owner's decision (2), 133 legal cards that today's `removal` key holds
   only by damage that can go to a planeswalker leave the key when it switches (Lava Axe,
   Boros Charm, Aether Charge): 125 with no other removal key, 8 keeping another; by
   delivery 40 spells, 44 activated, 44 triggered, 5 granted. All of them commit a crime
   when aimed at an opponent, so leaving the key also takes them off today's crimes page.
   He was shown 8 label-only cards and 111 on the 60-card role: to be told before the
   `removal` key's slice.
3. BATTLE-ONLY DAMAGE (the coordinator's G119 (3): it stays in the key): four legal cards
   (Ayara, Widow of the Realm; Invasion of Regatha; Onakke Javelineer; Rampaging Raptor). The "111" the owner was
   shown counted battle-only damage as leaving too: to be told with the 133.
4. THE CRIMES SERVE NEEDS A SECOND FACT: a targeted PLAYER (Diabolic Edict; Lava Axe) and an
   Aura spell's target (CR 115.1b) are invisible to `targeted`, which is about the
   permanent that leaves.
5. BERSERK AND THE DELAYED KILLS OF A TARGETED CREATURE (18 cards; G119 (1)): `targeted` by
   the rules (casting Berserk at an opponent's creature is a crime), where the owner's
   sentence of 2026-12-12 named Berserk among the kills that stay off the crimes page: to
   be told in the crimes slice.
