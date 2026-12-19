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
(offers 1, 2 and 8 taken (a)), G265 and G279 (the odd offers below) and, after the independent review, G293 (the fix
round below).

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
| `H_their(t)` | one opponent's hand, end of your turn | `Board.their_hand` | `impact.py` | measured (noted `measured`) | engine, rough (noted `stated`: the three statuses have no word for rough) |
| `H_your(t)` | your hand | `draw_impact._hand_at` | `general_inputs.json` `hand_by_turn` | as pinned | limited's |
| `hand_land_share` | lands among held cards (0.425 = 17/40) | `Board.hand_land_share` | `general_inputs.json` `entries.stated.hand_land_share` (pinned; written by `impact/quick-pass/draws/general_inputs_fix1.py`; the Board field reads it) | STATED | STATED, limited's |
| `mix[t]` | opposing cast mix by kind | `impact.counter_input()["mix"]` | `counterspell_inputs.json` `mix` | measured | carried (noted `carried`) |
| `B.opponents` | opponents | `Board.opponents` | `impact.py` | 1 | per board |

Facts on the link: `whose`, `amount`, `discard_random`, `chooser`, `takes_filter` (`nonland`, `noncreature`,
`creature`, `permanent`, `mv<=N`, else `unread`), `one_player`; and, since the fix round, `avoided` (`scope_failed` /
`choice` / `attack`), `declinable` and `owner_plays`.

`link_lost` notes the inputs it reads (`draw_impact.LAND_SHARE`, `CAST_MIX`, `OPPOSING_HAND`: statuses by board in
`draw_impact.input_status`), so the registry's draws row says how each stands; the part's own status stays QUICK.

### The rules

From `rules-lookup`: 701.9a "To discard a card, move it from its owner's hand to that player's graveyard."; 701.9b
(by default the affected player chooses; some effects require a random discard or let another player choose);
701.20a and 701.20b (a revealed card stays in its zone); 402.3 (a player can't look at another's hand but may count
it); 121.1 (a draw); 601.3 (a cast needs a permission); 406.3 (exiled cards are face up). Seek's digital rule is not
cited (seek is out of this slice).

### The shared reads extended

`reads.filter_mana_value_ceiling` (beside `filter_mana_value_floor`); the Board field `hand_land_share`;
`draws._hand_take` reuses `effect_owner_player_scope`, `filter_core_types`, `filter_non_types`; every number through
`life_impact.uses`. The fix round adds to the shared reads (`reads.py`, beside `effect_wrapper_field`):
`effect_scope_failed` (the arm for the players who could not do the instruction before it), `effect_in_choice`
(one arm of a `ChooseOneOf`) and `effect_delayed_on_attack` (a delayed trigger on an opponent's attack, phase's
`AttackersDeclared`); `effect_owner_optional` is the existing read.

### The registry and the coverage words

Units `CARDS_LOST`, `CARDS_GIVEN_UP`; the draw family's three figures; the registry's unit-free value for a discard
unit is the larger of the two parts, except an optional discard of yours with no part of theirs that pays for an
effect no number reads (`draw_impact.price_only`): it counts nothing by itself (G293.4).

Unsized words after the fix round (played pool, limited, nonland; cards whose parts are both 0, and the share of
nonland play weight; the reviewer's `words.py` over `links.py` on the fixed head, `impact/quick-pass/draws/summ-fix1.txt`):
`unsized: an X or counted discard` 17 cards (0.119%); `unsized: a filter the deck mix does not read` 18 (0.151%);
`unsized: a step trigger on every player's turn (whose hand is not read)` 5 (0.002%); `unsized: an exclusive outcome
the quick pass does not weigh` 16 (0.190%); `unsized: its owner may still play it: taxed, not lost` 3 (0.090%);
`unsized: its price is read, its effect is not` (the coverage row's word for an optional price alone: 10 cards carry
it, 5 of them alone in their unit; their figure kept); `unsized: several cards chosen from a revealed hand` 0; `unsized: whose hand is not read` 0. (The first
form of this section gave 12 / 16 / 5 / 5: counts the planner took with no script saved; they did not reproduce.) Read
with a word: `quick pass: a player the card names, read as one opponent` 32 (0.642%); `quick pass: a card exiled from
a revealed hand read as lost (a later return, where the card has one, unread)` 18 (0.149%). No land has a part.

### The census

PREDICTED (the gate confirms): boosts 1 cell, 1 card, 0 gained, 1 word change per board (Inti, Seneschal of the Sun);
card draw (against main `2cbd42dc2`) 227 cells, 213 cards, 180 gained, 0 lost, 0 status change, 96 word changes per
board, `med_rel` blank; no other family. Against the first form (`16c927655`) the fix round moves only the card draw
family, 69 cells and 59 cards per board, 13 cells lost, none gained (`impact/quick-pass/draws/census-fix1.txt`).
Coverage, PREDICTED: +66 nonland cards to covered (64 by a QUICK input), 0.973% of nonland play weight (the first form
predicted +71 and 1.066%; Elite Spellbinder, Zero, Inti, Furyblade Vampire and Olivia, Mobilized for War left);
0 lands; 0 leave covered. Cards with a part (limited): theirs 152, yours 24 (the first form 160 and 29).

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
4. The cast mix stands for the held mix (held cards skew to what could not be cast; sign unknown; HIGH for a
   mana-value filter (Inquisition of Kozilek: on early turns the cast mix is capped by mana, the held cards are not)).
5. A player the card names (a target, or one the parse names with no side) is read as one opponent (HIGH by the
   rare self-target).
6. An exile from a revealed hand is read as lost though a card may come back (HIGH; Tidehollow Sculler, which returns
   it when it leaves). A card exiled that never returns (Phantasmal Extraction) is read as lost too, and its word
   says only that a return is unread.
7. A repeating trigger with no measured rate is counted once (LOW; Hypnotic Specter).
8. Yours given up is a count; its worth to a madness or discard deck is plan value, not read (HIGH as a cost).
9. Cards lost and cards gained are never added or netted.
10. The worth of a card lost is not read (the unit is cards).
11. An optional discard of yours ("you may discard") is read as made on every use, by the 2026-12-02 ruling that an
    optional link reads as unconditional (HIGH: Furyblade Vampire 2.63 cards a game).
12. A filter on a discard its own player chooses is not read (Citystalker Connoisseur, Gutmorn, Dokuchi Silencer:
    HIGH).
13. A back face reached by a conditional transform reads once by `transformed_once` (Sheoldred's Saga 2.56 cards on
    limited, 8.36 on Commander; the removal number's own uses scale that chapter by `event_rate`).
14. One mode of a modal spell reads at the full use (Kolaghan's Command), as the gain does.
15. A reveal's filter is lost where the exile chooses "a card revealed this way or a card in their graveyard"
    (Phantasmal Extraction: its mana-value ceiling is not read). Mind's Desire's storm copies are unread (LOW).
16. Refurbished Familiar's unconditional discard is left unsized as an exclusive outcome (its "for each opponent who
    can't, you draw" half is another arm: a note, backlog).

### The fix round (the independent review, G293)

The review (`drafts/review-quick-pass-draws.md`) found 58 of 72 cards read right and sent the slice back for six
rulings, G293.1 to G293.6; the fixes, each with its facts on the link:

1. A discard on "each player / opponent who can't" (`reads.effect_scope_failed`: the arm for the players who could not
   do the instruction before it) is an exclusive outcome: `avoided = scope_failed`, both parts 0, the word
   `AN_OUTCOME` (Plaguecrafter, Momentum Breaker; Momentum Breaker's `whose` is now the opponents, from the scoped
   player's filter, not each player).
2. A discard that is one arm of a choice (`reads.effect_in_choice`: `ChooseOneOf`; Zoyowa Lava-Tongue, Osseous
   Sticktwister, Highway Robbery, Vision of Love, Chandra, Spark Hunter) or happens only if an opponent attacks
   (`reads.effect_delayed_on_attack`: Davriel, Soul Broker's delayed trigger on phase's `AttackersDeclared` watched
   for an opponent) is `avoided` (`choice`, `attack`), both parts 0, `AN_OUTCOME`.
3. A card exiled from a hand whose OWNER may still play it (a later `GrantCastingPermission` to the `ObjectOwner`:
   Elite Spellbinder, Zero, Incorporeal Sensate, Invasion of Gobakhan) is `owner_plays`: taxed, not lost, both parts 0,
   the word `OWNER_MAY_PLAY`. Tidehollow Sculler's kind (exiled until the source leaves) keeps the EXILED reading.
4. An optional discard of yours (`declinable`: the owner wrapper's `optional`) with no part of theirs, which pays for
   an effect no number reads, does not cover its unit by itself: `families._draw_value` reads 0 for it and the row's
   word is `PRICE_ONLY`; the unit is covered only where another link of it counts (Inti, Seneschal of the Sun,
   Furyblade Vampire, Olivia, Mobilized for War, The Restoration of Eiganjo's chapter II, Ghitu Embercoiler become
   not covered; Party Thrasher's play counts, so its unit stays). A mandatory discard of yours still covers (Bloodrage
   Brawler). The part's figure is kept in the readout.
5. A discard that is the `spends` supply of another draws link of the same ability is used no more often than that
   link (`draw_impact._given_profile`: per turn the smaller of its own uses and the payee's profile): Party Thrasher
   1.842 to 0.821 given up on limited.
6. `Board.hand_land_share` reads `general_inputs.json` `entries.stated.hand_land_share` (0.425, stated on every board; no
   value moved); `link_lost` notes the land share (stated), the cast mix (measured on limited, carried on Brawl and
   Commander) and the opposing hand (measured on limited; the engine's rough counts on Brawl and Commander, noted
   `stated`: the three statuses have no word for rough).

Cards whose parts went to 0 (11, all of the kinds above), none gaining: `impact/quick-pass/draws/left-fix1.txt`.
Mutations of each: `impact/quick-pass/draws/mutations-fix1.txt` (the order's 15 and nine more, none survived).

### The odd offers as decided (G279)

1 (a) `1 - (1 - s)^h` for a card chosen from a revealed hand; 2 (a) a Board field 17/40, stated; 3 (a) your own
discard outside a gain is its own part "yours: cards given up"; 4 (a) the base's stated impulse reading, not QUICK;
5 (a) a target player read as one opponent with the word; 6 (a) an exile from a revealed hand read as lost with the
word; 7 (a) the registry's value for a discard unit is the larger of the two parts.

### What is left out

SearchLibrary (mill's batch); Seek onto the battlefield, RevealUntil, DraftFromSpellbook (arrivals / mana);
CastFromZone from your own graveyard (second casts); ChooseFromZone, PerTurnDrawLimit; an ExileTop with no permission
or an And/Or-target permission (Narset, Triple Triad); a discard as a COST (the cost family's).

From the fix round (G293): a discard of the players who can't (2 cards, 0.059%, item 1); a discard that is one arm of a
choice or only if an opponent attacks (6 cards, 0.084%, item 2); a card its owner may still play (3 cards, 0.090%,
item 3: the taxed card's own reading waits, backlog); an optional price whose effect no number reads (5 cards,
0.066%, item 6 of G293: its unit waits for its effect's number, backlog). The percentages are the review's and
`words.py`'s shares of nonland play weight.

## Merged (2026-12-19)

- The merge gate on `b80f45d5a` (on main `c90bbf260`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): need pages (Commander board): 0 in order, 0 in values, 638 needs on one side only; need pages (Historic Brawl board): 0 in order, 0 in values, 380 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: gained 10
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 18524; boost 10806, draw 8008, protection 2348; loose or errored: 0
  - LINK VALUES: cards differing 47; draw 47; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1608; boosts 464 cards, 2123 cells (changed status 29, changed word 461, gained a figure 392, moved 28); card draw 631 cards, 1418 cells (changed word 223, gained a figure 440, moved 1); mana 5 cards, 0 cells (changed word 5); protection 72 cards, 678 cells (changed status 2, changed word 72, gained a figure 56, moved 2); second cast 453 cards, 2075 cells (changed word 107, gained a figure 346); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 638; pages changed in order 0; per-card values changed 0; commanders' need lists differ True
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 380; pages changed in order 0; per-card values changed 0; commanders' need lists differ True
  - source stamp: equal (7c99a76cbecc)
- CI's checks (run the way CI sees the machine): 9 suites done, 22603 tests passed (19125, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 51.1% (5,694), the land drop 0.3% (30), partly 40.7% (4,538), unread 7.9% (880), other 0.0% (0)
  - nonland, play-weighted: covered 57.3%, the land drop 1.7%, partly 33.9%, unread 7.1%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 66.7% (484), partly 28.2% (205), unread 3.7% (27), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 83.8%, partly 12.8%, unread 2.1%, other 0.0%
  - nonland: 285 cards changed class (2.72% of play weight); covered +268 (2.61%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- Merged as ONE STACK of three batches (the one condition value, second casts, an opponent's cards lost) on one gate: the gate's coverage and verdict figures are the stack's, not this batch's alone. The verdict's 'needs on one side only' is a renamed key (a need's key holds its Board, which gained the field hand_land_share): every need page and every commander's need list is equal (impact/quick-pass/stack/needs_equal.py, output needs_equal-b80f45d5a.txt), and the scoring run N219 against N218 changed 0 swaps on every set.
