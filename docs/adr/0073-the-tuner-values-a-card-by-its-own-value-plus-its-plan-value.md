# The tuner values a card by its own value plus its plan value

The tuner orders cards three ways today: a template job's candidates by a job read blended with
play-rate (ADR-0060, ADR-0063), theme cards by a synergy score, and cuts by a queue with
protections. Each was fitted or tuned against upgrade guides and play-rate, and most fixes were
disputes over hand-drawn boundaries. ADR-0070 began deriving what a card does from the rules and
the parsed cards, as links with numbers on a measured board.

**Decision** (the owner, 2026-12-14 and 2026-12-15, grilled twice):

1. **One value, two parts, in chance of winning.** Every card in a deck has an **own value**
   (what its own text does over a game, from the links' numbers, turned into points of win
   chance by exchange rates, life an input) and a **plan value** (what the deck's value loses
   without the card). The **plan** is the deck's payoffs and the events they wait for, read off
   the whole list with the commander as one always-available card, plus payoffs the builder
   declares by naming cards or a theme. Values do not add up across cards; a swap is ranked by
   the change in the whole deck's value.
2. **It orders everything; rows become guards.** Own value plus plan value orders every add, cut
   and upgrade. Job reads, the synergy score and the play-rate blends retire as orderings once
   the value is refit. Three **guards** stay, because they are about a deck functioning at all:
   the land band, colour screw (ADR-0071) and the removal floor. Combo pieces, commander
   multipliers and at-floor closers stay protected only until plan value covers them.
3. **Adopted on its merits, refit at the end.** The idea no longer waits on a test passing. The
   link work is the build-out of the value's data sources; the measurement tests are the
   remeasuring and refitting step once those are ready, and the exact formula is expected to
   change then. A first test (20 Historic Brawl commanders, 2026-12-15) passed its bar on own
   value alone; run today the plan value is a lower bound, because it covers only the event
   families the links read.
4. **The finish line for the data sources.** 100% of the **played pool** is **covered**. The
   played pool is the cards behind 99% of played card slots on the Historic Brawl ladder (about
   9,100 nonland cards in the period measured) plus every card of the printed precons and their
   upgrade guides. A card is covered when each of its abilities has a link with a number in
   some family, or is on a short, reviewed list of things with no value of their own. A stated
   number counts, and the coverage census reports measured and stated coverage apart.
5. **The order of work.** Facts and numbers first, in the order a play-weighted coverage census
   gives. A lane key is switched onto the links only where that comes free with a facts slice or
   deletes a text bridge. No more work goes into the orderings that retire, except a fix the
   value also reads, a change to a guard, or a bug that produces a wrong swap today.
6. **Where it lives and when it switches.** The value's code is built in the repo, read by
   nothing in the swap loop until the refit; `deck-tune` shows it early as a readout that gates
   nothing. The refit uses limited data for the exchange rates and Historic Brawl for
   whole-deck ordering; Historic Brawl and Commander switch first, Commander on its own boards
   with Brawl's fit carried and marked. The tuner's decisions still never read per-card results
   from play (a yardstick only), and the upgrade guides stay reported, never a gate.

**Considered and rejected.** Keeping the three orderings and improving each (the boundary
disputes do not end); waiting for a confirmatory test before adopting (a test on partial
coverage can pass but cannot fail informatively); a finish line of every legal card (most of the
work would be on cards nobody runs); counting a card as covered once any ability is read (a card
could count while its main ability is unread).

## Amendments

Each amendment is its own file under [`0073/`](0073/), in the order it was written. A new
amendment is a new file there, named `YYYY-MM-DD-<title>.md` and opening with its
`## Amendment, <date>: <title>` heading; code and docs refer to an amendment by that title.

- 2026-12-16: [the value readout](0073/2026-12-16-the-value-readout.md)
- 2026-12-18: [the leave words](0073/2026-12-18-the-leave-words.md)
- 2026-12-18: [its own tapped entry](0073/2026-12-18-its-own-tapped-entry.md)
- 2026-12-19: [the quick pass: the status and the no-value list's new kinds](0073/2026-12-19-the-quick-pass-the-status-and-the-no-value-lists-new-kinds.md)
- 2026-12-20: [the payoff waits: casts](0073/2026-12-20-the-payoff-waits-casts.md)
- 2026-12-20: [the payoff waits: deaths](0073/2026-12-20-the-payoff-waits-deaths.md)
- 2026-12-20: [a plan part carries its side](0073/2026-12-20-a-plan-part-carries-its-side.md)
- 2026-12-21: [limited switches first](0073/2026-12-21-limited-switches-first.md)
- 2026-12-22: [limited's coverage goes to 100%, and the refit starts at 95%](0073/2026-12-22-limited-coverage-to-100-the-refit-at-95.md)
- 2026-12-22: [three lines with no value of their own](0073/2026-12-22-three-lines-with-no-value-of-their-own.md) (changed the same day by the next)
- 2026-12-22: [no line is worth nothing by decree](0073/2026-12-22-no-line-is-worth-nothing-by-decree.md)
- 2026-12-22: [read and priced](0073/2026-12-22-read-and-priced.md) (the meter's states: priced, learned, counted elsewhere, owed; the learned groups)
- 2026-12-22: [fit is learned from games, and whole decks decide](0073/2026-12-22-fit-is-learned-from-games-and-whole-decks-decide.md)
- 2026-12-23: [the wants and the supplies](0073/2026-12-23-the-wants-and-the-supplies.md)
- 2026-12-23: [the linked pairs a deck holds](0073/2026-12-23-the-linked-pairs-a-deck-holds.md)
- 2026-12-23: [the lists corrected, and twenty-three kinds more](0073/2026-12-23-the-lists-corrected-and-twenty-three-kinds-more.md)
- 2026-12-23: [the fit number](0073/2026-12-23-the-fit-number.md)
- 2026-12-23: [a word is no answer](0073/2026-12-23-a-word-is-no-answer.md)

**Consequences.** The remaining ADR-0070 work is ordered by coverage, not by lane family. The
parser pin bump is reconsidered when the census shows how much of the gap is the parser's.
Combos are the first alternate win route for plan value after the base case.
