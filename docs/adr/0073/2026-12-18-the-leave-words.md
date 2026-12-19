## Amendment, 2026-12-18: the leave words

The coverage meter (point 4) said only "not counted" for every leave link that neither the
removal number nor the count of noncreature removals counts: 299 played cards, 2.75% of
nonland play weight, as one row. This slice (LW: the plan's L1, L2 and L3,
`~/mtg/tuner-work/cause-graph/drafts/plan-leave-uncounted.md` and
`drafts/work-order-leave-words.md`) is a CLASSIFICATION slice: each such link now says
what it is by its own facts, and two kinds join the owner's no-value list. No number of any
family moves and nothing the tuner reads moves; the coverage rows and the classes do.

### The owner's decisions it builds on

- Decision 62 (2026-12-18): THE TRANSFORM LINE ("exile this, then return it transformed":
  Fable of the Mirror-Breaker's III, the flips, the transforming Sagas) goes on the no-value
  list as "the card turning to its other face". The back face's abilities keep their own
  rows.
- Decision 63 (2026-12-18): A CARD ENDING ITS OWN STAY (an end-step or upkeep sacrifice of
  itself, fading, cumulative upkeep, Necromancy's cleanup, a disturb back's "exile it
  instead") is a "restriction on the card itself", already on the list.
- The list as the owner left it (2026-12-15 and 2026-12-16): restrictions on the card
  itself; kicker and additional-cost lines; a spell's own exile line; madness's discard
  half; an Aura's Enchant line; "as it enters, choose". A type's own rule is excused (a
  Saga's lore counter, CR 715.3a).
- The own-token cleanup boundary (ADR-0070's amendment "a card that only removes tokens it
  made itself removes nothing of anyone's"), and the coordinator's G122 (1): the transform
  line is no blink.

### The rules (from `rules-lookup`)

| rule | text (as printed) | read here |
|---|---|---|
| 310.12b | "Sieges have the intrinsic ability 'When the last defense counter is removed from this permanent, exile it, then you may cast it transformed without paying its mana cost.'" | the Siege's exile is its type's rule (R) |
| 702.181a | "Mobilize N" means "Whenever this creature attacks, create N 1/1 red Warrior creature tokens. Those tokens enter tapped and attacking. Sacrifice them at the beginning of the next end step." | the keyword is its attack trigger |
| 712.11a | "If a spell or ability puts a double-faced card onto the battlefield 'transformed' or 'converted,' it enters the battlefield with its back face up." | the transform line's worth is the back face's |
| 702.24a | cumulative upkeep: "put an age counter on this permanent. Then you may pay [cost] for each age counter on it. If you don't, sacrifice it." | the age counter is the keyword's own |
| 702.32a | fading: "remove a fade counter from this permanent. If you can't, sacrifice the permanent." | the fade counter is the keyword's own |
| 400.7 | "An object that moves from one zone to another becomes a new object with no memory of, or relation to, its previous existence." | a blink's re-entry (no number yet) |

### The registry and the coverage words

`families.Family` gains `left(card, link, side)`: the family's word for a built link its
number does not count (`None`: "not counted"). The leave family's `_leave_left`, the first
that holds, from the `DeathLink`'s own facts (never a clause's text, never a card name):

1. the count of noncreature removals reads the link and cannot size it
   (`noncreature_impact.reads_link` and a non-empty `link_word`): its own word ("unsized: a
   narrowing the supply cannot read", "unsized: damage to a planeswalker or battle ...");
2. `tokens_only`: "not counted: the cleanup of the card's own tokens (the token count's)";
3. `whose` self and `transformed`: "not counted: the card turning to its other face";
4. `back` blink and not `deaths.kept_by_you`: "not counted: a blink (no number yet)";
5. `whose` self and `to` hand: "not counted: the card returned to its owner's hand";
6. `whose` self: "not counted: the card's own end";
7. `whose` yours: "not counted: a permanent of yours given up";
8. on the yours side, `whose` theirs: "not counted: takes nothing on this side";
9. else "not counted".

A cost row takes its word too; no class reads a cost row.

### The classes (`ability_classes`)

- **N7 the card turning to its other face** (decision 62) and **N1 restriction on the card
  itself** for the card's own end (decision 63): a unit whose every link a number reads
  (cost rows aside) carries word 3 or word 6 is N, WHERE THE UNIT TYPES NOTHING BUT THAT
  MOVE: its typed effects are those links' own verbs, the glue, a delayed trigger
  (Necromancy's cleanup) or an optional payment the move waits on ("you may pay {G}. If you
  do, exile Grist, then return it transformed"), and on a unit phase built for a keyword
  (its "CR 702.N" marker) the counter the keyword's own rule moves (702.24a, 702.32a); and
  no parked clause. A unit with a payoff of its own beside the move (Death to Our Enemies'
  7 damage after its own sacrifice; Ominous Lockbox's copy; The Great Work's casting
  permission before it turns) stays Z with the word. Beside other links in a unit, a link
  with word 3 or 6 is no reason of the unit's Z (the uncounted table no longer lists it).
- **A Siege's exile is its type's rule (R)**: a trigger with mode `CounterRemoved` on a
  `Battle` face with subtype `Siege`, whose every move is the card itself to exile and whose
  effects are within `ChangeZone`, `CastFromZone` (CR 310.12b; 37 of 37 bulk Siege units
  have this one shape).
- **Mobilize's keyword is carried by its attack trigger**: on a face whose keywords hold
  Mobilize, the trigger unit with event `attacks` typing `Token`, `CreateDelayedTrigger` and
  `Sacrifice` (16 of 16 played Mobilize cards have exactly one such unit), beside partner
  with's own trigger.

### The census (the baseline `3d50e059`, main `b4d57dcf1`; `impact/leave-words/plan/predict.txt`)

Covered gains 25 nonland cards (0.35% of nonland play weight) and 3 lands (0.07% of land
weight; Command Bridge, Gateway Plaza, Public Thoroughfare: "sacrifice it unless you pay",
to covered (the land drop)); no card loses. By rule (nonland, cards to covered and their
weight): mobilize 8 (0.067%); the Siege 5 (0.011%); the transform line 4 (0.187%: Fable,
Ajani, Grist, Teachings of the Kirin); the card's own end 8 (0.084%). The uncounted table's
leave rows: a blink 86 / 0.94%; a permanent of yours given up 31 / 0.17%; nc's unread
narrowing 11 / 0.15%; returned to hand 17 / 0.09%; own tokens' cleanup 22 / 0.04%; nc's
loyalty 3 / 0.03%; the transform line with a payoff in its unit 3 / 0.02%; the card's own
end with a payoff in its unit 4 / 0.02%; takes nothing on this side 4 / 0.00%; "not
counted" 1 (Stick Together).

`proof-kit coverage --against` prints 12 nonland cards (0.27%) for this slice: it sorts the
baseline's rows with this tree's code, and the Mobilize and Siege rules change only that sorting
code, so both sides show those 13 cards as covered; against main's own classes the move is 25
(0.35%). The "Merged" section below carries the tool's line as printed.

### Left out

- Blinks (86 cards, 0.94%): decision 64, sized first as events, the next slice (L5).
- A narrowing by mana value (Brotherhood's End, Molten Collapse: nc's UNREAD): a
  measurement (L4). Lands and artifacts given up as an effect (Scapeshift), the misreads
  (Variable Solutions, Questing Beast, Etching of Kumano), copy tokens' bodies: L6, L7
  (the backlog).
- The back face's numbers on arrival (decision 62) and a shortened stay in the card's other
  numbers (decision 63): the backlog.

### BEFORE ANYTHING READS THIS NUMBER

1. A word is no number, and no number reads it: a number reads a link's facts, never its
   coverage word (`docs/dev/map.md`, traps).
2. N7 and the own-end N1 key on the leave family's row word, written from the link's facts
   (`whose`, `transformed`, `back`, `to`, `tokens_only`): a new rule ahead of them in
   `_leave_left` changes which links they excuse.


### Merged (2026-12-18)

- The merge gate on `17b461c1d` (on main `b4d57dcf1`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 0; none; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 3241; removal 3241 cards, 0 cells (changed word 3241); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (a2becb6b7838)
- CI's checks (run the way CI sees the machine): 9 suites done, 21697 tests passed (18219, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 41.1% (4,575), the land drop 0.3% (29), partly 49.0% (5,458), unread 9.7% (1,080), other 0.0% (0)
  - nonland, play-weighted: covered 46.9%, the land drop 1.7%, partly 42.2%, unread 9.1%, other 0.0%
  - lands, cards (726): covered 1.2% (9), the land drop 65.2% (473), partly 29.9% (217), unread 3.7% (27), other 0.0% (0)
  - lands, play-weighted: covered 0.9%, the land drop 83.0%, partly 14.0%, unread 2.1%, other 0.0%
  - nonland: 12 cards changed class (0.27% of play weight); covered +12 (0.27%), -0 (0.00%)
  - lands: 3 cards changed class (0.07% of play weight); covered +3 (0.07%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Built from a split work order (two Opus planners, a Sonnet builder), pre-reviewed, reviewed by an independent Opus reviewer (no wrong excuse: every excused unit read against its oracle text; one fault of the meter older than the slice, two text faults, one test gap: G227); the text fixes are the coordinator's.
