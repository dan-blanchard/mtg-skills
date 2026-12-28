# Slots of our own, as phase would declare them

One heading a row of `mtg-utils/src/mtg_utils/_card_ir/oracle/slots.py`, by its name. Each is a fact that cards print and
phase's types cannot say, neither in v0.148.0 nor in the source of 2026-12-25. `our-parser-rules.tsv` points here in its column
`to_add`. Rule numbers are those of the release of 2026-11-06.

Each heading holds five things: **Says**, the words on a card; **Declared**, the fragment, with its place; **Without it**, what a
record means that does not have it; **Today**, what phase writes for the line, and the nearest form with the reason it cannot say
the fact; **Looked for**, the types read and the words they were searched by.

## QuantityRef::DevouredCount

- **Says**: "it devoured" (Skullmulcher: "draw a card for each creature it devoured").
- **Declared** in `types/ability.rs`, `QuantityRef`, beside `ConvokedCreatureCount`:

```rust
    /// CR 702.82b: number of creatures the source devoured as it entered, of those matching `filter`.
    /// "If it devoured a creature" is a comparison with one.
    DevouredCount {
        #[serde(default, skip_serializing_if = "Option::is_none")]
        filter: Option<TargetFilter>,
    },
```

- **Without it**: no `filter` means every creature devoured. A kind of them is the `filter` (Voracious Dragon: Goblins).
- **Today**: the line is parked. `SacrificedThisTurn` counts sacrifices for other reasons too; the +1/+1 counters on the permanent
  come from elsewhere too; `PreviousEffectCount` ends with its resolution. `TriggerMode::Devoured` is an event and holds no number.
- **Looked for** on 2026-12-25 in `QuantityRef`, `FilterProp`, `ObjectScope`, `CountScope`, `ThisWayCause`, `TargetFilter`,
  `CardTypeSetSource`, by `devour`, `convok`, `crew`, `sacrific`. Phase's own test (`oracle_effect/tests.rs`) says that the
  devoured-Goblins amount stays unparsed.

## QuantityRef::BattlefieldEntriesThisTurn.window

- **Says**: "last turn", of what entered (Ephara, God of the Polis).
- **Declared** in `types/ability.rs`, on `QuantityRef::BattlefieldEntriesThisTurn`:

```rust
    /// CR 603.4: the turn looked at. Default `ThisTurn` keeps the meaning of older data.
    #[serde(default, skip_serializing_if = "TurnWindow::is_this_turn")]
    window: TurnWindow,
```

- **Without it**: this turn, as today.
- **Today**: the line is parked. `SpellsCast`, `LifeLost` and `DamageDealtThisTurn` have this very field; nothing asks it of what
  entered. With "this turn" in the same sentence phase reads it whole (its test `test_you_had_another_enter_this_turn`).
- **Looked for** on 2026-12-25 in `QuantityRef`, `FilterProp`, `TurnWindow`, `HistoryWindow`, by `last_turn`, `lastturn`, `entered`.

## CombatRelationSubject::AnyMatching

- **Says**: "was blocked by", with a kind behind it (Time to Reflect: "target creature that blocked or was blocked by a Zombie this
  turn").
- **Declared** in `types/ability.rs`, `CombatRelationSubject` (which is no longer `Copy` or `Hash`; the filter is boxed for its size):

```rust
    /// CR 509.1g: any creature matching the filter ("blocked or was blocked by a Zombie this turn"): the partner is a kind, not
    /// one object. It is asked as it was when it blocked or was blocked, whatever became of it since.
    AnyMatching(Box<TargetFilter>),
```

- **Without it**: nothing changes, it is one more value.
- **Today**: the line is parked (`block_history_partner`). `Source`, `ParentTarget`, `AnaphoricTarget` and `EventParentTarget` are one
  object each. Turned round, "a Zombie that blocked it" counts the Zombies there are and misses one that died or changed since; the
  rulings on Time to Reflect and You Cannot Pass! say that such a one still counts.
- **Looked for** on 2026-12-25 in `CombatRelationSubject`, `CombatRelation`, `FilterProp`, `CombatHistoryScope`, by `block`, `fought`,
  `matching`, `partner`. Phase's parser says it too, on `HistoryPartner::Filter`: "No relation represents it yet", and "a
  filter-subject relation could represent it".

## CastVariantPaid::Madness

- **Says**: "madness cost" (Grave Scrabbler: "if its madness cost was paid").
- **Declared** in `types/ability.rs`, `CastVariantPaid`:

```rust
    /// CR 702.35a: the spell was cast for its madness cost.
    Madness,
```

- **Without it**: nothing changes, it is one more value.
- **Today**: the line is parked. The type has sixteen other ways of casting. `AlternativeManaCostPaid` is true for any alternative
  mana cost, a cast from exile for any such cast, and `CastingVariant::Madness` is asked only while the cost is being paid.
- **Looked for** on 2026-12-25 in `CastVariantPaid`, `CastingVariant`, `AbilityCondition`, `TriggerCondition`, by `madness`.

## FilterProp::DoubleFaced

- **Says**: "double-faced" (Overgrown Pest: "a land or double-faced card").
- **Declared** in `types/ability.rs`, `FilterProp`, beside `HasAdventure`:

```rust
    /// CR 712.1: a double-faced card, modal or not. Reads the card's layout, as `HasAdventure` does, never the face that is up.
    DoubleFaced,
```

- **Without it**: nothing changes, it is one more property.
- **Today**: Overgrown Pest's take is parked (`dig_from_among_filter`); four other cards lose the word, or hold it as a subtype
  ("Double-faced Artifact"). `HasAdventure` looks at a card's other half and is the model. `Transformed` is the face that is up, `Modal` a
  spell with modes (CR 700.2), and `Other` holds free text.
- **Looked for** on 2026-12-25 in `FilterProp`, `TypeFilter`, `CoreType`, `SharedQuality`, by `face`, `layout`, `modal`, `transform`,
  `double`. Phase's own test (`oracle_tests.rs`, `overgrown_pest_declines_unreadable_look_selection`) says that the sentence is left
  unread.

## Effect::LookAtFaceDown

- **Says**: "look at target face-down" (Smoke Teller: "look at target face-down creature").
- **Declared** in `types/ability.rs`, `Effect`, beside `TurnFaceUp`:

```rust
    /// CR 701.20e: the controller looks at the chosen face-down object, once, as the ability resolves; without the instruction
    /// CR 708.5 forbids it of one another player controls. `StaticMode::MayLookAtFaceDown` is the lasting permission.
    LookAtFaceDown { target: TargetFilter },
```

- **Without it**: nothing changes, it is one more effect.
- **Today**: the line is parked (`unparsed_verb_arguments`). `Reveal` shows the card to every player. `StaticMode::MayLookAtFaceDown`
  lets a player look at any time for as long as it lasts; the ruling on Smoke Teller says that this look is once, as the ability
  resolves, and gives no leave to look again.
- **Looked for** on 2026-12-25 in `Effect`, `StaticMode`, by `look`, `facedown`, `face`, `reveal`.

## QuantityRef::UnlockedDoorCount

- **Says**: "unlocked doors" (Misty Salon: "the number of unlocked doors among Rooms you control").
- **Declared** in `types/ability.rs`, `QuantityRef`, beside `ObjectCountDistinct`:

```rust
    /// CR 709.5c: number of unlocked halves ("doors") among the permanents matching `filter`. With `qualities` the number of
    /// different values among them ("eight or more different names among unlocked doors").
    UnlockedDoorCount {
        filter: TargetFilter,
        #[serde(default, skip_serializing_if = "Vec::is_empty")]
        qualities: Vec<SharedQuality>,
    },
```

- **Without it**: no `qualities` means every unlocked door. No line our parser reads today names one: Promising Stairs' waits.
- **Today**: Misty Salon's line is parked (`unparsed_quantity`), Rampaging Soulrager's condition is left as text, and Promising Stairs
  loses its condition: you win without one. `ObjectCount` counts Rooms, not their halves; `ObjectCountDistinct` counts a permanent
  once, and a Room with both doors unlocked has two names.
- **Looked for** on 2026-12-25 in `QuantityRef`, `FilterProp`, `AbilityCondition`, by `door`, `room`, `unlock`, `half`.

## PlayerActionKind::VisitAttraction

- **Says**: "you've visited" (Squirrel Squatters: "for each Attraction you've visited this turn").
- **Declared** in `types/event_kinds.rs`, `PlayerActionKind`, beside `FaceDilemma`:

```rust
    /// CR 701.52a: the player rolled to visit their Attractions, and an Attraction with that number lit up "has been visited". An
    /// Attraction visited twice in a turn is two of these: `PlayerActionsThisTurn` counts what was done.
    VisitAttraction,
```

- **Without it**: nothing changes, it is one more value. The words count Attractions, and one visited twice in a turn is one of them:
  the count is too high by its second visit, as it is for a dilemma faced twice. A second roll in a turn takes a second instruction.
- **Today**: the three lines are parked; `Effect::RollToVisitAttractions` and `TriggerMode::VisitAttraction` hold no count, and none
  of the type's twelve values is a visit. `PlayerActionsThisTurn` reads the same words of a dilemma ("for each dilemma you've faced
  this turn", Captain Benjamin Sisko). Soul Swindler's condition is left as text.
- **Looked for** on 2026-12-25 in `PlayerActionKind`, `QuantityRef`, `StaticCondition`, `TriggerMode`, by `visit`, `attraction`.

## PlayerActionKind::TapLandForMana

- **Says**: "for mana this turn" (Desolation: "each player who tapped a land for mana this turn").
- **Declared** in `types/event_kinds.rs`, `PlayerActionKind`:

```rust
    /// CR 106.12: the player activated a mana ability of a land that has {T} in its cost.
    TapLandForMana,
```

- **Without it**: nothing changes, it is one more value. The players are phase's own `PlayerFilter::PlayerAttribute`, by their count, as for
  any other deed (`each-player-who-did` in the table).
- **Today**: the instruction is parked (`unbound_subject`) under "each player". `TriggerMode::TapsForMana` is the event, not whether
  it happened; `ManaSpentToCast` is of one spell; a tapped land may be tapped for another reason, and one tapped may stand untapped.
- **Looked for** on 2026-12-25 in `PlayerActionKind`, `PlayerFilter`, `QuantityRef`, by `tap`, `mana`, `land`.

## PlayerActionKind::TurnFaceUp

- **Says**: "you turned", "face up" behind it (Oblivious Bookworm: "unless ... you turned a permanent face up this turn").
- **Declared** in `types/event_kinds.rs`, `PlayerActionKind`:

```rust
    /// CR 708.8: the player turned a face-down permanent face up, by the special action or by an instruction.
    TurnFaceUp,
```

- **Without it**: nothing changes, it is one more value.
- **Today**: the discard is parked with its "unless". Its first half has a place: `BattlefieldEntriesThisTurn` over `FaceDown`. The
  second has none: `TriggerMode::TurnFaceUp` is the event, and a permanent that is face up does not say that it was turned.
- **Looked for** on 2026-12-25 in `PlayerActionKind`, `QuantityRef`, `AbilityCondition`, `FilterProp`, by `face`, `turned`, `morph`.

## TurnWindow::SinceYourLastTurnEnded

- **Says**: "since your last turn" (Marchesa, Resolute Monarch: "if you haven't been dealt combat damage since your last turn").
- **Declared** in `types/ability.rs`, `TurnWindow`, the axis of `SpellsCast`, `LifeLost` and `DamageDealtThisTurn`:

```rust
    /// CR 500.1: from the end of the scoped player's own last turn until now ("since your last turn", "since your last turn ended").
    SinceYourLastTurnEnded,
```

- **Without it**: nothing changes, it is one more value.
- **Today**: the condition is parked with the draw and the loss behind it. `LastTurn` is the turn just completed, whoever's: of three
  opponents only the last one's. A test of phase's own forbids to fold the one into the other. Its parser has the name already, in the
  reader behind `OpponentSpellsCastSinceLastTurn`, which counts one thing alone. Premature Burial ("that entered since your last turn
  ended") stays unread: `EnteredThisTurn` has no window.
- **Looked for** on 2026-12-25 in `TurnWindow`, `HistoryWindow`, `QuantityRef`, `ControlWindow`, by `last`, `since`, `window`.

## TurnWindow::SinceYourLastTurnBegan

- **Says**: "beginning of your last" (Concert Kaboomist: "the number of noncreature spells you've cast since the
  beginning of your last turn").
- **Declared** in `types/ability.rs`, `TurnWindow`, before `SinceYourLastTurnEnded`:

```rust
    /// CR 500.1: from the beginning of that turn ("since the beginning of your last turn").
    SinceYourLastTurnBegan,
```

- **Without it**: nothing changes, it is one more value.
- **Today**: phase drops the damage and parks "where X is ...". The spells of your own last turn count, and those of every turn after
  it, this one with them: neither `ThisTurn` nor `LastTurn` nor the two together.
- **Looked for** on 2026-12-25 in `TurnWindow`, `HistoryWindow`, `QuantityRef`, `ControlWindow`, by `last`, `since`, `window`.

## TriggerDefinition.tap_cause

- **Says**: "becomes tapped to pay a teamwork cost" (Agent Maria Hill: "Whenever Agent Maria Hill becomes tapped to pay a teamwork
  cost, put a +1/+1 counter on her and draw a card.").
- **Declared** in `types/ability.rs`, `TriggerDefinition`, behind `batched`; its enums in `types/events.rs`. The field, its place and
  its values are those of phase's open request #8821, of which we write the one value a card prints. One thing is otherwise: the
  request keeps the cost under `data`, where phase's own `AbilityCost::TapCreatures` stands with other fields; ours is `kind`:

```rust
    /// CR 603.2e + CR 702.194a: why the permanent became tapped, where the event says it ("to pay a teamwork cost").
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub tap_cause: Option<TapCause>,

/// CR 701.26 + CR 603.2e: what tapped it.
#[serde(tag = "type")]
pub enum TapCause {
    AttackDeclaration,
    CostPayment { kind: TapCostKind },
    Effect { source: ObjectId },
}
```

- **Without it**: the trigger is of any tap, as now.
- **Today**: `TriggerMode::Taps` with its `valid_card`, the words "to pay a teamwork cost" gone: the card draws for every attack.
  `AdditionalCostOrigin::Teamwork` (ability.rs:23241) is asked of a spell ("if it was cast using teamwork"), never of a tap.
  Phase's main has one cause of a tap since 2026-12-27 (#12941), `TriggerCondition::TappedByAttackDeclaration`: the attack, never a cost.
- **Looked for** on 2026-12-27 in `TriggerDefinition`, `TriggerMode`, `TriggerCondition`, `TriggerConstraint`, `AdditionalCostOrigin`, by
  `tap`, `teamwork`, `cause`, at v0.148.0 and at main of that day.

## FilterProp::AttackedThisTurn.attacked

- **Says**: "attacked a battle this turn" of an object (War Historian: "This creature has indestructible as long as it attacked a
  battle this turn.").
- **Declared** in `types/ability.rs`, `FilterProp::AttackedThisTurn`, behind `defender`; the type is that of a trigger's own
  `attack_target_filter` (`types/triggers.rs`):

```rust
        /// CR 508.1b: what it attacked, where the words name no player ("attacked a battle this turn").
        #[serde(default, skip_serializing_if = "Option::is_none")]
        attacked: Option<AttackTargetFilter>,
```

- **Without it**: any attack counts, as now.
- **Today**: the condition of the static ability is `Unrecognized`. `defender` says which player was attacked, and
  `StaticCondition::SourceAttackedThisTurn` that it attacked at all; "attacks a battle" has a place as a trigger's event alone.
- **Looked for** on 2026-12-27 in `FilterProp`, `StaticCondition`, `AttackDefenderMatch`, `QuantityRef`, by `attacked`, `battle`,
  `defender`, at v0.148.0 and at main of that day.

## FilterProp::ActivatedThisTurn

- **Says**: "that was activated this turn" of a permanent (Cut Short: "Destroy target planeswalker that was activated this turn or
  tapped creature.").
- **Declared** in `types/ability.rs`, `FilterProp`, beside `CastThisTurn`:

```rust
    /// CR 602.2a + CR 606.1: an ability of this permanent was activated this turn ("that was activated this turn").
    ActivatedThisTurn,
```

- **Without it**: nothing changes, it is one more value.
- **Today**: the words are dropped, and the target is any planeswalker. `QuantityRef::LoyaltyAbilitiesActivatedThisTurn` counts what a
  player activated. Phase's main has a `source` on it since 2026-12-27 (#12948), the kind of permanent whose abilities are counted: a
  number of the player's still, and no filter asks it of the very permanent it looks at.
- **Looked for** on 2026-12-27 in `FilterProp`, `QuantityRef`, `ActivationRestriction`, by `activated`, `loyalty`, `this_turn`, at
  v0.148.0 and at main of that day.

## FilterProp::Attacking.attacked

- **Says**: "attacking a battle" of a creature (Rampaging Geoderm: "If it's attacking a battle, put a +1/+1 counter on it instead.").
- **Declared** in `types/ability.rs`, `FilterProp::Attacking`, behind `scope`; the type is that of `AttackedThisTurn.attacked`:

```rust
        /// CR 508.1b: what it is attacking, where the words name no player ("attacking a battle").
        #[serde(default, skip_serializing_if = "Option::is_none")]
        attacked: Option<AttackTargetFilter>,
```

- **Without it**: any attacking creature, as now.
- **Today**: the sentence is parked behind the boost it takes the place of. `AttackDefenderMatch` tells the player from the player's
  planeswalkers and battles together, `DirectPlayer` and `DefendingSide`, and never a battle alone.
- **Looked for** on 2026-12-27 in `FilterProp`, `AttackDefenderMatch`, `AbilityCondition`, by `attacking`, `battle`, `defender`, at
  v0.148.0 and at main of that day.

## TriggerCondition::SourceIsSolved

- **Says**: "Solved" in front of a triggered ability (Case of the Crimson Pulse: "Solved — At the beginning of your upkeep, discard
  your hand, then draw two cards.").
- **Declared** in `types/ability.rs`, `TriggerCondition`, beside `SourceIsHarnessed`:

```rust
    /// CR 702.169c: this Case is solved, so that the ability behind "Solved" triggers.
    SourceIsSolved,
```

- **Without it**: nothing changes, it is one more value.
- **Today**: the trigger stands without the word, and works from the moment the Case enters. Of an activated ability phase has it,
  `ActivationRestriction::IsSolved`; of a static ability and of a replacement its main has `StaticCondition::SourceIsSolved` since
  2026-12-26 (#12853), which v0.148.0 has not: our parser writes that form for them, and a trigger of phase's main is as before.
- **Looked for** on 2026-12-27 in `TriggerCondition`, `TriggerConstraint`, `StaticCondition`, `ActivationRestriction`, by `solved`,
  `case`, at v0.148.0 and at main of that day.

## TriggerCondition::FirstTimeObjectCountersAddedThisTurn.counters

- **Says**: "the first time +1/+1 counters have been put on that permanent this turn" (Botanical Brawler).
- **Declared** in `types/ability.rs`, `TriggerCondition`; the unit variant gets a field, named as that of
  `FilterProp::CountersPutOnThisTurn`:

```rust
    /// CR 603.4 + CR 122.6: the event's object got counters for the first time this turn; `counters`: of which kind, any where nothing
    /// is said.
    FirstTimeObjectCountersAddedThisTurn {
        #[serde(default, skip_serializing_if = "Option::is_none")]
        counters: Option<CounterMatch>,
    },
```

- **Without it**: counters of any kind, as now (Stalwart Successor: "the first time counters have been put on that creature").
- **Today**: the trigger's one instruction is parked as `unparsed_condition`: the pattern for "counters" with a kind in front is
  missing, and so is a place for the kind. The trigger's `counter_filter` says what the event put, not what was put before it.
- **Looked for** on 2026-12-27 in `TriggerCondition`, `TriggerConstraint`, `FilterProp`, by `first_time`, `counter`, at v0.148.0 and at
  main of that day.

## TurnWindow::OwnLastTurn

- **Says**: "during their last turn" (Arboria: "unless that player cast a spell or put a nontoken permanent onto the battlefield during
  their last turn").
- **Declared** in `types/ability.rs`, `TurnWindow`, last:

```rust
    /// CR 500.1 + CR 800.4i: that player's own last turn itself ("during their last turn"). `LastTurn` is the turn just completed, whoever's.
    OwnLastTurn,
```

- **Without it**: nothing changes, it is one more value.
- **Today**: `Unrecognized` on the static, and no rule of ours writes the value yet: the line asks it of the player who would be
  attacked. In a game of two "their last turn" is the turn just completed as you attack; with an extra turn, or with more players, not.
- **Looked for** on 2026-12-25 in `TurnWindow`, `HistoryWindow`, `QuantityRef`, `ControlWindow`, by `last`, `since`, `window`.

## WardCost::NonMana

- **Says**: a ward cost that is a choice or a deed: "Ward—Discard a card or pay {2}" (Titania, Rugged Rumbler), "Ward—Collect
  evidence 4" (Axebane Ferox).
- **Declared** in `types/keywords.rs`, `WardCost`, behind `GetPlayerCounters`:

```rust
    /// CR 702.21a: any other cost, in the ability's own words for one ("discard a card or pay {2}", "collect evidence 4").
    NonMana(AbilityCost),
```

- **Without it**: the nine values stay as they are.
- **Today**: the line is parked whole. The nearest is `WardCost::Compound`, which is paid whole and knows no choice; `AbilityCost::OneOf`
  and `AbilityCost::CollectEvidence` say both facts, and ten keywords have the pair `Mana` and `NonMana` over them (`Flashback`, `Echo`).
- **Looked for** on 2026-12-28 in `WardCost`, `Keyword`, by `ward`, `nonmana`, `oneof`, `evidence`, at v0.148.0 and at main of 2026-12-25.

## Keyword::Warp.NonMana

- **Says**: a warp cost with a part that is no mana: "Warp—{B}, Pay 2 life" (Timeline Culler).
- **Declared** in `types/keywords.rs`, `Keyword`; a type as `FlashbackCost` is, for the keywords that hold a bare `ManaCost`:

```rust
    /// CR 702.185a: the warp cost, in mana or in any other cost.
    Warp(KeywordCost),

#[serde(tag = "type", content = "data")]
pub enum KeywordCost {
    Mana(ManaCost),
    NonMana(AbilityCost),
}
```

- **Without it**: a bare mana cost still loads, as now.
- **Today**: the line is parked whole. The nearest is `FlashbackCost::NonMana`, the same pair on another keyword.
- **Looked for** on 2026-12-28 in `Keyword`, by `warp`, `nonmana`, `cost`, at v0.148.0 and at main of 2026-12-25: `Warp(ManaCost)` in both.

## CostReduction.shards_per

- **Says**: "This ability costs {4}{B} less to activate if ..." (Kami of Jealous Thirst; Flying Drone's {1}{U}): the generic part in
  `amount_per`, as today, and the colored one beside it (CR 118.7c: what is over of a color comes off the generic part).
- **Declared** in `types/ability.rs`, `CostReduction`, beside `amount_per`:

```rust
    /// CR 118.7c: mana of a color the cost is adjusted by per counted object, beside `amount_per`.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub shards_per: Vec<ManaCostShard>,
```

- **Without it**: empty, no older record changes.
- **Today**: parked. `try_parse_cost_reduction` returns nothing for a colored amount and says why: "Only generic mana modification
  supported". A spell's `ModifyCost.amount` is a whole `ManaCost`; an ability's own reduction is a number.
- **Looked for** on 2026-12-28 in `CostReduction`, `StaticMode::ReduceAbilityCost`, by `amount_per`, `shards`, at v0.148.0 and at main of
  2026-12-25.

## StaticMode::ActivateAsThoughUnactivated

- **Says**: "activate exhaust abilities as though they haven't been activated" (Elvish Refueler).
- **Declared** in `types/statics.rs`, `StaticMode`, beside `ModifyActivationLimit`:

```rust
    /// CR 702.177a: abilities with this tag may be activated as though they had not been activated yet.
    ActivateAsThoughUnactivated { tag: AbilityTag },
```

- **Without it**: a new value, no older record changes.
- **Today**: the line is parked whole (`static_structure`). The nearest is `ModifyActivationLimit`, which sets a number a turn: an
  exhaust ability has none a turn.
- **Looked for** on 2026-12-28 in `StaticMode`, `ActivationRestriction`, by `unactivated`, `exhaust`, `activation`, at v0.148.0 and at main
  of 2026-12-25.

## QuantityRef::AbilitiesActivatedThisTurn

- **Says**: "activated an exhaust ability this turn", asked or denied (Elvish Refueler).
- **Declared** in `types/ability.rs`, `QuantityRef`, beside `LoyaltyAbilitiesActivatedThisTurn`:

```rust
    /// CR 602.2a + CR 702.177b: how many abilities with this tag the player began to activate this turn.
    AbilitiesActivatedThisTurn { player: PlayerScope, tag: AbilityTag },
```

- **Without it**: a new value, no older record changes.
- **Today**: parked with its line. The nearest is `LoyaltyAbilitiesActivatedThisTurn`, which counts loyalty abilities alone.
- **Looked for** on 2026-12-28 in `QuantityRef`, `StaticCondition`, `PlayerActionKind`, by `activated`, `exhaust`, `this_turn`, at
  v0.148.0 and at main of 2026-12-25.
