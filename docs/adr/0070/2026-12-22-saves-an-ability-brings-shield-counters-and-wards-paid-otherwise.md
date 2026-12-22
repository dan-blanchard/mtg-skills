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
