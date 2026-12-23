# A counted size is a kill of any size, and an "or" of targets reads its creatures

Slice `road-removal`, an amendment to ADR-0070. Ruling G691: every counted size keeps G634 D1's "any size".

### Merged (DATE)

24 played cards move (43 of all legal cards), all in the removal number (limited, Brawl and Commander); no other family.
The six lines opened for a counted size are closed; two are opened again with another word (point 4).

### What changed

1. A removal of ONE creature by damage or -N/-N whose size is a count ("that much", a creature's power, your creatures or
   Equipment plus a number, a graveyard's cards) is read as a kill of any size, and now says so: row R3.2, QUICK PASS
   (`DeathLink.any_size`; an X its player chooses or pays is no counted size). No figure of these moves.
2. A sweep by the power of a targeted creature (Chandra's Ignition, Waltz of Rage) reads as Nibelheim Aflame's does; a
   sweep by a sum or an offset of counts takes the measured share of a counted sweep.
3. "Target artifact, enchantment, or creature with flying": the removal number asks the CREATURES the creature arm's own
   narrowing (`DeathLink.creature_narrowed`); never of a sacrifice pick or the card itself. `narrowed` keeps what every arm asks, so the lanes, the
   labels and the noncreature number read what they did. A bare "except ..." narrows nothing, and arms apart only in
   attacking and blocking add no `Either` (Puncturing Light).
4. Gumdrop Poisoner's and Stalactite Stalker's lines are opened, removal out: "a counted size that is mostly nothing:
   read as any size it is above a plain kill" (G690's limit).
5. Floodpits Drowner: the stun counter it puts on what it targets is its own placement (`own_counters`, the owner's
   decision of 2026-11-30), and the ability that shuffles the card away too gives it up, as a "Sacrifice this creature"
   cost does (a cost link on itself; the one card of the shape). As with such a cost, the body number is not shortened.

Tried and taken out (G691): reading a counted size at the levels of what it counts. A provisional count per CAST (not per
copy seen) has such spells within a tenth of a plain kill, and the levels read them a fifth low: the player holds the
spell until it kills.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: R3.2, whole (the count may never be large enough); two creatures' power where only one is tapped (Coordinated
  Clobbering).
- An "or" of targets: HIGH for the creatures removed (a copy spent on the artifact kills none) and LOW for the card's
  whole worth.
- A sweep by a sum has a direction by card (LOW for Drag to the Bottom, HIGH for Impending Flux).
- "Each other creature" on your own side reads HIGH: the creature dealing the damage is not spared.
- HIGH: Floodpits Drowner's theirs (the counter goes at its controller's next untap, CR 122.1d, and the {T} waits a turn,
  CR 302.6); its body stays at full worth.
- NOTHING: a bound on the mana value that is a count (Quag Feast, Drown in the Loch) still moves nothing.
