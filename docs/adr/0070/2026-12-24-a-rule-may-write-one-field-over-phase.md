# A rule of our own parser may write one field over a node phase typed

**2026-12-24.** Our parser wrote into a sentence phase PARKED and nowhere else (but for the turn a trigger's event names). For
80 of 195 fixes that each knew one card, phase had parked nothing: it had dropped a part, or typed one field wrongly. A rule
for such a sentence was written and never called.

**The decision** (the coordinator's ruling G740 on the owner's decision 238). A rule may write over phase's own typed node, in
ONE field, and only where our grammar has read the whole printed sentence and everything else in it is what phase typed.

- Each such rule has a line in one table, `assembly.WRITES_OVER`: words of its own (a sentence without one is not looked at),
  phase's node, its one field, the form that belongs there, and the wrong forms it REPLACES. With none named it ADDS: phase
  dropped the part, and a field that holds anything else in its place is left alone. `DROPPED` among the forms does both.
- What is replaced IS the form the line names. Inside another form (Hunter's Talent asks for the Class's level AND the
  creature) it is left, and what the two forms share (a filter, a count, a player) has to agree.
- A line is a pattern: at least three cards of the pool change by it alone, counted in the comment above it. A whole
  instruction or its chain is no one field. `test_oracle_write_over.py` refuses the rest.
- Words that are not the place's own are laid beside nothing: phase writes cycling and unearth without any, and the card's
  first line is another ability's.
- Which of phase's bodies are the sentence's own is told by its place: the first sentence is the head's; a later one is
  counted, and only where phase opens as many sentences as are printed. Otherwise nothing is written.
- The two readings are laid side by side field by field. Where a second field differs nothing is written, and
  `oracle_run.py` prints the sentence with the fields ("differs in more: ..."): a reader's work, not the parser's.
- A condition phase keeps on the trigger, where the words set it behind the instruction, is a second difference: it would
  stand twice.

**The first two rules.** "If a Saproling was sacrificed this way" asks what the COST gave up (CR 608.2k): phase dropped the
question on Lethal Throwdown (added) and asked it of the instruction before, which moved nothing, on Thallid Omnivore and
Boneyard Desecrator (replaced). "Target enchanted creature", "each enchanted permanent you control": any with an Aura on it,
where phase asked for the one this card is attached to (replaced, seven cards; one mode more is read that was parked). The
helper `misparsed_shapes._sacrificed_guards` is gone.

**BEFORE ANYTHING READS WHAT A RULE WRITES:**
- "Equipped creatures you control" and "target equipped creature" are read rightly and NOT written (Resistance Reunited, Dáin
  Ironfoot, Item Shopkeep): `links/boosts.py` and `links/boost_impact.py` have no number for a pick narrowed by
  `HasAttachment`, so the boosts of the last two would fall to nothing. (`crosswalk.reads.names_attached_object` is right as
  it is: one creature, never a population.) The line stands in `test_oracle_write_over.EQUIPPED` and goes into the table with
  the slice that mends them. Resistance Reunited differs in two parts, the property and the player: it is listed, not written.
- Nyx Herald's boost fell from 1.57 to 0.98 points on limited: `having` now asks for an enchanted or an enchantment creature
  of yours and does not see that the Herald is one itself. The old figure was right, by a parse that was not.
- A place that hangs behind other words of its ability ("Otherwise, ...", a delayed trigger) is not written over: where its
  sentence stands is not told. Nor is a static ability's or a replacement's sentence, which our grammar does not read yet.
- One rule has to explain every difference of a sentence. A sentence with two faults of two rules stays as phase has it.
