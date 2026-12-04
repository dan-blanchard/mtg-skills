## Amendment, 2026-12-01: the measured level of a timed kill

E31 measured what a timed kill takes a cast, and what a condition or a fight costs it, to a checked
plan (`~/mtg/tuner-work/cause-graph/drafts/plan-e31-kill-level.md`, its check
`drafts/plan-check-e31.md`), and was re-derived independently (`drafts/review-e31.md`: its per-set
figures reproduced exactly on FDN and OTJ). Results in `e31-kill-level.md`; scripts and outputs
`impact/e31_*.py`, `e31-kill-level.json` / `.txt`, `e31-card-lists.txt`. The unit throughout:
opposing creatures removed per cast, over every single cast.

**Dan's rulings.**

1. *A timed single-target kill takes the measured level*, `Board.kill_level` 0.915: what a clean
   single-target kill spell (destroy or exile target creature, no condition, narrowing, mode or
   return: 35 card-sets, 32 cards, 20 sets) removes a cast on its player's own turn with no
   attack, 302,655 casts (bootstrap 0.908 to 0.922). Every cast pooled reads 0.937, which the
   draw-spell placebo shows biased up about 0.02 by attack turns. One figure, not split by
   instant or sorcery (the split is timing, not the card). It replaces 1.0.
2. *A fight spell and a bite spell take one share of the level*, `Board.spell_fight_share` 0.96
   (fights 0.960 on 13 cards and 190,948 casts; bites 0.956 on 23 cards and 665,198 casts; the
   two are not told apart, -0.025 to +0.045). It replaces 0.867 for a fight and 1.0 for a bite.
   A creature that fights (or bites) when it enters keeps today's reading, `timed_fight` 0.867 /
   `timed_bite` 1.0 with no level: that class (5 cards, 0.813 of the level) failed its held-out
   test.
3. *The condition shares keep their values and are stated*: `own_conditional` 0.86,
   `sacrifice_conditional` 0.768, `conditional` 0.67 were measured on a count since found biased
   (the own rule drops the casts on which a "you may ... When you do" option was taken), and E31's
   condition classes failed its rule, so they could not be measured again. They were measured over
   the number with no level, so they hold it: where the kill takes the level they are read divided
   by it (`_chance`'s `level`), and a conditional kill's number does not move (superseded on 2026-12-02 by the one condition value, the amendment "one value for every condition").

**Two rulings on the review** (Dan, 2026-12-01, `drafts/review-kill-level.md`). A. The level is
CARRIED from kill spells to every timed single-target removal: the card's own enters trigger, an
activated ability counted once (a planeswalker's minus among them), a removal Aura on its host, a
Saga chapter, a granted one-shot, a delayed, face-up or cast trigger. B. The removal line holds
where it was: `plain_kill`, the line's yardstick, is the plain kill spell with the level at 1
(Commander 0.43, Brawl and limited 0.16). The level corrects how much a kill spell removes; it is
no evidence that a card which takes no level is removal.

**Where the level is read** (`impact._levelled`, `per_use`): a timed use (`timed`) of one
opponent's side, `"theirs"`, that takes one creature a target (no sweep, no edict, no permanent
its victim picks), on every reading `per_use` gives it: aimed (`Board.timed_takes`), main's share
for a combat narrowing or one resting on a stated default (the review's finding 1: before the
fix these read above a plain kill spell; a narrowing cannot make a kill better than a plain
one), one target per opponent, a random target. Measured on spells, carried to every other
delivery (ruling A), save a fight or a bite by the card's own enters trigger, which keeps its
reading (ruling 2). Sweeps, edicts and untimed (repeatable) uses take none. On main's-share
readings a fight or bite spell takes the level and not the share, as main read no fight share
there (Dissension in the Ranks, Rivals' Duel, Mutiny, Breaking of the Fellowship). The inputs relative to a plain kill multiply it and
take nothing twice (the plan check, section 4, confirmed in the code): a narrowed kind's figure,
the presence table and the curve (`found` in `aimed`), `unsized` and the size shares
(`_big_enough`), and the arrival rows, which are cast shares (`cast_by`). A bite is a bite by the
link's own facts (`deaths._bites`): damage a creature deals to itself, phase's `damage_source:
Target` on the `ParentTarget` ("Target creature deals damage to itself equal to its power" — Cut
Propulsion, and 12 more cards at v0.133.0), needs no creature of yours and is no bite; Cut
Propulsion reads as a plain timed kill of no fixed size, an over-read: it kills only a creature
whose power is at least its toughness, a share the board does not carry (the backlog). The review's other bite-class cards whose
damage can hit a planeswalker, a battle or any target (Bite Down, Hard-Hitting Question, Piercing
Exhale, Cosmic Hunger, Self-Destruct) are bites by structure and take the share.

**How much moved** (every Commander-legal card's removal number on main 4db5fbde and with the
review's fixes and rulings A and B, by its best link's group; `drafts/kill-level/kill-compare.txt`,
dumped by `kill_level_dump.py`, compared by `kill_level_compare.py`). On limited, by 0.915: clean
kills (1,308), narrowed kills (284), enters kills (373), main's-share narrowings (150), one target
per opponent (16), a random target (1), and by ruling A timed activated abilities (424), Auras
(96), Saga chapters (32), granted one-shots (28), delayed (10), face-up (12) and cast triggers (9),
other own-moment triggers (25), and fights and bites no spell delivers (19). By 1.000: the three
conditional groups (44, 61, 18), sweeps, edicts, a permanent its victim picks, repeatable uses
and enters fights. Fight spells 1.013, bite spells 0.878. Outside its group's ratio by more than
0.005: 30 cards on limited, 29 on Brawl, 34 on Commander: each board's 25 / 24 / 29 multi-link
cards whose number sums or caps another ability, four fight or bite spells read on main's share
(the level, no share: 0.915) and Spirit Flare (a conditional bite: 1.000). Every timed
single-target kill keeps its order against the plain kill spell: on each board the count of
levelled cards above it is main's. Only the groups that take no level rise against it (limited:
edicts 86 to 117, repeatable 28 to 44, sweeps 470 to 484, enters fights 4 to 8, conditional own 2
to 9). The removal line is main's (0.16 / 0.16 / 0.43); no card crosses it or the wipe line
because of the line. Cards that leave the removal row because their own number fell by the level:
Infernal Reckoning and Marjhan (limited), Infernal Reckoning and Steadfast Armasaur (Brawl),
Gremlin Mine (Commander); none joins it, and the wipe row is unchanged. The standing check a1
(clean kills per copy seen, number over measured) moves from 1.066 / 1.036 to 0.975 / 0.948,
inside its band of 0.90 to 1.11 on both measures.
