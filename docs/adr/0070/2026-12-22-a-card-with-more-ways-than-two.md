## Amendment: a card with more ways than two: modes at a cost, two kickers, payments made N times, overload (slice W-C, second part)

### The slice's own census

Census over the played pool (`slice-kit census --played`), limited / Brawl / Commander. The whole slice against
`611817f6f`: 431 cells of 111,498 differ; removal moves 21 / 18 / 20 cards, boosts 12 a board, card draw, tokens and
effect events 4, life, mana, protection and creature body 3, arrivals 2, counterspells 3 / 2 / 2, mill and graveyard 1.

The fix round alone (the floor and the review's fixes, against `7afe12bd5`):

- The floor, cards with several ways or one kicker: Benalish Sleeper, Burst Lightning, Caught in the Crossfire,
  Cinderclasm, Cyclonic Rift, Damn, Fight with Fire, Final Showdown, Fire Magic, Firebending Lesson, Gatekeeper of
  Malakir, Getaway Glamer, Inscription of Insight, Mizzium Mortars, Rush of Dread, Shivan Fire, Tear Asunder, Thunder
  Magic, Wastescape Battlemage, Winds of Abandon. Borrowed Malevolence moves by less than 0.001.
- A chosen mode's pump: Borrowed Hostility, Borrowed Malevolence, Great Train Heist, Rustler Rampage, Savage Beating,
  Tifa's Limit Break, Trash the Town, Vincent's Limit Break.
- The modal counter: Phantom Interference, Three Steps Ahead.
- A payment never made: Marshal's Anthem.

Parts that fall to 0 where the one way taken has none: Cyclonic Rift's noncreature permanents on Brawl and Commander
(its overloaded sweep reads none, so the plain bounce's artifacts 0.32 go), Damn's "if aimed at your own" there, and
Tear Asunder's and Wastescape Battlemage's "artifact" parts (the kicked way's "alternative to its creature" replace
them).

A card may be cast in more ways than two: a spree spell pays for each mode it takes (CR 702.172a), a tiered one for its
one mode (CR 702.183a), escalate asks its cost "for each mode you choose beyond the first" (CR 702.120a), entwine one
cost for all modes (CR 702.42a), "kicker [cost 1] and/or [cost 2]" is two kickers (CR 702.33b), multikicker and squad
are paid "any number of times" (CR 702.33c, 702.157a), and overload is paid "rather than" the mana cost, its "target"
read "each" (CR 702.96a). `links/ways.card_casts` lists a card's ways with their mana, cheapest first;
`_card_ir/paid_costs.settled` gives the record on each (the modes not taken do nothing in their places; the count of the
payments is answered N; an aimed instruction takes phase's own form for every such object); every family reads each as
any card (decision 167).

`ways.best_ways` shares out the casts for ONE figure at a time:

- A MODE IS A CARD OF ITS MANA: a figure's first way is the cheapest set of modes that holds it, cast when a card of the
  spell's cost and that mode's is. Modes in different families keep their full numbers (decisions 122 and 125): the set
  that takes both adds nothing to either.
- Any other card's first way is its plain one. A card of no mana that is paid for N times is first cast at N = 1
  (Everflowing Chalice does nothing at 0).
- A dearer way takes the casts that pay it only where its figure on THOSE casts is the greater: one payment more is
  never worth less. Creatures pay whenever the lands are there; an instant's or a sorcery's dearer way counts at the
  counted share by own turn (`ways_to_cast.json`'s use rate), as a kicked one does.
- N payments: the casts of a turn are shared by the lands over N = 0, 1, 2 ...: the worth is read at each N, never at
  its mean.

An option's own figures (`value_readout.option_readouts`) are read at its mode's mana. `impact.as_chosen` takes the mode
of a way as the one each cast takes, as it does for an option: a tier is no share of the casts.

THE FLOOR (the coordinator's G537 and G538): in the REMOVAL family a card is never read below any ONE of its ways read
alone, every cast on it at that way's mana (`ways.alone_above`). The counted share says what players did, the floor what
the card can always do: a sweep with a cheap option is not worth half the sweep. The way that removes the most opposing
creatures is taken WHOLE (creatures and noncreature permanents, both sides, and the blinks' parts from that way alone),
never the best of each part. Any way counts, a kicked one and a top tier too (Fire Magic reads its third tier). On
limited only a way that asks no colour outside the card's own (Damn keeps its mix there). Where it is taken:
`impact.whole_way`, read by `impact.impact` (either side, and the tuner through it) and by `families.figures_of` for the
family whose first unit is the creatures removed. The coverage rows keep every way's lines, so a row's value is the mix;
`noncreature_impact.permanents_removed` called alone is the mix too.

A chosen mode's pump is read at no share of the casts, a way's as an option's. A cost paid no time makes nothing
(Wolfbriar Elemental unkicked has no Wolf), and "for each time" is multiplied out. A modal card's counter is read in the
measured group "modal" whatever set of modes is taken.

STATED on counted inputs; Brawl and Commander carried.

### Left out, each still as printed

- What is given up: escalate paid by discarding or tapping (Collective Brutality, Collective Effort): slice W-D.
- {C}: Eldritch Immunity, and every kicker G515 left owed.
- Replicate: the copies are no count of the record (Consign to Memory, Shattering Spree, Lose Focus).
- Cleave: phase keeps the words in brackets, so no record holds the spell without them (Fierce Retribution, Dig Up):
  reworded rows (G497) would close it.
- Overload on an instruction phase has no "each" form for (Mizzium Skin, Scale Up, Bail Out, Rise and Shine, March of
  Progress, Spectacular Showdown).
- The Seasons' pawprints: no mana.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: the floor holds in the removal family ALONE. Every other family keeps the mix of the ways until the refit, where
  a card's best way is chosen by its points over all families (G489): until then a card can read its removal by one way
  and its bodies (tokens, life, cards) by the mix, which counts casts that the removal figure says took another way. The
  refit reads figures BY WAY.
- HIGH: a creature's extra mana spent on a second spell; Brawl's and Commander's second colour always there; two
  kickers of two colours read the pooled off-colour share once.
- LOW: two kickers of the same mana read one colour's share, never "either" (Archangel of Wrath, limited).
- LOW: two modes of one cast that move the SAME removal figure read the better, not both (Caught in the Crossfire); a
  payment waited for; one +1/+1 counter that leaves a creature in its own size band counts nothing (Joraga Warcaller
  paid once: the boost number's own rule); Everflowing Chalice's mana at more than one counter (a count of its own
  counters no number reads).
- NOTHING: what the left-out ways above would add.

## Merged (2026-12-22)

- The merge gate on `a49638d82` (on main `5c6bbcce3`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 18 cards; events on 48 cards; removal_row on 12 cards; theirs on 54 cards; yours on 49 cards; label booleans on 1 cards; lanes on 2 cards; need pages (Commander board): 3 in order, 3 in values, 638 needs on one side only; need pages (Historic Brawl board): 1 in order, 1 in values, 380 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 18, events 48, gained 1, mana 1, removal_row 12, theirs 54, yours 49
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 10984; body 1, boost 10982, death 1, draw 1, labels 1, leave 1, mana 1; loose or errored: 0
  - LINK VALUES: cards differing 3; body 1, draw 1, mana 1, removal 1; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 6173; arrivals 9 cards, 63 cells (changed word 3, gained a figure 3, lost a figure 4, moved 6); bodies made (no token) 1 cards, 6 cells (gained a figure 1, lost a figure 1); boosts 4860 cards, 14736 cells (changed status 15, changed word 46, gained a figure 61, lost a figure 15, moved 4815); card draw 52 cards, 247 cells (changed status 19, changed word 1, gained a figure 30, lost a figure 16, moved 33); cost changes 3 cards, 24 cells (changed word 1, gained a figure 2, lost a figure 2); counterspells 4 cards, 12 cells (changed status 4, changed word 2, moved 2); creature body 52 cards, 16 cells (changed status 39, changed word 1, moved 14); effect events 12 cards, 66 cells (gained a figure 9, lost a figure 8, moved 3); graveyard 11 cards, 45 cells (changed status 6, gained a figure 6, lost a figure 5, moved 4); life 46 cards, 270 cells (changed status 13, gained a figure 30, lost a figure 21, moved 24); mana 26 cards, 195 cells (changed status 3, changed word 15, gained a figure 21, lost a figure 9, moved 14); mill 8 cards, 27 cells (changed status 8, changed word 1, gained a figure 1, moved 8); protection 106 cards, 894 cells (changed status 4, changed word 22, gained a figure 22, lost a figure 3, moved 86); removal 1311 cards, 8059 cells (changed status 20, changed word 11, gained a figure 1221, lost a figure 1180, moved 127); second cast 27 cards, 96 cells (gained a figure 5, lost a figure 5, moved 22); taps 2 cards, 9 cells (changed word 1, gained a figure 1, lost a figure 1, moved 1); tokens 40 cards, 169 cells (changed status 11, gained a figure 19, lost a figure 11, moved 27); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 2 ['Beastie Beatdown', 'Drowner of Truth // Drowned Jungle']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 638; pages changed in order 3; per-card values changed 3; commanders' need lists differ True
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 380; pages changed in order 1; per-card values changed 1; commanders' need lists differ True
  - source stamp: equal (f461a02cdb96)
- CI's checks (run the way CI sees the machine): 9 suites done, 24624 tests passed (21146, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 70.9% (7,900), the land drop 0.3% (38), partly 25.2% (2,803), unread 3.6% (401), other 0.0% (0)
  - nonland, play-weighted: covered 73.1%, the land drop 1.8%, partly 22.2%, unread 2.9%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 72.0% (523), partly 23.4% (170), unread 3.2% (23), other 0.0% (0)
  - READ (nonland): 75.0% of play (7,938 of 11,142 cards)
  - PRICED (nonland): 63.1% of play (6,428 of 11,142 cards)
  - OWED (nonland): 0.5% of play (111 of 11,142 cards)
  - READ (lands): 87.9% of play (533 of 726 cards)
  - PRICED (lands): 83.5% of play (480 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 91.4% of play (5,563 of 6,832 cards)
  - limited: PRICED (nonland): 77.9% of play (4,497 of 6,832 cards)
  - limited: OWED (nonland): 1.8% of play (102 of 6,832 cards)
  - limited: READ (lands): 92.3% of play (315 of 394 cards)
  - limited: PRICED (lands): 86.8% of play (292 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 30 cards changed class (0.15% of play weight); covered +30 (0.15%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
- Merged with five others as the sixth stack; the scored run N224 against N223 changed no swap on the 95 decks.
