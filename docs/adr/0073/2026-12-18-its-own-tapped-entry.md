## Amendment, 2026-12-18: its own tapped entry

The coverage meter held 67 played cards' "as it enters" tapping replacements open as one
row (`replacement:SetTapState`, 1.49% of nonland play weight). The largest kind among them
is a card's OWN "enters tapped" on a mana rock (Coldsteel Heart, Worn Powerstone, Firemind
Vessel), and the mana number ALREADY prices it: an activated mana ability of a card that
enters tapped waits for its next untap step (`mana_impact._wait`, from
`ManaLink.enters_tapped` and delivery `activated`). The entry is read there ONLY where it
is what makes the wait (`mana_impact.waits_for_its_entry`, the review's fix): a mana
ability that asks mana waits a turn whatever its card's entry (Terrarion's "{2}, {T},
Sacrifice"; Wizard's Rockets' "{X}, {T}, Sacrifice"), and a use summoning sickness already
holds waits by CR 302.6, so for those the figure does not move with the entry and the
entry stays open (the review's figures with the wait and without it: Worn Powerstone 1.63
and 2.21 mana that had a use on limited, Coldsteel Heart 0.845 and 1.11). The coverage row placed that link on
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

On the played pool, by the coverage meter's own code over the base's rows (the plan's
prediction on `6352bf709`, `impact/tap-states/plan/predict.txt`; the build and its proof on
main `ba791790e`, the kit's baseline `775d7c33`) and the head's rows for every card with
such a link, after the review's fix (`impact/tap-states/ts1/fix/placed.txt`): 16 units on
16 cards leave `replacement:SetTapState` (67 to 51 units); 14 become A, 2 Z (The Enigma
Jewel: restricted mana; Cryptolith Fragment: one-shot mana); Terrarion's and Wizard's
Rockets' entries stay open (the entry is not what holds their wait); 9 cards go from
partly to covered, 0.44% of nonland play weight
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

### Merged (2026-12-18)

- The merge gate on `31c75cdf9` (on main `ba791790e`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 0; none; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 0; none; cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (273c171e7736)
- CI's checks (run the way CI sees the machine): 9 suites done, 21760 tests passed (18282, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 41.7% (4,647), the land drop 0.3% (29), partly 48.7% (5,422), unread 9.4% (1,044), other 0.0% (0)
  - nonland, play-weighted: covered 47.9%, the land drop 1.7%, partly 41.7%, unread 8.7%, other 0.0%
  - lands, cards (726): covered 1.2% (9), the land drop 65.2% (473), partly 29.9% (217), unread 3.7% (27), other 0.0% (0)
  - lands, play-weighted: covered 0.9%, the land drop 83.0%, partly 14.0%, unread 2.1%, other 0.0%
  - nonland: 9 cards changed class (0.44% of play weight); covered +9 (0.44%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Built from a split work order (two Opus planners, a Sonnet builder), pre-reviewed, reviewed by an independent Opus reviewer (one latent wrong placement: an entry that is not what makes the wait; fixed by the coordinator, verified by the reviewer).
