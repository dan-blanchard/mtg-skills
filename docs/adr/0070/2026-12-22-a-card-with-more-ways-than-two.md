## Amendment: a card with more ways than two: modes at a cost, two kickers, payments made N times, overload (slice W-C, second part)

### Merged (DATE)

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
