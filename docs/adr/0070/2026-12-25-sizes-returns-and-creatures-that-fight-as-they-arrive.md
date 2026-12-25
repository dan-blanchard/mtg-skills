# An X at a planeswalker, a permanent that leaves and comes back, small carriers, and creatures that fight as they arrive

Built on the owner's rule that a word is no answer: an effect beside a counted one has its figure, or is named by who counts it.

## 1. Damage of X, or of a counted size, at a planeswalker

"X damage to any target" had a figure for the creature it kills and a word for the planeswalker. The damage is now asked of
`data/loyalty_in_decks.json` turn by turn, as a printed number is (`noncreature_impact._dealt_on`):

- an X paid in mana: what the lands of that turn leave past the cost's other mana, over its `{X}` (`how_many.x_paid`), the same
  reading that sizes counters and bodies. HIGH for a turn whose mana other spells want;
- an X a planeswalker pays in loyalty: at most what it is printed with. HIGH;
- a count: at its levels of that turn and no longer at its mean alone, for the share of planeswalkers is no straight line in the
  damage (`how_many.use_levels`). Nine cards that had a figure move by .002 at most;
- the mana value of a card the same line has just returned (`DeathLink.amount_at`, `deaths._walker_size`);
- a printed part beside either ("X plus 2", "2 plus the number of Mounts and Vehicles you control").

| card | hand (limited) | code | before |
|---|---|---|---|
| Choco-Comet | .0052 | .0052 | a word |
| Torch Breath | .0073 | .0074 | a word |
| Crackle with Power | .0075 | .0075 | a word |
| Crater's Claws | .7 x .0068 + .3 x .0088 = .0075 | .0075 | a word |
| Road Rage | between .0001 (2 damage) and .0024 (3) | .0013 | a word |

STAYS A WORD: "that much" of an event nobody counts (Sawblade Skinripper, Yotia Declares War, All Will Be One), an X paid in cards
(collect evidence), Caves, the spells of a turn, the life you gained.

## 2. A permanent that leaves and comes back

How often a permanent of yours re-enters is counted, and its worth is learned (`re-entered`). Its exile and its return are the two
halves of that one event, so the kind names both (`learned_lines.json`, `reads`), on its own line alone. No figure moves.

Another card's return beside it stays open: The True Scriptures puts every graveyard's creatures onto the battlefield and then
itself; only its own return is the event. The learned event is one of yours: what the same line does to an opponent's permanent
(a tempo nobody counts) or to a noncreature one of yours (Don & Leo's artifact) keeps its word on the sheet.

## 3. A token's own keywords

"Create a 4/4 Dragon creature token. It has flying, lifelink": the token's body reads every keyword the next sentence gives it,
where that body has a figure (`families._taught_is_read`), so nothing is left to answer on Dragonbroods' Relic. This stood already;
a test pins it. Haste is no part of a body's figure and stays open. No figure moves.

## 4. Three zeros that are right

"The card's own end", "the cleanup of the card's own tokens" and "the creature its own ability put there goes again" are on the
closed list, or are a number's own zero, already: nothing of yours is lost beside what is counted. They answer for the move alone.
What comes with it does not become a zero: a Plan's payoff ("When you do, it deals 7 damage divided as you choose": Death to Our
Enemies, Claim the Kingdom, Construct a Cosmic Cube) is read by nobody and its line stays open.
