## Amendment, 2026-12-04: the table step, phase C, part two

Part two of phase C (`~/mtg/tuner-work/cause-graph/drafts/plan-table-step.md`, section 4)
deletes three more ruled rows' worth of departures from `links/legacy.py`'s tables, one
decision a commit, each proved against the commit before it on every card the bulk holds
(35,454, one an oracle id) with the proof kit (`~/mtg/tuner-work/cause-graph/impact/kit/`;
outputs in `~/mtg/tuner-work/cause-graph/impact/table-c2/`). Every mover is named card by
card with its number before and after on the limited, Brawl and Commander boards and pinned
through the public entry against a value worked by hand from its text and the boards' inputs
(`tests/mtg-utils/test_links_table_step_c.py`, the hand scripts in `table-c2/scripts/`);
each deleted row's test became a test of the record's answer on a real card of the row
(`test_links_legacy.py::test_a_deleted_rows_card_reads_the_record`). Card texts are the
repository's own lookups (`kit/card.sh`, `table-c2/cards/`); rules are `rules-lookup` on the
2026-06-19 rules file (`table-c2/rules-*.txt`).

### C-G53: a level, a station tier or "Solved" is a condition for now (rows deleted: DRAW L31, MANA L31)

**The ruling** (ADR-0070, "four more rulings for the table step", 2026-12-04): "A level, a
station tier or "Solved" is a condition for now. The ability a card has only from a level
(Enclave Cryptologist's "LEVEL 3+ ... {T}: Draw a card", after three "Level up {1}{U}")
waits on a payment made earlier that the numbers do not price: the condition value, by the
ruling on a cost the board cannot price (0.625 to 0.437 cards on Commander). Pricing it as a
delay is left for later." The two L31 rows read such an activation restriction (the
record's `ClassLevelIs`, `LevelCounterRange`, `CounterThreshold`, `IsSolved`, placed
`restriction`) as no condition. The rules: a level symbol "means "As long as this creature
has at least N1 level counters on it, but no more than N2 level counters on it, it has (...)
[abilities]"" (CR 711.2a), and level up is "[Cost]: Put a level counter on this permanent"
(CR 702.87a); a station symbol "means "As long as this permanent has N or more charge
counters on it, it has [abilities]"" (CR 721.2a), the counters put by station's "Tap another
untapped creature you control" (CR 702.184a); "Solved" is a designation (CR 719.3b) a Case
gets by its "To solve" (CR 719.3a), and its activated ability, by the cards' ruling, means
"Activate only if this Case is solved."

**The row cards, each read** (`table-c2/cards/l31.txt`): every one is a level, a station tier
or "Solved", the ruling's three shapes; no plain counter threshold reached with no earlier
payment is among them, so neither row is split. DRAW L31 (six cards on the bulk, five
Commander-legal): Case of the Burning Masks and Case of the Stashed Skeleton (Solved),
Enclave Cryptologist (LEVEL 1-2 and LEVEL 3+), Under-Construction Skyscraper (LEVEL 8+, a
playtest card legal nowhere), Hearthhull, the Worldseed and Susur Secundi, Void Altar
(station tiers). MANA L31 (four): Joraga Treespeaker (LEVEL 1-4), Evendo, Waking Haven, The
Eternity Elevator and Uthros, Titanic Godcore (station tiers).

**What moved** (`table-c2/verdict-C-G53-vs-main.txt`): the link facts on the ten cards, in
`conditional` and the count-once word "a condition" alone; the card-draw number on six cards
and the mana number on two, each ability still counted once (its restriction stays a
count-once word, `deaths._restriction_blockers`) and now at the one condition value. The
condition is read once: its value multiplies the once reading, and where a repeating reading
is smaller the count-once ceiling takes that, times the value (the owner's ruling on the
ceiling, "the smaller of once and (...) its repeating reading"). Limited / Brawl /
Commander, before to after, by hand (`table-c2/scripts/hand_g53.py`, `hand-g53.txt`: the
arrival row summed, or for a creature's {T} ability the turn after each copy arrives while
still out; 0.95 the delivered share):

- Case of the Burning Masks ("Solved — Sacrifice this Case: Exile the top three cards of
  your library. Choose one of them. You may play that card this turn."): 1.1481 / 1.1901 /
  1.2385 to 0.8036 / 0.8331 / 0.8669; on Commander 0.8691 x 3 x 0.5 x 0.95 x 0.70 (the number
  reads three cards played this turn at the stated half each, where the text lets one be
  played: its reading, unchanged, the backlog).
- Case of the Stashed Skeleton ("Solved — {1}{B}, Sacrifice this Case: Search your library
  for a card, put it into your hand"): 0.7885 / 0.8106 / 0.8334 to 0.5519 / 0.5674 / 0.5834;
  0.8773 x 0.95 x 0.70 on Commander.
- Enclave Cryptologist ("LEVEL 3+ ... {T}: Draw a card."; LEVEL 1-2's loot shares the tap,
  the better taken): 0.6382 / 0.6771 / 0.6249 to 0.4467 / 0.4740 / 0.4374 (the ruling's
  0.625 to 0.437); 0.6578 x 0.95 x 0.70 on Commander.
- Hearthhull, the Worldseed ("2+ | {1}, {T}, Sacrifice a land: Draw two cards."): 1.1936 /
  1.4873 / 1.5847 to 0.8355 / 1.0411 / 1.1093 (the plan's 1.585 to 1.109); 0.8340 x 2 x 0.95
  x 0.70 on Commander; on limited the repeating reading at the measured use rate, 1.1936, is
  below once and is taken, times 0.70.
- Susur Secundi, Void Altar ("12+ | {1}{B}, {T}, Pay 2 life, Sacrifice a creature: Draw cards
  equal to the sacrificed creature's power."): 0.6889 / 0.8106 / 0.8334 to 0.4822 / 0.5674 /
  0.5834 (a counted amount read as one card, the number's stated reading; on limited the
  repeating reading taken).
- Under-Construction Skyscraper (legal nowhere): 0.1889 / 0.2072 / 0.2115 to 0.1323 /
  0.1451 / 0.1481.
- Joraga Treespeaker ("LEVEL 1-4 ... {T}: Add {G}{G}." beside "LEVEL 5+ ... Elves you control
  have "{T}: Add {G}{G}.""): `mana_made` 2.3497 / 2.4321 / 2.4839 to 1.9350 / 2.0029 /
  2.0456 (the plan's 2.484 to 2.046); two abilities added, each once the turn after each
  copy arrives (0.7306 uses on Commander, a mana creature's curve), two mana: the LEVEL 5+
  grant read the condition value already (MANA L56), now LEVEL 1-4 does too, 0.70 x 2 x
  0.7306 x 2.
- Evendo, Waking Haven ("12+ | {G}, {T}: Add {G} for each creature you control."):
  `mana_made` 0.0998 / 0 / 0.7285 to 0.0699 / 0 / 0.5100: once on own turn 2 with the land
  still out (0.998), worth the board's creatures of yours (2.1 / 1.92 / 2.73) less the {G}
  paid and the land's own {G}; on Brawl a use is worth less than none and is declined, both
  before and after.

The Eternity Elevator and Uthros, Titanic Godcore turn `conditional` with no number moving:
the Elevator's "{T}: Add {C}{C}{C}." is the better of its two {T} abilities, and Uthros's
counted ability is worth nothing on any board before or after. Nothing the tuner reads moved:
the card-draw and mana numbers have no reader outside `_analysis/links/`; no removal number,
row answer, lane or label moved, and no leave or death link (the need pages read none, so they
were not dumped for this slice). The tables hold every row's recount equal to its stated
count, closures and pairs clean, no loose link: DRAW 21 rows (eight blocked), MANA 19 (ten
blocked), DEATH 27 (eighteen blocked), USES 2.

### C11: a stated condition the recovery stage marks is a condition (rows deleted: DRAW L33, DEATH L16 by their ruled shapes; split: DRAW L33b, DEATH L16e and L16g stay, blocked)

**The ruling** ("one value for every condition", 2026-12-02): "Every condition in every
per-card number reads ONE value, 0.70, whoever's the condition is: the controller's own
(...), another player's choice (a loss an opponent may decline, `opponent_decides`), a
state of the game, a count, a flip, a creature of yours given up." DRAW L33 read the
recovery stage's mark "a condition" (a condition the text states and no node carries) as
none; DEATH L16 read a clause phase left unparsed with none of the record's terms but that
mark.

**First, every card of the two rows, read** (`table-c2/cards/l33.txt`, `l16.txt`; the
recovery's marks in `probe-otherwise-l33.txt`, `probe-recovered-l16.txt`). The stage writes
the mark in two ways (`recovery.mark_unread` and `_mark_untyped_shapes`):

- a limit the text states that the typed ability lacks, on the instruction its sentence
  names: Holistic Wisdom ("{2}, Exile a card from your hand: Return target card from your
  graveyard to your hand if it shares a card type with the card exiled this way."), the
  "if" on the return itself, and ten "Gotcha" cards legal nowhere ("If an opponent says
  "deal" or "damage," you may say "Gotcha!" When you do, return Deal Damage from your
  graveyard to your hand.", and Cardpecker, Creature Guy, Kill! Destroy!, Laughing Hyena,
  Number Crunch, Save Life, Spell Counter, Stop That, Touch and Go). The mark says where the
  condition reaches, and it reaches what the text gates: the ruling's shape, deleted.
- the instruction after a clause phase left unparsed as "Otherwise", typed as a plain next
  step: Advice from the Fae ("If you control more creatures than each other player, put two
  of those cards into your hand. Otherwise, put one of them into your hand."), Candles of
  Leng ("If it has the same name as a card in your graveyard, put it into your graveyard.
  Otherwise, draw a card."), Gandalf, Westward Voyager ("Otherwise, you draw a card."),
  Matter Reshaper ("You may put that card onto the battlefield if it's a permanent card
  with mana value 3 or less. Otherwise, put that card into your hand."), and two legal
  nowhere (Goblin Tutor's die, Spelling Bee). Here the mark is the negation of the "if"
  before it, on an arm the record holds no exclusive outcome for, while the "if" arm reads
  no condition (Advice from the Fae's two cards). Read as a condition, the arm takes the
  condition value where the ruling on exclusive outcomes weighs an "otherwise" arm "at the
  rest of" its condition's value (as DRAW L5 holds for a typed one), and Advice from the
  Fae's plain one card falls while its two stay whole: the mark cannot say what the text
  says. These stay as **DRAW L33b**, blocked by that gap (Commander, before and with the
  row deleted, `probe-l33-*.txt`: Advice from the Fae 2.836 / 2.609, Candles of Leng 0.788 /
  0.551, Gandalf 0.613 / 0.429, Matter Reshaper 0.577 / 0.404 cards).

DEATH L16's seven cards (CR 608.2c: "The controller of the spell or ability follows its
instructions in the order written."):

- Olórin's Searing Light ("Each opponent exiles a creature with the greatest power among
  creatures that player controls. Spell mastery — If there are two or more instant and/or
  sorcery cards in your graveyard, Olórin's Searing Light deals damage to each opponent
  equal to the power of the creature they exiled."), the plan's largest mover, checked
  first: the record puts spell mastery's condition on the damage alone, never on the exile
  (the exile's record holds no condition, deleted or not). But the damage, a clause phase
  left unparsed, is read by `deaths._recovered_link` as damage to every creature (its
  reading: Player, PowerScaled, Mass), where the text deals it to each opponent and the
  creature only measures it; that link is the card's whole removal number (theirs 1.188 /
  1.043 / 4.141; the exile alone 0.669 limited, 0.770 Commander). Deleted, the number would
  move on a link the text does not have (to 0.832 / 0.730 / 2.898). It stays as **DEATH
  L16g**, blocked by that misread.
- Ib Halfheart, Goblin Tactician ("Whenever another Goblin you control becomes blocked,
  sacrifice it. If you do, it deals 4 damage to each creature blocking it."): the record
  waits on a mandatory sacrifice and reads the "if you do" as a condition, where the
  ruling "'Do X. If you do, Y' with X mandatory is a cost priced by its supply" (CR 118.12:
  "The action [do something] is a cost, paid when the spell or ability resolves") gives the
  Goblin the trigger names, there to sacrifice; Lurking Spinecrawler ("you may choose a
  nonland card in your hand. If you do, that card perpetually incorporates {1}{B} and gains
  "When you cast this spell, each opponent sacrifices a creature. (...)""), an "if you do"
  after a free option of the controller's, which no ruling settles; Which of You Burns
  Brightest? (a Scheme, legal nowhere: "you may pay {X}. If you do"), a mana payment the
  ruling on costs prices by supply. They stay as **DEATH L16e** (an "if you do" of the
  controller's own on a clause phase left unparsed reads no condition), blocked by the
  record's reading of it; Giant Albatross's "you may pay {1}{U}. If you do" sits in it too,
  and its number moves by its other condition (below). Before and with L16e deleted,
  Commander theirs: Ib Halfheart 0.181 / 0.127 (out of the limited and Brawl removal rows),
  Lurking Spinecrawler 1.923 / 1.346 (out of every wipe row), Which of You Burns Brightest?
  1.461 / 1.022.
- Arcum's Whistle, Giant Albatross and My Forces Are Innumerable: the record's terms are
  the text's, and the ruling covers them. L16 goes for them.

**What moved** (`table-c2/verdict-C11-vs-C-G53.txt`). The card-draw number on Holistic
Wisdom and the ten Gotcha cards (Deal Damage and the nine named above), each down by 0.70; the removal number on three cards:

- Holistic Wisdom: 0.6947 / 0.7934 / 0.8256 to 0.4863 / 0.5554 / 0.5780 (the plan's 0.826
  to 0.578); once as the enchantment arrives, one card: 0.8691 x 0.95 x 0.70 on Commander
  (`hand-c11.txt`); on limited the repeating reading at the measured use rate is below once
  and is taken.
- Arcum's Whistle ("{3}, {T}: Choose target non-Wall creature the active player has
  controlled continuously since the beginning of the turn. That player may pay {X}, where X
  is that creature's mana value. If they don't pay, the creature attacks this turn if able,
  and at the beginning of the next end step, destroy it if it didn't attack this turn."):
  the destruction now waits on its "if it didn't attack this turn", a state of the game,
  read once (the other player's payment, which the record does not hold here, adds no
  second value): theirs 0.7372 / 0.6761 / 0.7952 to 0.5160 / 0.4733 / 0.5567, yours 0.8057
  / 0.7664 / 0.8691 to 0.5640 / 0.5365 / 0.6084 (the plan's 0.795 to 0.557 and 0.869 to
  0.608); once as it arrives, theirs a timed kill at the level 0.915: 0.8691 x 0.915 x 0.70
  on Commander; on Brawl the repeating reading is taken.
- Giant Albatross ("When this creature dies, you may pay {1}{U}. If you do, for each
  creature that dealt damage to this creature this turn, destroy that creature unless its
  controller pays 2 life."): the destruction is now another player's to decline (CR
  118.12a: "[Do something] unless [a player does something else]" means "[A player may do
  something else]. If [that player doesn't], [do something]."), `certain` False, the one
  condition value: theirs and yours 0.1786 / 0.1852 / 0.1884 to 0.1250 / 0.1296 / 0.1319.
  It leaves the limited and Brawl removal rows (the plan's crossing).
- My Forces Are Innumerable (a Scheme, legal nowhere: "At the beginning of your opponents'
  end step, they may sacrifice two creatures of their choice. If they do, abandon this
  scheme."): their sacrifice is now their decision, `certain` False: yours 0.6482 / 0.5222 /
  0.6446 to 0.4537 / 0.3655 / 0.4512. The recovered link reads it as a sacrifice of yours,
  which the text does not (the opponents sacrifice theirs), older than the slice (the
  backlog).

Row crossings: Giant Albatross leaves the limited and Brawl removal rows; no wipe row
moves (the plan's Ib Halfheart and Lurking Spinecrawler crossings stay behind L16e). Lanes:
none (a label's link facts moved on My Forces Are Innumerable, its answers did not). `certain`
turned False on two cards' links (Giant Albatross, My Forces Are Innumerable), which the need
pages read: see the last section. The tables hold DRAW 21 rows (nine blocked), MANA
19 (ten), DEATH 28 (twenty), USES 2.

### C12: what grants an ability: its condition is the ability's (rows deleted: DRAW L27, MANA L27 with L56, DEATH L27 by their ruled shape; split: L27b, L27c, L27d of each table stay, blocked)

**The ruling** ("one value for every condition"): "Every condition in every per-card number
reads ONE value, 0.70, (...) a state of the game". A granted, token or emblem ability
exists only while the static that grants it holds, or once the instruction that grants it
happened; the record carries that condition to the ability (placed `granting`), and the
L27 rows read it as none (MANA L56, deleted with its L27, set it back to a condition on a
grant's mana ability whatever it was). And the ruling on the ceiling ("The count-once
ceiling is one rule in the four numbers. A conditional repeating use reads the smaller of
once and the condition value times its repeating reading (...) for a conditional mana
ability (which read every turn: Mul Daya Channelers 5.966 to 0.973)").

**First, each granting condition classified** (`table-c2/cards/l27.txt`; the record's
conditions in `probe-l27-full.txt`), as part one split DEATH L32, by what it asks
(`terms.Condition.asks`), on every card of the four rows:

- a state of the game (`your_board`, `your_resources`, `action_this_turn`,
  `random_or_revealed`; a level or a station tier, the ruling of 2026-12-04; a zone
  that is the ability's own, settled): threshold's "As long as there are seven or more cards
  in your graveyard" (Cephalid Sage, Boneshard Slasher, Gloomdrifter, Pardic Arsonist, the
  four Possessed creatures, Repentant Vampire, Wayward Angel), lieutenant's "As long as you
  control your commander" (Stormsurge Kraken, Demon of Wailing Agonies, Tyrant's
  Familiar), Darkblade Agent's "As long as you've surveilled this turn", Expedition
  Diviner's "As long as you control another Wizard", Oculus Whelp's "As long as you control
  a transformed permanent", Nimble Trapfinder's "if you have a full party", Mul Daya
  Channelers's "As long as the top card of your library is a land card", The World Tree's
  "As long as you control six or more lands", Maestros Diabolist's "if you don't control a
  Devil token" and Raphael, Fiendish Savior's "if a creature card was put into your
  graveyard from anywhere this turn" (each the condition under which the Devil token whose
  "When this token dies, it deals 1 damage to any target." is made), Cruel Deceiver's "If
  it's a land card", Alchemist's Talent's and Sorcerer Class's Level 2 (CR 716.2a: "As long
  as this Class is level N or greater, it has [abilities]"), Joraga Treespeaker's LEVEL 5+,
  Hearthhull, the Worldseed's "8+", Riftstone Portal's "As long as this card is in your
  graveyard" (the record's own: settled, no condition). The rows go for them.
- the granting card's own state, no level or tier (`the_card`): Kellan, Planar Trailblazer's
  "{1}{R}: If Kellan is a Scout, it becomes (...)" and Nog, Ambitious Cadet's "{1}: If Nog
  is a Rogue, (...)", met by the card's printed type (Scout, Rogue) on the use the number
  counts; Ascendant Spirit's "{S}{S}{S}{S}: If this creature is an Angel", reached by
  earlier activations as a level is, which no ruling names; Orochi Merge-Keeper's "As long
  as this creature is modified" (CR 700.9: "A permanent is modified if it has one or more
  counters on it (...), if it is equipped (...), or if it is enchanted by an Aura that is
  controlled by that permanent's controller"), Freewind Equenaut's "As long as this creature
  is enchanted", and soulbond's "As long as [it] is paired with another creature" (Doom
  Weaver, Tandem Lookout, Mirage Phalanx; CR 702.95a). Kept as **L27b** (DRAW, MANA,
  DEATH), blocked: the slice's ruling does not plainly cover a state of the card itself.
- the target or the event (`target_or_event`): backup's grant (CR 702.165a: "If that's
  another creature, it also gains the non-backup abilities of this creature printed below
  this one until end of turn": Doomskar Warrior, Hangar Scrounger, Scorn-Blade Berserker,
  Mirror-Style Master, Voldaren Thrillseeker), the controller's own pick of the target;
  "When [it] dies, if it was a creature" (Harold and Bob, First Numens; Old-Growth Troll)
  and "if she was a nonland creature" (Princess Yue), met by the creature card on the death
  the number counts. Kept as **L27c**, blocked.
- whose turn it is (`turn_or_phase`): Bello, Bard of the Brambles's "During your turn,
  each non-Equipment artifact and non-Aura enchantment you control with mana value 4 or
  greater is a 4/4 Elemental creature (...) and has "Whenever this creature deals combat
  damage to a player, draw a card."" (the trigger can go off only on that turn) and Zurzoth,
  Chaos Rider's "if it's not their turn" on the Devil token it makes. Kept as **L27d**,
  blocked, as DEATH L32c.

What the numbers read with a row gone, beside the record (the brief's check (b)): the
condition value once, by `conditional`, and the count-once word "a condition", which adds
no second value; the granted ability was already held to one use ("an ability on another
permanent or a token"), so the movers fall by exactly 0.70 but Mul Daya Channelers, whose
granted mana ability was read every turn and now reads 0.70 times once, as the ruling on
the ceiling states. No upgrade reads below its plain form (check (c)): of the movers only
Orochi Merge-Keeper has a plain form beside its grant ("{T}: Add {G}."), and it stays
behind L27b.

**What moved** (`table-c2/verdict-C12-vs-C11.txt`), limited / Brawl / Commander, before to
after, by hand (`hand-c12.txt`: the arrival row summed, a granted ability once as its card
arrives, 0.95 delivered):

- card draw: Stormsurge Kraken 1.3867 / 1.5197 / 1.6337 to 0.9707 / 1.0638 / 1.1436 (0.8599
  x 2 x 0.95 x 0.70 on Commander; the plan's 1.634 to 1.144); Cephalid Sage 1.1237 /
  1.2017 / 1.2584 to 0.7866 / 0.8412 / 0.8809 (three drawn, two discarded, filtered at the
  stated quarter: 1.5 cards a use); Darkblade Agent 0.7954 / 0.8322 / 0.8562 to 0.5568 /
  0.5825 / 0.5993; Expedition Diviner and Oculus Whelp 0.7491 / 0.8011 / 0.8390 to 0.5244 /
  0.5608 / 0.5873; Nimble Trapfinder 0.8277 / 0.8582 / 0.8730 to 0.5794 / 0.6008 / 0.6111.
- mana: Mul Daya Channelers 4.4392 / 5.0679 / 5.9656 to 0.8713 / 0.9248 / 0.9731 (once, the
  turn after each copy arrives while it is still out, 0.6951 uses on Commander, two mana,
  0.70); Hearthhull, the Worldseed 0.0002 to 0.0001 on Brawl and Commander (its "8+"
  tier's grant). Orochi Merge-Keeper (the plan's 6.465 to 3.233) stays behind L27b, as do
  Harold and Bob (2.704 to 1.893), Old-Growth Troll and Princess Yue behind L27c.
- removal, theirs / yours, Commander (each 0.70 of its value; all three boards in the
  verdict): Demon of Wailing Agonies 0.8001 / 0.8599 to 0.5600 / 0.6019; Gloomdrifter 1.3895
  / 0.7710 to 0.9726 / 0.5397; Maestros Diabolist 0.5310 / 0.4365 to 0.3717 / 0.3055;
  Pardic Arsonist 0.7551 / 0.7392 to 0.5286 / 0.5174; Possessed Aven, Barbarian, Centaur,
  Nomad 0.6218, 0.6092, 0.6490, 0.6553 / 0.4149 to 0.4353, 0.4265, 0.4543, 0.4587 / 0.2904;
  Raphael, Fiendish Savior 0.5066 / 0.4164 to 0.3546 / 0.2915; Repentant Vampire 0.6246 /
  0.4039 to 0.4372 / 0.2828; Tyrant's Familiar 0.7633 to 0.5343 theirs; Wayward Angel 0.8264
  to 0.5785 yours.

Row crossings: Maestros Diabolist, Possessed Barbarian and Raphael, Fiendish Savior leave
Commander's removal row (the plan's fourth, Zurzoth, Chaos Rider, stays behind L27d).
Left behind the split rows, before and with the row deleted (Commander): Ascendant Spirit
0.891 / 0.624, Kellan 0.446 / 0.312, Nog 0.437 / 0.306, Doom Weaver 0.785 / 0.550, Tandem
Lookout 0.856 / 0.599 cards; Orochi Merge-Keeper 6.465 / 3.233 mana; Freewind Equenaut
theirs 0.690 / 0.483 (L27b); Doomskar Warrior 0.839 / 0.587 cards, Harold and Bob 2.704 /
1.893, Old-Growth Troll 1.803 / 1.262, Princess Yue 0.901 / 0.631 mana (L27c); Bello 0.856
/ 0.599 cards, Zurzoth theirs 0.531 / 0.372 (L27d; Zurzoth would leave Commander's removal
row) (`probe-l27-full.txt` against `probe-l27-no.txt`).

Four more cards' link facts moved with no number: Boneshard Slasher's and Cruel Deceiver's
granted links turn conditional (the first a sacrifice of the card itself, the second a "that
creature" with no type, read at nothing), and Riftstone Portal's and Worldknit's (legal
nowhere) granted mana turns from conditional to not: MANA L56 had set a condition on every
granted mana ability whatever the record held, and the record holds none for them (Riftstone
Portal's "As long as this card is in your graveyard" names the zone its grant works from,
settled by the zone).

**The L48 rows.** DRAW L48 and DEATH L48 were deleted with L27 (`delete_with`): on six
Station cards (card draw: H.M.S. Bounty, Unlikely Timeship; Infinite Guideline Station;
Starship Enterprise; Uthros Research Craft; removal: D-7 Battle Cruiser; Dawnsire, Sunstar
Dreadnought; each a trigger in a station striation, CR 721.2a) L27 dropped the station tier
that grants the trigger and L48 read the trigger's event as a condition in its place. A
station tier is a state the rows now read, so the record's condition stands there, L48
alone turns no fact on those six cards, and deleted alone it gives the record's reading:
its `delete_with` is empty (closure {L48}), no pair of rows gives a fact neither reading
holds (`scan.txt`), and its count falls by those cards, DRAW L48 39 to 35, DEATH L48 51 to
49 (MANA L48, Regal Behemoth's monarch, was never deleted with L27 and keeps 1). The L48
rows stay, as the owner ruled ("An event's qualifier keeps the condition value until the
event's rate reads it"). Every row's recount equals its stated count; no loose link; lanes:
none changed. The tables hold DRAW 23 rows (twelve blocked), MANA 19 (twelve blocked), DEATH
30 (twenty-three blocked), USES 2.

### The part's simplify pass and its proof against main

A simplify pass (`586c92e9`) shares one walk of a unit's earlier effects between L33b's and
DEATH L16b's predicates, gives the removal rows' `_holds` its gate, and moves no fact: its
dump equals C12's (`f4ffc8da`) in `pool.json`, the facts, the lanes and the table scan. The
full dump of `586c92e9` against main's baseline (`table-c2/verdict-586c92e9-vs-main.txt`):
the numbers moved on the three slices' cards alone (card draw 23 cards, mana 4, removal 13
theirs and 14 yours, with My Forces Are Innumerable's yours, legal nowhere), the removal row
on Giant Albatross (limited and Brawl), Maestros Diabolist, Possessed Barbarian and Raphael,
Fiendish Savior (Commander), no wipe row, no lane, no loose link, every table row's recount
equal to its stated count, closures and pairs clean. The need pages
(`needtop-commander.txt`, `needtop-brawl.txt`, `needmoves-*.txt`): on the Commander board 316
pages change in order and 319 in values, on the Historic Brawl board 168 and 171, and none
changes in its top 10 or its top 25. The pages changing most are "creatures that leaves" and
"creatures that dies" (11,129 and 7,982 cards on Commander): each mover falls, as its link's
condition value says (Raphael, Fiendish Savior rank 269 to 295, Maestros Diabolist 758 to
1,131, Arcum's Whistle 3,108 to 4,695 on "creatures that leaves"; the Devil token's death
trigger, the destruction and the granted abilities now read at 0.70), and Giant Albatross's
`certain` rung turns over (its destruction another player's to decline); the best rank any
mover reaches on any changed page is 44 (Demon of Wailing Agonies), every move down, as the
rulings say. CI's checks and the standing checks pass on the part's last commit
(`table-c2/ci-final.txt`, `table-c2/standing-checks-final.txt`).

### What the review left

`~/mtg/tuner-work/cause-graph/drafts/review-table-c2.md`: merge after text fixes; every
mover belongs to one of the three slices and is 0.70 of main's value but Joraga Treespeaker
(two abilities, one already at the value) and Mul Daya Channelers (the count-once ceiling:
the smaller of once, 1.390, and every turn, 5.966, then 0.70); the reviewer's hand values
from the boards' inputs equal the public entries; the four row crossings are right by their
text. Left for the slice after this one:

- **Five held cards a ruling does reach** (the hold keeps main's higher value, so none reads
  worse than main). Zurzoth, Chaos Rider ("Whenever an opponent draws their first card each
  turn, if it's not their turn, ..."): an intervening "if" on a trigger, a condition by the
  owner's ruling on a trigger's state condition, as Raphael, Fiendish Savior's, which this
  part moved; theirs 0.531 to 0.372 on Commander, out of its removal row. Freewind Equenaut
  ("As long as this creature is enchanted, it has ..."; theirs 0.690 to 0.483), Doom Weaver
  and Tandem Lookout (a soulbond pair; 0.785 to 0.550 and 0.856 to 0.599 cards): each a state
  the game has to satisfy, with no fact outside the record reading it. Ascendant Spirit ("If
  this creature is an Angel", reached by its own two earlier activations; 0.891 to 0.624
  cards): the reason of the ruling on a level, a payment made earlier.
- **The other holds are right, and their notes now say why**: Kellan, Planar Trailblazer and
  Nog (the printed type meets the condition on the use counted), backup's own pick of the
  target (a free choice), Harold and Bob, Old-Growth Troll, Princess Yue and Bello (met
  whenever the counted event can happen), Matter Reshaper (its hand arm a free decline, by
  its ruling: "If you don't put the card onto the battlefield for any reason, you put the
  card into your hand"), Lurking Spinecrawler (the controller's option, nothing given up),
  Orochi Merge-Keeper (an upgrade beside a plain "{T}: Add {G}": the ruling on a better
  version "instead", waiting on the weighing).
- **An older misread, wider than DEATH L16g** (the backlog): `deaths._recovered_link` reads
  damage dealt to players and measured by creatures as damage to every creature. Olórin's
  Searing Light (theirs 4.141 on Commander; 0.770 with that link left out), Mjölnir, Storm
  Hammer ("Then Mjölnir deals damage to each opponent equal to the number of tapped creatures
  that opponent controls."; 4.103) and Searing Rays ("deals damage to each player equal to
  the number of creatures of that color that player controls."; 4.215) each count for the
  removal row and the wipe row on every board by it.
