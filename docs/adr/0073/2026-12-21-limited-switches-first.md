## Amendment, 2026-12-21: limited switches first

**Changed on 2026-12-22:** the 90% below is now 95% for the refit and 100% for the goal ([decisions 157 and 158](2026-12-22-limited-coverage-to-100-the-refit-at-95.md)).

**Changed again on 2026-12-22:** fit is tested before limited switches, not after, and whole decks decide ([decisions 173 to 198](2026-12-22-fit-is-learned-from-games-and-whole-decks-decide.md)).

The owner's decisions 130 to 152 (grilled in five rounds, the whole confirmed the same day). They amend points 2, 4 and 6 of
this ADR. What it left open was WHEN the numbers built since ADR-0070 start to order cards: today the tuner reads two of the nineteen
number families (creature removal, creature tokens); everything else is printed on request or read by nothing.

**The names.** STRENGTH is what a card is worth on its own (this ADR's own value), FIT is what it adds to this deck (plan
value), VALUE is the two together. These are the words a person sees; module names keep the older ones.

| step | what happens | waits for |
|---|---|---|
| 1 | limited's coverage goes from 70.3% to at least 90% of nonland play weight fully read, quick readings included | nothing |
| 2 | the exchange rates and kinds are refitted ONCE, on the lift that game length cannot enter, on the twelve practice sets; then the repo holds one strength a card, printed beside every swap by default, deciding nothing yet | step 1 |
| 3 | the one look at the thirteen sets; decks by strength against today's limited builder on the same real pools | step 2 |
| 4 | LIMITED SWITCHES: the best deck of each colour pair by strength, the pairs ranked, the person chooses | limited's bar |
| 5 | the 60-card formats Arena plays are measured, while fit is proven on limited games; once proven, limited reads it too | step 4 |
| 6 | BRAWL AND COMMANDER SWITCH, on value: strength AND fit | their bar |
| 7 | the 60-CARD FORMATS SWITCH, on value, and the old orderings are deleted | steps 5 and 6 |

Strength is shown as 0 to 100 among the cards played in that format, in five tiers. If fit fails on limited games too, or coverage
stalls under 90%, the question goes back to the owner.

**Limited's bar.** From the same real pools, decks picked by strength hold cards that won more than the ones today's builder
picks. The thirteen-set round is run once and reported; it stops the switch only if it shows the values WRONG, not if it ends
"not shown". Then five pools of the owner's side by side, old builder and new: sent to him, the switch goes ahead unless he
objects. It is the default at once, with no way back. The land, creature and curve rows stay as limits; the removal row goes,
because removal is measured directly. A card not fully read is ranked on what is read plus an average allowance, and marked.
Real win rates are shown beside a card where a set has them and never order anything. This replaces ADR-0055's "colour pairs on
equal footing".

**Brawl's and Commander's bar.** Strength and fit beat popularity on commanders neither has seen (a published
popularity-and-price score among the opponents), and a side-by-side look at the owner's own decks comes first. Commander has no
recorded games: it switches on Brawl's result, on its own board. The switch is made as limited's is: the default at once, with no
way back. The guards are four, not three: the land band, colour screw, the
removal floor and the curve cap, which strength cannot judge. Until then strength is shown there and orders nothing; the
deck-building assistant is told not to rank by it.

**Borrowed worths, always marked.** A cube deck reads limited's until the 60-card formats are measured, then the format closest
to its card pool. Modern, Legacy, Vintage and Premodern have no recorded games and read the closest Arena format's.

**deck-forge follows the tuner**, format by format: search, suggestions and the one-click limited deck. Strength also replaces the
hand-made card score of the simulated drafts. A live draft tool is a backlog item, for after the builder and the tuner have shown
that they work.

**Considered and rejected by the owner.** Brawl and Commander first (last week's order: their play data cannot confirm a change
this small); strength beside today's theme score as an interim there (they wait for both halves); retiring the old orderings
while 60-card formats have nothing in their place; using a set's real win rates to order cards when they exist; an opt-in or a
way back when limited switches.
