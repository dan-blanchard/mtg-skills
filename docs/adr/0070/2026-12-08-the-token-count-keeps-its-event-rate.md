## Amendment, 2026-12-08: the token count keeps its event rate (the token yardstick)

No code changes with this amendment: it records a measurement and the owner's decision on it.

**The question.** `impact.bodies` repeats a token maker at a stated event rate where the
other three per-card numbers hold a repeating ability to one use (an event the board has no
measured rate for; a limit of the card's own nobody reads; a delivery with no rate). Making
the token count follow the same count-once rule would move about 517 cards down on
Commander (one agent's emulation, provisional). The owner, asked, said: "Measure tokens
first, then decide."

**The measurement** (17Lands replay data, limited only; every file under
`~/mtg/tuner-work/cause-graph/`): the plan and its two independent checks
(`drafts/plan-token-yardstick.md`, versions 2.1 and 3.1; `drafts/check-plan-token-yardstick.md`,
`drafts/check-plan-token-yardstick-v3.md`); two runs (`impact/token-yardstick/run/`,
`run3/`; `drafts/result-token-yardstick.md`, `drafts/result-token-yardstick-v3.md`); each
run's script reviewed as code and its deciding figures re-derived by an independent script
(`drafts/review-token-yardstick.md`, `drafts/review-token-yardstick-v3.md`;
`impact/token-yardstick/review/`). Unit: creature tokens made per seen copy. Population: 56
card-sets of repeating makers on an unrated event whose two readings differ, 597,052 clean
seen copies. Known answers reproduced first (cards seen a game 16.81; E29's creature row;
uses per cast 0.998; the card-draw tables' cast-trigger rates).

- The first run read tokens made as logged trigger uses: 0.805 of today's reading. Its
  review found the log UNDERCOUNTS trigger uses (on 23 of 57 card-sets the tokens that
  arrived on a turn exceed count times the uses logged that turn by more than 5%; a new
  entry in `17lands-tidy/TRAPS.md`).
- The rerun reads tokens made per turn as the larger of logged uses and arrivals: **0.926 of
  today's reading (90% interval 0.849 to 1.014); halves of the sets 0.988 and 0.856;
  the count-once reading is 0.686 of today's.** By the rule fixed before the first run the
  result is NO ANSWER (the halves disagree; the gap looks like noise: a random split gives
  one this large a quarter of the time). The figure is above the count-once reading in
  both halves (a cut written after the first run, on the same games: a restatement, not
  new evidence). A measured rate for these triggers: about 0.41 uses per own turn out
  (0.4155 without one card with a large background; a lower bound), against the stated 0.5.

**What it does not show.** Nothing is measured for Commander's or Brawl's boards: limited
shows how often these events come in two-player decks not built around them, and is
evidence carried to those boards, marked carried. It says nothing about a card's own limits
(47 of the 461 Commander-legal cards the rule would move) or a delivery with no rate.

**The decision** (the owner, 2026-12-08): "Keep today's reading." The token count keeps its
stated event rate for a repeating maker on an event the board has no rate for and is not
held to one use; the only count-once word a token link carries is "a condition". Not
chosen: the measured rate in place of the stated one; counting once; measuring on
Commander-like boards first.

**Left** (the backlog): the measured per-event rates for the measurement stage, for the four
numbers together (the other three count these triggers once, which this data suggests
under-reads them); card draw's cast-trigger rates were measured on logged uses and may
share the undercount; eleven card-sets whose trigger can fire only once (the card's own
cast, its being turned face up, its own door unlocked) are repeated by the token count, a
reading error to fix in a slice of its own, with its rules looked up there; a
token-and-trigger count in the engine's dump would be the route to Commander-like boards.
