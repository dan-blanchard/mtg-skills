## Amendment, 2026-12-18: its own tapped entry

The coverage meter held 67 played cards' "as it enters" tapping replacements open as one
row (`replacement:SetTapState`, 1.49% of nonland play weight). The largest kind among them
is a card's OWN "enters tapped" on a mana rock (Coldsteel Heart, Worn Powerstone, Firemind
Vessel), and the mana number ALREADY prices it: an activated mana ability of a card that
enters tapped waits for its next untap step (`mana_impact._wait`, from
`ManaLink.enters_tapped` and delivery `activated`). The coverage row placed that link on
the {T} unit only (`families._mana_units`), so the replacement looked unread. This slice
(TS1: `~/mtg/tuner-work/cause-graph/drafts/plan-tap-states.md`, its section "The first
slice in full: TS1", and `drafts/work-order-tap-ts1.md`) is a PLACEMENT slice: the
replacement is read where the number reads it. No number of any family moves and nothing
the tuner reads moves; the coverage rows and the classes do.

### The owner's decisions it builds on

- The no-value list as he left it on 2026-12-15: "enters tapped" is NOT on it ("they need
  numbers (a timing advantage; a tempo cost), stated if need be"). Here the number exists:
  the mana number's one-turn wait.
- The land's tapped entry is the land drop's own `tapped_entry` link (ADR-0070's
  amendments "the price of a land entering tapped" and "a tapped land is priced as played,
  and a shock land pays its life"): a land face is left as it is.

### The rules (from `rules-lookup`)

| rule | text (as printed) | read here |
|---|---|---|
| 614.1d | "Continuous effects that read "[This permanent] enters . . ." or "[Objects] enter [the battlefield] . . ." are replacement effects." | the unit is phase's `Moved` replacement |
| 603.6d | "Some permanents have text that reads ... "[This permanent] enters tapped." Such text is a static ability—not a triggered ability—whose effect occurs as part of the event that puts the permanent onto the battlefield." | the card is tapped from the moment it arrives |
| 107.5 | "The tap symbol in an activation cost means "Tap this permanent." A permanent that's already tapped can't be tapped again to pay the cost." | its {T} mana ability waits for its next untap step: the wait `_wait` holds |

### The registry and the coverage words

`families.card_row`: after a mana row is placed, a link of an activated ability with
`enters_tapped` (the two facts `mana_impact._wait` reads) puts a copy of its row on each
unit of its face that `families._own_tapped_entries` names: a replacement that has the card
itself enter tapped (`reads.taps_itself_entering`), with no condition
(`reads.entry_condition`), and that types nothing but the tap (a unit that also puts
counters on the card is more than the wait). The shared reads are used, not cloned
(`reads.enters_tapped_itself` is the same pair over the whole tree). A land face is never
touched. The copy keeps the row's value and state; a sized row's empty word becomes
`OWN_ENTRY_WAIT` ("its own tapped entry: the mana number waits its first activation a
turn"); an unsized row keeps the mana number's own word. No registry row changes (no new
number); the value readout reads the same rows (one more mana row of the same input and
word: its figures, statuses and left words do not change).

### The classes

The replacement is A where the mana row is sized, Z with the mana number's word where it is
unsized. Every other unit's class is unchanged.

### The census

On the played pool, by the coverage meter's own code over main `6352bf709`'s rows and the
head's rows for every card with such a link (`impact/tap-states/plan/predict.txt`):
18 units on 18 cards leave `replacement:SetTapState` (67 to 49 units); 14 become A, 4 Z
(The Enigma Jewel: restricted mana; Wizard's Rockets: an X amount; Cryptolith Fragment and
Terrarion: one-shot mana); 9 cards go from partly to covered, 0.44% of nonland play weight
(Coldsteel Heart, Worn Powerstone, Firemind Vessel, Nyx Lotus, White Lotus Tile, Timeless
Lotus, Empowered Autogenerator, Five Hundred Year Diary, Planar Atlas). `slice-kit census`
on the played pool: no cell of any family differs (the value readout of the 20 cards with
such a link and a tapped-entry unit, on the three boards, is equal figure for figure).

### Left out

- A creature entering tapped (Alley Assailant): its loss is a turn of not blocking, the
  body family's drawback (backlog).
- A card whose other {T} ability waits (Karn's Sylex, Spare Supplies): no number but mana
  and the body reads `enters_tapped` (backlog).
- A conditional tapped entry, and an entry that also puts counters on the card (Arixmethes,
  Slumbering Isle; Rotating Fireplace).
- Making other permanents enter tapped, tapping and untapping (slices TS2 to TS5 of the
  plan; backlog).

### BEFORE ANYTHING READS THIS NUMBER

1. Nothing new is read: the mana number's wait is a stated hold of one turn (`_wait`).
2. The copy carries the {T} unit's value; a reader summing row values across units would
   count it twice (no reader does: `coverage.py`, `ability_classes.py` and
   `value_readout.py` were checked).
