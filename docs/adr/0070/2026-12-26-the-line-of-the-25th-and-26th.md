# The line of 2026-12-25 and 26: what was joined, and what the joining settled

Status: accepted. Date: 2026-12-26.

Amends ADR-0070. Some thirty slices, built side by side on the line of the 24th and joined one after another. Each has its own
amendment; this one says what holds for the whole and is in none of them.

## What it holds

- **A card's own counts come before a pooled one.** In limited, 6,814 cards' printed lines carry what the game logs say of
  their own copies: how often a line is used, how often its offer is taken, how often the card is cast and when
  ([the key and the loader](2026-12-24-a-cards-own-counts.md), [its uses](2026-12-25-a-counted-line-is-used-as-often-as-it-was.md),
  [its casts](2026-12-25-a-counted-card-is-cast-as-its-own-copies-were.md),
  [its offers](2026-12-26-an-offer-is-taken-as-often-as-what-it-gives-is-seen.md)). A card read there stands beside the decks of
  its own sets ([its amendment](2026-12-25-a-card-reads-its-own-sets-and-a-line-its-condition.md)).
- **What one use does at once is added**, in every family, and never more than there is to take
  ([its amendment](2026-12-24-what-one-ability-does-at-once-is-added.md)). The options of a choice, the arms of an "instead" and
  uses that share a price are still compared.
- **Every price is charged once, by somebody**, as often as it is paid ([its amendment](2026-12-25-every-price-is-charged-by-somebody.md)).
- **A counter's worth is measured** on the same creature with and without it
  ([its amendment](2026-12-25-what-a-counter-adds-is-measured-on-the-same-creature.md)).
- **A condition is asked once, of its own line**, and an event is only what it asks
  ([its amendment](2026-12-25-a-condition-is-asked-once-and-of-its-own-line.md),
  [groups and events](2026-12-25-a-group-is-all-of-it.md)).
- **Our parser's second and third round of rules**, and the first slots of its own for facts phase has no place for, each with a row
  in the list for phase (`docs/plans/phase-upstream-issues/our-parser-rules.tsv`) and a test that fails once phase has one.

## What the joining settled

- Off limited a count of one format is not carried over: an event that waits for a creature type of yours reads half your creatures
  there, a stated figure ([its amendment](2026-12-25-an-event-that-waits-for-a-type-of-yours.md)).
- A size nobody counted is no "no". The rows a tuner reads (removal, sweeps, need pages) ask what a card does, and leave the
  question of its size to the number.
- A hand figure of a test is worked out before the code's is read. Four ranges were found out of date by GitHub's run of a joined
  line and were worked out blind again.
- The merge check stays as strict as it was: after a review only markdown under `docs/` may change.

## What it leaves

The value of a second cast by its cost, boosts and planeswalkers' mana that read no count of their own yet, and the lists of the last
two looks: `docs/plans/backlog.md`.

## Merged (2026-12-26)

- The merge gate on `9091988fdedf563dcb9669cedd4931defdadd239` (on main `811e00b79`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 1111 cards; events on 1096 cards; removal_row on 66 cards; theirs on 1462 cards; wipe_row on 2 cards; yours on 1576 cards; label booleans on 8 cards; lanes on 37 cards; need pages (Commander board): 44 in order, 44 in values, 638 needs on one side only; need pages (Historic Brawl board): 23 in order, 23 in values, 380 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 1111, events 1096, gained 1552, mana 273, removal_row 66, theirs 1462, wipe_row 2, yours 1576
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 27498; body 2858, boost 11169, death 6280, draw 8433, labels 8, labels (link facts under a label only) 1257, leave 9833, mana 3470, protection 2403; loose or errored: 0
  - LINK VALUES: cards differing 3132; body 691, draw 1594, mana 261, removal 920; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 15713; arrivals 477 cards, 1563 cells (changed status 2, changed word 352, gained a figure 30, lost a figure 4, moved 416); bodies made (no token) 259 cards, 494 cells (changed word 114, gained a figure 18, moved 239); boosts 7731 cards, 28021 cells (changed status 44, changed word 1091, gained a figure 628, lost a figure 152, moved 6982); card draw 2949 cards, 4889 cells (changed status 260, changed word 1591, gained a figure 129, lost a figure 235, moved 2500); cost changes 329 cards, 797 cells (changed word 130, lost a figure 1, moved 325); counterspells 45 cards, 71 cells (changed status 4, changed word 7, gained a figure 3, moved 34); creature body 4137 cards, 4758 cells (changed status 242, changed word 49, gained a figure 8, moved 4129); creature tokens' bodies 1556 cards, 2360 cells (changed word 563, gained a figure 6, moved 1527); creatures taken 48 cards, 169 cells (changed word 20, gained a figure 5, moved 42); effect events 758 cards, 1206 cells (changed word 504, gained a figure 15, lost a figure 16, moved 721); flash ambush 132 cards, 249 cells (changed word 3, lost a figure 3, moved 129); graveyard 144 cards, 168 cells (changed status 11, changed word 90, gained a figure 1, moved 141); life 1493 cards, 2777 cells (changed status 67, changed word 837, gained a figure 58, lost a figure 224, moved 1203); locks 47 cards, 205 cells (changed word 7, gained a figure 2, lost a figure 5, moved 40); mana 887 cards, 1888 cells (changed status 31, changed word 249, gained a figure 5, lost a figure 6, moved 871); mill 236 cards, 335 cells (changed status 17, changed word 108, gained a figure 12, moved 223); prices 230 cards, 690 cells (gained a figure 230); protection 563 cards, 3633 cells (changed status 19, changed word 115, gained a figure 104, lost a figure 23, moved 447); removal 3008 cards, 11753 cells (changed status 88, changed word 1272, gained a figure 187, lost a figure 135, moved 2663); second cast 203 cards, 649 cells (changed word 14, gained a figure 9, lost a figure 22, moved 184); taps 186 cards, 336 cells (changed status 4, changed word 108, gained a figure 9, lost a figure 2, moved 173); tokens 1110 cards, 1601 cells (changed status 6, changed word 515, gained a figure 3, lost a figure 1, moved 1095); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 37 ["All Suns' Dawn", 'Aven Soulgazer', 'Bloodstone Goblin', 'Concert Kaboomist', 'Desolation', 'Devout Harpist', 'Disorienting Choice', 'Ephara, God of the Polis', 'Grave Scrabbler', 'Invasion of Fiora // Marchesa, Resolute Monarch', "Jhoira's Timebug", "Lord Skitter's Blessing", 'Marrow Chomper', 'Mega Flare', 'Miracle Worker', 'Niv-Mizzet, Guildpact', 'Oblivious Bookworm', 'Piety Charm', 'Pyramids', "Rogues' Gallery", 'Savaen Elves', 'Shackles of Treachery', 'Shellshock', "Sigarda's Vanguard", 'Sigardian Zealot']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 505 needs; needs on one side only 638; pages changed in order 44; per-card values changed 44; commanders' need lists differ True
  - NEED PAGES (Historic Brawl board): 344 needs; needs on one side only 380; pages changed in order 23; per-card values changed 23; commanders' need lists differ True
  - source stamp: equal (7a857aa5a2a9)
- CI's checks (run the way CI sees the machine): 9 suites done, 33117 tests passed (29639, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - READ (nonland): 77.2% of play (8,158 of 11,142 cards)
  - PRICED (nonland): 61.0% of play (6,164 of 11,142 cards)
  - OWED (nonland): 0.1% of play (33 of 11,142 cards)
  - READ (lands): 90.3% of play (606 of 726 cards)
  - PRICED (lands): 84.1% of play (541 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 95.5% of play (5,920 of 6,832 cards)
  - limited: PRICED (nonland): 77.8% of play (4,509 of 6,832 cards)
  - limited: OWED (nonland): 0.0% of play (2 of 6,832 cards)
  - limited: READ (lands): 98.8% of play (363 of 394 cards)
  - limited: PRICED (lands): 93.7% of play (328 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 402 cards changed class (3.03% of play weight); covered +285 (2.34%), -106 (0.65%)
  - lands: 3 cards changed class (0.19% of play weight); covered +2 (0.11%), -1 (0.08%)
- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED.
- Not scored, by the owner's decision of 2026-12-25 (no scoring runs until Commander reads the new numbers). In its place every card whose labels move was read against its text: 37 cards' signals, 8 cards' removal label, the 66 cards that come to or leave the removal row and the 2 of the board-wipe row, the need pages (the copies of a card in a graveyard, or that keep a name of their own, leave the pages of a commander's death: no legend rule meets them), and 7 of 175 theme presets (16 places). None was wrong.
