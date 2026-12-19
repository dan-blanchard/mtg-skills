## Amendment, 2026-12-19: the quick pass: an opponent's cards lost

The draw family reads a card a hand loses as a `discard` link (`draws.py`, route `discard`, CR 701.9a): an
instruction that takes cards from a player's hand (a `Discard`; a `DiscardCard`, or an exile from the hand, of a card
chosen from a hand a `RevealHand` of the same body showed), not carried by a gain of the same player in the same
body (a loot, rummage or wheel stays the gain's own `discards` / `hand`). Its number `draw_impact.cards_lost(card,
board)` has two parts in cards, never added to each other or to the cards gained: THEIRS, cards lost, and YOURS,
cards given up; both QUICK PASS (`families.QUICK`). An impulse whose permission is phase's `TrackedSetFiltered` of
every card an earlier `ExileTop` exiled (Urza, Lord High Artificer; Mind's Desire; Fallen Shinobi; Gandalf,
Goblins' Bane) is a `play` link from Exile read by the base's stated impulse reading. Read by nothing the tuner
uses; not scored.

### The owner's decisions it builds on

13, 14, 25, 70 to 72, 74, 75 and 88 (the quick pass; the 17/40 land share stated). The coordinator's G258, G263
(offers 1, 2 and 8 taken (a)), G265 and G279 (the odd offers below).

### The unit and the formula

Unit: cards, per seen copy over a game. For a discard link `l` on board `B`, own turn `t`: `q(t)` =
`life_impact.uses(life_impact.reading(l, card, B), printed_value(card), B, stays_as(card))`; `d` =
`draw_impact.delivered_share(l)`; `H_their(t)` = `B.on_turn(B.their_hand, t)`, `H_your(t)` = `draw_impact._hand_at(t)`.

    taken(h, t) = 1 - (1 - s(t)) ** h            if chooser == "you"   (one card chosen)
                = min(n, h)                       otherwise (its player chooses, or at random)
    s(t) = (1 - B.hand_land_share) x k(t)         k: 1 (nonland), mix[t].mean_<kind> / mean_any
    THEIRS = sum_t q(t) x d x P_their x taken(H_their(t), t)
    YOURS  = sum_t q(t) x d x P_your  x taken(H_your(t), t)
    P_their = 1 if one_player else B.opponents (each opponent); P_your = 1 for yours / each

`k(t)`: `noncreature` -> `mean_noncreature`; `creature` -> `mean_creature`; `permanent` -> `1 - mean_instant_sorcery`;
`mv<=N` -> `mean_mv_leN`; more than one kind, or `unread` -> no number (word). Summed by ability
(`impact.sum_by_ability`).

| input | what | read by | file / key | limited | Brawl, Commander |
|---|---|---|---|---|---|
| `q(t)` | uses by own turn | `life_impact.uses` | (shared) | as the life family | as the life family |
| `d` | delivered share (0.95) | `draw_impact.delivered_share` | `general_inputs.json` `delivered_share` | stated | stated |
| `H_their(t)` | one opponent's hand, end of your turn | `Board.their_hand` | `impact.py` | as pinned | engine, rough |
| `H_your(t)` | your hand | `draw_impact._hand_at` | `general_inputs.json` `hand_by_turn` | as pinned | limited's |
| `hand_land_share` | lands among held cards (17/40) | `Board.hand_land_share` | `impact.py` (new field, default 17 / 40) | STATED | STATED, limited's |
| `mix[t]` | opposing cast mix by kind | `impact.counter_input()["mix"]` | `counterspell_inputs.json` `mix` | measured | carried |
| `B.opponents` | opponents | `Board.opponents` | `impact.py` | 1 | per board |

Facts on the link: `whose`, `amount`, `discard_random`, `chooser`, `takes_filter` (`nonland`, `noncreature`,
`creature`, `permanent`, `mv<=N`, else `unread`), `one_player`.

### The rules

From `rules-lookup`: 701.9a "To discard a card, move it from its owner's hand to that player's graveyard."; 701.9b
(by default the affected player chooses; some effects require a random discard or let another player choose);
701.20a and 701.20b (a revealed card stays in its zone); 402.3 (a player can't look at another's hand but may count
it); 121.1 (a draw); 601.3 (a cast needs a permission); 406.3 (exiled cards are face up). Seek's digital rule is not
cited (seek is out of this slice).

### The shared reads extended

`reads.filter_mana_value_ceiling` (beside `filter_mana_value_floor`); the Board field `hand_land_share`;
`draws._hand_take` reuses `effect_owner_player_scope`, `filter_core_types`, `filter_non_types`; every number through
`life_impact.uses`.

### The registry and the coverage words

Units `CARDS_LOST`, `CARDS_GIVEN_UP`; the draw family's three figures; the registry's unit-free value for a discard
unit is the larger of the two parts. Unsized words (played pool, limited, nonland; share of nonland play weight):
`unsized: an X or counted discard` 12 cards (0.056%); `unsized: a filter the deck mix does not read` 16 (0.097%);
`unsized: a step trigger on every player's turn (whose hand is not read)` 5 (0.002%); `unsized: an exclusive outcome
the quick pass does not weigh` 5 (0.039%); `unsized: several cards chosen from a revealed hand` 0; `unsized: whose
hand is not read` 0. Read with a word: `quick pass: a target player read as one opponent` 33 (0.679%); `quick pass: a
card exiled from a revealed hand read as lost (it may return)` 21 (0.239%). No land has a part.

### The census

PREDICTED (the gate confirms): boosts 1 cell, 1 card, 0 gained, 1 word change per board (Inti, Seneschal of the Sun);
card draw 232 cells, 216 cards, 193 gained, 0 lost, 0 status change, 92 word changes per board, `med_rel` blank; no
other family. Coverage, PREDICTED: +71 nonland cards to covered (69 by a QUICK input), 1.066% of nonland play weight;
0 lands; 0 leave covered. Cards with a part (limited): theirs 160, yours 29.

### The hand examples

Planner's hand values (`impact/quick-pass/draws/hand.txt`, never calling the slice's code), limited | brawl | commander:

```
limited | Duress 0.374467 | Thoughtseize 0.660454 | Mind Rot 1.371282 | Burglar Rat 0.827726 | Hypnotic Specter 0.795368 | Rotting Regisaur 1.401329 | Urza 0.113738 | Collective Brutality 0
brawl | Duress 0.343539 | Thoughtseize 0.580481 | Mind Rot 1.130417 | Burglar Rat 0.715303 | Hypnotic Specter 0.621163 | Rotting Regisaur 1.389566 | Urza 0.172564 | Collective Brutality 0
commander | Duress 0.458787 | Thoughtseize 0.674323 | Mind Rot 1.294962 | Burglar Rat 2.202499 | Hypnotic Specter 0.650896 | Rotting Regisaur 1.314666 | Urza 0.209636 | Collective Brutality 0
```

### BEFORE ANYTHING READS THIS NUMBER

1. Every part is QUICK PASS: a stated reading, no measurement.
2. The 17/40 land share is stated on every board.
3. The mean hand in a concave formula reads HIGH (an empty hand some games).
4. The cast mix stands for the held mix (held cards skew to what could not be cast; sign unknown).
5. A target player is read as an opponent (HIGH by the rare self-target).
6. An exile from a hand is read as lost though it may return (HIGH; Tidehollow Sculler).
7. A repeating trigger with no measured rate is counted once (LOW; Hypnotic Specter).
8. Yours given up is a count; its worth to a madness or discard deck is plan value, not read (HIGH as a cost).
9. Cards lost and cards gained are never added or netted.
10. The worth of a card lost is not read (the unit is cards).

### The odd offers as decided (G279)

1 (a) `1 - (1 - s)^h` for a card chosen from a revealed hand; 2 (a) a Board field 17/40, stated; 3 (a) your own
discard outside a gain is its own part "yours: cards given up"; 4 (a) the base's stated impulse reading, not QUICK;
5 (a) a target player read as one opponent with the word; 6 (a) an exile from a revealed hand read as lost with the
word; 7 (a) the registry's value for a discard unit is the larger of the two parts.

### What is left out

SearchLibrary (mill's batch); Seek onto the battlefield, RevealUntil, DraftFromSpellbook (arrivals / mana);
CastFromZone from your own graveyard (second casts); ChooseFromZone, PerTurnDrawLimit; an ExileTop with no permission
or an And/Or-target permission (Narset, Triple Triad); a discard as a COST (the cost family's).

### Merged (DATE)

(for the merger)
