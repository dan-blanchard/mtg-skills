# What the new parser's shapes read (2026-12-23)

The parser's move from v0.133.0 to v0.148.0 writes some clauses in new shapes. The first
review of the move found fifteen figures worse than before; the coordinator's ruling is
digest G743. Each was mended for its shape, in the one shared place, never for the card.

- **A cost's count** is a number, a word or a quantity (`paid_costs.cost_count`): "X"
  asks nothing (CR 107.3a), so no cast lacks for it.
- **A payment's row names the cards it was counted on** (`ways_inputs.given_row`): a card
  reads its own row, whatever word the parser gives its cost.
- **The plain half of an "instead" whose better half nobody reads** is paid whole (LOW).
- **What follows an option that does a thing of its own** (Unlucky Cabbage Merchant)
  comes as often as the option is taken: yours, no choice.
- **One target for each player** is one a player (`enters.ONE_EACH`), never every card.
- **Whose**: "each other player" is your opponents; "that player" is the player the line
  before targeted (`life._named_before`); what you and one opponent each do is two halves
  (`InstructionPlayer.with_opponent`), in life, draws and cards put into a hand; a card
  another player puts onto the battlefield is theirs (`enters._putter`, `labels.puts_their_own`,
  CR 110.2a), one for each opponent only where each puts one. A swing that gives each side
  as much is no longer read as nothing.
- **"That permanent"** (`ParentTargetSlot`) is the ability's own n-th target, an effect's
  own target counted among them, not the choices alone.
- **"Except for commanders"** and **"creature or Vehicle"** take no creature away.
- **A choice between two places that both take a permanent away** is the removal once,
  whole (`reads.moves_it_either_way`).
- **"Those cards"** after a search are as many as it looks for (`draws._all_found`).
- **A deed of this turn no file counts** (a dilemma faced) makes no token, with its word
  (`how_many.DEEDS`).
- **An ability handed to what the same ability just put there** is held by that many: the
  opponents' creatures that died this turn are either side's less yours (stated,
  `how_many.THEIR_DEAD`).

BEFORE ANYTHING READS THIS NUMBER: a better half that waits for the card's own seven
counters (Vengeance Mission) is read at the one condition value, HIGH; "you and that
player each create" (Treasures, tokens) still reads your half alone.
