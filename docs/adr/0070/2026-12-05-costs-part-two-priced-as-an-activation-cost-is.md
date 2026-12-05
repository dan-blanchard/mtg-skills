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
