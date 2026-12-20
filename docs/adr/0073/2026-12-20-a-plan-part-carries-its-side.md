## Amendment, 2026-12-20: a plan part carries its side

Plan value's third slice, one decision: a plan part is one payoff family, ONE SIDE and one
unit, exactly the sides the family's own number keeps apart (the owner's standing rule: a
symmetric effect keeps its parts apart, never added or netted). Two things follow from it:
slice 1's `_worths` added a unit's life links into one part (Zulaport Cutthroat's plan life
was your life gained plus the opponents' lost, 1.72 = 0.86 + 0.86), and an `any` wait ("a
player casts", "a creature dies") is read on YOUR side, its opponents' side left with a word.
The owner's decisions 103, 104 and 106 stand: netted against the average deck, it can be
negative; the tuner's decisions read none of it.

### The parts (`families.Family.parts`)

A family whose link value is the larger of parts on different sides gives each counted
link's figure by those parts, as its own `read` names them, signed as it signs them:
`(part, unit, value)`. `card_row(..., parts=True)` (and `link_rows`) put them on each sized
link as `parts`; plan value's `_worths` alone asks for them (the rows a dump writes hold
none, so no dump, coverage row or registry figure moves). A family with none gives one part:
the link's side (the removal number's two) or `""`, in its first unit, at its value.

| family | parts (its `read`'s names) |
|---|---|
| life | `yours`, `theirs`, `everyone`, `aimed` (`life_impact.Life`) |
| draw | a discard's `theirs: cards lost` (cards an opponent lost) and `yours: cards given up` (cards of yours given up); any other link `yours` (cards) |
| mill | `yours`, `theirs` (the aimed-at-your-own alternative is information, as in its row) |
| graveyard | `theirs`, `yours` (`graveyard_impact.Cards`) |
| cost | `cost_impact.link_parts`' names (`ManaSaved`'s: `yours`, `abilities`, `theirs`, `tax_theirs`, `tax_yours`, `own_arrival`) |
| effect events | `<verb>: yours`, `<verb>: theirs` |

`_worths` sums a unit's sized links by (family, part, unit); a plan part's `side` is the
part's name; the readout's plan cell shows it (`life (yours) +0.899 life points`).

### An `any` wait's own side

An `any` cast wait (any player's casts: phase's `SpellCast` with no caster scope) and an
`any` death or leave wait (`DeathWait.whose` `any`) are now read. The own number of such a
trigger counts BOTH sides' firings (it reads the stated `Board.event_rate`, "any player's or
an opponent's creature dying, a spell cast"), so a firing is worth the own number over the
average firings of both sides:

    F_A' = sum_t drawn(t) x (A(t) + O(t))
    O(t) = opponents x the opponents' average: their casts of the kind on their own turn t
           (cost_impact.their_casts, own_cast_rates.json theirs/own: measured on limited,
           carried on Brawl and Commander, as the cost number reads the opponents' casts);
           their creatures dying or leaving (Board.your_creatures_leaving read as any
           player's: the stated symmetry the graveyard number reads, Board.your_deaths)
    plan_w = V_part / F_A' x (F_D - F_A)

with F_D and F_A your side's alone, exactly as for a wait of yours: an average deck nets 0
(decision 104's identity). The opponents' side is unread with its word ("unread: the
opponents' side of a wait on any player's casts" / "... creatures"): the deck does not
choose their casts. For deaths the deck's own removal of their creatures does
fire an `any` death wait (Vein Ripper, Blood Artist) and is unread too (the deck's removal
of their creatures has no input, as slice 2's backlog (b) said). Any player's SACRIFICES stay unsized with their word (7
cards): their own average is the stated `event_rate`.

A Curse's cast wait ("Whenever enchanted player casts": phase's `valid_target` `AttachedTo`,
no caster scope, so it read as `any`) is now `WaitLink.carrier` with its own word,
"unsized: a wait on the casts of the player it is attached to".

| rule (rules-lookup, CR of 2026-11-06) | what it settles |
|---|---|
| 303.4: "An Aura enters the battlefield attached to an object or player" | "enchanted player" is the player the Curse is attached to: a carrier, not any player |
| 303.4e: the Aura's controller and the enchanted player "need not be the same" | the enchanted player's side is not read from the Aura's controller |
| 109.5: "you" on an object is its controller | "you draw a card" on any player's trigger is yours, whoever cast |
| 603.2: whenever a game event matches a trigger event, the ability triggers | "a player casts" triggers on every player's casts: both sides' firings |
| 700.4: "The term dies means 'is put into a graveyard from the battlefield.'" | it defines dying only; that an unqualified "a creature dies" names no controller, so any player's, is the lane's reading |
| 603.4: "When the trigger event occurs, the ability checks whether the stated condition is true." | an `any` wait whose trigger carries an intervening "if" is unsized (below) |
| 108.3: "The owner of a card in the game is the player who started the game with it in their deck." | "a spell they don't own" names an owner: no kind of cast is read |

### Hand recomputations (`impact/wait-sides/hand_values.py`, equal to the code to six places)

- Zulaport Cutthroat (slice 2's POS / NEG): 1.797359 = 0.898679 (yours) + 0.898679 (theirs);
  -0.572556 = 2 x -0.286278.
- Crypt Ghast's extort (yours, any spell): +0.134279 each side in 33 spells, -0.406707 in 7.
- Blood Artist (any death; Zulaport's place): +0.687250 each (1.316128 / (0.905805 x 2) x
  0.945978), -0.218926; on Commander (three opponents) -0.223152.
- Niv-Mizzet, Parun (any instant or sorcery; you draw): +0.482096 (0.563986 / 0.677652 x
  (0.922604 - 0.343346)), -0.237765; on Commander -0.104896.

### The census (the played pool, nonland; `impact/wait-sides/planner/wait-census-head.txt`)

After the fix round (`impact/wait-sides/planner/wait-census-fix.txt`; the build's
216 / 106 were before it): cast waits sized 205 -> 206 (1.77% -> 1.73% of play weight): any
player's 7 (0.03%); a Curse's carrier word 2 (0.10%); the others under the words their
facts give (kind 182, limit 78, payoff 71, the new condition word 5 (0.03%)). Death waits
sized 83 -> 103 (0.83% -> 1.04%): any player's 20 (0.21%); the new condition word 7
(0.02%). Sized waits whose life figure is now two or more parts: 8 cast (0.12%), 15 death
(0.28%); a draw in two parts 1. No `FAMILIES` figure moves; the hand values are unchanged.

### The fix round (an unread condition; the owner of a spell)

`WaitLink.conditional` (the trigger's own intervening "if", `deaths._condition_blockers`,
CR 603.4) and `WaitLink.owner` (`reads.filter_owned_controller` on a cast wait's spell
filter, CR 108.3) are facts; `plan_value._word` leaves an `any` wait that carries a
condition unsized with "unsized: the trigger's condition is unread" (a condition no
population answers: Roiling Vortex's "if no mana was spent to cast that spell" read as
every cast), and a cast wait that names the spell's owner (Gonti, Night Minister: "a spell
they don't own", phase types it `Owned`) unsized with the kind word. The same gap on `yours`
waits is a backlog line (22 sized links, 0.12%).

### What it could not read (each with its word or backlog line)

- The opponents' side of an `any` wait: unread, its word.
- A payoff that acts on the player who set it off (`TriggeringPlayer`: Roiling Vortex,
  Oppression, Scytheclaw Raptor, Cemetery Gatekeeper, Rug of Smothering, Gonti, Standstill,
  Vengeance Mission) keeps its family's reading of "that player" as every player (life
  `everyone`, a discard's both parts); your firings act on you alone. Standstill ("each of
  that player's opponents draws three cards") reads as `draw/yours` although on your side
  your casts make your OPPONENTS draw, and it fires once (it sacrifices itself).
- A family whose link value picks among UNITS on one side (leave, boost, enters, taps,
  locks, protection) still gives one part in its first unit.

### BEFORE ANYTHING READS THIS NUMBER

1. The opponents' casts are read on their own turn alone (`theirs/own`), as your side's
   average is (`yours/own`): instants cast on the other player's turn are on neither side.
2. The opponents' deaths are your measured deaths read as any player's (stated symmetry).
3. A payoff on the player who set it off reads its family's symmetric part (life
   `everyone`), not a loss of yours.

## Merged (2026-12-20)

- The merge gate on `db23919a1` (on main `4ac90df92`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 0; none; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 0; none; cards whose readout raised: base 4, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (d1ffe2497253)
- CI's checks (run the way CI sees the machine): 9 suites done, 23203 tests passed (19725, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 58.0% (6,461), the land drop 0.3% (33), partly 36.1% (4,020), unread 5.6% (628), other 0.0% (0)
  - nonland, play-weighted: covered 63.5%, the land drop 1.8%, partly 30.1%, unread 4.6%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.3% (503), partly 26.0% (189), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.2%, partly 11.4%, unread 2.1%, other 0.0%
  - nonland: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Independent review (Opus) against real cards read from their oracle text: MERGE AFTER FIXES (an any wait's unread 'if' condition; a spell its caster does not own; five texts); the fix round verified by a third agent, every card that lost its number accounted for (three cast and three death waits on a condition; seven cast waits on the ownership limit, six of them sized since slice 1).
