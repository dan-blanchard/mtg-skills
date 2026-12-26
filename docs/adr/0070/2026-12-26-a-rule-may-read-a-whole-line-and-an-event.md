# A rule may read a whole line, an event, a chapter and an "Otherwise"

**2026-12-26.** The door of our parser ("a rule may write one field over phase", 2026-12-24, and its two followers) led to
the sentences of instructions alone. A static ability, a replacement and a trigger's event had no way in, and their misread
cards kept one-card fixes. They have one now, by the same law.

**A line.** A printed line that is no instruction, no trigger and no activated ability is a static ability or a
replacement (CR 604.1, CR 614.1). Our grammar reads the whole of it, or nothing. Phase's nodes for it are found by the words phase
gave them, on the ONE printed line that says the same; a line printed twice, or of which phase kept a part, is left alone.
Every node of the line is compared, and one line of `assembly.WRITES_OVER` may write what it names. A line phase has fewer
nodes for than it prints is listed and never written: no rule adds a node beside phase's.

**A line phase parked whole** becomes the nodes it is, in the list and at the place phase would have given them, and the
parked ability goes. All of the line is read, or it stays parked. No arm reads a line phase parks today. The one that did, an
object chosen as a card enters, wrote `ChoosePermanent`, phase's copy choice, and is out again.

**An event** is read apart from what follows it. Where phase left it as words, its fields are written, but only where the
body behind it is what its own words say of that event: phase read those words without knowing what "it" is. Phase's
word for the event's object and its word for one chosen before mean the same where nothing was chosen (the engine binds an untargeted
`ParentTarget` to the event), so that difference alone does not stop it. The body is never touched. An event may name two
objects ("a creature dealt damage by enchanted creature this turn dies"): "it" and "that creature" are then either, and are
not read; "that card" is the dead one. So Vampiric Embrace stays words.

**A chapter, an "Otherwise", a quoted ability** are read by the same sentence reader from words of their own: the line behind
the chapter's symbols (CR 715.2a), what stands behind the one "Otherwise," of the ability. A chapter's "if" is asked as it
resolves; it follows no event's words (CR 603.4).

**A line that adds a field of one value.** "A source you control" is a filter phase dropped on Obosh, the Preypiercer alone.
The law for a line under three cards asked that phase never leave the field empty with the same words; it is met where every other
card whose field is empty there is named as right or misread.

Not reached: "unless ... pays" on a trigger, a delayed trigger's instructions, an ability phase wrote without its words.

## Merged (2026-12-26)

- The merge gate on `4404d0b976fc5ad293b23ba12aba9a511377537d` (on main `eeee0a52d`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 1 cards; waits on 2 cards; lanes on 2 cards; need pages (Commander board): 121 in order, 121 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 1
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 3; body 1, boost 2, waits 2; loose or errored: 0
  - LINK VALUES: cards differing 1; body 1; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 5; boosts 2 cards, 9 cells (changed word 2, moved 2); creature tokens' bodies 1 cards, 3 cells (changed word 1, moved 1); locks 2 cards, 0 cells (changed word 2); tokens 1 cards, 3 cells (changed word 1, moved 1); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 2 ['Hobble', "Kirtar's Desire"]; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 505 needs; needs on one side only 0; pages changed in order 121; per-card values changed 121; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 344 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (2384b74d68c3)
- CI's checks (run the way CI sees the machine): 9 suites done, 33248 tests passed (29770, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - READ (nonland): 77.2% of play (8,158 of 11,142 cards)
  - PRICED (nonland): 61.0% of play (6,164 of 11,142 cards)
  - OWED (nonland): 0.1% of play (33 of 11,142 cards)
  - READ (lands): 90.3% of play (606 of 726 cards)
  - PRICED (lands): 84.1% of play (541 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 95.5% of play (5,920 of 6,832 cards)
  - limited: PRICED (nonland): 77.8% of play (4,509 of 6,832 cards)
  - limited: OWED (nonland): 0.0% of play (2 of 6,832 cards)
  - limited: READ (lands): 98.8% of play (363 of 394 cards)
  - limited: PRICED (lands): 93.7% of play (328 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- Read card by card in place of a scoring run (no deck runs through the tuner until Commander reads the new numbers): Hobble and Kirtar's Desire lose `self_drawback`, which bound the wrong creature; on 121 of Commander's need pages one card changes its place, Unscythe, Killer of Kings, whose Zombies now wait for the death of a creature the equipped one dealt damage to (bodies .20 to .45: one use as it arrives, .645, times the one stated share of a condition, .7; no count of kills).
