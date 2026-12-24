## Amendment, 2026-12-23: a small removal spell is held for its size

One decision: a spell that deals 2 damage to a creature, or gives it -2/-2, is held until a creature it kills is there, and the removal number now reads that on limited.

### What was counted

Over 25 limited sets, single casts from the hand, against the plain kill spells of the same count. A spell of 2 damage takes .80 creatures a cast where the number said .68; one of -2/-2 takes .78. The plain kill spells take 1.016 of their own number, so the part that is a small spell's own is 1.15 (error .02, nine cards) and 1.13 (error .03, three cards). A second person counted it again without seeing the first figures; these are theirs. The number's own input was right: given any creature, one of toughness 2 or less is there .742 of the time (.735 counted). What it missed is the player, who casts such a spell on .37 of the turns with a creature it kills and on .15 of the turns with only bigger ones.

### What the number reads

- THE INPUT: `data/general_inputs.json`, `waits_for_its_size`: 1.15 for damage, 1.13 for -N/-N, at size 2. They aim at .79 and .77 creatures a cast, for the plain kills' own 1.016 is already off them.
- THE PLACE: `impact.per_use` multiplies the CHANCE that a creature this small is there on the cast (`Board.timed_takes`: .742, now .854 and .839), never above 1. Not the share of ONE creature that is this small (`Board.killable`, .54): most of the lift would be lost between the two (1.08 a cast for the 1.15 counted).
- WHICH SPELLS (`impact.held_for_its_size`): the counted kind and no other. An instant or sorcery whose one removal is a fixed 2 damage or -2/-2 to one target creature, "any target" included (eight of the nine damage spells counted can hit a player). Eighteen cards of limited's pool move, thirteen of size 2 and five of size 1. Shock .530 to .610 creatures a copy seen, Winter's Intervention .531 to .611, Stab .537 to .607.
- SIZE 1 was counted on five cards, too few to use (1.22 and 1.39). It reads size 2's figure as a quick pass, row R3.3, and errs LOW: Playful Shove .334 to .384.
- Size 3 and more take what the number says (1.00 on fifteen damage spells, .97 to .99 on the rest), so nothing is read there.

### Left out, as the count left them out

An enters trigger, an ability, a sweep, a fight or a bite, damage divided or done to two. A spell copied as it is cast (Grapeshot, Photon Blast Barrage). A second removal beside (Guerrilla Tactics). A mode (Collective Brutality), a second face (Turn // Burn), an "instead" (Burst Lightning, Galvanic Blast, Torch the Tower), any other limit on the target (Helicarrier Strike), a size that grows (Desert's Due), a second way to cast it (Blooming Blast's gift, Tribute to Urborg's kicker), a boost beside (Flowstone Infusion). Players surely wait with some of these too; nobody has counted how much. So a Torch the Tower that never bargains, the same 2 damage as a Shock, now reads .530 beside Shock's .610.

### BEFORE ANYTHING READS THIS NUMBER

- Brawl and Commander are unmoved: nobody counted them.
- A flashback cast of such a spell (Tome Blast) reads the same factor; the count holds casts from the hand alone.
- A spell that can also do more was not counted and keeps the old reading: Shock (.610) now stands above Burst Lightning
  (.602, a kicker) and Galvanic Blast (.558, 4 damage with three artifacts), which are at least as good. LOW for those.
- The errors are over nine, three and five cards, so they are too narrow.
