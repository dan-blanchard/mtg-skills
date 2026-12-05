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
