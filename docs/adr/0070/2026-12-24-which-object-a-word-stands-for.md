# Which object or player a word stands for, in our own parser

**2026-12-24.** Nineteen fixes on thirteen cards each knew one card, because phase had put another object where the card
says "it", "that creature" or "that player", had no word for one target of each player, or parked a target with the group it
opens. Three patterns of `_card_ir/oracle/` read those sentences. What they may write over phase is still one field (the
amendment "a rule may write one field over phase"), and that decides which of the nineteen are gone.

**1. The object (`context.py`).**

- "That creature" is never the card itself: the object the condition or the instruction before named is meant.
- "When this Aura enters, if enchanted creature is red, tap it": "it" is the enchanted creature. The rules do not say so: it
  is OUR OWN DECISION, on Ray of Frost, Howl of the Hunt and Volition Reins. The card calls itself "this Aura" in the same
  sentence.
- "That player" is the one player the words chose, by phase's number for the choice; nobody where a second was named.
- "When you do, " is a trigger of its own (CR 603.12). "When that creature dies [leaves the battlefield] this turn, " waits
  (CR 603.7a), and the instruction behind it may name the card.
- Two new lines of `assembly.WRITES_OVER`: a new "target ..." phase took for the one before (four cards), and the card
  itself sacrificed where phase sacrifices the creature (three cards).

**2. One target of each player (`sequence._PER_PLAYER`, `imperative.for_each`).** "Choose [up to one] target <kind>" is an
instruction, phase's `TargetOnly`, numbered by its place among the instructions (a chosen player's number is another).
Behind "for each player, " it is counted by the players, on a filter of `TargetPlayer`: the form of Kitesail Larcenist and
Afterlife from the Loam. A clause begins with that head, or a parked sentence of the form has no place. "For any number of
opponents" may be none (CR 107.1c).

**3. A target and its group (`oracle_target.with_a_group`).** "Target creature and each other creature that shares a color
[a creature type] with it": a body on the target, one on the group, as phase writes Cleansing Beam. For Brightflame two
smaller pieces came with it. X is what was paid, where the cost has {X} and the words do not say what else it is (CR
107.3a), and only as an instruction's own number: phase writes the X of a boost in two other forms. An ability word in front
says nothing (CR 207.2c).

**What it does not reach, and why.** Phase repeats "for each opponent, choose up to one target ..." as a choice of YOURS, of
one: whose, how many and the repeat are three fields (Disorienting Choice, Mega Flare, Shellshock, Tolarian Contempt;
Windgrace's Judgment has two and a parked head). Surge of Zeal and Wojek Siren lack the whole body of the group. Ember Gale,
Mogg Assassin and Anafenza, Unyielding Lineage are one card each to their line, where a line wants three. Their helpers and
ledger rows stay. A door for a form that stands in several fields at once would be a decision of its own.

**A number the first pattern showed wrong.** Typed rightly, Ray of Frost taps the creature it is on, "if enchanted creature
is red", and the taps and locks families took every cast for a tap: `tap_impact.bearer_tapped` never asked the tap's own
condition. It does now: the one condition value (.7), and of the rest the chance the Aura is put on a creature that is
tapped already (.636 on limited). Ray of Frost keeps a creature down 2.08 untap steps there, not 2.33; five Auras that read
so before (So Shiny, Unquenchable Thirst, Locked in the Cemetery, Weakstone's Subjugation, Marooned) come down with it. HIGH
for a color: a red creature is there to pick on about .4 of the casts, and the one condition value takes .7.

**What else moved.** Seven of the fourteen cards change a figure. Rankle's edict is Fleshbag Marauder's (.84 on limited) and
its discard its cast share. Chandra's Flame Wave takes one player's creatures (1.025, Cave-In's for the same mana) and two
life a cast. Brightflame was a sweep of all creatures (.848); its target is Volcanic Geyser's at Brightflame's cost (.597).
Runesword sacrifices itself, an artifact, and no longer a creature of yours. Stunning Shot taps what Freeze in Place taps
(.782). Volition Reins untaps under a condition (.385).

**Gone.** The ledger rows `aura_untap_back_reference_unbound` and `target_and_mass_damage_read_as_sweep` (with its two
twins).

### BEFORE ANYTHING READS THIS NUMBER

- Brightflame reads LOW: the group's creatures are a link of their own, and `impact.impact` takes the largest link of an
  ability, never their sum. Cleansing Beam, which phase reads itself, stands the same.
- Heart Wolf and Kjeldoran Elite Guard read HIGH (.795 of a creature of yours lost on limited, moved by nothing here): the
  leave family takes a sacrifice that waits for another creature's leaving as one that always comes. Kjeldoran Guard, which
  phase reads itself, stands the same.
- What Guff Rewrites History and Vaevictis Asmadi, the Dire take has no figure: the choice is read, and the sentence behind
  it is parked (Guff) or not counted (Vaevictis).
