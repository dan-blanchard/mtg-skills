## Amendment, 2026-12-16: the arrivals number: the graveyard supply and one-shot reanimation

The first piece of the enters family's number (the design
`~/mtg/tuner-work/cause-graph/drafts/design-counter-and-arrivals-numbers.md`, PART B,
slice A1): a pinned data file of the measured graveyard supply and
`arrivals_impact.arrivals(card, board)` for a ONE-SHOT reanimation and an each-player put.
Read by nothing: no lane, existing number, need page or swap moves, and it is not scored.

### The rules

`rules-lookup` on `comprehensive-rules-20260619.txt`:

- CR 110.2a: "If an effect instructs a player to put an object onto the battlefield, that
  object enters the battlefield under that player's control unless the effect states
  otherwise."
- CR 603.6a: "Enters-the-battlefield abilities trigger when a permanent enters the
  battlefield."
- CR 400.7: "An object that moves from one zone to another becomes a new object with no
  memory of, or relation to, its previous existence." (A put begins a new stay: the body
  presence's first stay is the cast copy's, never this number's.)
- CR 111.7: "A token that's in a zone other than the battlefield ceases to exist." (No
  token is an arrival here.)
- CR 404.1: "A player's graveyard is their discard pile." (The supply is each player's own.)
- CR 103.5: "starting hand size, which is normally seven" (the file's `opening_hand`, for
  slice A6).

### The unit (the owner's question Q3, on its recommended reading)

ARRIVALS AS EVENTS (cards put onto the battlefield, per seen copy, over a game), creatures
and noncreatures apart, yours and an opponent's apart, with the PRESENCE of the creatures
arriving under your control beside them in points of win chance (the body presence's
unit). The two units are never added: `Arrived.worth` reads the presence, else your
events. By the owner's decision of 2026-12-15 ("THE ZONE MOVES", 1), a reanimation's own
value counts the AVERAGE creature card a graveyard holds; the deck's real targets are plan
value. A creature card of kind `k` put onto the battlefield on own turn `t` is worth
`r_k(t)` (`body_presence.json` `kinds.yours`, route B: the stock its kind collects over its
average stay from `t`; past turn 12, turn 12's, stated), so the average graveyard
creature's worth is `S(t) = sum_k mix(t)[k] r_k(t)`, its `unread` share counted 0. GROSS
and an association, as the body presence is.

THE SWITCH: `arrivals_impact.EVENTS_BESIDE_PRESENCE` (True). Set False, `worth` reads the
presence alone (Q3's other reading: noncreature and opposing arrivals worth 0). Every
record carries both parts, so the owner's answer changes no computation.

### The file and its provenance

`mtg-utils/src/mtg_utils/data/graveyard_supply.json` (sha256 `ec1b992b…f5ed5`, pinned by
`test_links_graveyard_supply.py`), written by
`~/mtg/tuner-work/cause-graph/impact/graveyard-supply/arrivals_inputs.py` from the
graveyard-supply run's own files: `supply.csv` (sha256 `14d2c12b…f75ed`, the design's) and
`graveyard-supply.json` (sha256 `14e6333d…bb843`; the design's B3 names `abcc63dd…`, the
file as it stood at 02:12, before `table.py` rewrote it at 02:41 with its readme's
RE-DERIVED line: known answer 4 holds every cell of it to `supply.csv`). The shape is the
design's B3: `meta` (what, the run's section 5 "NEITHER A FLOOR NOR A CEILING" verbatim, the
24 sets, the population, the boards: limited measured, Brawl and Commander carried; the
statuses: share, share_le, count_dist, mean, refill CARRIED; avg, kind_le, mv STATED, read
low; best INFO, NOT READ; any_opponent `1 - (1 - p)^n`, independence STATED; the fix
0.468941 to 0.468863, re-derived; the library size default and the opening hand, stated
for A6; the sources) and `supply` (side, moment, own turn 1..20: states, share, share_le
2..6, mean, count_dist 0..5+, avg kind, kind_le, mv_mean, best_INFO, refill,
nonland_permanent share and mean, thin).

Every value is COPIED from `supply.csv`'s own columns, unrounded. Copied from the run json
instead (rounded to six places there), eight kinds sum to 1 within 2.0e-6 only, so the
design's known answer 3 (1e-6) would miss on the rounding alone; the unrounded columns are
the ones the file holds, and known answer 4 checks the run json against them cell for cell.

The script's known answers (`arrivals-number-a1/inputs-known-answers.txt`), all PASS:

1. yours, START, own turn 5: share 0.468863 (3,044,258 of 6,492,857 states);
2. every `count_dist` sums to 1 (1.1e-16), its mean with 5+ read as 5 never above `mean`;
3. every kind mix sums to 1 within 1e-6 (largest 1.1e-15);
4. every cell of the run json equals `supply.csv` rounded to six places (largest
   difference 0), and the file read back equals it.

The designer's hand figures (B4, provisional until this script) are reproduced from the
data files alone: on limited p(5) 0.7192, S(5) 11.166, Reanimate timed 0.7598 arrivals and
7.768 points before the 0.95, untimed 0.5558 and 5.554; on Commander p(5) 0.9215, S(5)
11.168, timed 0.8594 and 8.798, untimed 0.7117 and 7.108.

### The formula (the design's B2.1 and B2.6)

SIZED: an enter link in `labels.reanimates` or `labels.each_player_puts`, from a graveyard,
that does not repeat, used as its card arrives (a spell, or a trigger on the card's own
entering or cast: `own_moment`), on its front face. Its supply is read at the START of an
own turn:

- which graveyard (`zone_whose`): yours `p = p_y`, `mix = mix_y`; theirs or a target
  player's `p = 1 - (1 - p_o)^n` (the caster picks the opponent), `mix_o`; any `p = 1 - (1 -
  p_y)(1 - p_o)^n`, the mix and count weighted by `p_y` and `n p_o` (independence stated);
- the filter: a mana value bound reads `share_le[N]` and `kind_le[N]` (an X at
  `costs.X_COST_VALUE`; a bound the file holds no cell for, the nearest, stated); any other
  narrowing reads `share` and `kind`, marked stated, a ceiling; a noncreature put reads the
  nonland-permanent supply (a ceiling, stated), events only;
- how many, given at least one: one 1; "up to N" `E[min(N, X)]` from `count_dist`; "all" or
  "any number" the mean;
- TIMED (the owner's question Q4, on its recommended reading): a seen copy is ready on its
  class's arrival turn `a` (`Board.arrival`, the board's own: Reanimate's `instant or
  sorcery|1`, Animate Dead's `other permanent|2`) and used on the first own turn `tau >= a`
  whose graveyard holds a target, the holding persistent (stated):

      arrivals = sum_a A(a) [p(a) c(a) + sum_{tau>a} (p(tau) - p(tau-1))+ R(tau)/R(a) c(tau)] x chance
      presence = the same with each term x S(.)

  `A(a)` the share of seen copies cast on own turn `a`, `R` the board's reaches, `c` the
  count, `chance` `life_impact.chance` (the delivered share 0.95; the one condition value
  for a condition or another player's decision; none for a cast elsewhere). No count-once
  ceiling (a one-shot);
- each player puts: yours the one-shot on your own graveyard; theirs `n` times the same on
  one opponent's own, events only (opposing bodies unread);
- a stay that ends with the turn (`lasts`: Gruesome Encore, Puppeteer Clique) is one event
  and no presence; `leaves_with_it` (Animate Dead), `tapped`, `attacking`, haste, counters
  and grants read the stock, each marked.

THE SWITCH: `arrivals_impact.TIMED` (True), and the keyword `arrivals(card, board,
timed=False)`: the supply at the cast turn alone, `sum_a A(a) p(a) c(a)` (Q4's other reading).

On Brawl and Commander the board's own arrival and reaches with limited's supply, CARRIED
(the events' status), and limited's kind mix and rents (the presence's status STATED: the
kind mix read low). A card's links add within an ability unit (the best mode) and over its
abilities by `impact.best_by_ability`, as the graveyard number does.

THE RECORD (`Arrived`): five parts, each a `Part(value, status, why)` (`yours_creature`,
`yours_noncreature`, `theirs_creature`, `theirs_noncreature` in cards; `presence` in
points), the links read 0 with their words (`left`), the reading (`timed` / `untimed`), the
supply's and the kind mix's statuses.

THE WORDS of a link A1 does not size: "unsized: a repeating reanimation (slice A2)",
"unsized: a card returning itself (slice A3)", "unsized: a card's own exile returned (slice
A4)", "unsized: begins the game in play (slice A4)", "unsized: a put from your library
(slice A5)", "unmeasured supply: a card in hand to put", "unsized: a one-shot used at
another moment than its card's arrival", "unsized: cards a move took to exile first (their
graveyard unread)", "unsized: a graveyard or another zone (the other zone's supply
unread)", "unsized: a graveyard the link names no side for", "unsized: in no enters view".

### What it does not count (the design's B5, each a guard with its test)

1. The body presence: only stays that begin with a put; a card returning itself reads 0
   here (slice A3); no token has an enter link (CR 111.7).
2. The removal number: the sacrifice of what arrived is the leave family's (Animate Dead's
   "that creature's controller sacrifices it" is a leave link; this number reads the put).
3. The graveyard-moves number: a move to the battlefield is no graveyard link.
4. The mana number: a land-only put has no enter link (Splendid Reclamation).
5. The life number and the boosts: the record holds events and a presence only.
6. The two units: `worth` reads one of them, never their sum.

### The census (`arrivals-number-a1/census.py`, `census.txt`, `census.csv`)

Over the whole bulk, 1,605 cards hold an enter link (721 played). 293 cards are sized
(any part above 0 on Commander), 155 of them played (play weight 0.0121), 284
Commander-legal; the sized links are 295 `reanimates` (158 played) and 9
`each_player_puts` (1 played); 234 cards have a presence (129 played). The links read 0, by
word (bulk / played): a library put 310 / 126, a card returning itself 279 / 104, a
repeating reanimation 255 / 141, in no view 207 / 84, a card in hand 144 / 60, a one-shot
at another moment 111 / 52, its own exile 31 / 14, begins in play 19 / 11, a graveyard or
another zone 14 / 3, exiled first 3 / 2.

The twenty largest by presence on Commander (timed; untimed beside): Haunting Voyage 22.01
(18.47), Rise of the Dark Realms 16.84 (16.77), Angel of Glory's Rise, Bringer of the Last
Gift, Herald of the Forgotten, Orcus, Prince of Undeath and Rot Hulk 16.38 (13.93), Command
the Dreadhorde 16.35 (16.19), Bloodline Bidding, Eerie Ultimatum, Primevals' Glorious
Rebirth, Return of the Nightstalkers, Return to the Light Realms and Reunion of the House
16.18 (14.18), and Back in Town, Entreat the Dead, Immortal Servitude, Pyrrhic Revival, Storm
of Souls and Twilight's Call 15.82 (13.31): every one an "all" or "any number" count.

THE ABSURD LIST FOR THE OWNER (read from each card's text, `proof-kit card`):

- Elemental Teachings ("Search your library for up to four land cards … Put the chosen
  cards into your graveyard and the rest onto the battlefield tapped"): its enter link
  reads "all cards from your graveyard", a creature put with no type; 15.71 points on
  Commander. An enter-link misread (the land-only test needs the found lands' type).
- Haunting Voyage ("Return up to two creature cards of that type … If this spell was
  foretold, return all …"): the chosen type read as the whole supply and the foretold
  "all" arm read for the cast; 22.01.
- Faith's Reward, Continue?, Brought Back ("put there from the battlefield this turn"): a
  `ZoneChangedThisTurn` narrowing read as the whole graveyard; 15.79, 14.64, 11.47.
- Demigod of Revenge ("return all cards named Demigod of Revenge"): a name read as every
  creature card; 15.60.
- Fix What's Broken ("each artifact and creature card with mana value X"): an equality read
  as the whole supply; 15.79.
- Back in Town, March from the Tomb (outlaw, Ally): a subtype read as the whole supply,
  stated a ceiling; 15.82, 15.71.
- Rise of the Dark Realms ("all creature cards from all graveyards"): every graveyard read
  as ONE graveyard's mean, low (it reads 16.84 where every graveyard's sum is near four
  times it).
- Ghouls' Night Out ("For each player, choose a creature card in that player's graveyard"):
  its link says no creature: read as noncreature events, 1.84, and no presence.
- Open the Vaults, Abduction's class ("under its owner's control", untyped): read as yours
  (the backlog's known wrong of the enter links).
- Bringer of the Last Gift ("that weren't put there this way"): every creature card read.

### The hand values (`arrivals-number-a1/hand.py`, `hand-values.txt`, from the data files alone)

Per seen copy, after the 0.95 (yours in cards; presence in points), timed (untimed):

| card | limited | Commander |
|---|---|---|
| Reanimate (any graveyard) | 0.7218 (0.5280); 7.380 (5.276) | 0.8164 (0.6761); 8.358 (6.752) |
| Animate Dead (any) | 0.7631 (0.4655); 7.989 (4.715) | 0.8319 (0.5397); 8.875 (5.487) |
| Exhume (each player) | yours 0.6571 (0.4135), 6.555 (4.054); theirs 0.6657 (0.4198) | yours 0.7645 (0.4809), 7.496 (4.613); theirs 2.3173 (1.4640) |
| Ashen Powder (an opponent's) | 0.6368 (0.4759); 6.233 (4.622) | 0.7974 (0.7135); 7.945 (7.041) |
| Argivian Restoration (an artifact) | 0.6411 (0.4851) noncreature | 0.7565 (0.5587) noncreature |
| Feed the Bog (mana value 3 or less) | 0.6016 (0.3702); 5.340 (3.230) | 0.7110 (0.4328); 6.157 (3.669) |

The code reads every one inside its range (`test_links_arrivals_impact.py`). Q3's other
reading is the presence column alone.

### The proof

- Lint, format and `uvx ty check src/`: clean.
- The whole mtg-utils suite under an empty HOME and cache: 17,155 passed, 973 skipped and
  1 failed (`test_links_body_presence.py::test_nothing_reads_the_number`: this number reads
  the body file's stock; the test now names it as a reader, its file then 55 passed); the
  whole deck-forge suite: 3,023 passed.
- `test_links_arrivals_impact.py`: every hand value inside its two-sided range; fourteen
  mutations, each caught (`arrivals-number-a1/mutations.txt`): the timed first-hold sum
  dropped, the reach ratio dropped, any graveyard with one opponent, an opponent's
  graveyard as one opponent's, the delivered share dropped, the stock off route A, an
  each-player put's theirs not times the opponents, a noncreature put as a creature, a stay
  ending with the turn keeping its presence, a repeating reanimation sized, a mana value
  bound ignored, `worth` adding the two units, a hand put's word, the `unread` kind read at
  a kind's stock.
- The quick comparison against main 8774b7af's baseline: NUMBERS none moved; LINK FACTS 0
  cards; LANES 0 changed; NEED PAGES 0 changed on both boards; the clean-card samples 0
  differ; "QUICK READING: nothing the tuner reads moved, as far as a quick dump can see"
  (`impact.py` named unverified: it holds the new loader).
- The standing checks (30098c3f): a/b PASS (40), c PASS.

### BEFORE ANYTHING READS THIS NUMBER

1. A reanimation's own value is the AVERAGE creature card a graveyard holds; a reanimator
   deck's real targets are plan value. On Brawl and Commander the kind mix is limited's,
   STATED, read low; `best_INFO` is in the file and never read.
2. The supply is "NEITHER A FLOOR NOR A CEILING": low for mills, surveil and discards on
   the opponent's turn; high for graveyard exiles, delve and the opponents' unseen returns;
   most sets are apart by the line of 0.3 graveyard-moving uses a game.
3. The presence is GROSS, an association with deck and pilot held, never a cause; on
   Commander limited's stock, carried, at Commander's own arrival turn.
4. The timed reading takes a graveyard's holding as persistent (stated); the untimed
   reading is 27% lower on Reanimate on limited (0.528 against 0.722).
5. "Any graveyard" with several opponents takes the graveyards as independent (stated).
6. A tapped arrival's lost blocking round, an attacking arrival's combat, a haste attack,
   `leaves_with_it` stays: the stock read, marked.
7. Opponents' arrivals: events only.
8. Every narrowing but a mana value bound reads the whole supply (a ceiling): the absurd
   list's subtype, name, "this turn" and equality cards read far above their text.
9. "All creature cards from all graveyards" reads one graveyard's mean (low).
10. An enter link that misreads its card is sized as read (Elemental Teachings, Ghouls'
    Night Out, the untyped "under its owner's control").

### What stays known wrong

- Living Death, Living End and Scrap Mastery read 0 ("exiled first"): their put names cards
  an earlier move exiled from the graveyards; the link holds no fact for the zone they came
  from (a link fact of the enters family, a slice of its own).
- The absurd list above; the backlog's enter-link misreads (the untyped "under its owner's
  control", the ten parked reanimations: Necromancy).
- Feed the Bog's replicate copies are unread (one cast).
- A "permanent card" put reads the creature supply (a floor for its other types).

### Coverage

`proof-kit coverage --summary --against` main 8774b7af's baseline, on this slice's own full
`--noneeds` dump with its coverage rows (`arrivals-number-a1/coverage-summary.txt`; the two
dumps' rows from different coverage workers): 104 played nonland cards change class (0.61%
of play weight), covered +74 cards (+0.47% of play weight) and none lost (49 unread to
covered: Breach the Multiverse, Rise of the Dark Realms, Zombify; 25 partly to covered:
Unearth, Glimpse the Core; 30 unread to partly: Bloodline Bidding, Feed the Bog). Nonland
covered by a number 34.8% of cards (3,881) and 40.5% of play weight. On the Brawl board a
sized link's input is the supply CARRIED (events only) or the presence STATED (the kind mix
limited's, read low): every newly covered card is covered on a carried or stated input. The
enter links this slice reads 0, by word, played cards: a repeating reanimation 114 (1.06%
of play weight), a library put 93 (0.92%), a card returning itself 77 (0.70%), a one-shot at
another moment 43 (0.51%), in no view 61 (0.32%), a card in hand 36 (0.26%), its own exile
9, begins in play 11, a graveyard or another zone 3.
