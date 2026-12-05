## Amendment, 2026-12-04: the table step, phase C, part three

Part three of phase C closes what part two's review left
(`~/mtg/tuner-work/cause-graph/drafts/review-table-c2.md`, F1 and F2) and the owner's ruling
on activation restrictions, three slices, each proved against the commit before it on every
card the bulk holds (35,454, one an oracle id) with the proof kit
(`~/mtg/tuner-work/cause-graph/impact/kit/`; outputs in
`~/mtg/tuner-work/cause-graph/impact/table-c3/`). Every mover is named card by card with its
number before and after on the limited, Brawl and Commander boards and pinned through the
public entry against a value worked by hand from its text and the boards' inputs
(`tests/mtg-utils/test_links_table_step_c.py`, the hand scripts in `table-c3/scripts/`); each
deleted row's test became a test of the record's answer on a real card of the row
(`test_links_legacy.py::test_a_deleted_rows_card_reads_the_record`). Card texts are the
repository's own lookups (`kit/card.sh`, `table-c3/cards/`); rules are `rules-lookup` on the
2026-06-19 rules file (`table-c3/rules-*.txt`). The whole-bulk census of each slice's shapes
is `table-c3/scripts/scan_shapes.py` (`shapes-main.json`, on main's tree).

### P1: a state of the granting card is a condition (narrowed: DRAW L27b, MANA L27b, DRAW L27d; deleted: DEATH L27b, DEATH L27d)

**The rulings.** "A granting condition on the card's own state is an ordinary condition.
"As long as this creature is enchanted" (Freewind Equenaut), "as long as [it] is paired with
another creature" (Doom Weaver, Tandem Lookout) and "If this creature is an Angel", reached by
the card's own earlier activations (Ascendant Spirit), read the one condition value, like
threshold. (...) Not this: a condition the counted use or event always meets (Kellan, Planar
Trailblazer's printed type; Harold and Bob's "if it was a creature"), which is none; an upgrade
beside a plain form (Orochi Merge-Keeper: G57)." (the owner, by picker, 2026-12-04 late). And
"A state condition written on a trigger stays a condition for good" (the ruling on an event's
qualifier, 2026-12-04), which reaches Zurzoth, Chaos Rider's intervening "if" (CR 603.4: "A
triggered ability may read "When/Whenever/At [trigger event], if [condition], [effect]." (...)
This rule is referred to as the "intervening 'if' clause" rule.").

**The split, by what the condition asks** (`legacy._granting_card_kept`,
`_granting_turn_kept`). Kept unread, behind L27b: a filter on the card that its printed type
line meets (its core types and subtypes, each printed: Kellan's "{1}{R}: If Kellan is a Scout"
on a Legendary Creature — Human Faerie Scout; Nog, Ambitious Cadet's "{1}: If Nog is a Rogue"
on a Legendary Creature — Ferengi Rogue), and a filter naming a quality of the card (Orochi
Merge-Keeper's "As long as this creature is modified, it has "{T}: Add {G}{G}."" beside its
own "{T}: Add {G}.", by the ruling on a better version "instead"). Kept behind DRAW L27d: a
static's condition on whose turn it is (Bello, Bard of the Brambles's "During your turn, each
non-Equipment artifact and non-Aura enchantment you control with mana value 4 or greater is
a 4/4 Elemental creature (...) and has "Whenever this creature deals combat damage to a
player, draw a card.""), met whenever the granted trigger can go off. Read as a condition by
the record now: every other state of the granting card (its pairing, CR 702.95a: soulbond
pairs the two "for as long as both remain creatures on the battlefield under your control";
an Aura on it; a type it reaches by its own earlier activations) and a trigger's own
intervening "if" on whose turn it is.

**Every card of each shape on the bulk** (`shapes-main.json`'s `granting`, 216 records;
texts in `table-c3/cards/p1.txt`, `p1-bulk.txt`), by its text; only the cards named as
movers carry a link of the three families the rows read, the rest move no fact:

- soulbond's "As long as [it] is paired with another creature" (a condition): Doom Weaver,
  Tandem Lookout (card draw), Mirage Phalanx (its granted "At the beginning of combat on your
  turn, create a token that's a copy of this creature, except it has haste and loses soulbond.
  Exile it at end of combat.": a leave link turns conditional, no number), Breathkeeper
  Seraph, Deadeye Navigator, Galvanic Alchemist, Imperious Mindbreaker, Stern Mentor,
  Stonewright, Thundering Mightmare.
- "As long as this creature is enchanted" (a condition): Freewind Equenaut, Flaring
  Flame-Kin.
- a creature type the card does not print, reached by its own earlier activations (a
  condition): Ascendant Spirit's "If this creature is an Angel" and "If this creature is a
  Warrior" (a Snow Creature — Spirit), Figure of Destiny's "If this creature is a Spirit" and
  "is a Warrior" (Creature — Kithkin), Figure of Fable's "is a Scout" and "is a Soldier"
  (Kithkin), Tenth District Hero's "is a Detective" (Human), Evolved Sleeper's "is a Cleric"
  and "is a Phyrexian" (Human), Warden of the First Tree's "is a Warrior" and "is a Spirit"
  (Human), Frodo, Sauron's Bane's "If Frodo is a Scout", Kellan's "If Kellan is a Detective",
  Nog's "If Nog is a Scout".
- a type the card prints (none): Kellan's "If Kellan is a Scout" and Nog's "If Nog is a
  Rogue"; Frodo's "If Frodo is a Citizen" (a Legendary Creature — Halfling Citizen); the Opal,
  Hidden, Lurking and Veiled enchantments' "if this permanent is an enchantment" (Opal
  Archangel, Hidden Herd, Hidden Stag, Hidden Predators, Lurking Jackals, Opal Avenger, Veiled
  Crocodile ...).
- a quality of the card (none until the number weighs an upgrade): Orochi Merge-Keeper's
  "modified". Taigam, Ojutai Master's "if Taigam attacked this turn" falls in this shape too
  (a filter with a property), where the ruling on a trigger's state condition reads a
  condition; it grants rebound, no link of the families, so nothing reads it (noted for the
  row's next reader).
- the card's other states with no link of the families (a condition): "isn't a creature"
  (Answered Prayers, Emergent Haunting, Iron Man Armor, Great Hall of the Biblioplex), counters
  counted on it (Edifice of Authority, Reckoner Bankbuster, Replicating Ring, Tend to the
  Kiln), an ability's own resolutions this turn (Inner-Flame Igniter, Sizzling Soloist, Venom
  Connoisseur), tapped or untapped (Rootwise Survivor, Reservoir Kraken), "if it had a -1/-1
  counter on it" (Retched Wretch), Dread Slaver, "As long as The Aetherspark is attached to a
  creature", Surge Engine's "if this creature doesn't have defender", Archmage's Newt.
- whose turn it is, from a static (none): Bello, Gourmand's Talent ("During your turn,
  artifacts you control are Foods (...) and have "{2}, {T}, Sacrifice this artifact: You gain
  3 life.""); a trigger's own intervening "if" (a condition): Zurzoth, Jeering Instigator ("if
  it's your turn"), Karlach, Fury of Avernus ("if it's the first combat phase of the turn"),
  and the state triggers Hidden Predators, Lurking Jackals, Opal Avenger, Veiled Crocodile,
  whose "When an opponent has 10 or less life" phase writes as `EventTime`. Loki, God of
  Lies's "If it's your turn, untap that creature" (a condition of a clause, not the trigger's
  own "if") and Moonstone Harbinger's "during your turn" (its trigger's event) carry no link
  of the families either.

**What moved** (`table-c3/verdict-P1-vs-main.txt`, `hand-p1.txt`), limited / Brawl /
Commander, before to after, each down by the one condition value, 0.70 (a granted ability
counts once, on arrival: the arrival row summed, 0.95 delivered):

- card draw: Tandem Lookout 0.7954 / 0.8322 / 0.8562 to 0.5568 / 0.5825 / 0.5993 (0.9013 x
  0.95 x 0.70 on Commander); Doom Weaver 0.5640 / 0.6990 / 0.7851 to 0.3948 / 0.4893 /
  0.5496 (0.8264 x 0.95 x 0.70, the counted power read as one card); Ascendant Spirit 0.8566
  / 0.8823 / 0.8914 to 0.5996 / 0.6176 / 0.6240 (0.9384 x 0.95 x 0.70).
- removal, theirs / yours: Freewind Equenaut 0.4158 / 0.4398 / 0.6904 to 0.2910 / 0.3079 /
  0.4833 theirs, 0.5355 / 0.5911 / 0.5721 to 0.3749 / 0.4138 / 0.4005 yours; Zurzoth, Chaos
  Rider 0.2741 / 0.2543 / 0.5310 to 0.1919 / 0.1780 / 0.3717 theirs, 0.4218 / 0.5168 /
  0.4365 to 0.2953 / 0.3618 / 0.3055 yours.

Row crossing: Zurzoth, Chaos Rider leaves Commander's removal row (line 0.43). Lanes: none.
Link facts moved on six cards (the five and Mirage Phalanx), `conditional` and the count-once
word "a condition" alone. The tables: DRAW 23 rows (twelve blocked), MANA 19 (twelve
blocked), DEATH 28 (twenty-one blocked), USES 2; DRAW L27b holds 2 cards (Kellan, Nog), MANA
L27b 1 (Orochi), DRAW L27d 1 (Bello). A follow-up commit reads a printed core type as meeting
the filter too (the Opal cycle), which no link carries.

### P3: damage dealt to players, measured by creatures, is no damage to creatures (deleted: DEATH L16g)

**The misread** (part two's review, F2; older than phase C). `deaths._recovered_link` reads a
clause phase left unparsed off the recovery stage's reading. A damage clause whose reading
names a player and no target was already dealt to that player, the creatures only counting
it ("deal damage to the player equal to the number of creatures tapped this way" — Angel's
Trumpet), but only where the reading named no "each" (`Mass`); where the "each" was the
players, the link was a sweep of every creature. Three legal cards carried it, each in the
removal row AND the wipe row on every board by a link their text does not have:
Olórin's Searing Light ("Each opponent exiles a creature with the greatest power among
creatures that player controls. Spell mastery — If there are two or more instant and/or
sorcery cards in your graveyard, Olórin's Searing Light deals damage to each opponent equal
to the power of the creature they exiled."), Mjölnir, Storm Hammer ("Whenever equipped
creature attacks, tap target creature defending player controls and put a stun counter on
it. Then Mjölnir deals damage to each opponent equal to the number of tapped creatures that
opponent controls.") and Searing Rays ("Choose a color. Searing Rays deals damage to each
player equal to the number of creatures of that color that player controls.").

**The fix, by the shape.** Such a clause is damage to the players it names unless the reading
names every permanent of a type as the verb's object (`EachPermanent`, the recovery stage's
mark for a sweep's object): "deals damage to that player and each creature that player
controls" (Incite Rebellion, Cerebral Eruption, Mob Verdict) stays a sweep. On the whole bulk
(`shapes-main.json`'s `recovered`, every parked damage clause naming a player or a creature,
124) the shape is exactly the three cards above; the others naming a player either target
(Bonfire of the Damned, Chandra's Flame Wave, Which of You Burns Brightest? ..., each with
`EachPermanent` too), name no "each" (Angel's Trumpet, Goblin Lyre, Titan Hunter, Thelon's
Chant, Tourach's Chant, Insubordination, Call from the Grave, Consuming Ferocity: no link
before or after) or are the sweeps named. DEATH L16g, which kept Olórin's misread link from
reading spell mastery's condition (it gates the damage alone: CR 608.2c, the instructions in
the order written), applied to the six cards and turned only Olórin's link; with that link
gone it turns nothing and is deleted.

**What moved** (`table-c3/verdict-P3-vs-P1.txt`), limited / Brawl / Commander, theirs, before
to after:

- Olórin's Searing Light: 1.1883 / 1.0427 / 4.1407 to 0.6692 / 0.6824 / 0.7697, the exile
  alone (the review's figure with the damage link left out, the number's own reading of an
  each-opponent exile of the greatest power); yours unchanged (0.5561 / 0.5398 / 0.6388, an
  older reading of the exile as either side's: the backlog).
- Mjölnir, Storm Hammer: 1.1090 / 1.0646 / 4.1035 to 0 (a tap and a stun counter remove no
  creature).
- Searing Rays: theirs 1.2280 / 1.0764 / 4.2155 to 0, yours 1.6018 / 1.5197 / 2.3391 to 0.

Row crossings: Olórin's Searing Light leaves the wipe row on all three boards and stays in the
removal row; Mjölnir and Searing Rays leave the removal row and the wipe row on all three.
Lanes: none. The tables: DEATH 27 rows (twenty blocked).

**Combo Attack, another shape, measured and left** ("Two target creatures your team controls
each deal damage equal to their power to target creature."): its parked clause reads
`Creature, PowerToCreature, Targeted, Mass, TargetObject`, the "each" the two dealers, not a
player, and the link is a sweep (reach "all") where the text damages one target creature:
theirs 1.2280 / 1.0764 / 4.2155, yours 1.6018 / 1.5197 / 2.3391, in the removal and wipe rows
on every board. Not this slice's read (no player is the recipient); the backlog.

### P2: an activation restriction on a state is a condition in every number; one on timing is none (deleted: DEATH L3, MANA L42, MANA L21; split: DEATH L3b, blocked)

**The ruling** ("four more rulings for the table step", 2026-12-04): "An activation
restriction on a state is a condition in every number; one on timing is none. Infected
Vermin's "Activate only if there are seven or more cards in your graveyard" takes the
condition value (3.108 to 2.176 on Commander); Desert's "Activate only during the end of
combat step" is its controller choosing when, and takes none. The card-draw links read a
restriction as a condition and the removal links only held it to one use: one reading now,
in the four numbers." The rules: "A player can't begin to activate an ability that's
prohibited from being activated." (CR 602.5); "Activate only as a sorcery" means "the player
must follow the timing rules for casting a sorcery spell" (CR 602.5d); boast's ""Boast —
[Cost]: [Effect]" means "[Cost]: [Effect]. Activate only if this creature attacked this turn
and only once each turn."" (CR 702.142a).

**First, every card of the three rows, by what its restriction asks** (`table-c3/p2-classes.txt`
from `scripts/classify_p2.py` over `shapes-main.json`, texts in `cards/p2.txt`; DEATH L3's 70
cards, MANA L42's 3, L21's 1):

- (ii) a timing its controller chooses (a step, a phase, whose turn): Desert ("Activate only
  during the end of combat step"), Dwarven Armory ("only during any upkeep step"), Nettling
  Imp ("only during an opponent's turn, before attackers are declared"), Ghost Town ("only if
  it's not your turn"), Lavinia, Foil to Conspiracy ("{T}: Add {C}{C}. Activate only during an
  opponent's turn."). No number moves on any of them: the removal number already read a step
  or an opponent's turn as once a turn, and Lavinia's mana is read by `ManaLink.lasts`
  ("opponent_turn") and its own count-once word, which stay.
- (iii) a restriction the numbers price: boast's "Activate only if this creature attacked
  this turn" (Broadside Bombardiers, Eradicator Valkyrie, Hagi Mob) and "Activate only if
  this creature is attacking" (Ancient Hellkite, Forgestoker Dragon), each priced at the
  board's attack rate (`deaths.ability_cost`'s `attacked`, `DeathLink.attacked`, the board's
  `attack_rate`; boast's "only once each turn" its own priced restriction). Read once, by that
  price: no number moves in removal (DEATH L3 had held them to it); the plan's Eradicator
  Valkyrie wipe-row crossing was the price read twice.
- (iv) an "or" of the zones the ability works from: Skyblade's Boon ("{2}{W}: Return
  Skyblade's Boon to its owner's hand. Activate only if Skyblade's Boon is on the battlefield
  or in your graveyard."). The record settles one such zone (`reads.is_zone_fact`) and holds
  an "or" of two open; no ruling plainly covers it. It stays behind **DEATH L3b** (blocked),
  read as before: no condition, its count-once word kept; its number is 0 either way (the
  card returning itself to a hand removes no creature).
- (i) a state of the game: every other card. The counts the controller does not choose
  (threshold's graveyard, hellbent's empty hand, metalcraft, delirium, coven, max speed, the
  city's blessing, an opponent's graveyard, poison counters, a creature died this turn), the
  card's own state (Bloodshot Trainee's "if this creature's power is 4 or greater",
  Skarrgan Hellkite's "+1/+1 counter on it", Fungus Elemental's "entered this turn", Sawback
  Manticore's "attacking or blocking", which no price reads, Tourach's Gate's "if enchanted
  land is untapped"), a level or a tier or "Solved" (Brimstone Mage, Guul Draz Assassin,
  Hearthhull, the Worldseed, Kavaron, Memorial World, Susur Secundi, Void Altar, the four
  Cases: the ruling of 2026-12-04 on them), and the state part beside a timing (Kongming's
  Contraptions' "only during the declare attackers step and only if you've been attacked
  this step": the step is none, being attacked a condition; Coffin Puppets' "only during
  your upkeep and only if you control a Swamp" and Tomb Tyrant's "only during your turn and
  only if there are at least three Zombie creature cards in your graveyard" likewise). MANA L42's three ("{T}: Create a Treasure token. Activate
  only if ...": Boxing Ring, Sanar, Unfinished Genius, Undercity Scrounger) are states.

**The one owner** (`terms.restriction_parts`, `terms.holds_restriction`,
`deaths._restriction_blockers`). Before: the record held every "Activate only if" as a
condition, card draw and mana read it as one (mana only on a `Mana` effect, MANA L42), and
the removal links read none (DEATH L3) and were held to one use by the count-once word
"the restriction RequiresCondition" (or priced at the attack rate, or once a turn for a
timing): the same text read twice in card draw (condition and price, or condition and word)
and not at all in removal. Now the record holds a restriction's state parts alone, never a
timing (`terms.TIMING_RESTRICTIONS`) nor an attack the numbers price
(`terms.ATTACK_RESTRICTIONS`, which `deaths.ability_cost` now reads too), and
`_restriction_blockers` adds no word for a restriction the record holds open (the
condition's own "a condition" word holds the use once, and the value is read once: the
count-once ceiling as the owner's ruling states it, the smaller of once and the repeating
reading, times the value), nor for a timing or a priced attack. So in every family: (i) the
condition value once; (ii) none, once a turn as before; (iii) the attack rate alone. MANA
L21 turned nothing and went with no number moving; the count-once whitelist kept its other
words (a limit, "Activate only once", the priced tags).

**What moved** (`table-c3/verdict-P2-vs-P3.txt`, `facts-P2-vs-P3.txt`, `hand-p2.txt`). Link
facts on 160 cards, only `conditional` (removal and mana links False to True; five card-draw
links True to False) and the count-once words (the restriction words gone where a condition
or a price holds the use; "a condition" added where the condition is new). Numbers on 35
cards:

- removal, down by 0.70 (each held once as before, now at the value), 27 cards on one side
  or both; the ten largest moves (Commander, theirs unless said): Infected Vermin 3.1081 to
  2.1757 (the ruling's figure), Underhanded Designs 0.8027 to 0.5619 (0.8773 x 0.915 x 0.70,
  worked from the arrival row), Candletrap 0.7952 to 0.5567 (0.8691 x 0.915 x 0.70),
  Reaper of Flight Moonsilver yours 0.8235 to 0.5765, Greater Gargadon yours 0.7276 to
  0.5093, Sawback Manticore 0.6587 to 0.4611, Barbarian Ring and Cabal Pit 0.6645 to 0.4652,
  Ayli, Eternal Pilgrim 0.6270 to 0.4389, Bloodthirsty Ogre 0.5726 to 0.4008; also Bloodshot
  Trainee, Brimstone Mage, Guul Draz Assassin, Heidar, Rimewind Master, Keldon Megaliths,
  Kongming's Contraptions, Skarrgan Hellkite, Vengeful Devil, Chittering Skitterling,
  Falkenrath Pit Fighter, Gas Guzzler, Loot, the Anomaly, Ragamuffyn, Susur Secundi, Tomb
  Tyrant (all three boards in `p2-classes.txt`). Two are not 0.70 of main, each by its text:
  Chainflinger ("{1}{R}, {T}: ... 1 damage to any target." beside the threshold "{2}{R}, {T}:
  ... 2 damage"), whose two {T} abilities are alternatives and whose plain one now wins
  (Commander theirs 0.4532 to 0.3911), and Tourach's Gate, whose conditional ability is added
  to its Thrull sacrifice (yours 0.4874 to 0.3745).
- mana, down by 0.70: Boxing Ring 0.8773 to 0.6141 (0.8773 x 0.70), Sanar 0.6417 to 0.4492,
  Undercity Scrounger 0.6258 to 0.4381 (Commander).
- card draw, UP by 1 / 0.70 (no card-draw link on the bulk sits under a timing restriction;
  these five are outside the three rows, each a priced attack restriction card draw read
  twice; `test_links_summoning_sickness.py` had pinned Tuskeri Firewalker's boast with the
  condition value, as the review of slice 2c's finding 2 left it, and now pins the price
  alone): Horizon
  Seeker 0.1614 to 0.2305, Draugr Recruiter 0.1241 to 0.1772, Tuskeri Firewalker 0.0989 to
  0.1413, Varragoth, Bloodsky Sire 0.0403 to 0.0576 (boast), Glint-Horn Buccaneer 0.0491 to
  0.0702 ("{1}{R}, Discard a card: Draw a card. Activate only if this creature is
  attacking.").

Row crossings: Commander's removal row (line 0.43) loses Bloodshot Trainee, Bloodthirsty
Ogre, Brimstone Mage, Chainflinger, Guul Draz Assassin, Keldon Megaliths, Skarrgan Hellkite
and Vengeful Devil; limited's (0.16) loses Chainflinger; no Brawl crossing, no wipe row (the
plan's nine and its Eradicator Valkyrie: the price read as a condition, class (iii)). Cards
whose facts move with no number: the link takes nothing the number counts (a noncreature
card sacrificing itself, a land destroyed, a player damaged), or a plainer ability sharing
the tap wins either way (Cabal Torturer). Lanes: none. The tables: DRAW 23 rows (twelve
blocked), MANA 17 (eleven blocked), DEATH 27 (twenty blocked), USES 2.

### The part's simplify pass and its proof against main

A simplify pass (`c63868e1`) gives a restriction's condition one reader
(`terms.restriction_condition`, read by the record builder and the count-once whitelist) and
DEATH L3b's shape one test (`terms.restriction_on_own_zones`), and builds `legacy._holds` /
`_unread` on their per-read forms; with the L3b commit before it, its dump differs from P2's
on one card's facts alone (Skyblade's Boon's link back to main's reading,
`table-c3/verdict-final-vs-P2.txt`). The full dump of `c63868e1` against main's baseline
(`table-c3/verdict-final-vs-main-oldkit.txt`; the kit changed after these dumps, and they
are compared with main's baseline under the kit they were made with): the numbers moved on
the three slices' cards alone (card draw 8 cards, mana 3, removal 22 theirs and 29 yours);
the removal row on 11 cards (Zurzoth, Chaos Rider; Mjölnir, Storm Hammer and Searing Rays;
P2's eight on Commander and Chainflinger on limited too), the wipe row on 3 (P3's); link
facts on 168 cards; no lane, no loose link; every table row's recount equal to its stated
count, closures and pairs clean.

**The need pages** (`needtop.txt`, `needtop-brawl.txt`, `needmoves-*.txt`). On the Commander
board 315 pages change in order and 316 in values; on the Historic Brawl board 186 and 189.
No page changes in its top 10 on either board. In the top 25: 26 Commander pages, each a
commander's "opponents' creatures dying" need, all by P3 (Mjölnir, Storm Hammer leaves from
rank 21, its misread sweep gone; the cards below move up one and Anowon, the Ruin Sage enters
at 25); none by P1 or P2; no Brawl page. The pages changing most are "creatures that leaves"
and "creatures that dies" (11,129 cards on Commander): every mover falls, as its slice says
(Zurzoth, Chaos Rider 658 to 756; Gas Guzzler 2,084 to 4,452; Searing Rays and Mjölnir off
the page; Olórin's Searing Light 7,036 to 9,459), none rises.

CI's checks (`~/mtg/tuner-work/cause-graph/tools/ci.sh`, empty HOME and cache) and the
standing checks pass on the part's last commit (`table-c3/ci-final.txt`,
`table-c3/standing-checks-final.txt`). The tables, counted from the code: DRAW 23 rows
(twelve blocked), MANA 17 (eleven blocked), DEATH 27 (twenty blocked), USES 2 (one blocked).
Rebased onto main's table step B1-3 (its six deletions, DRAW L25c, L25b, L49, MANA L25,
DEATH L25c and L43c, each a blocked row), the tables, counted from the code: DRAW 20 rows
(ten blocked), MANA 16 (ten blocked), DEATH 25 (eighteen blocked), USES 2 (one blocked).
