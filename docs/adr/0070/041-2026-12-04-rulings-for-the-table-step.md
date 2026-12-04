## Amendment, 2026-12-04: rulings for the table step

The owner's rulings of 2026-12-04, by the picker, each after the coordinator's own lookups;
they settle every table-step question the three refactor slices' reviews had left for him.

- **"Do X. When you do, Y" with X mandatory is no condition.** Brokers Hideout ("When this
  land enters, sacrifice it. When you do, search your library for a basic Forest, Plains, or
  Island card ..."), Back for More ("Return target creature card from your graveyard to the
  battlefield. When you do, it fights up to one target creature you don't control"), Primal
  Witchstalker, Kraven's Last Hunt. CR 603.12: reflexive triggers "trigger based on whether
  the trigger event or events occurred earlier during the resolution"; X is no choice and is
  read as occurring. Today's reading stands: a view says a wait on a mandatory instruction is
  no condition, and the L4 rows of the mana and removal tables go with no number moving.
- **An event's qualifier keeps the condition value until the event's rate reads it** ("except
  the first one each draw step", "this and at least two other creatures attack"; rows L48 of
  the three tables, about 90 cards). Dropping it would raise a number on a limit nothing
  reads, which the count-once ceiling's rule forbids. The rows stay, blocked on the event
  rate reading the qualifier. A state condition written on a trigger stays a condition for
  good (Regal Behemoth's "while you're the monarch"; CR 725.3: "Only one player can be the
  monarch at a time").
- **Piles are certain; the other player shapes how many.** Make an Example ("Each opponent
  separates the creatures they control into two piles. For each opponent, you choose one of
  their piles. Each opponent sacrifices the creatures in their chosen pile"), Do or Die. No
  "another player decides" and no condition value; how many leave is the amount's business
  (about half), to be checked with the reads outside the record. Row L37 goes by a view that
  does not read a pile's splitter or picker as deciding WHETHER.
- **A link with no record fails loudly.** No degraded reading: an error naming the card; the
  phase pin bump's checklist and `test_no_link_of_the_snapshot_is_loose` are the gate.
- **An Equipment's carried ability keeps the condition value** (Blazing Torch: "Equipped
  creature has '{T}, Sacrifice Blazing Torch: Blazing Torch deals 2 damage to any target.'";
  two cards, row L16c) until an Equipment's carrier is read as a supply.
- A mode chosen as the permanent enters, on a removal link (row L12 of `legacy.DEATH`), is
  covered by the earlier ruling that such a mode is a free choice, like a modal spell's.

**Every nothing-moves proof covers the whole bulk from here on.** The proofs of slices 2 and
3 covered Commander-legal cards only; slice 4's review found a link fact moved on Outfitted
Jouster, legal in Historic Brawl. Checked afterwards on all 35,454 cards the bulk holds
(`~/mtg/tuner-work/cause-graph/impact/whole-bulk-check-2026-12-04/`): slice 2 moved none;
slice 3 moved one, Mad Science Fair Project ("{T}: Roll a six-sided die. On a 3 or lower,
target player adds {C}. Otherwise, that player adds one mana of any color they choose"), a
card legal in no format, whose mana link went from conditional to unconditional: the die-roll
outcome the mana link holds no fact for (row L5's gap) in a shape its predicate does not
catch. It is left, as a card no tool can reach, and listed in the backlog.
