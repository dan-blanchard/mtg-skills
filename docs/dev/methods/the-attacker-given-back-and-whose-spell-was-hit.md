---
title: The attacker a sneak gives back, whose spells an off-turn punisher hits, and the token a woken land's attack leaves
files:
  - mtg-utils/src/mtg_utils/data/sneak_and_off_turn.json
kind: measured
script: outside the repo, impact/mend-judged-top-does/write_data.py over the three counts beside it (returned_power.py, hits_by_whose_turn.py, den_goblins.py)
sha256:
  - 918d6174f2639d8f3f5ecbf0647cef810b81289e53fb47c18a6148eac986f51e
---

## WHAT IT DOES

Three counts over limited's recorded games, the recorder's own casts and copies. `given_back`: the printed power of the unblocked
attacker returned to its owner's hand to pay a sneak cost (CR 702.190a), a sneak cast, over 58,454 casts of TMT: found in the hand at
the turn's end, cast again the same turn, or a token gone. `off_turn`: of the hits of "whenever a player casts a spell, if it's not
their turn, this creature deals 4 damage to them", how many fell on the opponent and how many on the card's own controller, a card
(Scytheclaw Raptor on LCI and PIO, Adrenaline Jockey on DFT). `turn_events.given_back` reads the first for a sneaked creature's
arrival attack and a sneaked spell's attacking tokens, `turn_events.off_turn` the second for the two halves of such a line. The second
serves the card it was counted on and no other. `woken_attack`: a land its own ability makes a creature until end of turn, whose attack
makes a creature token (Den of the Bugbear, the one card of the kind): the tokens more that stand at the turn's end, a use of the
ability, over 1,846 uses of AFR (.64; the land attacked after .85 of them; .003 on its turns with no use).
`turn_events.woken_attack` reads it for that token's body, in the place of a stated half.

## WHY NOTHING WE HAVE CAN DO IT

Searched: attacker, attack_power, given back, returned, sneak, off turn, whose turn, animated land, token of an attack. `turn_events.json` holds the mean attacker of a
turn (1.9 to 2.5 power), and the one given back is chosen small; `cheaper_casts.json` holds how often a card is sneaked and the mana
value, not the power, of what comes back; `own_counts.json` holds a line's uses a copy with both players' spells in one figure, and the uses of the land's ability but not
whether it then attacked.

## WHAT THE OWNER SAID ABOUT IT

Counted before stated, and re-derived by someone who had not seen it: the reviewer of the slice before counted both first (1.37 power
over 21,396 casts; 36% and 43% on the controller), and the counts in the file were made and written down before that review was opened.
They agree within 1%. The land's tokens: .69 a turn with a use by the reviewer, .68 here on the same turns, .64 a use once the turns
with another maker of that token are left out. A figure is read only for the kind of card it was counted on (2026-12-16). No column that says who won is read.

## HOW IT ENDS

A count of the same three questions over more sets replaces the file. A new card with the off-turn line is a row more; until then it
keeps the word that its own half is not counted.
