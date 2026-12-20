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
choose their casts or deaths. Any player's SACRIFICES stay unsized with their word (7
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
| 700.4: "dies" means "is put into a graveyard from the battlefield" | "a creature dies" is any player's creature |

### Hand recomputations (`impact/wait-sides/hand_values.py`, equal to the code to six places)

- Zulaport Cutthroat (slice 2's POS / NEG): 1.797359 = 0.898679 (yours) + 0.898679 (theirs);
  -0.572556 = 2 x -0.286278.
- Crypt Ghast's extort (yours, any spell): +0.134279 each side in 33 spells, -0.406707 in 7.
- Blood Artist (any death; Zulaport's place): +0.687250 each (1.316128 / (0.905805 x 2) x
  0.945978), -0.218926; on Commander (three opponents) -0.223152.
- Niv-Mizzet, Parun (any instant or sorcery; you draw): +0.482096 (0.563986 / 0.677652 x
  (0.922604 - 0.343346)), -0.237765; on Commander -0.104896.

### The census (the played pool, nonland; `impact/wait-sides/planner/wait-census-head.txt`)

Cast waits sized 205 -> 216 (1.77% -> 1.83% of play weight): any player's 11 (0.05%); a
Curse's carrier word 2 (0.10%); the other 23 of the 36 under the words their facts give
(kind, limit, payoff). Death waits sized 83 -> 106 (0.83% -> 1.05%): any player's 23
(0.21%); the other 34 of 57 under their words. Sized waits whose life figure is now two or
more parts: 9 cast (0.14%), 15 death (0.28%); a draw in two parts 1. No `FAMILIES` figure
moves.

### What it could not read (each with its word or backlog line)

- The opponents' side of an `any` wait: unread, its word.
- A payoff that acts on the player who set it off (`TriggeringPlayer`: Roiling Vortex,
  Oppression, Scytheclaw Raptor) keeps its family's reading of "that player" as every
  player; your firings act on you alone.
- A family whose link value picks among UNITS on one side (leave, boost, enters, taps,
  locks, protection) still gives one part in its first unit.

### BEFORE ANYTHING READS THIS NUMBER

1. The opponents' casts are read on their own turn alone (`theirs/own`), as your side's
   average is (`yours/own`): instants cast on the other player's turn are on neither side.
2. The opponents' deaths are your measured deaths read as any player's (stated symmetry).
3. A payoff on the player who set it off reads its family's symmetric part (life
   `everyone`), not a loss of yours.

### Merged (DATE)
