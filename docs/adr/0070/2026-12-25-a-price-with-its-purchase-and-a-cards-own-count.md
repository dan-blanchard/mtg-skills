# A price comes with what it buys, and a card's own count before the pooled one

**2026-12-25.** Seven shapes a reader of whole cards found, as mended after the review. No new rate: each reads a figure the
files already held, or, for twelve Sieges, a row of a count already made.

**1. A price comes as often as what it buys, never more (`links/paid.py`; row `R2E.home.n2`).** A card discarded, a
creature given up or life paid as the cost of an ability (CR 601.2h, 602.2b) was read at the ability's own rate, "as often
as the mana allows", while the number of what it buys had counted that ability far less often. The price now asks that
number, counters, arrivals and tokens among them, on either side of the leave number: Honored Knight-Captain gives itself
up .111 times, not .605. Two exceptions. What protects its OWN card (G778 (1)): such a save is counted on the uses that met
an answer, and a use that met none is paid for as well, so a payment that buys nothing else keeps the ability's own plain
rate (`effect_events_impact.unit_uses`): Guardian of New Benalia discards .823 cards, Vanguard of the Rose gives up .866
permanents, Popular Egotist .503, Ezrim, Agency Chief .429 (.67 uses logged), Prosperity Tycoon .423, Rakdos, the Muscle
.562. A save that is one option of several is counted with the others, as before. A DRAWBACK is no purchase (G778 (2)):
the ability's tap of its own card is not what it is paid for. Yiazmat (the back of Sidequest: Hunt the Mark) paid .061
creatures and .029 artifacts for its own tap; now nothing, for its counted turns only rise and show no leaving a save could
stop: the save is a zero answer with its word (`save_impact.NEVER_LEAVES`). A creature that brings ITSELF home by an
ability (Bramble Familiar) buys nothing any number holds: the ladder's `sometimes`, beside logs of .12 to .33 uses.

**2. A token's own trigger goes off over the token's stay (`how_often.of_a_token`).** "Whenever you cast a noncreature
spell, this token deals 1 damage to each opponent" was read once in the token's life. It comes at its event's counted rate
over the turns the token is out, a token's own attack at the board's: Kuja, Genome Sorcerer 1.17 damage for .756, Mysidian
Elder .83 for .80 (.84 tokens a seen copy, each going off about once), a Pest's life .63 for .80. Kuja's keeps rising
because it makes a token at each of your end steps.

**3. A threshold counted from the events of the card's own lines (`fed.tally_share`, `nth_event.of_its_own`; G779).** "As
long as three or more cards have been exiled with this creature" is there from the turn its own lines have brought the
third, each line at its event's counted rate over the card's stay (Poisson), not at the one condition value from the turn it
enters. Veteran Survivor's boost is .61 points, not 6.84. It holds alike for an event the card brings by itself (that one)
and for one the average deck brings (Comforting Counsel, a counter each time you gain life: .05 points, not 14.7), which is
LOW in a deck built for it: the decks that chose Comforting Counsel set it off 3.11 times a copy over 2,708 logged copies,
for the .40 read here, which is 4.5 to 7 points by the reviewer's hand; that difference is its fit. The figure says so
(`fed.TALLIED`, `fed.TALLIED_LOW`). The ruling G314 (4) (a condition the card grows into at the condition value, HIGH early)
stays only for a threshold whose event nobody counted. A threshold of +1/+1 counters is the growing body's own reading and is
left to it (Skyknight Squire, Vadmir, New Blood).

**4. A card's own counted share of turning over (`back_face._share`; `data/back_faces.json`, `by_card`).** The curves by
kind of turning are sums over cards that differ much: of the cards that turn by a trigger of their own .27 stand turned
over two turns on, of Sephiroth, Fabled SOLDIER .07 and of Kuja .82. 96 cards of limited read their own cells, at the same
turns and of the same copies (from 500 casts on; a row stops before a cell of fewer than 100). This is G758's rule for a
Room's doors, carried to every counted back. The eight crafted cards whose returns were counted one by one
(`data/returns.json`, `craft.by_card`) read that count for the comings, the body and the lines of their back alike: Inverted
Iceberg .42 of the copies seen and 6.3 points, where the kind's curve gave .52 and 3.45. Twelve of the thirteen Sieges whose back
is no creature read their own row of the cast-by-turn count (`meta.by_siege`, cells of 500 copies or more). What keeps the
kind's curve in limited: eight cards nobody played, or too seldom (Thing in the Ice by the spells it counts), nine crafted
cards with no count of their own, the nine that turn to a planeswalker, and Invasion of Arcavios, whose figures say so.

**5. Tokens a sneaked spell makes attacking (row `TK.6`).** A sneak cost is paid in the declare blockers step (CR
702.190a), so The Last Ronin's Technique's three tokens are attacking and unblocked (CR 508.4d): 3 damage x the .468 of
casts at the sneak cost, 1.04 of one opponent's life a seen copy, beside the bodies as a haste creature's arrival attack
is. Tapped, they miss the opponent's next turn, and that half round comes off the bodies. Of the 52 other limited cards
whose tokens or creatures enter attacking all but one put them in as attackers are declared: the opponent may still block,
and the half round of the attack stands for that of the block, as before.

**6. A card that returns itself (`arriving_bodies._share`; `data/returns.json`, `by_card`).** The file held each counted
card's own ratio, and only their mean was read. 28 cards of limited read their own here, a bar of their own in it (the
eight crafts are point 4's; the five Enduring cards come back as no creature): Haunt of the
Dead Marshes stands (.346 returns for .342; its own .845 is near the mean .838), Reassembling Skeleton comes back .54 times
for .33, Phoenix Chick .08 for .21. A ratio over one gives back the count itself, where the model has too few chances. A
return trigger that asks nothing keeps the stated share: its uses are logged on turns with no return (G547). One card stands
once: where a card is counted to have died and returned more often than the body number lets such creatures leave, the first
body's rents on those copies come off its return (Infernal Vessel, .711 of its casts for .526: 6.50 points, not 7.71).

**7. The line that turns a card over does its work first (`impact.as_it_turns`; G778 (4)).** "Create a Wizard. Then if you
control four or more Wizards, transform Kuja" (CR 608.2c): the line read the share turned at the end of its own turn, so the
use that turned the card was never counted. It finds the front as the turn before left it: 1.39 Wizards for 1.02 (1.40
logged). The front's other lines and its body keep the stay as each turn ends. A turning whose turn the card itself fixes
(Wedding Announcement, its third end step) holds from the turn after already, and is left as it was.

### BEFORE ANYTHING READS THIS NUMBER

- Point 1 makes some prices RISE: "sacrifice a Frog" had no number beside it and was read at the weight of its narrowing
  (Quina, Qu Gourmet .05, now .48 as her counters; Kalitas, Traitor of Ghet .07, now .32). Price and purchase agree, but
  neither asks whether a Frog is there to give up: both read HIGH in a deck with few.
- Point 1's plain rate stands beside logs on either side: Unrooted Ancestor .69 for .31 uses a copy, Mondo Gecko .69 for .19,
  Cartel Aristocrat .95 for 1.20. A save of the OTHERS paid for with the card itself (Selfless Spirit, .16 for .42 logged)
  is still paid as often as it met an answer, LOW.
- Point 3 is LOW, by how much stands there, for a threshold whose event a deck is built to bring (Comforting Counsel).
- Point 7 leaves a +1/+1 counter the turning line puts on its own card (The Emperor of Palamecia) as it was: it stays on the
  permanent as it turns over, and no back reads it. LOW.
- Point 5 reads HIGH: the unblocked attacker returned to pay deals no damage, and nobody counted what it would have dealt.
- A priced return trigger's own share is still an upper end (G578): it is logged paid or not.
