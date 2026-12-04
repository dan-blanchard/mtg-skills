## Amendment, 2026-12-01: measured presence for identity kinds, and the arrival seam

Dan's ruling of 2026-12-01, "Measured presence for identity kinds", covers a narrowed timed kill
whose narrowing is about what the creature IS: colour, colour count, creature type, keyword,
supertype, card type, or an "or" of them measured as the or.

- **What it reads.** The measured presence (`Board.presence`, `Board.narrowing_basis`): the share
  of games in which the opponent has a matching creature in play from the kill's cast on, over the
  same for any creature (`m9_presence.py` over every game of the 26 sets, `strict_only`, weighted by
  E29's cast turns of a two- or three-mana instant or sorcery; `data/narrowing_presence.json`).
- **More opponents.** It becomes `1 - (1 - p)^opponents`, stated.
- **What keeps its old reading.**
  - A kind with its own measured removal figure keeps it.
  - Size bounds keep the fitted curve.
  - States, tokens and counted bounds are unchanged.
- **Absent kinds.** A token no card of the 26 sets meets keeps main's share: Goblin-or-Orc,
  Reflection, Sliver, horsemanship. One token at 0 is kept, because a card of the sets meets it.
- **What it retires.** The interim stated-share rule, for every kind presence covers.
- **What stays stated.** The remaining stated shares are states and relations, not identities:
  DistinctFrom, SameNameAsParentTarget, Not, SharesQuality, enchanted-by, counted bounds, the chosen
  type or colour. Uncovered "non-" types also stay (Giant, Kraken, Leviathan...). Together they back
  67 Commander removal-row cards (`row-basis.txt`).

**The arrival seam** (Dan's ruling of 2026-11-30: arrival for all three numbers, E29). Every read
of the turn a card comes out goes through one object, `Board.arrival` (`impact.Arrival`): the own
turns a seen copy is cast on, each with its share among the games that reach it, the rest never
cast. Its readers:

- `cast_by`, `turn_weights` / `turns_out` and `leave_turns`;
- `use_turns`' one-shots and its use-rate arrival turn;
- `_placement_uses`;
- the mana number's back face and land costs;
- the timed sweep's cast turn (`sweep_turn`), and the turn counts and X are read at (`read_turn`).

Its instance is on curve. A dump of every card's numbers on the three boards, before and after,
differs nowhere at the dump's precision of 1e-6.
