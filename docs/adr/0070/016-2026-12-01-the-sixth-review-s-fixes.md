## Amendment, 2026-12-01: the sixth review's fixes

- **INTERIM.** A narrowing whose share rests on a stated default reads main's share, not the curve,
  until M9 measures the share (`Board.timed_names`, `names_stated`). The stated defaults are one
  creature type or keyword, 0.05, and a narrowing with no share, 0.5. The rule moves 84 cards on
  each board; 26 / 25 / 24 leave the removal row (Commander / Brawl / limited).
- **k is fitted, not measured** (`TIMED_NAMED_K`'s docstring and the table above).
- **Two narrowings that are not one.**
  - `DealtDamageThisTurn` is phase's source predicate: a creature that dealt damage, "to you this
    turn" — Reciprocate, Retaliate.
  - `WasDealtDamageThisTurn` is the recipient: a creature that was dealt damage (Fatal Blow).
  - The first, and `BlockingSource`, are combat narrowings and keep main's reading.
- **Counts.**
  - Volcanic Eruption's count is its X targets: the X paid in mana, under another's condition
    (`x-targets`).
  - Arcbond's sweep is delayed until a later damage event: another's condition, not a timed sweep.
  - Tip the Scales reads a sacrificed creature's mean toughness.
  - Dead of Winter keeps the counted share: no deck reaches the removal number.
- **A count its player picks is the greatest of yours**, unless the pick gives up the creature (a
  sacrifice, in the cost or an instruction before it, `_gives_up_a_creature`); then it is a
  creature's mean.
  - Greatest: Corpse Explosion, Nibelheim Aflame, Nova Flame, Showstopping Surprise, Too Greedily,
    Too Deep, Electryte.
  - Mean: Fling, Heart-Piercer Manticore, Rupture, Bloodfire Infusion, Ichor Explosion, Tip the
    Scales (toughness).
- **An own condition that gives up a creature** takes its measured share
  (`Board.sacrifice_conditional` 0.768: `sacrifice_kinds.py`, ten cards, 66,493 casts; the rest of
  the own group 0.88) (superseded on 2026-12-02 by the one condition value, the amendment "one value for every condition").

Measured, not built (M9, `m9_presence.py`, `m9-presence.txt`): presence of a matching opposing
creature over any creature, from card data on the replay lists.
- Wall 0.021, Human 0.58, legendary 0.37, flyer 0.46, blue 0.38, green-or-white 0.71.
- Held out on the measured kinds it errs 0.141, against the curve's 0.098 and main's 0.200. The
  measured kinds are mostly bounds, which presence under-reads.
- The engine dumps carry no card identity.
