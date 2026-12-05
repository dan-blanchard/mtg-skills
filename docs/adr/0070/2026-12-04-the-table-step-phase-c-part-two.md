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
  "if" on the return itself, and nine "Gotcha" cards legal nowhere ("If an opponent says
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
Wisdom and the nine Gotcha cards, each down by 0.70; the removal number on three cards:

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
