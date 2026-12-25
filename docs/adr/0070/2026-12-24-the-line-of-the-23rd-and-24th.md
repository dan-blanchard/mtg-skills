# The line of 2026-12-23 and 24: what was joined, and what the joining settled

Status: accepted. Date: 2026-12-24.

Amends ADR-0070. Some thirty slices were built side by side on the move to phase v0.148.0 and joined one after another. Each has its
own amendment; this one says what holds for the whole and is in none of them.

## What it holds

- **A word is no answer.** An effect beside a counted one is answered by a figure on that line, a zero that is the number's own,
  a learned kind that names it, or a word on a closed list that says who counts it
  ([0073's amendment](../0073/2026-12-23-a-word-is-no-answer.md), [who carries whom](2026-12-24-who-carries-whom.md)). The meter
  fell by this, and six slices of figures raised it again: pumps before bites, a Spawn's mana, life on combat damage, what an
  opponent gets, small boosts, Roles, tokens of a counted size, haste for a turn, fights a spell starts, pumps of a whole team.
- **The counts of the third batch**, made twice, each blind to the other: land types, dungeons, doors, copies,
  backs, adventures and Omens, gifts, tapped and cracked lands, looks at the top of a library.
- **What a card's own lines bring** to its own triggers, whom a condition is asked of, whose hits a creature of a kind brings.
- **A body's worth by its power and toughness**, point by point, in the place of bands
  ([its amendment](2026-12-24-a-body-is-worth-its-size-point-by-point.md)).
- **Our own parser's way in, and its first three rounds of rules**: a rule reads the printed sentence and may write one field over
  a node phase typed. Which object a word stands for ([its amendment](2026-12-24-which-object-a-word-stands-for.md)), the "if" of a
  sentence ([its amendment](2026-12-24-conditions-read-as-sentences.md)), and what an amount counts and what deals the damage
  ([its amendment](2026-12-24-what-an-amount-counts.md)) are read by their patterns now; eighteen fixes that each served one card
  are gone.
- **A card cast free saves its mana** as well as being a card, once it is really cast: discovered, cascaded, plotted, played from
  under a hideaway land ([its amendment](2026-12-24-a-free-cast-saves-its-mana.md)).
- **A carrier holds its own sentence alone**: a word that says who counts an effect no longer covers a second effect beside it, one
  attack is counted once, and a pile given up is the rest of the pile
  ([its amendment](2026-12-24-a-carrier-holds-only-its-own-sentence.md)).
- **The skills' pages are held to the code** by a test.

## What the joining settled

- A token's size has one home. The slice of counted sizes and the slice of the body curve both read it; the functions that say how
  large a token is, whether it lives and how long stand in `links/token_counts.py`, and `token_body_impact.py` asks them. A 0/0 that
  lives by its counters is read by its kind, one with a counted size by the curve.
- A figure two slices both move is worked out anew by hand on the joined code. Neither slice's own pin was right there.
- A check of the whole source (who may name whom, which file must be listed where) can turn red by a joining alone. Fifty-two such
  tests are run at each joining now.
- Two lines that each add a helper of one name join without a conflict, and the later one takes the earlier one's place: eleven
  cards lost a reading so, and the parser's comparison file showed it. The joining looks for names bound twice now. One name with
  two meanings, a field each line had added for another thing, is found by nobody but a reader: the parser's context holds
  `moved` (between which zones the event moved its object) and `moved_as` (what the instruction before did to the one it moved).
- What an event's object is asked may not be dropped in silence: four reads of the joined line did
  ([its amendment](2026-12-25-what-an-events-object-is-asked.md)), and the last look sent it back for them.
- The mix of what a deck plays is counted by kind of copy: plain creatures, adventurers and Omens are cast at different rates, so a
  check that compares a plain creature with the average of all has to put the kinds together first.

## What stands open

- Cards whose lines are known to be misread stay on a list by name and do not count as read. How many, by play, is said with every
  figure of the coverage, beside an estimate of the hidden ones.
- The token's step on the second and third turn and a body whose size changes with the turn: in the backlog, each with the way it
  errs.
- The token count still keeps only a card's best maker, also where two of its abilities each make one, and the parts of one ability
  that all happen at once are still compared and not added. Both are known, both are the next slices' work.
