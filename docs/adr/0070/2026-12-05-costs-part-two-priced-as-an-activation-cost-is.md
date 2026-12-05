## Amendment, 2026-12-05: costs, part two: a cost paid as an ability resolves is priced as an activation cost is

Part one (ADR-0070's amendment "costs, part one: what a card makes its controller give up on
resolution") priced a plain creature given up at the controller's option and a mandatory "Do X.
If you do" whose X is the card itself or a measured supply. This slice measures and builds the
three things it left that the rulings plainly cover: the resolving creature on an activated or
loyalty ability's links, an optional give-up of the card itself, and an optional cost paid in a
measured supply other than a creature, priced as the activation cost of the same thing is.
Proofs with the proof kit (`~/mtg/tuner-work/cause-graph/impact/kit/`), outputs in
`~/mtg/tuner-work/cause-graph/impact/costs-2/`. Card texts are the repository's own lookups
(`kit/card.sh`); rules are `rules-lookup` on the 2026-06-19 rules file (`costs-2/rules.txt`).

### The rulings (quoted from the rulings digest, `drafts/rulings-digest.md`)

- COST: "A cost is priced by supply where the board measures it, and is a condition where it
  does not, wherever the card writes it and whether the ability is one-shot or repeating.
  Measured supplies (...): mana (the use-rate table), plain creatures, lands, spare cards to
  discard, life above the winners' lower quartile, untapped creatures to tap, cards in the
  graveyard. Everything else (an artifact, energy, a sacrifice naming a type or quality, ...)
  reads the one condition value."
- CEILING and CREATURE-COST: the amendment "counting once is a ceiling; an optional creature
  cost is a cost" (rulings 1 and 2 of 2026-12-02).
- G54: ""Do X. If you do, Y" with X mandatory is a cost priced by its supply. (...) Giving up
  the card itself is always payable and is no condition (...); a land, a creature or the card's
  own counters are read by that supply (...); what the board cannot price keeps the condition
  value."
- G55: "The count-once ceiling is one rule in the four numbers."
- ONE-VALUE: "A choice the controller makes ("you may") is NOT a condition: an optional effect
  reads as unconditional."

The rules (`rules-lookup`): CR 118.12, "[A player] may [do something]. If [that player] [does,
doesn't, or can't], [effect]." (...) The action [do something] is a cost, paid when the spell
or ability resolves. The "If [a player] [does, doesn't, or can't]" clause checks whether the
player chose to pay an optional cost or started to pay a mandatory cost"; CR 118.3, "A player
can't pay a cost without having the necessary resources to pay it fully"; CR 701.21a, "To
sacrifice a permanent, its controller moves it from the battlefield directly to its owner's
graveyard"; CR 606.3 (a loyalty ability once a turn); CR 602.2 ("To activate an ability is to
put it onto the stack and pay its costs").

### Item 1: the measurement (built nothing)

`costs-2/measure.py` (run on main fb25d9bb: `measure-main.json`, `measure-main.log`) is part
one's census (every record of every tree of every card the bulk holds whose instruction waits on
an "if you do" or "when you do", 1,898 records on 1,503 cards, the facts each family's link
derives at it captured as the links are built), with the payment's own facts (what, pool,
count, the whitelist's standing, leaf) and the unit's delivery. For the 667 cards with a record
in this slice's cells it reads the four numbers on the three boards today and again under a
probe that lives only in that folder (`costs-2/probe.py`, a monkeypatch): the wait read as no
condition where the controller's own option gives up the card itself or a payment of a measured
supply, a resolving discard read as a cost leaf with no filter (below), and the resolving
supply added to the link's `spends`. `costs-2/table.py` writes the cells by family
(`table-main.md`) and `compact.py` the table below (`table-compact-main.md`). "Reads today" is
the link's at the waiting instruction: the one condition value, and on a repeating link the
count-once ceiling at it (the smaller of once and 0.70 times its repeating reading). The movers
are cards whose number moves under the probe (by family: removal theirs or yours / card draw /
mana); a card is counted in each cell it has a record in.

| X gives up | unit | records (cards) | families (records) | reads today | priced as an activation cost of it | cards the probe moves (removal / card draw / mana) | five cards |
|---|---|---|---|---|---|---|---|
| a land | one-shot trigger | 7 (5) | card draw 1, mana 1, no link 5 | condition value 2 | no condition (a one-shot's supply caps nothing) | 0 / 1 / 1 | Akuta, Born of Ash; Excavating Anurid; Springbloom Druid; Tenured Tethermage; Brood Astronomer |
| a land | repeating trigger | 3 (3) | card draw 1, no link 2 | ceiling at the condition value 1 | no condition; uses capped by lands kept | 0 / 1 / 0 | Leviathan; Spiked Ripsaw; Yuma, Proud Protector |
| a plain creature | activated | 2 (1) | card draw 1, no link 1 | no condition 1 | the resolving creature added to the cost's (`sacrifices`) | 0 / 0 / 0 | Heart-Shaped Herb |
| a plain creature | loyalty | 8 (5) | card draw 1, mana 1, no link 4, removal 2 | no condition 4 | the resolving creature added to the cost's; a minus once a game | 0 / 0 / 0 | Garruk Relentless; Grist, the Hunger Tide; Minsc & Boo, Timeless Heroes; Thomil, the Destroyer; Vivien on the Hunt |
| cards from a graveyard | one-shot trigger | 4 (4) | card draw 2, no link 2 | condition value 2 | no condition | 0 / 2 / 0 | Bushy Bodyguard; Curious Forager; Treetop Sentries; Euru, Acorn Scrounger |
| cards from hand | activated | 1 (1) | removal 1 | ceiling at the condition value 1 | no condition; uses capped by spare cards | 0 / 0 / 0 | Serum-Core Chimera |
| cards from hand | loyalty | 4 (3) | card draw 3, no link 1 | ceiling at the condition value 3 | no condition; uses capped by spare cards | 0 / 3 / 0 | Nahiri, the Harbinger; Quintorius, History Chaser; Sarkhan, Fireblood |
| cards from hand | one-shot spell | 13 (13) | card draw 10, removal 3 | condition value 13 | no condition | 1 / 10 / 0 | Abandon Attachments; Glacial Dragonhunt; Hypothesizzle; Ill-Timed Explosion; Incinerating Blast |
| cards from hand | one-shot trigger | 60 (49) | card draw 40, no link 14, removal 4, tokens 2 | condition value 44 | no condition | 1 / 32 / 0 | Anthropede; Ashling, Rekindled; Awaken the Honored Dead; Big Wheel; Bitter Reunion |
| cards from hand | repeating trigger | 73 (65) | card draw 45, mana 2, no link 22, removal 4 | ceiling at the condition value 51 | no condition; uses capped by spare cards | 1 / 29 / 1 | Academy Raider; Akki Ronin; Amber Gristle O'Maul; Armix, Filigree Thrasher; Artist's Talent |
| cards from hand (mandatory X) | activated | 6 (6) | card draw 3, no link 3 | ceiling at the condition value 3 | no condition; uses capped by spare cards | 0 / 0 / 0 | Akoum Flameseeker; Evie Frye; Gristle Glutton; Knowledge Vault; Seven of Nine, Tertiary Adjunct |
| cards from hand (mandatory X) | one-shot spell | 4 (4) | card draw 2, no link 1, removal 1 | condition value 3 | no condition | 0 / 2 / 0 | Kindle the Carnage; Stormshriek Feral; Test of Identity; Anguished Recollection |
| cards from hand (mandatory X) | repeating trigger | 5 (5) | card draw 2, no link 3 | ceiling at the condition value 2 | no condition; uses capped by spare cards | 0 / 0 / 0 | Shadow of the Goblin; Talion's Messenger; Territorial Kavu; Teo, Spirited Glider; Alberix, the Trade Planet |
| life | one-shot static | 1 (1) | card draw 1 | condition value 1 | no condition | 0 / 1 / 0 | Hive Mind Coprocessor |
| life | one-shot trigger | 5 (5) | no link 3, removal 2 | condition value 2 | no condition | 1 / 0 / 0 | Ambulatory Edifice; Blood Operative; Master of Death; Rankle, Pitiless Trickster; Shedding Snake |
| life | repeating trigger | 30 (25) | card draw 12, mana 1, no link 11, removal 2, tokens 4 | ceiling at the condition value 15 | no condition; uses capped by life above the quartile | 1 / 7 / 1 | Arrogant Poet; Bringer of the Black Dawn; Call of the Ring; Corpses of the Lost; Savra, Queen of the Golgari |
| mana | activated | 1 (1) | no link 1 | - | the mana added to the ability's: the use-rate table at the total cost | 0 / 0 / 0 | Jacob Hauken, Inspector |
| mana | loyalty | 1 (1) | no link 1 | - | the mana added to the ability's | 0 / 0 / 0 | Rowan, Scholar of Sparks |
| mana | one-shot spell | 3 (3) | no link 3 | - | none: the use-rate table is measured on activated abilities | 0 / 0 / 0 | Forgotten Lore; Shrouded Lore; Transmute Artifact |
| mana | one-shot static | 6 (6) | no link 4, tokens 2 | - | none (as above) | 0 / 0 / 0 | Antagonist Incorporator; Decaying Soil; Farmstead; Reborn Hero; Assemble the Rank and Vile |
| mana | one-shot trigger | 108 (88) | card draw 36, no link 55, removal 10, tokens 7 | condition value 45, no condition 1 | none (as above) | 6 / 30 / 0 | Akoum Firebird; Asgardian Inspiration; Bitter Chill; Carrion Thrash; Dutiful Replicator |
| mana | repeating trigger | 416 (319) | card draw 45, no link 286, removal 34, tokens 52 | ceiling at the condition value 78, no condition 1 | none (as above) | 23 / 43 / 0 | Aerie Worshippers; Azor, the Lawbringer; Bearer of Silence; Dromar, the Banisher; Furnace Celebration |
| the card itself | activated | 1 (1) | card draw 1 | ceiling at the condition value 1 | no condition; its use ends the card's stay | 0 / 1 / 0 | Eden, Seat of the Sanctum |
| the card itself | one-shot trigger | 24 (24) | card draw 4, no link 11, removal 7, tokens 2 | condition value 11 | no condition | 4 / 4 / 0 | Ajani's Last Stand; Blind Zealot; Cacophony Scamp; Curse of Silence; Dauthi Mindripper |
| the card itself | repeating trigger | 15 (7) | card draw 4, no link 9, removal 2 | ceiling at the condition value 6 | no condition; its use ends the card's stay | 1 / 3 / 0 | Angelic Renewal; Blood Speaker; Goblin Grenadiers; Preferred Selection; Sanctum of Ugin |
| the card's own counters | repeating trigger | 23 (17) | card draw 2, mana 1, no link 16, removal 3, tokens 1 | ceiling at the condition value 6 | no condition; uses capped by the counters it enters with (`counter_uses`) | 0 / 0 / 1 | Atraxa's Skitterfang; Guiding Hydra; Kappa Tech-Wrecker; Purestrain Genestealer; Sarulf, Realm Eater |
| untapped creatures tapped | repeating trigger | 15 (13) | card draw 3, no link 10, removal 2 | ceiling at the condition value 5 | no condition; uses capped by untapped others | 0 / 1 / 0 | Aziza, Mage Tower Captain; Caparocti Sunborn; Myr Battlesphere; Raff, Weatherlight Stalwart; Rent Is Due |

Two findings shape the build:

- **A resolving discard is "unmeasured" for one reason**: `supplies.cost_spend` reads a discard
  effect's `filter` (phase writes none on an effect: `MISSING`, not `None`) as a filter, so 149
  of the 151 optional discards and all 15 mandatory ones (part one's finding, 13 of them under an
  "if you do") are filed as a cost the board cannot price. With the effect's missing filter read as none (a discard at random or
  with an "unless" filter kept unmeasured), they are spare cards, the activation cost's supply.
- **Mana is priced by the use-rate table only on an activated ability.** `impact.use_turns`
  reads it (`Board.use_rate`, E28) for a use its controller activates, by the cost and the mana
  left after paying; a trigger's or a spell's delivery never reads it. 533 of the 535 records
  of an optional mana payment ("you may pay {N}") are on a trigger (108 one-shot, 416 repeating), a spell or a static.
  The probe's reading of them with no cost read at all (the bound) moves 29 removal cards and
  73 card-draw cards, Furnace Celebration ("Whenever you sacrifice another permanent, you may
  pay {2}. If you do, this enchantment deals 2 damage to any target.") 0.4616 to 1.6233 theirs
  on Commander, which is no price. Item 4 stops on them (below).

The probe's largest movers (limited / Brawl / Commander): Quintorius, History Chaser gained
0.5726 / 0.6507 / 0.6933 to 2.3209 / 2.2411 / 3.3088 ("[+1]: You may discard a card. If you
do, draw two cards, then mill a card": a plus ability each turn, capped by spare cards); Ill-Timed
Explosion theirs 1.1010 / 0.7910 / 3.5388 to 1.5728 / 1.1300 / 5.0555; Springbloom Druid mana
2.3711 / 2.8121 / 3.3997 to 3.3873 / 4.0173 / 4.8567; Preferred Selection gained 1.0864 /
1.3682 / 1.6374 to 1.7933 / 2.3832 / 2.9338. Down: Savra, Queen of the Golgari theirs 0.3869
/ 0.2953 / 1.0919 to 0.1836 / 0.1897 / 0.6605 and Boundary Lands Ranger gained by under 0.002.
Row crossings under the probe (all up): the removal row on Commander, Ambulatory Edifice,
Armix, Filigree Thrasher, Blind Zealot, Embersmith, Flameblast Dragon, Goblin Grenadiers,
Lightning Cloud, Necrite, Ruthless Sniper and Wolf of Devil's Breach; the wipe row, Oros, the
Avenger on every board and Savra on Commander. Embersmith, Flameblast Dragon, Lightning Cloud,
Oros and Ruthless Sniper are mana triggers (stopped below). In all, the probe moves 36 cards'
removal theirs, 33 yours, 165 card draw and 4 mana; the plain creature on an activated or
loyalty ability moves no number (each such ability is used once a game).

### Item 2: the resolving creature on an activated or loyalty ability's links

**What changed.** The record held the creature an activated or loyalty ability gives up as it
resolves (`terms.creatures_given`), but `deaths`'s unit loop wrote the activation cost's count
over it, and card draw's links took `unit_use_facts`' (the activation cost's alone). Both now add
the cost's creatures to the resolving ones, as the mana links did (part one's review, finding 1).
`sacrifices` goes 0 to 1 on the links of Grist, the Hunger Tide's "[−2]: You may sacrifice a
creature. When you do, destroy target creature or planeswalker.", Minsc & Boo, Timeless
Heroes's −2, Garruk, the Veil-Cursed's "[−1]: Sacrifice a creature. If you do, search …",
Heart-Shaped Herb ("{2}, {T}, Sacrifice this artifact: You may sacrifice a creature. If you do,
…"), and on the sacrifice links of Thomil, the Destroyer's [0] and Vivien on the Hunt's [+2].
**No number moves** (`costs-2/verdict-325b4c58.txt`): the minus abilities and the Herb are used
once a game (CR 606.3; the Herb sacrifices itself), a one-shot's uses are not capped by supply,
and Thomil's and Vivien's own sacrifice links already counted the creature they are.

### Item 3: an optional give-up of the card itself is a cost

**What changed.** `terms.priced_option`: an "if you do" / "when you do" on an option of the
controller's own whose every payment as it is done is one the board prices as the same payment
in an activation cost is (`terms.PRICED_ON_RESOLUTION`; the card itself first, "always
payable") is no condition and no option (`terms.optional`, so card draw's L45 and L2 read no
option word on it), yet one its controller may decline (`terms.may_decline`, the mana floor).
"Every payment" is `TreeTerms.given_with`: the payments at the option's key and under it, those
of each later instruction its "you may" is carried to before the wait ("you may pay {1}{R} and
discard a card. If you do" — Wolf of Devil's Breach) and those of each instruction waiting on it
(phase writes Preferred Selection's "You may sacrifice this enchantment and pay {2}{G}{G}. If
you do" as the sacrifice and a payment waiting on it: its mana keeps the condition, below). What
waits on giving up the card itself goes off once (`terms.ends_its_card`; the removal, card-draw
and mana links built there are not repeatable), as a use whose activation cost sacrifices the
card does (CR 701.21a). DRAW L45 and L2 turn 7 and 3 cards fewer.

**Movers** (`costs-2/movers-item3.txt`, the commit before against f9a42fdf), limited / Brawl /
Commander:

- removal theirs, by 1/0.70: Wasp of the Bitter End 0.4275 / 0.3164 / 0.5985 to 0.6108 / 0.4520 /
  0.8550; Throwing Knife 0.3023 / 0.2420 / 0.4659 to 0.4318 / 0.3457 / 0.6656; Blind Zealot and
  Necrite 0.2542 / 0.2305 / 0.4076 to 0.3631 / 0.3293 / 0.5823; Goblin Grenadiers 0.2243 / 0.2170
  / 0.3956 to 0.3204 / 0.3101 / 0.5651.
- removal yours: Throwing Knife 0.3667 / 0.2919 / 0.3055 to 0.5238 / 0.4169 / 0.4364 (1/0.70);
  Goblin Grenadiers 0.7770 / 1.0536 / 1.0325 to 0.9141 / 1.2395 / 1.2148 and Wasp of the Bitter
  End 1.4812 / 1.5358 / 1.5622 to 1.7426 / 1.8068 / 1.8378 (the destroy, aimable at your own
  creature, now leads the card's own sacrifice in its ability).
- card draw: by 1/0.70, Impaler Shrike 0.9118 / 1.2364 / 1.2117 to 1.3026 / 1.7663 / 1.7310,
  Dreamcatcher 0.5996 / 0.6176 / 0.6240 to 0.8566 / 0.8823 / 0.8914, Pitchstone Wall 0.5568 /
  0.5825 / 0.5993 to 0.7954 / 0.8322 / 0.8562, Curse of Silence 0.5856 / 0.5803 / 0.5922 to
  0.8365 / 0.8290 / 0.8460, Blood Speaker 0.3039 / 0.4121 / 0.4039 to 0.4342 / 0.5888 / 0.5770;
  read once where they read the count-once ceiling: Sanctum of Ugin 0.5264 / 0.5803 / 0.5922 to
  0.7557 / 0.8290 / 0.8460, Eden, Seat of the Sanctum 0.2061 / 0.3742 / 0.4940 to 0.6353 /
  0.7291 / 0.7920 ("{5}, {T}: Mill two cards. Then you may sacrifice this land. When you do,
  return …": its one-shot reading at the turn its {5} is there, where it read 0.70 times its
  reading at the use rate); Servant of the Stinger Commander only 0.4033 to 0.4267 (it keeps its
  crime condition; once, it no longer takes its repeating reading where that is under once, as
  the mandatory form, Standstill's, is read).
- ROW CROSSINGS: Blind Zealot, Goblin Grenadiers and Necrite enter the Commander removal row.
- link facts only: Flamespeaker's Will, Flaxen Intruder, Mortal Obstinacy (an artifact or an
  enchantment destroyed).

### Item 4: an optional cost in a measured supply, priced as the activation cost of it is

One commit a supply; each proof is the kit's dump of that commit (or, where the stated row
counts were fixed after it, of the working tree it was cut from, with the counts checked on the
next commit's dump) against the commit before. The plumbing came with the first supply: the
links built where an option priced as a cost or a mandatory cost the board prices is waited on
carry its measured supply as `spends` (`terms.supplies_given`, added to an activation cost's:
`supplies.add_spends`), so a repeating one is capped as the same cost in an activation cost is,
and a one-shot is not capped at all; a mana link's land stays its own loss
(`ManaLink.lands_lost`, `legacy._spends_but_lands`: one owner).

- **Mana: STOPPED.** `impact.use_turns` reads the use-rate table (`Board.use_rate`, E28) only
  for an ability its controller activates; 533 of the 535 optional mana payments are on a
  trigger (108 one-shot, 416 repeating), a spell or a static, whose delivery never reads it, and
  the two on an activated or a loyalty ability (Jacob Hauken, Inspector; Rowan, Scholar of
  Sparks) have no link. Pricing a trigger's or a spell's payment needs a new measured input (the
  share of such payments made by cost and mana left, on whichever player's turn the trigger
  resolves) or a ruling carrying E28 to it, and a one-shot's needs a weighing of the card's own
  cost beside the payment on its turn (the existing one-shot reading takes the larger of the
  two, not their sum). Without a cost read at all (the probe's bound) 29 removal and 73 card-draw
  cards would move, Furnace Celebration 0.4616 to 1.6233 theirs on Commander. They keep the
  condition; Preferred Selection's sacrifice "and pay {2}{G}{G}" with them.
- **Cards from hand** (77d6b653). A resolving discard names no card unless it is at random or
  under an "unless" filter (`supplies._any_card`; phase writes no filter on a `Discard` effect,
  `MISSING`, which read as a filter), so the record files it measured, as a discard in an
  activation cost, and the mandatory ones are priced by part one's view (Akoum Flameseeker).
  Movers (`movers-discard.txt`): card draw 77 cards, 76 up on every board, Boundary Lands Ranger
  down on limited and Commander under 0.002 (its repeat reading, kept by its power-4 condition,
  is now capped by spare cards). One-shots by 1/0.70 (Bitter Reunion 0.7293 to 1.0418 on
  Commander); repeating ones capped by spare cards: Shadow of the Goblin 0.1035 / 0.1062 /
  0.1112 to 0.2561 / 0.3012 / 0.3514 (its discard is mandatory, not optional: "At the
  beginning of your first main phase, discard a card. If you do, draw a card.", priced by G54's
  view now that the discard is measured; 1.0785 / 1.2683 / 1.4797 uses, the spare cards over
  its turns out, x 0.95 x 0.25 a loot), Quintorius, History Chaser 0.5726 / 0.6507 / 0.6933 to
  0.9120 / 0.8577 / 1.3218 (0.7680 / 0.7222 / 1.1131 uses x 1.1875). The ten largest on
  Commander: Quintorius, Thrilling Discovery 0.8650 to 1.2357, Resonance Technician 0.7986 to
  1.1408, Bitter Reunion, Invasion of Mercadia, Kickoff Celebrations, Melded Moxite, Ragged
  Short Spear, Saheeli's Lattice (each 0.7293 to 1.0418), Origin of Thor 0.7224 to 1.0321.
  Removal theirs 3 up (Ill-Timed Explosion 1.1010 / 0.7910 / 3.5388 to 1.5728 / 1.1300 / 5.0555;
  Tether Technician; Armix, Filigree Thrasher 0.4076 to 0.5823, into the Commander removal row),
  yours 2, mana 1 (Crucias, Titan of the Waves, legal nowhere in Commander). DRAW L45, L2 and L48
  turn 54 and 16 fewer and 1 more (Akki Ronin's "attacks alone" is its one condition left).
- **Life** (bc84cbbd). Movers: card draw 7 up (Seymour Flux 0.2593 / 0.3793 / 0.3870 to 0.8774
  / 1.5700 / 1.4739: each upkeep, 0.9235 / 1.6526 / 1.5514 uses, the life past the quartile over
  its turns out, 3.68 / 6.14 / 9.49, not binding; Voracious Tome-Skimmer 0.5993 to 1.6232;
  Bringer of the Black Dawn 0.3542 to 1.2404; Erebos, Bleak-Hearted 0.5873 to 1.1583; Hive Mind
  Coprocessor, Raiders' Spoils, Crossway Troublemakers by 1/0.70), mana 1 up (Zhentarim Bandit
  0.4145 / 0.4816 / 0.4492 to 0.8144 / 0.9818 / 0.8087: a Treasure each attack, no longer held to
  once), removal theirs 1 up (Ambulatory Edifice 0.3656 to 0.5223, into the Commander removal
  row) and 1 DOWN: Savra, Queen of the Golgari 0.3869 / 0.2953 / 1.0919 to 0.1836 / 0.1897 /
  0.6605 ("Whenever you sacrifice a black creature, you may pay 2 life. If you do, each other
  player sacrifices a creature of their choice."): held to once by the condition, it now counts
  at the board's stated event rate on your black creatures (0.21 / 0.30 / 0.28 uses), and, with
  no condition, one use takes a creature of each of three opponents: it ENTERS THE COMMANDER WIPE
  ROW. DRAW L45 and L2 turn 8 and 5 fewer, MANA L45 1.
- **A land** (d5085732). By 1/0.70: Excavating Anurid 0.5718 to 0.8169 cards on Commander, Yuma,
  Proud Protector 0.5485 to 0.7836, Springbloom Druid 3.3997 to 4.8567 mana. No crossing.
- **Cards from a graveyard** (16480c74): nothing moves (verified: no number and no link fact).
  The four cards of today's bulk that give them up on resolution forage (CR 701.61a: "Exile
  three cards from your graveyard or sacrifice a Food"); the Food is a sacrifice the board does
  not price and no ruling reads a choice of how to pay at its best, so Treetop Sentries, Curious
  Forager, Bushy Bodyguard and Euru, Acorn Scrounger keep the condition (with the graveyard arm
  read at its best, Treetop Sentries's draw would read its value over 0.70).
- **Untapped creatures tapped** (8cca4e20). Raff, Weatherlight Stalwart 0.5794 / 0.6008 / 0.6111
  to 0.7778 / 0.7628 / 0.7113 (its cast trigger's 1.7872 / 2.1293 / 1.7986 uses times the share
  of turns with two other untapped creatures, 0.4581 / 0.3771 / 0.4163, x 0.95). The other tap
  options name artifacts or a type (unmeasured) or have no link.
- **The card's own counters** (74d2ffc1). `Payment.uses` (the counters it enters with,
  `supplies.counted_counter_uses`, which now reads an instruction's counter kind) and
  `terms.counters_given`, on the links' `counter_uses` (the fewer of it and an activation
  cost's: `supplies.fewer_uses`). **DRAW L63 and DEATH L63 turn nothing and are deleted.** Dawn
  of a New Age 0.5519 / 0.5674 / 0.5834 to 2.3654 / 2.4318 / 2.5003 (its hope counters, one for
  each creature you control, a count read as an X: 3 x the copies cast x 0.95; read again in
  fix round 1, below, 1.7114 / 1.2021 / 1.5838); Clockwork Hydra
  theirs 0.1637 / 0.1625 / 0.3546 to 0.2339 / 0.3806 / 0.6973 and yours 0.2144 / 0.3303 / 0.2915
  to 0.3063 / 0.5877 / 0.4797 (its four counters not binding), INTO THE COMMANDER REMOVAL ROW;
  Purestrain Genestealer 1.2732 / 1.8760 / 2.1145 to 1.8189 / 3.0395 / 3.0758 mana. DRAW L45, L2
  and MANA L45 one card fewer each.

**DEATH L16e** (a parked clause's "if you do") stays: none of its cards' costs is a priced one
(Ib Halfheart, Goblin Tactician sacrifices a Goblin, a named kind; Giant Albatross's and Which
of You Burns Brightest?'s are mana, stopped above; Lurking Spinecrawler's is a free option).

### What the slice leaves

- Mana paid on resolution on a trigger, a spell or a static (533 records): a measured share of
  such payments made, or a ruling carrying the use-rate table to them, and for a one-shot a
  weighing of the card's cost with the payment on its turn.
- A choice of how to pay (forage's graveyard or Food): no ruling reads it at its best.
- An optional give-up of the card itself on a trigger now goes off once, at the copy's arrival,
  whatever its event's rate (Servant of the Stinger), as the mandatory form already did.
- DRAW L45's `delete_with` still names L10c, whose one card (Battlefield Scavenger) left it when
  its discard became a cost; whether the pair is still needed is for the next table-step slice
  (the scan's closures are clean either way).

The tables as the code has them: DRAW 19 rows (12 blocked), MANA 12 (10 blocked), DEATH 22 (18
blocked), USES 2 (1 blocked).

### Fix round 1

The review (`~/mtg/tuner-work/cause-graph/drafts/review-costs-part2.md`, outputs in
`impact/review-costs-2/reviewer/`) found: (1) four type errors, CI's `uvx ty check src/` step
failing; (2) Dawn of a New Age's hope counters, "This enchantment enters with a hope counter on
it for each creature you control.", read as a stated X of 3 on every board, so its end-step
draw read 2.37 / 2.43 / 2.50 cards (limited / Brawl / Commander) where the board's measured
creature count as the card arrives gives at most 1.71 / 1.20 / 1.58; (3) Raff, Weatherlight
Stalwart's "you may tap two untapped creatures you control" read as two other creatures,
though Raff may be one; (4) Eden, Seat of the Sanctum's give-up of itself read once, where the
smaller of once and its use-rate reading would be lower; (5) Quintorius, History Chaser's
spare-card cap not counting the cards each use draws; (6) text: mana paid on resolution not
recorded as open in the backlog, and Shadow of the Goblin's discard called optional. Proofs in
`impact/costs-2-fix1/`.

1. **The type errors** (e645818a). `draws._tree_links` casts the use facts it adds to a
   resolving payment's, as `mana` does (its local `cast` renamed so as not to hide
   `typing.cast`); `terms.ends_its_card` guards an instruction that waits on nothing. Nothing
   moves: the kit's dump of e645818a equals the head's (0f402fe4) byte for byte in `pool.json`,
   `lanes.json`, `scan.json` and the decompressed `facts.jsonl.gz`
   (`identity-e645818a.txt`).
2. **Counters a card enters with for each object the board counts** (bd7ecee9). Such counters
   are now what they count (`supplies.entering_counted`: the counted amount's own read,
   `mana._counts`, of an `ObjectCount`), carried on the link's `counter_uses` by that key in
   place of the X's `-1`, and `impact.counter_bound` reads them on the turn each copy arrives:
   for each arrival turn the share of copies cast then (`cast_by`'s own weights) times the
   board's count on that turn (`mana_impact.count_on`, which reads your creatures by turn,
   `Board.mean_on`, where asked: `creatures_by_turn`). Of the whole bulk
   (`census-counters-e645818a.txt`), 263 cards enter with a number of counters that is no fixed
   number; on a handful the count is of objects the board counts (creatures you control:
   Dawn of a New Age, Crowd-Control Warden, Squad Captain; lands: Dakkon, Shadow Slayer,
   Michelangelo, On the Scene; Islands: Tidewalker; the census also listed Giada, Font of Hope
   and its other face, which do not enter with counters themselves: "Each other Angel you
   control enters with an additional +1/+1 counter on it for each Angel you already control."), and only Dawn of a New Age has a link reading its counters. **Mover: Dawn of a
   New Age, card draw 2.3654 / 2.4318 / 2.5003 to 1.7114 / 1.2021 / 1.5838** (main 0.5519 /
   0.5674 / 0.5834; the review's "at most" figures, 1.8014 / 1.2654 / 1.6671 creatures over its
   arrivals x 0.95 a card, to the fourth decimal: a CEILING, not an expected value: see "What
   the verification left"). No other number and no other link fact moves
   (`verdict-bd7ecee9.txt`); no row is crossed (card draw has none). Left as they were, read as
   an X (`costs.X_COST_VALUE`) or, for mana, the sunburst cap: the counters counted off what
   the board does not carry (Academy Elite's and Drakestown Forgotten's graveyard cards, Realm
   Seekers's hands, Investigator's Journal's "greatest number of creatures a player controls", Ulasht, the Hate Seed's sum, Marath,
   Will of the Wild's mana spent) and sunburst's colours spent (Chamber Sentry, Infused Arrows,
   Suncrusher, Crystalline Crawler, Pentad Prism), each the reading it had on main.
3. **Raff: left.** The one read, `Board.untapped_others`, takes the others of a creature card,
   and of the sixteen cards it reaches (`census-tapped-bd7ecee9.txt`) only Raff and two
   activated costs could count the card itself (CR 302.6 stops only "A creature's activated
   ability with the tap symbol or the untap symbol in its activation cost"); four creatures pay
   {T} beside the tap (CR 107.5: "A permanent that's already tapped can't be tapped again to
   pay the cost") and eight are no creature. Raff stays at 0.7778 / 0.7628 / 0.7113 cards, 1.2624
   / 1.2494 / 1.0973 with Raff one of the two (`raff-probe.txt`); the backlog's (f2) i says
   what it needs.
4. **Text and backlog.** The backlog's (f1) ii records mana paid on resolution on a trigger, a
   spell or a static as open (533 records, about 186 with links: card draw 81, removal 44,
   tokens 61) and what it waits on; (f2) records Eden (once 0.792 cards on Commander, 0.706 at
   the smaller of once and its use-rate reading, an activation cost's sacrifice of the card read
   the same way), Quintorius (1.1131 uses capped, 2.79 uncapped) and forage. Shadow of the
   Goblin's discard is mandatory (item 4 above, corrected).

Every mover of the round, limited / Brawl / Commander: Dawn of a New Age's card draw, as above.
The tables are unchanged: DRAW 19 rows (12 blocked), MANA 12 (10 blocked), DEATH 22 (18
blocked), USES 2 (1 blocked).

### What the verification left

`~/mtg/tuner-work/cause-graph/drafts/verify-costs-part2-fix1.md`: merge after text fixes; no
code to change. The type check is clean on the fixed head and reports the four errors on the
head before it; the type fixes' dump is byte-identical to that head's. The Dawn of a New Age
fix extends the shared reads (a flag on `count_on`; `entering_counted` over `mana._counts`), no
number typed in, and no other card can move by it (`counter_bound` is called from `paced` alone
and its path for a fixed number is the old code). With `entering_counted` disabled, the card's
test fails on all three boards. Leaving Raff, Weatherlight Stalwart was right: Larder Zombie and
Supportive Parents would move with it, and the fix needs facts the link does not carry.

- **Dawn of a New Age's number is a ceiling.** The code caps the uses by the MEAN creature count
  over all copies together against the mean number of end steps the card stays out, so a copy
  that arrives with many creatures lends uses to a copy that arrives with none (0.119 / 0.384 /
  0.314 of arrivals on limited, Brawl and Commander, by the verifier's count). Three readings,
  limited / Brawl / Commander: the mean count against the mean stay (the code) 1.7114 / 1.2021 /
  1.5838; the same cap taken per arrival turn 1.4686 / 1.2019 / 1.3801; each copy's own count
  against its own stay 1.1384 / 0.8590 / 1.0461. The last is the expected value, and the board
  already turns its spread of creature counts into a capped count elsewhere (`Board.past_kept`).
  The card-draw number is read by nothing yet; the backlog, for the next costs slice.
- A key naming basic land types would read the card's colour identity as nothing in the new
  count; no card has that shape today.
