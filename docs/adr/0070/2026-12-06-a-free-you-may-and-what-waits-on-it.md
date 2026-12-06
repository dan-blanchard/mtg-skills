## Amendment, 2026-12-06: a free "you may" and what waits on it

The owner's ruling G62, built in three commits after a measurement, each with its own proof.
Proofs and scripts: `~/mtg/tuner-work/cause-graph/impact/g62-free-choice/` (`item0/` the
measurement, `scripts/` its scripts, one folder a dump named by its commit, each `verdict*.txt`
against the commit before, `rules.txt` the rules looked up). Card texts are the repository's
own lookups (`kit/card.sh`, `item0/cards-movers.txt`); rules are `rules-lookup` on the
2026-06-19 rules file.

**The rulings** (quoted from the rulings digest; the owner's words in quotation marks):

- G62 (2026-12-06, by picker): "An "if you do" after the controller's own free "you may" is a
  free choice read at its best, no condition." Hazoret's Favor 0.63 of your creatures on
  Commander, Junkyo Bell 0.60 (main's readings), not 0.44 / 0.42; outside a delayed trigger's
  body too, "to be MEASURED (which numbers move, by card) before it is built".
- ONE-VALUE: "A choice the controller makes ("you may") is NOT a condition: an optional effect
  reads as unconditional."
- The glossary's "Free choice": "The controller picks between outcomes at no cost (...)
  declining an option. The number reads the outcome that is best for the thing it counts."
- COST: "A cost is priced by supply where the board measures it, and is a condition where it
  does not, wherever the card writes it and whether the ability is one-shot or repeating."
- G54 (a mandatory "Do X. If you do, Y": a cost priced by its supply), G55 (the count-once
  ceiling), G63 ("A card shuffled from the hand as a cost is priced like a discard"), G72 (a
  repeating optional trigger that needs a supply no input measures counts once).

The rules: CR 118.12, "[A player] may [do something]. If [that player] [does, doesn't, or
can't], [effect]." (...) The action [do something] is a cost, paid when the spell or ability
resolves"; CR 603.5, an optional trigger's choice "is made when the ability resolves"; CR
603.12 (a reflexive "when you do"); CR 701.68a, "To "blight N" means to put N -1/-1 counters on
a creature you control"; CR 120.3a, "Damage dealt to a player by a source without infect
causes that player to lose that much life"; CR 107.5, "The tap symbol in an activation cost
means "Tap this permanent""; CR 701.9a (a discarded card goes to the graveyard); CR 601.2a (a
spell cast is on the stack).

### Item 0: the measurement (built nothing)

On main 195180e4 (`scripts/waits.py`, `sortwaits.py`, `emul.py`, `tables0.py`; the emulation
with nothing patched equals main's baseline `kit/baselines/f9e9549a…` byte for byte): every
instruction on the whole bulk (35,454 cards) whose "if you do" / "when you do" waits on an
option the record called the controller's own `free_option` (decider `you` as written, or a
decider who may be the controller, aligned, read on the controller's share): 418 waits on 343
cards, sorted by what the option is by the card's text (`item0/tables.txt`, `sorted.txt`):

| kind | waits / cards | e.g. |
|---|---|---|
| FREE (nothing of the controller's given up) | 219 / 188 | a draw, a reveal, a counter on the card, the card transformed, an opponent's card moved, a land put from the hand onto the battlefield, a name sticker, a type chosen |
| a give-up the board PRICES | 18 / 18 | a card from the graveyard (Stet, Heated Argument), a card from the hand to the library or exile (Fire Prophecy, Manhole Missile, Volcanic Spite, The Wrath of Khan, Forsaken City), damage to you (Elektra), the card itself tapped (The Fire Nation Drill), a discard or a land (Highway Robbery), a discard or life by a player who may be you (Curse of Chaos, Gix) |
| a give-up NO INPUT MEASURES | 134 / 102 | a typed graveyard card (Skywarp Skaab, Master Skald), the card itself exiled from a graveyard (The Balrog of Moria, Sinister Concierge), a permanent of yours returned (Phenomenon Investigators), blight (Blighted Blackthorn, Scuzzback Scrounger), your whole hand (Herigast), control given away (Iroh), damage to your own creature (Wicked Guardian), +1/+1 counters removed from others (Dyadrine), mana on a trigger (Horn of Plenty, Unifying Theory, Dream Tides), a spell to a library (Neera) |
| something else | 47 / 35 | a clause phase left unparsed (28 cards: Old Man Willow, Territorial Aetherkite, Loamcrafter Faun, Goblin Girder Gang), the card itself exiled and returned (Obzedat, Teysa, Hikari), Clash of Elements (its target's owner decides) |

On the three boards, G62's view alone (the design's upper bound) moves 60 cards (card draw 37,
mana 4, removal theirs 17 and yours 16) and puts four cards into Commander's removal row; with
the give-ups and the unparsed options held, 18 move (the free ones) and one card crosses
(Wolf in _____ Clothing); with the priced give-ups also at no condition, 27 and Stet (legal
nowhere) on limited and Commander. Need pages under that last emulation: none changes in its
top 10 or top 25 on the Commander (505 needs) or Historic Brawl (344) board. Not more than
eight crossings once the give-ups are right, and every family reads by the rulings as written:
built.

### Item 1: the record stops calling a give-up free

`terms._action_what` (read by `_Builder._resolving_payment`, for the instruction an "if you
do" asks about): an option of the controller's that gives up something of theirs as the
ability resolves, whatever phase's verb, is a payment (CR 118.12): a card moved away from their
hand, graveyard, battlefield or the stack to any zone but the battlefield (`discard` from the
hand, `graveyard_cards` from the graveyard, the card itself included, `the_card` from the
battlefield or as a spell, `return` / `exile_other` a permanent, `other` a spell), blight and
-1/-1 counters on theirs, damage to their creature, control given away (`other`), damage dealt
to them or life they lose (`life`), the card itself tapped (`tap_self`), another untapped
permanent tapped; an "X or Y" (`ChooseOneOf`) one payment per branch, held `one_of`. Where the
object is is read by structure (`_object_zone`: the move's origin, the target's zone, the zone
a trigger's event put the watched object in, a cast spell's stack), whose by `_of_yours` (the
shared `reads.watched_object_side` for a trigger's "it"). Priced as an activation cost is
(`supplies.cost_spend`: a card from the hand by G63's reason, spare cards; any cards from the
graveyard; life; `supplies.cost_blockers` a {T} of the card) where the board measures it, the
condition value where none does. An option phase could not parse waits on `unknown` (never a
free option; its "if you don't" keeps its free decline). A give-up the option is carried to
before the "if you do" holds the wait (`_Builder._carried_given_up`: Dyadrine, Dream Tides). An
option of a player who may be the controller that gives something up waits on `payment` /
`action` with no payment written (`_Builder._theirs_given_up`): on the controller's share the
condition value, as before.

Moves 9 cards, each the condition value taken off (main / 0.70 on a one-shot; Stet's attack
trigger now at its rate, capped by the graveyard): limited / Brawl / Commander:
- Elektra, Femme Fatale ("you may have her deal 2 damage to you. When you do, she deals 4
  damage to target creature": 2 life) theirs 0.493 / 0.501 / 0.547 to 0.704 / 0.716 / 0.782,
  yours 0.541 / 0.549 / 0.573 to 0.773 / 0.785 / 0.818.
- The Fire Nation Drill ("you may tap it. When you do, destroy target creature with power 4 or
  less": a {T}) theirs 0.441 / 0.501 / 0.534 to 0.630 / 0.716 / 0.763, yours 0.474 / 0.536 /
  0.574 to 0.677 / 0.765 / 0.820.
- Stet, Draconic Proofreader (legal nowhere; "you may exile a card from your graveyard. When you
  do") theirs 0.149 / 0.165 / 0.345 to 0.265 / 0.370 / 0.582, yours 0.210 / 0.331 / 0.355 to
  0.299 / 0.562 / 0.560; enters the limited and Commander removal rows.
- Card draw: Fire Prophecy, Manhole Missile, Volcanic Spite ("You may put a card from your hand
  on the bottom of your library. If you do, draw a card.") 0.130 / 0.135 / 0.144 to 0.186 /
  0.193 / 0.206; The Wrath of Khan ("II — You may exile a card from your hand. If you do, draw
  a card.") 0.469 / 0.498 / 0.532 to 0.670 / 0.711 / 0.760; Highway Robbery ("You may discard
  a card or sacrifice a land. If you do, draw two cards.") 1.040 / 1.081 / 1.153 to 1.486 /
  1.545 / 1.648; Jitte and Divining Top (legal nowhere; a mandatory "Tap Jitte and Divining
  Top. If you do, draw a card", G54) 0.591 / 0.608 / 0.625 to 0.788 / 0.811 / 0.833.

The other give-ups' waits are now `action` / `payment` and read as main did (the condition
value). Facts only: Gyrus, Waker of Corpses and Séance (their tokens' delayed exile waits on a
typed graveyard card: `conditional` on the leave link, DEATH L64 recounts 6), and `own_condition`
on four cards whose option phase did not parse. Item 1's verdict against main: removal row 1
card (Stet), theirs 3, yours 3, card draw 6; lanes 0; table scan clean.

### Item 2: G62's view

`terms.free_choice` (relation `did` / `when_did`, the wait `free_option`, decided by the
controller, read on the link's share) and `terms.after_is_condition` reads it as no condition,
in all three families; a repeating trigger keeps what else holds it (a count-once word, a
supply). Moves 18 cards, every one up (no card on the bulk reads worse by taking its free
option, so the better outcome is the taken one in every number: the census of item 0, all 60
view movers rose; no floor was added, `outcomes.free_decline` weighs a typed outcome and the
record types none for an "if you do"). Limited / Brawl / Commander, with one line of each text
saying why the option is free:
- Card draw: Lynde, Cheerful Tormentor ("you may attach a Curse attached to you to one of your
  opponents") 0.608 / 0.824 / 0.808 to 0.868 / 1.178 / 1.154; Avatar Aang ("you may transform
  Aang") 2.596 / 2.580 / 2.657 to 3.709 / 3.686 / 3.796; Cultivator Colossus ("put a land card
  from your hand onto the battlefield tapped") 0.409 / 0.456 / 0.548 to 0.584 / 0.651 / 0.784;
  Powerbalance ("reveal the top card of your library") 0.414 / 0.426 / 0.438 to 0.591 / 0.608
  / 0.625; Superior Foes of Spider-Man ("exile the top card of your library", to play) 0.304 /
  0.410 / 0.367 to 0.434 / 0.586 / 0.524; The Legend of Yangchen ("have target opponent draw
  three cards") 1.105 / 1.308 / 1.492 to 1.579 / 1.868 / 2.131; Ulamog's Reclaimer ("put a card
  an opponent owns from exile into that player's graveyard") 0.485 / 0.532 / 0.572 to 0.693 /
  0.760 / 0.817.
- Mana: King Macar ("exile target creature") 0.552 / 0.590 / 0.618 to 0.789 / 0.843 / 0.883;
  Cheering Crowd ("put a +1/+1 counter on this creature") 0.463 / 0.483 / 0.499 to 0.661 /
  0.690 / 0.713; Megatron ("convert Megatron") 0.416 / 0.515 / 0.578 to 0.594 / 0.736 / 0.826.
- Removal (theirs 7, yours 8): Murk Strider and Wasteland Strangler (an opponent's card from
  exile), Nightshade Assassin ("reveal X black cards"), Sphinx-Bone Wand ("put a charge counter
  on this artifact"), Fight the _____ Fight and Wolf in _____ Clothing (a name sticker), Flash
  (yours: "put a creature card from your hand onto the battlefield"), World Queller ("choose a
  card type": at each upkeep now, the count-once ceiling no longer holding it, yours 0.273 /
  0.399 / 0.407 to 0.924 / 1.653 / 1.551). Every one-shot is main / 0.70 (Murk Strider theirs
  0.566 to 0.808 on Commander).
- Row crossing: Wolf in _____ Clothing enters Commander's removal row (theirs 0.358 to 0.512).
  It is an Un-card (Unfinity; legal in Commander), not pinned in a test.

Held, at main's reading: every give-up of item 1 (Blighted Blackthorn 0.572, Wicked Guardian,
Skywarp Skaab, The Balrog of Moria 1.454, Sinister Concierge, Specter of Mortality, Herigast,
Dyadrine, Phenomenon Investigators, Horn of Plenty, Unifying Theory, Curse of Chaos), and the
unparsed options (Old Man Willow, Territorial Aetherkite, Loamcrafter Faun, Goblin Girder
Gang). Item 2's verdict against item 1: theirs 7, yours 8, card draw 7, mana 3, removal row 1;
lanes 0; scan clean. An "if you don't" after an unparsed option keeps its free decline (item
1's `unknown` reaches "if you do" / "when you do" only: Clam Session, Miss Demeanor).

### Item 3: the rows

DEATH L64 no longer holds a wait on the controller's own free option (`legacy.
_held_delayed_wait` reads `terms.free_choice`): Hazoret's Favor and Junkyo Bell keep 0.629 and
0.604 of your creatures on Commander by the record (pinned with and without the row). It holds,
blocked, 2 cards: Winter's Chill (a payer the record cannot name) and Boulder Jockey (an option
phase could not parse); its `blocked_by` says so. DEATH L16e no longer holds a free option
(Lurking Spinecrawler); it holds 3 cards: Ib Halfheart, Goblin Tactician, a true block (its
"sacrifice it. If you do" is mandatory, a creature priced by supply, and the record does not
price "it"), and Giant Albatross and Which of You Burns Brightest?, whose mana paid on a
trigger the row keeps at main's reading (no condition) where the ruling on costs gives the
condition value (Commander 0.132 to about 0.092 on each side; no row): a number move left
for its own slice, not a wrong answer. DEATH L17c stays: its `blocked_by` names a
narrowing ("an artifact, enchantment, or token") this slice does not read. No number moves.

### G81, G82, G83: three rulings on the slice's readings (the coordinator's, under the owner's delegation)

Each quoted from the rulings digest; G81 and G82 built as their own commits after a
measurement on the branch (`g81/`, `g82/`), G83 confirming item 1.

- G81: "An option that exiles the card itself from a graveyard is a cost that goes off once,
  no condition." `terms._action_what` reads the card itself where its own trigger finds it in
  a graveyard (`terms._itself_in_a_graveyard`: a trigger whose event puts the card into a
  graveyard, a dies trigger among them, CR 700.4 "The term dies means "is put into a
  graveyard from the battlefield."", or Creeping Chill's from the library; or a trigger
  that works only from the graveyard) as `the_card`, priced and going off once (`terms.ends_its_card`); an "it" phase
  writes for other cards on the card's own entering stays a graveyard card (Specter of
  Mortality). An instruction under its payer's "unless" is no cost of what waits on the
  payment (CR 118.12a: "[Do something] unless [a player does something else]" means "[A
  player may do something else]. If [that player doesn't], [do something]"): recover's exile
  ("you may pay {2}{U}{U}. If you do, return this card from your graveyard to your hand.
  Otherwise, exile this card." — Controvert) keeps its return at the condition value, 0.560
  cards on Commander. Of the twenty cards (`g81/table.txt`), 9 move, limited / Brawl /
  Commander: The Balrog of Moria ("When The Balrog of Moria dies, you may exile it. When you
  do, for each opponent, exile up to one target creature that player controls.") theirs
  0.384 / 0.314 / 1.454 to 0.548 / 0.449 / 2.077; Sinister Concierge ("When this creature
  dies, you may exile it and put three time counters on it. If you do, exile up to one
  target creature") theirs 0.517 / 0.387 / 0.612 to 0.739 / 0.553 / 0.874, yours 0.610 /
  0.632 / 0.643 to 0.871 / 0.903 / 0.919; card draw: Doombot Harbinger 0.293 / 0.288 / 0.404
  to 0.418 / 0.412 / 0.577, Undead Butler 0.308 / 0.318 / 0.427 to 0.440 / 0.455 / 0.610,
  Iname, Life Aspect 0.175 / 0.193 / 0.311 to 0.251 / 0.276 / 0.444, Greenwarden of Murasa
  1.096 to 1.229 on Commander, Paramecia Coloniex, Flitting Guerrilla, Cavalier of Thorns
  (each "When this creature dies, you may exile it. If / When you do, return / put target
  card from your graveyard ..."). The other eleven read no number this changes. No row
  crossing. (On the branch before its rebase DRAW L45 recounted 155: the seven card-draw
  movers' option is now a cost, no option of `terms.optional`'s; main has since deleted L45.)
- G82: "A discard or life a player who may be the controller gives up is priced on the
  controller's share as their own." `terms._Builder._theirs_paid` writes such an option's
  discard or life as a payment given up as the ability resolves: priced on the controller's
  share (spare cards, life above the quartile), that player's choice (the condition value)
  on another's; mana on a trigger writes none. The shape on the bulk: Curse of Chaos ("that
  attacking player may discard a card. If the player does, they draw a card.") 0.134 /
  0.139 / 0.144 to 0.191 / 0.198 / 0.206 cards; Gix, Yawgmoth Praetor ("its controller may
  pay 1 life. If they do, they draw a card.") facts only, its draw held to once by its event
  (no measured rate). No row crossing.
- G83: "A card exiled from the hand as a cost is priced as a discard, by G63's reason": item
  1's reading (The Wrath of Khan 0.532 to 0.760 on Commander, Forsaken City) confirmed.

### Rebased onto main 9681795b, and G84

The slice was rebased onto main 9681795b (conflicts only in `legacy.py`'s docstring and in
DRAW L45, which main had deleted). Main had gained "an optional trigger is no count-once
reason": a free "you may" on a rated repeating trigger now repeats (DRAW L2 became the
structural word rows L2a to L2i on `legacy.tabled_option`). With that and G62's view
together, Lynde, Cheerful Tormentor ("At the beginning of your upkeep, you may attach a
Curse attached to you to one of your opponents. If you do, draw two cards.") read every
upkeep, 2.229 / 3.576 / 3.220 cards (limited / Brawl / Commander), though its option needs
a Curse attached to you, which no input measures.

- G84 (the coordinator's, under the owner's delegation): "An optional repeating trigger
  whose option needs an object of the controller's that no input measures counts once, by
  G72's reason, even where the option gives nothing up."

Built as DRAW L2j (blocked: released by a measured input of such objects), a word row beside
L2a to L2i, its own family W10 (`legacy._needs_an_object_of_yours`): the link waits on the
controller's own free option (`terms.free_choice`) whose instruction attaches an object of a
named kind (phase's `Attach` of an `attachment`) or acts on one under the controller's control
(its target's controller `You`), outside the plain creatures and lands the board measures. A
row of its own, not an extension of L2a to L2c: theirs hold a return or a search whose supply
is a card in a zone; this one an object the option itself acts on. It reaches Lynde alone
(the table scan: 1 card, `g84/measure.txt`): 2.229 / 3.576 / 3.220 to 0.868 / 1.178 / 1.154,
main's 0.608 / 0.824 / 0.808 over the condition value. None of the optional-trigger slice's
risers and none of this slice's other movers moves.

### Proof on the last code commit

The full dump of f13049b9 (G84) against the rebased head 261b24d1
(`f13049b9/verdict-vs-261b24d1.txt`): "VERDICT: nothing the tuner reads moved (no scoring run
needed)", Lynde's card draw alone, need pages unchanged. Against main 9681795b's baseline
(`kit/baselines/adf2be71…`, `f13049b9/verdict-vs-main.txt`): "VERDICT: TUNER-READ VALUES MOVED
(scoring run needed): removal_row on 2 cards; theirs on 12 cards; yours on 12 cards; need pages
(Commander board): 314 in order, 319 in values, 0 needs on one side only; need pages (Historic
Brawl board): 167 in order, 171 in values, 0 needs on one side only". The movers are items 1
and 2's, G81's and G82's, with Lynde held by G84 (card draw 21, mana 3, removal theirs 12 and
yours 12; the rows: Stet, Draconic Proofreader and Wolf in _____ Clothing); lanes 0 cards; link
facts on 54 cards, none loose; the table scan clean (47 rows). Need pages
(`table-b1-3/topn.py`): none of the 505 Commander needs and none of the 344 Historic Brawl
needs changes in its top 10 or top 25. Each commit's verdict against the one before names its
own movers alone (`c7de8455/`, `c4070887/`, `09ab69cf/`, `d49d7a56/`, `f16413e8/`, before the
rebase). The tables as the code has them: DRAW 18 rows (sixteen blocked), MANA 8 (seven
blocked), DEATH 19 (sixteen blocked), USES 2 (one blocked). CI's checks (`ci-f13049b9.txt`)
pass; the standing checks pass (`standing-checks-f13049b9.txt`: a/b PASS 40, c PASS).

### What it left (the backlog)

- A player who may be the controller giving up mana on a trigger (Horn of Plenty, Unifying
  Theory) names it by `waits_on` alone: the condition value until a rate for mana paid on a
  trigger is measured, as for the controller's own.
- The card itself exiled by its own option and returned (a blink: Obzedat, Teysa, Hikari,
  Cosima, Estrid's Invocation; Sentinel of the Pearl Trident's blink of another historic
  permanent of yours is held as `exile_other`, unmeasured, at the condition value) is held
  as the card itself given up, priced (no number moves).
- Phase types "exile two / five / eight cards from your graveyard" as one card (Aegis Sculptor,
  Kroxa and Kunoros, Emeritus of Ideation, Young Necromancer; Winter, Cynical Opportunist's
  "any number"): read as one, as G63 reads the same shape; no number moves.
- Facts the record reads wrong, no number: Clash of Elements (its target's owner decides; the
  record reads you), Priority Boarding (the revealed card's exile read as a permanent's),
  Arteeoh and Assault Suit (control of a permanent of yours given away, unread).

### What the review left

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-g62-free-choice.md`: merge
after text fixes, no code or number to change) read a sample of the sort by the cards' text
(40 of the free options, 25 of the unmeasured give-ups, all 18 priced ones, 15 of the
rest): one wrong, a fact no number reads (Tetravus's "exile any number of tokens created
with this creature" is filed free though it gives up tokens: the backlog). All 37 movers
are accounted for and its eight hand values equal the code's (World Queller's own side
2.411 - 0.860 = 1.551 on Commander; The Balrog of Moria 0.825 x 2.518 = 2.077). Its
corrections are in the text above. ONE LEGAL CARD crosses a row: Wolf in _____ Clothing
(legal in Commander; an Un-card, so pinned in no test) enters Commander's removal row, its
opponents' side 0.358 to 0.512; Stet, Draconic Proofreader, which also crosses, is legal
nowhere. Decided by the coordinator under the owner's delegation (the digest's G86): a
one-shot's free option that needs a supply no input measures (Murk Strider's "you may put a
card an opponent owns from exile into that player's graveyard. If you do, return target
creature to its owner's hand"; Wasteland Strangler; Ulamog's Reclaimer; Nightshade
Assassin; Cultivator Colossus; Flash) reads its one use in full, as the slice built it
(Murk Strider 0.808 on Commander, not 0.566), by the reason that reads a repeating one once
in full. For the backlog: World Queller's opponents' side reads a creature type where its
text says a card type (0.137 understates it; before this slice); row DRAW L2j reads card
draw alone, takes a creature card in hand as measured and misses a token written as a
property (no card repeats wrongly today: the review scanned 216 free waits on 185 cards);
Kozilek's Return's and Ugin's Binding's graveyard sweeps are still left out of the total.
