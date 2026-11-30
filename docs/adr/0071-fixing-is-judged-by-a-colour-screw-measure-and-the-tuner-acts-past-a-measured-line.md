# Fixing is judged by a colour-screw measure, and the tuner acts past a measured line

`mana_audit` compared each colour's share of the deck's pips with the share of lands making it
and warned past 5 points. That is a comparison of shares, not a chance of anything, and nothing
said "add fixing". The tuner's land pass (`--land-swaps`, opt-in) traded tapped lands and surplus
basics for untapped lands and never offered a fetch land.

**Decision** (Dan, 2026-11-30):

1. **The measure.** `_analysis/colour_screw.py`: for each spell, the chance it can't be cast on
   its earliest turn for lack of colour, given the deck has hit its land drops. Among the cards
   seen by turn N (its mana value; CR 103.8a / 103.8c for the draw), no matching of its pips to
   the sources seen (a hybrid pip is paid by either colour, CR 107.4e; `{2/W}` and Phyrexian
   pips by none, CR 107.4e / 107.4f). Sources are read for the deck they are in
   (`card_classify.mana_source`, `DeckLands`): a fetch makes what it can find there, fetches
   share the lands they find, a commander-identity land makes the identity (CR 903.4f), a land
   that copies another's mana (Reflecting Pool) is a second source never the first, a colour
   every land gains (Urborg, Chromatic Lantern) is read exactly, a nonland source counts only as
   often as the deck can cast it. Exact (hypergeometric over classes of sources, Hall's
   condition) and deterministic. The deck's number is the copy-weighted mean over its nonland
   spells, the commander counted once. `mana_audit` prints it beside the colour balance, whose
   fields it keeps.
2. **The line is 0.15** ("the level where the loss shows in every set"). E22
   (`~/mtg/tuner-work/cause-graph/e22-colour-screw.md`): over 4.9 million 17Lands draft games,
   the measure tracks the colour screw players had (rank correlation +0.52 over 804,169 decks);
   against games of the same skill, colour count and card quality, decks past 0.15 lose, past
   two standard errors in each of six sets. 0.12 was the other candidate: the pooled loss starts
   there (-0.25 ± 0.07 within colour count) but holds past two standard errors in only three
   sets of six.
3. **The tuner acts only past the line.** A deck whose number is over 0.15 gets fixing land
   swaps on its own, with no flag, and only as many as bring it back under: `_tuner/mana_base
   .fixing_pass`, greedy, each candidate swap re-measured exactly and the best drop taken, until
   the deck is at or under the line, no swap lowers it by 0.002, or its share of the swaps (a
   fifth) or the land purse (the existing `LAND_BUDGET_SHARE` and `LAND_PRICE_SHARE`) runs out.
   Cuts: a land making none of the short colours first, never one the plan counts, never below
   the land band (each swap keeps the count). A deck under the line is left alone unless
   `--land-swaps` is passed, which does what it did; past the line with the flag, the fixing pass
   runs first and the old pass takes what is left of the land budget.
4. **Lands only.** The pass swaps lands. Nonland fixers (a Signet, Cultivate) come through the
   ramp row, not here.
5. **Every format family.** The pass is about lands, not roles, so it runs in Competitive Brawl
   (no role rows) too, and in limited over the opened pool (an add a basic or a pool card).

**Limits.** The line is measured on draft decks (40 cards, two players); Commander's is not
measured, and none of the 55 precons the scoring runs use is past it as printed, so this changes
no scoring run. The measure asks each spell on its earliest turn (the harshest case), does not
model mulligans, alternative costs, Treasures or tapped lands (tempo, not colour), and states its
reading of a few cards (a chosen colour, "colours among your permanents", a filter, a land-type
condition). The fixing-to-win-rate results behind it are associations in draft, not causes. The
pass's step (0.002), share (0.2 of the swaps) and adds scored per step (12) are stated.
