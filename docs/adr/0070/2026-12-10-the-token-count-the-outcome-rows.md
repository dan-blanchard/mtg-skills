## Amendment, 2026-12-10: the token count, slice 3: the outcome rows

The token count (`impact.bodies`) reads a token maker's conditions since slices 0 to 2
(main 1211af20). This slice deletes the outcome rows of `legacy.BODY`, L1l, L1n, L1o, L1p
and L1q, so the token count weighs a token maker's either/or outcomes as the removal, mana
and card-draw numbers do, through the pieces slice 0 built (`impact.body_chance` with
`outcomes_chance`, `upgrade_worths`, `arms_held`, `use_value` over `outcomes.combine`). Two
split rows hold what the rulings do not let the weighing read (L1lz, L1pn), and L1cn holds
Currency Converter's outcome beside its condition. It moves the token count on 22 cards on
the whole bulk (every one Commander-legal), 11 up and 9 down by a real amount and 2 in the
last binary digit; nothing else moves. No card is capped at one use and no count-once reason
is read: an arm's condition is the one condition value and nothing more (the owner's ruling
of 2026-12-09, "Condition value, no one-use cap", and of 2026-12-08, "Keep today's reading").

Outputs in `~/mtg/tuner-work/cause-graph/impact/token-value-3/`: the measurement before the
build (`measure.py` on a scratch copy of main 1211af20, `measure-main.json.gz`,
`measure-main.log`, `show.py`), the kit's dumps and verdicts per commit, `movers.md`, card
texts from `kit/card.sh` (`texts.txt`), rules from `rules-lookup` on the 2026-06-19 rules
file (`rules.txt`). Hand values use the Commander board's share of seen copies cast
(`impact.cast_by`: a sorcery of mana value 2 0.86717, 3 0.8568, 4 0.8416, 5 0.81727; an
instant of 4 0.8416; a creature of 5 0.85985) or the link's own reading every use as main read it with no
outcome, and the one condition value 0.70.

### The rulings

R13 (the owner's, 2026-12-02): "exclusive outcomes of one ability are weighed by chance,
never added (...) an "instead" or "otherwise" the arm its condition gives at that condition's
(...) value and the other arm at the rest of it". G56: "A coin flip reads one half in every
number." G57: "A repeating ability with a better version "instead": the plain part in full,
the ceiling on what the upgrade adds." "A card never reads below what it does with no
condition met." The coordinator's G101: "The arm an "otherwise" does NOT put under its
condition, on a repeating token maker, is read as the other numbers read it today: at the
rest of the condition's value each use, no count-once ceiling"; G102: "A coin flip the
record holds no share for keeps main's token count behind a split row"; G103: "Currency
Converter and Conquest Mission are held at main's". CR 705.1: a coin has "equal likelihood
that either side lands face up"; CR 706.1a: an N-sided die "must have N equally likely
outcomes"; CR 706.3a: each row of a results table "means "If the result was in this range,
[effect]."" No rule of the Comprehensive Rules covers a mode chosen at random; it is read by
either/or outcomes' S3 (a mode at its share), as the removal number reads it.

### How G57 is read with no one-use cap

`impact.upgrade_worths` takes the plain link read whole (its arm's chance off) and adds the
upgrade link's worth over the plain version read under the upgrade's condition, taking the
smaller of the two readings `readings` gives where both exist. The token count's
`impact.body_readings` gives one reading and no second (the owner's ruling of 2026-12-09), so
the ceiling has nothing to bound and the add is the upgrade's repeating reading at the value
less the plain version's at the value: plain + 0.70 x (upgrade - plain), each read every use
at the token count's stated rate. Skeletal Swarming ("At the beginning of your end step,
create a tapped 1/1 black Skeleton creature token. If a creature died this turn, create two
of those tokens instead."): 3.2207 + 0.70 x (6.4413 - 3.2207) = 5.4751 on Commander, the
value slice 2's fix round pinned. Where both arms make as many tokens the add is nothing and
the card reads its plain part (Court of Grace 2.5735, Scute Swarm, The Necrobloom, Andúril,
Flame of the West: never below, G57's second sentence).

### Part 1: L1l deleted (an "instead"), L1lz held with L1z

Ten cards move on Commander, nine up (each the better link alone before, now with the arm it
replaces added at the rest or, on a repeating maker, the plain part in full):

| Card (text, lookup) | Before | After | Hand value |
|---|---|---|---|
| Conqueror's Pledge ("Create six 1/1 white Kor Soldier creature tokens. If this spell was kicked, create twelve of those tokens instead.") | 6.865 | 8.336 | 0.81727 x (0.70 x 12 + 0.30 x 6) (slice 0's pin) |
| Skeletal Swarming (above) | 4.509 | 5.475 | G57, above |
| Throne of Empires ("{1}, {T}: Create a 1/1 white Soldier creature token. Create five of those tokens instead if you control artifacts named Crown of Empires and Scepter of Empires.") | 3.727 | 4.046 | 1.0648 + 0.70 x (5.3241 - 1.0648) |
| Prismari Pianist ("Whenever you cast an instant or sorcery spell, create a 1/1 (...) If that spell's mana value is 5 or greater, create three of those tokens instead.") | 2.858 | 3.266 | 1.3608 + 0.70 x (4.0824 - 1.3608) |
| Gather the Townsfolk ("Create two 1/1 white Human creature tokens. Fateful hour — If you have 5 or less life, create five of those tokens instead.") | 3.035 | 3.555 | 0.86717 x (0.70 x 5 + 0.30 x 2) |
| Saproling Migration (kicker: two Saprolings, four kicked) | 2.428 | 2.948 | 0.86717 x (0.70 x 4 + 0.30 x 2) |
| Grizzly Fate (two Bears; threshold, four "instead") | 2.288 | 2.779 | 0.81727 x (0.70 x 4 + 0.30 x 2) |
| Rite of Replication (a copy; kicked, five) | 2.946 | 3.198 | 0.8416 x (0.70 x 5 + 0.30 x 1) |
| Predator's Howl (a Wolf; morbid, three "instead") | 1.767 | 2.020 | 0.8416 x (0.70 x 3 + 0.30 x 1) |
| Adipose Offspring ("create a 2/2 (...) If this creature's emerge cost was paid, instead create X of those tokens") | 0.88311 | 0.8831100000000001 | 0.70 x 0.88311 + 0.30 x 0.88311: the X read as one (the token count's own rule), the same token either way, a last-digit move |

Fourteen more cards sit in an "instead" and keep their number: both arms make as many tokens
(Court of Grace, Scute Swarm, The Necrobloom, Andúril, Flame of the West, Mirror Universe
Intrusion, Starnheim Unleashed's X read as one, Evil Comes to Fruition), the arm it replaces
makes none (Kirtar's Wrath, High Marshal Arguel, My Followers Ascend), the arm the condition
gives is never the counted cast (Increasing Devotion, The Final Days: a cast from a
graveyard), or the group is held by its shape (Conquest Mission, whose "create two of those
tokens instead" phase leaves unparsed: 1.9004, `arms_held`, G103); the fourteenth is
Krothuss, Lord of the Deep, held (below).

**No conditioned arm makes fewer tokens than the arm it replaces** on any body link of the
bulk (taken against rest, by `BodyLink.count`: the "instead" counts are 12/6, 2/1, 5/1, 3/1,
5/2, 4/2, 4/2, 5/1, 3/1 and equal or none elsewhere; Adipose Offspring's and Starnheim
Unleashed's X read as one against one, The Final Days' X never cast). The removal number
holds such a group (`impact._fewer_objects`, over `reach` and `targets`, which a body link
does not carry); the token count reads none, and a card of that shape would weigh both arms
by R13, which by the counts is right for tokens: the arm it gives at the value, the larger
one at the rest.

**Held: L1lz** (split off L1l, blocked with L1z, `L1z.delete_with`). Krothuss, Lord of the
Deep ("Whenever Krothuss attacks, create a tapped and attacking token that's a copy of
another target attacking creature. If that creature is a Kraken, Leviathan, Octopus, or
Serpent, create two of those tokens instead."): its check is the controller's own pick, which
L1z reads as no condition (G100 as revised), so the two are read whole; L1l deleted alone
would add the one copy it replaces at the rest besides, 1.529 to 1.758 on Commander, above
the two every attack the text can make. It keeps 1.529 until L1z's gap closes (the record
settling such a check), when the outcome's arm becomes settled and both rows go.

### Part 2: L1n deleted (an "otherwise"), L1cn holds Currency Converter's outcome

Three cards move on Commander:

| Card (text, lookup) | Before | After | Hand value |
|---|---|---|---|
| Faramir, Prince of Ithilien ("At the beginning of that player's next end step, you draw a card if they didn't attack you that turn. Otherwise, create three 1/1 white Human Soldier creature tokens.") | 7.733 | 2.320 | 0.30 x 7.7334 (G101; the draw arm makes no token) |
| Wedding Announcement ("If you attacked with two or more creatures this turn, draw a card. Otherwise, create a 1/1 white Human creature token.") | 3.801 | 1.140 | 0.30 x 3.8009 (G101) |
| Brood Birthing ("If you control an Eldrazi Spawn, create three (...) Otherwise, create one of those tokens.") | 1.821 | 2.081 | 0.86717 x (0.70 x 3 + 0.30 x 1) (slice 0's pin), up |

G101's 2.320 for Faramir, which the design worked under the cap's rules, is re-measured with
no cap: the same, since the arm the condition does not give carries no condition of its own
and was never under the cap. Six more cards sit in an "otherwise" and keep their number:
both arms make one token each (Scouring Swarm 1.3608: 0.70 x 1.3608 + 0.30 x 1.3608; The
Last Ronin's Technique's three either way, 2.525), or only the arm the condition gives makes
tokens (Bruse Tarl, Roving Rancher; Giant Opportunity; HYDRA Troopers; Wick, the Whorled
Mind). Currency Converter stays 2.447: L1cn now holds both its condition and its "otherwise"
outcome (G103); with L1cn deleted it would read 0.70 x 0.30 x 2.447 = 0.514, the condition
value and the rest of the value every use, no cap.

### Part 3: L1o, L1p and L1q deleted (a die, a coin flip, a mode at random), L1pn held

Nine cards move: eight on Commander, and Delina, Wild Mage on Brawl only, in the last binary digit:

| Card (text, lookup) | Before | After | Hand value |
|---|---|---|---|
| Comet, Stellar Pup ("[0]: Roll a six-sided die. 1 or 2 — [+2], then create two 1/1 green Squirrel creature tokens.") | 5.573 | 1.858 | 2/6 x 5.5727 |
| Journey to the Lost City ("roll a d20 (...) 10—19 \| Create a 2/2 green Wolf creature token") | 2.573 | 1.287 | 10/20 x 2.5735 |
| Swarming Goblins (d20: 1—9 one Goblin, 10—19 two, 20 three) | 2.580 | 1.376 | 0.85985 x (9/20 x 1 + 10/20 x 2 + 1/20 x 3) (slice 0's pin) |
| Recruitment Drive (d20: 1—9 two Soldiers, 10—19 two Knights, 20 three Knights) | 2.570 | 1.756 | 0.8568 x (9/20 x 2 + 10/20 x 2 + 1/20 x 3) |
| Cult of Skaro ("choose one at random — (...) Sec — Create a 3/3 black Dalek artifact creature token") | 0.712 | 0.178 | 0.7118 / 4 |
| Wirefly Hive ("{3}, {T}: Flip a coin. If you win the flip, create a 2/2 (...) Wirefly") | 0.943 | 0.471 | 0.9428 x 0.5 |
| Bottle of Suleiman ("Flip a coin. If you win the flip, create a 5/5 colorless Djinn") | 0.834 | 0.417 | 0.83404 x 0.5 (slice 0's pin) |
| Goblin Traprunner ("flip three coins. For each flip you win, create a 1/1 red Goblin creature token") | 0.712 | 1.068 | 3 x 0.5 x 0.7118, up: the count "for each flip you win" read as one before, now three flips at a half |
| Delina, Wild Mage (d20: 1—14 a copy; 15—20 a copy, "You may roll again") | 0.79039... | 0.79039... | 14/20 + 6/20 of one copy every attack, a last-digit move on Brawl only; "You may roll again" is read as one copy, as before |

Goblin Morningstar's d20 makes one Goblin in either row (0.45 x 0.8773 + 0.55 x 0.8773) and
keeps 0.877.

**Held: L1pn** (split off L1p, blocked by the coordinator's G102): Mirror March ("flip a coin
until you lose a flip. For each flip you won, create a token that's a copy of that
creature.") 1.420 and Flock of Rabid Sheep ("Flip X coins. For each flip you win, create a
2/2 green Sheep", legal nowhere) 0.867 keep their reading: the record holds no share for flips
until a loss or for X flips, the shared weighing takes the smaller outcome where no share is
read, and the lost flip makes nothing, so both would read 0.

**Side to Side** ("You and target opponent arm-wrestle. If you win, create a 3/3 green Ape
creature token."; legal nowhere): a written exclusion, not G56's reading. Its "if you win" is
the record's `won` outcome, which the token count weighs no more than the removal number does
(`impact.WEIGHED` holds no `won`; DEATH L5 adds the condition value there by a row of its own),
and arm-wrestling is no rule of the Comprehensive Rules (`rules-lookup --grep arm-wrestl`: no
match), so no chance for it is read: the card reads whole, as on main, a card no format allows.

### The tables

`legacy.BODY` 13 rows, twelve blocked (L1z, L1aa, L1eg, L1v, L1x, L1y, L1cn, L1t, L1u, L1lz,
L1my, L1pn); L48 the one unblocked. `L1z.delete_with` = (L1lz,), `L1y.delete_with` = (L1my,).
The other tables unchanged: DRAW 13 (eleven blocked), MANA 2 (one), DEATH 8 (six), USES 3
(two).

### Proofs

Files in `~/mtg/tuner-work/cause-graph/impact/token-value-3/`; main's baseline
`kit/baselines/51d06fa7ff31a854382aafd253da3d1fe77fa051/` (1211af20).

1. Measured before the build (`measure.py`, `measure-main.log`): per part, the cards that
   move and their values on the three boards, with L1lz and L1pn and without L1pn (P3x:
   Mirror March and Flock of Rabid Sheep to 0). Without L1lz Krothuss, Lord of the Deep read
   1.758, which is why the row was split off before the build.
2. Part 1 (5a3fc228), a `noneeds` dump against the baseline (`verdict-5a3fc228.txt`):
   bodies on exactly the ten cards above, no other number, link facts on 24 cards (all body
   links), lanes 0, the scan 42 rows, none not ok.
3. Part 2 (ad32c40f) against part 1 (`verdict-ad32c40f-vs-5a3fc228.txt`): bodies on the
   three cards above, link facts on 9, lanes 0, the scan 41 rows, none not ok.
4. Part 3 (4222bd06, the last code commit), the full dump, against part 2
   (`verdict-4222bd06-vs-ad32c40f.txt`): bodies on the nine cards above, link facts on 10
   (Goblin Morningstar's facts alone), lanes 0, the scan 39 rows, none not ok. Against the
   baseline (`verdict-4222bd06.txt`): "VERDICT: TUNER-READ VALUES MOVED (scoring run
   needed): bodies on 22 cards; need pages (Commander board): 121 in order, 121 in values, 0
   needs on one side only; need pages (Historic Brawl board): 69 in order, 69 in values, 0
   needs on one side only"; no other number on any card (the removal number on either side,
   mana, cards gained, the removal and wipe rows); lanes 0; link facts on 43 cards, every one
   a body link. Every mover's dumped value equals the measurement on all three boards
   (`gen_movers.py`, `movers.md`).
5. The need pages (`topn-commander-vs-main.txt`, `topn-brawl-vs-main.txt`). Commander: 92 of
   505 needs change their top 10 (Faramir, Prince of Ithilien leaves 92 pages, Comet, Stellar
   Pup 1; Urza, Planeswalker enters 63, a meld result the backlog already names, Torsten,
   Founder of Benalia 23, Chandra, Acolyte of Flame 5, Tevesh Szat, Doom of Fools and Skeletal
   Swarming 1) and 119 their top 25 (Faramir and Comet leave 92, The Destruction of Praxis 24;
   Skeletal Swarming enters 68, Killer Service 52, Conqueror's Pledge 27, Feed the Pack and
   Deep Forest Hermit 23, Feroz, Ulgrotha's Warden 11, Josu Vess, Lich Knight 5). Historic
   Brawl: 69 of 344 in both (top 10: Faramir leaves 69, Comet 15; Skeletal Swarming enters
   68, L'Rell, Fierce Visionary 14; top 25: Wedding Announcement leaves 50 as well). Every
   card that leaves a top 10 is a mover; of those entering, Skeletal Swarming and Conqueror's
   Pledge are movers, the rest rise as the movers fall.
6. The token top 40s (`top40-vs-main.txt`): Commander's loses Comet, Stellar Pup, Faramir,
   Prince of Ithilien and Wedding Announcement and gains Deep Forest Hermit, Gather the
   Townsfolk and The Fantasticar; Brawl's loses the same three and gains Hornet Queen, Rite of
   Replication and Saproling Migration.
7. ruff, the format check and `uvx ty check src/` after each commit; CI's checks on 4222bd06
   (`ci-4222bd06.txt`: every suite green, mtg-utils 14,744 passed); the standing checks on
   4222bd06 (`standing-checks-4222bd06.txt`: "STANDING CHECKS (4222bd06): PASS", a/b 40 PASS,
   c PASS). The simplify pass over the combined diff found nothing to change.

### What the review left (2026-12-10)

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-token-value-3.md`) worked
every mover by hand before reading the builder's (all equal: Conqueror's Pledge 0.81727 x
10.2 = 8.336; Skeletal Swarming 3.2207 + 0.7 x 3.2207 = 5.475; Faramir, Prince of Ithilien
0.30 x 7.7334 = 2.320, the opponent's choice read once; Comet, Stellar Pup a third per
activation; Goblin Traprunner 1.5 x 0.7118), found the token count alone moved (22 cards;
lanes byte-identical; link facts only in the body links' outcome field), that nothing is
held to one use or to the smaller of two readings, that the four holds are right and
structural, and that each of seven mutations fails named tests. One text correction, made
above. Observations for the backlog, none blocking: Urza, Planeswalker, a meld result no
deck can hold, now sits tenth on 63 Commander need pages (it was already in the top 25 of
114 on main; its own value did not move); the one condition value applies to Throne of
Empires' "named Crown and Scepter" and Prismari Pianist's mana-value check, which rise a
little; Side to Side's "if you win", excluded in writing, would read the condition value
(not a half) if ever built; The Final Days is the one arm on the bulk that makes fewer
tokens than the arm it replaces, never met on the counted cast.
