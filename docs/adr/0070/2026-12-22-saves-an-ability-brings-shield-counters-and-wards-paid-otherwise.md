### Saves an ability brings, shield counters and wards paid otherwise (batch B9, first half)

### Merged 2026-12-22

`slice-kit census --played` against base `4bc375fe0` (11,868 cards): the protection family alone moves, 181
cards; a board 254 cells gained, 0 lost, 6 status changes, 355 word changes. No other family moves.

The protection number read a keyword a card holds for its whole stay and an instant that saves one creature.
It now reads four more kinds, each the lasting keyword's own reading (`data/protection_inputs.json`: a save
works on the share of the departures it stops, no more) times one stated step. All QUICK PASS, points of win
chance, rows B9.1 to B9.6 of `data/quick_pass.json`.

- **A save a trigger gives until end of turn (B9.1).** It covers the turn it comes on: half a round a use
  (decision 61). Uses: decision 79's rules (its own entering once, a step one a turn, any other event
  `Board.event_rate`, turned face up at B6.10's factor), an attack trigger the measured M-T2 rows. On the
  card's own body its kept stay; on one creature of yours or a group the grants' first order on whom it
  reaches (the one-turn boost link of the same use says whom).
- **A save an activation gives (B9.2, B9.3).** Worth by the turns it is AVAILABLE (G249.9): the mana is held on
  the opponent's turn alone (half a round), at the share of your lands' mana a held ability may take
  (`Board.spare_mana`) over what it asks; nothing on the turn its source arrives. Regeneration (CR 701.19a)
  reads indestructible's causes. A use that gives something up (a permanent, a card, life) stays unread.
- **A shield counter the card enters with (B9.4).** CR 122.1c: the next destruction by an effect or damage is
  stopped and the counter is gone: indestructible's shares, each counter spent by the first answer it stops
  (a new link verb, `shield counter`; its count `ProtectionLink.counters`).
- **A ward paid otherwise than in mana (B9.5), or above {3} (B9.6).** Decision 87's figures by stated match: life
  reads ward {2}'s share of aimed casts lost, everything else (a card, a permanent, poison counters, a mixed
  cost) ward {3}'s. Life is NOT read as ward {1}: that cell rests on 20 casts and reads 3.5 times ward {2}'s,
  against the order of the taxes. What such a ward costs the opponents is no mana: unread.

What stays unread waits for its half or for a learned worth (ADR-0073, "no line is worth nothing by decree"):
its word says which fact is missing, never that the line has no value.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: a shield counter spent on damage that would not have killed; the answer a hexproof turns onto another
  creature (`REDIRECT_UNREAD`, decision 38's part, not built for uses); a chapter read as reached by every
  arrival; a tap ability whose creature also attacked; a ward paid in life (life can nearly always be paid).
- LOW: an activated save on your own turn; the arrival round; what the same use gives besides (power, lifelink: the boost
  number still leaves such a use to this family); a ward paid by a card, against what a card is worth;
  the mana held up is not charged either (HIGH, small).
- NOTHING: a save whose condition asks for the keyword itself (Odric, Lunarch Marshal; Bleeding Effect,
  Sproutwatch Dryad, Majestic Myriarch, Thunderous Orator); a save paid by giving something up, a narrowed single target ("target attacking Wolf"), protection
  from a quality, a save on a back face, a granted ward, a noncreature's own keyword, a modal or group
  instant, umbra armor, split second (CR 702.61a, to read "can't be countered"), a shield counter put on another.
- An own-body reading adds each source of protection apart (a shield counter beside a printed keyword): summed,
  not joint: HIGH where a card has both.
- SEVEN cards' line both saves and boosts and reads the save alone: the meter counts the line as read, the
  boost half is UNREAD (0.142% of play; B6b mends it): Foot Elite, Hardened Escort, Rampaging Spiketail,
  Reigning Victor, Patriot, Shield Wielder, Lotusguard Disciple, Luke Cage, Power Man.

## Merged (2026-12-22)

- The merge gate on `9e9076df6` (on main `f32f2024a`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 12248; body 5, boost 10935, death 8, draw 41, leave 21, mana 2, protection 2377; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 2083; boosts 1047 cards, 5226 cells (changed status 192, changed word 839, gained a figure 684, lost a figure 6, moved 239); card draw 29 cards, 57 cells (changed word 29, gained a figure 27); creature body 191 cards, 557 cells (changed status 191, lost a figure 1, moved 191); flash ambush 36 cards, 108 cells (changed word 36, gained a figure 36); mana 18 cards, 15 cells (changed word 18, gained a figure 15); protection 749 cards, 2137 cells (changed status 7, changed word 736, gained a figure 292, moved 8); removal 47 cards, 227 cells (changed word 14, gained a figure 46); second cast 14 cards, 96 cells (changed word 10, gained a figure 14); cards whose readout raised: base 4, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (e1a050179bfe)
- CI's checks (run the way CI sees the machine): 9 suites done, 23755 tests passed (20277, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 62.9% (7,013), the land drop 0.3% (35), partly 32.1% (3,582), unread 4.6% (512), other 0.0% (0)
  - nonland, play-weighted: covered 66.5%, the land drop 1.8%, partly 27.8%, unread 3.9%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.6% (505), partly 25.8% (187), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.6%, partly 11.0%, unread 2.1%, other 0.0%
  - nonland: 236 cards changed class (1.30% of play weight); covered +228 (1.22%), -3 (0.03%)
  - lands: 1 cards changed class (0.02% of play weight); covered +1 (0.02%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Gated as one stack of six half batches (B6, B10, B7, B4's growth half, B5, B9): the figures above are the stack's. A separate check compared every figure of the played pool with the batch it came from: the stack is the sum of its batches. Three cards are read no longer, each on purpose: Case of the Locked Hothouse and Case of the Lost Witness (a dropped permission is said to be unread), Fire Lord Zuko (casts no file counts).
