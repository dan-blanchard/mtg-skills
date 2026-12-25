# A price comes with what it buys, and a card's own count before the pooled one

**2026-12-25.** Six shapes a reader of whole cards found. No new rate: each reads a figure the files already held.

**1. A price comes as often as what it buys, never more (`links/paid.py`; row `R2E.home.n2`).** A card discarded, a
creature given up or life paid as the cost of an ability (CR 601.2h, 602.2b) was read at the ability's own rate, "as often
as the mana allows", while the number of what it buys had counted that ability far less often. The price now asks that
number, counters, arrivals and tokens among them, on either side of the leave number: Guardian of New Benalia discards .115
cards, not .823; Honored Knight-Captain gives itself up .111 times, not .605. A creature that brings ITSELF home by an
ability (Bramble Familiar) buys nothing any number holds: the ladder's `sometimes`, beside logs of .12 to .33 uses.

**2. A token's own trigger goes off over the token's stay (`how_often.of_a_token`).** "Whenever you cast a noncreature
spell, this token deals 1 damage to each opponent" was read once in the token's life. It comes at its event's counted rate
over the turns the token is out, a token's own attack at the board's: Kuja, Genome Sorcerer 1.52 damage for .756, Mysidian
Elder .83 for .80 (.84 tokens a seen copy, each going off about once), a Pest's life .63 for .80. Kuja's keeps rising because it
makes a token at each of your end steps.

**3. A condition the card alone feeds (`fed.tally_share`, `nth_event.of_its_own`).** "As long as three or more cards have
been exiled with this creature" is there from the turn its OWN lines have brought the third, by their counted rate over its
stay (Poisson), not at the one condition value from the turn it enters. Veteran Survivor's boost is .61 points, not 6.84.
This replaces, for such a condition alone, the ruling G314.4 (a condition the card grows into at the condition value, HIGH
early).

**4. A card's own counted share of turning over (`back_face._share`; `data/back_faces.json`, `by_card`).** The curves by
kind of turning are sums over cards that differ much: of the cards that turn by a trigger of their own .27 stand turned
over two turns on, of Sephiroth, Fabled SOLDIER .07 and of Kuja .82. 97 cards read their own cells, at the same turns and
of the same copies (from 500 casts on; a row stops before a cell of fewer than 100). This is G758's rule for a Room's
doors, carried to every counted back. Eight cards keep the kind's curve: nobody played them, or too seldom.

**5. Tokens a sneaked spell makes attacking (row `TK.6`).** A sneak cost is paid in the declare blockers step (CR
702.190a), so The Last Ronin's Technique's three tokens are attacking and unblocked (CR 508.4d): 3 damage x the .468 of
casts at the sneak cost, 1.04 of one opponent's life a seen copy, beside the bodies as a haste creature's arrival attack
is. Tapped, they miss the opponent's next turn, and that half round comes off the bodies. Of the 52 other limited cards
whose tokens or creatures enter attacking all but one put them in as attackers are declared: the opponent may still block,
and the half round of the attack stands for that of the block, as before.

**6. A card that returns itself (`arriving_bodies._share`; `data/returns.json`, `by_card`).** The file held each counted
card's own ratio, and only their mean was read. 36 cards of limited read their own, a bar of their own in it: Haunt of the
Dead Marshes stands (.346 returns for .342; its own .845 is near the mean .838), Reassembling Skeleton comes back .54 times
for .33, Phoenix Chick .08 for .21. A ratio over one gives back the count itself, where the model has too few chances. A
return trigger that asks nothing keeps the stated share: its uses are logged on turns with no return (G547).

### BEFORE ANYTHING READS THIS NUMBER

- Point 1 makes some prices RISE: "sacrifice a Frog" had no number beside it and was read at the weight of its narrowing
  (Quina, Qu Gourmet .05, now .48 as her counters; Kalitas, Traitor of Ghet .07, now .32). Price and purchase agree, but
  neither asks whether a Frog is there to give up: both read HIGH in a deck with few.
- Point 1 reads LOW for a creature whose going home brings its enters trigger again (Displacer Beast).
- Point 3 takes the average deck's own events: Comforting Counsel's boost (.05) is LOW in a deck built to gain life.
- Point 5 reads HIGH: the unblocked attacker returned to pay deals no damage, and nobody counted what it would have dealt.
- A priced return trigger's own share is still an upper end (G578): it is logged paid or not.
