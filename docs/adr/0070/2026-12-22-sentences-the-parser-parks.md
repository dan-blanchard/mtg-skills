## Amendment, 2026-12-22: sentences the parser parks, typed in the tree

Six shapes phase leaves unparsed, or parses without the words that govern them, are written
in phase's own form on the raw face records: `_card_ir/parked_sentences.py`, a stage before
`misparsed_shapes`, its words read once by `clause_grammar.parked_*`. Every lane and every link
sees the typed node, so this slice is SCORED.

### The rows (13 cards, all played on limited)
| shape | written as | cards |
|---|---|---|
| "If X, ... instead" parked | `ConditionInstead` (Burning Hands; CR 614.1a) | Nasty End, Jetmir's Fixer, Paragon of Modernity, Lithomantic Barrage |
| an Aura's two-armed static | Pacifism's two statics beside the kept arm; Bonds of Faith's arms each under phase's `RecipientMatchesFilter` or its `Not` (Gift of Fangs) | Dog Umbra, Bonds of Faith |
| a lock beside a granted ability that names its granter | Pacifism's two statics; the grant stays parked | Hold for Ransom |
| "When it connives this way, return ..." | `Bounce` under `WhenYouDo` (Dream Eater; CR 603.12) | Psychic Pickpocket, Obscura Interceptor |
| two instructions joined by "and" | two effect nodes | Tangled Skyline, Krydle of Baldur's Gate, Absolving Lammasu |
| "mill two cards, then ~ gets +X/+X" | the `Mill`, then the pump on the card | Stubborn Burrowfiend |

The "instead" row writes the newer phase's own form for Nasty End, Jetmir's Fixer and Paragon
of Modernity (`scope: ResolvingActivation`), so those three pins retire at that bump; the row
stays for Lithomantic Barrage, which the newer phase still parks.

### Read and left parked, with the figure that says why
Dragon's Fire (its typed form took the removal number from 0.722 to 0.455) and Bring Low (0.684
to 0.653): each rider can only make the spell better, and the removal number reads the arm it
cannot size at a conditional's 0.7 in place of the plain spell. They keep the plain spell's
figure until an "instead" arm never reads under the arm it replaces.

### An "Otherwise," is no gap
The shared walk already reads the parked arm (`reads.exclusive_arms`); a row that typed it broke that
reading, so there is none. The meter's "parked clause" on those cards is the coverage label alone.

Retired with this slice: the ledger row `is_a_human_unrecognized` and Psychic Pickpocket's pin of
`parked_bounce_unread`.

### Merged 2026-12-22
Census against `4bc375fe0`, played pool, 108,320 cells, 48 differ, on 6 cards (limited; Brawl
in brackets):

- Nasty End, cards drawn: 1.49 to 2.01 (1.17 to 1.57).
- Lithomantic Barrage, creatures removed: 0.334 to 0.596 (0.344 to 0.503); aimed at your own,
  0.393 to 0.661 (0.383 to 0.553); the "kept from a counter" INFO parts by 0.001 or less.
- Krydle of Baldur's Gate, the opponent's cards milled: new, 0.611 (0.578).
- Hold for Ransom and Dog Umbra, locks: new, 0.83 attacks and blocks kept, 2.33 turns, 6.39
  points (0.78, 2.27, 5.01). Hold for Ransom's removal figure on your side, 0.676 (0.468), is gone.
- Bonds of Faith: no figure on either side; the locks' word goes. Its boost stays unsized ("a
  conditional static: its condition unread").

No registry figure moves on the other seven cards. The lanes move on twelve of the thirteen
(all but Obscura Interceptor).

### BEFORE ANYTHING READS THIS NUMBER
- HIGH: an arm under a condition nobody reads happens 0.7 of the time (decision 80). Nasty End
  2.01 cards (a legendary creature is given up less often), Lithomantic Barrage 0.596 (a white
  or blue target).
- HIGH: Dog Umbra's lock (0.83) is read as always on an opponent's creature.
- HIGH: Hold for Ransom locks for as long as Pacifism; the {7} its controller may pay is parked.
- LOW: Dragon's Fire and Bring Low read without their riders; Obscura Interceptor's returned
  spell has no figure. (Tangled Skyline's Incubator does: 8.04 points, 6.37 on Brawl, quick
  pass.)
- LOW: the meter calls these covered and they read nothing: the +1/+1 counters of Jetmir's
  Fixer and Paragon of Modernity (at 0) and Stubborn Burrowfiend's pump (count unread); and
  Absolving Lammasu's suspect.
- NOTHING: Hold for Ransom's card drawn, and Bonds of Faith's boost and lock (which arm
  applies is unread).
