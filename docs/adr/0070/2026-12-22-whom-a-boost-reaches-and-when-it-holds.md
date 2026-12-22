### Merged 2026-12-22: whom a boost reaches and when it holds: the chance that you have a kind (batch B8, first half)

"As long as you control another Faerie", "target Detective you control", "three or more creatures": each asks
whether you HAVE something on a turn. The board and the average deck answer it, so it is answered, never read at the
one condition value (0.7, decision 80; G456 (b), G459 (2)). `links/having.py`, `chance(kind, least, board, turn)`:

- **On limited the chance is COUNTED (ruling G471).** `data/kinds_held.json`: the share of own turns, by own turn, with
  at least one, two, three and four of the kind out, over all decks of the sets that play it (each set weighed by the
  kind's own entries), tokens in, a changeling every type (CR 702.73a). Creature types, the printed narrowings (colour,
  power, mana value, keywords), and the noncreature kinds over every permanent. Never derived from a share: decks hold a
  kind in clumps, and a share read creature by creature gave one of a rare type up to half too high and two or more about
  half too low. A card that is itself of its kind is read without its own copies (`without`: Barrow Naughty, "another
  Faerie", 8.3% on turn 5 where every copy would give 10.0%). The average deck, never the decks that hold the card: that is fit.
- **Any creature of yours** ("three or more creatures") is the board's own counted spread (`Board.spread`); the card
  that asks is out, and where it counts itself it asks for one fewer.
- **Brawl and Commander** have no count. A creature kind: the formula from limited's POOLED share (`boost_inputs.json`'s
  `narrow`, carried), never a home set's (a Detective is 37.7% of creatures in the sets that play them and 2.9% of all).
  A noncreature kind: `noncreature_supply.json`'s share of turns with one; two or more has no answer (its mean is not
  carried), so the old reading stands (Gaelicat, Teething Wurmlet).
- **No answer**: lands by number, Gates, Deserts, the graveyard, "entered this turn", more than four of a kind
  (Hallowed Haunting's seven enchantments). 0.7 or the word stays.

The link says what its condition asks (`BoostLink.asks`: kind, how many, "another"), read from phase's typed condition.
Two rows, both QUICK PASS: **B8.1**, a boost under such a condition: its own reading as if it held, times the average
chance over the turns it is read on; never above the same boost without the condition. **B8.2**, a boost on one creature
of a kind: the chance you have one times the boost on the kind's own size mix (your average creature's where the kind has
none), and never above the same pick of any creature. A dead card, or one in a graveyard, is never its own target
(CR 109.2). A pick whose triggering EVENT names a creature type stays unsized (that event's rate is unread: Ayula,
Deeproot Elite, Talion's Messenger). A static on the card's own body whose boost crosses no band says so, whatever its
condition: a zero answer.

On limited, against the base: Gaelicat 2.86 -> 0.97, Gravblade Heavy 3.88 -> 2.99, Inventor's Apprentice 2.11 -> 1.33,
Jetmir 8.04 -> 3.79, Toby 0.43 -> 0.013, Kolvori 3.56 -> 0.51, Teething Wurmlet 0.66 -> 0.075; Drover of the Mighty 0.53
(3.74 if you always had a Dinosaur), Venerable Knight 0.25, Barrow Naughty's lifelink 0.089 (no figure before). On Brawl:
Jetmir 6.74 -> 2.62, Drover 0.055, Gravblade Heavy 3.35 -> 1.49.

Played cards whose boost figures differ from the base (`slice-kit census`): 38 (41 with a word or an INFO line alone),
every one a condition that asks for a kind or a pick of a kind; lists in `impact/reach-and-when/fix1/`.

### BEFORE ANYTHING READS THIS NUMBER

- `kinds_held.json` is PROVISIONAL until its blind re-derivation. Its script reproduces the stored pooled shares (one
  kind, NonToken, 0.00002 off), the review's counts for Detective, Dwarf and Human, and Gaelicat's set.
- THE AVERAGE DECK: a deck built round a kind holds far more of it (Gaelicat out: two artifacts on 50% of those turns).
  That is fit, and plan value's, not this number's.
- LOW: a card that MAKES its own of the kind (Inside Source's Detective) does not count it yet.
- LOW: a count over all turns does not know the asking card is out; a full board is likelier then (three or more
  creatures with a four-drop out: about a sixth low).
- The count is pooled over sets as one deck each: Gaelicat's own set (FIN) has two artifacts on more turns (0.28 over
  its turns) than the sets' average (0.22).
- The chance is averaged over the card's turns, then multiplied: a boost worth more late, under a condition met more
  often late, reads slightly LOW.
- On Brawl and Commander the shares are limited's, carried, and independent creature by creature; no composition of
  either format is in the data.
- LORDS ("other Goblins you control get +1/+1") still read the pooled share.
- Read by nothing the tuner reads.
