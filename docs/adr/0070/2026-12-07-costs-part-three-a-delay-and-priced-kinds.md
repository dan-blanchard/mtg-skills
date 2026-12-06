## Amendment, 2026-12-07: costs, part three: a cost the card supplies itself is a delay, and the kinds other rulings price

Today a repeatable ability whose activation cost no board input measures carries a count-once
word: it reads one use at full value. The design `drafts/design-cost2.md` measured reading every
such cost at the one condition value (535 cards down 30%, 50 out of Commander's removal row), and
the owner decided against it for now. This slice builds only what that decision names: a cost the
card supplies itself read as a delay, and the kinds other rulings already price. Every other
unmeasured activation cost (an artifact, a tribe member, a token of a kind the card does not make,
a card of a kind from hand or graveyard, an X, taps of other permanents, energy the card does not
make) keeps its one use at full value; USES L30 and L60 stay. Proofs with the proof kit
(`~/mtg/tuner-work/cause-graph/impact/kit/`), outputs in `~/mtg/tuner-work/cause-graph/impact/costs-3/`.
Card texts are the repository's own lookups (`kit/card.sh`, `costs-3/texts-*.txt`); rules are
`rules-lookup` on the 2026-06-19 rules file (`costs-3/rules.txt`). The slice was rebased onto main
12e6b0d5 (baseline `kit/baselines/03478ecc…`) after its first build; the items' sections below
describe that first build, proved before the rebase against main 9681795b (`adf2be71…`), and "Fix
round 1" says which proofs are of which commits. Every number is Commander's unless a board is
named.

### The rulings (quoted from the rulings digest, `drafts/rulings-digest.md`)

- G85 (the owner's, 2026-12-07): "The flat condition value is NOT applied to every unmeasured
  activation cost now. (...) Decided: build only what follows from rulings already made and what
  the measurement shows is right: a cost a card supplies itself (its own counters, its own
  tokens, its own energy) reads as a DELAY, not a chance; kinds other rulings already price are
  priced by those rulings (a card exiled from the hand: G83; a creature given up: the
  creature-cost ruling; exert: G74; the card itself returned or given up: once, no condition).
  Every other unmeasured cost (an artifact, a tribe member, a token of a kind, a card of a kind
  from hand or graveyard, an X, taps of others) STAYS one use at full value until its supply is
  measured in the measurement stage (...). USES L30 stays."
- COST: "A cost is priced by supply where the board measures it, and is a condition where it
  does not, wherever the card writes it and whether the ability is one-shot or repeating."
- G54: "Giving up the card itself is always payable and is no condition".
- G74: "Exert's give-up is already priced by the number's exert reading (...): the slower attack
  rate is the cost".
- G81: "An option that exiles the card itself from a graveyard is a cost that goes off once, no
  condition."
- G83: "A card exiled from the hand as a cost is priced as a discard, by G63's reason (a card
  leaving the hand is paid from the spare cards the player holds, wherever it goes)."
- CREATURE-COST: the amendment "counting once is a ceiling; an optional creature cost is a
  cost" (a plain creature of yours given up is priced by your creature supply).
- G53: "A level, a station tier or "Solved" is a condition for now (...) Pricing it as a delay
  is left for later." (Not built here: a level is no supply the card's own trigger makes.)

The rules (`rules-lookup`): CR 107.14, "To pay {E}, a player removes one energy counter from
themselves"; CR 118.3, "A player can't pay a cost without having the necessary resources to pay
it fully"; CR 500.1, each phase "takes place every turn"; CR 302.6 (summoning sickness); CR
701.43a, "To exert a permanent, you choose to have it not untap during your next untap step";
CR 107.6, "The untap symbol in an activation cost means 'Untap this permanent.' A permanent
that's already untapped can't be untapped again to pay the cost."

### Item 1: a cost the card supplies itself is a delay

**The measurement** (`costs-3/census.py` on main, `census-main.jsonl`; `classify.py`,
`classify-main.txt`). Of 1,231 activated abilities on the whole bulk (35,454 cards) whose
activation cost gives up a payment the count-once whitelist does not measure, the card's own text
makes the same supply for 324 abilities on 300 cards: 153 abilities on 149 cards remove counters
of a kind from the card itself, 60 on 54 pay energy, 111 on 107 sacrifice a kind the card's own
tokens are (`classify.py`'s type match on the token's types). By what makes it: another activated
ability of the card, or the same one, 92 (Molten Hydra, Component Pouch, the Thallids' Saproling
sacrifices); the card's own entering 58; a step 38; your own cast 35; its own combat or an attack
20; landfall 9; another event or several at once 72 (a death, damage, a draw, evolve, life).

**What is built.** `deaths.own_refill` reads, for an activation cost leaf that removes counters of
a named kind from the card, pays energy, or sacrifices a filter the card's own tokens pass
(`reads.filter_admits` on each token's types), every instruction of the card that makes it, and
gives a `supplies.Refill` (what a use spends, what the card has of it as it arrives, what each
producing event gives, and the event) where each such instruction is a trigger the board already
rates: the card's own entering as it is cast from the hand (a start), a step of each of your turns
(CR 500.1), a land of yours entering (`Board.land_drop_on`), the card's own attack
(`Board.attack_rate`) or combat event (`Board.combat_rate`), your own cast of a group the card-draw
number measures (`reads.cast_trigger_breadth`; `cast_trigger` in `data/general_inputs.json`). The
whitelist prices such an activation leaf (`supplies.cost_blockers(activation=True)`; the record's
payment `measured`), the link carries the refill as its `counter_uses`, and the three numbers read
it through the machinery the counters a card enters with already use: `impact.refill_paid` pays a
use each time the expected supply reaches the cost (whole uses: a cost is paid in full or not, CR
118.3); `use_turns` holds the ability back, copy by copy, to the turn the refill first pays a use
(`impact.Wait`, `once_after` and `arrival_profiles` reading a wait per arrival); `counter_bound`
caps the uses by what the refill pays for while the card is out. No number is typed in: every rate
is the board's.

**Held, keeping main's one use** (listed in `classify-main.txt`): a producer that is an activated
ability (45 abilities), a trigger on an event the board does not rate (a death; damage, among
it Umezawa's Jitte's "Whenever equipped creature deals combat damage", to anything, which has no
combat rate, `_refill_event` reading none; a draw, evolve, life gained; "Whenever you attack",
a player's attack: Long-Range Sensor, fixed in a follow-up commit), a step of every player's turn
(Koma, Cosmos Serpent), a producer under a condition (Runaway Steam-Kin's "fewer than three",
Bottomless Vault's "if this land is tapped") or of an amount it does not fix (Ramos, Dragon
Engine; Aetherflux Conduit's mana spent), two producing events at once (Gwen Stacy), a supply two
abilities share (Aethertorch Renegade's four energy, Firemind's Research, Weather Maker), and a
cost of an X, "all" or "any number" (`supplies.OPEN_COUNTS`: Torture Chamber, Geistflame
Reservoir, Relic Amulet, the Bakus). A card with another unmeasured leaf beside its own supply
keeps that leaf's word.

**The movers** (main → the item, `costs-3/i1-94534710`, verdict `i1-verdict.txt`; Long-Range
Sensor back at main by the fix): 27 cards, 7 up, 19 down, 1 both (Kykar, Wind's Fury: its
mana up on Commander, down on limited and Brawl, its yours side down):

| card | value | limited | Brawl | Commander |
|---|---|---|---|---|
| Aether Theorist | cards | 0.136 | 0.163 → 0.164 | 0.135 |
| Aethergeode Miner | yours | 0.871 → 0.310 | 0.903 → 0.387 | 0.919 → 0.287 |
| Aethersquall Ancient | theirs | 0.720 → 0.123 | 0.896 → 0.226 | 3.580 → 0.742 |
| Aethersquall Ancient | yours | 0.940 → 0.160 | 1.265 → 0.319 | 1.986 → 0.412 |
| Aethertide Whale | yours | 0.594 → 0.563 | 0.736 | 0.826 |
| Brigone, Soldier of Meletis | cards | 0.545 → 0.255 | 0.654 → 0.318 | 0.541 → 0.236 |
| Drowner of Hope | yours | 0.002 | 0.004 | 0.005 |
| Dynavolt Tower | theirs | 0.671 → 0.265 | 0.544 → 0.236 | 0.731 → 0.500 |
| Dynavolt Tower | yours | 0.745 → 0.288 | 0.625 → 0.267 | 0.727 → 0.426 |
| Hearthcage Giant | yours | 0.047 | 0.063 | 0.098 |
| Heroes for Hire | cards | 0.288 | 0.365 → 0.434 | 0.396 → 0.522 |
| Ior Ruin Expedition | cards | 1.577 → 0.338 | 1.621 → 0.410 | 1.667 → 0.477 |
| Khalni Heart Expedition | mana | 7.018 → 0.978 | 8.285 → 1.399 | 9.808 → 1.873 |
| Knight-Captain of Eos | yours | 0.044 | 0.073 → 0.074 | 0.102 |
| Kykar, Wind's Fury | yours | 0.068 → 0.042 | 0.089 → 0.062 | 0.107 → 0.074 |
| Kykar, Wind's Fury | mana | 0.789 → 0.520 | 0.843 → 0.791 | 0.883 → 1.486 |
| Oyaminartok, Polar Werebear (not Commander-legal) | mana | 1.141 → 0.544 | 1.244 → 0.726 | 1.349 → 0.964 |
| Roil Cartographer | cards | 1.634 → 0.009 | 1.961 → 0.015 | 1.623 → 0.007 |
| Sai, Master Thopterist | cards | 0.476 → 0.041 | 0.738 → 0.084 | 0.668 → 0.056 |
| Savvy Hunter | cards | 0.737 → 0.118 | 0.832 → 0.205 | 0.856 → 0.154 |
| Serum Sovereign | cards | 0.599 → 0.522 | 1.094 → 0.942 | 1.084 → 0.884 |
| Serum-Core Chimera | theirs | 0.371 → 0.049 | 0.374 → 0.074 | 0.520 → 0.096 |
| Serum-Core Chimera | yours | 0.437 → 0.055 | 0.531 → 0.115 | 0.517 → 0.088 |
| Serum-Core Chimera | cards | 0.156 → 0.020 | 0.200 → 0.043 | 0.209 → 0.033 |
| Servant of the Conduit | mana | 0.661 → 1.743 | 0.690 → 1.807 | 0.713 → 1.838 |
| Shielded Aether Thief | cards | 0.545 → 0.000 | 0.654 → 0.000 | 0.541 → 0.000 |
| Soul Stair Expedition | cards | 1.673 → 0.357 | 1.658 → 0.501 | 1.692 → 0.545 |
| Synth Eradicator | theirs | 0.523 → 0.091 | 0.487 → 0.113 | 0.711 → 0.138 |
| Synth Eradicator | yours | 0.632 → 0.103 | 0.788 → 0.171 | 0.665 → 0.125 |
| Tempest Harvester | cards | 0.136 | 0.163 → 0.164 | 0.135 |
| Thalia's Geistcaller | yours | 0.078 → 0.022 | 0.097 → 0.032 | 0.106 → 0.035 |
| Thorn Thallid | theirs | 0.300 → 0.089 | 0.374 → 0.136 | 0.522 → 0.208 |
| Thorn Thallid | yours | 0.404 → 0.116 | 0.517 → 0.208 | 0.435 → 0.143 |
| Unstable Amulet | cards | 0.591 → 0.554 | 0.608 | 0.625 |

One line of each mover's text (the lookups, `texts-item1.txt`): the Expeditions (Ior Ruin, Soul
Stair, Khalni Heart): "Landfall — (...) you may put a quest counter on this enchantment. Remove
three quest counters from this enchantment and sacrifice it: (...)"; Thorn Thallid: "At the
beginning of your upkeep, put a spore counter on this creature. Remove three spore counters from
this creature: It deals 1 damage to any target."; Aethersquall Ancient: "At the beginning of your
upkeep, you get {E}{E}{E}. Pay eight {E}: Return all other creatures to their owners' hands.";
Roil Cartographer: "Landfall — (...) you get {E}. {T}, Pay six {E}: Draw three cards."; Synth
Eradicator: "Whenever this creature attacks, (...) You may get {E}{E} (...) {T}, Pay {E}{E}{E}:
This creature deals 3 damage to any target."; Aethergeode Miner: "Whenever this creature attacks,
you get {E}{E}. Pay {E}{E}: Exile this creature, then return it"; Shielded Aether Thief:
"Whenever this creature blocks, you get {E}. {T}, Pay {E}{E}{E}: Draw a card."; Savvy Hunter:
"Whenever this creature attacks or blocks, create a Food token. Sacrifice two Foods: Draw a
card."; Serum-Core Chimera: "Whenever you cast a noncreature spell, put an oil counter on this
creature. Remove three oil counters from this creature: Draw a card (...) this creature deals 3
damage to target creature or planeswalker."; Serum Sovereign: an oil counter on each noncreature
spell, "{U}, Remove an oil counter from this creature: Draw a card, then scry 2."; Brigone,
Soldier of Meletis: heroic "+1/+1 counter on Brigone. {T}, Remove a +1/+1 counter from Brigone:
Draw a card."; Dynavolt Tower: "Whenever you cast an instant or sorcery spell, you get {E}{E}. {T},
Pay {E}{E}{E}{E}{E}: This artifact deals 3 damage to any target."; Sai, Master Thopterist: a
Thopter on each artifact spell, "{1}{U}, Sacrifice two artifacts: Draw a card."; Kykar, Wind's
Fury: a Spirit on each noncreature spell, "Sacrifice a Spirit: Add {R}."; Thalia's Geistcaller: a
Spirit on each spell cast from your graveyard, "Sacrifice a Spirit: This creature gains
indestructible"; Oyaminartok: a Food on its combat damage to a player, "{U}, Sacrifice a Food:
(...)"; Servant of the Conduit: "When this creature enters, you get {E}{E}. {T}, Pay {E}: Add one
mana of any color."; Heroes for Hire: "When this enchantment enters, create three Treasure
tokens. Sacrifice a Treasure: Exile the top card of your library. You may play it this turn.";
Aether Theorist, Tempest Harvester, Unstable Amulet, Aethertide Whale: energy as they enter, a
tap or a return paid from it; Drowner of Hope, Hearthcage Giant, Knight-Captain of Eos: tokens
as they enter, a sacrifice of their kind.

**Hand values** (`costs-3/hand.py`, from the board's raw inputs): down: Ior Ruin Expedition
1.9001 cards a use × 0.2512 uses = 0.4772 (number 0.477); Soul Stair Expedition 1.9000 × 0.2866
= 0.5445 (0.545); Thorn Thallid, 0.2614 uses (its use rate binds, under the 0.3774 the refill
pays for, every third upkeep from the third while out: `paced` takes the smaller) × 0.794 a use =
0.208 (first written 0.5792 a use × 0.3774 uses = 0.2186, which agreed only by accident: the
verifier of fix round 1);
up: Servant of the Conduit, two uses a copy × 0.9189 (copies cast by the share of games reaching
their turn) = 1.8378 mana (1.838). Heroes for Hire (0.396 → 0.522) and Kykar on Commander (0.883 →
1.486) move by their own use rate, which stays under what their supply pays for (Heroes 2.50 uses,
Kykar 2.03 at its mana value 4, {1}{U}{R}{W}; first written 2.25, at 3): their up value is that rate's reading, not the supply's.

**Row crossings** (every one out; none in): Thorn Thallid ("Remove three spore counters (...) 1
damage to any target"), Synth Eradicator ("Pay {E}{E}{E}: 3 damage to any target") and Serum-Core
Chimera ("Remove three oil counters (...) 3 damage to target creature") leave the removal rows of
all three boards; Aethersquall Ancient ("Pay eight {E}: Return all other creatures") leaves
limited's. Three leave Commander's removal row, under the brief's stop line of five. No wipe row
moves. Lanes: none.

**A fix found working the movers by hand** (commit 9381c183): "Whenever you attack a player, put a
charge counter on this artifact." (Long-Range Sensor) watches no object, a player's attack, and was
read at the card's own attack rate; the read now takes only the card's own attack (the trigger
watches the card itself), and Long-Range Sensor is back at main's 0.826 cards.


### Item 2: a cost on the card itself that is always payable

**The measurement** (`census-main.jsonl`): the card itself returned to its owner's hand as an
activation cost, 16 abilities on 16 cards (Shigeki, Jukai Visionary; Grinning Ignus; Ovinomancer;
Recurring Nightmare; Chthonian Nightmare; Maze's End; Gossamer Chains ...); exert as an activation
cost, 8 abilities on 8 cards (Angel of Condemnation, Fervent Paincaster, Oasis Ritualist, Hope
Tender, Pride Sovereign, Steward of Solidarity, Basri, Tomorrow's Champion, Arena of Glory); an
effect as a cost, 51 abilities (a counter put on the card itself among them: Wall of Roots,
Mazemind Tome); the untap symbol and other leaves, 100.

**(a) The card itself returned to its owner's hand** is priced as its sacrifice or exile in a cost
is: the whitelist prices it (`supplies.cost_blockers`) and the cost leaf joins the card's own
removals (`reads._SELF_REMOVALS`), so the ability does not repeat and goes off once (G54: "always
payable and is no condition"; G81's reason: "a cost that goes off once"). The brief expected no
number to move; three do, each up, because main read the count-once ceiling (the smaller of one
use and the repeating reading) and an ability that ends its card reads its one use, as a cost that
sacrifices the card already does on main: Ovinomancer ("{T}, Return this creature to its owner's
hand: Destroy target creature.") 0.526 → 0.573 (its one use, timed: the probe's `once` 0.5726 on
main itself); Chthonian Nightmare and Recurring Nightmare move on Brawl's yours side only (`table-i2.md`):

| card | value | limited | Brawl | Commander |
|---|---|---|---|---|
| Angel of Condemnation | theirs | 0.253 → 0.126 | 0.359 → 0.179 | 0.492 → 0.246 |
| Angel of Condemnation | yours | 0.285 → 0.143 | 0.545 → 0.272 | 0.495 → 0.248 |
| Chthonian Nightmare | yours | 0.830 | 0.834 → 0.853 | 0.877 |
| Fervent Paincaster | theirs | 0.178 → 0.089 | 0.242 → 0.121 | 0.363 → 0.193 |
| Fervent Paincaster | yours | 0.236 → 0.118 | 0.388 → 0.195 | 0.267 → 0.133 |
| Ovinomancer | theirs | 0.379 → 0.474 | 0.397 → 0.602 | 0.526 → 0.573 |
| Ovinomancer | yours | 1.273 → 1.355 | 1.502 → 1.534 | 1.440 → 1.527 |
| Recurring Nightmare (not Commander-legal) | yours | 0.806 | 0.791 → 0.835 | 0.869 |

The lanes move on one card: Ovinomancer is no repeatable token maker (`card_reads.
makes_tokens_repeatedly`: its Sheep token comes once, as the ability ends the card's stay).
Whether the ceiling reaches a use that ends its card is the backlog's open question (f2) (ii).

**(b) Exert as an activation cost** is the untap it skips (CR 701.43a): the whitelist prices it,
the link says `untapped_by` `exerted` (`deaths.EXERTED`), and the number divides the tap ability's
turns by `impact.EXERT_EVERY` (2, the halving the exert attack rate already reads,
`Board.combat_rate("exerted")`, now named once): G74's "the slower attack rate is the cost", read
for a tap ability as its rate halved. Removal links now take `untapped_by` from every ability that
has one (they took it only from a card that doesn't untap). Movers: Angel of Condemnation ("{2}{W},
{T}, Exert this creature: Exile another target creature until this creature leaves the
battlefield.") 0.492 → 0.246 (hand: main's repeating reading 0.4922 over 0.4955 uses, 0.9934 a
use; halved, 0.2477 uses: 0.2461), out of Commander's and limited's removal rows; Fervent
Paincaster ("{T}, Exert this creature: It deals 1 damage to target creature.") 0.363 → 0.193
(hand: 0.7165 a use, 0.5383 / 2 = 0.2691 uses: 0.1928), out of limited's and Brawl's rows. The
other six exert cards (Oasis Ritualist, Arena of Glory, Hope Tender, Pride Sovereign, Steward of
Solidarity, Basri) do not move on any board.

**(c) Held at main's reading**, no ruling pricing them: a counter put on the card itself as the
cost (Wall of Roots, "Put a -0/-1 counter on this creature: Add {G}. Activate only once each
turn.", its toughness bounding the uses: 0.919 mana; Mazemind Tome, "When there are four or more
page counters on this artifact, exile it", four uses at most: 0.833 cards) and the untap symbol on
itself (Hateflayer, "{2}{R}, {Q}: ...", which asks it be tapped first, CR 107.6: 0.480).

### Item 3: costs other rulings already price by a measured supply

**The measurement** (`census-main.jsonl`): a card exiled from the hand as an activation cost with
no type narrower than a card, 3 abilities on 3 cards (Cadaverous Bloom, Holistic Wisdom,
Sovereign's Realm); a plain creature of yours exiled, 4 abilities on 4 cards (Food Chain, City of
Shadows, The Soul Stone, Altar of Bhaal); Zombie Assassin's "Exile two cards from your graveyard
and this creature", one card.

**What is built.** `supplies.activation_spend` is `cost_spend` for an activation cost's leaf, and a
card exiled from your hand (`supplies.exiles_from_your_hand`) is a discard's payment from the spare
cards held (G83, by G63's reason); the record's activation payments, the whitelist
(`cost_blockers(activation=True)`) and the mana family's spends (`cost_spends`) read it, and
`cost_spend` itself, which what resolves reads, is left alone. A plain creature of yours exiled from
the battlefield as the cost (`supplies.exiles_your_creature`: a creature you control, no type or
quality narrower) is a creature given up (the creature-cost ruling): the whitelist prices it and
`deaths.creatures_sacrificed`, the one owner of an activation cost's creatures, counts it, so the
link is capped by your creatures (and the mana number feeds it half the arriving creatures, as it
does a sacrifice for mana).

**The mover**: one card. Cadaverous Bloom ("Exile a card from your hand: Add {B}{B} or {G}{G}.")
mana 1.337 / 1.535 / 1.667 → 1.988 / 2.678 / 3.280 (limited / Brawl / Commander), up: repeating,
capped by the spare cards over the turns it is out (hand, `hand.py`: a mana rock's stay, mana value
5, 1.6400 spare cards, two mana each: 3.2799). Food Chain and City of Shadows keep the word their
amount counted off the exiled creature gives ("an amount counted off the board": 0.869 mana for
Food Chain), Holistic Wisdom its condition; The Soul Stone and Altar of Bhaal do not move. No row
crossing.

**Held**: Zombie Assassin. Phase writes "and this creature" as a third graveyard card of no kind
(an `Exile` from `Graveyard` with an empty filter), so neither the graveyard supply (it is the card
itself) nor the card's own exile reads it; a correction row keyed on that structure, with its
retirement canary, is a slice of its own: 0.452 theirs on Commander, main's.

### The proof on the last code commit (afa35341)

`costs-3/final-afa35341/` (the full kit dump, need pages included), verdict against main's
baseline `costs-3/final-verdict.txt`. The simplify pass (afa35341: `own_refill` read once a tree,
`refill_paid` cached, one shared hand filter read) moved no cell (`kit/cmp.py pool` against the
item-3 dump: 0 of 744,534). Over the three items, 33 cards move (11 up, 21 down, Kykar both;
`final-movers.txt`); link facts differ on 74 cards; lanes on one (Ovinomancer, item 2 (a)); the
table scan is clean (46 rows, every recount equal to its stated count, 0 loose links). The removal
rows lose four cards on Commander (Thorn Thallid, Synth Eradicator, Serum-Core Chimera, Angel of
Condemnation), six on limited (those four, Aethersquall Ancient, Fervent Paincaster) and four on
Brawl (Thorn Thallid, Synth Eradicator, Serum-Core Chimera, Fervent Paincaster); no card joins a
row, and no wipe row moves. The need pages change in order on 311 Commander and 185 Historic Brawl
pages, none in its top 25 (`final-topn-commander.txt`, `final-topn-brawl.txt`). The kit's line:
"VERDICT: TUNER-READ VALUES MOVED (scoring run needed): removal_row on 6 cards; theirs on 8 cards;
yours on 17 cards; lanes on 1 cards; need pages (Commander board): 311 in order, 316 in values, 0
needs on one side only; need pages (Historic Brawl board): 185 in order, 189 in values, 0 needs on
one side only". CI's checks (`costs-3/ci-afa35341.txt`) and the standing checks
(`costs-3/standing-checks-afa35341.txt`: a/b PASS 40, c PASS) pass on afa35341.

The tables are unchanged (after the rebase onto 12e6b0d5): DRAW 18 rows (sixteen blocked), MANA
8 (seven blocked), DEATH 19 (sixteen blocked), USES 2 (one blocked).

### Left, and the questions handed back

- Ovinomancer (item 2 (a)) rises, 0.526 → 0.573, where the brief expected no move: an ability that
  ends its card reads its one use, as a cost that sacrifices the card does on main, not the
  count-once ceiling's smaller value. Whether the ceiling reaches such a use is the backlog's open
  (f2) (ii); the build reads G81's "goes off once" as the one use.
- Exert as an activation cost reads p / (1 + p) since fix round 1 (G88); the exert ATTACK
  reading still halves (`EXERT_EVERY`): the backlog (f4) (v), to be measured.
- Energy is refilled from the card's own production alone, as G85 names it (G90, which held
  it for fix round 1, is withdrawn by the owner): the deck's own energy and tokens, which other
  cards feed too (CR 107.14: "a player removes one energy counter from themselves"; CR 701.21a),
  are for the measurement stage, read per deck. The energy precons' swaps change with the slice
  (scoring run N134), and the owner accepted it.
- The token count (`bodies`) reads no cost, so no refill: Thallid ("Remove three spore counters:
  Create a 1/1 green Saproling") reads 1.014 tokens on Commander where the refill would give 0.436,
  Zektar Shrine Expedition 0.877 against 0.251 (the review's figures): tuner-read when built.
- A start supply's uses are counted on the turn they are paid, not the turns they can be spent:
  as first built, Servant of the Conduit's two energy read 1.838 mana against 1.305 timed (the
  review's), as the counters a card enters with are read (`impact.counter_bound`).
- An exerting tap ability reads p / (1 + p) of its turns (G88, p the plain tap's rate); the exact
  chain from the turn it arrives, untapped then, reads 7.5% to 11% more uses (the verifier's
  `probe_exact.txt`: Angel of Condemnation about 0.409 on Commander, under its 0.43 line).
- The rest of what is held is the backlog's (f4).

### Fix round 1 (after the independent review, `drafts/review-costs-3.md`, and the scoring run N134)

The coordinator rebased the slice onto main 12e6b0d5; the first build's commits are 3f510020 (item
1), 84cc9550 (item 2), fc9f386e (the "whenever you attack" fix), 30c65cc0 (item 3), 60b5fc04 (the
simplify pass) and 5585e514 (its docs). The sections above describe that first build: their
proofs were made before the rebase, against main 9681795b (baseline `adf2be71…`): `i1-94534710`,
`i2a-fc029be3`, `i3-6bfabfef`, `final-afa35341`; the coordinator's dump of the rebased head
(`review-costs-3/5585e514/`) gives the same 33 movers and the same cells, against main 12e6b0d5's
baseline `kit/baselines/03478ecc…`. The round's proofs, each against the commit before it:
`f1-82b079f5` (against 5585e514), `f2-7f85b37e`, `f3-7755c4f1`, `f0-715f8000`, and the full dump
`final-f20baae6` (against main's baseline). Four rulings settle what the first build left open
(the rulings digest, quoted in a line each):

- G87: "An activation cost that returns the card itself to its owner's hand reads one use, as a
  sacrifice of the card itself does." (Ovinomancer 0.526 to 0.573 stands.)
- G88 (revised): "Exert as an activation cost is a skipped untap: the ability cannot be used on
  its controller's turn after a use. (...) With p the plain tap ability's use rate a turn, the
  exerted one reads p over (1 + p)".
- G89: "The self-supplied delay applies only where the cost names the kind of token the card
  itself makes, not a card type."
- G90: "Energy is not a supply a card has to itself: an energy cost keeps one use at full value,
  as G85 keeps every shared supply." Energy counters are the player's, one pool every energy card
  of the deck feeds; the scoring run N134 read the two energy precons as short of removal on the
  first build's delayed energy cards.

**Item 0 (G90; commit 715f8000, made after items 1 to 3 since the round's order came later; the
branch is not rebased again; WITHDRAWN by the owner after the round, undone by fix round 2's item
1).** Three more energy cards lost a refill that moved no number (Aether Hub, Shipwreck Moray,
Solar Transformer). `deaths.own_refill` reads a card's own counters and own tokens
only; every energy cost keeps its count-once word. Eleven cards go back, each equal to main's
baseline in every cell (`f0-verdict.txt`, `table-f0.md`): Aethersquall Ancient (theirs 0.742 → 3.580
on Commander), Synth Eradicator (0.220 → 0.711), Dynavolt Tower, Roil Cartographer (cards 0.007 →
1.623), Servant of the Conduit (mana 1.838 → 0.713), Shielded Aether Thief, Aethergeode Miner,
Aether Theorist, Tempest Harvester, Unstable Amulet, Aethertide Whale. Aethertorch Renegade's hold
is now energy's. Back in the removal rows: Aethersquall Ancient (limited), Synth Eradicator
(limited, Commander; it was never out of Brawl's after item 1).

**Item 1 (commit 82b079f5): the refill reads haste and blocks.** `impact.refill_paid` read the
card's own combat only from the turn after it arrives; it now reads the arrival turn as a link of
that combat does, through the shared `impact.sick_wait` over `deaths.summoning_sick` of the
producing trigger (`supplies.Refill.sick`): in full where it does not wait (haste, CR 702.10b; a
block alone, CR 302.6), at its block's share where a block sets it off too, none for an attack
alone. Its one mover was an energy card (Synth Eradicator 0.138 → 0.220, `f1-verdict.txt`), which
item 0 then put back at main's; no counter or token card of today's bulk moves (Savvy Hunter,
Spincrusher, Kellogg: equal in every cell), and the reading is proved by its machinery test.

**Item 2 (commits 7f85b37e and f20baae6): exert is a skipped untap (G88).** `impact.skipped_untap`
reads an exerting tap ability's rate p a turn as p / (1 + p) (p here the ability's own use kind,
`other_cost_tap` for Fervent Paincaster: fix round 2 makes it the plain tap's) (`use_turns`, each turn's rate; the
exert attack reading keeps its halving, `EXERT_EVERY`). Hand (`costs-3/hand3.py`, each turn's use
rate from the board's table, the worth of one repeating use taken flat from the first build):

| card | limited | Brawl | Commander | rows |
|---|---|---|---|---|
| Angel of Condemnation | 0.126 → 0.200 (hand 0.2005) | 0.179 → 0.275 (0.2753) | 0.246 → 0.377 (0.3769) | back in limited's; in Brawl's throughout; out of Commander's (main 0.492) |
| Fervent Paincaster | 0.089 → 0.138 (0.1372) | 0.121 → 0.187 (0.1869) | 0.193 → 0.298 (0.2976) | back in Brawl's; out of limited's (main 0.178); never in Commander's |

The first commit multiplied the use rate by a boast's attack factor before the turn's weight,
which moved six other cards in their last bits (Ancient Hellkite, Hagi Mob, Forgestoker Dragon,
Broadside Bombardiers, Tuskeri Firewalker, Usher of the Fallen); f20baae6 keeps main's product
order, and they are equal to main again.

**Item 3 (commit 7755c4f1): a kind of token, not a card type (G89).** A sacrifice is refilled only
where every arm of its filter names a subtype. Sai, Master Thopterist goes back to main's (cards
0.056 → 0.668 on Commander); twelve more lose a refill that moved no number (Breya's
Apprentice, Breya, Etherium Shaper, Hungering Puppetbeast, Junk Jet, Junkyard Genius, L'Rell,
Fierce Visionary, Pia and Kiran Nalaar, Pia Nalaar, Prosperity Tycoon, Skullport Merchant,
Stone-Giant of High Pass, The Crafter: each sacrifice "an artifact", "another artifact" or "another
creature or artifact").

**Item 4 (commit 8ae6daa6): an Equipment's carried combat makes no refill.** `_refill_event` reads
only the card's own combat; a carried one (the creature's combat only while attached, G51, G73) is
held. No card of today's bulk has the shape; a machinery test on Sword of Fire and Ice.

**What remains of item 1's delay** (counters and tokens): fifteen movers, Brigone, Soldier of
Meletis; Drowner of Hope; Hearthcage Giant; Heroes for Hire; Ior Ruin Expedition; Khalni Heart
Expedition; Knight-Captain of Eos; Kykar, Wind's Fury; Oyaminartok, Polar Werebear; Savvy Hunter;
Serum Sovereign; Serum-Core Chimera; Soul Stair Expedition; Thalia's Geistcaller; Thorn Thallid,
each as in item 1's table. Row crossings left from item 1: Thorn Thallid and Serum-Core Chimera,
out of the removal rows of all three boards.

**The proof on the last code commit (f20baae6)**: `final-f20baae6/`, the full kit dump, verdict
`final2-verdict.txt` against main 12e6b0d5's baseline. Over the slice, 21 cards move (8 up, 12 down,
Kykar both; `final2-movers.txt`): item 1's fifteen counter and token cards, item 2's five
(Ovinomancer, Angel of Condemnation, Fervent Paincaster, Chthonian Nightmare, Recurring
Nightmare), item 3's Cadaverous Bloom. Removal rows: Commander loses Thorn Thallid, Serum-Core
Chimera and Angel of Condemnation; limited Thorn Thallid, Serum-Core Chimera and Fervent
Paincaster; Brawl Thorn Thallid and Serum-Core Chimera; none joins, no wipe row moves. Lanes: one
card (Ovinomancer). Need pages: 311 Commander and 185 Historic Brawl pages change in order, none in
its top 10 or top 25 (`final2-topn-*.txt`). Table scan clean, 47 rows. The kit's line: "VERDICT:
TUNER-READ VALUES MOVED (scoring run needed): removal_row on 4 cards; theirs on 5 cards; yours on
12 cards; lanes on 1 cards; need pages (Commander board): 311 in order, 316 in values, 0 needs on
one side only; need pages (Historic Brawl board): 185 in order, 189 in values, 0 needs on one side
only". CI's checks (`ci-f20baae6.txt`) and the standing checks (`standing-checks-f20baae6.txt`:
a/b PASS 40, c PASS) pass on f20baae6.

### Fix round 2 (the owner withdraws G90; the verifier of fix round 1, `drafts/verify-costs-3-fix1.md`)

What happened, in order. The first build read a card's own counters, tokens and energy as a
delay, as G85 says: "a cost a card supplies itself (its own counters, its own tokens, its own
energy) reads as a DELAY, not a chance". Fix round 1 built G90 (item 0), which held every energy
cost at main's one use. The owner was then shown that G90 reversed one of G85's named examples,
that its reason reaches tokens too (CR 107.14; CR 701.21a), and the swap changes of scoring run
N134 in the two energy precons, and withdrew it: "All three, as first ruled" (the rulings digest,
"G90 IS WITHDRAWN"). Round 2 restores the energy delay; the energy precons' swap changes are
accepted, and the deck's own energy and tokens, read per deck, are for the measurement stage
(backlog (f4) (vii)).

**Item 1 (commit 7c4141c5): energy is refilled again.** Item 0 is undone by structure
(`deaths._refill_spent` reads an energy payment again, `_gives_energy`), with fix round 1's items
1, 3 and 4 applying to it. The eleven energy cards equal, cell for cell on the three boards, what
they read after round 1's items 1 to 3 and before item 0 (`f3-7755c4f1` against
`final-r2-f1de06dc`: no cell differs): Aethersquall Ancient 0.742 theirs on Commander (limited
0.123, out of limited's removal row again), Synth Eradicator 0.149 / 0.174 / 0.220 with haste
(the uses its own energy pays for, 0.2735 / 0.4185 / 0.3394 on limited / Brawl / Commander, are
more than its use rate gives from the turn the energy first pays a use: 0.1776 / 0.2881 / 0.2263
uses, at 0.836 / 0.603 / 0.973 a use = 0.1485 / 0.1737 / 0.2203, the verifier of fix round 2,
`verify-costs-3-fix2/mine/hand_energy.py`; `hand2.py`'s 0.1455 / 0.1703 / 0.2150 took the
energy's uses at a flat worth, which is not what binds: out of limited's and Commander's rows,
in Brawl's),
Dynavolt Tower, Roil Cartographer, Servant of the Conduit, Shielded Aether Thief, Aethergeode Miner,
Aether Theorist, Tempest Harvester, Unstable Amulet, Aethertide Whale. Aethertorch Renegade's hold
(two abilities share its energy) is back.

**Item 2 (commit e9a5221b): exert's p is the plain tap's rate ("G88, which rate").**
`deaths.ability_use_kind` counted an Exert leaf as another cost, so Fervent Paincaster's exerting
tap read the other-cost rate (0.2957 a turn) and the skipped untap was priced twice; the exert is
now left out when the use kind is chosen, so p is the plain tap's rate (a creature's
`tap_creature`, 0.4076), then p / (1 + p). Fervent Paincaster 0.138 / 0.187 / 0.298 → 0.1745 /
0.2373 / 0.3777 theirs (limited / Brawl / Commander; hand 0.1741 / 0.2372 / 0.3776, `hand3.py`:
0.4271 / 0.6126 / 0.5271 uses at 0.4086 / 0.3872 / 0.7164 a use), back in limited's removal row
(line 0.16) and in Brawl's, never in Commander's (0.43). Angel of Condemnation (a mana cost, the
grid) and Oasis Ritualist do not move; Hope Tender, Arena of Glory, Pride Sovereign and Basri pay
mana too. The token count reads no skipped untap, so `bodies` keeps the exert as a cost
(`ability_use_kind(exert_is_cost=True)`): Steward of Solidarity stays at 0.569 tokens on Commander
(what it should read: backlog (f4) (v)).

**Item 3 (commit f1de06dc): the block share's test.** A refill on "attacks or blocks" that waits
out summoning sickness pays at its block's share of the round's rate on the arrival turn; a test
now fails when that share is dropped (the verifier's finding 4).

**The proof on the last code commit (e9a5221b; f1de06dc adds only a test)**: `final-r2-f1de06dc/`,
the full kit dump, verdict `final3-verdict.txt` against main 12e6b0d5's baseline (`03478ecc…`). 32
cards move (11 up, 19 down, 2 both; `final3-movers.txt`). Removal rows, every answer that differs
from main: Commander loses Thorn Thallid, Serum-Core Chimera, Synth Eradicator and Angel of
Condemnation; limited loses Thorn Thallid, Serum-Core Chimera, Synth Eradicator and Aethersquall
Ancient; Brawl loses Thorn Thallid and Serum-Core Chimera; none joins; no wipe row moves. Lanes:
one card (Ovinomancer). Need pages: 311 Commander and 185 Historic Brawl pages change in order,
none in its top 10 or top 25 (`final3-topn-*.txt`). Table scan clean, 47 rows: DRAW 18 rows
(sixteen blocked), MANA 8 (seven blocked), DEATH 19 (sixteen blocked), USES 2 (one blocked). The
kit's line: "VERDICT: TUNER-READ VALUES MOVED (scoring run needed): removal_row on 5 cards; theirs
on 8 cards; yours on 17 cards; lanes on 1 cards; need pages (Commander board): 311 in order, 316 in
values, 0 needs on one side only; need pages (Historic Brawl board): 185 in order, 189 in values, 0
needs on one side only". CI's checks (`ci-f1de06dc.txt`) and the standing checks
(`standing-checks-f1de06dc.txt`) pass on f1de06dc.

The coordinator rebased the slice onto main 439dc6be (record fixes, part three; the rebase
conflicted only in `legacy.py`'s docstring, both paragraphs kept): round 2's commits are 34bc1874,
4f80d179, cbefc87b, 6bb34781. The dump of 6bb34781 against main 439dc6be's baseline
(`kit/baselines/e581a23f783786340b276e5732c76bd8df5c17cd`; `verify-costs-3-fix2/6bb34781/`,
`verdict-coordinator.txt`) gives the same 32 movers with the same cells, the same link facts (61
cards) and the same row answers; lanes on Ovinomancer alone; the scan clean at 40 rows. The
tables as the code has them now: DRAW 18 rows (sixteen blocked), MANA 6 (five blocked), DEATH 14
(eleven blocked), USES 2 (one blocked).

### What the verification of fix round 2 left (2026-12-07)

The independent verifier (`~/mtg/tuner-work/cause-graph/drafts/verify-costs-3-fix2.md`) found no
code problem: the energy refill is item 0 reversed by structure (`PayEnergy` / `GainEnergy`), the
eleven energy cards equal their state before item 0 in every cell, Fervent Paincaster's hand
value equals the code's and its removal-row answers equal main's on every board, each of four
mutations fails named tests, and the rebase changed no mover. Its hand values for Aethersquall
Ancient (the first payment three upkeeps after it arrives; its use rate binds), Roil Cartographer
and Synth Eradicator equal the code's. Three text corrections, made above and in the test's
comment: Synth Eradicator's hand value (the use rate binds, not the energy's uses), the rebase's
account, a broken table.
