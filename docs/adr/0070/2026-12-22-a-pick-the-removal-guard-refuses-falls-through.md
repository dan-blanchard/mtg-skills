## Amendment, 2026-12-22: a pick the removal guard refuses falls through to the next candidate

A tuner decision, recorded beside the amendment it changes ("the removal floor's guard: the
tuner's own swaps never make it worse", 2026-12-13).

**The fault.** The guard is asked after a cut's add is found. When it refused the add, the cut
was passed over, though every other gate of the page scan (`swaps.find_on_page`) goes on to
the next card. Deep Clue Sea's Fumigate was kept because Cyclonic Rift, first on the
board-wipe page, was refused, with Wrath of God (more creature removals than Fumigate) behind
it (scoring run N228; read from the code, confirmed by no run).

**The ruling** (the owner's decision 224, 2026-12-22, `drafts/rulings-digest.md`): a pick the
guard refuses falls through to the next candidate instead of passing the cut over.

### What is built

- `swaps.past_refused(cut, refused, search)`: the search that found the pick is asked again
  past it, and past each next pick the guard refuses, in the search's own order. A refused
  card is refused for this cut alone.
- It serves the two places where a refused pick ended a cut's turn: an upgrade's or a trim's
  add in the main loop (a trim tries its next cut only after that), and the add a cut takes
  when the recheck drops an unfuelled one.
- **The bound**: at most `_CHEAPER_WINDOW` (ten) next candidates, the depth the loop already
  allows a near tie to stand in for a pick. A cut past it is passed over, as before.
- Every other gate holds for each candidate: an upgrade's is still an upgrade of the cut
  (`_upgrades`: the same job, its band, more decks play it), and the guard itself is
  unchanged, so no deck ends lower than it could before.

### What is not changed

- A full job's move onto the theme that the guard refuses leaves the slot to the job's own
  add, as before: that is its next candidate, and only that one falls down its page.
- An add found before its cut (a fill, a combo piece, the dead-weight drain): there the guard
  refuses the CUT, and the next cut is tried already. The settle-up tries the next card ahead
  already. The land passes cut lands, whose worth to the floor is read alone or is nothing.
- What the floor counts (creature removals) is the owner's open question, left by the same
  decision.
- The report says nothing of a refused pick, as before; the swap's reason names the card taken.

### The census

No card's number moves (no file under `_analysis/`, `_card_ir/` or `data/` changes), so none was
run.

### BEFORE ANYTHING READS THIS NUMBER

No number moves: this is which swap the tuner proposes. What reads HIGH: a fall can reach the
eleventh card of a page, whose only claims are that it does the cut's job, more decks play it
and it keeps the deck's removals. What reads LOW: a cut whose first allowed card stands past
the tenth is still passed over. Nothing: a deck with no removal floor (no measured board).
