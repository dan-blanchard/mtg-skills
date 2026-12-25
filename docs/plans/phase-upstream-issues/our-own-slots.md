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

- **Says**: "look at", with a face-down creature behind it (Smoke Teller: "look at target face-down creature").
- **Declared** in `types/ability.rs`, `Effect`, beside `TurnFaceUp`:

```rust
    /// CR 708.5: the controller looks at the chosen face-down object, once, as the ability resolves. `StaticMode::MayLookAtFaceDown`
    /// is the lasting permission.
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

- **Says**: "Attractions you've visited" (Squirrel Squatters: "for each Attraction you've visited this turn").
- **Declared** in `types/event_kinds.rs`, `PlayerActionKind`, beside `FaceDilemma`:

```rust
    /// CR 701.52a: the player rolled to visit their Attractions, and an Attraction with that number lit up "has been visited". An
    /// Attraction visited twice in a turn is one Attraction visited.
    VisitAttraction,
```

- **Without it**: nothing changes, it is one more value.
- **Today**: the three lines are parked; `Effect::RollToVisitAttractions` and `TriggerMode::VisitAttraction` hold no count, and none
  of the type's twelve values is a visit. `PlayerActionsThisTurn` reads the same words of a dilemma ("for each dilemma you've faced
  this turn", Captain Benjamin Sisko). Soul Swindler's condition is left as text.
- **Looked for** on 2026-12-25 in `PlayerActionKind`, `QuantityRef`, `StaticCondition`, `TriggerMode`, by `visit`, `attraction`.

## PlayerActionKind::TapLandForMana

- **Says**: "tapped a land for mana" (Desolation: "each player who tapped a land for mana this turn").
- **Declared** in `types/event_kinds.rs`, `PlayerActionKind`:

```rust
    /// CR 106.12: the player activated a mana ability of a land that has {T} in its cost.
    TapLandForMana,
```

- **Without it**: nothing changes, it is one more value. The players are phase's own `PlayerFilter::PlayerAttribute`, by their count.
- **Today**: the instruction is parked (`unbound_subject`) under "each player". `TriggerMode::TapsForMana` is the event, not whether
  it happened; `ManaSpentToCast` is of one spell; a tapped land may be tapped for another reason, and one tapped may stand untapped.
- **Looked for** on 2026-12-25 in `PlayerActionKind`, `PlayerFilter`, `QuantityRef`, by `tap`, `mana`, `land`.

## PlayerActionKind::TurnFaceUp

- **Says**: "turned a permanent face up" (Oblivious Bookworm: "unless ... you turned a permanent face up this turn").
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

- **Says**: "since the beginning of your last turn" (Concert Kaboomist: "the number of noncreature spells you've cast since the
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

## IterationCategory::ColorPair

- **Says**: "for each color pair" (Niv-Mizzet Reborn: "For each color pair, choose a card that's exactly those colors from among
  them").
- **Declared** in `types/ability.rs`, `IterationCategory`:

```rust
    /// CR 105.5: the ten color pairs; a member matches objects that are exactly those two colors.
    ColorPair,
```

- **Without it**: nothing changes, it is one more value.
- **Today**: the choice is parked, and of "Put the chosen cards into your hand and the rest on the bottom of your library" the second
  half alone stands. `Color` and `CardType` have a member for each color and each type; a card of two colors is of both.
- **Looked for** on 2026-12-25 in `IterationCategory`, `SharedQuality`, `CategoryChooserScope`, `Effect`, by `pair`, `category`,
  `colors`.

## ForEachCategoryAction::ChooseFromPool

- **Says**: "for each ..., choose a card ... from among them" (Niv-Mizzet Reborn).
- **Declared** in `types/ability.rs`, `ForEachCategoryAction`, on the wire `choose_from_pool`:

```rust
    /// CR 608.2d: choose one object of the bound member from the pool the instruction before made. The picks are the
    /// instruction's result (`declares_return_result`), taken by `TargetFilter::ChoiceResult` as `ChooseFromZone`'s are.
    ChooseFromPool {
        /// When true ("you may choose"), each member's pick is optional.
        #[serde(default)]
        up_to: bool,
    },
```

- **Without it**: nothing changes, it is one more action.
- **Today**: `ExileFromPool` moves the pick (Portent of Calamity) and `PutCounter` is on the battlefield. `Effect::ChooseFromZone`
  chooses from the pool and has no member in turn. The sentence behind the choice stands in phase's own form, as in Manifold Insights.
- **Looked for** on 2026-12-25 in `ForEachCategoryAction`, `Effect`, `Chooser`, by `pool`, `choose`, `category`.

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
