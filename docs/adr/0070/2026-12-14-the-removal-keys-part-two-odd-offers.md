## Amendment, 2026-12-14: the removal keys' part two: its odd offers fixed at their cause

The review of the removal keys' part two (`~/mtg/tuner-work/cause-graph/drafts/review-removal-keys-2.md`,
findings M1, M2, M3 and L3) found five cards the keys offered wrongly; the owner ruled on
each (2026-12-14, "THE REMOVAL KEYS, PART TWO: FOUR DECISIONS" in the rulings digest). This
slice builds those rulings, each at its cause, one commit each: two reads of the leave links
(`deaths.py`) and three `misparsed_shapes` rows. Outputs:
`~/mtg/tuner-work/cause-graph/impact/removal-keys-2-fixes/` (card texts `cards.txt`,
`cards-owned.txt`; rule texts `rules.txt`, `rules-lookup` on the 2026-06-19 rules file; the
raw phase records `recs.txt`, `recs-forms.txt`; the row censuses `paroxysm-census.txt`,
`lluwen-census.txt`, `owned-text-census.txt`, `owned-census.txt`; a quick dump per fix,
`i1-quick/` to `i4-quick/`; the review's shape scan re-run, `scan-misreads-bfbd5179.txt`; CI `ci-bfbd5179.txt` and the standing checks `standing-checks-bfbd5179.txt` (PASS); hand pieces `hand-*.txt` by `hand.py`; the full dump of the last
code commit `bfbd5179/` and `verdict-bfbd5179.txt` against main's baseline
`kit/baselines/ca88c48a…`, main 985080ad).

### The rulings it builds (quoted from the rulings digest)

- (2) HIBERNATION SLIVER: "Out (Recommended)": "a return only the permanent's own controller
  can choose is NOT removal (...) (the rule: a granted activated ability whose effect is its
  holder itself is the holder's controller's own; the one card of the shape in the bounce
  view)".
- (3) "YOU OWN": "Yours, everywhere (Recommended)": "a permanent 'you own' is read as your
  own (a rescue, not tempo removal), though by the rules another player may control it (CR
  110.2 ...): `deaths._owned_by_you` looks through an `Or` / `And` of owned filters, so Get
  Out leaves `bounce_tempo` and the `bounce` preset (it keeps `counter_control`)".
- (1) "Merge now, fix next (Recommended)": "Paroxysm and Lluwen, Imperfect Naturalist, on
  the 'Land destruction' page by link misreads, are fixed at their cause in the next slice
  (Lluwen's fix is scored: the same misread already puts it in the removal row on main,
  0.841 on Commander)".

### Fix 1: a granted activated ability on its holder is its controller's own (c3ece29d)

Hibernation Sliver: 'All Slivers have "Pay 2 life: Return this permanent to its owner's
hand."' CR 602.2: "Only an object's controller (or its owner, if it doesn't have a
controller) can activate its activated ability unless the object specifically says
otherwise." The rule is built where the repo reads a handed-out ability's "this" as its
holder (`deaths._link`'s `holder`, the `held` branch): an EFFECT of a `granted:activated`
ability on its holder itself is read `whose` `yours`, the card's controller's own act on
their own permanent, as a cost the holder's controller pays already is (Fallen Ideal; the
granted cost keeps its reading). It is the link's side fact, corrected at its cause: no new
fact, no view special case; every view and number follows. A granted EFFECT on another
object (Inevitable End's sacrifice, `_held_by`) and a granted trigger are untouched.

On the whole bulk (`i1-quick/`): link facts move on three cards, each a held effect's
`whose` `either` to `yours`, and nothing else:

| card | text | what moves |
|---|---|---|
| Hibernation Sliver | the return above | out of `bounce_tempo`, the `bounce` and `removal` presets and the 60-card interaction role; theirs 0.0617 / 0.0543 / 0.1834 -> 0 (limited / Brawl / Commander); yours unchanged (0.0868 / 0.0827 / 0.1172); no row held it |
| Predatory Urge | 'Enchanted creature has "{T}: This creature deals damage equal to its power to target creature. That creature deals damage equal to its power to this creature."' (ruling: "The controller of the enchanted creature may activate the ability, not the controller of Predatory Urge") | the damage back to the holder; theirs 0.9334 / 1.0327 / 1.1419 -> 0.4667 / 0.5163 / 0.5710, the bite alone (uses 0.5101 / 0.5643 / 0.6240 x the kill level 0.915); still in the removal row; yours unchanged |
| Psionic Sliver | 'All Sliver creatures have "{T}: This creature deals 2 damage to any target and 3 damage to itself."' | the self-damage link only (out of the `removal` view); the "any target" damage stays `either`; no number moves |

Of the 69 cards the review counted with a granted activated removal link, no other moves.

### Fix 2: "you own" is yours, everywhere (f5982177)

`deaths._owned_by_you` reads through phase's combinators: an `Or` names only permanents you
own where every arm does, an `And` where any arm does and no arm names another player's.
Get Out ("Return one or two target creatures and/or enchantments you own to your hand", an
`Or` of two owned filters) is the one card that moves on the bulk (`i2-quick/`): its return
`either` -> `yours`, out of `bounce_tempo` and the `bounce` preset, keeping
`counter_control` and, by it, the `removal` preset and the 60-card interaction role; theirs
1.1647 / 1.1430 / 1.4830 -> 0 and out of the removal row on all three boards, its removal
events 1.0 (its counterspell, `roles.removals_a_game`); yours 1.3333 / 1.2667 / 1.4550 ->
1.3218 / 1.2820 / 1.4587 (it now arrives as an instant of mana value 2, 0.7823 / 0.8131 /
0.8672 of seen copies cast, no longer a creature removal spell, 0.7891 / 0.8034 / 0.8650;
per use unchanged). No `And` of an owned filter on the bulk makes a leave link that moves
(`owned-census.txt`: the `And`s are of a back-reference or `ExiledBySource` and a card you
own, returns from a graveyard or exile). The "you own" texts the review listed all read
yours, as on main, and are pinned: Saving Grasp, Leave // Chance, The Eagles Are Coming!,
Telim'Tor's Edict, Tel-Jilad Stylus, Reality Scramble, Northampton Farm, Phenomenon
Investigators, Glimpse of Tomorrow, Despotic Scepter. Despotic Scepter ("Destroy target
permanent you own") still holds the hand-written `removal|you|` key: that lane is the
`removal` key's own slice.

### Fix 3: Paroxysm's destroy after a reveal (5abbda16)

"At the beginning of the upkeep of enchanted creature's controller, that player reveals the
top card of their library. If that card is a land card, destroy that creature. Otherwise,
it gets +3/+3 until end of turn." Phase types a `RevealTop`, then a `Destroy` of
`ParentTarget` under a `TargetMatchesFilter` of `Land`, which `deaths._target_check` reads
as the destroyed object's own check: a destroy of the revealed land card. The revealed card
is in a library, no permanent (CR 110.1), and only a permanent is destroyed (CR 701.8a); the
object is the creature the Aura enchants (CR 303.4b). The row (beside the Aura self-pump
row for the same card and cause, sharing its `_noncreature_aura` gate) writes the destroy in
the form phase types for "destroy enchanted creature" (Yoke of the Damned, Parallax
Dementia: `Typed` `Creature`, `EnchantedBy`) and its condition in the form phase types for a
check of the revealed card (Harsh Deceiver's `RevealedHasCardType`). Key: a noncreature,
non-bestow Aura's trigger body destroying or sacrificing `ParentTarget` right after a
reveal, no earlier body naming an object; no description check: of the 50 bodies (48 faces)
with a removal verb on `ParentTarget` right after a reveal, it is the only destroy or
sacrifice (the 49 others a `ChangeZone` of the revealed card); of the 39 bodies of
noncreature Auras' triggers on `ParentTarget` with no earlier object, it is the only one
after a reveal. The row reaches Paroxysm alone: the review's own scan re-run on bfbd5179
(`scan-misreads-bfbd5179.txt`, by `review-removal-keys-2/mine/scan_misreads.py`) holds 169
cards with a reveal before a removal verb on `ParentTarget` where it held 170, Paroxysm
gone from the shape, the other 169 equal line for line, links included (and the full dump
moves no other card's facts or lanes). Canary:
`test_aura_revealed_destroy_canary`.

After the row Paroxysm is an Aura that can destroy the creature it enchants, under a
condition, as Yoke of the Damned can: its link a destroy of a creature, `either` (Enchant
creature), not repeatable (an Aura goes with the creature it takes), conditional with the
word "a condition"; theirs 0 -> 0.5316 / 0.5465 / 0.5619 (uses 0.8300 / 0.8533 / 0.8773, a
2-mana permanent's, x the timed kill level 0.915 x the one condition value 0.70: ONE-VALUE),
yours 0 -> 0.5810 / 0.5973 / 0.6141 (x 0.70); into the removal row and its removal events
on the three boards; lanes: `land_destruction|you|destroy` out, the hand-written
`removal|you|` in (Yoke of the Damned's and Parallax Dementia's key), the `removal` preset
and the 60-card interaction role in, `land-removal` out. Right by the rulings: one take at
the one condition value; the trigger in fact repeats each upkeep until a land is revealed,
so the reading is a floor (one use, by the count-once rule for an Aura on its creature).
Its card-draw and boost links are unchanged (the "Otherwise" pump was already on the
enchanted creature).

### Fix 4: Lluwen, Imperfect Naturalist's put from among the milled cards (40a0f9c5), scored

"When Lluwen enters, mill four cards, then you may put a creature or land card from among
the milled cards on top of your library." Phase types the `PutAtLibraryPosition` of an `Or`
of `Creature` and `Land` with no zone and no controller: a tuck of either player's
permanent. Milling puts cards into that player's graveyard (CR 701.17a): no permanent. The
row writes the form phase types after a mill for "you may put a land card from your
graveyard on top of your library" (Glowspore Shaman; Halo-Charged Skaab's `Or`): each arm
`controller: You`, `InZone` `Graveyard` (wider than the text on your own side only). Phase's
own form for "from among the milled cards" is a `TrackedSetFiltered` of the mill's set
(Dredger's Insight, into a hand); it was tried and not taken: the card-draw read of a
library put (`draws._library_put`) takes its zone off the filter and reads none there, and
the card would lose the `topdeck_stack|you|` and `|graveyard` keys it holds by its put on
main. Key: a `PutAtLibraryPosition` right after a `Mill` of the `Controller`'s library whose
filter names no zone and no controller; no description check: of the eight faces with such
a put after a mill (the review's eight, recounted on bfbd5179: eight, Lluwen's removal
links gone), it is the only one with no zone. Canary:
`test_milled_card_put_canary`.

Moved: its leave link is gone; theirs and its removal events 0.7972 / 0.8266 / 0.8408 -> 0,
out of the removal row on the three boards (the scored move); yours 0.8713 / 0.9034 /
0.9189 -> 0; lanes: `land_destruction|you|tuck` out, `creature_recursion|you|library` in,
by the row's wider form (known wrong: Lluwen picks only among the four cards it milled,
never a creature card already in the graveyard); out of the
`land-removal` and `removal-label` presets. The card-draw links read the put as a
`select` (a filtered card a later draw finds; the read's own rule tag, CR 401.4, is about
arranging two or more cards and is not the reason), Glowspore
Shaman's link exactly: cards gained 0 -> 0.2069 / 0.2146 / 0.2182, equal to Glowspore
Shaman's on every board: right, the same put from the same enters trigger of a 2-mana
creature. As a commander (Commander and Historic Brawl) it gains the graveyard-fill need
"Creature Land cards reaching your graveyard" (by the row's wider form, known wrong: by the text the put picks
only among the cards Lluwen itself milled, so no other card's milling, discard or sacrifice
feeds it): a new need of 2,241 suppliers on Commander and 1,148 on
Historic Brawl, its page in name order (the edict read's `edicts_your_cards` and the
discard, mill and sacrifice lanes); it is Lluwen's alone.

### Fix 5: Become Anonymous's target "you own" (bfbd5179)

"Exile target nontoken creature you own and the top two cards of your library in a
face-down pile, shuffle that pile, then cloak those cards." Phase types the exile's `Typed`
`Creature` with `NonToken` and no `Owned`. The row adds phase's `Owned` of `You`, its form
for "target nontoken creature you own" (Time Machine) and "target creature you own"
(Northampton Farm), after which fix 2's reading makes it yours. Key: a one-object
instruction (no mass verb) on a `Typed` filter with no controller, no zone and no owner,
whose string types sit inside one object phrase the ability's description names as one
"you own", read by a new reader of the shared clause grammar,
`clause_grammar.targets_you_own` (one word set per object phrase: "target", "a", "an",
"another", "all", "each" or "any", the words up to "you own", none of which ends the
phrase). The scan (`owned-text-census.txt`) is that grammar over every body of the bulk:
the bodies it reads as naming an object "you own" whose `Typed` filter holds no owner and
no controller are Become Anonymous (fixed), Scarab of the Unseen's return of the Auras
attached to the owned target and The Eagles Are Coming!'s return of each chosen creature
(mass verbs over a target whose own `TargetOnly` holds the owner: no drop), and five whose
"you own" names another object than the filter (Word of Undoing's "all white Auras you
own", Remove Enchantments, Cloudkill, Mycelic Ballad, Rarity): none held. Canary:
`test_dropped_owned_target_canary`.

Moved: its exile `either` -> `yours`; out of `exile_removal` (and the crimes page, which
reads it) and the removal row on the three boards (theirs and events 0.6610 / 0.6740 /
0.7697 -> 0); yours 0.6985 / 0.6647 / 0.7445 -> 0.6894 / 0.6683 / 0.7448 (an instant of mana
value 4 now, 0.7380 / 0.7667 / 0.8416 of seen copies cast, no longer a creature removal
spell, 0.7478 / 0.7626 / 0.8413; per use unchanged).

### The proof

The full dump of bfbd5179 against main's baseline (`verdict-bfbd5179.txt`): numbers moved on
exactly the six cards above (theirs and removal events: Become Anonymous, Get Out,
Hibernation Sliver, Lluwen, Imperfect Naturalist, Paroxysm, Predatory Urge; yours: Become
Anonymous, Get Out, Lluwen, Paroxysm; cards gained: Lluwen; the removal row on every board:
Paroxysm in, Become Anonymous, Get Out and Lluwen out; no wipe-row answer, no mana, token or
card-basics value); link facts on seven (leave 7, death 3, draw 1, labels 4: the six and
Psionic Sliver's self-damage link), none loose; link values on the same seven; lanes on five
(Become Anonymous, Get Out, Hibernation Sliver, Lluwen, Paroxysm), each named above; the
table scan 31 rows, none not ok. Need pages: Commander 277 changed in order and in values,
Historic Brawl 20, by card (Commander pages): Paroxysm enters 277 (the "creatures that
dies", "the commander dying" and "opponents' creatures dying" pages, at places 3,508 and
deeper (1-based), 0.6141 on your own side); Psionic Sliver's row changes on 213 by one strength part
(its self-damage no longer aimed), its value unchanged, its place moving by one on 39 pages as
other cards move; Predatory Urge's on 64
("opponents' creatures dying": 1.1419 to 0.5710, place 125 to 611 (1-based); elsewhere the last
digit); Hibernation Sliver, Get Out, Become Anonymous and Lluwen on 36 each (the "creatures
that leaves" and commander-leaving pages: Lluwen 1.2416 to 0.3226, its bodies alone, place
1,277 to 3,898, and off two pages; the others by their side numbers above); on Historic
Brawl, Get Out and Lluwen on 20 each. No need page changes in its top 10 or top 25 on
either board (`topn-bfbd5179.txt`); one need on the head only on each board, Lluwen's
graveyard-fill need above. VERDICT: TUNER-READ VALUES MOVED (scoring run needed): Lluwen's
removal-row exit is the scored move the owner named; Get Out, Become Anonymous and Paroxysm
move the removal row as well.

`misparsed_shapes` holds 51 rows (48 before), each but one with its canary.

### The review, the scoring run and the owner's decisions

An independent review (`~/mtg/tuner-work/cause-graph/drafts/review-removal-keys-2-fixes.md`)
read every mover from its text, recounted the movers from the two dumps, recomputed
Predatory Urge and Paroxysm by hand (0.6240 uses times the kill level 0.915 = 0.5710 on
Commander; 0.8773 times 0.915 times the condition value 0.70 = 0.5619), scanned the whole
bulk for a granted activated ability whose effect lands on its holder (four cards:
Hibernation Sliver, Predatory Urge, Psionic Sliver, and Deadeye Navigator, already yours)
and ran each mutation against a named test: MERGE AFTER TEXT FIXES, applied in 84c16ba6. Its
one finding of substance is Lluwen's row (below). Scoring run N169 on 84c16ba6 against N168:
0 changed swap pairs on the 25, the held-out 20 and the fresh decks (Sliver Swarm, the one
scoring deck holding a mover, reads 3.658 to 3.624 expected removals, under its floor before
and after). CI's checks on 84c16ba6: green.

The owner's decisions (by picker, 2026-12-14, after the review):

- **Paroxysm: "In, as built".** It stays in the removal row at one take at the one condition
  value (0.5619 on Commander against a line of 0.43). A hand reading by the chance of
  revealing a land at each upkeep (37 lands in 99) gives 0.300 after one upkeep, 0.488
  after two and 0.606 after three. The +3/+3 it gives the enchanted creature on the other
  upkeeps is weighed by no number (the backlog).
- **Lluwen: "Merge now, fix next".** The row writes Glowspore Shaman's "from your graveyard"
  where the card says "from among the milled cards", so two readers act on the wider
  wording: the `creature_recursion|you|library` lane and, as a commander, the need
  "Creature Land cards reaching your graveyard". Both are known wrong on main until the
  next slice writes phase's `TrackedSetFiltered` form and teaches `draws._library_put` and
  the `topdeck_stack` lane that a tracked set of milled cards is in the graveyard (Lluwen
  alone in the bulk has a library put of such a set).
