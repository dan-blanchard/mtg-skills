## Amendment, 2026-12-03: a one-off use is counted where its card is still out

**The cause.** A use that happens once, on a turn later than its card arrives, happens only in
the games that reach that turn and in which the card is still out. `impact.once_after` reads it
so: for each copy, its arrival share, times the board's reach of the turn of use, times the
copy's own stay to that turn (`_still_out`, by class, mana value and cast turn on limited). The
summoning-sickness amendment built it for a use that waits out sickness. Two branches of
`use_turns` still read a later one-off as "a card that costs as much as the ability asks"
(`once(asked)`, `once(mana_value + passed)`), which knows no stay and, past the arrival rows'
last mana value (7), no wait. This slice moves both onto `once_after` (one commit each). Scripts
and outputs: `~/mtg/tuner-work/cause-graph/impact/slice-one-off-timing/` (`pool.py`,
`compare.py`, `census.py`, `handwork.py`).

**The test of a mover** (the coordinator's ruling of 2026-12-03, replacing the brief's "every
mover goes down"): the use COUNT goes down or stays; no one-off use count is above the same use
with no wait; a number may rise only where the uses that drop out were worth less than nothing in
that number (the mana number nets the mana a use spends) and the use that remains is earlier,
and each such riser is listed.

**1. An ability that asks more mana than its card** (V2 of the sickness fix round's
verification). A one-off held back by a wait whose ability asks at least one mana more than its
card (`asked >= mana_value + wait`) read `once(asked)`. It now goes off on the first own turn
after each copy arrives that its wait is over and its own mana is there (`once_after`'s `ready`,
`board.arrival.first(asked)`: the stated rule of 2026-11-29, the later of the card's mana value
and the ability's mana), by reach and the copy's stay to that turn. Of the 83 cards' 138 rows a
board every one counts fewer uses but one, and none is above its no-wait share
(`census-p1.json`): Kaleidostone's mana use on limited rises from 0.6687 to 0.6836 (its
no-wait share is 0.8300; its mana number is 0 before and after, five mana in and five out, so
a comparison of the numbers does not show it; the slice's review, finding F1). Against 4014d9d3
(`compare-p1.txt`) 31 cards move: removal theirs 8 / 8 / 8, yours 25 / 25 / 25, cards 6 / 6 / 6,
bodies 3 / 3 / 3, mana 5 / 4 / 5 (limited / Brawl / Commander), every one through such a use
(read off the call's own arguments on both trees), every mover's use count down. Dismissive Pyromancer
("{2}{R}, {T}, Sacrifice this creature: It deals 4 damage to target creature") 0.7475 to 0.5286
creatures on limited, exactly the same card with an {R} ability (0.5286 at 4014d9d3; the
verification's 0.5079 does not reproduce there); Fire Shrine Keeper ({7}{R}) 0.7896 to 0.3649;
Shore Keeper 1.7525 to 0.8099 cards. One number rises: **Oashra Cultivator**'s mana on limited,
0.8756 to 0.9656 ("{2}{G}, {T}, Sacrifice this creature: Search your library for a basic land
card, put it onto the battlefield tapped, then shuffle", on a {G} creature). Its uses fall,
0.8372 to 0.6409, but the ones lost are late: the three-drop row it read cast on turns 7 and up,
where a tapped basic is worth less than the {2}{G} the use spends (2.884 mana on turn 3, 0.248 on
6, −0.331 on 7, −3.0 on 20); the use now falls on turn 3 (0.3128 of 0.6409). On Brawl and
Commander it falls (1.3893 to 1.1165, 2.1530 to 1.4177). The removal row loses Lightning-Core
Excavator on Commander (0.7230 to 0.4127); the wipe row does not move.

**2. A one-off at a step already passed, and a landfall one-off** (V3). A one-off with no wait
at a step of your own turn the cast has passed (your upkeep, draw step or first main phase; CR
500.1, 501.1) or on a land of yours entering read `once(mana_value + 1)`: above its own no-wait
share for ten limited rows on six-drops, and never later at all for a card of mana value seven or
more. It now goes off the turn after each copy arrives, by reach and stay (`once_after`, the
same composition). The 219 cards' 332 rows a board all count fewer uses; after it no row of
either branch reads above its no-wait share (`census-p2.json`; the 88 left are the no-wait
branch above). Against part 1's commit (`compare-p2.txt`) 209 cards move, all down, every use
count down, no number up: removal theirs 24 / 24 / 25, yours 98 / 98 / 99, mana 26 / 26 / 26,
bodies 3 / 3 / 3, cards 87 / 86 / 87. Child of Gaea and Thopter Assembly (their own leaving at
their first upkeep) 0.6149 to 0.3116 on limited, below the six-drop's no-wait 0.5937; Elder
Spawn ({4}{U}{U}{U}) 0.6149 to 0.3217; Seer's Sundial's landfall draw 0.4447 to 0.3392 cards.
The removal row loses Raka Sanctuary on limited, Guild Feud and Raka Sanctuary on Brawl, and
Biting Tether, Glistening Oil, Goblin Kaboomist, Guild Feud and Innocent Traveler // Malicious
Invader on Commander; the wipe row does not move. `once` is now used only for a one-off on the
turn its card arrives (and, with no wait, the dearer reading of one asking more mana, below).

**Left as they are** (the coordinator's ruling of 2026-12-03): a one-off that asks more mana than
its card with NO wait (a noncreature's or a land's spend-the-card ability) keeps
`once(max(mana_value, asked))`: 423 cards (649 rows a board). 88 limited rows already read above
their no-wait share (lands of mana value 0 with an {N} ability, Champion of Stray Souls, Soul of
Ravnica, Tomb Blade); the composition would raise the use count on 139 / 20 / 0 cards (the
Lockets 0.6888 to 0.7487, In the Trenches 0.5503 to 0.6638: a cheaper card's arrival row is cast
more often than a dearer one's) and lower it on 279 / 374 / 394 (`census-summary-4014d9d3.txt`).
These are the abilities the owner ruled wait for a measurement: the use-rate table's rows for
abilities costing four or more are re-measured first, then this comparison is run again. Also
left: the loyalty ultimate (`once(mana_value + loyalty_wait)` times the walker's stay), the mana
number's `ManaLink.delay` (Replicating Ring: its start shifted by the turns its counters take),
`transformed_once` (a card one mana dearer, stated) and `at_chapter` (a Saga's later chapter,
reach only, no stay).

**3. A made token's own lasting mana** (F6 of the sickness slice's review). `mana_impact._lasting`
priced a token made on own turn t over the arrival rows of a CARD of mana value t: a share of whose
seen copies are never cast and the rest cast later, so an early token read about half its turns,
and, the rows stopping at mana value 7, a late token was credited turns before it was made
(divided by the reach of t), so its lasting mana ROSE past turn 6 and Llanowar Mentor's mana rose
when its {T} was made to wait. A token made on turn t is in play from turn t: `_lasting` now
reads `impact.from_turn` (the reach of each later turn times the stay of what arrived that turn,
no arrival model), on the stay the board reads for a token (`_still_out` with no mana value:
`Board.stay_by_cast_turn`, E29's stay by class and cast turn, for a noncreature token on limited,
else `survives_other`; `survives_mana_creature` for a mana creature token). A land put onto the
battlefield was already read so (no arrival class: on curve) and does not move. `turn_weights`
and `arrival_profiles` share the same helper; no other number moves. Against part 2's commit
(`compare-p3.txt`) the mana number moves on 45 / 47 / 47 cards, every one through a made
token's lasting mana, its use counts unchanged: down on 28 / 44 / 44 (Llanowar Mentor 2.0763 to
1.4445 on limited, 2.9762 to 1.6434 on Brawl; Replicating Ring 23.84 to 14.36; Dyfed, the Guiding
Hand 12.92 to 6.02), up on 17 / 3 / 3. Every riser makes its token once and early, its use
counted on the card's arrival turn or soon after (`risers-p3.txt`, with each card's text and its
uses' worth by turn), where the new worth is higher: a tapped Powerstone made on turn 2 is 4.952
mana on limited (it read 2.411), on turn 4 3.315 (1.534). The 17 on limited: Arbalest Engineers,
Argothian Opportunist, David and Carol Marcus, Creators, Junkyard Genius and Thran Spider (a
token as each enters) and Urza, Powerstone Prodigy (on a discard, read once), 1.8905 to 2.2941;
Horned Stoneseeker and Wreck Hunter (as each enters) 2.0786 to 2.8396; Dora Milaje Elite 1.4550
to 1.9877; Stone Retrieval Unit 1.7372 to 1.8496; The Mana Rig (on a multicolored cast, read
once) 1.7937 to 2.0365; Ashnod, Flesh Mechanist (on its attack) 2.7816 to 2.8201; and Shuri's
Fabricator, The Brothers' War, Slagstone Refinery, Static Net and Vibranium Mining Mech (four-mana
cards, up 0.2% or less: their early gain all but matched by the late tail they lose). On Brawl
and Commander the lost late tail outweighs the gain on all but Dora Milaje Elite, Horned
Stoneseeker and Wreck Hunter (each up 1.2% or less). The rows do not move. Horned Stoneseeker's
"When this creature leaves the battlefield, sacrifice a Powerstone" is not read by the number (as
before).

**The whole slice** (4014d9d3 to the simplify pass, `compare-slice.txt`): 287 cards move, each
through one of the three reads (tagged off the call's own arguments on both trees). Removal
theirs 32 / 32 / 33 and yours 123 / 123 / 124, bodies 6 / 6 / 6 and cards 93 / 92 / 93, all down;
mana 76 / 77 / 78, up only on Oashra Cultivator (limited) and part 3's 17 / 3 / 3. The removal
row loses Raka Sanctuary on limited, Guild Feud and Raka Sanctuary on Brawl, and Biting Tether,
Glistening Oil, Goblin Kaboomist, Guild Feud, Innocent Traveler // Malicious Invader and
Lightning-Core Excavator on Commander; it gains none, and the wipe row does not move. No number
outside the movers differs from 4014d9d3, to the last bit. Production `extract_signals`, the
leave, mana and draw labels, `card_classify`'s answers and `roles.is_ramp` differ on none of the
287 and 2,000 more (seed 1205, `guard-diff.txt`); the tuner's reads of the removal number
(`roles.removals_a_game`, `labels.creature_removals`, `removes_for_a_row`,
`issues._sacrifices_made`, `issues._own_deaths_made`) change on movers only. No function the
slice changed is called outside `_analysis/links/`; they reach `roles`, `need_reads` and
`_tuner.issues` only through `impact`, `bodies` and the labels. The standing checks pass
(`standing-checks-1a67c12a.txt`); the draw check's rank agreement is 0.469 before and 0.470 after,
its median 0.909 and 0.908.
