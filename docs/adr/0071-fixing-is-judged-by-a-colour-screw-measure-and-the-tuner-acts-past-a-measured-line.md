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
   share the lands they find, a commander-identity land makes the identity (its own text: "one
   mana of any color in your commander's color identity"; with no commander it makes nothing,
   CR 903.4f: "that quality is undefined if that player doesn't have a commander. That part of
   the ability won't do anything"), a land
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
   .fixing_pass`, greedy on the deck's own number. Each step it groups the affordable adds by
   what each is to the measure in this deck (one land per class, the cheapest; the basics of
   each short colour always among them) and the cuts the same way, re-measures every add class
   in place of the first cut and the four best of them in place of every other cut, and takes
   the largest drop. A swap counts only as progress: a colour with lands to spare may give some
   up to help any short colour, but no colour is pushed past the line, or further past it,
   except to help the worst. For every colour whose own number rises by more than 0.002
   (stated), it may end at or under the line; it may end above the line only if the swap lowers
   the worst colour's number (the highest before the swap). The cut's reason is read off what
   the two lands make. Among the near-best (every swap that brings the deck to the line, or,
   when none does, those within 0.002 of the best) the swaps that lower the worst colour most
   (within the step), then the cheapest add: free first (a basic, a land the collection holds), then
   by price, with no drawback (no life a use) and then no condition (a Pathway counts as one:
   its face is fixed when played) first only among lands within 25 cents of the cheapest
   (stated); then the cuts' stated order. The pass is first run dry at each price ceiling of
   0, $0.50, $1, $2, $5 and none, and run for real at the cheapest ceiling whose result is
   within 0.002 of the best, so more budget never spends more for the same result. The basics of
   every colour of the deck are offered, not only the short ones' (a Forest for a Swamp black
   has to spare); what is allowed is the rule above's. It stops at
   or under the line, when no allowed swap lowers the number by 0.002 (and, when some swap would
   only by pushing a colour past the line without helping the worst, says which colour is worst and by how many lands short, the
   measure's own "short by"), or when its share of the
   swaps (a fifth), the tune's swaps or the land purse (the existing `LAND_BUDGET_SHARE` and
   `LAND_PRICE_SHARE`; in a wildcard build there is no land purse, and the wildcards left of each
   rarity, which every pass shares, are the limit) runs out. Cuts' stated order: a land making
   none of the short colours (the basic held most, then a land making no colour), then a basic
   of a short colour; never one the plan counts, never a nonbasic making a short colour; each
   swap keeps the land count. The tune's rejected adds (deck-forge's Reject) are never added;
   there is no rejected cut in any pass. An add's colour must be the land's own: a mana ability
   costing only {T} and at most 1 life a use in all (paid, damage or life loss: a pain land,
   City of Brass, Mana Confluence; not Tarnished Citadel's 3; the 1 is stated, the owner's to
   rule on), doing nothing but its mana and that harm, no condition but
   a land type the deck runs, no spend restriction, no colour an opponent's lands decide, on a
   land whose text is all read, that untaps, that enters without giving up a land, whose
   tapping gives an opponent nothing (Forbidden Orchard: stated), and that enters untapped in
   this deck and game (`card_classify.enters_untapped`: no "enters tapped", a shock land's
   choice, or an "unless" the code reads and the deck meets — "you control a land of type X"
   (a check land, Realm of Koh's basic land, and the same rule for a Tainted land's or a Verge's
   "activate only if") when a third of the deck's other lands are of the type, a reveal land
   when an eighth of its cards are, a bond land in a multiplayer game, a fast land and Starting
   Town's first three turns always, a slow or battle land when its lands are half the deck's;
   every other condition, a life total or a planeswalker, is a tapped land; the shares stated;
   River of Tears is a black source, its blue only on a turn with no land drop). The older
   `--land-swaps` pass reads the same: its candidates fell from 116 to 81 on Sultai Arisen and
   from 113 to 74 on Mardu Surge, all lands that in practice enter tapped there (a life total, a
   planeswalker, a legendary creature, a creature type the deck doesn't run, three other lands
   of a type)
   (`~/mtg/tuner-work/cause-graph/impact/old-pass-lost.txt`), as intended (`card_classify.own_land_colors(strict=True)`, `mana_base.fully_read`,
   `bounces_or_sacrifices`); the measure still counts the rest. A deck under the line is left
   alone unless `--land-swaps` is passed, which does what it did; past the line with the flag,
   the fixing pass runs first and the old pass after it, each with its own share of the swaps,
   the old pass reading the lands as the fixing swaps left them.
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
pass's step (0.002), share (0.2 of the swaps), its tie rule and the four adds re-scored against
the other cuts are stated. On the 13 decks of `~/mtg/tuner-work/cause-graph/impact/fixing-pass
-grid.txt` a five-colour deck takes about 40 measures a step, some 245 and 11 seconds a tune.
