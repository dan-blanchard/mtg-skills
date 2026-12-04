## Amendment, 2026-12-03: one summoning-sickness read

**The cause** (the review of slice 2c, finding 1). CR 302.6: "A creature's activated ability
with the tap symbol or the untap symbol in its activation cost can't be activated unless the
creature has been under its controller's control continuously since their most recent turn
began. A creature can't attack unless it has been under its controller's control continuously
since their most recent turn began." The removal and card-draw numbers waited only for a
trigger on the card's own attack, and not even that for a creature with vigilance, which only
keeps attacking from tapping it (CR 702.20b: "Attacking doesn't cause creatures with vigilance
to tap."). Haste is the exception (CR 702.10b, 702.10c).

**The read.** `deaths.summoning_sick` is the one read, and `impact.sick_wait` turns it into
`use_turns`' wait for all three numbers and `bodies` (the mana number since the fix round, on
the unit each link is read from: `ManaLink.sick`). A use waits a turn when the card is a
creature without haste and the use is a {T} or {Q} ability of its own, one a static of its own
gives it (the card alone, or a group the card is in: "All Slivers have '{T}: …'" on a Sliver,
`crosswalk.filter_takes_in_card`; CR 113.10: an effect that adds an ability states that the
object "has" it), or needs its own attack (`deaths.needs_its_attack`): a trigger on its own
attack, vigilance or not, narrowed or not ("attacks while saddled", CR 702.171b); on another
event of its own attack ("attacks and isn't blocked", CR 509.3g; afflict's "becomes blocked",
702.130a; enlist, 702.154a; becoming renowned, 702.112a); on an event of its own combat that its
attack sets off (becomes blocked, exerted, combat damage to a player); or a boast ("Activate
only if this creature attacked this turn", CR 702.142a; "while it is attacking" alike). A
keyword's own attack trigger read as a link with no unit (mobilize, CR 702.181a; decayed;
firebending, 702.189a) waits the same way (`deaths.keyword_trigger_sick`). Mobilize's trigger is
also a unit, which makes the tokens: phase types it as an `attacks` trigger watching nothing,
as it types "Whenever you attack" (which asks nothing of the card's own attack and does not
wait), so it is read off the card's Mobilize keyword and its tokens entering attacking
(`deaths._mobilize_trigger`), and its tokens wait as its sacrifice does. Combat damage to a
player does not wait on a card with ninjutsu or sneak (CR 702.49a, 702.190b): put onto the
battlefield attacking it is unblocked (CR 508.4, 508.4d) and can deal that damage the turn it
arrives; its controller picks the route and a free choice reads the outcome best for the thing
counted (the standing ruling; wrong, since the route has a cost: the amendment "a card that can
enter attacking has two routes, weighed" replaces it). It never "attacked" (CR 508.4), so its attack trigger still
waits (`deaths._enters_attacking`, read off `ConceptTree.card_alt_costs`). A Vehicle waits for
the same uses, since crewed it becomes an artifact creature (CR 301.7, 702.122a), as before for
its attack trigger. An event its block sets off as well (attacks or blocks, blocks or becomes
blocked, combat damage to a creature) waits only as far as its attack goes: a blocker asks no
time under its controller's control (CR 509.1a), so on the round the card arrives the use comes
at its block's share of the round's rate (`Board.combat_rate(event, attacking=False)`,
`use_turns`' `arrival_share`). An Aura's or Equipment's trigger on its creature's combat does
not wait: the creature it is on need not have arrived with it (the review's what-if wrongly
touched Laccolith Rig and Trailblazer's Torch). Nothing outside the shared walks is read; no
number is typed.

**A one-shot that waits** goes off the turn after each copy arrives (`impact.once_after`): the
copy's arrival share times the board's reach of that turn and, where the number reads what the
card is, the share of such copies still out by then (the repeating path's first weight; the
loyalty ultimate's reading). It is never above the use with no wait. It replaced a card one mana
dearer (`once(mana_value + wait)`), which read above the no-wait share for every limited six-drop
and not at all past mana value six, where the arrival rows stop. A one-shot whose own mana is
asked later still waits for that mana.

The stand-in survives in two branches of `use_turns`, both counted by the fix round's
verification (`drafts/verify-slice-sickness-fix1.md`, findings V2 and V3;
`verify-slice-sickness-fix1/oneshot-b2eb78b2.txt`):
- **An ability that asks at least one mana more than its card** (`asked >= mana_value + wait`)
  still reads `once(asked)`, with no stay: 83 cards, 138 rows a board (Akki Scrapchomper, Cruel
  Sadist, Denethor, Draconic Disciple). It is a cliff: Dismissive Pyromancer ({1}{R}), "{2}{R},
  {T}, Sacrifice this creature: It deals 4 damage to target creature", reads 0.7475 on limited,
  where the same card with an {R} ability would read 0.5079 by `once_after`.
- **A one-shot at a step the cast turn has passed, and a landfall one-shot** (no sickness, `wait`
  0) keep `once(mana_value + passed)`: 219 cards, 332 rows a board. Ten limited rows on six
  six-drops read above their own no-wait value (Child of Gaea, Cosmic Horror, Drifting Djinn,
  Thopter Assembly, Ratcatcher, Aesi, Tyrant of Gyre Strait: 0.6149 against 0.5937); seven-drops
  and up never wait.

Both are consistency fixes the rules support, for a later slice ("a one-off use is counted where
its card is still out", the backlog), not rulings.

**The mana number on the one read** (the fix round). The first commit kept the mana number's
own wait (`mana_impact._waits`, `_ATTACKING_EVENTS`), reporting that the one read would move it
on 44 cards. The independent review (`drafts/review-slice-sickness.md`, section "The mana
number's 44 cards, adjudicated") found that account wrong on 3 and adjudicated the rest by CR
302.6 (it binds a creature's {T} ability, a granted one included, and nothing binds a
noncreature): read on the unit, not on the link's applied facts, Orochi Merge-Keeper, Mul Daya
Channelers and Honored Hierarch were no disagreement (the one read waits for them too). The
duplicate is deleted: each link carries the one read on its unit (`ManaLink.sick`) and
`mana_impact._wait` keeps only the waits that are no sickness (an activation of a card that
enters tapped, CR 614.1d; one asking mana, stated). The mana number moved, against the commit
before, on 30 cards:
- **down on 15:** a creature's {T} that makes a mana token, whose token link described the
  token's own {T} (Black Market Tycoon 2.771 to 1.939 on limited, Glittermonger, Kibo, Svella,
  Fain, Sanar, Undercity Scrounger); a Vehicle's own combat (Aerial Surveyor 2.115 to 1.400,
  Careening Mine Cart, Colossal Plow, Rocketeer Boostbuggy, The Belligerent, Hoard Hauler, RMS
  Titanic); Gilded Ghoda's saddled attack;
- **up on 15:** the holder is no creature or the card has haste (Goldspan Dragon 1.694 to 2.137,
  Galazeth Prismari, Mm'menon, Nexos, Old-Growth Troll, Harold and Bob, Hydro-Man, Princess Yue,
  Ozai, the Phoenix King 1.927 to 2.924, Emrakul, the Exigent Doom's land); the grant leaves
  the card out, so holders already there tap at once (Esika, Thranduil the Strategist, Jaheira,
  Brightcap Badger); Llanowar Mentor (below);
- **not moved:** the group grants the card is in (Gemhide and Manaweft Sliver, Citanul
  Hierophants, Enduring Vitality, Inga and Esika, Battery Bearer, Ambulatory Reactor, Clement,
  Sachi, Joraga Treespeaker, Rok-Tahk), Orochi Merge-Keeper, Mul Daya Channelers, Honored
  Hierarch, and Rishkar, Peema Renegade, whose "each creature you control with a counter on it"
  the shared filter read takes in Rishkar (its own enters trigger can put the counter on it).

**What moved** (`~/mtg/tuner-work/cause-graph/impact/slice-sickness/`: `pool.py`,
`pool-base.json`, `pool-new.json`, `sickunits.py`, `compare.py`, `compare.txt`). Over the
32,573 Commander-legal cards on the three boards (limited / Brawl / Commander):

| number | movers | direction |
|---|---|---|
| removal, opponents' side | 99 / 98 / 98 | down, but one cell |
| removal, your side | 58 / 57 / 57 | down |
| cards | 155 / 157 / 155 | down |
| bodies | 37 / 37 / 37 | down |
| mana | 0 / 0 / 0 | |

306 cards move, every one with a use the read newly holds back: combat damage to a player 186,
becomes blocked 54, an attack trigger on a vigilance creature 15, boast 11, blocks or becomes
blocked 10, combat damage to a creature 10, attacks or blocks 8, exert 4, a Vehicle's combat
damage 3, two of these 5. Examples, limited (Commander): Saprazzan Heir 0.8292 to 0.5802 cards;
Dromar, the Banisher 0.4554 to 0.2556 (2.4150 to 1.5185) creatures; Oros, the Avenger 0.2842 to
0.1595 (1.1679 to 0.7343); Yennett, Cryptic Sovereign 1.1267 to 0.6449 (1.5747 to 1.0833)
cards, where the review's what-if (1.426) waited only the held-back reading and Yennett's draw
is not held back.

**The one cell up** in the first commit, Mordant Dragon on limited (0.4162 to 0.4310), came
from the dearer-card proxy; the fix round's `once_after` reads it 0.2184 / 0.2539 / 0.5095
(limited / Brawl / Commander). The review's 0.3357 / 0.3059 / 0.6793 left out the copy's stay
to the next turn.

**Rows.** The removal row loses 8 cards on limited (Ashmouth Hound, Evil Eye of Urborg, Laccolith
Warrior, Ornery Goblin, Shockmaw Dragon, Skewer Slinger, Swathcutter Giant, Sylvan Basilisk), 6
on Brawl (Acolyte of the Inferno, Electryte, Knight of the Mists, Laccolith Grunt, Laccolith
Titan, Laccolith Warrior) and 9 on Commander (Demon of Loathing, Dripping Dead, Electryte,
Engulfing Slagwurm, Grotesque Hybrid, Hapatra, Vizier of Poisons, Mephitic Ooze, Phage the
Untouchable, Spark Mage). The wipe row does not move.

**Lanes and tuner reads** (`lanes.py`, `lanediff.py`, `lane-guard.txt`: the 306 movers and 2,000
seeded with seed 11). Production `extract_signals` and the three labels differ on 0 cards. The
only link fact that changes is `sick` (143 leave links on 130 cards, 160 draw links, 37 body
links; no mana link); `BodyLink` gains `combat`. The tuner's reads of the removal number move
on movers only: `roles.removals_a_game` 265 card-board cells, `labels.creature_removals` 295,
`removes_for_a_row` 23, `issues._own_deaths_made` 160, `issues._sacrifices_made` 21.

**Tests.** `test_links_summoning_sickness.py`: Dromar, Oros, Yennett, Shadowmage Infiltrator,
Engulfing Slagwurm and Tuskeri Firewalker move, worked by hand; Glorybringer (haste), Trailblazer's
Torch (an Equipment) and Dark Confidant (an upkeep trigger) do not. Saprazzan Heir's test in
`test_links_count_once_ceiling.py` now pins the wait. With the old read in place, 26 of them fail
(`tests-oldread.txt`).

**The fix round** (`~/mtg/tuner-work/cause-graph/impact/slice-sickness-fix1/`, one commit a
finding, each pool run against the commit before: `compare-f1.txt`, `compare-f4.txt`,
`compare-f2.txt`, `compare-f3.txt`). F1, the missed own-attack shapes: 20 cards down (Ophidian
0.795 to 0.749 cards on limited, Bridled Bighorn 0.809 to 0.493 bodies). F4, the one-shot that
waits: 528 cards down, the removal row losing 8 / 4 / 26 more. F2, the mana number: the 30
above. F3, ninjutsu and sneak: 26 cards' damage triggers stop waiting; the 14 carrying one in a
number go back to their value before the slice exactly (Ninja of the Deep Hours 0.351 to 0.576
cards, Throat Slitter 0.240 to 0.413). The whole slice against be502fcf (`compare-slice.txt`):

| number | movers (limited / Brawl / Commander) | direction |
|---|---|---|
| removal, opponents' side | 213 / 197 / 235 | down |
| removal, your side | 228 / 262 / 237 | down |
| mana | 137 / 142 / 139 | down, but 14 up |
| bodies | 38 / 39 / 39 | down |
| cards | 242 / 285 / 262 | down |

779 cards move. The 14 above their value before the slice are the mana number's: the nine whose
holder is no creature or which have haste, the four whose grant leaves them out, and Llanowar
Mentor. The removal row loses 16 / 10 / 35 cards and gains none; the wipe row does not move.
Production `extract_signals`, the leave, mana and draw labels and `card_classify`'s card-only
answers differ on none of the 779 movers and 2,000 more (seed 1203; `guard-diff.txt`); the
tuner's reads of the removal number change on movers only.

**The second fix round** (its verification `drafts/verify-slice-sickness-fix1.md`, finding V1;
`~/mtg/tuner-work/cause-graph/impact/slice-sickness-fix2/`). Mobilize's tokens wait: the 13
Commander-legal cards with the keyword move, in `bodies` only and down on every board (Voice of
Victory 2.3275 to 1.6288 on limited, its hand value; Dalkovan Packbeasts 2.8616 to 1.8586); no
other number or row moves (`compare-fix1.txt`, `movers-fix1.txt`), nor `extract_signals` or the
labels on the 13 and 2,000 more (seed 1204, `guard-diff.txt`). With it the slice moves 792
cards, `bodies` on 51 / 52 / 52.

**Left as limits.** Llanowar Mentor's mana still RISES when its {T} waits (2.008 to 2.076 on
limited): `mana_impact._lasting` counts a token made on own turn t over the arrival rows of a
card of mana value t, so a token made late is credited turns before it was made, divided by
the reach of t; read at its root (the token arrives on t) 47 cards move, 17 up on limited
(`compare-f6x.txt`, an experiment), its own slice. Tokens a card makes itself are read as able
to tap at once under its own group grant (Thranduil the Strategist's Elves, Brightcap Badger's
Saprolings): the grant leaves the card out, and holders already there can. `bodies` applies the
flat event rate, not the combat rate, to a combat trigger's block share (Koma, World-Eater reads
58.7% above the review's hand value; older than the slice). "Enters or attacks" keeps the stated
event rate (its enters half needs no attack). Yennett, Cryptic Sovereign's two arms ("cast it",
"draw a card if you don't") add to 1.75 cards a use where they look exclusive (ruling R13); older
than the slice.
