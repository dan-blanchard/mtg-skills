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
