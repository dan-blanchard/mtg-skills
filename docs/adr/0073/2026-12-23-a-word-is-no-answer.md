# A word is no answer (2026-12-23)

Since "silent clauses" (ADR-0070's amendment of that title) a line was READ where every effect its tree types was
answered for, and a link of the answering family answered even when all it carried was a word ("unsized: ...").
That made the meter too kind. The owner wants a line to count as read only when every effect on it has a figure, a
learned kind or a named carrier.

## What a line needs to count as read

An effect beside a counted one is answered by one of these, and by nothing else (G745):

1. a figure of the answering family on that line, whatever its status;
2. a zero that is the number's own answer (`ability_classes.ZERO_ANSWERS`, the quick ones among them);
3. a learned kind whose `reads` names the effect, or that hands the effect out (`data/learned_lines.json`);
4. a word of the closed list `answers.CLOSED`, and only where its carrier stands on the card:

| word | carrier |
|---|---|
| the land drop | none: the meter's own line for lands |
| the card's own end | none: its stay |
| its Aura ends the creature; the mana ability left on a creature its Aura ended | a sized removal link |
| the creature its own ability put there goes again | a sized arrival link |
| a permanent of yours given up | the part `yours: paid` |
| its price is read, its effect is not | the part "cards given up" |
| no use over a game | the second cast's own figure of that family |

Since 2026-12-24 (ADR-0070's amendment "damage to a battle, and a word beside a figure") another word BESIDE such a figure leaves its
effect open as well, unless another family's figure carries it.

The list may only shrink; `test_links_word_answers.py` pins it. A step of a line, a fold, the cost that is spent and
the events family's rule are unchanged: its links answer as they did, and it still asks "which effects has no family
a link for" by the old rule (`ability_classes.Rules.words_answer`), so no number moves. Six learned kinds that were
their line's whole worth, and answered by a word, now name the effect in `reads` (moves-equipment,
back-no-creature, narrow-mana, turn-reach, N9, a granted trigger).

A card's row carries `figured` (the carriers its figures show) only where a word asks for one. The coverage output
lists under each SILENT line the ten heaviest "effect | word".

## Before and after

Nonland, by play (READ before to after; SILENT alone):

- limited (6,832 cards): 97.6 (6,162 read) to 94.6 (5,940); SILENT 0.3 to 3.4.
- the played pool on Brawl (11,142): 80.5 (8,565) to 77.5 (8,210); SILENT 1.7 to 4.6.
- the whole bulk (34,218): 70.7 (24,204) to 68.3 (23,384); SILENT 2.3 to 4.7.

Lands: limited 99.0 to 98.8, Brawl 91.9 to 90.6, the whole bulk 76.5 to 75.3.

No number and no learned line of any card of limited's pool moves, on the limited or the Brawl board (7,226 cards);
the readout's list of what is not read gains the newly silent effects (246 cards on limited, 249 on Brawl).

A bite's pump is not on the list: the removal number reads what the bite kills and never the pump before it. It is on
the work list, with a Spawn's mana, haste given as creatures come, and a counted boost's count.
