# Backlog: open follow-ups and settled verdicts

Things found but not done, and things already judged, gathered from architecture
reviews, phase bumps and studies. Check here before proposing a refactor or re-running
a review. Delete an entry when it ships; the commit or ADR records it from then on.

## Open

- **The heaviest open rows whose number is wrong: what the slice `open-top-numbers` left** (2026-12-28; ADR-0070's amendment
  "the heaviest open rows whose number is wrong"; each row with its reason in `impact/open-top-numbers/left.tsv`). First, by play:
  toughness past what any creature's power reaches adds as much as the first points (Captain America's Shield); a sorcery's +1/+0 and
  flying read off instants cast on defence (Honorbound Page); two units of one key that both happen, where the better alone counts
  (`impact._uses`: Roxanne, Sizzling Soloist, Astrologian's Planisphere, Reptil); a body exiled as a price has no link (Nyx Weaver);
  a card's own counted line that sets off its other line (Dour Port-Mage); X read as one where its own count is held (Warden of the
  Grove, Unlicensed Hearse); the other arm of an "unless" (Combustion Man's damage). For the parser: "put this card from your
  graveyard on top of your library" holds no graveyard (Gate Colossus: phase's `trigger_zones` say the battlefield).
- **The numbers sixty cards were missing: what the slice `missing-numbers-1` left** (2026-12-28; ADR-0070's amendment "the numbers
  sixty cards were missing"; a reason for each row in `impact/missing-numbers-1/faults.tsv`). Thirty-six lines, .30% of limited's play:
  - Shapes more than one card has: a keyword counter on a creature a spell returns (Call a Surprise Witness; 4 cards), a card searched
    for and cast from exile (Hoarding Broodlord; 4), "silent: mana made" beside another effect (Mana Sculpt; 6), a back whose exile may
    be cast (Rona; 6), a lock of a group of theirs (Storm, Windrider; 3), a hexproof counter (Leatherhead; 2), a pump of a kind by a
    spell (Vampiric Fury; 2).
  - Counts nobody has: the share of Lessons among the spells cast, the permanents sacrificed in a turn, the life gained in a turn by its
    size (Gumdrop Poisoner reads far too high without its open row), the permanents that share a type (Fatal Grudge's edict .12, about
    .35 by hand), your lands that are creatures.
  - Prairie Dog's turn is an event, no points: no family doubles another line's counters.
  - Ral and the Implicit Maze's token has its trigger in the reminder words alone: the parser's.
- **A card's own counts: what the slice `own-key` left** (2026-12-24; ADR-0070's amendment "a card's own counts"; tables in
  `~/mtg/tuner-work/cause-graph/impact/own-key/`). (a) The key finds no unit for lines phase builds without words: ward, crew, saddle, station, prowess, a
  keyword in a printed list, "to solve"; and none for the text of a "when you do", which the log keeps as a line of its own.
  (b) "If it's a creature" (Phyrexian Totem) and "if it is monstrous" (Polis Crusher) are typed nowhere on their lines, so the
  condition stays asked though the count holds it. Three marks were left as they are: Bebop & Rocksteady's "attack or block" is
  `printed only`, since phase leaves the plural "block" an `Unknown` event (it is its own block, so `own`: for our parser);
  "if you've completed a dungeon" (Eccentric Apprentice) is `own`; what the card's own token pays
  of a price is in the share since the slice `ceilings`.
  (c) shipped with the slice `own-casts`. (d) The split of a two-event
  paragraph beyond its casts is in equal parts, stated. (e) Two marks lean to the careful side: "untap each
  other artifact creature you control" (Lita, Mechanical Engineer) is read as a target of a kind, so a ceiling; counters put on the
  card itself (Basking Broodscale, Evolution Witness) are `printed only`, though its own adapt puts some of them. (f) 82 units of 41 cards read
  on their WAYS to be cast (Rooftop Nuisance, Vineshaper Prodigy, Ghitu Amplifier) answer no count there, since a settled
  trigger has lost its words and with them its key: they keep their kind's reading. Phyrexian Ironworks and Bespoke
  Battlewagon stay ceilings though their own lines bring the energy again each turn: LOW.
- **A counted card's own casts: what the slice `own-casts` left** (2026-12-25; ADR-0070's amendment "a counted card is cast as its
  own copies were"; tables in `~/mtg/tuner-work/cause-graph/impact/own-casts/`). (a) The file counts a whole copy, so the halves of
  an adventurer or an Omen, a Room's doors and a face-down cast share the count by a stated rule (4.2% of limited's nonland play):
  a count by face would replace it (`own_casts.halves`, `faces._own_doors`, `face_down.castings`). (b) A spell with a land on its
  other side (30 cards, .28% of play): the file holds the spell's casts and not the land's plays, so the land's side is read as
  before; the copies played as a land by own turn are in the log. (c) SETTLED 2026-12-26: warp's second cast,
  from exile, is counted ("a second cast comes as often as it was counted"). (d) A card with two kickers (Wastescape Battlemage, Archangel of Wrath) keeps the share by lands: each
  line's count is one kicker's. (e) A removal spell's own casts hold "a target is there" (CR 601.2c), yet the removal number still
  takes the chance of one off (Broken Wings, Kill Shot): with the rest of removal's counts. (f) The ambush rows are over the casts
  of the cards each was counted on (`flash_ambush.json`, `own_casts`): a rerun of the flash measurement must write them again
  (`impact/mend-own-casts/ambush_own_casts.py`). (g) A count of permanents and an X are read at the mana value
  (`Arrival.read_turn`), not at the card's own mean turn. (h) The turn a planeswalker or a face that waits first acts, in games
  that reach it, is its kind's. (i) Not yet following the count: `land_uses`, `five_colours`, a creature's own counter
  ability (Diversion Unit), and a land that gains 1 life, which the log has gaining 1.00 each time it is played and we read
  at .95 (5% low on 25 lands).
- **Own casts laid over the raises, the looks and the saves: what the joining left** (2026-12-25; the hands in
  `impact/join-next-56/my-figures.md`). (a) A targeted spell's boost is still taken at the chance that a creature of yours is
  there, though a logged cast had its target (CR 601.2c): Dig Site Inventory 2.12 points, about 2.29 without. (b) The row of the
  hexproof-only instants in `protection_saves.json` counts 29,010 copies of Sejiri Shelter // Sejiri Glacier and none of their
  casts: right a cast, 2.2 times too low a copy, so LOW wherever no own casts are read (Brawl, Commander). (c) Duty Beyond Death
  saves at its row's moments, two thirds of its casts are on its own attack: .045 kept, .027 by its own. (d) Temporal
  Firestorm is kicked by the mana of its turns .125 times a copy, .28 by the mana its casts spent.

- **A card's own counts: what the slice `own-uses-boosts` left** (2026-12-26; ADR-0070's amendment "a counted line's boosts, and
  the stay of what is no body"; tables in `~/mtg/tuner-work/cause-graph/impact/own-uses-boosts/`). (a) Stays not read: a card
  that turns over (its count ends as it turns, .13 of a card's play a deck) and a Saga (.14), and Vehicles, Spacecraft and battles, which the
  file does not hold (.38). (b) An offer whose answer nobody counted keeps our reading of its price under the count of its
  trigger: Civil Servant, Descendant of Storms, Bushy Bodyguard; energy's own count for Conduit Goblin, Smelted Chargebug, Hexgold
  Slith. (c) A pump that takes as much toughness as it gives power reads 0, "its size the two together", and the mana paid for it is not said
  (Ingenious Skaab .53 uses, Ravenous Bloodseeker .96, Flowstone Kavu 1.0). (d) Fire Nation Palace's firebending
  for a turn is unsized, counted or not (.55 uses). (e) Phalanx Tactics .285 creatures killed for a logged .195. (f) A
  Killer Among Us keeps .7 for "if that token is the chosen type", which its player knows before they pay. (g) A keyword
  counter's trigger that "triggers only once" is read as the first of many: Acrobatic Cheerleader .33 for .45, that card alone. (h) A line of a
  card that gives itself up is asked at the end of a turn, when that copy is gone: LOW. (i) A stay is short or long where a card was played in sets
  whose games go on longer than most: Citizen's Arrest 3.3 turns for 3.6, Suspension Field 3.1 for 3.7, Prayer of Binding 2.8 for 3.2, HIGH for the thin Molting
  Snakeskin (4.2 for 2.7). (j) Not done: `protection_impact`'s price and `_quick_row` read no count.
- **An Equipment is worn longer than its equip is paid for** (from the review of `own-uses-boosts`; the mend is `own-scale`'s):
  HIGH, the boost as worn on every turn out against what paying for it as often as counted would give: Goblin Plate Mail 2.67
  (about 2.2), Mandibular Kite 11.83 (10.7), Bard's Bow 6.47 (5.1), Warrior's Sword 4.24 (3.6), Samurai's Katana 5.42 (4.5),
  Paladin's Arms 3.23 (2.8) (`impact/review-own-uses-boosts/worn.py`). The sheet says HIGH (`errs.WORN`). Also open from that
  review: Acrobatic Cheerleader's counters (g), and Trusty Boomerang (.0001 of play), which reads .67 taps where it
  came back 1.0 times a copy, each a tap.

- **What a number leaves out: what the slice `known-top-b` left** (2026-12-26; ADR-0070's amendment "what a number leaves
  out"; every card in `~/mtg/tuner-work/cause-graph/impact/known-top-b/faults.tsv`). (a) Springheart Nantuko's copy of the
  creature it is on: nobody counts how often it is bestowed and the {1}{G} paid; every token reads as the 1/1, LOW. (b) Reef
  Worm's 6/6 and 9/9 behind its 3/3: nothing counts how soon a token dies, LOW by about as much as it reads. (c) Toby's token
  can't attack or block alone (`CombatAlone`, on that one card): a drawback unsizes a body whole, so it stays a plain 4/4, HIGH
  by a point at most. (d) Vren's Rats get +1/+1 for each other Rat: unread, LOW. (e) An offer of "a card or a permanent" (Zoyowa
  Lava-Tongue) or "a card or a creature" (Polygraph Orb) stands at the condition value: the counted shares are of a card or a
  NONLAND permanent. (f) A tapped
  creature of its own cost (outlast) is no price, by the owner's decision on bodies; the word says so. (g) The box's
  `readback.py` prints neither `value_readout.prices` nor a card's own share of a condition: its "used" and "x0.7" are the
  pooled board's, and several rows of the list were only that. (h) Advice from the Fae's "Otherwise, put one of them into your
  hand" carries no branch, so both arms are added: HIGH; in no limited pool.
- **A card's own counts: what the slice `own-uses-removal` left** (2026-12-25; ADR-0070's amendment "a counted kill had its
  target"; tables in `~/mtg/tuner-work/cause-graph/impact/own-uses-removal/`). (a) HIGH: whom an "any target" line was aimed at,
  and whose creature a line of either side, nobody counted: Everything Pizza's .44 holds the players it was pointed at in its
  chance of an empty board alone. (d) A loss the controller may decline ("sacrifice it unless you return a land") is held at
  most at its count, since the refusals are not told apart from the uses. (e) "Up to one
  target" keeps the chance that one was there on the uses counted, and what was named is not known: LOW. (f) A delayed trigger on
  an event of its own whose line is no arrival (Mistway Spy as it is turned up, Summon: Leviathan's second and third chapter)
  shares one count with the line that sets it up, and nobody told the two apart.
- **A card's own counts: what the slice `own-door` left** (2026-12-25; ADR-0070's amendment "a counted line is used as often as it
  was"; tables in `~/mtg/tuner-work/cause-graph/impact/own-door/`). Boosts do not read the counts yet: they add their link to
  `own_counts.READ_BY` and read `on` and `level`. Until then a price and what it buys can stand on two counts where they are two
  families' (the pump of Furyblade Vampire beside its discard).
  (a) The families that read no counts still take the better of a use that repeats and one that ends the card, though both
  were counted. (b) A misread of what ONE use does, and a condition nobody counts, weigh more now that the uses are right. The
  conditions read at .7 on counted uses, all HIGH:
  Sparring Dummy (a Lesson milled), Haliya, Guided by Light (3 life in a turn), Viv Vision, Teen Synthezoid (power 4 of a
  2/2), Kellan, Daring Traveler (a creature of mana value 3 or less on top), Y'shtola Rhul (the first of two end steps),
  Fevered Visions, Beorn, Unholy Annex (a Demon), and Inferno of the Star Mounts, whose "when its power becomes 20" takes
  fourteen activations in one turn and is read as .7 of every one (G791 (4): no general .7 for a threshold the card's own
  uses must reach within one turn, until a shape counts them). Sab-Sunen, Luxa Embodied's odd number is not read. (c) A condition asked as the ability resolves is taken off a use that was paid for, though nobody pays where it
  fails (Evolved Sleeper's last step; the copy of a spell "when you next cast" one, Cursed Recording): LOW. A meld's other
  half is not. (d) Offers whose taken share nobody counted read as always taken, or at the condition's value where an "if
  you do" follows (Frenzied Goblin). (e) A step's own price is paid by the first firings, which the count cannot tell from
  the rest, so such a line keeps its kind's uses (Electrozoa). (f) A line both ways to cast a card hold is read at the plain
  way's worth alone.
- **A card's own counts: what the slice `own-uses-bodies` left** (2026-12-25; ADR-0070's amendment "a counted maker makes as
  often as it did"; tables in `~/mtg/tuner-work/cause-graph/impact/own-uses-bodies/`). (a) An ability made cheaper is used
  more, and both the further uses and the mana of the cut are counted: HIGH where the cut is deep (Jodah's Codex 1.9 mana that
  had a use, Nemesis of Mortals). What the printed price would have had is counted nowhere. (b) Mana that costs the card does
  not lose the copies still out unused at the end (Courier's Briefcase .24 of them): HIGH; and a ceiling on another tap
  (Potioner's Trove) takes no turn off the mana beside it. (c) A line that turns its card over at its third use (Treasure Map)
  comes once a cast, HIGH: 2.10 uses are at most .70 of them. (d) A counted search of the library that comes free ("when ~
  enters") keeps the deck's own chance to find the card: the log does not say whether it did (Godo, Bandit Warlord). (e) A creature put from the hand
  with "lesser power" or a bound on its cost (Shadowfax, Lord of Horses) asks only for a creature card in hand: HIGH. (f) A
  card that comes back after it was discarded or milled had no first body to give up, and gives one up: LOW. (g) The paying of
  a copy that has paid is shared out by the copies out on that turn, no closer. (h) Counts that look wrong in the file: Ayara,
  Widow of the Realm is turned .0005 times and her back hits .33 times; Mouser Foundry makes 1.92 tokens for .87 casts. (i) A
  back face's boosts now stand as long as the counted turning says (Bloodline Keeper .4 to 9.8 points), which nobody checked
  against the back's own use. (j) The X of a land that wakes for X (Lair of the Hydra) is the kind's lands on that turn, no
  card's. (l) A mana line, an arrival or a cost cut whose link stands for several abilities of a card (`<card>|host`, `|tap`,
  `|ends`) names none of them, so it reads no count: Mines of Moria's token (.33 counted), Fountainport's Treasure (.17), The
  Gold Saucer's token (.96), all three LOW and said on their sheets (`own_counts.unread`), the mana of planeswalkers' loyalty
  abilities. The link's `instruction` names the unit, so `gates.unit_of` could answer them. (m) Shipped
  with `judged-top-often` (`gates.held_by_its_count`). (n) "Choose one that hasn't been chosen" reads each mode once a copy cast, together more
  than the line was used (Zuko, Conflicted: 1.89 steps logged): HIGH. (o) Printed firebending has no entry of its own
  in the file, though the same attacks are counted on another line of the card: Azula, On the Hunt is read at 1.58 mana made,
  and .59 attacks bring 1.19: HIGH. (p) How many lands "all land cards from your graveyard" (Aftermath Analyst) and "up to X
  basic land cards, where X is your speed" (Point the Way) put is read by nobody: both lines stay unread.
- **A card's own counts: what the slice `mend-own-data` left** (2026-12-25; tables in
  `~/mtg/tuner-work/cause-graph/impact/mend-own-data/`). (a) Kinds of trigger nobody laid beside their events, which the older
  sets surely list short too: a draw, becoming tapped or the target, a sacrifice, life gained, leaving, a block, counters put, a
  discard (228 lines, about 2% of nonland play). They stand as the log lists them. (b) 237 lines are `at least`: other creatures'
  arrivals and deaths in the older sets above all, where no plain line of the set tells the share. (c) A line whose own card has a
  second trigger for the same event (Girder Goons: blitz's card beside its Rogue) is listed worse than its set: where it is raised
  and not counted by its event it stays low.
- **Prices: what `prices-1` and its mend left** (2026-12-25; ADR-0070's amendments "every price is charged by somebody" and "a
  price is paid where its payer is"; the list and its tool `~/mtg/tuner-work/cause-graph/impact/mend-prices-1/`, `price_meter.py`).
  NOT PRICED, two whole kinds: the equip mana where another family reads the worth (35 Equipment: Sunfire Torch, Reaper's
  Talisman) and station's tap (CR 702.184a) on the five Planets (Kavaron, Memorial World). 115 rows nobody charges, those two
  among them; the rest by kind: (a) an Equipment that gives ITSELF up by the ability it hands its creature (Sunfire Torch, Spare
  Dagger, Deconstruction Hammer, Citizen's Crowbar, Trickster's Talisman): its boost's stay does not end there, HIGH. (b) "An
  artifact or a card" (Reckless Detective, K'un-Lun Warrior, Vision of Love, Chandra, Spark Hunter, Highway Robbery, Bullseye,
  Death Dealer): the card arm is charged, how often the permanent is given instead is counted nowhere. (c) Forage, a Food or
  three cards of the graveyard (Treetop Sentries, Curious Forager, Bushy Bodyguard), and a Food or mana (Nimble Hobbit): the Food
  arm has no count. (d) A card or mana, "discard a card or pay {2}" (Titania, Rugged Rumbler, Anthropede), and "sacrifice a
  permanent unless you discard a card" (Bebop & Rocksteady): nobody counts which is paid. (e) A creature exiled as a cost and
  handed back later (Fear of Abduction). (f) A land given up where the mana number declines its half of a use the card-draw number
  counts (Redrock Sentinel): one use, two answers; a land or a Lander (Larval Scoutlander). (g) A kind no split knows: "sacrifice
  a Room", "an Aura attached to this creature" (Intruding Soulrager, Faunsbane Troll; the Troll's is a token of its own), "two
  enchantments" (Dutiful Griffin), "another creature or artifact" on a back face (Seraph of New Phyrexia), a stun counter or a
  tap of the card's own gear as a cost (Jessica Jones, Private Eye, Fishing Pole). (h) A whole hand discarded or exiled
  (Herigast): nobody counts how many cards it holds then. (i) Something handed to an opponent, an
  exchange, "for each card in your hand" (Hand of Vecna, whose other equip asks {2}).
  FAULTS OF SIZE: the taps of a spell's cost (teamwork, CR 702.194a; convoke's kin) have a word alone, for nobody counted which
  of them would have fought; a creature nobody saddles as often as the line is read (the uses by kind, another slice); a sorcery
  speed tap reads LOW for a creature that would have attacked; artifacts that may pay beside creatures are not counted among the
  payers. Life for mana spent only on a kind no count holds is paid in full, HIGH (Corrupted Crossroads, devoid). Meathook
  Massacre II: the list holds its life payment, its sheet has no life. An alternative cost of several permanents (Delraich) is
  still filed as aimed at your own. A ritual cast as a prepared copy (Yavimaya Bloomsage's Channel) keeps its loss, though nobody
  would cast it at one. OPEN, for what they buy has no number: life not charged (Koh, the Face Stealer, Ripples of Undeath,
  Scientist Supreme of A.I.M.); a permanent charged beside no gain (Daretti, Rocketeer Engineer, Endless Sands, Arcbound Ravager,
  Dauntless Dismantler, Vodalian Hexcatcher, Dreadmobile, Bound by Moonsilver); a permission's own price for each cast it allows
  (Maestros Ascendancy's creature, a life at Festival of Embers and Valgavoth, Terror Eater), where the casts are counted by a
  family that does not know what they cost.

- **A card that lets you take more than one mode: what the slice left** (2026-12-25; ADR-0070's amendment "a card that lets you
  take more than one mode"; each card with its reason in `~/mtg/tuner-work/cause-graph/impact/both-happen-2/left.tsv`). (a) Each
  family stands at its own best modes, so a card whose modes do different things shows them side by side (a Season's cards beside
  its tokens): one worth over all of them needs a common unit, as for every choice (decisions 125 to 128). (b) "If you control a
  commander as you cast this spell, you may choose both" has no counted chance (`gates` holds none for phase's `ControlsCommander`):
  the twenty Wills read one mode, LOW on Commander. (c) A number of modes that is itself counted ("choose up to X", "choose one for
  each ...": Bumi, King of Three Trials; Riku of Many Paths) reads one mode, LOW. (d) A mode bought several times whose amount is
  counted, or that gives a keyword, reads once (Season of Loss's cards). (e) "Choose two" of four with a sweep reads as if
  the sweep were always one of the two (Austere Command, Gix's Command, Incendiary Command, Ashling's Command): HIGH by up to a
  third; how often a cast takes the sweep nobody counted.
- **What one ability does at once: what the slice left** (2026-12-24; ADR-0070's amendment "what one ability does at once is
  added"; each card with its reason in `~/mtg/tuner-work/cause-graph/impact/both-happen/left.tsv`). (b) "All others with the same name" beside its target needs a count of how often there is another (Bile
  Blight, Declaration in Stone). (c) A second target an opponent chooses needs a reading of who aims (phase's `target_chooser`:
  Diaochan, Volcanic Offering). (d) A card's own exile has no count, so "dies or is put into exile" of itself reads its death alone
  for removal (Syr Vondam). (e) An "instead" in a boost or a mill is the better arm, its condition unweighed there (Wakandan Royal
  Guard; a mill's rest is weighed since `judged-top-often`). (f) A doubling over each creature you control takes a stated share for the counters the second one
  holds (`Board.with_counter`), LOW on a card that hands them out itself (Bristly Bill). (g) A trick's second target counts where a
  second creature attacks; a second one that blocks is left out, LOW. (h) Phase drops "of an opponent's choice" from Cuombajj
  Witches' second target, so it reads as your own aim and is added, HIGH: a rule of our parser would write its `target_chooser`.
  (i) A second artifact or enchantment beside the first (Relic Crush, Return to Dust) needs a count of how often there is one.
- **Bodies by size: what the slice `body-curve` left** (2026-12-24; ADR-0070's amendment "a body is worth its size, point by
  point"; notes and every reader in `~/mtg/tuner-work/cause-graph/impact/body-curve/notes.md`). The boosts
  read the file's `step` since `body-step` (2026-12-25); one body is still held by kind, a 0/0 token that lives by its counters
  (`body_presence.rents_by_kind`): its counters are a boost beside it, and on the curve the two would be read together.
  (a) What mixes kinds has no size to read: `boost_inputs.json`'s board mix counts every size of 8 and more as one and gives reach no
  size, and the graveyard's and the haste tables count by kind. With their sizes counted, the average creature saved, tapped,
  returned or locked could read the curve; until then a lock on a creature it leaves at a printed size takes a kind's stock less a
  curve's (a 3/3 left: .45 points, HIGH or LOW by the kind's own spread). (b) "Another size on your own turn" (Circle of the Moon
  Druid, Snowmelt Stag) that trades power for toughness reads 0: over a round a point of toughness is worth the more, as it blocks,
  and nobody measured what either is worth in an attack. (c) The pump a waking hands its creature (Great Hall of the Biblioplex: +1/+0
  at each instant or sorcery) is left out, LOW: the granted trigger's event has no reader. (d) A flier
  of yours past size 6 and "can't be blocked" on a big body lean on flying's line, which errs LOW there if the other route is right.
  (e) The crew's price is the rent of a plain creature of that power without a card's text (a token's rent), tapped on every own
  turn the Vehicle is crewed: LOW where no set of yours adds up to N (with crew 1 you often tap a 2/2 or a 3/3), HIGH where the
  creature came that turn or would have stayed home (CR 702.122a, 302.6); nobody has counted it. By the verifier's estimate the two
  cancel for crew 2 and 3, and the Vehicle reads HIGH by about .7 with crew 1 and by .7 to 1.2 with crew 4 and more. So an N/N with crew N (Esika's Chariot, Shorikai, Fell Flagship,
  Shadowed Caravel) reads what a CARD's rent holds over a token's at that size, on limited 1.6 to 2.3: not 0, and not a measure of
  crewing. A Spacecraft's creature is tapped only until the ship is charged (CR 702.184a), and the price there is the same rent:
  Uthros Research Craft reads .48, Squadron Carrier .53, Lumen-Class Frigate and Candela almost 0 on limited. A creature that becomes
  one for a while and taps others to do it (`waking.py`) takes the same price; no limited card moved by it.
  (f) `slice-kit repin` pins an xfail row's failing assertion as if it had moved (27 rows here, most to 0): leave those out. The rows of
  `waits_for_a_rule.tsv` whose hand figure is a body's still stand on the bands (Monstrous War-Leech's alone was moved): whoever builds
  their rule reads the curve for them.

- **Searches, looks and returns: what `read-tenth-A` left** (2026-12-22; ADR-0070's amendment "searches, looks and returns that need their card").
  Saheeli Rai's three and Samut's two are rightly read (the cards print them); row Q4.1's sure find reads them HIGH: a limited
  library holds about 1.4 of Saheeli's three. Typecycling for a kind that is no land (Hobbit Hole's Halflingcycling; Homing
  Sliver) still reads a sure find (HIGH, .06). A return an ACTIVATED ability makes waits for its card (Buried Ruin .788 to .069,
  Haven of the Spirit Dragon): RK.1 reads no waiting, LOW by most of it: count these first. 'If you can't' beside a return (Roots
  of Wisdom 1.16 cards, never more than one; Temporal Conqueror) reads .7, not the chance it was not found (older than this
  slice). 'Library and/or graveyard' (Delivery Moogle) reads the library alone (LOW).
  Not planned: the pile you do not take (Atris, Sauron's Ransom, three cards of `SeparateIntoPiles`); a creature card narrowed
  by mana value or subtype still reads `returns_at_the_cast`'s share for every creature card (HIGH); a search for a card by name; a put from the library
  (row Q4.1) keeps find share 1 for a narrow kind.

- **What slice `mend-reads-2` left of the condition reader** (2026-12-24; ADR-0070's amendment "one chance a question"; notes and
  `left.tsv` in `~/mtg/tuner-work/cause-graph/impact/mend-reads-2/`). (0) THE LARGEST: an ability's "activate only if" (24 limited cards,
  .32 of the 2.4 play weight that still moves with the one value) is asked of no reader, while the counts of a legendary creature, power 4,
  two attackers, an instant or sorcery cast, delirium and threshold stand (Rivendell, Minas Tirith, Bonders' Enclave, Barbarian Ring).
  (a) Cards in hand ("no cards in hand", "one or fewer", an opponent's too) are asked by 13 limited cards (.02) and read at the one value
  while `how_many` holds the count (Bandit's Talent's life .84, about .30 by hand). "If you've cast another spell this turn" (Focus the
  Mind, Gigastorm Titan, Rally the Monastery) is NOT to be switched to `as_cast`'s share (.91: it takes spells cast after it too). (b) A cut its player waits for reads the turn's share, LOW; the shares of such cards' own casts are counted once
  (`paid_cuts.txt`, not re-derived). (c) The city's blessing reads .70 (about .55 for Andúril, Narsil Reforged). (d) A doubling beside the
  put it doubles adds nothing to a card (row R1.2: Turtle Van, Sage of the Fang, Growth Curve: LOW). (e) A tapped target its caster picks
  (Brackish Blunder) reads the share of creatures tapped: LOW. (f) "An opponent lost life this turn" as a card enters is the end of the
  turn's share: HIGH before combat. (g) `_attackers_of` rounds to whole attackers; a "whenever you sacrifice" line on a card that gives itself up goes off (CR 603.10a) and is not read.
- **What slice `counts3-b` left** (2026-12-24; ADR-0070's amendment "gifts, their choice, and a discard you may make"). (a) A
  removal bought with a discard as it resolves (Tether Technician, Armix) is still held to the cards you can spare; the counted
  hand (`rare_conditions.a_card_to_discard`) is there to be read. (b) Osseous Sticktwister's damage "to each opponent who didn't"
  is typed for every opponent: our parser's. (c) Kitnap's stun counters, unless its gift was promised, are read by nothing.
- **The misread shapes slice `read-faults-3` left** (2026-12-23; ADR-0070's amendment "a fight's own creature, a put
  creature gone again, dread's other card, and everyone's draw"). (a) How often your own creature dies in a fight is counted for a spell's
  (2026-12-24, `data/own_fighter.json`) and uncounted for an arriving creature's own fight, one an ability starts, one a Siege starts, and
  an instant whose toughness waits on anything but your main phase (Ancient Animus). (b) What an opponent gives up instead of the life is
  counted for "a nonland permanent or a card" alone; a creature or a card (Polygraph Orb) and one thing alone (Painful Quandary) read the
  stated .7. (c) Emperor of
  Bones' third ability reads nothing now that its false loss is gone (its arrival was unsized all along). (d) Fell Shepherd's return from your graveyard reads as a bounce of theirs (.28). (e) Two
  targets of different players (Run Away Together) read as two aims of one. (f) The type a quality added to a bearer,
  and exiling over killing, are answered and worth nothing apart. (g) The piles of Atris and Sauron's Ransom name no
  destination in phase's tree (`Dig` with nothing said of the rest). (h) A draw handed to a permanent says `whose` each.
- **The read-through's tenth, bundle B: what slice `read-tenth-B` left** (2026-12-22; ADR-0070's amendment "that many, the event again, and one
  target's two halves"; populations by `~/mtg/tuner-work/cause-graph/impact/read-tenth-B/q1.py` over `links-base.jsonl`). (a) THE CARDS AN OPPONENT
  DRAWS have no figure and no word: `whose` "each" (79 links, 76 cards, .22% of limited's play, .44% of Brawl's), "you and target opponent each draw"
  (`also`, 13 cards), an opponent's alone (`theirs`, 24 cards that are no gift). Owner's ruling 11 asks for the part "theirs: cards gained", never netted.
  `each` holds four readings to part first: every player at once (Scrawling Crawler), "that player" on their own event (Horn of Greed, Howling Mine:
  `turns` each), the watched creature's controller where only an opponent of yours is hit (Edric, Gix: none of theirs with two players), and (b).
  (b) A GRANTED draw is `each` where the grant's `affected` points back at a target you control (`draws.holder_whose`'s last line: Herd Heirloom, Trash
  the Town, Hangar Scrounger, Doomskar Warrior ...): no figure moves today; it must be right before (a). (c) Scrawling Crawler's own draws for the
  opponent do not feed its second line (LOW up to 2x; 1 card): needs (a). (d) Expedited Inheritance's "its controller" reads yours: one card, .000.
  (e) Borborygmos and Fblthp: "then you may discard any number of land cards" is netted as if forced (`draws._takes`, an optional discard of an open
  number AFTER the gain): LOW by .69 cards; 1 card, .003 / .003.
  (f) Daretti, Scrap Savant and Jaya Ballard: "that many" of a counted discard on a loyalty ability is held to ONE use by `draws.py`'s word "an
  amount counted off the board", though the count is known: .327 / .275 (.928 / .637 on each turn out) and .476 / .365 (1.280 / .815), LOW 2 to 3x.
  (g) Plagiarize: phase drops "target player", so an opponent's replaced draw is marked yours: the figure is 0, where it was a card; unplayed.
  (h) April, Reporter of the Weird: "that many" is the DAMAGE, but `per_discarded` says the discard: 1 card where it is 2; unmoved by the slice, LOW.
  (a) to (c) are one piece: its population and design are in section 6 of
  `~/mtg/tuner-work/cause-graph/drafts/work-order-read-tenth-B.md`.
- **Free casts: what stays a word** (2026-12-24; ADR-0070's amendment "a card cast without paying saves its mana"). No figure for a
  cast no draw link counts (Beseech the Mirror, a card from your hand: Electrodominance, Baral and Kari Zev), for an opponent's discover
  (Zoyowa's Justice), or for the card's own cast (a Siege's back face).
- **Free casts: what reads wrong** (2026-12-24). The kind is lost on a card chosen earlier (`_bound_of` takes its bound, not its types):
  Roving Actuator, Mizzix's Mastery, Hidetsugu and Kairi. Solstice Revelations' bound (fewer than your Mountains) reads as none. Powerbalance's
  condition (the same mana value) is not counted. Lobelia, Defender of Bag End's cost link has no mode, so the saving is missing from her
  options. A parser matter: phase types no cast in Jetsam (Flotsam // Jetsam), whose line stays open. A static play off the top of a library
  that casts only spells takes the stated cards a turn, lands not left out.
- **The last second effects: what slice `silent-last` left** (2026-12-22; ADR-0070's amendment "the last second effects"). A land a TARGET PLAYER
  searches out (Fertilid's Favor, Restorative Technique: you aim at yourself): the mana family's, a number, SCORED. Norin's own creature exiled to be
  cast again. A cast from another zone (Hama, Jetsam, Malcolm, Kaervek, Buster Sword): the draws'. Stun counters behind evidence or a kicker
  (Crimestopper Sprite, Stall for Time): the paid way's.
  Lobelia, Defender of Bag End and The Madcap Jester: an opponent's top cards exiled for you to play: open. Arcum Dagsson: the artifact "that
  player" finds is yours: no enters view. Mind Spiral's tap and stun: the taps' word alone ("the object tapped is not read").
- **A counter put by one trigger and spent by the next (ADR-0070's amendment "which attack a later counter reaches").** The shape is `ChooseCounterAdjustment` on the use's unit (Immard, the Stormcleaver; Guile, Sonic Soldier): the save can happen only every second time, and is read every time, marked HIGH.

- **Boosts still open after `boosts-tail`**: base power and toughness set (0.14% of limited's play), "for each" counts of attackers, Equipment, mana from Treasures, a doubling, shrinks by a graveyard, a first instant or sorcery each turn, keyword Flying on a card with no sized body; the list by play: `impact/boosts-tail/cards.txt`. Love on the Battlefield: one creature's hit a turn at the combat rate times 0.7, not two attackers' hits. "Each of up to X target creatures" reads one, X unread (`boosts._each_of`: Thrive, Elrond, Master of Healing; low).
- **A draw that is one player's, read as everyone's** (`draw_impact.theirs_gained`; not in limited's pool): Archivist of Gondor's monarch is one player (2.16 and 2.16 are two draws a round for a card that gives one); Nessian Boar's blocker's controller is always an opponent (your figure is theirs).
- **Horn of Greed reads one land drop a game for each player** (.77 and .77): a floor on both sides.
- **For `boosts-tail`, first points.** "Each of up to two target creatures" reads one (Ajani, Adversary of Tyrants: 7.941 / 3.801 by hand, 4.369 / 2.314 read, limited / Brawl). A loyalty ability that costs more than the walker starts with is read (Ajani Unyielding's [-9], on a walker that starts at 4: 28.06 on limited).

- **Limited's owed lines: what is left off limited** (2026-12-22; ADR-0070's amendment "limited's owed lines are read"; `~/mtg/tuner-work/cause-graph/drafts/work-order-owed-limited.md` section 3, ruling G657). The cards owed off limited stay owed for now: beheld or a card shown (12: the Champions, Silvergill Mentor and Adept, Dignitary, Cursetosser, Vanquisher, Soulbright Seeker: a count of holding one of the kind); affinity for Equipment, snow lands, planeswalkers, enchantments (6: Nahiri, Rebel Salvo, Oxidda Finisher, Icebreaker Kraken, Tomik, Sky-Blessed Samurai: the average deck's count of the kind); the two Marches (cards exiled from hand) and Explosive Singularity (creatures tapped); Valentin and Shaile (a two-faced card cast as either face); Spotlight Falcon, Tectonic Split, Sunscourge Champion, Adipose Offspring, Curtains' Call, March of Progress, Spectacular Showdown (not looked into). Lines owed on partly read cards (Westvale Abbey, Saheeli's Lattice; `impact/owed-limited/owed-base.txt`) are not planned. Also open: Rottenmouth Viper's casts by lands in play and own permanents lost that turn are one uncounted query (its way giving up one permanent is stated, LOW).
- **Owed last: what is left** (2026-12-22; ADR-0070's amendment "the last owed numbers"; each edit is in `~/mtg/tuner-work/cause-graph/drafts/work-order-owed-last.md` section 5, emerge done). Still owed, by kind: the extra cost: Consign to Memory, Shattering Spree (replicate), Eldritch Immunity and Scale Up (the overloaded way reads no figure); the earlier cast: Extus, Oriq Overlord (its back face's "sacrifice any number of creatures" is read nowhere); the body's worth: the craft backs of Saheeli's Lattice and Sunbird Standard, Geralf's Masterpiece (a size by cards in hand), Tune Up (below); the back creature: Sage of Ancient Lore, Esper Origins, Throne of the Grim Captain. Also: what is really given up for emerge is not counted (stated two); the learned kind `put into play` is named "a card that is no creature is put into play" and now also files the emblem's and the nobody-counted creature puts (G611 (a)): rename it with the next learned table; a {C} kicker's count (`colourless_kicker`) is pooled over three cards and limited's alone (Brawl and Commander read their lands, as if {C} were always there); required costs nobody reads stay "always there" (two creatures, an artifact, a land, a Goblin, a creature card in the graveyard).
- **Tune Up's number** (the one card limited still owes; G663): what an artifact return brings back: the share of a graveyard's artifact cards that are creatures or Vehicles, and their bodies as `arriving_bodies` and `animated.WOKEN` read them.
- **A sacrifice "any number" and emerge charge the plain card too**: Rottenmouth Viper's plain card is still charged a permanent on every cast (its removal part "yours, if aimed at your own") and the giving way charges it twice; emerge does the same (Elder Deep-Fiend).
- **A second reading of a face-down turning**: `arriving_bodies._down_worth` reads it beside `face_down`'s own, by a private import.
- **Owed last: what is left** (2026-12-22; ADR-0070's amendment "the last owed numbers"; each edit is in `~/mtg/tuner-work/cause-graph/drafts/work-order-owed-last.md` section 5, emerge done). 20 cards of limited's pool, by kind: the extra cost (9): Waterbending Lesson, Depth Defiler, Hama, the Bloodbender, The Unagi of Kyoshi Island (the keyword `Waterbend` is no cost of casting), Mizzium Skin (overload), Rottenmouth Viper, Ob Nixilis, the Adversary, Consign to Memory, Shattering Spree (replicate); the body's worth (5): the craft backs of Saheeli's Lattice and Sunbird Standard, Tune Up, Ashcloud Phoenix, Geralf's Masterpiece (a size by cards in hand); the back creature (3): Sage of Ancient Lore, Esper Origins, Throne of the Grim Captain; the earlier cast (4): the total-power cuts (Ghalta, The Lord of the Eagles, The Pride of Hull Clade) and Rottenmouth Viper. Also: what is really given up for emerge is not counted (stated two); the learned kind `put into play` is named "a card that is no creature is put into play" and now also files the emblem's and the nobody-counted creature puts (G611 (a)): rename it with the next learned table; a {C} kicker's count (`colourless_kicker`) is pooled over three cards and limited's alone (Brawl and Commander read their lands, as if {C} were always there); required costs nobody reads stay "always there" (two creatures, an artifact, a land, a Goblin, a creature card in the graveyard).
- **"Whenever you attack" is read at one creature's attack rate (Razorkin Hordecaller; 153 cards, 0.47% of limited's play, 0.48% of the played pool).** `impact.use_turns` takes `Board.attack_rate` (.42: how often ONE creature able to attack does) for every `triggered:attacks`; phase's `YouAttack` asks that ANY creature of yours attacks, and `data/turn_counts.json`'s `attackers` counts that by own turn (.39 on turn 3, .57 on turn 5): LOW by a sixth on a 2-drop, a third on a 4- or 5-drop. One shared change for every family (the design, hand figures and edits: the work order `read-tenth-F`, part 2).
- **How often a creature a spell names dies the turn it is cast.** What follows "when that creature dies this turn" is opened (15 cards, 0.06% of limited's play). Its count: per cast of a one-turn pump on a creature of yours, the share where that creature leaves the battlefield by the turn's end (17lands-facts `casts` with `stints`), your turn and theirs apart; for a damage spell the kill's own share is on the removal link.
- **A Vehicle in a group (Miriam, Herd Whisperer; "Mounts and Vehicles you control").** A static whose `Or` has a noncreature arm keeps its creature arms alone: LOW, small. Its count: the Vehicles crewed among your bodies by turn.
- **Fractalize** (a base size of X plus 1, limited): no link reads it and no word says so, because phase adds the type Creature and the counted-base shape skips it.
- **Dragonbroods' Relic's colours**: its Dragon ability asks all five colours and nothing reads it; .55 Dragons a seen copy against .28 to .32 counted in TDM (provisional, one set). The row is opened until a colour requirement is read.
- **A conditional second effect beside a sized one stays "covered" on the meter** (Expressive Firedancer, Stolen Vitality and 19 others): the link carries its word, but the unit's class counts any sized link of its own effect.
- **A body that becomes a copy other than as it enters** (Taskmaster, Lazav, Silent Hallcreeper, Shuri): the phase triggers are opened by shape; an activated or combat one still gives only what else its line does.
- **Which attack a later counter reaches: what is owed (ADR-0070's amendment "which attack a later counter reaches").** The arrival use rates pool cards that cannot attack the turn they come with cards that can (the plan: `drafts/plan-arrival-split.md`, counts A, then B and C for priced triggers). `BoostLink` holds no fact for a trigger's price, nor the return link for who attacks: an attack trigger naming its target (`attack_target_filter`) counts no attack of the turn, LOW for Breena, the Demagogue and dethrone.

- **Clauses our parser has no rule for yet**: the plan `drafts/plan-own-parser.md` beside the measurements (43 rules by phase's
  source files; `impact/own-parser/rules.tsv` sorts every line), and `data/open_lines.json` here, which may only shrink.
- **An "if" behind the event that stays on the instruction** (2026-12-25, `oracle_trigger.type_the_if_behind_the_event`): 14 triggers of 11
  cards. Phase's trigger has no form with the same fields for what two objects share (Plane-Merge Elf; Cemetery Protector and Cemetery
  Gatekeeper, two triggers each) or for what is asked of a target (Momentum Rumbler, two; Endless Evil; Magnanimous Magistrate; Samut,
  Vizier of Naktamun: its near forms ask the card itself or the event's object, for a rule of their own); "its mana value" is of the object
  the instruction is done to (Obscura Ascendancy: the event's, on a trigger); of three conditions in a list one is typed (Happily Ever
  After); two are phase's misreads, on cards legal nowhere.
- **What a typed clause shows the families** (2026-12-22): a restriction of three kinds reads less mana with a use than two of them (Volshe Tideturner 0.10, Vodalian Arcanist 0.19, LOW).
- **Glimpse the Impossible reads one Spawn a cast** (2026-12-22, LOW): the count of cards put into the graveyard is unread (0.76; about 1.14 by hand).
- **Lord Skitter's Blessing reads one use** (2026-12-22, LOW): the draw family's rule for a conditional trigger (0.41; about 1.5 by hand).
- **The second sweep's review: lines filed or sized wrongly** (2026-12-22; ADR-0070's amendment "the long tail, second sweep"; slice `learned-amounts`, before the refit, takes the amounts). (a) Azlask: "you get an experience counter" is counted elsewhere by the ability that spends it, whose +X/+X has no number (only its indestructible reads): filed as covered, the carrier does not count it. (b) The Ozolith's first line puts counters on itself: the first step of its second line, not "its counters move to another creature" (one good read twice). (c) Bilbo's Ring: "during your turn" on a line about your own attack holds always (2.45, read 1.72). (d) Kolvori // The Ringhart Crest: the back's 2-mana artifact is read at the 4-mana front's turns. (e) Huatli: "for each creature you control" is read as one, not the counted number. (f) Red, Blue and Null Elemental Blast read as a plain counterspell: their colour is lost. (g) A back face's learned lines are read as if the front were always cast and turned (`back_face.py`'s counted share and turn should read them).

- **Parked shapes batch P did not reach** (2026-12-22, both halves): "if <condition>, <effect>" as a trigger's whole
  body (Sandstalker Moloch, Drowner of Truth, Wumpus Aberration, whose gift is the OPPONENT's; 10 cards, 0.096% of
  limited; the newer phase parks them all still); Sonic Shrieker's "if a player is dealt damage this way" dropped from
  its discard (0.022%; phase's form is Play with Fire's `PreviousEffectAmount` and `TargetMatchesFilter`); Outlaws'
  Merriment (the newer phase's three `Token` modes); the LOW mark for the riders that only add; the rest of
  `plan-road-to-100.md` section 4. `lanes.mana_and_wipes._resource_token_matters`'s recovered-reading arm lost its only pinned
  card (Jetmir's Fixer): census it, then delete it.
- **Parked shapes batches P and P3 did not reach** (2026-12-22): Hog-Monkey Rampage's "if it has power 4 or
  greater"; Outlaws' Merriment (the newer phase's three `Token` modes); the LOW
  mark for the riders that only add; the rest of `plan-road-to-100.md` section 4.
- **"If {C} was spent" is read at the general condition share** (2026-12-22, batch P3): Drowner of Truth's guard holds as
  often as the deck makes {C}, Sandstalker Moloch's only against blue or black on their turn: both HIGH.
- **A base size on your turn has no reading** (2026-12-22): Circle of the Moon Druid (4/2, printed 2/4) and Snowmelt
  Stag are typed alike and the body number reads the printed size (`static:Continuous/SetPower` on the meter).
- **A damage of no known size reads HIGH** (2026-12-22): a recovered damage clause beside a sized one takes the board's
  `unsized` share and wins as the best of the two (Dragon's Fire read 0.722 where Lightning Strike reads 0.651).
- **Damage by several creatures: what is left** (2026-12-22): the sources' own narrowing is a condition only where it is a
  creature type (Bears of Littjara's "power 4 or greater" reads whole); Princess Snowfall, Master of the Wild Hunt and
  Sarkhan the Mad keep a plain kill's reading.
- **Lithomantic Barrage's colour condition** (2026-12-22; batch P's review, G481): an "instead" that asks a colour of
  its target reads the one condition value, while a counter condition reads the board's count (Bring Low). Its own slice.
- **A creature that attacks you is read as yours to lose** (2026-12-22, batch P's review): Sarkhan the Masterless reads
  0.381 of YOUR creatures removed (CR 506.2), and its 1 damage from each Dragon is damage of no known size, so it kills
  anything: HIGH.
- **Parse gaps seen beside batch P's three dropped words, not fixed** (2026-12-22): "can't block" about an enchanted
  creature typed on the Aura itself (Ironclaw Curse); "a source you control would deal exactly
  2 damage" with no `damage_source_filter` (Mijo, the Bull).
- **Two-armed and joined shapes batch P did not reach** (2026-12-22, its review): Mishra's Domination (its +2/+2 is
  laid on the Aura itself and "can't block" is dropped), Armament of Nyx, Gibbering Descent ("loses 1 life and discards a
  card"), Lich Lord of Unx (X), Rampaging Geoderm, Teachings of the Archaics ("Draw three cards instead if ...").
- **An attached boost narrowed in `affected` reads in FULL** (2026-12-22; older than batch P): Heavy Mattock 4.57 (a
  Human for half of it), Edge of the Divinity 4.48 (needs white AND black), Clout of the Dominus 2.76, Combat Research
  1.38 (legendary only).
- **Bonds of Faith reads no `pacify_makers`** (2026-12-22): a Pacifism on any non-Human, but `_pacify_aura_compensates`
  vetoes on the +2/+2, which is the OTHER arm.
- **A card cast for less: what slice W-B left** (2026-12-22; ADR-0070's amendment "a card cast for less comes down
  earlier"). Affinity for a subtype (Frogs, Lizards, Gates, Allies ...: 0.2% of limited's play) and a cut with no board
  count (distinct land names, life lost, a sum of powers) stay OWED: `links/having.py`'s counts by kind could read the
  first. Arrival rows of 6, 7 and more mana without the cards that fill them by casting early; the average Brawl
  player's own artifacts (creatures and tokens in) and graveyard by own turn; counterspells (Metallic Rebuke, Artistic
  Refusal) read no arrival, so their cut is unread.
- **The ways to cast: counted, not priced** (2026-12-22; ADR-0070's amendment "the counted inputs of the ways to cast"). `data/ways_to_cast.json` has no reader: the slices that price the ways (less mana first, then more mana) are next, with what their check found (the sweeps' cast turn already moves the mana value; one split made twice; `Optional` + {0} + Gift is a free gift; buyback). The "printed" arrival rows of 6 or more mana are filled partly by cards cast early. Brawl and Commander have no counts.
- **The clauses the ledger of parked clauses held are unread again** (2026-12-23; the amendment of 2026-12-23 ended the
  ledger): 33 clauses of 28 cards, each waiting for a rule of our parser (all in `impact/own-parser/rules.tsv`). The typed
  sisters of the "mana of any color" clauses (Vizier of the Menagerie, Chromatic Orrery) stay open.

- **Batch B3 (bodies made, and bodies locked): what is left** (2026-12-21; ADR-0070's amendment "bodies made, and bodies
  locked"): a stun counter's or a "next untap step" tap's turns have events and no points (about 1.2% of limited's play:
  Celestial Regulator, Rooftop Nuisance, Freeze in Place), its own slice; what an amass, incubate or face-down body of
  X is where X is no power of the card's own (Glistening Dawn, Beifong's Bounty Hunters, Chrome Host Seedshark); a lock
  that stops only a block, or only the abilities, has no points (no measured rate); a locked creature's untap for mana
  (Singing Bell Strike) is unread; `made_body_impact._army` and `boost_impact._itself` hold two walks of placements. A lock whose Enchant line narrows the
  creature reads no points but its EVENTS still count every creature; Hold for Ransom
  locks as Pacifism does, its {7} exit still parked (`_card_ir/parked_sentences.py`); Cybernetica Datasmith's
  "another target player" gives you both the card and the Robot, where a two-player game gives you one; Dark Salvation's
  X Zombies for a target player show no line in any family while the card reads `covered`. Dance of the Dead
  enchants a creature card in your graveyard and reads the points of locking an opposing creature (its keep-down, shown by
  the `kept down` link); Elesh Norn // The Argent Etchings reads an incubator's {2} five times though its chapter
  transforms them for nothing.

- **What grows: what batch B4b's first half left** (2026-12-22; ADR-0070's amendment "what grows"). Still unread: a watched creature type (Valley Mightcaller, Earth King's Lieutenant, Sokka: B7's pool file), a third card or spell in a turn, a card that spends its own counters (Experiment One, G210), counters put on ANOTHER creature by a repeating trigger (read once). HIGH: a narrowing with no row reads the whole kind times the one condition value (T'Challa reads every artifact cast; your artifacts of mana value 4 or more are cast 0.03 a turn, `impact/growth/review/extra_counts.txt`). LOW: Soulherder (the stated 0.5 a turn). Neerdiv's cast from the graveyard keeps the stated rate of every cast. On Brawl `_walk` uses the board's own stay where `body_presence.profiles` carries limited's worth (Cloudfin Raptor 2.01 against 2.27). The other half (B4c): shrinks, granted abilities, bestow, Cursed and Young Hero Roles.
- **After limited switches: the drafts** (2026-12-21; ADR-0073's amendment "limited switches first", the owner's decision 150). (a) The simulated drafts pick by strength: `_draft_ai.py`'s bots score a card by the hand-made `_gauntlet_build.score_card` today. (b) A LIVE DRAFT TOOL of our own, suggesting picks while a person drafts on Arena: only once the limited builder and the tuner have shown that they work.
- **A choice's options: what the slice left** (2026-12-21; ADR-0070's amendment "a choice counts as its best option"; the plan's census `~/mtg/tuner-work/cause-graph/impact/best-option/`). Each mode and each plus or zero loyalty ability keeps its full number and is marked (`links.choices.Option`), and `value_readout.option_readouts` gives a card's figures by option (decisions 122 and 125; the walkers' equal shares are gone). LEFT: (a) THE TOTAL, the best option that works at each point (decisions 125 to 128: a minus takes that turn's plus): its own plan, from the amendment's "What the total will need"; checked against the 21 walkers' real use shares (`impact/best-option/walker_uses.txt`), never fed by them; (b) a wider choice that asks a cost or a condition is read at the narrow count (a kicker's and a condition's 24 played spells, 0.243%; spree, escalate, entwine), a lower end; a mode that may repeat is read as often as a cast may choose it by the removal links alone (`card_mode_times`), once by every other family (13 played cards, 0.125%: Mystic Confluence's draw, Righteous Confluence's life), a lower end; (c) unmarked alternatives: "X or Y" inside an instruction (`ChooseOneOf`, 50 played cards, 0.48%), a word chosen as a permanent enters, a card's two faces, two abilities that share its tap (CR 107.5); (d) a face whose modes are not one spell unit each (Bind to Secrecy, Blood on the Snow, Lonely End), and four cards whose instruction the walk cannot place in its mode (By Elspeth's Command, Chaos Balor, Callous Bloodmage, Judith, Carnage Connoisseur); (e) two places add figures of different options: `need_reads.death_impact` orders a death need's page by the deaths a card causes plus the bodies it makes (23 played cards have them on two options of one choice, 0.15%: Aether Channeler, Umbral Juke; `impact/best-option/review/census27b.py`), and `plan_value._worths` adds the sized links of a payoff's own ability, two options of one modal trigger among them (Salacinder and Soot, Rascals alone among the played); (f) a family's whole-card figure takes the best link of one ability even where every mode may happen (Black Market Connections' life -2.01 for -12.07; Farewell, Casualties of War): `impact.sum_by_ability` could read `Option.chosen`; (g) the whole card's modal sweep (the measured share of casts, `Board.modal_sweep_share`) and modal pump (one of its modes, the quick pass) still read a share, which decision 122 would lift; the tuner reads the first; (h) the boost family reads a walker's loyalty ability as an activated one (`boosts._with_use_facts` matches the link's `activated` against the unit's `loyalty`, so no loyalty cost reaches the link): a MINUS is read every turn there (Nissa, Voice of Zendikar's -2: counters placed 6.44 on limited); (i) a face reached by transforming is read as reached (Ajani, Nacatl Avenger; the own-value diagnosis's item 2).

- **One of the exiled cards: what the slice left** (2026-12-21; ADR-0070's amendment "one of the exiled
  cards"; the census `~/mtg/tuner-work/cause-graph/impact/one-of-exiled/planner/`). (a) A LOOK THAT KEEPS NONE
  before a cast or an exile reads 0 cards gained and every card seen as filtered, where its text lets one be
  cast: phase writes the `Dig` with `keep_count: 0` and `draws._play_link` takes it as the amount (13 played
  cards, 0.088% of the Commander and Brawl pool's nonland play weight, 0.051% of limited's: Cosmic Cube,
  Planetarium of Wan Shi Tong, Gwenom, Remorseless, Svella, Ice Shaper, Xanathar, Guild Kingpin, Make Your Own
  Luck, Vivien, Champion of the Wilds, Feral Encounter, Aetherworks Marvel, The Belligerent, Ziatora's Envoy,
  Nahiri's Warcrafting, Kiora, Sovereign of the Deep): too low by 0.5 a use (one card at 0.75 less its filtered
  quarter; 0.25 for a play this turn); the last two look at X cards, filter nothing and are too low by the whole
  window share (0.5 and 0.75). (b) "ANY
  NUMBER" of the exiled cards under a filter or a limit reads them all: Chandra, Dressed to Kill's -7 (red
  spells), Apex of Power and Meeting of the Five (spells), Captain Benjamin Sisko (a mana value). (c) Emergent
  Ultimatum's "the other cards" (up to two) reads one; Abstract Performance's "put the rest into your hand"
  reads its four cards at the free window's 0.75, the three put into the hand among them. (d) A cost that
  discards beside a pick among exiled cards (Magmatic Channeler) filters the cards seen, not the discard too.
  (e) An exile whose cast names its cards by a filter with no zone (Herald of Amity's "You may cast an Aura
  spell from among them") still builds no play link. (f) Tezzeret's Reckoning exiles THREE random cards and lets
  one be played, but phase's `ChangeZone` from the library carries no count: it reads one card and filters
  nothing, 0.557 on limited where every other pick's reading gives 0.929.

- **Plan value, the sides: what slice 3 left** (2026-12-20; ADR-0073's amendment "a plan part carries its side"; the census `~/mtg/tuner-work/cause-graph/impact/wait-sides/planner/wait-census-head.txt`). A plan part is one family, side and unit; an `any` wait is read on your side (casts: 7 cards sized, 0.03% of nonland play weight; deaths: 20, 0.21%; recounted after the fix round, `impact/wait-sides/planner/wait-census-fix.txt`). LEFT: (a) the opponents' side of an `any` wait: their casts are not the deck's choice, and the deck's own removal of their creatures fires an `any` death wait (Vein Ripper, Blood Artist) that is unread (the word "unread: the opponents' side ..."); (b) a payoff that acts on the player who set it off (phase's `TriggeringPlayer`: Roiling Vortex, Oppression, Scytheclaw Raptor, Cemetery Gatekeeper, Rug of Smothering, Gonti, Standstill, Vengeance Mission) keeps its family's reading of "that player" as every player (life `everyone`: Vengeance Mission's -1.07 feeds plan value as `life/everyone` -0.45; a discard's both parts), where your firings act on you alone; Standstill ("each of that player's opponents draws three cards") reads as `draw/yours` (-0.10) though on your side your casts make your opponents draw, and it fires once; (c) a family whose link value is the largest of parts in DIFFERENT UNITS still gives one part in its first unit: leave (creatures, noncreature permanents, blinks, re-uses), boost (points, counters, a trick's three), enters (arrivals, presence), taps, locks, protection: a unit split by the same `Family.parts`; (d) any player's sacrifices (7 cards, 0.02%) stay unsized: their own average is the stated `event_rate`; (e) the opponents' casts on your turn (`theirs/other`, a floor) and yours on theirs (`yours/other`) are read by neither side's average; (f) the opponents' deaths are `Board.your_deaths` read as any player's (stated symmetry), not measured. (g) an intervening "if" on a `yours` wait is unread (22 sized links, 0.12% of play weight: the same gap the `any` waits now answer with "unsized: the trigger's condition is unread", CR 603.4); Cemetery Gatekeeper's "if it shares a card type with the exiled card" escapes `deaths._condition_blockers`, so its condition is read by no fact yet.
- **Plan value, the deaths: what slice 2 left** (2026-12-20; ADR-0073's amendment "the payoff waits: deaths"; the census `~/mtg/tuner-work/cause-graph/impact/wait-deaths/planner/wait-census.txt`). Of 687 played nonland cards with a death or leave wait, 83 are sized (0.83% of nonland play weight; recounted after the fix round, `impact/wait-deaths/census-fix.txt`). LEFT: (a) the card's own death ("When this creature dies": 354 cards, 2.86%): a sacrifice outlet feeds it (fodder), but which creature an outlet takes is unread; (b) the opponents' creatures (34, 0.34%): the deck's removal feeds them, and the average deck's kills of the opponents' creatures have no input; (c) a narrowed kind (subtype, colour, tokens alone, a noncreature permanent dying: 97, 0.50%) and a wait on the creature the card is attached to (Skullclamp: 11, 0.06%); (d) the payoff's unit sized by no family (25, 0.16%) and per-turn limits (15, 0.08%); (e) the deaths anyway are scaled by creature CASTS: tokens a deck makes widen them and are unread (a token maker supplies no death), and the deck's caused deaths have no cap by the creatures there are (the prototype's room); (f) the average deck's own sacrifices are inside `Board.your_deaths` and counted again where this deck sacrifices (a small positive bias, unmeasured); (g) a kill spell aimed at your own is read as aimed at the opponents' (the work order's odd offer 2); (i) a sacrifice wait's average is the stated `Board.event_rate` its own number reads (0.5 a turn), far above what decks sacrifice: its plan part nets the own number's over-read back; (j) a "one or more" wait (`WaitLink.batched`: Vengeful Townsfolk, The Skullspore Nexus, Scavenger's Talent) is unsized with its word: it needs a per-group rate, not the per-death average; (k) a kill spell with a picked player (an edict at a target or chosen player) feeds no wait of yours (offer 2's reading), though an edict at yourself is possible; (l) on Brawl and Commander the deaths anyway's denominator is limited's average deck (`own_casts`) against a 100-card deck with the commander on curve (R 3.10 at turn 2 to 0.74 at turn 14 for 30 two-drops and a 3-drop commander): it needs the board's own average creature casts.
- **Plan value, the casts: what slice 1 left** (2026-12-20; ADR-0073's amendment "the payoff waits: casts"; the census `~/mtg/tuner-work/cause-graph/impact/wait-casts/planner/wait-census.txt`). Of 590 played nonland cards with a cast wait, 205 are sized. LEFT: (b) per-turn limits, `OncePerTurn` and `NthSpellThisTurn` (71 cards, 0.39%); (c) a kind `waits.reads_kind` or the own-cast file does not read: colour, mana value, subtype, historic, a spell that targets (161, 1.01%); (e) the payoff's unit sized by no family (71, 0.37%); (f) copies (`spellcastorcopy`, CR 707.10) as their own family: magecraft (Storm-Kiln Artist, Archmage Emeritus, Veyran, Voice of Duality) is `SpellCastOrCopy`, builds NO wait and NO word, so it is outside the census's 590, though its cast half could be fed; (g) a second cast (`impact.cast_again`) and the back face of an adventure or modal card as a supply (the front face supplies now; a split card's front half prices its mana value, a gap); (h) a firing's worth read from each family's own uses instead of the average deck's firings (the work order's odd offer 1), and the flat rate itself: the own numbers of cast triggers read the stated `Board.event_rate` (0.5 a turn) whatever the kind, where they should read `own_cast_rates.json` by kind.
- **Bodies with no number (batch B1): what is left** (2026-12-21; ADR-0070's amendment "bodies with no number"). (1) A Vehicle's other ways to
  wake are read (row BC.3); exhaust, "during turns other than yours" and its own counters are read
  (amendment "a permanent that becomes a creature"). (2) Sizes counted off a graveyard, a hand, artifacts (20 names, 0.12%): `creature_body._SIZE_COUNTS` takes a key as
  soon as `mana_impact.count_on` carries it. (3) A back face's body and its keywords (27 names, 0.40%): no reading says when it turns.
  (4) Converge with {X} (Skyrider Elf) is read on a five-mana card's turns. (5) "Unless you have one or fewer cards in hand" at 0.7.
- **The same slice's review and fix round: what is left** (2026-12-22; `drafts/review-becomes.md`). Flashback given to a card and abilities removed by an effect are unread (as above and below). Hedge Whisperer has no hand figure (collect evidence 4 is unpriced; only one land at a time, and it goes when the creature untaps or dies: HIGH). Puppet Crafting's "enchant artifact or non-Aura enchantment" is parsed as any permanent, so it asks for nothing (HIGH). Skilled Animator's "for as long as this creature remains" (`UntilHostLeavesPlay`) is read as a round, not for good (LOW). Craft's materials count no artifact card in a graveyard (LOW) and are not charged (HIGH); Tetzin, Gnome Champion keeps the "own" curve with six artifacts asked. Abilities removed (Dragonshift and kin) read nothing.
- **A permanent that becomes a creature for a while: what is left** (2026-12-22; ADR-0070's amendment "a permanent becomes a creature for a while"; the readings `~/mtg/tuner-work/cause-graph/drafts/work-order-becomes.md` section 6): a size SET on a creature that is one already (yours for a turn: Mind Transfer Protocol, Relic's Roar, Galion, Katara; theirs: Burden of Proof, Metamorphic Blast, Azure Beastbinder, Maha), a card in a graveyard given flashback (Slickshot Lockpicker, Songcrafter Mage, Cursecloth Wrappings), a Vehicle with no crew (Tangle Tumbler) or woken by another card (Guidelight Matrix, Kolodin, Chandra), Grond's Army, a level's land (Druid Class), monstrosity X, how many lands or artifacts a repeated animation has to spend.
- **Permanents that become creatures, copies: what is left** (2026-12-22; ADR-0070's amendment "a permanent that becomes a creature"; the order's readings `drafts/work-order-bodies-2.md` section 3). OPEN by name: a creature that attacks only, with an Army asked (Grond); sizes by what you control (Mendicant Core and Aetherwing: artifacts; Namor: Merfolk; batch B8c's `having.levels`); Corrupted Shapeshifter (the best of three printed bodies); a copy of anything but a creature (Clever Impersonator, Spark Double's conditions); a cost of more than two colours (Marshals' Pathcruiser); on a face other than the front, the ward and prowess of a back (Khenra Spellspear, Invasion of Pyrulea). Altered Ego's X counters are in no node of its tree: a `misparsed_shapes` row (with its retirement canary) writing phase's own `AddCounterOnEnter`, as Spark Double has. Undercover Operative's shield counter is dropped by the parser and the body claims its line whole (LOW). Copies with a printed size read that size, LOW: Visage Bandit (2/2), Mockingbird, Protean Raider.
- **The quick pass's batch A1: what is left** (2026-12-19; ADR-0070's amendment "the quick pass: prowess and the counter verbs"; the plan's census `~/mtg/tuner-work/cause-graph/impact/quick-pass/a1/cands.txt`). The batch read prowess, adapt and endure on itself only (the brief's scope cut). LEFT: (a) amass (28 played nonland cards, 0.153%: N +1/+1 counters on an Army, a 0/0 token first if none, CR 701.47a; the token is `impact.bodies`', tuner-read) and bolster (3, 0.002%: the creature of yours with the least toughness, CR 701.39a: no input holds that creature's size); (b) `PutCounterAll`'s seven open cards put NO body counter (loyalty on planeswalkers, hone, slime, lore, bounty): no boost; the counters batch or the generic events family; (c) `EntersWithAdditionalCounters` (Deanna Troi, Thunderous Velocipede: row Q3.3's kind, each with a counted or conditional amount) and `Continuous/AddPower` (Captain Kirk); (d) a GRANTED prowess (Bria, Riptide Rogue; Narset, Enlightened Exile; Triton Wavebreaker; Wizard's Staff: offer 1 (a)) stays "a keyword with no measured column"; (e) a typed "whenever you cast a noncreature spell, it gets +1/+1 until end of turn" trigger still reads row Q2.4's stated event rate, not row A1.1's measured casts (G313.1 forbids a fall: compare before moving them); (f) endure on another permanent (Warden of the Grove, Hamza: `boosts.ENDURE_OTHER`) and endure's token arm; Anafenza, Unyielding Lineage ("Anafenza endures 2", on herself by its rulings): phase types the subject `TriggeringSource`, so it is left out with `ENDURE_OTHER`, whose sentence is false for it: a `misparsed_shapes` row typing `SelfRef` (with its retirement canary); (g) the generic events family leaves OUT `AddTargetReplacement` (10 cards, "the boosts family's"), a `Continuous/SetPower` static (8) and the keywords Increment (6) and Ravenous (12) (no static or keyword is built there): no family reads them yet.
- **Activation mana of a counter an ability puts on its own card is read by no family** (2026-12-19; quick-pass A1 review T2, HIGH): Incubation Druid's {3}{G}{G}, Emperor of Bones' {1}{B} and every activated +1/+1 counter on itself read "abilities' mana" 0 and equips 0 (base precedent: Jungle Delver at base, 0.31 stated, mana 0); the cost gates only the first use's turn. A later slice may add it as the boost family's negative, as decision 61 does for one-turn abilities (the owner's question if it overturns decision 29's reading).
- **A doubled prowess reads as one** (2026-12-19; quick-pass A1 review T3): `_keyword_links` runs `dict.fromkeys(tree.card_keywords)`; Gitaxian Spellstalker's tree lists Prowess twice (a transformed back face, unread), and phase's tree keeps only one of Thor Odinson's two instances (a phase gap; top band). No played figure moves.
- **The quick pass: conditions no link carries yet** (2026-12-19; ADR-0070's amendment "the quick pass: every
  lifted link carries its condition"). (a) A condition anywhere the shared helper does not reach leaves `condition` /
  `condition_reads` empty: an "Activate only if" restriction (CR 602.1b; 41 mana, 27 leave), a static (3, 17), a
  quality of the target, an unless clause, an if/otherwise arm, a trigger's "if" over a chained effect or an
  unparsed one (the rest); 71 mana links (69 cards, whole data), about 218 leave links (about 107 cards) and 6
  countering links (5 Ward, refused by `opponent_decides`) are admitted whatever it says; Abyssal Lotus (unplayed) reads row Q5.4 under a count of
  eight. (b) The arrivals' rows (Q4) and the made bodies' (A5) never call `admits`: whether the `out` kinds
  apply to them is the coordinator's (45 conditional arrivals links, 44 played cards, read a quick figure at the
  condition value; the 44 played cards were NOT checked against the `out` kinds). (c) `admits` reads
  `opponent_decides`, which `ManaLink`, `DeathLink` and `ProtectionLink` lack (`ManaLink` has `opponent_pays`):
  not sized; the next inventory reads it. (d) (G352) The four counterspells whose condition is on the countered
  spell (Corrupted Resolve, Unified Will, Nix, Ertai's Trickery; unplayed; older than the slice) keep a figure at
  the condition value: the shared condition reads should read it as an opponent's state (G291.2). (e) An "if you
  do" after the caster's own optional cost, and the caster's own kicker or bargain, are carried as conditions at
  the condition value (68 links; Channel, Desolation Angel, Realm-Scorcher Hellkite): whether a cost the caster
  chooses is a condition at all is a later reading.

- **The quick pass's first stack: what its review left** (2026-12-19; the review of the three batches stacked,
  ADR-0070's amendments "the quick pass: the one condition value", "second casts", "an opponent's cards
  lost"). (1) LATENT: `protection_impact.protected()` takes its status from the grants alone when a card
  has grants (no played card differs today). (2) The scaled ward tax has no test: two mutations of it
  survive. (3) `QUICK_READERS` (`test_coverage_quick_pass.py`) lists `ability_boost_impact.py` before a
  batch that makes it read a quick row lands. (4) An optional price beside a conditional effect reads the
  price as paid in full while the effect reads at the condition value (Olivia, Crimson Bride's kind):
  kept, disclosed. (5) TOOLS: the table scan (the departure rows' stated counts) runs only in the merge
  gate: it belongs in `slice-kit pre-review`; the verdict compares need pages by a key that holds the
  Board's repr, so a new Board field reads as every need moved (proved equal by hand this time).
- The quick pass's bodies (batch A5), from the fix round's verification (G327): a face-down body taken from a
  tracked set ("manifest those cards": Ghastly Conscription, The Good Time Sleuth, both unplayed) reads ONE
  body where the count is unread: `COUNTED` by one rule; the `target is None` clause of the recipient rule has
  no real-card test (a mutation of it survives); narrowing the two fail-closed rules (G325) once the dropped
  recipient is typed in the tree.
- **The quick pass's bodies (batch A5): what is left** (2026-12-19; ADR-0070's amendment "the quick pass: bodies no number read"). (a) The scored slice of offer 3: the token count's missing makers (a copy of itself on its own death: Vaultborn Tyrant, The Notary Hobbits, Sphinx of False Conclusions, Gruff Triplets, Life of the Party, Kambal, Ondu Spiritdancer, Skitterbeam Battalion, 0.121%; Incubate 0.021%; populate, myriad; a creature token for a target player or an opponent, 0.02%): about 25 cards' `body` cells move, the tuner reads `impact.bodies`. (b) Self-animation (offer 1: Guardian Idol, Firdoch Core, Iron Man Armor, Ride the Shoopuf, Evolved Sleeper; 5 cards, 0.182%). (c) Later makers' use turns (`LATER`: 32 played cards) through `life_impact.uses`. (d) The dropped recipient of "its controller manifests dread" (Fear of Impostors, Unwanted Remake; also read out of Glitch Interpreter, Stay Hidden Stay Silent, Under the Skin and Unnerving Grasp by the unit-wide rule): a parse gap, a correction-layer `misparsed_shapes` row for later, and a phase issue for the owner to file. (e) Valgavoth's Onslaught's X, and "X times" for a spell whose X is not its count (Wildcall: X counters on one body). (h) Awaken (Part the Waterveil) and a planeswalker's land animation (Nissa, Who Shakes the World), as earthbend's kin. (i) Modes across the families: each mode reads as chosen in every family, marked as an option of its choice since 2026-12-21 ("A choice's options" above); five cards sum exclusive outcomes. (j) A trigger that fires as its own card arrives but names other cards or a door (Verdant Dread's "or another", Weight Room's unlock, CR 709.5h): read at arrival, not `LATER`. (f) Noncreature copies and plain noncreature tokens to the mana family (Q5's) and their own families. (g) Conjure to the arrivals and draws batches.

- **The second casts' follow-ups** (2026-12-19; ADR-0070's amendment "the quick pass: second casts").
  (1) The second cast's extra costs (exiled cards, a discard, a land, life) are not priced. (2)
  Repeatable second casts (escape, retrace, buyback) are read once (paradigm's are counted since 2026-12-26). (3) "Gives another
  card flashback" (Snapcaster Mage, Flashback, Stingcaster Mage, Sphinx of Forgotten Lore: 12
  cards). (4) Alternative costs, Foretell, Dash: the A3 batch's other rows. (5) A disturb's back
  face read on its own second cast (needs a per-face read; today read once in the card's
  figures). (6) A flashback's life payment is read as the card's own on the first cast (life
  family). (7) The "if cast from a graveyard" and "unless it escaped" arms on the second cast.
  (8) The row's INFO filter in `families._second_cast` has no card to test it.
  From the review (2026-12-19): `Again.sweep_turn` has no test (the only played sweep is Divine
  Reckoning, whose flashback cost makes its +1 inert); an "escapes with" counter is unread on
  the second cast; a keyword cost's X times the second cast early; the DISTURB word should read
  "... already read or leave unsized" at the next code touch; `Again`'s docstring overstates the
  trick number's read of the arrival on limited.
  From the review of the counted second casts (2026-12-26): a warp creature with haste begins an eighth to a sixth more stays
  than the logs hold (Red Tiger Mechan .69 a copy against .60, Nova Hellkite .80 against .71); likely, not shown, because they
  attack as they come and die that turn, while the share lost on the turn of a full cast is the average card's.
- **The locks family's follow-ups** (2026-12-19; ADR-0070's amendment "the quick pass: locked and
  blanked creatures"). (1) A ONE-SHOT'S conferred lock or blank ("target creature can't block this
  turn": `GenericEffect/AddStaticMode`, about 40 played cards; "loses all abilities until end of
  turn" or for good: `GenericEffect/RemoveAllAbilities`, 10 cards, 0.176%) builds no lock link: the
  generic events family counts the first, the second is open; a later batch reads both here (the
  taps family's TAPPED reading fits them). (2) A group's lasting lock ("creatures your opponents
  control can't block": Kulrath Knight, Bothersome Quasit) is unsized (`GROUP_STATIC`): the reach
  of a lasting group static (creatures there at arrival plus arrivals while it stays) is not read.
  (3) A tax on attacking (Ghostly Prison's kind: `TAX`) and a lock under a condition (`CONDITION`)
  are unsized. (4) A set body beside a blank ("is a 0/2 Toy", "a 3/3 Elk") is read by no number:
  LOW. (5) "Its activated abilities can't be activated" (the Arrest kind, `static:CantBeActivated`)
  has no link. (6) WHETHER THE REMOVAL LANES SHOULD SEE A LOCK is the owner's question (batch A6's
  S1: a scored slice). (7) An Aura's lock that ends itself (Heliod's Punishment's task counters)
  reads the Aura's full stay: HIGH. (8) Varchild, Betrayer of Kjeldor's and Immortal Obligation's
  opposing locks are typed `SelfRef` by phase (weight 0). (9) Kenrith's Transformation's 3/3 body is
  read by no family.
- **The mill events' follow-ups** (2026-12-18; ADR-0070's amendment "the mill events"). (1) A
  mill's WORTH (M3): your mill as graveyard fill for your readers, their mill as a deck-out
  clock; a measurement plan checked first. (2) X, counted amounts, half a library and
  replacements (M2): unsized now (nonland 23 + 8 + 6 + 2 cards). (3) `other_families` reads the
  registry at call time: each new family changes the boost, trick and ambush populations (taps:
  four cards; mill: Kagha, Shadow Archdruid); K.trig has no hand-valued card in the snapshot.
  (4) The library cap (CR 701.17b) for large mills. (5) `reads.mill_reaches_you` misses a
  miller the event names with no target chosen (Mesmeric Orb's "that permanent's
  controller", the recipient `ParentTargetController`; a targeted spell's controller reads
  theirs): read by `need_reads`, `lanes.card_advantage`,
  `lanes.counters_voltron` and `_tuner.curve_cap`, so a fix is a scored slice; the mill link
  reads it as unsized (EVENT_PLAYER). (6) "Repeat this process" (Grindstone, Sphinx's
  Tutelage, Grist) and "any number of target players" (Tinybones Joins Up) are read as one
  pass and one library: floors.
- **Quick pass Q1's left-outs** (2026-12-19; ADR-0070's amendment "the quick pass: the one condition value"). Offers 1, 2 and 6 as decided (G274: whose-turn statics IN at 0.7, weighed arms OUT, `WasCast` OUT); the 37 + 25 + 17 + 5 + 4 lifted-still-unsized links (Q1.1 to Q1.5) wait for their own words' batches.
- **Quick pass Q1's review round (G291)** (2026-12-19; ADR-0070's amendment "the quick pass: the one
  condition value", "THE REVIEW'S SEVEN KINDS"). Open, each its own slice: (a) a CREATURE-TYPE match's
  row: the 13 cards and Nalia de'Arnise (a full party) left OUT with `quick_pass.TYPE_MATCH` read at decision 77's narrowed share, not 0.7;
  (b) a HIGH THRESHOLD's reading (the bar is 7, a stated choice, `threshold_at_least` in the table's
  `out` block): the 10 cards and Jetmir's nine-creature link with `HIGH_THRESHOLD` (Sarek, Federation
  Ambassador's "three or more cards this way" is OUT by G296.1, with `EARLIER_AMOUNT`; Nalia de'Arnise's
  full party is OUT by G296.2 with `TYPE_MATCH`; Coralhelm Commander's level condition is a counter
  minimum and stays IN, G296.3); (c) an
  OPPONENT'S STATE (poison, life, graveyard, the count of players, a presence filter an opponent
  controls): the 7 cards OUT; the REMOVAL number reads such a condition at 0.7 today
  (`Board.conditional`), the same fault, its own matter; (d) the `WasCast` tag keeps out three links
  whose condition is ANOTHER creature's cast or entry (Celes, Kotis, Rapid Augmenter): own-board
  conditions the tag cannot tell apart; (e) a RITUAL link has no `condition` field, so no `out` kind
  can reach it (only the counted word, `mana_use.RITUAL_COUNTED`); (f) a card with a SIZED and a QUICK
  self-protection part reads them apart (summed, not joint; no played card has both);
  (g) `arrivals_impact._ORDER` and `_worst` rank no `quick pass` (the arrivals batch adds it before any
  quick figure reaches that family); `blink_impact`, `mill_impact` and `tap_impact` rank it worst since
  this round, `uncounterable_impact._ORDER` (not in this tree) takes it at the p4-ward merge (G289).
- **Quick pass Q0's left-outs** (2026-12-19; ADR-0073's amendment "the quick pass: the status
  and the no-value list's new kinds"). (1) The Z design's (f) rows: 109 reasons left unsized with
  their words (`triage-z.tsv` kind f). (3) Flash on a noncreature card or
  back face stays open (decision 78: 39 cards alone, 0.208%). (4) E rule 6 (keyword rows on a
  back face or an unread body, Crew, */* statics, back-face Flash and Ward rows to their body's Z
  word); the draws "put onto the battlefield" word (Green Sun's Zenith); the presence haste words;
  a static adding a TYPE to itself (Awakened Skyclave, Phoenix Fleet Airship); time counters with
  no keyword as fuel (As Foretold); a choice inside a replacement with more (read ahead's
  `Choose`+`PutCounter`); a test card for `RULED_COUNTERS` with a reader. (5) From the
  review's round (G281): a repeating counter trigger needs a rate (65 cards hold the `REPEATS_UNREAD` word; four of them, Zack Fair, Dockworker Drone, Clamor Shaman and Scholar of New Horizons, are one-shots that enter with a counter and must get their zero answer back; narrow the zero answer's search allowance to the found card; Gwenna's test passes without the every-effect-linked rule: pin a card that needs it);
  specialized faces' abilities have no rows (`Specialize` is open again); `_sorted_out` should
  require that the other family is the one that counts the text (a draw link beside the body
  family's unread body drops it).

- **The tap events' follow-ups** (2026-12-18, the count of taps; ADR-0070's amendment "the count
  of taps"). (1) Control-change Auras (Tractor Beam, Kitnap): their `ChangeController` is read by
  no family. (2) Three parse gaps for the correction layer (`misparsed_shapes` with a
  `retirement_canary`): Snaremaster Sprite's "it" with no object; Aurelia's Fury's "each creature
  dealt damage this way" typed as all creatures; Topplegeist's and Reservoir Kraken's side
  (`ScopedPlayer`, any opponent). (3) Juvenile Mist Dragon's and Hapatra, the Desert Frost's "for each
  opponent" are typed as a target player (reads one board). (4) The worth of a tap event (plan
  value), a sorcery-speed tap's among it (it cannot stop an attack; counted as any other now). (5) Noncreature taps
  and opposing noncreature arrivals. (6) Granted taps (Web-Shooters). (7) An Aura's lock with no
  tap of its own (Watery Grasp) and the statics that keep a group down (Meekstone, Intruder Alarm):
  whether the permanent is tapped is not recorded.
  (8) A card's OWN stun counters (G232 3(a): built as no link) are a candidate for the no-value
  list's "restrictions on the card itself". (9) The fix round's faults left standing (2026-12-18, the
  review's section A): `targeted=True` on a bearer tap of a Permanent filter (Marooned, Tamiyo's
  Compleation) is not read; TURNABOUT ("the chosen type" is a card type, phase types it as a chosen
  creature type: 0.046 for about 1.5) needs a correction-layer slice (`misparsed_shapes`, with its
  `retirement_canary`) and its own scored slice, as it changes every lane; TEFERI, WHO SLOWS THE
  SUNSET's tap is typed on its artifact target alone (`TargetOnly` plus `ParentTarget`: the creature
  and land targets are not in the tree), so its creature tap is not read (the same correction
  layer); Marooned's optional tap is read
  at the Aura's full stay; a trigger's own constraint ("attacks alone") with a unit `condition`
  that `terms.conditional` does not read now reads unconditional (Strategic Intervention): check
  against the measured rate when that trigger is next opened. (10) The verification's leftovers
  (2026-12-18): Crashing Wave's distributed stun counters on tapped creatures read nothing, with no
  word (a silent zero); `tap_impact._tapped` applies the original link's condition, not the chosen
  reading's as `life_impact` does (`chance(reading)`): a gate-held link whose repeat reading wins
  would drop the condition value (no played card now); a lock under a condition (Winter's Rest,
  Fall from Favor, Tangle Kelp, Venarian Gold) is unsized (`CONDITIONAL_LOCK`) until an input says
  how often such a condition holds; the lock branch of `tap_impact.zero_word` never reads which side
  the bearer is on (Cocoon, an Aura for your own creature, reads 0 only by the condition's word).
- **The flash line where a number already moves with it (G229.1)** (2026-12-18, the flash ambush).
  Noncreature removal at instant speed and the counter as a flash creature enters (limited): at most
  about 37 cards; a slice of its own (a census with `_at_instant_speed`'s flash arm and
  `CounteringLink.flash` forced off, on limited and Brawl; TS1's placement on the Flash row). Until
  then their Flash rows read the ambush's `NONCREATURE` / `COUNTED_KILL` / `COUNTER_LINK` words.
- **Found by the review of the small families' first half** (2026-12-22): (1) Vanish into Eternity's creature kills are each the dearer cast (.60 on limited and .39 on Brawl by the arrival's rows at six mana, where the removal number reads a three-mana kill's .725 / .546): the fault is the removal number's own; the raise stays open until it reads the cast by its target. (2) Misfiled under the learned kind `CastFromZone` (none in limited's pool, about .004% of Brawl's play): Repeated Reverberation (a copy), Nahiri's Lithoforming (extra land plays), Arlinn, the Pack's Hope and Cherished Hatchling (other spells as though they had flash). (3) "Copy it, you may cast the copy" carries `CopySpell` AND `CastFromZone` on one line (Arcane Bombardment, .003% of limited's play): one effect learned twice; mend before the refit. (4) A modal flash creature whose one mode counters (Ertai Resurrected, Fangkeeper's Familiar, Wesley Crusher, Subcommander T'Pol) has no ambush reading: its flash serves the other modes too.
- **The small families' lines still open** (2026-12-22, the amendment "the small families' open lines"): a card found by name
  (how many copies are left), Lander tokens and cuts under an opponent's state (both wait for a count: `drafts/plan-counts-small-families.md`), plans
  at their Nth counter, a delayed or found mana, the else arm; since the amendment "a return of what was chosen, and one card under a bound": a put bounded by
  the life gained this turn (Moseo), the second and later cards of a wide bounded return. Each reading by play is in the
  work order `drafts/work-order-small-families.md`, section 5 (outside the repo). Since the amendment "a quality, and a counter held in play":
  a quality with no share (instants, abilities, multicoloured, everything), a colour chosen for a turn (Cartel Aristocrat, Mondo Gecko, Pippin),
  a counter on a spell aimed at yours (Fugitive Droid, Siren Stormtamer), one that turning up brings (Kheru Spellsnatcher).
- **Found by the review of "a return of what was chosen, and one card under a bound"** (2026-12-22; the figures are the review's):
  - `arrivals(card, board)` called directly adds both arms of Dewdrop Cure's gift "instead" (.487 + .341); the registry's path reads .487.
  - Run Away Together's and Aether Tradewinds' forced part of your own reads as a choice ("yours, if aimed at your own"), though it always comes with theirs.
  - Alesha, Who Laughs at Fate is read LOW: her own attack puts a counter on her before the end step, so her first bound is 3 (.265 / .178 by hand against .206 / .138).
  - Raise the Past is read LOW by about a third: one card under its bound, where a graveyard that holds one holds more (an estimate).
  - Two mutations no card shows (no card of the pool moves under either, so no test): the repeat cap's bound share read from your graveyard for an opponent's, and `_own_bound` without its "Source" test.
- **A quality, and a counter held in play: what the two readings leave** (2026-12-22, the review of that slice): (1) the answers' own
  colours are unread: row S2.1 reads one in five, where removal by play weight (limited's 300 most played; a two-coloured card in
  both) is black .28, red .27, white .19, blue .15, green .13, and the ladder's 150 are black .33, white .30, red .19, blue .12,
  colourless .08, green .07: LOW for black, HIGH for green and blue (the review's count, `impact/small-families-2/review/colours.py`,
  outside the repo; provisional). (2) A channel counter (Mirrorshell Crab, Ghost-Lit Warder) is read at cast + use, not at the
  channel's own cost. (3) CR 702.16c and 702.16d are unread (your own Auras and Equipment of the colour): a small HIGH.
- **The ambush's life kept overlaps a future one-shot protection or ability one-turn boost number**
  (M-F check change 7: 13 / 30 MAIN card-sets): when either lands, read those cards' parts apart.
  (Slice P3a sizes instants only: no flash creature is in its row; the overlap waits for the
  triggered saves.)
- **Small boosts: what slice words-3 left** (2026-12-24, ADR-0070's amendment "small boosts beside
  another effect"): a price of mana, life or cards of a kind on a trigger that buys a boost alone
  keeps its word (Skyline Scout, Kate Stewart, Arrogant Poet); "sometimes" is one step for every kind
  of permanent given up; a
  tapped price of a kind or of artifacts has no count of what is there (Guild Summit's Gates, Yotia
  Declares War); a pump beside a prevention (Enshrouding Mist) keeps its row and its prevention is
  silent.
  May wait, from its review: a tap asked as a COST has no drawback while the same tap as an
  instruction has one (Sunshot Militia); a boost that comes with a tap is counted with nobody to
  tap, a little high (Orphans of the Wheat); an artifact given up with an empty hand has no figure
  and no word (Reckless Detective); a soft counter's tax that counts your graveyard is carried from
  the soft counters, the graveyard unread (Swallowed by Leviathan); a group's pump is read on an
  average creature (Kor, Cause of Vengeance).
- **"Can't be countered" and ward: what slice P4/P5 left** (2026-12-19, ADR-0070's amendment
  "can't be countered" by the countered share; ward by the direct figure): ward's deterrence
  (unread, the number reads low); opposing counter supply on Brawl and Commander from Brawl
  lists (carried, decision 86); every counter phase types that
  `card_countering_links` misses; Reprieve's return of a spell and
  Time Stop's end of turn, read by no link; a quick-pass status switch for P5's input (one
  definition, `protection_impact.WARD_STATUS`, once main holds one); a back-face "can't be countered" and a colour group
  (Allosaurus Shepherd, Destiny Spinner); a creature whose body reads unread (Famished
  Worldsire, Harmonious Grovestrider, Zoanthrope) keeps its ward at 0 with the body's word.
- **The one-shot saves: what slice P3a left** (2026-12-19, ADR-0070's amendment "one-shot
  protection instants"; `links/save_impact.py`). Row ONE (44 played nonland cards, 0.53%) is
  sized; the rest of M-P3's census reads 0 with a truer word. (1) M-P3b, own-turn casts: 24.8% of
  ONE's seen copies are cast on your own attack and read 0 (44.6% of those casts had no
  comparator): a comparator that does not match on the attack itself (the trick's own_attack
  design); it raises every ONE card's figure. (2) M-P3c, a removal frame with an attack (6.0% of
  seen copies, 34.5% out): a relaxed attack key to bring the out share under 30%. (3) The group
  saves (19 cards, 0.37%; Heroic Intervention) read ONE creature's figure (row B9.9, LOW): a larger
  sample or the sweep frame measured for groups; a save of PART of your creatures (Inspiring Call, Silkguard,
  Veil of Summer and four more) stays unread. (4) The activated saves are read by
  the turns their mana is there since batch B9 (the amendment "saves an ability brings"); what it
  left: a save paid in LIFE or by a card of a kind (Adanto Vanguard, Soul of Windgrace;
  `save_impact.GIVES_UP`; the others are row B9.7's, and the removal number's own creatures given up
  go at a sacrifice outlet's pace, ten times the save's), a pick among ATTACKING creatures
  (`NARROWED`: Old Hob, Ulrich's Kindred: used on your own turn, a window not read; Ulrich's link
  drops its "Wolf or Werewolf"), the power a save gives with it (the boost number's
  `ability_boost_impact`: "protection: its own slice"), a condition that asks for the keyword
  itself (Odric, Lunarch Marshal: NOTHING, `save_impact.ASKS_KEYWORD`). (5) The modal saves
  (23 cards, 0.28%) read their mode as an instant of its own (row B9.8, HIGH): `u_mana_spent`
  names a tier or an overload per cast; a per-mode read needs that split measured. (6) An aftermath card's cast timing still reads both
  halves' mana value together (CR 709.4, 702.127a; Commit // Memory reads ten mana): the 27 aftermath cards. A split card's
  halves read their own since `left-numbers-1`.
  (7) An instant // land card (Revitalizing Repast, Sejiri Shelter) reads its cell as is: a copy
  played as a land reads never cast (low, G249.1).
- **Presence credits a flash creature that blocked and died the turn it arrived a stay it never had**
  (M-F check change 10: generic arrival x stay; FDN 0.109 trap copies per seen): presence's slice.
- **Two ambush corners no card tests**: `ambush_impact.STAR_BODY` (no legal flash creature has a star
  body) and a back face's own Flash row (King T'Challa // Black Panther reads its front only): pin a
  card when one appears, or delete the branch.

- **Two leave words no played card reaches** (2026-12-18, the blink events' integration).
  Since the count of blinks reads every blink of your own permanents and every self-return to
  hand, `families.A_BLINK` ("a blink (no number yet)") and `families.BACK_TO_HAND` carry 0 rows
  on the played pool (`impact/blink-events/integration/count.txt`), and the leave-words plan's
  mutation m1 (no blink word) no longer fails a test. Check the whole pool: delete the two
  branches of `_leave_left` if nothing reaches them, or pin each with a card that does.
- **The silent kinds, by play on limited (`answers`; the amendment "silent clauses", 2026-12-22)**: what the events
  family does not read beside another link: an extra land play, "can't attack" or "must attack" for a turn (the tree
  does not say whose creature), a rider hung outside its condition (Arrow Storm), kinds with no IN row (`Unsuspect`,
  `ChangeSpeed`, damage by toughness, other cards' abilities or a replacement handed out: under 0.1%); a
  card put into a hand (0.45%) and a later cast (0.22%) for the draws; a made token's own ability and its counters
  (0.56%) for the bodies. TWO EFFECTS OF ONE KIND in a line are told apart by nothing yet, but for the card's own
  return beside other cards' (`answers.BESIDE_ITS_OWN`): of 168 units of limited where one figure answers for two, 37
  were judged wrong, of which 28 say now what is unread and 9 do not; 6 of the 9 are on cards that count as read (.03% of
  play; all in `impact/mend-counts-e/twice.tsv`, judged), so each figure should say WHICH effect it
  reads; a made token's own static is not typed (Synapse Necromage).
  A MADE TOKEN'S OWN STATIC is a miss (Synapse Necromage reads as READ, its Fungus tokens' "can't block" unread):
  `answers.typed` takes a line's effects, statics and handed-out bodies, never the `static_abilities` of a `Token`
  effect node, where the shape can be seen; the body number ignores it too. About 25 cards on limited print a
  restriction on a token they make (can't block, can't be blocked and kin), more print an ability on it: type each as
  `Token/<mode>` with a row of the table saying whether the body number reads it, and score the meter's fall.
- **`proof-kit coverage --against` sorts both sides with the head's code** (found by the review of
  the leave-words slice, 2026-12-18). `_proof_kit/coverage.py` classes the baseline's rows with
  the tree it runs from, so a slice that changes only the classing code (a no-value rule, a
  type rule, a keyword row joining its trigger) prints too few class moves: leave-words printed
  12 nonland cards (0.27%) where the move against main's classes is 25 (0.35%); earlier merges
  that changed only the classing may have under-printed too. Each side should be classed by its
  own code (the baseline keeps its classes at dump time). Also: `_only_the_move`'s parked check
  has no test (a mutation removing it survives; it affects 0 units today).
- **The leave links no number counts, after the leave words (ADR-0073's amendment "the leave
  words"; the plan `~/mtg/tuner-work/cause-graph/drafts/plan-leave-uncounted.md`, its slices
  L4 to L7).** Each link now says what it is; what is left: blinks, 86 cards 0.94% (the
  owner's decision 64: sized first as events, permanents of yours re-entered per seen copy;
  slice L5, its own work order; the self-bounce re-use of the Dragonstorms, 17 cards, may
  ride it); a narrowing by mana value the noncreature supply cannot read (Brotherhood's
  End, Molten Collapse, Witherbloom Command: 11 cards 0.15%, L4, a measurement planned and
  checked first); lands and artifacts given up as an effect (Scapeshift, Genesis Device:
  the mana number's `lands_lost` for an own trigger's land, design A4, L6); copy tokens'
  bodies (Chrome Dome, Splinter Twin: L7). Misreads found by the census, each a shape for
  its fixer: Variable Solutions' "each opponent sacrifices an artifact" built `whose`
  yours; Questing Beast's "target planeswalker that player controls" built `whose` either;
  Etching of Kumano's "exile it instead" built `whose` self and read as removal (yours
  0.822).
- **The back face's numbers should read when it arrives** (the owner's decision 62): since
  batch BB the BODY on the back reads it (`links/back_face.py`, `data/back_faces.json`: the
  counted share of turns the card stands turned over, by what turns it), and since the
  slice `back-lines` every family's lines of both faces (`links/faces.py`). Left: (a) `impact`
  itself, which the tuner reads, still takes a back's ability once, on the turn after the
  front's mana value (`impact.transformed_once`): a scored slice; a second cast and "can't be
  countered" read the card whole; a modal back (The Ringhart Crest) at its own cost; (b)
  Exdeath and Sage of Ancient Lore of batch BB, disturb, and the 74 backs nobody counted
  (`impact/counts3-e/opened.tsv`, by kind; ADR-0070's amendment "backs counted on their own
  card"): the uses of a LAND BEHIND are read once a coming, LOW (the review's three, a cast copy: Grasping
  Shadows draws .79 for .21 read, Thousand Moons Smithy makes .59 tokens for .19, Treasure Map gives .73 cards for .28); the mana that turns a noncreature (Tarrian's Journal, Matzalantli, every
  crafted artifact) is on no line; a praetor's or a god's second entering reads no line; the fights Vorinclex's chapter III
  hands out are read once a coming and not at III's counted share (.133 a game for .12 in the games: two
  faults that cancel; `DeathLink.chapter` is 0 on an ability a chapter grants); (c) the removal number's own loss of a Saga creature on the back (Jecht,
  Crystal Fragments) beside a stay that holds its end; (d) settled by `left-numbers-2`: each counted
  card reads its own share; (e) the turning's mana charged. The transform line itself is
  N7 because its worth is the back face's, whose abilities have rows of their own (Fable's
  chapter III, Sheoldred's and Vorinclex's activations, the flips: 44 played cards,
  0.66%). Three keep the word because their unit has a payoff of its own beside the turn
  (The Great Work, The Great Synthesis's parked clause, Shiva's tap).
- **A card ending its own stay: its other numbers assume a full stay** (the owner's decision
  63): the card's own end is N1, a restriction on the card itself (Static Prison, Mystic
  Remora, Parallax Wave, Necromancy, Underworld Breach, the disturb backs), but its other units' numbers read the whole stay the board
  gives; they should read the shortened one. Three keep the word because their unit's
  payoff, beside the sacrifice, has no link (Death to Our Enemies' damage, Construct a
  Cosmic Cube's turn, Ominous Lockbox's copy; Preponderant Pearl's conjure is read since
  ADR-0070's amendment "the digital draws").
- **The count of blinks: what its slice left (ADR-0070's amendment "the count of blinks").** (1) The
  `another` fact: `deaths._NOT_NARROWING` drops it, so a creature's repeating blink of "another"
  creature counts itself (Soulherder, Thassa); a scored slice, since it moves the need pages. (2)
  Glorious Protector's and Idris's own-side until-leaves exile reads as your loss in the removal
  number; move it here in a scored slice. (3) Rebound's second cast (Ephemerate, CR 702.88a). (4) The
  worth of a re-entry (its permanent's enter abilities).

- **The scoring runs' removal-floor line reads the deck BEFORE its swaps, at each commit's own code** (`precon-score`, the saved scorecard rows): the line says "base run X, this run Y": the base commit's and this commit's reading of the same original deck, not the deck with its swaps applied. A line for the tuned deck needs the tune to return its post-swap rows (a `_tuner/` change, so not the scoring tool's).

- **The Arena-pool gate calls a card "not legal" that an Arena-only format's own key calls legal** (the owner, 2026-12-18: Competitive Brawl has basically no bans, only a few cards banned as commanders). Minamo, School at Water's Edge: MTGJSON's `competitivebrawl`, `brawl`, `historic` and `timeless` keys all say `legal`, the local bulk (2026-11-17) holds no Arena printing of it (`games`: mtgo, paper; `arena_available` False), and `Format.legality` returns `not_legal` for `competitive_brawl` and `historic_brawl`: `legality-audit` then dropped two of the most-played Competitive Brawl lists (Teferi, Time Raveler; Glarb, Calamity's Augur) from the Brawl scoring set. For a format played only on Arena, `legal` under its own key already means the card is on Arena: either the gate should not override that key, or it should warn that the bulk is older than the card's Arena release. Check how many cards are `legal` under an Arena-only key and `arena_available` False in a fresh bulk before choosing; a bulk refresh changes the data stamp every baseline carries, so it goes between slices.
- **A merge gate fast path when a slice touches nothing the dump reads.** `proof-kit gate`
  dumps the whole pool (about twenty minutes) even for a slice that changes only docs, tools
  or tests (the slice kit's own slice: nothing under `_analysis/`, `_card_ir/`, `_tuner/` or
  `_proof_kit/`). A gate that sees the head's `mtg-utils/src` tree hash equal to a registered
  baseline's, or the diff touching only paths the workers do not read, could skip the dump and
  run CI and the coverage rows alone, saying so. Needs the set of paths a dump reads written
  down (the workers' imports) and a proof that the skip cannot hide a moved value; the
  coordinator's decision (ADR-0074).
- **Seventeen docstring lines in the links tests still show arithmetic from before the hold's level** (slice H's review, C): the comment sweep of the fix round marked the 164 `#` comment lines beside repinned values and left docstrings alone. A sweep of the docstrings beside a line carrying `repinned: hold's level (slice H)`: mark or recompute.
- **Brawl's game length is the data's upper bound, and the Brawl pins wait for their hand
  recomputation (ADR-0070's amendment "Brawl's game length from the data", slice L).**
  BRAWL reads 8.225 own turns (Historic Brawl's 14.725 cards seen less 6.5, no extra draws:
  an upper bound) and its arrival rows re-modelled at it. Open: (a) 355 existing Brawl pins
  in 51 test files moved and were not recomputed by hand in the slice
  (`~/mtg/tuner-work/cause-graph/impact/brawl-length/pins-table.tsv`, old pin beside the
  code's value); (b) only a turn-level source (the owner's logs, decision 36) can check the
  bound; (c) whether Competitive Brawl gets a board of its own (its figures are INFO in
  `board_length.json`) is the owner's.
- **The hold's level is fitted, and its Brawl and Commander pins wait for the repin (ADR-0070's
  amendment "The hold's level fitted to real play", slice H, built on slice L).** Each Brawl and
  Commander arrival row is slice L's times one factor per kind and mana value
  (`data/arrival.json`'s `level` block). Open: (a) the existing Brawl and Commander test values
  it moves are repinned by the coordinator (decision 45;
  `~/mtg/tuner-work/cause-graph/impact/brawl-hold/failing-tests.tsv`); (b) lands keep factor 1 (G214:
  their own rows, unfitted) until a land's own share is measured; (c) the factors mix a wrong hold,
  tutored copies and concessions (the level is likely high), and Commander's are a proxy
  (decision 33) until M4 re-models its rows at Playgroup's length and multiplies by the same
  stored factors; (d) the removal floor (2 a game) returns to the owner with the combined tune
  diffs of slices L and H (decision 46).

- **Nethroi, Apex of Death is sized on the whole creature supply (the arrivals number; the
  coordinator's G207, for the owner).** Its "total power 10 or less" bound has no typed form
  in phase's tree, so `arrivals` cannot refuse it without reading card text and it reads
  0.717 / 0.953 (limited / Commander), knowingly against the owner's rule that a narrowed
  supply the file does not measure is unsized. Fix: a recovery mark for the bound in the
  tree (its own slice; the card is played). Beside it: the whose-graveyard facts fix
  ("that player's" / "the defending player's" graveyard is one opponent's; "your graveyard"
  yours) moves the need lists of Ink-Eyes, Shark Shredder and Fire Lord Sozin as commanders:
  a SCORED slice; until it lands 23 cards read 0 with "the graveyard's owner unread".
- **The boost number for +1/+1 counters: what slice B1 left (ADR-0070's amendment "the
  boost number: +1/+1 counters").** `links/boost_impact.py` sizes 614 played cards (4.92% of
  nonland play weight), every part STATED (the band difference, decision 29) until M-G.
  Unsized by word (`impact/boost-number-b1/census.txt`): a conditional placement 179 cards
  (1.17%: the one condition value is not read for a placement; a scored choice), a counted
  boost 120 (0.79%), no band crossed 73 (0.55%: the step), a keyword counter 38 (0.41%: the
  keyword grants' slice), a doubling 22 (0.36%), X 45 (0.33%), an unread body 39 (0.28%: the
  body family's 0/0 kind), a narrowed pick 36 (0.18%: no board-weighted narrowed cell), a
  narrowing with no cell 17 (0.13%: attacking; artifacts and several types at once sized by B7a), each
  creature of yours entering with counters 13 (0.12%: your arrivals unread); a card that
  spends the counters it puts on itself 9 more (0.0095%, G210: the fix round). The odd
  offers were decided (G210: the amendment's list). Open: (a) a counter on the creature a
  trigger watched ("put a +1/+1 counter on it": The Great Henge) is decided at `c = 1`, but
  no link fact names the watched object, so `boost_impact._on_others` still reads `P(N >=
  1)` (6 to 16% under); (b) for the owner, a cross-family input: a creature's own "another"
  and group counts read the count GIVEN ONE OR MORE, a board known to hold the source is
  larger (size-biased), 15 to 50% under early (the review's section D, its own slice).
- **The proof kit: `cmp` has no `values` mode, and `land` writes no JSON.** `proof-kit cmp`
  compares pool, facts, lanes and needs; the family values (`values.jsonl.gz`) are compared
  by the verdict's FAMILY VALUES block and by DuckDB queries (docs/proof-kit.md, "The
  DuckDB tables"), not cell by cell with names. `land` prints its steps as `adopt.sh` did
  and saves no `land-<head>.json` beside the gate's. Neither blocks a gate.

- **The boost number for anthems and lasting keyword grants: what slice B2 left (ADR-0070's amendment "the boost number: anthems and lasting keyword grants").** `links/boost_impact.py` sizes 183 played cards (1.190% of nonland play weight), every part STATED. Unsized by word (`impact/boost-number-b2/census_compare.txt`): no cell for the narrowing 154 cards (1.129%: `IsChosenCreatureType`, `Attacking`, `Counters:GE:1` stay; the printed ones, `Type:Artifact`, `HasSupertype:Legendary` and kin, sized by B7a's re-cut of M-B0); a conditional static 47 (0.593%); a thin narrowed group 75 (0.294%; those thin only on own turns 1 and 2 sized by B7a); protection 20 (0.248%); a haste grant 22 (0.213%: the arrival attack needs the arriving creatures' power and kind, a measurement); a keyword with no column 25 (0.104%); a counted boost 26 (0.100%); an opponent's side 4 (0.057%); a lowering 5 (0.004%). Open: Toxrill, the Corrosive's opposing counted static reads `link_word`'s bare "anthem" (`boosts._lowers` misses a counted shrink with `power is None`); the anthems' creature-turns as `events` for plan value (none written).
- **Bestow and a loss of power: what batch B4c's first half left** (2026-12-22; ADR-0070's amendment "a bestowed casting, and a loss of power on their side"). Open: a bestowed boost by a count (Nyxborn Hydra, Glyph Elemental, Nighthowler: 0.075% of limited's play); a bestow cost of more than mana; Mindwhisker's threshold (no file holds the graveyard's size: with B8's high thresholds); a loss of power by a delayed trigger (`held` unread: the Tamiyos, Jace); several targets of one ability added (Blue Dragon); a static on itself by a count (Master's Councillors, Outcaster Greenblade, Gatebreaker Ram and six more, 0.10%); X amounts (0.11), a token's own boost (0.10), a granted ability's (0.09), Increment (0.09), an X number of counters (0.06), a doubling, both sides' creatures, a repeating trigger with no rate (0.05 each), the attached slice (0.04). Plain attached shrinks (Aether Meltdown, Chant of the Skifsang, Agoraphobia) are still unread. Bestow's 0 is LOW (MH3 players bestow Indebted Spirit in 45% and Triton Wavebreaker in 59% of casts; counts only).
- **What a card brings: what batch B4's first half left (ADR-0070's amendment "what a card brings").** Open: a Cursed Role (with the shrinks), a Young Hero Role (with the growth rule), a Virtuous Role; an X of Mutagens (Mutagen Man, Living Ooze); a die that decides the attach (Goblin Morningstar); a second Role on the same creature (CR 303.7a: Spellbook Vendor reads high); the rest of a Role's text (ward {1}, scry 1, 1 life lost); Become Brutes and Gylwain have no fixed Role figure (a Role put on the "it" of a spell's target is read since 2026-12-24); Cryptic Coat (no equip); the share of arrivals that pay for a paid first creature (Elven Bow, Valkyrie's Sword).
- **An Equipment is out half again as long as our stay says, an Aura little more than half as long** (2026-12-25; ADR-0070's amendment "a trigger handed to the creature it is on"). One stay by mana value for every artifact and enchantment: 2.4, 2.6, 2.4, 2.0, 1.3 own turns after the one it comes on (mana values 1 to 5); the counted Equipment 4.0, 3.9, 3.1, 3.2, 2.3 (3.2 million copies, `own_counts.json`'s stays). Every boost of an Equipment, and every trigger it hands on, stands on it, on every board. An Aura that makes its creature better goes the other way by the same yardstick (out at the end of its later own turns): 1.3, 1.3, 1.2, 1.1, 1.0 for mana values 1 to 5 (818,000 copies), where ours, its creature's, gives Sticky Fingers 2.3 and Security Bypass 2.0: too long, and its hits a turn too few (.51 to .73 of the count on the real stays, where an Equipment's are 1.45 to 1.64 of it). A stay of the kind's own from the same file, for both, and the rate of a hit in the same slice.
- **What a card hands to its bearer: left** (same amendment). (a) A hit reads the average creature's blocks: an Aura that makes its bearer hard to block (Sticky Fingers' menace, Fly, Security Bypass) reads LOW, .49 to .76 of its count. (b) "Whenever equipped creature attacks" on the card itself still waits under G73's count-once ceiling (`deaths.waits_for_its_carrier`): the same turns would answer it. (c) An amount the event brings: "that many counters" (Light of Promise, Sunbond) is read by nothing, "that much" mana and "that many" Treasures (Mark of Sakiko, The Reaver Cleaver) at ONE a hit, where a creature deals more: LOW. (d) The Sorcerer Role's scry (.37 to 1.29 a copy) and a Role on a creature just returned (Return Triumphant: .37 counters a copy) are read by nothing. (e) What an opponent pays to keep the bearer (Morgul-Knife Wound: 2 life at each upkeep it stays). (f) A condition of the handed-on trigger itself is read by no family (`how_often.of_its_bearer` gives such a trigger no event): "attacks alone" stays once a cast, HIGH (Voltaic Whip), and a one-turn boost under one is silent (Nerd Rage, Idolized). (g) Counts in `handed` that no number reads: Dire Blunderbuss's bites (.43 a copy; .11 removals read), the removal of Sunfire Torch and Spare Dagger beside their damage (`DeathLink` has no `given_event`), Morgul-Knife Wound, Trickster's Talisman, Summoner's Grimoire, Fly, Candlestick, Cement Shoes, Sage's Nouliths. (h) No equip is charged for a counter handed on (Astrologian's Planisphere, Glowcap Lantern): `boost_impact.equip_mana` is asked for statics and one-turn boosts alone (Red Mage's Rapier: -.84). (i) The Planisphere's "third card each turn" stands at the rate nobody counted (.1 a turn); `board_counts.json`'s `drawn` has it: .03 to .06 on own turns 4 to 7. (j) The readout prints a line's count beside a figure of another line of the card (Candlestick's "counted: 1.29 a copy" at its own Clue's draw).
- **The boost number for Auras and Equipment: what slice B3 left (ADR-0070's amendment "the boost number: Auras and Equipment").** `links/boost_impact.py` sizes 421 played cards a boost figure on each board (469 change; +147 covered, 0.85% of nonland play weight), every part STATED. Unsized by word (`impact/boost-number-b3/plan/scope.txt`): a haste grant 2 (0.458%); attaches a card whose statics change nothing 30 (0.228%); a creature or attached (bestow, reconfigure) 30 (0.221%); a counted boost 28 (0.198%); brings its own first creature 45 (0.185%); moves another Aura or Equipment 29 (0.163%); protection 20 (0.156%); a token's, unread 25 (0.151%); a shrink 16 (0.057%); a conditional static 9 (0.048%); attached to an opponent's creature 2 (0.005%). Open: a returning Aura (Rancor, Angelic Destiny: "return it to its owner's hand") has no link in any family, so its later casts are read by nothing and the design's word "a returning Aura" has no link to stand on (a return-to-hand link, then a second cast's worth); an Equipment that brings its own first creature (45 cards, 0.185%) waits for its carrier to be read (the entry "Left by the review of small fixes, part one" (a)); bestow and reconfigure (30, 0.221%) want a reading of which form a copy takes; B1's word `BEARER` still says "the attached slice" for counters put on an attached creature (3 cards, 0.011%); the equips (M-E) and the asked mana's carriers are stated.
- **B3's review, F1: an Aura cast with no creature of yours out reads nothing for that cast (ADR-0070's amendment "the boost number: Auras and Equipment").** 24% of a 1-mana Aura's casts on limited, 40% on Commander (7% and 23% at 3 mana): `P1(t)` is 0 for that cast, and in play the Aura is held (CR 303.4a: an Aura spell requires a target), so the held copy's later cast is never read: an under-read, largest for the cheapest Auras. The fix: the cast moves to the first turn with a creature of yours. Disclosed, not rebuilt (the coordinator's ruling G217; the work order's hand values were made for the current formula).
- **B3's review, F2: an Equipment that arrives with no creature of yours pays no first equip.** Its later turns with a creature are counted, so the equips' mana is under-charged a little (about a fifth of a 1-drop's limited arrivals). The fix: a first equip on the first turn with a creature, not on the arrival turn. Disclosed (G217).
- **B3's review, F3: the equip cost is the printed one.** A cost reduction the card carries (Dragonfire Blade's equip) is unread, and "Equip commander {3}" (Commander's Plate, the cheapest taken) is read on your average creature, not on the commander it names. The fix: the equip cost's own reduction, and "Equip commander" read on the commander. Disclosed (G217).
- **B3's review, F4: Maddening Hex (an enchant-player Aura) carries a boost attach link.** A Curse's attach is not a creature boost: the link family's fault, slice B0's (`links/boosts.py`); an Aura that enchants a player should carry no boost attach link. Minor.
- **One-turn boosts: what slice B6 left** (ADR-0070's amendment "one-turn boosts the runs left out"). A fixed raise of EVERY creature
  of yours reads rows counted on such spells since 2026-12-24 (`trick_impact._of_all`): open there, the life points LOW by .5 to 1.1 a
  cast beside the comparison with the card held (it asks a reading for every pump at once), +1 power and +5 to +9 (none counted), a
  modal spell's mode (none counted), infect's poison, the lifelink of every attacker. Still one creature's row, times
  a reach that comes to one on limited (`Board.your_creatures` x `attack_rate`, 0.88): a two-target pump, "each other creature",
  toughness alone, an X or counted raise of all. Unsized with their words: a boost paid for each time out of a stock, a choice of keywords (Butcher
  of the Horde), modes of one step's trigger on two targets (Ferocification), "attacking creatures" as an ability's group (Painter's
  Studio), a kind of creature (Vampiric Fury, Return of the Wildspeaker), heroic and "when you cast this spell" (Anax and Cymede,
  Decimator of the Provinces), a bare lifelink (Azorius Charm). Not begun: enlist, a one-turn base
  power and toughness, a one-turn reach (`drafts/work-order-one-turn-boosts.md`, "the other half").
- **A trigger that needs N attackers** (G456 (b), for B8): "whenever you attack with eight or more creatures" (Champions from Beyond)
  reads decision 80's 0.7; the board's own spread can answer the chance of N creatures.
- **Narrowed boosts, what the review left (batch B8d; ADR-0070's amendment "narrowed boosts and counted conditions").** (a) "Solved" is dropped from a Case's trigger: a `misparsed_shapes` row that writes phase's `IsSolved` condition on it, with its canary (not built; checked on Case of the Trampled Garden alone; until then `boost_impact.SOLVED_WORD`). (b) Landroval's `AttackersDeclaredCount` GE 2 reads 0.7 where the count is 0.31 to 0.46 (0.175 would be about 0.11). (c) Elder Cathar's plain arm counts the dead Cathar as a possible target (0.879; by hand 0.710; on the base too). (d) Energy (ADR-0070's amendment "energy pays a card's own uses"): triggers outside the boosts that ask it are still read as paid (Cyclops Superconductor, Aether Chaser, Aether Swooper, Robobrain, Aetherstorm Roc); "pay X {E}"; Inventor's Axe's equip mirrors the attachment and reads no use count; Galvanic Discharge, Harnessed Lightning and Wheel of Potential's removal is unread (slice removal-leftovers); energy given by a count is neither paid nor left to learn (but the two entering readings, G557); Consulate Turret pays itself every fourth turn and reads nothing; energy left over is not filed for Aetherworks Marvel, Confiscation Coup, Demon of Dark Schemes, Jolted Awake, Lightning Runner and Razorfield Ripper, and Conversion Apparatus, Nissa, Worldsoul Speaker and Primal Prayers are read to spend more than their own energy. (e) Rooms: Hospital Room reads 1.04 where Leader's Talent's same line reads 2.45 (suspected: the door is timed at both halves' mana value; not confirmed).
  With it (G503 (1)): a save paid by giving something up is paid as often as the save is used. The refit's column
  "permanents you pay" reads the SAVE's uses (Vanguard of the Rose 0.084, not the removal number's 0.863): add a
  figure "yours: paid for a save" (creatures and lands apart from cards), which `columns.py` can take.
- **The boost number for one-turn boosts: what slice B4 left** (ADR-0070's amendment "the boost number: one-turn boosts"). `links/trick_impact.py` sizes 42 played cards (0.121%), every part STATED, from M-T. Unsized by word: the amendment's census. Open: ability-delivered one-turn boosts (692 cards, 3.776%: Elspeth, Storm Slayer, Craterhoof Behemoth; activated pumps and attack triggers, a measurement of their own); pump-alls (40, 0.180%: the board size); the kept creatures' worth (offer 1: the protection number's kept-stay method); a one-turn pump beside a cost link (Aerial Boost, convoke; Become Immense, delve: both IN the run, R2 and R1) or any other family's link reads 0 (`NOT_ALONE`) because the cost family links them now, an under-read (the other reading: leave the cost family out of `_other_families`); Stolen Vitality (a misparsed-shape row for the turn condition phase drops, then re-read: by R-a it is R1 3-4, not R2 evasion) and Ashnod's Intervention (its granted return-to-hand trigger is read by nothing); the run's per-seen figures are STATED until a measurement of multi-cast turns. UPDATE (quick pass Q2): the pump-alls (unnarrowed, of all your creatures) and the ability-delivered triggers are read by Q2; the rest stand.
- **The boost links: what slice B0 left (ADR-0070's amendment "the boost links").**
  `links/boosts.py` gives the five boost classes facts; B1 numbers +1/+1 counters (the
  entry below), B2 numbers anthems and lasting keyword grants and B3 Auras and Equipment (the entries below). Left: PARKED BOOSTS, 35 played cards (0.19% of nonland play weight; 2 in
  the five classes: Ecstatic Beauty, Shivan Sand-Mage) read "boost: parked clause": each
  wants a `misparsed_shapes` row or a recovery mark, never a text read. `crosswalk
  .object_recipient` reads a replacement's `SelfRef` as the entering object only for the
  `ChangeZone` event; a `Moved` one over a filter (Rhythm of the Wild's riot) reads
  "self": the link reads it locally; the shared fix moves the lanes' reads (a scored
  slice). `deaths._narrowing` drops `Another` (the link's `others` carries it). A granted
  ability's growth is read for `PutCounter` and `Pump` on its holder only. RASHEL, Fist of
  Torm's exalted granted to Auras still boosts your lone attacker (CR 702.83a): it wants a
  one-turn keyword link (`who=group`, the Auras), not "lands on no creature" (weight about
  0). The parked cards worth a tree fix by weight: Turntimber Symbiosis (0.054%) and, as
  one shape, the Adversary cycle's "pay any number of times" (Intrepid, Bloodthirsty and
  Primal, 0.033% together). Shared reads extended here:
  `crosswalk.generic_effect_boosts(raises_only=False)`, `crosswalk.counter_pt`; the fix
  round's `crosswalk.in_delayed_trigger` and `crosswalk.chosen_target(any_side=True)`; a
  creature attacking you is read as another player's in the links only (`boosts._recipient`):
  in `crosswalk._event_object` it moves Crown of Doom's lane and the death family's facts on
  7 cards (Circle of Flame, Barbed Foliage), a scored slice. Open after
  the fix round (the amendment's "Before anything reads this number"): A TOKEN'S BOOST, 26
  played cards (0.15%) read "boost: a token's, unread" until the token's text is read from
  the known-tokens data (Royal Treatment, Monstrous Rage, Blacksmith's Talent); HELD: 6
  perpetual cards read `lasting` (Unbreakable Remnant: `Permanent` beside an
  `Unimplemented` perpetual marker) and about 10 cards whose text states a duration still
  hold a `lasting` link, by card (`impact/boost-links-b0/fix-round/residual-lasting.txt`);
  WHO: Thieving Skydiver's "attach it to this creature" (phase's `Attach` target
  `ParentTarget`: a `misparsed_shapes` row), Bristly Bill, Spine Sower's doubling on each
  creature you control read as one creature; LEFT OUT: Broadcast Takeover's haste on
  artifacts reads "lands on no creature" (`reads.filter_can_name_creature`).
- **The boost number on narrowed groups a card prints: what slice B7a left** (ADR-0070's
  amendment "the boost number: narrowed groups a card prints"). Still `NO_CELL`: combat and
  turn states (`Attacking`, `Tapped`, `EnteredThisTurn`: the attack share times the lasting
  worth, the quick-pass batch, G256); chosen types and colours (`IsChosenCreatureType`,
  `IsChosenColor`) and printed PICKS (`NARROWED_PICK`: P(M >= 1)), the quick-pass list
  (decision 74); "modified", counters and attachments (`Modified`, `Counters:GE:1`,
  `HasAttachment`: the replays record none on a creature, CR 700.9); named, distinct,
  shares-a-type; counted bounds (G246, B6). The itself term reads only the re-cut cells: a
  stored type lord without "other" keeps `E[N | N >= 1] s` (the work order's odd offer 1).
  `deaths.card_meets_narrowing(types=True)` is read by the boost number only: the death reads
  (`_takes_itself`, `_its_own_victim`) could read core types and `Either` arms too (moves death
  links: its own slice). Henrika, Infernal Seer: 'and/or' of three keywords parsed as two: correct in
  the correction layer (scored). Decision 77: the built-around share (Historic Brawl lists,
  `impact/narrowed-boosts/plan/brawl_shares.txt`) is plan value's.
  Also from the fix round's verification (2026-12-19): no test pins a double-strike grant to a
  group that does NOT require first strike (the full rent's branch); the difference of rents is
  negative on own turns 1 and 2 and is not clamped, as the rent itself is there.
- **The protection number for grants to others: what slice P2 left** (ADR-0070's amendment
  "the protection number: grants to others"). Unsized, with their words (links / cards /
  nonland play weight): ward on a grant 34 / 34 / 0.573%; qualities 35 / 22 / 0.241%; B2's
  `NO_CELL` narrowings 18 / 17 / 0.111% (B7a sizes the printed ones: 9 cards gain a figure); a conditional grant 10 / 8 / 0.067%; a back face
  7 / 6 / 0.056%; a grant no cause share reads (damage shields, umbra armor, regeneration; since batch B9b an Aura's printed umbra armor and a noncombat shield
  of your other creatures are read)
  22 / 22 / 0.057%; a grant to noncreature permanents 5 / 5 / 0.033%; B2's `THIN` 6 / 6 /
  0.011%; B3's `OWN_BEARER` 1; a spell's grant 1; a chosen creature's grant 1. A group's
  redirected answer is unbuilt. Champion's Helm and Shield of the Oversoul are sized though
  phase drops "as long as equipped creature is legendary" / "as long as enchanted creature is
  green" (0.006%, under 0.001%): a `misparsed_shapes` row for each is its own slice. Padeem,
  Consul of Innovation's word (`NONCREATURE_GRANT`, "a grant to noncreature permanents")
  misnames "Artifacts you control", which reaches artifact creatures (the real reason: a type
  group with no boost cell; Sterling Grove's "enchantments" likewise). The `CREATURES_ONLY`
  mark is set on every group, even "Creatures you control" (Asceticism). `_moves_on` belongs
  in `boosts.py`. Words
  with no snapshot card, untested: `THEIRS_GRANT`, B2's `THIN` and `GRANTED`, B3's
  `CREATURE_OR_ATTACHED`, `OPPONENTS_BEARER`, a token-unread static. `stock` and
  `arrival_rows` live in `arrivals_impact.py` and are read by `boost_impact.py` and
  `protection_impact.py` (both on the arrivals guard's readers list): a shared home for the
  two would let that list name only readers of the arrivals number.
- **The protection number for a body's own keyword: what slice P1 left** (ADR-0070's
  amendment of that title). Unsized, with their words (links / cards / nonland play weight):
  ward or a becomes-target counter 124 / 123 / 1.066% (waits for ward's own re-reading of
  M-P1's ward row, provisional and grain-sensitive, 0.075 to 0.173); a noncreature's protected
  stay 19 / 19 / 0.969% (needs M-P1's noncreature population as shares); protection or
  hexproof from a quality 55 / 43 / 0.349% (a colour on the card's own creature reads one answer in
  five, stated, row S2.1; a measured share needs the cause colours by cell; M-P1's
  `cause_colors_top` is pooled); an unread body 31 / 31 / 0.223%; a conditional self-grant
  31 / 29 / 0.207%; a face reached by transforming 9 / 9 / 0.116%. The shares by mana value
  band exist for cards only (`shares_by_mv`, no split, thin cells missing): a later reading.
  Your own targeting blocked by shroud is unpriced (`SHROUD_COST`).

- **The protection links: what slice P0 left (ADR-0070's amendment "the protection
  links").** `links.protection.card_protection_links` gives the facts, read by nothing but
  the coverage rows and the readout (no figure). Next (P1 numbers a body's own lasting keyword: the entry below):
  P2 (grants), P3a (one-shot instants on one chosen creature: done, the entry "The one-shot
  saves" below), P4 (can't be countered, after M-U). Left: the
  protection keywords a boost grants are routed here from the boosts family (its slice is
  in review on another branch; nothing of it is on this base): a test there must pin that
  each (card, unit, keyword) is priced by one family; perpetual protection (no read); a prevention shield of the card itself typed as a
  replacement (Cho-Manno) is not in the self arm; a "you cast" caster property reads as
  everyone's (Domri, Anarch of Bolas's "creature spells you cast this turn"); 8 links sit
  on a unit holding a parked clause (word "parked clause"), and 3 census cards build no
  link for a parked clause (Dauntless Bodyguard, Akiri, Fearless Voyager; Sarkhan, the
  Dragonspeaker builds one since the fix round); a blink's save (decision 9: slice P3's
  stated save) and a dies-then-return trigger (Kaya's Ghostform, Feign Death) build no
  protection link in this slice; a parked prevention phase reads as a save (Gideon of the Trials's
  "+1: prevent all damage target permanent would deal") is a pacifier, kept as
  `protective_saves` reads it.
  The fix round's faults by card (the amendment's "BEFORE ANYTHING READS THIS NUMBER"):
  phase drops a prevention's recipient or source (Surge of Salvation: "black and/or red
  sources ... to creatures you control"; Pack Leader: "to Dogs you control"; Moonmist:
  "by creatures other than Werewolves and Wolves"), each a `misparsed_shapes` row to
  write; a `spells` link's scope (Allosaurus Shepherd, Frenzied Baloth) and a non-mana
  activation cost (Koma, Cosmos Serpent) get fields with the slice that sizes them
  (G209); a required target as a condition (Kogla, the Titan Ape) is unread.

- **The count of noncreature removals: what its slice left (ADR-0070's amendment "the
  count of noncreature removals", with its fix round 1).** `noncreature_impact.permanents_removed`
  counts the opposing artifacts, enchantments, planeswalkers, battles and lands a card
  removes, in events by kind, on `data/noncreature_supply.json`; read by nothing but the
  coverage row. Next (the owner's decision of 2026-12-16): each kind's STATED worth,
  counted apart, and no tuner read until removal as a whole is decided after the body
  slices; a land's worth in mana (the design's A.2, with an opponent's land drop measured).
  THE HELD READING (ADR-0070's amendment "a noncreature removal is held for a target",
  with its fix round): on limited a timed single-target removal reads the held share from
  its arrival turn (measured, the run's section 8; a permanent's one-use ability carried,
  G195; a repeatable ability never held); on Brawl and Commander it is UNSIZED (G194:
  limited's 1 - H is its game length, no Commander timing) and the single-turn floor stays
  until a Commander board counts noncreature permanents over a game; left: the union of a
  planeswalker with an artifact or enchantment, any land and a subtype have no held union
  (the single-turn floor); an edict and a sweep keep the floor; the A/E creatures past a
  held union are the single-turn share scaled to what the held union leaves (stated); the
  A/E split of the held union is a stated priority; the arrival a(c) is a cast curve
  standing for the turn a copy can first be cast; a copy past own turn 8 reads turn 8's
  held share; a heroic trigger (Triton Cavalry) waits on the battlefield but reads the
  held share measured: its link carries no fact telling it from the card's own cast
  trigger (a `DeathLink` fact from `deaths._targets_the_card` would). A SECOND READER of the
  same missing fact since `read-tenth-D`: `impact._unrated_trigger` takes a heroic trigger for
  "when you cast this spell" and would add it to the card's other abilities (56 card-and-family
  rows over the whole pool; no figure moves today: none has a second link in the same family). Known wrong: the shared
  `deaths._narrowing` drops an `Or` arm's own narrowing (its fix moves 92 cards' links: a
  scored slice; the Or-arm hold, `DeathLink.arms_dropped`, keeps those kinds unsized
  here, a whole link where an arm names no core type: Cryoclasm, Sink into Stupor's
  alternative); several targets read as one (Decimate's best link); a modal "one or more"
  reads its best mode (Farewell); a repeating use's cap is the board's count at its last
  use; an "instead" on a repeating ability is not read through `upgrade_worths`; damage to
  a planeswalker reads the printed loyalty, not what is left of it, and
  no pump before a bite; a card's status
  is the worst over its links; `ae` holds artifact lands. Brawl and Commander read
  limited's share as a floor (one target among the opponents' boards, `1 - (1 - s)^n`)
  and no count (a sweep is unsized there) until engine games count opposing noncreature
  permanents. The design's slices A4 (payments and the card's own stay), A3 (a blink of
  your own) and A2 (a self-exile returned transformed) follow.
- **An instruction phase dropped cannot be added yet** (`rules-2c`). Our writer lays a field over a field; it has no way to hang a further instruction on a
  sentence phase cut short. Seven cards wait: Invasion of Regatha, Fire and Brimstone (a second damage), Crashing Wave (its stun counters), Surge of Zeal,
  Wojek Siren, Bathe in Light, Incite Hysteria (each other creature that shares a color). The forms stand in phase's own types.
- **All Suns' Dawn and Rogues' Gallery count a card for each of two colors** (stated, `rules-2c`): not whether the graveyard holds one of each, nor the
  colors of the deck they are in. Two faults that hide each other, to be mended together or not at all: `draw_impact._found` asks each of the five links for
  ONE card, never for a second, and `_amount` takes two colors where Rogues' Gallery's own decks play 2.91.
- **A later use that exiles what the use before it made** (Abyssal Harvester, `rules-2c`): the bodies count every token as if it stayed, about a sixth HIGH.
- **"Aura attached to a creature" behind "return" and "attach".** Phase drops what the Aura or the Equipment is on in Seedling Charm, Autumn-Tail,
  Crown of the Ages, Enchantment Alteration, Halvar and Simic Guildmage (`rules-2c`: read behind "destroy", which phase parks). No figure
  says how many Auras lie on lands or on creatures of yours: Savaen Elves, Pyramids and Miracle Worker stay unsized.
- **The price of a land entering tapped: what its three slices left (ADR-0070's amendments
  "the price of a land entering tapped", "a tapped land is priced as played, and a
  shock land pays its life" and "a tapped land's turn one is measured").** `mana_made`
  reads a land's tapped entry as played: a land that always enters tapped `-sum_t q(t) x
  as_played(t)`, a conditional kind with measured rows `-T_k x sum_t r_k(t) x a_k(t)` (the
  forced `-sum_t P(t)(1-u(t))use(t)` the ceiling), own turn 1 the measured turn-1 cell of
  its kind (carried: the hand mix measured, the spend rate from basic drops; an upper
  reading, and 97.8% of those drops had an untapped land in hand: a choice, not forced);
  `life_moved` counts a shock land's life (`-(life) x sum_t P(t) use(t)`); nothing reads
  either number. Known wrong: the slow lands' and the basic-land lands' later turns are
  thin even pooled; 36 played lands have no row (battle, bond and starting-player lands, Starting
  Town, the 26 'never' lands) and read 0; q, as_played, T_k, r_k, a_k and use are
  limited's on every board (Commander's own tapped-drop timing unmeasured, the owner's
  decision 14); the figure comes from limited decks with one to three tapped lands (a deck
  with many drifts toward the forced price: a per-deck plan-value reading later); the 15
  modal double-faced 3-life lands pay in full though a spell some of the time (Disciple of
  Freyalise's life reads its better front face); Theorist's Sanctum's behold is unread; a
  modal double-faced card's tapped land face pays the full price; Captivating Crossroads's
  "first three turns" is not in the tree; a bounce land reads 0 until slice A4;
  `Board.tapped_land_cost` / `tapped_land_net` stay unread; the unit is mana that had a use,
  while the rest of `mana_made` counts mana made (the owner's decision 3: never added;
  rocks, mana creatures and lands put read the measured use share in `mana_use` since
  slice M1, below).
- **Extra land plays on the land lead: what slice M3 left (ADR-0070's amendment "extra land
  plays: the land lead").** The figure is STATED on two sets (FDN, MKM) and one measured
  one-shot card (Tail the Suspect), MIRROR the upper end, 3 x STATE's gap the stated lower end
  (G261). Open: (1) a HOLD MODEL for a land-ahead player off main's support (HOB's Till and
  Tend holds lands more than both models at offsets 3 to 5; decision 74 holds it until the
  value tests show the lead matters); (2) K1 on the six sets and S2 (land-faced MDFCs) were
  never run, nor the full 26-set pass; (3) `slice-kit measure twice` must report byte equality
  BEFORE any gate reads a known answer (the third ruling on M-L); (4) SLICE M3c: an
  opponent-paced land put (Burgeoning, 0.079%), needing the fact "the watched land play is an
  opponent's" in a shared read over phase's LandPlayed trigger (it reads `PLAY_NO_CELL` until
  then); (5) M4: symmetric plays (Rites of Flourishing, Ghirapur Orrery); (6) lands played
  from the graveyard (Crucible of Worlds, Ramunap Excavator, Mole Man, Icetill Explorer's
  second static: about 10 cards, 0.35%, no link; a measured "missed drop with a land in the
  graveyard" share); (7) the stated parts are QUICK PASS readings: switch them to the QUICK
  PASS status once main has one; (8) the other unsized kinds (`PLAY_CONDITION` 6 cards
  0.026%, `PLAY_NO_CELL` 21 nonland 0.248% and 2 lands, `PLAY_LANDS_GIVEN` 2 cards 0.008%)
  have no cell; Druid Class could read the static from its level-2 turn once a class level
  is a fact; (9) the guard "not repeatable" in `mana_impact.lead_kind` reaches no played card
  (a repeating enters trigger the board reads): no test pins it.
  From the review (2026-12-19): Azusa's Many Journeys' chapter I is a cast-turn one-shot
  (CR 715.3a, 715.2b) the ONCE cells could read; an adventure's play is timed by its front
  face; Cultivator Colossus's repeat is read as one put (a floor); a second copy of a static
  reads k = 1 where two out together are k = 2.
- **A tapped land's turn one: what its measurement left (ADR-0070's amendment "a tapped
  land's turn one is measured").** The first run's (`impact/tapped-land-price/`) turn-1
  `reveal` cells read an empty hand on the play (the turn-1 run found 5,550 reveal drops
  with hands against the first run's 16,451 turn-1 tapped drops); the reveal lands' turn-1
  weight `r_k(1)` and tapped share still come from those cells: re-read them on the turn-1
  run's hands. `facts_seen.py` (the `seen` fact table) should pair the unpaired exits the
  turn-1 run found (bottomed and played copies: cards seen a game, 16.81, is low by them).
- **Mana that had a use: what slices M1, M2 and M4's first half left (ADR-0070's
  amendments "mana that had a use: rocks, mana creatures and lands put onto the
  battlefield", with its fix round, "mana that had a use: tokens and rituals" and "mana
  that had a use: restricted mana").**
  `mana_use.mana_with_a_use` reads a repeatable source's net and a land put (from the next
  turn) at the measured `share_j(t, k = m)`, a ritual's net at its share pooled over
  adjacent turns to 2,000 turns, and Treasure and Gold makers' tokens as one held stock
  (stated), one stock a cast with a use's chance on the tokens put in (G199), a
  permanent with a Treasure's own ability (Lotus Petal) by the same stock (G200); read by
  the coverage row and the readout only. M2's known wrong after its fix round: a ritual's
  share is all-or-nothing on its whole net, and its third net mana and beyond is
  unmeasured (G202: the share was measured on net 2; split by net once cells allow);
  only an opponent's draw is placed on their turn (an attack trigger on another player's
  turn is held from your own); a creature token sacrificed for mana (31 played cards,
  0.122%) and one-shot mana a permanent adds in any other shape (51, 0.514%: a face
  reached by transforming 16, a trigger 16, a filter 7, a creature 4, more than one mana
  3, granted 2, other 3) read 0 with their words (read by the stock: Malevolent Rumble
  0.529 / 0.599); a token giving lands up (1) is no slice's yet (a Lander: row B7.3 since batch B7b); Cabal
  Ritual's threshold extra (+2) keeps its word, its plain arm read on every cast (G201).
  Restricted mana (M4, decision 20) reads the unrestricted reading times limited's share
  of your casts of its kind (`own_cast_rates.json`), stated; known wrong: a deck built
  around the restriction spends more of it there, and Brawl and Commander carry limited's
  creature-heavy kind mix; mana that may also pay for abilities is read by its spells
  alone, and "any spell" at the whole share, which counts ability spending; a union no row
  gives reads its larger kind; abilities-only mana (7 played cards, 0.039%) and a kind no
  row names (34, 0.517%: a creature type, legendary spells, a zone, a mana value) stay
  unsized with their words (a legendary or creature-type row would need a cast-rate
  measurement by kind).
  Slices to come, each link reading 0 with its word until then (the design's section 7):
  M4's other half, symmetric
  sources (`theirs`, with the extra land plays of Rites of Flourishing and Ghirapur
  Orrery); M5 a land's own extra mana and lands
  that take lands (Lotus Field, the bounce lands: decision 22), with `BOUNCE_WORD`'s
  rename. The status by the worst input among those carrying at least 1% of the value
  (decision 25) is its own slice, across every family. Known wrong: a card alone reads k =
  its own mana (it over-reads later copies and under-reads a lone first source; plan
  value's arrival order); Brawl and Commander carry limited's share (Commander's three
  opponents' turns to spend in make it read low); a mana creature that attacked reads low
  (0.184 of its turns); an untapped land put's arrival turn reads nothing, with its word
  (Nature's Lore +34% on limited if read); X and open amounts read 0 with their word (G196);
  the asked mana of a land put is at the seam's forced share (decision 24, stated); the
  readout's "had a use" figure takes the record's one status (on Krosan Verge the worse of
  it and the tapped entry's).
  A permanent that exiles itself for its mana (Ether, not played) reads as a sacrifice: the
  link's facts cannot tell the two costs apart. It is harmless for mana, which is spent
  once either way. A field is needed when a leave or death family reads such a cost.
  From the review of the restricted-mana slice: Ashling, Rimebound's "mana value 4 or
  greater" has the cast-rate file's `mv_ge4` row and is left unsized (decision 20 sizes a
  kind with a row: a small fix); a source whose restricted arm never wins a use is still
  marked stated (Tablet of Discovery: its figure is wholly its measured {R}; the status
  slice, decision 25, should read which arm supplied the value); the product of the use
  share and the kind's cast share spreads a turn's spending over its casts by count: a
  later reading "turns with a cast of the kind" would not (errs low on turns with two
  or more casts, high by ability spending); Commander's kind mix is limited's.
- **The measured keywords of a creature body: what body slice 2 left (ADR-0070's
  amendment "the measured keywords of a creature's body", with its fix round 1).**
  `body_presence.presence` adds each printed measured keyword's rent (menace,
  deathtouch, trample, vigilance, lifelink, first strike, double strike, defender) on the
  carrier kind's stay; a "no rate offered" band reads its band's cautious end (G186); a
  conditional defender keeps its rent at one less the condition value; read by nothing.
  BEFORE ANYTHING READS IT: keywords a card only names read as printed (the record's
  list; the tree cannot tell them apart on 586 creature cards: Odric, Commander Mustard,
  Steel Seraph, Celebr-8000; a structural fix needs a correction-layer mark of each
  keyword line; the verification's reading: a per-card correction row each for the
  cards Arena's printed flags show wrong: Odric prints none; Zur, Mardu Thunderkite and
  Steel Seraph print only flying); in the coverage query first strike printed beside
  double strike stays uncounted, and the body's own part is filed at its board's status
  though every presence holds a stated tail past turn 12; a one-drop reads less for the same keyword (67
  negative early keyword rents; the owner's "Keep as measured"); the keyword rates are
  "the rate of the cards that print it"; a cast restriction's early turns (Spider-Man
  2099); the keyword stay is the kind's (stated); the coverage query's life row split
  (keyword lifelink covered, other life text not). Evasion (slice 3), protection
  keywords (slice 8) next; haste is built (below).

- **Haste, the arrival-turn attack: what body slices 4, 4b and 4c left (ADR-0070's
  amendments "haste, the arrival-turn attack", with its fix round 1, "haste reads its
  measured arrival rates" and "haste on Brawl and Commander: own timing, carried worth").** `body_presence.arrival_attack` prices printed haste as the
  attack on the arrival turn, in one opponent's life points (`Presence.arrival_attack`,
  never in the win-chance value): over the cast turns, the measured arrival A and B of
  printed-haste creatures by kind and own-turn band (`data/haste_arrival.json`), on Brawl
  and Commander the board's own arrival with limited's A and B carried (the owner's "own
  timing, carried worth"; a late Commander turn reads limited's 10+ cell), `life_scale`
  offered; a body that only
  sacrifices itself after the attack makes it (not champion's or one on its own attack);
  read by nothing. BEFORE ANYTHING READS IT: the unit (a life point is priced by the value
  layer first); later turns' attacks are in the kind's rent already; the rates are of
  haste creatures as played by the decks that run them (mostly fast aggressive decks);
  stated: that an unblocked attack's damage reaches a player (planeswalkers and battles
  not separable), a blocked attack as 0 (trample's excess), a menace body's B (the smaller
  of its arrival cell and the all-turn menace row), the starting-life scale; infect unread.
  Odd offers: a thin cell's reading (kind pooled, built, against the run's merge with 4-6),
  champion and a sacrifice on its own attack (unread, built), menace's B. Known wrong:
  named keywords read as printed (Odric); a body that leaves at the end step reads its
  attack and a full presence (Viashino Sandsprinter); Ichorid reads a cast arrival; power
  that grows as it attacks (Rubblebelt Rioters) and forced attacks (Zurgo Helmsmasher);
  blockers the card hands the opponent as it enters (Hunted Dragon, Clackbridge Troll);
  flash haste creatures (Deathleaper, Samut) counted as cast in their own turn;
  arrival-turn lifelink and combat-damage triggers; the body file's `blocked` status
  string still says "held for slice 6"; dash and granted haste are the grants family's;
  Commander damage is unread.

- **Hard to block: what batch B5b left** (ADR-0070's amendment "hard to block, and slow to untap"): evasion given to
  another creature (Thieves' Tools, Tetsuko Umezawa, Delney and kin) and on back faces reads nothing; haste's
  arrival-turn attack ignores the body's own evasion; "can block only creatures with flying", "must be blocked" and
  "can't be blocked by more than one creature" (Bristling Boar, Hungering Hydra, Safewright Cavalry, Sunder Shaman,
  Rocksteady) are learned kinds of the slice `read-and-priced` (LEARNED, group "limits the opponent").
  Before the refit: fit gamma on the early turns, so that the line returns the flier on every cast turn (on turns 1
  and 2 it reads 10.70 for a creature blocked as seldom as a flier that itself reads 9.61). Open, nobody counted
  them: blockers filtered by colour, toughness, artifact creatures, a keyword or an empty filter (phase drops Azure
  Fleet Admiral's "the monarch controls"). Hazezon's desertwalk is not in phase's keywords and nothing flags it.
- **A test fails on main (`71d772a6a`):** `test_proof_kit_coverage.py`'s Dauntless Scrapbot case expects an unsized
  Lander mana link and finds none.
- **The body presence: what its slice left (ADR-0070's amendment "the body presence of
  a creature card", with its fix rounds 1 and 2).** `links/body_presence.py`,
  `presence`, read by nothing; Brawl and Commander read their own cast timing with
  limited's worth per cast (the owner's decision 94, which replaced "Carry each body's
  total"; ADR-0070's amendment "a body reads the board's own cast timing"; the switch is
  the inputs file's `meta.boards`), drawback bodies are unread (his "Unread until its drawback is read":
  sacrifices itself 325, can't attack 87, shrinks itself 31, not a creature 23, size
  4), a creature that only can't block keeps its value, marked (his "Keep its value,
  marked": 123 cards), cheap above big kept as measured (his "Keep as measured", to
  revisit at the refit). BEFORE ANYTHING READS IT: the gross rents' other-text double
  count (his decision 4); slices 2 to 7 of `drafts/design-body-slices.md` (keyword
  labels by turn band at slice 2, the coordinator's G182); later slices' drawbacks:
  stun counters as it enters (counters), additional costs to cast (costs), defender's
  and every "can't block" body's blocking loss, gifts to opponents, doesn't untap,
  must attack, can't attack or block alone; the arrival's mana value 7 cap and late
  mana value 0 (shared `Board` inputs); Dryad Arbor read as a cast creature. Odd
  offers in the amendment's fix round 1 (a payoff's own sacrifice, an option's "if you
  don't", a Saga creature's last chapter, which own triggers count).

- **Tapped states: what slice TS1 left (ADR-0073's amendment "its own tapped entry";
  `~/mtg/tuner-work/cause-graph/drafts/plan-tap-states.md`).** The mana number's wait is
  the only reading of a card's own "enters tapped" outside a land. Open: (1) a creature
  entering tapped (part 1's P1 C: Alley Assailant, Diregraf Ghoul): one turn of not
  blocking, a body drawback beside the body presence's list above; (2) the wait of a card
  whose other {T} ability waits a turn (P1 T/O: Spare Supplies, Renegade Map, Karn's
  Sylex) is read only by mana and the body: a shared use fact; (3) a conditional tapped
  entry, and one that also puts counters on the card (Arixmethes, Slumbering Isle); (4) the
  plan's slices TS2 (tapping opposing permanents, keeping them down, having them enter
  tapped: as events first), TS3 (untapping your lands as mana), TS4 (your lands entering
  untapped), TS5 (a card untapping itself to use its {T} ability again), the owner's
  decisions 67 to 69 taken on 2026-12-18; (5) an ability that asks mana waits a turn by
  `mana_impact._wait` whatever its card's entry (Terrarion, Wizard's Rockets), and a use
  summoning sickness holds likewise: the tapped entry is not counted there and stays open
  (`mana_impact.waits_for_its_entry`); the same-face condition of the placement has no
  test (no played card tells a face from the whole card: the review's surviving mutation).
- **What the link families must expose for coverage (`proof-kit coverage`, ADR-0072's
  note "the coverage rows").** The coverage rows place every link on the ability unit it
  was built from and say how its number stands, but three things are not public and the
  rows work round them: `ManaLink` carries no `unit` (only its ability key, which every
  {T} ability of a face shares: the rows place it by key, verb and order); `BodyLink`
  carries no `unit` (the rows repeat the token walk `bodies.body_links` builds in); and
  the removal (`impact.card_link_impact`), mana (`mana_impact.link_mana`) and token
  (`impact.body_worth`) numbers take no input note (`note=`, as `draw_impact.link_draws`,
  `life_impact.link_moved` do, or a per-link status as `graveyard_impact.input_status`),
  so a covered card whose numbers are only theirs is "input unknown" (17.6% of the played
  nonland pool's weight on 2026-12-15) and the measured / stated split covers card draw,
  life and graveyard moves alone. Each is a field or argument in `_analysis/links/`, for a
  links slice; the registry row in `_analysis/links/families.py` then reads it (the
  value readout's `unrecorded` figures are the same gap).

- **The value readout: what slice R1 left (ADR-0073's amendment "the value readout").**
  `deck-tune --values` prints each family's number in its own unit, gating nothing. Left:
  the mana and card
  numbers read the board's stated deck, not the deck's own lands (`ManaDeck`, `DrawDeck`);
  the removal, mana-made and token numbers record no status (`unrecorded`, the entry
  above); the table cell of a family with links and no figure (an unsized counterspell, the
  enters family) is blank: show its word or "—"; a kill of
  any permanent (Vindicate) shows ten noncreature parts labelled an alternative (five kinds
  on each side), a long table cell: a compact form is the table's to choose; the
  readout runs `card_row` and every family's number per card, nothing persisted (Abzan
  Armor's tune took 76 s with `--values` and 81 s without, each on a cleared write-back
  cache: no cost seen yet); deck-forge shows none of it yet. The coverage
  query prints one example list in a different order run to run (an unordered tie: fix
  with a sort key; with `PYTHONHASHSEED=0` it is stable).

- **A loss you choose is not a loss: what the slice left** (2026-12-21; ADR-0070's amendment of that
  title; the census `~/mtg/tuner-work/cause-graph/impact/chosen-loss/planner/`; shares are of nonland play,
  limited / Commander and Brawl). (a) PLAN VALUE SUPPLIES A DEATH YOU WOULD NOT CHOOSE: `waits.feeds_death`
  leaves out a picked target and a picked player's edict, but not an Aura's host, a second arm of the same
  shot or a sweep of one picked player (53 cards, 1.06% / 0.35%: Dead Weight, Dragon's Fire, River's Rebuke):
  it should ask `labels.taken_from_you`'s own test of a link on either side. (b) Still named a loss, the
  typed facts too few: a creature it damages, or that damages you, is an opponent's
  (East-Mark Cavalier, No Mercy; what blocks it is read since 2026-12-26); an activated ability whose effect takes its own
  card (11, 0.04% / 0.03%: Displacer Beast; Gandalf, Wandering Wizard draws three for it); unearth's exile (23,
  0.04% / 0.10%); "another target creature you control" phase writes with `selection: at_resolution`, so no
  target (5, 0.02%: Dour Port-Mage). (c) "Exile it instead" of dying, on the card itself, is read as the card
  leaving (26, 0.10% / 0.28%: Possessed Skaab, Dauthi Voidwalker): no loss at all. (d) A target of your own you
  must take is named aimed (35, 0.11% / 0.24%: Reckless Rage, Soulstinger). (e) Old Man Willow's "you may
  sacrifice another creature or a token. When you do" is left unread by phase, so no loss; a spell whose other way to pay asks mana is cast at its printed mana value (Eaten Alive). (f)
  Phlage's, Uro's and Kroxa's second cast (escape) still sacrifices them "unless it escaped". (g) phase writes no
  `Enchant` keyword on Minimus Containment, so `labels.removes_its_aura_target` misses it (the entry on
  "non-…" enchant restrictions).

- **A loss you choose is not a loss: left charged, though no loss you must take** (the slice's review,
  2026-12-22; figures are creatures removed on limited; all were a loss before the slice). (a) The
  opponent's creature, by the event: Phyrexian Obliterator 0.79, Tasha, Unholy Archmage's +1 0.35,
  Sarkhan the Masterless 0.54, Mikaeus, the Unhallowed 0.06, Vengeful Strangler's back face 0.15. (b)
  Picked, but not typed as a pick: Cruel Reality 1.31 (a Curse: you choose whom it enchants), Comet,
  Stellar Pup 0.23, Multiple Choice 0.75, The Fall of Kroog 0.38, Vraska, Betrayal's Sting 0.55 (the
  Treasure she makes), The Eagles Are Coming! 0.78. (a) and (b): 0.011% of nonland play on limited,
  0.183% on Commander and Brawl. (c) Already dead: mended by `misreads-4`
  (0.016% / 0.008%). (d) is closed (Hold for Ransom). (e) Clive, Dion, Jill, Joshua and Terra's Sagas exile themselves
  on the last chapter and return, so the sacrifice of CR 715.4 never comes (0.028% / 0.029%).

- **The optional costs of casting read HIGH** (the coordinator's ruling G442): bargain,
  casualty, evoke, blitz and emerge are not charged as a loss though what they buy is counted (kicker
  with one payment and offspring are done: ADR-0070's amendment "a card cast for more is two ways"), and "sacrifice any
  number, draw that many" likewise (God-Eternal Bontu, Pitiless Carnage, Angelic Aberration). A slice
  of its own: the option of the better mode has to be priced with its cost, not the loss alone.

- **Ways to cast: what the second part left** (ADR-0070's amendment "a card with more ways than two"; modes at a
  cost, escalate and entwine in mana, two kickers, multikicker, squad and overload are built). Left: a cost that gives
  something up (slice W-D); {C} and {X}; replicate's copies; an {X} in a cleave cost (Lantern Flare); overload on a boost, a copy
  or an animation (no "each" form of phase's: Mizzium Skin, Scale Up, March of Progress); two modes of one cast that
  move the same removal figure (Caught in the Crossfire reads the better); Everflowing Chalice's mana by its counters;
  the limit on modes under a kick (Inscription's kin, Depth Defiler), Monstrous War-Leech. The floor over a card's ways holds in the removal family alone; the refit reads figures
  by way (G538). `noncreature_impact.permanents_removed` called alone and the coverage rows keep the mix.
- **Family code still reading a clause's text (ADR-0070's amendment "link code reads
  the tree, never a clause's text").** The links read none (the guard,
  `test_links_read_the_tree_guard.py`); every other module is pinned in its `ALLOWED`
  (47 entries, 358 sites: `lanes/` 291, `tree_synthesis/` 46, `bridge_ledger` 12,
  `ranking` 6, `commander_need`, `ident_provenance`, `_tuner/ability_quality` one
  each), to shrink as the lanes become views over the links; a site that goes lowers
  its count. Inside `_card_ir`, shared reads the links call still parse text at call
  time: `reads.parked_unless_discard` under `reads.exclusive_arms`, and
  `clause_grammar.unread_limits` over the `unread` mark; each could read a mark the
  recovery stage sets, as `recovery.escaped_discard` now does.

- **The life number: what its slice left (ADR-0070's amendment "the life number", with
  its fix round 1).** `links/life_impact.py`, `life_moved`, read by nothing in the tuner.
  BEFORE ANYTHING READS IT: costs never really paid, counted once at full value (Fire
  Nation Turret, Goblin Bomb, Glass-Cast Heart, Bolas's Citadel, Bubbling Cauldron);
  Desolation's and Aether Rift's dropped conditions; drawbacks whose side the link facts misread (Emberwilde Captain, Bomb Squad, Dash Hopes); Westvale Abbey's payment read once while the token count repeats its ability; an unrated drawback's two readings (in full alone, at the stated half beside a main effect: Illusions of Grandeur); Blood Clock's payer (phase types
  "unless they pay" as `Controller`: a `misparsed_shapes` row and its census, stopped in
  fix round 1); Snuff Out's alternative cost paid on every cast; Bolas's Citadel's
  pay-life casting read once; Baneclaw Marauder's, Worms of the Earth's and
  Pandemonium's sides or options; Cursed Recording's twenty damage read once. Left: combat
  life (lifelink, combat-damage triggers: 563 cards counted 0, `COMBAT`) for the combat
  design; another player's life total set or doubled, a total set to a starting life,
  and every exchange (39 cards, `UNSIZED`); a player the parse names with no side (90
  cards: Brimstone Volley's "instead" arm); a count of the card's own counters (The One
  Ring, counted once at the stated UNCOUNTED); a Food a repeating maker makes (read once);
  a cost of many counters or permanents counted once with no supply capping it (Fire
  Nation Turret, Goblin Bomb, Glass-Cast Heart, Bolas's Citadel); a per-player
  "that player … unless they pay" or "each player who …" read as every player every
  turn (Blood Clock, Aether Rift, Desolation); a card that enters or passes under an
  opponent's control read as yours (Captive Audience, Witch Hunt); Enduring Angel's back
  face doubling your mean life; an "unless you pay" mana read at the condition value
  (Force of Nature); a modal
  trigger's mode chosen for life alone (Glorious Sunrise). `reads.drawing_players`'
  `controller_is_you` (phase's `Controller` read as you) is on for the life links only:
  the card-draw and mana links still miss "Whenever you draw a card". The odd offers are
  settled (G175).

- **The life family's links: what the first slice left (ADR-0070's amendment "the life
  family's links").** Built and read by nothing: `links/life.py`, the views `drains` and
  `gains_life`; the number `life_moved` is built (below). Next: the payoff worth (the
  design's slice 2). Left unread, each counted in the census
  (`~/mtg/tuner-work/cause-graph/impact/life-links/census/`): life in a parked clause
  (224 cards under phase's `Unimplemented`: Grave Endeavor, Druidic Satchel, Timeline
  Culler's warp); enters tapped unless you pay life (Multiversal Passage, The Black
  Gate); a cast permission paid in life from an instruction (Inside Information); a
  static's optional additional cost of life (Defiler of Vigor); a lifelink granted for a
  while (`GenericEffect`: Bloombrute); `EachDealsDamageEqualToPower` to a player;
  damage replacements (Charging Tuskodon); Phyrexian mana's and ward's life; lifelink
  on a token the card makes (`Token.keywords`: 48 cards, Sorin, Lord of Innistrad;
  Legion's Landing) and lifelink granted for a while (Vito, Thorn of the Dusk Rose); a
  cast permission's cost of life (`CastFromZone`) and a gifted Food (`GiftDelivery`);
  poison and commander damage (later families); the damage race (an attack's damage).
  About 270 of the 607 no-link cards are real gaps (the review's estimate). Known wrong:
  Mogis, God of Slaughter's "unless they sacrifice" is typed with the controller paying,
  so its link reads `opponent_decides` False; Dash Hopes' "any player may pay 5 life"
  reads `yours` (phase types the payer as the controller); an alternative or keyword
  cost's own mana reads 0 (Deep Analysis's flashback {1}{U}). (Sylvan Library's payment,
  Torment of Hailfire's amount and Rakdos Roustabout's side are fixed: the amendment
  "the life number".) The six odd offers are
  settled (the coordinator's G163; the first built in fix round 1). A payoff reader
  reaches a trigger's watched creatures only through `LifeLink.unit` (the review's
  Blood Artist note: a `wait` fact on the link would save that step).
- **The cost-change number: what its slices left (ADR-0070's amendments "the
  cost-change number", with its fix round, and "the cost-change number reads your own
  casts as measured").** `links/cost_impact.py`, `mana_saved(card, board, deck=None)`,
  in mana by part, read by nothing. YOURS, TAX_YOURS, THEIRS and TAX_THEIRS read the
  measured own casts by kind (`data/own_cast_rates.json`). BEFORE ANYTHING READS IT,
  first: limited's kind mix is carried to Brawl and Commander (noncreature and
  instant-or-sorcery readings low there, creature high); a type kind's share from the
  deck's own spells, as colour reads it with `deck=` (the next step); the no-deck colour
  stand-in is limited's two-colour decks (low for a mono-coloured deck); Commander's
  round reads one opponent's turn of your casts and three opponents on two-player rates;
  odd offer 3 (net or apart) open. Dropped filters read as every spell, now on the
  opponents' side too (Defense Grid, pinned known wrong: phase has no condition on the
  casting player's turn; The Five Stages of Grief's chapter duration and noncreature
  narrowing and Monastery Siege's "that target you or a permanent you control", each a
  tree-row slice; Captain Eberhart, Fortune Teller's Talent, Advanced
  Reconstruction, Council of the Absolute, The Countering Runner, Chatzuk); narrowings
  no kind measures (a creature type, the Nth spell, a zone, two kinds) stay on the
  carried cast-trigger groups, stated (128 cards); ABILITIES unsized; counted amounts
  and an amount above 4 unsized; Blood Funnel's drawback unread; 286 self-discount
  links whose arrival no number prices (offering, strive, conditional and counted
  discounts; the curve cap prices affinity, convoke, delve, emerge, improvise and
  undaunted). Tithe Taker's abilities link reads whose "each" where its text says "your
  opponents" (abilities unsized: no number moves). A static line of an instant or sorcery
  is held unsized (Kaervek's Torch; the misread "next spell" one-shots of Sparks Ablaze and
  Warning Tremor wait for a links fix). A spell // land modal double-faced card counts as a
  land in a deck's colour share (its type line holds Land), neither spell nor colour (ten
  Shatterskull Smashing give Ruby Medallion the no-deck 1.2624). Teferi's Contingency's
  perpetual tax reads whose yours.
- **The cost-change family's links: what its slice left (ADR-0070's amendments "the
  From the fix slice's verification: offering reduces by the sacrificed permanent's mana COST, colour included (the link counts its mana value); Strong Back's reductions read as every equip ability; a `whose` `attached` link sits in no view; no test pins emerge's narrowing.
  cost-change family's links" and "the cost links: the review's faults fixed at their
  cause").** Built and read by nothing: `links/cost_changes.py` (`CostLink`,
  `card_cost_links`) and the views `reduces_your_costs`, `reduces_everyones_costs`,
  `discounts_itself`, `taxes_opponents`, `taxes_you`, `pays_instead`. The number is the
  next slice (the first amendment's "What the number will need").

  No link (phase leaves the clause unparsed or drops it): Kaza, Roil Chaser; Maelstrom
  Muse; Draconic Debut; Xho Cai, Flickering Talon; Tezzeret, Betrayer of Flesh; Will
  Kenrith; Cunning Nightbonder; Thryx, the Sudden Storm; Catalyst Stone and Warbringer
  (no tree); and 27 more in the census's `cost_reduction|you|` key-no-view list.

  A spell filter phase drops ("from anywhere other than your hand": Bilbo, Thief in the
  Night, Savvy Trader; "with the chosen name": Anointed Peacekeeper, Curse of Silence;
  "you don't own": Gonti, Canny Acquisitor; "face-down": Goblin Maskmaker; "the next
  planeswalker spell": Sparks Ablaze; Accursed Witch's back face; "you drew": Captain
  Eberhart, read as symmetric).

  Also open: `counts` is the family's own token, not the mana links' (`mana._counts`
  takes a `Ref`); a granted "This spell costs less" keeps no narrowing of its own and is
  read as yours (Teferi's Contingency's raise on the countered spell's controller's cards
  sits in `taxes_you`); two affinity filters read phase's own words
  (`Historic permanent`, Sojourner's Enforcermite's `Affinity`).
- **The graveyard-moves family: what its slice left (ADR-0070's amendment "the
  graveyard-moves family: its links and its number").** Built and read by nothing:
  `links/graveyard_moves.py`, the views `hates_graveyards`, `exiles_own_graveyard`,
  `refills_library`, and the number `links/graveyard_impact.py`, `graveyard_cards_moved`,
  in cards. Its worth is STATED and counted apart (the owner's decision of 2026-12-15).

  Fix round 1 settled the review's blocker ("each opponent's graveyard" read as one),
  the odd offers (G181: aimed THEIRS with a `may_refill_yours` fact; every graveyard's
  THEIRS plus YOURS; Web of Inertia no number; a card-ending ability added), depletion
  (Séance, Death in Heaven's chapters) and an output `status`.

  BEFORE ANYTHING READS THE NUMBER:
  - phase drops a replacement's narrowing (Sanctifier en-Vec; Anafenza, the Foremost;
    Valgavoth, Terror Eater's "a card you didn't control", which phase has no form for);
  - Scavenging Ooze's and Withered Wretch's carried {1} use rate (0.88 against Ghost
    Vacuum's 2.33);
  - the creature-card share of a graveyard, unmeasured (Séance, Deathrite Shaman);
  - the opponents' graveyard fill, carried from yours (`status` says so);
  - a leyline's opening-hand arrival is unread (Leyline of the Void);
  - a repeated whole-graveyard exile reads once (the count-once ceiling);
  - the mill a "then" adds (Death in Heaven);
  - a whole-graveyard exile of one name or kind read at the graveyard's size (Cranial
    Extraction, Crypt Incursion: fix round 2 made them one aimed graveyard);
  - Relic of Progenitus' {T} uses counted past its own exile (at most 2.29 cards on
    Commander);
  - a one-creature replacement's "dealt damage by this creature this turn" is read and
    unsized (Frostwielder, Kumano's Pupils, Kumano, Master Yamabushi): a flow no board
    measures.

  No link:
  - Erebos's Intervention and Ashiok, Nightmare Weaver's −10 (phase misparses);
  - Clear, the Mind, Archival Whorl, Eradicate and Endless Detour (shapes unread);
  - Kotose, the Silent Spider; Never // Return; Not Forgotten; Crabomination;
    Spellweaver Volute; Dermotaxi; Grip of Amnesia (the review's, parse gaps);
  - Grafdigger's Cage (a "can't" moves no card: no graveyard hate here);
  - replacements of a narrowed kind unsized (Kalitas, Traitor of Ghet; The Darkness
    Crystal).

  Next: the card family's `play` route for G2/G3's plays. Also open: the enters family's
  Back for Seconds still reads from the hand.
- **The enters family's links: what is left (ADR-0070's amendments "the enters family's
  From the fix slice's verification: Back for Seconds reads "from hand, up to two" (worse than before: one card from your graveyard); Kamahl's Druidic Vow's `types` Land alone; `exiled_if_it_leaves` only for unearth (Whip of Erebos, Gruesome Encore); no test pins a dig into `puts_from_library` (Collected Company); the untyped "under its owner's control" class (about 45 cards, 14 in `reanimates`: Open the Vaults, Abduction) and Necromancy / Can't Stay Away need a typed row that changes the recursion lanes or the leave family's tree: a SCORED slice.
  links" and "the enter links: the review's faults fixed at their cause").** Built and
  read by nothing: `links/enters.py`, the views `reanimates`, `returns_itself`,
  `cheats_in` (the hand), `puts_from_library`, `each_player_puts`, `returns_its_exile`,
  `begins_in_play`. The supply is measured and the arrivals number's slice A1 is built
  (ADR-0070's amendment "the arrivals number: the graveyard supply and one-shot
  reanimation": one-shot reanimation and each-player puts from a graveyard, read by
  nothing), and slice A2 (ADR-0070's amendment "the arrivals number: repeating
  reanimation": its uses by the shared machinery, capped by what the graveyards hold).
  Next: its slices A3 to A6 (the design
  `~/mtg/tuner-work/cause-graph/drafts/design-counter-and-arrivals-numbers.md`, B6:
  returns itself, its own exile and a leyline, library puts, the leyline's arrival
  shift); A2's open offer for the owner (a held-back repeating use counted once by the
  count-once ceiling, 20 played cards: Meren of Clan Nel Toth, The Soul Stone; or
  repeating at its rate times the condition value; or unsized) and its known wrong: the
  card a trigger watched returned (52 links, 29 played cards: Tergrid, Abduction) reads 0
  until the event's card is read; a repeating reanimation bounded by mana value reads 0
  (its cap would need the supply's mean and refill by mana value, which the file does not
  hold: Sun Titan, Ajani, Adversary of Tyrants, 18 links; the fix round, G204); Nethroi,
  Apex of Death's "total power 10 or less" is in no tree (phase v0.133.0 has no typed form)
  and reads the whole mean, sized (0.717 / 0.953): a recovery mark on a typed node to build;
  the cap keeps what games that ended or lost the card gathered and did not take (a
  ceiling: an exit-aware cap reads Dawn of the Dead 0.848 against 0.920 on limited, 1.604
  against 1.645 on Commander); Chainer, Dementia Master's 3 life a use is not priced; one
  cap a (graveyard side, moment), not one a graveyard: links reading one graveyard at two
  moments, or as yours and any, or one opponent's beside an each-player put's opponents,
  would hold two caps (no card does today: 67 cards hold a cap, 0 hold two over one
  graveyard, `arrivals-number-a2/fix-round/cap-keys.txt`; one cap a graveyard means
  splitting an "any" take between yours and the opponents' accounts, no small change); on Brawl and Commander the
  supply and refill are limited's, carried (the owner's decision 28, until those boards
  have their own graveyard data: "a Commander graveyard supply" is on the measurement
  list); THE SIDE MISREAD as its own scored slice (G205): "that player's" / "defending
  player's" graveyard (one opponent's own) and a chosen card's "your graveyard" read 0
  meanwhile ("the graveyard's owner unread", 24 cards: Ink-Eyes, Chorale of the Void,
  Spirit-Sister's Call; Teneb and Bilbo caught by the structure too); the fix built in the
  A2 fix round (a misparsed_shapes row writing Owned TriggeringPlayer, graveyard_recursion
  reading the combat trigger's one opponent and an And's named arms; reverted `c00237e27`)
  moved the commanders' need lists of Ink-Eyes, Shark Shredder and Fire Lord Sozin, so it
  needs a scoring run; its cap would pool one opponent's graveyard (a floor where hits
  spread over opponents); THE FOUR UNPLAYED MISREADS sized as read
  (G206; older link-fact faults, unplayed, so nothing wrong is counted in coverage; put
  their tokens on the link so "narrowing unread" catches them): Captain N'ghathrod (an
  opponent's graveyard, "put there from their library this turn": read as any graveyard,
  the whole supply), "The Ignoble Serpent" (a sea monster creature card: read as any
  creature card), Bloodbond March (cards with the same name as that spell: read as all
  creature cards, each player, every creature spell), Dawnbreak Reclaimer (one card from
  an opponent's graveyard and one an opponent picks from yours, under their owners'
  control: read as "all" from yours, under you); and A1's known wrong: Living Death, Living End and Scrap
  Mastery read 0 (their put names cards an earlier move exiled from the graveyards; the
  enter link needs a fact for the zone they came from); Elemental Teachings' land search read as "all
  cards from your graveyard" (a creature put with no type) and Ghouls' Night Out's link
  that says no creature (enter-link misreads); the narrowings A1's fix round left unsized
  (a "this turn" window, a subtype, a name, an equality or a bound beside a count above
  one: 67 cards, Faith's Reward, Haunting Voyage; a bound alone beside a count reads one card, row S3.1), each needing a measure
  of its own population; "all" from every graveyard (Rise of the Dark Realms, Command the
  Dreadhorde: unsized, the design counts one graveyard), a sum over the players'
  graveyards to design; the 31 noncreature puts A1's fix round 2 left unsized (Argivian Restoration, Replenish:
  their type's graveyard supply unmeasured; the file's nonland-permanent cells are mostly
  creature cards); Feed the Bog's replicate copies. Stopped on
  in the fix slice, each with what blocks it in its amendment:
  - the untyped "under its owner's control" (Open the Vaults, Abduction, Gift of
    Immortality): phase's own form exists (`enters_under` `ParentTargetOwner`), but a
    `misparsed_shapes` row writing it would move the recursion lanes (a scored slice);
  - eight parse gaps (Necromancy, Legion's Chant,
    Perennial Gravewarden, Nether Shadow, Patriarch's Bidding, Necromantic Selection,
    Krovikan Vampire, Revival Experiment);
  - Gemstone Caverns: a land-only put, the mana family's;
  - Salvation Colossus' unearth paid in energy, which phase leaves untyped.

  Known wrong:
  - Animal Magnetism's put typed from the graveyard;
  - "the rest onto the battlefield" after a split (Elemental Teachings);
  - Chaos Warp's owner's put read `under` `you`;
  - links with `from_zone` `unread`;
  - ninjutsu and other keyword puts with no link;
  - parked recursions (All Hallow's Eve, Grusilda, Monster Masher, Revivify, Venerable
    Warsinger);
  - a linked return of permanents exiled from the battlefield by a cost or by another
    trigger than the card's own leaving reads as this family's (Mechtitan Core, Vault
    13: Dweller's Journey);
  - Caldera Breaker's linked cards are lands whose type sits on the exile.

  The mana family misses land puts (`~/mtg/tuner-work/cause-graph/impact/enter-links/census/census.txt`):
  - the seek-a-land puts (Spirited Simulacrum, Worldweave, Song of Seasons: `Seek` unread
    in `mana.py`, and the put after it names its card by an untyped `ParentTarget`);
  - another player's land (Path to Exile);
  - a land from hand (Back-Alley Gardener);
  - a land returning itself (Drownyard Temple).
- **The counter family's links: what is left (ADR-0070's amendments "the counter
  family's links" and "the counter links: the review's faults fixed at their cause").** From the fix slice's verification: a printed ward whose cost phase parks has no link (Auntie Ool, Cursewretch; Axebane Ferox; Titania, Rugged Rumbler); Denied!, Equinox and Grimoire Thief stay in `counters_hard`; Diffusion Sliver's lost subtype; a link's `arms` are a union for the number. A shared fix of `deaths._narrowing` for `Or` targets would move 92 cards' leave links (`~/mtg/tuner-work/cause-graph/impact/counter-link-fixes/or-shared-fix.txt`: Airship Crash, Boseiju, Atraxa's Fall): a scored removal slice of its own.
  Built and read by nothing: `links/countering.py`, the views `counters_a_spell`,
  `counters_hard`, `counters_an_ability`, `counters_what_targets`; the counterspell
  number's slice C1 (below). The review's faults are fixed
  but these, each stopped on with its reason in the second amendment: Thrull Wizard's
  "{B} or {3}" reads {B} alone (a `misparsed_shapes` row writing phase's `OneOf` cost);
  Denied!'s "if a card with the chosen name is revealed" (no typed condition in phase);
  Chancellor of the Annex's opening-hand counter (parked whole); an ability counter's
  source phase drops (Brown Ouphe, Ouphe Vandals, Ayesha Tanaka, Green Slime, Interdict:
  `StackAbility` has no source field); Mages' Contest (its bidding parked). A shared fix
  of `deaths._narrowing` for an `Or` with one unnarrowed arm would move 87 legal cards'
  leave links (`~/mtg/tuner-work/cause-graph/impact/counter-link-fixes/or-shared-fix.txt`:
  Airship Crash, Boseiju, Who Endures, Atraxa's Fall …): a scored slice of the removal
  family. Parse gaps: a counter in a parked clause (Cephalid Shrine, Grip of Amnesia,
  Repulsive Mutation, Thassa's Intervention, Whirlwind Denial); an object the tree names
  nothing on the stack for (Verdant Command's untyped
  target, Nullstone Gargoyle's `Unknown` trigger mode, Strict Proctor); Hinder's "top or
  bottom of its owner's library" typed as a move to the graveyard; Reality Smasher's
  dropped "an opponent controls"; Equinox's and Grimoire Thief's dropped narrowing; Mage's
  Attendant's token ability. Known wrong: a grant until end of turn read as lasting
  (Psychic Trance); a spree mode's own cost unread (Three Steps Ahead); Goblin Artisans'
  link carries no coin-flip branch; "you or a permanent you control" reads `targeting`
  `yours` (Parnesse, Unsettled Mariner); a ward an animation or an instruction grants
  (Hall of Storm Giants) has no link.
- **The counterspell number: what C1 left (ADR-0070's amendment "the counterspell number:
  its inputs and the limited read"; the design `drafts/design-counter-and-arrivals-numbers.md`
  A6).** Built: `data/counterspell_inputs.json`, `counter_impact.counter_group` and
  `spells_stopped` on limited, `CounteringLink.flash`; read by nothing. C2 built (ADR-0070's
  amendment "the counterspell number lifted": the lift on Brawl and Commander, stated;
  PERMANENT and cost-feature cards unsized there; its odd offers: the lifted status, the
  per-opponent independence of `1-(1-pi u)^n`, a cost reduction as a cost feature,
  PERMANENT's flash-trigger cards, the cap; its fix round: the one-opponent lower end,
  decision 26, and a spree counter at its counter mode's whole cost, G198). Open from C2:
  G198 lifts a plain cost REDUCTION at its printed cost, but `cast_turn.cost_feature` still
  unsizes it (Mystical Dispute, Wizard's Retort, Brush Off, Out of Air, Ice Out, Ertai's
  Scorn, Spectral Denial: 7 played; the fix round's `reductions-lifted.txt`), and HARD's
  known answer still leaves mv 4 out (the data file `counter_lift.json` to regenerate,
  +1.0% with it). To measure: the share of opposing spells worth countering in
  multiplayer (decision 26: the lifted figure's `n` = 3 is stated, its lower end `n` = 1).
  Pact of Negation (mana value 0, its payment delayed to the next upkeep) reads HARD's pool
  on every board though it needs no open mana, like a pitch spell (older than C2: C1's
  read). Next: C3 (the stated
  readings: returning, ability, repeating and later counters, conditional counters), C4
  (narrowed arms), C5 (ward, becomes-target: the body family's), C6 (the exile from the
  stack). Unsized until C4: every narrowed counter with no spell arm naming Creature (26
  of the 36 played: Dispel, Negate, Disdainful Stroke, Spell Snare, Swan Song, Tale's End
  …), since the NARROWED share is its creature counters'; C4 reads the run's split by what
  the counter admits (`impact/counterspell-inputs/report.txt` section 1h). Known wrong: Hydroblast and Pyroblast at MODAL's pooled 0.209; Pact
  of Negation's payment unread; the two-faced mark's wording predates the run's faces fix.
- **The job read's `unconditional`: what the fight slice left (ADR-0070's amendment "the job
  read's 'unconditional': a fight is none").** A fight, a bite and a subtype are
  conditions now (G144; Warbriar Blessing 0.57 to 0.42, under Sheltered by Ghosts). Left,
  each with both readings in the amendment's odd offers: a "non-" word naming a subtype
  (Victim of Night, Werefox Bodyguard: 31 cards, kept as no condition); an Aura's or
  Equipment's own object (32 of the 91, kept); an "or" whose restricted arm `narrowed`
  drops ("artifact, enchantment, or creature with flying": Airship Crash, Thraben
  Exorcism, Display of Dominance; 24 of the 91, kept: it needs a link fact per arm); a
  subtype of a noncreature type built as a condition (Haazda Exonerator). The owner ruled the fights (2026-12-14: every fight or bite is conditional; 172 of 192
  now score below the old walk, the size of the drop stated until the read is refitted;
  a bite under a deathtouch commander belongs with the commander's needs). Known wrong:
  Oathkeeper's exile read as an answer though Equipment attaches only to your own
  creature (CR 702.6a: the link's side); Weight of Conscience's tap cost and Yoke of the
  Damned's "When a creature dies" are on no link, so both gained `unconditional`;
  Display of Dominance is restricted on every arm and should be conditional; `Type:`
  and `Non:` tokens hold real restrictions that do not count (older than the slice: Go for
  the Throat's "nonartifact" reads unconditional, 0.57, where Doom Blade's "nonblack" and
  Terror's read conditional, 0.35);
  Mythos of Nethroi's condition, Floodpits Drowner's stun counter, Stalking Yeti's fight
  in words, and the Equipment rider of Eaten by Spiders and Soul Nova read as an answer
  (`~/mtg/tuner-work/cause-graph/impact/job-read-unconditional/`).
- **The full dump's speed: stopped by the owner (2026-12-14, by picker: "Stop speed work
  here").** After the impact memo (`impact.card_value`) a full dump takes about 580 s
  where it took about 1,110 s: first phase about 366 s, need pages about 212 s as three
  processes peaking at 6.2 GB. Leads measured and closed, not to be re-suggested:
  compiling the hot modules (`~/mtg/tuner-work/cause-graph/drafts/trial-mypyc.md`: mypyc
  changed `impact.py`'s floats, since it compiles `sum()` as a plain loop where Python
  3.12+ sums floats with compensation, and crashed on `reads.py`; Cython kept the output
  and gave about 9% and 5% on the two samples for a build step in nine skills); the
  regular-expression compiles (`impact/regex-cache/table.txt`: 14,763 of 15,099 compiles
  are distinct patterns built from one card's name in `_analysis/text_reads.py` and used
  once, so there is nothing to cache); one need-pages process in place of three (the
  profile's P2, `drafts/profile-full-dump.md`: after the memo it would take about 360 s
  in place of 212 s, for a peak of about 3 GB in place of 6.2 GB). Never measured, and
  only if the owner asks: a profile of the first phase, now the larger part (the
  profile's P4: pool, facts and poolx as one process), and the death need's bodies,
  which stay live because `impact.bodies`' own tests replace its pieces.
- **The proof kit, after its second verification** (`~/mtg/tuner-work/cause-graph/drafts/verify-proof-kit-in-repo-fix2.md`,
  2026-12-14; ADR-0072): six mutations no test fails. One guards a hole from reopening
  and is worth a test: the real-cache walk reading only the SPELLED path would allow
  `<link>/../kit` where the link points at a case-variant spelling of the cache (the code
  as merged refuses it). The others: `adopt` without its own root check (the CLI still
  refuses the root); `AllPricesToday.json` dropped from `LINKED`; workers left in the
  parent's process group; no `SIGKILL` after the grace period; the CLIs' `SIGTERM`
  handler removed. Also: with no `~/.cache` folder at all a root of `~/.CACHE` is allowed
  (every later command refuses it once the real cache exists); the two lock files hold
  their last holder's line; `precon-score` under `SIGTERM` lets a foreground step run on
  (documented). The slice root's older baselines (`b5c6922c`, `ef048468`, `cec3182a`,
  `full-3d47b695`, `quick-407ede97`) are stamped by older kits and are not this kit's.

The phase-rs parse reports below are packaged as ready-to-post issue files in
`docs/plans/phase-upstream-issues/` (53, each re-verified card by card against
v0.131.0 on 2026-11-24). Posting them is Dan's; its README has the posting order,
ranked by the workaround code each retires. Phase also publishes a
`metadata.confirmed_misparse` category on about 2,500 records now, so some of these
are already known to it (each draft says where). **Vetted 2026-11-25 against
v0.133.0:** 6 issues filed the same day as phase-rs/phase #11359 to #11364, and 3 more on 2026-11-26 against v0.134.0, #11383 to #11385, and #11406 and #11414 on 2026-11-27 (the text
as posted is in `docs/plans/phase-upstream-issues/filed/`). Every other draft and backlog row is recorded as not filed, with its reason, in
`docs/plans/phase-upstream-issues/vetting-2026-11-25.md`: parked and not a regression,
already in phase's confirmed-misparse census, ours, or a duplicate of an open
phase-rs issue.

**The removal floor's guard: what it leaves** (ADR-0070's amendment "the removal floor's
guard: the tuner's own swaps never make it worse", 2026-12-13; outputs
`~/mtg/tuner-work/cause-graph/impact/removal-floor-guard/`)
  From its review (2026-12-14): (a) a deck that started at or over the floor and is then
  pushed under it by the recheck's unguarded drop of an unfuelled add may be cut further:
  the guard compares with a start that was over the floor; (b) a rounding error of one in
  the last place can refuse a swap that ends exactly at the deck's start (a 1e-9 tolerance
  would settle it); (c) the guard is built on the two-player boards (floor 2) and no test
  runs it there, and no scoring deck covers them; (d) `size_cuts` stays unguarded.

- **The interaction job's room is still a card count.** `swaps.job_room` (`min + 1 -
  current`) decides when the row is full, so when a removal card's upgrade is weighed for
  the theme, and `slot_full` keeps its card-room protection; the guard refuses in events
  whatever that lets through. Reading "full" in events too (past the floor by the worth of
  the card leaving) would release removal slots the count holds today: not asked for.
- **Order effects.** The guard is checked as swaps land, so an early cut can be refused that
  a later add would have allowed; the upgrade drain and a trim do not revisit a cut they
  passed over (a cut passed over for an add already found is put back for the next issue).
  Since 2026-12-22 a refused pick falls through to its page's next ten candidates first
  (`swaps.past_refused`); a cut whose first allowed card stands deeper is still passed over.
  The recheck's drop of an unfuelled add is never refused, so a deck can end under where
  later swaps were weighed with that add's removals counted.
- **A refused pick leaves no word in the report** (2026-12-22, the fall-through slice). The swap's
  reason names the card taken, never the one refused. A cut whose first allowed card stands past
  the tenth stays (Eldrazi Confluence on Eldrazi Incursion, N228, read from the run's files: the
  36th next). Whether a falling cut should weigh the page's order (a cheap creature for a
  top-end one) is the page order's older question.
- **Size cuts are not guarded.** `cuts.size_cuts` (a legality cut for an over-sized deck,
  before the loop) can take a removal card, and the loop's count starts from the deck before
  those cuts, as `job_room` does.
- **The fixing pass reads a land cut alone**, as for an add of no removal (its add is picked
  after its cuts are allowed): a removal land for a removal land is refused where the cut
  alone would be.

**What the removal key's misreads left** (ADR-0070's amendment "before the removal key
switches: the link misreads its recount found", 2026-12-14; outputs
`~/mtg/tuner-work/cause-graph/impact/removal-key-misreads/`)

- **"Then sacrifices the rest"** (Global Ruin: "a land of each basic land type"; Stick
  Together: "a party"): typed as a one-permanent edict of a `TrackedSet` (no types), where
  every other permanent is sacrificed; phase's `ChooseAndSacrificeRest` names card types
  only. Global Ruin is mass land denial by the Brackets' definition and no key reads it so.
- **Phase drops a "non-…" enchant restriction** (27 faces open on an enchant line with no
  `Enchant` keyword: Call to Serve, Captured by the Consulate, Strangling Grasp, Soul
  Tithe); the row types only a trigger opening on "enchanted <type>" (Uncontrolled
  Infestation, Decomposition). Every other read of the enchanted object on those faces
  (`host_side`, `card_enchant_filter`) is untyped.
- **Sundering Titan reads one land a use** where it destroys up to one of each basic land
  type (CR 205.3i: five), no number reads lands; the `land_destruction` page holds it.
- **Captain's Hook and the Grafts** read the creature they leave as yours (`host_side`);
  equip attaches to a creature you control (CR 702.6a), but a creature another player gained
  control of can be the one they leave.
- **Sweeps read as reach one** (fix round 1, the review's L2): the fallback
  `Any` cards whose `targeted` the slice fixed also read REACH ONE where the text sweeps:
  Witch's Vengeance ("Creatures of the creature type of your choice get -3/-3": 0.7257 on
  Commander, in the removal row, out of the wipe row; a one-type sweep is a wipe by the
  board-wipe boundaries of 2026-12-13), Chaos Moon ("red creatures get -1/-1"), Golden
  Demise's "instead" arm. A number misread, as the SwitchPT cards' are: for the board-wipe
  link gaps' slice.
- **Phase's `unless_pay` sacrifice is read by no link** (the review's L3): Demanding Dragon
  ("5 damage to target opponent unless that player sacrifices a creature of their choice")
  reads 0 and is out of every removal row since its misread damage link went, though the
  "unless" is a punisher edict by the owner's rulings of 2026-12-11; Torment of Scarabs,
  Painful Quandary and Blazing Archon make no sacrifice link either.
- **A damage-repeat trigger on a source naming no controller** (the review's L5; the
  coordinator's G128 (2): Reading B, to be fixed in a small lane slice of its own): `damage_doubling|you|repeat` is "a trigger on YOUR source's damage
  dealing that much again to players", and `reads.repeats_damage_to_players` admits a
  watched source whose filter names no controller. Two cards hold the key by that shape
  (of the 16 holding it; the others watch the card itself or your own creatures): Justice
  (any red creature or spell; its damage goes to that source's controller) and Backfire
  (the creature it enchants, which can be another player's; to its controller). Reading A:
  keep the key (a red deck's own red sources trigger Justice and its damage comes back to
  you, `self_drawback|you|harm` holds that). Reading B: not the key (the source is no more
  yours than another player's; the damage is the source controller's, an opponent's in
  the case the lane means).
- **What "the board-wipe job read's population reads the views" left** (ADR-0070's
  amendment of that title, 2026-12-15; `~/mtg/tuner-work/cause-graph/impact/wipe-job-read/`).
  The read scores the instruction each row link was read from; the view's sweeps it cannot
  take keep no score, as before ((a), "each player sacrifices all", is scored since the
  amendment "the board-wipe job read scores 'each player sacrifices all'"): (b) 17 sweeps whose filter names no permanent type the read
  reads (a creature type: Goblin Pyromancer, Tivadar's Crusade; a tracked or chosen set:
  Day of Black Sun, Call to the Void): the link's `types`, and `narrow` for a creature
  type; (c) the three sweeps an ability hands out (Noxious Field, Terminal Velocity,
  Gloomdrifter); (d) the 159 each-player edicts (153, and 6 with a land edict beside them) stay unscored by G152; (e) a row link whose verb matches no effect of its unit is dropped silently (today the three handed-out sweeps): a snapshot test that every row link lands on a node, those excepted; (f) the bounce weight ranks a noncreature mass bounce above a destroy (Rebuild 0.19, Shatterstorm -0.03); (g) Final Act's "destroy all battles" mode reads as a typeless sweep, and Joyful Stormsculptor's damage to battles alone holds a score; (h) `_walk_effects`' docstring says "kept as it was" though the walk's path lost the blink, own-side and same-name vetoes with the view's (no card moves: restore the checks or reword it in the next slice that touches the file); (i) Brightflame's X damage is unread by the recovered arm. Known wrong: Remove
  Enchantments scored as everyone's enchantments; Hurkyl's Recall's "target player owns"
  read symmetric; Brightflame and Coward // Killer read as mode `other`. Its odd offers
  (Joyful Stormsculptor, Brightflame, Coward // Killer, Hezrou) wait on the coordinator.
- **What "the board-wipe job read scores 'each player sacrifices all'" left** (ADR-0070's
  amendment of that title, 2026-12-15; `~/mtg/tuner-work/cause-graph/impact/wipe-sacrifice-all/`):
  Killing Wave's `kills_commander` ignores its "unless they pay" gate, and phase types its X
  life as `PayLife` `Fixed` 0; Living End reads a four-mana reference wipe (0.76) by `NO_COST`
  (which equals `_REFERENCE_COST`, so `cheap_clean`) though only suspend or a cascade casts it,
  and no suspend read exists; the mass returns (Living Death, Living End, Scrap Mastery,
  Bringer of the Last Gift) and Wave of Vitriol's basic lands are no feature. Its odd offers
  were settled by the coordinator's G169. (All Is Dust's colour and the commander checks'
  colour: done, ADR-0070's amendment "a sweep of 'one or more colors' is not narrow, and the
  commander checks read colour".)
- **What "a sweep of 'one or more colors' is not narrow" left** (ADR-0070's amendment of that
  title, 2026-12-15; `~/mtg/tuner-work/cause-graph/impact/wipe-colored-spares/`): in a deck
  read `spares` stays 1 whatever colours the deck holds (as `NotColor` does), and the
  deck-read `one_sided` reads no colour (All Is Dust in an Eldrazi deck whose own board is
  colorless); a colour count in an `Or` / `And` arm is read by neither new shared read (no card
  today); Ugin, the Spirit Dragon's −X surely kills a coloured commander though its X is the
  caster's, as a caster-set mana-value bound reads (Pernicious Deed a sure kill; a
  caster-picked power bound none: Expel the Interlopers). Its odd offers wait on the coordinator.
- **A double-faced card whose back face is a land is no "colorless spells" supplier** (Treasure Map):
  the need's land test (`need_builders._type_words`) reads both faces' type words (ADR-0070's amendment
  "a double-faced card's colours are its front face's, in every read"): nine Commander-family
  colorless spells are wrongly off those pages (Azor's Gateway, Conqueror's Galleon, Dowsing Dagger,
  Drowner of Truth, Golden Guardian, Matzalantli, the Great Door, Primal Amulet, Thaumatic Compass,
  Treasure Map); older than that amendment.
- **A permanent with its back face up has its back face's colours** (CR 712.6d; an MDFC played as
  its land face, CR 712.9): every record read answers the front face's (`card_colours`); and
  `card_classify._among_permanents` reads `get_colors`, both faces of an MDFC, where the review
  recommends `card_colours` (the same amendment's odd offer; neither is right for an MDFC with two
  spell faces of different colours). An adventurer or omen card on the stack as its Adventure or Omen has the inset half's colours alone (CR 716.3b, 721.3b), which no record read answers; and `_among_permanents`'s `get_colors` reads an adventurer card's both halves, though as a permanent it has its normal half's alone (CR 716.4; ADR-0070's amendment "an adventure card's colours are its creature half's alone", odd offer 2).
- **A replacement that adds a mana token beside another mana ability of the same card** is keyed as an alternative to it (`mana._alternative_key`, G174), so a mana rock with such a replacement would be capped, not added; no card today (Xorn, Academy Manufactor, Hullbreacher, Bilbo, Jolene have no other mana ability).
- **A test that fails in a background shell:** `test_proof_kit.py::test_an_interrupt_keeps_the_lock_and_starts_nothing[2]` (the SIGINT case, dummy sleeper workers) fails whenever the suite is launched as a shell background job: a background job starts with SIGINT ignored, the ignore is inherited, so the test's parent never sees SIGINT and exits 0 (`assert 0 != 0`); it passes alone, in the foreground and in CI: restore SIGINT's default in the child, or skip when `signal.getsignal(SIGINT)` is `SIG_IGN` (the cause found by the haste follow-up's reviewer, 2026-12-16; the earlier "busy machine" reading was wrong).
- **`card_colours.ALTERNATIVE_SPELL_TYPES` is typed by hand** (Adventure, Omen): a correct subset of the CR-generated `card_subtypes.SPELL_TYPES`; pin `<=` in a test.
- **The two colorless needs treat a record that states no colour as colorless** where
  `signal_specs/_shared._is_colorless` does not (only a hand-built record can reach it).
- **Left by the board-wipe keys' part two** (ADR-0070's amendment "the board-wipe lanes
  become labels, part two", its review of 2026-12-14): (b) Call to the Void (each player picks one creature they control and one they don't)
  reads as reach `all` and now holds the creature subject too: two picks a player, the
  shape G152 calls an edict. (c) Sudden Disappearance and Planar Guide are served only as
  blink makers, Thieves' Auction by no ident. (d) The stale comment in
  `signal_specs/data_1.py` ("missed typed/named wipes (Bile Blight)"): a same-name rider
  is no wipe by the owner's ruling (2); left untouched so the merge proof's source stamp
  held. (e) Hazezon Tamar's "exile all Sand Warriors" is still a board wipe: the owner
  ruled a sweep of a creature type the card itself makes a cleanup (ADR-0070's amendment
  "a sweep of a creature type the card itself makes is a cleanup, not a board wipe"), but
  phase leaves its token clause unparsed, so `DeathLink.own_kind` cannot read the Sand
  Warrior it makes; it needs a clause-grammar read of the parked clause's token types and
  a recovery mark with its `retirement_canary`.
- **Welcome to . . . // Jurassic Park after self-type cleanups** (the coordinator's G159,
  2026-12-14): it left `mass_removal` rightly (its "Destroy all Walls" takes the Walls
  its chapter I made of up to one artifact an opponent), and may now hold no removal
  ident for that delayed artifact removal: check, and serve it by the `removal` key if
  so.
- **Alpha Brawl's damage back** (left by ADR-0070's amendment "a 'that player' sweep after
  a target an opponent controls takes nothing of yours", 2026-12-15): its damage-back link is
  read as a sure kill at `kill_level` with `counts` `power:yours`, though the target dies only
  if that player's other creatures have enough power; its "each other creature" keeps the
  stated `DistinctFrom` half.
- **A stale comment in `links/labels.py`** (the one-combat removal key's check, 2026-12-14):
  "one link is in at most one of `removes_one`, …" is no longer strictly true: a
  `one_combat` link of reach `all` is in `removes_one` and is a sweep by the label. Fix
  the comment with the next slice that touches the file.
- **Left by the one-combat removal key** (ADR-0070's amendment "a kill of one combat's
  creatures is served as removal"): (a) the 13 cards that gained `removal|you|` (Venomous
  Breath, Glyph of Doom, Abu Ja'far, …) have no answer in the interaction job read, which
  takes no sweep (`job_quality/removal.py`). (b) The shrinks of one combat's creatures
  (Plague Wight, Knight of Valor, Baneblade Scoundrel // Baneclaw Marauder: `PumpAll`,
  where the `removal` key takes a `GenericEffect` shrink only) hold `debuff_makers|any|`
  and no removal key.
- **Kept counts no reading places** (ADR-0070's amendment "each player keeps N, the rest
  go": stopped on, read as before; the candidates' numbers in its "Odd offers" and
  `~/mtg/tuner-work/cause-graph/impact/wipe-keep-n/candidates.txt`): Last One Standing keeps
  one creature in all, at random (a full sweep on both sides: your side over-reads by the
  chance it is yours); Balancing Act keeps the fewest player's count of permanents (one
  permanent a player); Stick Together keeps a party (CR 700.8d), its choice parked and its
  link untyped (0); The Day of the Doctor keeps up to three Doctors (a full sweep on your
  side). Duneblast's and Mount Doom's controller-chosen keep is built (`kept_in_all`). The Nipton
  Lottery keeps one creature at random, as Last One Standing (a full sweep); Deadly Vanity
  (Selfless Glyphweaver) is Duneblast's shape ("Choose a creature or planeswalker, then
  destroy all other creatures and planeswalkers") but its link carries no `Not:chosen` and
  no keep: a full sweep on both sides, Commander 4.4342 / 2.4604; its phase record not
  inspected. Older than the slice: `past_kept` reads the spread's mean of creatures (2.19
  on Commander) where a plain sweep reads the stated 2.73, so Duneblast's own side drops
  by 0.95 a game for one creature spared (Divine Reckoning and Cataclysm alike). Slaughter
  the Strong's and Destined Confrontation's power bound is built (ADR-0070's amendment "a
  sweep that spares 'total power 4 or less' reads what real players lost").
- **The power bound's reading runs low off limited** (ADR-0070's amendment "a sweep that
  spares 'total power 4 or less' reads what real players lost", fix round 1, the
  coordinator's G164; its "What stays known wrong" and "Odd offers"): on limited a use reads
  the measured loss a cast (2.366 opposing creatures); on Brawl and Commander the table is
  carried to the board a timed sweep is cast into, read at a mean count between its rows,
  and runs LOW: the same reading on limited gives 1.512 where the card measured 2.366 (36%
  low), since players hold this card for bigger boards than a plain sweep's (4.05 creatures
  a player on the measured casts against the path's 2.86) and the convex table read at a
  mean loses against the real spread. Measuring the board an asymmetric sweep is cast into,
  and how often, is a later measurement; do not scale the carried reading by limited's
  ratio. The thin one-creature row (0.716 on 25 casts) is read as measured. A count past the
  table's floor keeps the last row's kept creatures (stated).
- **`targets_player` left** (fix round 1, item M2): "Comet deals damage … to a creature or
  player" (Comet, Stellar Pup's 4 or 5) names a player with no "target" (CR 115.10a), typed
  as phase types "target creature or player": no structure tells them apart; held.
  The fact also misses players a text targets (the fix round's verification: 7 of a seeded
  sample of 20 cards, each false before the round too): abilities a static grants
  (Bladeback Sliver, Sorcerer's Wand, Cautery Sliver: `targets_a_player` walks the static's
  unit, which holds no instructions), clauses phase parks (Flame Wave, Lavalanche, Do or
  Die: the recovered links carry no `targets_player`). The crimes page (ADR-0070's amendment "the
  crimes page reads targeting, by the rule") holds the Slivers, Sorcerer's Wand and Flame
  Wave by their `targeted` planeswalker-damage link, and Lavalanche, Do or Die and
  Rakdos, Patron of Chaos by a ledger row (`crime_parked_target_removal_unread`); the fact itself is still missing on them, and
  Comet stays on the page by its misread `targets_player`.
- **Divine Reckoning's `keep_n_wrath|each|` comes from a bridge row's oracle match** (fix
  round 1's verification), not from structure, since the slice's row wrote the card in
  Duneblast's form. A Shape-C arm (`_keep_n_tracked_rest`) that takes the `TargetOnly` of
  `reads.chosen_by_each_player_of_their_own` would read it structurally and stand the
  bridge row `keep_n_wrath_unimplemented_choose` down for it. The row's census ("4 fire")
  does not count it.
- **`targeted` left** (fix round 1, item L1): Goblin Kites ("Flip a coin at the beginning
  of the next end step. If you lose the flip, sacrifice that creature", the creature a
  target) has no sacrifice link at all; held.

**What the crimes page slice left** (ADR-0070's amendment "the crimes page reads targeting,
by the rule", 2026-12-14; outputs `~/mtg/tuner-work/cause-graph/impact/crimes-serve/`)

- **On the page wrongly, 4:** Venom; Venomous Fangs; and Infinite Authority (the `on_host`
  entry below) and Comet, Stellar Pup (the `targets_player` entry above).
- **Off the page wrongly, 7:** Flames of the Blood Hand, Kaboom!, Unstable Footing and
  Cragganwick Cremator deal damage to "target player or planeswalker" and have no
  planeswalker link since the misreads slice (a `crime_target_…` row of the same shape
  would keep them; the link gap itself is the better fix); Barrin's Spite, Run Away Together
  and Psychic Pickpocket target what they return, but their `bounce_tempo` rows also hold
  cards that target nothing, so the rows carry no `crime_makers` twin.
- **The odd offers, settled (the coordinator's G136 and G138, after the review read each
  card):** the eight cards on the page by a planeswalker's ultimate only are ON (G136);
  Villainous Wrath's shape (a sweep whose spell targets an opponent for another effect;
  Singularity Rupture and Void too) is ON as built; Acidic Dagger and Simic Basilisk (the
  target is your own carrier) are OFF; Hate Mirage is OFF this page and ON in the "any
  targeting" slice. OFF THE PAGE WRONGLY, six more (crimes by the rule, built off, to be
  read by a row or a link): Bomb Squad and Termination Facilitator (a target that sets up
  a later kill of it, Berserk's class), Street Sweeper and Strip Bare (removal of what is
  attached to a target), Ouphe Vandals (counters a target ability an opponent controls
  and destroys its artifact), Artificer's Hex (its Aura spell targets an Equipment and
  destroys the creature carrying it).
- **A `crime_makers` twin row retires with its parent** (the review's note): the twin keeps
  its parent row's gap, so if the links later read a card's removal and not its target,
  the twin retires and the card leaves the crimes page silently: gate each twin on the
  crime view's own gap when a parent row next changes.
- **The rule's third arm is unread:** a target that is a card in an opponent's graveyard
  is a crime (CR 700.13); about 295 legal cards target into a graveyard (a text
  estimate), about 265 of them off the page: the "any targeting" slice.
- **Pump-first Auras on the page:** 58 of the toughness class's 404 cards are Auras, some
  of them pumps with a toughness drawback that players put on their own creatures
  (Tahngarth's Rage, Infectious Rage, Phyrexian Boon, Serra's Boon): on the page by "any
  targeted toughness reduction", the owner's "toughness shrinks".

**What the removal keys' part three left** (ADR-0070's amendment "the removal lanes become
labels, part three: the removal key", 2026-12-14; outputs
`~/mtg/tuner-work/cause-graph/impact/removal-key/`)

- **Aura kills and the crimes page.** The `removal|you|target` subject takes an Aura whose
  removal is of the object it enchants (`labels.removes_its_aura_target`, the coordinator's
  G132 (1)); `DeathLink.targeted` stays false for those links (the Aura permanent targets
  nothing, CR 115.1b); the crimes page reads the same Aura test (`labels.commits_a_crime`).
  An Aura whose record drops its enchant restriction (the 27 faces below) reads no enchant
  ability: none is in the key today.
- **Ledger rows the `removal` key keeps** (23 cards, eleven rows, each with a `target`
  twin) until the links read: a parked clause opening on its own event
  (`deaths._recovered_held`: Argentum Masticore, Chomping Mastasaur, Keranos, Magma
  Pummeler); a parked burn of a counted amount (`deaths._recovered_amount`: nine cards); the
  targeted half of a parked "target creature and each other" damage of an X amount
  (Brightflame; Combo Attack left the row with "before the board-wipe lanes become labels"); a
  parked destroy inside a granted body (Shackles of Treachery); a copy's added abilities
  (Callidus Assassin, Evil Twin); `OtherBatchSource` (Grim Contest, and The Great Aerie, a
  plane legal nowhere); Mega Flare's and Sonar Strike's dropped targets (phase); Injury's
  missing face; Tetsuo's parked condition. Each row also emits `crime_makers|you|`
  (`bridge_ledger._removal_rows`), so the crimes page keeps its cards by the same row.
- **A sacrifice of a permanent named with no "target" and no giver** (an Aura's "that
  player sacrifices that creature": Lingering Death, Slow Motion; the granted Flux
  enchantments; Basalt Golem's delayed one) is in no removal key: the view takes a sacrifice
  only of a target (G125 (4)). Whether an Aura's own creature sacrificed is removal is the
  same question as its destroy, which the key holds.
- **The shared removal walk's granted-body read takes no ultimate out**
  (`removal_tutors._removal_answers`' second loop skips no `out_of_reach` unit): an
  ultimate's emblem damage (Koth of the Hammer's [-5], Chandra, Spark Hunter's [-7]) is an
  answer of the walk the `*-removal` presets read. The 2HG scan holds it back on its own
  side (G132 (3)); the interaction job read reads the links since ADR-0070's amendment
  "the interaction job read reads the links" and gives neither an answer.
- **What "the interaction job read reads the links" left** (ADR-0070's amendment of that
  title, with its fix round 1; `~/mtg/tuner-work/cause-graph/impact/job-read-links/` and
  `job-read-links-fix1/`). The odd offers are settled by the coordinator's G140. Real
  removal with no link has no answer, so a cut the read scores refuses it as an upgrade
  (a plain add is unaffected) until its link exists: the 33 cards a removal-family key
  holds by a bridge-ledger row or a link gap (`out-with-key.txt`: Grim Contest, Keranos,
  God of Storms, Porcuparrot, Gimli, Mournful Avenger, Prepare // Fight, Dispatch, Hixus,
  Prison Warden, Choice of Damnations, Barrin's Spite, Argentum Masticore, Sonar Strike,
  Zenith Flare, Malik; Chaos Defiler, a gap with no key), and Galvanic Discharge,
  Harnessed Lightning, Flourishing Grapple, Trial of Agony, Spark of
  Creativity, Case of the Gateway Express, Heretic's Punishment, Spiked Pit Trap, Voracious
  Dragon, Behemoth of Vault 0, Pit Spawn, Sword of Kaldra and Wooden Stake. The taxes and
  drawbacks a granted trigger's sacrifice hands out are no answer (Kataki, War's Wage,
  Hellish Rebuke, Dismiss into Dream and six more), but The Tabernacle at Pendrell Vale,
  the same tax by "destroy", still reads 0.41. Berserk's "if it attacked this turn" is its
  link's narrowing (ADR-0070's amendment "a delayed trigger's check of its own object
  reaches its link": job read 0.57 to 0.35); left: the turned-over check ("if it didn't
  attack this turn": Nettling Imp, Norritt), which no board value reads, and the wider
  reading, every other creating clause's condition carried to its delayed body (40
  creators in `delayed-creators.tsv`: In Thrall to the Pit's kicked sacrifice reads
  unconditional). Overrated: Star Athlete,
  Rashida Scalebane (its Dragon subtype read as breadth, not as a condition),
  Papalymo Totolymo, Grothama, All-Devouring, Soul Ransom, Portal of Sanctuary, Pharika's
  Spawn and Ravenous Rotbelly (the each-opponent edict weight for an edict an escape or
  your own Zombies set off), Friendly Fire (a random amount read as a kill), Kraul
  Whipcracker (a token-only destroy at breadth 4). Known wrong: an untyped link answers
  no type (Alaborn Zealot 0.35); a recovered damage clause or a restated arm has no
  planeswalker or battle link (Burn at the Stake; Unholy Heat's six damage);
  Brightflame's targeted damage reads only as a sweep.
- **A tuner test under a real HOME rebuilds the real signals index.**
  `_tuner/swaps.need_avenues` seeds the index from `bulk_loader.default_bulk_path()`, which
  `tests/conftest.py` does not redirect, so a tuner test run outside CI's empty HOME loads,
  finds stale and rebuilds `~/.cache/mtg-skills/mtgjson/AllPrintings.json.signals.pkl` (it
  happened on 2026-12-13 from the removal key's slice): "Tests never touch the real caches"
  is not true of it. Not fixed: run every pytest as CI does until it is.
- **What the removal preset's toughness arm left** (ADR-0070's amendment "the removal
  preset's toughness arm reads its view", 2026-12-14; outputs
  `~/mtg/tuner-work/cause-graph/impact/toughness-arm/` and `toughness-arm-fix1/`). The
  four targeted shrinks with no shrink link got theirs (ADR-0070's amendment "four
  targeted shrinks get their links", 2026-12-14; Attempted Murder by the coordinator's
  G141, a kill of no fixed size). That slice left: Dark Salvation's dropped token clause
  ("Target player creates X 2/2 black Zombie creature tokens": no token link, no body
  count); Attempted Murder's Storm Crows, parked, and its count read as the dice's X (the
  parity and the two counters a result puts unread); the unbound X of Death's Approach's
  static and Foul Renewal's pump. Retribution, known wrong: its counter's link reads
  untargeted (phase's `TrackedSet`) though "the other" is one of the spell's two
  targets, and its sacrifice half ("That player chooses and sacrifices one of those
  creatures", a parked `unparsed_verb_arguments`) has no link. Dark Salvation's
  `{X}{X}{B}` is costed as one X of 3 (`X_COST_VALUE` added once, older code), so it reads
  as a 4-mana kill (0.7697) where a kill of a 3-toughness creature costs 7 mana; and
  Death's Approach reads 0.8148, above Murder's 0.7897, though its X is often 0 early
  (Quag Sickness on main reads the same way): the review's notes for the owner. The
  recovery stage's `debuff` read of a pump's "where X is …" binding sentence now serves no
  card in the bulk (Foul Renewal, its one card, is rewritten first by the parked pump
  row): the shared read stays for its other verbs; retire the debuff arm when its
  canaries allow (`test_phase_gaps_damage.py`, `test_phase_gaps_resources.py`). The SwitchPT misread above ((d), LEFT) put Mannichi, the Fevered Dream and Mangled
  Soulrager in the preset until fix round 1, which counts no switch; Retribution's "the
  other" takes it out. Retribution, Nuclear
  Fallout and Witch's Vengeance leave the 60-card interaction row altogether (no
  board-wipe key and no other arm reads them). The owner ruled the odd offers out ("Leave
  them out", 2026-12-14; fix round 1): no power / toughness switch and no static that
  raises power as it lowers toughness counts (Twisted Image, Guise of Fire, Boon of
  Emrakul), nor a shrink a power-raising static grants (Consuming Fervor). Left in,
  as on main (the coordinator's G139 (3): the ruling covers the cards that would newly
  count): Unstable Mutation, a +3/+3 Aura whose OWN upkeep trigger puts -1/-1 counters
  on its creature, and four Auras whose +N/-N is activated or a sacrifice (Flowstone
  Blade, Flowstone Embrace, Pemmin's Aura, Crown of Suspicion).
- **`on_host` read off the trigger's event.** `deaths` marks a link `on_host` where the
  trigger watches the enchanted creature (`event is tree.card_enchant_filter`), whatever
  the instruction takes, so Venom, Venomous Fangs and Infinite Authority ("destroy the
  other creature") read as killing the creature they enchant: the `target` subject and the
  no-board interaction count take them (the owner was shown them in his 41), and the
  removal number counts each once (`repeatable` false). Fixing it moves the number: a
  scored slice.
- **Targeted removals read untargeted.** Seven legal cards whose text targets the
  permanent they remove have no `targeted` link and so no `removal|you|target`: Dead
  Ringers, Friendly Fire, Impact Resonance, Inquisitor's Snare, Arcum's Whistle (a delayed
  kill of its target, G119 (1)), Six-Sided Die, Alpha Brawl (in the key before, it leaves
  the no-board count). Two shapes (the dump's links): a removal the recovery stage reads
  from a parked clause carries no `targeted` (Arcum's Whistle, Dead Ringers, Friendly
  Fire, Impact Resonance: verb `Unimplemented`), and a typed destroy or damage of an "it"
  / "that creature" after an earlier target (Inquisitor's Snare, Six-Sided Die, Alpha
  Brawl). Read by the subject and `labels._sacrifices_its_target` only (no number). The
  crimes page keeps all seven by ledger rows (Six-Sided Die by its exile row's twin);
  the `target` subject and the no-board count still lack them.
- (low) Gilded Ambusher's "deals damage to them" (each opponent) is read as damage to a
  creature (in the key on main and here; since fix round 1 it is also out of the `burn`
  preset, where it was on main by the key: its "deals damage to them" (each opponent)
  holds no `direct_damage`): one more of G125 (1)'s shape.
- **Incriminate and Star Athlete** hold a targeted sacrifice the view does not take (the
  player picks one of two targets; the controller may decline): as G125 (4) words it.

**What the removal keys' part two left** (ADR-0070's amendment "the removal lanes become
labels, part two", 2026-12-14; outputs `~/mtg/tuner-work/cause-graph/impact/removal-keys-2/`)

- **Eight cards keep `bounce_tempo` by five ledger rows** until the links read their return:
  a `Bounce` of a `TrackedSet` a choice made (Barrin's Spite, Planar
  Overlay; `reads.just_chosen` reads a choice just before the return); a trigger's own object on an
  attack or a damage event (Contempt, Dissipation Field; `_EVENTS_ON_THE_BATTLEFIELD`, as
  Hixus); Decoy Gambit's dropped per-opponent target (phase); an `And` with a `Not` arm
  (Raise the Palisade); a recovered return to a hand (Consuming Tide, Psychic Pickpocket:
  `deaths.RECOVERED_ROUTES` has no route for it, though the mass-bounce lane reads Consuming
  Tide's parked return; adding the route moves links and numbers: a slice of its own).
  Planar Overlay's return is also land removal, which neither the lane nor the links read.
  Barrin's Spite's "Their controller chooses and sacrifices one of them" is the same
  TrackedSet gap: no edict link either.
- **Your own permanents returned to hand** (the Aloras, Getaway Car, Obelisk of Undoing, The
  Eagles Are Coming!, Zara) are served by no bounce or rescue key now. The page that wants
  them, the "Self-bounce recast engines" extra (`permanent_recast|you|replay`), never held
  them: `crosswalk.replays_own_permanent` reads only a `Typed` filter with controller You,
  so Barbarian Guides's "Return that creature" (a `ParentTarget` after "target creature
  you control"), the Aloras' attacking creature and Obelisk of Undoing's "you both own and
  control" all miss it. An own-return read over the links would bring back 12 legal cards
  (Zara, Anzrag's Rampage and Nahiri, the Harbinger already hold `cheat_into_play`). THE
  OWNER'S RULING (2026-12-14): "Yes, in a later slice": built with the blink and replay
  work, scored; never as removal.
- **Erosion and Cleansing enter on a destroy a player may pay to stop** ("unless that player
  pays {1} or 1 life"; "unless any player pays 1 life": links not `certain`), as main's lane
  already served Dwarven Driller and Lava Blister. The owner's "not served" ruling names
  land SACRIFICES a player may decline; whether an "unless" destroy belongs on the "Land
  destruction" page is unruled.
- **Remove Enchantments stays in `bounce_tempo`** (a leftover of part one's keys the review
  met) though its returns are of enchantments you own (its destroy half is real removal).
  Since the board-wipe keys' part one it holds `mass_bounce|any|` too, by the same link
  (the coordinator's G154: known wrong until the link's `whose` reads "you both own and
  control" and "Auras you own" as yours).
  Become Anonymous, the other, is done (ADR-0070's amendment "the removal keys' part two:
  its odd offers fixed at their cause").
- **Left by the odd offers' fixes** (that amendment; Paroxysm, Lluwen, Imperfect
  Naturalist, Hibernation Sliver, Get Out and Become Anonymous are done):
  - Paroxysm now also holds the `removal|you|` key, as Yoke of the Damned does (right by
    its text; since the removal keys' part three, by the view, with the `target` subject by its Aura spell
    (G132 (1); the link itself is not `targeted`, CR 115.1b)). Its trigger repeats each upkeep until a land is revealed; the
    number reads one take at the one condition value (an Aura on its creature counts once),
    a floor.
    The owner kept it in the removal row ("In, as built", 2026-12-14); the +3/+3 it gives
    the enchanted creature on every upkeep that reveals no land is weighed by no number.
  - From the review: `_dropped_owned_targets` matches type words inside any "you own" phrase
    of the same description; at v0.133.0 that reaches Become Anonymous alone, and the pin
    bump's census is what would show a future over-match. Remove Enchantments' "destroy all
    other enchantments" link reads `whose yours` on main, though the item above calls its
    destroy half real removal: re-read the card before acting on either.
  - A granted activated ability on its holder is read as yours (CR 602.2): the "any" side
    (a page watching any creature leave) no longer counts an opponent's Sliver bouncing or
    damaging itself, as it never counted an opponent's granted cost.
  - Left by "a put of milled cards is a card leaving your graveyard" (ADR-0070's amendment of
    that name; the put of milled cards itself is done): the "cards leaving your graveyard"
    need still does not see (a) three milled sets behind another clause, which
    `reads.milled_set` (the nearest earlier clause) does not reach: Elvish Elegy (a parked
    perpetual pump between), Ripples of Undeath (a `PayCost`), Locke, Treasure Hunter (a
    `Token`, which can make what a back reference names); no one walk covers the three
    without moving `earlier_clause`'s other readers; (b) a put from a graveyard on a
    library that is no milled set (81 cards, 80 Commander-legal: Glowspore Shaman, Academy
    Ruins, Haunted Crossroads; the read takes only `change_zone`); (c) a `ChangeZone` with
    no typed origin whose filter names a graveyard (56 cards, 53 Commander-legal:
    Counterbore, Extirpate, Gerrard, Weatherlight Hero), which `zone_change_origins`'
    filter arm would admit; (d) a permission to cast or play cards from your graveyard
    that is no milled set: the read counts only Ark of Hunger's and Tablet of Discovery's.
    By structure (phase's `GraveyardCastPermission` static, or a graveyard keyword granted
    to cards in a graveyard), 125 cards hold one, and about 61 of them supply the need
    neither by the read nor by a key (`permanent_recast`, which reaches 29 of the 33
    self-permissions and 33 of the 46 other-card statics): Yawgmoth's Will, Underworld
    Breach, Past in Flames, Snapcaster Mage, Kess, Dissident Mage, Chainer, Nightmare
    Adept, Kethis, the Hidden Hand (Six enters the page by its mill-and-take, not by its
    retrace grant; census
    `~/mtg/tuner-work/cause-graph/impact/review-milled-put-leaves-graveyard/perm-census.txt`).
    Each of (a) to (c) moves a card out of a graveyard (603.10a names the triggers that
    watch for such a move); for (c), whose graveyard it is needs reading (much of it is
    graveyard hate aimed at an opponent).
    Census: `~/mtg/tuner-work/cause-graph/impact/milled-put-leaves-graveyard/census.txt`.
  - The proof kit's quick mode warns UNVERIFIED only when `impact.py`, `bodies.py` or
    `deaths.py` changed; a change in `terms`, `legacy`, `supplies`, `labels` or
    `crosswalk/reads` gets no warning (a `draws.py` change is still seen: draw links and
    cards gained are dumped), and need pages with no link read are never dumped (how
    Lluwen's page above moved unseen). `docs/proof-kit.md`'s blind spot 9 is inexact: a
    fill need whose keys include `sacrifice_outlets` is dumped.
  - Lluwen's put is done (ADR-0070's amendment "a put from among the milled cards is read as
    the card says": phase's `TrackedSetFiltered` form, read by `reads.milled_set`; no
    `creature_recursion` key, no graveyard-fill need). Left: its second ability, "Create a
    1/1 black and green Worm creature token for each land card in your graveyard", gives it
    no need for land cards reaching your graveyard as a commander (the need builders read a
    graveyard `ZoneCardCount` only in a condition, `need_builders._condition_need`, never
    in an amount such as this token count; Glowspore Shaman has the need by its put alone). Whether such a count should open the need, and for which cards, is a need
    slice of its own.

**What the removal keys' part one left** (ADR-0070's amendment "the removal lanes become
labels, part one", 2026-12-14; outputs `~/mtg/tuner-work/cause-graph/impact/removal-keys/`)

- **From its review (2026-12-14), the next slices.** (i) The four phase misparses served as
  exile removal are fixed (ADR-0070's amendment "four phase misparses the exile-removal key
  exposed", 2026-12-14: Chandra, Fire of Kaladesh; Hate Mirage; Tetravus and Faerie Artisans;
  Nahiri's Warcrafting). Its HELD "created with" cards are done by ADR-0070's amendment
  "own-token cleanups" (2026-12-14: the link carries `tokens_only`; what it left is the
  next entry). Hate Mirage targets creatures you don't control, a crime as cast
  (CR 700.13), but leaves the crimes page with its exile key, and the crimes page that reads
  targeting (2026-12-14) takes it back only if the owner rules a crime by a spell that
  removes nothing of an opponent's a crime of the page's (its odd offer). (ii) DONE by that
  slice: THE CRIMES PAGE read the keys: three untargeted exiles were
  on it (Foreboding Steamboat, Grasping Giant, Sothera, the Supervoid; Tetravus left with
  (i)); a serve
  reads idents only, so reading `targeted` needs a new ident, and Aura spells
  (Crystallization, Morgul-Knife Wound) target as cast (CR 303.4a) and must stay: the
  `removal` key's slice. (iii) Constricting Sliver's granted exile "until ~ leaves the
  battlefield" carries its duration on a `GrantTrigger` (`UntilHostLeavesPlay`) the links
  do not read: it is in `exile_removal` and missing from `exile_until_leaves` (main missed
  it too).

- **From the own-token cleanups (2026-12-14), for the coordinator.** (a) A `tokens_only` link
  whose tokens can be another player's (Tombstone Stairwell: "each player creates"; Arcane
  Artisan; Dual Nature) still feeds death and leave waits on every side
  (`deaths.feeds`, `need_reads._death_rung`: a repeatable one is a supplier) but counts 0
  there (`impact.counted_links`), and `impact.bodies` counts only the controller's tokens:
  Tombstone Stairwell sits on the 24 Commander "opponents' creatures dying" pages at 0 (main
  1.1900) and on any-creature pages at its own bodies, 3.4075 (main 5.2578). Candidates: as
  built; the link counted on need pages only (main's numbers, every token at the board's
  token share); the tokens made for other players counted (no reader). (b) Saproling Burst,
  whose tokens are only yours (its token instruction is parked), is `either` and so a
  supplier on opponents' death pages too.

- **From the four misparses' review (2026-12-14); both already true on main.** (a)
  `deaths.feeds` checks `tokens_only` but not a `Token` narrowing: a link narrowed to tokens
  that is not `tokens_only` can feed a wait that watches a NONTOKEN permanent. Tetravus and
  Faerie Artisans, the cards that showed it, now carry `tokens_only` and left Tokka &
  Rahzar, Unsupervised's and Genku, Future Shaper's pages (own-token cleanups, 2026-12-14);
  Dual Nature's same-name exile (narrowed `SameNameAsParentTarget`, `Token`; not
  `tokens_only`) still sits on Genku, Future Shaper's and Tokka & Rahzar, Unsupervised's
  nontoken pages at 0.1803 (main 0.6219). (b) The same
  exile-and-return-transformed sentence written with "it" makes no link at all: Jecht,
  Reluctant Guardian and Conqueror's Galleon type the exile on `ParentTarget` with no
  earlier object, so they lack the self-blink fact Kytheon, Jace and now Chandra hold; the
  row's grammar rightly takes "her" / "him" / the card's name and never "it". (c) Hate
  Mirage targets creatures you don't control (a crime as cast, CR 700.13) and is off the
  crimes page with its exile key; the crimes page that reads targeting keeps it off (it
  removes nothing of an opponent's): an odd offer of that slice.

- **Twelve cards keep a key by a ledger row** until the links read their clause:
  `exile_until_leaves` Hixus, Prison Warden (a combat-damage event's object) and Cloak and
  Dagger, Entwined (a target slot inside an `Or`); `exile_removal` Krond the Dawn-Clad,
  O-Kagachi, Vengeful Kami, Stalking Leonin, Time to Reflect, Kaya, Spirits' Justice (the
  recovered exiles above), Dispatch and Six-Sided Die (an exile of an earlier ability's
  `ParentTarget`); `fight_makers` Gimli, Mournful Avenger (held recovered clause), Mythos of
  Illuna (the "instead" copy's added fight), Prepare // Fight (no phase face).
- **Your own permanents exiled until the card leaves** (Glorious Protector, Phantom Steed,
  Mardu Siegebreaker, Yannik, Idris, Abdel Adrian: the owner's blink decision (2) of
  2026-12-13) left `exile_until_leaves` and no blink key serves them until the blink family's
  maker key is built. Intellect Devourer's leaving it opened the membership floor's
  commander-damage fallback (`voltron_matters|you|carrier`): its only other plan was the key.

**The blink link gaps left** (ADR-0070's amendment "before the blink lanes become labels:
the link gaps the census found", 2026-12-13; census
`~/mtg/tuner-work/cause-graph/drafts/design-blink-label.md`, outputs
`~/mtg/tuner-work/cause-graph/impact/blink-link-gaps/`)
  From the fix round's verification (2026-12-14): Zuko, Conflicted's and Sol'Kanar the
  Tainted's exile mode is timed at its earliest turn (the trigger is mandatory and each mode
  is chosen once, so the exile is in fact forced only by the fourth trigger): the
  coordinator's reading, main's convention for Sol'Kanar; a later timing slice may read it
  at the fourth trigger.

- **A trigger's own object on a combat event** (Gossip's Talent's "exile it, then return
  it" on combat damage, Jecht, Reluctant Guardian; Meandering Towershell's attack trigger):
  `deaths._EVENTS_ON_THE_BATTLEFIELD` holds four events; adding combat damage
  (`CombatOnly`, CR 510.2) and attacks (CR 508.1a) gives their blink links and also moves
  ten cards that are no blink (self-bounces such as Cartographer's Hawk 0 to 0.9189 yours
  on Commander; Contempt and Hixus, Prison Warden into the removal row) and the DEATH L48
  recount (`verdict-g2-trial-vs-g1.txt`). The coordinator's call; the return read
  (`reads.returns_what_it_took`) is in place.
- **Frenetic Sliver's flip-gated self-blink**: the shared effect walk drops it as the card's
  own drawback (`reads.is_own_drawback`); a link needs that walk, which every lane reads, to
  keep a self-exile the same outcome returns.
- **Cosmic Intervention's replacement** ("exile it instead. Return it …"): no link shape
  holds a replacement that changes where a leaving permanent goes (CR 614.1a); phase also
  writes the replaced object as the card itself.
- **Kaya, Ghost Assassin's creature arm** (phase types "Exile Kaya" alone) and **The Best of
  Both Worlds** (the exile's object written `Any`): a `misparsed_shapes` row each.
- **`DeathLink.any_number` is read by nothing**: a count its controller picks (Eerie
  Interlude; Descent of the Dragons) reads `targets` 1 in the removal number and on the
  leaves pages.
- **`DeathLink.under` reads `owner` for a return that states no controller**: phase writes
  no `enters_under` for "under its owner's control" nor for none, which CR 110.2a puts
  under the ability's controller (15 links on 15 cards, 11 legal: Yorion, Sky Nomad;
  Unyielding Gatekeeper; the nine legal back-face Sagas returned "(front face up)", The
  Argent Etchings …); the same player wherever the controller owns the permanent.
  Unyielding Gatekeeper's "If you controlled it, return it" is under your control by CR
  110.2a; read `you` with `whose` either, `blinks` would drop it though only your own
  permanent returns, and `deaths.kept_by_you` (ADR-0070's amendment "an exile returned
  under your control is removal") would make it removal: settle before reading it `you`.
- **An exile returned under your control: what you gain, and the end-step exile**
  (ADR-0070's amendment "an exile returned under your control is removal"): the creature
  Housemeld or Vindictive Triumph puts under your control is no body the numbers count,
  and Vindictive Triumph's "Exile it at the beginning of the next end step" reads as a
  creature of your own removed (`whose` `yours`), though an opponent owns it (right where
  it was aimed at your own creature), with no condition though it follows the
  conditional return. Settled by G142: no blink maker (reading A); a creature of your
  own taken this way returns as no creature (Housemeld) or is exiled at the next end
  step (Vindictive Triumph). Two latent notes of the fix round's verification:
  `impact._upgrades_read`'s `full()` does not go through `impact.read_side` (no
  `kept_by_you` link has an "instead" upgrade today); and the proof kit's link-values
  worker records a `yours` value (about 0.84) for the kept links that no number reads.
- **Koya, Death from Above's return reads `now`**: phase writes "If you don't, return that
  card" as the `sub_ability` after its `CreateDelayedTrigger` ("At the beginning of the
  next end step, you may pay {3}{B}"), outside it; the text returns it at the next end
  step (a `misparsed_shapes` row). Gilraen, Dúnedain Protector's next-end-step arm is no
  fact either.
- **`returns` `leaves` overstates three cards**: Synod Sanctum and Safe Haven return what
  they exiled by the card's own sacrificing ability, Helvault on its going to a graveyard,
  so an exile or bounce of the card leaves the cards exiled; a value of its own before a
  protection read uses `returns`.
- **A module constant bound twice** (fixed at its cause, no behaviour changed):
  `reads._CHANCE_TAGS` was bound twice (`{RollDie, Vote}`, then `FLIP_COIN_TAGS |
  {RollDie}`); the second won at import, so every reader read it. The first binding is
  deleted, and `_field_names` (two equal definitions) is down to one;
  `test_no_duplicate_bindings.py` guards the links, lanes and crosswalk modules. Open,
  scored question: `parked_otherwise_weighed` refuses no vote (Vault 11: Voter's Dilemma
  is the one candidate card); whether it should is a separate slice.
- **What the blink keys left** (ADR-0070's amendment "the blink lanes become labels: the
  maker key and the self-blink key"; census `impact/blink-keys/`): four bridge-ledger rows
  keep `blink_flicker|you|enabler` on Kaya, Ghost Assassin (her creature arm, a phase
  misparse), Frenetic Sliver, Cosmic Intervention and Gossip's Talent (the held link gaps
  above); each retires when its link exists. Three cards that blink only themselves have no
  link and keep `self_blink` by three more rows (the coordinator's G130 (1)): Cosima, God of
  the Voyage (its return is a trigger the exile grants the exiled card), Lae'zel, Githyanki
  Warrior (a trigger its cast grants itself), Meandering Towershell (its attack trigger's
  own object); each retires when the leave walk reads that shape. The
  Best of Both Worlds: no maker and no ledger row (G127 (3)); the view as built would admit
  its link once it exists (`whose` yours, `under` owner), so that link's slice must keep it
  out. (The membership floor's LOW `blink_flicker|you|` "worth blinking" mark is deleted:
  ADR-0070's amendment "the blink family: the floor's oracle-text mark is deleted".)
- **What the floor mark's deletion left** (ADR-0070's amendment "the blink family: the
  floor's oracle-text mark is deleted"; census `impact/blink-floor/`): seven
  Commander-eligible cards that held the mark now open neither "Blink / flicker" nor "ETB
  value to re-deliver", since `self_etb_payload` does not take their enters value
  (Ambrosia Whiteheart, Candlekeep Sage, Garna, the Bloodflame, Lobelia, Defender of Bag
  End, Miles O'Brien, Transporter Ops, The Sentry, Golden Guardian, Tuvok, Chief Tactical
  Officer): whether the payload read should take any of them (Garna's return, Lobelia's
  exile to play, Candlekeep Sage's granted enters draw) was read by the review: Candlekeep
  Sage (a draw its grant gives commander creatures on entering or leaving, which a blink
  re-delivers twice: the parsed read misses granted triggers) and Lobelia (each entry
  exiles new cards it can play) deserve the avenue; Garna (and Twilight Shepherd in the
  99) only return what died that turn: arguable; the two self-bounces, The Sentry's token
  for an opponent and Tuvok are rightly out. The coordinator's G135: merged as built; the
  payload read's two gaps are a small slice of their own. The
  `blink` preset's maker filter (`lanes.blink_flicker_is_maker`,
  `blink_flicker_maker_present`, `theme_presets._blink_maker_concept` /
  `_blink_maker_from_signals`) now filters nothing out, every `blink_flicker` signal being
  the HIGH maker's; reading the key directly is a simplification for a later slice.
  `text_reads._self_etb_value` stays for the floor's `wants_cloning` arm and
  `value_engines`' tail B, both oracle-text reads.
- **The flicker extra is not typed by what the maker can take** (the coordinator's G130 (2)):
  `signal_specs._shared._FLICKER_EXTRA` serves every `blink_flicker|you|enabler` and
  `self_blink|you|` card on "Creatures entering — yours", so a maker whose links take only
  lands (Wormfang Newt, Wormfang Turtle: "exile a land you control" until they leave; Ruin
  Ghost, Landfill, Gandalf, Shadow's Foe before them) is offered on a creature page. A typed
  extra (by `DeathLink.types` / `creature` of the maker's links) is a later slice.
- **The back-face turn is keyed on transforming layouts** (the blink keys' review): CR 712.11
  returns any double-faced card front face up, modal ones included, which the layout set
  leaves out. No modal double-faced or flip card on the bulk has a self-return link (0,
  2026-12-14), so nothing is misread today.
- **Cards that return as another face are offered on no entering or leaves page through the
  flicker extra** (the blink keys' review; the coordinator's G133: as built): 24 cards
  (Kytheon, Hero of Akros; Crystal Fragments; Jin-Gitaxias) leave both blink keys by G122
  (1), so 15 lose "Creatures entering", all 24 "Leaves the battlefield" and two "Permanents
  entering" as extras; each does leave and re-enter once as a new object, and the
  commander leaves needs still read their leave links. Revisit with the typed extra.
- **Lumbering Battlement's dropped "until it leaves the battlefield"** ("exile any number of
  other nontoken creatures you control until it leaves the battlefield"): phase writes
  `duration: null` where Glorious Protector's same clause has `UntilHostLeavesPlay`, so the
  link reads `back ""`; the census's 13 own until-leaves exiles (the owner's boundary (2))
  miss it. A `misparsed_shapes` row; no number moves (the removal number counts an
  until-leaves exile as leaving).
- **An exile until the card leaves, what is left (ADR-0070's amendment "an exile until the card
  leaves").** (a) The count of opposing NONCREATURE permanents removed (`noncreature_impact`) still
  counts an Oblivion Ring's artifact whole: about 5% HIGH. (b) A host that ends itself: Static
  Prison's creature is away .835 of its turns where its kind reads .95; Parallax Wave (fading)
  likewise. (c) Hostage Taker's card may be cast by its controller, and then never comes back: LOW.
  (d) A Vehicle's curve rests on two cards (Detention Chariot and Mysterious
  Limousine, 21,807 casts). (e) Four Sagas exile "until this leaves" and are sacrificed after their
  last chapter, and read as if they stayed (Summon: Ixion, Battle at the Helvault, Vault 13:
  Dweller's Journey, Trial of a Time Lord: HIGH, no play); mark an `until_leaves` on a Saga with its
  chapters left. (f) Palace Jailer (until an opponent becomes the monarch) still reads one whole
  removal: HIGH, no play.
- **A return to hand, what is left (ADR-0070's amendment "a creature returned to its owner's
  hand").** (a) SHIPPED 2026-12-25 (ADR-0070's amendment "a creature put into its owner's library"):
  the place, the share of its turns away and the draw it costs its owner. Left there: a return to
  hand is not split by the spell's speed, as a move to the top is; the owner's choice by the
  creature's worth (HIGH); Unexpectedly Absent's place, beneath the top X, which nobody counted; two
  misreads in phase's tree for our parser, Endless Detour (its nonland permanent is looked for in a
  graveyard) and Tolarian Contempt ("they control" read as you control). (b) The
  count of opposing NONCREATURE permanents removed (`noncreature_impact`) still counts one returned
  to hand whole: HIGH, not counted. Three more of the library's: Ether Well's draw stays whole
  though its red creature goes to the bottom (HIGH); Plow Under's two lands are counted as one, in the
  removal and the draw (LOW); `families._leave_used` and `paid`'s `bought` for a permanent that is no
  creature have no test (Rootrunner alone reads otherwise). (c) The mana of the second cast: a tax on the opponent, for
  `cost_impact`'s opponents' part. (d) Unread: the opponent's "enters" abilities used again (the
  reading errs HIGH); a flash or instant bounce in combat, which takes a blocker or an attacker out
  of that fight (LOW); the Auras and counters it loses (LOW). (e) `DeathLink.recast` under a hand-back exile
  (Fear of Abduction, row `EX.1`): the host's stay and then this curve. (f) Reflector Mage reads one whole removal: phase parks "That creature's
  owner can't cast spells with the same name ... until your next turn" (`Unimplemented`,
  `DeathLink.bar` `next_turn`). Type that sentence in the tree; then read the hand curve one round
  later (Commander .627 to about .42, limited .766 to .51).
- **A granted until-leaves exile reads `back ""`**: `deaths._comes_back` reads an ability
  with no unit (a granted one) for `blink` only, so Constricting Sliver's "Sliver creatures
  you control have 'When this creature enters, you may exile target creature an opponent
  controls until this creature leaves the battlefield.'" is read as an exile for good.

**The removal link gaps left** (ADR-0070's amendment "before the removal lanes become
labels: the link gaps the census found", 2026-12-13; census
`~/mtg/tuner-work/cause-graph/drafts/design-removal-label.md`, outputs
`~/mtg/tuner-work/cause-graph/impact/removal-link-gaps/`)

- **A recovered exile has no route.** `recovery.mark_unread` keys the exile family on
  phase's tag, and a parked exile's concept is `change_zone`, so its stated condition is
  not marked (Krond the Dawn-Clad's "if it's enchanted", Stalking Leonin's "if it's
  controlled by the chosen player"); "that player" (O-Kagachi, Vengeful Kami) and "for each
  other player" (Kaya, Spirits' Justice) are not in its reading; Time to Reflect is the one
  clean card. Read in a trial build with every exile (not kept): Sculpted Sunburst and Selective
  Obliteration read as full sweeps (6.496 and 4.021 on Commander) where each keeps
  creatures. Needs: the mark keyed on the recovery's token, a side mark, a keep count.
  Until then the bridge-ledger row `parked_mass_exile_unread` keeps their `mass_removal`
  key (the board-wipe keys, part two).
- **A recovered mass destroy of what a row reads** (Gauntlets of Chaos' "destroy all Auras
  attached to them"): held; what it spares is not in the reading.
- **Phase binds a damage instruction's target to the wrong object** (each a
  `misparsed_shapes` row keyed on structure): Dead Reckoning (its "target creature" written
  as the "it" of the graveyard card: yours 0.4501 on Commander, either by the text);
  Cragganwick Cremator ("target player or planeswalker" lost, read as damage to the card
  itself: yours 0.8831, none by the text); Vial Smasher the Fierce and Curse of the Pierced
  Heart (the planeswalker "that player controls" written `controller: You`, facts only).
  Mythos of Illuna: phase drops the copy's added fight.
- **"Destroy the rest"** (Divine Reckoning, Last One Standing): phase writes the rest as the
  set chosen; a row writing the destroy of what was not chosen, with its keeps, closes it.
- **Flanking a static grants** (Agility, Sidewinder Sliver; CR 702.25a): no phase node; a
  builder of the keyword's own trigger on the holder (Suq'Ata Lancer's printed one reads
  0.0624 on Commander).
- **Bounces left**: an "it" a choice or a parked sacrifice named (Barrin's Spite, Run Away
  Together, Planar Overlay, Decoy Gambit, Slogurk, the Overslime, Together Forever,
  Barbarian Guides); Raise the Palisade's chosen type; the recovered bounces (Consuming
  Tide, Psychic Pickpocket); a trigger's own object on events outside
  `deaths._EVENTS_ON_THE_BATTLEFIELD` (Dissipation Field's damage event); Kiora, Master of
  the Depths' emblem (an ultimate, the removal family's Q5); Prepare // Fight's dropped face.
- **`targeted` on the recovered links** (the rebase onto the removal labels' facts): Chandra,
  Bold Pyromancer's [-7] planeswalker link reads targeted (her ruling: it "targets only the
  player"; the recovery marks do not say which arm of a mass clause the target is). Light Up
  the Night's "that target" carried no `TARGET_OBJECT` mark (Nahiri's Wrath's "each of up to X
  target creatures and/or planeswalkers" does since "before the board-wipe lanes become
  labels") (their links are held since fix round 1:
  an X amount). Needs: a mark on the target arm's own types.
- **A recovered clause that opens on its own event is held** (fix round 1): "When …,",
  "Whenever …," or "At …," at the head of a parked clause is a condition neither the terms
  record nor the recovery marks, at a moment the unit's delivery does not give
  (`deaths._recovered_held`). Gimli, Mournful Avenger ("When this ability resolves for the
  third time this turn": a count), Keranos, God of Storms ("Whenever you reveal a nonland
  card this way": read at cast, where it comes on each of your turns), Magma Pummeler
  ("When one or more counters are removed from ~ this way": read at cast, where it comes as
  it is dealt damage), Hans Eriksson ("When you put a creature card onto the battlefield
  this way"), Argentum Masticore ("When you discard a card this way", under the
  controller's own "unless you discard": what is paid when it can be, the discard, or the
  sacrifice in its place). Needs: the event read as a trigger of its own, its
  qualifier a condition (G48), its delivery the event's.
- **A recovered damage clause of no stated amount is held** (fix round 1): an X or a count
  the shared grammar cannot place is not read as a kill of any creature
  (`deaths._recovered_amount`): Porcuparrot (the times it mutated, 0 unless it mutated),
  Mount Velus Manticore, Zenith Flare, Morgue Burst, Ian the
  Reckless, Voracious Dragon (Goblins devoured), Rumbling Aftershocks (times kicked; its
  "kicked spell" qualifier is a condition by G48), Sentinel Tower (its trigger phase cannot
  type), Toralf, God of Fury's excess, Invasion of Tarkir's "X plus 2", and the planeswalker
  and battle links of such clauses (Bonfire of the Damned, Light Up the Night, Nahiri's
  Wrath). Needs: a grammar read of the count onto the link's `counts`, as a typed counted
  amount is read.
- **Main's older recovered damage links read no amount** (`deaths._recovered_link`'s, not
  this slice's): 70 cards hold one, 21 of them (19 legal somewhere) state a fixed amount the
  grammar reads (`clause_grammar.stated_damage`: Chandra Nalaar 10, Razor Boomerang 1,
  Shuriken 2, Trailblazer's Torch 2, …), each read as a full kill; 49 state an X or a count.
  Left as they read (fix round 1 changes only the slice's links). The two same-name riders
  among the 21 (Homing Lightning 4, Izzet Staticaster 1) read their amount since "a parked
  same-name rider is narrowed and sized as the typed one is", so 19 remain.
- **A same-name rider's share is the token share, carried; limited's the stated half**
  (seen with Homing Lightning, Bile Blight, Maelstrom Pulse; ADR-0070's amendment "a same-name
  rider reads the token share on singleton boards"): on the Commander and Brawl boards
  `Board.names` reads `SameNameAsParentTarget` at the board's `token` share, an upper bound
  marked carried (`Board.names_carried`); limited keeps `other_narrowing` 0.5. Left: a
  measured same-name share (the creatures that share a name with the one aimed at) on every
  board; the share on your own side (the token share pooled over every board is read on both
  sides); Izzet Staticaster's {T} still counts once ("a recovered reading"). A `DistinctFrom`
  beside the same name reads no second share (ADR-0070's amendment "a same-name rider typed
  with 'other than the target' reads like the others").
- **Detention Sphere's targeted half is under-read on limited** (the `DistinctFrom` slice's
  review, 2026-12-14): its `Not` ("not named Detention Sphere") reads the targeted exile at
  0.408 (per use 0.506, where a plain kill reads 0.915), so on limited the card's number is
  its rider at a stated half.
- **A typed trigger's event qualifier reads no condition** (seen with Rumbling
  Aftershocks): a filter on the event ("Whenever you cast a spell from your graveyard" —
  Burning Vengeance; "a black spell" — Deathbringer Liege) is read as no condition by the
  typed links too, where G48 gives the condition value until the event's rate reads it;
  only an event phase writes as the trigger's condition (the L48 rows) takes it.
- **Burning of Xinye's "You destroy four lands you control"** reads either side's:
  `deaths._recovered_side` never gives yours (facts only: lands, which no number reads).
- **Aggressive Biomancy's X fights** read as one fight (one copy's added trigger): a floor.

**From the cause-graph exploration (2026-11-27, grilled 2026-11-28; `docs/plans/cause-graph-exploration-2026-11-27.md`, results in `~/mtg/tuner-work/cause-graph/`)**

- **One queryable store for the analysis-side data** (2026-12-01; Dan's request after the
  17Lands replay files went from about five minutes a pass to under a second as tidy Parquet
  tables read through DuckDB). The data that is analysed after the fact, and that no shipped CLI
  reads on a hot path, sits in many shapes: the Untapped snapshots and per-card results
  (`<cache>/untapped/meta/*.json`, `card-stats/`), the scoring runs' outputs
  (`~/mtg/tuner-work/w-*/misses-*.json`, scoreboards, tune JSONs), the measurement outputs
  under `~/mtg/tuner-work/cause-graph/impact/`, and now the tidy 17Lands tables
  (`cause-graph/17lands-tidy/`, loader `impact/replay_tidy.py`). Give them one DuckDB view
  layer (Parquet files written once per snapshot or run; views across runs and sets), so a
  question across runs is a query and not a new script. It stays outside the shipped package:
  no skill gains a DuckDB or Arrow dependency. Judged and NOT proposed for the rest (measured
  2026-12-01: `CardPool` loads warm in 0.4 s at 0.67 GB a process): the per-card concept trees
  are key-to-nested-blob lookups, which SQLite serves; the write-back memo sidecars are written
  by parallel tunes, and DuckDB allows one writing process a file; deck-forge's session state
  and the deck files are small documents; the committed test snapshot has to stay a diffable
  text file. Two things worth revisiting only if they start to hurt: card search as a query
  over a Parquet export of the pool beside the pickle (memory across six parallel tunes; search
  speed), and the signals index as a table.
- **A stay per kind of non-creature permanent: sized and shelved** (2026-12-01, Dan's decision
  after a sizing run; plan `~/mtg/tuner-work/cause-graph/drafts/plan-e33-stay-by-kind.md`, its
  check `plan-check-e33.md` with 14 changes to adopt before any run, sizing
  `impact/e33-sizing/report.txt`, PROVISIONAL and unreviewed). The single `other` row of
  `stay.json` is wrong kind by kind: on the 25 sets, mana value 0 to 2, share still in play
  1 / 2 / 3 / 5 own turns after the cast: pooled .81 / .71 / .65 / .54; Equipment .95 / .92 /
  .90 / .85; an Aura on your own creature .67 / .53 / .43 / .28 (the creature row of mana
  value 3); land and other Auras .91 / .87 / .84 / .78; other artifacts 10 to 20% under the
  pooled row. For the cards that read it the numbers would move far (Equipment +37% on
  average, friendly Auras -29%, other artifacts -17%). But only the LIMITED board reads the
  table, 498 of 5,797 Commander-legal non-creature permanents read it at all (removal 111,
  mana 62, bodies 332), none of the 108 in the measured sets crosses the removal or wipe line,
  and the five most-seen readers are mana-number cards, which feed no row. Sagas, hostile
  Auras, battles and cards that spend themselves barely read a stay (their effects count
  once). Worth building when the mana or token number feeds a row, or when Commander and
  Brawl get a measured stay. The smallest useful change: rows for Equipment, other artifacts
  and enchantments without Sagas (77% of the movement; 91% in the measured sets), and a
  friendly Aura reading the creature row (15% more).
- **Our modelled Commander timing against real Commander games: looked at, not separable**
  (2026-12-01; E34, `~/mtg/tuner-work/cause-graph/e34-playgroup.md`, re-derived in
  `drafts/review-e34.md`). Playgroup.gg publishes per-card aggregates from its online tabletop
  under CC BY 4.0; a random sample of 1,500 card pages (871 cards in comparison cells) was set
  beside the modelled Commander arrival. What may be stated: for permanents of mana value 1 to
  5 the site's first casts sit later than the model's at the model's own game length; the
  site's games look shorter (9.11 rounds over all tracked games, a quarter of them two-player,
  against the model's 10.49 own turns) and its decks put more cards in hand (23.9 nonland
  copies ever in hand per 99 against 18.8 seen). That is consistent with a longer hold than
  limited's, but hold, game length, cards seen and tutored copies cannot be separated with
  these aggregates: at the model's game length the class means sit nearest limited's hold, at
  the site's they sit nearest twice the hold. Not to be concluded: that real play matches
  limited's hold, that the model casts too many cards, or that its creature stay is too short
  (the site's survival figure is an upper bound in other units). Nothing in the tuner changed;
  the holding stays stated. Don't re-suggest fetching the other 12,850 card pages: the limit
  is the confound, not the sample. What would sharpen it: the game length of three-to-five
  player games alone. Asking the site for raw data is Dan's to do.
- **Card-draw links the measurements found misread** (2026-12-02; E35b1, its rerun and E35b2,
  each re-derived: `~/mtg/tuner-work/cause-graph/drafts/review-e35b1.md`,
  `e35b1v2-draw-oneshots.md`, `drafts/review-e35b2.md`; every card below was read against its
  text there). Nothing reads the links yet, so no tune is affected; each group is one cause to
  fix in `links/draws.py` or the correction layer, with a real-card test. (a) *An optional or
  conditional discard read as mandatory*: Rush of Inspiration, Hypothesizzle. (b) *A typed "you may reveal an X
  card" dig read as unconditional*: Astor, Pulsar Squadron Ace, Squad Rallier, Bucolic Ranch
  and about eight more.
  (d) *Alternatives read as both, or not carried*: World Map's two abilities, door alternatives (Ghostly
  Dancers), casualty (Rooftop Nuisance, A Little Chat). (d20 tables, kicker and Mount
  "instead"s — Arcane Investigator, Aberrant Mind Sorcerer, Zuko's Conviction, Shepherd of
  the Clouds — are weighed since slice B's fix round 1, the owner's ruling R13.) (e) *An unmarked mode, chance or condition*: Gollum Riddle Master, Silent
  Hallcreeper, Kastral, Insidious Fungus, Farideh, Nibelheim Aflame ("if cast from a
  graveyard"), Depopulate, In the Presence of Ages, Planar
  Genesis, Sazacap's Brew, Vision of Love, Part in Friendship, Thrasios. (f) *Rooms*: a door's
  draw holds only once the door is unlocked, and the door amounts (Meat Locker, Defiled
  Crypt) read wrong; Meat Locker // Drowned Diner's ability id sits on the wrong door. (g) *Abilities that work from the graveyard* filed with
  battlefield abilities: fixed by slice 2a (ADR-0070's amendment "how often and when"). (h) *No cause found*: Impulse (0.68 of
  its text), Jeskai Revelation (1.54), Rapturous Moment (2.11), Tamiyo's Journal (its tutor
  sacrifices its own Clues). Not misread: Manhole Missile.
- **One general formula for every effect: the plan from here** (Dan's rulings of 2026-12-02,
  the sixth grilling; facts in `~/mtg/tuner-work/cause-graph/ablation-draw-inputs.md`, one
  agent's and to be re-derived before anything is built on it, and
  `drafts/sizing-generic-event-read.md`). *The model*: every per-card number is the times an
  ability goes off (by how it is delivered only) x a general share of its text one use
  delivers x the amount on the card or a count off the board x the chance of a branch or
  condition. An effect gets a measured input of its own only where a second decision comes
  later (a Clue, a Treasure) or its size depends on the opponents' board (removal, sweeps);
  life gained, extra phases, dice and coins get none. *The bar for a new measured input*: the
  general value shown wrong by about 1.5 times or more on at least 20 cards in both halves of
  the sets; below it the general value, marked carried. *A kind, never a card*: the tuner
  reads values for a kind of card; a card's own record is a check, never an input. *Why*:
  swapping all the card-draw number's special inputs for general ones moved its fit to
  measured play by +0.007 in mean absolute log error (interval -0.002 to +0.016) against a
  spread of 0.53 already there, and kept 94 of its top 100; only dropping conditions
  altogether is detectably worse; the kill level could be 0.915, 0.97 or 1.0 and no removal
  number moves by 10%. *The order, settled*: (1) simplify the card-draw number to general
  inputs (one delivered share of 0.95; a Clue keeps one figure, the share cracked) — DONE
  by slice C (branch `overhaul/general-inputs`, `data/general_inputs.json`; ADR-0070's
  amendment "one general formula for every effect"; the fit to measured play +0.004 in
  error, -0.018 in rank agreement, `impact/slice-c/`) — with ONE
  pooled measurement of what a condition is worth over every kind of effect, replacing both
  the stated 0.86 / 0.67 and the draw family's 0.78 / 0.50 (it moves the removal and mana
  numbers: a scoring run) — DONE by slice D (E39's 0.70 for every condition, an option no
  condition; ADR-0070's amendment "one value for every condition"; the leads it left are the
  entry "What one value for every condition left" below; scoring run N83: one changed swap
  in one deck over the three sets) — and an ablation of the count-once rule — DONE, the rule
  stays (below); step (1) is complete. (2) the older
  misread links; (3) the card-draw row and its search gap; (4) the object side: a generic "is
  or makes this kind of object" link (most commander triggers wait for a kind of thing
  entering, attacking or being cast: 830, 545 and 366 commanders; 127 of about 300
  replaceable lane keys); (5) the event tail by ONE generic table, a row per effect type
  (the event, where its amount is, whose it is), a group at a time (life, counters, mill,
  damage to players, flips and dice, extra turns), each batch reviewed on real cards;
  hand-built link modules only for shapes that need them; then the ramp row, the edict,
  removal, wipe and blink lanes as labels, and the comparison below. Each new event or
  object page is ordered by its general number with play-rate between equals, as the death
  pages are. *The count-once rule was tested and stays* (E40, `~/mtg/tuner-work/cause-graph/e40-count-once.md`,
  re-derived in `drafts/rederive-e40.md`; plan and check beside them): on the 286 card-draw
  rows the rule covers, per seen copy, reading those abilities at the general rate for their
  delivery times the condition value fits measured play no better than counting them once
  (mean absolute log error 0.610 against 0.588; +0.023 and +0.021 by half, inside noise; 17
  card-sets better by 1.5 times and 23 worse in one half, 29 and 32 in the other), with one
  pooled measured rate for unmeasured triggers (0.44 uses a turn out) no better either, and no
  group of 20 or more card-sets a half does better in both halves (15 tried, after the fact).
  Count-once's median of 0.99 is two opposite errors: abilities really used more than once a
  game read 0.59 of measured, the others 1.38. For removal, E25 v2 had counted-once links at
  4.4 times measured under the rule and 7.4 if they repeat. Don't re-suggest dropping the
  rule on this evidence. *The lead it left*: the general read fails on the CONDITION, not the
  rate: on a repeatable conditional trigger the condition holds on about 0.49 of the turns
  the card is out (0.35 on step triggers), against the 0.70 measured on one-shot casts, which
  a player times for the condition. A planned measurement of what a condition is worth on a
  repeating trigger, per turn out (about 44 and 77 rows by half), might clear the owner's bar
  (0.70 against about 0.45 is 1.56 times) and is the input a general read of those abilities
  would need; until it is measured they count once, and never above their repeat at their own
  rate times the condition value (counting once is a ceiling, slice 2c). *A count the player
  chooses reads the best for the thing counted* (as modes and friend-or-foe do): Yusri,
  Fortune's Flame is five flips, its damage a cost fact; in the code since slice C
  (`reads.flip_count`). *Exact order or steps*: pages keep sorting by the exact number
  for now; once the tuner reads all the new numbers, compare that with numbers grouped into
  steps about 25% apart and play-rate within a step (965 cards sit between 0.805 and 0.835
  on the Commander board, so a 2% change moves ranks by hundreds). Don't re-suggest a
  measurement per kind of effect, a per-card measured input, or an arrival-turn or
  use-rate-by-kind table.
- **What slice 2c left** (2026-12-02, ADR-0070's amendment "counting once is a ceiling; an
  optional creature cost is a cost"; scripts and outputs `~/mtg/tuner-work/cause-graph/impact/
  slice-2c/`). (a) *A held-back link whose delivery has no measured rate though no word says so*
  reads once, as the ruling says where there is no rate, though its delivery's stated reading
  would be lower (`analyze1-c1.txt`): a mana ability, which the mana number reads each turn as
  paying for itself, never at the use-rate table (25 cards; Bolg's Company 1.674 against 1.455 on
  limited, Kykar, Wind's Fury, Illuminor Szeras, Soldevi Adnate; the other 21 lose mana each use,
  Cabal Stronghold -2.997 against -22.341 on Commander, where the smaller would amplify the
  loss); an activated ability with no use-rate kind (Alquist Proft, Master Sleuth 1.692 / 1.088
  cards); a trigger at the stated `Board.event_rate` (Mishra, Lost to Phyrexia 1.713 / 1.231 and
  Savra, Queen of the Golgari 1.092 / 0.462 on Commander). For the owner: whether a stated rate
  is a rate the board can read. (b) *A restriction "Activate only if …"*: closed by phase C part three's P2 (one owner: a
  state is the record's condition in every number, a timing none, a priced attack its price). (c) *The ceiling compares uses only in the
  card-draw number* (the fix round, `impact.count_once_ceiling`: the 16 links that lose cards —
  Narset, Jeskai Waymaster, Vaultguard Trooper, Duplicity … — now take the reading with fewer
  uses; no card moved). In the removal and mana numbers a use's worth differs between the two
  readings (a timed kill against the board where a creature is; mana made early worth more), so
  fewer uses would RAISE 152 removal cards (231 card-board cells: Murderous Betrayal 0.531 to
  0.764, Sparksmith 0.583 to 0.802 on Brawl) and 2 mana cards (Erinis, Gloom Stalker 3.928 to
  4.316, Purestrain Genestealer 2.128 to 2.431 on Brawl; `impact/slice-2c-fix1/
  cmp-uses-everywhere.txt`); they keep the smaller value, safe today (no removal worth is
  negative; the mana links that lose mana are mana abilities, with no repeat reading), and
  right by the ruling's reason, that a held-back ability never reads above what it would
  unheld (the owner, 2026-12-02: a ruling reaches every case that shares its reason):
  comparing uses there would lift 86 link cells on 60 cards ABOVE their once reading
  (Chatterfang, Squirrel General 0.825 to 0.870 and Elaborate Firecannon 0.622 to 0.766 on
  Commander; the fix round's verification, `drafts/verify-slice-2c-fix1.md`), since a once
  reading is a timed kill and each repeated use only the chance a target is there that
  turn. Left: `impact.count_once_ceiling` does not keep a positive card-draw link at or under
  its once reading by construction (it holds on every link today; a guard or a test is
  owed). (d) *Vivien's Grizzly's move to hand sits in the rest arm of its own "If you don't
  put the card into your hand"* and is weighed by the rest of the value (0.30), as before the
  slice. (e) *The second ruling's edges, listed for the owner*: Thomil, the Destroyer's "[0]:
  You may sacrifice a creature. If you do, add {B}{B}{B}" is a loyalty ability, not a trigger
  (1.056 / 1.337 / 1.751 mana, 1.509 / 1.911 / 4.403 if read as a cost); Scuzzback Scrounger's
  "you may blight 1" gives no creature up (0.586 / 0.613 / 0.631, 1.939 / 2.338 / 1.926 if read
  as a cost); the costed links still counted once by a word not from the cost (a sacrificed
  creature's power as the amount: Ziatora's and Surtland Flinger's damage, Fire Lord Ozai's mana,
  Greven, Predator Captain's cards) read at the first ruling's ceiling. The cap by your supply
  binds on none of the 26 cards with the clause. The other loyalty edges, each a "you may
  sacrifice a creature" of an ability, not a trigger: Vivien on the Hunt's [+2] (no number link
  today), Grist, the Hunger Tide's [−2], Way of the Deathbringer's granted [−2]. Caesar, Legion's
  Emperor (slice 2b's down-mover) is read since the fix round: an untyped controller of a
  sacrifice the controller performs is theirs (CR 701.21a), 0.768 / 1.087 / 1.029 cards.
  (f) *What the one summoning-sickness read left* (2026-12-03, ADR-0070's amendment "one
  summoning-sickness read" and its fix round; `~/mtg/tuner-work/cause-graph/impact/slice-sickness/`,
  `slice-sickness-fix1/`). All three numbers and `bodies` read `deaths.summoning_sick` through
  `impact.sick_wait` (the mana number's duplicate is deleted); a one-shot that waits goes off the
  turn after each copy arrives (`impact.once_after`). Left: tokens a card makes itself are
  read as able to tap at once under its own group grant that leaves the card out (Thranduil the
  Strategist's Elves, Brightcap Badger's Saprolings). Rishkar, Peema Renegade's "each creature
  you control with a counter on it" is read as taking Rishkar in (a counter is no filter fact
  the shared read checks), so its own copy waits. Ainok Strike Leader's "Whenever you attack with this creature and/or your
  commander" (an `Or` of the card and another) does not wait: its other arm can attack the turn
  the card arrives. "Enters or attacks" keeps the stated event rate (its enters half needs no
  attack; the rules do not split it); a "deals damage" trigger of the card itself that is not
  combat damage does not wait; a granted {T} on an Aura's or Equipment's creature is as before
  (`deaths._granted_use`). Yennett, Cryptic Sovereign's two arms add to 1.75 cards a use where
  they look exclusive (ruling R13). A planned slice, *a one-off use is counted where its card is
  still out* (ADR-0070's amendment of that name, done 2026-12-03): an ability asking more mana
  than its card that waits, a one-shot at a step the cast turn has passed and a landfall
  one-shot are read by `once_after`, and a made token's lasting mana from the turn it is made
  (Llanowar Mentor 2.0763 to 1.4445 on limited). Left by that slice for the measurement the owner ruled first (the use-rate table's
  rows for abilities costing four or more re-measured, then the one-shot comparison run again;
  the coordinator's ruling of 2026-12-03): a one-off asking more mana than its card with NO wait
  keeps `once(max(mana_value, asked))`, 423 cards, 88 limited rows already above their no-wait
  share (lands of mana value 0 with an {N} ability, Champion of Stray Souls, Soul of Ravnica,
  Tomb Blade), and the slice's composition would raise the use count on 139 / 20 / 0 cards and
  lower it on 279 / 374 / 394 (limited / Brawl / Commander; `impact/slice-one-off-timing/
  census-summary-4014d9d3.txt`); and, also later one-offs on a stand-in, the loyalty ultimate
  (`once(mana_value + loyalty_wait)`), the mana number's `ManaLink.delay` (Replicating Ring),
  `transformed_once` and `at_chapter` (no stay). Two cards the verification left as questions for the owner (the mana
  number, limited): Rishkar, Peema Renegade, whose enters trigger can put its counters on two
  creatures already in play, which can tap at once under the free-choice ruling (0.6224 waiting
  against 0.8372 not); Great Divide Guide ("Each land and Ally you control has '{T}: Add one mana
  of any color'"), which now waits as a whole though its lands can tap at once (0.6609 against
  0.8713). (g, done: ADR-0070's amendment "what a use is worth, four leftovers") a supply
  caps a trigger's rate for a sacrifice for mana; left, the arrival turn's block share of such
  a trigger is weighed before the cap (no card has both today).
  *What the one-off timing slice's review left* (`~/mtg/tuner-work/cause-graph/drafts/review-one-off-timing.md`;
  none blocks; each older than the slice or outside it): (Q1, done: ADR-0070's amendment
  "what a use is worth, four leftovers") an activation or optional trigger is worth no less
  than what declining it leaves, a Lander's own use included (fix round 1). (Q2) the turn an
  ability's mana is there (`once_after`'s `ready`) is "N mana on turn N", the stated rule of
  2026-11-29, not the board's measured mana: measured, limited reaches eight mana only on turn
  11, where Shore Keeper and Fire Shrine Keeper would read 0.0901 uses for 0.2842; the right
  input is the SPREAD of mana by turn the costly-ability measurement plans to read (plan E43's
  second reading), so it is settled there. (Q3) every made token that is no mana creature
  reads the stay of a noncreature card, which under-reads land tokens and an indestructible
  one (Horned Stoneseeker, whose text sacrifices its Powerstone as it leaves, takes the
  creature's stay since ADR-0070's amendment "what a use is worth, four leftovers"); Urza,
  Powerstone Prodigy (+21%), The Mana Rig (+13.5%), Slagstone Refinery and Wreck
  Hunter rise on an older stand-in that counts their trigger on the card's arrival turn, which
  their text does not support (Urza's own loot is summoning-sick that turn; The Mana Rig needs
  a second, multicolored spell; Slagstone's token comes only when an artifact leaves; Wreck
  Hunter counts cards put into a graveyard that turn): the fix belongs to the use's turn, not
  to the token's lasting, and the slice makes those early tokens worth more.
  *Seen in the second fix round and left* (its verification,
  `~/mtg/tuner-work/cause-graph/drafts/verify-slice-sickness-fix1.md`, "Follow-up"): the tap
  grouping (`deaths._attacks_and_taps`, the key that makes a card's {T} uses alternatives)
  leaves out mobilize's trigger (no number moves today: none of the 13 Mobilize cards has a
  {T} ability); a creature that cannot block still gets a block share on the turn it arrives
  (Dripping Dead reads slightly high, 0.3696 on Commander; since the slice's first commit);
  and the stay of a waiting one-off use is read at the END of the turn the use happens in,
  a convention nobody has ruled on (it reads a combat use a little low, since the creature
  only has to live until its attack).
  *What the worth-leftovers slice and its review left* (`~/mtg/tuner-work/cause-graph/drafts/review-worth-leftovers.md`;
  fix round 1's outputs `impact/slice-worth-leftovers-fix1/`; each older than the slice): (a)
  `bodies` counts a trigger "At the beginning of each upkeep" once a round, but every turn has
  an upkeep (CR 500.1: "Each of these phases takes place every turn"), so it goes off on each
  player's upkeep, once a turn: Koma, Cosmos Serpent ("At the beginning of each upkeep, create
  a 3/3 blue Serpent creature token named Koma's Coil") is pinned at once a round (1.3102 /
  1.9289 / 2.1305 in `test_links_worth_leftovers.py`), a value that is wrong. (b) Temporal
  Conqueror ("mill three cards. Then return a land card from your graveyard to your hand. If
  you can't, create a Treasure token"): its Treasure link reads the land returned to your hand
  as a land the use takes (`lands_lost` 1.0); the number reads 0 either way today. (c) Kathari
  Bomber ("When this creature deals combat damage to a player, create two 1/1 red Goblin
  creature tokens and sacrifice this creature"): a one-off trigger on the card's own combat is
  counted once in the games that reach its turn, with no combat rate for whether its event
  comes at all. (d) Shaun, Father of Synths ("When Shaun leaves the battlefield, exile all
  Synth tokens you control"): the slice's check (`mana._leaves_with_maker`, on its leave link
  of a `Creature` narrowed to `Subtype:Synth` and `Token`) reads a Synth artifact creature
  token as leaving with it; Shaun makes no mana token and no number reads a creature token's
  stay, so nothing moves. (e) A land whose ability both taps and sacrifices it to make a token
  (the five Anomalies — "{3}{B}, {T}, Sacrifice this land: … Create a tapped Planet land token"
  —, Treasure Vault, Volatile Fault; key `ends`, not the land's `tap`) loses its mana through
  `lands_lost`, from the turn of use where the token is a Treasure (the `now` test in
  `mana_impact._each_use` reads a token link's `tap` / `spends_itself`, which are the token's,
  not the land's) and from the next turn otherwise, and its first use is not held for the
  land's own tap (CR 107.5; the timing-leftovers slice reads that tap off the `tap` key, which
  the token links of these seven and of Spawning Bed, "{6}, {T}, Sacrifice this land: Create
  three 1/1 colorless Eldrazi Scion creature tokens", do not carry); every such card
  reads 0 either way today.
  (f) Dragon-Cursed Halls' "{1}, {T}: Until end of turn, target creature gains 'Whenever this
  creature deals combat damage to a player, create a Treasure token'" reads no {1} on its
  granted Treasure link. (g) Savvy Profiteer ("{T}: Add {R}. {3}, {T}: Create a Treasure
  token"), the one nonland whose token ability spends a tap its own mana ability uses: its
  token use loses mana netted or not (0 either way), so it is left; a nonland's alternatives on
  one tap are weighed by `sum_by_ability`'s best total, not turn by turn.
  *What the fix round's verification left* (`~/mtg/tuner-work/cause-graph/drafts/verify-worth-leftovers-fix1.md`:
  merge; every hand value equal to four decimals): (i) The decline's
  alternative is only a free use that is there every turn (`mana_impact._declined`): a lower
  bound, stated here because only the docstring said so; without it 14 lands' free {C} would
  rise to a costed, conditional or sacrifice use's worth on every turn, and no land in the
  pool is understated by it. (j) A depletion land's sacrifice is charged on each counter use,
  not once (0 either way: the card total is floored).
- **What the ninjutsu-routes slice left** (2026-12-03, ADR-0070's amendment "a card that can
  enter attacking has two routes, weighed"; outputs `~/mtg/tuner-work/cause-graph/impact/slice-ninjutsu-routes/`).
  (a) The route's cost, an unblocked attacker of yours returned to hand (CR 702.49a, 702.190a),
  is paid at the board's one condition value; whether the board's combat shares (an attack on
  0.42 of a creature's turns, blocked 0.25 of the time) could price "an unblocked attacker" as a
  supply instead is open. (b) The route's own arrival (cast for its ninjutsu or sneak cost, on a
  turn with an unblocked attacker) is carried from the hard cast's. (c) Karai, Future of the
  Foot ("Whenever Karai deals combat damage to a player, return target creature card from your
  graveyard to your hand. If her sneak cost was paid this turn, instead return that card to the
  battlefield"): the "instead" is conditioned on the route itself, and the card-draw number
  weighs its arms at the condition value (the hand arm at 0.30) on either route and on every
  turn; not settled by the ruling, left as is (cards 0.1824 / 0.2450 / 0.2201, its pure
  readings 0.2039 / 0.2686 / 0.2443 with no wait and 0.1324 / 0.1899 / 0.1634 waiting). By her
  text the condition can hold only on the turn she is cast for her sneak cost ("this turn";
  CR 702.190a: cast "during your declare blockers step ... by paying [cost] and returning an
  unblocked creature you control"), so on every later turn, and on every turn of the hard-cast
  route, the card comes to hand: that reading is about 0.4414 / 0.6331 / 0.5447 (the review's
  reading B, `~/mtg/tuner-work/cause-graph/drafts/review-ninjutsu-routes.md`), a read fix of
  its own: a condition on a cost paid "this turn" on a repeating trigger holds on the arrival
  turn of that route only. Counted (2026-12-03,
  `~/mtg/tuner-work/cause-graph/impact/cost-paid-this-turn/scout.py`): the record holds this
  condition (`CastVariantPaidInstead`) on three Commander-legal cards, and Karai is the only
  one where it sits on a repeating trigger; Rix Maadi Reveler's and Turncoat Kunoichi's are
  on their enters triggers, where the cast settles it as a kicker's. One card is under the
  bar for a reading of its own (a kind, never a card), so it stays as built until a second
  card shows the shape. (d)
  `DrawLink` has no `skip_wait` field (`draws.py` was being changed on another branch):
  `draw_impact._skip_wait` reads it off the link's unit; move it onto the link with the other
  use facts once `draws.py` is free.
  *What its review left* (merge; the same report): Biting-Palm Ninja's hand card's exile read
  as the Ninja's own (closed by record fixes, part six, fix 1). The route is one choice a
  card but is weighed inside each link, exact only while a number adds its links (`bodies`
  takes a best, `impact` the best link in an ability): no card in today's pool differs. The
  wipe row's per-use read (`impact.card_per_use`) reads the hard-cast route only; no
  ninjutsu or sneak card sweeps. The `_OWN_ATTACK_EVENTS` docstring's reading of CR 509.3g
  is loose (older; harmless here: these cards enter after blockers are declared).
- **What slice 2b's condition reads left** (2026-12-02, ADR-0070's amendment "a condition is
  read where the text puts it", with its rebase and first fix round; scripts and outputs
  `~/mtg/tuner-work/cause-graph/impact/slice-2b/` and `impact/slice-2b-fix1/`). The lane guard
  found no card whose lanes would differ on the corrected reading (0 signal, 0 `card_classify`
  differences on 4,269 cards, `slice-2b-fix1/lane-guard.txt`): nothing to decide there.
  (a) *A play whose cards a gated instruction took* reads only its own clause's conditions:
  Impossible Inferno's "If there are four or more card types among cards in your graveyard,
  exile the top card of your library. You may play it …" reads the play unconditional since
  the first instruction's condition stops at the new sentence (0.336 to 0.481 on limited),
  though "it" is the card the gated exile took. The review's structural probe finds 26 cards of
  the shape (a play or cast permission in a later sentence after a gated exile: Amped Raptor,
  Burning Curiosity, Doom Reigns Supreme, Ral and the Implicit Maze, Outpost
  Siege, Strongbox Raider …; `review-slice-2b/probe4.json`, B); only Impossible Inferno moved.
  Not all would rightly be gated (Burning Curiosity plays from either arm of its kicker): the
  fix reads the play's source with its arm, not a blanket carry. Its play link also carries
  `unpriced: ('a condition',)` beside `conditional` False: `deaths._condition_blockers` reads
  the unit's root condition as gating the whole ability while the as-written read stops it at
  the sentence. A one-shot reads the same either way; a repeatable activated ability with a
  first-instruction condition and a later sentence would count once with no condition value
  (no such mover found). (b) *A trigger's first instruction keeps gating the whole ability*
  across a new sentence: phase writes an intervening "if" on the trigger's `execute` too
  (Planar Collapse), and the tree does not tell the two apart. (c) *The mana family's own
  chain walk* (`mana._chain_gate`) still carries a condition across a new sentence: 10 units
  where it and the shared read disagree, two with a mana link (Canoptek Wraith's "If you do,
  choose a land you control. Then search …", whose "the chosen land" depends on the gated
  clause; Oath of Lieges, whose target restriction it reads as a condition). (d) *A "when you
  do" after a mandatory step* (Back for More's fight) holds whenever the ability resolves in
  the removal and mana numbers (`reads.reflexive_holds`, CR 603.12) and reads as a condition
  in the card-draw number, 30% lower: 63 cards have the shape (`review-slice-2b/probe4.json`,
  A), six with a card-draw number (Rewrite History 1.072 against 1.531 without the value,
  Minsc & Boo, Timeless Heroes 0.458 / 0.654, U.S.S. Farragut 0.366 / 0.523, The Last Ronin,
  Glissa's Retriever, Rubble Rouser); no ruling covers it. (e) *The count-once rule meets the
  newly read conditions both ways*: the up-movers (Bill Ferny, Bree Swindler, Vivien's Grizzly,
  Purestrain Genestealer) are fixed by slice 2c's first ruling, counting once is a ceiling
  (ADR-0070's amendment "counting once is a ceiling; an optional creature cost is a cost"); the
  down-movers stay as the count-once rule reads them unless the second ruling, an optional
  creature cost is a cost, covers them: Ziatora, the Incinerator and Ashnod, Flesh Mechanist
  read their pre-slice-2b mana again; Thomil, the Destroyer (a loyalty ability) and Scuzzback
  Scrounger (a blight) are not covered as worded (slice 2c's entry, (e)); ADR-0070's
  amendment "a condition is read where the text puts it", "The count-once rule, as it
  stands", lists every down-mover with its values.
  (f) *A commander cast from the command zone never meets "if you cast it from your
  hand"* (the Myojin cycle, Dread Cacodemon, Wakening Sun's Avatar): the numbers rate a card
  for the 99, so no reader is affected today; a limit. (g) *Two misreads seen and not the
  slice's*: Invoke Despair's "Then repeat this process for an enchantment and a planeswalker"
  allows up to three draws and is read as one; Apex of
  Power's "If this spell was cast from your hand, add ten mana" reads 0 mana (a gap in the
  mana link; its condition is read as met). (h) *The free decline's edges* (the fix round,
  `reads.free_decline`): only phase's `PayCost` is read as a payment, so an option that is a
  discard (Lim-Dûl's Paladin, 0.485 to 0.693 cards) or a sacrifice (Crovax the Cursed,
  Ravenous Vampire, Yawgmoth Demon, Devouring Sugarmaw: no
  number moves) is free, though the player may be unable to make it (CR 608.2d's example):
  for the owner to confirm. Declining to pay is as free as declining to discard (CR 118.12),
  and 14 cards stay conditions only because their option is a payment
  (`drafts/verify-slice-2b-fix1.md`, finding 3): six the controller's own, of which only
  Knight of the Mists would move if read as free (theirs 0.126 to 0.154), and eight another
  player's (Mind Whip would wrongly move +43%, so the payment test also hides the next
  fault for them). *The read takes an option the tree gives no actor as the controller's*
  (the verification's finding 1; `reads._choice_before`, `optional_for` missing and no
  player scope): Brazen Bluff ("That player may exile it. If they don't"), Charismatic
  Conqueror ("they may tap that permanent. If they don't") and Star Athlete ("Its controller
  may sacrifice it. If they don't") are another player's options, Kuroki, Thief of Talents's
  "if they don't" is pinned to its own "you may cast" inside the other arm, and Preferred
  Selection's option includes paying {2}{G}{G}; all five read as a free decline and move no
  number today (their arms are a free cast, a token, player damage, counters, a selection),
  but will as soon as a number reads those arms (not Charismatic Conqueror in the token count:
  its token link is the arm the condition gives, read at 1, and another player's decision on
  it reads the one value, 0.643 on Commander either way, now and with every token row
  deleted; the token count's slice 0); and Slicer, Hired Muscle's own "you may have
  that player gain control … If you don't" is kept a condition by the "that player" guard.
  The fix is keyed on the option's ACTOR, not on the "if you don't". An "Otherwise" after an
  "if you do" of the controller's own free
  option is not read as an "if you don't" (four cards by text; only Petals of Insight has a
  number, and its draw stays a condition): the
  ruling names only "if you don't". Where the option is a play (Rashmi, Eternities Crafter,
  Yennett, Cryptic Sovereign, Discover the Impossible; Ziatora's Envoy reads exactly one
  card), the card-draw number
  reads the play at its own window's share beside the whole "if you don't" arm (`_weighed`
  keeps a play out of the weighing): 0.75 of a card a use above the single card the text
  gives (0.45 before the fix round). (i)
  *`reads._choice_before` takes "that player may …" on an each-player trigger as the
  controller's* (Pillar Tombs of Aku, Fraying Line): `free_decline` guards it with
  `refers_to_scoped_player`, but `condition_owned`'s "if you do" goes through the same walk
  unguarded; the guard belongs in `_choice_before` (it changes `own_condition` for those cards:
  its own slice). (j) *Each link builds conditional / own_condition / cast_elsewhere from three
  walks* of `_gating_reads` (`gating_wrappers` and `_find_owner_wrapper`, unmemoized): one
  `reads` call over the per-tree `counted_read` returning all three would halve the work and
  the parameter threading (the fix round's /simplify pass; no number moves).
- **What slice 2e's parse rows left** (2026-12-02; branch `overhaul/parse-rows-arms`, rows for
  Reclaim the Wastes and the sacrificed-object guard; work files
  `~/mtg/tuner-work/cause-graph/impact/slice-2e/`; reviewed independently,
  `~/mtg/tuner-work/cause-graph/drafts/review-slice-2e.md`). *Missed by the rows* (the
  review's finding 2): Nasty End's "If the sacrificed creature was legendary, draw three
  cards instead" is the sacrificed-object guard, but phase types that sentence
  `Unimplemented` with no parse warning, so the row never sees it: it reads two cards (1.49
  on limited) where weighing the two outcomes gives about 2.0; and three "instead of N"
  sentences phase leaves `Unimplemented` read too low (Nissa's Pilgrimage, See the
  Unwritten, Talent of the Telepath). *Held behind a shared read* (the row is
  written and checked, not committed): a flip's same-sentence run moved into its one outcome
  (`held-flip-outcome-run.patch`: Sorcerer's Strongbox, Goblin Archaeologist, Invert Polarity,
  Game of Chaos, Frenetic Sliver, Mijae Djinn, Ydwen Efreet; ruling "If you lose the flip,
  nothing happens") waits on `reads.is_own_drawback`, which skips a whole outcome whose FIRST
  instruction sacrifices the card, so Strongbox's corrected draw would read 0; Mutalith Vortex
  Beast as Goblin Traprunner's form (flips `PlayerCount{Opponent}`, the draw its `win_effect`)
  waits on `reads.flip_count`, which reads no `PlayerCount` and leaves the arm's share `None`
  (0 by the smaller-outcome rule). *No form phase types* (left, raw records listed in the
  slice's hand-back): Advice from the Fae and Peer Pressure ("more creatures than each other
  player": no condition anywhere), Grisly Sigil ("was dealt noncombat damage this turn": no
  recipient filter by damage kind), Sab-Sunen ("odd number of counters": `QuantityQuality` is
  a static condition only), Demonic Covenant ("share all their card types": `SharedQuality`
  has no "all"), Diviner's Lockbox and the "that card has the chosen name" family (Mise, Cursed
  Scroll, Magus of the Scroll, Dementia Sliver, Petra Sphinx, Vexing Arcanix: Gathering
  Stone's `RevealedHasCardType.additional_filter` takes no `HasChosenName` in the mirror),
  Covenant of Minds (the opponent's "choose to put those cards into your hand" is
  `unparsed_verb_arguments`, no sibling form), Two-Headed Giant (heads/tails, no winner, CR
  705.2, typed as a win), The Five Doctors (an unconditional battlefield move before the hand
  move; Celestial Reunion is the same misparse) and Druid of the Emerald Grove (an
  unconditional move to the hand before its d20). *Read right by the parse*: Goblin Bomb (one
  flip with both outcomes) and Farrelite Priest (its `AbilityUseCountThisTurn` is on the
  delayed sacrifice; `deaths` does not read a condition on a `CreateDelayedTrigger`'s holder).
  Pain's Reward: a bridge-ledger row serves only signal keys and cannot give the draw a
  bidder, so no row was written; the owner's call.
- **What slice 2a's reads of an ability spending its card, and of one from the graveyard,
  left** (2026-12-02, ADR-0070's
  amendment "how often and when"): `reads.removes_its_card` takes a removal phase types with
  no condition as always (Demonic Covenant's dropped "If two cards that share all their card
  types were milled this way", Diviner's Lockbox's "If that card has the chosen name",
  Farrelite Priest's "four or more times": each read once; a parse row with a canary would
  restore them, a later slice); a card returned by its token's own ability (Sengir
  Nosferatu: the return names the card in a granted ability of the token, past a small
  extension of the walk) or to its owner's hand (Nurgle's Rot) counts once. A "you may"
  removal is one-shot only when nothing else of the ability happens without it. An ability
  that works only from the graveyard counts once, after the card has left the battlefield;
  a use from a graveyard the card reached by being discarded or milled, never cast, is not
  read, and one that would go off again while the card stays there counts once (Bridge from
  Below's Zombie for each creature of yours dying, Genesis's return each upkeep: 22 such
  units, these two with a number). Also left after the review's first fix round (2026-12-02,
  `~/mtg/tuner-work/cause-graph/drafts/review-slice-2a.md`; outputs in
  `impact/slice-2a-fix1/`), none fixed: (a) *A one-shot activated ability counts one use
  wherever its mana is reached* (`impact.use_turns`' once at `cast_by`), so about 47 cards the
  slice made one-shot now read above their old use-rate reading (Pinnacle Starcage 0.04 to
  0.55, Gandalf, Wandering Wizard 0.27 to 1.69 on limited), though by the same use-rate table
  the chance of ever activating is at most the old sum of rates (0.038, 0.094 uses): the
  review's finding 5, a question put to the owner (should a one-shot activated ability take
  the chance of at least one activation from the use-rate table?), nothing built. Tatsumasa,
  the Dragon's Fang moves the other way since the fix round (repeatable again, its {6} at the
  use rate: `bodies` 0.55 to 0.12). (b) *`mana_made` reads no Saga chapter at all* (45
  Sagas with mana; `bodies` reads it since the token count's slice 6: 19 cards down, Oath of
  the Grey Host 2.502 to 2.021 on Commander). (c) *Read ahead*
  (CR 715.3b, 702.155a) lets the controller start at a later chapter, but `impact.at_chapter`
  delays every chapter from I: five read-ahead Sagas fall by up to 30% for a delay the player
  can skip (The Phasing of Zhalfir's III sweep 1.109 to 0.778); a question for the owner. The
  token count holds a read-ahead Saga's chapter at its arrival meanwhile (`BodyLink.read_ahead`:
  Love Song of Night and Day, The Elder Dragon War, The Weatherseed Treaty, 0.869 / 0.834 /
  0.869 on Commander against 0.800 / 0.674 / 0.800 read at their turn). (d)
  *(shipped: the removal number's own-leave count, slice shapes-1)*. (e) *Tamiyo Meets the Story Circle's "Discard
  any number of cards, then investigate twice for each card discarded"* reads about one Clue
  a use (0.492 against a measured 1.731, the draw check's token-maker row, rank 74 of 74): a
  count the player chooses, misread on the number's side. (f) *Genesis keeps its 0.70*: the
  zone fact is no condition since the fix round, but its "If you do" after "you may pay
  {2}{G}" is one by the owner's ruling (as Master of Death's), so the review's
  finding-6 figure (0.233 to 0.333) does not follow; Vengeful Pharaoh, whose only condition
  was the zone, moves. (g) *The tuner-read flips* (`makes_tokens_repeatedly` 32,
  `limited_closer_reason` 9, listed in the amendment) still wrong or debatable: Demonic
  Covenant (wrong: the parse row above), Bridge from Below, Nurgle's Rot and Sengir Nosferatu
  (debatable: they come again from the graveyard, a hand, a token's ability).
- **What the verification of slice 2a's fix round left** (2026-12-02,
  `~/mtg/tuner-work/cause-graph/drafts/verify-slice-2a-fix1.md`; scripts and outputs in
  `impact/verify-slice-2a-fix1/`, `probe2-71967af4.json` and `handwork.txt`; none fixed). (a)
  *"Another creature you control" is not read on your own side, and an "otherwise" arm is
  added as if it always happened*: Mistbreath Elder's upkeep bounce takes one creature a use
  (`none_named(out=True)` counts the Elder itself as the other creature), its turns out 2.529
  counted against 1.740 with a second creature of yours on limited (2.029 against 1.231 on
  Commander), and its "Otherwise, you may return this creature" adds 0.871 as if it happened
  in every game: 3.40 where the text gives at most about 2.61. Other "another creature you
  control" links of yours may read the same; how many is not counted. The removal number does
  not weigh exclusive arms as the card-draw number does; the owner's ruling R13 already says
  how (the arm its condition gives at the condition's value, the other at the rest). Due with
  the slice that gives the other numbers the exclusive-outcome read; the test pins 3.40 as the
  code's read so the fix shows. (b) *A graveyard card's own move is counted as one of your
  creatures leaving the battlefield* (older than the slice; main shows the same values): a
  `whose == "self"` link of a graveyard-only ability counts at the leave share in the
  removal number on your side, though the card moves graveyard to hand, library or exile:
  Auntie's Snitch, Blood Operative, Infesting Radroach and Pyrewild Shaman 0.440 each (the
  whole number), Gigapede 0.350, Loathsome Troll 0.350 (its library and hand arms are
  alternatives, the better taken), Moss-Pit Skeleton 0.463, Carrionette 0.463 of 0.787 and
  Vengeful Pharaoh 0.350 of 0.700, all on limited. Evershrike's exile is from the battlefield,
  rightly counted. (c) *A graveyard use is priced by no mana*: once the card has left, Aven
  Initiate's {6}{U} embalm, Glyph Keeper's {5}{U}{U} and Soul of Shandalar's {3}{R}{R} count
  as certain (`impact.leave_turns`; before the fix round `bodies` priced the activation by
  `cast_by` of its mana; the card-draw and mana numbers read it the same way), and Tymaret,
  the Murder King's graveyard "Sacrifice a creature" reads one creature a use as always paid.
  The leave share models only the battlefield route into the graveyard, a poor reading for
  Bridge from Below, rarely cast (0.204 on limited). To be looked at with the comparison of
  one-shot abilities (plan E42), as is what the tests of this round found in the conservative
  rule's count-once: Animate Dead's delayed "When this Aura leaves the battlefield, that
  creature's controller sacrifices it" is counted once at the cast times the chance a creature
  of yours is there (0.676 on limited), though by the text it happens only in the games the
  Aura leaves with its creature still there (the Aura leaves in 0.267 of seen copies); Braid
  of Fire's cumulative-upkeep {R} is counted once (0.830) though it comes each upkeep, one
  more each time. (d) *A latent gap*: `effect_decided_by_another` does not read an
  `unless_pay` on the trigger's `execute` above a sub-wrapper's removal (the review's
  `/simplify` flag, finding 4: of 259 self-removals where it and `removes_its_card` disagree,
  254 are the controller's own "unless" and 5 an "any player may … If a player does" enters
  trigger, both rightly read); no card has the shape today. (e) *Check c of the standing
  checks reads the opponents' side only* (`sum_check.py`), so a sum on your own side
  (Tymaret, the Murder King's two sacrifices of your creatures, 0.632 + 0.463 on limited) is
  never checked.
- **The token count reads the record: the next slices** (2026-12-08; ADR-0070's amendment "the
  token links read the record", which built the facts and `legacy.BODY`, every row turning its
  shape back to none; its fix round 1 split it to 26 rows). SLICE 0 LANDED (ADR-0070's
  amendment "the token count, slice 0: the machinery, and the rows that move nothing"):
  `impact.bodies` reads every fact through the shared pieces (chance, the count-once ceiling
  on the word "a condition" alone, `upgrade_worths`, `arms_held`, `use_value`, `paced`), L1i,
  L1k, L1m, L1r and L1s are deleted and L1my keeps L1m on L1y's links; the slices after it
  (S1 L1j; S2 the event row and the carrier word; S3 the condition rows with L1z by G100 (S3a
  L1b and S3b L1e, L1w, L1f, L1g landed with slice 1); S4
  the outcome rows after G101 to G103, with blocked rows for Mirror March, Flock of Rabid
  Sheep and Currency Converter; Conquest Mission's group, whose "instead" arm phase leaves
  unparsed, is held by its shape since its fix 1, `deaths.arms_read` counting an unparsed
  clause in every family's arm read; S5 G46) each move the number
  and are scored. SLICE 1 LANDED (ADR-0070's amendment "the token count, slice 1: the small
  rows"): L1j, L1b, L1e, L1w, L1f and L1g deleted, L48 added on the other tables' predicate
  (G48) and the carrier word on `deaths.waits_for_its_carrier` (G51, G73): 52 cards down (46 Commander-legal), none up; Fishing Pole and Gisa's Favorite
  Shovel move in two parts. From it: **Hofri Ghostforge** (CLOSED: L1eg deleted by the blocked
  rows' slice, `event_object`) is held behind L1eg (split off L1e,
  blocked) by the coordinator's G105 (no condition, 1.141 on Commander; with L1eg deleted it
  would read 0.602; released when the record prices a graveyard card given up on resolution,
  `terms.paid_mandatory`), its mandatory "exile it. If you do" on the card that died:
  COST names cards in the graveyard a measured supply and G54's reason (always payable)
  reaches it, while the record reads a condition (1.141 to 0.602 on Commander if L1eg goes;
  recommended: no condition); **Fishing Pole**'s bait counters, which its own granted ability
  puts there, read the condition value until G104's cost slice prices a supply the card makes
  itself (G85's delay); **D-7 Battle Cruiser and Type-03 Borg Vessel** read their station tier
  through L48 (phase writes the tier as the trigger's EventTime), so L48 is deleted with L1c.
  SLICE 2 BUILT, stacked on slice 1 and held with it (ADR-0070's amendment "the token count,
  slice 2: the condition rows"; branch `overhaul/token-value-2`): the ceiling reads a held
  repeating maker at its stated rate where the board measures none (`impact.repeat_reading`'s
  `stated`, no number moving with slice 1's table), so the gap slice 1's review named (no
  repeating reading for a gated trigger on an unrated event) is closed; L1a, L1c, L1d and L1h
  deleted, L1z read by G100 as revised (an X as `BodyLink.x_needed`, an opposing target's
  check at the value, the controller's own pick held by L1z), Currency Converter held behind
  L1cn (G103): 353 cards down (343 Commander-legal), none up. Left from it: (a) L1cn turns
  the condition alone, the "otherwise" on its link being L1n's: the outcome slice holds that
  outcome on L1cn too, or Currency Converter reads the rest of the value each use; (b) an X
  that needs 7 or more mana reads the arrival table's top row, so Subterranean Tremors' X of
  8 (9 mana) reads as a 7-drop (0.788 on Commander), as the removal number's timed sweeps do;
  (c) Séance's "you may exile target creature card from your graveyard. If you do" reads the
  condition value (COST: a card of a named type) where Hofri Ghostforge's mandatory exile of
  the card that died is held at none (G105). FIX ROUND 1 (the owner's ruling of 2026-12-09,
  "Condition value, no one-use cap"; ADR-0070's amendment "the token count, slice 2", section
  "Fix round 1"): the token count alone has no count-once ceiling; a link that carries "a
  condition" reads the value on a one-shot and the value times its stated-rate repeating
  reading on a repeating maker (Georgiou, Terran Emperor 15.583 on Commander). ENDED for a
  condition no file counts by the owner's decision 220 (2026-12-23, the amendment "a conditional
  token maker fires once, in the count too"): one firing, as its points read. Left of that slice:
  a maker whose trigger asks a PRICE first ("you may pay {2}. If you do": 61 links, Kavaron
  Harrier) still repeats at the condition value in the count and has no points; the mana family's
  `made` counts ONE SURE FIRING of a Spawn made on a second draw (Emrakul's Messenger .871 mana
  where .386 tokens are made). From its review (2026-12-23): HIGH, five makers whose condition no
  link carries are OPENED for tokens and bodies and wait for the condition to be read: Summoner's
  Sending, Uchuulon, Currency Converter, Fisher's Talent, Churning Reservoir. HIGH, the life,
  removal and mana numbers read a second draw or second spell at their old rates: Gixian
  Puppeteer (1.5 life), Hearthborn Battler (1.59), Irencrag Pyromancer (2.39 life, .53 kills);
  mana made: Lotho, Corrupt Shirriff (.87), Monologue Tax (.81), Gleaming Splendor (.83). Haazda
  Marshal ("this creature and at least two other creatures attack") reads .47 Soldiers where
  `turn_counts.json` counts three or more attackers on .10 of turns. Cat Collector ("gain life
  for the first time during each of your turns") counts 1.14 at the stated event rate where
  Crested Sunmare reads the same event at its counted .07 to .14 a turn. LOW: a state that stays
  once reached (monarch, max speed, station, your commander out) and a fresh chance at each
  firing read one firing. LOW: a maker whose timing word is its only condition keeps the reading
  before the slice, times the condition value, though the word is no uncertainty (Oni-Cult Anvil,
  Hela, Troi, Zurzoth, March of the World Ooze). Left from fix round 1:
  (d) a link that keeps `repeatable` though each use removes its card now reads every use at
  the value where the cap hid it: Marit Lage's Slumber 2.196 (one use sacrifices it), Dark
  Depths 1.493, Thopter Assembly 4.899 (returns itself to the hand); none above main; a
  reading error for `reads.unit_repeats` over `reads.removes_its_card`, a slice of its own.
  CLOSED by slice 4 (ADR-0070's amendment "the token count, slice 4: a token maker that cannot
  repeat does not repeat"): the token links read the removal links' rule, now the shared
  `deaths.goes_once_with_its_card` (Thopter Assembly 1.917, Marit Lage's Slumber 0.468, Dark
  Depths 0.623 on Commander), and a trigger on an event of the card's own the rules let happen
  to one object once (`reads.triggers_once_an_object`: its cast, its turning face up, its own
  door unlocked, its cycling, its discard, the creature it haunts dying) is a one-shot: 31
  cards down against main, nothing else. Left from it (the amendment's "what is not in this
  slice"): `reads.unit_repeats`, read by every family and the lanes, still calls those
  triggers repeating (`card_reads.makes_tokens_repeatedly` counts Desolation Twin and
  Thelonite Hermit as repeating makers: a slice moving the read into `unit_repeats`, measured
  first); card draw reads `once_with_its_removal` but not the shared rule's conditional link;
  a card that transforms away after some uses is read every turn (Wedding Announcement 1.140,
  at most three Humans; Edgar Markov's Coffin 1.695; Kuja, Genome Sorcerer 2.578; the mana
  number's `mana._transforms_itself` holds its own links once); Belfry Spirit's "enters or the
  creature it haunts dies" (two once events, at most four Bats) reads 2.411 at a stated rate;
  a Room is read a door at a time, each at its own price (p4-worth-1). Dark Depths' Marit Lage is read at
  the land's share of copies played (0.70 x 0.8905 = 0.623 on Commander, 0.611 Brawl, 0.557
  limited), though its text needs ten activations of {3} (or another card) before the state
  trigger can fire: a delay of the card's own activated cost that the token count does not
  read (G104's family). And its one use rests on BODY L48: its mandatory "sacrifice it. If
  you do" is read by `reads.removes_its_card` as conditional, so the link goes once only
  through L48's condition (the scan's L48 now explains a `body.repeatable` atom); deleting
  L48 alone would make it repeat again. Metrognome (3.336 on Commander) still reads its
  discard trigger at the share of copies cast, and its "a spell or ability an opponent
  controls causes" is read as no condition. A commander's recasts (CR 903.8 by the
  reviewer's lookup) are counted by no number (Prossh, Skyraider of Kher).
  SLICE 3 BUILT (ADR-0070's amendment "the token count, slice 3: the outcome rows"; branch
  `overhaul/token-value-3`): L1l, L1n, L1o, L1p and L1q deleted, so the token count weighs an
  "instead" (G57 on a repeating maker, its add whole at the value), an "otherwise" (G101), a
  die's row, a coin flip (G56) and a mode at random: 22 cards, 11 up, 9 down, 2 in the last
  binary digit; (a) above is closed (L1cn holds Currency Converter's outcome too). Left from
  it: (e) L1lz, split off L1l and blocked with L1z, keeps Krothuss, Lord of the Deep's
  "instead" off (its check is the controller's own pick, no condition by G100, so the arm it
  replaces must read as never: 1.529, 1.758 with L1lz alone deleted); it goes with L1z when
  the record settles such a check; (f) L1pn, by the coordinator's G102, keeps Mirror March
  (1.420) and Flock of Rabid Sheep (0.867) at the reading before until the record reads the
  share of flips until a loss or of X flips (0 by the shared weighing's smaller outcome);
  (g) Side to Side's arm-wrestle "if you win" (legal nowhere) is a written exclusion: the
  token count weighs no `won`, and no rule gives an arm-wrestle a chance; (h) found, no
  number of this slice: an X count in an "instead" arm reads as one (Adipose Offspring's "X
  of those tokens, where X is the sacrificed creature's toughness", Starnheim Unleashed's
  foretold X Angels), Delina, Wild Mage's "You may roll again" reads one copy, and Wedding
  Announcement's trigger is read every end step although the card transforms after its third
  invitation counter (0.30 x 3.801 = 1.140 now). The per-card W numbers of the design's whole, re-derived by slice 0's code,
  are `~/mtg/tuner-work/cause-graph/impact/token-value-0/W-movers.json` (424 cards, 407
  Commander-legal, after its fix 1). Side to Side's "if
  you win" (L1s's one card, legal nowhere) now shows; it is read whole, as on main, not at
  G56's condition value. The rest of this entry is the plan as written before slice 0. The next slice makes
  `impact.bodies` read them by deleting the rows with the rulings the table names, in this
  order (the amendment's "what the next slice must do"): delete L1c with the outcome rows L1l,
  L1m, L1n, or read an arm's condition once (30 links sit in both); delete L1a with L1c, L1d,
  L1h; add the two kinds of row no deletion can give, since the record and today's token count
  agree on them: a trigger's event written as a condition (G48, 7 links: the other tables' L48
  predicate, `legacy._event_condition`) and an Equipment's trigger on its carrier (G51, G73, 19
  links: `deaths.waits_for_its_carrier`); price the 18 links whose activated ability's cost
  gives up creatures (CREATURE-COST); settle L1z (11 links, a condition another family's link
  fact owns, by structure since fix round 2: 16 links, and L1c is deleted with it) with the
  coordinator; delete L1y with L1m (3 links in both); then G46's count on every player's turn.
  L1t, L1u, L1v, L1x, L1y and L1aa stay blocked (since released or narrowed: see "The blocked
  rows of the token table" below). Notes for the coordinator from the
  verification of fix round 1, no row change: Hofri Ghostforge's "exile it. If you do" (L1e)
  exiles the card whose death set it off, nearly always payable (G54's reason for the card
  itself); Fishing Pole's "remove a bait counter from this Equipment. If you do" (L1e) gives up
  counters its own granted ability puts there (G54's "the card's own counters are read by that
  supply", or G85's delay for a supply a card makes itself); Saint Traft and Rem Karolus's "if
  this is the first time this ability has resolved this turn" (L1c) is met on each turn's first
  use. The record also carries a sentence's first-clause condition onto the later sentences of
  Beza, the Bounding Spring, Glimmer Seeker, Saint Traft and Vito, Fanatic of Aclazotz, which
  the text does not give them; each keeps its own clause's condition, so no fact shows it. It moves the token count the tuner reads (about 424 cards by the
  plan's measure), so it is reviewed card by card and scored. Found on the way, none changed by the slice: (a) CLOSED by the blocked rows' slice (L1t, L1u deleted): BODY L1t and L1u were
  blocked by an "unless" the text does not put on the token instruction: the record carries a
  spell's first-clause "unless" to every instruction after it (Abstruse Interference, Flip the
  Switch: "Counter target spell unless its controller pays …", then "create"); (b) the Tempt with Bunnies / Reflections / Vengeance body link for "Each opponent
  may create" is counted as the controller's tokens (`deaths.makes_creature_tokens`), and on
  Tempt with Bunnies the link for "For each opponent who does, create" holds no condition or
  decider in the record (MANA L7b's gap for Tempting Contract; record fixes, part four gave
  Tempt with Reflections' and Tempt with Vengeance's one); `bodies` takes the best link, so
  no number moves on it today; (c) the route that skips summoning sickness (`impact.wait_routes`: ninjutsu and
  kin) is a condition the numbers make for themselves that `terms.NUMBERS_OWN_CONDITIONS` does
  not list; (d) the kit's table scan does not scan `BODY`: the scan with it added is
  `~/mtg/tuner-work/cause-graph/impact/terms-5-tokens/tablescan5.py`, to fold into
  `kit/tablescan.py` when the next baseline is built (it changes the kit's hash).
- **The blocked rows of the token table: left by their slice** (2026-12-12; ADR-0070's
  amendment "the blocked rows of the token table: the record fixes that release them"; outputs
  `~/mtg/tuner-work/cause-graph/impact/body-rows/`). Deleted: L1t, L1u, L1v, L1x, L1my, L1aa,
  L1eg (no token count moved; card draw and mana movers named there). Left: (a) L1z with L1lz,
  a question: the record-wide settle of a check the controller meets by picking their own
  object (trial `probe/l1z-trial.diff`) moves Krothuss, Lord of the Deep's own-side removal
  0.112 to 0.146 and Misfortune Teller's mana 0.992 to 1.417 on Commander: does G100's "no
  condition" reach the other numbers, and with which count-once word (G84)? (b) L1y narrowed to
  Springheart Nantuko, a question: an "if you don't" after a payment reads a condition in the
  record's view (1.197 free, 0.838 at the value); the same view reads the decline of an
  unconditional "you may pay" as a condition, to measure with it. (c) Uchuulon reads 2.578
  (G62, the owner's token decisions), not G104's 0.883: the coordinator to confirm G104's
  sentence is retired. (d) The lanes' `reads.effect_decided_by_another` still carries a
  spell's first-clause "unless" to every instruction, where the record now stops at the
  sentence: one text, two readings. (e) L1cn and L1pn stay held by G103 and G102; L48 by G48.
- **A step trigger of every player's turn in the token count: built, 24 held** (the owner's
  G46, built by the token count's slice 6, ADR-0070's amendment "the token count, slice 6",
  part 2 and fix round 1: `impact.step_turns` and `impact.passed_step_share`, the removal and
  card-draw numbers' count; 13 cards up, Koma, Cosmos Serpent 2.130 to 7.697 on Commander).
  HELD at once a round (`BodyLink.once_a_round`, main's reading): (a) BY THE OWNER'S RULING
  "Own turn only, until measured" (2026-12-11, fix round 1): a condition that asks what
  happened this turn (`Condition.asks` `action_this_turn`: 13 cards, Oath of Liliana 2.661,
  Angelic Accord 2.385 on Commander), an amount that counts this turn's events
  (`BodyLink.count_asks`: Vren, the Relentless 2.578; Thalisse, Reverent Medium 2.411) and,
  by the coordinator's G114, a target its filter asks something of this turn
  (`terms.THIS_TURN_PROPERTIES`: Octomancer's "target creature token that entered the
  battlefield this turn", 2.411, not 9.645); (b)
  held for the coordinator's or the owner's reading, with both numbers (held, then counted
  on every turn): First Response's
  "if you lost life last turn", held by the same code as the record's same kind (`LifeLost`
  over the last turn, the fourteenth `action_this_turn` card), whose
  last turn is mostly another player's (2.385 against 8.957); a condition on your own board
  its tokens change (Ophiomancer and Pest Rescuer 1.905 against 6.990, Keeper of the Accord
  1.804 against 5.413); a condition that the card is untapped on an ability that taps it
  (Reservoir Kraken: one Fish a round at most, CR 502.3; 1.804 against 7.218); tokens that do
  not stay, every token of yours leaving at a step by the card's own leave link (Tombstone
  Stairwell, its Zombies destroyed each end step, which no number reads; 3.408 against
  12.796); a wait on giving up something of yours as it resolves: Séance's creature card from
  your graveyard, a supply no input measures (2.385 against 8.957), and Elenda and Azor's 4
  life (1.960 against 7.840), whose measured bound the shared count applies to ONE turn's
  uses before it multiplies by the turns of the round (`impact.paced`, then `step_turns`: the
  removal number's order too, `uses_by_turn`). G114 keeps First Response, Reservoir Kraken and Tombstone Stairwell held, and keeps
  Ginger, Queen of Sweets and Dreampod Druid (states) on every turn. Also left: (c) Sentinel
  Dispatch ("At the beginning of the first upkeep", a Conspiracy legal nowhere) is typed by
  phase as each upkeep: 4.267 to 16.176, a `misparsed_shapes` row to write; (d) `mana_made`
  has the same once-a-round fault on five cards (Quark, Humble Proprietor; Keeper of the
  Accord; Fae Offering; Relic Retriever; Smuggler's Share) and needs a `turns` fact on
  `ManaLink`; Lazotep Quarry is the one land whose `bodies` is timed one land early (the
  removal, card-draw and `bodies` numbers do not pass the land's own tap);
  `issues._event_page_kind` reads `bodies` too and was not recounted.
- **How often a "this turn" condition holds on other players' turns** (the measurement stage;
  the owner's ruling of 2026-12-11, "Own turn only, until measured"): a token maker on a step
  of every player's turn whose condition asks what happened this turn (life gained, cards
  drawn or discarded, a planeswalker entered, a creature card to your graveyard) or whose
  amount counts this turn's events (Vren, the Relentless; Thalisse, Reverent Medium) is
  counted once a round, on your own turn; how often each such event happens on an opponent's
  turn is to be measured per event, with the per-event trigger rates the stage already lists.
  First Response's "last turn" waits on the same measurement (the turn before each upkeep).
- **An opponent's token read as yours** (2026-12-11, found by the token count's slice 6;
  card text from `kit/card.sh`): Tribute to Horobi ("I, II — Each opponent creates a 1/1 black
  Rat Rogue creature token") has two body links, chapters I and II, counted as your tokens
  (0.877 on Commander: `deaths.makes_creature_tokens` reads the token's `owner` slot and not the
  wrapper's opponent scope; the shared `reads.instruction_player` names the opponents). Its
  back face gains control of all Rat tokens, so the Rats can become yours later; no ruling.
- **Older misreads of "each player's upkeep" cards the arrival-upkeep review met** (2026-12-03,
  `~/mtg/tuner-work/cause-graph/drafts/review-arrival-upkeep.md`; none is that slice's, none
  ruled on; card text from `scryfall-lookup`). Woebringer Demon ("that player sacrifices a
  creature of their choice. If the player can't, sacrifice this creature") is read as not
  repeating where Doom Foretold, with the same "if that player can't, ... sacrifice this"
  shape, repeats. Noetic Scales ("return to its owner's hand each creature that
  player controls with power greater than ...") is read as not taking the active player's
  creatures. Ephara, God of the Polis ("At the beginning of each upkeep, if you had another
  creature enter the battlefield under your control last turn, draw a card") has no
  card-draw link. Smokestack ("that player sacrifices a permanent of their choice for each
  soot counter on this artifact") is read as one sacrifice a use.
- **A trigger on other players' turns is counted at your own turn's reach** (2026-12-03,
  ADR-0070's amendment "a card has already missed its own upkeep on the turn it arrives";
  `~/mtg/tuner-work/cause-graph/impact/slice-arrival-upkeep/handwork.py`, its last section).
  The removal and card-draw numbers count a step trigger on each opponent's turns (or every
  player's) at the reach and stay of your own turn in the same round, but the game may end, or
  the card leave, after your turn and before theirs. Unfixed; measured on the uses of five
  cards as a bound: read at your next own turn's reach, they fall by at most 13.6% to 24.8%
  (Magmatic Force and Baleful Force 15.9 / 13.6 / 15.2% on limited / Brawl / Commander, The
  Abyss on the opponents' side 21.4 / 18.6 / 15.8%, Sheoldred, Whispering One 24.8 / 22.3 /
  18.3%, Call to the Grave 23.1 / 20.1 / 17.2%), and with the next turn's stay as well by at
  most 21.6% to 44.3%; the truth is between none and the bound, by when in a round games end
  and cards leave, which the boards do not hold. `bodies` will meet it too once its count on
  every player's turn lands (it has: the token count's slice 6).
- **What the review of the table step's B2 (who gains) left** (2026-12-04,
  `~/mtg/tuner-work/cause-graph/drafts/review-table-b2.md`: merge; card text and rulings
  from the lookups). (a) Fixed: Oath of Lieges's land is each player's on their own upkeep
  (ADR-0070's amendment "who receives the land, the token or the mana"; its number does not
  move). (c)
  The Oaths' targeting requirement is read as a condition by the mana links (row L7f, CR
  603.3d: with no legal choice the ability "is simply removed from the stack") and by no
  card-draw link: Oath of Ghouls at the condition value would read 0.4141 / 0.4248 / 0.4448
  cards; one reading for both families, with the record fix that lets L7f go. (d) On the
  enchanted-land mana Auras (Wild Growth and its like) the shared read now answers `each`
  where the mana links read `either` / chosen; nothing consumes the shared read there. (e)
  No test pins Shakedown Heavy ("defending player may have you draw a card") staying yours.
  (f) In a multiplayer game "the defending player" an attacking creature's ability names is
  the player that creature attacks (CR 802.2a, 508.5), the exact rules beside 506.2a.
- **What the ramp lanes' parked mana and land clauses left** (2026-12-15; ADR-0070's
  amendment "before the ramp lanes become labels: the parked mana and land clauses"; the
  census, scripts and outputs in `~/mtg/tuner-work/cause-graph/impact/ramp-parked-clauses/`).
  Nothing reads the mana links yet. Built (fix round 1: in the tree): a parked add phase types
  elsewhere written as phase's `Mana` (`misparsed_shapes._parked_typed_adds`: Desert Cenote;
  Victory Chimes too until phase v0.148.0 typed its own), every other parked add and parked mana token marked by the recovery stage
  (`ConceptNode.parked_mana` / `parked_tokens`, `recovery.mark_parked_adds`), 22 legal cards. LEFT, each with both readings or the stop in the amendment:
  the parked land puts (Averna, the Chaos Bloom; Gate to the Aether; Travel Through
  Caradhras: each a typed put or search every lane would read, a scored slice); Smoke Spirits'
  Aid's Aura token; the perpetual grants (Vigorous Farming, Racketeer Boss); a parked "instead"
  (Snowfall's {U}{U}, Mr. House's Treasure); a clause opening on its own event, held
  (Luxurious Locomotive, Plasm Capture); Chancellor of the Tangle's whole parked ability;
  Drowner of Truth's Eldrazi Spawn (a creature token's name the recovery does not read) and
  Ingenious Mastery's opponent's Treasures (a second instruction); six land puts typed
  without their land filter (Kamahl's Druidic Vow, Nissa, Genesis Mage, Planar Genesis, Boreas
  Charger, Omenpath Journey) and Starfleet Communicator's parked X binding. Known
  wrong as built: parked spend restrictions unread (Adarkar Unicorn 2.983 on Commander for
  mana that pays only cumulative upkeep; Tazri, Ice Cauldron) (the number counts restricted
  mana in full either way; what is lost is the `restricted` fact the ramp view's boundary (8)
  needs); Elemental Resonance and Runaway Growth repeat each turn or tap and count once;
  Runaway Growth's "its controller" reads `yours` (phase's parked clause starts at "add"); counted amounts read 1 and count
  once (Kyren Toy, Spoils of Evil, Drain Power, Pygmy Hippo); Conduit of Storms's next-main-
  phase mana read at once; Victory Chimes's extra untaps not read. Five odd offers wait on the
  owner (the amendment): Adarkar Unicorn's smaller combination, Victory Chimes's `either`,
  Reckless Endeavor's uncounted "other result", Mr. House held, Snowfall held. The bridges
  `_arm_ramp_dropped_add_mana_clause` / `_arm_ramp_grant_unimplemented_body` are redundant for
  shapes A and C when `ramp|you|` switches (not for Chancellor, Plasm Capture, Snowfall,
  Vigorous Farming); `_EXTRA_LAND_DROP_PUT_RE` is not. The review's order for what is left
  (`drafts/review-ramp-parked-clauses.md` F; its first item, the subject guard, done in fix
  round 1): (1) the parked spend restrictions as the `restricted` fact, or three ledger rows
  (Adarkar Unicorn, Tazri, Ice Cauldron); (2) the cards that hold `ramp|you|` or
  `treasure_makers|you|` today only by bridges the key switch removes, each a ledger row or a
  fix before its key slice: Plasm Capture (with Conduit's reading), Luxurious Locomotive,
  Chancellor of the Tangle, Vigorous Farming, Racketeer Boss, Mr. House (`treasure_makers`),
  Travel Through Caradhras (`ramp`), Averna, the Chaos Bloom (`extra_land_drop`); (3) the
  land puts and Smoke Spirits' Aid, as scored slices.
  Also (the owner's steer, 2026-12-15: links are built on the tree, a gap closed by adding to
  the parse): LINK code still calls the clause grammar on clause text in four places, the
  same pattern the parked mana clauses left, each to move into the tree (a `misparsed_shapes`
  row or a recovery mark) shape by shape: `links/deaths.py` `_recovered_held`
  (`opens_on_an_event(cnode.raw)`) and `_recovered_amount` (`stated_damage(cnode.raw)`);
  `links/supplies.py` (`parse_clause(text) != "remove_counter"`, a cost leaf's text);
  `links/draws.py` and `links/legacy.py` through `recovery.parked_discard` /
  `escaped_discard` (`parked_discard_count(found.raw)` at link time).
- **What the ramp lanes' three small link gaps left** (2026-12-15; ADR-0070's amendment
  "before the ramp lanes become labels: three small link gaps"; the census and scripts in
  `~/mtg/tuner-work/cause-graph/impact/ramp-link-gaps/`). Nothing reads the mana links yet.
  STOPPED on two shapes the brief's small fix could not take: (a) Smoke Spirits' Aid, whose
  Smoke Blessing Aura token phase parks (`Unimplemented`) and whose "you create a Treasure"
  trigger phase types as granted to the target creature: its Treasure reads `either`; the
  candidate is a `misparsed_shapes` row writing phase's `Token` with `attach_to` and the
  trigger in its `static_abilities` (a token creation every lane would read, so a scored
  slice); (b) die results phase parks: Reckless Endeavor's and Luck Bobblehead's Treasures
  are links since the parked-clauses slice (below); Mr. House's "instead" is left there. Known wrong as built: a granted link nets no granting cost
  (Sozin's Comet's own five, Fire Nation Palace's {1}{R}, as Furnace Reins's Treasure); a
  grant to a group counts one holder (Sozin's Comet, Iroh, Dragon of the West); Fire Nation
  Turret's "up to one target creature" reads `each` (the effect's target handed to the holder
  read as a filter); Bilbo, Fellow Conspirator's "that many" reads one Treasure a replaced
  creation, Academy Manufactor's Treasure counts where it replaces a Treasure's creation; a
  Vehicle's attack trigger counts once (crew: Tundra Tank). Jolene, the Plunder Queen reads
  the better of her attack trigger and her replacement (fix round 1, the coordinator's G174:
  0.8831 on Commander, main's), not their sum, about two Treasures an attack. Three odd offers
  wait on the owner, each with both readings in the amendment: a replacement's watched kind
  read as a condition (0.70); Fire Nation Palace's flat 3.0; Fire Nation Turret's `each`
  against `chosen`. Also left (the review's findings, `drafts/review-ramp-link-gaps.md`):
  - `reads.control_of_its_target` matches a `GainControl` of any `ParentTarget` without
    checking which target it names; in a chain with two targets it could be the other one (no
    card of the bulk today).
  - Fire Nation Palace's flat 3.0 on every board: its activation's {1}{R} and its tap are not
    netted and its combat-only use is unread (a granted trigger counts once in full); by the
    card one use is about +1.
  - Fire Nation Turret's "up to one target creature" reads `each`: `_unit_links` hands the
    holder read the `GenericEffect`'s target filter, read as a population; the right word is
    `chosen` (both count as yours, no number moves). No existing read gives `chosen` for an
    object target in one line: fix it when the shared holder read is next touched.
  - Luxurious Locomotive ("Whenever this Vehicle attacks, create a Treasure token for each
    creature that crewed it this turn") has no mana link at all; the cause is unread.
  - FOR THE NEXT SLICE'S BRIEF (the review's E): the design's views `makes_mana_yours` /
    `adds_mana` and the `ramp|you|` key must drop mana with `lasts == "combat"` (every
    firebending link, printed or granted), or firebending cards become ramp against the owner's
    verdict "firebending isn't ramp"; only `ramps_for_the_row` drops them today, and
    `mana_made` counts combat mana (a readout must pass the row's `accepts`).
- **What the mana links' read of who receives left** (2026-12-04; ADR-0070's amendment "who
  receives the land, the token or the mana"; `impact/mana-who-receives/out/who-final.txt`).
  The mana links ask the shared read for a search, a reveal, a put and a token or mana under
  a wrapper naming every player or the opponents; the other wrapper actors (the defending
  player, a trigger's player, a chosen player, you and an opponent) still go to
  `reads.token_creator_side` / `reads.mana_recipient_side` for tokens and mana, four gates for
  one question, to fold into the shared read once it is right on: Jolene, the Plunder Queen
  ("that attacking player creates a Treasure token") and Pain Distributor ("they create a
  Treasure token"), yours where the text gives every player's; Gluntch, the Bestower ("choose
  a third player to create two Treasure tokens"), `each` where it is a chosen player; Master
  of Ceremonies ("you and that player each create a Treasure token"), both Treasures yours,
  where the shared read is wrong too (`each`, a chosen player) and its fix moves the card's
  draw links; Curse of Opulence's "Each opponent attacking that player does the same", a
  wrapper actor the shared read reads as you. No number would move on any of them: `each`
  and a chosen player count as yours, and Master of Ceremonies' two Treasures are one
  ability's, whose best link the number takes once. A mana ability on a permanent the card makes
  yours (Glimpse the Impossible's Eldrazi Spawn, Vraska, the Silencer's Treasure) reads the
  holder by its target filter (`either` / `theirs`), so counts nothing. (A granted trigger on
  a creature you gain control of, Grilka, Widowed Warrior and Furnace Reins, is DONE: ADR-0070's
  amendment "before the ramp lanes become labels: three small link gaps", by
  `reads.control_of_its_target`.) A gift of a land or Treasure for each opponent (Rootweaver Druid, Tempting
  Contract) counts one (its own entry below). Phase writes Rootweaver Druid's "the rest onto
  the battlefield tapped under their control" with `enters_under: You` on a tracked set no read
  takes as a land.
- **What the review of the table step's B1-0 and B1-1 left** (2026-12-04,
  `~/mtg/tuner-work/cause-graph/drafts/review-table-b1a.md`; card text from the lookups). (a)
  and (e) DONE by B1-3 (ADR-0070's amendment "the table step, B1-3: the share, turned on":
  items 0, 3, 4, 6). (b) The
  step-player "may" recorded as the controller's (B1-0 c, put back) also holds on Braids,
  Conjurer Adept ("At the beginning of each player's upkeep, that player may put an artifact,
  creature, or land card from their hand onto the battlefield."), Cheering Crowd ("At the
  beginning of each player's first main phase, that player may put a +1/+1 counter on this
  creature."), Lavabrink Floodgates, Ley Line and Ludevic, Necro-Alchemist ("At the beginning
  of each player's end step, that player may draw a card if a player other than you lost life
  this turn."). (c) The alignment fact is wrong by the text on 41 follow-on instructions with
  no player slot of their own (Weird Harvest's put and shuffle; Oath of Lieges's and
  Demolition Field's put and shuffle disagree with each other): no link reads them; fix before
  one does. (d) Payers the record misnames, read by no number today: "target opponent ...
  unless they" as a player the controller picks (Thornplate Intimidator, Starseer Mentor,
  Remorseless Punishment, Demanding Dragon, Forbidden Ritual); an opponent-only payer as each
  or either player (Hope-Ender Coatl, Parnesse, the Subtle Brush, Nazgûl Battle-Mace); Mogis,
  God of Slaughter's "deals 2 damage to that player unless they sacrifice a creature of their
  choice" as yours; no decider at all on Rhystic Cave ("Add one mana of that color unless any
  player pays {1}.": its mana reads unconditional) and Wumpus Aberration ("target opponent may
  put a creature card from their hand onto the battlefield.").
- **What the table step's B1-0 and B1-1 left** (2026-12-04; ADR-0070's amendment "the table
  step, B1: a decider who may be the controller"; the design
  `~/mtg/tuner-work/cause-graph/drafts/design-b1-decider.md`; proofs
  `~/mtg/tuner-work/cause-graph/impact/table-b1a/`). B1-3 turns the share on as one ruled
  slice. Wrong by the text, found on the way (none blocks B1-3; each reads a fact no number
  moves by today):
  (a) Mind Whip ("At the beginning of the upkeep of enchanted creature's controller, that
  player may pay {3}. If they don't, this Aura deals 2 damage to that player and you tap that
  creature."): phase writes the damage on `ParentTarget`, so the leave links read 2 damage to
  a creature, a link the text does not have (the damage is to the player). The record's
  alignment fact follows the parse (not the decider's own); B1 would raise the link's yours
  side (the design's 0.401 to 0.573 on Commander) on a link that should not exist: fix the
  link first.
  (b) Soul Tithe ("that player sacrifices it unless they pay {X}, where X is its mana
  value"): phase writes the sacrifice on `SelfRef`, so the link reads `whose` self (the Aura)
  where "it" is the enchanted permanent; the alignment fact follows the parse (not aligned)
  where by the text the payer is the sacrificer (aligned).
  (c) Chain of Silence's "That creature's controller may sacrifice a land of their choice."
  reads `whose` yours; the land is that creature's controller's (either).
  (d) Natural Balance's "Each player who controls four or fewer lands may search their library
  for up to X basic land cards and put them onto the battlefield" reads `whose` yours on the
  mana side, each player's by the text (the who-receives read's lane).
  (e) Condescend's "Counter target spell unless its controller pays {X}. Scry 2." carries the
  "unless" to the scry (`opponent_decides` True), across the sentence break; its ruling: "You
  scry 2 even if the spell's controller pays {X}." A record error under the amendment "a
  condition is read where the text puts it" (the record's carried "unless"), on the ten
  counterspells' riders and Tibalt, Wicked Tormentor's draw alike.
  (f) Chain Lightning's "If the player does, they may copy this spell" reads the copy as the
  controller's "you may" (its ruling: "The player putting the copy of the spell on the stack
  controls that copy."), so the record's alignment fact calls the copy not the payer's own;
  no link reads it.
  (g) Dream Tides, Magnetic Mountain, Mudslide and Thelon's Curse ("At the beginning of each
  player's upkeep, that player may choose any number of tapped ... creatures they control and
  pay {2} for each creature chosen this way"): the record carries a "you may" to the payment
  where the text gives the option to the step's player; no link reads it.
  (h) The alignment fact asks `reads.instruction_player` about the separate sentence under an
  optional clause that `reads.optional_clause_actor` answers as every player's (below, the
  review of B1-2's finding 1) on three cards: The Second Doctor and Zagorka, Mother of
  Sanctum ("Each opponent who does can't attack you during their next turn.") and City Hall, a
  plane legal nowhere ("Each player who does can't attack you during their next turn."), whose
  `AddRestriction` it reads as each player's; no link is built from a restriction, so no fact
  reads it. Checked for B1-3: no link's share asks about those records (the only read is the
  card-draw outcomes', on no share: `impact/table-b1-3/reach_c.txt`); fix it before one does.
  (i) Fraying Line, Emberwilde Djinn and Umbilicus ("At the beginning of each player's upkeep,
  that player may pay ...") are recorded as the controller's option: phase writes the payer
  `Controller`. B1-0 c read them as the step's player's and was put back: it moved no number,
  only Fraying Line's two leave links' `certain` (True to False) and count-once word, but that
  moved Fraying Line on 36 commander need pages (its order on 4: `table-b1a/out/
  needdiff-b84020de-vs-baseline.txt`). Take it with Q1 (below), whose decline Fraying Line's
  "otherwise" is on the controller's own upkeep.
  OPEN QUESTIONS for the owner (the design's §7, both readings measured there; no ruling made):
  Q1, a decision that falls to whichever player's turn it is, on a link that is not that
  player's own (Pillar Tombs of Aku's "If that player doesn't, they lose 5 life and you
  sacrifice this enchantment."; Fraying Line's "Otherwise, exile this artifact and each
  creature without a rope counter on it"; Carrionette's own exile): another player's decision
  on every use (today, and the rule as built), or each player's turn weighed (your own upkeep
  your free decline)? Q1 kept today's reading (another player's decision on every use;
  Pillar Tombs of Aku's own sacrifice reads `certain` False on every share since DEATH L43c
  went) and stays the owner's. ANSWERED by the owner's rulings G61 and G67 of 2026-12-06 and
  built (ADR-0070, "five rulings built"). Q2 (a need page on "any creature dies") the owner answered with
  G59 ("Each share on its own"): built in B1-3's fix round 1 for a link one use of which takes
  from each side (Possessed Portal); the one-creature links are below, "What the table step's
  B1-3 fix round 1 left" (f).
- **What the table step's B1-3 (the share, turned on) left** (2026-12-04; ADR-0070's
  amendment "the table step, B1-3: the share, turned on"; proofs
  `~/mtg/tuner-work/cause-graph/impact/table-b1-3/`). (a) Strangling Grasp's sacrifice ("Enchant
  creature or planeswalker an opponent controls / At the beginning of your upkeep, enchanted
  permanent's controller sacrifices a nonland permanent of their choice") reads either side:
  phase's record gives the face no `Enchant` keyword (as on 66 other Aura faces at v0.133.0,
  the Role tokens among them), so whose the enchanted permanent is cannot be read. On your
  side the pick is not read as yours (`deaths.sacrificer_unread`, structural, behind the
  retirement canary `test_an_unread_host_keeps_the_victims_share`: 0.1604 on Commander; the
  text gives 0). Once phase types the enchant line, read the enchanted permanent's controller
  by its filter in `reads._sac_actor_scope` (beside the watched object's side, B1-3 fix 1a)
  and delete the predicate. Restoring a dropped `Enchant` line for every Aura face would be a
  correction of its own (`dropped_keywords`), with its own reach. B1-3 fix round 1 replaced
  `impact.FREE_CHOICE_HELD` (a name map) with that predicate and fixed the other two reads
  (Michiko Konda, Truth Seeker; Dispersal).
  (b) The proof kit's table scan builds the removal links with
  no share, so a removal row that turns a card only on one share recounts short: DEATH L17b
  (stated 2: Pillar Tombs of Aku on the controller's share, Star Athlete) recounts 1, and the
  scan cannot see a share-only turn at all (B1-3's transient L63 recounted 0 of its 9).
  Per-share counts came from `variants_b13.py`. (c) Cost: another player's leave-link build
  equals the build with no share on every testkit card (`test_any_side_reads_another_players_share`):
  checked over the whole bulk it could reuse that build (one build and one write-back
  namespace fewer); card draw and mana resolve every fact on a share even on a tree that reads
  the same on every share (`terms.reads_by_share`, removal's shortcut). (d) Carrionette's own
  exile ("Exile this card ... Activate only if this card is in your graveyard.") is a self
  leave link counted at 1 on your side though the card is in the graveyard, not on the
  battlefield (older than B1; its value on your side is that link plus the creature's). (e)
  `draws._base` takes `whose` and every caller passes it to `DrawLink` again (the review's
  simplification, not taken: twenty sites for no value).
- **What the table step's B1-3 fix round 1 left** (2026-12-04; ADR-0070's amendment "the
  table step, B1-3: the share, turned on", its section "Fix round 1"; proofs
  `~/mtg/tuner-work/cause-graph/impact/table-b1-3-fix1/`, card text `cards-fix3-4.txt`).
  (a) THE VICTIM'S QUARTER WHERE THE CONTROLLER PICKS (the review's F3, older than B1-3; moves
  the opponents' side). `impact._victim_picks_another` is structural (an effect, one
  permanent, whose theirs or either, a `spares`) and never asks who picks the permanent, so
  on the opponents' side (the one the removal row reads) it keeps `Board.victim_creature`
  (0.25) where the card's controller picks the permanent on every share: Reweave ("Target
  permanent's controller sacrifices it."), Star Athlete ("choose up to one target nonland
  permanent. Its controller may sacrifice it."), Essence Leak ("Enchant permanent ... it has
  'At the beginning of your upkeep, sacrifice this permanent unless you pay its mana
  cost.'") and Nettlevine Blight ("Enchant creature or land / Enchanted permanent has 'At
  the beginning of your end step, sacrifice this permanent ...'"), where the controller
  picks the target or the enchanted permanent; World Queller ("you may choose a card type.
  If you do, each player sacrifices a permanent of their choice of that type": the
  controller picks the type) and Catch // Release ("Each player sacrifices an artifact, a
  creature, an enchantment, a land, and a planeswalker of their choice": a creature is
  always among them). The review's figures, theirs on Commander: Reweave 0.199, World Queller
  0.022, Catch // Release 0.411. A ruling reaches every case that shares its reason (REACH):
  its own slice.
  (b) BLOOD CLOCK'S "UNLESS" WITH NO DECIDER (the review's F4, older; the F10 class of the
  B1a review, Rhystic Cave). "At the beginning of each player's upkeep, that player returns
  a permanent they control to its owner's hand unless they pay 2 life." (its ruling: "The
  choice of which permanent to return or whether to pay life is made as the triggered
  ability resolves"). Its record holds no decider for the "unless", so its link is `certain`
  with no condition on every share: its theirs side (2.046 on Commander) equals Smokestack's,
  which has no "unless". By ONE-VALUE another player's choice reads 0.70 on the opponents'
  share. A record fix (the "unless" payer as the step's player, CR 118.12a).
  (c) SMOKESTACK'S SOOT COUNTERS (the review's F5, older). "At the beginning of each
  player's upkeep, that player sacrifices a permanent of their choice for each soot counter
  on this artifact." (its ruling: "If a player does not have enough permanents, they
  sacrifice all the ones they have"). The link counts one sacrifice a use; you add one
  counter an upkeep ("At the beginning of your upkeep, you may put a soot counter on this
  artifact"), so the k-th upkeep after the cast asks k. The review's hand value, your side:
  about 8.50 on Commander, capped at the creatures you ever have (6.48), against 2.385 as
  built; 5.00 on Brawl, capped at 3.96, against 1.530. A count read off the card's own
  counters (`DeathLink.counts`).
  (d) THE "COMMANDER DYING" PAGES' OWN SIDE (the review's section F, older than B1-3). A
  wait on the commander dying reads the yours side, which counts every creature of yours a
  card makes leave, not the commander: Possessed Portal leads 90 such Commander pages at
  5.668, every creature you will ever have. The number for such a wait is the commander's
  own leaving (one creature, the commander): a narrowing of the yours side to the
  commander, its own slice.
  (e) THE ALIGNED WAITS THAT GIVE SOMETHING UP (the review's F2, a number later). B1-3's
  item 6 said its 10 aligned waits were free options giving up nothing; by the text five
  give something up, a cost paid as the ability resolves (CR 118.12: "The action [do
  something] is a cost, paid when the spell or ability resolves"): Curse of Chaos ("that
  attacking player may discard a card. If the player does, they draw a card"), Gix,
  Yawgmoth Praetor ("its controller may pay 1 life. If they do, they draw a card"),
  Unifying Theory ("that player may pay {2}. If the player does, they draw a card"), The
  Death of Gwen Stacy ("Each player may discard a card. Each player who doesn't loses 3
  life") and Pillar Tombs of Aku ("that player may sacrifice a creature of their choice").
  The record's `_settle_afters` writes `what=()` for an option that is not the controller's
  alone, so the scan read what was stored. On your share these read `own_condition` True,
  the condition value, as main did, so no number moved; by the owner's ruling on costs
  (COST: priced by supply where the board measures it: spare cards, life, mana, plain
  creatures) each is to be priced by its supply. Since G62's slice (item 1) the record says
  their option gives something up (`waits_on` `payment` / `action`), and G82 (built in the
  same slice) prices a discard or life on the controller's share (Curse of Chaos 0.144 to
  0.206 cards on Commander; Gix facts only); Unifying Theory's mana (no rate for mana paid on
  a trigger) and the "if you don't" waits (The Death of Gwen Stacy, Pillar Tombs) are left.
  (e7) LEFT BY THE REVIEW OF EITHER/OR OUTCOMES S0 AND S1 (`drafts/review-b9-s0-s1.md`), FOR THE
  SLICES THAT WEIGH BY `branch`: the fact covers only the outcomes the record types. No
  outcome in the record, so no branch on the link: Six-Sided Die (its die rows typed as
  separate abilities; no exile link), Breeches, the Blastmaker (the lost flip), Plasma Caster
  (the "otherwise" damage after its flip), Vault 11: Voter's Dilemma (its "otherwise"
  destruction), Scattering Stroke (the clash's win on the delayed trigger's creation), and
  Crooked Scales's and Goblin Archaeologist's lost flips (no link today). A taken arm counts
  in full only because its link carries its own condition (Dark Temper's did not while DEATH
  L8e stood: it went with S8); a free decline makes the other arm worth nothing. (The `labels` and "if you
  don't" tests are in, with S2 and S3.) Mistbreath Elder typed "otherwise" for an "if you
  don't"; Gargantuan Gorilla's free decline not marked held. LEFT BY S2 AND S3
  (`impact/outcomes-s2-s3/item2/incomplete-after-s2.txt`): arms that still hold no link of
  their own, each its own shape, for S8 (Arrow Storm's 5 damage on `TriggeringSource`,
  Twinstrike's destroy read as no creature, Lightning Surge, Urza's Rage, Shower of Coals,
  Sundering Stroke, Gideon's Triumph, Mythos of Snapdax and of Illuna, Scorching Lava,
  Whirlpool Whelm, Hazel of the Rootbloom, Yidaro; Composer of Spring's and Court of Bounty's
  "instead you may put a creature or land card" from the hand) and for S4 (Druid of the
  Emerald Grove's search takes its 10—19 row's put; its 20+ row, both lands, has no link);
  Grisly Sigil's "Otherwise" and Rhystic Lightning's "If they do" hold no outcome, so their
  restated "it" stays one link; Archdruid's Charm's "Put it onto the battlefield tapped if
  it's a land card" is met by its searcher's own pick, a free choice, so main's reading stands
  (3.851 on Commander; 2.695 as a condition), which S5 must keep; a restated "it" arm has no
  planeswalker or battle damage link (`deaths` builds `_counter_damage_links` only for an
  instruction that is not an "it"), so on 23 cards (Burst Lightning, Galvanic Blast, Brimstone
  Volley, Cackling Flames among them) the loyalty and defense links sit only in the plain arm,
  and the slice that weighs "instead" would under-read that side until the arm has them;
  Typhoid Mary, Fractured's "If you discarded a card this turn, you choose one
  instead", which phase drops (only its `SwallowedClause` / `Replacement_Instead` parse
  warning, read by nothing) and the mana number therefore reads no `random` branch; Mogg
  Assassin's lost flip names the opponent's chosen creature (`target_chooser`), read on your
  side as any creature with no decider; phase's engine still swaps the search itself for
  Embermouth Sentinel's and From Father to Son's "instead" put (its misparse; our reads take
  the put). LEFT BY S4 TO S7 (ADR-0070, "either/or outcomes: dice, "otherwise", votes and coin
  flips, weighed"): held by structure, each at today's reading or its best arm: Druid of the
  Emerald Grove's search (its 20+ row's two lands have no link, so the search takes no row:
  `mana._deciding_put`; weighed it would read 2.149 on Commander, the text about 2.58, today
  4.298); a link of the card itself reads no chance of a use, as it reads no condition
  (`impact.per_use`), so a self-moving arm is not weighed (Loathsome Troll, Goblin Kaboomist's
  and Bangchuckers' lost flips, Mistbreath Elder's "otherwise"): the self-leave reading's own
  slice; Mogg Assassin's flip, whose arms take creatures of different sides, keeps its best arm
  at its half (`impact._chooser_unread`) until the record reads phase's `target_chooser` (the
  loss's target is the opponent's pick). The uncovered either/ors above keep today's reading
  (Six-Sided Die, Breeches, Vault 11 and Scattering Stroke carry no outcome; Goblin
  Assassin's and Rakdos, the Showstopper's untyped flips, once under DEATH L16b, are weighed
  at a half since record fixes, part three, fix 8; since the fix round, a typed
  coin flip one of whose outcomes the text gives holds no instruction is held by DEATH L5b at
  removal's reading before S7, `terms.Outcome.missing` / `reads.flip_outcomes_missing`: Plasma
  Caster, whose "Otherwise, this Equipment deals 1 damage to it" phase parks after the flip,
  0.562 on Commander, and Crooked Scales, whose "If you lose the flip, destroy target creature
  you control unless you pay {3} and repeat this process" the walk skips as the card's own
  drawback, 0.524; DEATH L5b is deleted once the record holds an outcome for each; Plasma
  Caster's closed by record fixes, part four, fix 4, the parked "Otherwise" its flip's other
  side, 0.656; L5b keeps Crooked Scales). Goblin
  Archaeologist ("{R}, {T}: Flip a coin. If you win the flip, destroy target artifact and untap
  this creature. If you lose the flip, sacrifice this creature.") is held since the pin's move to v0.148.0
  (2026-12-24; its even coin reads as a condition, a little high); before, it was not: phase typed the
  text's one flip as two, the first with the win alone, the second (after the untap) with the
  loss alone, which the walk skips, so no record tells the first flip's loss from a flip whose
  text has none; its destroy is an artifact's, which no number reads, so nothing moves (the
  shape is a `misparsed_shapes` row's to fix). Fraying Line: CLOSED by the owner's ruling G61,
  built (ADR-0070, "five rulings built": 3.283 on Commander, DEATH L5c went). Since
  S8 the numbers weigh an "if they don't"; Pillar Tombs of Aku and Umbilicus hold a counted
  link in one arm only and keep main's reading with no row; Carrionette's "unless" is no outcome. LEFT BY THE
  REVIEW OF S4 TO S7 (`drafts/review-b9-s4-s7.md`), each moving no row answer: Thunderwave
  ("Roll a d20. 1—9 | Thunderwave deals 3 damage to each creature. 10—19 | You may choose a
  creature. Thunderwave deals 3 damage to each creature not chosen this way. 20 | Thunderwave
  deals 6 damage to each creature your opponents control.") reads its 10—19 row under an
  unread narrowing ("each creature not chosen this way"), 1.284 on Commander, where by the
  text the controller spares a creature of their own and the row takes the opponents'
  creatures as 1—9 does: about 3.94 against the code's 2.659; Comet, Stellar Pup's "6 — [+1],
  and you may activate Comet's loyalty ability two more times this turn." reads none of the
  extra activations (its "4 or 5" damage row at a third, 0.254 on Commander, at most about
  1.5 times that with them, still under the removal line of 0.434); Journey to the Lost
  City's "20 | Put all permanent cards exiled with this enchantment onto the battlefield, then
  sacrifice it." has no mana link (its 1—9 land at 0.45, 1.445 on Commander, the 20 row worth
  about 0.05 more); Druid of the Emerald Grove ("search your library for up to two basic land
  cards and reveal them, then roll a d20. 9 or less | Put those cards into your hand … 10—19 |
  Put one of those cards onto the battlefield tapped and the other into your hand … 20+ | Put
  those cards onto the battlefield tapped") is held at main's 4.298 where the text gives about
  0.5 x 4.298 + 0.05 x two lands, 2.58 (its 20+ row has no link; weighed as it stands it would
  read 2.149) until each put is a link of its own; Coercive Portal ("Will of the council — At
  the beginning of your upkeep, starting with you, each player votes for carnage or homage. If
  carnage gets more votes, sacrifice this artifact and destroy all nonland permanents. If
  homage gets more votes or the vote is tied, draw a card."): CLOSED by the owner's ruling G64,
  built (ADR-0070, "five rulings built": `outcomes.never`; it leaves every removal row); Mirror March ("Whenever a nontoken creature you control
  enters, flip a coin until you lose a flip. For each flip you won, create a token that's a
  copy of that creature."), a flip whose number of flips the tree does not give (no share),
  would read both DEATH L5's condition value and the weighing's smaller outcome were a link of
  it counted: none is, so nothing moves. LEFT BY S8 (ADR-0070, "either/or outcomes: "instead"
  and "if you don't", weighed"): the S2/S3 list's arms with no link of their own are held at
  main's reading by the numbers (`impact.unread_arms`: an arm holding a verb the family reads
  and no counted link; one creature against a sweep or fewer targets), each a builder gap or
  record fault to fix before its card is weighed: Arrow Storm, Lightning Surge, Urza's Rage
  (the upgrade under a `ChooseOneOf`), Shower of Coals and Sundering Stroke (a `DamageAll` on
  "those ... and/or players", no link), Twinstrike and Gideon's Triumph (links naming no
  creature), Scorching Lava (its kicked rider parked; the damage resolves in both arms),
  Whirlpool Whelm (the tuck, no link), Mythos of Snapdax ("you choose ... instead" parked),
  Mythos of Illuna, Hazel of the Rootbloom, Yidaro; Composer of Spring and Court of Bounty
  (mana); Golden Demise (its "only creatures your opponents control" typed as a `Pump` on any
  target; its link reads the record's condition since DEATH L8f went, no number moving),
  Marsh Casualties (closed by record fixes, part six, fix 6: `misparsed_shapes` writes the
  kicked arm as the mass verb, weighed) and Shatterskull Smashing ("twice X ... divided" read on one target with no X). The
  restated arm's missing planeswalker and battle links move no number (no number reads them).
  Raka Sanctuary and Safana, Calimport Cutthroat (both arms conditional) read their upgrade's
  reading under G57, main's (Raka 0.394 on Commander, outside its removal row; R13's rest on
  top, 0.476, would weigh a repeating ability by the rule G57 replaced). Card draw's
  repeating "instead" is weighed by R13 with its own ceiling, not G57; a static's "instead"
  holds no outcome (DEATH L32d; closed by record fixes, part four, fix 3, `reads.static_arms`,
  weighed by G57: 0.743). LEFT BY S8'S REVIEW AND FIX ROUND 1
  (`drafts/review-b9-s8.md`), readings of the one condition value (ONE-VALUE), not of S8:
  (i) Sulfurous Blast ("Sulfurous Blast deals 2 damage to each creature and each player. If
  you cast this spell during your main phase, Sulfurous Blast deals 3 damage to each creature
  and each player instead.") reads "cast during your main phase" as a condition
  (`CastDuringPhase` among `reads._PAID_CONDITIONS`), 3.447 on Commander; were the cast's
  timing the caster's free choice (G52's reason), the 3-damage arm would count in full, 3.836
  (the review's note); (ii) Gangrenous Zombies ("{T}, Sacrifice this creature: This creature
  deals 1 damage to each creature and each player. If you control a snow Swamp, this
  creature deals 2 damage to each creature and each player instead.") and Tower Worker
  ("{T}: Add {C}. If you control creatures named Mine Worker and Power Plant Worker, add
  {C}{C}{C} instead.") read a snow Swamp and two named Workers at the one value, 0.70, which
  the review found implausible for both; no ruling asked. (iii) Escape: CLOSED by the owner's
  ruling G71, built (ADR-0070, "five rulings built"): Phlage 1.202 to 0.758 on Commander, Uro's
  mana 0.822 to 0.766.
  (e9) LEFT BY THE REVIEW OF PHASE C PART FOUR (`drafts/review-table-c4.md`). (i) C13 (an
  optional trigger's count-once word, DRAW L2): RULED and narrowed by C13, part one (S1): a
  repeating RETURN of a card from the graveyard (Wort, Boggart Auntie; Ravos, Soultender;
  Krile Baldesion; Necromantic Thirst; Emeria Shepherd; Treasury Thrull; Sword of Light and
  Shadow), from the card's own exile pile (Endless Horizons, Ethereal Forager) and a
  repeating SEARCH for a named kind (Ratcatcher, Tempest Hawk, Remembrance) count once by the
  owner's G72 (rows DRAW L2a, L2b, L2c); open: an input of each supply (the graveyard's
  stock by kind, the pile's size, the deck's count of the kind), which releases them. (ii) FOR THE SLICE ON COSTS: CLOSED for a spell's
  and a trigger's plain creature by costs part one, item 4 (Tip the Scales's creature carried
  on the link), and for an activated or loyalty ability by costs part two, item 2 (its
  removal and card-draw links carry the activation cost's creatures and the resolving ones:
  Minsc & Boo, Timeless Heroes's -2, Grist, the Hunger Tide's -2, Garruk Relentless's,
  Heart-Shaped Herb's read 1; no number moves, each used once a game); also left: Yannik, Scavenging Sentinel's exile until it leaves and
  Cemetery Desecrator's graveyard card (no payment typed, no ruling prices them), and "any
  number" read as mandatory (Yotia Declares War, Nihiloor, Teferi Akosa of Zhalfir's -3, Nyssa
  of Traken, Jalira's Show): no one read of the record decides it (phase writes the "any
  number" on Nyssa's count only); by the rulings only Yotia's artifacts would move (0.7366 to
  0.5156 theirs on Commander), the ADR's amendment "costs, part one", item 4. (iii) `terms.reflexive_on_mandatory`
  does not ask whose instruction the "when you do" waits on (no card of today's bulk has
  another player's).
  (f2) LEFT BY COSTS, PART TWO AND ITS FIX ROUND 1 (ADR-0070's amendment "costs, part two: a cost
  paid as an ability resolves is priced as an activation cost is", "Fix round 1"; proofs
  `impact/costs-2/`, `impact/costs-2-fix1/`). (i) UNTAPPED CREATURES TO TAP ARE READ AS OTHERS
  OF A CREATURE CARD, whatever the card is (`Board.untapped_others`: of your turns with the card
  out as a creature of yours, those with as many more). Raff, Weatherlight Stalwart ("Whenever
  you cast an instant or sorcery spell, you may tap two untapped creatures you control. If you
  do, draw a card.") can tap itself (CR 302.6 stops only "A creature's activated ability with
  the tap symbol or the untap symbol in its activation cost"): 0.7778 / 0.7628 / 0.7113 cards
  (limited / Brawl / Commander) as built, 1.2624 / 1.2494 / 1.0973 with Raff one of the two
  (`costs-2-fix1/raff-probe.txt`). Not fixed in the one place: of the sixteen cards the read
  reaches (`costs-2-fix1/census-tapped-bd7ecee9.txt`), four creatures pay {T} beside the tap
  and so tap others (CR 107.5: "A permanent that's already tapped can't be tapped again to pay
  the cost": Tradewind Rider, Loam Dryad, Jaspera Sentinel, Saruli Caretaker), four creatures
  pay none and may tap themselves (Raff; Larder Zombie's and Supportive Parents's activated
  costs, and one card legal nowhere), and eight are no creature, where the read's condition on the
  card being one of your creatures does not hold either (Springleaf Drum, Dragonbroods' Relic,
  Scene of the Crime, Holdout Settlement, Survivors' Encampment, Unerring Sling, Symbiotic
  Deployment, Prosperous Partnership). It needs the link to say whether the card is a creature
  and whether its own {T} is paid, and the share read by each. (ii) A GIVE-UP OF THE CARD ITSELF READS ONCE, never the smaller
  of once and its use-rate reading: Eden, Seat of the Sanctum ("{5}, {T}: Mill two cards. Then
  you may sacrifice this land. When you do, return another target permanent card from your
  graveyard to your hand.") reads 0.792 cards on Commander (0.8337 uses x 0.95), where the
  smaller of once and its reading at the use rate would be 0.706 (0.7429 x 0.95; the review's
  figures, `review-costs-2/reviewer/`); an activation cost's sacrifice of the card is read the
  same way (once). Whether CEILING's "the smaller of once and its repeating reading" reaches a
  use that ends the card's stay is the owner's. (iii) THE SPARE-CARD CAP DOES NOT COUNT THE
  CARDS A USE DRAWS: Quintorius, History Chaser's "[+1]: You may discard a card. If you do, draw
  two cards, then mill a card." is capped at 1.1131 uses on Commander by the spare cards (the
  land cards past five), 2.79 uncapped (the review's figure), though each use draws two
  for the one it discards; an activation cost's discard is read the same way. The owner's.
  (iv) WHAT A FORAGE COSTS IS NOT PRICED: "exile three cards from your graveyard or sacrifice a
  Food" (CR 701.61a). How often it can be paid is counted (`rare_conditions.forage`), but for a
  boost's: Bushy Bodyguard's counters keep the condition value.
  (f3) DAWN OF A NEW AGE'S NUMBER IS A CEILING (costs part two, the verification of fix round
  1). "This enchantment enters with a hope counter on it for each creature you control." The
  uses are capped by the mean creature count over all copies against the mean stay, so copies
  with many creatures lend uses to copies with none: 1.7114 / 1.2021 / 1.5838 cards (limited,
  Brawl, Commander) where each copy's own count against its own stay reads 1.1384 / 0.8590 /
  1.0461 (per arrival turn: 1.4686 / 1.2019 / 1.3801). Read the count by the board's spread
  of creature counts (`Board.past_kept` already turns that spread into a capped count), in
  `impact.counter_bound`. Also there: a `basic:` key would read the colour identity as nothing.
  (f4) LEFT BY COSTS, PART THREE (ADR-0070's amendment "costs, part three: a cost the card
  supplies itself is a delay, and the kinds other rulings price"; proofs `impact/costs-3/`). (i)
  A SUPPLY THE CARD MAKES WITH NO RATE ON THE BOARD keeps its count-once word: another activated
  ability of the card makes it (Molten Hydra, Component Pouch, the Thallids' Saproling
  sacrifices, Skeletal Vampire), an event the board does not rate (a death; damage, among it
  Umezawa's Jitte's "deals combat damage" to anything, which has no combat rate; a draw, evolve,
  life; "Whenever you attack",
  a player's attack: Long-Range Sensor), a step of every player's turn (Koma, Cosmos Serpent),
  a producer under a condition (Runaway Steam-Kin, the storage lands) or of an amount it does
  not fix (Ramos, Dragon Engine; Aetherflux Conduit), two producing events (Gwen Stacy), and a
  cost of an X, "all" or "any number" (Torture Chamber, the Bakus): `costs-3/classify-main.txt`.
  (ii) A SUPPLY TWO ABILITIES SHARE is held whole (Aethertorch Renegade's four energy, Firemind's
  Research, Weather Maker): splitting it between the abilities is a reading no ruling gives. (iii)
  THE BOUND IS TAKEN AT THE TURN THE SUPPLY IS PAID, not the turn it can be spent: two energy
  as Servant of the Conduit enters read two uses a copy (1.838 mana on Commander), though its
  {T} ability waits a turn and the creature may be gone by the second, as the counters a card
  enters with are already read (`impact.counter_bound`). (iv) ZOMBIE ASSASSIN: phase writes
  "Exile two cards from your graveyard and this creature" with the card itself as a third
  graveyard card of no kind; a correction row (`_card_ir/misparsed_shapes`, keyed on structure,
  with a retirement canary) would let the card read as the card itself, once: held at 0.452.
  (v) CLOSED by fix rounds 1 and 2 (G88): an exerting tap ability reads p / (1 + p), p the
  plain tap's rate (`deaths.ability_use_kind` leaves the exert out; `impact.skipped_untap`); the
  attack's halving is (ix). Open: the exact chain from the turn it arrives (untapped then) reads
  7.5% to 11% more uses than p / (1 + p) (the verifier of fix round 1, `probe_exact.txt`: Angel of
  Condemnation about 0.409 on Commander against 0.377; no row moves). And the token count reads
  exert as another cost (`bodies`, `ability_use_kind(exert_is_cost=True)`: Steward of Solidarity
  0.569 tokens on Commander); it should read the plain tap's rate through the skipped untap as the
  other numbers do (about where it is: the verifier's 0.2896 against 0.2957 a turn).
  (vi) A COUNTER PUT ON THE CARD ITSELF AS A COST (Wall of Roots, Mazemind Tome) and ITS UNTAP
  SYMBOL (Hateflayer, Vikya) keep their count-once word: no ruling prices them.
  (vii) THE DECK'S OWN ENERGY AND TOKENS, READ PER DECK, for the measurement stage: the refill
  counts only the card's own production (G85, the owner's "All three, as first ruled",
  withdrawing G90), though every energy card of the deck feeds one pool (CR 107.14) and any token
  of the kind pays a sacrifice (CR 701.21a): Aethersquall Ancient 0.742 opposing creatures on
  Commander (3.580 on main), Roil Cartographer 0.007 cards (1.623). The swaps of the two energy
  precons (LivingEnergy_DRC, CreativeEnergy_M3C) change with this slice; the owner accepted it. (viii) CLOSED by the token count's slice 5
  (ADR-0070's amendment "the token count, slice 5: the costs already ruled"): the token count
  reads the refill (Thallid 0.312 on Commander, its use rate under the 0.436 the counters pay
  for; Zektar Shrine Expedition 0.251), an activation cost's creatures and the measured shares
  of a carrier and of others to tap. Left from it: (a) the equip mana as the first carrier's
  turn, which the other three numbers read as `start` (Avacyn's Collar 1.198 to 1.188 on
  Commander and UP on limited, 0.920 to 1.008; Gisa's Favorite Shovel 0.998 to 0.909); (b) and
  (c) CLOSED by the token count's slice 6 (ADR-0070's amendment "the token count, slice 6"): the
  other supplies a cost spends, the activation cost's and those given up as it resolves, and
  the counters a card enters with, read as the removal number reads them (Zombie Infestation
  1.371 to 0.740, Elenda and Azor 2.226 to 1.960 on Commander; the entering counters move no
  card); (d) whether the carried share discharges G73's condition
  value (Captain's Claws 0.998 against 1.426); (e) the unmeasured costs, held by the owner's
  "MEASURE FIRST" (72 cards carry a cost word; the one-use reading moves 31 on Commander, the
  planner's 30 Commander-legal; `impact/token-value-5/emul-table.txt`); (f) exert, kept by G88;
  (g) Dark Depths' thirty mana of its own activations before its trigger, which no ruling
  prices; (h) Golem Foundry (0.038) and Baku Altar (0.591) read their refill at the narrow
  cast-trigger group's rate, measured on limited with no artifact or Spirit / Arcane filter
  and carried: a floor for a deck built on them: the measurement stage's per-event rates;
  (i) part 0's `sacrifices` reaches 12 of the 72 held makers with no number moving (the cap
  never binds): re-check when the owner rules on the unmeasured costs; (j) the equip start
  reads a one-mana Equipment as a two-mana card in the other three numbers. (ix)
  THE EXERT ATTACK READING STILL HALVES (`impact.EXERT_EVERY`) where the activation cost now
  reads p / (1 + p) (G88): making the attack the same is to be measured (it moves attack-exert
  cards up slightly). (x) A SUPPLY TWO ABILITIES SHARE and A CARD TYPE SACRIFICED (G89: Sai,
  Master Thopterist's "two artifacts") wait for the measurement stage's supplies of your
  artifacts and tokens.
  (f1) LEFT BY COSTS, PART ONE (ADR-0070's amendment "costs, part one: what a card makes its
  controller give up on resolution", items 3 and 5; proofs `impact/costs-1/`). (i) CLOSED by costs
  part two, item 4 (the card's own counters, `terms.counters_given`; DRAW and DEATH L63 deleted:
  Dawn of a New Age 0.5834 to 1.5838 cards after its fix round 1 read the hope counters, one
  for each creature you control, at the board's count as it arrives, Clockwork Hydra 0.3546
  to 0.6973 theirs on Commander, into its removal row). It read: DRAW L63 and
  DEATH L63: a mandatory cost the board prices on an ability that goes again is capped by no
  link fact (Dawn of a New Age 0.5834 to 3.8140 cards on Commander without the row; Clockwork
  Hydra 0.3546 to 0.6973 theirs): the resolving payment's supply on the link (`counter_uses`
  from the counters the card enters with, `spends`; costs part two puts the resolving supply on
  `spends`, `terms.supplies_given`, so L63 is left with the card's own counters). (ii) The
  optional costs of a measured supply other than a creature (cards from hand 150, life 36, a
  land 10, a graveyard 4, mana): COST prices them, the record reads the controller's own
  condition; costs part two prices cards from hand, life, a land and untapped creatures (item
  4); forage keeps its condition ((f2) iv). OPEN FOR MANA: an optional mana payment on a
  trigger, a spell or a static is still read at the one condition value: 533 records (part
  two's count; part one's 529 counted otherwise), about 186 of them with links (card draw 81,
  removal 44, tokens 61: the review of part two's count). It waits on a measured rate of such
  payments made, by the cost and the mana left after paying (the use-rate table, E28, is
  measured on activated abilities only, and `impact.use_turns` reads it for an activated
  delivery alone), and for a one-shot a weighing of the card's own cost with the payment on
  its turn; to be planned with the measurements after the table step. (iii) CLOSED by costs part two,
  item 4 (`supplies._any_card`: a resolving discard names no card unless at random or under an
  "unless" filter; the mandatory ones priced by G54's view, Akoum Flameseeker). (iv) CLOSED by costs part two, item 3
  (an optional give-up of the card itself is a cost: no condition, and what waits on it goes
  off once, `terms.priced_option`, `terms.ends_its_card`).
  (e8) LEFT BY THE REVIEW OF "A FORCED MOVE IS AN EDICT" (`drafts/review-edict-moves.md`). (i)
  BANE OF BALA GED ("Whenever this creature attacks, defending player exiles two permanents
  they control."): the defending player's forced exile is not read as the sacrifice form
  (0.273 / 0.342 / 0.546 on limited, Brawl and Commander; 0.121 / 0.139 / 0.267 as a
  two-permanent edict, likely out of the removal rows); the slice's measurement missed it
  (its actor test takes a scoped player or none). (ii) NICOL BOLAS, DRAGON-GOD's +1 ("Each
  opponent exiles a card from their hand or a permanent they control."): no leave link, phase
  dropping the "or a permanent they control" half. (iii) A TARGET OPPONENT'S FORCED EXILE AT
  THE KILL LEVEL where an each-opponent's reads none: read alike, Strategic Betrayal and End
  of the Hunt 0.791 to 0.865 on Commander, Blot Out, Debt to the Kami and Doomfall to 0.863,
  Azula, Cunning Usurper 0.787 to 0.741; no row.
  (f0) LEFT BY THE REVIEW OF "THE ANY SIDE" (`drafts/review-any-side.md`). (i) A CARD COUNTS
  ITSELF AS ITS OWN VICTIM THOUGH ITS FILTER EXCLUDES IT: CLOSED for Defiler of Souls and
  Ruthless Winnower by the slice "a move a player must make of their own permanent is an
  edict, whatever the verb", item 4 (`impact._its_own_victim` over
  `deaths.card_meets_narrowing`, read by `_edict_takes`): "any" Brawl / Commander 2.049 /
  5.975 and 2.622 / 6.981, the review's hand values. LEFT: Kuon's Essence ("At the beginning
  of each player's upkeep, that player sacrifices a creature of their choice.", the
  enchantment face of a flip card): its link's face is no creature, but `impact.stays_as`
  reads the card as its creature front face (a stated simplification read for its stay too),
  so the card is counted out as one of your creatures; it needs the stay read per face, not
  the filter read. (ii) ONE USE OR ONE A SHARE: a link the
  count-once ceiling holds reads once on each share since the slice (Woebringer Demon 2.226
  on Commander, 1.455 if one use in all is weighed by whose upkeep it falls on; Pillar Tombs
  of Aku 0.766 / 0.363; also Kuon's Essence, Keldon Twilight, Dystopia, Umbilicus, Curse of
  the Cabal): built on the ruling's words, for the owner. (iii) TAINTED AETHER'S SPLIT EXISTS:
  `Board.arrivals` is per player; the choice is whether the trigger keeps the stated pooled
  `event_rate`, split by it, or reads `arrivals` (which moves "yours" and "theirs"). (iv)
  MISSED BY THE MEASUREMENT: Curfew ("Each player returns a creature they control to its
  owner's hand.") and Foreboding Steamboat need what Words of Wind needs (Curfew BUILT by the
  slice "a move a player must make of their own permanent is an edict, whatever the verb",
  item 3; Foreboding Steamboat left there: its "each player chooses two" is a `TargetOnly`
  under `player_scope: All` with no count, then an exile of `ParentTarget`); Divine Reckoning's
  "destroy the rest" is read as one take; Killing Wave, Consuming Tide and Descent into
  Madness have no leave link.
  (f) THE RULING ON THE "ANY" SIDE, COMPLETE (fix round 1's fix 2 and its verification).
  NARROWED by the slice "the any side: each share on its own" (ADR-0070's amendment of
  2026-12-05; `~/mtg/tuner-work/cause-graph/impact/table-any-side/`): measured on the whole
  bulk, every link one use of which takes from each player (shape a) already read yours plus
  theirs but Possessed Portal (built); the step triggers of every player's turn that take from
  that player (shape b: Smokestack, Doom Foretold, Braids, Cabal Minion, Woebringer Demon below;
  Call to the Grave, Defiler of Souls above) now read each share on its own
  (`impact._read_by_share`). Left:
  a trigger each of whose events is one player's (shape c) needs its uses split by whose event
  it is, and THE BOARD HAS NO PER-PLAYER RATE FOR THE EVENTS (the slice's item 3: nothing
  built). Every such trigger is read at the one stated, pooled `Board.event_rate` (0.5 a turn,
  every player's events together) on every side; `Board.arrivals` is one per-player figure,
  the same for each player, which these triggers do not read. MISSING INPUT: a measured rate
  of each event by whose it is (creature spells cast by you and by each opponent; creatures
  entering under your control and each opponent's; "a player puts an Island or blue permanent
  onto the battlefield"; damage dealt to the card by sources of yours and of each opponent's).
  Adding today's "yours" and "theirs" (0.771 for Aether Barrier on Commander) counts every
  event on both sides, so it is no ruling's value either. Commander, "any" / yours + theirs:
  Aether Barrier ("Whenever a player casts a creature spell, that player sacrifices a
  permanent of their choice unless they pay {1}.") 0.142 / 0.771, Tainted Aether ("Whenever a
  creature enters, its controller sacrifices a creature or land of their choice.") 0.419 /
  1.965, Nature's Wrath 0.125 / 0.431, Phyrexian Obliterator 0.221 / 1.089. An "each player"
  text read as one take (shape d) needs the link to read every player, and that needs MORE
  THAN THE LINK'S REACH AND PLAYER (the slice's item 4: stopped, nothing built; Words of Wind
  BUILT by the slice "a move a player must make of their own permanent is an edict, whatever
  the verb", item 3: Commander theirs 0.331 to 0.813, "any" 0.334 to 2.039), and moves the
  "theirs" number too: Words of Wind ("each player returns a permanent they control to its
  owner's hand"; Tradewind Rider Avatar, legal nowhere, the same) is phase's `Bounce` under
  `player_scope: All`, a move, and `deaths._death_link` sets `each_player` for a sacrifice
  only, while `impact._edict` / `_each_side` read only a sacrifice: one take today on each
  side, where each opponent returns one (Commander "theirs" 0.331, one creature of any one
  opponent). Fade Away
  ("For each creature, its controller sacrifices a permanent of their choice unless they pay
  {1}.", by its ruling "each player counts up the number of creatures they control, then they
  make the required number of payments and/or sacrifices") is a `Sacrifice` by
  `ParentTargetController` under phase's `repeat_for` (an `ObjectCount` of every creature):
  no shared read turns that repeat into each player's own count. Commander, "any" / yours +
  theirs: Fade Away 0.151 / 0.776, Words of Wind 0.334 / 1.557. Slow Motion ("that player sacrifices that creature unless they pay
  {2}") takes the one creature it is on: another player's share is a right interim (0.608; 0.629
  if you pick the creature it goes on, which no ruling reads). Also left by the slice (its
  ADR file's "fits none"): a trigger granted to every creature on its holder's controller's
  upkeep (Magus of the Tabernacle 0.883 / 1.705, Pendrell Mists, Vile Consumption: no link
  fact says each holder's controller), "You and that player each sacrifice" (Infernal
  Offering), "any number of target players each" (Priest of Forgotten Gods); and a target you
  pick among the active opponent's creatures on each opponent's upkeep (Persistent
  Constrictor's "-1/-1 counter on up to one target creature they control": "any" 2.888 above
  the "theirs" 2.526 the text gives; Tooth Collector), read on "any" as either side's.
  (f2) Plague Fiend's own side: CLOSED by the slice "the any side: each share on its own",
  item 5 (`boosts._dealt_combat_damage_by_yours`: the creature the card or a creature of yours
  deals combat damage to is another player's; 13 cards' "yours" to 0). Left: an Equipment's
  or Aura's creature dealing combat damage to a creature ("equipped creature", `AttachedTo`:
  no card of the shape names the damaged creature in a leave link today) keeps either side;
  a creature of yours blocking or blocked (`boosts._event_object`'s `_COMBATANT_MODES`) is read
  as the opponents' only where the card itself is the combatant, a read the combat-damage one
  does not share (one combatant read for both is its own slice, with movers).
  (g) "TARGET OPPONENT EXILES A CREATURE THEY CONTROL": CLOSED by the slice "a move a player
  must make of their own permanent is an edict, whatever the verb" (ADR-0070's amendment of
  2026-12-05), item 2: `reads.chosen_by_a_scoped_player` reads the scoped player named
  through the player the ability targets (phase's `actor` `ParentTarget`,
  `reads.effect_doer`, `reads.targeted_players`). Blot Out, End of the Hunt, Strategic
  Betrayal, Debt to the Kami, Doomfall and Azula, Cunning Usurper read "yours" 0, "theirs"
  as before; Early Winter's creature mode ("Exile target creature.") stays either.
- **What the slice "a move a player must make of their own permanent is an edict, whatever
  the verb" left** (2026-12-05; ADR-0070's amendment of that title;
  `~/mtg/tuner-work/cause-graph/impact/edict-moves/`). (a) A target opponent's own move
  ("Target opponent exiles a creature they control" — Strategic Betrayal, Blot Out, End of
  the Hunt, Debt to the Kami, Doomfall, Azula, Cunning Usurper) reads "theirs" as a target
  aimed at the kill level (Strategic Betrayal 0.722 / 0.735 / 0.791) where "Target opponent
  sacrifices" reads one creature whenever the opponent has one, no level (0.789 / 0.803 /
  0.865): whether another player's pick by another verb takes the level is unruled. (b)
  Foreboding Steamboat's "each player chooses two ... Exile them" (a `TargetOnly` under
  `player_scope: All` with no count, then an exile of `ParentTarget`) and Summon: Valefor's
  chapter I (a `Bounce` of a `TrackedSet`, no leave link) need the count and the chosen set
  read, not the edict read. (c) A card whose edict names its own tokens' creature type
  (Puppet Conjurer's Homunculus, Palani's Hatcher's Egg, Celestine Cave Witch's Insect)
  still counts itself as a victim on your side (`impact._its_own_victim` returns None):
  reading it out needs the card's own tokens among your creatures out. (d) Kuon's Essence:
  the flip card's enchantment face is read as its creature front (`impact.stays_as`).
- **What the slice "before the edict lane becomes a label: four link misreads fixed at their
  cause" left** (2026-12-11; ADR-0070's amendment of that title;
  `~/mtg/tuner-work/cause-graph/impact/edict-link-fixes/`). (a) A COST in an ability an Aura
  hands out is read as yours: the slice reads a granted ability's EFFECTS from its holder's
  side (`deaths._held_by`, CR 109.5, 603.3a), but the holder's controller pays a cost (CR
  602.2) and the removal number has no reading of another player's optional cost (it would
  count it as removal of their creatures). Four Commander-legal Auras that enchant any
  creature or land: Fallen Ideal and Animal Boneyard (theirs 0, would read 0.737 / 0.764 /
  0.795 on limited / Brawl / Commander), Lunarch Mantle (0.759 / 0.781 / 0.803),
  Consecrated by Blood (0.630 / 0.716 / 0.763); each stays in `sacrifice_outlets|you|`.
  (b) A granted trigger's own unit is read only for the sacrificer and the damaged player
  (`deaths._link`'s `granted`); passing it to every read moved five more cards by other
  causes (`x2/`, `verdict-x2.txt`): Cruel Deceiver and Simic Basilisk (a granted "destroy
  that creature" typed off its event, into every removal row; Simic Basilisk's own side
  above the opponents' where Serpentine Basilisk reads theirs alone), Mirror Shield,
  Vraska, Swarm's Eminence (typed a planeswalker without the creature, into every removal
  row at 0), and the returns of Far Traveler, Constricting Sliver and Estrid's Invocation.
  (c) No sacrifice link (their `edict_makers` keys kept by ledger rows since the slice "the
  edict lane is a label"): Choice of Damnations (phase types "all but that many
  permanents" as one untyped permanent: a `misparsed_shapes` row to a keep-N under the "If
  you don't" outcome). (d) THE DEATH AND SACRIFICE PAGES STILL READ `edict_makers` WHOLE
  (`need_reads._DEATH_FEED_KEYS`, the keyed fallback beside the death links; the
  graveyard-fill need reads the links since ADR-0070's amendment "the graveyard-fill need
  reads the links", 2026-12-12): two land-only offers the label let in (Argothian Wurm,
  Shivan Wumpus: "any player may sacrifice a land") sit on Commander's three death and
  sacrifice pages ("creatures that dies" twice, "creatures that sacrificed"; Argothian Wurm
  from rank 60), and neither can make a creature die. Choice of Damnations lacks the
  `opponents|target` subject as Rakdos, Patron of Chaos does (so on main too). (e) DIN OF
  THE FIREHERD'S LAND ARM READS `whose` `either`: "Target opponent sacrifices a creature of
  their choice for each black creature you control, then sacrifices a land of their choice
  for each red creature you control": the first instruction's link reads `theirs`, the
  second's (the same target opponent) `either`. The graveyard-fill need reads it right only
  because the land arm names no creature (`creature` False): it leaves the creature-card
  pages as "own side, lands only" where the text makes it opponents only; any read of its
  land arm's side (a land-card page, `land_destruction`) would count it as aimable at you.
  Land Equilibrium likewise ("If an opponent who controls at least as many lands as you do
  would put a land onto the battlefield, that player instead ... sacrifices a land of their
  choice": giver `chosen`, `whose` `either`, where only an opponent can be that player).
  (f) MAKE AN EXAMPLE'S LINK HAS NO TYPES ("Each opponent sacrifices the creatures in their
  chosen pile"): `types` empty and `creature` False, so no read that asks for a creature
  (the death need, the fill need, the removal number's `counted_links`) counts it; the
  graveyard-fill need leaves it out rightly by side (`theirs`), whatever its types. (g) NO
  EDICT FEEDS A FILL PAGE THAT NAMES NO CREATURE CARD (The Gitrog Monster's "Land cards
  reaching your graveyard" keys `land_sacrifice_makers` only; Anikthea, Hand of Erebos's
  "non-Aura enchantment card from your graveyard"): the edict arm is read only where the
  need names creature cards, as main keyed `edict_makers` only there. Since the slice's fix
  round 1 it meets the need's own card types beside a creature (`labels.edicts_your_card`:
  Gerrard, Weatherlight Hero's artifact and creature cards); an edict of a land or an
  enchantment that may be yours (Feast of Worms's "its controller sacrifices another land",
  Abzan Advantage's "Target player sacrifices an enchantment") could feed such a page by the
  same read, and would enter pages main never had. (h) NICOL BOLAS, PLANESWALKER'S −9 READS
  OPPONENTS ONLY: "deals 7 damage to target player or planeswalker. That player or that
  planeswalker's controller discards seven cards, then sacrifices seven permanents of their
  choice". The target can be any player, you included (CR 115.1), but the sacrifice link
  reads giver `opponents`, `whose` `theirs` (lane `opponent_discard|opponents`), so it
  feeds no creature fill page. The review of the slice "the graveyard-fill need reads the
  links" found it the only one of the 135 opponents-only leavers whose text can reach you
  (`impact/review-fill-need/mine/leavers-scan.txt`). (i) MALIK, GRIM MANIPULATOR'S
  SACRIFICE LINK READS `whose` `yours`: "you and target opponent each secretly choose a
  creature that player controls. Then those choices are revealed, and that player
  sacrifices those creatures": the opponent sacrifices. The review found no label reading
  the fact today; the fill need reads the card out (no edict link: its `edict_makers` key
  comes by a ledger row).
- **What the slice "the removal labels: two facts and a view per key" left** (2026-12-13;
  ADR-0070's amendment of that title; `~/mtg/tuner-work/cause-graph/impact/removal-facts/`).
  (a) Nothing reads `DeathLink.targeted`, `DeathLink.ultimate` or the views
  (`labels.KEY_VIEWS`) yet: the key slices switch the lanes one key at a time; the crimes
  serve reads `targeted` and `targets_player` since 2026-12-14 (`crime_makers`). (b) `targeted` misreads where the link
  itself is misread: 13 legal cards read targeted with no target in their text (phase types
  the object as one: Suffocation, No Quarter, Mannichi, the Fevered Dream; mass pumps typed
  as one creature: Golden Demise), and about a dozen read untargeted though targeted (an "it"
  in a recovered "instead": Bring Low, Dragon's Fire; "the other" of two targets:
  Retribution; Longstalk Brawl's fight; Master of the Wild Hunt's shared recipient).
  (c) `removal_tutors._LAND_ANSWER_DEST` is the lane's twin of `labels._LAND_REMOVAL_KINDS`:
  delete it when the land subjects switch.
- **What the slice "the edict lane is a label" left** (2026-12-11; ADR-0070's amendment of
  that title; `~/mtg/tuner-work/cause-graph/impact/edict-label-build/`). (a) The edict
  walk reads the links' giver and types since ADR-0070's amendment "the edict walk reads
  the links" (`deaths.instruction_link`; since its fix round 1, `land_destruction|you|sacrifice`
  and the job read's `edict_each` take only a sacrifice a player must make, the link
  `certain`: the owner's ruling of 2026-12-12, which withdrew G116). `instruction_link`
  builds the instruction's link a second time, from the instruction alone, beside the
  memoized `leave_links` the key reads: the two builds agree on every card the bulk holds
  but Perilous Predicament, whose memoized links hold a second edict link (the
  nonartifact creature, Creature alone) that the instruction's link folds into its
  Artifact + Creature one: the union of types is the same, so no reader moves (the
  slice's review). A fix to `death_links`' per-unit walk (a made object, a restated "it",
  a replacement) is not seen by the walk until it reads the memoized links by position
  (an index of each instruction's link kept as `death_links` builds them).
  (b) `labels.gives_up` is read only by the edict walk (on sacrifice instructions); the
  forced exiles, bounces and tucks it holds are read by nothing; the crimes serve would
  gain seven cards under it. (c) Inevitable End's giver is `chosen` (the
  enchanted creature's controller, a permanent the Aura's controller targeted, CR 303.4a),
  where the census's probe read gave `each`.
  (d) The key and the edict walk differed on one legal card, Desolation (read by our own
  parser since), counting the walk's untyped answers (the review's figure was 18); by typed
  answers the key also
  holds Choice of Damnations, Make an Example and Malik, Grim Manipulator, which the walk
  answers with no type. Two link gaps the walk's census saw (`~/mtg/tuner-work/cause-graph/drafts/design-edict-walk.md`,
  A3): Make an Example's link ("Each opponent sacrifices the creatures in their chosen
  pile") names no type and reads `creature` False, so the walk answers it with no type and
  the death family's `feeds` takes none of its creatures; and Din of the Fireherd's second
  instruction ("then sacrifices a land of their choice for each red creature you control",
  the same target opponent) reads `whose` `either` where its first reads `theirs`. (e) "TARGET OPPONENT MAY SACRIFICE" READS AS EACH
  OPPONENT: Rakdos, Patron of Chaos and Braids's Frightful Return's chapter III (the only
  two such texts on the bulk) are written by phase with the wrapper's `player_scope:
  Opponent` and no `TargetOnly` (the review's `probe.txt`), so the giver is `opponents` and
  the key has no `opponents|target` subject (the crimes serve, CR 700.13: a spell or
  ability that "targets at least one opponent"). The key's scope is right; only the
  subject is missing. (f) NINE CARDS CHANGED THE SIGNAL'S TEXT ONLY (the ident equal; the
  label quotes no clause where the lane quoted a recovered one): Desolation, Gluttonous
  Hellkite, Goblin Assassin, Lurking Spinecrawler, Papalymo Totolymo, Pharika's Spawn,
  Ravenous Rotbelly, Tariff, The Pit. No tuner reader of `Signal.text` was found (the
  review's grep).
  (g) TARIFF'S "UNLESS" IS NOT IN ITS LINK (fix round 1 of "the edict walk reads the
  links"): "Each player sacrifices the creature they control with the greatest mana value
  unless they pay that creature's mana cost" is a sacrifice each player may decline (CR
  118.12a), but phase leaves the clause unparsed (`Unimplemented` "Unsupported unless
  clause"), the terms record holds no decider for it and the recovered link reads
  `certain`, so the interaction job read keeps its `edict_each` weight (0.76; 0.41
  without it). Giving the record the "unless" also moves Tariff's removal number (an
  opponent's choice), so it is a record fix of its own. (h) MAY CIVILIZATION COLLAPSE
  (a Scheme, legal nowhere) leaves `land_destruction|you|sacrifice` and `land-removal`
  with fix round 1: its target opponent "chooses self or others" (a label, `decides`
  `chooses`), so neither land link is `certain`, though whichever arm is chosen its players
  must sacrifice. A read of "a player may decline" finer than `certain` (a `may` or an
  `unless`, not a label chosen) would keep it.
- **What the slice "the board-wipe row: a planeswalker's ultimate and a rider are no board
  wipe" left** (2026-12-13; ADR-0070's amendment of that title;
  `~/mtg/tuner-work/cause-graph/impact/wipe-rows/`). (a) DONE (the
  owner's ruling "ultimates are out of the removal row too", built by ADR-0070's amendment
  "the removal row: a planeswalker's ultimate is no removal for the template"): 11 cards
  leave Commander's removal row and 13 Brawl's and limited's, their events leave the floor,
  and Dakkon, Shadow Slayer's [-3] is no ultimate (he stays). The `removal-label` preset
  keeps them (it is the label); `land_removal_kind` and `exiles_one` still admit an
  ultimate (the removal facts review's (a)).
  (b) `DeathLink.rider` and `own_combat` are read by the row's test and, through it, by
  the four key views ADR-0070's amendment "the board-wipe labels: a view per key" built
  (`sweeps_away`, `kills_en_masse`, `bounces_en_masse`, `shrinks_en_masse`).
  `mass_bounce` and `population_shrink` are DONE (ADR-0070's amendment "the board-wipe
  lanes become labels, part one": two ledger rows, Raise the Palisade and Consuming Tide;
  its odd offers settled by G154), and so are `mass_removal|you|creature` and
  `mass_removal|you|` (part two: the views take reach `all` only, the coordinator's G152,
  so the 155 each-player edicts stay `edict_makers`' and the row keeps counting them; two
  ledger rows, Avatar's Wrath's negated-arm exile and the parked mass exiles of Sculpted
  Sunburst and Selective Obliteration, beside the older Path of Mettle and Catastrophe
  rows; its odd offers wait on the coordinator). Left: Kjeldoran Frostbeast, out of the
  key by ruling (3), now fires the membership floor's voltron carrier fallback (it had no
  other plan key).
  `keep_n_wrath` has no view until the kept count and the chooser's scope are on the
  links. (c) TWO TWINS OF `reads.sweep_rider`'s
  attachment read: the link-gap slice's `deaths._attached_to_an_earlier_object` (a `Host`
  whose filter is a back-reference, for the link's reach) and the lane-local
  `stax_and_tempo._attached_to_one_object` (any `AttachedTo`, `Host{Typed}` included):
  after the link-gap slice merges, both can read the shared one. (d) Ruling (3) of "THE
  BOARD-WIPE FAMILY'S BOUNDARIES" is built for the row and its search by ADR-0070's
  amendment "a sweep of the card's own combat is no board wipe", and for another object
  the ability names (a target, the trigger's object, an Equipment's creature, the
  creatures that damaged the card: the coordinator's G149 and G156) by the amendment "a
  sweep of one other creature's combat is no board wipe" (`DeathLink.one_combat`, which
  replaced `own_combat`; no card in a row today, so no row moved; Trial // Error leaves
  `mass_bounce|any|`); the `mass_removal` keys read the fact since "the board-wipe lanes
  become labels, part two" (Abu Ja'far, Cathedral Membrane, Defiant Vanguard, Kjeldoran
  Frostbeast, Wall of Nets, Glyph of Doom, Venomous Breath, Gaze of the Gorgon and Glyph
  of Reincarnation left them). Left: Gomazoa's "Put this creature and
  each creature it's blocking on top of their owners' libraries" (and Vortex Elemental's
  "blocking or blocked by it") has a link for the card itself only (reach one, your own
  side, carrying `one_combat` by the recovery mark): the creatures in its combat have no
  link, their side 0 on every board.
  Ruling (4) is built in the keys (part two: one-type and token sweeps entered
  `mass_removal`; the own-token cleanups stay out by `tokens_only`); none of its cards is
  in a wipe row today.
  (e) Closed by "before the board-wipe lanes become labels" (Homing Lightning, Izzet
  Staticaster, Light of Judgment carry their riders, and since "a parked same-name rider is
  narrowed and sized as the typed one is" the two same-name riders' numbers are the typed
  form's); `reads.chosen_into_the_set` takes the last choice before the destroy without matching
  the set it fills (latent: no card on the bulk hits it). (f) For the owner, with (a): a planeswalker's top ability
  that is no ultimate by `reads.is_ultimate` stays in the wipe row (The Eternal Wanderer's -4,
  Ajani, Strength of the Pride's 0, Ugin, the Spirit Dragon's -X).
- **What the review of the removal labels' facts and views left** (2026-12-13,
  `~/mtg/tuner-work/cause-graph/drafts/review-removal-facts.md`; nothing reads the facts or
  views yet). BEFORE THE KEY SLICES: (a) `labels.land_removal_kind` needs `not
  link.ultimate` (Ajani Vengeant's [-7] would enter the land key). (The exile and fight
  views take no ultimate since the removal keys' part one, by G118: Gideon Blackblade and
  Will, Scholar of Frost left `exile_removal`.)
  (b) Done: the owner stood by his decision (2) on its exact list (2026-12-14), and the
  removal keys' part three built it. (c) DONE (ADR-0070's amendment "the crimes page reads
  targeting, by the rule"): the crimes serve reads `crime_makers`, on `targeted`,
  `targets_player` and an Aura spell's target (CR 115.1b), Berserk's class on it (the
  owner's decision (3) of 2026-12-14).
  (d) MISREADS OF `targeted`: DONE in part (ADR-0070's amendment "before the removal key
  switches: the link misreads its recount found"): a damage recipient every source shares
  is a target where phase writes a description (Bartz and Boko, Signature Slam, Master of
  the Wild Hunt's first link); "those creatures" after a clause acting on one of two
  targets are the targets (Malamet Battle Glyph, Longstalk Brawl); a creature a target
  opponent chooses is no target (Imperial Edict, Wei Assassins: CR 115.10a); phase's
  fallback `Any` on an instruction that deals no damage, in an ability choosing no target,
  is no target (No Quarter, Chaos Moon, Golden Demise's "instead" arm, Witch's Vengeance,
  Order of the Alabaster Host: CR 115.4); Suffocation's link is
  gone (its damage is a player's). LEFT, each its own shape of one or two cards: an "it"
  after a parked heading target (Inquisitor's Snare); the die's rows typed as separate
  abilities (Six-Sided Die); recovered clauses the recovery marks no `TargetObject` ("two
  target", "among any number of target": Dead Ringers, Impact Resonance; a recovered "that
  creature": Friendly Fire, Arcum's Whistle; the mark is read by lanes, so fixing it is a
  lane slice); a group defined relative to the target between it and its "that creature"
  (Alpha Brawl's second link); the recovered "instead" "it" (Bring Low, Dragon's Fire);
  "the other" of two targets (Retribution). Read targeted though chosen: a random choice
  (Cinderheart Giant, whose ruling says it is not targeted, though phase's `Random`
  selection also marks "any target chosen at random", which is); "for each player …
  that player controls" with no "target" (Krenko's Buzzcrusher, whose ruling says so);
  Penregon Besieged's perpetual
  -1/-1; and "switch each creature's power and toughness" typed as one creature
  (Mannichi, the Fevered Dream; Mangled Soulrager; Reverse the Polarity), whose reach
  `one` is a NUMBER misread as well (its own slice). (e) DONE: `reads.is_ultimate` reads no ultimate on a walker printed with no
  loyalty of its own whose replacement puts every loyalty counter on it as it enters
  (Dakkon, Shadow Slayer; Jeska, Thrice Reborn); a walker printed above 0 that enters with
  additional counters keeps its ultimate (Ral, Leyline Prodigy), as `deaths`' loyalty wait
  reads it. Left: one shared starting-loyalty read would serve both.
- **What the review of the token table's blocked rows left** (2026-12-12,
  `~/mtg/tuner-work/cause-graph/drafts/review-body-rows.md`; none blocked the merge).
  (a) Facts known wrong, read by no number: Dimension X Pizzasaur's mandatory single target
  read as a free option (phase's `optional_targeting` on the wrapper); Kinzu of the Bleak
  Coven's and Timothar, Baron of Bats's optional exile held as an `event_object` payment
  (`_moves_the_card_that_died` misses a carried "may"). (b) FREE-DECLINE does not reach
  card draw's decline arm (`reads.free_decline` / `Branch.held` under an option with its
  own condition): N'Yami-Class Mother Ship 0.595, 0.850 carried through. (c) Cartographer's
  Hawk's "a player who controls more lands than you" (a target filter) is read by no
  number: 5.373 mana on Commander, 3.761 with the event qualifier's condition value.
  (d) No test reaches the convert branch of `terms._Builder._gives_up_itself` (Soundwave,
  Sonic Spy, 1.289 tokens): add one. (e) The shared read `effect_decided_by_another` still
  carries a first-clause "unless" everywhere and disagrees with the record on 27 cards.
  (f) Held with both numbers: Springheart Nantuko's "if you don't" after a payment (1.197
  as a free decline, 0.838 by the record: BODY L1y); whether G100 (a check of the
  controller's own pick is met) reaches the removal, mana and card-draw numbers (Krothuss,
  Lord of the Deep's own-side removal 0.112 to 0.146, tuner-read; Klothys, God of Destiny's
  mana 0.487 to 2.983: BODY L1z, L1lz): to the owner with numbers when the rows come up.
  (g) The coordinator's G115: Uchuulon reads 2.578 (the "once" sentence of G104 retired).
- **What the review of the token count's slice 6 left** (2026-12-11,
  `~/mtg/tuner-work/cause-graph/drafts/review-token-value-6.md`; none blocked the merge).
  (a) A state condition on an every-turn token maker reads the one condition value on EVERY
  player's turn with no cap: Dreampod Druid ("if this creature is enchanted") 7.321 on
  Commander and Ginger, Queen of Sweets ("if you're the monarch") 5.655, against 1.991 and
  1.558 at once a round: within their texts, by the rulings as worded, and the reading
  most likely to look wrong in a swap: watch the scoring runs. (b) Ophiomancer, Pest
  Rescuer and Keeper of the Accord are held at once a round on the builder's judgement (a
  board condition their own tokens end): 1.905 / 1.905 / 1.804 against 6.990 / 6.990 /
  5.413; no ruling. (c) First Response ("if you lost life last turn") is held on the
  coordinator's G114: 2.385 against 8.957. (d) Token makers with no body link read 0:
  Verdant Embrace, Predatory Advantage, Regna, the Redeemer, Spiny Starfish. (e) "For each
  opponent" read as one token: Age of Ultron, Sins of the Father. (f) Sentinel Dispatch's
  "first upkeep" is typed as every upkeep (a phase shape; the card is legal nowhere).
- **Open readings the review of the four link misreads left** (2026-12-11,
  `~/mtg/tuner-work/cause-graph/drafts/review-edict-link-fixes.md`; none blocked the merge).
  (a) Incriminate reads as an edict (0.865 opposing creatures on Commander) though its caster
  aims it at two creatures of one player: at the kill level 0.722 / 0.735 / 0.791 (limited /
  Brawl / Commander). (b) Inevitable End counts once (an ability on another permanent);
  repeating it would read 2.486 / 2.032 / 3.656; its take per use reads 0.701 / 0.500 /
  0.930, below the one creature its text always finds (the enchanted creature itself).
  (d) Shellshock reads
  `whose` yours and reach all (2.298 of your own creatures, none of theirs): a misread on
  main. (e) Granted COSTS on an Aura that can enchant an opponent's creature (Fallen Ideal,
  Animal Boneyard, Lunarch Mantle, Consecrated by Blood) keep main's reading: no ruling
  reads another player's optional cost.
- **What the table step's B1-2 (every player's own optional wheel) left** (2026-12-04;
  ADR-0070's amendment "who gains: every player's own optional wheel";
  `~/mtg/tuner-work/cause-graph/impact/table-b1-2/out/`). (a) The card-draw number has no
  floor for a use its controller may decline: an optional "discard your hand and draw" that
  loses cards on a turn reads below nothing there, and a link below nothing is added to the
  card's other abilities; only the card's total is floored at 0 (the mana number has one,
  `mana_impact.chooses`). On the movers only Imposing Grandeur's link is below nothing
  (-1.1430 / -1.2946 / -1.3686, its card 0, which a decline also gives), and a per-turn floor
  would raise Snort and Will of the Jeskai by 0.0057 / 0.0081 / 0.0104 (`handwork-fix1.txt`,
  "declined-floor"); Knollspine Dragon's and Oath of Scholars's links read below nothing too.
  The principle is already ruled (`mtg-utils/GLOSSARY.md`, "Free choice": "declining an option.
  The number reads the outcome that is best for the thing it counts"; the mana number's "a use
  its controller chooses ... worth no less on any turn than declining it leaves"); what is
  left is to build the floor in the card-draw number, and it needs the controller's own share
  of an each-player "may" read as their option first (`optional` reads False on all six
  movers: the table step's B1-3). (b) Imposing Grandeur's "the greatest mana value of a commander they
  own" is a count no board holds, read at the stated one card (`UNCOUNTED`). (c) The other
  actors of an optional clause's second half are not taken by `reads.instruction_player`
  (`census.txt`, phase's actor tags: `Opponent` on 12 cards — Tempt with Bunnies, Rootweaver
  Druid, Braids, Arisen Nightmare —, `ControlsCount` on Natural Balance,
  `ParentObjectTargetController` on Pattern of Rebirth and Verdant Succession); their links' `whose`
  already reads by other paths (`structure-links-fix1.txt`) and moved nothing.
- **What the review of the mana links' read of who receives left** (2026-12-04,
  `~/mtg/tuner-work/cause-graph/drafts/review-mana-who-receives.md`: merge after text fixes,
  made; outputs in `impact/review-mana-who-receives/out/`; card text from `scryfall-lookup`,
  rulings from `rulings-lookup`).
  (a) A PER-OPPONENT AMOUNT COUNTS ONE OPPONENT in the mana number on a multiplayer board. A
  read gap: fix it against the board's opponents, each opponent's choice at the board's one
  condition value. Rootweaver Druid: "When this creature enters, each opponent may search
  their library for up to three basic land cards. They each put one of those cards onto the
  battlefield tapped under your control and the rest onto the battlefield tapped under their
  control." Its ruling (2020-11-10): "Each opponent who searches their library may find
  between zero and three basic land cards. If they find only one, they put it onto the
  battlefield tapped under your control." The link's amount is 1 (`mana._given_land`), so on
  Commander (three opponents) it reads 3.3997 where one land per opponent reads 3 × 3.3997 =
  10.1991 (`hand-values.txt`); limited and Brawl (one opponent) are right. Tempting Contract:
  "At the beginning of your upkeep, each opponent may create a Treasure token. For each
  opponent who does, you create a Treasure token." It reads 1.1012 / 1.4633 / 1.8014 today,
  older than this slice, with the same undercount on Commander. The card-draw number has the
  same gap: Struggle for Project Purity's "each opponent draws a card. You draw a card for each
  card drawn this way." reads one card a use on Commander where the text gives three (the
  review of the table step's phase C, part one, below, (d)).
  (b) A land search by the controller of an object the ability names gets no link unless the
  same unit also holds a search of your own library (Demolition Field).
  `mana._search_link` takes only searches of your own library (`reads.unit_land_search`), and
  `mana._others_search_link` skips a search with no wrapper (`None` is among `YOUR_ACTORS`),
  so such a search falls between the two. 21 cards have one that puts a land onto the
  battlefield and no land link, before the slice and after it, so no number of theirs moved
  (`rowreach-head.txt`): Assassin's Trophy, Avengers Disassembled, Boseiju, Who Endures,
  Cleansing Wildfire, Dire-Strain Rampage, Erode, From the Ashes, Geomancer's Gambit, Ghost
  Quarter, Krenko's Buzzcrusher, Magmatic Hellkite, Murasa, Path to Exile, Price of Freedom,
  Sandworm, Settle the Wreckage, Sundering Eruption, Volatile Fault, Wave of Vitriol, White
  Orchid Phantom, Winds of Abandon. Some give you a land by their text: From the Ashes
  ("Destroy all nonbasic lands. For each land destroyed this way, its controller may search
  their library for a basic land card and put it onto the battlefield."), Wave of Vitriol
  ("Each player sacrifices all artifacts, enchantments, and nonbasic lands they control. For
  each land sacrificed this way, its controller may search their library for a basic land
  card and put it onto the battlefield tapped."), Krenko's Buzzcrusher ("for each player,
  destroy up to one nonbasic land that player controls. For each land destroyed this way, its
  controller may search their library for a basic land card, put it onto the battlefield
  tapped, then shuffle"), each player's, yours included; Settle the Wreckage ("Exile all
  attacking creatures target player controls. That player may search their library for that
  many basic land cards, put those cards onto the battlefield tapped, then shuffle."), a
  target player; Ghost Quarter ("Destroy target land. Its controller may search their library
  for a basic land card, put it onto the battlefield, then shuffle.") and Path to Exile
  ("Exile target creature. Its controller may search their library for a basic land card, put
  that card onto the battlefield tapped, then shuffle."), the target's controller, the text
  naming no controller for the target. Links for them would move the numbers of the "each
  player" and target-player cards.
  (c) Two fragilities in `links/mana.py`, right on the bulk today. `_search_link` takes count,
  colours and tapped from your own search (`unit_land_search`) but `whose` and the link's node
  from the unit's first `SearchLibrary`, which can be another player's: on Demolition Field
  the two searches agree (one basic, untapped), so a future card whose two searches differ
  would get wrong facts on its first link. `_given_land` takes the first `ChangeZone` from
  the library with `enters_under: You`, and it works only by the order of a phase misparse:
  both of Rootweaver Druid's puts carry `enters_under: You`, "the rest onto the battlefield
  tapped under their control" included. Nothing corrects that misparse, so it has no ledger
  row and no canary.
- **What the review of the table step's phase C, part one left** (2026-12-04,
  `~/mtg/tuner-work/cause-graph/drafts/review-table-c1.md`; its fix round 1, ADR-0070's
  amendment "the table step, phase C, part one", section "Fix round 1"; values from the fix
  round's dump, `impact/table-c1-fix1/ecdc35d0/pool.json`, `fix4-values.txt`; card text from
  `kit/card.sh`).
  (a) `impact.per_use` returns 1.0 for a link on the card itself (`whose == "self"`) before any
  size check or the condition value, so a static shrink of the card's own body reads as its
  certain death. The five Djinns ("This creature gets -2/-2 as long as black is the most common
  color among all permanents or is tied for most common." — Goham Djinn, a 5/5; Halam 6/5, Ruham
  5/5, Sulam 6/6, Zanam 5/6) can never die to it, yet read 0.594 / 0.736 / 0.826 creatures of
  yours a game (limited / Brawl / Commander); Homarid ("As long as there is exactly one tide
  counter on this creature, it gets -1/-1.", a 2/2) reads 0.837 / 0.876 / 0.901. The condition
  C7 gave the Djinns is read by nothing for this reason. 15 static self-shrink links on the bulk
  (`impact/review-table-c1/self-shrink.txt`), six with a fixed amount below the card's
  toughness. Older than the table step; its own slice: the size check and the condition before
  the certain death.
  (b) Devouring Sugarmaw ("At the beginning of your upkeep, you may sacrifice an artifact,
  enchantment, or token. If you don't, tap this creature."; a nontoken Creature — Horror) holds
  DEATH L17c. Deleted, the row would read a creature of yours sacrificed at every upkeep (your
  side 0.425 to 1.695 on Commander). The text supports at most the upkeep uses times the chance
  another creature of yours is a token, an artifact or an enchantment: the review's estimate
  from the token share alone (0.29 of creatures on Commander, one there 0.41 of the time pooled)
  is about 0.69, more with artifact and enchantment creatures, less where the controller
  sacrifices a Food or Treasure instead. Two gaps hold the row: the link carries no narrowing for
  "an artifact, enchantment, or token" (`narrowed` empty), and the number counts the card itself
  among the creatures a use can take. Yawgmoth Demon ("you may sacrifice an artifact"), the
  row's other card, is the opposite reading: its link names no creature, though an artifact
  creature can be sacrificed.
  (c) Vibrating Sphere ("During your turn, creatures you control get +2/+0. During turns other
  than yours, creatures you control get -0/-2."), DEATH L32c: as no condition (the row) your side
  1.507 / 2.113 / 2.205; as a condition (the row deleted, the count-once ceiling holding it to
  one use) 0.547 / 0.684 / 0.654. No ruling settles a static's whose-turn duration: the ruling on
  activation restrictions ("one on timing is none") rests on the controller choosing when
  (Desert's "Activate only during the end of combat step"), which is not this; "one value for
  every condition" names a state of the game. One card, left as built for the owner.
  (d) Struggle for Project Purity's "• Brotherhood — At the beginning of your upkeep, each
  opponent draws a card. You draw a card for each card drawn this way." counts one card a use
  on Commander (0.593 = 0.6240 uses x 0.95 x 1), where three opponents give three: the
  per-opponent gap the mana number has (above, "What the review of the mana links' read of who
  receives left", (a), where the card is added), in the card-draw number.
- **What G62's slice left** (2026-12-06, ADR-0070's amendment "a free "you may" and what
  waits on it"; proofs `~/mtg/tuner-work/cause-graph/impact/g62-free-choice/`). (a) The card
  itself exiled from a graveyard: CLOSED, ruled G81 and built in the slice (The Balrog of
  Moria 1.454 to 2.077 theirs on Commander). (b) A blink of the card itself by the same ability
  (Obzedat, Teysa, Hikari, Cosima, Estrid's Invocation, Sentinel of the Pearl Trident) is held
  as the card itself given up (`the_card`, priced): no number moves, but it is no give-up for
  good. (c) Phase types "exile two / five / eight cards from your graveyard" as one card
  (Aegis Sculptor, Kroxa and Kunoros, Emeritus of Ideation, Young Necromancer; Winter,
  Cynical Opportunist's "any number"): read as one, as G63 reads the shape; a
  `misparsed_shapes` row would carry the count. (d) Facts read wrong, no number: Clash of
  Elements (the record reads its target's owner's "may" as yours), Priority Boarding (the
  revealed card's exile read as a permanent's), Arteeoh, Dread Scavenger and Assault Suit
  (control given away, unread as a give-up). (e) An option phase could not parse (28 cards:
  Old Man Willow, Territorial Aetherkite, Loamcrafter Faun) waits on `unknown`: read when its
  clause is (phase, or the recovery grammar). (f) No floor for a free option worse than
  declining was built: no card on the bulk has one (every view mover rose).
- **What record fixes, part seven left** (2026-12-10, ADR-0070's amendment "record fixes,
  part seven: a recovered discard, a keyrune's animation, a Goblin given up, and the facts
  logged known wrong"; proofs `~/mtg/tuner-work/cause-graph/impact/record-fixes-7/`). (a) A
  discard under an "unless": closed by its fix rounds 1 and 2 (the coordinator's G110 as
  revised: an escape that is an additional cost paid reads the discard in the rest of the
  one condition value, the gain read once in each arm, `draws._in_each_arm`, on a one-shot
  only; an "unless you [pay]" of the controller's own is paid when it can be since
  2026-12-26, the discard on the rest; a check of the cost's own pick met, Wonderscape Sage). Left: an escape
  of another kind would be held (none on the bulk with a card-draw link); Oblivious
  Bookworm (a state of the turn on a repeating trigger) held at main's reading behind DRAW
  L2d until card draw weighs the owner's G57 (the loot in full, about 0.676 on Commander,
  plus the ceiling on what the escape adds, about 1.330: `impact.upgrade_worths` is the
  removal, mana and token numbers' and weighs an "instead", not an "otherwise"). The TYPED
  discards under an "unless" the controller pays (Tragic Lesson, Read the Runes, Urza's
  Tome, Rush of Inspiration // Crackling Falls) read the discard on what is left when the
  payment is made (2026-12-26); a typed take in an "otherwise"
  arm the gain is not in is read in full too (`draws._takes`). (b) A parked discard of no stated number or beside an alternative
  (Breakthrough, Loamcrafter Faun, Eumidian Wastewaker) unread. (c) The animation's use
  rate times a creature's combat rate is stated, not measured (a land its player animates
  likely attacks more often than any creature); the mana number and `bodies` do not read
  `animation` (no card needs it); Ebony Fly's animation behind a die roll is not read. (d)
  Covenant of Minds's parked "Target opponent may choose to put those cards into your hand"
  stays `aligned` True, known wrong. (e) Bounty of the Luxa (alternating arms), Candles of
  Leng (a name match a singleton deck rarely makes, a basic often) and Rose Room Treasurer
  (a per-turn cap of two read as a condition; its removal arm in every removal row): handed
  back with numbers. (f) Intet, the Dreamer's play now waits on its {2}{U} payment (0.3141
  to 0.2199 cards on Commander), by the carry's rule: confirmed (the coordinator's G111).
  (g) The result walk (`reads.earlier_clause`, fix round 2) goes past a clause that makes
  nothing (a move of what a back reference names, a parked "repeat this process") and the
  record past a parked clause with no wait of its own; a parked clause WITH a wait stops
  the walk, so a parked "repeat" written another way, or a wait-less parked clause that
  makes objects from nothing, would read wrongly: the record diff of fix round 2 found no
  such card (a card both readings get wrong would not show in it).
- **DEATH L16e is a deferred removal move, and its row text says "a rate"** (2026-12-11, the
  verification of record fixes, part seven). (Since v0.148.0 the row keeps Giant Albatross
  alone: phase types what Which of You Burns Brightest?'s payment buys.) Giant Albatross's and Which of
  You Burns Brightest?'s "you may pay ... If you do" already has its ruled reading, the one condition
  value (costs, part two; the coordinator's G111 applied it to Intet, the Dreamer), 0.132 to
  about 0.092 on each side on Commander for Giant Albatross. Build it in a slice with a
  scoring run (the removal number is read by the tuner) and reword the row's `blocked_by`,
  which still opens "a rate for mana paid ..." and ends "not a wrong answer".
- **What record fixes, part six left** (2026-12-08, ADR-0070's amendment "record fixes,
  part six: a misread exile, a ruled cost, and six more one-card gaps"; proofs
  `~/mtg/tuner-work/cause-graph/impact/record-fixes-6/`). (a) DRAW L2d: card draw reads a
  recovered discard of a count the clause states alone since record fixes, part seven, fix
  1 (`recovery.parked_discard`: Soldevi Sage, Krovikan Sorcerer, Casting of Bones) and one
  under an "unless" since its fix round 1 (G110: Oblivious Bookworm out of L2d). Left: a
  discard of no number the clause states ("discard the rest" — Breakthrough;
  "one or more land cards" — Loamcrafter Faun) or beside an alternative ("discard a card or
  sacrifice a permanent" — Eumidian Wastewaker), unread; Academy Loremaster's
  parked tax takes no card and no ruling prices it (0.610 to 1.829 with the row deleted);
  Elfhame Sanctuary's skipped draw step is a card taken no link fact carries. (b) DRAW L2i:
  closed by record fixes, part seven, fix 2 (a noncreature's trigger on its own combat
  carries its own animation, `deaths.animated_by`, read through `impact.use_turns`'
  `animation`: Izzet Keyrune 0.206 to 0.073 cards on Commander, the Restless lands' attack
  triggers with it); the mana number does not read the fact (no mana link has the
  shape), nor `bodies`. (c) The
  "if you do" after mana paid as a trigger or spell resolves (DEATH L64, L16e), measured:
  Winter's Chill needs the payer named; Giant Albatross's mana has no resolution-mana rate
  (the activation use-rate table would read about 0.036 of 0.132 on Commander); Ib
  Halfheart's "sacrifice it. If you do" is closed by record fixes, part seven, fix 3 (the
  record names the trigger's own object as what is given up, `event_object`, priced by
  `terms.paid_mandatory`: no condition, 0.181 on Commander as before), DEATH L16e narrowed
  to Giant Albatross and Which of You Burns Brightest? (since v0.148.0 to Giant Albatross alone); the two
  legal nowhere stay. (d) DRAW L19b's hideaway gate is the condition value: the chance the
  linked event happens once while the card is out is not read; Watcher for Tomorrow's
  linked put is a link of its own beside the hideaway's (one card counted by two links).
  (e) Golden Demise's "instead only creatures your opponents control get -2/-2" is typed
  as a `Pump` on any one target (a misparse no row writes yet; no number moves: its sweep
  is the ability's better link). (f) USES L60b, Soul Diviner: a grammar read of a list of
  card types, so the removal's filter is the whole list. (g) The anaphora walk skips a
  `ChooseFromZone` pick as it skipped a hand reveal's; no link reads one there today. From the review, no number moving: `terms.gated_by_its_trigger` wrote a
  hideaway play's gating event as the game's where the trigger is the controller's own
  action (Widespread Thieving's `own_condition`: closed by record fixes, part seven, fix
  4, the gate the controller's own where the trigger names them as the event's player); the gate
  also takes the hideaway's own look at 0.70 though the look happens as the card enters
  (Smuggler's Buggy 0.832, 1.010 with the look unconditioned; about 0.964 as the chance it
  connects at least once); no test pins the gate's exemption for step triggers or fix 6's
  three lane removals; Watcher for Tomorrow's number is its larger link alone (0.9166), not
  two links counted; Ib Halfheart reads no condition by G54 (0.181 on Commander), the
  record naming the trigger's own Goblin since part seven, fix 3.
- **What record fixes, part five left** (2026-12-08, ADR-0070's amendment "record fixes,
  part five: whose turn, whose gain, and six more one-card gaps"; proofs
  `~/mtg/tuner-work/cause-graph/impact/record-fixes-5/`). (a) DEATH L32c and DRAW L27d:
  closed by G96 (the record settles a static's condition on whose turn it is,
  `reads.names_whose_turn_only`; no number moved). (b) MANA L27b, Orochi Merge-Keeper: G60 reads it by G57 (3.945 mana
  on Commander, main 6.465): needs the record to hold a granted upgrade and the plain ability
  beside it as one outcome. (c) DRAW L2e and L65, Ardent Dustspeaker and Neera, Wild Mage: a
  carried wait on a give-up the board does not measure: RULED, G97 (Ardent Dustspeaker one
  use in full by G72, 0.553 on Commander; released by a measured input of the instant and
  sorcery cards in your graveyard by turn) and G98 as revised on the review (Neera reads the one condition value by the owner's COST
  ruling: built by record fixes, part six, fix 2, 0.589 to 0.412 on Commander; that the spell
  given up is also a card taken is a note for the card-draw number). (k) Closed by record fixes, part seven, fix 4: `reads.acts_on_earlier_result` walks
  past earlier clauses that themselves act on a back reference or that phase parked, so
  Break Out's, Whiskervale Forerunner's, Forgotten Lore's and Shrouded Lore's last
  instruction carries no wait; no number moved. (l) A discard given up as an ability resolves, for a play or a
  cast (Party Thrasher, Ral and the Implicit Maze's chapter II, The Infamous Cruelclaw's
  alternative cost), is priced as a cost (`spends`) but is not counted as a card taken
  (`DrawLink.discards` 0). An activation cost's discard is counted (`draws._cost_discard`),
  and so is a together discard (Akki Ronin, `discards` 1). Card draw only. (m)
  `Decider.aligned` for another player's "may" reads the side the instruction's player
  slot names since record fixes, part seven, fix 4 (`terms._Builder._gains_for`: Bane,
  Lord of Darkness's "target opponent may have you draw a card" False, as Shakedown
  Heavy's). Left: Covenant of Minds's "Target opponent may choose to put those cards into
  your hand", a clause phase parked whose player the record reads as the opponent (True,
  known wrong). No number reads it. (n) Zur's
  Weirding's "Otherwise, that player draws a card" is the draw it replaced, so no card is
  gained; the number reads 0.238 on Commander. (o) Sin Prodder and Protection Racket have no
  card-draw link for "Otherwise, put that card into your hand". (p) Closed by record fixes,
  part six, fix 1: an "it" after a pick out of a revealed hand names the card picked
  (`boosts.PICKED_CARD`), so Biting-Palm Ninja has no leave link (your side 0 on every board). (d) DRAW L2g, Cosmic Cube
  and Kiora: a constraint filtering a pool of exiled cards ("from among them"), which the
  record does not read (no number either way); the five spells of that shape (Hazoret's
  Undying Fury, Villainous Wealth) read it as no condition, main's reading. (e) DEATH L17c,
  Devouring Sugarmaw's "an artifact, enchantment, or token": RULED, G99 (it keeps its link
  and its 0.425; released by a measured supply of your creature tokens). (f) Closed with (p). (g) A "may" of a player who may be the
  controller, on a gain that is that player's own, still reads on another player's share as
  another player's decision (Arcane Denial's "Its controller may draw up to two cards"),
  where fix 2 reads another player's own "may" as theirs; no number reads either. (h)
  Bismuth Mindrender's "paying life equal to the spell's mana value": a payment of an amount
  the record cannot count (unmeasured), no number moving. (i) The per-opponent count of an
  amount each opponent's choice gives (part four's (c)). (j) From the slice's simplify
  review, skipped: `_Builder._align` computes `_acts_for` up to three times an instruction;
  the key-prefix test (`k[:3] == key[:3]` and a path prefix) is written in six places in
  `terms.py`.
- **What record fixes, part four left** (2026-12-07, ADR-0070's amendment "record fixes,
  part four: outcomes the record lacked, deciders it could not name, and granting
  conditions"; proofs `~/mtg/tuner-work/cause-graph/impact/record-fixes-4/`). (a) DRAW L33b:
  Advice from the Fae (one `Dig` for the look both arms share and the "if" arm's two cards)
  and Matter Reshaper ("You may put ... if ... Otherwise", a free decline as well as a
  condition: an outcome kind for it). (b) DEATH L5b, Crooked Scales: "unless you pay {3} and
  repeat this process" (how many repeats the mana buys; your own creature lost read nowhere):
  0.524 held, 0.374 at a half alone, 0.562 with one repeat; held by the coordinator's ruling
  G93.
  (c) MANA L7b: the mana number reading another player's decision at the one condition value
  (the plan's B8; closed by record fixes, part five, fix 8, L7b deleted) and a per-opponent
  count (Tempting Contract's Treasure, Rootweaver Druid's land; Tempt with Bunnies's second
  draw reads one opponent too: still open). (d) "That player controls"
  under "for each opponent" written as yours: closed 2026-12-25 for Disorienting Choice, Mega
  Flare and Shellshock (a line of `oracle/assembly.WRITES_OVER`). Left: Tolarian Contempt
  ("with a rejection counter on it" is read by no arm of ours), and Mega Flare's second
  sentence ("to each of the chosen creatures"), typed as damage to a filter that names
  nothing, so its three rows `per_opponent_target_damage_dropped*` stay. (e) Rose Room Treasurer's "When you do"
  after its parked "Otherwise" starts a new sentence the rest arm does not reach (it keeps the
  recovery mark, as on main). (f) Bounty of the Luxa reads lopsided by the rulings as built
  (the "if" arm counted once under G55, the "otherwise" arm every turn at the rest), where its
  arms alternate. (g) The simplify review's skipped items: `reads._toughness_taken` beside
  `deaths._static_amount` (they differ on a counted toughness); memoizing
  `reads.once_with_its_removal`. (h) Disorienting Choice entered every removal row by the
  label (an opponent's own option to exile their permanent): decided by G94 (the label as
  defined; the floor counts 1.0 a game, `roles.removals_a_game`). (i) Two weighed outcomes
  the rulings read as built, known wrong by the text, which the tuner does not read: Candles
  of Leng's draw is the rest arm, 0.788 to 0.236 cards on Commander, though in a singleton
  deck "the same name as a card in your graveyard" rarely holds; Rose Room Treasurer's "the
  first or second time this ability has resolved this turn" is a per-turn cap nearly always
  met, read as a 0.70 condition under the ceiling, 1.289 to 0.618 mana. (j) From the review,
  no number moving: `reads._parked_otherwise_after` and `_parked_otherwise_of` write the
  clause cap as a literal 40 beside `_CLAUSE_CAP`.
- **What record fixes, part three left** (2026-12-07, ADR-0070's amendment "record fixes,
  part three: one owner per text, and four one-card gaps"). (a) DEATH L32b: ruled by G91 and
  built (a static reduction's check of its creature is its narrowing,
  `deaths._recipient_narrowing`); closed. (b) MANA L7, held on Canoptek Wraith, its reading
  ruled by G92 (the search waits on the payment that chose its land, 4.229 mana on
  Commander): closed by record fixes, part five, fix 5 (the record carries the wait,
  `terms._Builder._carry_result_waits`). (c) The mana chain walk still reads a target only
  some games hold as "other" beside the record's condition (kept so a counter threshold
  beside it is no delay); one owner for it when the walk's verdict is retired. (d) Rakdos,
  the Showstopper's recovered sweep reads every creature, where the text gives no coin to a
  Demon, Devil or Imp (a narrowing the parked clause's link does not carry). (e) From the
  review, no number moving: `terms.carried` drops a marked condition by its fact's name
  whatever its placement, so a condition placed `granting` (34 cards: Disintegrate's "If
  it's a creature") would be dropped on a granted ability's link carrying the same fact
  (latent, no card differs; main's L8b behaved so); `deaths._condition_blockers` is a
  second reader of Mythos of Nethroi's condition (its `unpriced` says "a condition" while
  `conditional` is False; a one-shot counts once either way); `reads.target_some_games_hold`
  matches any `ControlsCount` inside a `TargetOnly` (Oath of Lieges, Oath of Druids: both
  right); a condition per named type needs one link per type (Mythos of Nethroi's one link
  reads no condition for its noncreature reach); the Auras' own-side share is the board's
  mean, not the deck's own colours.
- **What record fixes, part two left** (2026-12-06, ADR-0070's amendment "record fixes, part
  two: eight one-card gaps in the record", with its fix round 1; proofs
  `~/mtg/tuner-work/cause-graph/impact/record-fixes-2/` and `record-fixes-2-fix1/`).
  (a) DEATH L28c, blocked: a static reduction under its own condition the record cannot
  place. Tahngarth's Rage's reading is ruled (G68: "Otherwise, it gets -2/-1" reads no
  condition, 0.516 theirs on Commander, not 0.361 nor 0.155); what blocks deleting the row is
  the record carrying a condition there. (Homarid stood under it too: since 2026-12-24 our own
  parser types its "exactly one tide counter", and it reads its condition by the record.)
  (b) DEATH L17, closed by record fixes, part four, fix 6 (a
  `misparsed_shapes` row); it was blocked by Disorienting Choice's "target artifact or
  enchantment that player controls", which phase writes as `controller: You` (a
  `misparsed_shapes` row; a link fact). (c) MANA L10 is deleted (G69), leaving two KNOWN-WRONG
  `optional` facts: Cavalier of Thorns ("Put a land card from among them onto the battlefield
  and the rest into your graveyard.") and Hit It! ("Put a land card from among them onto the
  battlefield tapped and the rest into your graveyard."; its ruling: "If there is at least one
  land card among the top five cards of your library, you must put one onto the
  battlefield.") have no "may", but phase types the put as it types "You may put a land card
  from among them" (a `Dig` with `up_to`), so their mana link reads `optional` True. No number
  moves (`mana_impact.chooses` floors a use at what declining it leaves, nothing for a land put
  onto the battlefield). The fix: a `misparsed_shapes` row that tells the two forms apart;
  `test_fix_round_1_known_wrong_optional_on_two_cards_mana_l10_held` fails then. DRAW L10 is
  deleted too (C13, part one, S2), leaving a third: Inscribed Tablet ("Put a land card from
  among them into your hand ... If you didn't put a card into your hand this way, draw a
  card.") reads its card-draw `optional` True with no "may" in its text; no number moves (an
  activated one-shot); `test_known_wrong_inscribed_tablets_put_reads_optional` fails with the
  same row. MANA L45 is deleted too (C13, part one, S3), leaving a fourth: Done for the Day
  ("At the beginning of your end step, if you control an Employee, a Performer, or a Robot,
  you may get {TK} or create a Treasure token.") reads its Treasure's mana `optional` False:
  the record holds the "may" on the ticket, not on the Treasure; no number moves
  (`mana_impact.chooses` never binds on a use that adds mana);
  `test_known_wrong_done_for_the_days_treasure_reads_no_option` fails once the record writes
  the "may" on both arms. G73 (an Equipment's own trigger at the condition value) reaches the
  triggers with no "may" too: BUILT by small fixes, part one (L2h went; the word is the shared
  whitelist's in the three numbers, 33 cards down).
  (c2) LEFT BY C13 PART ONE'S REVIEW (`drafts/review-c13-part1.md`). (i) S1a (Yennett, Cryptic
  Sovereign): carried as a known-wrong fact (G77): phase drops 'if its mana value is odd' and
  its cast constraint has no parity form; no number moves (each attack gives one card either
  way), until phase types the parity (`test_known_wrong_yennetts_cast_has_no_parity_constraint`
  fails then). (ii) CREW UNPRICED IN CARD DRAW: `draws._tree_links` does not hold "it needs
  crew", so a Vehicle's trigger reads as a creature's at its combat rate with no crew paid
  (G78): Smuggler's Copter ("Whenever this Vehicle attacks or blocks, you may draw a card. If
  you do, discard a card. Crew 1"), Great Gilded Boat ("Whenever you attack, recruit. ...
  Crew 2"), Boosted Sloop ("Whenever you attack, draw a card, then discard a card. Crew 1");
  COST lists untapped creatures to tap as a measured supply. (iii) L2b's family misses a play
  from the card's own exile pile: Kylox's Voltstrider ("Whenever this Vehicle attacks, you may
  cast an instant or sorcery spell from among cards exiled with it."), Goliath Daydreamer
  ("you may cast a spell from among cards you own in exile with dream counters on them"),
  Jeleva, Nephalia's Scourge ("you may cast an instant or sorcery spell from among cards
  exiled with Jeleva"), Boiling Rock Rioter ("you may cast an Ally spell from among cards you
  own exiled with this creature"); "an amount counted off the board" holds them today, so no
  number moves; widen W2 before that word goes (G72). (iv) Isperia, Supreme Judge's "Whenever
  a creature attacks you or a planeswalker you control, you may draw a card" is rated as its
  own attack (`board.attack_rate`); the text needs the rate of opponents' creatures attacking
  you: an undercount. (v) Sylvan Library's number reads only the put-back arm ("pay 4 life or
  put the card on top of your library": 2 drawn, 2 filtered) and never the life arm. (vi)
  Shadrix Silverquill's "Each mode must target a different player" gives another player a
  mode (a card, an Inkling or counters) the number does not price; it reads only the draw
  mode on you. (d) The "any"
  side of a decider who may be the controller and is not each player's reads another player's
  share whole (`impact._read_by_share` reads a one-take link whose target's controller decides
  as another player's share): Livio, Oathsworn Sentinel's "any" 0.508 sits below its your side
  0.726 on Commander, a page watching any creature reading less than one watching only yours
  (the review's finding 3). (e) Star Athlete's your-side value rests on the number's own uses
  and cap, not a hand count of the board's turns (the review reproduced it with its own loop).
  (f) THE BUILD G67 ASKS FOR: CLOSED (ADR-0070, "five rulings built": `impact.own_stay`,
  Pillar Tombs of Aku your side 0.2675 on Commander; DEATH L17b went).
- **Left by the review of "a free 'you may' and what waits on it"** (2026-12-07,
  `drafts/review-g62-free-choice.md`). (a) DEATH L16e keeps Giant Albatross's (and, until
  v0.148.0, Which of You Burns Brightest?'s) mana paid on a trigger at no condition, where the ruling on costs gives
  the condition value (Commander 0.132 to about 0.092 on each side; no row): to move with
  the slice that measures a rate for mana paid on a trigger or spell. (b) Tetravus ("you
  may exile any number of tokens created with this creature") is filed a free option though
  it gives up tokens; a fact only, no number reads it. (c) World Queller's opponents' side
  reads phase's `IsChosenCreatureType` for "choose a card type", so 0.137 understates its
  text. (d) DRAW L2j (a free option that needs an object of the controller's no input
  measures) reads card draw alone, takes a creature card in hand as measured and misses a
  token written as a property; no card repeats wrongly today. (e) Kozilek's Return's and
  Ugin's Binding's graveyard sweeps (once readings 3.794 and 4.215 on Commander) are left
  out of their cards' totals: a spell's graveyard ability is not added to its cast.
- **Left by the review of small fixes, part one** (2026-12-06, `drafts/review-small-fixes-1.md`;
  ADR-0070's amendment "small fixes, part one"). (a) An Equipment that brings its own
  carrier (living weapon, "For Mirrodin!"): Bitterthorn, Nissa's Animus ("Living weapon ...
  Whenever equipped creature attacks, you may search your library for a basic land card, put
  it onto the battlefield tapped, then shuffle.") reads the condition value under the
  count-once ceiling as every Equipment's own trigger does (5.472 to 3.830 mana on
  Commander), though its Germ gives it a wearer as it arrives; kept as the ruling is worded
  (the coordinator's G80), to revisit when an Equipment's carrier is measured. (b) An
  Equipment whose trigger needs a carrier but watches something else is outside that
  slice's population and reads no carrier: Helm of the Host ("At the beginning of combat on
  your turn, create a token that's a copy of equipped creature ..."), Unscythe, Killer of
  Kings ("Whenever a creature dealt damage by equipped creature this turn dies, you may
  exile that card. If you do, create a 2/2 black Zombie creature token."), Thirsting Axe
  ("At the beginning of your end step, if equipped creature didn't deal combat damage to a
  creature this turn, sacrifice it."): to measure with the rest of the Equipment reads.
  (c) Lanes other than `recast_etb` do not read a cast condition on an enters trigger
  (`self_etb_payload` on 85 cards whose enters trigger's own condition is `WasCast` or `CastVariantPaid`, Pharika's Spawn now among them).
- **The card-draw standing check was silently broken from either/or outcomes S4 to S7 on** (one
  merged slice and two in flight; found 2026-12-06 by
  the verification of record fixes, part two's fix round). `draw_check.py` (in
  `standing_checks.sh`, reported, no threshold, not in the status line) called
  `draw_impact._by_unit(scored)`, a private function that has taken the board as a second
  argument since the either/or slices (a vote's reading is the board's), and stopped on
  `TypeError: _by_unit() missing 1 required positional argument: 'board'` while the status
  line still said PASS. The coordinator repaired the call (the script's old form kept beside
  it as `draw_check.pre-board-arg.py`) and re-ran it on this slice's head, which holds S4 to
  S7: every figure equals the last working run's (rank agreement 0.470 over 756 rows, the
  median of predicted over measured 0.911, 198 rows off by more than a factor of two), so
  nothing went unseen (`~/mtg/tuner-work/cause-graph/impact/draw-check-rf2-4c534c72.txt`). To do: the check reads the number through a PUBLIC entry, not a private
  helper, and a part of `standing_checks.sh` that raises makes the status line say so
  (it is the working convention's own rule: a check goes through the path real cards take).
- **What record fixes, part one left** (2026-12-05, ADR-0070's amendment "record fixes, part
  one: a delayed trigger's wait, a gift's delivery, hideaway's key"; proofs
  `~/mtg/tuner-work/cause-graph/impact/record-fixes-1/`). (a) DRAW L64 and DEATH L64, blocked:
  a delayed trigger's body now waits on the creating clause's "if you do" in the record
  (`terms.After.delayed`), but where that wait is on the controller's own free option, a
  mandatory instruction or one the record cannot read, the rows keep the reading before,
  each to be ruled: an "if you do" after the controller's own free option (RULED, G62, and
  BUILT: ADR-0070, "a free "you may" and what waits on it": the record reads it as no
  condition and DEATH L64 holds only Winter's Chill and Boulder Jockey; before: a question for
  the owner: the record reads the controller's own condition, here and outside a delayed
  body; the glossary's "Free choice" reads declining an option at the outcome best for the
  thing counted: Hazoret's Favor 0.629 to 0.440 and
  Junkyo Bell 0.604 to 0.423 of your creatures on Commander; facts only on Erica Ortegas,
  Gyrus, Séance, Attack-in-the-Box, Boulder Jockey), and Winter's Chill's "may pay {1} or {2}", a wait on nothing the record places:
  the record cannot name "that player", and the rulings settle both sides once it can
  (another player's choice on their creature, 0.770 to 0.539 on Commander; the controller's
  own option on their own, CR 118.12a, the 0.841 the row keeps), so neither keeping nor
  deleting the row is right on both. (b) DRAW L19b, blocked: Smuggler's Buggy's and Watcher
  for Tomorrow's linked play reads its trigger's event as a condition since record fixes,
  part six, fix 3 (`terms.gated_by_its_trigger`, G48; no number moved; the event's rate
  reading it, a chance the event happens once while the card is out, is not built, and
  Watcher for Tomorrow's linked put is also a link of its own: one card counted by two
  links, "What record fixes, part six left" (d)); Evercoat Ursine's and
  The Dragon-Kami Reborn's plays are not linked by the record (no `ExiledBySource` play: the
  Egg's own cast is a link of its own). (c) A hideaway link reads its play's condition and
  option, not its cost ({G}, {T} on Mosswort Bridge, which reads 0.888 cards on Commander,
  0.870 on Brawl and 0.794 on limited with the cost unread; with it read, not measured): the link's use facts are the
  hideaway trigger's; reading the play's cost means the use facts of another unit. (d) Only a wait
  reaches a delayed trigger's body: a condition of the creating clause does not (not
  measured). (e) Phase types Octomancer's "Gift an Octopus" as a gift of a card (its delivery
  is a card-draw link); Tarnation (a Plane, legal nowhere) now reads its "they may draw" as
  no option of the controller's on another player's share, DRAW L25d's gap.
- **The table step's phase C, part four** (2026-12-05, ADR-0070's amendment "the table step,
  phase C, part four"; proofs `~/mtg/tuner-work/cause-graph/impact/table-c4/`). C3 deleted DRAW
  L25 for a gain on the controller's share, with L20b, DRAW L43 for an "if a player does /
  doesn't", MANA L44 and DEATH L43 (one number: Shakedown Heavy 0.595 to 0.416 cards on
  Commander). Left, each blocked: DRAW L25d, another player's "may" on a gain that is that
  player's own (fifteen cards, Harbor Guardian's "defending player may draw a card"), until the
  record reads a decider who is another player and the instruction's own player as that
  player's own option on their share (as `terms.resolved` reads one who may be the
  controller); no number reads a gain counted on another player's share. DRAW L43b, an
  "otherwise" arm after another player's option (Zur's Weirding), until the card-draw number
  reads that option once there: `draw_impact._weighed` exempts only an "if you don't" from a
  second reading, so deleting the row would read it twice (0.2377 to 0.1664 cards on
  Commander). Divert Disaster's record read its "If they do" as waiting on the counter (a
  mandatory instruction) where the text asks about the payment (fixed by costs part one,
  item 3: an "unless" makes it the payer's option, `terms._Builder._mandatory_referent`). C5 gave the record's view the reading of a "when you do" after a mandatory instruction
  (no condition; `terms.reflexive_on_mandatory`) and deleted MANA L4 and DEATH L4 (five numbers
  up by 1 / 0.70: Calibrated Blast's removal, Rewrite History, U.S.S. Farragut, Bold Explorer,
  The Last Ronin, Glissa's Retriever). Left: the record reads Yotia Declares War's "II — Tap any
  number of untapped artifacts you control. When you do" as a mandatory instruction, where "any
  number" lets its controller tap none; main's L4 read it the same way, so nothing moved.
  C13 (an optional trigger is no count-once reason) is built in part one (ADR-0070's amendment
  "an optional trigger is no count-once reason": S0 gave a word row the link's record, S1
  narrowed DRAW L2 to nine families, 26 card-draw numbers up). Still held, each by its row's
  `blocked_by`: an option's give-up read on the later sentences it gates (Party Thrasher's
  discard, Ardent Dustspeaker's graveyard card, Redcap Gutter-Dweller's creature, Neera, Wild
  Mage's spell, each before "You may play / cast": L2e); a skipped draw step read as a card
  taken (Elfhame Sanctuary, L2c) and a discard under an "unless" read (Oblivious Bookworm,
  L2d; closed by record fixes, part seven, fix round 1); a draw that happens only with the card's own sacrifice counted once (Lim-Dûl's
  Paladin, L2f; closed by record fixes, part four, fix 7: card draw reads the shared
  `reads.once_with_its_removal`); a cast's constraint or alternative cost read (Ryan Sinclair, The Infamous
  Cruelclaw, L2g); a noncreature's own combat after an animation (Izzet Keyrune, L2i); a
  player target's comparison read as a condition (Oath of Ghouls, L2a, as MANA L7f's Oath of
  Lieges).
- **The table step's phase C, part three** (2026-12-04, ADR-0070's amendment "the table step,
  phase C, part three"; proofs `~/mtg/tuner-work/cause-graph/impact/table-c3/`). P1 moved the
  five held cards a ruling reaches (Freewind Equenaut, Doom Weaver, Tandem Lookout, Ascendant
  Spirit, Zurzoth, Chaos Rider, each by 0.70; Zurzoth out of Commander's removal row) by
  narrowing DRAW L27b and L27d and deleting DEATH L27b and L27d; left: L27b's kept shape (a
  filter with a property) also holds Taigam, Ojutai Master's intervening "if Taigam attacked
  this turn", a condition by the ruling on a trigger's state condition, which carries no link
  today. P3 fixed the recovered damage clause naming each player and counting creatures
  (Olórin's Searing Light, Mjölnir, Storm Hammer, Searing Rays: out of every wipe row, the
  last two out of every removal row too) and deleted DEATH L16g. Left: Combo Attack's sweep reading (closed by "before the board-wipe lanes become
  labels": a targeted link, reach one); Olórin's Searing Light's exile ("Each opponent exiles a creature (...)")
  reads 0.556 / 0.540 / 0.639 yours, the exile read as either side's. P2 gave an activation
  restriction one owner (the record holds a state as a condition, never a timing or a priced
  attack; the count-once whitelist adds no second word) and deleted DEATH L3, MANA L42 and L21
  (27 removal numbers, 3 mana down by 0.70; five card-draw numbers up by 1 / 0.70, a priced
  attack no longer read as a condition too; eight cards out of Commander's removal row). Left:
  DEATH L3b, an "or" of the zones the ability works from held open by the record (Skyblade's
  Boon, no number either way), until the record settles such an "or" as it settles one zone or
  the owner rules. (Closed by record fixes, part two, fix 7: `reads.is_zone_fact` settles it.)
  Its fix round 1 (proofs `~/mtg/tuner-work/cause-graph/impact/table-c3-fix1/`) read a
  restriction the card's own choice as it enters meets (Skarrgan Hellkite) and one the
  ability's own cost always meets (Tourach's Gate) as met, both back at main's figures, and
  left: (a) *Greater Gargadon's ability counted on the battlefield* ("Suspend 10—{R} /
  Sacrifice an artifact, creature, or land: Remove a time counter from this card. Activate
  only if this card is suspended."; CR 702.62b: "A card is "suspended" if it's in the exile
  zone, has suspend, and has a time counter on it."). The ability works only while the card
  is suspended, in exile, where the restriction is always met; the number counts it as one
  used from the battlefield (an older misread of the zone: the record settles the exile zone
  and holds the rest of "suspended" open), and the condition value now multiplies that use:
  yours 0.4475 / 0.6588 / 0.7276 to 0.3132 / 0.4611 / 0.5093 (limited / Brawl / Commander).
  To read: the ability's zone (exile, while suspended) and its uses there, the rest of
  "suspended" met by that zone. (b) *Chainflinger and the ruling on an upgrade* ("{1}{R}, {T}:
  This creature deals 1 damage to any target." beside "Threshold — {2}{R}, {T}: This creature
  deals 2 damage to any target. Activate only if there are seven or more cards in your
  graveyard."). The two {T} abilities are alternatives and the code reads the better of the
  plain one and the condition value times the threshold one: theirs 0.1427 / 0.2272 / 0.3911
  (main 0.2038 / 0.2990 / 0.4532), out of limited's removal row (line 0.16) and Commander's
  (0.43). The owner's ruling on a better version "instead" ("the plain part in full, the
  ceiling on what the upgrade adds") gives about 0.1399 + 0.70 x (0.2038 - 0.1399) = 0.185 on
  limited and 0.3911 + 0.70 x (0.4532 - 0.3911) = 0.435 on Commander, in both rows. Waits on
  the removal number weighing exclusive outcomes and an upgrade beside its plain form, as
  Precipitous Drop (DEATH L32d) and Orochi Merge-Keeper (MANA L27b) do; Infected Vermin by
  the same formula would read about 2.52, where the owner's ruling quotes 2.176. (c) *Combo
  Attack* (above): 4.216 theirs on Commander, in every removal and wipe row, its two dealers
  read as reach "all". (d) *Olórin's Searing Light's exile, each opponent's* ("Each opponent
  exiles a creature with the greatest power among creatures that player controls."), the
  fix round's fix 3, stopped by its stop rule. Two reads: whose, and how many. WHOSE IS
  BUILT (the slice "a move a player must make of their own permanent is an edict, whatever
  the verb", item 2: Olórin's yours to 0, theirs unchanged). Whose is the
  shared read's (`reads.chosen_by_a_scoped_player`), extended to a filter phase leaves with
  no controller under `player_scope: Opponent`, chosen on resolution, whose power bound is
  over the scoped player's creatures (`PtComparison` of a `PropertyAggregate` whose source
  filter's controller is `ScopedPlayer`), and to the scoped player named through a heading
  target opponent (B1-3's entry (g) above: Strategic Betrayal, "Target opponent exiles a
  creature they control and their graveyard.", Blot Out, End of the Hunt, Debt to the Kami,
  Doomfall, Azula, Cunning Usurper: phase's `actor` `ParentTarget` over the `TargetOnly` of an
  opponent, no wrapper scope; Early Winter's creature mode is "Exile target creature", either
  side rightly). Alone it takes every such card's yours to nothing and moves no theirs
  (Olórin's link read as theirs gives the same 0.6692 / 0.6824 / 0.7697; yours 0.5561 /
  0.5398 / 0.6388 to 0; Strategic Betrayal yours 0.7891 / 0.8034 / 0.8650 to 0; the other
  five's yours on Commander, by the round's verification: Blot Out 0.6554, End of the Hunt
  0.6569, Debt to the Kami 0.8631, Doomfall 0.8631, Azula, Cunning Usurper 0.7610), no row.
  HOW MANY IS BUILT too (the same slice, item 3: `DeathLink.each_player` and `amount` one on
  a move each player of an opponent or every-player scope picks, `impact._edict` reading it:
  theirs 0.7478 / 0.7626 / 1.8319, in Commander's wipe row and no two-player one, as the
  probe below said). How many needed more than the read: Liliana's Triumph's "Each opponent sacrifices a creature
  of their choice" takes one of each opponent's by the sacrifice path alone
  (`DeathLink.each_player`, set only for a sacrifice; `impact._edict`, `_edict_takes`,
  `_each_side`; `labels.sweeps`), 1.884 on Commander and in its wipe row (line 2); the link
  fact the number reads as one target of each opponent's (`per_opponent`) gives Olórin 0.4854
  / 0.4877 / 1.2055, below the slice on limited and Brawl, and no wipe row (`sweeps` reads no
  `per_opponent`). Counting each opponent's own pick as the sacrifice form is counted means
  the edict path reading a move each player makes, in functions another branch edits. The
  row consequence: Olórin's Searing Light stays out of every wipe row and in the removal row
  on every board. Read as the sacrifice form is (a probe of the fix round, its link read with
  the sacrifice's route and `each_player`, `table-c3-fix1/`, provisional) it gives 0.7478 /
  0.7626 / 1.8319 theirs and 2.178 creatures a use on Commander, past the wipe line (2): in
  Commander's wipe row with Liliana's Triumph, and in no two-player wipe row (one creature of
  one opponent is removal there, the owner's decision of 2026-11-30).
- **The table step's phase C, part two** (2026-12-04, ADR-0070's amendment "the table step,
  phase C, part two"; proofs `~/mtg/tuner-work/cause-graph/impact/table-c2/`). C-G53 deleted
  DRAW L31 and MANA L31 (a level, a station tier or "Solved" is a condition for now: eight
  numbers down by 0.70, Enclave Cryptologist 0.625 to 0.437 cards and Joraga Treespeaker
  2.484 to 2.046 mana on Commander). Left: pricing a level, a
  tier or a Case's solving as a delay is the ruling's "left for later".
  C11 deleted DRAW L33 and DEATH L16 for their ruled shapes (a limit the typed ability lacks:
  Holistic Wisdom 0.826 to 0.578 cards; a parked clause's typed condition or another player's
  decision: Arcum's Whistle theirs 0.795 to 0.557, Giant Albatross 0.188 to 0.132, out of the
  limited and Brawl removal rows) and kept three shapes, each blocked: DRAW L33b, the mark on
  the arm after a parked "Otherwise" (Advice from the Fae, Candles of Leng, Gandalf, Westward
  Voyager, Matter Reshaper), until the record carries a parked "Otherwise" as an exclusive
  outcome (record fixes, part four, fix 1 does; L33b keeps Advice from the Fae and Matter
  Reshaper); DEATH L16e, an "if you do" of the controller's own on a parked clause (Ib
  Halfheart's mandatory sacrifice, Lurking Spinecrawler's free option (left the row with G62's
  slice), a mana payment), until
  the record prices such a cost by its supply (the rulings on costs and on a mandatory "Do X.
  If you do") and the free option's "if you do" is ruled (costs part one measured it again,
  item 5: still needed, the optional measured costs and a ruling on sacrificing the very
  creature the trigger names, Ib Halfheart 0.1810 to 0.1267 theirs on Commander); DEATH L16g, Olórin's Searing Light's
  "deals damage to each opponent equal to the power of the creature they exiled", which
  `deaths._recovered_link` read as damage to every creature (closed by phase C part three's
  P3, below). The part's review also left: Riftstone Portal's granted mana link ("As long as this
  card is in your graveyard, lands you control have ...") is not marked as working only from
  the graveyard (no number reads it); `legacy.G53_CARD_STATES` reads any `HasCounters` grant
  as a level (one card today, Joraga Treespeaker). Also older than the slice: My Forces Are
  Innumerable's "they may sacrifice two creatures of their choice" (the opponents') is read as a
  sacrifice of yours.
  C12 deleted DRAW L27, MANA L27 with L56 and DEATH L27 for a granting condition on a state of
  the game (threshold, lieutenant, a level or a station tier: 20 numbers down by 0.70, Mul Daya
  Channelers 5.966 to 0.973 mana counted once; Maestros Diabolist, Possessed Barbarian and
  Raphael, Fiendish Savior out of Commander's removal row) and kept three shapes, each
  blocked, for a ruling: L27b, a condition on the granting card's own state (Kellan, Planar
  Trailblazer's "If Kellan is a Scout", met by its printed type, closed by record fixes,
  part five, fix 4; Orochi Merge-Keeper's "modified", 6.465 to 3.233 mana if read as a
  condition; the rest moved by part three's P1);
  L27c, a condition on the target or the event (backup's "If that's
  another creature", the controller's own pick; "When [it] dies, if it was a creature", met
  on the death the number counts: Harold and Bob, Old-Growth Troll, Princess Yue; closed by
  record fixes, part four, fix 8); L27d, whose
  turn it is (Bello, Bard of the Brambles's "During your turn": measured and held by record
  fixes, part five, fix 1; deleted by G96).
  The L48 rows of card draw and removal are deleted alone since (39 to 35 and 51 to 49 cards).
  Left by the part's simplify pass: `ManaRead.granting` (and `mana._grant_links`' `condition`,
  `_Built.granting`) is read by no row since MANA L56 went, dead plumbing in `links/mana.py`;
  `legacy._after_parked_otherwise` re-derives which of the recovery stage's two sources wrote
  "a condition" (`recovery._mark_untyped_shapes`' parked "Otherwise"), where a marker on the
  concept node would carry it (a tree-store code-key change).
- **The table step's plan, and what the verification of slice 4's fix round left** (2026-12-04).
  The plan is `~/mtg/tuner-work/cause-graph/drafts/plan-table-step.md` (90 rows: 21 ruled, 4
  ruled to stay, 26 that go with no number moving, 34 blocked, 5 that needed a ruling, now
  answered: ADR-0070's amendment "four more rulings for the table step"); its slices: A1 to
  A5 move no number, B1 to B9 are the record, key and number fixes that unblock rows, C1 to
  C13 the ruled deletions from the smallest effect, then the token links reading the record
  with the count-once ceiling. B9 (the removal and mana numbers weighing exclusive outcomes;
  design `~/mtg/tuner-work/cause-graph/drafts/design-b9-outcomes.md`, its slices S0 to S8):
  S0 and S1 are built on branch `overhaul/outcomes-s0-s1` (ADR-0070, "either/or outcomes: the
  shared fact and the shared weighing"; proofs `impact/outcomes-s0-s1/`), no number moving:
  `links/outcomes.py` (`Branch`, `arm_chance`, `combine`), `legacy.branches` the one
  conversion from the record (not `outcomes.branches`: the import-graph test), `DeathLink`
  and `ManaLink` carrying `branch`, read by nothing, card draw weighing through `combine`.
  S2 and S3 are built on branch `overhaul/outcomes-s2-s3` (ADR-0070, "either/or outcomes:
  each arm its own link, and a random mode"; proofs `impact/outcomes-s2-s3/`): each arm its
  own link (14 movers, every one toward its ruled value, measured first; Archdruid's Charm
  kept at main's reading, its land the searcher's free choice), four phase misparses and one shared read fixed (Chocobo Kick,
  Goblin Kaboomist and Bangchuckers, Mogg Assassin, Burn the Impure and Compleat Devotion,
  The Wilds and four more), and the removal number weighing a mode chosen at random
  (Rankle, Master of Pranksters; `DeathLink.random_modes` retired). S4 to S7 are built on
  branch `overhaul/outcomes-s4-s7` (ADR-0070, "either/or outcomes: dice, "otherwise", votes and
  coin flips, weighed"; proofs `impact/outcomes-s4-s7/`): the removal and mana numbers weigh a
  die's rows, an "otherwise" (DRAW L5 deleted), a vote (card draw too, its forced choice on one
  opponent) and a coin flip (MANA L5 deleted, DEATH L5 narrowed to a clash's "if you win");
  the wipe row is judged per use. Next: S8, "instead" and "if you don't"; the mana number reads
  no `random` branch until Typhoid Mary's record holds its "you choose one instead" ((e7)). Phase A is under way on branch `overhaul/table-a` (ADR-0070,
  "the table step, phase A"; proofs `~/mtg/tuner-work/cause-graph/impact/table-a/`): A1
  deleted DRAW L9b, L53, L41, L54 and DEATH L8d, L36 (9 cards' link facts, no number);
  A2 deleted DRAW L10b, L10d and MANA L55, L57, L58, L58b (95 cards' `optional` on main
  074c60d5, 96 on 0e718855, where Demolition Field's second search sits under L57); MANA L59
  went and came back (`mana_impact.chooses` reads Fire Lord Ozai's `optional`, which the worth
  amendment's test pins as the controller's choice; the record reads a creature cost, no option:
  the owner's to settle with C10; settled by costs part one, item 2: L59 and L29 deleted, the
  mana links' `optional` read off `terms.may_decline`, which keeps Ozai's floor).
  A3 deleted DRAW L34, MANA L7e and DEATH L26, L61, L62 (25 cards' conditions).
  A4 made `terms.decided` read no pile's splitter and deleted DEATH L37 (no fact moved).
  A5 split DRAW L25 (L25, L25c), DEATH L25 (L25, L25c), L43 (L43, L43c) and L4 (L4, L4x),
  nothing moving; DEATH L17b is now deleted with L25 and L25c. The plan's C3 deletes DRAW
  L25, DEATH L25 (gone with B1-0 d, below) and L43, C5 DEATH L4, C10 DEATH L4x; L25c and
  L43c wait on B1. DRAW L25 is blocked by nothing since B2 (Harbor Guardian's and Sibilant Spirit's "Whenever this creature
  attacks, defending player may draw a card." read as the defending player's draw, `whose`
  "theirs"): deleted alone it moves one number, Shakedown Heavy's `cards_gained` ("Whenever
  this creature attacks, defending player may have you draw a card."), 0.492 / 0.625 / 0.595
  to 0.344 / 0.438 / 0.416 on the limited, Brawl and Commander boards
  (`impact/table-a-fix1/out/l25-ff0ceabd.txt`), C3's mover. Since the fix round's split
  by who can be the controller (`target_controller` in `legacy.MAY_BE_YOU`), DEATH L25 held
  Chain of Vapor alone ("Then that permanent's controller may sacrifice a land of their
  choice."), by a record error the table step's B1-0 d fixed (that permanent's controller,
  `target_controller`, as Chain of Silence's), and DEATH L25, then turning no fact on any
  card, was deleted with it (L17b is deleted with L25c alone since). The five "target
  opponent may draw" cards DRAW L25c held by the opposite error (Kuroki, Thief of Talents; Phelddagrif; Questing Phelddagrif; Soldevi Heretic; Tataru
  Taru) are DRAW L25's since B1-0 b names the target opponent.
  Phase C, part one is under way on branch `overhaul/table-c1` (ADR-0070, "the table step,
  phase C, part one"; proofs `~/mtg/tuner-work/cause-graph/impact/table-c1/`): C1 deleted
  MANA L7g (Recross the Paths's land no longer under the clash's "if you win": `mana_made`
  3.295 to 4.707 on Commander). C2 deleted nothing: DEATH L17c, the controller's own punisher
  option read as another player's, stays, blocked: deleted, Devouring Sugarmaw ("At the
  beginning of your upkeep, you may sacrifice an artifact, enchantment, or token. If you don't,
  tap this creature.") would read a creature of yours sacrificed at every upkeep (your side
  0.425 to 1.695 on Commander), because the link has no narrowing for "an artifact, enchantment,
  or token" and `impact.per_use` counts the card itself (a nontoken Horror) among the creatures
  the use can take. To fix before the row goes: the link reads the kinds of permanent a
  sacrifice names as a narrowing (or a share of the board's), and the card's own `out` counts
  only where the card is one of them. C4 deleted MANA L7d (Vaan, Street Thief's Treasure and
  Kellan, the Kid's land after the controller's own declined cast: 0.631 to 0.901 and 0.536 to
  0.766 on Commander). C7 deleted MANA L39 (Guild Artisan 1.755 to 1.228 mana) and DEATH L32's
  state-of-the-game shape (Patriarch's Desire's threshold, five Djinns' most common colour: no
  number moves), and left three shapes split out: DEATH L32d (fix round 1), an "instead"
  upgrade's state condition (Precipitous Drop: "Enchanted creature gets -2/-2. It gets -5/-5
  instead as long as you've completed a dungeon."), blocked until the removal number weighs an
  "instead" (the plan's B9, the owner's ruling G57): deleted, the number takes the -2/-2 alone,
  theirs 0.784 to 0.649 on Commander, below the weighed 0.743; DEATH L32b, a condition on what the enchanted creature is (Gift of
  Fangs's "as long as it's a Vampire. Otherwise, it gets -2/-2"; five cards), blocked on the
  plan's B7 (one owner: `narrowed` or the condition; measured both ways in
  `impact/table-c1/probe-c7-measure.txt`; closed by record fixes, part three, under the
  coordinator's ruling G91: the check is the link's narrowing), and DEATH L32c, Vibrating Sphere's "During turns
  other than yours, creatures you control get -0/-2", a condition on whose turn it is, for the
  owner: read as a condition it falls 2.205 to 0.654 on Commander (your side), which its text
  does not support. C8 deleted DRAW L12, MANA L12 and DEATH L12 (a mode chosen as the card
  enters, a free choice: nine cards up, Outpost Siege into Commander's removal row), keeping
  DEATH L12c, blocked: Feed the Machine's and May Civilization Collapse's "target opponent
  chooses self or others" is another player's choice the record files as the controller's mode.
  C8 left the count-once whitelist's word "a condition" (`deaths._condition_blockers`) reading a
  trigger's `ChosenLabelIs`, the ruling applied by half; the fix round's fix 2 lifted it, and
  five cards now repeat (Outpost Siege theirs 0.491 to 1.521 and 0.296 to 1.222 cards, Palace
  Siege 0.585 to 2.268 cards, Phenomenon Investigators yours 0.883 to 2.578, on Commander).
  Frontier Siege's mana ("the step None") and fight ("a watched object the rate does not
  read"), Frostcliff Siege's and Hollowmurk Siege's draws (their events have no measured rate)
  and Struggle for Project Purity's ("an amount counted off the board") stay counted once by
  words of their own. Left: a free choice read at its best in each number over-counts the pair
  on Frontier Siege, Outpost Siege, Mirrodin Besieged and Phenomenon Investigators (larger on
  Outpost Siege since fix 2: both of its modes now repeat); and Phenomenon Investigators's
  Doubt counts a creature of yours returned at every end step, the card itself always one
  ("a nonland permanent you own", no "other"), so on the turns it is your only creature (0.738
  of its 2.578 uses on Commander) the use returns it and repeats only if it is cast again,
  which the number does not price (without a recast the text supports 1.59 to 1.84, the
  verifier's range); its "If you do, draw a card" stays counted once (0.587 cards on Commander)
  while the return repeats, the draw waiting on an optional cost that is no plain creature of
  yours (a condition by the ruling of 2026-12-02 on a cost paid as a trigger resolves) though
  the card itself is always there to return (no condition by the ruling on a mandatory "Do X.
  If you do, Y"; about 2.449 at the return's rate): the owner's to say when the card-draw row
  is built. Palace Siege's Khans ("At the beginning of your upkeep, return target creature card
  from your graveyard to your hand.") counts a card at every upkeep and reads no graveyard
  supply, where a trigger with no legal target is removed from the stack (CR 603.3d): 1.09 /
  1.81 / 2.27 cards on limited, Brawl and Commander against a stated estimate of 0.70 / 0.86 /
  1.73 that counts only your own nontoken creatures dying
  (`~/mtg/tuner-work/cause-graph/impact/review-table-c1-fix1/palace_supply.py`); a supply read
  for a repeating return from the graveyard, in the card-draw number. DEATH L32d tells an
  "instead" from an "additional" static reduction by size alone (phase types both the same
  way); none on today's bulk is caught wrongly. C9 deleted DEATH L15 (the legend rule's link reads the copy's
  terms: ten cards down on your side, Aurora Shifter 0.225 to 0.158 on Commander); two of them,
  Dutiful Replicator's "you may pay {1}. When you do" and Felhide Spiritbinder's "you may pay
  {1}{R}. If you do", read a mana payment on resolution as a condition, as every link of theirs
  does until the ruling on costs prices mana given up as an ability resolves.
  Three facts phase A's deletions left reading against the text, by the review of phase A
  (`drafts/review-table-a.md`, findings 3 and 4; on the fix round's head,
  `impact/table-a-fix1/out/probe-fix4-head.txt`), each the decider gap B1 resolves and none
  read by a number today (`own_condition` is read only by `cast_turn`'s kicker read, and none
  of these cards has kicker; no number moved on any card when the rows went):
  (a) Tunnel of Love ("Visit — Choose an opponent. They choose a creature they control, then
  you choose a creature you control. You may exile the chosen creatures. If you do, return them
  to the battlefield under their owners' control at the beginning of the next end step.
  Otherwise, the chosen creatures fight each other."): since DEATH L36 went (A1) its fight
  reads `own_condition` False, though the option it is the "otherwise" of is the controller's
  ("You may exile"; the record's `After` is `otherwise_of`, decider `you`):
  `terms.own_condition` counts only an "if you do" / "when you do" as the controller's own.
  (b) Snowfall ("Whenever an Island is tapped for mana, its controller may add an additional
  {U}. If that Island is snow, its controller may add an additional {U}{U} instead."): since
  MANA L58b went (A2) its mana reads `optional` False and `opponent_pays` False, nobody's
  option, where on the controller's own Islands it is the controller's (the record's decider
  `each_player`, which MANA L25 drops for `opponent_pays`).
  (c) DRAW L53's three cards, since it went (A1): Curse of Chaos ("Whenever a player attacks
  enchanted player with one or more creatures, that attacking player may discard a card. If
  the player does, they draw a card."; its ruling: "Each of the Curses can be attached to any
  player, including the player who cast the Curse."), Gix, Yawgmoth Praetor ("Whenever a
  creature deals combat damage to one of your opponents, its controller may pay 1 life. If they
  do, they draw a card.") and Unifying Theory ("Whenever a player casts a spell, that player
  may pay {2}. If the player does, they draw a card.") read `own_condition` False on the draw
  after an `each_player` option, which is the controller's own when the attacking, damaging
  or casting player is the controller. From `~/mtg/tuner-work/cause-graph/drafts/verify-terms-4-fix1.md`
  (merge): wording put right in `links/legacy.py` in phase A's wording commit:
  L17b's reason counts Pillar Tombs of Aku ("At the beginning of each player's upkeep, that
  player may sacrifice a creature of their choice") as another player's decision, which on
  the controller's own upkeep is theirs; L17c's reason states main's reading without saying
  it is main's; L28b and its ADR sentence call Outfitted Jouster's ability "a replacement's"
  where it is a prevention effect (CR 615.1a: "Effects that use the word 'prevent' are
  prevention effects"). The loose-link gate is narrower than the docs first said: the
  signals-index rebuild builds leave links only, so a loose card-draw, mana or body link
  would show in `test_no_link_of_the_snapshot_is_loose` alone. Older, for the reads outside
  the record: Boneyard Parley ("Exile up to five target creature cards from graveyards. An
  opponent separates those cards into two piles ...") carries a "your creature leaves the
  battlefield" link its text does not support (0.788 on Commander), and its piles are cards
  from graveyards, not creatures on the battlefield; Tahngarth's Rage has Outfitted Jouster's
  record gap (both readings call its -X/-X unconditional). Left by B2
  (ADR-0070's amendment "who gains: the trigger's player and the defending player"):
  Shakedown Heavy ("defending player may have you draw a
  card") stays read as your own draw, its decider for B1 / C3. The mana triggers on "that
  player" (Mana Flare: "that player adds one mana of any type that land produced") read as
  the shared read does, but for (d) and a delayed trigger ("Until end of turn, whenever a
  player taps an Island for mana, that player adds an additional {U}" — High Tide,
  Bubbling Muck), where the shared read does not see the trigger it sets up and answers
  `any` (`impact/mana-who-receives/out/who-074c60d5.txt`).
- **The plan from the seventh grilling** (2026-12-03; ADR-0070's amendment "a ruling reaches
  its reason, and the terms of an instruction"; facts in
  `~/mtg/tuner-work/cause-graph/drafts/grill-facts-2026-12-02.md` and `-12-03.md`). In order:
  (1) *the terms record*: a census of every shape phase uses to say an instruction is subject
  to something and of today's readings of each (`drafts/design-proviso-record.md`, the scout's
  working file name), then a pure refactor reproducing today's numbers on every card, then the
  rulings as one table (a cost priced by supply where measured and a 0.70 condition where
  not, 1,366 cards with an unpriced cost; votes; free declines and "otherwise"; an optional trigger no
  count-once reason, 37 card-draw cards rising (Oath of Ghouls's every-upkeep misread, a
  prerequisite, is fixed: ADR-0070's amendment "who gains: the trigger's player and the
  defending player"); another player's choice between two outcomes; a mode chosen as a card
  enters; token makers and mana reading conditions and exclusive outcomes). Slice 1, the record read
  by nothing, is built and fixed by the text after its independent review (`_analysis/links/terms.py`;
  ADR-0070, "the record, slice 1" and its fix round): no `read_by`; the numbers' own conditions
  listed beside it (`terms.NUMBERS_OWN_CONDITIONS`); its departure census files every difference
  from today's link facts under a named flag (L1 to L52, script
  `~/mtg/tuner-work/cause-graph/impact/terms-1/`, output `impact/terms-1-fix1/census-<commit>/`),
  and its README says what it compares and what is outside the record ("you pick the player" is a
  link fact, not a term). Fix round 2 (ADR-0070, "the record, slice 1, fix round 2"; census
  `impact/terms-1-fix2/census-compare.txt`) kept the station tier, read the decider as who is
  offered the option, made each "if you do" follow its option's decider and recorded a keyword
  payment with no cost leaf as "unread", its rule's words in `terms.UNREAD_KEYWORD_PAYMENTS` for
  the table step to price; slice 2's part 1 gave each "if you do" its option's decider. Smaller items the verification found, left for later: (a) 6 "up to N
  target" instructions carry an option decider (Bilbo, Sepulchral Primordial, Ancient Brass
  Dragon, Yawgmoth's Vile Offering) where Armaggon's "up to three target creatures" carries none,
  and the design's change 6 dropped up-to targets; (b) 14 "if you don't" arms after an "up to"
  put wait on a "mandatory" instruction (Fallaji Archaeologist, Blanchwood Prowler, Airlift
  Chaplain; `terms.option_deciders` leaves the "up to" out), and the mill before the put is
  recorded as a mandatory resolving payment; (c) 72 payment references point at cost leaves the
  record could not place (bargain and gift spells), and gift's promise is recorded twice (an
  optional cast payment and the keyword's; its `GiftDelivery` holds the keyword's since record
  fixes, part one); (d) Warehouse
  Thief's "you may play that card" (`GrantCastingPermission`) carries no option, where Boros
  Strike-Captain's `CastFromZone` does. Settled in slice 3: mana's `ManaLink.lands_lost` holds
  the same land the record holds as a payment (Springbloom Druid's sacrificed land); `lands_lost`
  owns it (`mana_impact` subtracts it once) and no derived mana fact reads the payment. Open for the slices that fold
  the reads into the record: the record's two departures from shared reads (`terms._Builder.
  _departs`: an "unless" payer, a sacrifice by another permanent's controller; `_reaches`: a first
  clause's condition carried to its own sentence) belong in the shared reads as their own answer
  once no link module depends on the old one. Slice 2 is built: card draw reads it (ADR-0070,
  "the record, slice 2" and its fix round 1), every link fact unchanged, the views literal and
  family-neutral, its 29 departures the rows of `legacy.DRAW` (`_analysis/links/legacy.py`;
  proofs `~/mtg/tuner-work/cause-graph/impact/terms-2/` and `terms-2-fix1/`),
  `chooser` still computed apart (no term says who splits a search's cards). Slice 3 is built:
  mana reads it (ADR-0070, "the record, slice 3"), every link fact unchanged, its 29 departures
  the rows of `legacy.MANA` (proofs `~/mtg/tuner-work/cause-graph/impact/terms-3/`), `lands_lost`
  the owner of a land the record also holds as a payment, so the table step prices that land by
  one of them only. Slice 4 is built: removal reads it (ADR-0070, "the record, slice 4"), every
  link fact, number, label, row answer, need page and lane unchanged, its 30 departures the rows
  of `legacy.DEATH` and the shared use facts' 2 the rows of `legacy.USES` (proofs
  `~/mtg/tuner-work/cause-graph/impact/terms-4/` and, over every card the bulk holds,
  `terms-4-fix1/`). Gaps that block deleting a removal row:
  `DeathLink` carries its outcome since B9's S0 (`branch`) but no number reads it, so a flip's
  or clash's arm would read as certain (Boompile, L5), and 219 link builds whose record holds an
  exclusive outcome no number reads ("instead", a die's row, a vote, "if not", labels) already
  read as no condition; no outcome in the record
  for a flip phase typed with none (Goblin Assassin, L16b; closed by record fixes, part
  three, fix 8, a parked per-object flip read as one side of each coin); no decider for an opponent's pick
  a parked clause reaches (Oracle en-Vec, L16d; closed by record fixes, part two, fix 5); the record's "its controller may" written as
  the controller's (Livio, Oathsworn Sentinel, L17; Star Athlete, L17b; closed by record
  fixes, part two, fix 6, L17 kept for Disorienting Choice, whose target phase writes as
  the controller's own); a guessed outcome
  unplaced (The Toymaker's Trap, L28); an ability's own condition the record cannot place kept
  on the ability's record only, carried to none of its instructions (Outfitted Jouster's
  replacement "while it's equipped", L28b; closed by ADR-0070's amendment "record fixes,
  part two: eight one-card gaps in the record", fix 4, which carries such a condition and
  holds a static reduction under it behind DEATH L28c); no payment for a cost leaf phase could not parse
  (L60; narrowed by record fixes, part six, fix 7 to seven cards legal nowhere, with Soul
  Diviner's list fragments split off as L60b, blocked on a grammar read of a list of card
  types); one condition for every permanent a link names (Mythos of Nethroi, L13; closed by
  record fixes, part three, fix 5: no condition on a link that names a
  creature); the record's
  "instead" a condition of the one instruction phase types for both forms (Cut Propulsion,
  L8c; closed by record fixes, part four, fix 2, the condition the amount's); and two
  rows whose text a fact outside the record also reads, so one owner must be settled first:
  "If X is N or more" (`x_needed`: Martial Coup, L8), a check of the
  target on its own clause (`narrowed`: Hydroblast, L8b); both closed by record fixes, part
  three, fixes 1 and 2 (`terms.Condition.read_as`, `terms.carried`: one owner).
  Open for the step that lets a number read the record's payments: an activation cost's
  creatures differ between `deaths.creatures_sacrificed` (the owner) and the record's
  plain-creature payments on 145 abilities of 140 cards (a creature named by a type or quality
  counted by the use fact, an X, and the record filing "Sacrifice one or more artifacts" —
  Radiant Lotus — and "Sacrifice up to three permanents" — Baba Lysaga, Night Witch — as a
  plain creature, which is wrong by the text; likewise, found by slice 4's review and checked
  in `impact/terms-4-fix1/out/payments.txt`, Sandstone Deadfall's "{T}, Sacrifice two lands and
  this artifact: Destroy target attacking creature." is recorded as two lands and a plain
  creature, and Urborg Panther's "Sacrifice a creature named Feral Shadow, a creature named
  Breathstealer, and this creature" as two named sacrifices and a plain creature, where "this
  artifact" and "this creature" are the card itself); a -X loyalty cost is -1 on the link and
  no count in the record (15 links on 9 cards). Another player's "unless pays" on a damage
  route is read by no fact, beside L5's gap: Rhystic Lightning ("Rhystic Lightning deals 4
  damage to any target unless that permanent's controller or that player pays {2}. If they
  do, Rhystic Lightning deals 2 damage to the permanent or player.") has the target's
  controller's "unless" in the record, but `certain` is False on a damage route whoever
  decides and the removal number's declined read (`impact`) asks a certain route, so the
  damage counts as if no one could pay. A loose link (no record at its key) raises
  `LookupError` on the tuner's own path (`extract_signals`, the signals-index build,
  `deck-tune`), with nothing to catch it: 0 on the whole bulk today, the pin bump's
  regeneration steps and `test_no_link_of_the_snapshot_is_loose` are the gate (ADR-0070,
  slice 4's fix round 1); the review suggested production degrade instead (log it, read the
  link with no terms facts): the owner ruled on 2026-12-04 that it fails loudly.
  *The four questions below were ANSWERED on 2026-12-04* (ADR-0070's amendment "rulings for
  the table step"): L4, a "when you do" after a mandatory instruction is no condition (the
  rows go, nothing moves); L37, piles are certain and the other player shapes the amount;
  L16c, an Equipment's carried ability keeps the condition value; L12, covered by the ruling
  on a mode chosen as the card enters. With them: an event's qualifier (rows L48) keeps the
  condition value until the event's rate reads it, a state condition on a trigger for good
  (Regal Behemoth, the mana table's open question). They stay here for their text. One card
  the whole-bulk check found moved by slice 3: Mad Science Fair Project, legal in no format
  (its d6 mana link's `conditional` True to False: row L5's die-roll gap in a shape the
  predicate misses); left.
  *Four questions for the owner* (each an unblocked removal row whose deletion is a
  ruling; text from `scryfall-lookup`): (L4) is a reflexive "when you do" after a mandatory
  instruction a condition of what follows? Auron, Venerated Guardian ("Whenever Auron attacks,
  put a +1/+1 counter on it. When you do, exile target creature defending player controls with
  power less than Auron's power until Auron leaves the battlefield."), Back for More ("Return
  target creature card from your graveyard to the battlefield. When you do, it fights up to one
  target creature you don't control."), Kraven's Last Hunt ("I — Mill five cards. When you do,
  this Saga deals damage equal to the greatest power among creature cards in your graveyard to
  target creature."); CR 603.12 says a reflexive trigger triggers "based on whether the trigger
  event or events occurred earlier during the resolution", not whether a mandatory instruction
  is a condition; 25 cards. (L37) does an opponent splitting piles decide whether a creature
  dies, or only which? Make an Example ("Each opponent separates the creatures they control
  into two piles. For each opponent, you choose one of their piles. Each opponent sacrifices the
  creatures in their chosen pile."), Boneyard Parley ("An opponent separates those cards into
  two piles. Put all cards from the pile of your choice onto the battlefield under your control
  and the rest into their owners' graveyards."). (L16c) is a parked "Sacrifice [this]" of a
  card that is no creature conditional, as the old reading made it (an Equipment's granted
  ability, there only while it is attached)? Blazing Torch ("Equipped creature has '{T},
  Sacrifice Blazing Torch: Blazing Torch deals 2 damage to any target.'"), Ninja's Kunai
  ("Equipped creature has '{1}, {T}, Sacrifice Ninja's Kunai: Ninja's Kunai deals 3 damage to
  any target.'"). (L12) is a mode chosen as the permanent entered a condition of that mode's
  instructions, or a free choice as the record files it? Frontier Siege ("As this enchantment
  enters, choose Khans or Dragons. … • Dragons — Whenever a creature you control with flying
  enters, you may have it fight target creature you don't control."), Outpost Siege; 5
  cards. Gaps that block deleting a mana row: `ManaLink` holds no outcome fact and
  `legacy.MANA_DERIVED` reads none, so a flip's Treasure would read as certain (The Gold Saucer,
  L5), and a die roll's row already reads as certain with the table or without it, no row
  standing for it (Journey to the Lost City's "1—9 | You may put a land card from among those
  cards onto the battlefield.", the record's outcome kind `die`); the record's up_to where the text has
  none (Cavalier of Thorns, L10); a decider who may be the controller never resolved against the
  link's player (Kynaios and Tiro of Meletis, Oath of Lieges, Natural Balance, L25); the gift
  delivery's missing condition (Bilbo's Gambit, Blooming Blast, L19); an "if you do" the record
  does not carry past "Then" (Canoptek Wraith; still L7, held, its reading ruled by G92) or to the tokens it buys (Vile Redeemer; closed by record fixes, part
  three, fix 7), L7; Oath of Lieges's target that only some games hold (CR 603.3d), L7f
  (closed by its fix 6); no decider
  or condition for an amount others' choices count (Tempting Contract, L7h and L7b; L7h
  closed by record fixes, part four, fix 5, the record holding each opponent's decision), and no
  derived `conditional` or mana number that reads another player's decision as a condition
  (Terrapact Intimidator's Landers, "target opponent may have you create two Lander tokens",
  would be counted as certain, L7b); `delay`
  and `lasts` reading the same text as L7c and L21 (L7c closed by record fixes, part three,
  fix 4; L21 by the table step's P2). Open ends of the land trap, for the step that
  lets a number read the record's payment (slice 3's review, its probe
  `impact/review-terms-3/out/audit.json`, per ability unit): on 98 units only `lands_lost` holds
  the land (16 hold it in both, with equal counts), and on one only the record does: Edge of
  Autumn ("Cycling—Sacrifice a land. (Sacrifice a land, Discard this card: Draw a card.)"), whose
  record puts cycling's land payment on the spell unit as a cast payment where the spell's link
  has `lands_lost` 0 (`mana._other_costs` leaves the keyword's cost to the cycling unit). A
  question for the owner, undecided: L48 reads Regal Behemoth's "Whenever you tap a land for mana
  while you're the monarch, add an additional one mana of any color." as an intervening "if";
  should "while you're the monarch" stay a condition when L48 is ruled on? *What the
  verification of slice 3's fix round 1 found* (`drafts/verify-terms-3-fix1.md`; older than the
  slice, moved by none of it; text from `scryfall-lookup`, rules from `rules-lookup`, rules file
  2026-06-19): (i) the facts kept outside the record that were wrong by the text (Tempting
  Contract's opponents' Treasure, Rootweaver Druid's and Demolition Field's searches) are
  fixed: ADR-0070's amendment "who receives the land, the token or the mana". L25 turns
  Demolition Field, but its reason (a decider who may be the controller) is not true
  there: that land's controller is always an opponent; L25's blocker now names Natural Balance
  in its place. (ii) A use's mana (`mana_in`), `spends` and the activation cost's creatures in
  `sacrifices` are costs the record also holds as payments, the same trap as `lands_lost`: the
  mana number reads the link's fact and never the record's, and the four must be settled
  together before a number reads the record's payments. On 23 of the 24 creature links the
  counts agree; Springjack Pasture's "{T}, Sacrifice X Goats: Add X mana of any one color." is 3
  on the link and has no count in the record; `mana_in` and `spends` were not compared.
  (iii) A question for the owner, undecided: when row L4 is ruled on, is the Hideouts'
  mandatory "sacrifice it. When you do" a condition? Brokers Hideout (and Cabaretti Courtyard,
  Maestros Theater, Obscura Storefront, Riveteers Overlook, the same text with other basic
  types): "When this land enters, sacrifice it. When you do, search your library for a basic
  Forest, Plains, or Island card, put it onto the battlefield tapped, then shuffle and you gain 1
  life." Primal Witchstalker, the row's sixth card: "When this creature enters, mill four cards.
  When you do, return target land card from your graveyard to the battlefield tapped." — its
  return needs a land card in the graveyard to target. CR 603.12: reflexive triggered abilities
  "follow the rules for delayed triggered abilities (see rule 603.7), except that they're checked
  immediately after being created and trigger based on whether the trigger event or events
  occurred earlier during the resolution of the spell or ability that created them." CR 603.3d:
  "If a choice is required when the triggered ability goes on the stack but no legal choices
  can be made for it, … the ability is simply removed from the stack." Today all six read
  unconditional (L4); the record reads each "when you do" as a condition, so deleting the row
  reads all six at the one condition value. Next removal, token
  makers in step 2. The drafted slice
  brief `drafts/brief-slice-2d-arms-everywhere.md` is superseded by it. (2) *The reads outside
  it*: who gains (less what the same card takes from a chosen
  player); the card-draw shapes; self-reducing costs; keyword copies. (3) *Three
  measurements*, each planned, checked, run and re-derived: the use-rate table for abilities
  costing four or more, then E42 again; conditions by what they ask, with a repeating
  trigger's condition per turn out; the removal floor at the curve's knee with the row's line.
  (4) *One check* of Commander's two sensitive carried inputs (cast timing, a timed sweep's
  take) against Playgroup's figures. (5) The card-draw row (plan E41). Don't re-raise: the
  other carried Commander rates; kicker at 0.70 before its kind is measured; conditional kills
  5% low.
  *What the third verification left* (`~/mtg/tuner-work/cause-graph/drafts/review-terms-1.md`,
  "Follow-up 2"; a third blind sample was right on 53 of 53 instructions): (i) done in slice 2's
  part 1: an arm's `After` carries its option's decider (47 arms whose decider may be you or
  another), and the census files Lord Skitter's Butcher's two differences under L54 (card
  draw's read never reaches a mode's chain). (ii) Web
  of Inertia's "that player may exile" has no actor in phase's tree, so its decider reads
  you and its arm follows, self-consistent and wrong (1 of 7 triggers of that shape says
  "that player": a correction-layer row or a phase report, not `unplaced`). (iii) Chain
  Lightning's and Chain of Plasma's "they may copy" still reads as your option (older).
  (iv) Phase drops H.M.S. Bounty's "if you control a Whale" condition; Basalt Golem's
  opponent sacrifice is recorded as your payment (older).
  *What slice 2's review left* (`~/mtg/tuner-work/cause-graph/drafts/review-terms-2.md`):
  each a record change, its own slice with its own check against the text; none moves a
  fact today. Gaps that block deleting a row of `legacy.DRAW` (its `blocked_by`): The
  Toymaker's Trap's "If they guessed wrong … you draw a card" is unplaced (L28); a
  Ring-bearer chosen is
  filed as `Choice(mode_as_entered)` with no condition, so Galadriel of Lothlórien's and
  Gandalf, Friend of the Shire's intervening "if you chose a creature other than ~ as your
  Ring-bearer" is lost, and Call of the Ring's is its trigger's event (L12b). (L28 and L12b
  closed by ADR-0070's amendment "record fixes, part two: eight one-card gaps in the record",
  fixes 3 and 1; DEATH L12c by its fix 2.) (Closed by
  ADR-0070's amendment "record fixes, part one: a delayed trigger's wait, a gift's
  delivery, hideaway's key": the gift delivery's cost, L19 of both tables; Horn of Plenty's
  delayed wait, L45b and L20; the hideaway link reads its linked play's record, L19b
  narrowed to four cards, below.) A "may"
  whose decider may be the controller (`each_player`: Snort's "Each player may discard
  their hand and draw five cards", Wheel of Potential's "Each player may exile their hand
  and draw …"; `either_player`: Oath of Scholars) is never resolved against the link's own
  player, so the controller's own draw reads another player's decision and no option of
  theirs (L25b; fix round 2).
  *Both questions below were ANSWERED on 2026-12-03* (ADR-0070's amendment "the evening's
  rulings"): (a) exploit and exert are optional costs, exploit by the creature supply, exert
  by its halved attack rate with no further condition value, so L10c is deleted as a cost
  with its supply; (b) no view reads a vote's voters as a decider: the vote ruling alone.
  They stay here for their text. Still undecided for the table step: Regal Behemoth's "while
  you're the monarch" (L48) and the Hideouts' mandatory "sacrifice it. When you do" (L4),
  below.
  *Two questions for the owner at the table step* (slice 2's fix round 2, from the
  verification `drafts/verify-terms-2-fix1.md`; text from `scryfall-lookup`, rules and rulings
  from `rules-lookup` / `rulings-lookup`, rules file 2026-06-19): (a) *does exploit's or
  exert's "may" make the draw it buys optional?* Vulturous Aven: "Exploit (When this creature
  enters, you may sacrifice a creature.) When this creature exploits a creature, you draw two
  cards and you lose 2 life." CR 702.110a: "Exploit is a triggered ability. 'Exploit' means
  'When this creature enters, you may sacrifice a creature.'" CR 702.110b: "A creature with
  exploit 'exploits a creature' when the controller of the exploit ability sacrifices a
  creature as that ability resolves." Its ruling: "Because the creature with exploit isn't on
  the battlefield, its other triggered ability won't trigger." The draw is its own trigger with
  no "may", whose event is the exploit; the record writes the keyword's "you may" on its
  instructions (`Decider(who='you', written='keyword')`), so the literal view reads the draw
  optional and card draw's reading (L10c) does not. Exert likewise: Watchful Naga's "You may
  exert this creature as it attacks. When you do, draw a card." (CR 701.43a: "To exert a
  permanent, you choose to have it not untap during your next untap step."; its "When you do"
  is a reflexive trigger, CR 603.12). Is the draw optional, or is the option the event?
  (b) *should a view read a vote's voters?* Coercive Portal: "Will of the council — At the
  beginning of your upkeep, starting with you, each player votes for carnage or homage. If
  carnage gets more votes, sacrifice this artifact and destroy all nonland permanents. If
  homage gets more votes or the vote is tied, draw a card." CR 701.38a: "To vote, each player,
  starting with a specified player and proceeding in turn order, chooses one of those
  choices." The record holds the voters on the draw's outcome (`voters='each_player'`), no
  decider, so its draw reads `opponent_decides` False with the table and without it, though
  the other players' votes decide it. Record errors
  of the blind sample: Trynn, Champion of Freedom's partner "target player may put Silvar
  into their hand" (CR 702.124j: "target player may search their library …") is recorded
  as your option (`Decider(who='you')`); Gollum, Scheming Guide's "An opponent guesses" has
  no decider in the record.
- **A spend-the-card ability's uses: the two readings compared, nothing decided** (E42,
  2026-12-02; `~/mtg/tuner-work/cause-graph/e42-one-shot-abilities.md`, plan and check
  `drafts/plan-e42-one-shot-abilities.md` / `plan-check-e42.md`, re-derived independently in
  `drafts/rederive-e42.md`; the owner's ruling "check both, keep the closer", with the answer
  rule fixed before the run). An activated ability that spends its own card counts ONE use
  wherever the card is cast and the ability's mana is reached (R1, as built); the alternative
  is the use-rate table's chance of at least one use (R2). On 115 non-land card-sets with a
  mana cost (63 / 52 by half; tuner at 56851164), players used the ability on about 38% of
  seen copies; R1 reads 1.94 times measured at the median, R2 0.75 times. R2 has the lower
  mean absolute log error in both halves (0.732 against 0.761; 0.575 against 0.921), but the
  paired difference's interval includes 0 in one half (+0.029 [-0.17, +0.24]; the other
  +0.346 [+0.15, +0.52]), so by the rule NOTHING IS DECIDED and R1 stays. R2 is clearly closer
  at a cost of 1 to 3 and for creatures; R1's edge at a cost of 4 or more disappears without
  one cycle (TDM's Monuments) and sits inside the table's known low reading at that cost
  (E38's lead), so it is no evidence R1 is right there. Neither reading orders the card-sets
  (rank agreement at most 0.53): what was compared is a level. Don't re-run this comparison
  on the same data; what would settle it is the use-rate table re-measured for abilities
  costing four or more (E38's lead), after which R2 could be tested again. NOT supportable
  from this run: a split rule by cost, any per-card figure, and the graveyard band's "1.40
  times" (uses by milled copies were credited to seen ones; 21 of its 38 card-sets have no
  number reading the graveyard link). *Misreads it turned up*: Survey Mechan's "{10}" ability
  "costs {X} less, where X is the number of differently named lands you control" is priced at
  a flat ten, which no board's mana reaches, so its use reads 0 (the self-reducing costs,
  CR 601.2f by 602.2b; the work list's A7); Dragon Whelp is misread (the plan check's change
  7 list); the mana number reads a land's spend-the-card ability on curve at 1.0 where the
  shared use read gives less (10 of 27 mana links agree with it).
- **What the second fix round's verification left** (2026-12-02,
  `~/mtg/tuner-work/cause-graph/drafts/verify-slice-b-fix2.md`; all low, none fixed):
  Cosima, God of the
  Voyage's "if you don't" is the controller's own choice and reads the other-condition value
  (the limit below names Lim-Dûl's Paladin only), and its X reads one card a use; Braids,
  Arisen Nightmare's "for each opponent who doesn't" reads one card in Commander; Druid of
  the Emerald Grove's d20 land put is written unbranched, so it reads two lands on every
  roll (1.87 against 1.07); a tutor to the hand with no link at all (Archdruid's Charm,
  Guidelight Pathmaker, Stoic Farmer, Ruin in Their Wake: 0); no test covers the
  "if you don't" new-sentence cut (Wernog, Rider's Chaplain would do). (Loyal Inventor's
  "otherwise" put on top is read and tested since slice C.)
- **What one value for every condition left** (2026-12-02, slice D; ADR-0070's amendment "one
  value for every condition"; E39 `~/mtg/tuner-work/cause-graph/e39-conditions-pooled.md`, its
  re-derivation `drafts/review-e39.md`; before / after `impact/slice-d/`). (a) *The kicker
  lead*: additional-cost conditions (kicker, bargain) read 0.55 on their five card-sets (Ghitu
  Amplifier, Benalish Sleeper, Archangel of Wrath, Fires of Victory, Agatha's Champion; all in
  the HELD half, two DMU cards 30% of removal's casts) against 0.76 for the rest, and read the
  one 0.70 by the owner's ruling (apply the bar as written). What would settle it: a
  measurement of additional-cost conditions across card draw, removal and token makers, about
  22 kicker and offspring token card-sets, with a kicked cast's own mana bias stated (a kicked
  cast spends the turn's mana, so single kicked casts are over-represented: class A's 0.547 is
  if anything high; kicker is an additional cost the caster may pay, CR 702.33a). (b) *Whose a condition is turned out a poor guide to how
  hard it is to meet*: own against another's read 0.708 against 0.667 by casts but 1.28 times
  apart by card-set, reversed on removal (own removal is mostly kicker); the split the data
  hints at is by what a condition asks — "after an action this resolution" 0.82 (22 card-sets)
  against an added cost 0.55 (5), a count or type 0.74 (13), the target or a revealed card 0.45
  (6) — and none reaches 20 card-sets in a half. (c) *Token makers' conditions are not read
  yet*: `BodyLink` carries `conditional`, `own_condition`, `optional` and the rest since ADR-0070's
  amendment "the token links read the record", each turned back to none by `legacy.BODY`, so
  `bodies` reads none (the ruling carries 0.70 to token makers; the next slice deletes the
  rows); a creature-token base is its own question (E39's plan check, change 4). (d) *The
  card-sets E39 found in the wrong group* (they will matter to any split; all now read the
  one value whatever their group): Selfcraft Mechan (read optional before slice 2b; its draw,
  chained after "When you do, put a +1/+1 counter …", is gated as Buzzard-Wasp Colony's since
  ADR-0070's amendment "a condition is read where the text puts it"), Hired Hexblade (read another's; "if
  mana from a Treasure was spent to cast it" is a `_PAID_CONDITIONS` kind), Cornered Crook,
  General Traag and Lithobraking (read as giving up a creature, each sacrificing an ARTIFACT:
  since slice D that type-blind read, `deaths._gives_up_a_creature`, changes no condition's
  value, every condition reading the one 0.70; it still sets `DeathLink.gives_up`, a fact
  nothing prices, and picks which power a counted amount reads, a sacrificed creature's mean
  rather than your greatest);
  Grisly Sigil (its "otherwise" between 3 and 1 damage is an "instead" the tree read does not
  mark, and its casualty copy can meet its own condition, CR 702.153a) and Miasma Demon (its
  targets counted by the cards discarded, a counted amount) should have been out of E39's
  population; Shire Shirriff's sacrificed token need not be a creature. (e) *Noticed, kept*:
  an "if you don't" whose asked-about link another player decides reads that link at 0.70 and
  the arm at 0.70 (not weighed twice, by the rule of slice B's fix round 1); where both arms are
  card-draw links they sum past one, which is (h) below (Bane, Lord of Darkness's other arm, a
  creature card put onto the battlefield, is no draw link, so it does not). An optional
  repeatable trigger still counts once (plan E35's R6, a count-once rule, not a value), and so
  do a mana link with "a condition" (`mana._link_blockers`) and a conditional repeatable removal
  link (the 2026-11-29 whitelist has no condition): Embersmith, Ruthless Sniper and Oros, the
  Avenger, each a repeatable "you may pay … If you do" trigger by its text, leave their rows by
  that rule, not by the value (`drafts/review-slice-d.md`, section C). The ablation kept the
  rule (E40); since slice 2c a held-back link reads at most its repeat at its own rate times
  the value (Oros, the Avenger 0.417 to 0.284 on limited); Embersmith's and Ruthless Sniper's
  cast triggers have no measured rate and read once.

  *The slice's review* (`~/mtg/tuner-work/cause-graph/drafts/review-slice-d.md`, findings 1 to
  7; scripts and outputs in `impact/review-slice-d/`) found the code does exactly what the
  rulings say and left these limits, none fixed here: they are for the next slices, the older
  misread links. (f) *The unit gap* (finding 1; `drafts/review-e39.md` F4): E39 measured the
  value against a kill's level by the cast's timing (0.915 on a turn with no attack, 1.000 on
  an attack turn), and the code multiplies it by the flat `kill_level` 0.915, so a conditional
  timed kill reads about 5% low (1.050 times over E39's 20 levelled removal card-sets) and a
  raid card about 9% low; the standing check's conditional group reads 0.923 of measured
  (`impact/standing-checks-f4c25d07.txt`). Left as it is under the owner's bar (under about 1.5
  times). For the owner: whether an attack-gated condition reads E31's attack-turn level,
  1.000. The gap is stated in `data/general_inputs.json`'s `condition` `reads_rule` and in
  `Board.conditional`'s comment since slice 2b. (g) *A choice the controller makes still read as a condition* (finding
  2). The Siege cycle's "As this enchantment enters, choose Khans or Dragons" reads as an own
  condition, 0.70, and its link counts once by the count-once blocker "a condition": Frontier
  Siege drops 18.6% on both its removal and its mana numbers (Dragons: a fight; Khans: {G}{G}
  at each of your main phases), and Monastery Siege's Khans loot at your draw step reads
  once, at 0.70 (0.1145 on limited). The mode is one the controller picks, which `_chance`
  says takes no share on a modal spell; the mana number's decision 1 (ADR-0070) called it own.
  For the owner: unconditional like a mode, or a condition. (Its second half, Selfcraft
  Mechan read 30% above Buzzard-Wasp Colony, is fixed by slice 2b: the draw chained after the
  "When you do" reads it.) (h) *Another
  player's choice between two outcomes reads 0.70 on both arms* (finding 4). Tell Me What You
  See ("target opponent may have you draw a card. If they don't, they lose 4 life and you
  surveil 1") reads the draw the opponent decides at 0.70 and the arm "if they don't" gives at
  0.70 by R13, so the arms sum to 1.4: 0.6899 on limited, more than either consistent reading
  (R13 literally 0.3745; the draw at 0.70 and the surveil at the rest 0.6111). Two rulings
  collide here (another player's choice reads 0.70; R13's other arm reads the rest) and the
  build kept the larger number. It is the only Commander-legal card the review found where the
  arms sum past one inside this number. The reading that follows the owner's ruling on votes
  (another player's choice takes the smaller outcome) is due with the next slices. (i)
  *Another player's "unless" on a damage, fight or shrink route is never read* (finding 3;
  before slice D too): `_chance`'s declined loss needs a certain route, so Blazing Salvo ("deals
  3 damage to target creature unless that creature's controller has Blazing Salvo deal 5 damage
  to them") reads no condition, 0.6502 on limited where the ruling gives 0.4551 (+42.9%;
  Commander 0.7236 against 0.5065). The fix is a removal link fact for "another player may
  stop it", as `opponent_decides` and `opponent_pays` are for draws and mana, read in
  `_chance`. No whole-pool count of such cards yet. (j) fixed by slice 2b (a conditional static
  play off the top reads the value through `draw_impact.delivered_share`). (k) *A condition on the zone the card was cast
  from*: fixed by slice 2b (ADR-0070's amendment "a condition is read where the text puts it",
  `reads.cast_zone_holds`); a foretold arm reads the one condition value, as a kicker's does
  (the owner's ruling of 2026-12-02, the fix round: Delayed Blast Fireball's 5 damage from
  exile at 0.70); left: the flashback cast itself (and any other cast
  from a graveyard, exile or a library that is not the card's own foretell) is not read, so
  "if this spell was cast from a graveyard" reads
  none of its arm, the cast the numbers count being from the hand (Plunder the Trollshaws'
  two cards); a cast another object made
  ("Whenever … another creature you control enters, if … you cast it from a graveyard" —
  Breathless Knight) keeps reading as a condition. (l) fixed by slice 2b
  (`draw_impact._measured_on` marks the condition measured only on draws and library searches).
- **What slice C's review left** (2026-12-02, `~/mtg/tuner-work/cause-graph/drafts/review-slice-c.md`,
  findings 5 and 6; information, none fixed). (5) The owner's ruling of 2026-12-02 that a count
  the player chooses reads the best for the thing counted is built in the shared
  `reads.flip_count` as the most a choice allows: the same for Yusri, Fortune's Flame (the one
  Commander-legal card with a chosen flip count), wrong for a future flip whose winning arm is
  the bad one; say so in its docstring or read the arm. (6) `draws._top_link` cites "CR 701.23a
  + 401.4" for a search put on top, but 401.4 is about two or more cards put in one position, so
  it does not describe Loyal Inventor's single card; have /rules-lawyer pick the rule for a
  single card put on top of a library (the citation predates slice C).
- **What the card-draw number left** (2026-12-02; slice B and its fix rounds 1 and 2, ADR-0070's
  amendment "the card-draw number"; standing check
  `~/mtg/tuner-work/cause-graph/impact/draw_check.py`, census
  `impact/slice-b-fix1/draw_census.py`; the review `drafts/review-slice-b.md`, the
verification `drafts/verify-slice-b-fix1.md`). Nothing reads
  the number yet. (a) *Link misreads the number shows* (not worked around; fix in
  `links/draws.py` or the correction layer with a real-card test). **Older link facts
  shared with the other numbers** (the review's findings 2 and 7; a step trigger of one
  player read as every player's and yours is fixed by slice 2a, ADR-0070's amendment "how
  often and when": Tenuous Truce, Curse of Obsession, Super Intelligence, Well of Ideas,
  Righteous Authority; Oath of Scholars, Oath of Ghouls and Asylum Visitor watch every
  player's upkeep and read right): Valakut Exploration's play window read "none" though its own end step
  bins the cards (+50%), Fact or Fiction's opponent's piles read as one card kept and none
  filtered (-50%), typed digs read as certain hits (Tezzeret, Agent of Bolas; Vivien Reid;
  Inscribed Tablet). The yardstick keeps all of them out, counted (`NEXT_SLICE`). Beside
  them: a discard of the whole hand in another ability of the same card never netted (Curse
  of Obsession's and Song of Creation's end step); Thought-Knot Seer's "target player draws"
  read as another player's only; another player's gain or cast read as yours (Wheel and
  Deal's targeted opponents' seven; Allure of the Unknown's and Itazura, Lingering Wick's
  opponent's free cast); a sentence of its own under the optional clause that
  `reads.optional_clause_actor` also answers "every player" for (The Second Doctor's "each
  player may draw a card. Each opponent who does can't attack you or permanents you control
  during their next turn."; Zagorka, Mother of Sanctum's "Each opponent who does can't attack
  you during their next turn."): on those nodes `instruction_player` would now answer `each`
  where main answered `you` and the text names the opponents who did; no caller asks the read
  about them today but the record's alignment fact since the table step's B1-1 (its entry
  above, (h)), to settle before the decider slice (B1-3) does (the review of B1-2,
  `~/mtg/tuner-work/cause-graph/drafts/review-table-b1-2.md`, finding 1); wheels that net no hand, "shuffle their hand" or "exile their hand"
  (Sway of the Stars, Wheel of Potential; "Each player may discard their hand
  and draw …" nets since ADR-0070's amendment "who gains: every player's own optional
  wheel"); discards missed
  (Breakthrough); Careful Consideration's "instead that player draws" (`ParentTarget`) read
  as a player the parse gives no side, so its instead arm counts nothing; "up to N" read as
  N (26 cards with N of three or more; Atraxa, Grand Unifier at eight);
  conditions near impossible read at the one condition value 0.70 (Fiery Gambit's three flips,
  Heaven Sent's "an opponent has 0 or less life", Tallyman of Nurgle's seven deaths) or
  dropped (Stillness in Motion, Sab-Sunen); Jace, Memory Adept's twenty-card ultimate read as
  yours (a player you pick, ruling 2). (a1) *Exclusive outcomes phase leaves unstructured,
  still added* (the verification's finding 2; a `misparsed_shapes` row with a canary each
  where fixable, and these cards kept out of the yardstick): Advice from the Fae (its
  "otherwise" is `Unimplemented`: two cards and one added, 2.39 on limited), The Five Doctors (the
  kicked "onto the battlefield instead" an extra move: its five to the hand never weighed),
  Sorcerer's Strongbox (the draw outside the flip's win, the sacrifice dropped: three cards a
  use, repeatable), Mutalith Vortex Beast ("flip a coin for each opponent you have. For each
  flip you win, draw a card" typed as one flip with no outcome and an unconditional draw: a
  card on every board, where R16 reads half a card an opponent), Covenant of Minds (the opponent's "may choose to put those
  cards into your hand" is `Unimplemented`: the three cards have no link). *Arms that hold no
  link* (findings 6 and 7): Farsight Ritual's unbargained dig (2.02 against 2.41 by R13),
  Deliver Unto Evil's missing "otherwise", Compleat Devotion typed "instead" though its pump
  and draw both happen (harmless), Burning Curiosity's both-arm play reading "those cards" at
  the taken arm's 3 (2.78 by R13). A Saga chapter's "exile a card from your hand" is not
  subtracted (All Good Things...; a chapter counted in every game reaching the Saga's cast is
  fixed by slice 2a, ADR-0070's amendment "how often and when").
  *Top-40 causes named nowhere else*: Shang-Chi, Aetherflux Conduit and Glorious Purpose (a
  threshold near out of reach, counted once at the arrival share), Pain's Reward (the high
  bidder read as you). (a2) *Fix rounds 1 and 2's readings for the owner* (R13 to R16 are
  applied; these are where they ran out): the smaller outcome taken where no chance is read —
  a die with a modifier (Diviner's Portent, The Deck of Many Things) and a vote on every
  board (R15), though with two voters the controller can force or win a tie and Plea for
  Power, Coercive Portal, Galadriel, Elven-Queen and Sail into the West's embark give a tie
  to the draw ("or the vote is tied"): their draw is certain on the limited and Brawl boards
  and reads the smaller outcome; a council's dilemma vote (each vote has its
  effect: Tivit, Seller of Secrets) has no arms and reads each choice once; an "if cast from a
  graveyard" "instead" reads the one condition value 0.70, which a cast from the hand never meets
  (From Father to Son, Plunder the Trollshaws, Increasing Ambition, Secrets of the Key); a one-card look whose
  type check phase writes on the put ("If it's a Zombie card, you may … put it into your
  hand. If you don't put the card into your hand" — Archghoul of Thraben, Cabaretti
  Ascendancy, Gathering Stone, Territory Culler) still weighs the keep by the rest of
  the condition value; a "you may … If you do / Otherwise" reads the condition value for
  the "if you do" arm, so the "otherwise" draw keeps the rest, 0.30 (Petals of Insight);
  an arm that
  puts the cards onto the battlefield or casts them free holds no link of the family, so
  Beseech the Mirror, Thunderous Debut, Zuko's Conviction and From Father to Son read only
  their put into the hand, at the rest of the condition's value; an "instead" whose replacement phase chains with no
  new-sentence mark (Spirit Water Revival's draw seven) is all one arm, as written — the mark
  (`sub_link: SequentialSibling`) is a heuristic: Aang's Journey's new sentence carries none
  and reads right only because phase copies the continuation into `else_ability`, and
  Burning Curiosity's both-arm play names "those cards", whose count depends on the arm.
  Two-Headed Giant's "If both coins come up heads" is typed as a per-flip win of two flips
  (no card-draw link, so no number moves). R14 reads only a
  search put on top: Long-Term Plans' "third from the top" reads nothing, and Green Sun's
  Zenith's and Unlucky Cabbage Merchant's searches read as selections by their put of the
  card itself into the library (a misread: their found card goes onto the battlefield).
  Gamble's random discard counts as a filtered card (the loot reading); Windfall reads nothing, its
  draws read as the hand given up where its text draws the greatest number any player
  discarded; flashback's second cast is not counted (Faithless Looting, Think Twice); with no
  `DrawDeck` an explore's or a Map's land share is a stated nothing; counting once can
  outrank the priced count of the same ability (Agency Coroner's held "draw two instead" at
  0.73 uses against its priced draw's 0.27: the shared rule, the owner's to read).
  (b) *`own_condition` misleads by its name*: it marks a condition on something the
  controller chooses to do as the card is cast or resolves (kicker, raid, an optional cost),
  and the "other" pool holds six cards turning on the controller's choice of a target or a
  sacrifice (Azog, Moria's Ruin; Boomerang Basics; Break the Spell; Dreamdew Entrancer;
  Splash Portal; Hellish Sideswipe). The values were measured on the fact as it is: rename
  or re-read it only with a re-measurement. (c) *An activated draw whose own text lowers its
  cost is read at its full mana* (Jodah's Codex, Waterbending Scroll, Diary of Dreams,
  Heirloom Epic: about a tenth of what players use). (d) *Windows the rulings name no share
  for* (until your next turn, a later step, while you control the card, a later turn, a
  paid cast while the ability resolves) read at the shorter window's; with no deck, an
  explore's or a Map's land is read as a filtered card. (e) *E37's provisional
  `step_trigger.end_step`* was not carried into `data/general_inputs.json` (slice C):
  end-step triggers take the rules' rate. (f) *Two arms of one trigger*
  (The Endstone) are found as neighbouring units differing only in their event; two printed
  triggers alike in all else would merge (River Kelpie, Market Gnome). (g) *The yardstick's
  large differences* (197 of 757 rows past two times at fix round 2, 198 at fix round 1, on the number's own
  sum over a row's links): one-shot uses counted once at arrival where players use them
  far less (lands and artifacts that sacrifice themselves, Saga chapters), and repeatable
  links the conservative rule or R6 counts once. (h) *Not shared*: `draw_impact.uses`
  repeats `mana_impact.uses`' opening and `paced` tail, and `deaths.unit_use_facts` is a
  third assembly of the use facts beside deaths' and mana's own; moving the other two onto
  it changes their numbers (mana reads any land type), so it is a slice with its own review.
- **Cycling cards are cast less often than the arrival table assumes** (2026-12-02; E35a's A5,
  re-derived). Per seen copy of a nonland card with cycling {2}: 0.313 cycled and 0.479 cast,
  both halves of the sets agreeing; the arrival table gives such a card its class's cast share.
  So the removal, mana and token numbers of a cycling card read long by the copies that were
  cycled away. Dan's ruling of 2026-12-02 uses the measured cycled share for the card-draw
  number; the other numbers' cast share for cards with a from-hand use is a later slice (the
  same holds for channel and other from-hand abilities, unmeasured). Settled for a card with its own
  counts on limited (2026-12-26, ADR-0070's amendment "the counted lines of a card add"): cast and
  cycled as often as its copies were, at most one copy together.
- **How often a spell is stopped in Commander: a known gap** (2026-12-02). On limited an
  unconditional draw gives 0.97 of its text per cast (about 2% the spell or permanent being
  stopped: on those turns the opponent cast an instant or sorcery 90% of the time; the rest a
  logging gap) and a plain kill 0.915; both are carried to Brawl and Commander, where
  counterspells are far more common and we have no data (Playgroup's aggregates cannot show
  it: its "cast" and "reached battlefield" counts are equal on every non-commander page). The
  "nothing gained" share varies a little by type on limited (instants 0.059 against sorceries
  0.026; Auras 0.064 against creatures 0.022; draw-several spells at mana value 5+ higher).
  Dan's view: probably not worth modelling per card; another reason to want real Brawl or
  Commander play data. Don't model a per-card counter rate from limited.
- **The use-rate table stays one table; the split by kind was tested and not built**
  (2026-12-02; E36, `~/mtg/tuner-work/cause-graph/e36-use-grid-by-kind.md`, re-derived in
  `drafts/review-e36.md`). In sample, the 104 activated abilities that gain cards are used
  1.24 times as often as a table refitted without them predicts (interval 1.09 to 1.42; by
  cost row 0.80 / 1.34 / 1.13 / 1.65), and other kinds differ both ways (damage 1.43, token
  makers 1.40, pump 0.83, selection 0.83). Fitted on half the sets and scored on the other
  half, neither a table per group nor a ratio per cost row predicts detectably better than
  the pooled table, in either direction; cards within a kind differ about four times more
  than sets do. Dan's ruling: keep one table. Don't re-suggest a split by kind on these
  twenty-six sets; what would reopen it is more sets, or a per-card feature (what the
  ability costs beside mana, whether it needs a target) that predicts on held-out sets.
- **An ability's use on the turn its card arrives: looked at, nothing shown, closed**
  (2026-12-02; E38, `~/mtg/tuner-work/cause-graph/e38-uses-per-seen-copy.md`, re-derived in
  `drafts/review-e38.md`; plan and its two checks beside them). The figure that opened it
  (0.357 of arrival turns with a use against the table's 0.216 at cost 1) reproduces but is
  mostly Equip, which no number prices. For the 96 card-sets whose ability the tuner prices
  with the use-rate table, measured uses per seen copy over the tuner's read 1.13 (0.97 to
  1.32) over a card's whole stay, the two halves of the sets on opposite sides of 1 (about
  1.0 and 1.4), and nothing is shown on the arrival turn or on later turns; the run could
  only have located a difference of about 1.7 times (2.2 on the arrival turn). Dan's ruling:
  close the slice, build nothing. Don't re-suggest an arrival-turn table. What it left:
  (a) *abilities costing 4 or more mana look under-read on later turns*: 12 of 12 card-sets
  above 1, about 2.6 times in one half (3 card-sets) and 5.3 in the other (9); the table's 4+
  row pools cost 4 with cost 8, and mana sinks of 5 to 8 are used on turns with 8 or more
  lands (Fall of Cair Andros, Biomechan Engineer). Found after the fact: it needs a planned,
  held-out measurement with a population stated first before anything changes.
  (b) *Turns on which the ability could not be used are over-read*: the table is a share of
  turns with an opportunity and the tuner applies it to every turn out (0.072 measured
  against 0.203 read on those turns, about a tenth of turns out, worth about 0.04 uses per
  seen copy). (c) *Two card misreads in `bodies`*, both fixed by slice 2a (ADR-0070's
  amendment "how often and when"): an ability that works only from the graveyard
  (Dauntless Cathar, Fanatic of Rhonas, Honored Hydra) and an ability whose own effect
  sacrifices its card (Pinnacle Starcage) no longer repeat.
  (d) Not covered by the run: the 109 removal card-sets the conservative rule counts once,
  one-shot activated uses, hasty creatures and flash permanents, which is where the arrival
  turn matters most. Why the held half runs higher is not explained.
- **Measurement tooling notes** (2026-12-02). `e28_measure.py` 476-478 passes a bool as the
  count, so E28's `arrival` section reports mean uses of 1.0 (true 1.03 to 1.45); nothing
  reads that field, so no number is wrong, but fix it before anything does. `facts_e28.py`'s path exceeds 6 GB on BLB and
  OTJ (its unnests sit outside DuckDB's limit); the per-ability rows are saved
  (`impact/e35b2/e28.SET.parquet`), so a refit does not need it. `facts_card_groups.py` files
  114 nameless ids as "Locust Spray" (`by_name("")`); no cast carries them (TRAPS.md).
- **MTGO bot game logs: parked** (2026-12-01). The PDBot league logs (Penny Dreadful and
  other MTGO games, text game logs with every play) would be 60-card constructed replay data,
  but the host's robots.txt disallows everything; a three-log probe is in
  `~/mtg/tuner-work/cause-graph/external/pdbot-probe/`. No bulk reading without the
  operator's and Dan's permission (Dan's ruling).
- **What the stay-per-copy slice left** (2026-12-01, ADR-0070's amendment "the stay per copy";
  E32's review, `~/mtg/tuner-work/cause-graph/drafts/review-e32.md` finding 3 and section E;
  every figure own turns in play per seen copy on limited). (a) *Mana creatures' curve*
  (`survives_mana_creature`, `rock_stay.py`) was measured on 27 mostly cheap cards over six sets
  and is applied at every mana value: one-mana mana creatures (Llanowar Elves, Gene Pollinator)
  read 12% short in play (3.847 against 4.380 measured) and 18% short at the start of a turn,
  the mana a dork gives (2.945 against 3.587), while four-mana ones read long (2.645 against
  1.841). (b) *Rocks' arrival row*: a rock reads the other-permanent row, but rocks are cast
  more: at mana value 3 by 0.825 of seen copies against the row's 0.686 (rocks of mana value 0
  to 2 read right only because two errors offset). (c) *Rooms*: the tuner reads a Room at its
  printed value, both doors summed (`printed_value` = `cmc`), though each door is cast for its
  own cost; E32 and the stay table leave DSK's 23 Rooms out (at their printed value they would
  read 3.2 to 4.5 turns, in cells measured at 1.40 to 1.76). (d) *"Other permanent" is one stay
  row over kinds that stay about twofold differently* (`drafts/review-stay.md` finding 2,
  `impact/review-stay/rs_kinds.py`): per-copy stay at k = 3, FDN mana value 0 / 1, Auras 0.452
  against Equipment 0.958 and enchantments 0.938; BLB's Food-like artifacts 0.242; other 0 / 1 is
  33% Auras, 29% artifacts, 24% Equipment. A non-creature card moves with its row's mix, not with
  what it is: Wild Growth and Utopia Sprawl's mana -16% (an Aura on a land stays as long as its
  land), Hermetic Study -3.4%, Goblin Bombardment -3.0%, Rod of Ruin +3.7%, Sword of Fire and Ice
  +3.5%; neither the old row nor the new one is right for a kind that stays. Held out (standing
  check a2h; `drafts/stay-table/a2h_compare.py`, `a2h-compare.txt`), the stay per copy fails
  other mana value 3 (median measured / composed 1.067; main's stay 1.099, also FAIL) and 5 (1.064,
  where main's passed at 0.981): with Auras left out of the fit and the test, 5 passes (1.049) and 3
  does not (1.071), so the kind mix explains part and something else remains at 3. Both are the
  standing checks' known failures until 2026-12-01, when the check's band was sized to each
  cell's sampling error and both passed as noise (the check cannot see a 5 to 15% fault in an
  `other` cell). A stay by kind of non-creature permanent
  needs its own plan. (e) *Tokens* still read E29's stay by class (the id,
  pooled over mana value), the fault the slice fixed for cards: a token's stay per copy needs its
  own measurement (tokens of one kind share an id in the fact tables). (f) *The stay is keyed by
  `start`*, the later of the card's mana value and its ability's mana (and the mana number's
  `hosted` / `delay`), not the copy's own mana value, so a cheap creature with a costly ability
  reads a bigger creature's stay, 6 to 11% short: Nin, the Pain Artist 0.4472 where its own mana
  value gives 0.5405 (0.5230 before the slice), Plaguebearer 0.3415 against 0.3663; 17 card
  numbers (`review-stay/rs_keyed.py`); an X card read on its X (Orochi Hatchery) is arguably
  right. Dan's decision; nothing changed until then. (g) *Lands* in the removal and bodies numbers
  (`stays_as`'s `other_land`) read the other-permanent arrival row and E29's other stay, not a
  land's own. (h) *A creature of mana value 0* reads mana value 1's row, carried (no copies in the
  table's population). (i) *Two early-cast cells are implausible*, at about 4e-5 of an arrival:
  creature mana value 2 cast on own turn 1 (0.12 in play at k = 0) and 3 on own turn 1 (0.028,
  463 copies).
- **What the kill-level slice's review left** (2026-12-01,
  `~/mtg/tuner-work/cause-graph/drafts/review-kill-level.md`, "Verification of the fix"; none
  blocked the merge). (a) A removal PERMANENT reads the "other permanent" arrival row, which
  was measured on permanents that are not removal, so Grasp of Fate reads 0.738 on limited
  against Murder's 0.725 though both take the level per use: a removal permanent's arrival
  needs its own measurement, with a plan. (b) Vraska the Unseen's best link is her +1, a
  trigger the attacker sets off, yet it takes the kill level as a timed one-shot. (c) Spirit
  Flare, a conditional bite, skips the 0.96 fight-and-bite share. (d) An edict takes no level;
  ten edict spells remove 0.950 opposing creatures a cast on the caster's own turn with no
  attack (41,619 casts, from E31's outputs), about 1.04 of the kill level, so 1.0 stands; a
  measured edict level would need its own plan.
- **Two lookups still treat a name the bulk holds only as an object as a card** (2026-12-10,
  left by the fix round that keeps such a name from Scryfall in deck hydration,
  `scryfall-lookup` and `rulings-lookup`: `CardPool.object_only`, a meld result, a Dungeon or
  an Emblem). `price-check` passes `lookup_single` a bare name index, so a deck naming a meld
  result still asks Scryfall for it (offline, a USD price-check of such a deck stops whole,
  as "could not reach Scryfall ... run `download-mtgjson`", though the bulk is there;
  passing `pool=` alone would not settle it, since a priceless object record still reaches
  `_api_price_lookup`). `build-deck`'s
  adds pass a bulk path, so an add naming one now gets the pool's object record and joins
  the new deck, as it did before meld results left `by_name`. And a deck read back from its
  sidecar warns of the name only as "not found in the card data": the line saying what it
  is prints on the join that writes the sidecar. Two more from the round's verification
  (`~/mtg/tuner-work/cause-graph/drafts/verify-meld-results-fix1.md`): `resolve_object` is an
  exact-key lookup where `by_name` folds case and accents, so a result's name typed in
  another case misses the guard and is fetched; and on the first join a deck CLI prints
  both the line saying what the name is and the generic "not found in the card data",
  which is untrue of a name the bulk holds.
- **An aftermath card's second half is never read** (same verification). Phase's card-data
  holds only the first half of the 27 aftermath cards (Dusk // Dawn, Rags // Riches, Heaven //
  Earth) and of Fast // Furious, so the second half's links (Earth's sweep) reach no number, no
  lane and no label, and `DeathLink.faces` reads those cards as one-faced. Check whether the
  current phase pin still drops them, report upstream by the usual bar if so, and recover the
  halves in the correction layer with a retirement canary.
- **What the last check of the measured-values block left** (2026-12-01, the ninth check in
  `~/mtg/tuner-work/cause-graph/drafts/review-build-measured-3.md`; none blocked the merge).
  (a) Grandeur's second copy reads 0.029, the share of games that see two copies given only
  that the deck runs the card; the number reads grandeur on games where the first copy is seen,
  so the figure is P(two seen | one seen), about 0.063 for an uncommon, and
  `impact/second_copy.py`'s Skoa row lacks its `deck >= 1` filter. Both are upper bounds: seeing
  two copies is not holding one while the other is out. (b) The one-use-a-turn cap for a cost
  with {T} (`other_cost_tap`, CR 107.5) wrongly limits a card that untaps itself (Blasting
  Station, Goblin Sharpshooter: about 13% low). (c) Vona's life supply is pooled across arrival
  turns, which are different games: 0.459 in Commander against 0.433 by hand (6% high); cap
  each arrival by its own life.
- **The impact block, in flight** (the findings' "The second round of decisions",
  2026-11-28). Done: 1 the rules-side check for death links, 2 the interim death pages,
  3 Competitive Brawl without role rows, and of 4 the "leaves the battlefield" read with
  the removal and sweep labels (`links/labels.py`, read by nothing yet). Next: 5 the
  impact number, which gives the template rows' strict labels their condition; the rest
  of 4 (the dies lanes as labels: the sacrifice-outlet lane done 2026-11-29, the edict
  lane 2026-12-11, its walk held); 6 mana, object links and the remaining
  events; 7 template rows in events. Delete this entry when the block closes.
- **What the review of the read fixes left** (2026-11-30, `scratchpad rev29`): the "at most 3
  permanents kept" test for a Razia's Purification-style effect counts kept permanents and
  kept lands alike (Disciple of Caelus Nin keeps five permanents and still costs most players
  four or more lands); Hall of Gemstone changes what lands make every upkeep, the same shape
  that let Vorinclex, Voice of Hunger in, and is parked; neither `mana_only` nor
  `taps_itself_entering` checks a `Moved` replacement's destination, and
  `_watched_land_denial` ignores its trigger's event and zone (no card affected today); no
  Zirda companion test holds a Station card.
- **Mass land denial vs Moxfield's list, the single cards left** (2026-11-30, after the
  ultimate rule and four shapes landed; ADR-0030's amendment). The key over every
  Commander-legal card against the 74 names read off
  <https://moxfield.com/commanderbrackets/masslanddenial> (74 cards, the complete list,
  re-read on 2026-11-30). On the list, not keyed,
  each one card: Cleansing ("for each land, destroy that land unless any player pays 1
  life": typed as a repeated `Destroy` with an `unless_pay` any player can pay — arguably
  not "regularly", every land saved for 1 life); Disciple of Caelus Nin (an untyped
  `PhaseOut` of all other permanents, and "Permanents can't phase in" parked); Hall of
  Gemstone (its mana change parked, `unrecognized_clause_head`); Sway of the Stars (the
  shuffle of all permanents parked); Gilt-Leaf Archdruid (gains control of all lands
  target player controls: no verb of the definition, behind tapping seven Druids); Land
  Equilibrium (stops a land drop, destroys none); Wake of Destruction ("all other lands
  with the same name": excluded by design as narrower than lands as a class, though a
  basic's name is in effect a basic-type hoser, like Boil which counts); Break the Ice
  (overloaded, only snow lands and lands that could make {C}: the key is right to leave it).
  Keyed, not on the list: Stench of Evil ("destroy all Plains": the key is right by the
  definition and consistent with Boil, which the list holds); Mist of Stagnation (a
  Stasis-like lock that untaps one permanent per graveyard card: defensible); Din of the
  Fireherd (lands sacrificed per red creature you control, a growing count: borderline);
  Sands of Time (the key is WRONG: its upkeep trigger untaps every tapped land, parked as
  `unbound_subject`, so lands are not kept tapped — a veto row once the untap is read);
  Balance and Upheaval (banned in Commander, right by the definition). Kept out by a stated
  call: Limited Resources, Natural Balance (five lands kept), Planetary Annihilation
  (six): `reads._KEEPS_A_FEW` is three.
- **Tapped-land reads, the single cards left** (2026-11-30, the pool scan after the
  Station / modal DFC / starting-player / bond-land / mana-rider fixes; 167 lands read as
  tapped mana-only). Fetching Garden (Alchemy): "enters tapped if it was played from your
  hand", the condition dropped and the land read as always tapped (a land is played from
  the hand nearly always). Captivating Crossroads and the starting-player lands read as
  tapped for an automatic add (`enters_untapped` takes a `WasStartingPlayer` condition as
  unmet); whether to admit them (tapped in a few early turns of the games you start) is a
  call for Dan. Snow duals and Gates stay tapped mana-only: their types are plan reasons
  only through a main lane or a need (`keep`).
- **The fixing pass stops short of a second-worst colour** (2026-11-30, the fourth verification,
  `scratchpad rev26`): once no swap lowers the WORST colour, a colour with lands to spare may not
  be pushed past the line for the second-worst one. A 60-card deck with 14 Plains at $0 ends white
  0.19 / blue 0.44 / black 0.57 and refuses one more Plains for an Island (deck number down 0.010)
  that a careful player would take. Left as the cautious reading after four rounds in which each
  looser rule let the search game the average; revisit with a rule that orders colours, not a cap.
- **The colour-screw measure and the fixing pass (E22, ADR-0071, 2026-11-30;
  `~/mtg/tuner-work/cause-graph/e22-colour-screw.md`): the line is 0.15 (Dan) and the tuner
  swaps fixing lands past it; open calls for Dan:** `NONLAND_CAST_SHARE` (0.8, stated); the
  pass's stated step (0.002, also its tie: the cheapest within a step of the best drop), share
  (a fifth of the swaps) and adds re-scored against the other cuts (4); `MAX_LAND_HARM` 1 (the
  most life a land's mana may cost a use to be an automatic add: Tarnished Citadel's 3 out, the
  pain lands, City of Brass and Mana Confluence in; a shock land's 2 life on entry is not
  counted) and the near-tie order (every swap reaching the line a tie; no drawback, then a pain
  land or a fetch, then untapped with no condition, then free, then price — the last three
  orders only within `FIXING_PRICE_TIE` 25 cents, and the price ladder of dry runs); the colour
  rule (a colour may rise past 0.002 only if it ends at or under the line or below the colour
  the swap helps); when a conditional "enters tapped" or "activate only if" counts as met
  (`card_classify.LAND_TYPE_SHARE` a third, `REVEAL_SHARE` an eighth, `COUNT_CONDITION_MAX` 2
  with half the lands, fast lands and Starting Town always); River of Tears read as black;
  a land whose tapping gives an opponent something never added; a Pathway is read as a dual
  (one source of either colour a copy), its colour chosen once when played being sequencing the
  measure does not model (ordered after a true dual within the price tie); a card that grants land
  types or makes every land a type (Dryad of the Ilysian Grove, Urborg, Yavimaya) is read as
  always in play (`DeckLands.granted_land_types`), so one Dryad in Atraxa makes every Tainted
  and check land read as always active (Tainted Wood was added on that read); the 25-cent tie
  is a note for the owner: Mardu at $20 took Caves of Koilos ($0.33, a pain land) over
  Concealed Courtyard ($1.16, no drawback), as stated; a five-colour deck's
  pass takes about 245 measures and 11 s (cache them per deck if that is too slow); the
  protection reads no lane for some utility lands that
  plainly serve a deck, so the fixing pass may cut them (`~/mtg/tuner-work/cause-graph/impact/
  fixing-cut-protection.txt`: Kessig Wolf Run under Kaust, whose main lane is face-down, not
  combat; Command Beacon under Teval; Ash Barrens, whose basic landcycling the colour read does
  not count as fixing);
  Fabled Passage read as a tapped land; whether the passes should rank adds by the drop in the
  deck's colour screw; whether the fixing pass should run in Competitive Brawl (it does: it is
  about lands, not roles). Stated readings to rule on: an "Activate only if you control a
  [type]" holds when the deck runs the type; a chosen colour (a Thriving land, Utopia Sprawl) is
  the deck's most-demanded other colour; Exotic Orchard any colour in the measure (never an
  automatic add: its colours are its opponents' lands'); Bloom Tender and Plaza of
  Heroes the colours of the deck's (legendary) permanents; a filter (Prophetic Prism) a source of
  its colours; the fetches' shared supply pooled over all of them. Limits kept: snow pips,
  alternative costs, mulligans, Treasures, tapped lands (tempo, not colour); Commander's own line
  is not measured. Delete this entry when Dan rules.
  - **Reads still approximate (E22's second review, 2026-11-30).** A condition other than a
    land type is read as holding in the measure: Mirrex's any colour only the turn it enters,
    Spire of Industry's with no artifact. The passes never add such a land: an automatic add's
    colour must come from a mana ability costing only {T} (and at most 1 life a use) with no
    other condition, on a land whose text is all read (fixed 2026-11-30: Aether Hub's energy,
    Tarnished Citadel's 3 damage,
    Archaeological Dig's sacrifice, Corrupted Crossroads' parked devoid restriction, Rainbow
    Vale, Paliano, the High City's parked draft colours, Lotus Vale's two lands, Forsaken
    City's untap; Riftstone Portal's graveyard-only grant fixed at the read for the measure too).
    Single cards: Deathrite Shaman needs a land card in a graveyard; Lotus Cobra is a source on
    each land drop, read as none; Calciform Pools needs stored counters.
- **The impact block's next pieces, in the order Dan set** (third grilling, 2026-11-28;
  done so far: impact-ordered death, sacrifice and leaves pages, the removal row in
  Commander, a commander's toughness statics, the Competitive Brawl slot rule, how
  narrow a filter is, the board-wipe row at a line of two creatures):
  splitting the `conditional` flag into real conditions and filters (Fatal Push's
  mana-value clause is typed as a condition); the lanes as labels with
  their hand code deleted (the sacrifice-outlet lane done 2026-11-29, the edict lane
  2026-12-11; then removal, wipes, blink); the mana number and the ramp row (net mana, not lands, main-phase mana); the
  other rows in events. Done since: a board and row lines for each format with one, and
  the removal row as a floor in events.
- **What the reviews of the impact block left** (2026-11-29; the lists are
  `~/mtg/tuner-work/cause-graph/drafts/review-resample-3.md` and the files beside it).
  Repeatable removal that still counts once, a sacrifice or tap cost naming a type or an
  unpriced shape: Tar Pitcher, Catapult Squad, Ghirapur Aether Grid, Sigil of Sleep, Silumgar,
  Arcbound Condor, Thornbite Staff, Kusari-Gama, Gimli's Reckless Might, Hobgoblin Bandit Lord,
  Profane Procession, Immard, Dismiss into Dream. Not modelled: Commander's and Brawl's other-permanent survival (limited's, stated:
  the engine dumps carry no arrivals for them; their creature rate is measured, E20); Wall of Nets, a defender, takes the rate of a
  creature that blocks or is blocked where it only blocks (the link does not say the card has
  defender); the engine's creature leave rate is a range (0.21 to 0.29 in Commander), since the
  dumps carry no identity: a dump with object ids would settle it. Stated numbers awaiting a measurement or Dan's word
  (the rest were measured or decided on 2026-11-30: ADR-0070's amendment "the stated values,
  measured"): an unread condition at 0.5, a creature with a named counter the card does not
  place itself 0.2, a victim-picked sacrifice a creature 0.25, Commander's cards seen and its
  floor, Commander's and Brawl's life reserve (half the starting life: no winners' life is
  measured there). The read: Din of the Fireherd's land edict, March of the Machines' static,
  Mjölnir (a recovery misread), Moment of Reckoning's four modes, Mageta's dropped "except",
  Release's list typed as a choice, Chandra, Fire of Kaladesh's ping (a card that transforms
  counts once). (Granted firebending, Tundra Tank's, and Grilka's stolen creature are read
  since ADR-0070's amendment "before the ramp lanes become labels: three small link gaps".)
- **The card family's links: what they do not read yet** (2026-12-01; ADR-0070's amendment
  "the card family's links"; the census and the differences against the `card_draw` role
  are `~/mtg/tuner-work/cause-graph/families/draw-differences.md`). No number, row or
  search reads the links; the shapes below are gaps, each a generic shape:
  - **The unread effects** (`links.draws.UNREAD_DRAW_EFFECTS`): a draw in a clause phase
    left unparsed (`Unimplemented`; 76 members of today's `card_draw` role, read by it through the recovery stage's text reading); a draw of yours given up to
    the Words cycle (`CreateDrawReplacement`); copies and token copies of a card that draws,
    a copied draw spell, epic; control of a permanent that draws, and abilities gained from
    another permanent; dungeon rooms and the initiative's rooms that draw or scry; the
    Ring's loot once it has tempted you twice (CR 701.54c); the digital-only heist and
    perpetual instructions (a seek, a conjure and a draft into a hand are read since ADR-0070's
    amendment "the digital draws"); cascade's and ripple's own effect tags
    (phase emits neither; the cascade keyword is read off the card).
  - **The digital draws: what the slice left** (ADR-0070's amendment "the digital draws";
    its census `~/mtg/tuner-work/cause-graph/impact/digital-draws/plan/`): (1) several seeks
    followed by a put of "one of them" read every seek it follows as moved (Song of Seasons:
    0 cards, 1 by the text), and a put under a condition reads as always (Traverse Valley's
    kicked put); (2) a drafted or sought card exiled and then playable has no play link
    (Arms Scavenger, Kayla's Kindling, Tibalt, Wicked Tormentor, Ghitu Embercoiler, Kardum,
    Patron of Flames, Signature Spells: `_play_link` does not follow a digital instruction's
    exile); (3) phase types Kami of Bamboo Groves' channel cost "Discard Kami of Bamboo
    Groves" as a discard of one card with no filter, so the number takes a hand card for it
    (1.25 cards a use where the card gives 2): a correction-layer row, after checking every
    channel card's cost leaf; (4) Bind to Secrecy's conjure mode and its conditional draft are
    two units under one `spell` key, read as the better of them, not both (the shared summing
    rule's reading of a spell split into units); (5) Chaos Balor's "Target player discards all
    the cards in their hand, then seeks that many nonland cards" types the seek's count as one:
    the seek is read UNSIZED with a word (the parse has no "that many"); (6) the Heist and the
    conjures into a library stay unread (decision 70); (7) "This ability triggers only once"
    (phase's `OncePerGame` constraint) is read only by the digital gains: a printed draw under
    it and every other family's trigger still read repeating (`reads.triggers_only_once` is the
    read to extend); (8) a drafted card exiled and playable this turn reads no card gained,
    known low against the temporary card's half-card reading; (9) Settle the Wilds' first seek
    (a basic land onto the battlefield) is counted by no number while the card reads covered
    by its second seek; (10) a conjure of several entries into a hand has no played card to
    test; (11) Perilous Iteration's "Discard those cards at the beginning of your next turn's
    end step" is parked as an `Unimplemented` clause: the tree has no delayed discard, so the
    two cards read whole (1.49, known high); "your next turn's end step" would read the
    impulse share as a floor once typed; Phyrexian Harvester's "your next end step"
    (`AtNextPhaseForPlayer`) is such a longer window already typed, read at the plain half with
    no word, and its "seek that many" is typed as one card (known low); (12) a once-only
    trigger on a rated event (double team's attack) reads its first event as sure
    (`impact.use_turns` -> `once_after`): it should read the chance of its first event and never
    more than its repeating reading (shared machinery, its own slice; three unplayed cards read
    higher once than repeating); (13) Hamza, Might of the Yathan's "manifest it" is parked, so
    its sought card reads kept (0.433, known high): a tree correction; (14) Sapphire
    Collector's "your second noncreature spell in a turn" is dropped by the tree (known high).
  - **An aftermath card's second half has no tree** in phase's card-data (Commit // Memory,
    Farm // Market, Leave // Chance, Mouth // Feed, Spring // Mind: their halves draw). The
    role counts them through its `card-draw` preset (its IR walk sees no draw either); the
    links have no tree to read. `test_an_aftermath_half_has_no_tree` fails once phase types
    the half.
  - **A play from exile of cards taken from a hand or a graveyard** (Elder Brain's "You may
    play lands and cast spells from among the exiled cards"): the play read follows only
    cards exiled off a library. A play from a graveyard is no part of the family (the
    brief's ruling).
  - **An exchange of cards in hand with the top of the library** (Scroll Rack): selection,
    with cards returned, read by no route.
  - **A return to hand of the card a trigger names with no zone** (Tamiyo, the Moon Sage's
    emblem: "whenever a card is put into your graveyard from anywhere, you may return it to
    your hand"): an "it" with no zone on its filter is not read as a move to hand.
  - **"Repeat this process"** (Firemind's Foresight's three searches) reads as one search.
  - **A granted ability's "that player"** reads the static unit's own trigger, not the
    granted trigger's, so its side is `either`; a combat-damage trigger's "that player"
    (Ragavan, Nimble Pilferer's library; Shocker's draw) is `either` too (the damaged
    player: the parse names no side).
  - **The countered-spell consolations** (Vex, Glen Elendra Guardian, Test of Talents:
    "That spell's controller may draw a card") read `target_side: any` and sit in the
    own-target view (counter your own spell for a card); almost never played, kept as
    the rules allow.
  - **`links.draws.UNREAD_SHAPES`**: a reveal-until with nothing after it (phase's default
    kept-in-hand: Kaboom!, Chaos Mutation, Chaotic Transformation read as a card to hand);
    a chooser typed as
    the controller where the text names an opponent (Intuition, The Celestial Toymaker).
  - **Links whose side is unknown (`either`, 8 at d6d99798+)**: a player back-reference
    (`ParentTarget`) the read does not trace to the player an earlier clause named (Head
    Games, Jester's Mask, Ashnod's Cylix, Careful Consideration's second mode,
    Breathstealer's Crypt); the damaged player of a combat-damage trigger (Shocker, Barbed
    Shocker); an enchanted player's investigate (Overencumbered, really theirs).
  - **Murmurs from Beyond** is 2 to hand and 1 filtered; phase types it like Steam Augury's
    pile, so it reads the smaller half, one card (LOW).
  - **Midnight Clock**'s draw of seven reads `repeatable` though the same ability exiles
    the card.
  - **Opposition Agent**'s play of the cards it exiles while you control their searches is
    unread.
  - **Martyr's Cry** ("For each creature exiled this way, its controller draws a card") sits
    in the own-target view; it is closer to symmetric than aimed.
  - **Fatal Lore**'s "destroy up to two target creatures that player controls. That player
    draws up to three cards" is an opponent's (an opponent chooses the mode), but the
    destroy is an unparsed clause, so the draw's object names no side: `target_side: any`,
    in the own-target view.
  - **A set-aside card's owner** past the same ability's own exile (Paranormal Analyst's
    "a card you put into your graveyard this way") reads `chosen`.
  - **"An opponent draws"** that phase types with no side (Baleful Mastery) reads as a
    player the controller picks.
  - **Expressive Iteration's dig** counts its exiled card among the filtered ones, and the
    play link takes its amount off the dig's kept count.
- **The mana number** (2026-11-30; the third review is
  `~/mtg/tuner-work/cause-graph/drafts/review-mana-number-3.md`, the scan beside it).
  Single-card or single-shape oddities: "put one onto the battlefield and the other into your
  hand" read as both onto the battlefield (Viewpoint Synchronization 16.39, about 10.9: a
  phase misparse; Flourishing Bloom-Kin 16.87, about 5, its turn-face-up trigger also dated at
  the cast); a one-shot that has to wait dated at the cast (Khalni Heart Expedition's three
  quest counters, There and Back Again's Smaug counted from the Saga's cast); a card's own text
  ending its time with you (City of Traitors, Coveted Jewel, Teferi's Isle's phasing); Season
  of the Bold's mode chosen five times counted once; Bucknard's Everfull Purse's d4 taken as 1,
  then wiped out by its {1}; Ventifact Bottle's first-main-phase mana halved as a condition ("if this has a charge counter on it") its own ability meets. The rock curve rests on 14 cards (survival at five turns runs 0.58
  to 0.91 by set; Chromatic Lantern dominates).
- **What the eighth review of the measured values left** (2026-12-01, ADR-0070's amendment "the
  eighth review's fixes"; none to be built before the merge):
  - **Repeatable triggers and statics are the largest error left in the removal number.** 626
    Commander-legal cards have one as their best removal link, about 505 of them count toward
    Commander's removal row, and about 400 of those sit in kinds read 2 to 30 times their
    measure (opposing creatures removed a round out, measured against now): attacks 0.058
    against 0.154; cast a spell 0.036 against 0.254; becomes blocked 0.001 against 0.076; damage
    received 0.014 against 0.218; Rooms (unlock a door) 0.009 against 0.269. Step, dies and
    face-up triggers read about right. Source `~/mtg/tuner-work/cause-graph/impact/repeat_compare_v3.py`,
    `repeat-compare-v3.txt` (over `repeat_kills_v3.py`'s `repeat-v3-SET.json`, 26 sets).
  - **A creature's repeatable {T}-only kill has no measured use rate.** None of the 26 sets holds
    one (the review's scan of E28's card files), so Visara the Dreadful, Royal Assassin and
    Masticore rest on a rate pooled from pumps, draws, equip and crew; ADR-0070's table marks the
    use rate as carried for removal.
  - **The mana number reads over real play per seen copy**: rocks 2.3 times measured, mana
    creatures 2.2, land ramp 1.9, Treasure makers 1.4, a one-shot's mana 1.5
    (`mana_compare_v2.py`, `mana-compare-now.txt`). Unspent mana explains the permanents (the
    measured extra spending is 0.18 to 0.53 of their mana in the first turns after the cast),
    not the one-shots.
  - **Delve is not a cheaper cast turn**: Murderous Cut reads the 5-mana removal row.
  - **A creature with a removal enters trigger is held about 0.6 turns longer** than other
    creatures (E29 v1.2: 1.41 / 1.53 / 1.15 turns at mana value 2 / 3 / 4 against 0.80 / 0.86 /
    0.79); it reads its creature's row.
- **What the measured kill level leaves** (2026-12-01, ADR-0070's amendment "the measured
  level of a timed kill"; dumps and scripts in `~/mtg/tuner-work/cause-graph/drafts/kill-level/`).
  The level 0.915 is carried to every timed single-target removal, and the removal line holds
  where it was (Dan's rulings A and B). For the owner: a fight or bite by the card's own enters
  trigger keeps 1.0 / 0.867 with no level, so it now reads up to 1.09 of a levelled kill spell
  (Atzocan Archer, Yoshimaru, Scrappy Stray cross the plain kill spell); a fight or bite spell
  read on main's share (a combat narrowing or a stated default: Dissension in the Ranks, Rivals'
  Duel, Mutiny, Breaking of the Fellowship) takes the level but not the fight share; sweeps,
  edicts, conditional kills and repeatable uses take none, so against the levelled plain kill
  spell more of them read above it (limited: edicts 86 to 117, repeatable 28 to 44, sweeps 470
  to 484). **"Damage to itself" reads as a plain kill**: "Target creature deals damage to itself
  equal to its power" kills only a creature whose power is at least its toughness, a share the
  board does not carry (`power_at_most` and `toughness_at_most` are separate tables), so these
  read as a timed kill of no fixed size (`unsized` 1.0), an over-read: Cut Propulsion, Inner
  Struggle, Justice Strike, Kiku's Shadow, Repentance, Wisecrack, Wrack with Madness (spells),
  Kiku, Night's Flower, Asmoranomardicadaistinaculdacar (abilities), and Goblin Bangchuckers,
  Goblin Kaboomist, Stuffy Doll, Vrondiss, Rage of Ancients (on themselves) — `deaths._bites`'
  13 cards. A measured power-at-least-toughness share of opposing creatures would fix it.
- **What the measured values left** (2026-11-30, ADR-0070's amendment "the stated values,
  measured"; diffs `~/mtg/tuner-work/cause-graph/impact/measured-values-diff-NN.txt`). Not fit
  to build, each awaiting a measurement: conditions by kind (E25 item 1: five conditional
  removal cards in six sets, one or two a kind; E31 could not measure them again, its
  condition classes failing its rule; since 2026-12-02 every condition reads E39's one pooled
  value, 0.70, ADR-0070's amendment "one value for every condition", and a split by kind is
  (b) of the entry "What one value for every condition left" above); the spent share of a mana card's mana by lag (E25 item 12 compares a mana card with
  another card of the same cost, not the share of its own mana spent; the engine's by-source
  measure, E24b, is still running); Commander's planeswalker stay (the engine's pilot never
  attacked a planeswalker in four-player games: Commander takes limited's curve); the combat
  shares in four-player games (Dan kept limited's on every board after seeing E24's, which
  measure the pilot: a real-play check is needed). For the owner: devotion's proxy (half your
  lands times the colour's share), the colours among your permanents (the deck's, else the
  card's own) and a basic type's share of a deck's lands with no deck in hand (0.6); the
  card's {T} abilities count as one use a turn between them (CR 107.5; ``deaths.ability_key``'s
  ``tap``); Commander's creature spread (E24: a mean of 2.48 yours) beside the board's E16 mean
  (2.73), which count creatures differently. Limits: the activation rates are measured mostly
  on pumps and card draw (E25 item 3), and Commander's and Brawl's are limited's shape scaled to
  an overall rate; the greatest power is printed power; a self-marking kill and its mark that
  share one {T} (Bounty Hunter) are not split; the wipe row's per-use reading keeps the stated
  share for a sweep of creatures the card marks itself; 265 Commander-legal cards still count a
  quantity no board carries one, once (cards in a graveyard, counters, artifacts you control).
  Faults found, not fixed: Clash of Elements' "Its owner may put it on top of their library. If
  they do, ~ deals 2 damage to them" phase types as a "you may" of yours and damage to the
  permanent (a misparse); Eye of Doom's "each player chooses a nonland permanent and puts a doom
  counter on it" phase types on the card itself; two residual double counts of one use, Lavamancer's
  Skill (two {T} abilities it grants the enchanted creature) and Goldspan Dragon's mana (the
  Treasure its trigger makes and the better ability it grants Treasures).
- **What the review of the measured values left** (2026-12-01; `impact/measured-values-diff-13-review.txt`,
  `impact/sum-check.txt`, the review `drafts/review-build-measured.md`). Misreads main already had
  that the sum rule now adds or sets beside each other, each to fix in the read: Eye of
  Singularity (both "same name" abilities read as an unrestricted `DestroyAll`), Vault 11: Voter's
  Dilemma ("most votes" read as a sweep, in two chapters), Tombstone Stairwell and Dual Nature
  (their own tokens read as all tokens), City of Death (the legend rule on copies that are not
  legendary), Fell Shepherd (a return from the graveyard to hand read as a bounce of all
  creatures), Coils of the Medusa ("creatures blocking" read as a sweep), Wolf Strike (its bite
  read as conditional). Rare triggers counted once at full rate, kept as the card's alternative
  best link: Kozilek's Return's graveyard trigger (3.98 in Commander when written, 2.39 since arrival; decision 1's own condition),
  Ugin's Binding, Kyoshi Island Plaza. For Dan: decision 3 (the measured activation rate) is on
  hold; the removal line is half a plain kill in Commander and 0.20 of one on the two-player
  boards (the coordinator's reading); six "each opponent sacrifices a nontoken creature" cards
  read 1.87 to 1.88 in Commander when written (1.72 / 1.66 for the first two since arrival),
  under the wipe line of two (Accursed Marauder, Chain Devil,
  Danse Macabre, In the Pale Moonlight, Sins of the Father, Susurian Dirgecraft: the nontoken
  narrowing on the measured spread, no misread); keep-N sweeps read the engine's late boards; a
  timed sweep's cast board is limited's, carried to each board as a multiple of its own mean
  (Wrath of God 4.92 to 7.98 in Commander then; 6.19 on E29 v1.2's sweep row). Dan's decisions of 2026-11-30 on the third review's
  measurements are built (ADR-0070), and the fourth review's fixes (ADR-0070's 2026-12-01
  amendment on the fourth review) and the fifth review's (ADR-0070). Still open: arrival for
  all three numbers with the use rate and the floors re-fitted (Dan's ruling of 2026-11-30; E29
  measuring; the use-rate round's seven failing tests wait on it); arrival is built (E29 v1.1, ADR-0070) with the seventh review's fixes; open: Brawl's and Commander's mana value 7+ rows are modelled (E29 v1.2; weak for cost-reduced cards, which limited casts before their lands allow); creatures with a removal enters trigger are held longer (consistent with waiting for a target: the eighth review's row above); the use rate pooled over utility abilities (Dan's ruling 3) against repeatable removal by cost class is check e's table (`repeat-compare-v3.txt`), for Dan; Make Your Move ("artifact, enchantment, or creature with power 4 or greater") drops its creature arm's narrowing (an `Or` of types takes no arm's tokens: read the creature arm's); Heart-Piercer Manticore (0.48 against 0.02 measured per seen copy) and Cleaving Skyrider (0.44 against 0.10): read by structure, the gap is play (players spend them on players); Volcanic Eruption 4.05 in Commander when written (4.23 now): its X targets need opponents' Mountains, which the board does not count (their lands x a stated basic-type share would); cheap -1/-1 sweeps read about half their measure (The Black Breath 0.51 against 1.06 when written, 0.48 now): the board's toughness shares leave tokens out, and tokens are mostly 1/1 (measure the token toughness share on the opposing boards); open from it: mana value 7+ cards with a cost reduction read the 7+ row; the castable test E29 measured is colour-blind; the engine's weak pilot check of the modelled boards; Commander and Brawl carry limited's hold (stated, a band recorded); adventure spell faces are tabled but not read (the card reads its permanent face); the standing checks e (repeat kills, ported to the loader as `repeat_kills_v3.py`), f (E21's mana comparison) and h's E18 refit have run (ADR-0070's round 17 amendment; what they left is the eighth review's row above); the floors are Dan's to re-fit (55 precons: 43 under 5 on main and now); presence covers identity narrowings (Dan's ruling), the interim stated-share rule stays for states and relations and uncovered "non-" types (67 Commander removal-row cards, `row-basis.txt`); Dead of Winter's snow count needs a deck the removal number does not take; Heart-Piercer Manticore measures 0.03 removals a cast, unexplained; M7's curve is built (Dan's ruling;
  the kinds whose s is stated are marked in the row causes); M8's order by delivery (sorcery 0.79, instant 0.72, enters 0.69 per castable
  game) are for Dan (`m7-m8.txt`); a sweep sized by an unread count takes the measured share of a
  full sweep from five cards (0.817), and the reviewer counts Arcbond, Kindle the Carnage,
  Volcanic Eruption, Dead of Winter and Tip the Scales fair as once; Time Bomb's counters are
  unread; a symmetric sweep's toll on its caster is read by no row (Duneblast above one-sided
  Overwhelming Forces: for Dan); converge reads the stated colours of the deck, else
  the card's identity (Planar Despair reads -1/-1 alone); a sweep cast by convoke, improvise, emerge or
  miracle, turned face up, cycled, or activated from the hand takes the measured mean sweep cast
  turn (6.93, `sweep-turn-check.txt`), never its own; a cascade card's cast turn is its own
  printed cost (the spell cascaded into is not read); Fire Magic reads its best tier, not the tier
  the board picks (Commander 3.05 to 4.51, limited 1.39 against 2.43 measured; since arrival
  4.28 and 1.59); Slagstorm in
  limited (`slagstorm-why.txt`: FDN, cast on turn 6.42 into 2.82 creatures, 0.93 of toughness 3
  or less, 2.30 removed per cast) read 1.43 because rule C's cast turn was early (5.79; superseded:
  rule C is gone, and on E29 v1.2's sweep row it reads 1.05) and its
  casts found smaller creatures than the board (0.93 against 0.80); a bound its player picks reads
  every creature under an upper bound and every creature with power above 0 under a lower one,
  the player's own creatures not weighed; narrowed timed kills are measured by kind (Dan's ruling,
  ADR-0070); the flyer-only figure rests on 2 cards and the several-narrowing rule (the smaller)
  on one card; removal cast only in combat that destroys or deals damage keeps main's reading:
  the kills rule cannot see it (`end-turn-check.txt`), and M6's excess of combat kills against
  matched turns (`m6-combat-kills.txt`: attacking or blocking 0.76 to 0.91 of a plain kill per
  game, attacking 0.85 to 0.91, blocking 0.36 to 0.67 by the matching) is for Dan; a card that ends the turn (Ultima) likewise, its end-of-turn snapshot stale; the cast share (0.795
  of castable games) is not built into one-shots (undecided: it would rescale the floors).
  Open from the timed rule (2026-12-01, `impact/e15-check-measured-values.txt`): the
  single-target cards' tie near 1.0 is settled by E31 (a timed single-target removal takes
  `Board.kill_level` 0.915 a cast, a fight spell or a bite spell 0.96 of it; ADR-0070's amendment "the measured level of a timed kill"); Scavenger Regent //
  Exude Toxin's omen is read as the card's sweep; phase drops "with the same name as another
  permanent" (Eye of Singularity, read as "destroy all permanents", 4.92 then, 4.10 since arrival) and "created with ~"
  (Tombstone Stairwell, Dual Nature: their own tokens read as all tokens), each an upstream
  report or a correction-layer row; the mana number's Treasure a card makes and its granted
  ability counted twice (Goldspan Dragon) is not yet in `sum-check.txt` (removal only);
  Commander's and Brawl's graveyard flow is one flat fit from turn 1 (E24 F), so a use its
  graveyard caps fires from turn 1 there (Grim Lavamancer 1.61 to 0.80, 0.52 since arrival and
  the use rate; limited's flow is by turn, and its uses come once the graveyard has filled, 1.26
  to 0.59, now 0.48): a by-turn flow for the
  engine boards.
  Not fixed: Lavamancer's Skill's two granted {T} abilities, Goldspan Dragon's Treasure read twice,
  a one-player edict taken as the caster's choice of opponent where the link cannot tell a chosen
  player from the defending one.
- **The bodies count does not follow the conservative rule** (2026-11-30, the coordinator's
  check of the removal fixes): `impact.bodies` repeats any "triggered:enters" token maker at
  the creature arrival rate without the whitelist the removal and mana numbers use, so Field of
  the Dead (a land entering, and only with seven lands of different names) counts 3.3 bodies.
  It only orders fodder within a theme page. Give `BodyLink` the same `unpriced` read.
- **Token copies the bodies read still misses** (2026-12-01, the E30 flagged-trigger pass,
  `~/mtg/tuner-work/cause-graph/impact/e30-fixes/flagged-verdicts.txt`): `bodies` now reads a
  `CopyTokenOf` that is a creature whatever it copies (253 cards gained a body link), but not
  Mardu Siegebreaker ("a copy of the exiled card": a `TrackedSet` its ETB trigger made, another
  ability), Calamity, Galloping Inferno (phase leaves the saddler choice `Unimplemented`), nor
  Ultron, Artificial Malevolence (an artifact copy made a creature by a later "if the token
  isn't a creature" `GenericEffect`). A copy that is only temporary (exiled or sacrificed at end
  of turn — Delina, Séance, Stormsplitter) counts as a body like mobilize's.
- **A late landfall card counts less than one use** (same check): repeating at the land-drop
  rate from the turn after the cast, Admonition Angel is 0.88 where counting once gave 0.97,
  and Omnath, Locus of Rage 0.66 against 1.19. That is the arithmetic of a six- or seven-drop
  with few turns left and a hand low on lands, not a fault; lands other cards put in are not
  counted, which understates landfall in a ramp deck.
- **The Commander removal floor, still a stopgap** (2026-12-03; re-derived 2026-12-18 by its
  own definition after the hold's level, 3.76 -> 2.87: ADR-0070's amendment "the hold's level
  fitted to real play"; `~/mtg/tuner-work/cause-graph/impact/floor-stopgap/`).
  `COMMANDER.removal_floor` stays a stated stopgap, the level 22 of the 55 printed precons sit
  under. Still open: limited's win-rate curve re-read at its knee on the corrected number
  (`target_refit.py`), what the precons hold then, and the row's line (half a plain kill spell,
  `Board.removal_fraction`) re-read with it; the ten real-removal cards the count-once ceiling
  took out of the row are its test cards (General Kudro of Drannith, Skirsdag Flayer, Kiku,
  Night's Flower, Hand of Justice, Rune-Brand Juggler, Broadside Bombardiers, Bloodshot
  Cyclops, Flameblast Dragon, Nefarox, Overlord of Grixis, Skarrgan Hellkite: ADR-0070's slice
  2c amendment, "Real removal a player counts on").
- **The removal floor's stated inputs** (2026-11-29, ADR-0070's fourth amendment;
  `~/mtg/tuner-work/cause-graph/e18-removal-target.md`). Commander's floor is stated (5 scaled
  from two-player play until 2026-12-03, then the precon stopgap above), the cards a Commander
  or Brawl game sees are scaled from limited's draws, and a counterspell, an Aura that neutralizes a creature in place and removal of a permanent
  that is no creature each count one removal until they have numbers. Brawl's board is 216
  engine games between nine of twenty ladder lists with a weak pilot. E15's "five limited cards
  with a removal link that measure as removing nothing" were an artifact of its per-cast rule
  (E25: corrected, only three two-faced Tarkir cards stay in the noise, Scavenger Regent among
  them). Competitive Brawl has no role rows, so no floor.
- **Competitive Brawl: an add that needs a free slot replaces the least-run card, for
  now** (Dan, 2026-11-28; shipped, the yardstick's fifth run: +0.43 ± 0.43 points with
  the lists read, from -0.27). Once the lane and signal
  system is replaced by links and impact, in Dan's words, "just pick the worst card as
  in the one with the least impact for its role (maybe also taking mana cost into
  account)".
- **The sacrifice-outlet lane is a label; its payoffs are their own key** (2026-11-29).
  `sacrifice_outlets|you|` is `links.labels.makes_you_sacrifice` over the derived
  links, the lane's hand code and its synthesis arms deleted; the "whenever you
  sacrifice" payoffs are `sacrifice_payoffs` (`pays_off_your_sacrifice`), sharing the
  one sacrifice avenue. Two ledger rows keep Plumb the Forbidden and Start // Finish;
  Ob Nixilis of the Black Oath's emblem row retired (the label reads it). The census is
  `~/mtg/tuner-work/cause-graph/families/outlet-differences.md`. Open: (the edict lane is a
  label since 2026-12-11) the readers kept on both keys (named in the census) wait on a
  ruling. Left from its reviews: `sacrifice_outlets|you|self` is still a hand walk
  (`_sacrifice_self_cost`); `links.deaths` imports `lanes._shared.sacrificing_side`, so
  the two lanes import the labels lazily (move the sacrifice-actor read out of `lanes`);
  the two halves caring about each other is two hand entries in `_tuner/metrics.py`
  (`_CARES_ALIASES`, `_HALVES_OF_ONE_THEME`) where keys bound to one spec could be read
  off `SPECS`; ten cards hold a sacrifice phase types with no subject ("sacrifice one or
  more creatures": Plumb the Forbidden, Baba Lysaga, Radiant Lotus, Emrakul's Evangel,
  Sword of the Ages, Tectonic Split, Sandstone Deadfall and three more), a shape for
  `misparsed_shapes`; Tyrannical Pitlord's "sacrifice the chosen creature" is typed as
  an "it" with nothing named.
- **The mana family's census is ready for Dan** (`~/mtg/tuner-work/cause-graph/families/mana-census.md`,
  2026-11-28; it recommends nothing). Today's ramp role holds 1,885 nonland cards. The
  strictest reading (the card's own text can put mana into its controller's pool, or a
  land onto its battlefield, beyond the land drop) agrees on 1,816; today's alone holds
  69 (40 filters that add no more mana than they ask: the role never checks net mana),
  the reading alone 205 (untapping lands 103, lands back from the graveyard 32,
  firebending 25). Firebending cannot yet be a condition on facts: the parse carries
  only the keyword's name. A measured "extra mana per card" is feasible from the 17Lands
  replays (Llanowar Elves +0.94 mana the turn after a turn-2 cast).
- **The impact number's known limits** (each a fact a link does not carry yet): how
  narrow a filter is ("tapped creature", "nonblack"); a cost that spends your own
  creatures (Goblin Bombardment's damage is bounded by what you sacrifice); a commander's
  own statics changing the board (Maha, Its Feathers Night makes every opposing creature
  toughness 1: the plan is a `Board` adjusted per commander); permanents other than
  creatures; a two-faced card's links are counted whichever face is cast (Scavenger
  Regent); a token maker's bodies
  are counted, a body-making keyword's are not; repeatable links are checked against no
  measurement yet (limited has few); Commander's boards are scaled from limited until
  the engine and Arena measurement lands (`impact/e16-commander-boards.md`).
- **Gaps in the "leaves the battlefield" read** (ADR-0070's second amendment; each a
  shape, listed with its cards in `~/mtg/tuner-work/cause-graph/families/leaves-differences.md`):
  a clause phase left unparsed is read only where the recovery stage names a creature
  (92 cards the removal lanes hold); a return to hand of an "it" (`Bounce` can also
  return a card from a graveyard, so the tree has to say the object is on the
  battlefield: Aether Membrane, Dissipation Field); removing loyalty counters outright
  (Vampire Hexmage); an emblem's abilities; a toughness set to a number. Card-level
  faults seen on the way, none fixed: Searing Rays (a recovered clause's subject),
  Justice and Sandals of Abdallah (phase's target), Lluwen, Imperfect Naturalist (no
  zone on a milled card's filter), Zealous Persecution (phase drops the -1/-1 half),
  Keldon Firebombers ("except for three" dropped), Global Ruin (reach).
- **The engine can cross-check a derived read and count its events** (E14,
  `e14-engine-probe.md`; code on `explore/cause-graph`, `experiments/cause_graph/probe_spike`).
  A 250-line program on phase's engine crate (its `test-support` builders, unchanged)
  cast 96% of 31,370 card names on a fixed board in three and a half minutes and
  recorded every typed event. It sees 2,914 of the 5,122 death-link cards it could cast,
  agrees on whose creature in 89% of those, and finds the gaps listed below with no
  table. It reports one board, not what a card can do: the hand read's other 2,208 are
  situations never set up (a cost the board cannot pay, a flyer, a step, an attack).
  Open with Dan: use it as the cross-check for every derived read and as the measuring
  device for the impact number.
- **A failed `playtest-install-phase` leaves the shared install unusable.** It checks out the
  new tag and copies the new card-data in before the patch and the build, and the old binaries
  cannot read it ("unknown variant"). Copy card-data only after the build succeeds. (The
  patch itself fits v0.133.0 since b02fa9eb; the install was rebuilt on 2026-11-28.)
- **The playtest coverage gate checks names, not support.** `_phase.coverage_report` counts a
  card as supported when its name is in card-data. Phase's own coverage export says 85.8% of
  Commander-legal cards are supported. Read `coverage-data.json`'s `supported` flag instead.
  Reported with it on 2026-11-28 and not re-checked: the gate counts an `A // B` name as
  missing, while phase resolves it through the front face.
- **`playtest-match` plays a Commander or Brawl deck under two-player Standard rules.**
  `_phase.to_phase_deck` puts the commander in `main`, and the `--matchup-files` graft builds
  its game with `GameState::new_two_player` (20 life, no command zone), so the commander is a
  library card. Phase v0.133.0 has what a fix needs: `ai-duel --commander-1v1` (two seats,
  Commander rules, picks decks by commander name from a feed) and
  `ai-commander --players 2 --deck-p0 A --deck-p1 B --games-file seeds` (a seeded batch).
  `FormatConfig::brawl()` / `historic_brawl()` exist in the engine and no binary uses them.
  `_phase.run_commander` requires exactly four decks and nothing calls it.
- **Improve the pilot (parked; Dan's decision).** Measured on 72 real FDN draft decks, 11,350
  games (`e3-engine-as-judge.md`): the engine's ranking of DIFFERENT decks is repeatable (two
  halves of the field agree, 0.79) and follows creature count (+0.49), not real results
  (groups 12.5 real points apart came out 2.2 ± 3.5 apart and out of order). Its worst deck
  was a top-tenth deck with nine instants, three of them counterspells. Phase's AI searches
  2-3 plies with at most 5 branches. Not planned; recorded so it is not rediscovered.
  When it is picked up, compare with Vellum (github.com/thurn/vellum, Apache-2.0: a search-built
  engine on phase's card data, with a ladder of paired matches; Dan, 2026-12-22).
- **The engine can rank versions of one deck (measured in limited only).** 16 FDN decks, five
  builds each by like-for-like swaps of cards with better or worse measured results, 240 games
  a build against a fixed field of twelve with shared seeds (`e7-deck-versions.md`): right
  order, best minus worst the right way in 16 of 16 decks, a real 3-point difference separable
  in 7 to 29 minutes. ADR-0043 set playtest win-rate deltas aside as the primary yardstick;
  this does not reopen that for Commander. Known hazard: swapping three noncreature spells
  for no-better creatures gained 17 and 18 engine points in two decks of sixteen, so never
  search against it.
- **On Competitive Brawl lists the engine ranks versions faintly and favours creatures**
  (`e10-brawl-versions.md`: ten lists, five builds each from the commander's own card
  results on Untapped, 240 games a build). Right order; best minus worst 6.4 ± 1.2 engine
  points, 9 of 10 lists; 0.28 ± 0.06 engine points per point of card results, so a 3-point
  gap needs 6,600 games a build (about 25 minutes instead if card results are scaled by
  E13's quarter). Five swaps that measure level: spells for creatures +3.7 ± 1.7, creatures
  for spells -6.9 ± 2.2 (down in all ten lists), one job for another +0.4 ± 1.3. The
  published lists win 7% (Teferi, Time Raveler) to 87% (Fynn, the Fangbearer) against one
  field. Use: a one-off check of a tune that keeps its creature count, read beside the
  creature count. The games ran on the isolated build's two switches (`PHASE_AI_FORMAT`,
  `PHASE_NO_FREE_MULLIGAN`), which are not in the repo's phase patch.
- **"Tuned against the starting deck" on precons says nothing a tune can be judged by**
  (`e12-precon-trial.md`: 17 held-out precons, four-player games, 40 a version, 23
  processor-hours). Tuned minus printed: -2.9 ± 2.5 points over all decks, 5 to 11 points
  of noise on one deck. The tuner cuts 2.6 creatures a deck on net, which with the entry
  above predicts about 2 of the 2.9. No relation to the guide score. Printed precons win 2%
  to 67% against each other; the last seat wins 26.9% and the first 18.8% (not reported
  upstream). Don't re-suggest as a standing scoreboard line before the pilot changes.
- **The plan measure from phase's game log is cheap and weak** (`e11-plan-measure.md`,
  `e11_plan_measure.py` on the explore branch; `PHASE_DUMP_LOG`, no engine change). On the
  Brawl builds the commander's abilities resolve 0.58 to 0.72 times a turn from the worst
  build to the best, in order, 1.4 standard errors from flat; the commander is cast earlier
  in 9 lists of 10; mana spent does not move (the pilot spends 2.5 mana a turn). On the
  precon trial it rose after the tune and did not go with winning. Not built: the fuller
  measure, counts of the events each commander need waits for. The log names the object
  whose ability resolves and not the event that set it off, so that needs the engine's
  event stream.
- **`ai-duel` at v0.133.0 can run for 20 minutes on ten games.** 17 of 1,152 jobs timed out in
  E3's run; 16 were in the five decks holding Krenko, Mob Boss. Likely the boards its ability
  builds. Not confirmed, not reported upstream.
- **Parked ideas, each with its result.** (1) Land counts from the solo simulation: within one
  land of the measured best in limited once mana is weighted by its measured per-turn worth
  (`e5-land-count.md`); the model lacks holding back and late-game sinks; the Commander land
  band is untouched. (2) An optimizer that searches for the best deck: waits on a score that
  can be searched; never the engine. (3) Card vectors built from mechanics: no signal for
  card pairs on six sets (`e6-card-vectors.md`); not before there are thirty sets.
- **Show Untapped's per-commander card results in deck-forge's Meta panel.** The block adds
  them to `arena-meta`'s output only.

**From the closing precon scoreboard (2026-11-26, N18 at e25fb0d3 against N17 at 2720444a; `~/mtg/tuner-work/w-2026-11-25/`)**

- **A reanimation bound phase drops whole is read as none** (ADR-0066).
  Reunion of the House's "total power 10 or less" is absent from its typed target,
  so the curve cap counts it as returning any creature card (UPSTREAM-KNOWN). The
  named-combo-piece guard half of this entry was measured and stays stricter
  (ADR-0066, 2026-11-27).
- **Settling up the budget the even share held back: v1 held, v2 landed** (2026-11-26).
  - *The cause.* TyranidSwarm_40K lost Cyclonic Rift as an add (traced
    2026-11-26). At Exocrine's board-wipe upgrade, three swaps from the end with
    $150.59 spent, the even share was ($233.73 − 150.59) / 3 = $27.71. Rift
    ($29.71) was past it, so Scourge of Fleets ($0.49) took the slot, and the tune
    ended $78 under budget.
  - *v1, held.* A pass that re-runs each priced-out search on the money left
    (branch `tuner-rift`, 2da5670b; the patch and README in
    `~/mtg/tuner-work/w-2026-11-26/settle-up/`). It failed the gate twice (N19,
    N22): held-out plan 416 → 415, guide adds 111 → 106, job-equivalents 39 → 40,
    spend +24%, 13 guide adds lost. Each upgrade freed a card a later search took.
    Don't re-suggest it as built.
  - *v2, landed.* `propose_swaps`' settle-up. A priced-out swap is upgraded in
    place, in swap order, to the best card ranked ahead of its add on its own
    search (`find_on_page` at the swap's stored page, never deeper) that no swap
    holds or held, paid from the money left. The Game Changer room is read
    exactly (the end state, the old add's slot given back); the counted shares
    a re-run can't replay move no way wrong: no support card or polymorph whiff
    where the old add had none, no bomb lost. A swap that filled a full job's
    slot (its own or, after a recheck repick, the slot's) is not settled, a
    settle never takes the role-fix guard's overshooting fallback, and nothing
    else moves.
  - *N27* (the confirming run of the landed code). All 55 decks, on the 25 /
    held-out / fresh sets: guide adds 124 → 128 / 111 → 110 / 49 → 51, plan
    503 → 505 / 416 → 415 / 170 → 167, job-equivalents 44 → 42 / 39 → 40 /
    18 → 17, cuts unchanged; held-out guide adds + job-equivalents 150 → 150,
    cuts 264 → 264. N26 (7a6f817d) changed 55 pairs in 41 decks, every pair
    keeping its cut; N27 matches it on 54 of 55 decks. Virtue and Valor keeps
    its Snake Umbra → Sphere Grid swap as made: the slot was a full job's, the
    recheck dropped its add and repicked, and the repick now keeps the slot's
    flag, so it is no longer settled. The first measure, N25 (a1b0bd7c): 70 pairs,
    held-out guide adds 111 → 109, job-equivalents 39 → 40, spend +24%.
  - *Dan's decisions (2026-11-26).*
    - v2 lands as a bug fix, on the gate's floors only: held-out guide adds +
      job-equivalents no worse than −5, cuts no worse than −1, review clean. The
      +10 plan line is waived because the change fixes a defect and adds no new
      policy.
    - No plan-fit rule is added. The tuner's own reads call Esper Sentinel and
      Phyrexian Altar on-plan (Morska's "drawn makers" need, Rootha's "token maker
      consumers"); the table is in `~/mtg/tuner-work/w-2026-11-26/planfit/`.
  - *The order: the largest gain first* (Dan's decision, 2026-11-27). Swap order,
    the tuner's issue priority, let one early swap take money a later, better
    upgrade would have spent: in Prismari Artistry, swap 11 (Rousing Refrain →
    Phyrexian Altar, $54) took what swap 25 would have spent on Rhystic Study. The
    settle-up now spends first on the swap whose add climbs most on its own page,
    then looks again (`SwapContext.settle_order="gain"`, the default; `"swap"`
    keeps the old order, `PRECON_SETTLE_ORDER=swap` for `misses.py`). Measured
    alone against N28 (N35): 46 pairs in 19 decks move; guide adds 128 → 126 /
    110 → 110 / 51 → 52, plan 505 → 504 / 415 → 415 / 167 → 169, floors held; a
    reading of the 19 decks was 2 better, 6 worse, 11 sideways (it hands some of
    N28's settled upgrades back to cheaper cards: Phyrexian Altar to Burnished
    Hart). Don't re-litigate the default without a new measurement.
  - *What landed together, the new baseline N36* (2026-11-27; the self-paying cap,
    the cheaper window and its reach, the exact-tie anchor, the gain order; files
    in `~/mtg/tuner-work/w-2026-11-27/`, `RUNS.md`). Main's read fixes since N28
    change no deck (N36b, main 85ff13e1 alone, is N28 on all 55). N36 against it:
    259 pairs in 40 decks; the 25 727 / 342 cuts / 121 guide adds / plan 499 /
    job 42; the held-out 20 562 / 264 / 111 / 412 / 39; the fresh 10 293 / 124 /
    49 / 170 / 17. On the held-out 20 the plan is -3 (the primary fails), guide
    adds plus job-equivalents 0 and cuts 0 (both floors hold). 238 of the 259
    pairs are the window's or the gain order's own; a reading of twenty was 4
    better, 5 worse, 11 sideways. Dan landed both on the floors, knowing each
    one's numbers.

**From ranking the upstream drafts (2026-11-25; `docs/plans/phase-upstream-issues/ranking.md`)**

- **Every workaround is vetted** (2026-11-27,
  `phase-upstream-issues/vetting-2026-11-27.md`: the 146 ledger rows and 59
  canaries no earlier pass had checked, against phase v0.134.0). 141 are already
  flagged unsupported by phase on that clause, 50 are in its census, 7 were
  ours, 3 have no game impact, one was fixed, one is a Dungeon (no record), one
  is the class of the filed phase-rs/phase #11385, and one was filed the same
  day as phase-rs/phase #11406: Bumi's Feast Lecture's earthbend return bound
  to the Food token (`LastCreated`, and `origin: Battlefield`; `filed/10`).
  Dan widened the bar that day to real engine faults too (not only the parser),
  as long as they change how a card plays and are not about our use of phase.
  Acted on the same day
  (the backlog reads block): three ledger rows retired and one trimmed where phase typed the
  clause at every tag back to v0.66.0 (`keep_n_wrath_unimplemented_choose` for
  Duneblast and Mount Doom, kept for Stick Together;
  `sac_casualty_granted_onto_other_spell`;
  `enchanted_vigilance_payoff_dropped`; `trampler_excess_damage_payoff_dropped`),
  and five tests unmarked as canaries, since they pin a shape phase intends.
  The ledger holds 195 rows and the tests 112 `retirement_canary` functions
  (counted 2026-11-27).

**From the phase v0.133.0 pin bump (2026-11-25)**

- **Phase gaps the bump found** (vetted 2026-11-25,
  `phase-upstream-issues/vetting-2026-11-25.md`: the stray subtypes are filed as
  phase-rs/phase #11360; Hive Mind, Skyline Savior and the other named cards are
  in phase's census or parked; nothing more to file):
  - *Silent misparses* (phase types it wrong): Hive Mind's "Each of those
    players may choose new targets for their copy" is a `TargetOnly` of a
    `Typed` filter with the subtype `New` (new at v0.133.0). Read past by the
    CR subtype check (`reads._SUBTYPE_WORDS` over a filter's subtypes), which
    also drops stray words phase types as subtypes on older cards: `If` (Syr
    Joshua and Syr Saxon), `Any` (Quest for Pure Flame), `Instant` (Cast
    Through Time, Pestilent Spirit, Soulfire Grand Master and three more),
    `Historic`, `Colorless`, `Multicolored`, `Face-down`, lowercase
    `artifact`. Five of them hold a real subtype the check can't keep, since
    phase wrote it inside a longer word: `Each Vehicle` (Depala, Pilot
    Exemplar), `Each Equipment` (Ekthi, Contaminator Priest), `Each Skeleton`
    (Skeletal Swarming), `Equipped Warrior` (Kor Blademaster), `Eldrazi Spawn`
    (Broodwarden: two creature types as one); `non-angel` (Skyline Savior) is a
    negation typed as a subtype.
  - *Parked clauses*: Soul Partition's "A spell cast by an opponent this way
    costs {2} more to cast" parks as `unrecognized_clause_head` (recovered by
    the `opponent_spell_tax` token, canary
    `test_parked_opponent_spell_tax_canary`), and its "for as long as that
    card remains exiled" is an `Unrecognized` duration condition. Issue 36 is
    fixed for four cards; Persecute, Mind Extraction and nine more still park
    the discard.
- **The reads block (2026-11-25, Dan's rulings; at v0.133.0 every item below was
  still misread by phase):** the three Fynn bites read as bites
  (`misparsed_shapes`' bite row over `clause_grammar.power_damage_target`, the
  dealer as phase's own bites write it); a "Choose a …" phase types as a target
  is marked as chosen on resolution (CR 115.10a: Crush Underfoot's Giant); 18
  of the 20 parked "can't be the target of [some] spells" lines are read
  (`crosswalk.targeting_shields` over `clause_grammar.targeting_shield`): a
  shield handed to another permanent is board protection, and a hexproof or
  "hexproof from" grant where it stops your opponents' spells and abilities
  (CR 702.11b, 702.11d; Spellbane Centaur reads as Tam, Mindful First-Year);
  a creature's own shield gives no signal, as a printed one doesn't (Dan's
  ruling, 2026-11-25; Lurker's conditional one included: every typed peer that
  reads `conditional_self_protection` grants itself a protective keyword); a
  granted prowess, exalted, bushido, rampage, melee or battle cry is
  `boosts_others`, one granted to a target creature with its target flag
  (ADR-0065); the where-X recovery reads a typed trigger's
  effect without its condition, one instruction per residue of a binding, and
  Magus of the Mind's elided library (impulse draw); eight parked targeting
  payoffs name their source (`crosswalk.parked_targeting_payoffs`); Penregon
  Besieged, Territorial Strike, Scour the Scene and Darigaaz's Whelp are
  corrected, each with a canary. Flanking (a shrink) is out; the
  counter keywords are read since Dan's ruling of 2026-11-27 (Settled). (Tomik's lands shield is read by the shield grammar since the
  own-target block, 2026-11-26, its ledger row retired; Wall of Shadows's "can't
  be the target of spells that can target only Walls" stays unread on purpose:
  a creature's own shield gives no signal, Dan's ruling.)
- **Mass effects phase types exactly as targeted ones** (the own-target rows,
  2026-11-26; vetted in phase's engine at v0.134.0 the same day,
  `docs/plans/phase-upstream-issues/vetting-2026-11-26.md`: the regenerate and
  phase-out forms are real bugs there, filed as phase-rs/phase #11383 (Wrap in
  Vigor regenerates only the creature you pick; Taniwha phases out one land);
  Teferi's Protection and Contractual Safeguard are NOT bugs in phase, whose
  engine special-cases them (#2907, and its own test), though the data shape
  is the same; Sunder the Gateway and Calix, Guided by Fate's untargeted
  objects are filed as #11384, Echo Chamber's "they control" as #11385; the
  rest is already in phase's census or flagged unsupported). Phase
  writes "Regenerate each creature you control" (Wrap in Vigor) as
  `{"type": "Regenerate", "target": {"type": "Typed", "type_filters":
  ["Creature"], "controller": "You"}}`, field for field the node of
  "Regenerate target creature you control" (Loxodon Hierarch Avatar); "All
  permanents you control phase out" (Teferi's Protection) as Haystack's
  "Target creature you control phases out" (`PhaseOut` on a `Typed` filter);
  "Put a counter of that kind on each other creature you control"
  (Contractual Safeguard) as a `PutChosenCounter` on one `Typed` filter, the
  shape of Aven Courier's single permanent. No `*All` variant, scope, chooser
  or `multi_target` differs: phase's engine tells a population from a target
  only by an exception list over the filter's shape (phasing: exactly "all
  permanents you control"; regenerate: none). The repo reads them by the recovery stage's
  `ConceptNode.population` mark (`recovery.mark_populations` over
  `clause_grammar.population_effects`, read by `reads.acts_on_a_group`):
  Wrap in Vigor, Wail of the Nim, Golgari Charm, Dark Dabbling, Loxodon
  Hierarch, Full Moon's Rise, Teferi's Protection, Teferi's Realm, Taniwha,
  Disciple of Caelus Nin, Contractual Safeguard (canary
  `test_population_mark_canary`). With the untargeted-object and per-opponent
  rows the eleven known wrong `own_target_spell` holders are closed (741 before
  the own-target block, 937 after). Phase v0.133.0's tracker (coverage export;
  confirmed-misparse census), for the eleven marked: Wrap in Vigor, Wail of the
  Nim, Golgari Charm, Loxodon Hierarch, Full Moon's Rise, Teferi's Protection,
  Taniwha, Contractual Safeguard `supported`, not in the census; Dark Dabbling
  (`wrong_count`, on this clause) and Teferi's Realm (`wrong_object`, citing
  the phase-out) unsupported and in it; Disciple of Caelus Nin unsupported,
  not in it. For the twelve faces the untargeted-object row rewrites (an
  object named without "target", typed as one): Awaken the Maelstrom, Bustle,
  Calix, Guided by Fate, Sunder the Gateway `supported`, not in the census;
  Flaming Gambit, Guard Dogs, Myra the Magnificent unsupported, not in it;
  Crashing Boars (`wrong_player`), The Bean (`missing_effect`), Ugin's Mastery
  (`condition_wrong`), Wormfang Crab (`missing_effect`) unsupported and in it,
  each citing the choosing clause under a different class; Crush Underfoot
  unsupported, in it only for its bite (`target_wrong`).
  Windgrace's Judgment (the per-opponent head) is unsupported, not in it.
  Recorded, not fixed: phase drops two mass phase-outs entirely — Perch
  Protection's "all permanents you control phase out" (gift) and Teferi's
  Reproach's "All nonland permanents they control phase out" leave no
  `PhaseOut` node in either record (both unsupported, neither in the census).
- **Silent misparses to report upstream** (phase types it wrong; found by the
  reads block, 2026-11-25). Each with phase v0.133.0's coverage export
  (`supported`) and whether its confirmed-misparse census lists the face. Vetted
  on 2026-11-25 (`docs/plans/phase-upstream-issues/vetting-2026-11-25.md`):
  Territorial Strike was filed as phase-rs/phase #11364; every other entry is
  already known to phase (its census or an open issue), so nothing more is to be
  filed:
  - Spirit Flare, Crush Underfoot, Thorin, Mountain-king: "it deals damage equal
    to its power to target creature" is a `DealDamage` on `ParentTarget`, the
    dealer itself, with no `damage_source`; the recipient target is dropped.
    Unsupported; all three in the census (`target_wrong`, Thorin's as
    `trigger_wrong`).
  - Thorin, Mountain-king: the reflexive "When one or more Equipment become
    attached to that creature this way, …" is flattened into an unconditional
    sub-ability of the attach. Unsupported; in the census (`trigger_wrong`).
  - Delirium: "Tap target creature that player controls" is typed `controller:
    You`, and "That creature deals damage equal to its power to the player" is
    the same `DealDamage` on `ParentTarget`, a creature, where the recipient is
    the player. Not worked around: its sub-ability carries no description for
    the bite row to read. Unsupported; in the census (`wrong_player`).
  - Garruk Relentless: "That creature deals damage equal to its power to him",
    the same `ParentTarget` where the recipient is Garruk (not worked around).
    Unsupported; not in the census.
  - Territorial Strike: "If a Dragon creature was beheld, it perpetually gets
    +2/+2" is an `ApplyPerpetual` on `ParentTarget`, the destroyed permanent, not
    the beheld Dragon (`CostPaidObject`). Reported supported; not in the census.
  - Scour the Scene: "choose a creature card in your hand or a creature you
    control" is a `ChooseFromZone` of the hand alone, the battlefield creature an
    arm of its filter. Unsupported; in the census (`wrong_zone`).
  - Crush Underfoot: "Choose a Giant creature you control" is a `TargetOnly`
    with no resolution timing, but the Giant isn't targeted (its ruling: chosen
    as the spell resolves; CR 115.10a). Unsupported (above); its census row
    names only the damage clause. Gideon's Sacrifice ("Choose a creature or
    planeswalker you control") and Clambassadors' trigger ("choose an artifact,
    creature, or land you control") are the same misparse; phase reports both
    supported and its census has neither. phase-rs/phase #10688 (open) already
    reports this root cause on Crush Underfoot, citing CR 115.10a: nothing new
    to file for any of the three (`misparsed_shapes`' untargeted-choice row
    corrects them).

**From the phase v0.131.0 pin bump (2026-11-24)**

- **Phase gaps the bump found** (vetted 2026-11-25: Danse Macabre, Veiling
  Oddity and Disorder are parked, Emergent Sequence and Battlefield Thaumaturge
  in phase's census; nothing to file; none worked around unless a canary is
  named): Danse Macabre's non-targeting "return up to two
  creature cards" carries a `multi_target` (reads `per_target_payoff|variable`);
  Emergent Sequence's "Put a +1/+1 counter on it" binds the fetched land to the
  sorcery (`test_spell_self_counter_misbinding_canary`); Veiling Oddity's
  "creatures can't be blocked this turn" parks as `broadcast_static_mode_live_set`
  (reads `evasion_self` off the text arm, should be a team grant); Battlefield
  Thaumaturge's and Disorder's qualifiers park (`cost_reduction`'s instant/sorcery
  subject, `color_hoser`). (Crabomination's three-zone exile and Cocoon's
  comma-joined list were ours, read since the backlog reads block of
  2026-11-27. The twenty "can't be the target of [some] spells" statics
  that park as `mode: {Other: text}` are read now: the v0.133.0 reads block.)
- **Thought Dissector's `cheat_into_play|Artifact` waits on phase** (upstream
  draft 34): its reveal parks as `compound_reveal_until`, and the `dig_until`
  recovery token reads only "your library".

**From the where-X promotion (2026-11-25)**

- **Parked pumps the rewrite leaves** (`misparsed_shapes`' parked-pump rows;
  census 2026-11-25, 69 parked clauses holding a pump on 65 legal cards: 11
  rewritten by the where-X row, 10 perpetual clauses on 9 cards and 2
  second-instruction pumps by the perpetual / second-verb / static-line rows;
  the census missed three parked battlefield pumps: Wilson, Majestic Bear,
  rewritten, and Alora, Cheerful Thief and Lae'zel, Primal Warrior, left):
  - *Perpetual pumps*: the typed form is read now (`crosswalk.perpetual`: an
    `ApplyPerpetual` P/T change on a creature on the battlefield is a `pump`,
    Dan's call 2026-11-25). Of phase's 54 typed changes on 51 cards, 28 are on
    the battlefield (18 the card itself, 10 another creature), 24 off it, and 2
    unread then, read since the v0.133.0 reads block: Darigaaz's Whelp's
    "Whenever you draw a Dragon card" (phase's `Unknown` mode, written as
    `Drawn`) and Penregon Besieged's parked choice (typed as a `TargetOnly`, so
    its -1/-1 is a `debuff_makers` shrink). Rewritten: 10
    of the 36 `perpetual_modify_pt` clauses (Chaos Balor ×2, By Elspeth's
    Command's first mode, Leaf-Leap Guide, Sewer Plague, Darigaaz's Whelp,
    Freyalise, Benalish Partisan, Managorger Phoenix, Hurkyl's Prodigy), plus
    Wilson, Majestic Bear's "Target creature you control perpetually gets +1/+1
    and gains reach, trample, and ward {2}" (the grant the grammar can't read
    whole stays in the kept residue). A "those creatures" view is a `PumpAll`
    over the earlier effect's filter, keeping its controller (Chaos Balor's
    `TargetPlayer`, which can be you, Dan's call 2026-11-25); a raise on a
    population only opponents control is no pump of yours (no card has one at
    v0.131.0). The rest of the census, and two it missed, done 2026-11-25
    (Dan's rulings): the battlefield groups are written as team pumps with no
    end date (`misparsed_shapes`' team row: `PumpAll` lasting `Permanent`;
    Legion of Clay, and Arming Gala, Coalition Construct, Stalwart Speartail,
    Lae'zel, Primal Warrior beside cards, their residues kept for the cards),
    and every boost to cards outside the battlefield is the new `card_boost`
    signal (`crosswalk.perpetual.card_boost_zones` over phase's typed
    changes and the recovery stage's `perpetual_cards` decoration; one subject
    per zone, the zone the card ends up in within the ability: Richlau,
    Headmaster's card is put into the library after its boost, Gyox, Brutal
    Carnivora's duplicates are shuffled there, both `library`). The three
    "cards you own" changes (Naktamun Shines Again, Network Marauder,
    Unbreakable Remnant) also reach your permanents of those cards: that half is
    written as the same team pump over your owned permanents, the residue kept
    for `card_boost|you|everywhere`. (The three left parked, and why, are under
    Settled.)
  - *`card_boost` known gaps* (2026-11-25; Territorial Strike's beheld Dragon
    and Scour the Scene's battlefield option are read since the v0.133.0 reads
    block, both a pump and `card_boost|you|hand`): Tawnos Endures's granted "if
    this card is exiled, it perpetually gets
    +1/+1" is none: the exiled creature can be anyone's. A change to the card
    itself is the card growing (Tomakul Phoenix). Soul Shredder holds no
    boost: phase types its "~ perpetually gets +1/+1" on `Any`, and parks its
    "also triggers if ~ is in your graveyard".
  - *A pump behind a parked condition*: Sickle Dancer, Alex Wilder, Trail of
    Mystery (`unparsed_condition` / `unparsed_verb_arguments`; each on a ledger
    row — Sickle Dancer's self-pump on `self_pump_condition_parked` since
    ADR-0065). The condition is what phase parked: typing the pump without it would
    make it unconditional.
  - *A static line* (looked at again 2026-11-27, still left, each unsupported
    and in no census): Archangel of Strife's two ("Creatures controlled by
    players who chose war get +3/+0"): phase has no filter for creatures by
    their controller's own choice (its `ChosenLabelIs` is the card's
    controller's choice only), so any typed form overstates whose creatures
    they are. Tyrannical Pitlord's "The chosen creature gets +3/+3 and has
    flying": phase's form for "the chosen creature" is `ChosenCard` (Zenos yae
    Galvus), but the choice itself ("As ~ enters, choose another creature you
    control") is parked too, and no boost read has a recipient for
    `ChosenCard`; writing the choice's own filter would read as a team anthem.
    Left unread, all three, as recorded limits (Dan, 2026-11-27: three
    unsupported cards, low tuner reach; no key is added for one card). The Muckslinger Gang's cards outside the
    battlefield: a static, not a perpetual change, so it ends as the card
    enters, where its battlefield anthem (read) takes over; `card_boost` is for
    perpetual changes only. (Death's Approach's and Disturbing Conversion's "-X/-X"
    are shrinks, read as `debuff_makers`; Heartseeker's "Equipped creature gets
    +2/+1 and has \"…\"" is typed now.)
- **Left open by the boost lines (ADR-0065, 2026-11-25)**:
  - Meatsqueak, Hoard Lord's "For every seven Foods you control, Squirrels you
    control get +3/+3" is typed as a static on `SelfRef` with the count dropped,
    so it reads as `self_boost|you|static` and not as a team pump; phase's
    census already lists that clause (`wrong_object`; vetted 2026-11-25 and
    2026-11-26), so nothing to draft; not ledgered.
- **Not recovered**: 3 of the 31 `where_x_binding` residues on legal cards
  (census at v0.133.0 after the reads block; 28 recovered): Commander Liara
  Portyr's "cost {X} less" binding (its `unparsed_quantity` twin holds the
  verb) and Florian, Voldaren Scion's and Surveyor's Scope's look / search,
  whose following moves phase types (no signal is lost). Magus of the Mind's
  impulse exile is read since the v0.133.0 reads block (Concert Kaboomist and
  Niv-Mizzet, Guildpact by our own parser). A
  `where_x_binding` residue is read from its instruction alone, never the
  "where X is …" half (Dan's ruling on Bound // Determined, 2026-11-25).

**From comparing Arena game logs with phase (2026-11-09)**

- **What a corpus of other players' logs showed (2026-11-26).** Run over the public
  manasight corpus (38 sessions, 95 games; `~/mtg/arena-log-corpus/`, triage in
  `triage/triage.md`), `arena-crosscheck` reported 50 trigger mismatches and 4
  failed checks, every one the tool's own fault. Fixed (ADR-0064): a created token
  is an enter, a cast is remembered while its spell is on the stack, a cause-less
  trigger reads its whole message, autojunk off, the split / ability-word / modal /
  To-solve / mobilize / offspring pairings, `granted-keyword` and own-grant
  `keyword-only`, emblems and rules holders (speed, earthbend's return), the
  player half of "player or planeswalker", a spell's own exile and ending the turn,
  an empty named group, a player counter's player and a control change's new
  controller, a token put onto the battlefield attacking never "attacked" (CR
  508.4), a Case's solve read off its `SolveCase` effect and solved designation,
  and the vocabulary for double P/T, doubled counters,
  poison, intensify, conjure, give control, class levels, become a copy, end the
  turn, reveal-until, a stash counter on a move and a countered ability. After:
  corpus 0 mismatches, 0 failed checks, 13 arena-extra, 7 phase-extra; the
  owner's 40 archived games lost every unsure pairing, and 34 arena-extra rows
  became agree or conditional (26 of them Fynn's poison). Left, each a lead or a log limit, not
  scored: tapping or untapping an object already so logs nothing (Kaito, Bane of
  Nightmares' −2, Hydro-Man, Stony Strength); Goliath Daydreamer's "exile …
  instead … as it resolves" sets up a replacement, nothing moves on resolution;
  Case of the Gateway Express's "each creature you control deals 1 damage" is
  damage other objects deal, set aside; Karai, Future of the Foot's
  game-sourced layered effect follows another source's counters; Shoot the
  Sheriff logged nothing; 3 triggers set off by objects Arena put onto the
  battlefield with no logged move (Stitcher's Supplier, Generous Ent) are
  `not-logged` (phase parses both of Stitcher's Supplier's triggers: its old
  `unsure` was the split rule missing "or"); a cause-less trigger reads events
  logged after it in its message, so any such event satisfies it; a combined
  "enters or dies" ability with a long effect can still pair by its whole text
  with a one-half parse (before this fix too); a split pairing with one uncheckable half (Optimistic Scavenger's
  "fully unlock") stays `unchecked`; conjure's card name and count, and a
  doubled P/T's size, are not strict-checked; Shellfish Scholar's threshold
  cost reduction is phase's `Unimplemented` (the recovery stage no longer reads
  it, or Commander Liara Portyr's, as a cast from a zone:
  `clause_grammar.class_cost_reduction`, 2026-11-27). Phase differences the
  corpus found: Case of the Stashed Skeleton's "and suspect it" dropped from its
  Token effect (CR 701.60a/c: menace, can't block), a real difference this tool
  found from another player's log, already open upstream as phase-rs/phase #8106
  and in phase's census (vetted 2026-11-26, measured in phase's engine at v0.134.0:
  the token enters unsuspected and the Case solves at the first end step); phase
  flags Absolving Lammasu's and Snarlfang Vermin's suspect clauses unsupported; and
  phase's own `Unimplemented` on Awestruck Cygnet's intensify of "cards you own
  named …" and Ace Flockbringer's "The duplicate perpetually gains flying". Nothing
  new to file.

**From the Jace, Multiverse Architect precon tune (2026-10-17)**

- **Pass D's phase gaps** (2026-10-23;
  `docs/plans/serve-idents-and-avenue-support.md` "Pass D"; every serve the
  pass named reads signal idents now). Phase gaps
  to report upstream (Dan posts): Mask of the Schemer's connive X (phase parks
  "where X is the amount of damage it dealt" as `where_x_binding`, so
  `card_draw_engine` can't read it); (drafted: `docs/plans/phase-upstream-reports.md` §6, §12–§15, §19, §20, §23; "Already fixed"; "Not drafted") — from Pass D: Frodo, Sauron's Bane's granted
  trigger;
  Teferi, Temporal Pilgrim and Devastating Mastery's chooser stamped You;
  Phyrexian Unlife and the zero-life cards as unconditional CantLoseTheGame;
  printed firebending has no trigger; double team as CopyTokenOf (rewritten
  to a conjure by `misparsed_shapes` since 2026-12-01, `test_double_team_canary`);
  conjure-of-choice as DraftFromSpellbook; Fatespinner's skip (a canary). (Two
  were ours or fixed, checked 2026-11-27: seek needs no player, since it always
  uses its controller's library (vetting-2026-11-25), and of the 103 seek cards
  at v0.133.0 four park the seek: Discover the Formula and Herald's Reveille are
  read by the recovery stage's `seek` token since then
  (`test_parked_seek_canary`), Spectacle of Destruction drops it with no trace
  (phase's census has it, `missing_effect`), and Tasteful Offering's sits inside
  a boon's quote. Canopy Cover's hexproof and Ojutai Exemplars' "Return it" are
  typed right since v0.131.0.) Also: Leonin Arbiter,
  Shadow of Doubt, Pale Moon, Cephalid Shrine, Hallowed Moonlight, Mistcaller,
  Juxtapose, Cultural Exchange, Legerdemain, Desolation,
  Cleanse, Crusade, Artificial Evolution, Tomik; Champion of Stray Souls'
  graveyard zone; Become Brutes' Role; Gemcutter
  Buccaneer's Equipment subtype; Krydle's mill; One Ring to Rule Them All's mill
  reach; where-X scry / surveil (Desmond Miles); Platinum Angel Avatar's "If you
  control an artifact, a creature, an enchantment, and a land" condition (a
  Vanguard card, so no bridge). Earlier: council's dilemma /
  secret council votes parked as residues (a canary), Brago's Representative, Overlord of the Hauntwoods'
  token, Narset Transcendent's rebound, Ral Izzet Viceroy's emblem, a block
  trigger's "it" as ParentTarget, Go Blank's graveyard owner, Estrid's
  Invocation's copy, Mortarion, fourteen damage clauses left Unimplemented
  (Power Surge, Urborg Stalker …), Curse of the Pierced Heart's controller,
  Masako, Lander / Map token abilities, Collision Course's AnyOf, the optional
  wheel's draw scope (Snort — a canary), Lich-Knights' Conquest, Balthor, Omen Machine, Blightwing Bandit,
  Abduction's ChangeController, "as though it had flash" dropped (Rootwater
  Shaman, Arlinn), Radagast, Aluren, Jin Sakai, Nether Void's unless-pay, Mana
  Breach's controller, Dimir Keyrune, Hive of the Eye Tyrant, Corpse Cobble,
  snow landwalk, Vectis Gloves, Quicksilver Fountain, Sideswipe.
- **Every held serve spec is converted (2026-10-19); the phase gaps behind
  the lanes** (every lane gap and false positive this entry listed shipped or
  was settled in the lane passes of 2026-11-01; the per-spec censuses are in `docs/plans/serve-idents-and-avenue-support.md`
  §2; the 41 holds of the serve-ident pass and the six of the fourth pass are
  all `serve_idents` now, each with its remainder classified). Phase gaps,
  each bridged 2026-10-19 by the supplemental parser with a `retirement_canary`
  or a self-retiring ledger row (tests/mtg-utils/test_phase_gaps_*.py; report
  upstream all the same, Dan posts) (drafted: `docs/plans/phase-upstream-reports.md` §7, §8, §9, §15, §19, §22, App. A): where-X bindings (Mask of the
  Schemer's connive X, Thromok's devour X, Fall of Cair Andros's amass X,
  Officious Interrogation's investigate X — since 2026-11-25 the recovery reads
  a `where_x_binding` residue's sentence for whatever allowlisted verb its X
  belongs to (25 of the 31 such residues left on legal cards, census
  2026-11-25), and `misparsed_shapes` rewrote the ten pumps among them, which
  are residues no more); energy residues (`gain_energy` / `energy_payment`
  tokens: Overclocked Electromancer, Robobrain War Mind, The Motherlode,
  Salvation Colossus);
  foretell residues (Ethereal Valkyrie, Karfell Harbinger, Ranar); Osteomancer
  Adept's forage cost (a ledger row); Jetmir's Fixer (a lane arm over the
  recovered counter); the nine "all damage dealt to X is dealt to Y instead"
  replacements (`damage_redirect` token, Treacherous Link and Megatron kept
  out as opponent-side); Prairie Dog (`counter_bonus` token);
  Death's Approach and kin (`debuff` static token — the Sewer Plague ledger row
  retired by it); Attempted Murder; Ian the Reckless and Volcano Hellion ("to
  you and …" burn); Stunning Shot and three more fresh tap targets; ledger rows
  for Cragganwick Cremator / Flames of the Blood Hand / Kaboom! / Unstable
  Footing (a dropped planeswalker target), Insult // Injury, Tetsuo, Mob
  Verdict / Chandra's Flame Wave / Path of Mettle (the creature half), Decimator
  Beetle / Zealous Persecution / Foul Renewal (a dropped shrink), Heir of the
  Ancient Fang / Lethal Exploit / Lethal Throwdown / Lion Umbra (modified),
  Elspeth Resplendent / Undercover Operative (shield counters), Nicanzil,
  Dream Devourer, The Fourth Doctor, You Find a Cursed Idol (Unknown or
  dropped trigger modes); field corrections for the `SelfRef` untap locks
  (Mesmerizing Benthid, Wall of Stolen Identity, Tsabo's Web; Scion of Stygia and
  Code of Constraint fixed at v0.118.0), the anaphoric "it gets -N/-0" pumps
  (the other Jace, Tamiyo, Blood Lust, Six-Sided Die; Jace, Architect of
  Thought fixed at v0.118.0), "that player controls" taps (Delirium, Mana Web;
  Yosei fixed at v0.118.0 — and 22 self-tap cards such as Jaddi Lifestrider left
  `tapper_engine`), the Hidden / Opal / Veiled / Lurking self-animation cycle,
  Alacrian Armory and Animate Artifact, Athreos's exile, the graveyard owner
  (Skullsnatcher, Zombie Cannibal, Grime Gorger — opponents; Savior of
  Ollenbock — any), `CounterPlayerAddedAll`'s energy kind, Venser's Diffusion;
  the eight protective superfriends cards (a parked-recipient check); and the
  repo-side reads: granted afterlife / mobilize token makers, Worldwalker
  Helm's replacement Map, Dodecapod's enters-with counters, Hamza / Starport
  Security's countered-creature cost reductions, Brimaz's Phyrexian death,
  `walk_effect_chain` descending a coin flip's WIN branch only (+23 idents;
  the lose branch — Volatile Rig's sweep — is deliberately not walked, since
  both branches would serve drawbacks: Scoria Wurm's self-bounce). Phase gaps
  with nothing on our side to read (report upstream, Dan posts): Commence the Endgame (the amass is folded into the Draw
  node's description with no residue; the keyword-array fallback serves it),
  Izzet Generatorium's energy replacement (a payoff on makers, left), Aether
  Refinery's doubler typed as a CreateToken replacement (no consumer reads it
  wrong), Rain of Riches (already served), the aftermath faces Rags // Riches,
  Reduce // Rubble, Indulge // Excess (phase emits no record for the second
  face — a canary waits on it), Pradesh Gypsies (no record at all), Tomik's
  "affinity for planeswalkers" (the keyword's parameter is not exposed), the
  Attraction Unknown modes (already served by the sweep row). Report upstream
  (worked around, each with a `retirement_canary`): Orcish Captain's losing
  flip "it gets -0/-2" stamps its "it" `SelfRef` (it is the Orc the winning
  outcome targets); Desperate Gambit's one coin flip is typed as two (a
  win-only `FlipCoins` whose `sub_ability` is a lose-only one —
  `misparsed_shapes` merges them; Goblin Kites' and Fickle Efreet's delayed
  flip is the same split with an outcome-less first flip) and its "choose a source you control" loses
  "you control" (`TargetOnly{target: Any}`; no read needs it once the losing
  prevention reads as the gamble's drawback).
  Tragic Arrogance stays keep_n_wrath's (adjudicated disjoint from edicts).
  Phase parks, report upstream (Dan posts): Dark Sphere's "prevent half that
  damage" (`prevent` residue) and Forcefield's "prevent all but 1"
  (`unrecognized_clause_head`); Blinding Powder's and Torrent of Lava's granted
  prevention (`granter_reference_unreached`); Eye of Ojer Taq's "Craft with two
  that share a card type" (`unknown`); Guardian of the Ages' "it loses defender
  and gains trample" parks as `unparsed_condition` (ledger row
  `loses_defender_trigger_parked` keeps it a voltron carrier).

**From the Fynn, the Fangbearer real-deck validation (2026-10-29; `real-deck-validation.md`)**

- (Phase dropping a bite's own target — Spirit Flare, Crush Underfoot, Thorin,
  Mountain-king — is corrected by `misparsed_shapes`' bite row since the v0.133.0
  reads block, and listed with that block's silent misparses.)

**From the Omnath Competitive Brawl build (2026-10-04)**

- **Phase gaps behind the closer, alternative-cost and mass-land-denial reads**
  (found moving `_tuner/` and `deck_stats` onto the trees, phase v0.94.0; report
  upstream, Dan posts) (drafted: `docs/plans/phase-upstream-reports.md` §6, §9, §19, §22, App. A). Each is a card the old regexes read and the trees don't:
  - Reach: the `where_x_binding` X effects (Insatiable Hemophage, Zenith Flare)
    are read by `reads.unbound_x_reach`, canary `test_unbound_x_reach_canary`.
    (The `unparsed_quantity` reach residues are recovered now.)
  - Game wins: Frodo, Sauron's Bane's Rogue clause is dropped (its second ability
    parses as the Ring tempting you); Celestial Convergence's win is an
    `unbound_subject` residue.
  - Alternative costs, each corrected where the tree is built with a canary: keyword
    lines with a non-mana cost parked as residues (morph "Reveal a blue card", warp
    / madness with life, Escape Velocity's escape; blitz parses since v0.104.0 —
    `core._dropped_keyword_costs`, `test_dropped_keyword_costs_canary`). Suspend X and
    Warbringer's and Memory Crystal's cost changers read right since v0.155.0.
  - Mass land denial, each with a canary or a ledger row: Eye of Singularity and
    Herald of Vengeance lose their narrowing clause and read as "all permanents"
    (vetoed by `reads.NARROWED_PERMANENT_SWEEPS`; End Hostilities is an
    `attached_to_qualifier` residue since v0.104.0); Burning of Xinye's "destroys
    four lands" is a residue
    and Global Ruin's sacrifice a tracked set (both ledger bridges).
- **Phase misparses behind cut-check reads** (found 2026-10-08; report upstream,
  Dan posts) (drafted: `docs/plans/phase-upstream-reports.md` §14, §16, §17). Each has a canary: Glorfindel, Dauntless Rescuer's "can't be blocked
  by more than one creature each combat" parses as `CantBeBlockedBy` a typeless
  filter (`test_glorfindel_blocking_limit_misparse_canary`); Wyll's Reversal loses
  "with one or more targets", so it reads as a commander-spell copy
  (`test_wylls_reversal_target_constraint_canary`); aftermath halves (Dusk // Dawn),
  Garza's Assassin's recover, Salvation Colossus's unearth and Oscorp Industries'
  mayhem are dropped, so the `self-recurring` preset and the "Self-recurring
  fodder" serve read them by keyword (`theme_presets.SELF_RECURRING_KEYWORD_GAPS`,
  `test_self_recurring_keyword_gap_canary`); Nether Shadow's graveyard return is an
  `unparsed_condition` residue since v0.104.0 (the recovery reads it:
  `card_advantage._recovered_returns_self`; its ledger row is retired); Bumi's Feast
  Lecture's earthbend return binds to the Food token (`LastCreated`) instead of the
  land (`test_earthbend_last_created_binding_canary`).
- **Phase misparses behind the "Self-recurring fodder" serve** (found 2026-10-09,
  phase v0.104.0; report upstream, Dan posts) (drafted: `docs/plans/phase-upstream-reports.md` §3, §6, §16). The serve reads the card's graveyard
  return routes (`card_advantage.comes_back_from_graveyard`); three legal creatures
  the old regex served stay out because
  phase loses "this card": Sproutback Trudge's and Syrix, Carrier of the Flame's "you
  may cast this card from your graveyard" is a `CastFromZone` with target `Any` in a
  battlefield-zone trigger; Worldheart Phoenix's (and Raffine's Guidance's)
  graveyard alternative cost is a `CastWithAlternativeCost` static whose `affected`
  is your typed permanents, active on the battlefield. Read with a canary: "you may
  cast it from your graveyard" (Skyclave Shade, Ichor Aberration) is a
  `PlayFromExile` permission on an empty `TrackedSet`
  (`test_unbound_graveyard_cast_misparse_canary`; phase v0.148.0 reads Hildibrand
  Manderville, Mosswood Dreadknight and Forgeborn Phoenix's granted return right).

**From the twohg-guide skill (2026-09-27)**

- **Phase drops the player behind edicts** (found 2026-10-09, phase v0.104.0;
  report upstream, Dan posts) (drafted: `docs/plans/phase-upstream-reports.md` §12b). "Each opponent [who …]
  sacrifices" parses with no player at all (Variable Solutions — ledger row
  `opponent_sacrifice_actor_dropped`, which retires itself). Fixed at v0.131.0: a
  chained "…, then sacrifices" names its player on the sacrificed filter's
  `controller` (Undercity Plague, Din of the Fireherd's land half, Nicol Bolas,
  Planeswalker's −9), so the chained-actor read is gone. Fixed at v0.118.0: Davriel, Soul Broker's
  sacrifice now sits in its delayed trigger; Papalymo Totolymo's clause is parked
  whole as an `unbound_subject` residue instead.
- **phase tags "each other player" as `Opponent`.** Grave Pact and Syphon Mind carry
  `player_scope: Opponent`, which only differs from "each opponent" in team formats
  (it includes your teammate). phase now runs Two-Headed Giant (2026-11-25), so this is
  filed upstream as phase-rs/phase #11359 (`filed/01`; 12 supported cards;
  phase's census already flags Grave Pact). `twohg_scan` vetoes it with an oracle-text check guarded by
  a `retirement_canary` test; delete the veto when the canary fails.
- **phase writes "target opponent may …" as each opponent** (found 2026-11-07,
  v0.118.0; already reported upstream as phase-rs/phase #7755 and #7767, both
  open: vetted 2026-11-25). The punisher "target opponent may have you
  draw a card. If they don't, …" (Tell Me What You See, Risk Factor, Combustible
  Gearhulk, Palantír of Orthanc, Rakdos, Patron of Chaos; 13 abilities) carries
  `player_scope: Opponent` and no target. `crosswalk.targets_one_opponent` reads
  the parked clause for it (`test_target_opponent_may_canary`), and only
  `twohg_scan` asks it; every other lane still sees phase's "each opponent"
  (Rakdos's sacrifice as an each-opponent edict, unverified). A `misparsed_shapes`
  row was considered and held back: phase has no form for one opponent's option,
  and dropping the scope makes the opponent's own action read as yours (Rakdos's
  sacrifice, Gravestorm's exile). A row that writes the actor as a targeted
  opponent (Farsight Adept's `TargetOnly{Typed{Opponent}}` head) is the next step
  if another lane needs it; otherwise the fix is upstream.
- **`twohg-scan --shadow`.** Listing IR-vs-text disagreements (information only, never
  merged) would calibrate the text fallback and surface phase misparses. Deferred until
  a set arrives that phase hasn't parsed. (Dan, 2026-11-27: stays deferred on that
  condition; asked whether to build it now with the two architecture-review refactors,
  he chose the refactors only.) Baseline from FRA with the IR stripped: the
  text path misses Tomik, Izzet Sparkmage (a damage *replacement*, not an "each
  opponent" clause), reads Cruel Calculations as target-player (phase drops its player
  target), and differs on removal reach for about 18 cards.
- **The pair tiers' ± is a rough figure** (Dan's rulings applied 2026-11-26: a pair is
  `top` / `bottom` only when the cautious end of its ± clears the gap, else it reads
  `leaning top` / `leaning bottom`; colour depth prints the range of its mean,
  `sqrt(Σ se²) / n`). What stays: `pair_tiers.error` is a binomial σ at 50% over deck
  games, but the pair rate is card-weighted (each deck counts once per card) and the
  payload holds no deck wins per archetype (only `metadata.games`), so the true σ isn't
  computable from it and is likely wider. The Premium card-stats payload doesn't
  carry them either (read 2026-11-27, TRK Sealed and Premier Draft, signed in): its
  `metadata` holds `games` (a count per archetype and rank, no wins) and `fields`,
  the fields being `limited_stats.DEFAULT_FIELDS`, and the set-guide page calls no
  other analytics query. A limit of the data, not open work.
- **Free-tier "not drawn" includes sideboard games.** The free tier has no
  `not_available_*`, so `_sum_buckets` derives not drawn as `games - available_games`;
  `games` also counts games the card sat only in the sideboard (`games - in_main_games`:
  0.85% of TRK draft card-games, 0.02% of Sealed; `in_side_games` overstates it, since a
  game with copies in both counts in each), and there is no wins split to remove them.
  Premium counts not-drawn directly. This is the real limit of the free data for a
  low-play card, larger than its ±: Brazen Bluff's draft not-drawn games are 28%
  sideboard-only, enough to move its draft lift by about ±6; Red Alert! about 1; the top
  mythics 0.1 or less. Said on the card's pooled line since 2026-11-27
  (`sideboard_share`: a format whose share is `SIDEBOARD_SHARE_FLAG` = 10% or more;
  each format's entry carries `side_share`). The wins can't be taken out, so the label
  rules don't read it: a limit of the free data, not open work.

**From walking phase's branch shapes (2026-10-09)**

- **Phase misparses behind the branch-misread registry** (`_card_ir.branches.
  BRANCH_MISREADS`, each row with its `retirement_canary`; report upstream, Dan
  posts) (drafted: `docs/plans/phase-upstream-reports.md` §12c). Fraying Line's "that player may pay {2}" is a `PayCost` with `payer:
  Controller`, so its "Otherwise" branch reads as yours (pruned from the certain
  records: LOW). (Osseous Sticktwister's phantom discard choice and Spitting Slug's
  dropped blocking-or-blocked narrowing are fixed at v0.118.0; their rows retired.)
  Also unreported, no workaround: Worms of the
  Earth's "any player may" choice is `chooser: Controller` (read off the wrapper's
  `optional_for`), and Ensnared by the Mara's villainous branch carries
  `player_scope: All`, so its (LOW) impulse_top_play scopes "each".

**From the phase v0.104.0 bump (2026-10-09)**

- **Phase now fails closed on what it can't represent** (#9392 and kin), parking the
  whole effect as a residue named for its shape (`unparsed_condition` 63 → 216 at
  v0.104.0, `put_counter_tail`, `attached_to_qualifier`, `static_structure`,
  `unparsed_verb_arguments`, `perpetual_modify_pt`, `granter_reference_unreached`).
  Recovery reads the parked verbs (`recovery.ALLOWLIST`), each instruction of a
  compound clause and a granted body's residue (nine rows retired that way,
  2026-10-09); the remaining v0.104.0 ledger rows are parked conditions and verbs the
  grammar doesn't tag. Report upstream by residue class, not per card. (drafted: `docs/plans/phase-upstream-reports.md` §21, App. A1)

**From the phase v0.118.0 bump (2026-10-30)**

- **Phase misparses new at v0.118.0** (report upstream by shape, Dan posts) (drafted: `docs/plans/phase-upstream-reports.md` §9, §14, §18, App. A):
  - *Subject peeled from a parked clause.* "Target player discards a card for each
    creature it devoured" (Tar Fiend) parks as `unparsed_quantity` "discard a card
    for each …"; likewise Whispering Specter, Doom Foretold, Brain Pry, Cabal
    Shrine, Thoughtcutter Agent ("lose 1 life and reveals their hand"). Read back
    by `recovery._peeled_subject`; Thoughtcutter's second verb is ledger row
    `second_verb_reveal_hand_parked`.
  - Geistlight Snare's "It also costs {1} less to cast" parks as its own
    `unbound_subject` residue in the spell's chain (canary
    `test_self_discount_continuation_parked_canary`).
  - "Reveal N cards from their hand and you choose one" (Blackmail, Hollow
    Specter, Cabal Interrogator, Pulse of the Dross) and "pay one or more {E}"
    (Pia Nalaar, Chief Mechanic; Rampaging Aetherhood) park as
    `unparsed_verb_arguments`; recovered by new grammar rows.
  - Mana Clash's and Rakdos, the Showstopper's per-flip outcome park as
    `per_object_coin_flip_outcome` (direct_damage / mass_removal lost).
  - Seasoned Cryomancer's reflexive tap and Summon: Kujata's, Vivien's
    Invocation's and Adaptive Armorer's reflexive effects park as
    `zone_change_reflexive_*`.
  - Parked whole, each an accepted loss with no workaround (one line each to
    report): Legion's Chant (`unenforced_aggregate_resolution_selection`), Rune
    Snag (`unless_payment`), Lich Lord of Unx's loss per Zombie, Helm of
    Obedience's repeat mill, Turtles Forever (`search_zone_list`), Nazahn's
    search (`search_result_condition`), Even the Odds (`casting_restriction`),
    Smogbelcher Chariot (`perpetual_gain_choice`), Divine Purge's perpetual
    grant, Ursine Monstrosity's mill, Soulgorger Orgg's and Glimmer Hoarder's
    life loss, Absolving Lammasu's and Marrow Chomper's life gain, Tar Fiend's
    enters payload, Hateful Eidolon and Stone Haven Outfitter
    (`departure_attachment_relation`), Ludevic (`unparsed_condition`), Consuming
    Tide, Sudden Salvation and Biomantic Mastery (`unparsed_quantity` draws),
    Wheel of Potential's draw count, Pharika's Spawn's escape counters, Dark
    Intimations' +1/+1-counter tail, Brokers' Safeguard's perpetual shield
    counter, Rakdos Augermage's and Impetuous Lootmonger's own discard, Indominus
    Rex's keyword counters, Invasion of Arcavios's search.

**From the keyword tribe's dropped keywords (2026-10-26, phase v0.104.0)**

- **Phase drops a keyword from a body it otherwise types** (report upstream by
  shape, Dan posts) (drafted: `docs/plans/phase-upstream-reports.md` §15). Each is read in our correction layer
  (``_card_ir.dropped_keywords`` before strict load, the recovery stage's
  ``ConceptNode.body_keywords``), with a ``retirement_canary`` in
  ``test_phase_gaps_keywords.py``, or by a ``keyword_bodies`` ledger row:
  - *A static def's grant left out of its modifications.* Chariot of the Sun:
    "{2}, {T}: Until end of turn, target creature you control gains flying and
    has base toughness 1" types a ``Continuous`` def with ``SetToughness`` alone.
    It should add ``AddKeyword(Flying)``. Likewise Valkyrie's Call's "It has
    flying and is an Angel" (``AddSubtype`` alone), the Zendikons' "is a 4/4
    Elemental creature with reach and haste" (the animation's mods have no
    keyword), and Argivian Avenger's "your choice of flying, vigilance,
    deathtouch, or haste" (``AddKeyword`` for vigilance and deathtouch only); 32
    defs on the legal corpus. Also Guardian Zendikon's "is a 2/6 white Wall
    creature with defender", Jodah's Avenger's "your choice of double strike,
    protection from red, vigilance, or shadow" (the list past "protection from
    red" dropped) and Urza's Avenger's banding.
  - *A grant parked in an ``Unrecognized`` condition.* Tek: "~ gets +0/+2 as long
    as you control a Plains, has flying as long as you control an Island, …"
    types ``AddPower 0 / AddToughness 2`` with the rest of the line as the
    condition's ``text``. It should be one def per clause, each with its own
    condition and ``AddKeyword``. Tribal Golem, Altar of the
    Wretched's "The same is true for first strike, …", and Evolved Spinoderm's
    "Otherwise, it has hexproof" are the same.
  - *A copy's keyword dropped from its exceptions.* Irenicus's Vile
    Duplication: "Create a token that's a copy of target creature you control,
    except the token has flying and it isn't legendary" types ``CopyTokenOf``
    whose ``additional_modifications`` hold only ``RemoveSupertype(Legendary)``.
    It should also hold ``AddKeyword(Flying)``. March from Velis Vel's
    "becomes a copy … and gains haste" is the same.
  - *A keyword misread as a subtype.* Will of the Temur: "except it's a 4/4
    Dragon creature with flying" types ``AddSubtype("With")`` and
    ``AddSubtype("Flying")``. It should type ``AddKeyword(Flying)``. Leonardo da
    Vinci, Sauron, the Necromancer, Kaya, Intangible Slayer and Dino DNA are the
    same.
  - *A pump's grant dropped.* Tromp the Domains: "creatures you control gain
    trample and get +1/+1 for each basic land type" types a bare ``PumpAll``. It
    should add a ``GenericEffect`` with ``AddKeyword(Trample)`` (Haldir, Lórien
    Lieutenant likewise; the team-grant lanes read the decoration as the pump's
    own grant, ``crosswalk.pump_keyword_grants``). Stolen Vitality's
    "Otherwise, it gains first strike" drops the else branch. Indominus Rex,
    Alpha's and Priest of Possibility's "The same is true for …" lists keep only
    their first keyword.
  - *A grant, token or keyword counter parked as an ``Unimplemented`` residue.*
    Notorious Throng: "Create X 1/1 black Faerie Rogue creature tokens with
    flying" should be a ``Token`` with ``keywords: [Flying]``. Reaper of Night's
    "it gains flying until end of turn", Inventive Wingsmith's "put a flying
    counter on it" and Genku, Future Shaper's mode "1/2 blue Moonfolk with
    flying" are the same.
  - *Counter kinds swallowing a clause* (Dralnu's Pet, Printlifter Ooze, March
    Toward Perfection's boon): fixed at v0.118.0; the recovery read and the
    ledger row retired.
  - *A Role token's own ability.* Monstrous Rage: "Create a Monster Role token
    attached to it" types the ``Token`` with no static. It should carry the
    Role's "Enchanted creature gets +1/+1 and has trample" (CR 111.10k; Royal's
    "has ward {1}", 111.10m), which known-tokens has: restored before load, 11
    cards. Become Brutes parks the creation itself (a ledger row).
  - *A grant swallowed beside the effect phase types.* Woolly Razorback's "it
    has defender" (the prevention kept), Nick Fury, Spymaster's "and gains
    indestructible until end of turn" (a ``SwallowedClause``), Guardian Beast's
    "they have indestructible" (folded into a ``CantBeEnchanted`` static on
    itself), Wakanda Forever!'s "put a permanent card … onto the battlefield
    with an indestructible counter" (a ``Dig`` to the hand alone) — ledger rows.
  - *A cloak dropped or parked* (CR 701.58a: a 2/2 with ward {2}). Hide in Plain
    Sight's "cloak two of them" is a ``Dig`` with no destination; Become
    Anonymous parks "then cloak those cards" as a residue (ledger rows).
  - *A static bound to the Equipment.* Warmonger's Chariot's "As long as
    equipped creature has defender, it can attack as though it didn't have
    defender" types ``CanAttackWithDefender`` with ``affected: SelfRef`` and the
    equipped creature only in its condition; it should affect the equipped
    creature (a ledger row).
  - The Eleventh Doctor's "If it doesn't have suspend, it gains suspend" is a
    ``keyword_anaphor_resolution_time_pick`` residue (a ledger row).
  - Single cards, as ledger rows (card: phase emits → should emit):
    Furygale Flocking: "create two 3/3 … Elemental creature tokens with flying"
    → a ``SwallowedClause`` warning, no ``Token`` → a ``Token`` with
    ``keywords: [Flying]``; Welcome the Darkness: "Create an X/X black Demon
    creature token with flying" → only a ``CantGainLife`` static carrying the
    whole text → a ``Token``; (Doom Foretold's Knight token and Spry and
    Mighty's trample are fixed at v0.118.0, their rows retired); Case
    of the Stashed Skeleton: "create a 2/1 black Skeleton … and suspect it" →
    ``Token`` alone → plus ``Suspect``; Burn Down the House: "They gain haste
    until end of turn" → ``Token`` alone → plus a haste grant; Yasova
    Dragonclaw: "untap that creature, and it gains haste" → ``GainControl``
    alone → plus untap and haste; Thundermane Dragon: "If you cast a creature
    spell this way, it gains haste" → swallowed → a haste grant on the cast;
    Alaundo the Seer: the same clause in its granted trigger → an
    ``Unimplemented`` residue; Araumi of the Dead Tide: "gains encore" → a
    residue → ``AddKeyword(Encore)``; Salvation Colossus: "Unearth—Pay eight
    {E}" → a residue → the ``Unearth`` keyword with an energy cost; Ginger,
    Queen of Sweets: "create a Gingerbrute token" → a residue → a ``Token``;
    Phyrexian Splicer: "Choose flying, first strike, trample, or shadow: …
    another target creature gains it" → the choice parked as a cost residue → a
    ``Choose`` of a keyword and its grant; Solid Footing: "As long as enchanted
    creature has vigilance" and Ram Through: "If the creature you control has
    trample" → no ``WithKeyword`` condition → one.

**Discovery ranking:** see ADR-0043's terminal-state amendment for the unclaimed
headroom and parked items.

- Blink events (ADR-0070, 2026-12-18 "the count of blinks"), follow-ups from its review: (1) Koya's paid exile ({3}{B} to keep an opponent's permanent exiled) is a removal at a cost; its opponent side reads TEMPO (0) for now. (2) "X target creatures" blinks (Disorder in the Court) are read as one with no word: an X count gets the any-number word. (3) Sword of Hearth and Home builds an `EnterLink` for the creature's return, unsized in arrivals today: when the arrivals number sizes that link, the blink's re-entry must not be counted in both. (4) The census script (`impact/leave-uncounted/classify_stage.py`, lines 37 and 56) kept a leave link only inside an ability no number counted, so the scope's count was 103 against the true 116: a scope count must come from the links, not from the meter's uncounted abilities. (5) Batterskull's range cannot show the lifted re-use cap (capped = uncapped there); find a card where the cap binds. (6) Flaky under load, passes alone: `test_proof_kit.py::test_an_interrupt_keeps_the_lock_and_starts_nothing[2]` (failed for two builders on 2026-12-18).
- B5: a loyalty use rate (L is thin), T1's rate (thin, a floor), phase triggers' step fact, enter / cast fires (INFO in M-T2): each unsized in B5.
- B5: a God's devotion condition (a creature only at devotion N) is unread by every number that counts its body (B5's Purphoros, the body presence).
- B5: a land's activated one-turn boost (Castle Embereth, manlands) has no rate of its own (the rate was measured on nonland permanents): the word `LAND`, unsized.
- B5: one activation that carries a +1/+1 counter (B1) and a one-turn keyword (B5: Baylen, the Haymaker and Sandstorm Salvager) reads its uses at two rates, each part its own number's (G233.1: kept as built, disclosed): when B1 is next opened, read the B1 part at the measured ability rate (one activation, one rate).
- B5: an ability that sets base power or toughness (an animation: manlands, Turtle-Duck, Werewolf Pack Leader, Reptil) and an ability beside another family's effect on the same unit (MIXED: a sacrifice cost, a token) are left out of B5, as the measurement left them out: each reads 0 with its word, no number yet.
- B5: a pump whose worth the bands cannot see (power alone on a small body: Blazing Rootwalla) reads 0 and its mana 0 (G234: kept; a cost is counted only beside a worth it bought).
- B5: the animation fact (`BoostLink.sets_base`) reads every unit of the ability key, so a planeswalker's loyalty abilities share it (Tezzeret the Schemer's -2 reads ANIMATION from its -7): read it on the link's own unit; and a once-a-turn part's `K_SHARES` should print stated, not measured (its k is the restriction's).

- **Events beside a counted effect (after review, 2026-12-22).** (1) A dropped condition is named only on a beside event:
  other links on such a line, and events standing alone, still read it as certain where phase's warning is not placed
  on its unit (`families` matches the description's first 40 characters, which "~" breaks): place by the gap's `guard`,
  as `_card_ir/dropped_conditions.py` does. (2) Backup's grant read at every cast; The Deck of Many Things' "loses the
  game" row at every use; Jaded Analyst and Chandra, Flame's Catalyst sit under "limits" and belong with the rules bent.
  (3) A coin flip with no branch reads 1 (Invert Polarity). (4) Tests survive dropping the payment left off an event
  beside (`pays=False, asked=0`) and `learned._events`' order.

- **Both halves of an Adventure or an Omen, what is left** (slice `counts3-a-2`, 2026-12-24; ADR-0070's amendment of
  that name): (1) on Brawl and Commander an Adventure reads the board's plain instants and sorceries whole
  (`arrival.json`'s `adventure|mv` there), HIGH: limited's share of that row is .70 to .86 at one to three mana, and
  an Omen, an adventurer's permanent and an Omen's creature do read limited's share; (2) a spell half's casts go with
  its permanent's cost as well (the run's rows hold both: `impact/run-counts-3/out/q8.*.json`), and the Adventures of
  noncreature permanents have no row of their own (the Virtues .84 to .87, read .594); (3) a land with an Adventure is
  played on .784 of the copies seen, which no number reads: a tapped entry is priced a land drop; (4)
  `lock_impact.body_locked` takes `1 - removed / cast` for a share: where the two are equal a rounding of 1e-16 is read
  as a figure in place of the word (Dramatic Accusation on limited).

- **Lands as played, what is left** (slice `lands-as-played`, 2026-12-23): a crack that asks {2} or more
  (Urza's Cave) has no count and keeps row LP.1's two-turn reading; Fabled Passage and Elven
  Passage (a found land untapped under a condition) are unread, and their word on the meter is wrong ("the land drop:
  zero by the mana number's definition"); the `--values` legend says "per seen copy" for a price that is per land drop; an upkeep payment (Static
  Prison's {E}, Mystic Remora's cumulative upkeep) has no price a turn; a land that gives only
  colourless mana, or asks {1} for a colour (Crystal Grotto), pays nothing for it.
- **A price in an ACTIVATED ability reads as a condition** (Aether Refinery's token, slice `token-count-once`): `boosts.price_of` reads triggers alone. LOW; the one played card.
- **Inalla's zone word** ("if Inalla is in the command zone or on the battlefield") is true whenever the ability can matter, and reads as a condition: one firing for a repeating maker, LOW. The Sibsig Ceremony's `WasCast` is a real condition
  ("if you cast it" is false for a token and for a creature put into play, its own Zombie among them): the share of your
  creatures that arrive cast is what it wants, and no file holds it.
- **The counts behind the heaviest open rows: what the slice `open-top-2d` left** (2026-12-31; ADR-0070's amendment "what the logs say
  of the heaviest open rows"; `impact/open-top-2d/left.tsv`). Counts to run: the plays of cards an own ability exiled (Tinybones, Bauble
  Burglar; Azula, Cunning Usurper). Counted and read by nobody yet: the halves of split and Adventure cards have ids of their own in the
  logs, so each half's casts can stand in the place of its kind's (`own_casts.halves`; Burn Together .44 of the copies, read .58); the
  cards a cast of a return spell with modes, a gift or a copied cast brings back (Decoy Ploy 1.62, Gravedig .70, Consumed by Greed .37,
  Dig Up the Body 1.62); 31 lighter return spells stand on the average cast. The general delivered share is taken of a counted size
  (LOW by a twentieth). Hexgold Slith's energy payments show in no number of the log and stand on another card's rate.

## From slice `life-amounts`

- **A count the card is one of, which the tree does not tell:** Burakos, Party Leader ("is also a Cleric, Rogue,
  Warrior, and Wizard" is a static, not his printed type line) still reads nothing.
- **Half of each player's own life** (Pox Plague, Pox, Dire Fleet Ravager, Heartless Hidetsugu) and of an opponent's:
  no file holds an opponent's life total.
- **`UNREAD_AMOUNT` by kind:** speed, an opponent's life total, counters other than its own +1/+1 on arrival, cards
  exiled or discarded this way, nonbasic lands.
- **Mill's and draw's counts do not ask `how_many.amount_key`:** they keep their own arms.
- **An each-end-step loss** (Archfiend of Despair, Wound Reflection): the other players' turns' loss is uncounted.

## Left by `mend-own-slots-0` (2026-12-25)

- A share read off `data/cheaper_casts.json` in a condition ("if its cost was paid") carries to Brawl and Commander with no mark
  of its own on the figure: a gate's share has no status.
- The word "one, at the chance that one is there" for a creature devoured stands in the code and the amendment, on no figure.
- A kill held for a fight by kind (You Cannot Pass!) reads a stated chance; limited's own count of the card is to be read once
  the own counts are joined.

## Left by `unread-top-numbers` (2026-12-26)

ADR-0070's amendment "the most-played lines no number answered"; the lists by shape and the verdict on each of
the 52 lines are in `~/mtg/tuner-work/cause-graph/impact/unread-top-numbers/`.

- For our parser, each still open with its word: Portent Tracker ("If an opponent protects it, ... Otherwise, ..."), War
  Historian ("as long as it attacked a battle this turn"), Freelance Muscle ("where X is the greatest power and/or
  toughness among other creatures you control"), Mind Spiral ("If the gift was promised, tap target creature an opponent
  controls": the tap has no target of its own), Éowyn, Lady of Rohan ("If that creature is equipped, it gains ...
  instead"), Rampaging Soulrager ("two or more unlocked doors among Rooms you control"), Infectious Curse ("Spells you cast
  that target enchanted player").
- For a count: how often a replicate cost is paid (Reiterating Bolt's three energy; `sometimes` today) and what energy other
  cards give is worth; how often a suspect is there to be cleared; how often a creature becomes the target of an
  opponent's spell (`how_often.THEY_AIM`, `seldom` today).
- What a card's own player has as the card counts it (`own_deck.json`) is counted for three cards of limited, the shapes this
  slice added. Others count a kind too (artifacts, Treasures, Rats: Persistent Marshstalker), at the average deck's of their
  sets; on Brawl and Commander nobody's own deck is counted.
- Earthbender Ascension's trample for the turn is read at the average deck's lands, its counter at the logged ones: the
  one-turn boosts read no card's own count here yet.
- Down in the Valley's Elf tokens have the handed text alone, no figure; Presumed Dead's return is in its arrivals and learned
  again; Winter Soldier, Icy Assassin moves an Equipment .27 times by its own count.
- "Counters put on it this turn" (Kid Loki) holds the card's own trigger alone, and Warden of the Grove's X is one
  counter whatever turn it is: both LOW.

## Left by `unread-top-parser` (2026-12-26)

- Grinning Totem goes into the preset `self-mill`, wrong: the card it takes is the opponent's and goes to its owner's graveyard
  (CR 400.3). `_analysis/lanes/graveyard_lifeloss.py`, `self_mill_fill`, takes every move of a tracked set to a graveyard for the
  rest of what you revealed; the parser's rule for it writes the first that is not.

## Left by the second full reading (2026-12-28)

Its rows (ADR-0070, "what the second full reading found"). The first part mended 29 of 92, the second 13 more; five were no misreading.

- **Rows not reached**, heaviest first: Honorbound Page (a sorcery's lone evasion: no count of an attacker made unblocked),
  Sizzling Soloist and Astrologian's Planisphere
  (two events, the best of the two taken), The Super Hero Civil War (up to two targets read as one; its own fighter's loss), Nyx Weaver
  (its own exile as a price), Fractal Tender (a counter rarer than what it sets off), Turncoat Kunoichi (a sneak dearer than the card),
  Aang, Swift Savior, Warden of the Grove, Zimone, All-Questioning (a legendary token made again), Abyssal Harvester, Ghostly Dancers,
  Dauntless Dismantler, Unlicensed Hearse, Synthesizer Labship, Great Divide Guide, Lamplight Phoenix, Outcaster Trailblazer.
- **A count worth making**: how often a prepared card's spell is cast, for every such card at once (Infirmary Healer .38 a copy where we
  read .87; Tam, Observant Sequencer the other way): the logs list those casts.
- **For the parser**: Fortune, Loyal Steed ("it" in its own blink is phase's `ParentTarget`); Tamiyo Meets the Story Circle ("twice for
  each card discarded": phase's `Investigate` holds no count).

## Settled: don't re-suggest

- **What `arena-crosscheck` doesn't check: recorded limits of the tool** (Dan,
  2026-11-27, after the five pieces he asked for landed: the reverse check, watched
  triggers, counted amounts, continuous effects, costs; ADR-0064). Since 2026-11-27 a
  trigger is checked both ways: each fired trigger against the event before it,
  each trigger phase expects on an object's own event against the instances
  Arena created (`expected` rows), and each trigger of a permanent watching
  another object's enter, death, leave, attack, block or cast (`watched` rows).
  Not checked: a trigger that a card grants another object (Nadu, Winged
  Wisdom's granted "becomes the target" trigger, whose "only twice each turn"
  phase leaves `Unimplemented`); a watcher's trigger in another zone, on a
  `changes_zone` or sacrifice event, or on a player's event with no object
  filter ("Whenever you attack"); and every row either check counts but doesn't
  score (a condition, limit, filter the log can't show or parked clause; a
  target; a copy, a face-down object, a token's own printing, a rebalanced card,
  a rolled-back cast; the last turn of a game; a watcher that moved in the
  event's message; a suppressing static on the battlefield; an unsure or
  unpaired ability, or one Arena files as no trigger), as well as damage,
  counter, tap and targeting events. A phased-out permanent (CR 702.26b)
  would be read as present: no log yet shows how Arena logs phasing.
  Amounts phase writes as a count are checked since 2026-11-27 where the log
  shows them exactly (`amounts`); still not: a count of cards in another zone,
  a mana value, mana spent, counters on an object, an event's amount, a group
  phase tracks, a named card ("named Hare Apparent": the log's objects carry no
  name the filter read takes), an object the log can't place ("that creature"),
  and damage another object deals for the resolution (a bite: that object's in
  the log, so the own-effects rule sets it aside). A continuous effect's keyword
  grants, base power and toughness, types and colors are checked since
  2026-11-27 (`continuous`); still not: an ability removed ("loses all
  abilities") or a quoted ability granted, a dynamic amount beside a grant
  (Tyvar's Stand's "+X/+X"), a switch of power and toughness, a base set on an
  object already modified or no creature before, an effect on a group the
  strict filter can't read or on an object phase tracks (a token it just made),
  when it ends, and an anthem's static effect. The costs in Arena's legal-action
  lists are checked since 2026-11-27 (`costs`: spell, ability and keyed
  alternative costs); still not: a cost change with a condition or a count
  phase types on a spell (Ghalta's "{X} less"), a cost keyword (affinity,
  convoke, delve, …), an additional cost or kicker (Arena asks those as a
  casting-time option, not an action), a "you may … rather than pay"
  alternative by no keyword, land plays and special actions (morph, plot,
  foretell's exile), an opponent's actions, and whether phase's alternative
  that Arena never offered could have been (counted only). (The modal and
  "enters or dies" pairings this entry listed pair since 2026-11-26.)
- **Static-line pumps stay unread** (Dan, 2026-11-27): Archangel of Strife's
  war / peace pumps, Tyrannical Pitlord's "the chosen creature gets +3/+3 and
  has flying" and the Muckslinger Gang's off-battlefield half. The reasons are
  under "Left parked, and why" (*A static line*).
- **A near tie at a theme page's head still flips the promoted card** (traced
  2026-11-26, `~/mtg/tuner-work/w-2026-11-26/rift/`). `_theme_ties` now anchors
  an exact tie at the head on the best read among the tied cards (2026-11-27).
  The traced case was not exact, though. Call for Backup's card-draw blend had
  Guardian Project and Sylvan Library tied at 2.7676 at N17. 0493e4e2's evasion
  read then moved Sylvan Library ahead by a hair, so the on-theme card within
  `_THEME_TIE` of the head became Mask of Memory (read 0.339, near Sylvan
  Library's 0.389) instead of Tribute to the World Tree (0.58, Guardian
  Project's). A small input change can still flip the head of a near tie.
  Anchoring the tie on every off-theme card within some distance of the head's
  lead (not only an equal one) would steady it, at the cost of a new tolerance
  to choose and measure. Left as a limit (Dan, 2026-11-27: one traced case, and
  a tolerance is another knob that reshuffles picks).
- **An untyped cheat lifts the curve cap for every permanent card** (ADR-0066).
  Genesis Hydra, Emergent Woodwurm and Broodcaller Scourge cheat only up to a
  bound, but `cheat_into_play|you|` carries none: its subject is the card type.
  Bounding it would mean reading each emitter's trees, as the reanimation read
  does. Self-paying cards were the other half of this entry; they are priced by
  what the deck feeds them (Dan's decision, 2026-11-27). The untyped cheat's bound
  is left as a limit (Dan, 2026-11-27): a deck holding one of the three gets a
  looser cap, never a wrong refusal.
- **Earthbend is its own thing; the counter keywords count, under `counters`**
  (Dan, 2026-11-27; ADR-0065). Earthbend's +1/+1 counters go on the land it
  animates (CR 701.66a): no `boosts_others` and no own target
  (`crosswalk.earthbend_effects`, keyed on phase's `RegisterBending{kind:
  Earth}`), and no combat boost (`combat_trigger_boost`, Dan 2026-11-27: Aang,
  Destined Savior; Avatar Kyoshi, Earthbender; The Boulder; Toph, Earthbending
  Master), though `plus_one_makers` keeps it: a counter is still placed. A grant
  of training, dethrone or mentor to your other creatures is
  `boosts_others|you|counters` (CR 702.149a, 702.105a, 702.134a), a one-target
  grant with its target flag; only grants count, so a token made with the
  keyword is none (Dan, 2026-11-27: Torens, Fist of the Angels); the other counter-placing keywords (evolve,
  outlast, adapt, riot …) are outside the ruling.
- **Dan's rulings applied** (2026-11-25): quoted static grants are read in
  phase's new `GrantStaticAbility` form through `reads.added_static_mode`,
  and one is an ability grant only where it serves the creature
  (`reads.grants_an_ability`); what can land only on an opponent's cards
  names nothing of yours (`reads.opponent_only_nodes`: a hand attack's
  discarded cards, a static handed to an opponent's creature); Soul
  Partition keeps a tax read (`stax_taxes|opponents|` only: its surcharge is
  on opponents' spells alone, so no `symmetric_stax`).
- **Whipgrass Entangler's grant and the block restrictions** (Dan,
  2026-11-25): Whipgrass Entangler's lost `keyword_grant_target|you|ability`
  stands: "target creature gains 'This
  creature can't attack or block unless its controller pays {1} for each
  Cleric on the battlefield'" hands it a drawback, and a granted drawback is
  no grant (`reads.HANDICAP_MODES`). The `cant_block_grant|you|` gains on
  Bower Passage, Champion of Lambholt, Heat Wave and Storm, Windrider stay:
  "… can't block creatures you control" (a `BlockRestriction` over `Not` your
  creatures) forces blockers off your attackers.
- **Perpetual boosts left parked, and why** (the 2026-11-25 perpetual census
  behind `misparsed_shapes`' parked-pump rows):
  - *Mace of Disruption*: "if it has the same name as …" is the condition
    phase parked; reading the boost without it would make it unconditional.
  - *Alora, Cheerful Thief*: "a creature of your choice an opponent controls
    perpetually gets -1/-0" — chosen, not targeted, and a shrink (no
    `card_boost` either way).
  - *Undersimplify*: "it perpetually gets -2/-0", a shrink of a spell on the
    stack: no boost.
- **`scryfall-lookup` reads the local card data first** (Dan, 2026-11-27). Without
  `--bulk-data` both modes use the downloaded MTGJSON bulk when there is one and ask
  Scryfall only for a name it lacks, as `rulings-lookup` does; `--online` asks Scryfall
  for every name. A card's price is then the bulk's cheapest priced game printing
  (ADR-0046), not the printing Scryfall's fuzzy match returns (Lightning Bolt $0.54
  against $0.85, Cyclonic Rift $29.71 against $38.12 on 2026-11-27).

- **One shared Scryfall client; Scryfall sees `mtg-utils/<version>`** (Dan,
  2026-11-27; ADR-0068). Every Scryfall site goes through
  `_scryfall.ScryfallClient`, its caches unified under `<cache_root>/scryfall/`.
  The identity is the package's metadata version, not `commander-utils/0.1.0`, and
  not the art fetcher's identity, which stays for the ASCII-art sites. The
  coordinator extended the same identity (`_http.user_agent()`) to EDHREC,
  Commander Spellbook, MTGJSON and CubeCobra's API.
- **`playtest.py` keeps its commands; the goldfish model is its own module** (Dan,
  2026-11-27; ADR-0069). The 2026-09-17 review's "mode functions" item: the model
  moved to `_goldfish.py`, the duplicated blocks became shared helpers, and the six
  commands stayed in `playtest.py`. Not one module per mode. deck-forge's goldfish
  handoff calls `_goldfish.goldfish_envelope`, the command's own result-builder,
  rather than a copy of it.
- **No plan-fit rule for job-page upgrades** (Dan, 2026-11-26). Asked whether the
  settle-up should refuse a popular job card with no tie to the deck's plan, Dan
  ruled it lands as built: the tuner's own need reads call Phyrexian Altar and Esper
  Sentinel on-plan, and no rule tested on the 70 changed pairs moved held-out plan by
  more than +2 (`~/mtg/tuner-work/w-2026-11-26/planfit/`). The record of what it
  buys, kept for reference:
  **What a generous budget buys off the job pages: the pages' own order**
  (2026-11-26; what the settle-up buys, N19 / N22 / N25 / N26 / N27,
  `~/mtg/tuner-work/w-2026-11-26/`; a larger budget picks the same). Not the
  mana-value gap: both are upgrades, held to their cut's band, and cheap. Each is the
  job page's most played card once the money reaches it. The tuner's own need reads
  call both on-plan (the planfit table above), and Dan ruled no plan-fit rule
  (2026-11-26). Phyrexian Altar ($54.14,
  rank 305) upgrades Rousing Refrain on Prismari Artistry's ramp page (32nd on it;
  3rd on the "token maker consumers" need page), over Burnished Hart: a sacrifice
  outlet as ramp in a spells deck with no sacrifice plan. Esper Sentinel ($51.13,
  rank 79) upgrades Shimmer Dragon on Deep Clue Sea's card-draw page (4th), over
  Howling Mine: a draw tax on opponents' first noncreature spell, its X the
  Sentinel's 1 power, in Morska's Clue deck. Counter Intelligence's card-draw
  upgrade of Thirst for Knowledge, given $0.82, reads the blend: Silent Hallcreeper
  ($0.80, rank 1446) 7th, Seize the Spoils ($0.25, rank 725) 13th, everything above
  Hallcreeper costlier. That is a ranking question: the draw blend against a
  more-played card that draws two and makes a Treasure.

**The settle-up (2026-11-26; `~/mtg/tuner-work/w-2026-11-26/`)**

- **`own_target_spell`'s beneficial arm** (Dan, 2026-11-26): besides a
  non-negative targeted `Pump`, an instant or sorcery whose spell (not a
  cycling or delayed trigger) targets one creature that can be yours with a
  `GenericEffect` pump that raises and lowers nothing ("Target creature gets
  +3/+3 and gains flying until end of turn" — Angelic Blessing) or a
  power/toughness-raising counter (Battlegrowth) counts as own-directed. A
  "+2/-1", a "-X/-X" (`negative_pt_field` reads "-X" and a negated count), a
  -1/-1 counter and a target only an opponent's creature can be do not. The
  coordinator's calls (2026-11-26): nor does a boost on the creature the same
  spell gains control of (Goatnap, Mark of Mutiny, Price of Loyalty) or
  destroys or sacrifices without a condition, a delayed trigger's included
  (Blood Frenzy; Berserk's "if it attacked this turn" stays); and both arms
  read only the spell's own targets, never an ability's (CR 115.1a: Wither and
  Bloom's graveyard activation, Prishe's Wanderings' reflexive trigger, Fatal
  Fissure's and Feral Encounter's delayed triggers, Steeling Stance's
  forecast).
  (`tree_synthesis.value_engines.has_own_target_spell`.)

**From the backlog survey (2026-11-25: Dan's rulings, and verdicts moved here
from Open)**

- **The voltron carrier floor going quiet is by design** (Dan, 2026-11-25). The
  floor's commander-damage fallback (`voltron_matters|you|carrier`) is silenced
  once a card has a signal that opens an avenue: a hand boost (Veteran Charger,
  Coalition Construct, Lae'zel, Primal Warrior: `card_boost|you|hand`) or a
  targeting payoff (Speedball, New Warrior: `targeting_matters|any|spell`).
- **A boost that can land on your creature is yours** (Dan, 2026-11-25): Chaos
  Balor's "each creature target player controls" (the player can be you)
  counts. Only one that can land on nothing but opponents' creatures is out. A
  recipient `boost_recipient` can't resolve (`unknown`) stays counted as yours,
  and listed here, not as open work: Mirkwood Trapper's "that player chooses an
  attacking creature. It gets +2/+0"; Sigardian Zealot's "choose any number of
  creatures … Each of them gets +X/+X"; Garruk, Apex Predator's emblem
  ("Whenever a creature attacks you, it gets +5/+5"); Curse of Stalked Prey's
  "put a +1/+1 counter on that creature" (a damage trigger naming no source);
  Tusk and Whiskers's sticker trigger (phase's `Unknown` mode). Applied in the
  v0.133.0 reads block: Territorial Strike's beheld Dragon and Scour the
  Scene's "or a creature you control" are pumps of yours.
- **"Those creatures gain [keyword]" after a mass effect over creatures you
  control is the team's** (Dan, 2026-11-24; `crosswalk.group_grant_statics`),
  except a group you take (Mob Rule, Call for Aid, Insurrection) or one with no
  controller (Captain America, Skybound; Najeela, the Blade-Blossom).
- **Gains kept at the v0.131.0 bump** (Dan, 2026-11-24): Din of the Fireherd
  `mass_land_denial|each|sacrifice`, Sunset Revelry `cantrip`, Mirror-Mad
  Phantasm `permanent_etb|put`, Words of Wind `bounce_tempo`.
- **Losses at the v0.131.0 bump that stand** (2026-11-24): Those Old Scientists
  `sacrifice_outlets` (a Saga's own "Sacrifice after III", parked junk before),
  Plunderer's Prize and Teferi's Contingency `stax_taxes` / `symmetric_stax` (a
  perpetual "costs {2} more" on one spell's namesakes, misread as a static tax
  on every card), Campfire `graveyard_makers` (it empties the graveyard),
  Nahiri, Storm of Stone's `equip` subject (an equip discount misread as a
  keyword grant), Trenzalore Clocktower `activated_draw` (it exiles itself as a
  cost, typed now), Peace in Our Time `stax_taxes` (it keeps `pillowfort`),
  Soundwave, Sonic Spy's `spellcast_matters` subject (`any` to `other`: the
  watched spell has a mana-value qualifier).
- **A spell's `SelfRef` bound to the object it acted on stays guarded
  read-side** (2026-11-24; `protection._filter_recipient`, `attack_deterrent`,
  `has_structural_self_counter_grow`, each with its canary). A `misparsed_shapes`
  rebind was tried and dropped: the 72 nested statics and 45 `PutCounter`s on
  `SelfRef` need three different rebinds (`ParentTarget`, `TrackedSet`, the token
  just made) or none (suspend's time counters), which the structure doesn't tell
  apart. Upstream draft 28 reports the shape.
- **Combat counters a static turns into power are no combat boost** (Dan's
  counter-to-static ruling, ADR-0065; `crosswalk.feeds_own_static`): Beorn the
  Fierce's trample counter (its +2/+2 is the Bear lord's) and Sephiroth, Fallen
  Hero's cell counter (a base-P/T setting, CR 613.4b) stay out of
  `combat_trigger_boost`.
- **Three `misparsed_shapes` rows keep checking phase's ability text** (Dan,
  2026-11-09; the third 2026-11-25): Unwanted Remake's "Its controller manifests
  dread" and Mirko's "power less than ~'s". Each fixes a
  typed node, there is no parked clause for the recovery grammar, and the text
  only tells the misread from look-alikes (each row's docstring has the census).
  If one is redone, parse the description with `clause_grammar`.
- **Investigator's Journal's LOW `proliferate_matters` is no false positive**
  (2026-10-31): its suspect counters are counters (CR 122.1, not the suspected
  designation of CR 701.60a), proliferate adds one of each kind already there
  (CR 701.34a), and removing one is its draw cost.

**From the phase v0.131.0 follow-up cleanups (2026-11-25)**

- **One chosen-target map, one group map: don't merge them.** `crosswalk.
  threaded_grantees` is the target a static's back-reference names ("it",
  "those creatures" over the chain's own targets) and serves
  `iter_granted_triggers`, the animate read and `unit_keyword_grants`.
  `team_boost_or_grant_sites` and the keyword-grant lane stay on `group_grant_statics`
  (the group a mass effect acted on), and `iter_named_object_statics` on the
  "it" thread plus the group half: through the chosen-target map a single
  target ("target creature you control") would read as a team, and the lane's
  `ParentTarget` skip would count a grant twice.

**From the 25-precon deckbuilder pass (2026-11-01 to 2026-11-03)**

- **Shipped (batches 15c–17d) and re-read twelve times; the last full re-read
  found no structural flaw.** Every batch's fixes, measurements and verdicts
  are in `docs/plans/precon-audit/deckbuilder-pass-log.md`; the settled
  verdicts a re-read's reviewers apply ("don't re-suggest") are in
  `docs/plans/precon-audit/reread-brief.md`, the regression checks in
  `docs/plans/precon-audit/verify_symptoms.py`.

**From the Jace, Multiverse Architect precon tune and the 25-precon audit (2026-10-17 to 2026-11-01)**

- **The polymorph tune and the 25-precon audit: every lever measured, the
  verdicts** (third pass, 2026-10-18, closed 2026-11-01 at baseline N8 —
  `docs/plans/precon-audit-2026-10-18.md` has the method, the before / after
  tables and the per-precon reads; the first two passes' fixes are listed
  there; `docs/plans/tuner-plan-2026-10-30.md` "Progress" is the ledger of
  every run since. Each lettered sub-entry below is a verdict: a shipped read,
  or a policy measured against the held-out gate and held back as a patch under
  `~/mtg/tuner-work/w41/`. Nothing in it is open; a new tuner lever needs a new
  card read first). Fixed in the third pass: a quality read
  inside a lane is "a feeder nobody plays" (measured, below); Spine fills
  rank by play-rate within a mana-value band; player-only damage is not
  `interaction`; Bello's Animation and Yuma's Deserts have lanes
  (`animate_makers|you|<Type>`, `land_type_matters|you|<Type>`); pillowfort
  and fogs are not `superfriends_matters`; a typed token replacement or
  sacrifice trigger carries its token kind (Xorn is `treasure_matters`,
  Academy Manufactor three kinds, Fisher's Talent `tokens_matter|you|Fish`);
  an artifact-TOKEN maker is a maker, never `artifacts_matter`; carers respect
  scope where the specs split it ("Opponents' graveyards" 43 → 4 under
  Teval); two avenues with one carer set are one theme (Polymorph fodder
  absorbs Token generators); an emerging theme needs two carers in
  proportion; the primary lane is a held lane deep enough to show; three pair
  rows for the Enchantment / Artifact / Planeswalker cheat subjects; the CR
  2026-09-25 subtype lists (Heartwood); Syr Konrad's folded zone-change
  trigger reads as `dies` for a dies doubler; a card that merely has an
  activated ability is a payoff target of "Activated-ability engine", not a
  builder (its untap engines are — Abzan Armor read that lane as its main
  over a 42-deep toughness lane; the Jace phantom of the polymorph entry's
  (d) is gone with it). Fixed in the seventh pass (2026-10-19): the upgrade
  slots — an off-lane card past rank 3000 and the deep lane's least-played
  half (never a Granter), traded by a last-ranked `upgrade` issue for a
  better-played card at no higher mana-value band doing the same job (223
  swaps, 104 cuts and 29 adds matching a guide, from 85 / 44 / 8); every theme
  add is the most-played candidate that fits; an Equipment's, Aura's or
  target's shrink and damage to each player are not board wipes; the main
  theme no longer changes with the string-hash seed. Fixed in the eighth pass
  (2026-10-19): the interaction search combined its five presets with AND and
  sourced nothing (no removal fill or upgrade since the fourth pass) — it reads
  any of them now; job reads (`_analysis/job_quality/`, ADR-0060) gate which
  cards may be an upgrade and, for wipes / draw, order them blended with
  play-rate, so a looter is no draw upgrade and Animate Dead no removal; overload spells are
  sweeps (`crosswalk.overload_sweep`, a retirement canary). Left:
  (a) **Inside a lane, the cut read is "a feeder nobody plays" — don't
  re-suggest a function read.** Measured 2026-10-18 on the 25 precons' main
  lanes (906 lane cards, 222 guide cuts, base rate 0.245): no function
  feature moved the rate — one-shot vs repeatable 0.19, body for its cost
  0.27-0.32, in-deck synergy depth (`rank_candidates` over the deck's own
  cards) flat 0.22-0.25 across quartiles, lanes touched 0.14-0.28. Play-rate
  does (least-played quarter 0.35), and "a member that does not itself care
  about the lane" more so (0.32 vs carers 0.20; rank-bottom-quarter feeders
  0.46; a feeder with no template role past rank 8000: 0.67, n=24). The
  `lane_upgrade` tier now orders feeders before carers, then least played
  (top-five precision 0.48; costlier-first within the half was 0.30). The
  guides' stated reasons (one-shot, delirium type, curve) are not what their
  cuts share, and the same holds for the flip-quality read the polymorph tune
  wanted. Script: `docs/plans/precon-audit/lane_quality.py` (rerun recipe in
  `docs/plans/precon-audit-2026-10-18.md`).
  (b) **Lane verdicts — don't re-suggest** (the leftovers closed 2026-10-23).
  The `animate_artifact` regex lane retired for `animate_makers` drops 24
  cards with no replacement by design: 19 Vehicles, 2 artifacts that animate
  only themselves, 2 copy effects (Saheeli, Sublime Artificer; True
  Polymorph). A token maker is a doer — `artifacts_matter|you|token` /
  `enchantments_matter|you|token` (Roles, Glimmers), never the bare payoff;
  an artifact or enchantment card keeps the LOW membership-floor key. In Too
  Deep is no `clue_makers`: the Clue it makes is the enchanted permanent's
  controller's. The superfriends synth arm stands down on a card naming
  planeswalkers only as half of a bare "creature or planeswalker" and never
  their loyalty (`crosswalk.planeswalkers_only_beside_creatures` — Angelic
  Intervention, Kaya's Ghostform, Fey Steed and six more), so Spark Double
  (an extra loyalty counter) and Lae'zel (no typed planeswalker filter) keep
  it.
  (d) **Type payoffs — don't re-suggest** (2026-10-25). A choice of types
  ("creature or artifact you control" — Abuelo, Heliod, Zimone), stax or edicts
  over other players' artifacts (Null Rod, Harsh Mentor, Pick Your Poison), a
  count another player wins (Ward of Bones' lock on each opponent with more
  artifacts than you, `crosswalk.counts_behind_another_player`) and a retype
  that also strips abilities (Sugar Coat, Kitesail Larcenist, Vraska,
  Betrayal's Sting, Soul Sculptor: removal) are no payoff. The type-grant read
  (`crosswalk.granted_card_types`) has no node for Xathrid Gorgon's dropped
  "becomes a colorless artifact" or the Alchemy perpetual grants (Hinterland
  Chef, Resourceful Collector, Woodland Investigation, Glimmer Hoarder,
  Housemeld); none is an artifacts or enchantments payoff a guide plays.
  (g) **The guide cuts the tuner protects** (2026-10-24, the experiment table in
  `docs/plans/precon-audit-2026-10-18.md`, "The remaining tuner levers"). Shipped:
  popular cards (inside `UPGRADE_RANK`, not premium) off every lane and on none of
  the deck's main avenues are the last upgrade tier (`focus.popular_upgrade_cards`,
  after the deep lane's half; the guides cut 0.28 of them, 27 of 96, when any viable
  avenue spared a card; beside the fringe tier they spent the lane's theme budget,
  51 adds). Since 2026-10-25 only a main shields an off-lane card from the upgrade
  tiers (a sub's or an emerging or folded theme's carer is a slot, and a popular
  card on a sub alone; the audit's "The cut pool"); keeping a folded theme's
  carers shielded lost five guide cuts. Since 2026-10-26 (the audit's "The open
  levers, closed") a main shields only its carers (a popular main feeder is the
  last slot), a solid Granter is a slot and may go to a better grant (ADR-0040's
  amendment). Left: 23 popular cuts, all premium (the guides cut 0.10 of premium
  cards, 22 of 210 — premium stays), and 45 commander-lane doers, whose guide-cut
  rate outside the lane's half is 0.08-0.20 in every carer split by role and
  play-rate holding more than four cards, below the decks' 0.24 — (a) holds,
  don't re-suggest a split of them without a new read; most sit in tunes that
  reach the thirty swaps. Combo protection stays whole: only a game-ending combo
  protecting its pieces lost an add, and `proposal-check` gates every infinite.
  Script: `docs/plans/precon-audit/cut_splits.py` (both splits; same ROOT as
  `misses.py`).
  (j) **Job-read verdicts — don't re-suggest without a new read** (ADR-0060 and
  its amendments; the experiment tables are the audit's "The tuner-policy
  leftovers" and "The deck-fit wipe read"). The order is the blend (wipes, draw,
  protection) or play-rate (removal, ramp), theme fit breaking a near tie for draw
  and ramp. The wipe read leading its upgrades was flat twice (547 / 195 / 60): it
  moves picks only in precons whose guides add no wipe. The deck-fit wipe read was
  built and measured 2026-10-25 (the share of the deck's own permanents a sweep
  leaves, off its filter: a chosen type, a power or mana-value bound, one each,
  one-sidedness, damage against toughness): the deck-free read already prices a
  spare and one-sidedness at the average deck's board, so on its own it moves no
  non-tribal deck, and leading the wipe order and fill with it in a tribal deck
  (most creatures share a type: Fae Dominion, Blood Rites, Sliver Swarm,
  VelociRampTor) took Raise the Palisade in Fae Dominion but cost three guide adds
  there on the budget (guide adds 18 → 16 over those four, cuts flat): rejected.
  Expel the Interlopers and Tragic Arrogance under Ellivere, and Chain Reaction
  and Winds of Abandon in Blame Game, need a slot the tune doesn't open (one wipe
  upgrade each, already Vanquish the Horde / Blasphemous Act, both guide adds);
  a lead for every deck trades those away. Rejected for removal: the deck's count
  of instant any-permanent answers deciding flexible vs targeted (59 and 56 adds;
  Beast Within's recurrence moved to Abrade). Rejected for ramp: the read blended
  into the order (56; Mana Vault took Fellwar Stone's 10). The removal read's weak
  agreement with play-rate over every card with a removal effect stands (it was
  fitted on main-job removal and only gates). Theme fit as a tie lost for removal,
  wipes and protection. Protection goes unsearched in 18 guide adds' decks because
  ADR-0024 asks for it only from a combo or control deck or a voltron plan; a
  target of 5 or 3 for every shape matched fewer adds. Left narrow, none a guide
  card: a size off a card the caster takes from a graveyard (Volcanic Vision, Too
  Greedily, Too Deep) or off a random discard (Kindle the Carnage). An on-theme
  draw or ramp card reading within a tie of its cut passing the play-rate gate
  gained none of its targets (Insidious Roots, Faerie Mastermind; 2026-10-26).
  Where the deck holds the most of a job it wants (a row at its max, protection
  at the Shape's target) the job's upgrade moves onto the theme (2026-10-26); a
  looser row read or cost bar spent the budget-bound decks' cuts.
  (k) **Age-adjusted play-rate — don't re-suggest** (2026-10-30; patch and runs in
  `~/mtg/tuner-work/w29/`). A card's rank as a percentile among cards first printed
  within ±6/12/24 months, the better of that and the raw rank, and a recent-only lag
  boost, each through the add order, fills, near-tie, play-rate gate, page sort or
  cut side: no variant raised guide adds on the 25 (best 108 against 109; the
  ordering variants lost 13-19, mostly old staples: Swiftfoot Boots, Counterspell,
  Nature's Lore). The "newer and less played" misses were mostly a dating error
  (MTGO's promo set dates every card 2002-06-24; The List and Secret Lair likewise);
  with reprint-aware dates a ±6-month cohort puts the guide card first in 5 of 151.
  Real rank lag is limited to 2025-26 cards, which mostly postdate the guides. A
  card's first printing is its earliest printing not flagged `reprint`
  (`precon-audit/scoreboard.py`).
  A recent-only boost also failed, scored fairly (2026-10-30; patch and runs in
  `~/mtg/tuner-work/w39/`, the audit's "A play-rate boost for recently printed
  cards"), against 732 / 335 / 121 (held-out 297 / 139 / 37, Jace 30 / 15 / 4). Cards
  first printed in the last 24 months, sized by how far their cohort's top 5% trails
  mature years: gate only 737 / 338 / 118, order only 734 / 335 / 112, both 738 / 338 /
  110, held-out adds 36 each. The fair line (cards a guide could name; `scoreboard.py`'s
  `FAIR`) falls too, 119 to 116 / 112 / 110, so the scoring wasn't hiding a win. On the
  19 decks with a guide dated since 2024-11, the boost matches at most 5 of the 55
  recent guide adds against the baseline's 4, while those decks' guide adds fall from 69
  to 65-67. Near tie only scored 122 and passes every gate, but through one reshuffle
  in one deck (Supreme Verdict, a 2012 card, for Flawless Maneuver) and no recent card;
  not shipped.
  (s) **Deck fit for job upgrades — don't re-suggest** (2026-10-30; patch and runs
  in `~/mtg/tuner-work/w31/`, the audit's "Deck fit for the job upgrades"). Two
  levers, each measured alone, then together; none raised guide adds on the 25.
  (3a) a job upgrade never cuts a card serving the main theme or the commander (a
  main's member or carer, a commander-lane doer, or a card sharing a non-generic
  ident with the commander): 611 / 281 / 97, every split of the set lost (shared
  ident only 672 / 314 / 103, carers and lane doers 684 / 317 / 101, main members
  634 / 292 / 98), because the guides cut those cards at 0.39 (57 of the 146
  protected job-upgrade cuts), above the decks' 0.24. Only two of the five
  motivating trades are theme cards by focus's sets (Vona, Chittering Witch);
  Stalking Leonin, Siege-Gang Lieutenant and Will of the Abzan share no
  non-generic ident with their commander and serve no main. (3b) a job's
  candidates (upgrade, Spine fill) that share a non-generic ident with the
  commander or a main's serve rank first, play-rate or the blend within each
  group: 710 / 324 / 91; per job removal 104, wipes 108, draw 107, ramp 104,
  protection 107 adds (109 base). Unlike (j)'s theme tie (fit breaks a 0.1
  job-read tie over the viable avenues) it reorders the whole match set, and the
  fit read is too loose: `attack_matters`, `combat_damage_to_opp` and
  `target_player_draws` tie Myr Battlesphere, Sword of Fire and Ice and
  Kozilek's Command to Nelly Borca, and the guides add the staples it pushes out
  (Swords and Path in Blame Game, Counterspell, Swiftfoot Boots, Heroic
  Intervention). A 5% pool-share cap on the shared idents (102) or fit only
  within tenfold of the top card's play-rate (102) lost too. The guides' deck-fit
  removal (Wall of Souls, Soul Shatter, Grasp of Fate) is played less than its
  cuts, so no order reaches it. The two misreads found on the way (Noxious
  Gearhulk's `toughness_combat`, Myr Battlesphere as removal) were fixed
  2026-10-30. A strong fit skipping the play-rate gate, with the order kept, also
  failed (2026-10-30; patch and runs in `~/mtg/tuner-work/w38/`, the audit's "A
  strong fit skipping the play-rate gate"): the gate isn't what holds these adds
  out. Under a play-rate order a less-played candidate is reached only when nothing
  more played passes the other gates. With the gate off for every job candidate:
  727 / 333 / 117, no guide add gained. With it off for the deck's guide cards
  alone, the ceiling for any fit read: 119 adds on the 25 (Elemental Bond,
  Overgrowth), 38 held-out (Brass's Bounty), and none of the three shares a
  non-generic ident with its commander beyond `permanent_etb`. Every fit read
  scored 117 adds and 37 held-out. Wall of Souls, Soul Shatter, Grasp of Fate, Rip
  Apart and Blazing Sunsteel share none either, so no commander-fit read names
  them. Don't re-suggest a gate change for job adds without a new order, which (s)
  and (t) already lost on.
  (t) **Card reads leading the theme adds — don't re-suggest** (2026-10-30;
  patch and runs in `~/mtg/tuner-work/w33/`, the audit's "Card reads leading the
  theme adds"). Measured against 715 / 329 / 114 (held-out 297 / 139 / 35, Jace
  29 / 14 / 3). Order A (fit to the commander, a non-generic ident shared with
  it; then `rank_candidates`' synergy; then play-rate) over the whole match set:
  723 / 331 / 82, held-out 30 adds, 2.3× the tune time. Order B (commander fit,
  then how many deck cards emit one of the candidate's non-generic idents, then
  play-rate) over the whole match set: 740 / 335 / 80, held-out 30. Each reaches
  about 22 unpopular guide adds (Gix, Krydle, Djeru, Teferi, Temporal Pilgrim,
  Conduit of Ruin) and loses about 55 popular ones. The 150-card page, the
  synergy rounded to whole points, a log-depth, a 5% pool-share cap and tiered
  forms (fit, then the 0.2 fit floor; fit, then 15+ deck sharers) scored 87-111.
  Blends in log10 play-rate (fit worth 0.1-0.5 decades, a depth doubling up to
  0.2, synergy share 0.47, weights from a logistic fit) scored 109-116 adds. The
  best, fit worth 0.25 decades, scored 725 / 332 / 116 with held-out 38, but Jace
  fell to 1 add (it lost Archfiend of Depravity and Nezahal). No variant passed
  all three bars. Inside a play-rate band, fit (2-3×) and 31+ deck sharers (2-5×)
  do raise the guide-add rate on the whole match sets, but play-rate separates
  more: rank ≤ 1000 runs 5.4% against 0.07% past 15,000. Found on the way:
  dropping the theme page's 0.2 synergy fit floor, with play-rate alone and no
  read, scored 720 / 331 / 118, held-out 290 / 139 / 36, Jace 29 / 14 / 3. By
  the user's decision it was tested again after the phase v0.118.0 bump, on top
  of the token doublers ((u)), and shipped (the audit's "Dropping the theme
  page's fit floor"): 718 / 333 / 118 against 722 / 332 / 115, held-out 290 /
  139 / 37 against 36, Jace unchanged. A Commander-family theme page is now
  play-rate, then price; don't re-suggest a synergy floor on it.
  (u) **The other side of a maker lane, the commander's own mechanics — don't
  re-suggest the rejected forms** (2026-10-30; patches and runs in
  `~/mtg/tuner-work/w34/`, the audit's "The other side of a maker lane, and the
  commander's own mechanics"). Shipped: the token doublers page, one theme add,
  under a commander that makes tokens or Clues, Treasures, Food or Blood
  (`Sourcing.multiplier_avenue`; on the phase v0.118.0 pin 722 / 332 / 115,
  held-out 297 / 139 / 36, Jace unchanged; 720 / 329 / 116 on v0.104.0).
  Rejected: opening it by deck density (5+ makers: 109 adds, Jace 1;
  the commander's or 12+: 114, Jace 1); two adds off it (115); the other
  multiplier sub-avenues (counter and ETB-trigger doublers, trigger copiers,
  damage and mana amplifiers) on the same terms (116-117 on the 25, held-out 31);
  every sub-avenue made only of a held doer's payoff keys (114, held-out 33). 4c,
  the commander's own non-viable lanes sharing the theme adds off its exact-ident
  page, differs from (r)'s rule in page and purse and still fails: 112 adds, or
  116 held to one lane per deck but held-out 34. (A note here once said phase
  misreads Parallel Lives as doubling every token; it does — "If an effect would
  create one or more tokens under your control, it creates twice that many",
  checked 2026-10-31 — so `crosswalk.token_doubler_kinds` is right to keep it
  under a Clue commander.)
  (v) **A polymorph's flip targets skip the mana-value band — don't
  re-suggest without a new order** (2026-10-30; patch
  `~/mtg/tuner-work/w26/flip-band.patch`, runs in `~/mtg/tuner-work/w36/`).
  Under a commander that `wants_fodder`, a creature or planeswalker card its
  `cheat_into_play` reveals for (Jace, Multiverse Architect's -3) skipped
  `over_band`: the commander puts it onto the battlefield, so its mana cost is
  never paid (CR 601.2f-h pay a spell's cost as it is cast). Jace is the only
  polymorph deck, so the 25 move only through Jace. Before the phase v0.118.0
  bump it lost Nezahal, Primal Tide (Jace adds 3 → 2). Re-tested on top of the
  token doublers and the dropped fit floor, it lost Nezahal again: Jace 30 / 14
  / 2 against 29 / 14 / 3, the 25 719 / 333 / 117 against 718 / 333 / 118.
  Play-rate fills the opened slots with the big creatures the band held back
  (Grave Titan, Artisan of Kozilek, Scourge of the Throne, Gisela, Blade of
  Goldnight, Combustible Gearhulk), and Nezahal is outranked on its page.
  (w) **Polymorph fodder — don't re-suggest the rejected forms** (2026-10-30;
  runs and `experiment.patch` in `~/mtg/tuner-work/w37/`, the audit's "Polymorph
  fodder and the purse cap"). Shipped then: a polymorph commander's trim adds
  fodder (`Sourcing.fodder_trim_spec`); its fodder maker's job upgrade must
  make fodder too; past the even share, no upgrade's add takes more than 0.6 of
  what is left (`swaps._PURSE_CAP`, every deck). Jace 30 / 15 / 4. Rejected: the
  lane sharing the theme adds as a sub (Loyal Apprentice or Raise the Alarm, but
  Archfiend of Depravity lost every time); the lane's whole page for the trims in
  play-rate order (30 / 15 / 3).
  **Rewritten 2026-11-01 on Dan's Jace tune, by his call, not the guide score**
  (the tune he saw: ten two- and three-mana creature cards added as "Polymorph
  fodder" beside eleven bombs cut, and the trims one-shot token spells — Dragon
  Fodder, Krenko's Command, Raise the Alarm, Frontline Rush). Jace's -3 reveals
  until a creature or planeswalker card, so every creature card in the library
  is a flip. Shipped: (1) the fodder serve (`signal_specs` `wants_fodder`) admits
  a creature card only when its token comes every turn
  (`card_reads.makes_tokens_repeatedly` over `crosswalk.unit_repeats`); (2) the
  fodder page orders repeatable makers first, noncreature before creature, the
  one-shots last (`issues._fodder_lead`, the spec's `_lead` in
  `swaps._ranked_pool`), and the trim page IS the fodder page (the two-mana
  instants-and-sorceries page is gone); (3) under a polymorph commander a
  creature or planeswalker add below the deck's flip floor (one band under its
  median flip, `swaps.flip_floor_band`) is a whiff unless it is fodder, and a
  fodder flip only while the flips under the floor stay one in four
  (`swaps._WHIFF_SHARE`); (4) a flip with no job that is no fodder is upgraded
  on the flips' page, the commander's typed cheat avenue held to flips
  (`Sourcing.flip_spec`: every typed cheat avenue as one serve, a five-power
  body or a planeswalker; "upgrade a flip: …"), and so is a flip WITH a job
  while its row is in band or over (Niv-Mizzet's draw, Ob Nixilis's wipe); a
  short row keeps the job page — the guides swap the Jace precon's bombs for
  better bombs and call its creature count thin. Multiverse Reforged's guide
  score before: 30 / 16 / 4 (Swiftfoot Boots, Loyal Apprentice, Raise the Alarm,
  Tempt with Bunnies); after: 30 / 16 / 1 (the one-shots and Loyal Apprentice
  now sort behind the repeatable non-flip makers). Left: Currency Converter
  still goes as a ramp trim, since the rest of that row is fixing.
  (m) **Recall** (`precon-audit/misses.py`, at the largest guide's thirty
  swaps and each precon's own guides' budget, `budgets.json`, Spellbook cached):
  335 of 505 cuttable guide cuts, 121 of 793 in-scope guide adds, 732 swaps;
  held-out 139 of 216 / 37 of 407, 297 swaps (2026-10-30, polymorph fodder and the
  purse cap, (w): near-misses 63 / 30, consensus adds 38 / 6, Jace 30 / 15 / 4.
  Before it 332 / 117, 720 swaps; held-out 139 / 37, 290 swaps, Fynn's fixes,
  `real-deck-validation.md`: poison closers, the fed-only lane exemption,
  front-face keywords, the attacked defender as no removal, the trim's band;
  Mardu Surge lost Professional Face-Breaker, Virtue and Valor a guide cut;
  Jace 29 / 14 / 3. Before it 333 / 118, 718 swaps; held-out 139 / 37, 290
  swaps, the theme page's fit floor dropped, (t): Animated Army's Chimil, Death Toll's and Graveyard
  Overdrive's Buried Alive, Living Energy's Conversion Apparatus, Virtue and
  Valor's Sram; Lorehold Spirit's Crucible of Worlds and Underworld Breach;
  near-misses 61 / 30, consensus adds 39 / 6, Jace 29 / 14 / 3. Before it 332 /
  115, 722 swaps; held-out 139 / 36, 297 swaps, the token doublers
  under a token-making commander, (u): Deep Clue Sea's and Squirreled Away's
  Primal Vigor, Lorehold Spirit's Anointed Procession, Tinker Time's Liquimetal
  Torque becomes Big Score, Planeswalker Party's Supreme Verdict lost to Bard,
  King of Dale; near-misses 71 / 29, consensus adds 40 / 6, Jace 29 / 14 / 3.
  Before it 332 / 114, 717 swaps; held-out 139 / 35, 297 swaps, the phase
  v0.118.0 pin bump, same day: Planeswalker Party one guide cut more, Sliver Swarm two more swaps and
  two guide cuts more; near-misses 70 / 29, consensus 39 / 121 and 6 / 37, Jace
  29 / 14 / 3, all as before. Before it 329 / 114, 715 swaps; held-out 139 /
  35, 297 swaps (2026-10-30, the signal-gap pass:
  Sundial of the Infinite in all four guide decks, Graveyard Overdrive's Six,
  Tarmogoyf and Terravore; Mardu Surge's Sundial spends the budget its last five
  upgrades had, one guide cut fewer; Jace unchanged. Before it 330 / 109, 721
  swaps; held-out 139 / 34). The scoreboard
  (`precon-audit/scoreboard.py`, the audit's "The scoreboard", 2026-10-30) adds
  two reported numbers, not gates: near-misses (a tuner add standing in for a
  missed guide add by job subtype or shared deck signal; 13 of 20 sampled pairs
  held up by the rules) 61 on the 25 (71 before the fit floor was dropped), 30
  held-out, 2 on Jace; consensus guide cards (named by 2+ guides) matched, adds
  39 of 137 / cuts 121 of 169 on the 25 (40 adds before the fit floor was
  dropped), 6 of 52 / 37 of 53 held-out, Jace 0 of 2 / 7 of 10. (The baseline is
  from 2026-10-29, after the guide-row fix: 108 rows that joined cards with commas or misspelled them now name real
  cards, and the audit scripts no longer split "Dusk // Dawn" at its second
  slash; the larger add counts raise 14 precons' budgets. Before it, on the old
  rows: 271 of 408 cuttable guide cuts, 88 of 610 in-scope guide adds,
  713 swaps (2026-10-26, the audit's "The open levers, closed": solid
  Granters and a main's popular feeders are upgrade slots, a Spine fill takes a
  jobless slot before a lane slot, a full job's upgrade moves onto the theme;
  271 / 88, 713 swaps again, every swap of the 25 precons the same, once a
  lifelink body kept the voltron carrier, 2026-10-29: 66 cards gained it, none
  legendary — the held-out ten likewise, 139 / 34, 297 swaps, every swap the
  same; 256 / 76, 680 swaps before the open levers, unchanged by the
  fourth and fifth (o) passes; 252 / 75, 669 swaps before the third (o) pass;
  199 / 67, 562 swaps before the cut pool; 197 / 66, 560 swaps at the even share;
  195 / 59, 543 swaps before it; 180 / 57 before the near-tie budget rule, 169 / 56
  at 9e0026ed.) The levers by size now: adds a page held but outranked
  (235, from 251 by the full-job move; no read separates the rest), theme adds no search reaches (164, (r)), guide cuts in a cut pool
  the tune never reaches (50: seventeen tunes reach thirty swaps, six
  end on their budget, two on their cut pool — Blood Rites, its lane all Vampires,
  and Sliver Swarm), commander-lane cards the guides trim (45, (g)), premium cuts
  (23, (g)) and protected ones (13). 49 guide adds are gated as fewer
  played than their cut and 31 as a band higher: a theme upgrade of a
  main card letting a near tie in play-rate through when it fits better lost two
  adds, and a band more where the curve has room was flat (2026-10-26). Taking
  the popular tier before the lane's carers cut four more guide cards but lost two
  adds: the carers' slots bring the lane's theme adds. The outranked adds, by what beat
  them (`find_add` traced, 2026-10-25, before the even share): theme pages 122 (91
  behind a more-played pick, 17 ahead of it but passed over for a cheaper near
  tie, 8 on a page that picked nothing), removal 37, ramp 26, draw 21, protection
  16, wipes 6. No card read separates them from the picks: a commander pair read
  (ADR-0042's rows) fires on 8.0% of the theme pages' guide adds and 7.3% of the
  rest, a template role on 31% of the outranked guide adds and 28% of the theme
  picks; the top fifth of a page's synergy holds guide adds at twice the rate,
  which the synergy orderings below already lost on. Measured negative, so don't
  re-suggest without a new read: theme adds serving two viable avenues first (46
  adds), theme adds by a synergy / play-rate blend (53), and, against the even
  share's experiments (the audit's "The budget's even share"): a theme page's near
  tie to the better fit where the budget doesn't bind (58), the even share on the
  guarded Spine fills (one add fewer), and the cheapest card in the window, near
  tie or not, past the share (adds flat, one cut more); and, against the cut
  pool's: a lane feeder's theme upgrade to a less-played payoff of the main lane
  (one add fewer), an over-band trim's add shared over the mains (flat).
  Six guide summaries don't tag sources per row (`guide_sizes.py` skips them).
  (r) **Theme reach, what's left** (2026-10-25; the experiment table is in
  `docs/plans/precon-audit-2026-10-18.md`, "Theme reach"; unchanged by the
  2026-10-26 pass, which found no new read for it). 164 theme guide adds
  still have no search. Both levers measured and closed (2026-11-01):
  - the 150-card play-rate page (`swaps._PAGE`), which hid 71 main-avenue guide
    adds at a913f172 (Blood Rites' Lich-Knights' Conquest carries
    `sacrifice_outlets|you|`, which the Aristocrats serve counts, but the page
    doesn't hold it). The whole match set as the page gained nothing at twice
    the tune time (below); reordering the page by the card reads (V1, 2026-10-30;
    V3 reads-first and V3b blended with the theme-strength reads, 2026-10-31)
    failed the gate every time — held-out plan +69 / adds −12 for V3, plan +5 /
    the 25 adds −8 for V3b; retested 2026-11-01 under the lowered bar (0.65 on
    the adds-vs-cuts pairs alone) and failed again — V3 held-out adds −12, V3b
    plan +9 with the 25 adds −8. Don't re-suggest a page depth or order change
    (the audit's "The theme-strength reads and the V3 order");
  - four guide adds serve only a sub (Living Energy's Arcum Dagsson, Clever
    Impersonator, Scrap Welder; Deep Clue Sea's Displaced Dinosaurs). Sharing the
    theme adds over the commander's held subs as well as the mains took Roaming
    Throne and Praetor's Grasp but lost eight guide adds elsewhere (2026-10-25,
    the audit's "The cut pool"), as every sub sharing did; sub and emerging
    lanes paged after the mains (S-A, 2026-10-31) lost 24 adds on the 25 and 14
    held-out (the audit's "Sub-theme pages"). Don't re-suggest a sub share.
  The guide adds that serve only a lane that isn't viable — don't re-suggest
  without a new read (2026-10-25): of those no search reaches, 54 serve only a
  fed lane (Spellslinger, Artifacts, Cost reduction: incidental keys, mostly
  staples and protection) and 4 an emerging one; 14 more on an emerging lane are
  outranked. The guides cut the carers of an emerging or folded theme (22 of 52
  past `UPGRADE_RANK`) more than they commit to one, so "commit more" is no
  lever; the tune now trades those carers as upgrade slots.
  An Aura deck's gear apart from Equipment (Ellivere counts enchanted creatures;
  an Aura makes one, CR 303.4b; Equipment an "equipped" one, 301.5a) was
  simulated before building the read: Auras only on Virtue and Valor's suit-up
  page took Sram and lost Swiftfoot Boots and Lightning Greaves, the guide adds
  that page makes (one add fewer) — don't build it without a new read.
  Measured deltas: a granted "When this creature dies, <payoff>" read as
  `death_matters|you` alone moved no swap (543 / 195 / 60); a held lane as deep
  as a main never folding into a held tribe added Blood Rites' Skullclamp (544 /
  196 / 62; 542 / 195 / 61 after the near-miss piece fix); Ancestral Mask's count
  of every player's enchantments read as an enchantments carer keeps it in Virtue
  and Valor, and its slot moves Sram and All That Glitters off the adds (543 /
  196 / 59). Measured negative, so don't re-suggest without a new read: payoffs
  first (47 guide adds over the serve's whole match set, 44 over the 150-card
  page, against 50: the payoffs cost more and spend small budgets); the whole
  match set as the theme page (no gain, twice the tune time); support at one in
  three or more (generic tribal support takes the members' budget); slots shared
  over every viable avenue (35) or by carers (45), because the generic subs'
  pages hold staples (Murder for Fae Dominion's Spellslinger); one swap off the
  serve page for each lane below the viable floor that the commander holds and
  cares about (58 adds; 60 held to the emerging floor, flat); a sub with a
  main's carers taking one add that also serves a main (57 adds, 2 guide cuts
  fewer).
  (n) **Lane follow-up verdicts — don't re-suggest without a card** (2026-10-24:
  a targeted Treasure conversion is no `ramp` — Vraska, Betrayal's Sting's −2,
  Kitesail Larcenist answer the target, whose controller keeps it, CR 110.2 /
  602.2). Checked and empty on the 2026-10-23 corpus: a card with both a creature-type and a card-type Choose firing
  `chosen_type_matters` (none), and a discard or leaves-the-battlefield
  trigger's self-return firing `bounce_tempo` (none; the other trigger
  back-references on cards that fire return an event object — a blocked
  creature, a damage source, a land tapped for mana).
  (o) **Theme matching off the IR, what's left** (2026-10-25, after the third
  pass: the tribe spec and its payoff sub-avenue page off the IR too; the
  fourth and fifth (2026-10-26) took the pattern off every keyword tribe —
  ``text_reads._ABILITY_KEYWORDS``, first and double strike now among them; the
  class of every card the tribe pages lost is in
  ``~/mtg/tuner-work/w16/classification-tribes.tsv``, the keyword pages' in
  ``~/mtg/tuner-work/w18/classification-keywords.tsv`` (flying … hexproof, 445
  cards) and ``~/mtg/tuner-work/w19/classification-keywords2.tsv`` (the rest,
  281 cards), the second pass's in ``~/mtg/tuner-work/w13/classification-final.tsv``).
  A theme pages by its serve (``signal_specs.theme_page``); no search carries an
  oracle pattern (``test_a_theme_pages_by_its_serve_not_a_pattern``). The tribe
  pages were checked on every tribe (2026-10-31, the audit's "The tribe pages,
  every tribe"; `~/mtg/tuner-work/w41/tribe-pages-sweep.tsv`): 151 tribes, no
  member lost to a phase drop; 57 memberships are back-face-only and stay off by
  the front-face rule; the one false admission (Urza's Power Plant on the Plant
  page, a hyphenated subtype split in two) and Vecna's related token on the
  Zombie and God pages were fixed in the two lane passes (f150c80b, e375dd46).
  The page-only keys (``signal_keys.PAGE_ONLY_KEYS``: ``subtype_ref``,
  ``keyword_bodies`` and ``land_return_untap``, the Forest-bounce untap engines
  split off ``permanent_etb``) feed a theme's page and open no avenue or plan
  (``signal_keys.is_page_only``).
  A card phase has no record for carries no ident at all, so it drops off a
  pattern-free page: of the permanents-entering makers, Oko, Lord of the Fae;
  Flourishing Forces; Enter the Eternities; Quintorius, Fate Splitter; Potential
  Horizon; Searing Soloist; Plunderer's Prize; of the token makers and counter
  placers, the same Oko, Flourishing Forces and Quintorius; Rootha, Ardent
  Artisan (sacrifice outlets); Change the Narrative (cost reducers); Nylea's
  Oracle (go-wide anthems); Avoided Stairwurm (Enlist fodder, Ability-strip
  targets). The ledger rows that gate on a node's absence (Estrid's
  Invocation, both rows; Venture Forth; Hide in Plain Sight; the
  typeless reanimations; the dropped return costs; Catastrophe's creature
  branch; the where-X player burns; Commence the Endgame's amass; Widespread
  Brutality's Army bite; Jin Sakai's modes) retire only through
  ``test_bridge_ledger``'s "already served" guard, not their own gap.
  Rules that stand: serves were written to credit a deck's own cards, so each
  OR arm admits a card on its own; ``tests/deck-forge/test_serve_arm_guards.py``
  pins each structured arm on a page serve to a real card and a near miss, and a
  new arm needs a row. An IR hit whose emitting unit decides no role
  (``ranking._unit_role``) is read by lining the unit's text up with an oracle
  clause, then that clause with a compat ability (``ranking._hit_clauses``):
  reading the payoff test off the unit itself would drop both text alignments,
  and would give a role to the hits no single ability emits (a keyword's
  lifelink, Crucible of Worlds' whole-card ident, a modal spell's text-less
  mode), which still score structural.
  What the keyword pages dropped (2026-10-26, each class rules-checked): a card
  naming the keyword to fight it (a removal or block rider, "without", "loses",
  flying's reminder "except by creatures with flying or reach" on the reach page,
  CR 702.9b); "as though it had flash" or "… didn't have defender" adds no
  ability (CR 113.10: an added ability "gains" or "has" it — 74 flash enablers),
  though a static letting other creatures attack as though they didn't have
  defender is a defender payoff (``crosswalk.lets_defenders_attack``, CR
  702.3b — High Alert; a creature letting only itself attack, Backstreet
  Bruiser, is not); shroud or hexproof on a player (CR 702.18a / 702.11c); a
  grant of defender onto another creature, yours or not (Guard Duty, Stasis
  Field; Peregrine Mask, Dormant Sliver) is the drawback ``_DRAWBACK_GRANT_KW``
  names, where a body with defender the card is or makes counts
  (``crosswalk.made_keyword_bodies``: a Wall token, Primal Clay, Guardian
  Zendikon's land); a Vibranium token is a noncreature artifact (no body); a
  keyword-variety payoff (Akroma, Vision of Ixidor; Odric, Blood-Cursed) or a
  keyword-sorting dig (Selective Adaptation) is no one keyword's; a card or
  ability name (Fear Ray, Shadow the Hedgehog, Undying Flames). A keyword tutor
  of your own library pages its keyword (Mystical Teachings, Isperia,
  Mwonvuli Beast Tracker). A token any player may create is no body the card
  makes for you (Basalt Golem's Wall is the blocker's controller's, CR 111.2).
  Don't re-suggest: an enters drawback (Phage, the sacrifice-unless lands), an
  Equipment's auto-attach, a token or search another player gets (the Hunted
  cycle, gift, Path to Exile) and a card putting only itself are no
  permanents-entering member; the Emergence Auras' "that land gains
  indestructible" replacement (CR 614.1a) guards only the land they animate,
  the animator's own payoff like Kamahl's Will, not land protection; an
  untargeted edict ("each opponent sacrifices" — Liliana's Triumph, Grave Pact)
  commits no crime (CR 700.13: a crime targets); a land-creature anthem or
  token maker (Sylvan Advocate, Jyoti) and a land already a creature (Dryad
  Arbor) animate no land, so the land-animation preset leaves them out (13
  cards); a coin-flip-gated self-exile-and-return (Frenetic Sliver) is a blink
  though the effect walk drops it as the card's own drawback, but one returning
  the card transformed (Ral, Monsoon Mage) is the transform vehicle. What the
  second pass dropped from the pages, each class adjudicated: an upkeep "sacrifice
  it unless you pay" is the card's restriction (``self_drawback|you|restriction``),
  not harm a donate deck hands over (76 cards), and a pact, an extra-turn spell
  or another instant or sorcery is no permanent to donate; a self-mill on a card
  that reads its graveyard is fuel (Splinterfright, Sidisi), not harm; a payoff
  for damage dealt to you, a Phyrexian Arena's paid draw and a curse on another
  permanent are no drawback; a creature that untaps only itself, a
  {Q} cost, a threaten's untap and a "doesn't untap" static are no untap effect
  (294 cards); a debuff Aura ("enchanted creature gets -N/-N") is removal, and
  an Equipment payoff or equip-cost reducer is ``voltron_matters``' page, not
  gear; a creature giving itself double strike, and "that much damage" counting
  something other than damage dealt, amplify nothing; a symmetric draw, token,
  tutor or Food is no symmetric mana; a sacrifice-cost drain (Anje, Glass-Cast
  Heart) is the aristocrats outlet, not a token-leaves drain, and a drain on the
  token a card makes is that token's; a curse watching its enchanted player's
  creatures enter punishes them, not a creature-ETB payoff of yours. What the
  third pass dropped from the tribe pages (``/rules-lawyer``, 2026-10-25): a
  protection from the tribe guards its holder (CR 702.16b/e); a targeted
  removal (CR 115.1) that can't hit the tribe spares no board (Victim of
  Night), while an untargeted mass effect (CR 115.10) or an every-player edict
  that leaves the tribe out rewards a board of it — the lane's call (Eyeblight
  Massacre, Kindred Dominance, Call to the Grave) — and pages on both the
  tribe and its payoffs; a Siege's
  "Dragons" is an anchor word with no tie to the type (its ruling, CR 607.2m);
  a party counts one Wizard (CR 700.8); a four-material craft (Throne of the
  Grim Captain, CR 702.167a), a named card (conjured, tutored) and an
  opponent's tokens of the tribe are no tribe's; a token maker of the tribe
  is its main page's, not a payoff. Merging ``creature_etb|you|punish`` into
  ``typed_enters_punish`` doesn't hold: 17 cards carry both, but each keeps
  cards the other rightly lacks (a landfall or artifact-entering burn there; a
  drain or a creature-entering burn here), and the ETB-payoff page reads both.
  (l) **Tune speed, what's left** (2026-10-26, after the third speed pass: a
  warm Blood Rites / Eldrazi Unbound / Sliver Swarm `deck-tune` 2.3-2.6 /
  2.5-2.9 / 3.1-3.5 → 1.7-2.0 / 2.0 / 2.1 s; the 25 precons' warm tunes, each a
  fresh process, 2.04 / 2.49 → 1.66 / 2.02 s median / max; the precon audit 23 s
  warm, 1.25 GB peak, its output identical). Settled 2026-10-31 late night: a
  warm thirty-swap tune reads 2.8 / 2.8 / 3.0 s on those three decks after the
  need pages, the quality and strength reads and the multiplier need (which cost
  1.5-3 s until its signal-key gate and per-commander memo); the swap phase's
  page scans remain the cost, and no further speed pass is planned — re-open on
  a warm tune past 5 s. Before that: the CLI is now Spellbook's:
  it asks at 0.4 s (after the deck's names: `acquire_for_cli` loads the pool
  index, 0.3 s) and the answer lands at 1.1-1.7 s, while the deck reads are done
  by 1.0 s — what's left behind the answer is the swap phase (0.5 s), whose page
  scans read every card of the gated slice once a page (~32k cards x 16 pages
  for a five-colour deck: 0.5 s; Blood Rites 0.2 s), each through one shared
  `CardView`; the per-card cost left is Python's (`_matches_card`, then
  `Serve.matches`' arms). Measured verdicts, don't re-suggest: **a Spellbook
  cache** — a cached answer can't equal a live one: 25 of 25 precon answers
  changed `popularity` / `prices` within 40 h (popularity orders the near-misses
  and is in the output), `find-my-combos` sends no ETag or version, and the bulk
  export's ETag dates the export, not the live database; so the CLI asks before
  it loads anything else (`deck_tune`), which took the wait off the warm CLI.
  **`is_wincon_card`'s trees** — 2-16 ms a warm tune, no builds (the trees store
  serves them). **The mirror classes** (0.28 s) — `mirror/__init__` no longer
  re-exports the loader, so nothing imports them before the first tree is built
  or unpickled: a CLI pays them inside Spellbook's wait, a tune still pays them;
  only a codegen emitting plain classes would cut them, and `dataclasses.fields`
  / `replace` read the nodes. **The crosswalk JSON** — read through a span index
  (`<sidecar>.spans.pkl`), 0.12 → 0.02 s. **The import-closure walks** used
  `find_spec`, which imported every parent (0.45 s, the mirror among them); they
  resolve names off `sys.modules` and the path finder now, once a process. **The
  two-face trees memo** — bulk-face reads have their own memo
  (`trees._BULK_TREES_MEMO`), so neither read depends on the order and
  `card_reads` / the store need no special case; the 25 precon tunes and the
  audit were unchanged by it. Earlier verdicts: the per-card reads in
  `_analysis/card_reads` stay beside the trees store — reading the four light
  ones (mana, gate, has-trees, self-return) live off stored trees cost a warm
  tune 0.1 / 0.5 / 0.4 s (Blood Rites / Eldrazi Unbound / Sliver Swarm); the
  trees store moves a warm tune by nothing measurable but a cold one, with no
  sidecars attached, by ~0.5 s of its ~1 s of builds; a stored tree carries none
  of the memos reads leave on its nodes (`crosswalk.reads.MEMO_ATTR_PREFIX`;
  `_owner_index` is keyed by node ids); a per-serve slice memo (no gain, two
  serve pages a tune); the collector off for the whole tune (a tune may start
  the signals index's whole-pool build, which makes ~50 cyclic objects a card —
  the tune collects at a 100,000 young threshold instead, measured as fast).

- **The tuner plan of 2026-10-30 and every lever measured after it — settled**
  (2026-10-30 to 31; `docs/plans/tuner-plan-2026-10-30.md` "Progress" and
  `docs/plans/precon-audit-2026-10-18.md` hold each run's numbers). Shipped: the
  commander-need read and its metrics, need pages by cut routing, the
  specificity-first primary, the wide need near tie, the deck-aware
  incidental-job read, the recursion / tutor / quality / theme-strength reads,
  the one instant-speed read, the `copy_ability` concept, the "multipliers of
  the commander" and "counters on the commander" needs, X costs, a Pact's
  payment, a tribal tutor's deck fit; land swaps opt-in. The gate is
  plan-primary (held-out plan-consistent adds ≥ +10; guide adds + job-equivalents
  ≥ −5; cuts ≥ −1; the 25 reported). Measured and held back, don't re-suggest
  without a NEW read: the incidental-job read as first specified, the marquee
  purse, removal-MV slots (C10 / D1 / D2); generic recursion and tutor rows (T1,
  plan −31) and the same rows gated on the plan (PR1, plan −30; patches
  `w41/rows-T1.patch`, `rows-PR1.patch`) — the guides' tutors and recursion are
  plan cards found on the plan's pages; reads-first theme orders S1 / S2 / V1 /
  V2 / V3 (plan +43 to +70, guide adds −12 to −22) and the play-rate + strength
  blend V3b (plan +5; patches `w41/theme-order-*.patch`) — the bar for a retest
  was 0.70 leave-one-deck-out on both pair sources (`w41/pairs-cuts.json`,
  `pairs-live.json`), lowered by Dan 2026-11-01 to 0.65 on adds-vs-cuts alone
  for ONE retest of each against N12: V3 held-out plan +71 but adds −12 and
  job-equivalents −4 (the 25 adds −4); V3b held-out plan +9, adds +1,
  job-equivalents −2, the 25 adds −8 (`w41/sb-*-V3r.json`, `sb-*-V3br.json`).
  **The reorder thread is closed:** no theme reorder by the card reads at any
  strength bar — the reads lift plan cards the guides don't play and the
  play-rate order keeps the guides' adds. Don't re-suggest; the job pages by read score (J1);
  per-source guide down-weighting (the 2026-10-30 plan's deferred item) is
  settled as "consensus reported, not weighted" (Dan, 2026-11-01): the scoreboard's
  consensus and near-miss columns are the view, and weighting the gate's adds
  mid-block would make every prior baseline incomparable;
  P1 / P2 / P3 and sub-theme pages (below). What the tutor and recursion reads
  still can't see is phase's, drafted in `docs/plans/phase-upstream-reports.md`
  (Rhystic Tutor, Grim Reminder, Cleansing Meditation, five unparsed returns,
  Necromancy's flash); by design they leave an ultimate's emblem search (Kaito,
  Garruk) and a self-return riding a made token's ability (Everquill Phoenix).
  The tutor read's six hand-set weights are set (Dan, 2026-10-31).
- **The no-search guide adds' four gaps — closed** (2026-10-30 to 31). Shipped:
  `end_step_sacrifice` and `end_the_turn|you|instant`, the `commander_keeps`
  issue (Sundial in all four guide decks), tutor subjects (`tutor|you|<card
  type>`), ability copiers no longer read as spell copiers (now the
  `copy_ability` concept), multipliers seeing a granted cascade, a paid tribe the
  commander isn't in kept apart from its lane. What stayed unpaged was measured
  and lost: Fabricate and Expedition Map sit on sub pages (sub-theme pages,
  S-A, above); Enlightened Tutor and Moonsilver Key are tutor-row fills (T1 and
  PR1, above); Call the Gatewatch and Firemind's Foresight sit past the 150-card
  page (P2, above). Don't re-suggest a page for them without a new read.
- **A fresh validation set exists and the block's gains hold on it (2026-11-01).**
  Ten never-used precon families with two or more guides each (Necron Dynasties,
  Explorers of the Deep, Tricky Terrain, Tyranid Swarm, Eldrazi Incursion, Family
  Matters, Food and Fellowship, Party Time, Call for Backup, Riders of Rohan;
  `~/mtg/tuner-work/fresh/root`, README there), built by the held-out method and
  never used to design a rule. Scored at N11 and at the block's end (N16): 295 swaps
  / 130 of 193 guide cuts / 38 of 386 guide adds both times, plan 119 → 120
  (`w41/sb-fresh-N11.json`, `sb-fresh-N16.json`): 67% of cuts and 9.8% of adds, the
  held-out 20's 63% and 9.9% at its first score. Use it as the generalization check
  at a block's end, never as a gate; a third set is not worth building until a
  policy passes the gate.
- **The never-admitted adds are triaged; what is left is the guides' own choices
  (2026-11-01).** `docs/plans/precon-audit/triage-2026-11-01.md`: 61 cards (the 84 less
  Ahoy Mateys' 13 and the 10 other tutors), one verdict each, every rules claim through
  the CLIs. 21 recall gaps fixed as reads in three passes (ending at c6552a3f, 8f7e7a1f,
  ec181037, f291a8c4): a token's `player_scope` and an effect for an answered
  target's controller or owner are the opponents' (`crosswalk.effect_actor_scope`,
  `acts_for_answered_target`, `effects_by_actor` — Skyclave Apparition, Spell
  Queller, Darkstar Banisher, Reality Shift, Unidentified Hovership); phase's
  record-level `casting_options` flash (`casts_as_though_flash`, 33 cards; the ledger
  row retired); an opponents'-draw count; the resource needs' missing consumers; a
  planeswalker commander's loyalty need; a commander's own `<type>_matter` trigger
  as a redundancy page; a cast trigger reading the spell's power; the counter-added
  need by counter kind; a commander's own combat-damage trigger asking for grants
  that reach it; a nontoken sacrifice trigger fed by no token maker; Dina's
  "sacrifice fodder with power 5+ at mana value 4 or less" (Kalakscion is a vanilla
  7/2); Mirrormind Crown's parked replacement as a ledger row. Re-based N13 → N15:
  held-out plan +28, guide adds −1 (Witherbloom's add to a near-miss under Dina's
  page), cuts −1; the 25 adds +3. 39 guide-specific: the first-principles ceiling
  (Panharmonicon and Elesh Norn multiply the copied creatures' ETBs, not Satya's
  trigger; Saradoc and Serra Redeemer trigger on face-down 2/2s, a pair read;
  Ephemerate, Approach of the Second Sun, Insurrection, Lurrus and the rest are the
  guides' picks). One settled as ceiling: Secret Arcade // Dusty Parlor under Killian
  makes your permanents enchantments (a static ability's continuous effect, CR
  611.3), and an enters trigger checks the newcomer as it sits on the battlefield
  (CR 603.6a), so each of your permanents enters as an enchantment for Killian; a
  "makes your permanents the commander's watched type" read would admit it, for one
  card in one deck — not built. Don't re-triage this bucket without a new reach profile.
- **Ramp need not land two turns before the commander — settled 2026-11-01 (R1).**
  The 2026-10-30 plan's "ramp MV ≤ commander MV − 2": nonland ramp that lands later
  (`ramp_in_time`, `RAMP_LEAD` 2; never fixing, premium or the commander's lane) read
  as a low-value upgrade target, and the ramp row sourcing only ramp that lands in
  time (branch `block2-value-rules` 5f8a3b9a, `w41/ramp-lead-R1.patch`). Against
  N12: held-out plan −13, adds +1, job-equivalents −4, swaps −9; the 25 plan −12,
  cuts −7, adds −4, swaps −22 (`sb-*-R1`). The guides keep three-mana rocks and
  ramp creatures under four- and five-mana commanders (the body or the fixing is the
  point), and the sourcing filter starves the ramp row on a cheap commander. With
  R2 and the scaling feature, all three value rules are settled: don't re-suggest a
  mana-value rule for ramp, cuts or one-shots.
- **The alternate-commander compare shipped as an advisory (2026-11-01).**
  `deck-tune --compare-commanders`, deck-forge's `compare_commanders` tune flag and
  the Tune panel's table (`_tuner/compare_commanders.py`): every single the format's
  `commander_eligibility` accepts and every legal partner pair (`can_partner`, CR
  702.124f) tuned in the command zone, ranked by post-tune commander fit then issue
  load — the scorecard has no single total, so that is the rank's definition.
  Evaluated against the nine guides that switch commanders
  (`w41/alt-commander-guides.md`, `compare_commanders_eval.py`): the guide's
  alternate ranks first in 1 of 9, above the face commander in 5 of 9, and the top
  pick disagrees with the guide in 8 of 9 (the fit saturates at 1.0 for every legend
  serving a tribal deck's lane). The guides switch for a build's flavor as much as
  for fit; the table says which legends the deck as built supports. Don't turn it
  into a proposal.
- **The off-plan MV ≥ 6 cut changes nothing — settled 2026-11-01 (R2).** An Engine
  card at mana value 6+ serving no viable avenue (not the commander's lane, not
  premium) read as a low-value upgrade target, least played first (branch
  `block2-value-rules` cbae6d1d). Against N12: held-out adds +1, cuts 0, plan −2;
  the 25 adds +1, cuts −1, plan +2 (`sb-*-R2`). The filler and low-value tiers
  already hold nearly every such card; what the rule adds is a handful of swaps the
  guides don't make. Don't re-suggest a mana-value cut rule.
- **Multiplayer scaling is no quality feature — settled 2026-11-01 (SC).** An
  "each opponent" one-shot does its work three times at a Commander table, so the
  spell quality and strength reads got an ``opponents`` feature (any effect whose
  `effect_player_reach` is each opponent, a per-opponent loop or every player;
  `w41/scaling-feature-SC.diff`). Refit on the same pairs: quality leave-one-deck-out
  0.712 → 0.710 (weight −0.06; the feature splits 18% of pairs and the guide add has
  it 40% of the time), strength on the adds-vs-cuts pairs 0.677 → 0.666 (weight
  −0.36). The guides prefer the cheaper, narrower card over the symmetric one at
  the same slot; the fit says so on both pair sources. No gate run (the design was
  refit, then gate). Don't re-suggest an opponent-count feature.
- **No graveyard-hate template row — settled 2026-11-01 (HR1).** A floor-only row
  (one piece, open ceiling) counted by `roles.is_graveyard_hate` (a nonland card
  carrying `graveyard_matters|opponents|` or `|any|`: Tormod's Crypt, Soul-Guide
  Lantern, Rest in Peace; Bojuka Bog is the mana base's) and sourced by the same
  idents' serve, on the T1 floor-only machinery (branch `block2-hate-row`,
  `w41/hate-row-HR1.patch`). Against N12: held-out adds −5, plan −9, cuts +1,
  job-equivalents +2, page recall @30 −30; the 25 adds −1, plan +2, cuts +2
  (`sb-*-HR1`). The row's fill takes a slot from the plan on every deck short of
  it, and the guides add graveyard hate rarely and by name. With T1 / PR1 that is
  every generic template row beyond the Command Zone five measured and lost:
  don't re-suggest a template row of any kind.
- **A tribe's signal profile opens no page — settled 2026-11-01 (TPa / TPb).** Under a
  commander whose plan lane is a tribe, the lanes the identity pool's tribe members
  over-index on (share ≥ RATIO × the pool's and ≥ MIN_SHARE of the members; a Spine
  role, the tribe's own key, a page-only doer and a lane whose subject is the tribe
  excluded) opened as theme pages after the mains and need pages
  (`_tuner/tribe_profile.py`, branch `block2-tribe-profile`, patches
  `w41/tribe-profile-TPa.patch` + `-TPb-main.diff`). The census first: the pool's
  Pirates over-index on Treasure makers (10.5×), Combat (3.8×), combat damage, blink
  and evasion — not on theft, so Ahoy Mateys' 13 theft adds were out of reach of any
  bar. Fitted on the design 25: 2.0× / 10% adds −5, plan −4; 3.0× / 15% adds −2, plan
  −5 (`sb-25-TPa`, `sb-25-TPb`); the better bar on the held-out 20: adds −2, plan 0,
  cuts 0 (`sb-ho-TPb`). A tribe's pool profile is the tribe's generic cards (Treasure
  under Pirates), which the mains already page; the guides' theme adds are the
  deck's, not the tribe's. Don't re-suggest a tribe → lane read; Ahoy Mateys' theft
  and Silverquill's Spirit rebuild are the first-principles ceiling.
- **A tutor is no need-satisfier — settled 2026-11-01 (TU1).** The third try at the
  guides' tutors (after the generic and plan-conditional rows T1 / PR1): a need
  carries the type-line words a quarter of its pool satisfiers share, and a tutor
  whose own-library search names one of them supplies it (Idyllic Tutor the Auras,
  Worldly Tutor the creatures), an unrestricted tutor only the commander's most
  specific need. Measured against N12 (`w41/sb-*-TU1.json`, `tutor-need-TU1.patch`;
  branch `block2-tutor-need`): held-out plan +3 with the tutor arm alone crediting
  48 adds, guide adds −5, cuts −1; the 25 plan +5 (arm 54), adds −12, cuts −2. The
  tutors take the need pages' slots from the cards the guides add, and the gate's
  plan line would have read the swap as plan-consistent by definition
  (`plan_tune_tutor`, the scoreboard's new column, says how much). The guides' tutors
  stay play-rate adds no page prefers. Don't re-suggest a tutor page, row or arm.
  **Stacked with V3b (VT1, 2026-11-01, Dan's ask after the block):** the one pair
  whose single-run sums cleared the plan bar (+9 and +3). Measured together against
  N16 (`w41/sb-*-VT1.json`): held-out plan +13 of which the tutor arm alone 77,
  guide adds −16, job-equivalents −1, cuts 0; the 25 adds −20, plan +24 (arm 69).
  The two losses compound — the reorder lifts the tutors the need page admits over
  the guides' adds — so the combination loses more adds than either alone. No
  other pair sums past the plan bar. Don't re-suggest stacking the block's losers.
- **The commander's multipliers are a need, not a page** (2026-10-31). The
  ability-multiplier PAGE was measured negative 2026-10-30 (its one swap took the
  first upgrade cut: held-out adds 35 → 31). The read that replaced it: a
  "multipliers of the commander" need (`commander_need._multiplier_need`, a
  predicate over `multipliers.multiplier_reasons`' `copy` and `ability` families),
  shipped in N5. The need routes a cut to its own page and gives the E1 near tie
  its reason, so Strionic Resonator, Lithoform Engine and Illusionist's Bracers
  are paged now (Ahoy Mateys' need page holds 141 cards; they sit outranked, as
  the guides' theft adds do there). Ceiling 27 of 807 held-out guide adds. Don't
  re-suggest the page.
- **Sub-theme pages — don't re-suggest without a new read** (2026-10-31, S-A,
  the audit's "Sub-theme pages"). Every built sub and emerging lane sharing the
  theme adds by depth lost the 25 24 adds / plan −45 and the held-out 20 14 adds /
  plan −12: the generic subs' pages take the adds. Ahoy Mateys' theft (the
  motivating case: fifteen guide adds, eight precon cards across `gain_control` /
  `theft_makers` / `cast_from_exile`) is not built even at the emerging tier, so
  no sub-theme rule reaches it; its theft adds sit on the "multipliers of the
  commander" need page now, outranked.
- **The held-back policy patches P1 and P3 stay held** (Dan, 2026-10-31
  grilling: the gate stays plan-primary). `w41/job-blend-P1.patch` (play-rate
  counted twice in the ordering jobs' blend: held-out adds +2, plan −2) and
  `w41/theme-band-P3.patch` (theme upgrades may cost one band more: held-out adds
  +2, plan 0, job-equivalents −5) each gain two guide adds inside the ±3 noise a
  hash-seed rescore shows. A 300-card theme page (P2) converted nothing. Don't
  re-suggest any of the three without a rebalanced gate.

- **A folded held lane keeps its doers — don't re-suggest** (2026-10-30;
  `real-deck-validation.md`, Fynn). When Fynn v4's poison lane folds into
  Deathtouch matters (`metrics.focus`, `same_members`), Infectious Bite stops
  counting as a commander-lane doer. Unioning the doers over every held ident
  cost 4 guide cuts on the 25 precons (712 / 325 / 114); keeping only those
  inside the kept lane's members cost 6 (711 / 323 / 114). The guides cut a
  folded lane's doers: Quick Draw's spell copies and top-deck selection,
  Sultai Arisen's self-mill. No Fynn run cuts Infectious Bite.
- **The "Power-as-damage payoffs" page doesn't read `bite` alone — don't
  re-suggest** (2026-11-01, Fynn validation follow-up). The page turns your big
  creature's power into damage, and the spell is often the dealer: Tiger-Tribe
  Hunter's sacrificed creature, Monstrous Emergence's chosen or revealed one,
  Bloodfire Infusion, Bouncer's Beatdown's greatest power, Foray of Orcs' Army.
  Read through `bite` the page lost 43 cards, about fifteen of them those. The
  lane's `creature` subject now carries only power a creature of yours sizes
  (`crosswalk.power_is_yours`: 183 → 160 cards; Repentance, Solar Blaze, Mutiny,
  Alpha Brawl, Dead Reckoning, Lie in Wait and the self-damage spells leave), and
  the page keeps `damage_equal_power|you|*`. Corpse Explosion stays: a creature
  card of yours, exiled as its cost, sizes it. Left out by the read's own call:
  Too Greedily, Too Deep's creature returned "under your control". (An attached
  dealer was left out too, superseded 2026-11-01: an Equipment's equipped
  creature is yours — equip attaches it to "target creature you control", CR
  702.6a, 301.5a — so Lothlórien Blade bites; an Aura's enchanted creature stays
  out.) `is_bite` reads a triggering dealer off the trigger's watched
  creature (Halana, Kessig Ranger) and a batch's off its sources (Moonlight
  Hunt, Kamahl's Will, Bartz and Boko, Nissa's Judgment, Signature Slam, The
  Bears of Littjara, Judgment of Alexander): `bite` 128 → 136.
- **Smothering Tithe and Pyxis of Pandemonium sit in no stax or graveyard-hate
  lane — don't re-suggest** (2026-11-01, Pass D follow-up). `stax_taxes` /
  `symmetric_stax` read static restrictions and taxes (CR 604.1: casting,
  attacking, untapping, hand size); Smothering Tithe is a triggered punisher on
  an opponent's draw, already `opponent_draw_matters|opponents|` and
  `treasure_makers|you|`. `opponent_exile_makers` is graveyard hate (a
  graveyard exiled); Pyxis exiles the top card of each player's library face
  down and later puts the permanents among them onto the battlefield, already
  `cheat_into_play|you|`. Auton Soldier (`clone_makers|you|`) and Mouth //
  Feed's aftermath draw (`draw_for_each|you|`, `card_draw_engine|you|`) were
  served by the second lane pass.
- **`etb_value_x_recast_commander` keeps one weight for every ETB payload —
  don't re-suggest without a per-payload read** (2026-11-01, Pass D follow-up;
  `self_etb_payload` now reads 4,768 cards). The pair rows reach `deck-rank`
  only (`build_pair_context` has no other caller: deck-tune and deck-forge's
  Find never price them). Inside a deck whose commander anchors the row, it adds
  the same 3.0 to every ETB-payload card, so it never reorders them among
  themselves: Shriekmaw still outranks a scry-1 ETB on its synergy. What the
  flat weight does is lift a weak ETB over a non-ETB card of equal synergy. A
  payload weight needs a job read of the enters trigger itself, which the
  lane's ident doesn't carry (no subject), and of the 25 precons only Death
  Toll (Winter, Cynical Opportunist) and Sultai Arisen (Teval) anchor the row,
  neither through a ranking the gate scores.
- **The voltron floor's `has_other_plan` asks `avenue_spec_for`; the serve specs
  key the signals index** (shipped 2026-11-01, Dan's call: correctness over the
  rebuild a spec edit costs). A signal that opens no avenue — a page-only doer,
  a step-trigger payoff, a subject its theme's serve doesn't count — is no other
  plan, so twelve cards whose only plan opens none keep the commander-damage
  carrier tell (`voltron_matters|you|carrier`, 2405 → 2417: Brass Secretary,
  Parcel Myr, the Hunted cycle, Avatar of Will). `signal_specs/` is in
  `signals_index.signal_source_files` now (`test_includes_signal_specs_which_the_membership_floor_asks`),
  so every spec edit rebuilds the persisted index once. No tune moved.
- **A spell's casting-cost discard is a discard outlet** (Dan, 2026-10-10). The
  optional keyword costs count: escalate (Collective Brutality, CR 702.120a),
  buyback (Forbid, Demonic Collusion, CR 702.27a), flashback (Conflagrate, Twinned
  Vision, CR 702.34a), as Sabin's blitz does (CR 702.152a). Jump-start (CR
  702.133a) and retrace (CR 702.81a) count too; phase leaves their discard
  untyped, so `discard_outlet` reads them by keyword name behind a
  `retirement_canary`. A mandatory additional-cost discard counts as well
  (Tormenting Voice, Thrill of Possibility, CR 601.2f): you choose the card and
  when to cast. So does a discard that is one choice of an either/or cost (Bitter
  Triumph, Bone Shards, Lightning Axe: "discard a card or pay …"), since you may
  always choose it. `discard_outlet` reads each off the spell's merged `unit.costs`.
- **A random discard isn't a discard outlet, but it still makes discards** (Dan,
  2026-10-10). It can't be aimed (CR 701.9b; Flowstone Flood's buyback, Goblin
  Lore, Amok), so `discard_outlet` skips it in every arm, the kept text mirror
  included (`crosswalk.discard_is_random`). `discard_makers` (loot and rummage)
  keeps it, because a "whenever you discard" payoff (Drake Haven) fires whichever
  card goes (Burning Inquiry). A chosen opponent's discard is not yours either
  (Fervent Mastery, `lanes._shared._choose_opponent_bound_discard`).
- **Swarmyard Massacre's `scaling_pump` stays** (2026-11-01): the lane asks
  whether a P/T change scales with a board count (CR 107.3, 613.4c), and its own
  corpus adjudication admits a scaling shrink (Dark Salvation's "-1/-1 for each
  Zombie"); Swarmyard's -1/-1 grows with your Insects, Rats, Spiders and
  Squirrels, the board the deck builds. (The bump's other policy questions were
  fixed the same day: an opponent's lifegain, the attack-less voltron carriers,
  Aura enchant, one creature's Auras, a parked loot, a self-exiling trigger.)
- **Empower Jace is no graveyard maker** (2026-11-01): the Jace token it makes
  (only when you control none) surveils through a "[−1]: Surveil 1" loyalty
  ability beside "[−3]: Draw a card"; the 28 empower cards (Protege's Awakening,
  the Way of the … cycle) build a Jace's loyalty, and a graveyard page that
  served them would serve a planeswalker plan. `graveyard_makers` reads a fill
  the card itself makes (surveil, a mill, a discard cost).
- **Upkeep-payment discards aren't discard outlets** (Dan, 2026-10-09): echo's and
  cumulative upkeep's discard (Deepcavern Imp, Rakdos Headliner, Vexing Sphinx) is
  a forced payment to keep the permanent, not a discard you make on demand (CR
  702.30a, 702.24a); `core._UPKEEP_PAYMENT_KEYWORDS` reads only their life costs.

- **Two-arm lanes** (a structural arm OR a `synth_<key>` reference-arm concept, 91 of
  279 lanes): stable by design, not debt (ADR-0038 amendment). Don't tabulate or
  rename them.
- **Judged in good shape by the 2026-09-17 review:** `theme_presets` (a registry over
  signals; removal isn't duplicated), `cut_check`, proxy-printer's layout and Fetcher
  seam, `phase_bump`, `testkit`, `agent_bridge` / `events`, and the tuner's classify,
  shape and bracket modules.
- **Firebending isn't ramp** (Dan, 2026-10-09): not a creature with firebending
  (Uncle Iroh; `firebending_makers` is out of the ramp preset's keys), a maker of
  firebending tokens (Fire Nation Attacks, Firebender Ascension, Cruel
  Administrator, Fire Nation Occupation) nor a grant (Sozin's Comet, Fire Nation
  Turret, Fire Nation Cadets). The mana comes only as the creature attacks and lasts
  until end of combat (CR 702.189a), so it doesn't speed up the curve.
- **Symmetric shields aren't protection** (Dan, 2026-10-08): `roles.protects` is
  protecting YOUR board, so a permanent's shield over every player's objects alike
  (Crumbling Sanctuary, Plated Pegasus, Well-Laid Plans' parked prevention) stays out; a fog
  you cast and an optional shield you aim stay in.
- **Every strong candidate from the 2026-09-12 review shipped** (ADR-0045 to 0050,
  plus ADR-0041 and ADR-0013 finished).
- **Left by the five rulings built** (ADR-0070, "five rulings built", 2026-12-06): (a) and (b)
  CLOSED in the slice's follow-up commits (the removal row's floor in events reads
  `outcomes.never`; G76: a vote whose every arm removes is never "never" for a row's label);
  (c) Fraying Line's "without a rope counter" reads the board's stated share on both sides
  (`Board.with_counter`), not the rope counter it puts on a creature of yours as it enters (your
  side loses one fewer creature: not read; read so, pooled, your side would be about 0.885 /
  1.035 / 1.673 on limited / Brawl / Commander against the built 1.157 / 1.202 / 1.822, the
  review's finding 4; `impact.own_counters` already reads a "with a counter" narrowing the
  card's own placements set). (d) `impact.own_stay` scales every stay the board
  holds, a made token's included, and only the removal number reads it (Pillar Tombs of Aku has
  no other number); a per-card stay factor where the card's own stay is read would be narrower.
  (e) `reads.leaves_as_it_enters` repeats part of `reads.removes_its_card`'s walk, read for the
  counted cast; `terms._completes_a_move` and `supplies.from_hand_to_library` each test a move
  from a hand into a library (the slice's quality review). (f) CLOSED by G75 (Uro's mana reads
  its land once).
- **Left by small fixes, part one** (ADR-0070, "small fixes, part one", 2026-12-06). Pharika's
  Spawn CLOSED (a `misparsed_shapes` row types its parked escape replacement and linked trigger;
  0 on the counted cast). `reads.leaves_as_it_enters` narrowed to an enters trigger the cast
  sets off (Treacherous Pit-Dweller out; 13 cards to 12); Sleeper Agent kept on purpose (a gain
  of control ends its own triggers for its controller, CR 603.3a). Open: (a) STANGG, KNOWN
  WRONG: "Exile that token when Stangg leaves the battlefield. Sacrifice Stangg when that token
  leaves the battlefield." phase types both delayed triggers as the enters trigger's own
  instructions (no delayed form for "when … leaves the battlefield" anywhere on its card data;
  Mysterio, Master of Illusion's "Exile those tokens when ~ leaves the battlefield" likewise),
  so the read stays true on it and every number reads Stangg sacrificed as it enters (your side
  0.594 / 0.736 / 0.826 limited / Brawl / Commander, the token exiled at once);
  `test_known_wrong_stanggs_delayed_sacrifice_reads_as_it_enters` fails once the read leaves the
  sacrifice out. (b) Lanes do not read a cast-variant condition on an enters trigger: Pharika's
  Spawn now carries `self_etb_payload` and `recast_etb` for an edict only an escape sets off, as
  Earwig Squad (prowl) and the evoke cards already do. (c) The parked edict's "non-Gorgon" is
  not read (the recovered link has no narrowing), moot on the counted cast. (d) An Equipment's
  carrier as a supply (G51, G73): the shared whitelist word (`deaths.waits_for_its_carrier`)
  goes when it is read; the removal and mana numbers already read the share of turns you have a
  creature to carry it (`Board.carried`), card draw does too through `impact.paced`.
  (e) `reads.set_off_by_its_cast` (an enters trigger naming no origin zone) is read only by
  `leaves_as_it_enters`; the other readers of `reads.is_self_enters_trigger` (`deaths`'
  `own_moment`, `reads.unit_repeats`, `mana`, `job_quality.ramp`, `_tuner.metrics`) still take
  "When this creature enters from a graveyard" (5 cards) or "from your hand" (1) as set off by
  the cast: to measure. (f) The slice's quality review (no behaviour): `_PLAIN_BODY` and the
  escape trigger's fields repeat `_sub_body`'s dicts; the
  "AttachedTo on an Equipment" test is written four times in `deaths`; the literal "a
  condition" beside `legacy.A_CONDITION` there; the parked-ability drop repeats the `grants`
  block in `correct_misparsed_shapes`.
- A creature Saga (Summon: Knights of Round) is sacrificed once its lore counters reach its final chapter number and no chapter ability it sourced is still on the stack (CR 715.4, as `rules-lookup --rule 715.4` returns it), so its stay ends by its own rule at about 4 own turns; the body number and the protection number both read the general creature stay past that point (1.98 points on the protection number).
- The conjures the parked-conjure slice left parked (odd offers 3 to 6 (a), 2026-12-18): Agent of Raffine ("a duplicate of the top card of their library"), Ulder Ravengard, Marshal (a target), Lurker in the Deep and Snowborn Simulacra ("each of"), Vona de Iedo (a rider inside the clause), Glimmer Hoarder (a lead verb), Soul Servitude (a conjure after a parked "you may discard"). Each needs phase's entry to hold the missing shape or a second instruction.
- The random and by-name conjures (Change the Narrative, Undercity Plunder, Clone Crafter, Roalesk, Lae'zel) stay parked: phase's `Conjure` has only `name` and `duplicate_of` entries, no random field (ruling 1(a), parked-conjure); their prismatic riders stay parked with them.
- Type Thoughtsteal Sprites' draft with its opponent's-turn condition (parked-conjure, ruling G262): phase drops "during an opponent's turn" from its trigger (`condition: null`, `constraint: OncePerTurn`), so `misparsed_shapes._parked_conjures` leaves the clause parked and its card-draw figure stays main's 0.5625 on limited; typed with the condition it could read at the opponent's-turn cast rate, not the rate of any cast of yours.
- Five lane losers of the parked-conjure slice no test pins (Chomping Mastasaur, Solitary Defiance, Thayan Evokers, Gravitic Herald, Preponderant Pearl): proven by the quick run and by their paper kin only, not in the snapshot.
- **PHASE ISSUE (the owner's to file):** "Spells you cast ... can't be countered" on a permanent
  typed `CantBeCountered, affected: SelfRef` (Thryx, the Sudden Storm; Cunning Nightbonder;
  Spider-Punk): a group's line typed as the card's own. The correction layer rewrites it
  (`misparsed_shapes` `_group_uncounterable_lines`, canary
  `test_a_group_line_typed_as_the_cards_own_canary`); retire the row when phase types it right. On Thryx, the Sudden Storm and Cunning Nightbonder
  phase also drops "cost {1} less to cast" from the same line.
- The `misparsed_shapes` row for a group's "can't be countered" line reads its qualifier
  fail-open (an unread word, "and abilities" today, is dropped and the filter widens): make it
  read every word or mark the node unread.
  At merge (2026-12-19): `uncounterable_impact._ORDER` does not rank the `quick pass` status (a kept
  part of a quick-pass figure would take the share's better status): the quick pass's batch 1 adds it
  with a test (G289); ward's own status becomes quick pass in the "quick-pass switch".
- The quick pass's discard: Or filters, subtypes and "instant or sorcery" read no hit share (18 played cards); several chosen cards from a revealed hand; X / counted discards (Mind Twist); every player's step triggers (Bottomless Pit); ExileTop with an And/Or-target permission (Narset, Triple Triad) left out.
- The quick pass's draws batch, after its review (G293; ADR-0070's amendment "the quick pass: an opponent's cards lost"): (c) A card exiled from a hand that its owner may still play (Elite Spellbinder, Zero, Incorporeal Sensate, Invasion of Gobakhan: 3 cards, 0.090%) has no reading of its own: the tax and the share of copies the owner pays it. (d) An optional payment's unit waits for its effect's number (Inti, Furyblade Vampire, Olivia, The Restoration of Eiganjo's chapter II, Ghitu Embercoiler: 5 cards, 0.066%): the unit stays not covered until the pump, the counter, the return or the seek is read.
- The arrivals words the quick pass leaves (batch Q4): `OWN_EXILE` (the card's own exile holds another family's events of mixed kinds, and no input reads their creature share) and `NO_VIEW` (the zones the tree leaves unread: a delayed "return it", Chaos Warp's owner; no defensible supply).
- An each-player put from a hand or library has no snapshot card without lands, so the `_uses_reads` each-player rule in `arrivals_impact.py` has no failing test (mutation M6 survived and was dropped).
- Repeating noncreature puts (Goblin Engineer) and the repeating every-graveyard ultimate (Liliana Vess) stay unsized in the arrivals number.
- The arrivals link-reader slice (scored): phase's tree types the put card's land filter (`RevealedHasCardType`, `SearchLibrary` with a typed filter, `TrackedSetFiltered`), but the link reader `recursion_card_types` (`enters._types`) does not follow the put's revealed-type condition or a tracked set's filter, so the link carries no type. Extend that shared read (no correction-layer rows): it types the 15 land puts, Lurking Predators, Doors of Durin and Tezzeret, Master of the Bridge, and the graveyard puts (Tergrid's "permanent card", The Restoration of Eiganjo, Malakir Rebirth); Fragment Reality's put is its target's controller's (CR 110.2a; the link reads it as yours). Until then the quick pass's rows leave such a put with the word "the put card's type is not on the link (untyped in the text, or on a condition the link does not read)" (G292, G299).
- The narrowed searches' reading at the narrowed share (decision 77; G291.6): a search or hand put narrowed by a subtype, a name, a shared quality or a chosen type stays unsized in Q4.1 and Q4.3; read it at the narrowed share, not 1.
- **Whom a boost reaches and when it holds, what is left of batch B8** (2026-12-22; `drafts/work-order-reach-and-when-2.md`, section 6): counted boosts
  (0.89% of limited's play: a kind you control read from `kinds_held.json`'s counts first), a static on itself (0.20), seven cards in the graveyard (0.05),
  N attackers (counted in `turn_counts.json`'s `attackers`, read by nothing yet: Champions from Beyond, Team Avatar), lords at their sets' share (G466 (2)),
  a kind the card makes itself (Inside Source), Rooms unlocked, a counter that lands on a made body (Badgermole, Great Ugly-Looking Goblin, Emil). Bulwark
  Ox's counter reads its attack trigger as if always saddled.
  Left by batch B8c: counts no file holds (permanent, instant and sorcery or all cards in a graveyard: Gran Pulse Ochu, Spontaneous Mutation; Foods, Gates, Shrines; your
  hand; attackers, whose shares `turn_counts.json` holds; a creature's own power or counters), shrinks by a count, and the rents that fall with size on turns 2 and 3. The `enters` `Creature` row counts any id in the creature lists (read by nothing): filter it at the next rewrite.
- **Quick pass Q2's left-outs** (2026-12-19; ADR-0070's amendment "the quick pass: one-turn boosts by rule").
  1. Gwaihir, Greatest of the Eagles' link is the created token's granted attack trigger, read on its end step: a misattribution in `boosts.py`.
  2. A loyalty ability's one-turn boost is unsized (`ability_boost_impact.LOYALTY_COST_UNREAD`, G297): `loyalty` / `loyalty_wait` are None or 0 on boost links. Put the loyalty cost on the link; then the plus and small minus abilities read the pooled thin cell and an ultimate stays out.
  3. Q1.3's admission of rare conditions (Thrashing Frontliner's "attacks a battle"; Doctor Strange is refused now, a high threshold).
  4. A self-arrival zero answer, for when a card does it (no card in the bulk boosts only itself on its own arrival).
  5. Keyword-only (17), `MIXED` (33) and multi-target (9) one-turn boosts.
  6. The modal choice count is not a tree field (a "choose two" charm reads x 1/modes: low).
  7. K2 (G309): Turn Inside Out (manifest dread), Academic Ascent (Empower Jace) and Arcane Archery (a boon) read COVERED by their pump alone though the other effect of the card has no link and no word: the meter's unit rule, kept and disclosed (the bodies batch and the generic events family read two of them).
  8. A trigger that spends the card's OWN counters (a use capped by them: Atraxa's Skitterfang's oil counters) is read every turn by rule; its one card is out by the keyword choice, so no played card holds this now. Put a cap on the use when one does.
  9. K3 (G309, counted over the played pool on limited, changed nowhere): main's OWN M-T2 readings that size (a) a unit that folds more than one keyword beside `ChooseOneOf`: 1 card (Shifting Ceratops), and (b) a one-turn pump of a narrowed pick in the trick run's rows: 4 cards (Built to Smash, Evasive Maneuvers, Run Amok, Tactical Advantage). Decide whether they read as the Q2 rows now do.
  10. The reflexive clause's condition is carried by `reads.effect_reflexive_condition` only for an `And` of "When you do" and another condition; a bare "When you do" (Inti, Seneschal of the Sun's "put a +1/+1 counter ... It gains trample") gates its later sentences by no condition read.
  11. The K1 cards' own arrival (Théoden, Erkenbrand, Beregond of the Guard, Appa: "Théoden OR another Human enters") is a sure event the arrival rule could read; it is unsized with the rest now (LOW, inside G309.7).
- The quick pass Q5b (settled in ADR-0070's amendment "the quick pass: narrowed and returning counters", counts from baseline `1d6e2cc53`, Brawl rows, nonland): (a) one-shot mana a permanent adds, 55 cards, 0.533% (18 alone): read as a ritual's measured pooled share (decision 68), QUICK; Goldspan Dragon's Treasure is a token link, prove no mana is counted by both on five cards. (b) A sweep's count on Brawl and Commander, 22 cards, 0.300% (10 alone): `Board.their_permanents({type}, turn) / opponents` for artifacts, enchantments and lands, QUICK, not scored; planeswalker or battle sweeps and your own side stay unsized. (c) A tax on the opponents' casts of an unmeasured kind, 13 cards, 0.151%: a union of card types (2 cards) reads THEIRS' rows added, QUICK, low; a spell that targets (6), a card cast from exile (4), "in any zone" (1), an intersection (1) stay unsized. (d) Not-lifted counters on Brawl and Commander (12 + 13 cards, 0 alone): the one-opponent reading as the QUICK figure (G303 offer 8.4 (a)). Restricted mana of a kind with no cast-rate row (34 cards) stays unsized (decision 13).
- C4 proper: re-cut report 1h's `narrowed_split` (`counterspell_inputs.json` meta, text only) into pinned figures by arm (noncreature 0.244, instant or sorcery 0.018 thin, a noncreature permanent type 0.854, by mana value 0.714); it would upgrade Q5.1 (Negate's measured term about 0.146 against the quick pass's 0.072).
- The quick pass's batch Q5c (ADR-0070's amendment "the quick pass: a card's own cost cut"), left out: own cuts by a count no play table carries (differently named lands, Caves, card types in a graveyard, life lost, your creatures by power; the graveyard, attacker and target cuts are read since batch B2, `cost_impact.deck_count`, `data/cheaper_casts.json`: shares re-derived blind on 2026-12-22, each within 0.015; the readings on them stay quick pass, the control, use share and later steps being stated; the count cannot tell the two {X} spells in it, each share moving by under 0.01; `returned` read as code only, erring high), web-slinging as a row of `cost_changes.OTHER_COSTS` (no cast counted), what a cheaper cast's earlier turn is worth (plot's free turn, madness's kept card, sneak's attack), the opponent's state (Hagra Mauling, Red Alert!, Heroic Return, Avenge: G332: typed, and out by rule), the "Desert" land-subtype match (Cactarantula), Mental Modulation's dropped "during your turn" (a `misparsed_shapes` row).
- The quick pass's batch Q5c fix round 2 (G341), open: (a) the creature-subtype mark (`COND_CREATURE_TYPE`) has the same either-or blindness the other-subtype mark had (an Or with an arm that names no creature type): 2 played cards hold it out (Oura, the Imitator; The Indomitable), not touched because it would move merged families; (b) Brass Knuckles' condition is filled by a subtype the card itself makes (its cast copy is a second Equipment): it reads unsized with the type-match word, a mark that spares a self-made subtype would give it its figure back; (c) a negated subtype ("non-Angel": Skyline Savior) and a card's own Aura status ("if this permanent is an Aura": Erebos's Emissary, Everflame Eidolon) reach the other-subtype mark, no figure moved; (d) phase types the card type "artifact" as a subtype on Tezzeret, Cruel Captain ("if it's an artifact creature", a condition on the target's quality): a `misparsed_shapes` row, or the upstream fix (a phase issue for the owner's list).
- The quick pass's batch Q5c fix round 1 (G336), open: (a) "you weren't the starting player" (Unnatural Summons, Surgical Metamorph, Phantasmal Extraction; three cards across families) reads at the condition value though its share is known (opponents over players): its own small slice; (b) a target's quality is admitted on the boost rows (`TargetMatchesFilter`, `HasObjectTarget`): it predates the batch; (c) `slice-kit census --all` fails on a duplicate card name (Aang, three times): a tool queue item.
- A "spells delayed" unit for a counter that returns the spell to the hand (Remand) or exiles it with a return (Delay): events, no worth; G310.2 leaves them out of Q5.2. Also the cost-feature gate (`cast_turn.cost_feature`) does not see Fierce Guardianship's free cast or Louisoix's Sacrifice's additional {2}; Spider-Sense reads on limited only (its web-slinging cost is not lifted on Brawl, the coverage board).
- The quick pass's batch Q3 (G304; ADR-0070's amendment "the quick pass: lasting boosts on itself and keywords"): (a) a haste grant to your creatures stays unsized until a power column is cut into the mix (Lightning Greaves, Swiftfoot Boots, Samut, The Fire Crystal); (b) a station tier's keyword needs a body read for a Spacecraft (a slice of its own); (c) a test card for a printed keyword a static re-grants (none in the played set); (d) riot granted to your creatures reads no arm (a chosen arm; Rhythm of the Wild); (e) the unearth / return haste timing.
- The quick pass's batch Q3 fix round 1 (G313, G317): (a) when a conditional haste on itself is read, the arrival attack's power omits the static's own +N/+0 (Ghitu Lavarunner, Goblin Tomb Raider, Óin read low); (b) `CONDITIONAL_SELF` also names an admitted condition whose lifted reading is 0 (Briarbridge Tracker, Nesting Bot), a word that misnames the reason; (c) Coralhelm Commander reads a NEGATIVE quick figure (a flying grant on a level-up body, weight 0); (d) Timber Paladin's exclusive arms ("exactly one / two Auras", "three or more") are summed, not marked exclusive: the tree carries no `exclusive_arm` on them (weight 0); (e) `loses_abilities` is read by the keyword-counter word only: a lasting loss of abilities beside a boost is unread elsewhere.
- The quick pass's batch Q3 fix round 2 (G324): (a) one static whose two arms reach separate creatures (Dion, Yuna, Sylvan Advocate) keeps its better arm, LOW by under 0.08: the arms' sum is owed in principle (G313.1 does not ask for it); (b) Ramunap Hydra's "Desert card in your graveyard" is still read (`QuantityComparison[ZoneCardCount]`, threshold 1): the deck's other cards (G291.6), weight 0; (c) the completed-dungeon cards (Cloister Gargoyle, Nadaar) carry the type-match word, which does not fit a dungeon: a word of their own.
- The quick pass's batch A6, scored kinds not built (each its own slice; `labels` sees each): S1 a creature blanked or locked (RemoveAllAbilities static and effect, 33 cards, 0.668%; Pacifism itself is unread today); S2 a permanent stolen (GainControl, GainControlAll, ChangeController, 40 cards, 0.201%; `deaths.py` lists GainControl among never-a-departure kinds); S3 zone moves phase types bare (ChangeZone, ChangeZoneAll, Bounce, BounceAll, 51 cards, 0.268%); S4 damage the readers miss (DealDamage: Bonecrusher Giant's Stomp, Curse of Shaken Faith).
- A cast lock's arrival turn reads 0 (a lock cast before combat closes the rest of that turn), Teferi's own-turn part (sorcery-speed lock on the opponents' own-turn casts) is unread, Grand Abolisher's activation lock (Myrel, Shield of Argive's too) is dropped by phase from the same static with no node and no parked mark, so both cards read COVERED on a half-read static (G333: the correction layer marks the dropped half, a tree slice of its own; a phase issue for the owner to file), and a conditional lock (Conqueror's Flail) is unsized. On Brawl and Commander the frequency is carried from limited, direction unread.
- The generic events family, from the fix round's verification (G331; `verify-quick-pass-events.md`): (a) an ability a unit HANDS OUT (an emblem, a boon, a perpetual or granted ability) is counted as one event, its contents unread: 57 played cards, 24 of them covered: read the handed-out ability by its own family; (b) Show of Confidence still reads ONE event where its text copies by a count (phase types no repeat; Brass Knuckles and Combadge share its tree shape, so no structure keys it: a correction-layer row); (c) Ral Zarek's -7 is covered by the coin flip's event while its extra turns are unsized; (d) Increasing Vengeance's flashback cast reads one copy where the text copies twice from a graveyard (the second-cast family); (e) words: Sandswirl Wanderglyph, Champions of Minas Tirith; (f) the verifier's mutation M2 survives (no played card differs): a real-card test for it.
- **The generic events family's left-outs** (2026-12-19; ADR-0070's amendment "the quick pass: the generic events family"). Harness (The Soul Stone, The Mind Stone: 2 cards, 0.364%; OUT now, decision 84's kin; a no-value key N20 if wanted; offer 2); mixed units (an IN effect beside an unread one, 74 units on 72 played cards; 75 on 73 counting nested instructions); Meld's counterpart (the other card of the pair, the deck's other card: unsized with `COUNTERPART`, G291.6's kind); the counted repeats phase does not type (Show of Confidence's "copy it for each other instant and sorcery spell you've cast": a correction-layer row; any other untyped repeat reads one event until then); one rule for modes across the three events families (HIGH today); Virulent Silencer's "a player" of combat damage (left unread, not theirs); a unit's mode share for events (spree or modal reads the ability's whole uses; one rule for the three events families; offer 4).
- The quick pass's second stack, from the review of the stacking itself (G340; 2026-12-19): (a) "kept from a counter" (`uncounterable_impact.kept`) counts abilities a counter never takes: Balustrade Wurm's return from the graveyard (the events family's part; CR 701.6a: to counter a spell or ability is to cancel it on the stack; that return is an ability used from the graveyard, not the spell its "can't be countered" line protects) and Emrakul, the Promised End's cast trigger (by its ruling): INFO only, no covered class rests on it; (b) the lift filter in `quick_pass._rows` has no test of its own (a mutation that takes every row is equal on 3,976 played boost and protection cards); (c) `counter_impact.RETURNS_LATER` also takes a return to the library's BOTTOM: no played card has it, the kind is unruled; (d) three `written_by` asserts in `test_links_quick_pass.py` are weaker than each batch's own were.
- The quick pass's batch Q5b (G323; ADR-0070's amendment "the quick pass: one-shot mana and sweeps"): (a) kind (3), a tax on the opponents' casts of a union of card types (Aura of Silence, Dovin, Hand of Control: 2 cards), is its own small order after Q5c merges (the union as the sum of `own_cast_rates.json` THEIRS rows; Aura of Silence's artifact + enchantment double-counts an artifact enchantment, HIGH); (b) about 20 repeatable mana abilities the link marks one-shot (transforming cards' tap abilities, Basalt Monolith, Mox Tantalite, Loot, Kessig Naturalist, Arlinn's +2) keep `ONE_SHOT`; the link fix is a scored slice of its own (the ramp lanes read `ManaLink`); (c) `test_links_one_shot_mana_and_sweeps`'s back-face guard has no snapshot card (its mutation survives): a card needs adding by `build-card-snapshot`.
- The quick pass's batch Q5b, after its review (G337): (a) Druid of Purification is covered on phase's `DestroyAll` misparse of "each player may choose one" (a `misparsed_shapes` row, its own slice; weight about 0). (b) Keldon Firebombers ("except for three") and Bend or Break (half the lands, opponent-chosen piles) are the link's misparses (unplayed). (c) Jeweled Lotus ("only to cast your commander") and Niko Defies Destiny ("only to foretell") carry a restriction the mana link does not record, so they read as free mana (unplayed, HIGH). (d) Culber and Stamets ("choose one": a counter or two mana) reads both modes whole in two families (boost and mana): the cross-family rule for a modal card, 0.0007%.
- **How many of a kind you have, what is left** (2026-12-22; ADR-0070's amendment of that title): made bodies (incubate, earthbend), a card's own
  cut and X counters read it since `board-counts`. NOT BUILT (`drafts/work-order-board-counts.md`, section 4): D, doubled power (Mr. Orfeo,
  Mightform Harmonizer, Roar of Endless Song, Targ Nar, World War Hulk); E, "mana value up to its power" (Fiendish Panda, Alesha); F, a counted
  discard (Arcane Omens, Rush of Dread); G, a card's cut of its own ability's cost, to be READ (G602 B); the creature token count's X (G592: Form a
  Posse). Section 5 stays open: shrinks by a graveyard (Spontaneous Mutation, Song of Stupefaction), Disturbing Conversion (phase leaves its X
  unbound), equipment attached (Bruenor, Kellan), Kalain, cards exiled with it (Saheeli's Lattice, Sunbird Standard, Unlicensed Hearse),
  Corrupted Shapeshifter, Monstrous War-Leech, counts of two kinds joined (Honored Dreyleader, Spire Mechcycle, Cid), how many you choose
  (Orphans of the Wheat, Garnet), Chainsaw. A spell's mana value (Chrome Host Seedshark) and X counters on creatures nobody names (Valgavoth's
  Onslaught) keep their words.
- **How many of a kind you have, after its review** (2026-12-22; the same amendment): (a) "that many" is read as ONE, a floor, for every event: read
  the amount by its source (a creature's damage: its power; life gained, damage dealt or prevented: the event's own amount), far under today
  (Hungering Hydra, Vigor, Nykthos Paragon, Ageless Entity, Selfless Squire); (b) every X size is read at the MEAN mana split between two levels
  (`how_many.x_paid`, G258's reading), not at the spread of your mana by turn: HIGH where a band's ceiling follows; (c) "your creatures that died
  this turn" reads tokens' deaths as almost none (17Lands files almost none, TRAPS.md): LOW; (d) a token's face holds its other card types among its
  subtypes (`token_bodies.token_face`), so `is_type` denies them: only the count of itself reads them there.
- Counted boosts, after Q6a (G339): (1) one-turn counted boosts by an ability, attack or enter/cast trigger (`ability_boost_impact.COUNTED_WORD`; Craterhoof Behemoth, Eagle of the Great Shelf, Pathbreaker Ibex, Rampaging Brontodon, Tyvar, Radha, Nissa), reading every link of the unit; (2) B6c: a count the card feeds itself (its own power or counters: Ouroboroid, Aerith, Chainsaw) and a doubling (row 41); (3) B6b: your artifacts / enchantments (`noncreature_supply.json`, limited only) and creature cards in your graveyard (`graveyard_supply.json`): Storm-Kiln Artist, Krang, All That Glitters, Ethereal Armor; (4) a count of one creature type (`COUNT_TYPE`; needs the subtype as a fact and decision 77's measured type share); (5) row 59, an X amount, unsized. (6) a 0/0 creature whose whole body is the count reads nothing (Flourishing Bloom-Kin, Molten Man), with the Q6a2 kinds; (7) Leonardo's count of your creatures given THIS creature out ("1 + the spread of the others"), not given any creature out (low by up to x1.54).
- The quick pass's third stack, at its merge (G342, G346, G348; 2026-12-19): (a) limited still reads the three "keep a choice" sweeps as lands removed (unplayed cards, older than batch Q5b; Brawl and Commander read none since its fix round); (b) the mana link marks a repeating delayed trigger's link `repeatable=False` (Pyre Rhymer // Molten Tide, Reckless Blaze, Selesnya Loft Gardens; CR 603.7b): batch Q5b refuses them the one-shot figure by the delayed form, the link fact itself is still wrong; (d) the quick-pass table's `written_by` omits the table scripts of batches A1 and Q6a; (e) `ability_boost_impact._stacks_cross` is now "the card's own creature body below the top band" and could be inlined at its one caller; (f) the stack's tools (`stack_apply.py`, `merge_quick_pass_table.py`, `suite_locked.py`, the interdiff script) live outside the repo, untested.
- The rules refresh to the release of 2026-11-06 (G351; 2026-12-19), what it left: (a) five lane comments cite numbers no release since June holds (`121.4a` and `701.36c` in `lanes/mana_and_wipes.py`, `602.5f` in `tree_synthesis/value_engines.py`, `702.151j` in `lanes/counters_voltron.py`, `707.4a` in `_card_ir/recovery.py`, with their tests' comments), and twelve cite a section for a subject it never held, kept as written (`720` / `720.1` for "gain control" in `lanes/counters_voltron.py` and `crosswalk/core.py`, for a land put in `tree_synthesis/mana_ramp_lands.py` and `_card_ir/supplement.py`, for a restriction in `tree_synthesis/control_stax.py`, for a discard in `membership_floor.py`, and four in `test_crosswalk.py`): each needs its rule looked up; six more of the kind were fixed by subject (the initiative, CR 727; day and night, CR 732; stickers, CR 123); (b) `data/own_cast_rates.json` (a measurement's output, kept to the byte) still cites the Siege rule by its June number in a note (now 310.12b), and the old ADR assets under `docs/adr/assets/` keep the numbers they were written with; (c) CR 605.1a now also requires that a mana ability's cost and effect move no card to or from a library: whether phase's typing of mana abilities follows it at the pinned tag is unchecked (an ability that mills or draws as it adds mana); (d) meld cards are no longer double-faced cards (CR 713.1): `card_classify.FRONT_FACE_LAYOUTS` lists the meld layout beside the transforming and flip ones for how a card is cast, which the change leaves true, but any text calling a meld card double-faced is now wrong and was not searched for; (e) the quick-pass and effect-events tables' writing scripts (outside the repo) still print the June numbers of their rows: a regenerated file fails the tables' pinned digests; (f) the cite checker (`cr_recheck.py`, `cr_map.py`, `cr_packet.py` in the toolbox outside the repo) is untested and not in the kit: a test that every cited number resolves needs the rules file, which CI lacks.
- Body timing (decision 94; ADR-0070's amendment "a body reads the board's own cast timing"; 2026-12-19), what it left: (a) `body_presence.profiles` and `weights` redo `impact.cast_turns` and `turn_weights` (the reviewer's minor duplication: one shared walk is owed); (b) the net body (decision 95) is planned and checked and HELD by the owner (decision 97: a uniform cut of every body moved no ordering on 20 Brawl decks); (c) a work order writes its `slice.toml` (this one had none, so the pre-review ran only at the merge).
- The value tests' first review of real scores (2026-12-19; the 20 opened Historic Brawl decks, each deck's ten highest and lowest scores read by oracle text): sixteen misread figures on main, each its own small slice: Black Market Connections' life reads about six times low; Grist, Voracious Larva's back-face tokens are read on every copy; Kroxa, Titan of Death's Hunger and Liliana, Waker of the Dead: an opponents-only loss read as everyone's; Kroxa, Phlage and Uro: the escaped copy is still charged its sacrifice; Liliana of the Veil and Planetary Bombardment: aimed effects read as `yours`; Bone Shards, Eject the Warp Core, Goblin Bombardment, Stadium Headliner: a cost's sacrifice partly read as an effect; Moonshadow, Norin, Swift Survivalist, Lunarch Veteran: charged a departure; Chandra, Awakened Inferno's emblem and Maddening Hex read as your life; The Sibsig Ceremony; Crippling Fear; Inti, Seneschal of the Sun. Suspect draw readings, unread: Palantir of Orthanc (an opponent's choice between a mill and a draw) and Up the Beanstalk (a cast trigger for spells of mana value 5 or more, read at a broad rate).
- A removal or body link carries no MODE: a "choose one" card's modes are all added by anything that sums a card's figures (the value tests' rule T3 could not be built), and no key joins a link to its figure's part. `slice-kit values --all` writes about 33 thousand of 293 thousand rows two or three times.
- A saved mana that had a use (decision 114; ADR-0070's amendment "a saved mana that had a use"; 2026-12-20), what it left: (a) the share is BORROWED from made extra mana (`data/mana_use_share.json`), stated: a measurement of how often a saving is spent, if it ever changes picks; (b) the share is read at the turn's MEAN saving (the whole-row walk is convex on turns 4 to 20: likely LOW where savings vary; on turns 2 and 3 the third row sits below the second, so a three-mana saving reads less than a two-mana one there: a fault the mana tokens share, older than the slice); (c) the value tests' table row for a saved mana (row 7) still prices the gross `yours` / `own_arrival` at a mana that had a use's worth: it must read `yours_used` / `own_arrival_used`; (d) the opponents' saving (THEIRS), the taxes and the ability reducers keep their gross or stay unsized; a transformed face's and a modal spell's savings are not read (their own slices).
- **What batch B5 (face down, and tapped) left** (2026-12-22): (1) the numbers of an ability "when it is turned face up" are still timed at the card's own
  mana value, not at the turn it is turned up: HIGH for a cheap card (Dog Walker's Dogs, Nervous Gardener's land). (2) The mana that turns a card up is
  charged by nothing. (3) A morph whose turning cost is no mana (Zombie Cutthroat), whose printed body has no presence, or that is no creature (Gift of
  Doom) keeps its keyword unread. (4) "Can't be blocked", whole or by some creatures: the body measurement never solved a rate for them (`kw.json` holds
  counts alone). Ruled (G448): the design's stated line, batch B5b (`drafts/work-order-face-down-evasion.md`). (5) Bubble
  Smuggler's four counters, put as it is turned face up, stand beside its face-down casting as the boost family's and are not in that casting's body
  (as megamorph's one is): joined, the body is 6/5 and face down the better (G461).
- Bodies still unread (ADR-0070's amendment "a size by the cards in graveyards"), what it left, with
  hand figures in `~/mtg/tuner-work/cause-graph/drafts/work-order-bodies-2.md`: a permanent that
  becomes a creature for good for mana (Rangers' Refueler, Invasion Submersible, Ride the Shoopuf);
  one that is a creature on some turns (Midnight Mangler, Grond); a clone; a size by the artifacts
  you control (Mendicant Core: `having.levels`); crafted backs; a noncreature animated for a turn
  (Tough Cookie, Tatyova); a size chosen as it enters (Corrupted Shapeshifter); Hooded Hydra's morph.
- Bodies with no number (ADR-0070's amendment of that name): phase writes "a +1/+1 counter on it for each different mana cost among nonland cards in your graveyard" (Embodiment of Agonies) as a fixed 1, so the card reads a 1/1 flier where it should keep "toughness 0" (a graveyard count is not read). One card's misparse: a bridge-ledger row or a `misparsed_shapes` row with its canary.

- **No line is worth nothing by decree: what is left (ADR-0073's amendments of 2026-12-22).** The classes and the
  meter are built ("read and priced: the code"). Left, all before the refit: (a) the owner's yes on the pooled groups;
  (b) kicker, bargain, casualty, teamwork and every optional extra cost as its own way to cast the card, the better one
  each turn (decision 125's rule), and with it convoke, delve, affinity, emerge and an own cut by a count: the OWED
  "earlier cast" (slice `ways-to-cast`); (c) the back creature's body (batch BB) and the body of a creature put into
  play, the other OWED kinds; (d) five cards whose creatures deal damage equal to their power (Moonlight Hunt, Graceful
  Takedown and kin) are counted as events alone: a fault of the removal links; (e) Obosh's and Goldnight Castigator's
  second damage line (the tree leaves out source and target) and Void Winnower's block line: batch P's parse repairs;
  (f) casualty's copy stays learned until slice W-C prices the extra cost, then it leaves the learned list.
- **Answers of a kind (batch B7's first half, 2026-12-22; ADR-0070's amendment "answers of a kind"), what it left**: phase reads "a card with mana value N or greater" of a revealed hand as the subtype `A` (Pelakka Predation, Transgress the Mind, Appetite for Brains, Sly Spy): a typed row in the correction layer, then `draws.takes_filter` a floor word; `SpellMatchingCostCriteria` (Troyan, Helga) gives its mana value no place in `reads.mana_spend_alternatives`; "doesn't untap during your untap step" (Lurking Roper, Slumbering Cerberus, Traxos) reads its body whole: HIGH. From its review, no card today: (a) `mana_use._by_what_is_played` answers `NO_ROW` before the words that stand after it in `link_word` (combat-only, one-shot, a creature token), so such a link would read as steady mana; (b) `draw_impact.hit_share` reads an `Or` that names Land without its lands; (c) `noncreature_impact._narrow_share` answers 0 for a kind no nonland card has, right only for "N or greater": a land's mana value is 0 (CR 202.3a), so "N or less" takes every land.

- Face-down castings (ADR-0070's amendment of that name), left by its review: Maelstrom Djinn turned face up gains
  vanishing with two time counters, so its 5/6 flier leaves two turns later and reads HIGH (not played); Steel
  Dromedary ("tapped with two +1/+1 counters") is left out of entering tapped and its unit stays unread.

- A readout error on four counterspells that name a colour (Flashfreeze, Gainsay, Jace's Defeat, Precise Redaction):
  `countering: LOOSE KeyError: 'colour:...'`, found by the review of the face-down castings on both of its trees: the
  family gives no figure for them. A fault, not a reading: mend it before the refit.
- **Answers, the second half (batch B7b, ADR-0070's amendment "answers, the second half"), what it left**: class 55 ("whenever ..., untap this": Thermo-Alchemist, Unruly Catapult, Kindlespark Duo at the cast-rate row; Rona at the legendary share; Hardbristle Bandit and Ragost at decision 79's 0.5) is unread: the extra uses are the life, card-draw and mana families' own {T} uses, so it needs those modules (or one reading in `impact.use_turns`). `mana_made` takes a Lander's use on the turn the token is made, a turn before mana that had a use does. Sunstar Expansionist's "an opponent controls more lands than you" reads nothing (G291.2) and could be counted: both players' lands by turn are in the fact tables.
- **Answers, the second half: what batch B7b's review left.** (a) The count of a mana token a spell
  makes is lost: Cataclysmic Prospecting's link says one Treasure where it makes one for each Desert
  mana spent, Culmination of Studies' one for each land card exiled; both read 0 with no word. (b) The
  Gold Saucer's word "beside another outcome" is not true of a coin flip: a lost flip gives nothing.
  (d) When Lander tokens are used is unmeasured (the reading is the average price on the next turn).
- **Links read wrongly, not yet mended** (from `read-forge-differences.md`, unchecked by a second
  reader): the second cast's "if cast from a graveyard" rider; a back-face Saga's own end; Patched
  Plaything's own -1/-1 counters; Morgul-Knife Wound's granted "you"; the Nth-counter waits;
  Valgavoth's replacement exile; Old-Growth Troll's and Bronzehide Lion's return as an Aura.
- **What the review of "cards the link code read wrongly" left** (2026-12-22). (1) The mana family
  reads nothing of a card that returns as a land (the Ojer gods, Aclazotz: `mana._land_put` reads
  only a move whose filter is exactly Land). (2) Five returns of "it" transformed are read by the
  front face (Biolume Egg, Loyal Cathar, Ral, Monsoon Mage, Golden Guardian, Conqueror's Galleon):
  `enters.py` asks `link.itself`. (3) Touch of Moonglove's "its controller loses 2 life" reads your
  life; it is theirs (a delayed trigger's own creature). (4) Relive the Past's land, a 5/5
  creature too, is dropped by the arrivals family. (5) Five cards that kill and count only as
  events (Moonlight Hunt, Graceful Takedown and kin: your creatures "deal damage equal to their
  power"): new leave links in `deaths.py`, a SCORED slice of its own, before the refit. (6) The
  Ojer gods' return is read by no family. (7) Retrieve the Esper's "if this spell was cast from a
  graveyard" counters belong with the second cast's rider, not read on the second cast; until then
  the card counts as covered and nothing names them.

- **One-turn boosts still unread after batch B6b** (2026-12-22; ADR-0070's amendment "one-turn
  boosts, the other half"): reach for a turn (Frog Butler: LEARNED, G482 (3)), toughness as damage (Streetwise
  Negotiator, Bill the Pony, Tapestry Warden), a fight's own pump (Savage Punch: ruled a zero answer, G482 (2), built by the next
  half), haste on its own body by an activation or under a condition (Savage Knuckleblade, Goblin
  Tomb Raider), an artifact made a creature for a turn (Tough Cookie), a counted base (Galion).

- **Frodo, Determined Hero's shield loses "During your turn"** (saves-2 fix round): phase's replacement has no
  condition, so it reads as always on (limited 2.853, HIGH). A `misparsed_shapes` row typing the condition, with its
  canary. Also open: the kind cap moves Mirkwood Spider UP (0.116 to 0.121), cause not found.
- **A save on a back creature, and Dog Umbra** (G508; ADR-0070's amendment "a save paid for, a mode, a group and a
  granted ward"). Yiazmat and Belligerent Regisaur: `back_face.turned` gives the share turned over, but a front
  that is no creature has no departure hazard (`back_face._stock`), so the reading wants one (the creature stay,
  from the cast or from the turning): a ruling. Dog Umbra: phase leaves "another player controls" / "Otherwise"
  unrecognized, so neither the armor nor the lock is typed: a `misparsed_shapes` row, then two options.
- **"Another Ally" GIVEN one: BEFORE THE REFIT** (G508 A; the slice `own-kinds`). The cap holds a kind at any
  creature's chance; the counted reading (two of the kind over the turns with one) is right and is not built: 60
  cards, limited only, 16 down and 44 up (Persistent Marshstalker 0.565 to 1.385; Earth Kingdom Protectors 0.905 to
  0.724), and it overturns B8's pinned "another of its kind is any other the average deck holds". Tested:
  `~/mtg/tuner-work/cause-graph/impact/saves-2/review/option-conditional.diff`. With it (ruling C): a lord's share of
  a kind on limited from the held file, not the 24 sets' (Dragon's Disciple 0.0063 to about 0.046).
- **A free save reads on the round its creature arrives: BEFORE THE REFIT** (G508 B; the slice `own-turns`): no mana
  went anywhere (Yahenni would read 0.869 / 0.613).

- **What a trigger's price still leaves as it was: BEFORE THE REFIT** (the slice `trigger-rates-2`, which closed `priced-triggers`): only the
  uses of a one-turn boost are paid on the share. NOT repriced: a priced trigger that PUTS COUNTERS (read at a use every time), the permanents a
  priced sacrifice trigger gives up in the removal figures (Swashbuckler Extraordinaire), and the cards Inti,
  Seneschal of the Sun discards and exiles to play. A discard is the one price counted (one card, .8165, an upper end); a mana, tapping,
  permanent or life price reads nothing. Nine data files' scripts are not checked for ids logged on unpaid triggers.
  STILL READ AS PAID EVERY TIME (slice `use-costs`): 28 played cards (0.06% of play) whose priced trigger is no
  one-turn boost, "paid at the ability's own rate: no number counts how often it is paid": outlets paid with a
  permanent at a step or an event (Gut, True Soul Zealot; Scavenger's Talent; Brood Astronomer; Cacophony Scamp;
  Daretti) and kin. A priced return's share (`data/returns.json` `trigger_paid`) is an upper end.
- **Found by the reader of the tenth stack (2026-12-22; `drafts/read-stack-10.md` outside the repo).** (1) A creature that pays
  {T} for its own waterbend is counted among its helpers (`at_once._helped`): Yue, the Moon Spirit reads .345 for about
  .339 on limited, North Pole Patrol .436 for .436: HIGH by 2 to 3%, said in the amendment "a use needs its price at
  once". (2) A sacrifice paid for an ability that needs a target is given up only where the target is there (CR 602.2b,
  601.2c): Turntimber Sower's `yours: paid` reads .970 (three creatures for each of .323 uses) where about .21 is paid
  (a land card in the graveyard .2143 of the time); the rule that holds a discard to the return's card (the ninth stack)
  does not reach a sacrifice. (3) LATENT, no card: `arriving_bodies.link_arrived` would mark a one-turn put's counters
  read (`ITS_COUNTERS`) though `_others` returns the one turn's rent before them; the mark wants `kind != ONE_TURN_PUT`.
  The only played one-turn put with counters is Emperor of Bones, whose finality counter has no reading.
- **Prices of several, what is left (slice use-costs, 2026-12-22).** (1) `own-supply`: a price the card's own other ability
  makes reads nothing (`at_once.OWN_MAKING`; Sai, Samwise Gamgee, Peregrin Took, both Magdas, The Gold Saucer): read the
  card's own making as its supply at its trigger's rate. Easy first: Tamiyo's Journal (a Clue each upkeep, three upkeeps a
  use). Teysa, Preston and Sekki make their own kind in a way the test misses and read the board's count (HIGH). An
  ARTIFACT that asks for artifacts is not counted as one of them (Time Sieve, Kuldotha Forgemaster; unplayed, LOW).
  Also not held to the price: a one-turn boost by an ability (Ruthless Waterbender) and a card that puts itself back
  (`arriving_bodies.returns`: Sekki reads .995 on limited, 0 on Brawl); no played card is wrong by either.
  (2) A tap of several artifacts or tokens
  ("Tap two untapped artifacts": Sunshot Militia, Adaptive Gemguard) counts once with its word. (3) A waterbend counts once: the
  measured use rate on helped mana. (4) Blood, tokens and enchantments have no count by number. (5) An additional cost of a spell
  and a trigger's price of several (Izoni's kin) are read as paid.
- **"Can't be countered" on a two-faced card reads the front alone** (Howlpack Piper 0.080, 0.138 whole; one card, 0.003% of limited's play; LOW): a
  countered spell loses its back too.
- **Creatures put into play still owed a body: BEFORE THE REFIT** (the slice `arriving-bodies`, its amendment "a creature put into play has a body"):
  21 of the 109 limited cards. A body that leaves the same turn (its attack is the worth, in life points: Molten Gatekeeper, Push // Pull,
  Balduvian Atrocity, Whip of Erebos, Ayara, Kheru Lich Lord, Coalstoke Gearhulk, Cityscape Leveler, Sneak Attack, Terminal Velocity,
  Nahiri); a return as another face (Garland, Startled Awake, Vincent Valentine); a star or self-shrinking body (Geralf's Masterpiece
  needs your cards in hand; Saheeli's Lattice and Sunbird Standard the materials exiled); a return face down (Ashcloud Phoenix); a
  condition nobody counts (Briarbridge Patrol; outside the 109, Magda, Brazen Outlaw); a spree mode's own cost (Smuggler's Surprise,
  slice W-C's second part); an emblem (Garruk, Caller of Beasts; outside the 109, Kaito Shizuki and Garruk, Unleashed).
  Akul the Unrepentant (sacrifice three creatures) still reads points on a count nobody counted: the ruling names Patrol and Magda only.
  A craft's materials are not charged (with the refit's "permanents you pay", G489). A returned creature's counters need their number
  as a link fact; repeats are not read. Counted uses against our puts a seen copy (`impact/arriving-bodies/review/puts.txt`): low
  Shadowfax, Oviya, Whiskervale Forerunner, Valkyrie's Call; high Yarus, Garruk, Caller of Beasts' -3. Birthing Ritual and Whiskervale
  Forerunner also count the put creature as a card drawn (the draw number's reading).
- **A creature's own attack trigger counts a use on the turn it arrives: BEFORE THE REFIT**
  (G484 (A); its own small slice right after B8c, whose walk by turn it uses). CR 302.6 forbids
  that attack without haste; `link.sick` tells these from "whenever you attack". 60 cards (on main
  too); about 19% high for Foot Elite.

- **"For each Mountain / Forest / Swamp" on a one-coloured card counts nearly all your lands as that type: BEFORE THE REFIT** (G492; the slice `own-turns`: two
- **A counter a later turn puts on a creature that could attack misses that turn's attack: BEFORE THE REFIT**
  (G518 (c), built by `own-turns` only for the coming of the card): a repeating trigger, an activated ability and a
  growth on the card's own body read the counter from that turn's round, never half the round before. LOW.
- **"For each Mountain / Forest / Swamp" on a one-coloured card counts nearly all your lands as that type: BEFORE THE REFIT** (G492; NOT the slice `own-turns`, the slice `own-kinds` closes it: two
  colours at least there too, as `count_on` divides by the card's colours). Desert Were-Worm 2.547, Blanchwood Armor 3.865, Lashwrithe 6.324.
- **What `own-kinds` left: BEFORE THE REFIT** (ADR-0070's amendment "what stands beside it"). (a) ENERGY: one rule for triggers and
  activated abilities: payments are COUNTABLE (`ability_uses` logs an optional trigger only when taken, a reflexive one only when paid):
  a file of payments a turn out, `impact/own-kinds/energy_probe.py` its start (it needs one game slice at a time). (b) Bring Low's
  counter condition at `Board.with_counter` (0.626): SCORED. (c) `kinds_beside.json`'s blind re-derivation. (d) `Board.spread(out=True)`
  weighs a turn once, not each creature out: LOW for every "another creature": SCORED. (e) "For each Forest" on a one-coloured card on
  Brawl and Commander, and in `mana_impact.count_on` (the mana and removal numbers, limited too): 0.6 of all lands: HIGH.
- **The long tail after its first sweep** (2026-12-22, the amendment "the long tail, first sweep"): phase types "tap it"
  (Ray of Frost) and "Non-Human Werewolves you control can't transform" (Immerwolf) as the card itself: two typed rows in
  the correction layer; flash on a creature under a condition (Bard's Company, Serpent of the Pass) needs the ambush
  number at that condition; an equip whose Equipment gives no boost charges no mana (`boost_impact.NOTHING_HELD`);
  the events number charges no activated ability's own mana ("{1}{U}: Untap this", Staff of Domination: `mana_in` is
  on the link); a payment whose "if you do" the tree types no condition for (Aziza) reads at every trigger, where
  other optional payments read at the condition value; a trigger of each of your turns with no counted rate reads
  once a card (Weapons Vendor, Blacksmith's Talent); +2 Mace, Sting and Aettir and Priwen give a boost nobody reads.

- **Narrowed boosts still unread after batch B8d** (each with its reading in `drafts/work-order-narrowed-boosts.md`, section "Left"): counters on creatures the card itself MAKES (Badgermole, Great Ugly-Looking Goblin, Emil), "if you don't, put a +1/+1 counter" (Fallaji Archaeologist, Ostrich-Horse), threshold's seven cards (Dreadwing Scavenger), a chosen type or colour (Patchwork Banner), unlocking a Room (Erratic Apparition), Lesson casts, enchanted or equipped creatures (Syr Armont). Guide of Souls reads HIGH: energy it has not got is read as paid.

- **A creature taken (batch CT, 2026-12-22).** The tuner's removal number reads none (Mind Flayer, Control Magic): a scored slice, with
  "two creatures returned" (Run Away Together). Unread by `takes_impact`: a narrowing by power (Vodalian Mindsinger, Rangers of
  Ithilien), "creature or planeswalker" (Dragonlord Silumgar), any permanent (Agent of Treachery), a Saga's hold, Kitnap's stun counters.
- **The second sweep's open classes** (limited's play): one-shot mana on cards that turn,
  whose front {T} ability is linked as used once (0.17: Ulvenwald Captive); own cost cuts
  by an unread count or the opponent's state (0.13); a counter used from the battlefield
  (0.06: Diversion Unit); ambush beside a counter, a ward or a counted kill (0.13); monstrosity, awaken,
  dash (0.11); one colour's share of the opponents' casts, uncounted (Flashfreeze).
- **Payments still unread (slice paid-uses, 2026-12-22).** `links/paid.py` holds a payment to the uses of what it buys. Left: (1) counters, tokens, arrivals, effect events and graveyard moves hand over no uses (`Family.used`), so their payments keep the ability's own rate; (2) a dozen effects are counted MORE often than their price can be paid (Warren Soultrader's Treasures 2.27 against 0.776 creatures; Mount Doom, Mortarpod, back faces drawn on once): the effect's own number does not read the supply it spends. (3) the refit's export must hold `yours: paid token` apart from permanents paid, and its row for `yours: paid land` must take artifact, enchantment and token too.

### From batch CT's second part (2026-12-22)

- **`exile-until`** (removal leftovers, 2026-12-22): an exile that lasts until its card leaves (Banisher Priest, Fear of
  Abduction) counts as one whole removal, though the card may leave and the creature come back (HIGH); an Aura's lock
  takes its counted share. One decision for the kind.
- **A return to the hand, its own cast rate** (removal leftovers, 2026-12-22; G605): a creature or instant/sorcery
  return made at the cast reads the plain card's casts times the share at the cast, HIGH by 11 to 13% (such cards
  are cast less often than a plain card of their cost): count their own cast rate. The other returns (two cards, X or all,
  a permanent, any card, a land, a later use) still read the share of all turns (LOW: players wait).
- **A walker's ultimate that is a timed sweep** (removal leftovers, 2026-12-22): its uses are the walkers' own; its
  board is still read 1.233 times fuller, as a sweep held in hand (HIGH).
- **A walker's sweeping ultimate reads the held sweep's timing** (1.233, measured on sweeps held in hand): a figure
  outside its kind; mend for Elspeth Tirel and Chandra, Bold Pyromancer in one slice (Elspeth .196 without it).
- Vraska, Betrayal's Sting's -2 (Minimus Containment's sentence) is outside the removal row. The artifact The Measure
  of a Man exiles is counted for good (HIGH). A transformation its player pays for is not read as timed (Voldaren
  Pariah .165, .236 if timed: LOW).
- A return whose own line mills first reads as always there; the right reading is the share s of the turn before
  joined with the milled takes' chance, `1 - (1 - s) * (1 - having.tail(fed, take_share, 1))`: Pothole Mole .69 / .54,
  Witherbloom Command .64 / .50, Grapple with the Past about .74 / .58.
- HIGH: Blot Out the Sky's sweep asks X of 6 or more and is read as unconditional.
- Hamza, Guardian of Arashin (the ninth stack's reader, F5): `ways.count_spread` reads the creatures with a +1/+1
  counter at the END of the cast turn where affinity reads the turn before (mean .46 against .37 on turn 5; HIGH by
  about a tenth of a mana). The turn every count is read at is one question.
- `having.spread` and `having.levels` do one job (Brawl and Commander differ by at most .004); so does
  `having.lands_out` beside `or_more` of the turn counts' lands.
- The token count's faults main already has: Georgiou, Terran Emperor 52.0; Resplendent Angel 35.2; Killer Service
  30.2.
- Intrude on the Mind's Thopter reads one counter where about three are left. Domesticated Hydra's trample while
  monstrous and Vronos's keywords are unread.
- Night Nurse, Healer of Heroes: a `dropped_conditions` row to put "put there this turn" back (its line is opened).
- Returns at the cast: a by-turn row on the board's own cast turns; a cap by the graveyard's own count; Rise from
  the Wreck (2.79 cards: a Mount and a Vehicle card always there); Memorial to Folly (the player picks the turn).
- Still open of the batch (work order `again-2`, section 3): a land put when the top card is one (no unit
  carries lands put by a repeating, conditional trigger, and no file holds the library's land share);
  Fleshwheeler, Sunmare, Elspeth, Jolted Awake (no hand figure; no library supply; a bound by energy);
  Kitesail Larcenist (no link); plays from a graveyard (one card a copy of what: undefined); blinks of
  itself; the chance a card named by ANOTHER card is in the library (Say Its Name .73 of its first looks,
  Agency Outfitter .73, Dragonstorm Forecaster .99, Grand Master of Flowers .49: counted in
  `run-counts-3/kinds_in_decks.json`, read by nothing); casts of creature cards
  from a graveyard. Skaab Ruinator's and Hogaak's own additional costs are not read by their return.
- **Counts and conditions still unread (slice `counts-tail`, 2026-12-22; limited's play).** A count of counters on
  the card's own body read by level can pass the same counters always placed (Rubblebelt Raiders 1.64 against
  1.35: `boost_impact.by_level` adds levels each cut short on its own turns; HIGH, unmended, and other counted
  self-counter cards are unchecked). Unread: Rooms unlocked (0.07) and mana from a Treasure (0.05), no list shows
  them; attached Auras and Equipment (0.06); lands of a type under a count of two kinds and dungeons (0.03); Speed,
  energy; "that many" cards discarded (0.03: the rate stands, the wiring does not); doubled power (0.04: the link
  carries no amount); tapped creatures of yours (0.03); shrinks of an opponent's creature by a graveyard
  (Spontaneous Mutation, 0.03: a negative multiple is refused); "Human enters" (Erkenbrand, 0.03); reach's rent
  (Longshot Squad, 0.03).

**Read wrongly without a word: the shapes left** (ADR-0070's amendment of that name, 2026-12-22; BEFORE THE REFIT):
- "When the Nth counter is put on this" reads as if it always comes: Doom Reigns Supreme, Rewrite History, Robot Domination,
  Political Triumph, Shang-Chi and the Ten Rings, Midnight Clock, Construct a Cosmic Cube, Claim the Kingdom (HIGH).
- A Saga on the back face that a flashback
  brings (Esper Origins); a spell that copies itself from the graveyard (Sevinne's Reclamation).
- "Discard unless": always charged where {2} excuses it (Waterbending Lesson, LOW).
- A copy of a card cast for free (Shiko, Roving Actuator, Reenact the Crime); an extra turn or an emblem beside a counted effect
  (Emrakul, Tamiyo); "+1/+1 for each of its creature types" (Diligent Zookeeper).
- Typed, read by no number: stun counters on a tapped target (Crashing Wave).
- No link: Death to Our Enemies' damage, Oblivion's discard. Parked beside a counted line: Unleash the Inferno, Nahiri's Wrath, Unstable Glyphbridge, Mikey & Don.

- Read wrongly, LEFT by `misreads-2` (ADR-0070's amendment "read wrongly, second part"), each still counted and wrong,
  as its review sorts them for `misreads-3`.
  - MEND: Glimpse the Impossible (the tokens are 3 less the cards played of the 3, about 1.2 for 0.76); AIRBEND (CR 701.65a;
    Airbending Lesson's 0.725 creatures removed: the reading a bounce has, its owner casting it again for {2}; a token is
    gone for good); Waterbending Lesson (the discard x the share that does not pay {2} more, `paid_costs`); Sevinne's
    Reclamation (two returns on the second cast; a floor, may stand).
  - OPEN, with the word: a token copying an artifact, creature or land (Relm's Sketching, Doppelgang); a cast copy (the
    first part's word); Unleash the Inferno's excess damage.
  - MEND: Glimpse the Impossible (the tokens are 3 less the cards played of the 3, about 1.2 for 0.76); Colossus of the
    Blood Age (one card gained where it dies: the discarded cards are filtered); Oviya (the two counters x an artifact's share
    of the creature cards, about 0.15 points for 1.38); Enduring Tenacity (returns as no
    creature: "other permanent", 0 creature arrivals for 0.38); Waterbending Lesson (the discard x the share that does not pay
    {2} more, `paid_costs`); an opponent's piles (half the cards, rounded down, stated LOW); Sevinne's Reclamation (two returns
    on the second cast; a floor, may stand).
  - OPEN, with the word: Refurbished Familiar (0.54) and Aclazotz (0.26: how often an opponent has no card to discard is
    uncounted); Oblivious Bookworm (a discard unless a condition); a token copying an artifact, creature or land (Relm's
    Sketching, Doppelgang); a back-face planeswalker's loyalty abilities from the front's cast (Sorin of House Markov, Ral;
    `NO_TURNING`); a cast copy (the first part's word); Standstill (which player casts first); Unleash the Inferno's excess
    damage and Glorfindel's +1/+1 beside a choice (Zuko too: the line stands as a floor, its rider open by name).
  - Town Greeter's 1.16 life for "if you put a Town card into your hand" reads the one condition value: HIGH; the Town's own
    share of a deck is the reading.
  - Fractal Tender: its counters are read on 0.49 tokens (one use, held back) where the token count says 1.13 are made: the
    counters LOW by about 2.3 times.
- From the same slice: phase drops the number of "up to two" cards taken from the milled ones (Silvan Rally, Rickety Gazebo,
  Smuggler's Surprise: one read); Rosheen's card "with {X} in its mana cost" is typed since phase v0.148.0 and
  reads nothing, no count holding how often one is milled; the
  life, counters or token of an "if you can't / if you don't" beside a take read the one condition value, not the rest of that chance (cards drawn there read the rest since `cards-later`) (Patient Naturalist).
- A face phase has no record for (every aftermath second half; 12 in the played pool) is unread with no word; only Consign //
  Oblivion has one. A card-level word by that shape would open the other 11.
- An emblem beside a counted effect in one ability (about 50 pool cards) is silent; only Tamiyo, Field Researcher is open.
- Evershrike's exile comes after its own return, so it does leave the battlefield (dropped; LOW cost).
- Bounding Felidar's one count is read two ways (life beside counters).

- **Ways that give something up, the rest** (slice `ways-give`): evoke, blitz and emerge as ways of their own (`ways.given_ways`); the arms that discard (Lightning Axe), forage, exile from a graveyard or show a kind (`ways.mana_arm` leaves those cards as they were); casualty X; the scorer outside reads `value_readout.way_readouts`; casualty's counted share for a card asking power 3 rests on 272 casts that could pay (two SNC cards), and Cut of the Profits and Illicit Shipment carry it.

## From slice `parser-patterns`

- Parked wordings phase cannot be made to type without losing part of the line: each needs a mark or a correction
  row, not a rewording. By fault: a filter lost (Localized Destruction, Matter Reshaper); a count lost or wrong ("any
  number of spells", Necromantic Selection, Zero Point Ballad, Become Brutes, Sage's Reverie); a cost lost (Salvation
  Colossus); a condition lost (Multiple Choice's "If X is 1", Sorin of House Markov); a permission read as a cast
  (Final-Word Phantom).
- Shatterskull Charger's self-return is unsized until the kicked share is on the line.
- **What a made token can do, left open (`made-tokens-2`)**: a creature suspected (CR 701.60a: Person of Interest, Reasonable Doubt; 0.10% of limited's play), an X or counted number of tokens read as one, a token whose size is counted, a copy's own enters abilities, `read_cards.py` calling suspect an ability word.

## From slice `made-tokens-2`

- **What `token-counts` left** (ADR-0070's amendment "how many tokens a card makes"). Read in points and the count
  unmoved: a number nothing counts as ONE (Glimpse the Impossible, Broodspinner, counters gained later: Chasm Skulker),
  an uncounted repeating condition as one use. Count next:
  life gained by amount. A one-shot
  condition (Ishkanah, Grafwidow) keeps the one condition value.
  - A QUESTION FOR THE OWNER: should the COUNT the tuner reads also take one use for an uncounted repeating condition?
    105 cards would fall (55 on limited, .405% of play; none leaves a page): Georgiou 8.98 to 4.16, Griffin Aerie 2.18 to
    .58, Baird 1.94 to .61, Resplendent Angel 1.59 to .59. The list: `impact/token-counts/review/ruling2.json` (`once`).
  - Worldspine Wurm: 1.85 tokens, by hand under .04 (eleven lands in at most 1.2% of games; the seven-drop's row).
  - Infested Thrinax multiplies by a creature's power but reads as if a creature surely died.
  - A werewolf's back face (Mayor of Avabruck) is read as the front's by the whole-card count.
  - Not checked: `need_reads.py:239` (the count is added to a death need and could change a pick), and removal that
    watches made tokens (`watched_made`).
- **Made tokens, before the refit:** a token whose size no count gives reads 0 points and its line is open (Miming
  Slime and 18 more, .18% of play): size them. Two copies with haste that carry their own "sacrifice this token"
  (Electroduplicate, Chandra, Flameshaper) still read as staying.
- **Cards for later, the rest** (slice `cards-later`): a static that lets you cast from your graveyard (18 cards, 0.05% of limited's play: Icetill Explorer, Lurrus,
  Muldrotha, Leonardo) and "until end of turn, you may cast ... from your graveyard" (Osteomancer Adept, Zul Ashur, Yue) have no number: cards gained a turn it is out, at most what
  the graveyard holds; a card of an OPPONENT's graveyard (Hama, the Bloodbender); a permanent of yours exiled to be cast again (Norin) and airbend (a leave fact, G565); Swift
  Reckoning's "as though it had flash" is parsed as a cast from another zone; Fertilid's Favor's land found by a TARGET player is the mana family's; a kind no share says (a colour, "historic", a chosen type) or that phase loses (You Meet in a Tavern: `SelfRef` for
  "any number of creature cards") has no number (Explore the Vastlands, whose look phase types as keeping none and its kind as `ParentTarget`, is still certain); a split look's own `select` link counts one filtered card more than the same look in one instruction;
  "a creature card and/or a land card" keeps one where the text keeps two (In the Presence of Ages); the filtered cards of a look that misses count one too few.
### Left by `misreads-4` (2026-12-22)

- Shape 1 first: the card you may play from the mill or from exile still has no card number (twelve cards: Hama, Jetsam,
  Bruse Tarl, Kaervek, Saruman of Many Colors, Moonstone among them; `drafts/work-order-misreads-4.md` section 4). Needs a
  `play` link with a counted share of casts by turn, Flotsam // Jetsam first a rule of our parser, the "priced or learned, never
  both" test, and Rabble Rousing's (ten creatures) and Cemetery Tampering's (twenty cards in your graveyard) conditions
  read: HIGH beside them (.78 and .94 cards).
- Any player may lower it: Flailing Manticore, Ogre and Soldier read 0 of yours lost (wrong; CR 602.2):
  `deaths.lowers_itself_by_choice` needs who may activate (phase's `activator_filter`).
- The counter on a KEPT creature is read a turn early (Feign Death, Valkyrie's Call): HIGH by about 13% of the counter.
- Valkyrie's Call: the flying the creature comes back with is not read (LOW).
- Mobile Fort, Walking Wall, Wall of Wonder ("+3/-1"): their event goes to 0 with the removal link; Sin, Unending
  Cataclysm's moved counters go the same way.
- Gilded Drake still loses .87 of yours with no body read.
- Trial of Agony: a rule of our parser (the opponent chooses), then a kill of the lesser of two creatures, the other's "can't block" typed. Yarus: a
  count of face-down creatures by turn (unsized with a word till then). Corrupted Shapeshifter: the body as the best of
  three. Starving Revenant: the share of cards kept. Walking Bulwark, The Kingpin of Crime, Bill the Pony: toughness less
  power among your creatures by turn. Undercover Operative: the shield counter in the tree. Hide in
  Plain Sight: the best two of five (slight).
- The bearer's kind in the protection and life families (Combat Research's ward).

### Left by `misreads-3` (2026-12-22)

- Airbend (10 cards, 0.075% of limited: Airbending Lesson, Aang the Last Airbender, Glider Staff, Airbender's Reversal,
  Aang, Swift Savior, two Appas, The Legend of Yangchen, Airbender Ascension, Avatar's Wrath): the figure is a bounce's
  already (0.725 beside Unsummon's 0.723), but the line stays open on "a card you may cast later": a fact on the
  `DeathLink` (`GrantCastingPermission`, `ExileWithAltCost`, grantee `ObjectOwner`; CR 701.65a) folded by the removal
  family closes it; a token is gone for good.
- Glimpse the Impossible: tokens for the cards not played. Enduring glimmers: the return as an enchantment. Waterbending
  Lesson: the discard times the share that does not pay {2}. Sevinne's Reclamation: two returns on the second cast.
- "If you put a card of kind K this way", K's share held (`card_kinds.json`; Cache Grab 1.09 life, Chrome Courier 1.67,
  Renegade Reaper 2.23, Sparring Dummy 0.79): the kind's own chance, not the condition value (HIGH).
- `impact()` still reads a noncreature back face's removal from the front's cast (0.029% of limited): Dire Flail 0.43,
  Invasion of Kaldheim, Arlinn Kord, Vorinclex, Jin-Gitaxias, Invasion of Alara, Elesh Norn, Urabrask.
- Murmurs from Beyond reads the smaller half as Steam Augury does (one card for two, LOW).

- **A walker's loyalty uses: what the slice left** (2026-12-22, `impact/walkers/`): loyalty from another source (The Aetherspark's combat damage, Tezzeret's static) unread; an emblem read once, not for the rest of the game; the walker's stay re-cut on 19 sets (3 to 12% lower than the board's six). Older than the slice: (a) Ob Nixilis Reignited's emblem is the OPPONENT's (its ruling: "owned and controlled by the target opponent"), yet its life loss is filed under everyone; (b) Tezzeret, Cruel Captain's -7 reads never used; it was used on 888 of 3,665 casts (0.24), his loyalty rising by his static.

## From slice `parser-last`

- 92 limited cards are still open with a parked clause, by the parser's word for the fault (count, heaviest card):
  `unparsed_verb_arguments` 17 (Suppression Ray), `static_structure` 9, `unparsed_condition` 5
  (Wumpus Aberration), `unknown` 7, `unrecognized_clause_head` 15 (Aegar, the Freezing
  Flame), `unparsed_replacement` 3 (Bewitching Leechcraft), `instead_condition` 2 (Rampaging Geoderm),
  `emblem_creation` 3 (Zariel, Archduke of Avernus), `look_at_top_says_more` 2 (Case of the Locked Hothouse),
  `unparsed_quantity` 2 (Kaya, Spirits' Justice), `unbound_subject` 3 (Invasion of Tarkir), `enters_with_clause` 2
  (Dragon's Disciple), `effect_structure` 2 (Keen-Eared Sentry), `instead_override` 2 (See the Unwritten),
  `where_x_binding` 2 (Officious Interrogation), `search_zone_list` 2 (Turtles Forever); one card each:
  `prevent_damage_recipient_target_role`, `Unsupported unless clause`, `otherwise`, `replacement_structure`,
  `enters_with_gate`, `unrepresentable_mana_spend_concession`, `block_history_partner`, `cast_target_untyped`,
  `put_counter_tail`, `crew_history_population_count`, `granter_reference_unreached`,
  `bidirectional_prevent_declared_target`, `zone_change_reflexive_event_source`, `reveal_any_number_card_filter`. The
  list: `impact/parser-last/fix/open.json`.
- Parked lines of limited looked at and left open, with why: `impact/parser-last/left-open.md` (beside the measurements).
- Bewitching Leechcraft's lock stays open: phase parks "remove a +1/+1 counter from it instead", and "doesn't untap" is refused (a
  counter lifts it).
- An ability a made token carries loses its mode's share (a random mode's `branch`): said that way, Outlaws' Merriment's Rogue read
  .65 life points for .50.
- Suppression Ray keeps creatures down 1.532 a copy seen on limited though the card gives no energy: the energy it asks
  is not held against it.

## From stack 10's merge gate (2026-12-22)

- **What the removal floor counts for a mass return to hand** (`roles.removals_a_game`: creature removals): Cyclonic Rift's artifacts and enchantments (1.99 and .47 on Commander, counted apart), that it spares your own board, and instant speed are not in it. Left open by the owner's decision 224 for the tuner-wiring work.
- **The floor's "counts one" gives a return of any nonland permanent a whole removal** (Chain of Vapor 1.000) where a creature's return counts its share of turns away (Snap .319): a return should not count more than that share.
- **What a destroy cannot take** (the owner's steer, decision 225): the links carry the fact (`deaths.PAST_INDESTRUCTIBLE`, CR 702.12b) and the removal number never sets it against the opposing board. A destroy or a damage kill reads HIGH on Commander and Brawl (the kill rate is carried from limited, where indestructible is rare); a return to hand, an exile, a sacrifice and a shrink get no credit for what they alone can take. A measurement slice of its own: per board, the share of opposing creatures a destroy cannot take (printed indestructible by play weight; the instant-speed grants, counted by the decks that hold one).
- **Pest Infestation makes twice X and reads as X** (4.11 tokens a copy seen on Commander, the same as Secure the Wastes and Song of Totentanz): LOW by half. Seen at the gate, not traced.
- **Chandra's Ignition as a board-wipe upgrade in a go-wide token deck** (Mardu Surge, N228, for Hour of Reckoning; neither card's number moved, a knock-on of other picks): the wipe job's gates do not read that it takes your own tokens. Older than this stack.

## From slice `boost-narrowings`

- **What it left, by limited's nonland play** (the exact reading of each is in the slice's work order, section 5): a granted ability on its holder (Dragon Mantle .048, Red Mage's Rapier, Astrologian's Planisphere), a Room fully unlocked (.056), a Lesson cast (Aang .022), a reach grant (.064), mana from a Treasure (Jaded Sell-Sword .026), a completed dungeon (.030), a Class's level (.024), a doubling (.048), bestow with X (Nyxborn Hydra .038).
- **An attachment the card's own other ability makes** (Syr Armont's Role, Blacksmith's Talent's Sword): the line asks for it, the average deck's count does not answer it; waits for `own-supply`.
- **Oakhollow Village's counter** (each Frog, Rabbit, Raccoon or Squirrel that entered this turn): the four kinds' counted entering (`turn_counts.json`, about .55 of all creatures entering in their sets) over your creatures, times the counter on each.
- **`deaths._narrowing` drops what each arm of a choice asks beside a token they share**: `boosts._narrowed` puts it back for boosts; the other families are not censused.

## From slice `read-tenth-C`

- **An explore's land** reads 0 where no `DrawDeck` is given (24 cards of limited with a Map's, 0.29% of its play): about 0.4 of a card an explore, more than
  its counter. Answered yes by the coordinator (rulings digest G634 C): the stated land share of the deck (0.425, the complement of
  `Board.hand_land_share`, as the looks of row LK.1 read it with no deck), QUICK PASS, a slice of its own.
- **Manifest dread's other card** goes to your graveyard (CR 701.62a; 27 cards, 0.30% of limited's play, Defiant Survivor): no link and no word; events with no
  worth, as the rest of every look that goes to the graveyard is (a dig's, an explore's nonland): one slice over all of them, one unit.
- **Toph, Hardheaded Teacher's extra counter for a Lesson** (one card, 0.002%): dropped with the land's own counters; the share of Lessons in the decks that play
  them (`data/kinds_in_decks.json`) would size it. Its earthbend reads right, so the line is not opened.
- **Left with a word by the explore's counter**: the creature that crewed (Subterranean Schooner) or convoked (Lethal Scheme), connive X by the creatures that
  died this turn (Spymaster's Vault), "explores X times" (Jadelight Spelunker, whose draw reads X as 1), a granted one on its holder (Glowcap Lantern,
  Security Bypass; Copycrook's, inside a copy, has no link: silent).
- **Silent, so open on the meter** (the replacement's explore or connive has no counter link): Leader, Super-Genius, Twists and Turns, Topography Tracker
  (0.012% of limited). Hakbal of the Surging Soul and Seasoned Dungeoneer are silent too: `ExploreAll` has no row in `data/effect_events.json`'s `answers`.
- **An equipped creature that attacks** (Swordsman, Sharp Scoundrel's connive): phase types the condition (`EquippedBy` on the watched creature), the boost link does
  not carry it, so the counter is read as if any creature of yours asked: HIGH.
- **Three explore counters read roughly** (from the review): HIGH: an explore on a crafted back (Lodestone Needle // Guidestone Compass, 1.18 points on limited): read as one use as the front arrives; the craft, its mana and its material are not asked (as the family reads any held-back counter of a back face). LOW: 'this or another creature enters' reads the board's entering creatures and not the card's own entering (Captain Kathryn Janeway, 1.09); 'each of X target creatures' reads one (Change of Plans, 0.94). EITHER: a trigger with no rate is one use at the card's arrival (Astrid Peth waits for a Clue or Food sacrificed: the same 2.06 as Merfolk Branchwalker).
## From slice `read-tenth-D`

- **Counted sizes: a count per copy SEEN is wanted before any reading by the board's count** (spells and enters triggers whose damage or shrink is a count keep "a kill of any size"). PROVISIONAL (one agent's count, not re-derived), per CAST on turns when the user cast only that card, opposing creatures lost beyond the control's: against a plain kill's .91, Triumphant Chomp .97, Cloud of Darkness .94, Gandalf's Sanction .92, Warmaker Gunship .91, Pyretic Rebirth .88, Thunder Salvo and Slash of Light .86, Collision Course .67 (the lowest).
  All 28 counted or X cards in it: .67 to .98; the average-board reading would have been too low by up to about ten times (Gandalf's Sanction). It does not say what a copy seen is worth: casts per copy seen, against plain kills of the same mana value in the same sets, is the count that would size it. Fixed 2 and 3 damage found no rows (the script's text pattern missed them); 1.0 is carried to activated abilities, which are not in it. The draft and the script: `impact/read-tenth-D/`.
- **Expel the Unworthy's kicked half and Breya's second target** (dropped): the first errs by about 0; the second is on a boost that reads 0.
- **Morgul-Knife Wound** (exile unless 2 life is paid): `avoidable` is on 889 of the 5,648 link rows of the played pool (1,940 over the whole pool), so it cannot be the key. The line is open since the opening (slice `open-tenth`).
- **Crowd of True Believers, Scientist Supreme**: the population was not read. Both lines are open since the opening (slice `open-tenth`).
- **Fatal Grudge**, the opponents' sacrifice: still no link and no word. The line is open since the opening (slice `open-tenth`).
- **Thorin, "attached this way"** (one card): the line is open since the opening (slice `open-tenth`); to be read by `having` for Equipment.
- **Vanishing Verse and kin, a colour count on a noncreature** (10 cards carry a `ColorCount` link, Ugin among them): needs a word in `noncreature_impact`.
- **Split the Party, half of a group**: the line is open since the opening (slice `open-tenth`); its sister River's Rebuke must not move.
- **Righteous Fury, your own tapped creatures** (5 sweeps name tapped; Split Up, .070% of Brawl's pool, and Righteous Fury itself, .0016%, are the played ones): yours should read near 0 before combat.
- **Retribution of the Ancients' sisters pay the same price and keep their number** (the review of `read-tenth-D`): Ion Storm (.518 on limited, in the removal row on all three boards; the one in the played pool, a precon, weight 0), Bolrac-Clan Crusher (.195, limited and Brawl), Korozda Gorgon (.141, Brawl): counters removed from your own creatures as the price. G634 names Retribution alone; opening the three is the coordinator's call.
- **"Partner with" searches read a sure find** (Rory Williams's search for the one card named Amy Pond, .828): older than this slice, seen now because the investigate is added to it.

Opening a line needs a `data/open_lines.json` row with the `read` hash from `_card_ir/open_lines.reading`.
- **The card's own end (ADR-0070's amendment "the card's own end and its losses"), left:** (a) Koya's paid exile,
  held until {3}{B} is there. (b) A dies trigger beside a TRIGGERED sacrifice of the card (the Ordeals, Cacophony
  Scamp, Slithermuse, blitz). (c) Carrot Cake's second Rabbit is counted at the cast (`BodyLink` has no own leaving
  there). (d) Vraska's Final Mercy's two losses stand in one unit and one is read.
- **A permanent of yours returned to your hand (ADR-0070's amendment "the card's own end and its losses"):** 75 cards
  (Spectral Shepherd, Nobody, Mirkwood Nurturer: .45% of limited's play; counted as read today, with no worth and no
  word) are to be LEARNED under the existing kind "back in hand" ("a card comes back to your hand to use again", group "Gives
  you extra effects", events), no new kind; a slice of its own.
- **The two-faced Sagas that come back transformed (same amendment):** Clive, Crystal Fragments, Dion, Jecht, Jill,
  Joshua, Terra. Five of them exile themselves at the last chapter and never leave for good, so their loss is false;
  the slice only lowers it.
- **HIGH, a back face that is sacrificed (same amendment):** Jecht's back and Crystal Fragments' back really are
  sacrificed after III, and their turned-over bodies still read as lasting.

## From the eleventh stack (the read-through's first tenth and the opening, 2026-12-23)

- **The opened lines are work, not an end**: 73 lines on 71 cards (and four sisters holding the same ability) do not count as read until fixed (the owner's decision 218; ADR-0070's amendment "the read-through's unfixed misreadings are opened"; the rows `open-tenth` wrote in `data/open_lines.json`, each with its word). A fix closes its rows in the same slice. The larger groups: sides read wrongly (Herd Heirloom, Back for More, Surgical Suite), amounts of life, a payable exile read as sure (Morgul-Knife Wound), half of a group (Split the Party), "attached this way" (Thorin).
- **Vraska, Betrayal's Sting's -2 takes a creature out by turning it into a Treasure artifact** that is no longer a creature, and no
  family reads it: neither the removal number nor the row counts it, nor is it said that its controller keeps the Treasure. One reading with the other
  "becomes an artifact" answers.
- **Rakdos Joins Up's legendary deaths** (.67 a copy on limited): the rate was judged by nobody (the judges' line was fixed earlier for another fault). Unknown direction.
- **Six removal figures stand at the CEILING, not as floors** (ruling G634 D1: a spell's or an enters trigger's counted damage keeps "a kill of any size" until a count per copy seen exists): Master the Way among them. See "Counted sizes" under `read-tenth-D`: that count closes these rows.
- **Curtains' Call as an upgrade for Chaos Warp** (Most Wanted, the fall-through's scoring): doubtful, and the card's own reading has not been judged.
- **Gilded Ambusher's damage to the opponents is parsed as damage to a creature** (seen by the plan of the measurement "what an answer cannot take"): a removal it does not have. Not traced.
- **The tools that write the opened rows live outside the repo** (`open_unfixed.py` from the judges' verdict files, `merge_open_lines.py` for the digest and the count): they do not compare a row with the judges' BASE (a line fixed since is opened again: Windcrag Siege), they pool conflicting verdicts silently, and a "missing" verdict always opens every family. To be fixed as they move into the kit.
- **The Sieges whose back is no creature: a count of their own (2026-12-23; ADR-0070's amendment "lines read
  wrongly that no row could open").** Twelve cards, open: the count in `data/back_faces.json` is of creatures
  standing. The measurement, as its own slice: `impact/back-faces/count_turns.py` again over MOM with the twelve's
  Arena ids added to `work/ids.json` (its `cards.py` takes them from the owed creature backs alone): the share
  standing with the back up for the ten permanent backs (their stay is in the stints); for the two sorcery backs
  (Alara, Kylem), which are in no battlefield list, one more column, the first own turn with a cast listed under the
  back's id AFTER the front arrived (`17lands-tidy/TRAPS.md`: that id lists both casts). Then `back_face.way` reads them.
- **The other backs that are no creature and read as if always turned (same amendment):** 66 two-faced cards beside
  the Sieges and the planeswalkers give figures on such a back (23 artifact fronts, most of them crafts; 22 creatures,
  Sheoldred's and Vorinclex's Sagas among them; 15 enchantments; 6 others), `impact/open-shapes/survey.txt`. Not judged, not opened.
- **A fight with "a creature an opponent controls" reads a part "yours, if aimed at your own" (same amendment):**
  `deaths.py` makes the side of every fight `either`, since the one it fights may be yours; the target's side is then
  lost to the readout. Epic Fight is open for it; every other such fight reads the same. A fact on the link, not rows.
- **Unearth's own exile reads as a creature of yours lost (same amendment):** Cityscape Leveler (.61 a copy seen)
  is open for it, its figures stand; Yotian Frontliner (.90), Hellspark Elemental (.87), Platoon Dispenser (.73) read the same.
- **Untested in `opened.py` (same amendment):** `only` on Epic Fight. `only` holds one name a reading.
- **A taken creature an Aura makes small (same amendment):** Coerced to Kill's family `taken` is out whole; the half
  "theirs: the body gone" (5.78) was right. A row takes out a family, never one part of it.
### After slice read-tenth-G (2026-12-23)

- **What a line's mana gives the spell it pays for** (`answers.MANA_RIDER`, 18 cards; the meter loses about 1.3% of the
  played pool's weight by it, most of it Cavern of Souls): silent, no family answers. A reading for "can't be
  countered" would take `uncounterable_impact`'s countered share over the casts the mana pays for: the count of those
  casts is missing.
- **Still opened, one card each, all under .003% of limited's play**: Goldnight Castigator (its own doubled damage needs
  a learned kind of its own: the owner's), Unexpected Request (the unattach ends its own attach), Ob Nixilis
  Reignited (the emblem's holder: `LifeLink.whose`), Rubble Rouser (a mana ability's "when you do" at its mana's
  uses), Diligent Zookeeper ("for each of its creature types": no count is held), Runescale Stormbrood ("or a Dragon
  spell": a row since deleted said "noncreature or Dragon spell").
- **An option chosen as the card enters** (`ChosenLabelIs`: Windcrag Siege and 17 more) is no `option` on its links; its
  figure is right (each option at its full number, decisions 122 and 125). Mark it when `option_readouts` is read.
- **An activation that asks X energy** (Chthonian Nightmare): what it spends is unread, its energy counted left over.


### Lands and mana, the road's first part (2026-12-23)

- A land that fights with an X size (Lair of the Hydra), and the boosts such a land carries or gives while it fights (Great Hall of the Biblioplex, Lavaclaw Reaches, Wandering Fumarole, Raging Ravine; Restless Prairie's, Ridgeline's and Vinestalk's attack triggers), have no number: the trigger's rate is the animation's own uses.
- A land's own extra mana (Arid Archway, Sunken Citadel, Fire Nation Palace, Evendo, Three Tree City, Muraganda Raceway) has no number (slice M5's word).
- The rest of the list, by card: `impact/road-lands-mana/faults.tsv`, outcome X.

## Left by `road-boost-counts` (2026-12-23)

- A card that has the creature type its own group names (no "other": Cordial Vampire, Kinsbaile Cavalier, Thrakkus
  the Butcher) is not counted as always there: `boost_impact.group_reach` asks `_counts_itself` for printed
  narrowings only. Counting it moves 35 cards (`impact/road-boost-counts/fix/itself.txt`), most of them lords, far up;
  a doubling of "each Dragon" would also need the card read on its own body. Thrakkus's line is opened until then.
- The best-of rule for two triggers with no rate on one card may hold down other cards than the eerie ones.
- An Aura that lowers POWER alone (-3/-0, -X/-0 by a graveyard) has no reading on the creature it is attached to
  (`SHRINK_WORD`): Spontaneous Mutation, Disturbing Conversion, Song of Stupefaction. `boost_impact._shrunk` reads the
  same loss held by a static or a turn; the graveyard's levels are in `graveyard_levels.json`.
- "Whenever this creature attacks a battle" (`attack_target_filter`) is a condition `ability_boost_impact` does not
  see: War-Trained Slasher is opened. Give the gate a word before its count.
- The share of creatures that are face down, and mana from a Treasure spent on the cast are
  counted by no file: Secret Plans, Jaded Sell-Sword, Kalain. (A completed dungeon is counted since the amendment "the counts of
  batch 3"; left of it: the initiative's Undercity, and the flying Eccentric Apprentice gives with its one-turn 1/1.)
- Basic land types are counted by turn since the same amendment. Not on that row: Gaea's Might (the trick's own row), Zar Ojanen
  (toughness LESS than the types), Bortuk Bonerattle (mana value at most the types), Sphinx of Clear Skies (a pile).
- **A Room's second door reads under its own curve** (found, not built): Elegant Rotunda's opens for .50 of the Rooms cast, .69 in
  the log. .12 of the gap is the STAY: a Room stays as the pooled "other" permanent, which loses about a tenth of its copies a
  turn because the pool holds Auras, Equipment's rivals and things that use themselves up; with no loss it reads .62. A stay of
  its own for enchantments that do not leave by themselves would mend it (`counts3-c/rotunda_gap.py`).
### From slice road-boost-conditions

- A one-turn boost aimed at one of SEVERAL creature types (Rockface Village: Lizard, Mouse, Otter or Raccoon; .28% of limited's land play) reads nothing: no file counts several types together outside `kinds_held.json`'s keys. Wanted: the share of the decks of the sets that play the card, as `kinds_in_decks.json` has it for one type.
- A conditional rider beside a one-turn boost is opened (`opened.RIDER`): its share of the uses is counted for no condition.
- A granted keyword action with a number (Fire Nation Palace's firebending 4) and Blinkmoth Nexus's narrowed pump stay unread by row R1.1.
- Not reached: the misread and unread lines listed in the slice's `after.txt`.
- The MISREAD rows with outcome X in the slice's `faults.tsv` (27 cards) have no `data/open_lines.json` row and still count as read.
- An activation's restriction takes Chitinous Crawler's and Timestream Navigator's effect events out: the quick pass reads no such condition there.

### Keywords given, the road's first part (2026-12-23)

- A granted ability's mana is not on its link (Dragon Mantle's "{R}: this creature gets +1/+0"): `boosts._granted_link` reads the host card's cost (0), so its uses have no price and it stays unread.
- `boost_impact.haste_part` asks for no effect but the grant among the key's `unit_effects`, which hold a land's "{T}: Add" too, so Hanweir Battlements' haste reads nothing.
- A payment asked as a card enters ("you may pay {1}. When you do": Merry Bards) has a word and no share.
- A Cursed Role (base 1/1) on your own creature or an opponent's has no reading (Diminisher Witch, Cursed Courtier, Spiteful Hexmage).
- The rest of the list, by card: `impact/road-boost-keywords/faults.tsv`, outcome X.

### From slice road-draws (2026-12-23): its second half

- A search for a kind the composition does not hold: a named card (Gathering Throng, Tempest Hawk, Dragonstorm Forecaster), a creature with defender, with no abilities, of toughness 2 or less: each countable over the decks of `kinds_in_decks.json` (copies of the named card a deck that plays it holds; the share of creature cards with the keyword).
- A look or a surveil at a counted number of cards (Nael, Voda Sea Scavenger, Cerebral Download, Nahiri's Warcrafting, Slimefoot's Survey) selects nothing with no word.
- "You and target opponent each draw": the opponent's half has no part (Love Song of Night and Day, Secret Rendezvous, Flumph, Loran, Gleaming Splendor, Scrawling Crawler).
- A condition the card itself never breaks ("if this artifact is untapped" on Howling Mine, which has no {T}) is no condition: .414 a side for about 2. A trigger that asks for a second opponent (Karazikar, the Eye Tyrant; Breena, the Demagogue) does nothing on a two-player board: .64 and .56 for 0.
- "Each opponent discards a card. Each opponent who can't loses 3 life" (Liliana, Waker of the Dead, Entropic Battlecruiser; Cruel Grimnarch's life gained, Skullslither Worm's counters): the discard is read, the other arm stays opened: it could read the same empty hand (row R2.3) in the life and boost families.
- A condition on the cards in a hand ("seven or more cards in hand"), on several counters or on creatures that died this turn still reads the one condition value; `n:hand` and `n:died` are counted (`board_counts.json`). A loss "unless" its kind is one no file counts reads it too.

### From slice `road-removal` (2026-12-23)

- **Counted sizes: a count per copy SEEN is wanted before any reading by the board's count** (row R3.2; G691): the
  provisional count is per CAST.
- **Swooping Pteranodon**: the victim is narrowed by what its trigger watches (`deaths._creature_narrowing` is given
  `event or target`): yours .68 to .01; in no pool.
- **"Attacking or blocking" reads below "attacking"** (`impact.py`, the `Either:Attacking|Blocking` kind): Divine
  Verdict and eleven other limited cards, LOW; the second round has it.
- **A bound on the mana value that is a count** (Quag Feast, Drown in the Loch: `Cmc:LE:counted`) moves nothing: .72, HIGH.
- **The bundle's shapes not planned**, by play, are in the work order's section "Left".

### What `road-parser` left (2026-12-23)

- Cut Short's two states are dropped by the parser ("planeswalker that was activated this turn", "tapped creature").
- No count: gifts given (Jolly Gerbils), teamwork paid (Agent Maria Hill), {E} paid in a turn (Izzet Generatorium:
  phase's `EnergyPaidOrLostThisTurn` as an activation condition gives no trees), permanents sacrificed in a turn (The
  Balrog: `SacrificedThisTurn` in a cost change gives no trees).
- Bloomvine Regent's front face stands twice in phase's data, the two records not equal: its trigger is read twice.
- Minimus Containment's Enchant keyword (nonland permanent), Undercover Operative's shield counter, Diligent
  Zookeeper's count of creature types, Primal Prayers, Wild Shape and Bewitching Leechcraft: no row (the canary asks a
  changed ability; a lock a counter lifts is not said as a full one).
- Parked still: Marchesa's condition, Weftwalking, Aether Revolt, piles, the
  emblem of Ajani Steadfast, Shadow of Mortality, Supper for Spiders, two crafts by material.
- Parked or misread as before, no row (the old reading was the better one): Karn, Living Legacy's emblem, Combustion Man,
  Gimli's third time, Suppression Ray's {E}, Arrow Storm, Break Out, Turtles Forever, The Great Work, Timeline Culler.
- City of Brass (-.76) and Mana Confluence (-.84) lose their life once a game; a painland's damage is read at each tap
  (-2.70), and theirs costs more.
- "Tapped" does not lower an instant's kill on any card ("attacking" does, by the counted .76: ruling G728).
- `uncounterable_impact.py:186` reads each family without `opened.as_read`: no played card is both opened and "can't be
  countered" today.
- Opened, each needs a read: a natural 20's rate, "put there this turn", a cost cut for face-down spells alone, X of N or
  more by the X paid (`how_many.x_paid`), and whose a permanent is in a trigger handed to an attacking creature.

### What the thirteenth stack left (2026-12-23)


- **What the thirteenth stack's reviews left** (2026-12-23; the seven first parts of the road, ADR-0070's amendments of that day).
  (a) Officious Interrogation: the row that types its clause reads a plain investigate; the payoff for each target its text prices (`per_target_payoff`)
  is no longer signalled for it, and it was right. (b) `test_every_row_is_read.py` pins the rows a reader never asks by (card, field): a second
  empty row of the same card and field hides behind the first, and no test asks whether a row's FACT is true of the card: a review read them.
  (c) Two mutations survive: `opened.as_read(..., SECOND_CAST)` without the second cast's own family, and `if moved_by_each and amount is None`
  in the draws. (d) A price that is a choice ("discard a card or pay ..."): Lightning Axe's extra cost stands in no
  number, neither the card nor the mana; Titania, Rugged Rumbler's ward reads its mana alone (HIGH: the cheaper of the two is paid).
  (e) A line opened because one of its figures is wrong takes its right figures along (rulings G659, G660): the opened rows of this
  stack say in `why` which figure each waits for.
- **The pairing lists, what they still miss** (slice `fit-lists`): "mana for X" has no supply in Weirding Wood, Find the Path,
  Resonating Lute and Great Divide Guide (a land that taps for more, or for any colour, handed out by another card). A card that
  wants a kind is never read as its supplier too (a lifelinker that pays off life gained: Shanna, Purifying Blade), as the pairing
  test measured it.

### Left by "misread lines: whose life" (2026-12-23)

- Blitz is LEARNED (`another cast`); a real way in `ways.py` (its own cost, turn, body and card) is open, for evoke and impending too, which are still misread.
- The rest of the slice's list, line by line: `impact/misread-life-ways/open.tsv` (granted mana's side, the mana of a spell that does more, an additional cost's "or", what an opponent does instead, excess damage, a Phyrexian symbol).
### Left by "a Role on the creature named before, a token's counted size, and haste for the turn" (2026-12-24)

- The haste a token is given for good ("They gain haste." with no end: Chandra, Acolyte of Flame, Desert Warfare, Sparkspitter, City of the Daleks) keeps its word: a body's rents never read haste, and
  the reading of haste for the turn takes only one that ends. None is a limited card. The same reading would do: each token's attack on its first able turn, in life points.
- Volatile Fault's Treasure (.049 of play, a land) is yours and keeps its word: read by the mana number's own rule for one use it would be .96 mana, six times the .16 uses of the line that makes it. The mana of a token beside an answer wants the ANSWER's uses (Spiked Pit Trap reads .36 the same way).
- Slime Against Humanity's token stays a 2/2 with its counters a word: no file holds the copies of a card in its own graveyard and exile. One copy more makes it a 3/3.
- Aatchik, Emerald Radian makes a token for each artifact and/or creature card in your graveyard and still counts ONE (.61 tokens); the creature cards alone give 1.01. The count of made tokens is read by the tuner: a scored slice's.
- Haste given to each creature that enters (Wartime Protestors) or to the other creatures once (Draconautics Engineer) keeps its word: read by the event's rate, the first gives .97 hasty arrivals where the counter of the same trigger is placed .60 times; the two halves have to agree first.
- Haste for a turn leaves out: menace, lifelink and other keywords of that one attack (Midnight Mayhem), the creatures beside the tokens where every one of a kind gets it, and tokens whose line also raises power (Heroic Reinforcements, Kavaron, Kyren Flamewright).
- Open, with their words: vigilance (Pym Particles), indestructible (Inspiring Call, For the Common Good) and hexproof (Veil of Summer) for a turn; protection from a color for legendary creatures (Éowyn, Fearless Knight); the deathtouch and lifelink one spell gets (Judith, Carnage Connoisseur).
- For our own parser: Outlaw Stitcher's "then put two +1/+1 counters on that token for each spell you've cast this turn other than the first" is parked (`put_counter_tail`).

### Left by `words-1` (2026-12-23)

- **One-turn vigilance has no row** in the trick run: Diplomatic Relations, Dig Site Inventory, Pym Particles and Now for Wrath say a word.
- **The share of a bite or a fight is one for every pump** (`impact.SPELL_FIGHT_SHARE`): the run's own cards split it .942 with none, .976 at +1, 1.053 at +2 or more (1 to 4% of a card's figure; `plan-words-numbers/k1_shares_by_pump.txt`).
- **Ent's Fury (our parser)**: "Put a +1/+1 counter on target creature you control if its power is 4 or greater. Then that creature gets +1/+1": phase hangs the condition on the whole chain, the pump's is none. **Blizzard Brawl**: "the creature you control gets +1/+0 and gains indestructible" is parsed as the card itself.
- **The count of made tokens reads one of Eldrazi Repurposer's two** (as it is cast, as it dies): .837, the two triggers' 1.33.

## Left by the fit number (2026-12-23)

- **A card nobody knows is dropped before fit** (`tune.py`'s `fit_deck`): a 40-card deck with one then
  says "sized for decks of 40 to 42 cards alone", and a 41-card one is sized as 40, unsaid.
- **The shape's reason is not said** ("your third five-drop", decision 184): `CardFit.shape` is a
  figure with no words.
- **The strength slice says whether its line holds the legend rule**: `fit.usual(card)` has the usual
  second copy of a legend in it, and the refit plan's 2H leaves that kind out.

## Left by the second round (2026-12-23; its amendment says how each reads today)

- **Two arms of one replacement are two learned lines** (Thunderous Velocipede: one counter, "otherwise" three).
- **A price every number leaves out and no word says**: other permanents tapped (23 cards, .78% of play), counters removed
  (17, .12%), cards exiled from a graveyard (52, 1.29%, most of them the card itself).
- **A lasting counter bought at a loss keeps its price** (a creature or a card given up for one +1/+1 counter): only a boost
  for a turn is held to what its price is worth (`paid.at_a_loss`, 2026-12-25), and what an artifact, a Food or a land
  given up is worth nobody has counted.
- **A crafted back's chance looks low** (Inverted Iceberg .29 by turn 8, .51 of copies counted).
- **`token_counts.second_in_a_turn` hands the fed rate limited's board** on every board.
- **Split cards at both halves' joint mana value**; Photon Blast Barrage pooled with real copies; the five basic land types
  read by land names in `_threshold`.
- **Two faces as options of one card** (Legion Leadership, Whirlwing Stormbrood); a craft's back that is no creature
  (Clay-Fired Bricks); how often a planeswalker's back turns.
- **Counts still wanted**: cards of one colour in hand by turn (Force of Will and kin, 5 cards); a creature with its own
  death trigger, how often it leaves; casts from elsewhere than the hand; a pump's creature dying that turn (.21 counted,
  .7 read: Felonious Rage; `impact/pump-dies/`).
- **Skeletal Swarming's group is named "Each Skeleton" by the parser**: a rule of our parser.
- **A card found by its own name behind a price** (Llanowar Sentinel): its link reads, the card's `arrivals` does not.
- **The readers of events and conditions: what readers-pins left** (2026-12-23; ADR-0070's amendment
  "a card's own lines beside its event's count"; `~/mtg/tuner-work/cause-graph/impact/readers-pins/`
  `faults.md`, `triage.tsv`): (1) what a card's own surveil, look or discard puts into its graveyard, and a
  land it gives up, feed no trigger of its own (Unshakable Tail, Oglor, The Gitrog Monster: low; its own mills
  do since "what a card's own lines bring"); (2) Ugin's Binding became a wipe
  for the removal row; (3) a save until end of turn is read once a cast, not once a turn (Veilstone
  Amulet: high); (4) a creature card a mill puts into the graveyard and its card returns or lets you play
  has no number (Colossal Grave-Reaver, Grolnok, the Omnivore); (5)
  "leaves the battlefield without dying" reads every creature that leaves (Three Tree Scribe: high);
  (6) `impact.refill_paid` and `cost_impact` still read the two cast-trigger rates of the decks that
  hold the card (ruling G731 took them off the draw number alone).
- **The sets that ask, and what feeds a trigger: what mend-reads-1 left** (2026-12-24; ADR-0070's amendment "the sets that
  ask, and three more things a card's own lines bring"; `~/mtg/tuner-work/cause-graph/impact/mend-reads-1/deaf-finds.md`,
  `fed-twice.md`): (1) `data/casts_by_set.json`: four of its rows were counted by two people who did not see each other's
  figures; colourless by the second count, now made again, and `colourless|7` with it, wait for another's count; (2) a Clue cracked on your own turn is no second draw (Loxodon Eavesdropper, Raven
  Eagle: low); (3) Gremlin Tamer's two arms are read as the best one, not both; (5) the card Dredger's Insight takes from the graveyard as it enters; (6)
  `their_artifact_given` counts artifacts that left, not those sacrificed: high; (7) an own line's card put back or put
  into play that is no token feeds no "enters" (Airbender Ascension, Distinguished Conjurer), nor does a populate
  (Nesting Dovehawk: how often you have a creature token is uncounted) or a connived counter; (8) hits by a kind of creature nobody counted (a Warrior, one with a counter) are seven in ten: high, but where
  the card is itself of the kind, whose others' hits read the kind's counted share (G764; a Vehicle's own hits below); (9)
  Killian's Confidence returns at each hit, cast again or not: high; Stronghold Arena's cards are read once, its life
  loss at every hit.
- **Hits by your legendary creatures** (2026-12-24, the check of mend-reads-1): "whenever a legendary creature you control deals
  combat damage to a player" is seven in ten of every hit; Vraska Joins Up reads 1.02 cards for a hand figure of about .2
  (stated: legendary creatures at .15 of the hits). High; it wants the share of the hits that are theirs counted.
- **Evidence of a total nobody counted rounds up to whole cards** (the same check): evidence 4 reads evidence 6's chance from turn 5
  on, .125 for .28 by hand, both totals asking two cards. Low: Surveillance Monitor .44 Thopters for .49, Evidence Examiner
  about a tenth low.
- **A token refused for its colour** (the same check): Glaring Fleshraker's own Eldrazi Spawn is a colourless creature that enters,
  but `fed._names` does not read a colour, so its damage stands at seven tenths of every creature, .84 for about .55.
- **What mend-reads-3 left** (2026-12-24; the same amendment): a card's own hits are any body's (.315 a turn), a flier's too: Zurgo
  and Ojutai .75 cards for about 1.06 counted (low: the others' Dragons are read at the share of the decks of the sets that
  play them); a Vehicle's own hits are not read (`fed.hits_itself` asks for a creature: The Thanos-Copter); the row
  `colourless` weighs the set of Ugin's Binding, which asks for seven or more alone (about 2% high); a group of your legendary
  creatures reads the pooled share of the 24 sets (Aerith Gainsborough's death: .10 counters beside her), not that of the sets
  that play them (`kinds_beside.json`, .17: about .26); lifelink an Equipment, an Aura or a token has feeds no "whenever you gain life"
  (low); the rule that reads "other than your first spell that turn" (Geralf, the Fleshwright, open) has Curse of Shaken Faith
  to read as well, where phase drops the same words; no number reads that line today; a counter on each creature of a kind the card
  itself is does not count the card: Minwu, White Mage, a Cleric, grows about .13 of a Cleric a life gain, never herself (low); a land's
  ability that asks seven lands is read once on the turn the land comes, turn 1 (Shrine of the Forsaken Gods: next to nothing).


## Left by the move to phase v0.148.0 (2026-12-23)

- **What the words guard does not hold** (`test_no_words_said_otherwise.py`): a table of other words with no typed node in it,
  one under another tag key or in a folder of `data/`, a python table of one card's structure or words, one card's sentence
  as a pattern outside the pinned section of `clause_grammar`. The core of our parser brings a stronger one.
- **One dead arm left** (`deaths._dealt_by_one_named`'s `Referent`: `shape_compat` writes it back to `Target` first; no node
  of the pool holds it).
- **The numbers must learn what phase now writes right** (no parser rule needed; what is read since is in ADR-0070's
  amendment "what the numbers learned from the new parser's lines"): a look's second keep (`Dig.second_keep`: Choco,
  Seeker of Paradise, Wakanda Forever!; their lines are open by that shape until a link reads it); a base size set for good
  by a paid step (Evolved Sleeper); a creature until end of turn sized by a count
  (Iron Man Armor); tokens a target player makes (Dark Salvation); a solved Case on another family's line (Case of the Filched
  Falcon); a replaced mill (The Water Crystal, Bruvac); a card from outside the game (North
  Wind Avatar); equipping at instant speed (Forge Anew); two spend limits in one list (Volshe Tideturner); a card "with {X} in
  its mana cost" (Rosheen, Roaring Prophet); energy paid or lost this turn (Izzet Generatorium).
- **Doubts of those readings**: the X of a base size is all the mana the lands leave (HIGH) and, with waterbend, the lands'
  alone (LOW); a card exiled from the hand after a draw is not taken off the draw (Nexus of Becoming); Gemstone Caverns'
  exile from the opening hand has no figure on purpose; Fractalize ("X plus one", set by a spell) is read by nobody and is
  not in the work list; Crabomination's cast is one in the three quarters every free cast from outside the hand has.
- **Read wrongly before and after the move**: "emerge from artifact" gives up an artifact (CR 702.119b), read as a creature of
  yours (Crabomination, .594; `deaths.py` asks no `sacrifice_filter`); "you can't cast this during your first, second or
  third turns" is typed (`casting_restrictions`) and read by nobody (Jace Reawakened's turns out begin on turn 2, HIGH);
  a condition on what was given up reads the one condition value (Gríma); a body's counters for the colours spent are
  read whole (Wildgrowth Archaic: two colours ask three mana, HIGH).
- **Sentences phase leaves out or writes short** (rules of our parser): what a look may take (You Meet in a
  Tavern, Rip, Spawn Hunter, Getaway Barrel); a second look under "if you don't" (Planar Genesis); a cast per graveyard
  (Flotsam // Jetsam); the gift of Octomancer; Cat Collector's
  "for the first time each turn"; Arrow Storm's "instead".
- **Lanes that read low on purpose**: a put "from your hand or graveyard" gives no graveyard signal (Liberated Livestock and 21
  others); the counters a spell just cast enters with are phase's `AddTargetReplacement`, which no lane reads (four cards);
  "draw two instead" beside the draw it replaces counts both (Lukka, Wayward Bonder).
- **Left by the mends of the figures** (each with the figure read off the card): Druid of the Emerald Grove's "and the
  other into your hand" is in no node of phase's record (a rule of our parser; .495 on Brawl for about .77), its lands
  are rounded up to one; Dawnhand Dissident gives up three counters a cast nobody weighs; a half that waits for seven quest
  counters reads at the one condition value (Vengeance Mission 1.244 for 1.17, Conquest and Support Mission the same).
- **"You and that player each ..."** outside the life number reads your half alone (Bloodroot Apothecary, Thran Spider,
  Sylvan Offering, Benevolent Offering, Oath of the Grey Host, Zurzoth's discard): `InstructionPlayer.with_opponent` is
  there for the token, mana and discard links.
- **One text, two readings by how phase writes it**: the share .903 that a two-colour "AnyOf" filter reads
  (`impact.py:289`) was counted on ONE card, Repel Calamity, "power or toughness 4 or greater", and says nothing of
  colours; Fry, Noxious Grasp, Terminal Criticism and Flourishing Grapple (.502) still read it. Deathmark's two-filter
  reading (the two colours' shares, .407) is the right one.
- **High, seen on the way**: Kumena's Awakening's draw for the opponents (as if you never have the city's blessing); a sweep
  spares commanders on Brawl and Commander (one permanent a player); Rot Hulk's "X, the number of opponents".
- **Shown as nothing on the card**: about 48 triggers with no rate whose whole effect is "each player" (Manabarbs, Ankh
  of Mishra, Zo-Zu, Psychic Venom): `impact.best_by_ability` drops a line worth nothing.
- **Read on v0.133.0 by a hand-made row, unread until a parser rule types the sentence** (the rows of the slices laid over
  the move; the readings of the links stand ready, with the figures their tests held): Axebane Ferox, Bewitching
  Leechcraft, Case of the Locked Hothouse (the play beside the look), Danitha, Benalia's Hope (two zones, attached),
  Disa the Restless, Freelance Muscle, Invasive Surgery, Karn's Sylex, Kaya, Spirits'
  Justice, Keen-Eared Sentry, Mordenkainen, Pick the Brain, See the
  Unwritten, Squee, Dubious Monarch (its second cast), The Balrog, Durin's Bane, Timeline Culler, Titania, Rugged
  Rumbler (its ward), Ugin's Labyrinth (which card is taken back), Weftwalking, Wild Shape, Zariel, Archduke of
  Avernus.
- **Dog Umbra's two uses are no longer told apart.** "As long as another player controls enchanted creature" is parked,
  so the lock and the armour are both read in full beside each other; they are one or the other (`choices.whose_creature`
  asks for the typed condition).
- **A permanent's additional cost rides on an unparsed line.** `crosswalk/core.py` hands the cost to any ability of kind
  `Spell`, also to one phase could not parse, which nobody reads: Titania, Rugged Rumbler's "discard a card or pay {2}"
  is lost with its ward. One card with a price it must pay; a permanent's unparsed line should be no carrier.

### Three commands that still ask where the card data is (2026-12-23)

- `mark-owned`, `find-commanders` and `mtga-import` declare `--bulk-data` themselves and never look for the downloaded data. `mark-owned` is the one that matters: without the path it matches no Arena nickname and says nothing (a card owned as "Wild Rose Rebellion" is not found for Counterspell). The other two require the path. All three can take `deck_cli.bulk_data_option` and `resolve_bulk_path`, `mark-owned` with a line where there is no data; deck-wizard passes the path today.
- `combo-discover` filters by format and platform after it asked Commander Spellbook for `--limit` combos, the obscure first: it says how many the filter left out, but does not ask for more by itself.

## From slice `mend-bump-4` (2026-12-24)

What the job reads (`_analysis/job_quality/`) still read wrongly after the move to phase v0.148.0, by small amounts:
- **Speedbrood Stalker** (removal, .47 to .43): "choose target opponent ... That player sacrifices" no longer reads as an
  opponent's (`sacrificing_side` takes a target player for either of you): the target's own controller word is not asked.
- **Drown in the Loch** (removal): the kill's mana-value bound counts as a condition, the counter's own does not.
- **Calim, Djinn Emperor** (recursion): `repeat`, though its use discards the card itself.
- **Benthic Explorers** (ramp): `fixes` reads whole, though the colours are those an opponent's land makes.

### Left by "a small removal spell is held for its size" (2026-12-23)

- **Small removal nobody counted is held for its size too, and reads as if it were not** (limited): an "instead" (Burst Lightning, Galvanic Blast, Torch the Tower), a mode (Collective Brutality), a second face (Embereth Blaze), a second way to cast it (Blooming Blast, Tribute to Urborg), a size that grows (Desert's Due). 27 cards of limited's pool hold such a 2 damage or -2/-2. A count of the first kind, on the casts that take the small arm, would settle most of it.
- **Size 1 wants more cards** (five counted: 1.22 +- .09, 1.39 +- .17); it reads size 2's figure (row R3.3).

## What the reviews of 2026-12-23 and 24 left

Each as its reviewer said it on that day: look at the code before acting on one.

### Numbers that read too high, too low or nothing

- An "otherwise" arm ignores the chance of its own find: Courier of Comestibles, Pulsar Squadron Ace, Rosecot Knight.
- Nine cards that wait on a creature LEAVING read the rate of deaths; also Brightcap Badger, Scalding Viper, Pippin's Bravery.
- Imskir's artifact is charged .62 for .23 kills; the own losses of Spiteful Bully, Whiptail Moloch and Capricious Efreet read 0; Ambergris and Food Chain read a floor.
- 103 backs read nothing with the word "a back whose turning is not counted" (`counts3-e` counts them).
- Master's Councillors reads the average deck's graveyards without its own mill: 1.18 for about 1.9.
- A price of two arms with neither to give (CR 118.12) is still read as a gain: Chandra, Spark Hunter .59 for .51, the others under .04 (`having.other_arm` beside `permanent_arm`).
- Sandstone Deadfall gives itself up and its link says `repeatable`; Rhystic Lightning's 2 damage "if they do" is unread (both unplayed); Red Hulk's removal .416 stands at more than the ONE damage its life line reads.
- Dog Umbra adds protection 1.98 to a lock of 6.39: the mend that keeps two families from counting one save covers card draw, mana and made bodies only.
- Small misreadings: See the Truth, Dawnhand Dissident, Hallowed Respite, Planar Genesis, Starving Revenant.
- Small burn: kickers and "instead" are not in the count of small creatures; three lines of `ways.cast_for_its_mana_alone` are dead; Sewer Plague.
- Gifts: Tether Technician, a granted line behind backup, Lorehold; Inti at .82.
- A discard you may make: Olivia, Mobilized for War reads the stated .7 for the counter it buys and every event for the discard (`boost_impact._rate_in`, row Q1.1; the counted share stands in `rare_conditions.a_card_to_discard`); Highway Robbery (a discard OR a land) reads no share.
- A spell half with {X} reads X as 3 and was counted at its printed cost: Exude Toxin stands in the count of two-mana Omens and reads the pooled row of five; Grove's Bounty the Adventures of four.
- `life_moved` and `boosted` called straight on a card of two halves read both at the permanent's casts; the registry's own readings add the halves right.
- Three guards of the two count slices that no test holds and no limited card needs: `bought_with_a_card` on a named kind of discard, the mana family's sum of two halves, a half's `first_cast`.
- Rooms: the door opened SECOND opens too seldom, the dearer (Weight Room .34 against .63 in the log, Elegant Rotunda .49 against .72) and the cheaper after a dear cast (Cadaver Lab .38 cards against .75, Unholy Annex 1.53 against 2.06): the paid curve of turnings the number already used, and a Room's stay.
- Rooms: how often, and when, a Room's SECOND door is opened, by its price, is to be counted.
- "Whenever you complete a dungeon" (Varis, Dungeon Crawler) keeps a stated rate though the count of dungeons holds it.
- A paid search to the hand reads the trigger's row of copies left (Trustworthy Scout alone; no test fails if that changes).
- Growth-Chamber Guardian, Elvish Clancaller and Gigantiform are rares that read a common's share of copies left: HIGH (none is in limited's pool).
- Land types: Nael's "five basic land types" is read off the five NAMES; Gaea's Might, Bortuk Bonerattle, Zar Ojanen and Sphinx of Clear Skies stand outside the count.
- One use a round of an X that takes all your lands may be priced too high; an X payable on your own turn alone still gets the opponent's turn's uses; the lands of the arrival turn are not in it; no test ties size and price to one turn.
- Unlucky Cabbage Merchant and Attack-in-the-Box stand at 1.05 times their casts; Breach the Multiverse shows no arrivals; the share at `impact.py` near line 289 is a borrowed one.
- Adventures on Brawl and Commander read their spell half too high, the Virtues' too low; Dramatic Accusation is a rounding.
- What an animating land's station costs in time is not counted (three rates for Kavaron); Cat Collector lost its figure at the update.
- The bite's share is not split by a pump that comes with it.
- A land THEY search for (Erode, Sundering Eruption, Path to Exile, Assassin's Trophy, Volatile Fault; 14 limited cards, .032 of a deck) has an event and a learned line and no mana of theirs: about .64 for Erode by hand.
- Toughness alone to all your creatures (Borrowed Grace's second mode) reads the old row of a pump on one creature: .093 / .201 / .662. No power is given, so the .662 life should be 0; kept by the counted cells would be about .36.
- A player OR a planeswalker (Skullcrack 2.229 life and .002 walker, Jeskai Charm 2.898 and .007): one damage, two figures that nothing marks as alternatives.
- A use that needs a state (Unholy Heat's delirium, Galvanic Blast's metalcraft) reads .7: HIGH, tiny.
- What aims at any permanent takes a battle second, before artifacts (`noncreature_impact._AIM`): destroying or exiling a Siege does stop it, but its owner casts a bounced one again (129 limited cards, .482 of a deck; 31 of them bounces, .121).
- End Hostilities counts every opposing artifact and enchantment, attached to a creature or not (no count of the attached ones): reads high.
- "Draw a card for each permanent destroyed this way" (Death Begets Life) is one card a cast; its own figures say about 2.56. Nothing reads a count of what the same instruction destroyed, for creatures or any other kind.
- `labels._ONE_KILL_ROUTES` holds "defense", so the `removal` key takes damage to a battle for a kill. The tuner reads that key: a slice of its own, scored.
- Unyielding Gatekeeper's leave links carry the option `|target` where its unit's option is `|cast`, so `test_every_link_of_an_option_carries_it` would fail with the card in the snapshot (seen on d99f271dd too).
- Basking Broodscale's adapt mana reads .553 where .262 is right.
- Zimone, All-Questioning makes Primo only on a prime number of lands, and `token_counts.size_levels` reads the plain spread of lands, so 4/4 and 6/6 stand in it: 8.87 on limited since the body curve, about half a point too high.
- One token for each of a group nobody counts is read as ONE: Valduk, Keeper of the Flame's attached Auras and Equipment (HIGH: 2.3 Elementals), Release to Memory, Foggy Swamp Visions, Clone Legion. Copies of permanents that need be no creature (Oko, the Ringleader's -5, Second Harvest), the Roles of Twisted Sewer-Witch and Asinine Antics' count, and Ocelot Pride's copies under the city's blessing are made by no number.
- A land of a named type that ANY player's land may be (Baru, Fist of Krosa: "a Forest enters") reads the uncounted event, and so does "whenever you play a land" or "an Island" (Horn of Greed, Jokulmorder; about 17 cards): `how_often` has no row for a land PLAYED. LOW.
- Valakut, the Molten Pinnacle's "at least five other Mountains" is at the one condition value, though your lands of a type are counted: HIGH, most of all on Brawl (1.7 life aimed).
- The Mycotyrant's size counts himself and his set's Fungi and Saprolings, not the 2.3 Fungi a game his own line makes: LOW.
- A trigger held to one use because no stock of its kind was counted: a library's named kinds, artifact cards and mixed kinds in a graveyard, a card's own exile pile (rows L2a to L2c of `legacy.DRAW_HOLDS`). Creature cards in a graveyard are bound by their counted stock; a card whose OTHER lines fill the graveyard (a deck of its own mills) reads LOW there.
- Swift Warkite: one attack counted in two figures; Push // Pull, Saheeli, the Sun's Brilliance and Blastoneuron the same.
- Breaching Dragonstorm reads 1.005 cards and .383 mana where 1.436 and .547 are right by hand ("mana value 8 or less" is as good as sure).
- Brilliant Ultimatum's piles count no lands.
- The Watcher in the Water reads nothing until "draws a card on an opponent's turn" is counted.
- On Commander and Brawl a trigger set off by other cards reads the average deck's rate, also in a deck built for it: 100 cards left Commander's removal row, some of them played for their event (Dragon Tempest .17, Witch of the Moors .17, Archfiend of Ifnir .08, Frontier Siege .32; Mayhem Devil on Brawl .12). The deck's own share is the fit's, and no fit is read on these boards yet: MostWanted, TemurRoar and EternalMight moved by it.
- Sarkhan's Unsealing reads both its events (casts of power 4 to 6, of 7 and more) at the one condition value (2.54 to 4.26 removals on Commander): HIGH.
- Iroh, Tea Master's Spirits count a gift on every turn he is out where the uses are read at .7 (17.44 for 16.10), and the 1.6 permanents given away are priced by nobody; Etrata's hits are spread over the turn she arrives too (5.15 for 4.87).
- Squadron Carrier gives your creatures flying, itself too (.53 for .00); Uthros Research Craft counts itself as an artifact, so it is a 1/8 (.27 for 0).
- `waits.card_wait_links` keeps one arm of "a noncreature spell or a Dragon spell" (Runescale Stormbrood, Firespitter Whelp, Harnesser of Storms): read by the paused plan value alone.

### For our own parser

- Kitesail Larcenist, Protean Raider, Dreadhound, Syr Konrad, Security Rhox's Treasure clause; the 10 to 19 arm of a die that loses "the other into your hand".
- `assembly.Beside.in_more` tells no reader of 383 sentences our rules leave alone (`oracle_run.py` lists the rest); mended with the first set of rules.
- Lines the way in for static abilities, replacements and events reached and could not mend (2026-12-26): a line phase has a node
  fewer for than it prints (Thryx, the Sudden Storm and Cunning Nightbonder: the cost; Varchild, Betrayer of Kjeldor, Katabatic Winds,
  Serra Bestiary); some 21 static abilities phase leaves as a node with no change in it (Anthem of Rakdos, Archon of Coronation), which
  are parked lines in disguise and stay; whose damage on Bitter Feud, Curse of Bloodletting and Disciples of the Inferno; "Enchanted
  creature's activated abilities can't be activated" (Detainment Spell, Stupefying Touch), which has the Aura itself in two fields, whom
  the line is about and the mode's `source_filter`, as the second node of Stasis Cocoon's line has.
- 139 events on 137 cards stay words (cards legal in some format, a record's own triggers, after our parser, 2026-12-26; 127 of them on
  Commander's; 194 on 189 with the triggers a card grants or a token has): `oracle_trigger.event_of` reads one object's; a player's deeds, a source's damage and "you own but
  don't control" are the widest left. Phase writes the object of an event as `ParentTarget` in "return that card to its owner's hand"
  (Ares, God of War, Demonic Vigor, Squee's Embrace) and as `TriggeringSource` elsewhere: its engine reads both alike.
- An object chosen as a card enters and kept for "the chosen <kind>" (CR 607.2d; Dauntless Bodyguard, Tyrannical Pitlord, Scheming Fence):
  both lines stay parked. `ChoosePermanent` is phase's copy choice and not the form; `ChooseObjectsIntoTrackedSet` with `RememberCard` behind
  it, read back as `ChosenCard` (Zenos yae Galvus), is one to look at first.
- phase's own list of faces it reads wrongly (`metadata.confirmed_misparse` in its card data; `crates/phase-ast/data/confirmed-misparses.toml`) is a LEAD for the open lines, never a verdict: 232 limited cards on it count as read here.

### Tests, tools and pages

- Not now (2026-12-24, the review of the skills' facts test): `tests/mtg-utils/test_skills_are_true.py` holds a second copy of readers `test_guides_are_true.py` has (`told`, `commands`, `kind`, `missing_path`, `FENCE` and four tests), and the older file should take the newer ones; a step moved on cube-wizard's page would not be noticed, since it says step numbers without their titles.
- Five guards of the readers' line that no test holds, and no limited figure moves with all five out: `lk.spent` and a mill's side in `how_many.feeds_its_own`, `open_conditions` in `draws._waits_on_the_price`, `_sick` in `_buys_nothing_as_it_comes`, the supertype in `land_uses._second`. A card that needs each, or the guard goes.
- `data/stay.json` and `data/narrowing_presence.json` have no digest pinned by a test.
- `tests/fixtures/oracle_restore.tsv`: a sentence pinned as different can change again unseen, and a card that leaves the snapshot is not named.
- `_proof_kit/score.py` types the list of test suites by hand and splits them by file size: it could take the split of `tests/ci_parts.py`.
- `uncounterable_impact.py` does not read through `opened.as_read`.
- No button of the deck-forge page sends `novel_synergies`; a comment in `mana_audit.py` names a glossary file by its old name.
- `docs/dev/rules.md` 133 to 138 and 170, `docs/dev/review-brief-template.md` 4 and `docs/dev/work-order-template.md` 11 still give the first line of a brief and the number of agents as they were before the guards (`docs/dev/guards.md` says how it is now).
- The job scores (`_analysis/job_quality`) and the theme presets are in no report of a pin bump and in no verdict of the merge gate: a pin that reads a card worse there is seen by nobody (the bump to v0.148.0 moved 135 job scores and 124 presets).

### Left by `parser-0` (2026-12-24)

- "Target equipped creature", "equipped creatures you control" on a card that is attached to nothing (Item Shopkeep, Dáin
  Ironfoot, Resistance Reunited) are read rightly by our parser and not written. What lacks is in `links/boosts.py` and
  `links/boost_impact.py`: a pick narrowed by `HasAttachment` ("target equipped creature") has no number there.
  (`crosswalk.reads.names_attached_object` is right as it is, "one creature, never a population", and is not to be widened.)
  With that mended, "equipped" and `EquippedBy` join the line of "enchanted" in `assembly.WRITES_OVER`
  (`test_oracle_write_over.EQUIPPED`). Resistance Reunited differs in two parts, the property and the player: a line writes
  one, so it stays listed, and the ledger row `team_indestructible_misbound` stays.
- Nyx Herald's boost reads 0.98 points on limited where 1.57 is right: `links/having.py` asks for an enchantment creature of
  yours and does not see that the card is one itself, so a target is always there.
- Concord with the Kami's third mode ("... if you control an equipped creature") is typed by phase without its condition: our
  parser reads it, and no line of `WRITES_OVER` adds a condition of that form yet.

### Left by `rules-1` (2026-12-24)

- Fixes that each still act on one card and wait for a later slice of our parser: Tetsuo (its two modes), Drowner of Truth and Sandstalker
  Moloch (the condition is read, the instruction behind it is not), Territorial Strike ("it perpetually gets"), Variable Solutions (a value of X
  a mode), Alaundo ("you may cast it"), Peer Pressure ("all creatures of that type").
- Fixes that stay because one card alone prints the sentence, so that no pattern can stand for it: Gimli's "resolves for the third time", Jin
  Sakai's "no other creatures are attacking that player", Might Makes Right's "each creature with the greatest power". Each is a question to phase.
- "If a player is dealt damage this way" (Sonic Shrieker): phase drops the condition, so that the discard is counted as if it always came.
- Numbers of lines our parser reads since 2026-12-27, for the links: a counter of each kind (Exotic Pets) has none. Off limited, where nobody counted
  them, Agent Maria Hill's tap "to pay a teamwork cost" (our slot `tap_cause`) takes the step of an event nobody counted (Brawl 0.21, Commander 0.18
  cards), Pit Automaton's "when you next activate an exhaust ability" its kind's copies times that step (0.05, 0.04), and Dragonlord Kolaghan's spell
  "with the same name as a card in their graveyard" no figure and a word. The lane `ability_copy` finds "copy that ability" by its words and not "copy
  it" of an activated ability (Sala, Deck Boss, Pit Automaton, Locus of Enlightenment), which the shared read tells now.
- Damage "to that player" at the beginning of EACH player's upkeep or end step hits you too: a line phase parks reads `lifeloss_makers` for `each`
  (Antagonism), one that is typed for `opponents` alone (Copper Tablet, Razor Pendulum, and Impatience since our parser reads it): the lane's
  `damage_drains_opponent` does not ask whose step it is.
- The one condition value is high for "if one or more cards were put into exile this turn" (Ennis, Debate Moderator: 1.85 counters, by hand about 1)
  and for "if that player controls more lands than each other player" (Rivalry).

### Left by `rules-2a`, `rules-3a` and their reviews (2026-12-24)

- Brightflame and Cleansing Beam read LOW, one creature each where they hit every creature that shares a color; Heart Wolf and Kjeldoran Elite
  Guard read HIGH.
- What a card counts by its X is counted as ONE by several families: Bounding Felidar (.30 life for about .66), Tangled Colony (.56 tokens for
  about .9), Soul of Emancipation (one Angel for up to three; Terastodon, Hour of Need and The Curse of Fenric read one body by the same line).
- A way to cast that has to be EARNED takes the share of one that may be chosen (prowl, CR 702.76a): Notorious Throng's extra turn .52 for .05 to
  .15, Latchkey Faerie, Morsel Theft.
- Jovial Evil: phase counts YOUR white creatures where the card counts that player's. Our grammar reads it right; no line writes it over yet.
- Graceful Takedown stands in the wrong form (`EnchantedBy`) and "each deal damage equal to their power" is unread; Freelance Muscle's "greatest
  power and/or toughness" has no form in phase. "Its controller creates" could be read behind an event's object too: ten sentences more, all as
  phase types them. phase's newest source has `AdmittedPopulationProducer` for that count.
- Six changes to the code of `rules-3a` leave every test green; none has a real card that would read wrong by it.

### Left by `rules-2b` (2026-12-25)

- "That was put there [from <zone>] this turn" is read since `rules-2c`, but for "was discarded or put there from a library" (Ghost of Ramirez
  DePietro: phase has no filter for a card discarded this turn), a leave to play cards from there (Coram, the Undertaker) and "for each
  opponent, put a creature card from that player's graveyard ... onto the battlefield" (The Weaver King).
- phase drops half of a sentence and no rule of ours mends it yet: Wallop's "with flying" on one of two colors, Invasion of Regatha's second
  damage. Cut Short's "activated this turn" has no filter in phase.
- Timecrafting's mode "Put X time counters" stays parked; why is not found.

### Left by `mend-scoring` (2026-12-25)

- An Aura on a LAND whose land leaves (the Zendikons, the Genjus) has no rate: once a cast, with its word. An Equipment's "whenever equipped
  creature dies" waits for the count of its carriers (G73).
- "Whenever you sacrifice a token" (Mirkwood Bats, 5 cards) reads every permanent you give up, "another nontoken Dragon" its tokens too: HIGH.
  A step "with one or more targets", "during your turn other than your first" stands on the ladder's least step: LOW.
- An opponent's land becoming tapped (Roots of Life) reads their attacks: LOW. An attacking or blocking creature that dies reads .7 of all that
  die (Kardur, Death Tyrant): HIGH. The effect events count a win or a loss without its state ("if you can't", Lich; an empty library, Fblthp).
- A counted kind and an artifact creature (Canoptek Spyder: artifacts, creatures and Vehicles added) reads HIGH; Brimaz's artifact creature
  spells are not counted: LOW.
- For our own parser: what 24 cast triggers ask of their spell and phase drops (Rage Extractor's {H}, the five Mimics' two colours, "with the
  chosen name", "that isn't from your starting deck", "with hybrid mana", "for its warp cost", "using teamwork"); Lucky Clover's "Adventure
  instant or sorcery" (phase puts Adventure on the instant alone); Curator's Ward's draw and Traveling Plague's return, which no line reads;
  Goblin Barrage's kicked "target player or planeswalker", which phase reads as the creature chosen first: the search preset
  `planeswalker-removal` misses it now, and had it before only because every "that creature" was read as any target.

### Left by "token makers that both happen are added" (2026-12-24)

- **The draw number keeps the better of two events of one line** by a rule of its own (`draws._arm_keys`: "the event ... is
  one arm"): Projektor Inspector (.050% of limited's play), Corruption of Towashi (.020%), Case File Auditor (.008%), The
  Endstone (.005%). Which of them both come is to be read event by event (cast or cycled, or Market Gnome's own leaving, is one
  way only).
- **`deaths.ability_key` joins two lines by the event's name alone**: "whenever a Bat you control attacks" has the key of
  "whenever Zoraline enters or attacks" (Zoraline, Cosmos Caller; Vengeful Ancestor). No figure moves by it today.
- **Gorilla Tactics is cast OR discarded**, one copy goes one way, and the two are added (.78 to 1.18): its discard has the key
  `1`, Metrognome's same words `hand:1`.
- **Syr Vondam's exile event** stands on the row "put into a graveyard", a step of the ladder (.1), no count of its own.

### Left by `left-numbers-1` (2026-12-24)

- A spell half of mana value 6 has no row in `data/arrival.json`'s adventure class and reads a plain spell's .66, between .52 at 5 and
  .20 at 7: An Unexpected Party // At the Door's tokens are too high. A count of such casts would settle it.
- Keyword counters a creature is brought back with (Season of the Burrow, Perennation, Ghost Vacuum) add nothing to the arriving
  body, a floor. The Darkness Crystal and Sothera, the Supervoid put back cards they exiled themselves: no supply, so no figure.
- `fit.shape_groups` counts a split card at the costs of both halves.
- A kind whose cell in `data/kinds_beside.json` is thin reads the card alone (Nazgûl's Wraiths), a floor.
- "Tap five untapped Merfolk you control: ..." is no price in the numbers (`spends` is empty): Kumena, Tyrant of Orazca puts .79
  counters on itself, far too many. `at_once` knows sacrifices of several and waterbend alone.
- "{T}, Tap ten untapped Elves you control: ..." is no price either: Lathril, Blade of the Elves reads its life with no
  regard to the ten, HIGH.
- "Frogs you control have {T}: Add ..." on a Frog: the mana family reads the average share of Frogs alone, without
  Clement, the Worrywort itself, LOW.
- The Zombie Havengul Runebinder makes gets the +1/+1 counter for certain (its ruling); the number does not say so, LOW.
- Wickerfolk Thresher's land arm makes .533 mana whether delirium holds or not: HIGH, about .25 by hand.

### Left by `left-numbers-2` (2026-12-25)

- A price of the line that turns a card over does not ask the card's own row (`paid.bought` does so only for a card with a cell of its
  own): Voldaren Pariah .41 creatures where its own count gives .83, the log 1.14: LOW. Liliana, Heretical Healer makes .49 Zombies for
  .32 turnings (one a turning; the log holds .433): HIGH.
- Sunbird Standard's Effigy counts the colours among your permanents, not among the exiled cards, and no word on its line says so: LOW
  for two colours. Infernal Vessel's returns are counted a game with a cast (.711), not a cast (.698): HIGH by .12 points.
- Prices: Mistbreath Elder's returned creature is forced at each upkeep and its counter has no figure, so the price stands alone; the
  three lands Pearl Lake Ancient returns are no price in any number; a cost paid for something no number counts (an Equipment's equip,
  an X) stays at the ability's own rate, HIGH; a named price ("another Phyrexian") stays at its narrowing's weight then, LOW: Bloated
  Processor on Brawl, where its counter has no figure (.06, .74 on limited). Neither price nor purchase asks whether the named one is there.
- A threshold counted from its own lines' events: Obscura Ascendancy (its feeding line asks a spell of one mana value, which no file counts) and
  Beastmaster Ascension (its event is no row of the boosts) stand as they were; +1/+1 counters other cards bring too (Skyknight Squire,
  Vadmir, New Blood) are another shape; Airbender Ascension's fourth counter, a trigger counted once, reads .47 where .37 is right.
- Backs: Thing in the Ice is read by the instants and sorceries it counts though its own turning is counted (`by_card` of `own`): which
  of the two is nearer was not asked.
- A creature that NINJUTSU puts in attacking (CR 702.49a) has no arrival attack on any line, as a sneaked one has (row B5.6): nobody
  counted how often one comes that way. A CARD another line puts in attacking (Shadowfax, Lord of Horses; Persistent Marshstalker) has
  its attack in its body's points, for the block it misses, where a token has it in life points (row TK.7).
- `returns.json` holds the spells that give a creature its return one by one too (Fake Your Own Death .69, Feign Death .83); the arrivals
  and the mana numbers read their mean, .75.
- Prices tied to a purchase that is itself read too low: Chthonian Nightmare .25 for .87 logged, Threefold Thunderhulk .24 for .60,
  Soulcoil Viper .28 for .41. The purchase is what wants mending; the price follows it.
- A price that does not ask whether the named thing is there to give up, HIGH in a deck with few: Quina, Qu Gourmet (a Frog), Bloated
  Processor (another Phyrexian), Shadow-Rite Priest (another Cleric). LOW: Rat King, Verminister and Combine Chrysalis.
- A save of your other creatures paid for with the card itself is one use as often as it met an answer, LOW: Selfless Spirit .16 for .42
  logged, Boromir, Warden of the Tower .15 for .42, Zack Fair .08 for .52, Earth Kingdom Protectors .07 for .46; the save beside it is
  counted on the same uses.
- A +1/+1 counter the turning line puts on its own card stays on it as it turns over (The Emperor of Palamecia); no back reads it.

### Left by "where two token makers do not simply add" (2026-12-25)

- **Events with no row**: a land played (Cemetery Protector; Pia Nalaar, Consul of Revival, whose cast from exile has none either), a card played (Rendmaw, Creaking Nest), "this
  creature or another Spirit deals combat damage" (Millicent, Restless Revenant), whose own hits at least are counted.
- **Kinds no file counts** keep the condition value: "toughness greater than its power" (Fecund Greenshell), unpaired, modified, "nontoken" of
  artifacts and enchantments, some creature types together with "nontoken".
- **What the card's own permanents of the kind do where nobody counts how a thing fights**: a Vehicle's hits (Mu Yanling, Wind Rider),
  an Army's attacks (March from the Black Gate). A creature it makes for an OPPONENT is not in "whenever a Rat dies" (Hungry Lynx). LOW.
- **A card's own cycling or discard** is the alternative no better than the cast in the removal, life and draw numbers (`alt:hand:`, 53
  links: Decree of Pain), and the better of the two in the token count (`hand:`), which is right: one copy goes one way.
- **`how_often.is_counted`** (the draw and life numbers) takes the words "uncounted" and "kicked" for a count (21 links: Ash
  Zealot's casts from a graveyard, Baron Helmut Zemo's black spells): `row_holds` is the question; only the sheet's word would change.
- **The Lost and the Damned's land** ("enters from anywhere other than your hand") stands on the step "put into a graveyard".
- `how_often.hits_a_player` compares phase's "Goblin" with creature types in lower case, so damage outside combat by a creature type is never a hit.

### Left by the check of "where two token makers do not simply add" (2026-12-25)

- **"Nonblack" asked by a black card** (Grave Peril) keeps every deck's share, which holds the other decks' black
  creatures too few: a deck that casts a black card holds more of them than the average. HIGH.
- **Psychomancer's own death** (.44 life a copy) is in no row: "or another nontoken artifact" has no counted share, so
  `fed.dies_itself` does not ask. LOW.
- **Canoptek Spyder's "artifact creature or Vehicle"** is two rows, so the artifact share is not taken: .61 cards, by
  hand about .2.
- **Glaring Fleshraker on Brawl reads limited's colourless share** (.20); Brawl's own file has .06 (`having.group_share`).
- **A word taken for a row in five places** (`boost_impact` three, `ability_boost_impact` two), as `how_often.is_counted`
  does: `row_holds` is the question. No figure or status of the 169 cards with such a word moves (limited, Brawl).
- **The share of a colour's creatures in the decks that play that colour**, counted from the logs: a card of the colour
  it asks about reads the condition value (.7) until then.

### Left by "what a card makes itself belongs to the group and the amount its own lines name" (2026-12-25)

- **A pick of a kind the card makes** ("target Goblin you control": `boost_impact.pick_reach`) and a condition on MORE than one of a kind
  do not ask the card's own yet.
- **A deck built round a type** (G781, outside limited): "whenever a Goblin you control dies" reads the played cards' share of Goblins,
  LOW for the deck that runs the card; the deck's own list is what would say it.
- **An incubated token's other face** is no Phyrexian of the card's own yet (Gift of Compleation).
- **Creatures with a +1/+1 counter** ("each creature you control with a +1/+1 counter on it has trample": 22 limited lines on cards
  that put the counters themselves, Ainok Bond-Kin, Badgermole, High Sentinels of Arashin) read the one stated share; the card's own
  counters stand nowhere beside it. LOW.
- **A price paid with one token of its own that two abilities ask** (Greta, Sweettooth Scourge's one Food, Nemata, Primeval Warden), or
  whose maker no file rates (Professional Face-Breaker), stays at one use: 15 limited lines.
- **A price of its own tokens paid as a trigger resolves** ("you may sacrifice a Food. If you do", The Goose Mother, Bristlebud
  Farmer) reads the one condition value, not the card's own Foods. LOW.
- **The tap of a token that copies its maker** (The Notary Hobbits: each of the two makes mana too) is in no figure.

### Left by the review of "what a card makes itself" (2026-12-25)

- **The Great Goblin** adds Goblin, Orc and Army (.33), but an amassed Army is a Goblin or an Orc there (CR 701.47a); the
  counted Goblin-or-Orc share is .12.
- **Jenova, Ancient Calamity**: the share of "Mutant" (.19) is pooled over the sets that ask for it, another set's Mutants
  (.43 there, .013 in her own): a third of her deaths.
- **Path of Annihilation**: option 1 of the readout (the Spawns kept) holds no tap: .235, not 1.09.
- **One Food of one chapter** reads 1.05 on its own turn (`token_counts._things_alive` has no cap; `alive_on` has).
- **Life of the Party's** copies are the opponents' and the count reads them as yours (.38 to .63): for our parser's list.
- **Wilhelt, the Rotcleaver** (.43) rests on a Zombie to give up that the average deck has not.
- **Kardur, Doomscourge**: "an attacking creature dies" counts both sides' deaths on your turn alone.
### Left by "a pump keeps by its toughness and deals by its power" (2026-12-25)

- **A lasting size has two sides** (Captain America's Shield, +0/+8: 9.4 points, more than +2/+2 with trample and lifelink). An Equipment, an
  Aura and a static read power PLUS toughness by the band. No table that knows them apart says toughness is worth less than power: on own turn 6
  +0/+8 is 3.0 points by the bands, 5.5 by the curve, 2.3 by `step` (`body_presence.json`), +2/+2 2.3, 2.5 and 1.1
  (`impact/judged-boosts/two-sides.txt`). The boosts' move to `step` decides it. HIGH until then for toughness alone.
- **A forced block is read as a plain pump** (Compelled Duel, +3/+3 "and must be blocked this turn if able"): little gets through and the blocker
  mostly dies. The life part is HIGH by several times, the creatures removed LOW. Same for every pump beside `MustBeBlocked`.
- **Two keywords printed in one line** are read as one raise (Flying Crane Technique's flying and double strike for all): LOW.
- **Cantrip and sorcery pumps** (rows R3, R4) are not split; a sorcery's kills and damage read the instants' cells (B6.1), HIGH.

### Left by "what the review of the split pumps found" (2026-12-25)

- **Equips whose Equipment's worth ANOTHER family reads stand nowhere** (Sunfire Torch, Mystery Key), nor those of a trigger that places
  counters (Holy Frazzle-Cannon). HIGH. Order `prices-1`.

### Left by "a card reads its own sets, and each effect of a line its condition" (2026-12-25)

- **Shares still joined over the sets on limited**: a kind of land (`kinds_of_land.json`: Cave, Desert, Gate, Town, each of one
  or two sets), a colourless permanent (`draw_impact._colourless_share`), what lies in a graveyard (`graveyard_levels.json`), the
  colours of the spells cast, "the greatest" of your creatures, and `body_presence.usual`, whose measured board every body shares
  (Mendicant Core, Guidelight; Namor the Sub-Mariner; Super-Adaptoid; the back of Invasion of Kaladesh). `protection_impact._quick_row` asks no board (Syr
  Ginger, the Meal Ender). The list by reader: `impact/judged-mana/readers.tsv`.
- **Eleven kinds too thin in their own set** (under 2,000 entries: FIN's Ninja, PIO's Dragon, DMU's enchantment creature) read the joined count, and
  so does what is in play for AFR's cards: its turns were never counted (Temple of the Dragon Queen: HIGH, AFR's Dragons are few).
  All eleven read HIGH, often by far (Ninjas in FIN on .0002 of turns, read as .16 to .26).
- **Orcish Bowmasters' own ping** reads the one condition value beside the counted chance that they draw a second card; **Luke
  Cage, Power Man's** protection loses "attacks alone"; **Reflecting Pool** gives what your other lands give, and none alone (CR 106.7).
- **Emberwilde Captain** deals its damage to the opponent that attacked; the life number reads it as yours (`whose=yours`, -1.6 on limited).

### Left by `mend-judged-mana` (2026-12-25)

- **Figures that stand at the one condition value though the condition can hardly hold, all HIGH**: The Misty Mountains Cold's
  Dragon at chapter I (four Treasures asked, one made; 12 points); Hazoret, Godseeker's arrival attack (max speed on the turn
  it comes). Aurelia, the Law Above's two lines are now read at the counted attackers, an opponent's taken as yours: HIGH by little
  (in MKM opponents attack with three or more .82 times as often as the user, with five or more .73 times); LOW by a third because
  she attacks herself on .42 of those turns and one attacker fewer is asked then (`how_often._sides`). On Commander she would read
  one opponent's attacks (`share * board.opponents` has no test).
- **"Attacks alone" in the boosts** ("whenever a creature you control attacks alone, it gets ...") reads the card's own attack rate
  times "alone", not the event the draws, the life and the mana read: a quarter LOW. Team Avatar 1.00 for 1.37, Agents of S.H.I.E.L.D.
  .37 for .49, Black Widow .28 for .38, Grasping Shadows .28 for .39, Seifer Almasy and Squall .52 for .70 (.020% of play). Place:
  `gates.on`'s row reaches draws, life and mana alone; a boost has `event_row`. Off limited, Nick Fury's arrival and Spider-Man
  Noir's counter stand beside their own draws at the old rate.
- **Casts still read over every set on limited** (by how much the card's own sets' count is of the joined one, turns 4 to 8;
  above 1 the figure reads LOW): a flash creature's share of the turn it enters (`protection_impact._turn_it_entered`: Zurgo and
  Ojutai 1.42, Crew Captain 1.31, Drownyard Behemoth .82); increment's casts by mana value (`boost_impact._happens`; the file by
  set holds no bands; SOS casts 1.34 times the noncreature spells: Ambitious Augmenter, Berta, Wise Extrapolator, Cuboid Colony,
  Fractal Tender, Pensive Professor, Tester of the Tangential, Textbook Tabulator, Topiary Lecturer); evidence by your mean mana
  value (`rare_conditions._by_the_mean`: Evidence Examiner and Surveillance Monitor 1.15); an instant's share of your turn
  (`gates._your_turn`: Day's Undoing, Rapier Wit, Zealous Display, all within .04); Monstrous War-Leech's greatest mana value
  (`own_sizes._greatest`, 1.03); Ral, Monsoon Mage's flip (`walker_turns`, .94). `plan_value` reads your creature casts the same
  way, and `cost_impact.least_kind` picks the rarest kind of a spell of several by the joined counts.
- **The opposing cast mix split by card type is the joined decks'** (`draw_impact._types_share`; direction not counted):
  Collective Brutality, Despise, Extract the Truth, Gastal Raider, Intimidation Tactics, Nimble Larcenist, Poison the Waters, Sin
  Collector, The Cruelty of Gix, Traumatic Revelation, Visage of Dread.
- **A named creature's attack alone reads the one condition value** (the equipped creature or the card itself: Reaper's
  Talisman, S.H.I.E.L.D. Spy Kit, Luke Cage, Power Man): HIGH, one creature attacks alone on about half the turns you
  attack. An opponent attacking with two or more (Mangara, the Diplomat; Trouble in Pairs) reads it
  too: direction not counted.

### Left by "a group is all of it" (2026-12-25)

- **A pump of all but some** ("non-Human creatures", Return of the Wildspeaker) keeps the counted row of a pump of one
  (G751 and its test): LOW. Trample for all with no raise (Storm the Seedcore) reads the row of an evasion for one creature.
- **An untap of a group that is not all your creatures** is one event with its word: lands (Bumi, Unleashed), creatures of a type
  (Valley Floodcaller).
- **A count over two zones** (Cid, Timeless Artificer: Artificers you control and Artificer cards in your graveyard): no file
  counts a creature type in a graveyard. LOW, about a tenth in the average deck.
- **An "or" of card kinds in a graveyard with a subtype beside them** (Thor, God of Thunder: Equipment): the one card in
  limited that drops an arm there; Equipment is .03 of its set's nonland cards. LOW by that.
- **Kinds no file counts as they enter** read the ladder's step, a tenth a turn, whatever the kind. For most of them
  `kinds_in_decks.json` holds the share of a deck's nonland cards; that share times the casts of a turn (about one) would do better:

  | kind | share | a tenth is | cards |
  |---|---:|---|---|
  | Lesson | .175 | LOW, 1.7 times | Aang, the Last Airbender; Sokka, Bold Boomeranger |
  | Lesson, Saga, Shrine | .116 | a little HIGH: Sagas are added | Guru Pathik |
  | Vehicle | .075 | HIGH, 1.4 | Kolodin, Triumph Caster |
  | Equipment | .047 | HIGH, 2 (Kíli in his own set about right) | Kíli the Resourceful; Giott, King of the Dwarves; The Mighty Thor, Jane Foster |
  | Aura | .034 | HIGH, 3 | Tanglespan Lookout; Pearl-Ear, Imperial Advisor; Sram, Senior Edificer (its three kinds .156: LOW) |
  | Shrine | .004 | HIGH, 25 | Southern Air Temple; Northern Air Temple; The Spirit Oasis; Crescent Island Temple; Kyoshi Island Plaza |
  | Gate, Cave, Mountain, Adventure, Arcane | none held | not known | Gate Colossus; Guild Summit; Bat Colony; Valakut, the Molten Pinnacle; Chancellor of Tales; Dreamcatcher |

- **A permanent of both kinds of an "or"** ("another Villain and/or artifact", HYDRA Assault Robot; "an artifact or Artificer", Era of
  Innovation) counts in both arms: HIGH by about a twelfth (a fifth of the Villains played are artifacts); no file counts the two together.
- **Midnight Mayhem's lifelink** for the three Gremlins it makes has no figure and no word: about 2 life.
- **"With power or toughness 1 or less"** on a watched creature (Arnyn, Deathbloom Botanist) is one unread token, so the
  trigger counts once a copy; the power and toughness tables hold both arms.
- **"Doubles its power when it attacks a battle"** (War-Trained Slasher) stays unread with its word.
- **Copies of a spell aimed at one creature** (Zada, Hedron Grinder; Mirrorwing Dragon; Ivy, Gleeful Spellthief): the event
  is counted now, and still no number reads what the copies do.
- **Speedball's own log holds .78 spells a copy** where the average deck's count and the ladder give .32: right for the average
  deck, which is what own value means, and LOW for the player who aims at him on purpose (fit's part). The figure does not say so.
- **Several raises of one spell on fewer creatures than raises** (Seeds of Strength: two on one, the third on another): only the two
  whole ways are compared, all on one or each on its own (`trick_impact._wide`). LOW.
- **The better mode of a pump is chosen by the life point of own turn 5** (row B6.13), whatever turn it is cast on.

### Left by "what a look, a permission or a return holds of its kind" (2026-12-25)

- **For our own parser**: "legendary and/or enchantment cards" reads as cards that are both (Nashi, Searcher in the Dark: the cards
  to the hand unread, its count is the combat damage); "and the other into your graveyard" is on no node (Steam Augury, Intrude on
  the Mind, Epiphany at the Drownyard: what goes to your graveyard is not milled, LOW).
- **A return of one of two kinds reads the creature cards alone**, LOW: "artifact or creature" (Interceptor Mechan, Pyretic
  Rebirth), "creature or planeswalker" (Archenemy's Charm), "creature or enchantment" (Neva, Stalked by Nightmares), "creature or
  battle" (Wildwood Escort), "instant, sorcery, or creature" (Possessed Skaab). A put of "power equal to or less than this" (Body
  Launderer), "total mana value 4 or less" (Lively Dirge, Joshua, Phoenix's Dominant, The Rise of Sozin) or "mana value X" (Relentless
  Dead, Fabrication Foundry) reads any card of the kind, HIGH. Every line: `impact/judged-looks/kinds.tsv`.
- **Terms no file counts stand at the condition value .7**: "historic" (Samwise Gamgee), "that has an Adventure" (Edgewall Inn),
  "with different mana values" (Long Rest), a mana value under the card's own power in a look (Ayesha Tanaka, Armorer, whose power is
  printed). HIGH for the rare ones; a count of a deck's cards by those terms would end it. "With no abilities" is the ladder's `seldom`.
- **Looks whose count nobody holds** keep their old reading: Choco, Seeker of Paradise and Karn, Living Legacy (an event's amount),
  Sinuous Benthisaur (a sum of two counts). Mikey & Don, Party Planners' permission for lands or three kinds is as good as any.
- **"Repeat this process" is counted once** outside a search: Zimone and Dina (at eight lands), Grindstone, The Tale of Tamiyo, Ad
  Nauseam. Claim Jumper's second search is the ladder's `sometimes`: no file counts two lands behind.
- **The counter number for "that targets you or a permanent you control" is itself low** (Hindering Light and Keep Safe .11 spells
  stopped; .394 casts a copy in the logs): the draw beside it reads the ladder's `even` instead, .37. HIGH for Teferi's Response,
  which waits for a spell or ability aimed at a LAND: of what kind the target is stands on no link.
  Spell Snuff's draw is a line of its own and is not bound to its counter (HIGH).
- **When a line's own logged uses are read** in place of the general ones, the narrower kind's chance of lying in the graveyard
  (`draw_impact._narrowed_find`) is to be lifted with the condition: a logged use had its target (CR 603.3d).
- **Lands put onto the battlefield by a look for "permanent cards"** (Genesis Ultimatum 2.1 a cast, Genesis Wave) are on no figure,
  LOW: the mark of the arrivals says so, and the mana number reads no such put.
- **You Meet in a Tavern**, "You may reveal any number of creature cards from among them and put them into your hand": the sentence is
  `Unimplemented` in phase's tree, yet the meter counts its line as closed, by the look before it (.88 cards; 1.29 is right). For our
  own parser; until then the line is to be opened.
- **A creature that begins the game in play** (Quicksilver, Brash Blur) has the event and no points: a copy in the opening hand would
  be cast on an early turn anyway, so its gain is about its one mana; no reading holds that difference.

### Left by `left-numbers-3` (2026-12-25)

- "Activate only if" on LOW readings: two attackers are every deck's, not those of the decks that play Minas Tirith (.35 for .28 on
  turn 6 to 8); Lagomos, Hand of Hatred counts five deaths of the average deck's, not its own Elemental each turn; Master's
  Manufactory enters turned over, an artifact that came this turn, so its first Golem is certain (.05 Golems, the logs say .77).
- Conditions nobody counts, at the general .7 though the line's other condition is counted: a number of lands that is prime
  (Zimone, All-Questioning) and a Glimmer you control (Glimmer Seeker), each ONE token a game; eight artifacts (Golbez, Crystal
  Collector's life), cards in hand (Bandit's Talent), a counter a permanent had (Leader's Talent). "If it's your main phase" on All-Out Assault's own arrival is always so, LOW. "Dealt
  damage this way" (The Black Arrow) is nearly always so where the other half is a Dragon, LOW.
- For our parser: the moment phase leaves out of a paid play ("during any turn you put a lore counter on this Saga", Summon:
  Brynhildr; "during your next turn", Galvanic Relay; Hedonist's Trove). Read as the longer window until then.
- A line used once that waits for each ATTACK or cast (Wickerfolk Thresher's land at delirium; Tellah, Great Sage's sacrifice at
  eight mana) or in the graveyard (Flamewake Phoenix, Phoenix Chick, Persistent Marshstalker) still takes its condition's share on
  the turn of the cast, LOW: `gates.waits_each_turn` knows the steps of a turn alone.
- A card's own end at a counted condition is taken for certain: Tellah, Great Sage loses .74 of herself for a share of .011, Corpses
  of the Lost beside its own return. Fatal Push's revolt arm keeps the general .7 though a permanent of yours that left is counted
  (.2 to .3): HIGH.
- Beyond limited: Aerith, Last Ancient .16 -> .08 on Brawl, by hand about .67 (nobody counts the "instead" at seven life gained, and
  the first arm is left the rest): LOW. Fblthp, Impossibly Lost 1.66 takes his being sent away as certain, by hand .9 to 1.2: HIGH.
- Smog Smasher (digital): "Sacrifice them" is taken for the card's own leaving, so its line goes off once. Read it with `them`.
- Birthing Ritual gives up .63 creatures and puts .51 onto the battlefield for them: one use a game stands for how often its player
  does, which nothing counts, LOW.

## From slice `words-8` (2026-12-25)

- **A card cast from the graveyard for one turn reads a whole round** (blitz: Tenacious Underdog): it attacks once and is gone, half a
  round as every other creature put for one turn since `join-words-8`. HIGH.
- **PARSER: "perpetually ... gains haste"** (Kavaron Consumed): phase leaves the step unread, so the creature put reads no attack: 0
  points, LOW, the line open.
- **`deaths._counted_size` drops the multiple of a count** ("twice the number"): LOW.
- **A printed number of stun counters is not cut at the game's end** (`tap_impact._rider_on`: two or more on a creature tapped late);
  an X of them is since `join-words-8`. HIGH, by little.
- **Boommobile's X ignores the four mana it adds itself** as it enters, which its exhaust may spend: LOW.
- **"When you do" after a Plan's last counter has no link**: Death to Our Enemies' 7 damage, Claim the Kingdom's indestructible counter,
  Construct a Cosmic Cube's turn of the opponent's. The line stays open.
- **Damage nobody counts at a planeswalker**: "that much" of an event (Sawblade Skinripper, Yotia Declares War, All Will Be One), an X paid
  in evidence (Incinerator of the Guilty), Caves (Calamitous Cave-In), the spells of a turn (Volcanic Torrent); "that much" again on
  Aether Revolt (energy got) and New Way Forward (damage prevented), and the first spell's mana value (Vial Smasher the Fierce).
- **What an exile and return does to a permanent the count does not hold**: an opponent's (its counters and Auras lost, a token gone), a
  noncreature of yours (Don & Leo, Problem Solvers). Both keep their word, and so does the Saga side of Clive, Ifrit's Dominant, which
  exiles itself and comes back front face up.
- **Another creature's fight as yours arrives, and later fights by an ability**: two counts of the loss differ, or there is no count.

### Left by "max speed is counted, and a kill spell had its target" (2026-12-26)

- **The Surveyors stand above their logs** (.26 to .31 cards a copy, .22 logged for the five together): of the players who could use the
  graveyard ability only .67 did, and an ability that is there to be used is read as used. Glitch Ghost Surveyor's logged ability has
  no line in `data/own_counts.json`, so its own count is on no board.
- **"Your speed" as an AMOUNT** (Samut, the Driving Force; Point the Way: `counted_cuts.py`) still counts the turns with a loss after this
  card came, not the counted speed: LOW. Only "max speed" reads `data/max_speed.json`.
- **LOW beside max speed**: Vnwxt, Verbose Host's doubled draw is read once a copy; Mendicant Core, Guidelight copies the artifact spells
  of the average deck (.10 for .41 logged); Avishkar Raceway .11 for .45 logged, until its line reads its own count's scale. HIGH: a
  learned line behind it reads the one condition value (Lightwheel Enhancements' cast from the graveyard, .7).
- **What a cast was aimed at, where the casts are not one spell's**: the half of a card with an Adventure or an Omen (Rip the Seams, Lagoon Breach), a
  spell read by its modes, "another target creature" and a boost's target (Dig Site Inventory) keep the chance that one is there: LOW.
- **"Yours, if aimed at your own" of a removal of attackers** (Kill Shot .59 of .59 casts) takes one of your attackers as always there: HIGH,
  information alone.

### Left by the small faults of the last looks (2026-12-26)

- **A step's trigger whose condition nobody counts is held to one use** (decision 220), LOW where the condition mostly holds or comes back each
  turn: Shadowborn Demon ("fewer than six creature cards in your graveyard", .28 where nearly every upkeep asks it: .94), Targ Wrangler (it
  attacked), Spider-Man 2099 (a card played from elsewhere), Keldon Twilight (no creature attacked), Court of Ire (the monarch), Pyroclast
  Consul, Raka Sanctuary, Syrix, Carrier of the Flame. None is played in limited.
- **The turn a copy was cast on is lost for five cards of one set** (`casts_lost`): the uses of that turn are in no count either (Ugin, Eye of the
  Storms' first loyalty ability: LOW by up to one use a cast).
- **A planeswalker's mana reads no count of its own**: its loyalty abilities share one key, so the mana number reads the kind's uses and the word
  beside it says LOW where the kind's reading is far above the count (Ugin, Eye of the Storms 4.02 made, its line used .09 times for three:
  .26; Chandra, Flameshaper, Karn, Living Legacy, Xenagos, the Reveler). Eleven of limited's cards, none with .01% of its play: the
  link's `instruction` names the ability, and `gates.unit_of` could ask it.

### Left by "small kinds and single cards" (2026-12-25)

- **Costs of more than seven mana not read as they are paid**: an aftermath card stands in the arrival table at both halves' cost
  (Dusk // Dawn at nine mana, its first half costs four; LOW, as before); a prototype's cheaper cast is no way of its card yet
  (Skitterbeam Battalion, {3}{R}{R} for a 2/2: LOW); offering (Patron of the Orochi) is no cost feature (LOW). None is in limited's pool.
- **A creature of seven mana that nothing makes cheaper** was cast on .577 of the copies seen (60 cards; the eight that cycle, on .39, are
  cycled instead), and the arrival table's last row says .619, for it holds the cards whose cost is cut: HIGH by 7%. A row for seven would
  move every such body by that. Brawl's and Commander's tables end at seven too, with no counts of their own.
- **"That much" granted for as long as a card stands** (Kosei, Penitent Warlord to itself) reads one card, not the power that hits, and Doom
  Weaver's "cards equal to its power" none: LOW. The Treasures and the life lost of the same words (Kain, Traitorous Dragoon) read one and
  none. Cards drawn by a trigger handed out for one turn read it (`draws._amount_handed`).
- **A Role's own scry** (Unassuming Sage, Living Lectern, Splashy Spellcaster, Spellbook Vendor: the Sorcerer Role) is a token's text, which no link
  reads. LOW; row B4.3 says so.
- **A card that returns itself and boosts as it enters** (Grafted Butcher): the second time is counted for every number but the boosts', which
  read no line's own count. LOW. On Brawl and Commander no number counts it.
- **Thrasios, Triton Hero's land** asks the whole {4} of the land arm alone, and the card it draws otherwise none. One card.
- **A strike keyword on a sorcery** (Assault Strobe)
  keeps what an instant's does: HIGH.
- **Elspeth Resplendent's +1** has four options and one +1/+1 counter, and `trick_impact._power_given` counts the counter four times. No figure
  reads a loyalty ability's lifelink yet.
- **An "it" that phase types as the spell itself, with no mark of ours** (for our parser; the overlay's `overlay-arm-anaphoric-pump` marks a
  `Pump` alone): Traitor's Clutch, Break Out, Anzrag's Rampage, Wake to Slaughter, Aethermage's Touch, Necromantic Selection, Six-Sided Die's
  base toughness (a keyword or a static); its two -1/-1 counters, Enter the Eternities, Ecstatic Beauty (counters). Blood Lust's target stands in
  its condition's words alone.
## From slice `popular-gaps` (2026-12-25)

- **A morph cost that is no mana** (Gift of Doom: "Morph—Sacrifice another creature") has no face-down cast: `links/face_down.py` reads a price in mana.
- **How often an opponent makes you discard, on Brawl and Commander**: Wilt-Leaf Liege and three others read limited's one count (.006), LOW there.
- **A creature a Saga takes is one, where the chapter takes "up to two"** (The Super Hero Civil War): the log has 1.40 for the .75 read, 1.62 at
  each first chapter. LOW.
- **The saddle's price takes back the whole gain** of District Mascot's counters (1.48 for 1.48), a line used .95 times a game: LOW.
- **The price of permanents tapped is said in "creatures"** where a Gate or an artifact is tapped (Guild Summit): the taps' unit.
- **A second trigger of a turn is read HIGH** (`having.second_share`): Elrond, Lord of Rivendell .50 for the log's .21 to .46, Sizzling Soloist .29 for .13 to .24.
- **What a hone counter on each Equipment adds is on limited alone**: how many Equipment you have is counted nowhere else (Dwalin, Weaponmaster has a word there).
- **"When you cast or cycle this card"** (Warped Tusker, Drownyard Lurker) makes its token on the casts alone: .47 for .65. LOW.
- **Progenitor Mimic's token each upkeep** ("create a token that's a copy of this creature", added to a copy) is a body a turn and on no figure: LOW, the line open.
- **"The top X plus one cards", in two piles** (Epiphany at the Drownyard): phase writes X; the pile put into the graveyard has a word.
- **What a lock's "loses all abilities" is worth beside a new base size** is on no figure: Trickster's Elk reads 0 beside its creature.
- **Counters put on every creature of a token's kind** are the token's size only where the token is printed with toughness 0. With a
  body of its own (Insidious Roots, Havengul Runebinder) the counters stay the boost number's, on the tokens and the rest alike.
- **PARSER: "An opponent separates those cards into two piles. Put one pile into your hand and the other into your graveyard"** (Sphinx of
  Clear Skies): the line stays open; its reveal counts basic land types.

## Left by `mend-last-cards` (2026-12-26; counts in `~/mtg/tuner-work/cause-graph/impact/mend-last-cards/`)

- **The "when you do" of Outlaws of Thunder Junction is short in the log.** Unscrupulous Contractor's offer is listed as taken .68 of the
  times and draws its two cards on .81, Ruthless Lawbringer's .68 and .83: both keep the lower share, LOW. The other lines of that set
  with a "when you do" are not asked yet.
- **How large the creature is that is given up on purpose.** "Sacrifice another creature. Draw X cards, where X is its power": Disciple of
  Freyalise draws 4.0 a time and reads 2.1, The Gitrog, Ravenous Ride 2.7 for 2.1. The average creature's power is read, and the one chosen is larger.
- **What a carried share stands on**: Namazu Trader, Rhovanion Rampager, High-Society Hunter, Hei Bai, Comet Crawler and Seraph of New Capenna do
  what no list shows, so theirs is the pooled share of like lines. Mica, Reader of Ruins, Breeches, the Blastmaker and Braids stand at the least it can be.
- **"Whenever a creature enters, destroy it" takes yours too, and counts them as theirs**: Suleiman's Legacy (.20 for .11 on Brawl, where it
  counts as removal by your own Djinns), Aether Flash (1.14 for .66), Lethal Vapors (1.37 for .80). What is done to the permanent that
  entered should read the event as that side brings it. A tried mend lies there as `that-sides-event.patch`; Flame-Kin War Scout, whose
  one use goes to whichever creature comes first, stays HIGH with it.
- **A figure of none on a card that counts as removal**: 22 cards (Brawl; 11 of them on Commander too) stand in the removal row at one damage a use, LOW, until
  somebody counts what they count (tapped artifacts, legendary cards cast, arrows, pins).

## Left by `own-casts-2` (2026-12-26; counts in `~/mtg/tuner-work/cause-graph/impact/own-casts-2/`)

- **A copy milled or discarded and then cast from the graveyard** is in no figure: .03 to .22 casts a copy, most of all with cards that fill the graveyard. LOW.
- **Timeline Culler** may be warped from the graveyard again and again: about as many third casts as second ones, and only the second is read. LOW.
- **A lasting line of a warp card that has no count of its own** is still read from every first cast on, the warped ones too (Rayblade Trooper's
  tokens): HIGH. Its body alone asks which copies stay (`own_casts.for_its_stay`); a third to a half of its first casts are there for one turn.
- **Escape, jump-start, retrace, buyback** read flashback's share by cost, HIGH: Nethergoyf was cast again .11 for each first cast, Phlage .38, Kroxa .56,
  where flashback's share at three and four mana is .64 and .55. Three cards are no row; a fourth logged one would do.
- **Flashback for something other than mana** (Group Project taps three creatures) has a row of one card at no mana, and any other such card reads it.

## Left by `judged-top-does` (2026-12-26; counts in `~/mtg/tuner-work/cause-graph/impact/judged-top-does/`)

- **Arrivals by ninjutsu from the hand** have no counted share, and a creature CARD another line puts in attacking (Shadowfax, Lord of
  Horses, Persistent Marshstalker) is not read: LOW by its attack.
- **A single kill of a counted size used once** stays "a kill of any size" (G691, G727), and a sweep sized by what no file counts keeps the
  plain sweep's (Calamitous Cave-In): HIGH.
- **The bite of a creature as it enters** reads the bite spell's measured share (Hunter's Talent .87, Itzquinth .64 with the {2} it waits for); the size reader on the
  turn of the arrival gives about half. HIGH if it errs; a count of such triggers would settle it.
- **"Any number of target creatures you own", each paid for** (The Eagles Are Coming!, kicked) takes every one there is: HIGH.
- **A sweep as large as a count of yours** (Gates Ablaze, Terror Tide): their half reads one of any size, LOW by its word; a count of the
  board it was cast on would size it.
- **A land that fights for a turn** is half a round (row R6.3, stated); Den of the Bugbear attacked after .85 of its uses (counted 2026-12-26,
  `impact/mend-judged-top-does/den_goblins.json`), and its Goblin's own hit as it comes attacking is not read: LOW.
- **"Up to three", "one or two" targets** count in full in the generic events, HIGH by their word (eleven limited cards, each under .01%).
- **More targets where a cost was paid instead** (Fight with Fire's ten divided, Peerless Recycling's two, Dewdrop Cure's three) stay at the
  plain cast's number: LOW, each under .02% of limited's play.
- **PARSER: "Enchant nonland permanent"** (Minimus Containment and four more) has no Enchant filter in phase's record; "exile its
  controller's graveyard" (Burn Away) is given the creature as its target, not the player.

## Left by `own-shares` (2026-12-26; `~/mtg/tuner-work/cause-graph/impact/own-shares/`)

- **The stay of about ten Rooms in `own_counts.json` is far too short**: the count followed one door's name (Dazzling Theater 0.0 turns where
  another count of the same logs has 3.3, Charred Foyer, Walk-In Closet, Funeral Room, Smoky Lounge, Central Elevator, Greenhouse, Defiled
  Crypt, Dollmaker's Shop). `own_stay` reads it. LOW; to be counted again under both doors' names. Until then no Room has a `still`.
- **What a card of two faces has left to end or to tap** is not read: its casts and its stay are not told apart by face, so a line of it that
  nobody counted keeps its own reading. HIGH.
- **Two abilities are read as giving their permanent up at every use** and do so at the fourth use of a turn (Dragon Whelp) or by one of
  three modes (Three Bowls of Porridge): `reads.removes_its_card` says "always".
- **A wall outstays the creatures of its cost** (Rune-Sealed Wall tapped 1.9 times a copy over 1.4 turns by the kind's stay; Sparring Dummy,
  Dazzling Ramparts): the turns a creature could tap read short for a defender. LOW.
- **What a use costs you, left by the round of 2026-12-26.** How often a discard "unless" is made on the cards themselves: the logs the
  judges looked at show Splitskin Doll's on about .21 of its uses (.505 is read); a table needs its plan checked and a second hand (the two that
  pay, Rush of Inspiration and Waterbending Lesson, are counted: `ways_given.json`, `unless_paid`). Fountainport pays with tokens it makes itself
  and is charged a creature. What an opponent who MAY give a permanent up does (Braids's Frightful Return: given .38 of the time by its log, .7 is
  read; Rakdos, Patron of Chaos: .05) is stated. An "unless you pay" of your own on creatures you would lose is still read as declined (Killing Wave,
  Slow Motion); a discard's and a permanent's are not. The creature an emerge takes has mana value 2.75 on the exact casts of Wretched Gryff and Twisted
  Riddlekeeper; 2 is stated (`ways_given.json`, `emerge`), and it moves Brawl too. Vaultguard Trooper and Byway Barterer read .28 and .61
  cards under their counts' .45 and .76: the general condition value stands for "two or more tapped creatures" and for "expend 4".

## Left by `judged-top-often` (2026-12-26; every judged card in `~/mtg/tuner-work/cause-graph/impact/judged-top-often/faults.tsv`)

- **Events no file counts**, one card each: an attack's own equipping (Captain America, Living Legend), a token's ability used
  (Ertha Jo, Frontier Mentor), creatures leaving without dying as an event the card's own lines can feed (Dour Port-Mage: .24
  cards for about .9), one of five creature types attacking (Summon: Leviathan: 1.29 cards for .3 to .7, HIGH).
- **Extort and the like at the condition value** ("you may pay {W/B}" at each cast): .7, HIGH; the logs' triggers say .55, and no file holds a share.
- **PARSER: "Solved -" on a static line or a replacement** (Case of the Pilfered Proof): phase drops the word, so the line stands the Case's
  whole stay, 3.8 turns for about 1. And **"by waterbending {X} rather than paying its mana cost"** (Hama, the Bloodbender): the price is in no field.

## Left by `mend-judged-top-often` (2026-12-26; its counts in `~/mtg/tuner-work/cause-graph/impact/mend-judged-top-often/counts.md`)

- **A line that other cards set off comes down to its own count and never up** (G775): Captain Howler, Sea Scourge reads the average deck's .07
  discards a copy (.03 cards) where its holders make 1.15 (.51 cards). some 450 limited cards have a figure that says LOW by that rule now; whether the
  holders' own count should stand for a card built around the line is a ruling, not a mend.
- **A small hand of its holders is counted for three cards** (Blood Scrivener, Phial of Galadriel, Quantum Riddler). Phial's .81,
  read over its own copies' stay, is what its log shows, some of it other cards' draws. Every other line that asks for a hand of one or none says LOW.
- **A forage is counted for two of its three offers**: Bushy Bodyguard's puts counters, which no list of the log shows. As a price, a forage is
  still the ladder's.
- **A mana ability that taps another permanent is one use a game** (Gene Pollinator .20 mana that had a use for about .6, and four more): what is
  spare to tap by turn is counted nowhere. LOW on the sheet.
- **One reader more**: `boost_impact.holding` asks a boost's condition by the link's own `asks` fields, for eight callers, where every other family asks
  `gates`' gates of the line. The enduring story's own copy is gone (`gates.while_it_stands` reads it).

## Left by `known-top-a` (2026-12-26; every row in `~/mtg/tuner-work/cause-graph/impact/known-top-a/faults.tsv`)

- **Counts to derive again by someone else**: the hands given up and the cards exchanged (`own_counts.json`), the Foods eaten by set
  (`general_inputs.json`, `food_eaten`).
- **"With lesser power" is no part of phase's reading** of a put from the hand (Shadowfax, Lord of Horses): our parser's, then the number's.
- **A second Role on one creature** puts the first into the graveyard (CR 303.7a): each Role's scry is read as if it stayed. HIGH for Spellbook Vendor.
- **"Choose up to X" is read as one mode** where X is counted or paid for (Bumi, King of Three Trials; The Ruinous Wrecking Crew; Hawkeye, Master
  Marksman's one for each {1}): what a use takes together is said, not read. LOW.
- **Artificer cards in a graveyard** are counted nowhere (Cid, Timeless Artificer), nor is a creature turned face up by another card: each says so.
- **A kicker that returns a land** is paid on .44 of the casts by the log (Chocobo Kick, 69,651 casts of one a turn), .5 by the ladder's step it stands at.
- **A kicker of another colour is paid twice as often as we read it** (measured, not wired; `~/mtg/tuner-work/cause-graph/impact/mend-known-top/
  kicked_spells.json`): 22 instants and sorceries of Dominaria United were kicked on .26 to .80 of their casts (.53 at the mean), read at .16 to
  .35 (`ways._joint` times the share of turns a spell is cast). Eleven of the fifteen creatures whose own line counts the kick are paid above the
  reading too. The sheet says LOW for what only a kicked spell does. The table is ready to be a file of its own once someone else counts it again.
- **The attack of tokens given haste as they come** is read at every creature's first able turn (.45 of small ones, less the blocked;
  `boost_impact.MADE_HASTE_ROW`), and the life of those with lifelink at what prints haste (.56, .47): Midnight Mayhem's Gremlins attack at once
  .93 of the time before turn seven, .83 after (32,104 casts, `gremlins.py` beside the table above). LOW, said on the lifelink's cards alone.
- **A Clue its own line gives up** (Alquist Proft, Tamiyo's Journal, Ezrim) is cracked .60 to .64 of the times in the decks that hold such a card,
  .70 read: the sheet says HIGH; a Treasure's use cannot be counted at all (CR 605.3b).
- **The Young Hero Role of Return Triumphant** has no figure and no word.
- **The read-back's learned lines do not print their option** (`LearnedLine.option`: Windcrag Siege): one field more in `tools/box/readback.py`.

## Left by `ceilings` (2026-12-27; every row in `~/mtg/tuner-work/cause-graph/impact/ceilings/table.tsv`, the judged ones in `faults.tsv`)

- **144 lines stay caps, for nobody can count what they ask for** (they say LOW under half): how many cards or kinds a graveyard holds (delirium,
  threshold, descend: Kindly Stranger, Fear of Missing Out), energy (Scurry of Gremlins), evidence, a crime, an exploit, a second spell of a
  turn, day and night, a card discarded this turn by either player (The Raven Man).
- **One mode of several that asks for a kind** (Bill Ferny, Bree Swindler; Glissa, Herald of Predation) makes the whole line a cap: the log does not
  say which mode a use took (Silent Hallcreeper's three neither).
- **Between the holders' count and the product our own figure stands** (26 lines): what the average deck would do with more is seen nowhere.
  Warren Soultrader's price stands at .835 creatures beside mana for .997 of them, since each number has its own figure in between.
- **The number of a prepared spell reads no line's count** (Emeritus of Woe: .19 end steps logged, about .5 read, HIGH; Emeritus of Abundance).
- **Counted lines whose AMOUNT no number reads**: Chasm Skulker, The Mycotyrant, Ojer Kaslem, Deepest Growth.
- **The tokens of a line that other cards set off read under their count without a word**: Akroan Crusader's Soldiers (.99 a copy counted, .17 read),
  Baron Bertram Graywater, Brimstone Roundup. A sheet says it of cards, life and counters, and of tokens only where the line is a cap.

## Left by `unread-shapes-silent` (2026-12-27; a row a line in `~/mtg/tuner-work/cause-graph/impact/unread-shapes-silent/open.tsv`)

- **A Vehicle or Mount of yours crewed or saddled by an ability** has no learned kind (Guidelight Matrix, Kolodin, Triumph Caster, Alacrian Armory,
  Tangle Tumbler, Chandra, Spark Hunter): about .04 of limited's play.
- **Counters of a kind of their own on another card** (a Spacecraft's charge: Systems Override; the
  collection counters Evelyn, the Covetous plays by) are followed by no reader, and a counter that runs down to a change (Thing in the Ice) by none.
- **Mana of a later turn, or added once by a permanent** (Mana Sculpt, Mana Drain, Lotus Ring) has no table row.
- **Phase leaves a count out of the tree** (Starving Revenant, Heirloom Epic, Kaya, Spirits' Justice, Unleash the Inferno, Soul Separator, Structural
  Assault), the "during extra turns" of Medomai the Ageless and Hoarder's Overflow's shuffle: our parser's.
- **Which creatures can't block it** (those with no name: Pompous Gadabout; by power: Delney, Streetwise Lookout; by type: Blazing Torch): no share
  of blockers holds them.
- **Vehicles whose body has only a word** (Weatherlight Compleated) leave their printed keywords open with it.

## Left by `unread-shapes-unsized` (2026-12-27; every row in `~/mtg/tuner-work/cause-graph/impact/unread-shapes-unsized/open.tsv`)

- **To derive again by someone else**: `sizes` in `own_counts.json` (31 cards; `amounts.py`, `write_sizes.py`).
- **Counts that would close a shape, heaviest first**: a ward given to others (Gargantuan Slabhorn; the printed ward's figure is not its);
  your life 7 or 10 above its start (Elenda, Saint of Dusk); Zombies that came this turn and kicks paid on a permanent (Geralf, the
  Fleshwright; Vodalian Mindsinger); spells an opponent casts from exile or a graveyard (Aven Interrupter); a combat without damage
  (Crystal Fragments); the mana value of a creature given up by choice (Rakdos, the Muscle).
- **A token made by name** (CR 111.11: Ral and the Implicit Maze's Spellgorger Weird, Disa the Restless's Tarmogoyf) has the text of the card
  of that name; the token body reads a plain one. Its row in `open_lines.json` stays.
- **A creature of yours saved to your hand** (Spectral Shepherd, .55 uses a copy) is worth something no number says; its row stays.
- **A payoff behind a card's own sacrifice** ("when you do": the Plans Claim the Kingdom, Construct a Cosmic Cube, Death to Our Enemies) is
  read by no number.
- **Total power** (formidable; Stampeding Elk Herd): the spread of your creatures by turn gives a third to a quarter of what an attack's log shows
  (Finneas, Ace Archer: a card on .37 to .50 of his attacks, .34 to .46 a copy; he reads .61 by the one condition value). It wants a count on the turns of an attack.
- **Nasty End** reads 1.73 cards a copy; its log shows 2.14 to 2.38 a cast, 1.44 to 1.60 a copy (a legendary creature given up is rarer than the one condition value).
- **"If it's attacking a battle, ... instead"** (Rampaging Geoderm) is no node of phase's parse: the parser's.
- **Life that changes as combat damage is dealt** is filed by the 17Lands logs as combat damage, so a size of life of such a trigger cannot be counted
  from them (Niv-Mizzet, Guildpact is read by the cards of the same X).
- **The most played rows still read wrong** (left-rest-1; .39% of limited's play in 48 rows, each under .02%): a static or an "if you control" on
  tokens the card's OTHER half made (At the Door's Dwarfs, Ritual Chamber's Demon); two effects of one trigger on two counts (Sharp-Eyed
  Rookie's counter and Clue: no shared gate for "bigger than this creature"); a number read as one ("that many": Madame Null; nest counters: Twitching Doll); creatures with no abilities in a graveyard (Rise from the Wreck); a land put tapped
  with a stun counter (Magmatic Hellkite); only the turn's attackers among the tapped ones (Thousand Winds, Caetus);
  a life paid for a card on a condition the card waits for and the life does not (Call of the Ring, by G48).
- **Eight kicked spells** whose log cannot tell a kicked cast from a plain one keep the lands' and colours' reading (`data/kicked_spells.json`, `meta`).
- **Gríma Wormtongue's share** (.29, by hand .273) was counted on a list that holds the turn player's casts on both turns.

## Left by `unread-top-parser-3` (2026-12-28; a row a card in `~/mtg/tuner-work/cause-graph/impact/unread-top-parser-3/left.tsv`)

- **Half of Case of the Locked Hothouse's solved line stays unread**: "play lands and cast creature and enchantment spells from the top
  of your library" is one permission for two deeds, which phase drops whole.
- **An X that must reach a number** ("if X is 6 or more": Zero Point Ballad; the Finales) is read at the one condition value: HIGH. The mana of X is
  known by turn, and `gates.beside_share` could answer it.
- **An edict for a permanent that shares a type with what was given up** (Fatal Grudge) takes the least of any permanent, .12 creatures; by hand
  about .35: `deaths` holds `SharesQuality` and no number asks it.
- **A land put onto the battlefield from a reveal** (Nadu, Winged Wisdom) and **every card destroyed this way** (Sorin, Lord of Innistrad) are arrivals
  without a figure; a card chosen from what the same line destroyed is looked for in the graveyards as they lay before it (Necromantic Selection: LOW).
- **What a token is afterwards** ("It's a black Zombie in addition ...", Necromantic Selection): phase gives the words to the card itself.

## Left by `own-scale-1` (2026-12-28; a row a line in `~/mtg/tuner-work/cause-graph/impact/own-scale-1/left.tsv`)

- **What a card's own lines bring about others.** Its own sweep's or edict's victims, its own tokens' deaths (Spiteful Banditry, Zodiark, Aatchik's Insects) and
  its own Demon or Devils where "you control a Demon" is asked (Ob Nixilis, the Adversary; a Room's other door is read, Unholy Annex) feed no line yet: `fed` holds counters, draws, discards and
  sacrifices of its own.
- **Two numbers of one trigger other cards set off**, each family at its own rate (Sharp-Eyed Rookie's counter 1.17, its Clue .61; Clement's return .86 beside 2.10 events).
- **The size of a hit, a loss or a graveyard for cards and life** ("you gain that much life", "exile up to that many cards") is read since `open-top-4b` (Bloodthirsty Conqueror, Froghemoth), as the tokens' was.
- **A price paid as the line resolves** (evidence 4: Lamplight Phoenix), **a creature that goes with the boost** (Scrappy Bruiser, Attack-in-the-Box, Faunsbane Troll's Role), **a state from its own
  line** (the Case solved, Sephiroth's fourth resolution), **a legendary or a replaced token** (Zimone, Abyssal Harvester).
- **The X of a prepared spell** (Infirmary Healer: 1.09 life read, about 1.45 logged). The spell's life is an X, which reads no counted size, and no program counts
  a copy's X.
- **The holders' own Caves** (Bat Colony): its Bats are read at the average deck's Caves; how many its own decks hold is not counted beside them.
- **A Treasure for each of your permanents** (Avengers: Under Siege): the mana made is read at 2.3 a use, the mana that had a use at 1.0 to 1.2 of them.
- **Other events than your attack at their holders' own count** (creatures entering, artifacts given up, a crime), scaled as the attacks are: ruling G807 speaks of attacks alone.

## Left by `open-top-parser` (2026-12-28; a row a card in `~/mtg/tuner-work/cause-graph/impact/open-top-parser/left.tsv`)

- **Three rules read right and not written** (Elvish Vatkeeper, Outpace Oblivion, Raffine's Guidance): each changes one card and writes over a form
  phase typed, which the closed list of `test_oracle_write_over.py` does not allow. The code lies in `waits-for-the-law.diff` beside the rows.
  Outpace Oblivion breaks a second law even with (`player_filter`, `All`) on that list: no two other cards that we read show its form there
  (Wheel of Misfortune alone holds it); tried in `outpace-oblivion-waits.diff`.
- **"A creature card and/or a land card from among them"** (In the Presence of Ages, Relentless Pursuit, Gift of the Gargantuan, Benefaction of
  Rhonas, Kiora, Master of the Depths, Ojer Kaslem, Deepest Growth): phase keeps one card of a `Dig` where the words let you take one of each. Its form is
  `ChooseFromZone` with `DistinctCardTypes`, a chain in the place of the one instruction: no door of ours replaces a whole instruction.
- **A whole instruction phase dropped** ("and suspect it", Case of the Stashed Skeleton; Invasion of Regatha's 1 damage): no door adds one.
- **How often damage to "any target" goes to a player** is measured nowhere: what hangs on "if a player is dealt damage this way" (Sonic
  Shrieker's discard, Play with Fire's scry) is what the same damage's kills leave over (`impact.left_for_a_player`), an "at most": HIGH.
- **What an ability costs less counts its generic part alone** (Kami of Jealous Thirst, Flying Drone: `CostReduction.shards_per`, LOW by one mana).
- **A ward paid in one of two ways has no number** (Titania, Rugged Rumbler).
- **`exhaust_matters` still reads Elvish Refueler's line by its words** (`_arm_exhaust_matters`): the line is typed since this slice
  (`StaticMode::ActivateAsThoughUnactivated`), so the arm can ask the node.
- **`cheat_into_play` reads a put another player makes as yours** where the player is not a chosen opponent: Divine Gambit ("That player may
  put ..."), Hunted Wumpus ("each other player may ...").

## Left by `open-top-2c` (2026-12-31; a row a line in `~/mtg/tuner-work/cause-graph/impact/open-top-2c/left.tsv`)

- **What a line does to a library or a graveyard beside its number is not learned** (Villainous Wealth's 2.4 cards exiled, Moment of
  Truth's .8 cards into your graveyard), nor the land Magmatic Hellkite leaves tapped and stunned, nor a creature of yours turned face
  up (Hustle // Bustle): words alone.
- **"No maximum hand size" of Spirit Water Revival is learned on every cast**, not on the .59 that pay for it: HIGH.
- **Consign // Oblivion's second half** (aftermath) is read by nobody, and no second cast is counted for it.
- **"Unless they pay life" beside a return or an exile** reads the payment at the condition value, and the other arm too (Athreos, God of
  Passage): the payment is the rest of it, as damage is since this slice.
## Left by `open-top-2b` (2026-12-31; ADR-0070's amendment "what a card's own lines bring each other, and mana nobody waited for")

- **How often a creature attacks is one number for all** (`Board.attack_rate`): The Lunar Whale's play on each turn it attacks is LOW for a
  flyer. A count by size and evasion would serve every "whenever this creature attacks".
- **Mana a creature adds as it enters, spent on that turn by its trigger**, one count for the five cards of the shape as a row of
  `own_counts.json`: a ritual's share reads the second net mana and no further, and Iridescent Tiger spends 3.74 of its five.
- **"You may pay life. If you do, draw a card"** is taken as always paid on Raiders' Spoils, at the one condition value on Call of the Ring;
  Gix, Yawgmoth Praetor holds no life for it at all. One reading for the three.
- **A delayed trigger asks its event for an attack and for its own creature's hit alone**: Mistway Spy (a creature of yours hits), Warhost's
  Frenzy and Waltz of Rage (a creature of yours dies) still draw once a use.
- **How many of the cards a card sets aside are played** is the ladder's half, not a count (Tinybones, Bauble Burglar).

## Left by `open-top-3b` (2026-12-31; ADR-0070's amendment "what a card eats of its own, and effects read on no more than they reach"; a row a card in `~/mtg/tuner-work/cause-graph/impact/open-top-3b/left.tsv`)

- **Options bought one by one in one use** (Hawkeye, Master Marksman: "pay {1} up to three times ... choose up to that many"): each
  reads as one of three. It asks how many {1} a turn leaves and a best-first sum over the options (`taken_together`).
- **Two prices for one use** (Hand of Vecna: equip for life by the cards in your hand, or for {2}): the life is asked only on the
  turns {2} is not left, and no number splits a use so.
- **The average discover's value** ("discover again for the same value", Curator of Sun's Creation) is in no file, so its free cast
  saves no mana and says nothing.
- **How often a flier attacks and hits** (Mu Yanling, Wind Rider's own Vehicle): `evasion.json` holds blocks alone. With it, a
  trigger on a keyword that a static of the card gives its own tokens can be fed by them (`fed.makes_its_kind`).

## Left by `open-top-2a` (2026-12-31; a row a card in `~/mtg/tuner-work/cause-graph/impact/open-top-2a/left.tsv`)

- **A back face's group does not find the tokens its front made** (Docent of Perfection, Sidequest: Raise a Chocobo, Bloodline
  Keeper): only an Adventure's do (`boost_impact.its_own_kind_out`). It wants the copies that turn over with tokens out (`faces`).
- **What a sorcery's raise of one creature kills** is still the instants' cell (HIGH, row B6.1), and trample beside counters (Pack a
  Punch, Storm the Seedcore) reads the least power counted with it (HIGH). What such a raise DEALS agrees with its attack.
- **A chapter that waits for another event than a lone attack** (Summon: Fenrir's creature spell, Roads Go Ever, Ever On's attack)
  has the event on the chapter's line of the log too: `boost_impact._apart_from_its_chapter` could take each apart.
- **Toughness alone where creatures deal damage by their toughness** (Baldin, Century Herdmaster; Assault Formation) is read as if it
  only kept them alive (LOW): no such card is in limited's pool.
- **A turn's lifelink on a creature you take** (Zidane, Tantalus Thief) and on a kind no file counts attacking (Wispdrinker Vampire,
  Apocalypse Runner) stays in points at its rent.

## Left by `open-top-3a` (2026-12-31; a row a line in `~/mtg/tuner-work/cause-graph/impact/open-top-3a/left.tsv`)

- **A removal paid with a creature of one type does not wait for one** (Airdrop Condor, General Kudro of Drannith): the draw, life and
  mana numbers ask `gates._one_to_pay`, the removal's own uses do not. No such card is in limited's pool.
- **A printed damage divided among targets keeps an even share to each** (Arc Lightning, Magic Missile, Gandalf, Spark Starter: LOW):
  dealt to the smallest first, as a counted one now is (`Board.divided_over`), three damage kills 1.19 a cast where .91 stands.
- **How often the creature that wears an Equipment dies** is counted by nobody: Avacyn's Collar and Slayer's Plate take it as sure,
  once (HIGH, about half again too much).
- **Down in the Valley's landfall line** is the card's own from chapter II on (a `GrantTrigger` on itself): its Elves, about 1.3, are
  in no count. `bodies.links_of` has to go into it, and a maker has to wait for a land of the turn (`Board.land_drop_on`).
## Left by `open-top-3c` (2026-12-31; a row a card in `~/mtg/tuner-work/cause-graph/impact/open-top-3c/left.tsv`)

- **A trigger a card gives itself for good** (Down in the Valley's landfall from chapter II on) makes no token link: `bodies.links_of`
  reads the printed units alone. By hand 1.2 to 1.35 Elves. It wants a link for each turn the trigger stands and, in
  `token_counts` and `gates`, "a land of yours entered this turn". Until then `effect_events` says it gives ANOTHER card a trigger.
- **Hexproof and indestructible on a body a card makes** (Atlantis Attacks, The Sentry's Void) are said, not valued: the protection
  number's longer stay (`protection_impact`) would have to take a made body.
- **A count read as a ceiling where the card feeds the line itself** (Camellia, the Seedmiser: .86 logged forages, .51 counters for about
  .8 by hand) is `own_counts`' to say.
- **A base size smaller than the creature it is given to** takes away what the creature had more: a loss nobody reads
  (`boost_impact._up_to`); your own choice alone keeps such a creature out of it.
- **The count of nonbasic lands under a removal is low** (`noncreature_impact`'s supply on limited): two logs say .62 (Magmatic Hellkite)
  and .26 (Volatile Fault) a copy where the removal's KIND reads .358 and .160 (limited's board, which reads the logs, says .623
  and .261); off it the searches that follow such a removal are as low.
## Left by `open-top-3d` (2026-12-31; a row a card in `~/mtg/tuner-work/cause-graph/impact/open-top-3d/left.tsv`)

- **A sweep that does not come with its card's cast** (Karn's Sylex, Thousand Winds, Winter, Cursed Rider, Mjölnir, Hammer of Thor, Elspeth,
  Sun's Champion) still takes the average board of yours: HIGH, and says so. A count at the line's own uses would mend the five.
- **A Saga whose first chapter destroys creatures** (The Rise of Sozin) lives to its third oftener than its kind: turned over .28 a copy
  for .45 logged.

## Left by `mend-next-91` (2026-12-31)

- **Two permanents' sweeps still read high on their own side** and say HIGH: Orcus, Prince of Undeath .51 of yours for a counted .28,
  Restricted Office .14 for .09. The share is counted on sweeps that are spells; a count of permanents' sweeps would mend both.
- **A size that counts artifacts and creatures** reads the artifacts that are no creature as the two counted kinds' difference
  (Thousand Moons Smithy 13.4 points on line 1, about 12 by hand).
- **The words of a figure at 0** are now printed for every family; nothing checks that each still says something a reader needs.

## Left by `mend-found-six` (2027-01-01)

- **What a {T} ability costs its creature's body** is a word, HIGH, on 306 creatures of limited and no number: the attack it does not make and the
  block it misses want a count of creatures with {T} against others of their size.
- **"A creature card and/or a land card from your hand"** (Michelangelo, Improviser; Yuna's Decision) is parsed as "or": a rule for it
  writes one of each, as a look's `MatchEachFilter` has it. Avatar Destiny's second put is not parsed at all.
- **"Each creature card milled this way" onto the battlefield** reads every creature card in the graveyard (Random Encounter: 2.1 a cast
  for 1.7).
## Left by `mend-learned-rows` (2027-01-01; a row a card in `~/mtg/tuner-work/cause-graph/impact/mend-learned-rows/left.tsv`)

- **Counters moved as a creature dies count the deaths without one too** (Enduring Bondwarden, Hei Bai, Essence Channeler): HIGH, no file
  says how often the dying creature had a counter.
- **Proliferate asks for no counter to add to** (7 cards, .05% of play), and "equip costs less" for no Equipment (18 lines, .14%).
- **"Tap it" of a card's own arrival is read as another permanent's tap** (Dragon Turtle: 1.59 taps and 1.59 steps for .80 and .80):
  `taps.py` takes phase's `TriggeringSource` for any permanent.
- **The read-back says "held in the number for this card's own body" of every learned line left out**: a lock's taps are in the lock.

## Left by `mend-next-93` (2027-01-01; a row a card in `~/mtg/tuner-work/cause-graph/impact/mend-next-93/left.tsv`)

- **A choice inside a mode of a triggered ability** (Gandalf the Grey: "tap or untap" is the first of his four modes) says the inner choice
  alone: no link of such a mode carries its place, so `LearnedLine.within` is empty.
- **A card for each kind of counter on the creature a card itself puts counters on** (Blitzball Stadium) has no figure: about .5 by hand.
- **A body whose size counts the colours of what it was crafted with** (Sunbird Effigy) has no figure, so nothing says that its {T} is not
  taken off.
- **The word of a removal handed for one turn** (Dreadmaw's Ire on Brawl and Commander, where nobody counted it: LOW, since a spell is cast
  once the blocks are known) is given to "theirs", and both its figures stand under a narrower part ("theirs: artifact"), so neither says it
  (`value_readout._said`).
- **How often an untap's target was tapped, where the log counts the line's uses** is the share of any creature of yours, .42: LOW for a card
  you put down to untap an attacker (Little Bear).
- **A card found among as many as a count says** (Anzrag's Rampage) is found on every cast: HIGH, about twice.

## Left by `open-top-4c` (2027-01-01; a row a card in `~/mtg/tuner-work/cause-graph/impact/open-top-4c/left.tsv`)

- **A pump that forces a block** (Compelled Duel: +3/+3 and "must be blocked this turn if able") is read as a plain trick: .70 life and .10
  removed for about .15 and .4 by hand. It wants the fight of a body of its grown size (`trick_impact`), and is the one card of its
  shape on limited.
- **What an arrival's target was where it may be a creature or a spell** (Aang, Swift Savior) is counted nowhere: with the count of a
  trigger's modes, the spell arm would be held by its own share and not read at every arrival.
- **+1/-1 for mana on a creature that can be blocked** (Ingenious Skaab, Flowstone Kavu, Ravenous Bloodseeker, Hermitic Nautilus) stays 0 with
  its word: the share of unblocked attacks with the mana left wants a count (ruling G814 (2)).
- **A cast for impending with the lands for the full cost** is counted nowhere and read as the full one: the Overlords' bodies are HIGH by it.
- **What a solved Case's line draws** (Case of the Locked Hothouse) still takes the old .70 of its stay, where its other figures count the
  turns after the one it came on (`draw_impact`): two readings of one condition.
- **Zimone, Paradox Sculptor** doubles the counters there are, but phase types it so that no counter is read: named here, not mended.
- **Depthshaker Titan** goes the wrong way outside limited (.84 to .60) by the share of an artifact sent on.

## Left by `open-top-4a` (2027-01-01; a row a card in `~/mtg/tuner-work/cause-graph/impact/open-top-4a/left.tsv`)

- **A token that can't attack or block alone** (Toby, Beastie Befriender, `CombatAlone`) has the presence of one that can: about 10.6 points
  for 13.8, and its line says HIGH. Wanted: a flag on `CreatureBody`, and its rent times the turns another creature of yours fights beside it.
- **Springheart Nantuko's copy of its bearer** stands at the 1/1's figure and says LOW: how often it is bestowed and paid wants a count.
- **A card that re-enters takes its "when this enters" again** in the draw number: Fortune's second scry 2, about .27 cards.
- **Creatures that strike back together** (Polukranos) are read one at a time, and the counters the card has by then not at all.
- **A creature that exiles itself as it attacks and comes back a turn later** (Meandering Towershell, .79 a copy) keeps the presence of one
  that stays: HIGH, and still says that its number does not count the exile.

## Left by `open-top-4b` (2027-01-01; ADR-0070's amendment "counted bounds, a kind counted as its kind, and what an opponent loses"; a row a card in `~/mtg/tuner-work/cause-graph/impact/open-top-4b/left.tsv`)

- **A free cast from your hand saves mana nobody counts** (Electrodominance, Buster Sword, Glamdring, Kellan, the Kid): no draw link, so no
  cost link; their count of effects holds the cast. The mean at or under the bound is read for the others now (`how_many.bound_of`).
- **What a card takes from a graveyard is not yet asked by mana** (Quintorius Kand: "{R} for each card exiled this way" is one {R}).
- **"Any number of target cards" is all that lies there** (The Bath Song, Quintorius Kand): HIGH where its player keeps some.
- **Which colours stand beside a card's own is not counted**: two kickers of two colours take the basic land types of the card's set, each
  colour equally likely (`how_many.named_types`: LOW, a deck picks its colours for the card); four sets have that count, any other card
  the stated .3 (`ways._COLOUR_MORE`), which no figure asks today. A count of the decks' own colours would settle both.
- **Life an opponent pays on your turn, or loses to what you drain, is no hit** (`how_often.LIFE_TAKEN`): LOW for Bloodthirsty Conqueror.
- **A body's own hits come as an average creature's** (`Board.combat_rate`, read by `fed._own_combat`): LOW for one that flies. How often
  such an attack is blocked stands counted by size and flying (`body_presence.blocked_share`; `trick_impact` alone reads it); how often such a body attacks
  does not, so a 5/5 flier's .8 hits a copy read .30.
- **"For each card exiled this way, that player loses 1 life and you gain 1 life"** (Suffer the Past): phase hands the "for each" to the loss
  alone, so the gain is 1 a use where the loss is 2.5.

- **The second and third time an ability resolves in a turn** (Omnath, Locus of Creation: 1.6 mana, 1.2 life a copy) stand at a half of the
  first's: next to nothing outside a deck of fetch lands. No row counts a second land of one turn.

## Left by `mend-next-94` (2027-01-02; a row a card in `~/mtg/tuner-work/cause-graph/impact/mend-next-94/left.tsv`)

- **Both arms of "if you control a Demon" on Brawl and Commander** (Unholy Annex) stand at the one condition value, .7 and .7, where a use has
  one of them: theirs HIGH, your own loss HIGH, and the line says so. Wanted: the other door's own tokens counted on those boards.
- **A copy of what set the line off feeds nothing** (Kambal, Profiteering Mayor: .21 life for about .5): `fed.token_made` finds no type on it.
- **A removal as large as the life you gained this turn** (Gumdrop Poisoner, .34 for about .5) wants its own log's share of such turns.

## Left by `unread-5u` (2027-01-01; a row a card in `~/mtg/tuner-work/cause-graph/impact/unread-5u/left.tsv`)

- **A pump past a high threshold keeps its word where the card's own uses are counted** (Stampeding Elk Herd): `ability_boost_impact`
  could read it lifted at its own count, about .18 points.
- **A spell you gain control of is worth a spell to you** (Invert Polarity, Commandeer): only what it takes from its caster is counted,
  and the line stays open ("the spell taken, now yours"). `effect_events` could say it as it says a copied spell.
- **Every other spell exiled** (Summary Dismissal) is in no figure: one cast answers several spells only where several wait.
- **A Fog's own part for its player** is in the save's life, and `protection_impact` still words it unread (Fog, Darkness, Moonmist).
- **The leave to play marked cards "once each turn"** is read on all of them (Evelyn, the Covetous: HIGH by about .18).
- **What a Fog keeps of theirs** is unread (HIGH).
- **What a permanent loses when its ability is countered** (Tishana's Tidebinder) is in no figure: the line stays open ("abilities
  removed"). `effect_events` has a kind for a creature blanked while the card stays, at the part of abilities whose source is one.
- **The library left asks the deck, the starting hand and the turn alone**: cards drawn and milled besides are left out (HIGH).

## Left by `xmage-kit-1` (2027-01-01; ADR-0076)

- **`xmage-kit`: XMage's classes that are not mapped yet**, grown at the Commander step. 162 are mapped; `xmage-kit compare ..` names
  the twenty most often missing.
- **Small things `xmage-kit` still lets go**: `declares_chosen_group` is compared nowhere (how phase joins a target to the next
  sentence); a draft writes `kind=Spell` on every instruction, as phase does, though the list says it; a call nobody knows on a
  mapped ability makes the whole ability a hole in a draft, where the rest of it is known.
- **What stands on a card's record and on no ability** (additional costs, a cheaper way to cast) is in neither `compare` nor a draft.
- **`xmage-kit`: split `_xmage/pieces/effects.py`** (1,200 lines: tokens, the library, lasting changes) before the next packet of pieces.
