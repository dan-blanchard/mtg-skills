# Amendment (2026-12-23): the fit number

A deck's FIT on limited, in points of win chance (`links/fit.py`): its linked pairs at their
kinds' sizes and its shape, each less what the cards' strengths already hold. It takes the plan
column's place in the value readout (decisions 184, 187); `plan_value.py` stays until the
whole-deck test. Nothing the tuner decides by reads it.

- THE PAIRS: `r x [further x q2 x pairs + (first - further) x payoffs x the chance that a payoff
  and a supplier are seen]`, list by list (`data/fit_worths.json`, foretold on limited).
- THE LINE is what a copy USUALLY finds: the average deck's pairs of its list over its copies on
  that side (a payoff that wants life gained usually sits beside six suppliers), and NOT the
  plain average deck's supplies (2.6). It lies nearer the line counted card by card, in all
  but two of the twelve sets clearly so; a deck's fit by the one and by the other still differ
  by 1 to 4 points (the .1 set as a bar before the count is missed by both). A judge that has
  the by-card lines passes those to `pairs_fit` instead.
- ONE FUNCTION gives the line: `usual(card)`, points by kind, the sum over the lists the card
  stands in, and no deck in it. Fit takes it off and the strength that holds a card's usual
  partners adds the same figure, so a VALUE does not rest on where the line lies (a test holds
  it: other usual partners move every deck's value by one constant).
- A CHANGELING is a row of its own in the average deck: the pairs it makes over all the types
  its decks want (nearly four), not one ordinary supplier's place for each type.
- THE SHAPE: the pairing test's own figure (equal to it within .01) by one reference deck, the
  average of twelve sets; its line, by a card's groups, explains half of the by-card lines.
- REMOVAL, for the shape alone, is what counted when its cells were learned: damage, a fight,
  destruction, exile or a return to hand that can take a creature or any permanent not yours,
  and another player's sacrifice; no -X/-X, no move to the library, no answer to artifacts
  alone. `labels.is_removal` is wider and moved a deck by half a point. How far the built
  reading still is from the learned one: `data/fit_shape.json`, `meta.removal`.
- ZERO is the average of the real decks, by kind and in shape. A card's fit is the change when
  one copy gives its place to the average card; the cards' fits do not add up to the deck's.
- OUTSIDE LIMITED, and on limited outside 40 to 42 cards (99.4% of the games), the pairs are
  named and nothing is sized (decision 233), nor is it said how many a card usually finds.
- THE READOUT says each kind in plain words (`data/fit_words.json`): "4 cards here gain life for
  it, usually 6", "it gains life for 1 card here", "a second copy is here: you keep one".
- THE LEGEND RULE is charged here and nowhere else (`multipliers.py` and `need_reads.py` read it
  for an effect that COPIES a creature, never for a second copy in a deck).

BEFORE ANYTHING READS THIS NUMBER: the pairs' sizes were learned twice, by two programs that
agree, the shape's cells once; the average deck stands on the lists as corrected after the
sizes were learned; a type of a new set reads any type's usual partners; cards that search are
counted at sizes learned without them.
