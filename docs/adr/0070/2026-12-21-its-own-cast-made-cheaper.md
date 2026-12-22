# The card's own cast made cheaper: a target's cut, another cost, a graveyard's count

### Merged (DATE)

<CENSUS>

Batch B2 of the road to 90% (decisions 146, 151 and 155; G434 (3), (4) and (7)). The mana a card's one
cast saves joins the cost number (`cost_impact.own_cut`), QUICK PASS, on every board (limited's shares
carried), for three kinds of card that had a word and no figure.

| kind | reading | table |
|---|---|---|
| a cut held for the spell's TARGET ("costs {3} less if it targets a tapped creature") | the cut x the share of casts that paid the cut cost, by the target's kind (`CostLink.target_kind`) | row B2.1 |
| ANOTHER COST (plot, sneak, madness, surge, spectacle) | the printed mana value less the other cost's, less sneak's returned creature cast again (2.03 mana), never below 0, x the keyword's share of casts | row B2.2, `cost_changes.OTHER_COSTS` |
| a cut by a COUNT of the average deck's play | the count on the cast turn, capped at the generic mana: your graveyard's creature cards; its instants and sorceries (your casts so far); attackers; the turn's draw | row Q5.6, `cost_impact.deck_count` |

THE SHARES ARE COUNTED (`data/cheaper_casts.json`, by `impact/cheaper-casts/planner/`): a turn's mana
values cast less the mana spent says how each cast was paid. Plot 0.48, sneak 0.47, madness 0.41, surge
0.77, spectacle 0.51; a tapped target 0.62, an attacking one 0.55, a colour 0.37. Cards with no other cost read 0.02
in the same classes (the control).

RE-DERIVED BLIND on 2026-12-22 (the slice's review), each share within 0.015 of the file. The readings built on them
stay quick pass: the control, the use share and the later steps are stated. The count cannot tell an {X} spell's
cheaper cast from a full one; two such spells are in it (Torch Breath, Avacyn's Judgment), and each share moves by
under 0.01 without them. The returned creature's 2.03 mana was read as code only, not re-derived; it errs HIGH (a
creature cast again the same turn is not seen).

NO BORROWED SHARE: a target's own target ("a spell or ability that targets a creature you control ..."), a mana
value other than the counted "mana value 1", and "creatures attacking you" read nothing, with their words.

NEVER A LOSS (decision 155; CR 118.9: nobody has to pay an alternative cost). An other cost that saves nothing
(a plot at the same cost, a dearer sneak, a sneak whose returned creature costs as much) answers 0
(`NOT_CHEAPER`), a zero answer on the meter. A second cast takes no other cost (CR 118.9a).

A NEW SET'S KEYWORD of this form is one row in `OTHER_COSTS` and one share in the file.

LEFT OUT, each keeping its word: "if you control a [type]" (the road's class 17: batch B8 owns the one
reading of "at least one of a kind"); an opponent's state; {X} in the other cost (Avacyn's Judgment);
differently named lands, Caves, card types in a graveyard, life lost, your creatures by power; web-slinging (no
cast counted). Convoke, delve, improvise, affinity and emerge stay the curve cap's (decision 78).

### BEFORE ANYTHING READS THIS NUMBER

- The shares come from decks that ran the card; a target of your own (Run Over's Mount or Vehicle) is high for an average deck.
- A kind of one card (a keyword, a mana value, damaged, blocking) is that card's own share.
- LOW in time: a cheaper spell is cast turns earlier, a plotted card is free on a later turn, madness keeps a
  discarded card, a sneaked creature enters attacking. No part reads any of these.
- The graveyard counts are the average deck's (G434 (7)): Tolarian Terror saves about 1.6 mana a cast here, 3.2 in the
  decks that ran it. The difference is fit.
