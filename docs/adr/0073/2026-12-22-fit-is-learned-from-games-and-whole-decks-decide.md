## Amendment, 2026-12-22: fit is learned from games, and whole decks decide

The owner's decisions 173 to 198 (two grillings of the same day, each confirmed whole). They change steps 3 to 6 of
[limited switches first](2026-12-21-limited-switches-first.md) and points 1 and 3 of this ADR.

**Why.** The metric is the chance of winning with the particular set of cards in a deck, all together. The work had drifted to
single cards: every number built since ADR-0070 is a card's strength, limited was to switch on strength alone, and its test asked
whether single added cards win more when drawn, which cannot say that a better deck was built. The first form of fit, plan value,
was computed (a deck's matching casts or deaths less the average deck's, at the payoff's own number); on 20 Brawl decks it added
nothing (+0.0006 where +0.03 was asked) and was paused.

| what | decided |
|---|---|
| the judge of limited's switch | REAL WHOLE DECKS: those our model scores higher must win more, between players of like long-run win rate and rank, and between two versions of one player's deck from one draft; single-card checks stay as diagnosis |
| what fit is worth | learned from games, ONE WORTH A KIND of pairing: how much more often a deck wins when both halves show up than the two cards explain on their own |
| which kinds | all the themes the tuner tracks at once, and the waits they lack; each must hold on sets left out of the learning |
| deck shape | part of fit: what one more six-drop, creature or removal spell is worth given what the deck has; the fixed land, creature and curve limits stay as guard rails until it proves itself |
| negative fit | only for clashes named before any result is read; a kind meant to help never goes below zero, and one that games say hurts is shown to the owner |
| when | now, beside the coverage work: the measurement needs no more coverage |
| the switch | strength alone and strength plus fit each face today's builder ONCE, on the thirteen unopened sets; the better one switches if its decks lose no more than HALF A POINT of win rate to today's builder's; a test too blurry to say so is no pass |
| if pairings show nothing in limited | limited switches on strength and whatever shape adds; pairings are tried again on Brawl's real lists |
| whose games | every player of 100 or more recorded games; then stronger against weaker, by long-run win rate and never by Arena's rank; clear differences go to the owner |
| a second crowd | Untapped's card figures check what 17Lands taught; where the two disagree the value is marked less certain |
| Brawl and Commander | for one commander, real lists the model scores higher must win more, AND popularity must still be beaten; Commander follows Brawl |
| what a person sees | value as strength and fit apart, with the cards that make the fit |

**The clashes** (frozen before any result was read; nothing is added after one is): a board wipe and your own token makers, your
own small creatures, your own bigger creatures (three clashes, the last two of what the wipe would kill); "each player sacrifices"
and your big creatures; an Aura on your creature, or +1/+1 counters, and your own bounce or blink; that Aura and cards that
sacrifice your creatures; creatures with defender and rewards for attacking; two cards that need a creature (Auras, Equipment,
tricks, Vehicles); the same legendary twice; two costs paid by discarding; two cards that sacrifice, or that tap, your creatures; two
double-mana cards of different colours; a splash card and a double-mana card. They are things to MEASURE: a clash lowers a value
only where games show harm, one that helps counts as zero and is shown to the owner, one that cannot be proven is a note once it
touches three cards. He refused a cheap attacker beside a six-drop or a card-draw spell. Brawl and Commander get their own list
before any Brawl result is read.

The computed plan value (`links/plan_value.py`) is removed once the measured fit works; its wait links stay, as definitions of
kinds.

**Considered and rejected by the owner.** Asking for a clear gain before limited switches (no worse is enough: the new values can
explain a choice); a learned model that finds pairings with no links (it cannot say why, and cannot be carried to Brawl, which has
no game records); waiting for fit before limited switches; blending the two crowds; learning from strong players only.

**Made sharper the same day (the owner's decisions 214 and 215), after the test's plan was checked on made-up games.** Whole decks
compared BETWEEN players cannot see half a point of win rate: the comparison's true error is about half a point, and players who
judge cards well make an equally good builder read up to 1.3 points worse. So the verdict is read INSIDE each real deck: the games
in which the new builder's picks were drawn against the games in which today's builder's picks were drawn. The shuffle chose
them, so a player's skill cannot move it, and its error is about a tenth of a point. The comparison between players and the two
versions of one deck can only veto. On made-up games an equally good builder passes 96 times in 100, one half a point worse 5
times, one a full point worse never. The sets: the thirteen kept aside are not untouched (their results were read three times
when older tables were accepted), so eight sets never used are fetched from 17Lands; the verdict reads all twenty-one, and the
eight are also shown alone. Not judged by it: the choice of colours and the number of lands (both builders take the player's),
sealed, and best of three (Premier Draft, best of one, is what the data hold).
