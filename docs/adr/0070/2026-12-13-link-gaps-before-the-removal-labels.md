## Amendment, 2026-12-13: before the removal lanes become labels: the link gaps the census found

The census of the removal lanes against the leave links
(`~/mtg/tuner-work/cause-graph/drafts/design-removal-label.md`, its class (b)) found cards
where today's lane is right and the links miss or misread the card. This slice closes
those gaps at their cause and nothing else: no label, no `targeted` or `ultimate` fact, no
key, no reader change. Each gap is one commit. Proofs with the proof kit over every card
the bulk holds (35,447 in `CardPool.by_name`), outputs in
`~/mtg/tuner-work/cause-graph/impact/removal-link-gaps/` (one `noneeds` dump per commit,
`verdict-<sha>-vs-<prev>.txt` against the commit before, main's baseline
`kit/baselines/0b7b589b…` (8195c115) for the first). Card texts are the repository's own
lookups (`kit/card.sh`); rules are `rules-lookup` on the 2026-06-19 rules file
(`rules.txt`). Hand values are the number's own pieces (`hand2.py`: uses, `per_use`, and
the count-once ceiling's two readings), each mover's text read to check them. The lanes
changed on no card at any commit.

### The rulings used (quoted from the rulings digest, `drafts/rulings-digest.md`)

- ONE-VALUE: "Every condition in every per-card number reads ONE value, 0.70, whoever's
  the condition is: the controller's own (...), another player's choice (...)".
- The count-once ceiling (G55): "A conditional repeating use reads the smaller of once and
  the condition value times its repeating reading".
- THE REMOVAL FAMILY'S BOUNDARIES (2026-12-12): nothing here anticipates them (no
  `targeted` fact, no `ultimate` fact, no key change).

### Gap 1: a recovered damage or destroy clause naming no creature (e0e7b34a)

`deaths._recovered_link` read a clause phase left unparsed only where its recovered
reading named a creature. The wider walk now reads, through the recovery marks: damage to
"any target" (CR 115.4: "These targets may be creatures, players, planeswalkers, or
battles"): a creature link (`_recovered_wider_link`) and a planeswalker and a battle link
(`_recovered_damage_to`, as `_counter_damage_links` reads a typed one); a destroy of a
typed permanent (CR 701.8a), the first type a targeted clause names ("Destroy target Aura
attached to a creature" — Devout Harpist: an Aura), a creature-capable one ("target
permanent") a death link too; and the targeted creature of a mass damage clause as a link
of its own ("deals 4 damage to target creature and each other creature with the same
name" — Homing Lightning, Izzet Staticaster, Brightflame, Coward // Killer, Combo Attack;
no number moves: the reach-all link is the larger). Side: an opponent's where the scope,
an opponent's earlier choice or the recovery's `Theirs` mark says (Argentum Masticore,
Haphazard Bombardment), else either.

Held, no link, each by structure: a recovered EXILE (its route is not added: the stated
condition is not marked, `recovery.mark_unread` keying the exile family on phase's tag
while a parked exile's concept is `change_zone`, and neither "that player" nor "for each
other player" is in its reading: Krond the Dawn-Clad, O-Kagachi, Vengeful Kami, Stalking
Leonin, Kaya, Spirits' Justice, Time to Reflect, and the sweeps Sculpted Sunburst 6.496 and
Selective Obliteration 4.021 on Commander in the trial, both read as full sweeps with what
they spare unread); a mass destroy of any type a row or the number reads but lands (what
it spares is unread: Gauntlets of Chaos' "destroy all Auras attached to them" would have
entered every wipe row; Raiding Party's Plains are read); an untargeted damage clause
naming a planeswalker (Ajani Steadfast's emblem is a prevention); a "Permanent" damage
reading with no "any target" (Urborg Stalker's "if that player controls a ... permanent",
Avacyn's Judgment's madness arm, Heretic's Punishment).

Movers (verdict `verdict-e0e7b34a-vs-main.txt`: numbers on 29 cards, 19 legal; the
removal row on 35, 23 legal; link facts on 76; lanes 0; scan 31 rows ok). The five largest,
the hand value the number's own pieces:

| card | side, board | main | now | hand |
|---|---|---|---|---|
| Mount Velus Manticore | yours, Commander | 0 | 0.8831 | once: 0.8831 uses x 1.0 (repeating 0.9892, the larger) |
| Keranos, God of Storms | yours, Commander | 0 | 0.8599 | once (a recovered reading): a 5-mana creature's 0.8599 uses x 1.0; theirs x 0.915 = 0.7868 |
| Magma Pummeler | yours, Commander | 0 | 0.8599 | as Keranos (X read as the cast's: mana value 5) |
| Voracious Dragon | yours, Commander | 0.8599 | 1.7197 | its devour 0.8599 plus its damage 0.8599 (separate abilities) |
| Zenith Flare | yours, Commander | 0 | 0.8413 | a 4-mana removal spell's 0.8413 uses x 1.0; theirs x 0.915 = 0.7697 |

Every number reads its amount unsized (`Board.unsized`, as the existing recovered damage
links do) and a recovered reading counts once (a floor for Keranos's every-turn trigger).
Into the removal row on every board (legal): Argentum Masticore, Blazing Torch, Combustion
Man, Devout Harpist, Haphazard Bombardment, Keranos, God of Storms, Magma Pummeler, Miracle
Worker, Morgue Burst, Mount Velus Manticore, Ninja's Kunai, Niv-Mizzet, Guildpact, Piety
Charm, Polis Crusher, Porcuparrot, Pyramids, Rumbling Aftershocks, Savaen Elves, Sentinel
Tower, Voracious Dragon, Zenith Flare; on limited and Brawl only Ian
the Reckless and Karn, Living Legacy. The Aura and enchantment destroys enter by the label
(a noncreature permanent), with no number. No wipe row moves.

### Gap 2: "that permanent or player" after "Choose any target" (9457b153)

Phase types the damage's target as an `Or` of an "it" and a player. `_the_permanent_or_player`
reads the "it" as the choice before it (`_chosen_before`, now taking "any target" too):
any target, read as "deals 3 damage to any target" is. Movers (verdict: numbers, the
removal row and facts on these four alone): Erratic Explosion 0 to 0.7247 / 0.7291 / 0.7897
on their side (a 3-mana removal spell's uses 0.7920 / 0.7968 / 0.8631 x 0.915), Riddle of
Lightning and Explosive Revelation 0.6830 / 0.6846 / 0.7656, Blast of Genius 0.5972 /
0.6193 / 0.7282; your side the uses in full. All four into the removal row on every board.

### Gap 3: the side misreads (fe145cbd)

"Choose target creature you control and target creature you don't control. ... Then those
creatures fight each other" (Blizzard Brawl, Joust, Duel for Dominance, Hog-Monkey
Rampage, Tail Swipe, T'Pring, Never Parted): phase writes the fight between two "it"s after
the two choices; the fight's target was the chain's first choice, yours. CR 701.14a: "Each
of those creatures deals damage equal to its power to the other creature": the target is
the second choice (`_fought`). Blizzard Brawl now reads as Prey Upon to the last digit.
Aggressive Biomancy's copies' added "When this token enters, it fights up to one target
creature you don't control" (CR 707.9a: "This ability becomes part of the copiable values
for the copy") was never read: `_conferred_links` now reads a `CopyTokenOf`'s
`additional_modifications` as it reads a token's granted abilities. Movers (7, every one
into the removal row on every board): Joust and Duel for Dominance 0 to 0.6931 / 0.7057 /
0.7598 (uses 0.7891 / 0.8034 / 0.8650 x a fight spell's 0.96 x 0.915), T'Pring 0.6328 /
0.6935 / 0.7455 (uses x 0.867, a fight no spell delivers), Aggressive Biomancy 0.4842 /
0.3433 / 0.7578. Read and right as built: Golden Guardian ("fights another target creature
you control": yours). Left (phase binds the instruction to the wrong object; each needs a
`misparsed_shapes` row keyed on structure): Dead Reckoning (its damage's "target creature"
written as the "it" of the graveyard card, read yours, 0.4501 on Commander), Cragganwick
Cremator ("target player or planeswalker" lost, the damage read as to the card itself:
yours 0.8831, where the text gives none), Vial Smasher the Fierce and Curse of the Pierced
Heart (the planeswalker "that player controls" written `controller: You`: facts only),
Mythos of Illuna (phase drops the copy's added ability). Raiding Party is gap 1's.

### Gap 4: a toughness set to 0 (fc2d22d4)

"Target creature has base power and toughness 0/0 until end of turn" (Multiply by Zero):
a `SetToughness` 0 in a continuous effect an instruction hands out (CR 613.4b) puts the
creature into its owner's graveyard (CR 704.5f): `_sets_toughness_to_nothing` beside the
lowered toughness in `_conferred_links`. Multiply by Zero 0 to 0.7220 / 0.7351 / 0.7915
(uses 0.7891 / 0.8034 / 0.8650 x 0.915), into the removal row everywhere (and Microscope,
legal nowhere). Left: flanking a static grants (Agility, Sidewinder Sliver; CR 702.25a: "the
blocking creature gets -1/-1 until end of turn"): phase writes printed flanking as a
trigger (Suq'Ata Lancer reads 0.0624 on Commander) but a granted keyword has no node; a
link needs a builder of the keyword's own trigger on the holder.

### Gap 5: "Destroy those creatures" (79a5953d)

"Each creature with mana value X or less loses all abilities until end of turn. Destroy
those creatures." (Day of Black Sun): the "those" is the group the continuous effect just
before it applies to (`_population_before`), reach all. "Destroy all creatures and all
permanents attached to creatures." (End Hostilities): the reach-one exception for "all
Equipment attached to that creature" now asks that the host be an object named earlier
(`_attached_to_an_earlier_object`). End Hostilities reads as Fumigate to the last digit
(1.8973 / 1.4479 / 6.4962 on their side, was 0.6830 / 0.6846 / 0.7656); Day of Black Sun 0
to 1.6924 / 1.3827 / 6.4247 (Fumigate's sweep at mana value 5 x the share of creatures of
mana value at most the X the cast turn's mana pays (6 on Commander, 5 on Brawl, 4 on
limited)). Both into the wipe row on every board, Day of
Black Sun into the removal row. Left: "Destroy the rest" (Divine Reckoning, Last One
Standing), which phase writes as the very set chosen: a `misparsed_shapes` row writing the
destroy of what was not chosen, with its keeps, would close it.

### Gap 6: parked fights and bounces (4bb769b2)

A fight phase left unparsed whose recovery reads no type names creatures (CR 701.14a),
whose off the clause read through the shared grammar (`recovery.read_clause`): either
side's where it targets or names another player's creature, yours where it targets
nothing ("When you put a creature card onto the battlefield this way, it fights Hans
Eriksson"). A move of a trigger's own object (`TriggeringSource`, `EventTarget`, an "it"
no earlier instruction names) is read where the trigger's event finds it on the
battlefield and leaves it there (`_EVENTS_ON_THE_BATTLEFIELD`: becomes the target, blocks,
becomes blocked, tapped for mana), as a destroy of it already was. A first trial with every
event moved numbers on 190 cards: an "it" after a death names a card in a graveyard
(`verdict-g6-trial-broad.txt`); a second gave Whiskervale Forerunner's revealed card as the
creature targeted, which `_after_another_instruction` now refuses. Movers (verdict: 18
cards): into the removal row on every board Aether Membrane, Cowardice, Crystallization,
Gimli, Mournful Avenger, Kaijin of the Vanishing Touch, Temur War Shaman, Tolsimir, Friend
to Wolves, Wall of Tears; Elven Warhounds on Brawl. The largest: Norin, Swift Survivalist
yours 0 to 0.9384 on Commander, Grazilaxx 0.9013, Monk Gyatso 0.8831 (your own creature
exiled or returned, read once: the event has no rate), Crystallization 0.8773 / 0.8027,
Wall of Tears and Kaijin theirs 0.8550 (uses 0.9189 x 0.9304). Left: bounces of an "it" a
choice or a parked sacrifice named (Barrin's Spite, Run Away Together, Planar Overlay,
Decoy Gambit, Slogurk, Together Forever, Barbarian Guides), Raise the Palisade's chosen type,
the recovered bounces (Consuming Tide, Psychic Pickpocket), a trigger's object on an event
outside the four (Dissipation Field's "Whenever a permanent deals damage to you, return
it"), Kiora's emblem (an ultimate: the removal family's Q5) and Prepare // Fight (phase
drops the face). Storm Cauldron's land link is read, and moves no number.

### A question the rulings do not settle

Combustion Man ("destroy target permanent unless its controller has Combustion Man deal
damage to them equal to his power"): the record reads its parked "unless" as a condition
on both shares (ONE-VALUE), your side 0.4074 on Commander. Read as G58's "unless [you do
something else]" of the controller's own, declined, your side would be 0.5820. G110 REVISED
(2026-12-11) applies G58 word for word to an "unless you ..." of the controller's own; read
so, your side is 0.5820. Built in fix round 1 (below).

### The simplify pass (d975f233)

One read of a recovered link's record facts (`_recovered_facts`), one branch for a
recovered clause naming no creature, a constant for the choices "that permanent or player"
can name, and a replacement typed as an instruction drops its recovered extras whatever its
main link. Its verdict against fc2d22d4: nothing moved.

### The proof

The full dump of d975f233 against main (`verdict-final.txt`): numbers on 54 cards
(theirs) and 51 (yours), the removal row on 58 cards and the wipe row on 2 (Day of Black
Sun, End Hostilities), each named in a gap above or legal nowhere; link facts on 109;
lanes 0; the table scan 31 rows, every one ok. Need pages: 457 of 503 Commander and 316 of
342 Historic Brawl pages change in order or value; none in its top 10 on either board; in
its top 25 one Commander page, "token maker consumers" (5 commanders): Aether Membrane
enters, Akim, the Soaring Wind leaves (`topn.txt`, `topn-brawl.txt`). That change, and part
of the 457 / 316, come from the kit computing need pages only over cards that have a link
(`kit/needs.py`): Aether Membrane satisfies the page through its Wall ident on main too, and
193 Commander and 159 Historic Brawl pages differ only by cards that gained their first
link, which the kit cannot tell from a real move. CI's checks the way
CI sees the machine (`ci-d975f233.txt`): ruff, format and `ty` clean; mtg-utils 15,071
passed, 961 skipped, and every skill's suite passed. The standing checks
(`standing-checks-d975f233-dirty.txt`, moved into the slice's folder; "dirty" for these
docs, uncommitted then): PASS (a/b 40 PASS, c PASS). No `legacy` row is deleted, split or
added: the tables hold what main's do.

### What is left

The backlog entry "the removal link gaps left" names each card above with what closes it.

### The rebase onto the removal labels' facts (2026-12-13)

Main gained "the removal labels: two facts and a view per key" while this slice was
built: `DeathLink.targeted` and `DeathLink.ultimate` at every build site of `deaths.py`,
and one view per key (`labels.KEY_VIEWS`). The eight commits were rebased one for one onto
main 7c2d7936. One conflict: the import line of `recovery` in the parked-fights commit
(main's `TARGET_OBJECT`, the slice's `read_clause`), resolved as both; the card snapshot
merged as the union of both sides (7,373 cards), so it was not regenerated. One commit
after them gives the slice's new links the two facts; outputs in
`~/mtg/tuner-work/cause-graph/impact/removal-link-gaps/rebased-c1d52a25/` (the full dump),
`verdict-rebased-c1d52a25-vs-main.txt` and `rebased-views/` (the views census).

How each builder fills them. `ultimate` needs nothing: every builder runs inside
`death_links`' loop over the units, which stamps each link with `reads.is_ultimate` of its
unit (Karn, Living Legacy's [-7] emblem, "deals 1 damage to any target", is the one card
the slice adds; its three links carry it). `targeted`, CR 115.10a ("Unless that object or
player is identified by the word 'target' … it's not a target"):

- Typed instructions read it through main's own sites, `_link` and
  `_counter_damage_links` (`reads.effect_targets_object` over the object the slice
  resolves), with no change: "that permanent or player" after "Choose any target" is the
  target chosen (Blast of Genius, Erratic Explosion, Riddle of Lightning: the creature,
  planeswalker and battle links targeted); the creature fought, the second of two targets
  (Joust, Blizzard Brawl, Duel for Dominance: targeted); the copy token's "it fights up to
  one target creature you don't control" (Aggressive Biomancy: targeted); the 0/0 set
  (Multiply by Zero: targeted); "Destroy those creatures" and "all permanents attached to
  creatures" (Day of Black Sun, End Hostilities: not); a trigger's own object moved
  (Cowardice, Wall of Tears, Crystallization: not, the object the trigger watched).
- Recovered clauses read the recovery stage's marks, as main's `_recovered_link` does:
  `_recovered_wider_link` where the verb's own object is a target (`TARGET_OBJECT`) and not
  every permanent of a type (Keranos, God of Storms and Zenith Flare's "any target", Devout
  Harpist's "target Aura": targeted; Raiding Party's "all Plains", Burning of Xinye's "You
  destroy four lands", Haphazard Bombardment's "at random": not); `_recovered_damage_to`
  and `_recovered_target_half` on the same mark (Bonfire of the Damned's planeswalker,
  Homing Lightning's and Izzet Staticaster's target creature: targeted, the mass link
  beside them not); a parked fight on its clause's `TARGETED` mark, since a fight's only
  objects are the two creatures (CR 701.14a) (Gimli, Mournful Avenger, Tolsimir, Friend to
  Wolves, Temur War Shaman: targeted; Hans Eriksson's "it fights Hans Eriksson": not).

Known misreads of `targeted` on these links, read by nothing yet: Chandra, Bold
Pyromancer's [-7] planeswalker link reads targeted where her ruling says the ability
"targets only the player" (the marks do not tell "target player or planeswalker and each
creature" from "target player and each creature and planeswalker"; the eight other mass
clauses of that shape target the planeswalker); Light Up the Night's "that target" and
Nahiri's Wrath's "each of up to X target creatures and/or planeswalkers" carry no
`TARGET_OBJECT` mark and read untargeted (main's class of recovered clauses with no
target mark).

The views (the census script `removal-facts/census.py`, run as a copy against main
7c2d7936's lanes; legal anywhere): key only, main → this head: `removal` 213 → 181,
`exile_removal` 7 → 7, `exile_until_leaves` 22 → 21, `bounce_tempo` 28 → 23,
`fight_makers` 15 → 5, `land_destruction` 1 → 0, `toughness_debuff` 29 → 29. View only:
`removal` 159 → 159 (Day of Black Sun and End Hostilities leave it, read as sweeps now;
Elven Warhounds' tuck of the creature blocking it and Haphazard Bombardment's random
destroy enter, with Season's Beatings, legal nowhere), `exile_removal` 23 → 25
(Crystallization, Grasping Giant: an exile of the trigger's object), `land_destruction`
11 → 13 (Burning of Xinye's destroys, Storm Cauldron's return of a land tapped for mana).
Links: 13,850 leave links (13,666 on main), 7,308 targeted on 4,896 cards (7,147 on 4,837),
43 ultimate on 30 cards (37 on 29).

The proof against main's baseline (`kit/baselines/8b0be99d…`): the verdict is line for
line the slice's own against its old baseline (numbers: removal row 58 cards, theirs 54,
yours 51, wipe row 2; link facts 109 cards; lanes 0; the table scan 31 rows ok; need pages
457 / 462 on Commander and 316 / 320 on Historic Brawl). `pool.json` equals the slice's
final dump (`d975f233/`) in every one of its 744,387 cells; the link facts equal it on
every card with `targeted` and `ultimate` dropped, and differ from main's on exactly the
slice's 109 cards; the lanes are byte for byte the same. The need pages equal the old
dump's on every need main did not rename; on the 13 Commander and 10 Historic Brawl
graveyard-fill needs main renamed, the slice moves the same cards it moved before (Blast
of Genius and Mount Velus Manticore; Chomping Mastasaur).
CI's checks the way CI sees the machine (`ci-c1d52a25.txt`): ruff, format and `ty` clean;
mtg-utils 15,150 passed, 961 skipped, and every skill's suite passed. The standing checks
(`standing-checks-c1d52a25-dirty.txt`, moved into the slice's folder; "dirty" for these
docs): PASS (a/b 40 PASS, c PASS).

### Fix round 1 (2026-12-13): what the review found

The review (`~/mtg/tuner-work/cause-graph/drafts/review-removal-link-gaps.md`) named three
kinds of number on the slice's links that did not follow the owner's rulings or over-read;
the coordinator ruled each (brief `drafts/brief-removal-link-gaps-fix1.md`). Three commits
and a simplify pass (37560b9e); outputs in `removal-link-gaps/fix1-37560b9e/` (the full
dump), `fix1-movers.txt` (every card this round moves, with main's, the rebased slice's
and this round's values), `verdict-fix1-vs-main.txt` and `verdict-fix1-vs-rebased.txt`.
Hand values are the number's own pieces (`hand2.py`) beside a typed twin's.

**1. An "unless" its object's controller decides (3d0989c2).** The cause: the recovery
stage marks a parked "unless" "a condition", which the terms record reads as a condition
on every share. It now marks a parked "unless" (`reads.PARKED_UNLESS`) on an object other
than the card and not named yours, whose payer the shared clause grammar reads as that
object's controller and whose clause states no other condition
(`clause_grammar.unless_by_its_controller`), with `recovery.UNLESS_BY_ITS_CONTROLLER`;
the record holds it as a decider who may be the controller (`target_controller`, "unless",
aligned: the clause acts on that permanent), as a typed "unless its controller pays" is.
On your share the decider is you: G58 as G110 REVISED applies it ("an 'unless [you do
something else]' of the controller's own is the controller's option, declined"; CR
118.12a), so the destroy happens in full. Combustion Man yours 0.4074 / 0.3993 / 0.2715
to 0.5820 / 0.5704 / 0.3879 (Commander / Brawl / limited): the attack trigger's 0.5820 /
0.5704 uses x 1.0, read once (a recovered reading) where the repeating reading (0.6516 /
0.6941) is larger, and on limited the repeating reading, 0.3879, under the once one
(0.3899). Theirs unchanged at the one condition value (0.3791 / 0.1998 / 0.1913: uses x
the board's take 0.9304 / 0.5003 / 0.7010 x 0.70). No other card moves: of the 1,051
cards whose text says "unless", Combustion Man is the one the mark reaches.

**2. A recovered clause that opens on its own event is held (838e21ec).** The trees and
the shared grammar cannot see the conditions the review named: Gimli, Mournful Avenger's
"When this ability resolves for the third time this turn" (a count, ONE-VALUE), Keranos,
God of Storms' "Whenever you reveal a nonland card this way" (an event's qualifier, G48),
Magma Pummeler's "When one or more counters are removed from ~ this way" sit inside the
parked clause, unmarked, and the record holds none. Each opens on a trigger event of its own (CR 603.1; for Gimli, Magma Pummeler, Hans
Eriksson and Argentum Masticore a reflexive trigger, CR 603.12), which the grammar reads
(`clause_grammar.opens_on_an_event`: a "When", "Whenever" or "At" head), so the wider walk
holds such a clause (`deaths._recovered_held`: no link, as main). Magma Pummeler's link
read `on_resolution`, a timed one-shot as the card is cast; its damage comes each time
damage would be dealt to it while it has a counter (an event the board has no rate for),
which the delivery cannot be read as: held. The same head holds Hans Eriksson ("When you
put a creature card onto the battlefield this way": a revealed card that is a creature)
and Argentum Masticore ("When you discard a card this way", under the controller's own
"unless you discard a card": G58 reads that option declined, COST prices the discard; no
ruling settles which, so main's reading stands). Rumbling Aftershocks ("a kicked spell"),
Sentinel Tower (a trigger phase cannot type) and Voracious Dragon (Goblins devoured) are
held by item 3. Temur War Shaman's "if it's a creature" is no event head and stays (met by
its event: G60). Each held card reads main's number on every board.

**3. A recovered damage clause reads the amount it states, or is held (4bf31c0e).** The
shared grammar reads a fixed amount a parked damage clause states
(`clause_grammar.stated_damage`), carried as the link's `amount` on every link the wider
walk makes of it (creature, planeswalker, battle, and the targeted half of a mass one), so
the number reads the board's share for that toughness as a typed `DealDamage` does: Karn,
Living Legacy's emblem (1) theirs 0.2667 / 0.2114 / 0.3812 to 0.1246 / 0.1226 / 0.2415
(limited / Brawl / Commander; hand 0.2914 / 0.2310 / 0.4166 uses x Mogg Fanatic's own 1
damage per use, 0.4274 / 0.5309 / 0.5795), out of the limited and Brawl removal rows;
Blazing Torch (2) 0.8057 / 0.7984 / 0.8148 to 0.5980 / 0.6465 / 0.6645 (0.8806 / 0.8726 /
0.8905 uses x Shock's per use, 0.6791 / 0.7409 / 0.7462); Ninja's Kunai (3) to 0.7333 /
0.7147 / 0.7488 (x Lightning Bolt's, 0.8327 / 0.8191 / 0.8409); Toralf, God of Fury's
Hammer (3) on Commander 0.8217 to 0.8080, main's older link of the same clause. An X or a
count the grammar cannot place is held (`deaths._recovered_amount`): Porcuparrot ("where
X is the number of times ~ has mutated", 0 unless it mutated), Mount Velus Manticore,
Zenith Flare, Niv-Mizzet, Guildpact, Morgue Burst, Ian the Reckless, Voracious Dragon,
Rumbling Aftershocks, Sentinel Tower, Toralf's excess and Invasion of Tarkir's "X plus 2",
each back to main's number. Main's older recovered damage links (`_recovered_link`'s, not
this slice's) read no amount, unchanged: 70 cards hold one, 21 of them (19 legal
somewhere) state a fixed amount read as a full kill (Chandra Nalaar 10, Homing Lightning 4,
Izzet Staticaster 1, Razor Boomerang 1, Shuriken 2, …); the backlog.

**The rows, against the rebased slice (Commander-legal).** Out of the removal row on
Commander: Argentum Masticore, Gimli, Keranos, Magma Pummeler, Morgue Burst, Mount Velus
Manticore, Niv-Mizzet, Guildpact, Porcuparrot, Rumbling Aftershocks, Sentinel Tower,
Voracious Dragon, Zenith Flare; on Brawl and limited the same and Ian the Reckless and
Karn, Living Legacy. Every one reads as main does there. No wipe row moves; none enters.

**The proof.** Against the rebased slice (`verdict-fix1-vs-rebased.txt`): numbers on 29
cards (removal row 20, theirs 27, yours 26; no wipe row), each named above or legal in no
Commander format (A Premonition of Your Demise, Chomping Mastasaur, Jaya Ballard Avatar,
Must Be Knights, Tax Bolt, Whammy Burn held; Sauté, Vuzzle Spaceship, Wet Willie of the
Damned read their stated amount); link facts on 65 cards (the links held, the amounts
carried, Combustion Man's `certain` and `conditional`), label booleans on 22 (also
Boomflinger and Deathforge Shaman, whose held planeswalker links no row reads); lanes 0;
the table scan 31 rows ok; no need page changes in its top 10 or top 25 on either board
(`topn-fix1.txt`, `topn-fix1-brawl.txt`). Against main's baseline (`verdict-fix1-vs-main.txt`):
numbers on removal row 38, theirs 33, yours 32 and wipe row 2 cards; link facts 62; lanes
0; scan ok; need pages 308 / 313 on Commander and 168 / 172 on Historic Brawl, none in a
top 10, one Commander page in its top 25 ("token maker consumers", the kit artefact above).
CI's checks the way CI sees the machine (`ci-37560b9e.txt`): ruff, format and `ty` clean;
mtg-utils 15,150 passed, 961 skipped, and every skill's suite passed. The standing checks
(`standing-checks-37560b9e-dirty.txt`, moved into the slice's folder; "dirty" for these
docs): PASS (a/b 40 PASS, c PASS). No `legacy` row is deleted, split or added.

### The verification, the second rebase and the scoring runs (2026-12-13)

The round's independent verification (`~/mtg/tuner-work/cause-graph/drafts/verify-removal-link-gaps-fix1.md`):
every held card equals main in every cell; every mover matches a hand value and a typed
twin's (Karn, Living Legacy's emblem against Mogg Fanatic, Blazing Torch against Shock,
Ninja's Kunai against Lightning Bolt); the parked "unless its controller" reader matches
only Combustion Man's clause among the bulk's 42 parked "unless" clauses. Left for the owner
(the coordinator's G122 (6)): Argentum Masticore's recovered destroy stays held at 0: his
ruling on an "unless you [pay]" reads the discard declined on your own side, his ruling on
costs reads spare cards as a priced supply (0.5415 / 0.2854 / 0.2733 opposing permanents on
Commander / Brawl / limited unsized, about 0.379 / 0.200 / 0.191 with the mana-value bound
at the one condition value). Outside the round (the backlog): Blazing Torch's and Ninja's
Kunai's damage reads as a one-shot at cast with no carrier term, where a typed twin
(Viridian Longbow) reads a granted activated ability.

The slice was rebased a second time, onto main b0eb92c6 (the board-wipe row's ultimates and
riders), with no conflict. The kit's verdict of the rebased code against that main's
baseline equals the fix round's against the older main, value for value (the removal row on
38 cards, the opponents' side on 33, your own side on 32, the wipe row on 2: End Hostilities
and Day of Black Sun; link facts on 62 cards; lanes 0; need pages 308 / 313 on Commander,
168 / 172 on Historic Brawl), so the two slices move nothing in common.

Scoring (`~/mtg/tuner-work/w-2026-11-27/RUNS.md`): N156 on the slice before its fix round and
N158 with it, both against N155, changed the same three pairs of one deck and nothing else:
Tricky Terrain (M3C, the fresh set) no longer reads short on interaction (main: about 3.6
expected removals a game under the 3.76 floor), because Aggressive Biomancy's copies' fights
are now a removal link; the swap that added Masked Vandal for the row goes and a theme
upgrade takes its slot.

