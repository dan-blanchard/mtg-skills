# An X at a planeswalker, a permanent that leaves and comes back, small carriers, and creatures that fight as they arrive

Built on the owner's rule that a word is no answer: an effect beside a counted one has its figure, or is named by who counts it.

## 1. Damage of X, or of a counted size, at a planeswalker

"X damage to any target" had a figure for the creature it kills and a word for the planeswalker. The damage is now asked of
`data/loyalty_in_decks.json` turn by turn, as a printed number is (`noncreature_impact._dealt_on`):

- an X paid in mana: what the lands of that turn leave past the cost's other mana, over its `{X}` (`how_many.x_paid`), the same
  reading that sizes counters and bodies. HIGH for a turn whose mana other spells want;
- an X a planeswalker pays in loyalty: at most what it is printed with. HIGH;
- a count: at its levels of that turn and no longer at its mean alone, for the share of planeswalkers is no straight line in the
  damage (`how_many.use_levels`). Thirteen cards of limited's pool that had a figure, fifty of all cards, move by .0007 at most;
- the mana value of a card the same line has just returned (`DeathLink.amount_at`, `deaths._walker_size`), at the two whole
  numbers round its mean: no file holds its levels. LOW, about half on Pyretic Rebirth, and the words beside the figure say so;
- a printed part beside either ("X plus 2", "2 plus the number of Mounts and Vehicles you control").

| card | hand (limited) | code | before |
|---|---|---|---|
| Choco-Comet | .0052 | .0052 | a word |
| Torch Breath | .0073 | .0074 | a word |
| Crackle with Power | .0075 | .0075 | a word |
| Crater's Claws | .7 x .0068 + .3 x .0088 = .0075 | .0075 | a word |
| Road Rage | between .0001 (2 damage) and .0024 (3) | .0017 | a word |

(Road Rage's figure is the card's own row, the sets it is played in; the average deck of all sets gives .0013.)

STAYS A WORD: "that much" of an event nobody counts (Sawblade Skinripper, Yotia Declares War, All Will Be One), an X paid in cards
(collect evidence), Caves, the spells of a turn, the life you gained.

## 2. A permanent that leaves and comes back

How often a permanent of yours re-enters is counted, and its worth is learned (`re-entered`). Its exile and its return are the two
halves of that one event, so the kind names both (`learned_lines.json`, `reads`), on its own line alone. No figure moves.

Another card's return beside it stays open: The True Scriptures puts every graveyard's creatures onto the battlefield and then
itself; only its own return is the event. The learned event is one of yours: what the same line does to an opponent's permanent
(a tempo nobody counts) or to a noncreature one of yours (Don & Leo's artifact) keeps its word on the sheet.

One card's exile gives back only what was yours: Unyielding Gatekeeper ("If you controlled it, return it to the battlefield
tapped. Otherwise, its controller creates a 2/2"). The return's own condition says so (`DeathLink.back_if_yours`), so an
opponent's permanent is removed for good (`deaths.kept_by_you`): .80 creatures a copy seen on limited, by hand .873 turn-ups with
an opponent's creature to aim at on .915 of them. Aimed at your own it is the event it was. No other card of the pool has it.

## 3. A token's own keywords

"Create a 4/4 Dragon creature token. It has flying, lifelink": the token's body reads every keyword the next sentence gives it,
where that body has a figure (`families._taught_is_read`), so nothing is left to answer on Dragonbroods' Relic. This stood already;
a test pins it. Haste is no part of a body's figure and stays open. No figure moves.

## 4. Three zeros that are right

"The card's own end", "the cleanup of the card's own tokens" and "the creature its own ability put there goes again" are on the
closed list, or are a number's own zero, already: nothing of yours is lost beside what is counted. They answer for the move alone.
What comes with it does not become a zero: a Plan's payoff ("When you do, it deals 7 damage divided as you choose": Death to Our
Enemies, Claim the Kingdom, Construct a Cosmic Cube) is read by nobody and its line stays open.

## 5. A creature that fights as it arrives

Two counts agree on six creatures (ruling G780 (4)): of yours, so many more die outside combat on the turn it is cast than on a cast
of another creature of its set and cost. That is a loss of its own beside the kill, in the slot a spell's fight already has.

| card | its shape | lost a cast | casts a copy seen | hand (limited) | code |
|---|---|---|---|---|---|
| Affectionate Indrik | 4/4, always | .139 | .605 | .0841 | .0841 |
| Kraul Harpooner | 3/2, a creature with flying | .104 | .8735 | .0908 | .0908 |
| Agatha's Champion | 4/4, if bargained | .095 | .7441 | .0707 | .0707 |
| Kogla and Yidaro | 7/7, one mode of two | .037 | .605 | .0224 | .0224 |
| Wolverine, Fierce Fighter | 3/5, always | .030 | .7953 | .0239 | .0239 |
| Hivespine Wolverine | 5/4, a token, one mode of three | .009 | .7441 | .0067 | .0067 |

- A cell is one card's count, so it serves that card's shape alone: the printed body, what the ability gives it, the condition, the
  modes, whom it may fight (`data/own_fighter.json`, `arrivals`; `fight_impact._arrival`). Pheres-Band Brawler and Mind Meanderer,
  4/4s for six that always fight, read the first cell on Brawl and Commander, carried. Every other arriving fighter keeps its word.
- The cell is a cast's whether the creature fought or not. So a share for the mode, the flyer or the bargain is never taken again,
  and Agatha's Champion is read over all its casts, not over those that pay the bargain.
- A fight that may take any creature (Wolverine, Hivespine Wolverine) keeps "aimed at your own" beside the loss.
- Invasion of Muraganda makes another creature of yours fight: .009 a cast, counted once: stated, LOW.
- Deaths in combat that turn are on neither side: HIGH for Affectionate Indrik, LOW for the two with haste.
- A later fight by an ability (Abomination, Terrifying Titan; Faunsbane Troll) keeps its word: two counts of it differ.

## 6. A creature card back for one turn

Two cards put a creature card back for one turn from a place no view held: Emperor of Bones the card its other line exiled out of
a graveyard, Come Back Wrong the creature it has just killed. Both had a word. They are read as a made body of one turn is
(row BC.2): half a round of the turn's rent with haste, for it attacks (CR 302.6) and is gone before it could block; nothing
without haste (rows W8.1 and W8.2 of `data/quick_pass.json`, `arrivals_impact.one_turn_return`). All of it is stated.

| card | arrivals a copy seen, hand (limited) | code | worth, hand | code |
|---|---|---|---|---|
| Emperor of Bones | .82 adapts, a creature card in either graveyard .18 on turn 3, .72 on 5, .98 on 8 = .57 | .55 | 1.08 points | 1.04 |
| Come Back Wrong | a kill of a creature that is a card (CR 111.6: a token is none) = .70 | .70 | 0 | 0 |

- Emperor's haste had .62 life points of its own: it is that one attack, so it is no longer counted beside it.
- Come Back Wrong's zero is a reading, not a gap: the body is no longer owed.
- HIGH: Emperor's exile needs a combat first, and an attack may be blocked. LOW: you exile the best creature, and may have
  exiled it turns before; what a returned creature does as it enters or dies is read for neither.

**Every other creature put for one turn has the same reading** (rows AB.8 and AB.9, a whole round before, with haste or without):
half a round where it can attack or block that turn, nothing where it can do neither. It can where

- haste reaches it: from the put itself (Whip of Erebos), from another sentence of the same ability (Push the Limit, Anzrag's
  Rampage), or from a static that is always on (Purphoros, Bronze-Blooded); unearth gives it (CR 702.84a);
- it arrives attacking (CR 508.4: Arthur, Marigold Knight);
- an instant puts it: it may block on their turn, haste or none (CR 509.1a: Wake the Dead).

The haste's own life points are that one attack, so they are no longer beside it; a haste for all your creatures keeps its own
(Purphoros). 93 of the 106 cards of the two rows move: 89 to half, Puppeteer Clique and Priest of Fell Rites in the part that is a
one-turn put, two to nothing. Limited, points a copy seen:

| card | before | after | | card | before | after |
|---|---|---|---|---|---|---|
| Random Encounter | 5.31 | 2.66 | | Swift Warkite | 1.87 (haste .47 life) | .94 (0) |
| Push // Pull | 3.85 (haste .59 life) | 1.92 (0) | | Whip of Erebos | 1.03 | .51 |
| Sneak Attack | 2.56 | 1.28 | | Molten Gatekeeper | .99 | .50 |
| Coalstoke Gearhulk | 2.47 | 1.23 | | Footsteps of the Goryo | 2.42 | 0 |
| Terminal Velocity | 2.41 | 1.21 | | Kavaron Consumed | 2.47 | 0 |

- Footsteps of the Goryo gives no haste and goes at the end step of your own turn: it neither attacks nor blocks. A reading.
- Kavaron Consumed does give haste ("perpetually"), and phase does not read that word: its zero is a gap, and the line stays open.
- LOW: what the creature does as it enters, attacks or dies is not read, nor a creature sacrificed for value before it goes.
- NOT CHANGED: a card cast from the graveyard for one turn (blitz: Tenacious Underdog) still reads a whole round. HIGH.

## 7. The X a card is cast with

Three readings gave the X three too low: they took the turn's mana less the PRINTED value (`impact.printed_value`), which holds a
stated X of three already. There is one reading now, `how_many.x_of_the_cost`: the mana of the turn less the cost's other mana, once,
over its `{X}`. Of the pool's 569 cards with an `{X}` in the cost four ask one of the three, and they alone move.

| card | what X does | before | code | hand |
|---|---|---|---|---|
| Procrastinate | 2X stun counters: untap steps skipped | 2.87 | 2.18 | 2.18 |
| Marketback Walker | a card for each counter as it dies | .72 | 1.13 | 1.19 |
| Mathemagics | two to the X cards; none from an X of four on | 1.14 | 1.96 | 1.96 |
| Maga, Traitor to Mortals | life lost for each counter as it enters | .58 | 1.87 | 1.96 |

(Limited, a copy seen. By hand: the casts of each own turn on the arrival curve, times what the counted mana of that turn gives.)

- Procrastinate goes DOWN. The full X puts 7.28 stun counters a copy, and most of them outlast the game: only the untap steps still
  played are counted (CR 122.1d: a counter replaces an untap).
- A creature that enters with X counters has the X of the turn it CAME, not of the turn it dies on (1.50 for the Walker). What its
  other lines add later is not counted: LOW.
- HIGH for all four: X takes the whole mana of its turn.
- Mathemagics ("target player draws") is read on its own logged casts, .40 a copy against the curve's .67, and on limited an X of
  four or more gives its caster no card (row R2D.two_to_x of `data/quick_pass.json`; G798): 448 of 489 such casts were the game's last
  turn, aimed at an opponent whose library held fewer cards (CR 104.3c). With every X drawn it read 2.54; 3.18 on the curve's casts.
  The logs draw .98 cards a copy, 1.57 at the most, so it stays HIGH; LOW for the game such a cast ends, which no figure holds. On
  Brawl and Commander nobody counted it, and every X draws its caster cards.

## Before anything reads these numbers

- Every planeswalker figure here stands in place of the creature the same damage kills, never beside it, and off limited it uses the
  loyalties of the played pool.
- An X at a planeswalker is HIGH, and the words beside the figure say so: other spells want the same mana, and an X of loyalty is
  the whole printed number.
- The loss of an arriving fighter is one card's count (G780 (4)); off limited it is carried.
- A creature put for one turn is stated on every board: half a round is our own decision, no count.
