## Amendment, 2026-12-15: the enters family's links

The seventh family, built the way the counter family's links were: `links/enters.py`
gives one `EnterLink` per instruction that puts a CARD (no token) onto the battlefield
from a zone other than the stack, as facts and no verdict. It is slice 1 of the design
`~/mtg/tuner-work/cause-graph/drafts/design-zone-moves.md` (§3.1, §4): reanimation, a
cheat from the hand or the library, a leyline, a card returning itself, a card returned
from its own exile (the design's sub-kinds R1 to R3 and C1 to C4). **Nothing reads the
links**: the views over them are read by nothing, and no number, lane, need page or swap
moves (the quick comparison, below).

**The rules**, each looked up with `rules-lookup` (the 2026-06-19 Comprehensive Rules):

- CR 601.2: "To cast a spell is to take it from where it is (usually the hand), put it on
  the stack, and pay its costs". A card moved straight to the battlefield never goes on
  the stack: it is put, not cast. 712.11: "A double-faced card put onto the battlefield
  from a zone other than the stack enters the battlefield with its front face up by
  default." 305.4: "Effects may also allow players to 'put' lands onto the battlefield.
  This isn't the same as 'playing a land'"; 701.18a for playing one.
- CR 110.2: "A permanent's controller is, by default, the player under whose control it
  entered the battlefield." 110.2a: "If an effect instructs a player to put an object
  onto the battlefield, that object enters the battlefield under that player's control
  unless the effect states otherwise." (`RULE`, the link's `under`.)
- CR 400.7: "An object that moves from one zone to another becomes a new object with no
  memory of, or relation to, its previous existence." (`itself`: the card as a new
  object.)
- CR 603.6a: "Enters-the-battlefield abilities trigger when a permanent enters the
  battlefield." Every put feeds the enters waits, not only a cast.
- CR 103.6a: "If a card allows a player to begin the game with that card on the
  battlefield, the player taking this action puts that card onto the battlefield." (A
  leyline: delivery `begin_game`.)
- CR 702.84a: unearth: "Return this card from your graveyard to the battlefield. It gains
  haste. Exile it at the beginning of the next end step." 702.167a: craft: "Return this
  card to the battlefield transformed". 607.2a: an ability that refers to "cards 'exiled
  with [this object]'" is linked to the exile (`named_by` `linked`).
- CR 701.9a: "To discard a card, move it from its owner's hand to that player's
  graveyard." (A discard replaced by a put comes from the hand.)
- CR 702.26d: phasing "doesn't actually cause a permanent to change zones". Not this
  family.

**The link's facts** (the fields of `EnterLink`):

- `verb`: phase's `ChangeZone`, `ChangeZoneAll`, `Dig`, `RevealUntil` or `Seek`, each
  read only where it puts onto the battlefield.
- Where the card comes from:
  - `from_zone`: `graveyard`, `hand`, `library`, `exile` or `command`, `+`-joined where
    the text offers more than one ("your library and/or graveyard"), `unread` where the
    tree says none. It is read from the move's own origin (`reads.zone_change_origins`).
    Where that is missing it comes from the instruction that found the card (a search's
    `source_zones`, a dig, a reveal, a seek, a mill, a choice, an earlier move), the zone
    the card's own trigger or activation works from, a dies trigger's or delayed
    trigger's destination, or the hand a replaced discard comes from.
  - `zone_whose`: `yours`, `theirs`, `any` or `each`.
- `under`: whose control it enters under, `you`, `each` or `other`, by
  `reads.puts_under_your_control` and the wrapper's player scope.
- How the card is named:
  - `itself`;
  - `named_by`: `target`, `found`, `trigger`, `linked`, `self`, `holder` (the "this" of
    an ability the card hands out, CR 113.1a), `chosen`, `all` or `unread`;
  - `targeted`.
- What the card must be:
  - `types`, by `reads.recursion_card_types`, the card's own for itself;
  - `creature`, by `deaths._made_by`'s reading of a put where it reads it, else
    `reads.filter_can_name_creature`;
  - `narrowed`, the removal links' tokens by `deaths._narrowing`: `Cmc:LE:X`,
    `Subtype:Equipment`.
- `count`: `one`, `up_to`, `any_number`, `all` or `kept`.
- How it enters: `tapped`, `attacking`, `transformed`, and `counters` (phase's kinds:
  persist's `M1M1`).
- `grants`: the keywords the same ability gives it, such as Haste or Decayed.
- `lasts`: what ends its stay with the turn, the delayed `Sacrifice` or exile
  (`ChangeZone`) of it (Sneak Attack, Whip of Erebos, unearth). The sacrifice itself is a
  leave link.
- `with_effects`: the same ability's other instructions, NAMED and never re-read (the
  life loss of Reanimate is the life family's link).
- Delivery and repeat:
  - `delivery`, `repeatable` (a once-an-object trigger is none:
    `reads.triggers_once_an_object`);
  - the terms record's facts on the controller's share (`conditional`, `own_condition`,
    `cast_elsewhere`, `optional`, `opponent_decides`, the creatures and supplies given up,
    `branch`);
  - the use facts, `mana_in`, `tap`, `spends_itself`, `mode`, `ability`, `unit`,
    `back_face`, `cast`, `unpriced`.
- A link with no record raises `LookupError`: none on the bulk.

**Over the shared walks.**

- `reads.graveyard_recursion` is extended, not cloned. A keyword `whoever` (default
  `False`) keeps a pull from any graveyard and a put under another player's control as
  facts. `RecursionHit` gains `whose` and `under_you`, with defaults, so every caller's
  result is the same. Its one tuple unpacking (the `creature_recursion` lane) now reads
  the two fields by name.
- The other reads are reused: `deaths._made_by`, `reads.zone_change_origins`,
  `reads.recursion_card_types` and `life.granted_roots`.
- `reads.linked_exile_uses` is not needed. The linked return is read off its own
  `ExiledBySource` target.
- No caller moved: the quick comparison below, and a test pinning the read's result
  without `whoever`.

**The two neighbouring families.**

- *A land.* A put whose card can only be a land (its core types exactly `Land`) is the mana
  family's land put (`mana._land_put`'s own test, CR 305.4), never an enter link. A put
  that can be a land among other permanents ("a permanent card") is this family's.
  - 454 land-only puts are declined here.
  - The census finds 40 cards with a land-only put and no mana link of the card (by its
    loose test, `census/census.txt`). Among them are the design's three seek cards,
    Spirited Simulacrum, Worldweave and Song of Seasons.
  - Their cause: the mana family lists `Seek` as unread ("a sought land card put onto the
    battlefield"), and the put that follows the seek names its card by a `ParentTarget`.
    That has no type of its own, so `_land_put`'s `{Land}` test fails. Not fixed here.
- *A blink.* An exile the same ability returns is the leave family's (`DeathLink.back`).
  So are a self-blink ("Exile this creature. Return it …": Aetherling) and an
  until-leaves return ("When this leaves the battlefield, return the exiled card":
  Oblivion Ring, a champion's).
  - They are kept apart by structure: a put of what an earlier instruction of the same
    ability took off the battlefield; a put of the card itself after its own exile from
    the battlefield; an `ExiledBySource` put on a trigger of the card's own leaving.
  - 249 blinks and 36 until-leaves returns are declined here.
  - Gisa's upkeep return of the cards its replacement exiled is no until-leaves return.
    It is a link (`linked`).

**The roster gate** (`test_links_enters::test_every_phase_effect_is_classified`): every
`EFFECT_VARIANTS` entry (241) is in exactly one of three tables:

- `EFFECT_READS` (5): `ChangeZone`, `ChangeZoneAll`, `Dig`, `RevealUntil`, `Seek`.
- `UNREAD_ENTER_EFFECTS` (31), each with why: an unparsed clause; a grant for a while;
  face-down puts (manifest, manifest dread, cloak); meld; an Aura return; digital-only
  instructions; Un-set contraptions and attractions; copies and control changes.
- `NO_ENTER_EFFECTS` (205): a finder is read as the put that follows it, a token is no
  card, a cast is no put (601.2), phasing changes no zone (702.26d).

**Four views** (`links/labels.py`), conditions on facts, read by nothing:

- `reanimates`: a card other than this one, from a graveyard, under your control.
- `returns_itself`: the card itself from a graveyard or exile; craft is in.
- `cheats_in`: another card from your own hand or library, under your control.
- `begins_in_play`: a leyline.

**The census** (the whole bulk, 35,447 cards; `~/mtg/tuner-work/cause-graph/impact/enter-links/census.py`,
output in `census/`): 1,675 links on 1,601 cards (1,515 legal); 0 loose, 0 errors.

- By from-zone: graveyard 913, library 340, hand 173, exile 99, mixed 28, command 3,
  unread 119.
- By whose zone: yours 1,319, any 298, each 31, theirs 27.
- By control: you 1,637, each 29, other 9.
- By how named: found 448, target 433, self 319, chosen 218, unread 87, all 60, trigger
  58, linked 28, holder 24.
- By delivery: triggered 697, activated 401, spell 388, delayed 70, loyalty 48, granted
  40, begin_game 19, replacement 6, emblem 6.
- Creature 1,336, noncreature 339; repeatable 607; with a stay that ends with the turn 48.
- The views: `reanimates` 645 cards (616 legal), `returns_itself` 279 (273),
  `cheats_in` 456 (431), `begins_in_play` 19 (18).
- Declined: 454 land-only puts, 249 blinks, 36 until-leaves returns, 37 moves from the
  battlefield.

**Against the design's units** (`split_units.csv`, the played pool; `census/units.txt`):

| sub-kind | core: linked / units | kin and other: linked / units |
|---|---|---|
| R1 | 160 / 160 | 83 / 83 |
| R2 | 22 / 22 | 25 / 25 |
| R3 | 25 / 25 | 70 / 70 |
| C1 | 28 / 28 | 23 / 23 |
| C2 | 13 / 13 | — |
| C3 | 20 / 20 | 75 / 95 |
| C4 | — | 79 / 228 |

Every core unit is linked. Each unlinked kin unit is listed with its reason:
- 150 land-only searches and seeks (the mana family's: Farseek, Rampant Growth,
  Primeval Titan);
- 10 earthbends, whose return is from the battlefield (Toph, the Blind Bandit; Badgermole);
- 8 until-leaves returns (Journey to Nowhere, Fiend Hunter, Parallax Wave);
- The Princess Takes Flight's chapter 1, whose return is in chapter 3.

**Lane keys against the views** (main's baseline `lanes.json`; `census/lanes.txt`),
recorded as the design's §5 asks, with no key switched:

- `permanent_recast|you|reanimate` (577 cards) against `reanimates` (645).
  - Key, no view (65): 35 land-only puts (the mana family's: Floral Evoker, Lord
    Windgrace, Blossoming Tortoise); 16 parked clauses (All Hallow's Eve, Grusilda,
    Monster Masher, Danse Macabre); 14 links not in the view, most "each player"
    (Exhume, Living Death, Crypt Champion: `under` `each`).
  - View, no key (133): returns the key does not read.
    - 30 a trigger's watched card (Abduction, Athreos, Shroud-Veiled);
    - 23 a found card (Brought Back, Cauldron's Gift);
    - 18 a granted "when this dies, return it" (Fake Your Own Death, Feign Death);
    - 12 a delayed trigger's (Adarkar Valkyrie);
    - 6 searches of the graveyard, hand and library (Kassandra, Eagle Bearer).
- `creature_recursion|you|battlefield` (408) against `reanimates`:
  - key, no view 26 (14 parked, 12 each-player);
  - view, no key 263 (the above, and noncreature reanimations).
- `reanimator|you|` (146) against `reanimates`:
  - key, no view 12 (8 parked, 4 each-player);
  - view, no key 511 (the key is a commander-shape read, not every return).
- `self_recurring|you|` (1,210) against `returns_itself` (279):
  - key, no view 951. The key also holds returns to hand: 825 have no put onto the
    battlefield, 50 are parked, 15 land-only, 5 blinks, 56 are links outside the view
    (a holder's or another card's return).
  - View, no key 20: the craft cards (Braided Net, Clay-Fired Bricks).
- `cheat_into_play|you|` (465) against `cheats_in` (456):
  - Key, no view 75:
    - 58 links outside the view (from a graveyard, or another player's library: Animal
      Magnetism, Arcum Dagsson);
    - 7 parked (Green Sun's Twilight, Guild Feud);
    - 7 with no put onto the battlefield (Chaos Mutation, Genesis Storm);
    - 2 blinks (Warp World, Morphic Tide);
    - 1 land-only.
  - View, no key 66: searches and digs the key does not read (Coiling Oracle, Explorer's
    Scope, Spawning Pod, Court of Ardenvale).
- Forty of these cards were read from their text: twenty a side for the reanimation pair
  (`census/lane-sample-texts.txt`), each class above from them.

**The proof.**

- Eighteen tests on real cards (`test_links_enters.py`): Reanimate, Bloodghast, Ghalta,
  Stampede Tyrant, Leyline of Sanctity, Gisa, Glorious Resurrector, Finale of
  Devastation, Whip of Erebos, Hunted Wumpus, Chaos Warp, Living Death, Replenish,
  Ephemerate and Aetherling (no link), Splendid Reclamation (the mana family's), March
  from the Tomb, Ichorid, and the shared read's result without `whoever`.
- Twenty-two scripted mutations, one fact each (`enter-links/mutate.py`,
  `mutations.txt`): every one fails its test.
- `test_links_terms`' reader gate names `links.enters`.
- The quick comparison against main's baseline: nothing the tuner reads moved
  (`enter-links/quick-verdict.txt`).

**What stays known wrong** (the backlog):

- "Under its owner's control" that phase leaves untyped reads `you` (Abduction, Gift of
  Immortality, Presumed Dead).
- A phase misparse's origin: Animal Magnetism's put is typed from the graveyard.
- "The rest onto the battlefield" after a split reads from the graveyard (Elemental
  Teachings).
- Chaos Warp's put by the permanent's owner reads `under` `you`.
- An Aura's enchanted creature reads `zone_whose` `any` (Kaya's Ghostform).
- 119 links read `from_zone` `unread`.
- Ninjutsu and other alternative puts phase keeps as keywords have no link.
- 40 land-only puts have no mana link (the seek cards above).
- Parked clauses (16 recursion-key cards; Revivify, Venerable Warsinger, Grusilda).

**Odd offers (both readings; nothing decided).**

1. *"Each player returns …"* (Living Death, Exhume: `under` `each`).
   - (a) As built: a link, out of `reanimates`.
   - (b) In `reanimates`, since you are among the players.
2. *A granted "when this dies, return it"* (Fake Your Own Death: `named_by` `holder`, under
   you as phase types it).
   - (a) As built: in `reanimates`.
   - (b) A protection trick, out.
3. *Craft* (a self-exile paid as a cost, then a return transformed).
   - (a) As built: in `returns_itself`.
   - (b) A transformation, out.
4. *A put that can be a land among other permanents* ("a permanent card").
   - (a) As built: this family's.
   - (b) Split with the mana family by the land share.
5. *A search of your library onto the battlefield* (Finale of Devastation, Natural Order).
   - (a) As built: in `cheats_in`.
   - (b) A view of its own (a tutor's put).

**What the number will need** (not built, not measured): the supply of a card the filter
admits, in the right zone, by turn.

- `Board` has `graveyard_per_turn`, for all cards, not by type, and `spare_cards`, the
  hand beyond what you cast. It lacks, per own turn:
  - the share with a creature card in your graveyard, and the mana value of the largest;
  - the same for the opponents' graveyards (R2);
  - the share with a permanent card in hand above the mana in play (C1).
- A leyline's opening-hand chance is arithmetic (7 of the deck), not a measurement.
- A search of the library is certain where the deck holds the kind (a deck fact).
- Repeating links read their delivery's rate, capped by the supply refilling.
- A creature arrival is priced as a body by the body model (the design's slice 8).

## The review, the merge gate and the merge (the coordinator, 2026-12-15)

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-enter-links.md`) read 38
cards in full, about 500 facts: 27 cards fully right, 11 wrong facts on 10 cards, all new, and
ten more parse gaps. Its verdict: MERGE AFTER TEXT FIXES, since nothing reads the links and no
existing caller's result changes, with this bar: THE ARRIVALS NUMBER MUST NOT READ `lasts`,
`count`, `zone_whose` OR `under` UNTIL THESE ARE FIXED (the next slice):

- Unearth's delayed exile and haste are unread (`lasts` "", `grants` ()): Dregscape Zombie,
  Sedraxis Specter, Priest of Fell Rites (the section above said unearth is read: its put is,
  its end-step exile and haste are not).
- An until-leaves return of cards exiled from a graveyard or library is declined as a blink:
  Underworld Sentinel, Trove Warden (Caldera Breaker: lands).
- A put of "land and/or legendary permanent cards" is declined as land-only (Kamahl's Druidic
  Vow).
- Genesis Wave has two links for one put.
- Animate Dead's `lasts` reads its leaves-the-battlefield sacrifice.
- Once-an-object graveyard triggers read `repeatable` (Narcomoeba).
- `count` misreads "up to two" (Tooth and Nail, Brought Back).
- `zone_whose` `any` for "your graveyard" through `ChooseFromZone` (Cauldron's Gift) and for
  each opponent's own graveyard (Tempt with Immortality).
- A granted dies-return reads no creature (Fake Your Own Death).
- "That player … put it onto the battlefield" reads `under` you (Arcum Dagsson); Open the
  Vaults' and Abduction's "under their owners' control" reads `you` (the untyped-owner class),
  so both sit in `reanimates`.
- Parse gaps beside the parked list (no link): Necromancy, Can't Stay Away, Custodi Soulcaller,
  Legion's Chant, Perennial Gravewarden, Nether Shadow, Patriarch's Bidding, Necromantic
  Selection, Krovikan Vampire, Revival Experiment.
- Gisa and The Darkness Crystal (a replacement's linked exile: CR 607.2b and 614.14 beside
  607.2a) sit in no view; Gemstone Caverns is not with the leylines.
- The land paragraph's cause is partial: three of the land-only cards the mana family misses are
  the seek cards; most of the rest put another player's land (Path to Exile, Assassin's Trophy,
  Ghost Quarter), a land from hand (Back-Alley Gardener, Gemstone Caverns) or a land returning
  itself (Drownyard Temple).
- Two test gaps: nothing pins Living Death and Exhume out of `reanimates`, and the test pinning
  the recursion lane cannot catch an opponent-filter regression in `graveyard_recursion` (the
  review's mutations M2 and M3 survived; M1 and M4 failed named tests).

The coordinator's readings of the five odd offers (G179, the reviewer's recommendations):
each-player returns keep their links as built and get a view of their own (Living Death, Exhume
are not `reanimates`); granted "return it" tricks, craft and a land among permanents stay as
built; a library search that puts onto the battlefield leaves `cheats_in` for a view of its own.
The view changes are code and go with the next slice. "What the number will need" gains the
review's five inputs (its section H).

The merge gate on `35cf2c50`: the whole pool compared with main's baseline: no number, link
fact, link value, lane or need page moved on any of 35,447 cards (so the shared
`graveyard_recursion` change left every lane as it was; no scoring run); the source stamp equal;
CI's checks passed (16,678 tests in the main suite).
