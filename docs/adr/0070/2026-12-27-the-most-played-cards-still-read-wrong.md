# The most played cards still read wrong

Eighty rows of the most played limited cards still said something the card does not (.9% of limited's nonland play). They were sorted by
the shape of the mistake, the heaviest first, and mended for every card of the shape; no card is named and no word read. Figures are
limited's, a copy seen; what is left stands in the backlog.

**Three things counted, each with its method note.** The life paid for an untapped land (`data/land_life.json`,
`life_impact.entry_payment`): players pay 3 life on .325 of the plays of a land that asks it, 2 life on .215, not each time the mana has a
use: MH3's lands -.98 life for -1.53, the shock lands -.43 for -1.02. How often a spell is kicked, by its own turn
(`data/kicked_spells.json`, `own_casts.paid`; 25 spells): Tolarian Geyser 1.13 life for .61, Tear Asunder .58 cards for .24; eight spells
whose log cannot tell the two apart keep their reading and its word. The attacks of tokens a spell makes with haste
(`data/hasty_tokens.json`, `boost_impact._as_hasty_tokens`; four spells): Midnight Mayhem 2.26 points of attacks for .99. The first two are
limited's, Brawl and Commander keep the stated readings; the attacks are carried to them, as the figure they replace was.

**A static on the card's own tokens** (`boost_impact._own_tokens`, `token_bodies._kinds_of`). A kind of several names ("Outlaws") reaches
the tokens the card makes of one of them: At Knifepoint 1.50 points for 1.07; a type the card itself chose reaches the copies it makes
(Ardyn). A tap that stood nowhere stands as a price (Group Project -1.80 points).

**X targets, and a half.** X of a cost is as many targets as the mana pays for (`how_many.x_of_the_cost`; tapping, loyalty): Icy Blast,
Lost in the Maze. Half of a player's creatures is half of each count of them (`impact._a_part_taken`; half of all permanents keeps its
reading): Rush of Dread 1.06 for .73.

**One of several outcomes.** The rows of a die's table come at the faces they cover (`boosts._die_row`,
`ability_boost_impact._by_their_rows`, CR 706.3a): Lightfoot Rogue .42 for 1.04, where three rows were one boost. The first arm of an
"instead" keeps the uses the second leaves, and both are added (`boost_impact._arms_apart`): Wakandan Royal Guard 2.27 points for 1.62,
Elder Cathar .98 for .70, whose better arm alone was read. An ability whose first use opens its other arm does the first thing only until
then (`boost_impact.before_its_other_arm`): Repeat Offender suspects .41 times for .59. What another player turns down is one question, not
the offer and then the condition (`outcomes.turned_down`, CR 608.2d): Braids's Frightful Return III .43 cards and .85 life.

**What a line waits for.** A life above its start is counted by turn (`having.life_above_the_start`): Elenda .17 points for 1.38 (off
limited the one condition value). A counter on the next creature cast waits for one (`boosts._of_the_next_creature`): Summon: Fenrir .47
counters for 1.18; an ability you activate is kept for such a turn and reads as before. A chapter that sets a trigger up ("whenever a
creature you control enters this turn") shares one line of the log with it, so such a line is read by its kind, not by the log's count
(`own_counts._waited_for`): Thunder of Unity 1.6 life for 3.4, The Last Ronin .9 counters for 1.8, four more Sagas. "As long as it has four
or more +1/+1 counters" is read by the counters the card's own lines put there (`boost_impact.grown_to_it`; LOW, other cards put them too):
Vadmir .99 points for 2.27, Warden of the Inner Sky 4.05 for 5.0. The card a hideaway sets aside waits for the condition of the ability
that plays it, met once while the permanent is out (`gates.PLAYED_LATER`, CR 607.2a; LOW, the card's own tokens uncounted): Rabble Rousing
.02 cards for .99. A death trigger the card gives itself waits for its own death (`reads.is_its_own_end`): Oculus Whelp .27 for .48, and it
is not counted as often as it was given (`own_counts._given_to_itself`): Thief of Existence .36 cards, unread before. A win that waits for
the one opponent to lose is no win more (`effect_events_impact.WON_ALREADY`, CR 104.2a).

**All but one permanent is no kind.** "Target creature other than enchanted creature" leaves out one, as "another" does, not half of a side
(`deaths.ALL_BUT_ITS_HOST`): Secret Invasion .48 for .26. An edict that spares the creature its card is on takes a second one, at the
counted share (`impact._edict_takes`): Sporogenic Infection .87 for .95.

Two words were added for what stays an estimate (`errs`: a life of its own, a card set aside).
