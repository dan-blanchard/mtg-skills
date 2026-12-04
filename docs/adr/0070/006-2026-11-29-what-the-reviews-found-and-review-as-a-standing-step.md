## Amendment, 2026-11-29: what the reviews found, and review as a standing step

Between 2026-11-28 and the morning of 2026-11-29 about twenty-five commits of this ADR's work
went to main on tests and CI alone. Dan asked whether they had been reviewed. One had. The rest
were then reviewed by independent agents told to check real cards and recompute numbers by hand,
and the reviews found faults that no test had: the tests pinned what the code did, and nobody
had compared the code with the cards.

**In the read** (218 cards compared with their oracle text and rulings). "Exile it instead" was
ignored, so Anger of the Gods read as killing creatures. The object a trigger hit had no type
(Ohran Viper), and neither did an Aura's enchanted land (Kudzu). A token the card just made was
dropped (Kiki-Jiki). "Until this leaves" was read on one wording and missed on the other
(Banishing Light). A keyword's sacrifice always said creature. A link inside a delayed trigger
took the outer ability's delivery. `feeds` let any outlet feed another card's exploit trigger
and checked no type on a sacrifice wait. Each is now read from structure (`deaths.py`: the
`_Made` tracker, `_event_object`, `reads.exiles_what_it_hits_instead`, the facts `via`,
`refires`, `mode_times`, `spares`, `DeathWait.by_self`), and the leave side has a roster gate of
its own.

**In the number.** Its arithmetic matched its formula on every card recomputed. What fed it
did not: any activated ability asking no mana counted as used every turn, loyalty abilities and
ultimates included, so 114 planeswalkers scored above Wrath of God; a one-target spell counted
on both sides of a trigger on any creature; a commander's toughness static thinned the creatures
on the board and not the ones arriving; overload and one-shot activations were priced at the
printed mana value. Loyalty abilities now follow CR 606.3 (a plus or zero each turn, an ultimate
after the turns of plussing it needs), and a link carries its loyalty cost and the X in its cost.

**In the rows.** Burn that can also hit a planeswalker passed "noncreature removal by the label
alone" (180 cards in Commander's interaction row, Lava Axe among them), and so did a link with no
type. One predicate decides it now: the link's types go beyond creature and land, and damage to a
planeswalker or a battle is none. The floor row had made every interaction card read as at its
floor, so no other row's trim could cut one; the removal job read priced an optional sacrifice
(Fireblast's Mountains) as one every cast pays; a full board-wipe row lent a slot to the plan
with the deck under its removal floor.

**Numbers called measured.** The narrowing shares and the unknown-size share had no saved
source. They are re-measured with saved scripts (`impact/narrowing_shares.py`,
`impact/toughness_tail.py`, `constants.txt`) or marked stated in `Board`.

**Dan's decisions of 2026-11-29.** Your side of the board keeps its own measured count (2.73 in
Commander, against 1.64 for each opponent's: both measured at the end of your own turn, the
moment you act). A minus loyalty ability counts once a game. An X in an ability's cost is three
mana. A one-shot activated ability is used at the later of the card's mana value and the
ability's mana. On a theme page that mixes makers, payoffs and fodder, the page keeps its mix
and each kind is ordered within itself (makers by the number, fodder by the creature tokens
made). Past the removal floor, whatever the card count, an upgraded removal card's slot may go
to the plan.

**The repeatable side, measured, and the conservative rule.** The check that earned the number
its place (E15) measured one-shot spells at the cast. E19 (`e19-repeatables.md`: 9.0 million
turns on which a player cast nothing, six 17Lands sets) measured the rest: the fourteen
permanents the number called repeatable removed a twenty-fifth of what it predicted per turn in
play (corrected 2026-11-30: E19 counted only non-combat deaths, only the user's own turns and
the empty last turn; re-measured over both players' turns with every route of leaving counted,
`impact/repeat_kills_v2.py`, `repeat_compare_v2.py`, the over-prediction is about 3 to 5 times
today and 5 to 7 before the rule, so the direction stands and unread repeatable links measure at
noise level, but the size "25 times" is not measured), each held back by a limit the parse shows weakly (a condition, a counter the target
needs, a loyalty cost), while a permanent that goes off once, later, was predicted within 1.6
times. Dan's rule: "an ability counts every turn only where every cost and limit of it is read
(mana, tap, a sacrifice or counters it can count); anything else counts once." It is built as a
whitelist (`deaths._ability_blockers`, `card_blockers`, `_link_blockers`; the link's `unpriced`
names the test that failed), after a first build as a list of known gaps let through whatever
nobody had listed. An edict where the victim picks among permanents takes a creature a quarter
of the time (`Board.victim_creature`, stated; his decision).

**The residue, and how long a card stays out.** Dan held the merge until the residue was
fixed. The whitelist had flattened real repeatable removal, so the limits it could price are
priced from the card's own text and the board, each number stated: a restriction that only names
timing is once a turn (King's Assassin); the card's own combat takes the attack and blocked
shares; a cost that taps other creatures needs that many; a cost paid from a supply the board can
count is capped by it (`spends`, `Board.supply`: a graveyard card a turn, half a discard, half a
land, half the starting life); a death or sacrifice trigger with a readable watched filter fires
at the event's rate times the filter's share (Mayhem Devil). A condition or narrowing the
ability's own text states and no typed node carries is marked by the recovery stage
(`clause_grammar.stated_limits`, `recovery.mark_unread`, `ConceptNode.unread`; 155 abilities over
the Commander pool, with retirement canaries), and such a link counts once. And the last
unmodelled limit was measured: a creature is still in play one of its controller's turns after
the cast 71% of the time, three turns after 48%, ten turns after 18%; another permanent 79%, 66%
and 36% (`Board.survives_creature` / `survives_other`, from 18.2 million creatures and 4.3
million other permanents; measured for limited; Brawl's and Commander's creature curves are one steady leave rate measured from the engine games' flows, 0.17 and 0.25 a turn, E20; their other-permanent curves are limited's, stated). `turns_out`
counts each later turn by the share of games that reach it and the share of such permanents
still in play. Viscera Seer went from 9.8 of your creatures a game to 4.1, Shattergang Brothers
from 22.5 to 11.0, Royal Assassin from 6.6 to 3.1.

**How right the number is now**, by an independent reader checking cards against their text,
three times over (`drafts/review-resample-3.md` under `~/mtg/tuner-work/cause-graph/`): of the
forty highest numbers on the opponents' side, 29 wrong, then 10, then 2; of the forty highest on
your side, 2, 0, 0; cards scoring above Wrath of God, 330, then 166, then 21, of which one
wrong; of forty near the removal row's line, 9, 3, 3; of sixty repeatable links the rule lets
through, 15, 5, 1. The reader recomputed survival's arithmetic by hand and it matched. The
three false wipes and the fallback-clause misfire it named last are fixed. Left: fourteen
well-known repeatable removal cards still count once (a sacrifice or tap cost that names a
type), a planeswalker takes the other-permanent survival curve, and summoning sickness is not
modelled (the cast turn counts as a use).

**The floor's anchor moved.** Commander's floor of 5 was set when the printed precons read a
median of about five expected removals a game. With the corrected numbers they read 3.8
(quartiles 3.2 and 4.9), and 42 of 55 sit under the floor. In limited, where the floor of 2 is
measured, about 72% of games were played by decks under it. Dan kept 5 (2026-11-29).
The cost shows in the precon tunes: about twice as many swaps go to filling the floor (17 across
the twenty held-out decks, from 9), and plan-consistent adds fall by about 4% (N62 against N58:
504, 409 and 163 to 488, 389 and 154; guide adds 122, 108 and 48 to 111, 104 and 47).

**The practice from here** (proposed to Dan, and followed meanwhile). No change to the links,
the number or what reads them merges on tests alone: it is reviewed against real cards, a
number is recomputed by hand on a sample, the fixes are verified by someone other than the
fixer, and a number called measured is saved with the script that made it.
