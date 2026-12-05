## Amendment, 2026-12-05: costs, part one: what a card makes its controller give up on resolution

Something a card makes its controller give up for an effect is a cost wherever the card writes
it. Before this slice the record priced one shape of it, a plain creature given up at the
controller's option as a REPEATING trigger resolves; this slice measures every shape on the
whole bulk (35,454 cards, one an oracle id) and builds the ones the rulings plainly cover.
Proofs with the proof kit (`~/mtg/tuner-work/cause-graph/impact/kit/`), outputs in
`~/mtg/tuner-work/cause-graph/impact/costs-1/`. Card texts are the repository's own lookups
(`kit/card.sh`); rules are `rules-lookup` on the 2026-06-19 rules file (`costs-1/rules.txt`).

### The rulings (quoted from the rulings digest, `drafts/rulings-digest.md`)

- COST: "A cost is priced by supply where the board measures it, and is a condition where it
  does not, wherever the card writes it and whether the ability is one-shot or repeating.
  Measured supplies (...): mana (the use-rate table), plain creatures, lands, spare cards to
  discard, life above the winners' lower quartile, untapped creatures to tap, cards in the
  graveyard. Everything else (an artifact, energy, a sacrifice naming a type or quality, ...)
  reads the one condition value."
- CEILING and CREATURE-COST: the amendment "counting once is a ceiling; an optional creature
  cost is a cost" (rulings 1 and 2 of 2026-12-02).
- G47: ""Do X. When you do, Y" with X mandatory is no condition."
- G54: ""Do X. If you do, Y" with X mandatory is a cost priced by its supply. CR 118.12: "The
  action [do something] is a cost, paid when the spell or ability resolves." Giving up the card
  itself is always payable and is no condition (Mystery Key: "sacrifice this Equipment. If you
  do, draw three cards", 1.750 to 2.500); a land, a creature or the card's own counters are read
  by that supply (The First Eruption's "Sacrifice a Mountain. If you do, ..."; Dawn of a New
  Age's "remove a hope counter from this enchantment. If you do, draw a card"); what the board
  cannot price keeps the condition value. An "If they do" that is another player's choice is
  not this shape (Divert Disaster, Tainted Specter: record errors to fix first)."
- G55: "The count-once ceiling is one rule in the four numbers."
- ONE-VALUE: "Every condition in every per-card number reads ONE value, 0.70 (...)" / "A
  choice the controller makes ("you may") is NOT a condition: an optional effect reads as
  unconditional."

The rules (`rules-lookup`): CR 118.12, "Some spells, activated abilities, and triggered
abilities read, "[Do something]. If [a player] [does, doesn't, or can't], [effect]." Or "[A
player] may [do something]. If [that player] [does, doesn't, or can't], [effect]." The action
[do something] is a cost, paid when the spell or ability resolves. The "If [a player] [does,
doesn't, or can't]" clause checks whether the player chose to pay an optional cost or started
to pay a mandatory cost, regardless of what events actually occurred."; CR 118.12a, "[Do
something] unless [a player does something else]." This means the same thing as "[A player may
do something else]. If [that player doesn't], [do something]."; CR 603.12 (reflexive triggers,
"trigger based on whether the trigger event or events occurred earlier during the resolution of
the spell or ability that created them"); CR 606.3 (a loyalty ability once a turn).

### Item 1: the measurement (built nothing)

`costs-1/measure.py` (run on main a0de60d3: `measure-main.json`, `measure-main.log`) walks every
record of every tree of every card the bulk holds whose instruction waits on an "if you do" or
"when you do" (`terms.After`, relation `did` / `when_did`), and captures the facts each family's
link derives at that instruction as the links are built. `costs-1/table.py` writes the cells
(`table-main.md`, one row per relation, what X gives up, one-shot or repeating and family;
`table-compact-main.md`, the table below). 1,898 records on 1,503 cards: "you may X. If you do"
1,239; "you may X. When you do" 233; "X. If you do" with X mandatory 194; "X. When you do" with
X mandatory 119; another player's option 62; an option under a condition of its own 49; none
found 2. "What X gives up" is the record's payment on X (`terms.After.what`, else the payment
at X's key); "no payment recorded" is an X that gives nothing up the record types (a return, a
reveal, a counter) or one phase did not parse (`Unimplemented`). One-shot or repeating is the
unit's delivery (a spell, a one-shot trigger; an activated or loyalty ability, a repeating
trigger by `reads.unit_repeats`). "Record today" is `terms.conditional` and
`terms.creatures_given` at the instruction; "links read today" the derived facts of the links
built there (`cond`: the one condition value, and on a repeating link the count-once ceiling;
`sac N`: N creatures, capped by your supply; `opt`: an option; tokens: `bodies` reads no term).

| relation | X gives up | records (cards) | one-shot / repeating | families (records) | record today | links read today | the rulings give | three cards |
|---|---|---|---|---|---|---|---|---|
| X. If you do (X mandatory) | a creature with a type or quality named | 2 (2) | 1 / 1 | tokens 2 | cond 2 | no term 2 | condition value (COST: the board cannot price it) | Dreadfeast Demon; Promise of Aclazotz // Foul Rebirth |
| X. If you do (X mandatory) | a land | 1 (1) | 1 / 0 | removal 1 | cond 1 | cond 1 | cost priced by its supply (G54) | The First Eruption |
| X. If you do (X mandatory) | a plain creature of yours | 4 (3) | 2 / 2 | card draw 2, no link 2 | cond 4 | cond 2 | cost: no condition, carried, capped by creature supply (G54) | Garruk Relentless // Garruk, the Veil-Cursed; Victimize; Yuna's Decision |
| X. If you do (X mandatory) | another permanent (a token) | 1 (1) | 1 / 0 | no link 1 | cond 1 | - | condition value (COST: the board cannot price it) | The City on the Edge of Forever |
| X. If you do (X mandatory) | another permanent (named) | 11 (10) | 6 / 5 | no link 10, removal 1 | cond 11 | no cond 1 | condition value (COST: the board cannot price it) | Basalt Golem; Bronze Bombshell; Daretti, Scrap Savant |
| X. If you do (X mandatory) | anything else (other_counters) | 2 (2) | 0 / 2 | card draw 1, no link 1 | cond 2 | cond 1 | condition value (COST: the board cannot price it) | Mister Hyde, Monster Within; Woeleecher |
| X. If you do (X mandatory) | cards from hand | 13 (13) | 6 / 7 | card draw 10, no link 2, removal 1 | cond 13 | cond 11 | cost priced by its supply (COST) (G54) | Akoum Flameseeker; Chains of Mephistopheles; Gristle Glutton |
| X. If you do (X mandatory) | counters of the card | 6 (6) | 0 / 6 | card draw 2, no link 1, removal 1, tokens 2 | cond 6 | cond 3, no term 2 | cost priced by its supply (G54) | Clockwork Hydra; Dawn of a New Age; Exemplar of Strength |
| X. If you do (X mandatory) | mana | 1 (1) | 1 / 0 | no link 1 | cond 1 | - | cost priced by its supply (COST) (G54) | Guardian Angel |
| X. If you do (X mandatory) | no payment recorded (gives nothing up, or not parsed) | 130 (99) | 66 / 64 | card draw 21, mana 8, no link 83, removal 6, tokens 12 | cond 130 | cond 30, no term 12, cond another decides 3, cond opt 2 | condition value (nothing the board prices) | Archfiend's Vessel; Assimilate Essence; Bewitching Leechcraft |
| X. If you do (X mandatory) | the card itself | 23 (22) | 16 / 7 | card draw 3, no link 10, removal 5, tokens 5 | cond 23 | cond 8, no term 5 | no condition: always payable (G54) | Aang's Iceberg; Aspiring Champion; Awaken the Sky Tyrant |
| X. When you do (X mandatory) | a plain creature of yours | 2 (2) | 1 / 1 | removal 2 | no cond 2 | no cond 2 | no condition (G47); the creature carried, capped by supply (backlog e9 ii) | Minsc & Boo, Timeless Heroes; Tip the Scales |
| X. When you do (X mandatory) | another permanent (named) | 2 (1) | 0 / 2 | card draw 1, no link 1 | cond 2 | cond 1 | no condition (G47) | Nyssa of Traken |
| X. When you do (X mandatory) | anything else (other) | 7 (6) | 5 / 2 | card draw 1, mana 1, no link 3, removal 2 | no cond 5, cond 2 | no cond 4 | no condition (G47) | Kraven's Last Hunt; Primal Witchstalker; Sigil of Myrkul |
| X. When you do (X mandatory) | cards from hand | 5 (5) | 0 / 5 | no link 5 | cond 5 | - | no condition (G47) | Evie Frye; Seven of Nine, Tertiary Adjunct; Talion's Messenger |
| X. When you do (X mandatory) | counters of the card | 3 (3) | 0 / 3 | no link 2, removal 1 | no cond 3 | no cond 1 | no condition (G47) | Vhal, Scholar of Elements; Vhal, Scholar of Mortality; Vhal, Scholar of Tactics |
| X. When you do (X mandatory) | mana | 2 (2) | 0 / 2 | no link 2 | no cond 2 | - | no condition (G47) | Rubble Rouser; Shaun & Rebecca, Agents |
| X. When you do (X mandatory) | no payment recorded (gives nothing up, or not parsed) | 81 (62) | 44 / 37 | card draw 2, mana 1, no link 50, removal 25, tokens 3 | no cond 70, cond 11 | no cond 23, cond 3, no term 3, cond another decides 1, no cond opt 1 | no condition (G47) | Agatha's Soul Cauldron; Ajani, Nacatl Pariah // Ajani, Nacatl Avenger; Ancient Brass Dragon |
| X. When you do (X mandatory) | the card itself | 17 (12) | 17 / 0 | card draw 1, mana 5, no link 11 | no cond 17 | no cond 6 | no condition (G47) | Brokers Hideout; Cabaretti Courtyard; Claim the Kingdom |
| another player's option (another). If you do | no payment recorded (gives nothing up, or not parsed) | 21 (13) | 3 / 18 | card draw 1, no link 17, removal 2, tokens 1 | cond 21 | cond another decides 3, no term 1 | not this shape (another player's choice: G54's last sentence) | Clackbridge Troll; Desecration Demon; Ice Cave |
| another player's option (any_player). If you do | no payment recorded (gives nothing up, or not parsed) | 9 (9) | 3 / 6 | no link 6, removal 3 | cond 9 | cond another decides 3 | not this shape (another player's choice: G54's last sentence) | Argothian Wurm; Brain Gorgers; Carrion Rats |
| another player's option (chosen_player). If you do | cards from hand | 1 (1) | 0 / 1 | no link 1 | cond 1 | - | not this shape (another player's choice: G54's last sentence) | Apathy |
| another player's option (chosen_player). If you do | no payment recorded (gives nothing up, or not parsed) | 2 (2) | 0 / 2 | no link 2 | cond 2 | - | not this shape (another player's choice: G54's last sentence) | Dance of the Dead; Paralyze |
| another player's option (each_player). If you do | cards from hand | 2 (2) | 0 / 2 | card draw 1, no link 1 | cond 2 | cond 1 | not this shape (another player's choice: G54's last sentence) | Curse of Chaos; Miss Highwater |
| another player's option (each_player). If you do | no payment recorded (gives nothing up, or not parsed) | 19 (17) | 3 / 16 | card draw 4, no link 15 | cond 19 | cond another decides 2, cond 2 | not this shape (another player's choice: G54's last sentence) | Academy Loremaster; Curse of the Cabal; Gix, Yawgmoth Praetor |
| another player's option (either_player). If you do | no payment recorded (gives nothing up, or not parsed) | 1 (1) | 0 / 1 | no link 1 | cond 1 | - | not this shape (another player's choice: G54's last sentence) | Checks and Balances |
| another player's option (target_controller). If you do | cards from hand | 1 (1) | 1 / 0 | no link 1 | cond 1 | - | not this shape (another player's choice: G54's last sentence) | Chain of Plasma |
| another player's option (target_controller). If you do | no payment recorded (gives nothing up, or not parsed) | 6 (6) | 5 / 1 | no link 6 | cond 6 | - | not this shape (another player's choice: G54's last sentence) | Chain Lightning; Chain Stasis; Chain of Silence |
| conditional_option. If you do | another permanent (named) | 1 (1) | 0 / 1 | no link 1 | cond 1 | - | not this shape | Search the City |
| conditional_option. If you do | anything else (reveal_behold) | 2 (1) | 0 / 2 | card draw 1, mana 1 | cond 2 | cond 2 | not this shape | Omnath, Locus of All |
| conditional_option. If you do | cards from hand | 4 (4) | 3 / 1 | card draw 3, no link 1 | cond 4 | cond 2, cond another decides 1 | not this shape | Chandra's Defeat; Jadzi, Oracle of Arcavios // Journey to the Oracle; Take Out the Trash |
| conditional_option. If you do | counters of the card | 1 (1) | 0 / 1 | no link 1 | cond 1 | - | not this shape | Magnanimous Magistrate |
| conditional_option. If you do | no payment recorded (gives nothing up, or not parsed) | 27 (26) | 4 / 23 | card draw 3, no link 19, removal 1, tokens 4 | cond 27 | no term 4, cond opt 3, cond 1 | not this shape | Cartographer's Hawk; Charitable Levy; Conduit of Worlds |
| conditional_option. If you do | the card itself | 9 (3) | 4 / 5 | card draw 1, mana 1, no link 3, tokens 4 | cond 9 | no term 4, cond 1, cond opt 1 | not this shape | Charitable Levy; Last Light of Durin's Day; The Misty Mountains Cold |
| conditional_option. When you do | no payment recorded (gives nothing up, or not parsed) | 2 (2) | 0 / 2 | no link 2 | cond 2 | - | not this shape | Ezio Auditore da Firenze; Regenerations Restored |
| conditional_option. When you do | the card itself | 3 (3) | 0 / 3 | card draw 1, removal 2 | cond 3 | cond 3 | not this shape | Blood Spatter Analysis; Lavabrink Floodgates; Stensia Uprising |
| unknown. If you do | no payment recorded (gives nothing up, or not parsed) | 2 (2) | 0 / 2 | card draw 1, no link 1 | cond 2 | cond 1 | not this shape | Mila, Crafty Companion // Lukka, Wayward Bonder; The Wilds |
| you may X. If you do | a creature with a type or quality named | 7 (5) | 2 / 5 | card draw 2, mana 1, no link 3, tokens 1 | cond 7 | cond opt 3, no term 1 | condition value (COST: the board cannot price it) | Altar of the Wretched // Wretched Bonemass; Feed the Pack; Promise of Aclazotz // Foul Rebirth |
| you may X. If you do | a land | 10 (8) | 7 / 3 | card draw 2, mana 1, no link 7 | cond 10 | cond opt 3 | cost priced by its supply (COST) | Akuta, Born of Ash; Excavating Anurid; Leviathan |
| you may X. If you do | a plain creature of yours | 51 (35) | 13 / 38 | card draw 16, mana 4, no link 29, removal 1, tokens 1 | no cond + creature 31, cond 19, cond + creature 1 | no cond sac 1 10, cond 5, no cond sac 1 opt 2, cond opt 2, cond sac 1 opt 1, cond sac 1 1, no term 1 | cost: no condition, carried, capped by creature supply (CREATURE-COST, COST) | Ashnod, Flesh Mechanist; Birthing Ritual; Bloodmist Infiltrator |
| you may X. If you do | another permanent (a token) | 7 (6) | 0 / 7 | card draw 1, no link 6 | cond 7 | cond opt 1 | condition value (COST: the board cannot price it) | Bloodcrazed Socialite; Chitterspitter; Strefan, Maurer Progenitor |
| you may X. If you do | another permanent (named) | 81 (60) | 29 / 52 | card draw 22, mana 2, no link 49, removal 3, tokens 5 | cond 81 | cond opt 17, cond 9, no term 5, cond another decides 1 | condition value (COST: the board cannot price it) | Automated Warfare System; Beetle-Headed Merchants; Benthic Criminologists |
| you may X. If you do | anything else (energy) | 36 (31) | 3 / 33 | card draw 2, no link 29, tokens 5 | cond 36 | no term 5, cond opt 2 | condition value (COST: the board cannot price it) | Aether Chaser; Aether Herder; Aether Inspector |
| you may X. If you do | anything else (other) | 4 (4) | 2 / 2 | card draw 1, no link 1, removal 1, tokens 1 | cond 4 | cond opt 1, cond 1, no term 1 | condition value (COST: the board cannot price it) | Ashcoat of the Shadow Swarm; Izoni, Center of the Web; Impounding Lot-Bot |
| you may X. If you do | anything else (other_counters) | 4 (2) | 2 / 2 | card draw 2, mana 1, tokens 1 | cond 4 | cond 2, cond opt 1, no term 1 | condition value (COST: the board cannot price it) | Mari, the Killing Quill; Sanctuary Warden |
| you may X. If you do | anything else (other_permanents_tapped) | 13 (11) | 0 / 13 | card draw 3, no link 8, removal 2 | cond 13 | cond 5 | condition value (COST: the board cannot price it) | Aziza, Mage Tower Captain; Caparocti Sunborn; Civil Servant |
| you may X. If you do | anything else (reveal_behold) | 4 (4) | 2 / 2 | mana 1, no link 3 | cond 4 | cond opt 1 | condition value (COST: the board cannot price it) | Elven Passage; Sarkhan, Dragon Ascendant; Sorin the Mirthless |
| you may X. If you do | cards from a graveyard | 2 (2) | 2 / 0 | card draw 1, no link 1 | cond 2 | cond 1 | cost priced by its supply (COST) | Bushy Bodyguard; Treetop Sentries |
| you may X. If you do | cards from hand | 133 (110) | 65 / 68 | card draw 97, mana 2, no link 31, removal 1, tokens 2 | cond 133 | cond opt 79, cond 21, no term 2 | cost priced by its supply (COST) | Abandon Attachments; Academy Raider; Akki Ronin |
| you may X. If you do | counters of the card | 16 (11) | 0 / 16 | card draw 2, mana 1, no link 11, removal 1, tokens 1 | cond 16 | cond opt 3, cond 1, no term 1 | no ruling plainly covers an option of the card's own counters (G54 names them a supply for a mandatory X) | Guiding Hydra; Ingenious Prodigy; Lattice-Blade Mantis |
| you may X. If you do | life | 34 (29) | 4 / 30 | card draw 13, mana 1, no link 13, removal 3, tokens 4 | cond 34 | cond opt 13, cond 4, no term 4 | cost priced by its supply (COST) | Arrogant Poet; Blood Operative; Bringer of the Black Dawn |
| you may X. If you do | mana | 450 (353) | 92 / 358 | card draw 71, no link 293, removal 27, tokens 60 | cond 450 | cond opt 71, no term 60, cond 25, no cond another decides 1, no cond 1 | cost priced by its supply (COST) | Aerie Worshippers; Agrus Kos, Eternal Soldier; Akoum Firebird |
| you may X. If you do | no payment recorded (gives nothing up, or not parsed) | 350 (298) | 120 / 230 | card draw 32, mana 4, no link 278, removal 16, tokens 20 | cond 350 | cond 26, cond opt 25, no term 20, no cond 1 | condition value (COST: the board cannot price it) | Abomination of Gudul; Academy Rector; Academy Wall |
| you may X. If you do | the card itself | 37 (29) | 22 / 15 | card draw 8, no link 19, removal 8, tokens 2 | cond 37 | cond 9, cond opt 7, no term 2 | no condition: G54's reason (always payable) and ONE-VALUE | Ajani's Last Stand; Angelic Renewal; Blind Zealot |
| you may X. When you do | a plain creature of yours | 26 (17) | 10 / 16 | card draw 2, mana 1, no link 7, removal 15, tokens 1 | no cond + creature 13, cond 11, cond + creature 2 | cond 9, no cond sac 1 5, cond sac 1 2, no term 1, cond opt 1, no cond sac 1 opt 1 | cost: no condition, carried, capped by creature supply (CREATURE-COST, COST) | Bolg of the North; Cabal Therapist; Caesar, Legion's Emperor |
| you may X. When you do | another permanent (a token) | 1 (1) | 1 / 0 | removal 1 | cond 1 | cond 1 | condition value (COST: the board cannot price it) | Shire Shirriff |
| you may X. When you do | another permanent (named) | 36 (29) | 16 / 20 | card draw 4, mana 1, no link 13, removal 18 | cond 36 | cond 19, cond opt 2, no cond 1, cond opt another decides 1 | condition value (COST: the board cannot price it) | Ace, Fearless Rebel; Boilerbilges Ripper; Bullseye, Death Dealer |
| you may X. When you do | anything else (energy) | 14 (10) | 2 / 12 | no link 8, removal 6, tokens 1 | cond 14 | cond 6, no term 1 | condition value (COST: the board cannot price it) | Aurora Shifter; Behemoth of Vault 0; Blaster Hulk |
| you may X. When you do | anything else (other) | 3 (3) | 0 / 3 | no link 2, removal 1 | cond 3 | cond 1 | condition value (COST: the board cannot price it) | Incinerator of the Guilty; Memory Vampire; Sample Collector |
| you may X. When you do | anything else (other_counters) | 2 (1) | 0 / 2 | no link 2 | cond 2 | - | condition value (COST: the board cannot price it) | Overseer of Vault 76 |
| you may X. When you do | anything else (other_permanents_tapped) | 2 (2) | 0 / 2 | no link 2 | cond 2 | - | condition value (COST: the board cannot price it) | Kitt Kanto, Mayhem Diva; Meanders Guide |
| you may X. When you do | cards from a graveyard | 2 (2) | 2 / 0 | card draw 1, no link 1 | cond 2 | cond 1 | cost priced by its supply (COST) | Curious Forager; Euru, Acorn Scrounger |
| you may X. When you do | cards from hand | 17 (17) | 8 / 9 | card draw 1, no link 5, removal 11 | cond 17 | cond 11, no cond 1 | cost priced by its supply (COST) | Anthropede; Armix, Filigree Thrasher; Awaken the Honored Dead |
| you may X. When you do | counters of the card | 7 (6) | 0 / 7 | no link 5, removal 2 | cond 7 | cond 2 | no ruling plainly covers an option of the card's own counters (G54 names them a supply for a mandatory X) | Atraxa's Skitterfang; Biting-Palm Ninja; Forgehammer Centurion |
| you may X. When you do | life | 2 (2) | 2 / 0 | no link 1, removal 1 | cond 2 | cond 1 | cost priced by its supply (COST) | Ambulatory Edifice; Rankle, Pitiless Trickster |
| you may X. When you do | mana | 79 (58) | 19 / 60 | card draw 4, no link 57, removal 17, tokens 1 | cond 79 | cond 20, cond opt 1, no term 1 | cost priced by its supply (COST) | Ancestral Katana; Anointer of Valor; Ant-Man, Colony Commander |
| you may X. When you do | no payment recorded (gives nothing up, or not parsed) | 39 (36) | 25 / 14 | card draw 6, mana 1, no link 17, removal 13, tokens 2 | cond 39 | cond 14, cond opt 6, no term 2 | condition value (COST: the board cannot price it) | Doombot Harbinger; Elektra, Femme Fatale; Fight the _____ Fight |
| you may X. When you do | the card itself | 3 (3) | 2 / 1 | card draw 1, no link 1, removal 1 | cond 3 | cond 2 | no condition: G54's reason (always payable) and ONE-VALUE | Eden, Seat of the Sanctum; Flaxen Intruder // Welcome Home; The Falcon, Airship Restored |

### Item 2: an optional plain creature given up on any unit (deleted: MANA L29, L59)

**What changed.** `terms._priced_wait` (read by `_priced_after` and `_given_itself`) prices a
plain creature given up at the controller's own option (the wait an `action` or `payment` of
the controller's) on ANY unit, where it read only a repeating trigger: no condition, no option
(`terms.optional`), the creature on the link (`terms.creatures_given`, `sacrifices`), capped by
your supply wherever the link repeats. `terms.may_decline` (new) is whether the controller may
decline the instruction as it resolves: a "you may" of theirs, or such a priced option; the
mana links read their `optional` from it, so `mana_impact.chooses` still reads Fire Lord
Ozai's "you may sacrifice another creature. If you do, add an amount of {R} ..." as its
controller's choice (the floor: a use the controller chooses is worth no less than declining
it), as L59 made it; no ruling changes that, so its behaviour is kept. MANA L29 (the creature
on a non-repeating unit's mana link, the condition kept) and L59 (the option read on a priced
creature) turn nothing on any card and are deleted. MANA L45 and DRAW L45 now turn one and
three cards fewer (19, 234 Commander-legal): an option priced as a cost is no option, whatever
the row reads (Ruthless Technomancer; Disciple of Freyalise, Undercity Scavenger, Unscrupulous
Contractor).

**Movers** (`costs-1/movers-item2.txt`; the kit, main's baseline against this commit). Every
one read the one condition value on a link the cost gates and reads none now: main's value over
0.70, on every board (limited, Brawl, Commander):

- removal theirs (8, all up): Ruthless Lawbringer 0.5362 / 0.5611 / 0.5773 to 0.7661 / 0.8015
  / 0.8247; Killmonger, Scourge of Wakanda and Skyfisher Spider 0.5051 / 0.5401 / 0.5656 to
  0.7215 / 0.7716 / 0.8080; Grist, the Hunger Tide 0.5160 / 0.5349 / 0.5567 to 0.7372 / 0.7642
  / 0.7952; Cavalier of Night 0.4675 / 0.5123 / 0.5507 to 0.6678 / 0.7319 / 0.7868; Kardur's
  Vicious Return 0.4015 / 0.4488 / 0.4909 to 0.5736 / 0.6412 / 0.7013; Heart-Piercer
  Manticore 0.3967 / 0.4482 / 0.4779 to 0.5668 / 0.6403 / 0.6828; Bolg of the North 0.3672 /
  0.4251 / 0.4654 to 0.5246 / 0.6073 / 0.6648.
- removal yours (2 up): Grist 0.6564 / 0.5846 / 0.6291 to 0.8057 / 0.8352 / 0.8691 and
  Kardur's Vicious Return 0.5612 / 0.4929 / 0.6037 to 0.6374 / 0.7041 / 0.6981: per ability the
  best of its links, the sacrifice itself (unchanged) or the kill that can take your own
  creature (main's over 0.70), which now leads where it did not. Ruthless Lawbringer's and
  Skyfisher Spider's "yours" differ from main's by under 1e-15 (the order of a product), no
  move.
- card draw (7 up): Unscrupulous Contractor 1.1135 / 1.1651 / 1.1987 to 1.5907 / 1.6644 /
  1.7124; Lord Skitter's Butcher 0.8351 / 0.8738 / 0.8990 to 1.1931 / 1.2483 / 1.2843;
  Heart-Shaped Herb 0.4581 / 0.5205 / 0.5546 to 0.6544 / 0.7436 / 0.7923; Disciple of
  Freyalise 0.3948 / 0.4893 / 0.5496 to 0.5640 / 0.6990 / 0.7851; The Huntsman's Redemption
  0.4692 / 0.4979 / 0.5318 to 0.6703 / 0.7113 / 0.7598; Undercity Scavenger 0.2622 / 0.2804 /
  0.2936 to 0.3746 / 0.4006 / 0.4195; Crypt Lurker 0.1311 / 0.1402 / 0.1468 to 0.1873 / 0.2003
  / 0.2097 ("you may sacrifice a creature or discard a creature card. If you do": the record
  waits on the sacrifice; the discard is another way to pay, a free choice read at its best).
- mana (2 up): Thomil, the Destroyer 1.0560 / 1.3375 / 1.7508 to 1.5086 / 1.9107 / 4.4029 (a
  loyalty ability each turn out, CR 606.3, fed half the creatures that arrive: 3 x 0.56 x 0.5 x
  1.7960 on limited; it read the smaller of 0.70 x that and once); Ruthless Technomancer 0.5520
  / 0.5903 / 0.6182 to 0.7885 / 0.8433 / 0.8831.
- link facts only (no number): Shrapnel Slinger (it destroys an artifact), Braids's Frightful
  Return and Way of the Deathbringer (the sacrificed creature's own leave link carries it; the
  token count reads no term). No card crosses the removal or the wipe row; lanes: 0 changed.

The plan's figure was 18 cards (8 removal theirs, 2 yours, 2 mana, 8 card draw): its eighth
card draw mover, Garruk, the Veil-Cursed's "Sacrifice a creature. If you do", is a mandatory
cost, item 3's.

Tests: `test_links_costs_part_one.py` (every mover on the three boards; Thomil and Cavalier of
Night worked in full in `test_links_count_once_ceiling.py`), the deleted rows' cards in
`test_links_legacy.py::test_a_deleted_rows_card_reads_the_record`.

### Item 3: a mandatory "Do X. If you do, Y" is a cost priced by its supply (added: DRAW L63, DEATH L63, both blocked)

**First, the record errors.** The ruling names two: "An "If they do" that is another
player's choice is not this shape (Divert Disaster, Tainted Specter: record errors to fix
first)." The measurement found every card of each error among the mandatory waits
(`measure-main.json`, the X's tag and the payer of an "unless" on it):

- an "unless" on the instruction before the "if they do" (CR 118.12a: "[Do something]
  unless [a player does something else]." means "[A player may do something else]. If [that
  player doesn't], [do something]."): the wait is now the payer's option
  (`terms._Builder._mandatory_referent`): another player's on Divert Disaster, Assimilate
  Essence, Don't Make a Sound ("Counter target spell unless its controller pays {2}. If they
  do, surveil 2."), Rhystic Lightning and Tibalt, Wicked Tormentor's first +1; the
  controller's own payment on recover's "exile it unless you pay" (Controvert, Grim Harvest,
  Icefall, Krovikan Rot, Resize, Sun's Bounty) and Great Desert Hellion's "sacrifice Great
  Desert Hellion unless you discard a card. If you discard a card this way" (the six recover
  cards' `own_condition` turns True; Great Desert Hellion's was True on main already; no number moves, a payment of mana or of a card being a
  condition the board does not price in an option, left below);
- an instruction phase could not parse (`Unimplemented`): the wait is `unknown`, no
  mandatory instruction (Tainted Specter, Bewitching Leechcraft, Channel, Chiss-Goria,
  Frenzied Geistblaster, Goldberry, Jeweled Bird, Modular Monstrosity, Scavenger Hunt, Soul
  Servitude, Squirrel Dealer, Takklemaggot, Vendilion Clique, Yavimaya Bloomsage); it still
  reads the condition value;
- a player action whose player is another (`terms.PLAYER_ACTIONS`: a discard, a payment of
  life or energy, a mill, whose `target` names the player who acts): no payment of yours
  ("that player discards a card at random. If the player does, they draw a card." —
  Skullknocker Ogre; Curse of Chaos's attacking player's discard, as Gix, Yawgmoth Praetor's
  "its controller may pay 1 life" already read).

No number moves by the fixes (Divert Disaster's and Rhystic Lightning's waits read another
player's decision before them by other reads).

**What changed.** `terms.paid_mandatory`: a mandatory "if you do" (relation `did`, the wait
`mandatory`) whose X is the card itself (always payable: the ruling) or a payment whose
supply the count-once whitelist measures (a plain creature, a land of a basic land type, the
card's own counters it enters with, mana) is no condition (`terms.after_is_condition`); a
plain creature is carried on the link (`terms._priced_wait`, `sacrifices`). What the board
does not price keeps the condition value: a creature or permanent of a named kind (Basalt
Golem, Transmute Artifact), counters of another kind, and every resolving discard (the
whitelist reads a discard effect's `filter`, `MISSING`, as a filter: all 13 mandatory
discards are "unmeasured"; left below). DRAW L63 and DEATH L63 keep the condition where such
a cost is given up by an ability that goes again and is neither the card nor a creature
(`legacy._uncapped_resolving_cost`): no link fact caps those uses by the supply
(`spends` and `counter_uses` are the activation cost's), so with the rows deleted Dawn of a
New Age ("At the beginning of your end step, remove a hope counter from this enchantment. If
you do, draw a card.") would read 0.5519 / 0.5674 / 0.5834 to 2.9562 / 3.3779 / 3.8140 cards
and Clockwork Hydra ("Whenever this creature attacks or blocks, remove a +1/+1 counter from
it. If you do, it deals 1 damage to any target.") 0.1637 / 0.1625 / 0.3546 to 0.2339 /
0.3806 / 0.6973 theirs, 0.2144 / 0.3303 / 0.2915 to 0.3063 / 0.5877 / 0.4797 yours, past
the counters each has (`costs-1/rowless-wip3.txt`). Needed: a resolving payment's supply on
the link (the counters it enters with, as `counter_uses` reads an activation cost's).

**Movers** (`costs-1/movers-item3.txt`; the commit before against this one), limited / Brawl
/ Commander:

- card draw (4 up, main's over 0.70): Mystery Key and Standstill 1.6558 / 1.7023 / 1.7502 to
  2.3654 / 2.4318 / 2.5003 (the ruling's 1.750 to 2.500); Garruk, the Veil-Cursed's "[−1]:
  Sacrifice a creature. If you do, search your library for a creature card" 0.6490 / 0.6450
  / 0.6643 to 0.9272 / 0.9215 / 0.9490; Aang's Iceberg's "Waterbend {3}: Sacrifice this
  enchantment. If you do, scry 2." 0.2679 / 0.2777 / 0.2890 to 0.3827 / 0.3967 / 0.4128.
- removal theirs (3 up): Flame-Kin War Scout 0.3776 / 0.2740 / 0.5564 to 0.5394 / 0.3914 /
  0.7949 and Bloodletter 0.5095 / 0.5421 / 1.2726 to 0.7279 / 0.7744 / 1.8180 (main's over
  0.70); The First Eruption 0.9668 / 0.9318 / 2.5551 to 1.1989 / 1.1428 / 3.2196 (chapter
  III, 0.5416 / 0.4923 / 1.5505, over 0.70, added to chapter I's unchanged 0.4252 / 0.4395 /
  1.0046).
- removal yours (3 up): The First Eruption 1.0946 / 1.1993 / 1.3241 to 1.3973 / 1.4972 /
  1.6928, Bloodletter 1.5018 / 1.6413 / 1.6074 to 1.7866 / 1.9692 / 1.9100, Flame-Kin War
  Scout 1.3297 / 1.3928 / 1.4557 to 1.5616 / 1.6283 / 1.7011: the damage now leads the
  card's own sacrifice within its ability.
- ROW CROSSINGS: Bloodletter (legal in no format: the lookup says "legal in: nowhere") enters the
  wipe row on the limited, Brawl and Commander boards ("it deals 2 damage to each creature
  and each player", now no condition).
- link facts only: Grave Peril and Yuna's Decision (`conditional` False; the number takes
  another link of the card), Victimize and Yuna's Decision (`sacrifices` 1), the recover
  cards' `own_condition`s above. Lanes: 0 changed; the table scan holds.

The plan's Q3 reading (no condition for every mandatory "if you do") moved 52 cards; the
ruling (a cost priced by its supply) moves these seven, keeps the condition on the
unmeasured ones (Kindle the Carnage's discard, Clockwork Hydra and Dawn of a New Age by the
rows) and fixes Tainted Specter's record, so neither Clockwork Hydra nor Tainted Specter
enters the Commander removal row.

### Item 4: the same costs under "when you do" (deleted: DEATH L4x)

**What changed.** `terms._priced_wait` carries a plain creature a mandatory instruction gives
up before a "when you do" too (no condition already, by G47 and
`terms.reflexive_on_mandatory`): Tip the Scales ("Sacrifice a creature. When you do, all
creatures get -X/-X until end of turn, where X is the sacrificed creature's toughness.") and
Minsc & Boo, Timeless Heroes's "[−2]: Sacrifice a creature. When you do, Minsc & Boo deals X
damage to any target": the spell's links carry the creature (`sacrifices` 1), a one-shot not
capped, so no number moves. The loyalty ability's links do NOT carry it yet, though the record
holds it (the review, below): the links of an activated or loyalty ability take their
`sacrifices` from the activation cost alone; the minus counts once a game, so no number moves
by that either. DEATH L4x read an optional action that gives up
something the board does not price as holding whenever the ability resolves; by the ruling on
costs it reads the one condition value, and the row is deleted. Its two cards move down by
0.70 (limited / Brawl / Commander, theirs): Ambergris, Agent of Tyranny ("you may discard
your hand and draw two cards. When you do, target creature an opponent controls gets -X/-X";
a whole hand is no fixed number of spare cards) 0.5528 / 0.4219 / 0.8217 to 0.3869 / 0.2953
/ 0.5752; Gilded Ambusher ("you may sacrifice another nonland permanent. When you do, ..."; a
permanent of a named kind) 0.3342 / 0.2853 / 0.5510 to 0.2339 / 0.1997 / 0.3857. No row
crossing.

**Left (measured, not fixed).** Yannik, Scavenging Sentinel's "exile another creature you
control until Yannik leaves the battlefield. When you do, distribute X +1/+1 counters": the
record types no payment for an exile by `ChangeZone` (no `COST_WHAT` tag), and its "when you
do" is no condition already; a creature exiled until the card leaves is a supply no ruling
prices, so nothing is carried. Cemetery Desecrator's "exile another card from a graveyard"
likewise (another player's graveyard may pay it). "Any number" read as mandatory: Yotia
Declares War ("II — Tap any number of untapped artifacts you control. When you do, this Saga
deals that much damage"), Teferi Akosa of Zhalfir's −3 ("Tap any number of untapped creatures
you control. When you do"), Nihiloor ("tap up to one untapped creature you control. When you
do"), Nyssa of Traken ("sacrifice any number of artifacts. When you sacrifice one or more
artifacts this way") and Jalira's Show (legal nowhere): the record reads each as a mandatory
instruction because phase's wrapper is not optional; the "any number" is in phase's count on
Nyssa's sacrifice (`UpTo`) and in no field at all on Yotia's tap, so no one read of the record
decides it and nothing is fixed. By the rulings, an option of untapped creatures to tap is a
measured supply (Teferi's −3, Nihiloor: no condition either way) and one of artifacts is not:
Yotia Declares War would read 0.6102 / 0.4416 / 0.7366 theirs to 0.4272 / 0.3091 / 0.5156,
0.6850 / 0.5115 / 0.6431 yours to 0.4795 / 0.3581 / 0.4502; Nyssa's draw is conditional
already (0.3039 / 0.4121 / 0.4039 cards).
### Item 5: left, measured, not built

Each row's cards with the row and with it (and the rows it is deleted with) taken out, on the
tree of item 3 (`costs-1/rowless.py`, `rowless-wip3.txt`; item 4 changes none of them):

- **DEATH L16e** (a parked clause's "if you do" of the controller's own instruction): Ib
  Halfheart, Goblin Tactician theirs 0.1617 / 0.1729 / 0.1810 to 0.1132 / 0.1210 / 0.1267
  ("Whenever another Goblin you control becomes blocked, sacrifice it. If you do, it deals 4
  damage to each creature blocking it": a creature of a named kind, which COST reads at the
  condition value, but the one the trigger names and has there to sacrifice: no ruling plainly
  covers it); Lurking Spinecrawler 0.7885 / 0.8433 / 1.9231 to 0.5520 / 0.5903 / 1.3461 (its
  free option, "you may choose a nonland card in your hand. If you do", which ONE-VALUE reads
  as no condition: deleting the row would be wrong); Which of You Burns Brightest? 1.2807 /
  1.1867 / 1.4605 to 0.8965 / 0.8307 / 1.0223 (a payment of mana: an option of a measured
  supply, which no item here prices). Needed: the optional measured costs below, and a ruling
  on a sacrifice of the very creature the trigger names.
- **USES L30** (a land of any land type given up, Knight of the Reliquary's "{T}, Sacrifice a
  Forest or Plains"): mana 0.9331 / 2.1027 / 1.8203 with the row, 0.5180 / 0.6582 / 0.6258
  without (the count-once word for an unmeasured cost). COST reads a sacrifice naming a type
  at the one condition value, a reading no number has (today an unmeasured cost is a count-once
  word): the build b-COST-2, an unmeasured cost read as the condition value in every number
  (the plan's 1,366 cards), a slice of its own.
- **DRAW L2** with L10, L10c and L45 (the optional trigger's count-once word, part four's
  C13): with items 2 to 4 built none of its eight wrong cards is right yet. Without the rows:
  Party Thrasher 0.5625 / 0.6536 / 0.6096 to 1.8420 / 2.2208 / 1.8292, Ardent Dustspeaker
  0.3685 / 0.5419 / 0.5529 to 0.3685 / 0.6594 / 0.6190, Redcap Gutter-Dweller 0.2171 / 0.2944 /
  0.2885 to 0.5572 / 0.8939 / 0.8050, Neera, Wild Mage 0.4230 / 0.5243 / 0.5888 to 0.5192 /
  0.9553 / 0.9604, Elfhame Sanctuary and Oath of Ghouls 0.5916 / 0.6069 / 0.6355 to 2.2177 /
  2.5673 / 2.9805, Oblivious Bookworm 0.8277 / 0.8582 / 0.8730 to 2.6323 / 3.0790 / 2.7022,
  Lim-Dûl's Paladin 0.4342 / 0.5888 / 0.5770 to 1.1144 / 1.7878 / 1.6099. Redcap
  Gutter-Dweller's creature is a cost now, but on its own "if you do" clause: the "You may
  play" in the next sentence is not gated by it, so the give-up still has to be read on the
  later sentences the option gates; the other seven need what part four listed (a skipped draw
  step as a card taken, a discard under an "unless", a draw only with the card's own
  sacrifice, a player target's comparison as a condition).
- **The optional costs of a measured supply other than a creature** (item 1's cells "you may
  X" with mana, 529 records; cards from hand, 150; life, 36; a land, 10; cards from a
  graveyard, 4): COST prices each by its supply; they read the condition value today, as the
  record's own condition. A one-shot needs only the view; a repeating one needs the supply on
  the link (`spends` for a resolving payment), as DRAW L63 / DEATH L63 do.
- **The record's standing of a resolving discard**: `supplies.cost_spend` reads a discard
  effect's `filter` (`MISSING`) as a filter, so every resolving discard is "unmeasured" (all
  13 mandatory ones, Akoum Flameseeker's "Discard a card. If you do, draw a card" among them);
  with it fixed they would be priced by spare cards (item 3's view), the repeating ones behind
  L63.
- **An optional give-up of the card itself** (37 + 3 records: "you may sacrifice this. If you
  do"): G54's reason ("always payable") and ONE-VALUE both read no condition; the record reads
  the controller's own condition; not built here.

### What the slice leaves for the record

The table counts, from the code: DRAW 20 rows (13 blocked), MANA 12 (10 blocked), DEATH 23
(19 blocked), USES 2 (1 blocked).

### The proof on the last commit

The full dump of the slice's last code commit (9101051c, the simplify pass: one per-tree map
of the waits on each instruction, `TreeTerms.asked_by`, no fact moving) against main's
baseline (`costs-1/9101051c/`, `verdict-final.txt`, `movers-final.txt`): numbers moved on
removal theirs 13 cards (11 up, 2 down), yours 7 (two of them float noise under 1e-15), card
draw 11, mana 2, every one named above; Bloodletter enters the wipe row on every board; lanes
0 changed; 0 loose links; the table scan holds (57 rows, none not ok). Need pages: 279 of 505
Commander pages and 168 of 344 Historic Brawl pages change in order or value past their top
25; in the top 10 none on either board, in the top 25 one Historic Brawl page ("kills the
commander's toughness change makes": The First Eruption moves within it;
`costs-1/topn-commander.txt`, `topn-brawl.txt`). CI's checks pass the way CI sees the machine
(`costs-1/ci-9101051c.txt`); the standing checks pass (`costs-1/standing-checks-9101051c.txt`).

### What the review left

`~/mtg/tuner-work/cause-graph/drafts/review-costs-part1.md`: merge after text fixes; no number
is wrong. Numbers move on 28 cards, exactly the ones named above (item 2: 19 entries on 17
cards; item 3: 7; item 4: 2), each by 1/0.70 or 0.70 but Grist, the Hunger Tide's and Kardur's
Vicious Return's own side, Thomil, the Destroyer on Commander and The First Eruption's chapter
III, each explained by its text. The reviewer's hand values from the boards' inputs equal the
code's: Thomil, the Destroyer 3 mana x 0.5 x arrivals x the planeswalker's turns out = 1.5086
on limited, 1.9107 on Brawl, 3 x 0.5 x 1.1 x 2.6684 = 4.4029 on Commander (the supply caps it:
0.55 uses a turn against the one a turn a loyalty ability allows); Mystery Key 3 x 0.95 x
0.8773 = 2.5003 on Commander. Two "yours" cells move by one unit in the last place (Ruthless
Lawbringer and Skyfisher Spider on limited, +2.2e-16): with the condition gone, the destruction
aimed at your own creature exactly ties the sacrifice, and the two products are computed in
different orders; no other path.

- **The creature given up as an ability resolves is not on an activated or loyalty
  ability's removal and card-draw links.** The record holds it (`terms.creatures_given` is 1
  at both instructions of Minsc & Boo, Timeless Heroes's -2), but `deaths`'s unit loop
  writes the activation cost's count over it for an activated unit, and card draw's
  `unit_use_facts` reads the activation cost's for every activated unit, loyalty included:
  Grist, the Hunger Tide's -2, Garruk Relentless's, Heart-Shaped Herb's and Minsc & Boo's
  links read `sacrifices` 0 (Thomil, the Destroyer's mana link, spells and triggers carry
  it). Every such ability of today's bulk is used once a game, so no number moves; but row
  L63's predicate leaves plain creatures out because it takes `sacrifices` to cap them, so a
  repeating "{T}: Sacrifice a creature. If you do, ..." would read no condition and no cap.
  The fix adds the resolving count to the cost's on those links: the next costs slice.
- **Plainly covered by the rulings and not built here** (for that slice too): an optional
  give-up of the card itself, and a one-shot optional cost paid in a measured supply other
  than a creature.
