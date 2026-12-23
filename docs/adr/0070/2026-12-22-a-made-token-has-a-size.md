# A made token has a size, and what it can do (slice `made-tokens-2`; QUICK PASS rows TK.1 to TK.3)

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

## Merged (2026-12-22)

- The merge gate on `691254331` (on main `d2e17d77f`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 70 cards; events on 183 cards; removal_row on 31 cards; theirs on 236 cards; wipe_row on 4 cards; yours on 280 cards; label booleans on 9 cards; lanes on 16 cards; need pages (Commander board): 318 in order, 319 in values, 0 needs on one side only; need pages (Historic Brawl board): 188 in order, 190 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 70, events 183, gained 677, mana 15, removal_row 31, theirs 236, wipe_row 4, yours 280
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 23762; body 52, boost 11039, death 6267, draw 8103, labels 9, labels (link facts under a label only) 1257, leave 9807, mana 50, protection 1; loose or errored: 0
  - LINK VALUES: cards differing 905; body 62, draw 708, mana 15, removal 181; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 4458; arrivals 126 cards, 852 cells (changed word 87, gained a figure 92, lost a figure 18, moved 78); bodies made (no token) 181 cards, 435 cells (changed word 12, gained a figure 52, moved 124); boosts 299 cards, 1133 cells (changed status 20, changed word 193, gained a figure 110, lost a figure 2, moved 124); card draw 728 cards, 2171 cells (changed status 148, changed word 33, gained a figure 19, lost a figure 36, moved 670); cost changes 32 cards, 44 cells (changed word 31, gained a figure 7, moved 1); counterspells 5 cards, 0 cells (changed status 4, changed word 1); creature body 109 cards, 290 cells (changed status 36, changed word 49, gained a figure 48, lost a figure 1, moved 45); creature tokens' bodies 2874 cards, 8373 cells (changed word 117, gained a figure 2761); creatures taken 6 cards, 48 cells (moved 6); effect events 123 cards, 378 cells (changed word 3, gained a figure 71, lost a figure 4, moved 48); graveyard 8 cards, 33 cells (changed status 2, moved 7); life 79 cards, 266 cells (gained a figure 5, lost a figure 11, moved 68); locks 1 cards, 9 cells (changed word 1, lost a figure 1); mana 22 cards, 104 cells (changed status 5, changed word 2, lost a figure 1, moved 19); mill 14 cards, 49 cells (changed status 2, changed word 1, gained a figure 1, lost a figure 2, moved 11); protection 17 cards, 93 cells (changed word 7, gained a figure 4, moved 9); removal 377 cards, 2297 cells (changed status 21, changed word 82, gained a figure 50, lost a figure 10, moved 261); second cast 92 cards, 305 cells (changed word 3, gained a figure 71, lost a figure 1, moved 21); taps 7 cards, 30 cells (changed word 1, gained a figure 1, lost a figure 1, moved 5); tokens 70 cards, 209 cells (gained a figure 2, lost a figure 2, moved 66); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 16 ['Arwen, Mortal Queen', 'Enchantmentize', 'Fall of Cair Andros', 'Fear of Abduction', 'Galvanic Discharge', 'Harnessed Lightning', 'Imprisoned in the Moon', 'In Too Deep', 'Iron Fist, Living Weapon', 'Minimus Containment', 'Ms. Marvel, Kamala Khan', 'One with the Stars', "Outlaws' Merriment", 'Song of the Dryads', 'Sugar Coat', 'Tom, Bert, and William']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 318; per-card values changed 319; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 188; per-card values changed 190; commanders' need lists differ False
  - source stamp: equal (45895aeb3971)
- CI's checks (run the way CI sees the machine): 9 suites done, 25417 tests passed (21939, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 69.1% (7,700), the land drop 0.4% (41), partly 27.0% (3,007), unread 3.5% (394), other 0.0% (0)
  - READ (nonland): 72.6% of play (7,741 of 11,142 cards)
  - PRICED (nonland): 59.4% of play (6,071 of 11,142 cards)
  - OWED (nonland): 0.1% of play (39 of 11,142 cards)
  - READ (lands): 87.1% of play (516 of 726 cards)
  - PRICED (lands): 81.2% of play (456 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 92.1% of play (5,545 of 6,832 cards)
  - limited: PRICED (nonland): 77.1% of play (4,375 of 6,832 cards)
  - limited: OWED (nonland): 0.1% of play (11 of 6,832 cards)
  - limited: READ (lands): 89.6% of play (307 of 394 cards)
  - limited: PRICED (lands): 84.1% of play (283 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 254 cards changed class (2.64% of play weight); covered +190 (1.77%), -59 (0.83%)
  - lands: 4 cards changed class (1.21% of play weight); covered +3 (1.15%), -1 (0.06%)
- The slice itself is declared unscored; the verdict above is the whole stack's, and the stack was scored.
- Merged as one of the eleven slices of the ninth stack: the gate's figures are the whole stack's. The stack's scoring run is told in "removals that end, and returns that need a card".
