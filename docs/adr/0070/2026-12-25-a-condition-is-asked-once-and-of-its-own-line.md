# A condition is asked once, and of its own line

Shapes a line-by-line read of limited's cards found out by half or more, each mended at its one place. Tests:
`test_links_conditions_once.py`, `test_links_left_numbers_3.py`.

**What stands on the way.** A link waits for the conditions between its line's event and its OWN instruction (`gates._on_its_way`,
in place of `_of_its_sentence`): the line's, its sentence's, and those of the offer an "if you do" asks. A later sentence's are none
of them ("create a Cat if you gained life. Then if you have the city's blessing, ...").

**An offer is no condition.** Your own "you may" is a free choice (ruling G62; CR 608.2d), what it gives up is a price, so "if you
do" after "if you control a Raccoon, you may discard a card" asks the Raccoon and the card to give up, each at its counted share:
Take Out the Trash and Force Away drew .7 of that. The same holds for a mode picked as the permanent entered, for "a target"
beside what the target must be, and for the half of "artifact or creature" a target choice settles (Pizza Face).

**A counted part keeps its count.** Beside a part nobody counts, the counted share is taken AND the general .7 for the rest; the
whole line read .7 before (The Black Arrow, Scavenger's Talent). So with a token maker held to one use (`token_counts.
once_if_uncounted`: Zimone, All-Questioning .59 -> .50, Glimmer Seeker .36 -> .24), a price beside a counted condition (Death-Priest
of Myrkul .54 -> .38 Skeletons, the {1} at .7; row R2T.G9) and an effect event (Mendicant Core, Guidelight .43 -> .04 copies).

**Counted whole, a repeating line repeats.** The one use a line is held to stands for a condition nobody counts; where files count
all of it the line goes off on each of its turns at that share (recruits, max speed, Tragedy Feaster). A line that gives up a
creature stays held: nothing counts how often its player does. "If you gained life this turn" on a creature with lifelink adds the
turns its own attack gains some (CR 702.15b): HIGH for a small body that seldom gets to attack.
A line whose own condition alone stands before the card's leaving goes off once (`reads.once_with_its_removal`): Fblthp, Impossibly
Lost draws two cards and is shuffled away; Tellah, Great Sage's draw at four mana comes again, the sacrifice asks eight.

**What waits each turn and is used once** ("at the beginning of your end step, if ...") is charged with the chance that its
condition was EVER met while its card was out, not with its share on the turn of the cast (`gates.met_first`, asked by
`gates._over_its_turns`, `by_turn`, `cut` and the effect events). What happens in a turn (a death, a gain, an attack) is asked anew
each turn, at a step of every player's twice a round; what stands (a graveyard, a level, a permanent) is there as often as it ever
was, LOW: it comes and goes. A creature that came this turn has not attacked (CR 302.6). Moved on limited: Pizza Face, Gastromancer
2.52 -> 4.55 points (.19 -> .33 bodies made; the logs list his trigger 1.10 times a copy), Slumbering Cerberus .15 -> .59 untaps
(.94 at most), Glimmer Seeker .15 -> .23 cards, Scavenger's Talent .105 -> .14 creatures back, Golbez, Crystal Collector .07 -> .13
life, Oversold Cemetery .05 -> .12 cards; Corpses of the Lost reads its own return at .69 for the general .7. A body made face down
at each such step whose condition files count whole repeats as every other line does: Defiant Survivor .21 -> .59 (the logs: .59).
What a step's line does beside its card's own removal under the same condition is done once (`reads._gone_the_first_time`): Eye of
Jace's 2 life at seven cards in the graveyard, .90 -> .29 on Brawl.

**"Activate only if ..."** (CR 602.1b) stands before every instruction of its ability, so whichever family reads one asks it, by the
reader of any other condition (`gates._way_to`, `unit_gates`), once. An ability used again and again is used on the turns its mana
is there, each at that turn's share: the general .7 held it to one use, on the first of them. One that gives its own card up, or may be
used only once, waits: its player keeps it until the condition is met while the mana is there (`gates.waits_to_be_used`, a card in
the graveyard for the rest of the game). In the logged decks that play the three lands, on the turns they lie there with the mana,
a creature with toughness 4 or greater stands on .38 .44 .49 .51 .54 of turns 5 to 9, a legendary creature on .33 .44 .48 .51 .53 of
turns 4 to 8, two attack on .18 .30 .35 .37 .38: by hand .22, .17 and .24 cards. Read: Baxter Building .305 -> .205, Rivendell .241
-> .151, Minas Tirith .482 -> .163 (LOW: every deck's attacks, not those of the decks that play it); Avishkar Raceway .099 -> .025,
Bonders' Enclave .397 -> .204, the five Surveyors .29 -> .08 to .11, Starting Column .670 -> .188, Hour of Victory .536 -> .150, Gas
Guzzler .601 -> .123, Cephalid Coliseum .081 -> .118 and Thought Shucker .073 -> .166 cards, Potioner's Trove 1.07 -> 1.59 life,
Barbarian Ring .169 -> .078 creatures. What no file counts keeps the general value and says HIGH (`errs.TO_USE`: Lilypad Village,
Blitzball, Bonecache Overseer).

**Two mends to these.** An ability that repeats waits for its "activate only if" too (`gates.cut`): nobody can begin to activate
it on another turn (CR 602.5), so its player picks one that allows it; the figures above for such a line were each turn's share
alone. What makes mana, a Treasure too, is still taken turn by turn. Read on limited: Minas Tirith .163 -> .345, Potioner's Trove
1.59 -> 2.50 life, Baxter Building .205 -> .22, Bonders' Enclave .204 -> .225, Rivendell .151 -> .164. The two lands stay low: how
often such a land is used at all is not counted, and their note says LOW (row R2E.large_creature.j2). And permanents paid as a line
resolves ("you may sacrifice three other nonland permanents. If you do", CR 118.12) hold back what repeats, as a creature given up
does: Scavenger's Talent's creature deaths stay .578, not 3.52.

**What rightly keeps both** a counted share and the general value: a payment of mana nobody counts, another player's choice, a
whole hand given up.

**One effect on both arms** of an "if you do" or an "otherwise" asks nothing (`draws._on_both_arms`): Omnath, Locus of All puts the
top card into your hand whether its player shows it or not, on every one of their first main phases. Its three mana ask that card's
coloured symbols: .0265 of limited's nonland cards show three or more (`data/coloured_symbols.json`; a split card's cost is both
halves', CR 709.4b), and a land shows none: .47 -> .07 mana made. Of limited's cards only Omnath prints it so.

**Which way two readings err.** An opponent with more lands as a card enters is LOW, no longer HIGH: the logs list the trigger of five
such cards on .50 to .56 of their casts, the mix says .28 (Claim Jumper; row R2E.lands.j2). Life you lose in a turn is LOW, now said:
Lunar Convocation's own line pays 2 life (row R2E.lost.j2).

**When a card set aside can be played.** A PAID "you may play that card" whose moment phase left out of the tree is no play as the
ability resolves (a land is played only in a main phase, CR 305.1): the longer window's stated share (`draws._window_left_out`:
Summon: Brynhildr; LOW where it lasts longer).

**The card's own other half.** A condition an Adventure asks LATER ("for as long as they remain exiled, you may play them if you
control a Wizard") is met by the card's own creature, cast from exile after it (CR 716.3d): the counted share of copies with both
halves cast, still there a turn later, beside the average deck's (`gates._its_other_half`: Gandalf, Goblins' Bane).

**What another player's pick leaves.** "Search for up to three cards and exile them. An opponent chooses one ... You may cast the
other cards": two cards (`draws._left_of_a_search`: Emergent Ultimatum).

**A third card drawn in a turn** (or a later one) is counted on own turns (`board_counts.json`'s `drawn`; `how_often.nth_draw`): .02
on turn 3, .06 from turn 7, where the ladder's .1 stood (LOW: a draw on another player's turn is in no count). Mindless
Conscription reads it. Sneaky Snacker's .32 returns stay: they are the card's own logged returns (`returns.json`), .42 of the games
it was cast in, by decks that draw more than the average one.
