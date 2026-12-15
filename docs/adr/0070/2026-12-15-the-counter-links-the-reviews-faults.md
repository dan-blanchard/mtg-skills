## Amendment, 2026-12-15: the counter links: the review's faults fixed at their cause

The independent review of the counter family's links (the amendment "the counter family's
links"; `~/mtg/tuner-work/cause-graph/drafts/review-counter-links.md`) found 12 wrong facts
on thirty cards, eight of them new, and the coordinator's G176 read the six odd offers.
This slice fixes them before any number reads `narrowed`, `repeatable` or `counters_hard`.
**Nothing reads the links**: no number, lane, row, need page or swap moves (the quick
comparison, below).

**The rules**, looked up with `rules-lookup` (the 2026-06-19 Comprehensive Rules), beside
those the first amendment quotes:

- CR 702.21a: "Ward is a triggered ability. Ward [cost] means 'Whenever this permanent
  becomes the target of a spell or ability an opponent controls, counter that spell or
  ability unless that player pays [cost].'"
- CR 702.96a: overload [cost] means "You may choose to pay [cost] rather than pay this
  spell's mana cost" and "If you chose to pay this spell's overload cost, change its text
  by replacing all instances of the word 'target' with the word 'each.'" 702.96b: "If a
  player chooses to pay the overload cost of a spell, that spell won't require any
  targets."
- CR 702.62b: "A card is 'suspended' if it's in the exile zone, has suspend, and has a
  time counter on it." (702.62a: suspend's own exile puts N time counters on the card.)
- CR 702.29a: "Cycling [cost]" means "[Cost], Discard this card: Draw a card."; the
  once-an-object events are those `reads.triggers_once_an_object` reads (CR 601.2i,
  702.37e, 702.29a).
- CR 614.1a: "Effects that use the word 'instead' are replacement effects." A spell put
  into its owner's hand or library "instead" of the graveyard (701.6a) comes back.

**The faults, each fixed at its cause** (`links/countering.py` unless named):

1. *A narrowing inside one arm of an `Or` target.* `deaths._narrowing` of an `Or` reads
   what every arm asks, so an `Or` with one unnarrowed arm reads `()`. A SHARED fix was
   censused first (`counter-link-fixes/orshared.py`, `ordiff.py`, output
   `or-shared-fix.txt`): reading such an `Or` as one `Either:` token would change the
   leave links of 92 cards, 87 legal (Airship Crash, Atraxa's Fall, Boseiju, Who Endures,
   Banishing Slash, Befoul, Exorcise, Floodpits Drowner …), every one a removal link fact
   a number reads. So the shared read is unchanged, and the counter links read each arm
   beside it: `CounteringLink.arms`, one `CounterArm` (what, types, narrowing, by the same
   shared reads) per arm of the target, one for any other target. The `Type:` arms the
   removal links carry stay theirs; an arm per link would make one counter several links
   a number would add. `types` is now every spell arm's card type only where each names
   one, so "creature or Aura spell" reads no type (Nullify, Icy Reception, Avoid Fate,
   Ring of Immortals: `Creature` or `Instant` before). `counters_hard` reads every spell
   arm: Tale's End, Consign to Memory and Louisoix's Sacrifice leave it.
2. *Once-an-object triggers.* A counter on a trigger the shared
   `reads.triggers_once_an_object` reads (its cast, turning it face up, its cycling) does
   not repeat, as the token links read it: 8 links (Complicate, Decree of Silence, Kadena's
   Silencer, Kheru Spellsnatcher, Nimble Obstructionist, Silumgar Spell-Eater, Stratus
   Dancer, Voidmage Apprentice).
3. *Becomes-target triggers.* Two facts, from the trigger: `targeting`, what the countered
   spell or ability must target (`self`: Frost Titan, Glyph Keeper, the Glasskites, a ward;
   `holder`: each permanent a static hands the trigger or the keyword to, Kira, Great
   Glass-Spinner's creatures; `yours`: Diffusion Sliver; `you`: Amulet of Safekeeping);
   `once_each_turn`, phase's trigger constraint `OncePerTurn` ("for the first time each
   turn": Kira, Glyph Keeper, the Glasskites). On 11 links. Delivery needs no new fact
   (`triggered:becomes_target`, `granted:triggered`).
4. *The one-card faults.*
   - Counterflux: overload's second link (`verb` `Overload`, reach all, no target; CR
     702.96a-b), as the leave links read overload.
   - Goblin Artisans: the shared walk prunes a flip's own-drawback outcome; it keeps it
     for this family only (`reads.effect_child_items(drawbacks=True)`, through
     `life._steps(drawbacks=True)`; every other walk unchanged, by default): a link,
     `whose` yours, in no view.
   - Delay: its exile puts time counters on the countered spell, so `destination` reads
     `suspended` (`reads.countered_spell_destination`, CR 702.62b).
   - STOPPED, each with what blocks it:
     - Thrull Wizard's "{B} or {3}": phase drops the second option. The fix is a
       `misparsed_shapes` row writing phase's `OneOf` cost (a form phase types elsewhere),
       a tree change of its own, not built here.
     - Denied!'s "if a card with the chosen name is revealed": no condition phase writes
       on any card names a revealed card's name, so there is no typed form to write.
     - Chancellor of the Annex's opening-hand counter: parked whole (`Unimplemented`).
     - Brown Ouphe's and Ouphe Vandals' "from an artifact source" (and Ayesha Tanaka,
       Green Slime, Interdict): phase's `StackAbility` has no source field.
     - Mages' Contest: its bidding is parked.
5. *Ward* (G176): ward's own counter is a keyword link: rule CR 702.21a, verb `Ward`,
   delivery `keyword`, `what` all three, `whose` theirs, no target, `targeting` `self`,
   the ward cost as the "unless" (`unless_cost`, `unless_mana`, read from
   `ConceptTree.card_ward_costs`, the printed keyword's parameter, a new tree field). The
   record is the keyword's: `terms.KEYWORD_TERMS` gains `Ward` ("unless", resolution),
   its decider another player (`terms.KEYWORD_DECIDERS`, "that player", CR 118.12a), so
   `unless_payer` reads `another` and `opponent_decides` holds. A static's grant of ward
   ("Dragons you control have ward {1}" — Dragon's Disciple; equipment and Auras that grant
   it) is a link too: delivery `granted:keyword`, `targeting` `holder`, the granting
   static's record with the keyword rule's decider. 217 keyword links and 60 granted ones.
   A ward an animation or an instruction grants (Hall of Storm Giants) has no link.
6. *The views by G176* (`links/labels.py`):
   - `counters_hard` leaves a spell that comes back (destination hand, library or
     suspended: Remand, Memory Lapse, Lapse of Certainty, Spell Crumple, Delay) and reads
     every spell arm's narrowing.
   - Becomes-target triggers and ward leave `counters_a_spell` and `counters_an_ability`
     (`targeting` set).
   - A new view, `counters_what_targets`: protection by countering, a printed or
     handed-out becomes-target trigger. Ward is in no view.
   - `whose` `any` stays in.
7. *Docs in the code.* `UNREAD_COUNTER_EFFECTS["GenericEffect"]` now says a grant for a
   while is walked as a handed-out ability (Psychic Trance), only an untyped grant
   unread. `unless_payer`'s docstring names the four raw deciders that all mean the
   countered object's controller (`target_controller`, `either_player`, `each_player`,
   `another`) and `you`.

**The census, before and after** (the whole bulk; `counter-link-fixes/facts.py` on main
69a4d1ce and on this branch, `diff.py`, output `before-after.txt`):

- Cards with links: 518 before, 780 after (ward).
- Links added: 217 ward keyword links, 60 granted ward links, Counterflux's overload,
  Goblin Artisans' counter. None removed.
- Facts changed on links present in both:
  - `repeatable` on the 8 once-an-object links;
  - `types` on 4 (Avoid Fate, Icy Reception, Nullify, Ring of Immortals);
  - `destination` on Delay;
  - the new facts: `arms` on 503, `targeting` on 11, `once_each_turn` on 5.

The views, each read from the cards' text (`view-cards-text.txt`):

| view | before | after | left | entered |
|---|---|---|---|---|
| `counters_a_spell` | 484 | 473 | 11 | 0 |
| `counters_hard` | 176 | 164 | 12 | 0 |
| `counters_an_ability` | 52 | 42 | 10 | 0 |
| `counters_what_targets` | (none) | 11 | 0 | 11 |

- `counters_a_spell` lost the 11 becomes-target triggers: Amulet of Safekeeping, Diffusion
  Sliver, Frost Titan, Glyph Keeper, Jetting Glasskite, Kira, Parnesse, the Subtle Brush,
  Reality Smasher, Reidane, God of the Worthy (Valkmira's trigger), Shimmering Glasskite,
  Unsettled Mariner.
- `counters_hard` lost 12:
  - the spell comes back: Remand, Memory Lapse, Lapse of Certainty, Spell Crumple, Delay;
  - a narrowed spell arm: Tale's End, Consign to Memory, Louisoix's Sacrifice;
  - becomes-target triggers: Kira, Glyph Keeper and the two Glasskites.
- `counters_an_ability` lost the same becomes-target triggers but Reality Smasher, which
  watches only a spell.
- `counters_what_targets` holds the 11.

The played pool: no link was removed, so the 207 played abilities with a `Counter` node
all keep theirs.

**The proof.**

- Tests (`test_links_countering.py`, twelve new, 41 in all): an `Or` target's arms (Tale's
  End), an arm with no card type (Nullify), once-an-object triggers (Kadena's Silencer,
  Complicate), five becomes-target triggers, overload (Counterflux), a lost flip (Goblin
  Artisans), a spell that comes back (Remand, Memory Lapse, Delay), ward's keyword link
  (Tolarian Terror) and a static's grant (Dragon's Disciple).
- Eighteen scripted mutations, one fact each (`counter-link-fixes/mutate.py`,
  `mutations.txt`): every one fails its test.
- The quick comparison against main's baseline `6e3cc965…`: nothing the tuner reads
  moved (`quick-verdict.txt`).

**What stays known wrong** (the backlog):

- The five stopped cards (item 4).
- Goblin Artisans' link carries no coin-flip branch: the record holds no outcome for the
  pruned drawback.
- "You or a permanent you control" reads `targeting` `yours` (Parnesse, Unsettled
  Mariner, Valkmira); the player half is not carried.
- A ward an animation or an instruction grants has no link.
- The parse gaps of the first amendment stand (Hinder, Swallowed by Leviathan, Verdant
  Command, Nullstone Gargoyle, Strict Proctor, Reality Smasher's dropped controller).

**What the number will need**, added from the review: alternative and pitch costs (Force
of Will, Daze, Force of Negation, Pact of Negation: `mana_in` reads the printed cost); the
once-each-turn and first-spell limits (`once_each_turn`; Jin-Gitaxias, Erayo's Essence,
the Jace emblem, Nullstone Gargoyle); the opponents' rate of targeting your permanents,
for `counters_what_targets` and ward; the share of opponents' spells that can't be
countered; the board counts behind a counted narrowing (Chalice of the Void, Spellstutter
Sprite); copies and repeated modes (replicate on Lose Focus, Mystic Confluence); what a
counter that lets you cast the spell gains (Spelljack); the share of spells cast with no
mana spent, for the hosers; and, for a spell that comes back, the tempo of its recast.

**No new odd offer was decided.** One reading is the builder's and is listed for the
coordinator: a static's grant of ward is a link (item 5). The other reading is no link,
as a ward an animation grants has none.

## The verification, the merge gate and the merge (the coordinator, 2026-12-15)

The reviewer of the links slice, not the fixer, verified this one
(`~/mtg/tuner-work/cause-graph/drafts/review-counter-links.md`, "Fix slice verification"):
MERGE AFTER TEXT FIXES. Every `Or` arm right on the seven cards read; the 8 once-an-object
links all cycling or face-up triggers (CR 702.29a; and CR 400.7: "An object that moves from
one zone to another becomes a new object with no memory of, or relation to, its previous
existence", so a cycled or turned card's trigger is one object's, once); all 11 becomes-target
links right (`once_each_turn` on 5, Jin-Gitaxias the fifth); Counterflux, Goblin Artisans and
Delay right; the shared walk's `drawbacks=True` has one caller and defaults to False; ward
right on ten cards; the views' departures all right (`counters_an_ability` lost the
becomes-target triggers, Reality Smasher staying out as a counter of spells only); a new
mutation of the reviewer's (the overload gate removed) fails 19 tests.

Added to what stays known wrong (and to the backlog):
- A printed ward whose cost phase parks has no link: Auntie Ool, Cursewretch; Axebane Ferox;
  Titania, Rugged Rumbler; That Which Was Compleated (not legal).
- Denied!, Equinox and Grimoire Thief stay in `counters_hard` until their condition or
  narrowing is in the tree.
- Diffusion Sliver's becomes-target link drops its Sliver subtype.
- A granted ward's link sits on the GRANTER (the coordinator's reading, G177, on the
  reviewer's recommendation: as Kira's granted trigger and the other families' granted links,
  nothing counted twice); its `whose` `theirs` assumes the holder is yours.

For the number ("What the number will need" of the links' amendment): a link's `arms` are a
UNION: a spell is admitted when ANY arm admits it; the arms are never summed.

The merge gate on `883d7606`: the whole pool compared with main's baseline: no number, link
fact, link value, lane or need page moved on any of 35,447 cards (so ward's new terms row and
tree field changed no other family; no scoring run); the source stamp equal; CI's checks
passed (16,659 tests in the main suite).
