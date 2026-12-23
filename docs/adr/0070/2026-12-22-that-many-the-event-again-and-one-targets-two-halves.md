# That many, the event again, and one target's two halves

ADR-0070, amendment (2026-12-22, slice `read-tenth-B`). An outside reader read a tenth of limited's cards against our readings (decision 202).
Five of the shapes it found about cards drawn, discarded and the life beside them are mended here. No new number, input or row: every figure is the
draw family's (`draw_impact.cards_gained`, cards, net) or the life family's (`life_impact.life_moved`, life points), at the uses it already had.

1. **"That many" of a counted discard is that count.** "Discard up to two cards, then draw that many cards" discarded two and drew the uncounted ONE:
   -.5 a use, shown as nothing. As many are drawn as discarded (`_amount` reads the link's own `discards`): two for two, half a card a use for the two
   cards swapped (the owner's quarter for a filtered card). A discard of ANY number stays one for one.
2. **A replacement that does the replaced event again gains only what is past it.** "If you would draw a card, draw two cards instead" gave two cards
   where the first was coming anyway: an event that is replaced never happens and the modified one occurs instead (CR 614.6). `DrawLink.repeats_event`
   marks the first link of the ability whose instruction IS the event of yours it replaces (a draw, an explore, a connive), and one use of it is taken
   off (`draw_impact._past_the_event`). An OPPONENT's replaced draw (Notion Thief) is a whole gain of yours; "that many cards plus one" was right.
3. **One target takes both halves.** "Target player draws two cards and loses 2 life" has one target (CR 115.1). The cards were read as yours and the
   life as an opponent's. `LifeLink.with_a_draw` is true where the loss names the player already declared and a draw beside it targets a player: the
   loss is then yours. The link's `whose` stays `chosen`, so the draining label still finds the card for a deck that aims it at an opponent.
4. **"Each" of the players you pick.** "Any number of target players each mill a card and lose 1 life": the loss was every player's and showed as 0; the
   players are yours to pick, so it is a picked player's, read as one opponent, as the mill beside it is.
5. **A discard paid beside a target player's draw is netted** as it is beside your own (`draws._cost_discard`): you pay it whoever draws.

By hand, limited / Brawl (uses of the figure before, times what one use moves):

| card | before | after | why |
|---|---|---|---|
| Fable of the Mirror-Breaker, draw | 0 / 0 | .235 / .197 | .469 chapters x (2 - 2 + .5) |
| Tersa Lightshatter, draw | .161 / .108 | .559 / .419 | .795 enters x .5, beside its attack's .161 |
| Phial of Galadriel, draw | 1.07 / .894 | .536 / .447 | one card past the draw, not two |
| Sign in Blood, life | theirs 1.49 / 1.17 | yours -1.49 / -1.17 | one target |
| Sazacap's Brew, draw | 1.49 / 1.17 | .929 / .728 | 2 - 1 + .25 a cast, Thrill of Possibility's figure |
| Tinybones Joins Up, life | 0 / 0 | theirs .837 / .781 | the mill's players |

THE CENSUS (`slice-kit census`, the played pool, limited, Brawl and Commander, against the tenth stack's head). In Brawl's played pool 34 cards move, the same on each board: the
cards figure on 17, the life figure on 17, and one second cast (Decorum Dissertation's paradigm, whose life is now yours, not the opponent's). No other
family moves. All are cards of the five shapes above. With limited's played pool it is 38: Vault Plunderer, Unscrupulous Contractor, Sokka and
Blood Scrivener beside them, all four right.

After the review, the draw beside a loss may name its player `Player` or `DeclaredPlayer` (Atrocious Experiment declares its target at the mill).
Over every legal card that moves Atrocious Experiment alone, its loss from theirs to yours; no play weight.

### BEFORE ANYTHING READS THIS NUMBER

1. "Up to two" is read as two on both sides (HIGH where a hand is empty, by the quarter a swapped card alone: the two sides move together).
2. A replacement of draws is still counted ONCE a game (known): Teferi's Ageless Insight's .458 is LOW several times over, and lower than before.
3. HIGH, still: a replaced draw that something else stands for (a return of the card itself, "exile the top two cards", "reveal cards until") is not taken off:
   Eruth, Abundance, Underrealm Lich, dredge; nor any player's draw done again (Zur's Weirding). .000 of limited's play.
4. A loss of yours is dropped where the card's best face or loyalty ability is another (Toil // Trouble, Ob Nixilis, the Adversary): not this slice's. HIGH for the card's worth.
5. NOTHING says it: the cards an OPPONENT draws beside you ("each player draws a card"; "you and target opponent each draw"): HIGH for the card's worth; the backlog.
6. The same spell aimed at an opponent to finish them is not read: LOW.
7. "That many" of a counted discard on a loyalty ability is still held to ONE use by the word "an amount counted off the board", though the count is now
   known: Daretti, Scrap Savant .327 / .275 (read on each turn out it would be .928 / .637), Jaya Ballard .476 / .365 (1.280 / .815). LOW two to three times.

## Merged (2026-12-23)

- The merge gate on `046a117cfc8178ab78b87e34a323fadd2f83e3ef` (on main `1445cfdde`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 4 cards; events on 8 cards; removal_row on 6 cards; theirs on 10 cards; yours on 42 cards; need pages (Commander board): 0 in order, 0 in values, 638 needs on one side only; need pages (Historic Brawl board): 0 in order, 0 in values, 380 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 4, events 8, gained 547, mana 1, removal_row 6, theirs 10, yours 42
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 8117; boost 99, death 30, draw 8103, leave 29; loose or errored: 0
  - LINK VALUES: cards differing 597; draw 553, mana 1, removal 45; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 896; arrivals 7 cards, 15 cells (changed word 4, moved 3); boosts 106 cards, 492 cells (changed word 23, gained a figure 79, lost a figure 4, moved 2); card draw 565 cards, 1647 cells (changed status 311, changed word 176, gained a figure 11, lost a figure 158, moved 383); creature body 22 cards, 66 cells (moved 22); creature tokens' bodies 4 cards, 12 cells (lost a figure 4); effect events 5 cards, 15 cells (lost a figure 5); life 99 cards, 383 cells (gained a figure 73, lost a figure 31, moved 25); mana 4 cards, 21 cells (changed word 1, lost a figure 3, moved 1); mill 75 cards, 201 cells (changed word 8, gained a figure 67); protection 2 cards, 27 cells (moved 2); removal 48 cards, 199 cells (changed word 10, lost a figure 38, moved 8); second cast 10 cards, 33 cells (gained a figure 5, lost a figure 2, moved 4); taps 1 cards, 6 cells (moved 1); tokens 4 cards, 12 cells (lost a figure 4); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 638; pages changed in order 0; per-card values changed 0; commanders' need lists differ True
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 380; pages changed in order 0; per-card values changed 0; commanders' need lists differ True
  - source stamp: equal (4e88d6fde47b)
- CI's checks (run the way CI sees the machine): 9 suites done, 25726 tests passed (22248, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 69.3% (7,724), the land drop 0.4% (41), partly 26.7% (2,975), unread 3.6% (402), other 0.0% (0)
  - READ (nonland): 73.2% of play (7,765 of 11,142 cards)
  - PRICED (nonland): 59.1% of play (6,013 of 11,142 cards)
  - OWED (nonland): 0.2% of play (42 of 11,142 cards)
  - READ (lands): 87.0% of play (515 of 726 cards)
  - PRICED (lands): 81.2% of play (454 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 91.6% of play (5,524 of 6,832 cards)
  - limited: PRICED (nonland): 75.9% of play (4,295 of 6,832 cards)
  - limited: OWED (nonland): 0.2% of play (14 of 6,832 cards)
  - limited: READ (lands): 89.7% of play (308 of 394 cards)
  - limited: PRICED (lands): 84.1% of play (283 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 77 cards changed class (0.46% of play weight); covered +0 (0.00%), -77 (0.46%)
  - lands: 2 cards changed class (0.03% of play weight); covered +0 (0.00%), -2 (0.03%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- Merged with five other slices of the eleventh stack, scored once: no deck's swaps change. Limited's meter goes from 92.7% to 91.6% of play read, since a line known to be misread no longer counts (decision 218).
