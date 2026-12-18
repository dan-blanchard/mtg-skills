## Amendment, 2026-12-17: the boost number: +1/+1 counters

Slice B1 of `drafts/design-boosts.md` (sections 1, 2.1, 2.2, 7's B1): the boosts family's
first NUMBER, `links/boost_impact.boosted(card, board)`, for the links held by +1/+1
COUNTERS. Every other boost link keeps its word and reads nothing. Read by nothing the
tuner uses; not scored.

### The owner's decisions it builds on

The rulings digest, "THE OWNER'S DECISIONS 29 TO 32", "THE OWNER'S THIRTEEN DECISIONS" (11,
13, 14) and the midday decisions (18, 25): a size boost reads the body file's BAND
DIFFERENCE, marked STATED, counted apart (29); a counter on "target creature you control"
goes on a fresh AVERAGE creature of yours each time (32); a figure only for the kind it was
measured on, else unsized with a word (13); own timing, carried worth on Commander (14); a
body's presence carried there (18); symmetric parts apart (11).

### The unit

Points of win chance per seen copy (`families.WIN_POINTS`, the body family's unit): the
change in the body file's STOCK of the creature a counter lands on. `r_k(t)`
(`data/body_presence.json`' `kinds.yours`, route B; past own turn 12 that turn's, stated)
is what one more creature of kind `k` at the end of own turn `t` is worth, its future
included; a counter landing on own turn `t` that moves a body of printed P+T `s` to `s + d`
is worth `r_{k(s+d)}(t) - r_{k(s)}(t)` (CR 122.1a: a +X/+Y counter adds X to power and Y to
toughness; CR 122.2: counters cease to exist when the object changes zones, so the counter
stays for the creature's stay, which the stock holds). `d` is (power + toughness) of one
counter times the counters of one use. A flier stays a flier; reach is one kind across
sizes; the top band (8 or more) holds every size above its edge. The counters placed are
beside, INFO, in their own unit (`families.COUNTERS_PLACED`), never added.

### The formula per kind (`boost_impact.Part.kind`)

`q(t)` is the shared machinery's uses per seen copy on own turn `t`
(`life_impact.reading` with the count-once ceiling, then `life_impact.uses`: the card's
turns out inside); every kind but the last is times the delivered share
(`life_impact.chance`, the owner's G6).
- ANOTHER (one creature of yours): `sum_t q(t) c(t) sum_{s,f} MIXb_t(s,f) Dr`, the
  BOARD-weighted mix (one creature picked); `c(t)`: 1 for a creature's own ability (it can
  target itself), `P(N >= 2 | N >= 1)` where it says another, `P(N >= 1)` for a spell, a
  noncreature or a use from the hand. A link of either side is read aimed at your own. A
  watched entering creature ("it") of a NONCREATURE's trigger (The Great Henge) reads
  `P(N >= 1)`, though its trigger guarantees it; a creature's own trigger already reads 1 (an
  under-read of 6 to 16%).
- A GROUP (each creature of yours): `sum_t q(t) E(t) sum MIXe_t Dr`, the ENTRY-weighted mix;
  `E(t)` = `E[N | N >= 1]` for a creature's own ability, `E[N - 1 | N >= 1]` for "other",
  `P(N >= 1) E[N | N >= 1]` otherwise; a narrowed group (a creature type, colourless,
  tokens) times its share, at its own mix. A group of both sides reads its yours part; its
  theirs part is unsized (11).
- ITSELF: `sum_t q(t) E_j[r(t; s0 + d(j+1)) - r(t; s0 + d j)]`, `j` the placements before
  `t`: an exact sum over each arrival's own turns out (`impact.arrival_profiles`), each own
  turn's uses independent (stated; a whole part and one more at its fraction); a link
  counted once places once at `j = 0`.
- ENTERS WITH counters (CR 614.1c: "enters with" is a replacement): `sum_a A(a) Dr(a; s0 ->
  s0 + d)`, `A(a)` the copy's arrival (`arrivals_impact.arrival_rows`); no delivered share.

The card: the sized links' points added over separate abilities, the best within one
(`impact.sum_by_ability`).

To read the uses, a boost link now carries its ability's use facts, as the enter and
graveyard links do (`boosts._with_use_facts`). Its `repeatable` now takes the shared
conservative rule (`card_blockers`, an object's one-shot trigger): on the played counter
cards, 52 links of 31 cards moved from repeatable to not (Agonasaur Rex's cycling, Forum
Familiar's turning face up, the transforming cards). A back face's links say "it transforms
first". The proof kit's facts dump holds no boost link, so its "link facts 0" does not
cover this; nothing but `families.py` and this number reads a boost link.

### The body is never counted twice

`body_presence.presence` prices the PRINTED body: its kind's rents over the copy's own
turns out. This number prices only the difference between the grown kind's stock and the
printed kind's, from the turn a counter lands. Their sum is the grown body. `presence` is
unmoved on every card (the quick comparison). The kinds' rates are GROSS: a band's rate
already holds its self-growers' average growth, a partial double count, stated, marked on
each ITSELF and ENTERS part (`boost_impact.GROSS`), netted at the refit.

### What is measured, carried and stated

- MEASURED on limited (carried to Brawl and Commander): the kinds' stocks; your creatures'
  P+T x fly mix by own turn, entry- and board-weighted, and the creature count, from the
  creature-mix run M-B0, re-derived and equal (`data/boost_inputs.json`, 100,382 bytes,
  written by `impact/boost-number-b1/boost_inputs.py`, each source named with its sha256:
  yours only, own turns 1 to 12, P+T in the top band pooled, the colour, token and type
  cells the played counter links name on a group, thin ones null; keys `meta`, `mix`
  (`entry`, `board`), `count`, `names`, `narrow`, `known_answers`).
- Brawl and Commander: their own uses, turns out, arrival and creature count
  (`Board.spread`, rough: stated); the mix and every stock carried.
- STATED: every part (the band difference, decision 29); the tail past turn 12; the
  independent per-turn uses of a self-grower; the delivered share.

### Unsized (0, each with its word, `boost_impact.WORDS`)

An X, a counted or a doubled amount (the four cards the B0 amendment lists as reading a
group as one creature, Bristly Bill, Kalonian Hydra, Court of Garenbrig and Hulk, are all
doublings: their wrong `who` never reaches the number); a keyword counter; a counter on an
opponent's creature or a -1/-1 counter; a move of counters; a narrowed PICK (the mix has no
board-weighted narrowed cell); a narrowing the mix has no cell for; a thin narrowed group (a
type whose own printed creatures are under the floor on any own turn); a conditional
placement; the creature an Aura or Equipment is attached to; a granted ability's; each
creature of yours entering with counters; an unread body (0/0, */*); no creature body; a
body in the top band or of reach (a counter gains it nothing: said, not hidden); a counter
that crosses no band (the step); a counter on a card that spends the counters it puts on
itself (`boost_impact.SPENT`, G210: below).

### The census (played pool, nonland; `impact/boost-number-b1/census.py`, `census.txt`)

1,171 played cards hold a counter link (8.59% of nonland play weight); 614 have a sized one
on limited (4.92%): another 311 cards (2.55%), itself 212 (1.55%), a group 89 (0.85%),
enters with 9 (0.03%). Unsized by word, the heaviest: a conditional placement 179 (1.17%), a
counted boost 120 (0.79%), no band crossed 73 (0.55%), a keyword counter 38 (0.41%), a
doubling 22 (0.36%), X 45 (0.33%), an unread body 39 (0.28%), a narrowed pick 36 (0.18%), the
top band 26 (0.10%). Coverage against the baseline (`coverage-summary.txt`): nonland, 312
cards changed class (2.16% of play weight), covered +274 (1.71%); and 6 lands (0.45% of
land weight), covered +6. The fix round's spent counters take 9 sized cards back to 0
(0.0095%: below).

### The hand examples (`impact/boost-number-b1/hand.py`, `hand.txt`; limited, Commander)

Luminarch Aspirant 5.88 (5.86), 2.63 counters placed, beside its body's 8.85. The design's
own 9.91 (one set's mix, a copy cast on turn 2 for certain, no delivered share) was
PROVISIONAL: this is 4.03 lower (41%), almost all of it the per-seen-copy arrival (`q(2)`
0.28, not 1) and the delivered share; the turn-5 term per counter is 2.41 against its 2.29.
Basri's Solidarity 3.80 (3.87); Triskelion 4.84 (6.81); Warden of the Grove 5.40 (6.10).

### BEFORE ANYTHING READS THIS NUMBER

1. Every part rests on a STATED reading of a printed table for a changed body (decision
   29), an association, deck and pilot held, and GROSS; M-G (the boost sources' own rate)
   replaces it.
2. PRINTED size only: the mix counts a creature already grown in play at its printed P+T,
   so a counter's crossing into the top band is over-read (a second boost on a board most).
3. Boost decks are wider and smaller than the all-decks mix: their counters are read on
   creatures too big and too few (direction stated; the restricted mix is M-G's).
4. The END of own turn: a main-phase placement lands between the start (1.644 creatures at
   own turn 5) and the end (2.340): the count and size are read high for it.
5. The band reading is a step: +2/+0 and +1/+1 read alike; a 1/1's first counter reads 0;
   a large body gains nothing more. From the mix, a counter crosses a band on 0.58 / 0.51 /
   0.46 of your creatures at own turns 3 / 5 / 8 (board-weighted), worth a gap of about 4.2
   to 4.7 points each. A 1/1 or a 3/2 reads 0, a 2/1, 2/2 or 3/3 a full gap.
6. Brawl and Commander carry the mix and the stocks; Commander's bodies are bigger, so its
   crossings into medium are over-read and into large under-read; its creature counts are
   rough engine figures.
7. The unread share of the mix (0/0s grown by counters, mostly tokens) reads 0.
8. Riot (a counter or haste, its controller's pick) is read as the counter.
9. A creature's own ability reads your creature count GIVEN ONE OR MORE (the merged
   `Board.spread(out=True)`). A board that holds the source is larger (size-biased):
   another creature exists 0.485 against 0.675 at own turn 3 (0.776 against 0.910 at 5),
   and "each other creature" reads 0.58 against 0.88 (1.48 against 2.06). It under-reads
   "another" and groups by 15 to 50% early, stated (G210: for the owner, a cross-family
   input, its own slice).
10. A card that spends the counters it puts on itself (Triskelion's ping, read by the
    removal and life numbers) is UNSIZED with a word (G210): kept here for its whole stay
    they would be an over-read; netting them against their uses is not done.

### Odd offers, as the coordinator decided them (G210)

- The delivered share on a placement (G6's "every effect that is not removal") is KEPT:
  every family applies it (Luminarch Aspirant 5.88; 6.19 without it).
- The unread share of the mix gains 0, KEPT (the arrivals number's rule; renormalising over
  the read entries, 6.12, would borrow a figure).
- Riot is read as its counter (Gruul Spellbreaker, Spider-Punk: sized). Nothing reads its
  haste arm (`presence(...).arrival_attack` is None on both), so nothing is counted twice.
- A counter on the creature a trigger watched ("put a +1/+1 counter on it": The Great
  Henge) reads the board's average creature, with `c = 1` decided; the code still reads
  `P(N >= 1)` (the ANOTHER line above: an under-read of 6 to 16%) until a link fact names
  the watched object (backlog). The arriving creatures' own mix is M-G's.

### What the fix round changed (G210)

- Tests (`tests/mtg-utils/test_links_boost_impact.py`, `test_links_boosts.py`): "another
  target creature" (Will Riker, Assuming Command: `P(N >= 2 | N >= 1)`; the review's M2,
  read as any, now fails it), a narrowed group at its own cell's share and mix (Thalia's
  Lieutenant), and `_with_use_facts` (from the hand, an object's one-shot trigger, cast, a
  back face); hand values `impact/boost-number-b1/fix-round/hand2.py`, the mutations in
  `fix-round/mutations.txt`, each failing.
- A card that spends the counters it puts on itself: a cost or an effect of its own that
  removes counters of that kind (or of any kind) from itself (`deaths.removes_own_counters`,
  over the cost leaves `deaths._spent_counter` read, and `RemoveCounter` effects on itself)
  marks its counter links on itself (`BoostLink.spends_own_counters`); the number reads
  them 0 with `boost_impact.SPENT`, after the body's own words. 35 played cards are marked
  (0.16% of nonland play weight); 9 that were sized read 0 (0.0095%): Slogurk, Undergrowth
  Champion (an effect), Brigone, Barkhide Troll, Ghost-Spider, Triskelion, Purestrain
  Genestealer (an effect), Haruspex, Crystalline Crawler (`fix-round/spent_census.txt`).
  The enters-with test is Gruul Spellbreaker's (riot).
- The proof kit's facts dump does not yet hold the boost or protection links: more than a
  small change (`verdict.FACT_KEYS`, `KITHASH`), so it is a backlog entry of its own.

## Merged (2026-12-17)

- Reviewed independently, a fix round by a third agent, the round verified by the reviewer
  ("merge after one text fix": applied). The coordinator's gate on `e48a6bc78`
  (`impact/boost-number-b1/coordinator-gate-e48a6bc78.txt`): against main `5d69c7991`'s
  baseline NUMBERS no card moved, LINK FACTS 0, need-read numbers none: nothing the tuner
  reads moved, so no scoring run; CI's checks passed (17,723 and 3,023 tests).
- COVERAGE (`proof-kit coverage --against` main's): 308 played nonland cards change class
  (2.16% of play weight), 270 of them to covered (+1.71%), none from it; played nonland
  cards covered by a number 44.1% of play weight (42.5% before), partly 43.5%, unread
  10.7%. Every figure of this number is STATED.
