## Amendment, 2026-11-30: the mana number (E21)

The mana family gets its number, the sister of the removal number, built on the same
`Board` and the same conservative rule. `links/mana_impact.py`: `mana_made(card, board)`
is the extra mana a card is expected to give its controller over a game beyond their land
drops, the best of its `ManaLink`s (`link_mana`). Nothing reads it yet: the ramp row and
Dan's three conditions on it (net mana, lands in the land row, main-phase mana) come next,
and the links carry the facts those conditions need (`restricted`, `lasts`).

By kind. A ritual gives its net mana once, in the share of games that reach its turn. A
rock or a mana creature gives its mana each of your turns it is out: a creature's own {T}
waits out summoning sickness (CR 302.6), a permanent that enters tapped waits a turn, and
a trigger at your upkeep, draw step or first main phase starts the turn after the cast. A
land put onto the battlefield is one mana each later turn, less any land the same use
gives up (Harrow; Lotus Field; a fetch land is worth nothing, it replaces itself). A
Treasure is its mana once. A cost paid in counters lasts as long as the counters. A
trigger on the card's own death waits for it to die. A face reached only by transforming
counts once (the conservative rule's reading; confirmed by Dan's decision, 2026-11-30).

Dan's decisions of 2026-11-30, each asked with its costed alternatives:

- **An extra land play** is the next land drop played early: one mana for two turns
  (stated), on the measured share of turns a player has a spare land (all of them on turn
  one, half on turn four, an eighth by turn nine). A second extra play needs a second
  spare land. Exploration 6.3 on the Commander board, where "a land for the rest of the
  game" gave 13.0.
- **A trigger on a player drawing** has a rate from the rules: each player draws in their
  draw step (CR 504.1). Where an opponent may pay to stop it, half do (the board's stated
  share for another player's choice). Smothering Tithe 7.3. A trigger on a player's second
  card a turn has no such rate and counts once.
- **A count the board carries is read; another is one, once.** An opponent's artifacts,
  enchantments, lands and creatures are measured from the engine's games, summed over
  opponents at the turn of use (Dockside Extortionist 0.7 on its second turn: the engine's
  precon tables hold few artifacts that early). A count of one creature type of yours is
  half your creatures (stated).
- **An Aura that adds mana to the land it enchants is yours**: where the card's controller
  chooses the object a benefit lands on, it is their own. Counted over the Aura's stay,
  and only for what the land could not already tap for (Wild Growth 6.2; Abundant Growth
  0). An Aura that answers the permanent it enchants is no mana of yours.
- **A sacrifice for mana, or to fetch a land,** is used at half the rate creatures arrive
  (stated: you feed it spare bodies, not the standing board). Ashnod's Altar 7.6.
- **Each kind stays on its own measured curve.** Still in play ten turns on: a land 99%
  (by count, so a cracked fetch land is no loss), a mana rock 58% (14 cards), a mana
  creature 35% (27 cards), against the 36% and 18% of every noncreature permanent and
  every creature. The removal number's curves are untouched.

Measured against real play (E21, `~/mtg/tuner-work/cause-graph/e21-mana-number.md`,
scripts `impact/mana_measured.py` and `mana_compare.py`): 2.4 million casts over six
17Lands sets, each card against casts of the same mana value on the same turn that make
no mana, on the one quantity every kind shares, mana spent beyond lands played. The number
orders cards (rank +0.57 over 124 card-sets) and predicts more than players were seen to
spend: land ramp 2.4 times, rocks 3.1, mana creatures 2.4, Treasure makers 1.3, one-shot
mana 1.2. Spent mana is a floor on mana available, so some of the gap is expected; how
much is not known, and no row may read the number as an absolute until that is settled.

Three independent passes found what the build missed, as the sixth amendment says they
would. The first comparison scored land ramp on a yardstick of its own and called it
right; the land a card gives up was not subtracted, then subtracted where another clause
loses it; phase's "any number" was read as an amount (Fastbond at 1,562); a land's stay
counted a cracked fetch land as lost; the rock curve inherited the empty last turn of a
game that ends on the opponent's turn. The last sample: 4 wrong of the 60 highest nonland
numbers, 2 of 50 at random, none of 40 staples, and the lands right after two more
rounds. The single cards left are in the backlog under "The mana number".

Two faults the passes found reach the removal number on main and are not fixed here: its
survival tables keep that empty last turn (a creature still out after five turns reads
33% where 36% is measured), and a repeatable trigger at your upkeep counts the turn its
card is cast (28 cards, a quarter high). This change moves three removal numbers, each an
"otherwise" branch hanging on a flip, a vote or an opponent's choice and now read as
conditional (Plasma Caster, Jalum Grifter, Vault 11: Voter's Dilemma).
