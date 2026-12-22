# No line is worth nothing by decree

2026-12-22, the owner's decisions 159 to 170. They replace the no-value list of 2026-12-15 and its later additions.

The finish line excused a list of ability kinds as having no value. The owner challenged the idea: nearly everything on a
card has some worth, and a line that overrides the rules of the game surely moves the odds of winning. Counted that day over
limited's play: 882 cards (12.4%) carry a listed line. Most of those lines have their worth counted on another line of the
same card. But 156 cards (1.7%) had simply been called worthless, a plan was about to add 183 more (0.8%, the lines that
change the rules while in play), and 595 cards (6.8%) hold an ability we read only as "how often it happens", which adds
nothing to a card's strength either.

## Decision

Every line is one of two things.

- **Counted elsewhere.** The line names what carries its worth: another line of the card (an Aura's "Enchant creature", a step
  that unlocks abilities, convoke through the cost it cuts), or fit (devoid, partner).
- **A worth of its own.** Where no number measures it, the refit learns the worth from real games, by kind of line: a
  rule-changing line per turn in force, an event each time it happens. This takes in drawbacks on the card itself,
  firebending's combat mana, the small rule changes (the look at the library's top card, no maximum hand size, Read ahead,
  "can't be copied"), flash on a card that is no creature, and every kind read only as events.

How the learned worth is kept honest:

- Kinds with too few cards are pooled by what they do for the player: break a timing rule, multiply effects, limit the
  opponent, protect. The owner sees the groups and their cards before they are locked, and they are locked before any result
  is read.
- A benefit never counts below zero and a drawback never above it. A kind that runs into that bound is reported, because it
  may be a card we misread.
- Limited learns from 17Lands. Brawl learns its own from Untapped when its turn comes; Commander carries Brawl's, marked.

What follows from it:

- The coverage meter shows two numbers: READ (we know what the line does and how often or how long) and PRICED (it also has a
  worth). The refit starts at 95% read, because the refit is what prices the rest.
- Kicker and every other optional extra cost becomes its own way to cast the card, with its bigger effect, its cost and its
  later turn; each turn the better one counts, as for modal cards. This is done before the refit: until now what the extra
  cost buys was counted and the cost was not.
- The separate measurement of flash on noncreature cards is dropped.
- A card's details say of each line whether its worth was measured, learned from games or is unknown. The 0 to 100 score
  stays clean.

## Considered and rejected

- A hand estimate for each kind: nothing reads strengths before the refit, so it would be a guess nobody uses.
- Leaving small kinds unpriced: they are most of the rule-changing lines, and together they are not small.
- Letting a learned worth take any sign: a benefit can come out negative because the cards that carry it lose for another
  reason, and a reader would then see a better card score lower.

## Not done yet

The code still files these lines in one class, N, and calls it the no-value list; the meter still prints one number. That
slice, the pooled groups and the kicker slice are in the backlog.
