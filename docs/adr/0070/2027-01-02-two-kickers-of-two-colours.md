# Two kickers of two colours: how often both colours stand, by the set's counted land types

A card kicked twice (CR 702.33b, 702.33d) asks two colours beside its own. The rarer kicker's own count was multiplied by a stated .3,
picked because the figure it gave looked right. The set's own count settles it where there is one.

- **The input**: `board_counts.json`'s `basic_types`: how many of the five basic land types (CR 305.6) stand among your lands at the end
  of your own turn t, counted in DMU, FDN, MOM and OTJ. MEASURED, for the average deck of the set.
- **The step** (`how_many.named_types`, `ways._all_of_them`): with n types there, one is taken for the card's own colour and the other
  n - 1 for any of the four left, EQUALLY LIKELY. A named one then stands on (n - 1)/4 of those turns, two named ones on
  (n - 1)(n - 2)/12; the share is the second over the first, over the turn's counted n. DMU: .33 on turn 3, .45 on turn 5, .54 on
  turn 8, .61 from turn 12.
- **What is ASSUMED**: that equal likelihood. Nobody counted which types stand. LOW: a deck takes up a colour for the card's sake, and
  a land that makes a colour without a basic type is not in the count.
- **A card of a set with no such count** keeps the stated step and says so (`errs.TWO_COLOURS_STATED`, HIGH: three sets of two-colour
  decks count .07 to .14 on turn 5). No figure of a card asks it today: Wastescape Battlemage's two lines ask one kicker each.

## BEFORE ANYTHING READS THESE NUMBERS

2 of limited's 7,226 cards (`impact/mend-next-94/moved.tsv`, each worked by hand), none on Brawl or Commander: Archangel of Wrath (removal
.337 to .379, life aimed .944 to 1.061) and Temporal Firestorm (creatures kept .100 to .106, points .566 to .596).
