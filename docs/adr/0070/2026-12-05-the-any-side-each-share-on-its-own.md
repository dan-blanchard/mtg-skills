## Amendment, 2026-12-05: the "any" side: each share on its own, added

The removal number is asked for a side: "yours", "theirs", and "any", which a commander need
page reads when the commander's trigger watches any creature dying or leaving. The owner's
ruling G59 (2026-12-04, table step B1-3), in the owner's words: "A page that watches ANY
creature dying reads each player's share on its own, and adds them. For a link where each
player decides for their own permanents, the "any" side is the controller's share read as
the controller's own option plus every other player's share read as theirs (the one
condition value, their pick), never the whole link as another player's (the build before:
Possessed Portal 0.64) and never the whole link as the controller's (12.4)." ("Each share on
its own (Recommended)".) Fix round 1 of B1-3 built it for Possessed Portal alone. This slice
measured where the rest stand and built it where the shares are already separate.

Scripts and outputs: `~/mtg/tuner-work/cause-graph/impact/table-any-side/` (card text and
rulings from `kit/card.sh`, `cards-1.txt`, `cards-2.txt`, `item5/cards-item5.txt`; rules from `rules-lookup`
on the 2026-06-19 rules file, `rules.txt`; the item 1 measurement `measure.py` and its hand
sort `sort.py`, `item1/`; hand values `hand/hand_b.py` → `hand_b.txt`; the item 5 census
`census5.py`, `item5/`; one kit dump per code commit with its `verdict-*.txt`).

### Item 1: the measurement (before anything was built)

`measure.py` takes, on the whole bulk (35,454 cards), every counted leave link built on
another player's share with `whose` "either", `role` "effect" and one of: a sacrifice (the
player who sacrifices picks their own, CR 701.21a: "A player can't sacrifice something that
isn't a permanent, or something that's a permanent they don't control."), a victim's pick
(`impact._victim_picks_another`), a link the controller's share builds apart (a decider who
may be the controller), or the active player's permanent (`active_player`). 180 cards. For
each, on the three boards: "yours", "theirs", "any", and yours + theirs with each side capped
as today; and per link the same four (`card_link_impact`). Each card was put in its shape by
hand from its text (`sort.py`'s map; `item1/table-by-shape-8fbb071c.txt`). Commander values.

| shape | cards | "any" against yours + theirs (Commander) | examples |
|---|---|---|---|
| a: one use takes from every player at once | 87 (The Pit's chaos trigger among them) | per link equal on every card but Possessed Portal, built in B1-3 (two cards read lower per card, from other links: Earth-Cult Elemental's d20 rows are exclusive, Garruk, Veiled Butcher's +2 takes one creature of whichever side) | Possessed Portal, Garruk, Veiled Butcher's −2 ("Each player sacrifices a creature of their choice."), Earth-Cult Elemental |
| b: a step trigger of each player's turn that takes from that player | 17 (Curse of the Cabal's suspended trigger among them) | 11 below, 6 above | Smokestack 2.916 / 4.431, Woebringer Demon 1.720 / 2.226, Call to the Grave 11.027 / 10.020 |
| c: an event trigger, each event one player's | 4 | all below | Aether Barrier 0.142 / 0.771, Tainted Aether 0.419 / 1.965, Nature's Wrath 0.125 / 0.431, Phyrexian Obliterator 0.221 / 1.089 |
| d: every player's permanents read as one take | 3 | all below | Fade Away 0.151 / 0.776, Words of Wind 0.334 / 1.557, Tradewind Rider Avatar (legal nowhere) |
| e: one object of whichever player | 22 | all below (each one take, of one player) | Slow Motion 0.608 / 1.237, Plague Fiend 0.341 / 0.827, Cruel Reality (one player, the enchanted one) |
| one target or chosen player, who picks their own | 34 | all below (one take, of whichever player) | Diabolic Edict 0.865 / 1.491, Liliana of the Veil, Gatekeeper of Malakir |
| fits none (listed with text in the table; two Un-cards skipped besides) | 11 | | below |

What "any" computed before, shape b (`impact.per_use`, `_turns`, `link_impact`): one use on
every player's turn (`_turns` on "any": opponents + 1 turns a round), each use the LARGER of
what your side and one opponent's side gives up (`per_use`'s edict branch: "one player
sacrifices: whichever side it is"), your side at the victim's quarter (`Board.victim_creature`,
0.25) wherever the filter admits a noncreature permanent (G58's pick is read on "yours" only:
`yours_to_pick` is False on "any"), under one cap over both sides (`_ever` on "any"). A link
counted once read once over both sides, at the larger side. So "any" read below yours +
theirs where your side lost its pick (Smokestack, Braids, Cabal Minion, Doom Foretold,
Dystopia, Blood Clock, Umbilicus) or where a once-counted link was read once for both shares
(Woebringer Demon, Kuon's Essence, Keldon Twilight, Pillar Tombs of Aku), and above where a
filter naming only creatures made each opponent's upkeep take what the larger side gives up
(Call to the Grave, Defiler of Souls, Ruthless Winnower) or where a move or destroy weighed
the sides by their players over every turn under one cap (Sunken Hope, The Abyss, Magus of
the Abyss, a little above).

Fits none (left on today's reading; Commander "any" / yours + theirs): a trigger granted to
every creature on its holder's controller's upkeep (Magus of the Tabernacle, "All creatures
have "At the beginning of your upkeep, sacrifice this creature unless you pay {1}."" 0.883 /
1.705; Pendrell Mists; Vile Consumption): no link fact says each holder's controller; "any
number of target players each ... sacrifice a creature" (Priest of Forgotten Gods 0.569 /
1.111); "You and that player each sacrifice a creature" (Infernal Offering 0.837 / 1.442);
"any player may sacrifice" (Brain Gorgers, Prowling Pangolin: one take, any one player's
option); an opponent's permanent read either (Davriel, Soul Broker's +1, Demon of Wailing
Agonies' "that player" dealt combat damage); each opponent's upkeep with YOUR target
(Persistent Constrictor 2.888 / 2.526, Tooth Collector: "any" reads above "theirs" alone,
which the text gives; you pick, so not G59's shape: the backlog). Two Un-cards skipped.

### What changed, per item (each its own commit)

2. Shapes a and b (`impact._read_by_share`, the condition `impact._each_share` now asks).
   Shape a needed nothing new: per link "any" already equals yours + theirs on every card
   but Possessed Portal. Shape b: a link that takes the active player's permanent on every
   player's turn (`DeathLink.active_player` with `turns` "each") is read on "any" as your
   share as the "yours" number reads it plus the opponents' as the "theirs" number reads it,
   each capped at its own side's supply: each use is one player's (CR 102.1: "The active
   player is the player whose turn it is."), and the two numbers already count the uses on
   your turns and on the opponents' (`_turns`). Seventeen cards move on "any", nothing else
   (below). Tests: Woebringer Demon and Pillar Tombs of Aku on literal hand values
   (`hand/hand_b.txt`), Call to the Grave's relation.
3. Shape c: NOTHING BUILT. Every such trigger reads the one stated, pooled `Board.event_rate`
   (0.5 a turn, every player's events together) on every side; the board has no per-player
   rate for a creature spell cast, a creature entering, a permanent of a colour entering or
   damage dealt to the card (`Board.arrivals` is one per-player figure, the same for every
   player, which these triggers do not read). Adding today's "yours" and "theirs" would count
   each event on both sides. The backlog entry names the missing input. (The review, below:
   for a creature entering the per-player figure does give the split; what is missing there
   is the choice of which rate the trigger reads.)
4. Shape d: STOPPED. Words of Wind's "each player returns a permanent they control to its
   owner's hand" is phase's `Bounce` under `player_scope: All`, a move: `deaths._death_link`
   sets `each_player` for a sacrifice only and `impact._edict` / `_each_side` read only a
   sacrifice. Fade Away's "For each creature, its controller sacrifices a permanent of their
   choice unless they pay {1}." (its ruling: "each player counts up the number of creatures
   they control, then they make the required number of payments and/or sacrifices") is a
   `Sacrifice` by `ParentTargetController` under phase's `repeat_for` over every creature: no
   shared read gives each player their own count. Both need more than the link's reach and
   player, and both would move the "theirs" number (one take today, where each opponent gives
   one up). The backlog says what each needs.
5. Plague Fiend's own side (`boosts._dealt_combat_damage_by_yours`, read in
   `boosts.object_recipient`'s `EventTarget`): in a trigger on combat damage dealt to a
   creature by the card itself or a creature of yours, the damaged creature blocks the source
   or is blocked by it, so another player controls it (CR 509.1a: "The defending player
   chooses which creatures they control, if any, will block."; CR 510.1c: "A blocked creature
   assigns its combat damage to the creatures blocking it."; CR 510.1d: "A blocking creature
   assigns combat damage to the creatures it's blocking."), as the creature in combat with the
   card is read (`_event_object`). The leave links' side follows (`deaths._it_side`). Census
   of the shape (`item5/census-*.json`, 67 cards with such a trigger): 13 cards turn their
   link to "theirs"; Toxin Sliver ("Whenever a Sliver deals combat damage to a creature")
   watches any player's Sliver and stays either; the trigger's other effects on the damaged
   creature (Kashi-Tribe Warriors' tap, no leave link) change no number or lane.
   An Equipment's creature (`AttachedTo` source: Bob the Claymore, Giant's Skewer, Sleeper's
   Robe, Super State) names no damaged creature in a leave link and keeps either.

### Every mover

Item 2, the "any" side (limited / Brawl / Commander; "yours" and "theirs" moved on no card:
`verdict-681c4095-vs-baseline.txt`). After equals yours + theirs on every card but Curse of
the Cabal, whose spell ("Target player sacrifices half the permanents they control") is one
take of whichever player and stays so:

| card | before | after |
|---|---|---|
| Blood Clock | 0.871 / 0.848 / 2.662 | 1.988 / 1.986 / 4.431 |
| Braids, Cabal Minion | 0.775 / 1.152 / 2.357 | 1.590 / 2.313 / 3.196 |
| Call to the Grave | 2.763 / 3.293 / 11.027 | 2.634 / 3.072 / 10.020 |
| Curse of the Cabal | 0.256 / 0.215 / 0.284 | 0.616 / 0.459 / 0.649 |
| Defiler of Souls | 2.003 / 3.575 / 8.078 | 1.738 / 2.656 / 6.342 |
| Doom Foretold | 0.869 / 0.800 / 2.654 | 1.904 / 1.764 / 4.003 |
| Dystopia | 0.114 / 0.082 / 0.112 | 0.547 / 0.396 / 0.534 |
| Keldon Twilight | 0.460 / 0.350 / 0.440 | 0.855 / 0.642 / 0.798 |
| Kuon, Ogre Ascendant // Kuon's Essence | 0.837 / 0.876 / 0.901 | 1.424 / 1.314 / 1.432 |
| Magus of the Abyss | 2.832 / 3.642 / 7.641 | 2.772 / 3.474 / 7.452 |
| Pillar Tombs of Aku | 0.393 / 0.328 / 0.423 | 0.731 / 0.602 / 0.766 (hand 0.7313 / 0.6020 / 0.7663) |
| Ruthless Winnower | 2.537 / 4.105 / 8.785 | 2.319 / 3.216 / 7.319 |
| Smokestack | 0.905 / 0.900 / 2.916 | 1.988 / 1.986 / 4.431 |
| Sunken Hope | 2.689 / 3.166 / 10.231 | 2.663 / 3.131 / 10.162 |
| The Abyss | 3.408 / 3.268 / 10.341 | 3.377 / 3.233 / 10.264 |
| Umbilicus | 0.091 / 0.075 / 0.091 | 0.477 / 0.396 / 0.509 |
| Woebringer Demon | 1.460 / 1.600 / 1.720 | 1.971 / 2.000 / 2.226 (hand 1.9726 / 1.9998 / 2.2259) |

Hand values (`hand/hand_b.py`, `data/arrival.json` and the spread tables only): Woebringer
Demon ("At the beginning of each player's upkeep, that player sacrifices a creature of their
choice. If the player can't, sacrifice this creature.") is counted once on each side: on your
upkeep you control the Demon, so you have a creature to give up (1); the active opponent has
one at 1 − their_spread[0][0]; the card leaves once. Commander 0.8599 + 0.8599 × 0.5887 +
0.8599 = 2.2259. Pillar Tombs of Aku: both shares read its "may" at the condition value (the
"yours" number as main reads it): 0.8340 × 0.7239 × 0.70 + 0.8340 × 0.5887 × 0.70 = 0.7663.
Limited's cast share is 0.0005 under the hand sum (`arrival.json`'s row is a turn longer than
limited's `reaches`). Counting once on each share and adding is the ruling's reading: each
share as its own number reads it.

Item 5, the "yours" side to 0 ("theirs" unchanged on all; `verdict-09d48b9b-vs-681c4095.txt`:
13 cards, death and leave link facts on the same 13, no lane). Limited / Brawl / Commander,
"yours" before, and "any" where it moved (to "theirs"):

| card | yours before | any before → after |
|---|---|---|
| Creepy Doll | 0.181 / 0.293 / 0.283 | unchanged |
| Dripping Dead | 0.204 / 0.364 / 0.370 | unchanged |
| Grotesque Hybrid | 0.258 / 0.419 / 0.404 | unchanged |
| Mephitic Ooze | 0.258 / 0.419 / 0.404 | unchanged |
| Obelisk Spider | 0.202 / 0.322 / 0.222 | 0.256 / 0.396 / 0.278 → 0.103 / 0.193 / 0.107 |
| Ohran Viper | 0.837 / 0.876 / 0.901 | 0.837 / 0.876 / 0.901 → 0.587 / 0.438 / 0.839 |
| Phage the Untouchable | 0.208 / 0.323 / 0.350 | unchanged |
| Plague Fiend | 0.481 / 0.570 / 0.487 | unchanged |
| Serpentine Basilisk | 0.788 / 0.843 / 0.883 | 0.788 / 0.843 / 0.883 → 0.553 / 0.422 / 0.822 |
| Sosuke, Son of Seshiro | 0.788 / 0.843 / 0.883 | the same as Serpentine Basilisk |
| Stinkweed Imp | 0.382 / 0.521 / 0.463 | unchanged |
| Stone-Tongue Basilisk | 0.615 / 0.685 / 0.825 | 0.615 / 0.685 / 0.825 → 0.431 / 0.343 / 0.767 |
| Voracious Cobra | 0.316 / 0.470 / 0.436 | unchanged |

Each text says "Whenever this creature deals combat damage to a creature" but Sosuke's
("Whenever a Warrior you control deals combat damage to a creature, destroy that creature at
end of combat."): a creature of yours, so the damaged creature is again another player's.
Item 5's commit message says "Plague Fiend and 13 more cards": it is 12 more, 13 in all.

### The item 1 table, re-run after each code commit

`item1/measure-<sha>.json`, diffed by `table.py` (`item1/diff-*.txt`): after item 2 the 17
cards above move on "any" and nothing else on the measured population; items 3 and 4 change no
source (`git rev-parse <sha>:mtg-utils/src` equal: `src-trees-items-2-4.txt`; item 2's dump
stands for them); after item 5 Plague Fiend leaves the population (its link now "theirs"),
nothing else moves; the simplify commit moves nothing (`verdict-cc9645e5-vs-09d48b9b.txt`).

### The need pages, against main (the kit's dump of the last code commit)

`verdict-cc9645e5-vs-baseline.txt` (main 8fbb071c's baseline, `kit/baselines/4d4083fd…`): the
removal number moved on "yours" on item 5's 13 cards and nowhere else ("theirs" on none; "any"
is not in the kit's pool and shows on the pages); link facts on the same 13 (death and leave);
no lane; the table scan 68 rows ok on both. Commander: 259 of 505 distinct needs change in
order and in values; Historic Brawl 154 of 344. Top N by `table-b1-3/topn.py`
(`topn-*-cc9645e5-vs-baseline.txt`), the cards by `table-b1-3-fix1/needmovers.py`
(`needmovers-*.txt`), ranks by `ranks.py` (`ranks-*.txt`).

- Commander top 10: 45 needs change (36 "creatures that dies", 5 "sacrificed", 2
  "exploited", 2 "leaves"), all "any" pages: Call to the Grave leaves 29 top tens and moves
  down within 14 (11.027 to 10.020), Defiler of Souls leaves 14 (8.078 to 6.342), Ruthless
  Winnower moves down (8.785 to 7.319); White Sun's Twilight enters 27, Sivitri, Dragon Master
  8, Elspeth, Sun's Champion 5; Smokestack, Doom Foretold and Sunken Hope enter 2. Top 25: the
  same 45 pages (31 in membership): Ruthless Winnower leaves 29, Elspeth, Sun's Champion
  enters 24.
- Historic Brawl: no top 10 changes; 5 top 25s ("creatures that dies" 3, "sacrificed" 2), Doom
  Foretold entering all five (0.800 to 1.764).
- Item 5's cards leave the pages of your creatures dying: Ohran Viper, Serpentine Basilisk,
  Stone-Tongue Basilisk, Sosuke, Son of Seshiro and Obelisk Spider 252 Commander pages each,
  the other eight 214 (Obelisk Spider 151 Historic Brawl pages); none was in a top 25.

The five most changed Commander pages, ranks 1 to 12 (before | after):

1. "creatures that dies", any creature (Koh, the Face Stealer's wait; 21 of the top 25
   move): Call to the Grave 11.027, The Abyss 10.341, Bloodfire Colossus 9.944, Decree of
   Pain 9.209, Ruthless Winnower 8.785, Toxrill, the Corrosive 8.721, Liliana, Death's Majesty
   8.190, Crater Hellion 8.104, Defiler of Souls 8.078, Kagemaro, First to Suffer 7.997, Space
   Beleren 7.980, Magmatic Force 7.674 | The Abyss 10.264, Call to the Grave 10.020, Bloodfire
   Colossus, Decree of Pain, Toxrill, Liliana, Crater Hellion, Kagemaro, Space Beleren,
   Magmatic Force, Sivitri, Dragon Master 7.581, Magus of the Abyss 7.452. Right: Call to the
   Grave, Ruthless Winnower and Defiler of Souls each read every upkeep as the larger side's
   take; now your upkeep is yours and each opponent's theirs.
2. "creatures that sacrificed", any (Fumulus, the Infestation's): Call to the Grave 11.027,
   Ruthless Winnower 8.785, Defiler of Souls 8.078, Possessed Portal 5.911, Anowon, the Ruin
   Sage 5.356, Sheoldred, Whispering One 5.333, Grave Pact 3.871, Dictate of Erebos 3.752,
   Liliana, Dreadhorde General 3.704, Plague Reaver 3.623, Promise of Aclazotz 3.346, The
   Eternal Wanderer 3.333 | Call to the Grave 10.020, Ruthless Winnower 7.319, Defiler of Souls
   6.342, Possessed Portal, Anowon, Sheoldred, Smokestack 4.431, Doom Foretold 4.002, Grave
   Pact, Dictate of Erebos, Liliana, Dreadhorde General, Plague Reaver. Right: Smokestack's and
   Doom Foretold's own upkeeps are your pick of a creature (G58), as their "yours" numbers read.
3. "creatures that exploited", any (Henry Wu, InGen Geneticist's): the same twelve as 2.
4. "creatures that dies", any (Athreos, Shroud-Veiled's): Call to the Grave 11.027, The
   Abyss 10.341, Decree of Pain 9.209, Ruthless Winnower 8.785, Toxrill 8.721, Liliana,
   Death's Majesty 8.190, Defiler of Souls 8.078, Space Beleren 7.980, Magmatic Force 7.674,
   Magus of the Abyss 7.641, Sivitri 7.581, Slice and Dice 7.265 | The Abyss 10.264, Call to
   the Grave 10.020, Decree of Pain, Toxrill, Liliana, Space Beleren, Magmatic Force, Sivitri,
   Magus of the Abyss 7.452, Ruthless Winnower 7.319, Slice and Dice, Ajani Unrelenting 7.027.
   Right, as 1.
5. "creatures that dies", any (Grismold, the Dreadsower's): Call to the Grave 11.027 at 3
   drops to 10.020 at 11; the rest move up one. Right, as 1.

The full dumps of the last code commit and of item 5's commit agree (`verdict-cc9645e5-vs-09d48b9b.txt`:
nothing moved; every need page equal), so `topn-*-09d48b9b-vs-baseline.txt` says the same (its
text differs only in the order of tied counts).

### Checks

CI's checks the way CI sees the machine (`tools/ci.sh` on cc9645e5's source, `ci-cc9645e5.txt`):
ruff, format and ty clean; mtg-utils 13,906 passed (952 skipped), every skill's suite passed.
The standing checks on the last commit: `standing-checks-<sha>.txt` in the slice's folder.

### Left on today's reading, and why

- Shape c (the backlog's (f)): no per-player rate for the events.
- Shape d (the backlog's (f)): the read of every player needs more than the link's reach.
- Shape e and the target-player edicts: one take of whichever player, not the ruling's shape.
- The cards that fit none (above), and Persistent Constrictor and Tooth Collector, whose
  "any" reads above the "theirs" the text gives (each opponent's upkeep, a target that
  player controls, picked by you): the backlog.
- Not taken from the review of the diff (`/simplify`): moving the combat-damage gate down
  into `reads` beside `deaths.combat_damage_to` (two creature predicates: plain creatures
  there, any creature here); one combatant read for `_COMBATANT_MODES` and the combat-damage
  read (a creature of yours blocking reads "yours" in `_event_object`, a new set of movers);
  reading every `active_player` link by share (would move Persistent Constrictor's shape).

### What the review left

`~/mtg/tuner-work/cause-graph/drafts/review-any-side.md`: merge after text fixes. The code does
what the ruling asks for shapes a and b; `impact._read_by_share` reaches exactly shape b's 17
cards on the whole bulk; "yours" and "theirs" did not move by it; the only movers on any need
page are item 2's 17 cards and item 5's 13; the reviewer's hand values equal the code's on
every shape b card but two (below). Brawl / Commander "any", by hand: Smokestack 1.9864 /
4.4309, Doom Foretold 1.7639 / 4.0025, Braids, Cabal Minion 2.3131 / 3.1957, Call to the
Grave 3.0725 / 10.0198, Blood Clock 1.9864 / 4.4309. Before the slice every upkeep read the
larger side's take under one cap, which is where main's 11.027, 8.078 and 8.785 came from.

- **Two cards count themselves as the creature their controller gives up, though neither
  meets its own filter** (older than the slice: "yours" reads it too, and the slice carries
  it into "any"). Defiler of Souls ({3}{B}{B}{R}: "that player sacrifices a monocolored
  creature of their choice"; a multicolored object "is two or more of the five colors", CR
  105.2b) and Ruthless Winnower (an Elf Rogue: "that player sacrifices a non-Elf creature of
  their choice"): on the controller's side with the card out, `impact._edict_takes` reads the
  creatures out with the card among them and no filter. By hand without the card, Brawl /
  Commander "any": Defiler of Souls 2.049 / 5.975 against the code's 2.656 / 6.342; Ruthless
  Winnower 2.622 / 6.981 against 3.216 / 7.319. Main's values were further off (8.078,
  8.785). Kuon's Essence, an enchantment read as its creature front face, likewise. No page
  checked changes its top 10 by it. The backlog.
- **A link counted once reads once on each share.** Seven links the count-once ceiling holds
  to one use (Woebringer Demon, Pillar Tombs of Aku, Kuon's Essence, Keldon Twilight,
  Dystopia, Umbilicus, Curse of the Cabal) now read one use on the controller's share plus
  one on the opponents', each share's number as its own side reads it, added: the ruling's
  words. The other reading, one use in all, weighed by whose upkeep it falls on, gives
  Woebringer Demon 1.455 on Commander where the build reads 2.226, and Pillar Tombs of Aku
  0.363 against 0.766. Built on the ruling as worded; put to the owner with these figures.
- **A creature entering does have a per-player rate.** `Board.arrivals` is measured per
  player and gives the split for Tainted Aether ("Whenever a creature enters, its controller
  sacrifices a creature or land of their choice."). What is missing is a choice: split the
  stated pooled `event_rate` by it (moves "any" alone) or read the trigger at `arrivals`
  itself (moves "yours" and "theirs" too). For a creature spell cast (Aether Barrier) the
  board has nothing per player, as written.
- **Cards the measurement missed**, all needing what Words of Wind needs (a move by every
  player read as each player's): Curfew ("Each player returns a creature they control to its
  owner's hand."; Commander yours 0.856, theirs 0.783, any 0.856) and Foreboding Steamboat.
  Separately, Divine Reckoning's "destroy the rest" is read as one take, and Killing Wave,
  Consuming Tide and Descent into Madness have no leave link at all. The backlog.
- Blood Clock's "unless they pay 2 life" reads no condition on the opponents' share (theirs
  2.046 on Commander) where Umbilicus's "that player may pay 2 life. If they don't, ..." does
  (0.086): one text by CR 118.12a. Already on the backlog under B1-3; the figure added.
