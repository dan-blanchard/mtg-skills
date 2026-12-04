## Amendment, 2026-12-02: counting once is a ceiling; an optional creature cost is a cost (slice 2c)

The owner's two rulings of 2026-12-02 on the count-once rule, raised by the reviews of slices 2a
(`drafts/review-slice-2a.md`, finding 5) and 2b (`drafts/review-slice-2b.md`, finding 1), each
built as its own commit (scripts and outputs `~/mtg/tuner-work/cause-graph/impact/slice-2c/`).
The count-once rule itself was tested and stays (E40); these rulings bound what it reads.

**Ruling 1, counting once is a ceiling** (the owner's words): "An ability the count-once rule
holds back (repeatable by the shared repeat read, with a non-empty `unpriced`) reads THE SMALLER
of (a) once, as today, and (b) what it would read repeating at its own rate, times the condition
value where a condition is among the reasons. 'Its own rate' is the rate its DELIVERY already has
on the board when nothing is held back: a step trigger each of its turns; an activated ability
the use-rate table at its cost; a trigger on an event at that event's measured rate where the
board carries one. Where the delivery has no rate the board can read (an event with no measured
rate), (b) does not exist and the link reads once, as today. So a condition or an unread limit
can only LOWER a number, never raise it." An ability that is one-shot by its own text (it spends
its card: Pinnacle Starcage, Gandalf, Wandering Wizard) is not covered and reads as before (plan
E42 settles it).

*Built.* One shared reading, `impact.repeat_rated(delivery, unpriced, …)`: a held-back use has a
rate of its own where its delivery is a step trigger (CR 500.1: each phase "takes place every
turn"), a loyalty ability (CR 606.3: one a turn), an activated ability with a use-rate kind (E28's
table, `use_kind`), a trigger on the card's own attack, or a trigger on an event with a measured
rate (the card's own combat, E20; a land of yours entering; a creature of yours dying or leaving,
`rate_event`; the rules' rate of a player drawing; the card-draw number's own cast, E37), and no
word of `unpriced` says the board has no rate (`impact._NO_RATE_WORDS`: an event, step or watched
object without one, plan E35's R6 "no measured rate", an ability on another permanent, a delayed
trigger, a delivery with none). The condition value is read where a condition is among the
reasons or gates the link (`impact.repeat_reading`, the one reading each number takes; every link with a condition word is
conditional already, so no value is added twice or out of nowhere). Each number takes the smaller
of its once reading and the same link read with its words dropped: the removal number in
`impact.card_link_impact` (`_at_its_rate`, only where the link then repeats: a counted amount or a
narrowing the board does not read still holds it), the mana number in `mana_impact.link_mana`, the
card-draw number in `draw_impact.link_draws` (since the fix round the reading with fewer uses,
`impact.count_once_ceiling`, below). `bodies` has no count-once rule and does not move. This
ruling changes no link fact, label or signal (the second one changes link facts, below): the wipe
row's per-use reading (`card_per_use`) is the once reading's, as before.

*Sizes* (db2707c5 against the commit, over the 32,573 Commander-legal cards on the three boards,
`cmp-c1.txt`, `analyze1-c1.txt`). Every mover goes down, every one has a held-back link whose
repeat reading is below once on that board, and none rises. Movers limited / Brawl / Commander:
the removal number on the opponents' side 192 / 183 / 149 (210 cards), on yours 426 / 333 / 371
(456), the mana number 21 / 18 / 20 (23), the card-draw number 405 / 260 / 324 (427), `bodies`
none. The reasons on the movers' links, most common first: the opponents' side "a sacrifice that
names a type or quality" 45, "an amount counted off the board" 37, "a condition" 32, "it harms
its own card" 18, "counters it cannot count" 18, a restriction 12; yours "a sacrifice that names
a type or quality" 202, "it harms its own card" 82; the mana number "a condition" 12, "an amount
counted off the board" 10; the card-draw number "a condition" 150, "an optional trigger" (R6) 113,
"an amount counted off the board" 91. The largest, on limited: Aethersquall Ancient 1.797 to
0.720 (its "Pay eight {E}" sweep counted once at the cast, at the energy cost's use rate),
Laccolith Rig, General Kudro of Drannith 0.657 to 0.099, Venat, Heart of Hydaelyn, Broadside
Bombardiers, Tainted Specter, Kiku, Night's Flower 0.722 to 0.246; yours Vein Drinker 1.218 to
0.508, Tracker, Tahngarth, Talruum Hero; cards Saprazzan Heir 2.483 to 0.829 (an optional
trigger on being blocked), Infiltration Lens 1.673 to 0.524, Drelnoch, Sphinx of the Revelation,
Gix, Yawgmoth Praetor 0.876 to 0.067. All 23 mana movers: Bill Ferny, Bree Swindler 1.758 /
1.840 / 1.893 to 0.428 / 0.515 / 0.425 (slice 2b's up-mover, now 0.70 x 3 Treasures at its
blocked rate), Erinis, Gloom Stalker, Teval, the Balanced Scale, Purestrain Genestealer 1.937 /
2.431 / 3.009 to 1.273 / 2.128 / 2.153 (0.70 x its land each attack), Ancient Copper Dragon,
Rapacious One, Fire Lord Ozai, Thomil, the Destroyer 1.404 / 1.612 to 1.056 / 1.337 (Commander
keeps once, 1.751), Ant-Man, Elusive Avenger, Prosperous Bandit, Misfortune Teller, Battle Angels
of Tyr, Burakos, Party Leader, Emissary Green, Cavern-Hoard Dragon, Photon, Mighty Marvel, Locke,
Treasure Hunter, Mastermind Plum, Orcrist, Goblin-cleaver (Brawl), The Gitrog, Ravenous Ride,
Cloud, Ex-SOLDIER (limited), Zhentarim Bandit 0.586 / 0.631 to 0.570 / 0.566 (Brawl keeps once,
0.613), Ashnod, Flesh Mechanist (Commander 2.384 to 2.347). Slice 2b's other up-movers: Vivien's
Grizzly 0.222 to 0.120 cards on limited. Not moved, as the ruling says: a held-back step trigger
whose rate is above once (Herald's Horn 0.458), a trigger on an event with no measured rate
(Harvester of Souls 0.564; Embersmith and Ruthless Sniper's cast triggers), Domri Rade, Vraska,
Golgari Queen, Stillness in Motion, Ziatora, the Incinerator, Scuzzback Scrounger (each repeat
above once). The removal row (`Board.removal_line`) loses 14 cards on limited, 4 on Brawl and 30
on Commander by this ruling (net over the slice 14 / 4 / 29: Terror Ballista comes back by the
second; the fix round's tables below), every one (General Kudro of Drannith on every board, Tainted Specter,
Vikya, Scorching Stalwart, Skarrgan Hellkite, Kiku, Night's Flower, Rune-Brand Juggler, Broadside
Bombardiers …; `cmp-c1.txt`); the wipe row loses none. Top of each board: the card-draw top 40
swaps Aetherflux Conduit for Blood for the Blood God! on limited; Commander's removal top 100
swaps Aethersquall Ancient for Ral, Caller of Storms; the mana top 40 does not change.

*Not built: a held-back link whose delivery has no measured rate though no word says so*
(listed for the owner, each with its once and what its delivery's stated reading would give;
`analyze1-c1.txt`). A mana ability, which the mana number reads each turn as paying for itself,
never at the use-rate table: 25 cards, four of them positive (Bolg's Company 1.674 against 1.455
on limited, Kykar, Wind's Fury 0.789 / 0.741, Illuminor Szeras 0.789 / 0.621, Soldevi Adnate
0.837 / 0.728), the rest a use that costs more mana than it makes (Cabal Stronghold -2.997
against -22.341 on Commander), where the smaller value would amplify that net loss (fewer uses
would not: the fix round); an activated
ability with no use-rate kind (Alquist Proft, Master Sleuth's cards 1.692 / 1.088); a trigger at
the stated `Board.event_rate` (Mishra, Lost to Phyrexia's "enters or attacks" 1.713 / 1.231 and
Savra, Queen of the Golgari's sacrifice trigger 1.092 / 0.462 on Commander). A restriction
"Activate only if …" is a held-back reason, not a condition word: its links (43) read their rate
with no condition value. By the first ruling, Commander's top 100 on your side (not compared
when its commit was written) swaps Aethersquall Ancient for Bearer of the Heavens.

**Ruling 2, an optional cost paid as a repeating trigger resolves is read as the cost it is,
where that cost is a creature given up** (the owner's words): "'At the beginning of your end
step, you may sacrifice another creature. When you do, ...' (Ziatora, the Incinerator; CR 118.12
calls the '[do something]' a cost): the trigger repeats at its delivery's rate, capped by your
supply of creatures exactly as the whitelist caps the same sacrifice written as an activation
cost, with NO condition value on top and no count-once blocker from it. Only a plain creature
('a creature', 'another creature'): a sacrifice that names a type or quality, an 'artifact or
creature', a payment of mana, a discard, life or anything else stays a condition counted once,
as today. Only REPEATING triggers: a one-shot (a spell, an enters trigger) keeps today's reading.
In every number." CR 118.12: "[A player] may [do something]. If [that player] [does, doesn't, or
can't], [effect]." … "The action [do something] is a cost, paid when the spell or ability
resolves." A player sacrifices only a permanent they control (CR 701.21a).

*Built.* One shared read in the crosswalk, `reads.paid_on_resolution(tree)`: the clauses of the
card's own repeating triggers (`reads.unit_repeats`) whose "if you do" or "when you do"
(`reads.creatures_given_up`) is on the controller's own option (`reads._choice_before`, the walk
`free_decline` and the condition reads share) to sacrifice plain creatures of theirs
(`reads.plain_creatures`, moved from `deaths` to the crosswalk: `Creature` with at most
"another"), each with the creatures it gives up. The links' read (`reads.counted_read`'s new
`paid_clauses`) drops that clause's condition where the text puts it (`reads._gating_reads`, as
it drops a free decline), so no condition value and no "a condition" word; the mana number's
own chain walk drops it too (`mana._chain_gate`); and each link the clause pays for, and the
sacrifice itself, carries the creatures as `sacrifices` (`reads.creatures_paid_for`: the removal
links in `deaths.death_links`, the card-draw links in `draws._base`, where the "you may" is the
cost's and no option of the gain's own, so plan E35's R6 "an optional trigger" no longer holds
it back; the mana number read the creature given up so already, `mana._creatures_given`, which
the fix round folds into the same walk). The
same caps as an activation cost's then apply: the removal and card-draw numbers no more uses than
the creatures you hold and those that arrive over the card's turns out (`impact.paced`), the
mana number a sacrifice for mana or a land at half the arriving creatures, any other mana link
by the same supply. The default reads (signals, `card_classify`, `_arena_crosscheck`) pass no
clauses and are unchanged.

*Sizes* (the first ruling's commit against this one, `cmp-c2.txt`, `cover2-c2.json`). 26
Commander-legal cards carry such a clause (Ashnod, Flesh Mechanist, Birthing Ritual, Cabal
Therapist, Crovax the Cursed, Kor, Cause of Vengeance, Terror Ballista, Ziatora, the
Incinerator …); 12 move, every one of them a card with the clause, all up, the condition value
gone, limited / Brawl / Commander. The removal number on the opponents' side: Ziatora 0.229 /
0.214 / 0.455 to 0.327 / 0.305 / 0.650, Terror Ballista 0.191 / 0.239 / 0.382 to 0.273 / 0.342 /
0.546 (a kill each attack; it comes back into Commander's removal row, which the first ruling
took it out of: over the slice no net row change, 0.537 at the base, 0.382, then 0.546), Surtland Flinger 0.241 / 0.258 / 0.454 to 0.290 / 0.305 / 0.612; on yours none.
The mana number: Ziatora 1.247 / 1.545 / 1.735 to 3.848 / 6.465 / 6.678 (three Treasures each
end step, its reading before slice 2b), Ashnod 1.455 / 2.056 / 2.347 to 2.782 / 4.067 / 3.353,
Fire Lord Ozai 0.153 / 0.233 / 0.437 to 0.218 / 0.332 / 0.624. The card-draw number: Kor 0.524 /
0.561 / 0.587 to 0.768 / 1.087 / 1.029, Vampire Gourmand 0.542 / 0.583 / 0.538 to 0.774 / 0.933
/ 0.768, Greven, Predator Captain 0.258 / 0.462 / 0.433 to 0.368 / 0.659 / 0.619, Tribute to
Horobi // Echo of Death's Wail 0.664 to 0.949, Sephiroth, Fabled SOLDIER 0.661 to 0.944, Eddie
Brock // Venom, Lethal Protector 0.557 / 0.583 / 0.599 to 0.795 / 0.832 / 0.856. The cap is
one creature a use against the creatures you hold and those arriving over the turns out
(limited: 2.1 + 0.56 a turn out, Ziatora 2.818 against 1.283 uses); it binds on none of the 26
on any board. Some still count once by a word not from the cost, as the ruling leaves them:
the amount of a sacrificed creature's power, which the whitelist does not price (Ziatora's and
Surtland Flinger's damage, Fire Lord Ozai's mana, Greven's cards: read at the first ruling's
ceiling), a back face (Echo of Death's Wail, Venom), "enters or attacks", which has no measured
rate (Sephiroth). The other 14 have no number link the clause pays for (a pump, a discard, a
counter). `bodies` reads no condition and no supply and does not move; no top 40 or top 100
changes. Not moved, as the ruling says: a payment of mana (Mind's Eye 0.445), an "artifact or
creature" (Beetle-Headed Merchants 0.258), a one-shot (Cavalier of Night 0.467).

*Not covered as worded, listed for the owner.* Thomil, the Destroyer's "[0]: You may sacrifice a
creature. If you do, add {B}{B}{B}" is a loyalty ability, not a trigger: it reads the first
ruling's ceiling, 1.056 / 1.337 / 1.751, where read as a cost it would read 1.509 / 1.911 / 4.403
(its reading before slice 2b). Scuzzback Scrounger's "you may blight 1" puts a -1/-1 counter on
a creature of yours and gives none up: 0.586 / 0.613 / 0.631, where read as a cost 1.939 / 2.338
/ 1.926. The other loyalty edges the ruling does not reach, each a "you may sacrifice a creature"
of an ability, not a trigger: Vivien on the Hunt's [+2] ("You may sacrifice a creature. If you
do, search your library …"; no number link today), Grist, the Hunger Tide's [−2] ("You may
sacrifice a creature. When you do, destroy target creature or planeswalker") and Way of the
Deathbringer's granted [−2] ("You may sacrifice a creature. If you do, create a 4/4 green Beast
creature token with trample"). Caesar, Legion's Emperor, which the read missed, is read since
the fix round.

*The fix round* (2026-12-02, after the independent review `drafts/review-slice-2c.md`; scripts
and outputs `~/mtg/tuner-work/cause-graph/impact/slice-2c-fix1/`).

- **The ceiling bounds the uses in the card-draw number.** `link_draws` took the reading with
  the smaller worth, so a link that loses cards (a counted amount read as one card against a
  whole hand given up: Narset, Jeskai Waymaster; Vaultguard Trooper; Duplicity) took the
  reading with MORE uses because its worth was more negative. `impact.count_once_ceiling` is
  the one helper: the repeat reading where it has fewer expected uses (its uses over a game
  times its chance of happening), else once; `link_draws` goes through it. No card's number
  moves (a card's total is never below 0); of the 16 cards with a negative-worth link, 13 now read
  fewer uses (Narset 1.510 to 0.557 on limited, Chandra, Flamecaller 1.314 to 0.523, Duplicity
  0.766 to 0.366, Jackdaw on Commander only) and 3 read the fewer already (Ajani Unrelenting,
  Sensation Gorger, The Unluckiest Planeswalker; `census1-3beb1dee.txt`),
  and the links of one ability now always take the same reading (Nael, Avizoa Aeronaut's did
  not). *Not made as worded in the removal and mana numbers*: there a use's worth differs between
  the two readings (a timed kill read against the board where a creature is, a repeating use
  against the board of each turn it goes off; mana made early worth more over the game), so
  fewer uses would raise 152 removal cards (231 card-board cells, every one up: Murderous
  Betrayal 0.531 to 0.764 on Brawl) and 2 mana cards (Erinis, Gloom Stalker 3.928 to 4.316,
  Purestrain Genestealer 2.128 to 2.431 on Brawl; `cmp-uses-everywhere.txt`). They keep the
  smaller value; no removal link's worth is negative, and the mana links that lose mana (filter
  lands, Cabal Stronghold) are mana abilities, which have no repeat reading. For the owner
  (backlog).
- **One walk for a plain creature of yours given up.** `mana._creatures_given` and
  `reads.creatures_given_up` / `paid_on_resolution` are one walk, `reads.creatures_given_up`:
  the controller's own option (`_choice_before`) to sacrifice plain creatures. The links read it
  on the card's repeating triggers, the mana family on every ability unit, a loyalty ability's
  included (each sacrifice once, however many clauses wait on it); "up to N" keeps each caller's
  answer by `up_to` (N for the mana family, one for the links; no such clause in the pool). On
  every ability unit of every Commander-legal card the one walk gives both old walks' answers but
  on one clause (`census2-33751623.txt`). In it a target whose controller phase leaves untyped is
  the controller's: the option is theirs, and "To sacrifice a permanent, its controller moves it
  from the battlefield directly to its owner's graveyard" (CR 701.21a). The one card it newly
  covers, in any number: Caesar, Legion's Emperor ("Whenever you attack, you may sacrifice
  another creature. When you do, choose two — …"), whose card-draw number goes 0.524 / 0.561 /
  0.587 to 0.768 / 1.087 / 1.029, as Kor, Cause of Vengeance reads (its pre-slice-2b value; no
  other number of it moves). A sacrifice another player performs stays out: Brain Gorgers ("any
  player may sacrifice a creature of their choice. If a player does, counter Brain Gorgers") and
  Prowling Pangolin are unchanged. Mandatory untyped sacrifices before a "when you do" (Minsc &
  Boo, Timeless Heroes; Victimize; Tip the Scales) are no option and neither walk reads them.
- **Corrections.** Over the slice (66527a6b to the fix round, every Commander-legal card,
  `linkdiff-66527a6b-765ba3f4.txt`) the leave links' FACTS change on 27 cards: `sacrifices` on 38
  links, and `conditional`, `own_condition` and `unpriced` on 8 links of 4 cards (Fireblade
  Artist, Surtland Flinger, Terror Ballista, Ziatora, the Incinerator); the card-draw links on 7
  cards (Caesar, Kor, Vampire Gourmand, Greven, Tribute to Horobi, Sephiroth, Eddie Brock) and
  the mana links on 3 (Ashnod, Fire Lord Ozai, Ziatora). The labels (`makes_you_sacrifice`,
  `removes`, `sweeps`) change on none, nor any served signal or `card_classify` answer
  (`lane-guard.txt`, 3,033 cards). Terror Ballista is no net row change (above): over the slice
  the removal row loses 14 / 4 / 29 cards and gains none; the wipe row does not move.
- **The rates the ceiling reads.** On limited they are measured: the attack rate and the combat
  shares (E20), the use-rate table (E28), the land drop, the cast trigger (`data/general_inputs.json`).
  On Brawl and Commander they are limited's, CARRIED (the code says "limited's, stated"); only a
  creature of yours dying or leaving is measured on each board (E24, E25), and the step, loyalty
  and drawing rates are the rules'. 97% of the ceiling's movers on those boards rest on carried
  rates (the review's census: all 149 opponents'-side movers on Commander, 369 of 371 on yours,
  289 of 324 in the card-draw number, all 20 in the mana number), while the stated `event_rate`
  and `spare_mana` leave a link at once. `Board.combat_rate` falls back to the stated
  `event_rate` for a combat event it has no share for, and `impact.repeat_rated` treats any
  combat as rated; no held link hits that today.
- **The removal row's leavers, classed by their text** (the review, "The removal row"; the
  opponents' side, before to after, the board it leaves on). Real removal a player counts on
  (10): General Kudro of Drannith 0.657 / 0.687 / 0.822 to 0.099 / 0.127 / 0.378, Skirsdag
  Flayer 0.808 to 0.389, Kiku, Night's Flower 0.808 to 0.389, Hand of Justice 0.755 to 0.412,
  Rune-Brand Juggler 0.776 to 0.392, Broadside Bombardiers 0.825 to 0.367, Bloodshot Cyclops
  0.638 to 0.392, Flameblast Dragon 0.537 to 0.410, Nefarox, Overlord of Grixis 0.537 to 0.410
  (Commander), Skarrgan Hellkite 0.496 to 0.146 (limited). Deck-dependent or narrow (12):
  Barrage Ogre, Lys Alana Scarblade, Rust Harvester, Apocalypse Hydra, Vikya, Scorching
  Stalwart, Rin and Seri, Inseparable, Jagged-Scar Archers, Keeper of the Dead, Bolrac-Clan
  Crusher, Tiger-Tribe Hunter, Tovolar's Huntmaster, Durkwood Tracker. Not removal anyone counts
  on (19): Aethertorch Renegade, Ballista Watcher, Bjorna, Nightfall Alchemist, Blood Aspirant,
  Fervent Paincaster, Flamewright, Korozda Gorgon, Slag Strider (pings of 1), Creepy Doll,
  Plague Fiend (a coin flip, the opponent's payment), Nimbus Champion, Sage-Eye Avengers
  (bounce), Tainted Specter (a symmetric ping the opponent can decline), Electryte, Gouged
  Zealot, Magus of the Scroll, Marjhan, Order of the Mirror, Trailblazer's Torch. The repeat
  reading drops the unread limit with the word, so it is an upper bound on a fully read
  repeating use: Viscerid Drone's snow-Swamp ability, its cost word dropped, reads 0.4834 where
  its easier Swamp ability, capped by the Swamp supply, reads 0.4670; Skirsdag Flayer's
  "Sacrifice a Human" is capped by all your creatures. And a card whose text guarantees one use
  now reads its use rate below once: Skirsdag Flayer is a Human and can sacrifice itself,
  Rune-Brand Juggler can suspect itself, Skarrgan Hellkite's riot can meet its own restriction
  (Skirsdag 0.808 to 0.389 on Commander). No ruling covers that; for the owner.
