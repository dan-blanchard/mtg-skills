# Boosts by a count and by a narrowing (`road-boost-counts`)

### Merged (DATE)

Cards that move, on the played pool and limited's together: boosts 28 (21 gain a figure); life 1 (Valley Rotcaller);
second cast 1 (Mightform Harmonizer). Removal and tokens do not move. Counted from the census of the Brawl and
Commander pool and the review's run of the limited cards it lacks, less Thrakkus the Butcher, opened in the fix round.

A long tail of boosts gave no figure because one count was "unread", while the count was in a pinned file or was
the sum of two that are. No file was counted again; no measured input moved.

1. **A choice of creature types no file counts as one kind** ("target Bear, Spider, or Wolf": Mirkwood):
   `having.type_arms`. The chance of one is the types apart from each other, `1 - (1 - a)(1 - b)(1 - c)`; the share of
   your creatures is their sum. A choice the files do count ("a Goblin or Orc") keeps its count; "a Squirrel or Food"
   is no choice of creature types and stays unread.
2. **Creatures of several types that entered this turn** (Oakhollow Village) and **tapped creatures you control**
   (Aang and La: your counted attackers) join `boost_impact._state_share` (row NB.3).
3. **Enchanted creatures, on a card that brings its own Aura** (Syr Armont's Role): the average deck's Auras and the
   one it brings. An Equipment it makes is still left unread (equipped at a cost, at a turn no count gives).
4. **Creatures of the chosen colour** (Heraldic Banner): one of a deck's two colours, half of your creatures (row R7.2).
5. **A doubled power, or power and toughness, until end of turn** (CR 701.10b: "+X/+0, where X is that creature's
   power"): a pump counted by the creature's power: its printed one on itself, your average creature's on another
   (`how_many.POWER`). The link says `counted`, no longer `multiplied`; a doubling of COUNTERS is as it was.
6. **"Whenever you fully unlock a Room"** (eerie's second half): an event row of its own, `unlocks` (row R7.1): the
   growth of the counted Rooms in play, one turn later, at the one condition value.
7. **The two events of one eerie line add** ("whenever an enchantment you control enters and whenever you fully unlock
   a Room": Erratic Apparition, Cult Healer, Dashing Bloodsucker): two triggers that do the same thing, one of them the
   unlock, both read by rule, are two sets of uses (`ability_boost_impact._events_added`); every other pair of triggers
   with no rate keeps the best of the two.

Thrakkus the Butcher's line is opened (`data/open_lines.json`): counting a card in a group of its own type moves more
than ten cards (the lords that do not say "other"), and left out of "each Dragon you control" the figure is wrong.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: Syr Armont's own Role is read on every turn Syr Armont is out, though it goes with its creature.
- HIGH: tapped creatures are read as the attackers, a vigilant one among them.
- HIGH: a land's own ability is read at a nonland permanent's rate (G688): Mirkwood is used from own turn 4 on, though
  {2}{B}{G} and its own {T} ask five lands; the land given up and the mana are not charged.
- LOW: a creature you choose to double is your largest, not your average one; a second doubling in a turn adds the same
  again, not twice as much.
- LOW: on Brawl and Commander the chosen colour is still half, though Caged Sun is played in decks of one colour.
- LOW: a creature card whose group of its own type does not say "other" (a lord) is not counted as always there.
- LOW: a choice of types is read over the average deck of the sets that play each type, never a deck built round
  them; two or more of a choice are read as two of ONE of its types.
- LOW: the chosen colour is the commoner one; a doubled toughness reads the power; a counter on the doubled creature
  is unread.
- EITHER: how often a Room's second door opens is stated.
- NOTHING: War-Trained Slasher (its attack on a BATTLE is no condition the tree's reader knows: the line is opened); a
  shrink of power by an Aura, fixed or counted (Spontaneous Mutation, Disturbing Conversion, Song of Stupefaction);
  a reach grant (Longshot Squad); face-down creatures' share (Secret Plans); a dungeon completed (Cloister Gargoyle).
