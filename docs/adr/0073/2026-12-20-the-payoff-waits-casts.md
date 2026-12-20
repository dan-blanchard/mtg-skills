## Amendment, 2026-12-20: the payoff waits: casts

Plan value's first slice. A WAIT is one trigger of a card whose event another card of the
deck can make happen; its facts are a `WaitLink` (`links/waits.py`), never a verdict. This
slice builds the shared machinery and the CAST family end to end: "whenever you cast a ...
spell" triggers and a printed prowess, fed by each card's own cast. Its number,
`links/plan_value.py` (`plan_value(card, deck, board, commanders=)`), says what a deck's cards
add to its payoffs' waits beyond the average deck. It lives in ADR-0073 because ADR-0073 holds
plan value; the links it reads are ADR-0070's.

### The owner's decisions it builds

- 103: slice 1 is the shared wait machinery plus the cast family; the death waits move onto it
  in slice 2.
- 104: a payoff's plan value is NETTED: its own number stays the average deck's worth, plan
  value is this deck's supply minus that average, and can be negative.
- 105: the value tests' test 3 keeps plan value only if it adds at least +0.03 on drawn and
  loses no more than 0.03 on played on the 20 dev decks (not run here).
- 106: build it now; the tuner's decisions read none of it (the readout and the value tests
  only). The planner's standing choice: a step trigger is no wait.

### The facts (`WaitLink`)

`card`, `unit` (`<face>|<index>`, or `<face>|kw:Prowess`), `event` (`cast_spell`), `whose`
(yours / theirs / any, from `reads.trigger_caster_scope`), `types` and `subtypes` of the
spell (`reads.filter_core_types`, `filter_subtypes`),
`narrowed` (`deaths._wait_narrowing`), `limit` and `nth` (phase's typed `constraint`),
`origin` (`reads.cast_trigger_origin`), `zones` (`trigger_zones`), `optional`. A trigger on
the card's own cast (`SelfRef`) is no wait. `CastSupply`: the front face's (the first face's name, `creature_body._front_tree`; CR 712.8: a double-faced spell is cast with its front face up by default) card types and
subtypes and its mana value; a land face supplies nothing.

| rule (rules-lookup, CR of 2026-11-06) | what it settles |
|---|---|
| 601.2i: the spell becomes cast once the casting steps are done; cast triggers trigger then | a cast feeds a cast wait |
| 113.6: other objects' abilities function only on the battlefield | `feeds_cast` is the kind rule alone; the plan value skips only a payoff copy's own cast, so another copy of the same name feeds it; a wait off the battlefield, or on a spell, is unsized |
| 109.5: "you" is the object's controller | "whenever you cast" is fed by the deck's own casts |
| 707.10: a copy of a spell isn't cast | `spellcastorcopy` is not this family |
| 116.2a: playing a land is a special action | a land supplies nothing |
| 601.2, 702.34a, 903.8: a cast from where the card is; flashback; a commander from the command zone | a commander's cast feeds; second casts are left (below) |
| 702.108a: prowess, "whenever you cast a noncreature spell" | prowess's wait |

### The number

For a sized wait w of payoff p: P(t) the share of seen copies of p out on own turn t
(`impact.turn_weights`; a commander's on `impact.on_curve`); E(t) the deck's casts that feed
w on turn t, in the games that reach it (seen(s) x `impact.cast_turns`(s) / reach(t), seen(s)
= `Board.cards_seen` / the deck's size less its commanders, 1 for a commander); A(t) the
average deck's casts of w's kind (`cost_impact.own_casts`, `data/own_cast_rates.json`).
F_D = sum P(t) E(t), F_A = sum P(t) A(t); plan_w = V_f / F_A' x (F_D - F_A), with V_f the
unit's own number in family f (the coverage row's sized links) and F_A' the average firings
on the board's own (drawn) timing. A card's plan value: (V(D with it) - V(D without it)) /
its seen share. Parts by family, side and unit, never added; status the worst of the own
number's and `stated`.

Sized: yours, no limit, a battlefield trigger of a permanent, a kind `waits.reads_kind` reads
(types and "non-" tokens) that the own-cast file has a row for, a unit some family sizes.
Words: "not fed: the opponents cast it"; "unsized: a wait any player's casts set off";
"unsized: the spell's kind is unread"; "unsized: the trigger's limit is unread"; "unsized: the
wait works from outside the battlefield"; "unsized: the payoff is unread".

### The registry and the coverage words

`families.PlanFamily` / `PLAN_FAMILIES` ("casts": its events, waits, supplies, feeding rule,
number, each input's standing), apart from `FAMILIES`: the coverage meter does not move. The
readout: `deck_values(records, board, plan_deck=, commanders=)` adds a `plan` record per card
and a markdown column; `deck-tune --values` passes the deck's copies and commanders.

### The census

The played pool (nonland): 590 cards with a cast wait (4.50% of nonland play weight); sized
205 (1.77%); the kind unread 161 (1.01%); the payoff unread 71 (0.37%); a limit 71 (0.39%);
the opponents' 50 (0.69%); any player's 36 (0.27%); off the battlefield 5 (0.02%) (a card
under every word one of its waits has). No `FAMILIES` figure moves.

### What the fix round changed

(none yet)

### Left out

The deaths (slice 2); per-turn limits (`OncePerTurn`, `NthSpellThisTurn`); any player's
casts; colour, mana value, subtype, historic and target narrowings; copies
(`spellcastorcopy`); a second cast as a supply (`impact.cast_again`); an adventure's or a
modal face's own types; tokens with a cast wait.

### BEFORE ANYTHING READS THIS NUMBER

1. A firing's worth is the own number over the AVERAGE deck's firings of its kind, not the
   firings the own number read (the family's stated `Board.event_rate`, 0.5 a turn): Guttersnipe
   reads 2.86 life a firing on limited where its trigger deals 2; Beast Whisperer 0.40 cards
   where it draws 1 (stated; the odd offer below).
2. A(t) counts your casts on your own turns (recasts included); E(t) a card's first cast by
   own turn (the arrival): the two sides' populations differ (stated).
3. The commander's own number is read as drawn; its plan reads it seen every game and on
   curve (stated).

## Merged (2026-12-20)

- The merge gate on `03adc59f6` (on main `7532ef02a`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 0; none; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 0; none; cards whose readout raised: base 4, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (c7d196c40715)
- CI's checks (run the way CI sees the machine): 9 suites done, 23155 tests passed (19677, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 58.0% (6,461), the land drop 0.3% (33), partly 36.1% (4,020), unread 5.6% (628), other 0.0% (0)
  - nonland, play-weighted: covered 63.5%, the land drop 1.8%, partly 30.1%, unread 4.6%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.3% (503), partly 26.0% (189), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.2%, partly 11.4%, unread 2.1%, other 0.0%
  - nonland: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Independent review (Opus) against eighteen real cards read from their oracle text: MERGE AFTER FIXES; the fix round (the front face supplies the cast; other copies of a payoff feed it) verified by a third agent with a hand recomputation; the body number's pinned reader list names waits.py (the coordinator's, checked by the whole suite and the gate's CI).
