# What is done instead, otherwise, or unless somebody does something else

**2026-12-26.** Three patterns that ten one-card fixes stood for are rules of our parser now
(`_card_ir/oracle/oracle_effect/sequence.py`). Each writes phase's own form, proven by a record that holds that value in
that field, or reads nothing.

**Instead.** "If <condition>, <instruction> instead", wherever "instead" stands: phase's `ConditionInstead` on the instruction,
hung on the one it takes the place of. That is the only one of its sentence, or the only one of its kind there; where two could be
meant, nothing is read. "That creature" may be what the card itself dealt damage to in the instruction before. Bring Low, Lithomantic
Barrage, Light Up the Night, Urdnan, Éowyn.

**Otherwise.** Where phase reads no condition it has both halves one behind the other, as if both were done. The
condition goes on the first half and the second to its `else_ability`, only where phase has either half as we read it.
Portent Tracker, Etched Host Doombringer, Check for Traps, Miles "Tails" Prower, Bounty of the Luxa. The last has a fix pending at phase
(its request #12774); we write that form, so ours retires with it.

**Unless.** "<instruction> unless <player> <does something>" (CR 118.12a): phase's `unless_pay`, the cost and the player the
words name, on the trigger where the ability is one instruction, else on the instruction. "Unless its additional cost was paid" is no
payment but a condition, denied. Combustion Man, Withercrown, Repulsive Mutation, Katara, Timeline Inquiry.

**What the links learned with them.** An "instead" asked of a permanent never reaches a player. A discard spared by an additional
cost paid is the rest of an "otherwise" whose taken arm holds nothing, read off the typed condition now and no longer off the
sentence. An "if" with an "otherwise" takes the whole of its sentence, not its first instruction alone. The
controller of an instruction's own target is that object's controller.

**No rule for** a delayed "at the beginning of the next <step>" and for "repeats this process until": each ends with one card, or
needs a value no record of phase's holds. Vexing Arcanix keeps its ledger row: no record asks a revealed card for a chosen name.
