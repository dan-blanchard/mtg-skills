### The slice's own census

A card may be cast for more than mana: bargain (CR 702.166a), casualty (CR 702.153a), a gift (CR 702.174a), a kicker that sacrifices or returns a land, teamwork (CR 702.194a), evidence (CR 701.59a), "sacrifice a creature or pay {4}". Each way is a card of its own (decision 167).

- **An optional price is read as kicker is** (digest G548, G550): on each own turn the paid way on the casts that can pay it (the counted chance you have the thing; casualty, x the share that do), the plain card on the rest, so every family, the coverage rows and the tuner's removal and token reads get the mix. What is given up stands in `yours: paid` (`paid.PAID`), in its own unit, once a cast that pays. A condition value read this before (Agatha's Champion .44 removed): a counted chance replaces it (.48).
- **A cut the payment brings** ("costs {2} less") is ONE cast for less mana on the turns it can be paid (`ways.as_cast`'s rule), so never later than the printed card.
- **Casualty's copy** has the paid casts read twice in the mix; it is no effect event or learned line of its own, and it pays no price (a copy is not cast, CR 707.10). A permanent's copy (casualty X, Ob Nixilis) is no counted price.
- **Casualty as often as it is paid** (digest G563, G566): the paid way's casts are the chance it can be paid x the share that did; the plain way takes the rest. `paid_when_it_can` in `data/ways_given.json`: of the user's single casts of a casualty card in SNC with a creature of the asked power at the turn's start, the share with the copy's trigger logged. A card with 1,000 such casts has its own (Make Disappear .179, Light 'Em Up .320, Grisly Sigil .512, Rooftop Nuisance .527, Join the Maestros .656, Dig Up the Body .628, A Little Chat .633), the others the pooled share of the power they ask (1: .422, 2: .477, 3: .393). MEASURED on limited for the cards listed, carried for the others and off limited. TWO COUNTS: the fixer's (`impact/ways-give/fix/casualty_count.json`, used) and the review's, which agree where any creature can pay and differ for power 2 and 3, where the review's took any creature as able to pay. Light 'Em Up .88 to .64, Grisly Sigil .99 to .78. Bargain, evidence, teamwork and the arm of mana are unmoved.
- **The sacrifice stands once on your own side** (digest G563): no sacrifice link on the plain way (the arm of mana too), one on the paid way, as often as it is paid; the readout prints it as `yours: paid` alone. The tuner's sacrifice and death reads follow: a card read on its arm of mana ("sacrifice a creature or pay {4}") makes no sacrifice there. The mix holds only links a cost of the spell asks, told by the link's typed shape (`ways.is_price`).
- **A price that cuts the cost** is counted on the casts that took the cut (G550), which are more than its share of turns.
- **A gift** costs nothing of yours, so it is promised on every cast. It is the opponents', never `yours: paid`; no family reads what they get, so a word says it.
- **The floor** (`impact.whole_way`, the removal family): never below the plain card.
- **Two policies for the refit**, never added (`value_readout.way_readouts`, where something is given up): "never give" (the plain card on every cast) and "give whenever you can" (the mix, with its price). The points pick after the fit.
- **A choice with no plain way** ("sacrifice a creature or pay {4}"): the registry reads the arm of mana alone, the readout too; "give" there is the sacrifice on the casts that can pay and the mana on the rest (above the arm of mana by G548 (b), not by the floor of G538). Lightning Axe and Pumpkin Bombardment are not so read: a discard is no counted arm (G563). Betrayer's Bargain, Louisoix's Sacrifice and Silence the Echo hand out no second policy. Where another arm shows a card ("reveal a Kithkin or pay {3}") nobody has counted the kind, and the card stays as it was.
- How often it can be paid: `data/ways_given.json`, counted by own turn on the average deck of the payment's home set; carried on Brawl and Commander. A land to return and a gift are always there.

Census of the played pool against `a49638d82`: 399 cells of 111,931 differ; removal 29 cards (30 on limited), most on your own side (the price's sacrifice once), creature body 3 (status alone), 26 gift cards gain their word. Outside the cards the work order probed, five move: Annihilating Glare (the arm of mana), Archival Whorl and Pool Resources (a gift), Draconic Fealty (a Dragon beheld), Talion's Throneguard (bargain). The removal floor moves no card. Limited, nonland play: PRICED 77.9% to 78.7%, OWED 1.8% to 0.8%, READ unmoved at 91.4%. A cost of "any number" of creatures (Torgaar, Extus) is no counted price.

The counted share alone, against the round before it (played pool): 35 cells differ, all on casualty cards (Make Disappear, Rob the Archives, Cut of the Profits, Cut Your Losses, Shattering Finale); no status or word moves, so READ (91.4%) and OWED (0.8%) on limited stand.

### BEFORE ANYTHING READS THIS NUMBER

HIGH: a player declines when the price is dearer than the bonus, and the mix pays whenever it can (bargain, teamwork and evidence; casualty is read at its counted share, which off limited and for the cards under 1,000 casts is carried; the pooled share for power 3 is 272 casts); what tapped creatures and spent graveyards would else have done is unread; teamwork and evidence on instants are taken on every cast that can (players' own share is uncounted). LOW: the mana arm where the sacrifice is cheap; tokens count as power 1. NOTHING: evoke, blitz, emerge, waterbend, casualty X, foraging, modal teamwork ("choose both"), discards as an arm (the card stands as printed); what a gift gives the opponent.

## Merged (2026-12-22)

- The merge gate on `ae99d60f1` (on main `65339d781`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 10 cards; events on 30 cards; removal_row on 2 cards; theirs on 38 cards; yours on 135 cards; lanes on 9 cards; need pages (Commander board): 497 in order, 499 in values, 0 needs on one side only; need pages (Historic Brawl board): 339 in order, 341 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 10, events 30, gained 47, removal_row 2, theirs 38, yours 135
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 23679; body 29, boost 10982, death 6265, draw 8049, labels (link facts under a label only) 1257, leave 9899, mana 6; loose or errored: 0
  - LINK VALUES: cards differing 134; body 10, draw 50, removal 74; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1481; arrivals 60 cards, 195 cells (changed word 39, gained a figure 18, lost a figure 2, moved 3); bodies made (no token) 2 cards, 3 cells (changed word 1, gained a figure 1); boosts 554 cards, 1720 cells (changed status 13, changed word 216, gained a figure 170, lost a figure 2, moved 358); card draw 79 cards, 268 cells (changed status 2, changed word 12, gained a figure 30, lost a figure 9, moved 37); cost changes 30 cards, 176 cells (changed word 30, gained a figure 21, moved 9); counterspells 6 cards, 31 cells (changed status 6, changed word 1, moved 6); creature body 17 cards, 37 cells (changed status 17, moved 14); effect events 20 cards, 63 cells (changed word 1, gained a figure 1, lost a figure 19); flash ambush 1 cards, 2 cells (moved 1); graveyard 5 cards, 15 cells (changed status 3, changed word 1, lost a figure 2, moved 3); life 29 cards, 90 cells (changed word 5, gained a figure 3, lost a figure 8, moved 18); locks 4 cards, 2 cells (changed word 3, moved 1); mana 5 cards, 18 cells (changed status 2, changed word 1, moved 3); mill 141 cards, 252 cells (changed status 2, changed word 8, gained a figure 7, moved 134); protection 36 cards, 222 cells (changed word 1, gained a figure 1, moved 35); removal 580 cards, 2447 cells (changed status 8, changed word 128, gained a figure 464, lost a figure 121, moved 133); second cast 16 cards, 47 cells (changed word 2, gained a figure 2, moved 14); taps 5 cards, 16 cells (changed status 1, changed word 2, moved 4); tokens 10 cards, 30 cells (changed word 2, gained a figure 1, lost a figure 6, moved 3); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 9 ['Bounding Felidar', 'Crashing Wave', 'Dark Salvation', 'Hide in Plain Sight', 'Hollow Marauder', 'Invasion of Regatha // Disciples of the Inferno', 'Meathook Massacre II', 'Soul of Emancipation', 'Starving Revenant']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 497; per-card values changed 499; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 339; per-card values changed 341; commanders' need lists differ False
  - source stamp: equal (06b295015809)
- CI's checks (run the way CI sees the machine): 9 suites done, 24848 tests passed (21370, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 71.4% (7,959), the land drop 0.4% (40), partly 24.6% (2,739), unread 3.6% (403), other 0.0% (1)
  - nonland, play-weighted: covered 73.4%, the land drop 1.9%, partly 21.9%, unread 2.8%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 72.0% (523), partly 23.4% (170), unread 3.2% (23), other 0.0% (0)
  - READ (nonland): 75.3% of play (7,999 of 11,142 cards)
  - PRICED (nonland): 63.4% of play (6,470 of 11,142 cards)
  - OWED (nonland): 0.4% of play (94 of 11,142 cards)
  - READ (lands): 87.9% of play (533 of 726 cards)
  - PRICED (lands): 83.5% of play (478 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 92.4% of play (5,623 of 6,832 cards)
  - limited: PRICED (nonland): 79.1% of play (4,560 of 6,832 cards)
  - limited: OWED (nonland): 0.8% of play (63 of 6,832 cards)
  - limited: READ (lands): 92.3% of play (315 of 394 cards)
  - limited: PRICED (lands): 86.8% of play (292 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 115 cards changed class (0.66% of play weight); covered +85 (0.48%), -24 (0.16%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
- Merged with six others as the seventh stack; the scored run N225 against N224 changed no swap on the 95 decks.
