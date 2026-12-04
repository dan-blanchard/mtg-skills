## Amendment, 2026-12-04: two rulings for either/or outcomes

The design for carrying the weighing of exclusive outcomes to the removal and mana numbers
(the table step's B9; `~/mtg/tuner-work/cause-graph/drafts/design-b9-outcomes.md`, its
emulation under `~/mtg/tuner-work/cause-graph/impact/design-b9/`) left seven questions. Two
were the owner's to answer, by the picker, after the coordinator's lookups. The figures here
are the design's in-memory emulation on the Commander board: provisional until the slices
that build them are reviewed.

- **A coin flip reads one half in every number.** "One value for every condition" listed "a
  flip" among the conditions at 0.70; the ruling on exclusive outcomes reads one coin flip
  at a half, and the card-draw number already does. CR 705.1: a coin "must be a two-sided
  object with easily distinguished sides and equal likelihood that either side lands face
  up." The removal and mana numbers now read a flip at one half too (Boompile, "{T}: Flip a
  coin. If you win the flip, destroy all nonland permanents.": 2.87 at 0.70, 2.05 at one
  half; 14 cards). The 0.70 stays for a condition whose chance nobody knows, winning a clash
  among them (CR 701.30d fixes no chance).
- **A repeating ability with a better version "instead": the plain part in full, the
  ceiling on what the upgrade adds.** Ilysian Caryatid: "{T}: Add one mana of any color. If
  you control a creature with power 4 or greater, add two mana of any one color instead."
  The unconditional version repeats as it reads today (3.23 mana); only what the upgrade
  adds over it is the conditional repeating use the count-once ceiling holds. A card never
  reads below what it does with no condition met. (Rejected: weighing both arms with no
  ceiling, 5.50; the ceiling on the upgrade's arm alone, 1.97; the ceiling on both arms,
  1.21.) Court of Ire ("this enchantment deals 2 damage to any target. If you're the
  monarch, it deals 7 damage instead.") likewise never reads below its 2 damage each
  upkeep. The exact figures are the building slice's to measure.

Settled without a new ruling, by rulings already made (the coordinator's reading, recorded so
a later reader can dispute it):

- A clash's "if you win" with no other arm is a condition at the one value (the first
  ruling above names it).
- A vote between removal and card draw on a board with more than one opponent reads its
  smaller outcome in EACH number, as the vote ruling says ("in every number"): Coercive
  Portal ("If carnage gets more votes, sacrifice this artifact and destroy all nonland
  permanents. If homage gets more votes or the vote is tied, draw a card.") counts for
  neither number on Commander, and on a two-player board reads the tie arm, a card.
- The wipe row is judged per use of the ability, the row's own wording ("one use takes"):
  the weighed sweep arms of one ability are added before the line is asked (Puppet's
  Verdict: "If you win the flip, destroy all creatures with power 2 or less. If you lose the
  flip, destroy all creatures with power 3 or greater.").
- Left as built, one card each and under the bar for a reading of its own: Crooked Scales'
  paid repeat of its flip (read as one flip); Typhoid Mary, Fractured's "you choose one
  instead" of a random mode is a record fix, not a ruling.
