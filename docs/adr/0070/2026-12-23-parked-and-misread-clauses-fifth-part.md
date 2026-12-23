# Parked and misread clauses, fifth part

### Merged (DATE)

Played cards that move, by family (limited): boosts 5, card draw 17, cost changes 1, counterspells 1, creature tokens' bodies 4, effect events 8, graveyard 3, life 7, mana 3, mill 1, protection 1, removal 9, silent 1, tokens 3.

A line of the parser's list (`road-parser`, the road to an honest 95) is said in words phase knows, or phase's own node is
put where its reading dropped it: 39 rows more in `data/reworded_clauses.json`, 22 in `data/misread_abilities.json`. A row
states what our words leave out (`errs`) and, where a node was put in, which (`put`: its place and its value). The rows
are written by a tool over phase's own parser, never by hand; each has its canary. Three lines of
`data/open_lines.json` are closed (Wild Slash, Runescale Stormbrood; Thorin's is opened again with its removal alone out)
and nineteen opened: Agent Maria Hill, Jolly Gerbils, Dragonlord Kolaghan (a dropped narrowing: no figure stands),
Dragonhawk (its life alone out), Grand Abolisher and Myrel (every figure stands, a floor: the lock on abilities is
missing), Aegar and Shanna (card draw out, G688), and ten whose row puts a condition in the tree no number reads, or
borrows an effect that reads the card better than it is: Critical Hit, Abyssal Harvester, Goblin Maskmaker, Dreadmaw's Ire
(every figure stands), Urabrask, Heretic Praetor (the opponent's card counted as yours), Zero Point Ballad (its return
alone out), Forge Anew, Evolving Door, Ashiok, Wicked Manipulator, Coram; and Surge of Salvation (its hexproof stands,
its prevention drops the black and red sources) and Break Out (one card, counted in the hand and in play).

Every row moves a figure of its card, or its line is opened, or it is pinned with what it does instead
(`test_every_row_is_read.py`: 11 of these rows, and 26 older ones, a list that may only shrink). An exile each opponent
makes of permanents they pick counts as many as the sentence names (Bane of Bala Ged's two, .121 as annihilator 2 reads).

A row may name one card (`only`, read by `reworded_clauses.reaches` for this table and for `open_lines.json`): Case of
the Ransacked Lab's and Wild Slash's words stand on other cards that are read rightly. No row where the old reading was
the better one: Karn, Living Legacy; Combustion Man; Gimli; Suppression Ray; Arrow Storm; Break Out; Turtles Forever;
The Great Work; See the Unwritten; Zariel, Archduke of Avernus; Thorin, Mountain-king; Outpace
Oblivion (each player's damage, not each opponent's); Timeline Culler (its warp keeps its 2 life); and five whose words
gave the lanes a fact the card does not have, or turned a line to read with an effect still missing (the second review):
Ghostfire Blade (its {1} equip is for a colorless creature alone), Mordenkainen, Urabrask, Heretic Praetor, Kaya,
Spirits' Justice's trigger, Plague of Vermin. An opened line is out at a second cast too.

A Case's "Solved" line carries the condition its Case asks (three creatures out, an empty hand, four spells in one
turn). Three creatures out and an empty hand are read turn by turn; four spells in one turn (the Ransacked Lab) at the
one condition value, HIGH: it hardly happens in limited. LOW once a Case is solved for good, HIGH where three creatures
out do not all attack.

### BEFORE ANYTHING READS THIS NUMBER

HIGH: the rows whose `errs` begins with HIGH, among them Titania's ward (a discard pays it too), the Ransacked Lab's draw. A strike at a tapped or an
attacking creature (Sonar Strike, Radiant Strike, Cut Short) reads about a plain kill's .72: how often such a target is
there is not counted. LOW: Rogues' Gallery (two colors), One Ring to Rule Them All (a bearer of power 2), Tangled Colony
(one Rat). NOTHING: the lines the backlog's block names.
