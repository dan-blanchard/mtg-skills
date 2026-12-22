### Merged (DATE)

Census against `4eb58b30b` (played pool, 11,868 cards, three boards): "creature tokens' bodies" is new on 1,421
cards; "second cast" gains them on 32 cards; "protection" moves on 3 (both Komas, Glen Elendra's Answer); "removal"
changes a word alone on 25 ("creature tokens' bodies" among what is paid for); of the silent lines 28 are answered,
and one (Venser, Fervent Forger: a copied spell) and the unsized tokens' open. The count of tokens: no cell differs.
On limited's pool 19 cards (.18% of play) are open for an unsized token; open play, limited 12.00% to 11.75%, Brawl's
board 12.55% to 12.30%.

A MADE TOKEN HAS A SIZE, AND WHAT IT CAN DO. The token count (`impact.bodies`) says how many creature tokens a card
makes, never what they are (G576). The family "token body" (`links/token_bodies.py`, `links/token_body_impact.py`)
reads the same instructions with the same uses and chances, each token at its body, in points of win chance:

- TK.1, ITS SIZE: the rents of a creature card's body of its size, keywords and evasion, over a made token's own stay.
  The token is read as a face of its own (`token_bodies.token_face`), so `creature_body.body_of` reads it.
- TK.2, A COPY of a permanent chosen on the battlefield (CR 707.2): an average creature of yours that turn. A copy of
  the card itself is the card's body, or the size its "except" sets.
- TK.3, ITS OWN ONE-TURN BOOST: a {T} one at the measured rate of the abilities of its kind (their sources gave up an
  attack too), from the turn after it is made (CR 302.6); a landfall one at its event's rate; half a round each.

By hand, then by the code (limited / Brawl): Resolute Reinforcements 8.95 / 8.17, both; Prickly Pair 6.81 / 5.85, both,
its token's boost 0.09 / 0.08; Summon: Fat Chocobo 4.88 / 3.67, both, the Bird's boost 0.45 / 0.35.

The count does not move, nor does anything the tuner reads. The card's count and its tokens' points say the same thing
in two units: the refit's "creature tokens" column reads these points IN PLACE OF the count, never both.

A token its own ability takes away the same turn (mobilize) is worth its attack, half a round; one that enters tapped
and not attacking loses its first block, as a card that enters tapped (row B5.2).

The meter follows the refit: a creature token whose size nobody reads leaves its line OPEN with its word, and the count
of tokens alone no longer answers for it (`links/answers.py`). The count itself does not move; Food, Clue, Treasure and
every token that is no creature are answered as before. A printed 0/0 its own maker attaches itself to (living weapon,
CR 702.92a) is not unread (G601): the boost number reads the Equipment on that first creature, so the token's 0 is its
answer and the line is read; an Equipment with no number of its own leaves it open.

What else moves: a spell that can't be countered keeps its share of its tokens' points (both Komas, Glen Elendra's
Answer); a second cast reads them too (32 cards).

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a 1/1 reads the small band, whose bodies are mostly 2/2; a token that can't block keeps its whole rent; the
  attack a tapped token gives up is only as far as the measured rate holds it; a {T} boost's given-up attack is not
  charged: high, by the boost at most; a repeating maker under a condition no file counts makes a token seven turns in
  ten (the count's rule): Resplendent Angel 35, The Book of Exalted Deeds 27.
- LOW: a counted or X number of tokens is taken as one, as the count takes it; the best of a card's makers, never their
  sum; a copy is an average creature, where its player copies the best, and what it does as it enters is unread; a
  token's prowess; its haste or attack the turn it comes.
- NOTHING: a token of a counted size carries its word, reads 0 points and leaves its line open; a token's damage, life and mana abilities are their own
  families'; a suspected creature, and a token's attack trigger that is no boost, are read by nothing here.
