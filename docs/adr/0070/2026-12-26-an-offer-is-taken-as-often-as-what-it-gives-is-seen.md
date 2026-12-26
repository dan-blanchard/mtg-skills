# An offer is taken as often as what it gives is seen, and a size nobody counted is no "no" (2026-12-26)

Three faults of the last looks, each worked by hand on the card first.

**The share of an offer that is taken** ("you may sacrifice another creature. If you do, draw a card";
`accepted` in `data/own_counts.json`). 34 lines whose taking no "when you do" tells (CR 603.12) read it by "a
permanent of the asked kind gone that turn", which was called the most it can be. It was the least: a basic land
given up for another of its name, a card that came back and was played again and the kind of a token are not
in the log's lists. The share is now read from WHAT THE TAKEN OFFER DOES: the own turns with one use that show
it, less the like turns of the same games without a use (same own turn, attackers and other spells), over what
is left. How it is counted, and the control on the lines whose taking the log does tell, are in the
method note (`docs/dev/methods/a-cards-own-counts-in-limited.md`): the outcome says the same within a tenth on 10
of the 12 lines it can be asked of; the two it does not are Outlaws of Thunder Junction's, whose log leaves
the "when you do" out.

| card (limited) | taken, was | is | figure, was | is |
|---|---|---|---|---|
| Vampire Gourmand | .35 | .63 | .52 cards | .95 |
| West Wind Avatar | .34 | .84 | .96 life | 2.40 |
| Larval Scoutlander | .08 | .98 | .09 mana had a use | 1.00 |
| Swarm Culler | .36 | .58 | .35 cards | .56 |
| Stockpiling Celebrant | .65 | .87 | .25 cards | .33 |
| Disturbing Mirth | .62 | .95 | 1.05 cards | 1.60 |
| Benthic Criminologists | .08 | .44 | .08 cards | .48 |
| The Goose Mother | .01 | .69 | .00 cards | .39 |
| Scavenger's Talent (asks for three permanents) | .49 | .28 | .47 creatures back | .27 |

Six lines do what no list shows (a counter, a boost, a surveil). They take the pooled share of the counted lines
that are offered again and again and give up the same kind of thing (`accepted_from: carried`); three keep the
least it can be (`at least`). The sheet says both (`own_counts.said`). 26 of limited's 7,226 cards move, all
of them of the 34.

**A size nobody counted is no "no".** A repeating source whose damage or -N is a count that can be none, and
that no file holds, has no figure (ruling G795 (4)) and its sheet says so. Five reads took that none as "does
nothing": the removal row, its floor in events and the wipe row (`links/labels.py`), a need page's order and
a commander's kills gained (`need_reads.py`), and the deck's own deaths (`_tuner/issues.py`). Asked whether a card
removes, or which of two removes more, the size is ONE again (`impact.as_a_label`,
`Board.size_unread_at`), as before the ruling. The figure stays none. On Commander Alibou, Ancient Witness, The War
Doctor, Goblin Charbelcher, Catti-brie of Mithral Hall, Ral, Izzet Viceroy, Archery Training, Torture
Chamber, Hankyu, Voodoo Doll, Magmatic Core and Kjeldoran Javelineer count as removal again; on Brawl these and
eleven more (Narset of the Ancient Way, Sorin of House Markov, Vish Kal, Blood Arbiter, Ben-Ben, Akki Hermit,
Cinder Seer, Nightshade Seer, Painbringer, Freyalise Supplicant, Molten Hydra, Sunflare Shaman and Niv-Mizzet,
Guildpact). Bloodthirsty Ogre stays out: its line asks for a Demon, whose share is counted by now. No
signal, preset or job score moves: they read what a link does, never its figure.

**A counter that other cards set off, below its own count.** The boosts read no line's own count yet. Where
the holders' own count of such a line is above the average deck's rate it is read at, the sheet says LOW with both
numbers (`own_counts.read_low`): Bloodbriar .51 permanents given up a copy, read at .14. No figure moves.
