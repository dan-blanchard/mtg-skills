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
(Lurking Spinecrawler); it holds, blocked, 3 cards whose wait is a give-up no ruling prices yet
(Giant Albatross's mana paid on a trigger, Ib Halfheart's sacrifice of the Goblin the trigger
names, Which of You Burns Brightest?'s {X}). DEATH L17c stays: its `blocked_by` names a
narrowing ("an artifact, enchantment, or token") this slice does not read. No number moves.

### Proof on the last code commit

The full dump of 09ab69cf against main's baseline (`09ab69cf/verdict-vs-main.txt`): "VERDICT:
TUNER-READ VALUES MOVED (scoring run needed): removal_row on 2 cards; theirs on 10 cards; yours
on 11 cards; need pages (Commander board): 314 in order, 319 in values, 0 needs on one side
only; need pages (Historic Brawl board): 167 in order, 171 in values, 0 needs on one side
only". The movers are exactly items 1 and 2's (27 cards: card draw 13, mana 3, removal theirs
10 and yours 11); lanes 0 cards; link facts on 41 cards, none loose; the table scan clean (43
rows, every recount equal to its stated count). Need pages (`table-b1-3/topn.py`): none of the
505 Commander needs and none of the 344 Historic Brawl needs changes in its top 10 or top 25;
on the three most changed pages (the death and leave needs of Super Shredder, Zenos yae Galvus
and Suki, Courageous Rescuer) ranks 1 to 12 are the same cards at the same values, the first
rank that differs being 1015, 1015 and 1045 (`09ab69cf/pages-most-changed.txt`). Item 3's
verdict against item 2: no number moved. The tables as the code has them: DRAW 13 rows (seven
blocked), MANA 9 (seven blocked), DEATH 19 (sixteen blocked), USES 2 (one blocked). CI's checks
(`ci-09ab69cf.txt`: ruff, the format check, ty, every suite under an empty HOME and cache) pass;
the standing checks pass (`standing-checks-09ab69cf.txt`: a/b PASS 40, c PASS).

### What it left (the backlog)

- Curse of Chaos and Gix, Yawgmoth Praetor give up a measured supply (a discard, 1 life) by a
  player who may be the controller: the record says so (`payment` / `action`) but writes no
  payment for that payer, so on the controller's share they keep the condition value
  (B1-3 fix round 1's (e)).
- The card itself exiled from a graveyard (20 cards; The Balrog of Moria 1.454 to 2.077 theirs
  on Commander, Sinister Concierge 0.612 to 0.874, Doombot Harbinger's card draw 0.404 to 0.577)
  is held as a give-up no input measures, by item 0's sort; the same exile in an activation
  cost is priced (the card's own exile, once).
- The card itself exiled and returned by the same ability (a blink: Obzedat, Teysa, Hikari,
  Cosima, Estrid's Invocation, Sentinel of the Pearl Trident) is held as the card itself given
  up, priced (no number moves).
- Phase types "exile two / five / eight cards from your graveyard" as one card (Aegis Sculptor,
  Kroxa and Kunoros, Emeritus of Ideation, Young Necromancer; Winter, Cynical Opportunist's
  "any number"): read as one, as G63 reads the same shape; no number moves.
- Facts the record reads wrong, no number: Clash of Elements (its target's owner decides; the
  record reads you), Priority Boarding (the revealed card's exile read as a permanent's),
  Arteeoh and Assault Suit (control of a permanent of yours given away, unread).
