# What an amount counts, what is done for each of several, and what deals the damage

**2026-12-24.** Eleven one-card fixes stood where phase left an amount, a repeated instruction or a source of damage unread. Our
parser now reads those sentences by their patterns, in phase's own typed form: `_card_ir/oracle/oracle_quantity.py` (new), and
arms of `oracle_effect/sequence.py`, `token.py` and `imperative.py`. Sixteen cards more are read whole, and the four fixes of
Candlekeep Inspiration and Become Brutes are gone.

**What it reads now.** Behind "where X is", "equal to" and "for each": objects and cards by kind, zone and keyword; two zones
together; the colors of a group; the size of the card itself, of the target, and of what the cost or the instruction before
took ("tapped this way", "returned this way"); the damage dealt to someone this turn; how often it was kicked; each of these
twice, three times or with a number added. "For each of those creatures, ..." behind an instruction that acted on several. A Role
and what it is attached to, and a token an object's controller creates. Damage that the object named before, or the event's,
deals, and damage to a player chosen for it, alone or beside a planeswalker.

**The decisions in it** (the choices below are ours, where the rules leave a form open):

- **Whose "its power" is.** Behind "~ deals damage equal to" it is that of what deals the damage; behind "where X is" that of
  the target the sentence boosts. Where two objects were named the word stays unread.
- **"For each of those" is phase's `repeat_for` over the size of the set**, done all at once, and the instruction's object is
  the one of them whose turn it is (`ParentTarget`). An instruction that chooses a target of its own is not read behind it.
- **The "this turn" at the end of an amount is the amount's.** Phase takes it for how long the instruction lasts; our reading of
  the whole sentence takes that duration away.
- **A form is written only where a record of phase's own shows it in that kind of field.** The difference between two powers as the
  value of a boost (Spry and Mighty) has none and would not load; what a creature devoured (Voracious Dragon) has no form at all.
- **What phase cannot name as a source of damage stays unread**: a creature that became blocked (Laccolith Rig), the Army an
  instruction amassed (Widespread Brutality).
- **A misread seen on one card gets no line of `assembly.WRITES_OVER`.** Phase loses what deals the damage on Goblin Tinkerer
  alone; on Crush Underfoot and Spirit Flare it loses the second target too, and a line writes one field.

**What reads it.** A size counted over the cards in exile and handed out for the turn is one more look at the exile as a
resource: `lanes/card_advantage._exile_matters` reads every static node an ability holds, not a static ability's own alone. Of the
whole pool one card moves by it, Candlekeep Inspiration, whose signal had come from its bridge.

**Fixes that stay**, each for the reason above or because another part of its sentence is still unread: Spry and Mighty, Voracious
Dragon, Widespread Brutality; Death's Approach (a count over the graveyard of the creature's controller); Dark Salvation (phase drops
the token instruction and parks nothing); Dead Reckoning (phase aims the damage at the wrong creature); Kaboom! (three instructions
for each target).

### BEFORE ANYTHING READS THIS NUMBER

No number code changed; five cards of the pools have figures they lacked, each the right way and most of them low, because the
families count one of what the card counts by its X:

- Tangled Colony and Notorious Throng: one token each time, where X is the damage dealt.
- Soul of Emancipation: one Angel, where each of up to three permanents destroyed gives its controller one. Its line therefore stays
  open in `data/open_lines.json` until a token made for each of several is counted as often as it is made.
- Bounding Felidar: one life an attack, where it is one for each creature that got a counter.
- Become Brutes: the Role's boost close to one creature's, where it has two targets; its haste is still said unread.
- Notorious Throng's extra turn is HIGH: the family's stated share for a cost one may choose stands for a prowl cost that asks for
  a Rogue's combat damage and six mana.
- Deathforge Shaman: twice the kicks the board pays for.
