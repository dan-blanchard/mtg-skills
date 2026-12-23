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
