# A rule of our own parser may write the few fields that say one thing together

**2026-12-25.** The amendment "a rule may write one field over phase" (2026-12-24) left two kinds of misread sentence with
their one-card fixes: a form that stands in several fields at once, and a pattern of fewer than three cards. Both have a way
in now, and it is narrower than the door for one field.

**A form in several fields.** "For each opponent, choose up to one target creature that player controls" is one thing said:
one target of each opponent. Phase has it a choice of `controller: You`, of one, repeated for each opponent, where it gives
Dismantling Wave and Kitesail Larcenist one count and a filter of `TargetPlayer`. A line of `assembly.WRITES_OVER` may name
the other fields of its form (`beside`), and a part that another field now says (`MOVED`: the repeat). All of the fields
differ as the line names them and nothing else in the sentence does, or nothing is written.

**A line under three cards.** Three cards, each read, show that phase is wrong. One or two show it by their words and by
phase's own records, and `test_oracle_write_over.py` asks for all of it, of a form in several fields as well:

- It writes only over what phase writes for want of a better: "you", the event's object, a count of one. Never over
  `ParentTarget`, which is phase's word for "it", and never into an empty field.
- Its words decide nothing: taken off, the line changes the same cards.
- Every card that prints its words and holds its wrong form is named, as right or as misread and not yet read (`OF_FEW`).
- Two other cards, typed by phase itself, show the form it writes, and each of them comes back when the wrong form is put in.

A door that asked for two witnesses alone was tried over the pool before this one was planned: 40 of the 79 sentences it
wrote became worse. None of the 40 is written now, and each is a test.

**The first three lines.**

- One target of each opponent: Disorienting Choice, Mega Flare, Shellshock.
- "That player controls" is the player whose creatures the sentence before spoke of ("Creatures target player controls can't
  block this turn"), where that is one player it targets: Ember Gale. Phase falls back on "you" there. Nine more cards have
  the same fallback behind words our grammar does not read whole yet (Vial Smasher the Fierce, The Black Gate, Mana Web).
- "~ endures 2" is the card itself and not the creature that died (CR 701.63a): Anafenza, Unyielding Lineage.

**Gone.** The helpers `misparsed_shapes._each_opponents_choice_as_yours` and `_target_players_boards_as_yours`, with the two
regular expressions of `clause_grammar.names_that_players_not_yours`.

**What moved.** Shellshock was damage to a group of yours (1.55 of your own creatures on limited). It takes one creature of
each opponent: .684, Blaze's for the same mana (.474 on Brawl; on Commander, with three opponents, 1.23 where Blaze takes
.563), and gains the signals of removal and of a crime. For that
`deaths._link` asks what was chosen just before for damage as it did for a move; no other card's damage stands so. The three
cards of the first line are spells with a variable number of targets (`per_target_payoff`). Ember Gale moves nowhere: the
helper gave the same reading.

**What it does not reach.** Mega Flare's second sentence ("to each of the chosen creatures") is damage to a filter that names
nothing, and no arm of ours reads "damage equal to the greatest power among": its three ledger rows
`per_opponent_target_damage_dropped*` stay. Tolarian Contempt ("with a rejection counter on it") is read by no arm. Decoy
Gambit has one body for the choice and the return, and no filter to write. Surge of Zeal and Wojek Siren lack a body.

### BEFORE ANYTHING READS THIS NUMBER

- Anafenza's figure stands unread until her row of `open_lines.json` goes: then 1.316 counters on limited, where the hand
  figure of `test_links_packet_effects_4.py` is .81 deaths x .82 nontoken x 2.
