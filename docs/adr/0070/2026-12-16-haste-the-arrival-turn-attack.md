## Amendment, 2026-12-16: haste, the arrival-turn attack

Body slice 4 (the design `~/mtg/tuner-work/cause-graph/drafts/design-body-slices.md`,
section 4.4; its sections 1 and 2 for the unit and the boards): a creature card that
prints haste is priced, beside its presence, by the attack it can make on the turn it
arrives. Read by nothing: no lane, existing number, need page or swap moves, and it is
not scored.

### The rules (from `rules-lookup`, CR of 2026-06-19)

- 702.10b: "If a creature has haste, it can attack even if it hasn't been controlled by
  its controller continuously since their most recent turn began. (See rule 302.6.)"
- 302.6: "A creature can't attack unless it has been under its controller's control
  continuously since their most recent turn began." 508.1a: the chosen attackers "must
  be untapped … and each one must either have haste or have been controlled by the
  active player continuously since the turn began."
- See 702.4b: a creature with double strike assigns combat damage in both combat damage
  steps (its effect). 510.1a: a creature "assigns combat damage equal to its
  power"; one that would assign 0 or less assigns none.
- 702.3b: "A creature with defender can't attack." 702.90b: damage to a player by a
  source with infect gives poison counters and causes no life loss.
- 103.4: a starting life of 20; 103.4d: "In a two-player Brawl game, each player's
  starting life total is 25"; 903.7: in Commander "each player sets their life total
  to 40".

### The decision it builds

The owner's decision 1 of 2026-12-15 ("THE BODY VALUE: FOUR DECISIONS",
`drafts/rulings-digest.md`): "Price the arrival-turn attack", never the measured haste
rate (negative early: it describes the cards that print haste). A haste body's later
attacks are in its kind's rent already (a rent is collected at the end of each turn the
body is out, and the measured stock holds the attacks of every creature of the kind);
the attack on its arrival turn is outside every stock, in the life columns. So it is
priced apart, as damage.

### The formula (`body_presence.arrival_attack`)

Per seen copy, in ONE OPPONENT'S LIFE POINTS:

`life = arrived x attack_rate x (1 - blocked) x power x strikes`

- `arrived`: the share of seen copies cast at all, summed over the own turns
  `Board.arrival` places them on (the creature row of `data/arrival.json` for its mana
  value: E29; measured on limited, modelled for Brawl and Commander: the board's own,
  as `w(t)` is). A copy cast is a copy whose attack can be made that turn.
- `attack_rate`: `Board.attack_rate`, the share of its controller's turns a creature
  able to attack does (E20, 0.42 pooled): MEASURED on limited, CARRIED to Brawl and
  Commander (the Board's own comment: "Brawl's and Commander's are limited's, stated",
  Dan's decision of 2026-11-30; the life family's `input_status` files it carried).
  No number is typed: the record reads it off the board.
- `blocked`: the inputs file's `blocked` row for the attacker's printed kind
  (`body_presence.blocked_row`: "plain small / medium / large" for a body of neither
  flying nor reach, "flying …" by its band, "reach"), MEASURED on limited over 26 sets
  (`data/body_presence.json`, written by `body-slice-2/body_inputs.py`, digest pinned;
  its status string still says "held for slice 6 (read by nothing)": the file is not
  rewritten for a label), CARRIED elsewhere. By kind, not by turn: the file holds no
  turn band for it.
- `power`: printed power less the -1/-1 counters it enters with (`CreatureBody.counters`).
- `strikes`: 2 for printed double strike (CR 702.4b), else 1.
- A blocked attack deals the player nothing (STATED: no blocked-damage model; trample's
  excess is not read, marked).

The product is STATED from measured pieces (`STATED_FROM_MEASURED`), whatever the board.

Goblin Guide (2/2, haste, mana value 1) by hand: 0.42 x (1 - 0.235) x 2 = 0.643 life
points per copy cast; times its arrival share 0.90166 on limited, 0.579 per seen copy.

### The structural cases

- Defender (printed, with no unconditional "can attack as though it didn't have
  defender" of its own): 0, with the word "defender: it can't attack (CR 702.3b)".
- Power 0 or less: 0, "power 0" (CR 510.1a).
- It enters tapped itself (`CreatureBody.enters_tapped`, the new fact, read off the tree
  by the existing `reads.enters_tapped_itself`): 0, with its word (CR 508.1a). No card of
  the bulk prints haste and enters tapped; the test is the mechanics on Goblin Guide's
  body with the fact set, and the fact itself is tested on Dread Wanderer and Geralf's
  Messenger.
- Infect: UNREAD, "infect: its damage to a player is poison counters, not life (CR
  702.90b)" (odd offer 2).
- A body the body family leaves unread (a drawback: sacrifices or shrinks itself, can't
  attack; a star or X size; toughness 0; not a creature, a Vehicle): UNREAD, with the
  body's own word.
- Flying and reach: their kind's blocked row. Trample: its kind's row, marked
  (`TRAMPLE_MARK`). Menace: its kind's row, marked (`MENACE_MARK`; odd offer 1). Double
  strike: two strikes, both unblocked or both blocked.
- Dash and every granted haste: not this slice (the grants family's word). A dash card's
  presence carries `DASH_MARK`; it has no attack record.

### How the record keeps the units apart

`Presence.arrival_attack` holds an `ArrivalAttack` record: `life` (life points),
`status`, `reason`, each input (`arrived`, `attack_rate`, `attack_status`,
`blocked_row`, `blocked`, `power`, `strikes`), `life_scale` and `marks` (always
`LIFE_UNIT_MARK`). It is a field of its own: never a key of `Presence.sources` or
`Presence.parts`, never in `Presence.value`, so no reader summing the win-chance points
sums it (`test_the_unit_is_kept_apart`, and a mutation adding it to `value` fails that
test). It is read on your own side only (`theirs` has none).

### The boards (the design's section 2)

The attack's unit is an opponent's life point, so on Brawl and Commander it is the one
kind of part that scales: `life_scale` is limited's starting life over the board's
(`body_presence.life_scale`, from `Format.life_total` of the formats played on the
board: 20/25 = 0.8 on Brawl, 20/40 = 0.5 on Commander), STATED (a point's worth taken
as proportional to the life it comes off). The record keeps `life` in the board's own
life points and gives `in_limited_life = life x life_scale`; the value layer applies the
scale, nothing here does. Each attack damages one opponent. The arrival is the board's
own; the attack rate and the blocked shares are limited's, carried (marked `carried`).
Commander damage (CR 903.10a) is not read.

### The census (whole bulk, 35,447 game cards; `body-slice-4/census-out/census.txt`)

673 game cards print haste on their body (640 legal somewhere): 631 read (`stated`),
42 unread. Priced above 0: 621 (589 legal), by blocked row (legal): plain small 180,
plain medium 158, plain large 120, flying large 61, flying medium 35, flying small 29,
reach 6; 10 double strikers, 75 tramplers, 8 with menace. Priced at 0 by a rule: power 0
(7), defender (3). Unread: sacrifices itself 29, toughness 0 5, star or X size 3, can't
attack 2, shrinks itself 1, not a creature 1, infect 1.

The distribution (life points per seen copy, legal and priced):

| board | min | p5 | median | p95 | max | mean |
|---|---|---|---|---|---|---|
| limited | 0.224 | 0.280 | 0.709 | 1.245 | 2.007 | 0.713 |
| Brawl | 0.240 | 0.290 | 0.747 | 1.365 | 2.237 | 0.778 |
| Commander | 0.251 | 0.295 | 0.769 | 1.559 | 2.692 | 0.839 |

(Brawl and Commander in their own life points; times `life_scale`, 0.8 and 0.5, for
limited's.) The largest on limited: Krang, Utrom Warlord 2.007 (9/9 flier, mana value
9); Hellkite Overlord and Smaug the Impenetrable 1.784; Territorial Hellkite 1.716 (6/5
flier for 4); Hunted Dragon 1.588; Darigaaz Reincarnated and Karrthus 1.561; Gigantic
Big Bear 1.493; Clackbridge Troll 1.418; Odric, Blood-Cursed 1.414 (named keywords,
below); Akroma, Angel of Wrath, Bladewing, Brimstone Dragon, Cavern-Hoard Dragon,
Razia and Spirit of the Night 1.338; Cosmic Spider-Man, Demigod of Revenge, Lightning
Shrieker and Lorehold 1.323.

The played pool (11,142 nonland cards): 262 print haste on their body; 254 priced (1.96%
of play weight: Craterhoof Behemoth 0.746, Laelia 0.538, Goldspan Dragon 1.059, Vorinclex
0.865, Screaming Nemesis 0.714), 8 not (0.06%: Goldvein Hydra, Shivan Devastator and
Mistcutter Hydra toughness 0; Rubblebelt Rioters and Life of the Party power 0; both
Hazorets can't attack; Errant, Street Artist defender).

For the owner, the absurd-looking ones: Craterhoof Behemoth's 0.746 is its 5/5 swing,
not its team pump (other text, not this number); Hunted Dragon (1.588) and Clackbridge
Troll (1.418) hand the opponent blockers as they enter, read on the plain blocked
share; Krang (2.007) tops the list on a 9/9 flier that is cast for 0.61 of its seen copies; Odric
reads haste and double strike it only names; Ball Lightning and the end-step sacrificers
read nothing, though the arrival attack is all they do; Viashino Sandsprinter and
Lightning Shrieker read the attack and a full presence though they leave at the end
step (the census's full candidate list: 57 priced cards whose text undoes the body or
forces the attack, 41 unread legal bodies).

### The hand values (`body-slice-4/hand-values.txt`; every input read from the data files by a script that does not call the number)

Every input read from `data/arrival.json` and `data/body_presence.json` directly (the
script never calls the number), E20's 0.42 as printed; the code through the public
`arrival_attack`. All 21 agree to 1e-9:

| card | limited | Brawl | Commander |
|---|---|---|---|
| Goblin Guide (2/2, mv 1, plain small 0.2353) | 0.90166 x 0.42 x 0.7647 x 2 = 0.579208 | 0.596597 | 0.602777 |
| Raging Goblin (1/1, mv 1) | 0.289604 | 0.298299 | 0.301389 |
| Stormbreath Dragon (4/4 flier, mv 5, flying large 0.1366) | 0.72983 x 0.42 x 0.8634 x 4 = 1.058619 | 1.160168 | 1.247213 |
| Zurgo Helmsmasher (7/2, mv 5, plain large 0.4219) | 1.240421 | 1.359410 | 1.461403 |
| Lightning Runner (2/2 double strike, mv 5) | 0.72983 x 0.42 x 0.7647 x 2 x 2 = 0.937656 | 1.027602 | 1.104701 |
| Charging Monstrosaur (5/5 trample, mv 5) | 0.886015 | 0.971007 | 1.043859 |
| Broadside Bombardiers (2/2 menace, mv 3) | 0.537820 | 0.562725 | 0.578951 |

In limited's life points Goblin Guide is 0.477 on Brawl and 0.301 on Commander.
Defender with haste: Bonded Fetch, Electric Seaweed, Errant, Street Artist (0, the
defender word). Can't attack: Hazoret the Fervent (unread with the body, "can't
attack").

### The proof

- `ruff check`, `ruff format --check`, `ty check`: clean.
- Every suite under an empty HOME and cache (`body-slice-4/ci-c9c15495.log`):
  mtg-utils 16,978 passed, 973 skipped; deck-wizard 10, cube-wizard 23, rules-lawyer 6,
  deck-strat 13, lgs-search 210, deck-forge 3,023, proxy-printer 181, twohg-guide 12.
- 26 new tests (`test_links_body_haste.py` 22: hand values, the pieces, the units kept
  apart, the sides, no haste and dash, trample, menace, defender, power 0, the unread
  bodies, infect, entering tapped, the carried boards, the fact; and
  `test_proof_kit_coverage.py`'s haste rows, 4). Twenty mutations, each failing its test
  (`body-slice-4/mutations.txt`): the unblocked share, power, the attack rate, double
  strike, the kind's row, defender, power 0, infect, entering tapped, the fact both ways,
  the starting-life scale, the carried mark, the trample mark, their side given an
  attack, the life summed into the points, an unread body's word, the arrival not weighed
  by reach, and the coverage worker's two branches.
- The quick comparison against main's baseline `09dff1b6…` (main `402550f6`;
  `body-slice-4/quick-verdict.txt`): nothing the tuner reads moved (numbers, card basics,
  link facts, lanes, need pages on both boards: 0 changed; table scan 31 rows ok).
- The standing checks on `c9c15495`: PASS (a/b 40 PASS, c PASS;
  `body-slice-4/standing-checks-c9c15495.txt`).

### BEFORE ANYTHING READS THIS NUMBER

- The UNIT: one opponent's life points per seen copy, never win-chance points. A reader
  prices a life point first (the value layer, with `life_scale` on Brawl and
  Commander); adding `life` to `Presence.value` is the error the record is built to
  prevent.
- Later turns' attacks are already in the kind's rent (the measured stock holds every
  attack of the kind's creatures, hasty or not): only the arrival turn is priced here,
  and counting any later attack again is a double count.
- What is stated: the product itself; a blocked attack reading 0 (no trample excess, no
  blocked-damage model); double strike on its kind's blocked row; a flier with menace on
  the smaller of its two rows (fix round 1: it changes nothing today, since every flying
  row, 0.065, 0.102 and 0.137, is at or under menace's 0.1372); the starting-life scale. What is carried: on
  Brawl and Commander the whole attack, limited's (fix round 1; as first built, the
  attack rate and the blocked shares only).
- The attack rate and the blocked share are E20's pooled 0.42 and the kind's all-turn
  blocked row, and the arrival turn is now MEASURED otherwise
  (`impact/haste-arrival-attack/report.txt`, re-derived equal): printed-haste creatures
  attack on the turn they are cast at about 0.65 to 0.68 (ground bodies) and 0.76 to 0.79
  (fliers), 0.85 on own turns 1 to 3 for a small ground body (945,592 of 1,112,046 casts),
  and are blocked about half as often as on later turns (small ground 0.120 against
  0.213), so the number as built is UNDERSTATED on both factors until the follow-up slice
  reads those rows.
- (As first built; settled in fix round 1, the coordinator's G190.) Ball Lightning's
  class (an end-step exit after the arrival attack) reads 0 by the drawback rule; the
  owner's call.
- (As first built; settled in fix round 1, the coordinator's G190.) On Brawl and
  Commander the arrival is the board's own, while the presence beside it carries
  limited's total (odd offer 4).
- The odd offers below.

### What stays known wrong

- Changeling Berserker (champion's enters sacrifice) and Liberty Prime, Recharged (an
  attack-trigger sacrifice unless energy is paid) are priced an arrival attack they may
  not make. The follow-up slice excludes, by structure, a sacrifice delivered by the
  card's own enters trigger or its own attack trigger from "only sacrifices itself".
- A keyword the card only names reads as printed (the body slice 2 amendment's stop):
  Odric, Blood-Cursed reads haste and double strike it does not print (1.414 on
  limited, the reach row).
- (As first built; fixed in fix round 1.) A body the family leaves unread loses its
  attack too: Ball Lightning, Spark Trooper, Hellspark Elemental and the other end-step
  sacrificers, whose whole value is often the arrival-turn attack, read nothing. Since
  fix round 1 only a body that sacrifices itself makes its attack; one that can't
  attack, shrinks itself or is no creature still reads nothing.
- A card that returns to hand or leaves at the end step (Viashino Sandsprinter,
  Archwing Dragon, Lightning Shrieker) is priced its attack AND its full presence (the
  body family reads it as a body that stays).
- Power that grows as it attacks (Rubblebelt Rioters, 0/4: 0 by "power 0") and attack
  triggers are not read; power is printed.
- An attack that is forced ("attacks each combat if able": Zurgo Helmsmasher, Akoum
  Firebird) reads the board's 0.42; a forced attack is closer to 1.
- Haste's other effect, {T} abilities on the arrival turn (CR 702.10c), is read by the
  other numbers through `impact.sick_wait`, not in this record.
- Hunted Dragon and Clackbridge Troll give the opponent blockers as they enter, read on
  the plain blocked share (unread).
- A flash haste creature (Deathleaper, Samut) is often cast in an opponent's turn, where
  its haste does nothing: counted at its arrival as if cast in its own.
- Arrival-turn lifelink and combat-damage triggers (Hellrider, Bladewing) are unread
  here: the life family's "combat" class and the trigger families.
- A card that comes back from the graveyard rather than being cast (Ichorid) reads its
  cast arrival (fix round 1).
- Commander damage (CR 903.10a) is not read.

### Odd offers (both readings; nothing decided)

1. (Settled in fix round 1: the menace row.) MENACE: its kind's blocked row (as first
   built: Broadside Bombardiers "plain small" 0.235, 0.538 life on limited), or the
   file's measured "menace" row (0.137: 0.607). The file also holds measured rows for
   trample (0.321) and double strike (0.336); those keep their kind's row (no evasion).
2. INFECT: unread (as built: its damage is poison counters, not life points, CR
   702.90b), or priced as life points (Blackcleave Goblin 0.507 on limited).
3. TRAMPLE: a blocked attack 0 (as built, marked), or a blocked trampler's excess over
   its blocker's toughness (no measured input; stated).
4. (Settled in fix round 1: limited's total, carried.) THE BRAWL AND COMMANDER ARRIVAL:
   the board's own (as first built: Goblin Guide 0.597 and 0.603, above limited's 0.579,
   because those boards cast a seen copy more often), or limited's arrival carried with
   the rest of the body's total.

### Coverage

The registry (`_proof_kit/workers/coverage.py`, `_proof_kit/coverage.py`): a printed
Haste row on a sized body whose arrival-turn attack is priced above 0 is covered by
presence, its input stated (a product of measured pieces); one priced at 0 by a rule
(defender, power 0, entering tapped) or left unread (infect) is Z with the rule's word
("presence: haste: …"); a haste on an unread body keeps the body's word.

The headline (a full dump of `c9c15495` in the session scratch, made by this kit, so its
`SRCHASH` is the source's own, `3c1fbf83…`; `coverage-rows` on it a no-op; `coverage
--pool …/coverage/out/pool.csv --against 09dff1b6… --summary`,
`body-slice-4/coverage-c9c15495.txt`; the baseline alone,
`coverage-baseline-402550f6.txt`):

| nonland | before (main `402550f6`) | after |
|---|---|---|
| covered, cards | 33.5% (3,729) | 34.2% (3,807) |
| covered, play weight | 39.4% | 40.0% |
| covered on a stated input | 2,392 (22.3%) | 2,470 (23.0%) |

78 nonland cards move from partly to covered (0.65% of play weight; Goldspan Dragon,
Screaming Nemesis, Broadside Bombardiers, Rankle, Fanatical Firebrand), every one on a
stated input; none leaves. The haste rows left are Z: power 0 (Rubblebelt Rioters, Life
of the Party), defender (Errant, Street Artist), and those on unread bodies.

## Fix round 1 (2026-12-16)

The independent review (`drafts/review-body-slice-4.md`: MERGE AFTER TEXT FIXES; every
hand value equal; no double count; the unit safely apart) and three of its
recommendations built as code, the coordinator's readings (G190), each its own commit.

### The fixes

1. MENACE READS ITS OWN MEASURED BLOCKED SHARE (review F1). A haste body with printed
   menace reads the inputs file's measured "menace" row (0.137, measured on limited,
   carried elsewhere as every row), not its kind's (`body_presence.attack_row`, marked
   `MENACE_MARK`, no longer "stated"). A body with BOTH flying and menace reads the
   smaller blocked share of its kind's flying row and the menace row (the more evasive
   of the file's own rows; a rule stated by G190, marked `FLYING_MENACE_MARK`): every
   flying row is at or below the menace row (flying large 0.1366 against 0.1372), so a
   flier with menace reads its flying row (Two-Headed Hellkite). Broadside Bombardiers
   0.538 to 0.607 life points on limited.
2. BRAWL AND COMMANDER CARRY LIMITED'S ARRIVAL ATTACK (review F4; the owner's "Carry each
   body's total"). On a board the inputs file does not mark measured (`meta.boards`, the
   switch `presence` uses: `read_on`), `arrival_attack` is the body's limited total,
   `attack_status` `carried`, marked `carried`; `life_scale` is still the board's own,
   only offered beside it. Goblin Guide reads limited's 0.579 on Brawl and on Commander
   (0.597 and 0.603 as first built), with `life_scale` 0.8 and 0.5 beside it: 0.463 and
   0.290 in limited's life points.
3. A BODY THAT SACRIFICES ITSELF STILL MAKES ITS ARRIVAL-TURN ATTACK (review C).
   `CreatureBody.drawbacks` keeps every drawback its text puts on its body
   (`creature_body.own_drawbacks`, in the family's order; the first stays its `unread`
   word). Where the only one is the family's "sacrifices itself" (its forced sacrifice of
   itself, an upkeep cost's, champion's: by structure, the leave links and
   `reads.own_static_handicaps`), `arrival_attack` reads the kind the body would have
   with no drawback (`body_presence.attack_kind`) and prices it as any hasty body, marked
   `SACRIFICED_MARK`; its presence stays unread (the owner: a drawback body is unread
   until its drawback is read). The attack comes first: "A turn consists of five phases,
   in this order: beginning, precombat main, combat, postcombat main, and ending" (CR
   500.1); "The ending phase consists of two steps: end and cleanup" (512.1); "When a
   phase or step begins, all abilities that trigger 'at the beginning of' that phase or
   step trigger" (603.2b); an upkeep cost's sacrifice (echo, cumulative upkeep) comes on
   a later turn. NOT a body that can't attack, shrinks itself or is no creature: those
   drawbacks, alone or beside a sacrifice, keep it unread (no hasty card in the bulk has
   two drawbacks; Dandân and Sea Serpent, which do, are tested for the fact). Ball
   Lightning reads 1.428748 on limited (0.83723 x 0.42 x (1 - 0.32281) x 6: the
   reviewer's figure). The coverage registry covers such a card's Haste row by the
   attack, its sub saying so (`ARRIVAL_ON_UNREAD_BODY`: "A presence: the arrival-turn
   attack (its body unread: it sacrifices itself)"), while its body row and its other
   keywords (Ball Lightning's Trample) stay Z with the body's word.

### The movers (`body-slice-4/census-out/movers.txt`, against `census-out-r0`)

On limited 35 cards move, all up. The 29 that sacrifice themselves, from 0: Ball
Lightning, Groundbreaker and Lightning Skelemental 1.428748; Liberty Prime, Recharged
1.418; Impetuous Devils and Spark Trooper 1.346; Blistering Firecat 1.340; Hell's
Thunder 1.214; Arc Runner 1.191; Yavimaya Ants 1.121; Changeling Berserker, Skizzik and
Timbermare 0.957; Spark Elemental 0.869; Skizzik Surger 0.865; Hellspark Elemental 0.840;
Frostbite Pyromental and Lathnu Hellion 0.813; Shivan Raptor 0.807; Ichorid 0.760;
Rakdos Headliner 0.743; Uktabi Drake 0.709; Henchfiend of Ukor and Keldon Champion 0.673;
Deepcavern Imp 0.658; Goblin War Buggy 0.560; Avalanche Riders and Lightning Serpent
0.507. The 6 with menace, on the menace row: Heroes in a Half Shell 0.886 to 1.322;
Volatile Arsonist 0.709 to 1.058; Kylox 0.597 to 0.891; Kari Zev 0.673 to 0.857; Satya
0.574 to 0.857; Broadside Bombardiers 0.538 to 0.607; and Odric, Blood-Cursed 1.414 to
1.820 on menace it only names (known wrong above). Putrefax (infect) stays unread. On
Brawl and Commander 649 cards move (35 up, 614 down) to limited's totals. Ichorid
returns from the graveyard rather than being cast, yet reads its cast arrival (known
wrong, listed above).

### The hand values (`body-slice-4/hand-values-fr1.txt`)

The script reads limited's arrival row for every board now; all 24 agree with the code
to 1e-9: Goblin Guide 0.579208 on each board; Broadside Bombardiers 0.83723 x 0.42 x
(1 - 0.1372) x 2 = 0.606763; Ball Lightning 1.428748; the others unchanged on limited.

### The proof

- `ruff check`, `ruff format --check`, `ty check`: clean. Every suite under an empty
  HOME and cache (`body-slice-4/ci-6f7a0074.log`): mtg-utils 16,985 passed, 973
  skipped; deck-wizard 10, cube-wizard 23, rules-lawyer 6, deck-strat 13, lgs-search 210,
  deck-forge 3,023, proxy-printer 181, twohg-guide 12.
- New and changed tests: the menace row and a flier with menace (Two-Headed Hellkite);
  the carried boards (Goblin Guide 0.579208 on Brawl and Commander, `life_scale` 0.8 and
  0.5); a body that sacrifices itself (Ball Lightning 1.428748, Spark Trooper, Hellspark
  Elemental: priced, presence unread); Halam Djinn (shrinks itself) still unread; the
  fact that every drawback is listed (Dandân, Sea Serpent); the coverage rows (Ball
  Lightning's Haste covered and saying so, its Trample Z; Hazoret the Fervent's Haste Z).
  Twelve mutations, each failing its test (`body-slice-4/mutations-fr1.txt`).
- The quick comparison against main's baseline `09dff1b6…`
  (`body-slice-4/quick-verdict-fr1.txt`): nothing the tuner reads moved (numbers, card
  basics, link facts, lanes, need pages on both boards: 0 changed; table scan 31 rows
  ok).
- The coverage headline (a full dump of `6f7a0074` in the session scratch made by this
  kit, `SRCHASH` `c1ac691d…`, the source's own; `coverage-rows` a no-op;
  `body-slice-4/coverage-6f7a0074.txt`): unchanged from the slice as first built,
  34.2% of nonland cards (3,807) and 40.0% of play weight covered, +78 cards (0.65%)
  against main, all stated. The sacrificing bodies' Haste rows are now covered, but
  their bodies stay unread, so no card changes class.

### Merged (2026-12-16)

- The independent review (`drafts/review-body-slice-4.md`) with hand recomputations
  (Goblin Guide, Adeliz, the Cinder Wind, Samut, Voice of Dissent, Thundermaw Hellkite: each
  equal to the code's; Ball Lightning 1.428748) and its verification of the fix round, by a
  reviewer who did not write the slice: MERGE AFTER TEXT FIXES both times, the wording
  applied. Three of the review's recommendations were taken as code (the coordinator's
  G190: menace's own measured blocked share; Brawl and Commander carry limited's total; a
  body that only sacrifices itself still makes its arrival-turn attack, its presence
  unread: the reviewer called the last the owner's call).
- The merge gate (its head and lines are in `impact/review-body-slice-4/`): the whole pool
  compared with main's baseline: no number, link fact, link value, lane or need page moved
  on any of 35,447 cards (no scoring run); the source stamp equal; CI's checks passed.
- Coverage (`proof-kit coverage --summary --against` main's baseline, the rows made with
  this slice's own kit): 78 played cards newly covered by a number (0.65% of play weight),
  all on stated inputs: 39.4% to 40.0% of played nonland weight.
- Nothing reads `arrival_attack`.

