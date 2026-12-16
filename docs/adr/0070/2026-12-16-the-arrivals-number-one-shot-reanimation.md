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

### The owner's decisions (2026-12-16, settled)

- Q3: the arrivals number is EVENTS WITH THE WORTH BESIDE, never summed (as built:
  `Arrived`'s event parts and its presence part; `worth` reads one of them).
- Q4: a one-shot reanimation is TIMED (as built: `TIMED`).
- On Commander, "own timing, carried worth": how often an arrival happens is read on
  Commander's own board (its arrival and reaches) and only each arrival's worth is carried
  from limited (the rents `r_k(t)` and the kind mix), AS BUILT. The other reading (carry
  limited's whole total, Reanimate 7.379 points where the built reading gives 8.358) is no
  longer open.
- The coordinator's G192, confirmed by the owner as a standing rule: a figure is used only
  for the kind of card it was measured on; a card outside it reads nothing until its own
  condition is read (fix round 1, item 1).

The switches `EVENTS_BESIDE_PRESENCE` and `TIMED` stay in the code at the decided readings.

### The unit (the owner's question Q3, decided: events with the worth beside)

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
`graveyard-supply.json` (sha256 `14e6333d…bb843`). The design's B3 quotes `abcc63dd…`,
the digest of the EARLIER file (as it stood at 02:12, before `table.py` rewrote it at 02:41
with its readme's RE-DERIVED line); the file read is `14e6333d…`, and known answer 4 holds
every cell of it to `supply.csv`. The shape is the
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
- the filter (fix round 1, below): a mana value bound the file holds a cell for reads
  `share_le[N]` and `kind_le[N]` with a count of one (an X at `costs.X_COST_VALUE`);
  every other narrowing is UNSIZED with its word; a noncreature put reads the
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

On Brawl and Commander the board's own arrival and reaches with limited's supply, CARRIED,
and limited's kind mix and rents (the kind mix STATED, read low). Each part's status is the
worst of its inputs (fix round 1): the supply's, the delivered share's (STATED in
`general_inputs.json`) and the condition value's for a conditional link (measured on card
draw and removal, CARRIED here), so every sized part reads STATED on every board. A card's links add within an ability unit (the best mode) and over its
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
unread)", "unsized: a graveyard the link names no side for", "unsized: in no enters view",
and since fix round 1 "unsized: a narrowing the supply does not read: <token>" and
"unsized: every graveyard's cards (the design counts one graveyard)".

### What it does not count (the design's B5, each a guard with its test)

1. The body presence: only stays that begin with a put; a card returning itself reads 0
   here (slice A3); no token has an enter link (CR 111.7).
2. The removal number: the sacrifice of what arrived is the leave family's (Animate Dead's
   "that creature's controller sacrifices it" is a leave link; this number reads the put).
3. The graveyard-moves number: a move to the battlefield is no graveyard link.
4. The mana number: a land-only put has no enter link (Splendid Reclamation).
5. The life number and the boosts: the record holds events and a presence only.
6. The two units: `worth` reads one of them, never their sum.

### The census (`arrivals-number-a1/census.py`, `census.txt`, `census.csv`; as first built, before fix round 1)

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

### Fix round 1 (the independent review, `drafts/review-arrivals-number-a1.md`; the coordinator's G192)

The review: MERGE AFTER TEXT FIXES; all six of its hand values equal the code's; the file
re-runs byte for byte; the guards hold. The coordinator took two of its points as code
(G192: a figure is applied only inside the population it was measured on).

1. A NARROWING THE SUPPLY CANNOT READ IS UNSIZED. The file answers "a graveyard holds a
   creature card" (at a mana value bound 2..6 too) and the average creature card. A link
   whose narrowing asks more reads 0 with "unsized: a narrowing the supply does not read:
   <token>" (`arrivals_impact._bound`, by the link's `narrowed` tokens): a "this turn"
   window (`ZoneChangedThisTurn`), a subtype, a name, a chosen type, a power, parity or
   colour bound, a supertype, a card type, a mana value bound the file holds no cell for
   (`Cmc:LE:1`, `Cmc:EQ:X`, `Cmc:LE:counted`), and a bound beside a count above one (the
   count's distribution is every creature card's). This takes the place of the design's
   B2.1 line "Any other narrowing (a subtype, a power bound, "nonlegendary") reads share and
   kind, marked stated, as a ceiling". STAYS SIZED, each by a line of the design's B2.1:
   "A mana-value bound reads share_le[N] and kind_le[N]" (Feed the Bog, Claim // Fame, at a
   count of one); "A bound by X reads the stated X_COST_VALUE" (Black Sun's Twilight,
   Confront the Past, Dune Drifter, Profane Command, Stir the Grave: one card, X at 3, a
   cell the file holds); "A noncreature put ("return target artifact card") reads the
   nonland-permanent supply (… any noncreature type as a ceiling, STATED)" (31 cards:
   Argivian Restoration); and a link offering a creature or another type (11 cards: Beacon
   of Unrest) reads the creature supply, a floor (its creature arm is inside the
   population). THE MOVERS (`movers-fix1.txt`): the review's 60 sized cards (30 played)
   that read a narrowing as the whole supply are reproduced; 55 of them (28 played) read 0
   (Faith's Reward 15.79 points on Commander to 0, Haunting Voyage 22.01, Demigod of
   Revenge 15.60, Back in Town 15.82, Rot Hulk 16.38, Persist 7.50), and 5 stay sized by
   another link of theirs that names no narrowing (Graceful Restoration, One Last Job,
   Relive the Past, Thwart the Grave, Unfinished Business); 12 more (8 played) read a bound
   beside a count above one or a bound with no cell (Raise the Past, Return to the Ranks,
   Dewdrop Cure, Ascend from Avernus, Orzhov Charm).
2. THE STATUS LABEL. The 0.95 is `general_inputs.json`'s delivered share, measured for card
   draw and STATED there for every board (the owner's G6); a part that multiplies it reads
   the worst of its inputs (`life_impact.input_status`): every sized part, events and
   presence, reads STATED on limited, Brawl and Commander (`Arrived.supply_status` keeps
   the supply's own: measured on limited, carried elsewhere).
3. "ALL" FROM ANY GRAVEYARD. The design's B2 gives no reading for every graveyard's cards
   (its B2.1 reads "a graveyard"; its count is one graveyard's), so a link taking all or any
   number of cards from any graveyard reads 0 with "unsized: every graveyard's cards (the
   design counts one graveyard)", a listed known wrong: 5 cards (3 played: Rise of the Dark
   Realms 16.84 to 0, Command the Dreadhorde 16.35 to 0, Breach the Multiverse; Ghouls'
   Night Out, Open the Vaults). "Up to N" from any graveyard keeps one graveyard's count (a
   floor).

THE CENSUS AFTER THE ROUND (`census-fix1/census.txt`): 221 cards sized (116 played, play
weight 0.0090; 215 Commander-legal), 72 fewer (39 played); 216 `reanimates` and 7
`each_player_puts` links sized; 179 cards with a presence (97 played). The largest by
presence on Commander: Orcus, Prince of Undeath 16.38; Eerie Ultimatum, Return to the Light
Realms, Reunion of the House 16.18; Entreat the Dead, Pyrrhic Revival, Storm of Souls,
Twilight's Call 15.82; Elemental Teachings 15.71 (the enter-link misread above).

### Fix round 2 (the review's "Fix round 1 verification")

1. A NONCREATURE PUT IS UNSIZED. The file's nonland-permanent supply is mostly creature
   cards (at own turn 5, 0.469 of its 0.494 is the creature share), measured for no
   noncreature type: by the owner's standing rule (a figure is used only for the kind of
   card it was measured on) a put of a card that can't be a creature reads 0 with
   "unsized: a noncreature put: its type's supply unmeasured", and the file's noncreature
   cells stay in it as INFO, read by nothing. This takes the place of the design's B2.1
   line "A noncreature put ("return target artifact card") reads the nonland-permanent
   supply". THE 31 MOVERS (18 played; yours noncreature cards per seen copy before, limited
   / Commander, timed; `noncreature-fix2-before.txt`): Abuelo's Awakening 0.473 / 0.717;
   Agadeem's Awakening 1.479 / 1.837; Argivian Restoration 0.641 / 0.756; Bramble Familiar
   // Fetch Quest 0.735 / 0.817; Brilliance Unleashed 0.407 / 0.505; Brilliant Restoration
   1.345 / 1.956; Brotherhood Outcast 0.711 / 0.803; Campus Renovation 0.591 / 0.737;
   Confront the Past 0.641 / 0.756; Desertion 0.442 / 0.543; Eiganjo Dynastorian //
   Replenish 1.453 / 1.762; Grasping Tentacles 0.710 / 0.813; Gyruda, Doom of Depths 0.522 /
   0.744; Kami of Industry 0.633 / 0.770; Random Encounter 1.494 / 1.890; Redress Fate 1.345
   / 1.956; Refurbish 0.641 / 0.756; Rejoin the Fight 1.494 / 1.890; Relive the Past 0.473 /
   0.717; Repair and Recharge 0.591 / 0.737; Replenish 1.487 / 1.846; Resurgent Belief 1.237
   / 1.809; Roar of Reclamation 1.345 / 1.956 (theirs 6.024); Sharuum the Hegemon 0.522 /
   0.744; Telemin Performance 0.632 / 0.776; The Cyber-Controller 1.285 / 1.825; Trash for
   Treasure 0.658 / 0.769; Triumphant Reckoning 1.345 / 1.956; Tune Up 0.641 / 0.756;
   Vastlands Scavenger // Bind to Life 0.711 / 0.803; Wake the Past 1.345 / 1.956. A
   creature-OR-other-type put (11 cards: Beacon of Unrest) keeps its creature part, marked
   "another card type offered: its creature part read on the creature supply, a floor (the
   other type's supply unmeasured)". No creature part of any card moves.
2. EACH INPUT'S STATUS STAYS ON THE PART. `Part.inputs` keeps each input with its own
   status (the supply measured on limited and carried on Brawl and Commander; the delivered
   share stated; each arrival's worth carried; the kind mix measured on limited and
   stated, read low, elsewhere; the condition value carried; an X stated), the part's
   status the worst; `arrivals_impact.input_line` words them, and the enters coverage row
   carries them as `inputs`: "stated: the delivered share (0.95, the owner's G6); the
   supply measured on limited, carried elsewhere".

THE CENSUS AFTER ROUND 2 (`census-fix2/census.txt`): 190 cards sized (98 played, play
weight 0.0076; 184 Commander-legal), 186 `reanimates` and 6 `each_player_puts` links; the
31 noncreature puts read 0, no creature part moves (`movers-fix2.txt`).

### The hand values (`arrivals-number-a1/hand.py`, `hand-values.txt`, from the data files alone)

Per seen copy, after the 0.95 (yours in cards; presence in points), timed (untimed):

| card | limited | Commander |
|---|---|---|
| Reanimate (any graveyard) | 0.7218 (0.5280); 7.380 (5.276) | 0.8164 (0.6761); 8.358 (6.752) |
| Animate Dead (any) | 0.7631 (0.4655); 7.989 (4.715) | 0.8319 (0.5397); 8.875 (5.487) |
| Exhume (each player) | yours 0.6571 (0.4135), 6.555 (4.054); theirs 0.6657 (0.4198) | yours 0.7645 (0.4809), 7.496 (4.613); theirs 2.3173 (1.4640) |
| Ashen Powder (an opponent's) | 0.6368 (0.4759); 6.233 (4.622) | 0.7974 (0.7135); 7.945 (7.041) |
| Argivian Restoration (an artifact) | 0 since fix round 2 (0.6411, 0.4851 before) | 0 (0.7565, 0.5587 before) |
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
- FIX ROUND 1: lint, format, `uvx ty check src/` clean; the arrivals and coverage tests
  pass, with five more mutations each caught (`mutations-fix1.txt`: an unread narrowing
  read as the whole supply, a bound beside a count above one kept, a non-bound token read
  as no narrowing, a part's status without its inputs', every graveyard's cards read as
  one's); the whole mtg-utils suite 17,179 passed, 973 skipped, 1 failed
  (`test_proof_kit.py::test_an_interrupt_keeps_the_lock_and_starts_nothing[2]`, the
  backlog's known background-shell SIGINT cause; it passes alone, 3 passed); the whole
  deck-forge suite 3,023 passed; the quick comparison against main 91cee327's baseline:
  NUMBERS none moved, LINK FACTS 0, LANES 0, NEED PAGES 0 on both boards, "QUICK READING:
  nothing the tuner reads moved, as far as a quick dump can see" (`impact.py` unverified:
  the loader); the census re-run (`census-fix1/`) with its movers (`movers-fix1.txt`).
- FIX ROUND 2: lint, format, `uvx ty check src/` clean; the arrivals and coverage tests
  pass; three mutations, each caught (`mutations-fix2.txt`: a noncreature put sized, a
  part's inputs dropped, the supply's own status left off); the whole mtg-utils suite
  17,238 passed, 973 skipped, 1 failed, the only failure the known background-shell SIGINT
  test (it passes alone: 3 passed); the whole deck-forge suite 3,023 passed; the quick
  comparison against main dc6b44ce's baseline: NUMBERS none moved, LINK FACTS 0, LANES 0,
  NEED PAGES 0 on both boards, "QUICK READING: nothing the tuner reads moved, as far as a
  quick dump can see"; the census re-run (`census-fix2/`): the 31 noncreature puts read 0
  and no creature part moves.

### BEFORE ANYTHING READS THIS NUMBER

1. TIMED assumes every copy is used on the first turn a target exists (it over-states how
   early and how often), while the average-card rule under-states the target a player
   waits for.
2. On Commander the EVENTS are read on the board's own arrival while each arrival's worth
   carries limited's: Reanimate's presence reads 8.358 points on Commander against
   limited's 7.379 (haste carries its whole limited total, G190). The owner decided "own
   timing, carried worth" (as built, 8.358); carrying limited's total (7.379) is no longer
   open.
3. Living Death, Living End and Scrap Mastery need the earlier move's origin zone as an
   enter-link fact (0 with their word).
4. The review's words (section K): "The events read the general delivered share (0.95),
   which is STATED (the owner's G6): the events' status on limited should read stated, not
   measured." (built in fix round 1: every part reads stated) "On Commander the presence
   part reads Commander's arrival and reaches; the haste slice's precedent (G190) carried
   limited's whole value: one reading for both." (item 2 above: both printed) "60 sized
   cards (30 played) read a narrowing as the whole supply (a ceiling): they top the census
   (Faith's Reward 15.79, Haunting Voyage 22.01 points on Commander) and count as covered;
   a 'this turn', name or equality narrowing should read 0 with a word." (built in fix
   round 1: 55 read 0, 5 stay sized by another link)
5. A reanimation's own value is the AVERAGE creature card a graveyard holds; a reanimator
   deck's real targets are plan value. On Brawl and Commander the kind mix is limited's,
   STATED, read low; `best_INFO` is in the file and never read.
6. The supply is "NEITHER A FLOOR NOR A CEILING": low for mills, surveil and discards on
   the opponent's turn; high for graveyard exiles, delve and the opponents' unseen returns;
   most sets are apart by the line of 0.3 graveyard-moving uses a game.
7. The presence is GROSS, an association with deck and pilot held, never a cause; on
   Commander limited's stock, carried, at Commander's own arrival turn.
8. The timed reading takes a graveyard's holding as persistent (stated); the untimed
   reading is 27% lower on Reanimate on limited (0.528 against 0.722).
9. "Any graveyard" with several opponents takes the graveyards as independent (stated).
10. A tapped arrival's lost blocking round, an attacking arrival's combat, a haste attack,
   `leaves_with_it` stays: the stock read, marked.
11. Opponents' arrivals: events only.
12. A narrowing the supply does not read is unsized (fix round 1); reading it needs a
    measurement of its own population ("this turn", a subtype, a name).
13. "All creature cards from all graveyards" is unsized (fix round 1).
14. An enter link that misreads its card is sized as read (Elemental Teachings; the
    untyped "under its owner's control").

### What stays known wrong

- Living Death, Living End and Scrap Mastery read 0 ("exiled first"): their put names cards
  an earlier move exiled from the graveyards; the link holds no fact for the zone they came
  from (a link fact of the enters family, a slice of its own).
- Rise of the Dark Realms and the other "all from every graveyard" cards: unsized (fix
  round 1, item 3).
- The absurd list above (its narrowing and every-graveyard cards now unsized); the backlog's enter-link misreads (the untyped "under its owner's
  control", the ten parked reanimations: Necromancy).
- Feed the Bog's replicate copies are unread (one cast).
- A narrowing that is nearly the whole supply (nonlegendary: Persist, Niambi; Non:Battle)
  reads 0 by the strict rule; a stated reading chosen on purpose would restore it.
- Elemental Teachings is still sized (12.34 points on limited, 15.71 on Commander) on a
  misread link: its text puts "the rest" of the lands it searched its library for onto the
  battlefield, but the link's `from_zone` reads "graveyard" (the walk takes the zone from
  the earlier move of "the chosen cards into your graveyard", its destination) and its
  `types` are none with `creature` True (the found lands' type is not carried to "the
  rest"), so it is a reanimation of creature cards by the label; the fix belongs to the
  enter link (a land-only put is the mana family's).
- The noncreature puts (fix round 2) read 0 until a supply of their own type is measured.
- A "permanent card" put reads the creature supply (a floor for its other types).

### Coverage

AFTER FIX ROUND 2 (`arrivals-number-a1/coverage-summary-fix2.txt`, against main dc6b44ce's
baseline, on this slice's own full `--noneeds` dump with its coverage rows): 63 played
nonland cards change class (0.33% of play weight), covered +43 cards (+0.22% of play
weight), none lost (28 unread to covered: Helping Hand, Zombify, Eerie Ultimatum; 15 partly
to covered: Unearth, Nullpriest of Oblivion; 20 unread to partly: Feed the Bog). Nonland
covered by a number 34.5% of cards (3,849) and 40.2% of play weight. The noncreature puts'
word holds 22 played cards (0.19% of play weight). Every newly covered card is covered on a
STATED input, its row's `inputs` naming each input's own status.

AFTER FIX ROUND 1 (`arrivals-number-a1/coverage-summary-fix1.txt`): `proof-kit coverage
--summary --against` main 91cee327's baseline, on this slice's own full `--noneeds` dump
with its coverage rows (the two dumps' rows from different coverage workers): 75 played
nonland cards change class (0.38% of play weight), covered +52 cards (+0.27% of play
weight), none lost (35 unread to covered: Helping Hand, Zombify, Desertion, Brilliant
Restoration; 17 partly to covered: Unearth, Nullpriest of Oblivion; 23 unread to partly:
Feed the Bog, Sevinne's Reclamation). Nonland covered by a number 34.6% of cards (3,859)
and 40.3% of play weight. The round's G192 and every-graveyard words take 22 cards and
0.20 points of play weight from the first build's +74 (+0.47%). Every newly covered card is
covered on a STATED input (fix round 1, item 2). The enter links read 0, by word, played
cards: a repeating reanimation 114 (1.06% of play weight), a library put 93 (0.92%), a
card returning itself 77 (0.70%), a one-shot at another moment 43 (0.51%), in no view 61
(0.32%), a card in hand 36 (0.26%), its own exile 9, begins in play 11, every graveyard's
cards 2 (0.08%), a graveyard or another zone 3, a narrowing the supply does not read 34
cards across its tokens.

AS FIRST BUILT (against main 8774b7af's baseline, `coverage-summary.txt`): covered +74
cards (+0.47% of play weight).

### Merged (2026-12-16)

- The independent review (`drafts/review-arrivals-number-a1.md`) with six hand recomputations
  from the file, each equal to the code's (Reanimate 0.7218 arrivals and 7.379 points on
  limited, 0.8164 and 8.358 on Commander; Animate Dead 0.7631 / 7.988; Exhume yours 0.6571,
  theirs 0.6657, on Commander 0.7645 and 2.3173; Ashen Powder 0.6368 / 6.233), and its
  verification of two fix rounds, by a reviewer who did not write the slice: MERGE AFTER TEXT
  FIXES, then NOT YET on one point (31 noncreature puts read a supply that is mostly creature
  cards), then MERGE.
- The owner's decisions of 2026-12-16: the arrivals number is EVENTS WITH THE WORTH BESIDE,
  never summed; a one-shot reanimation is TIMED; on Commander OWN TIMING, CARRIED WORTH (as
  built); and the standing rule on borrowed figures (a figure is used only for the kind of
  card it was measured on: the coordinator's G192 confirmed): 55 narrowed puts, 31 noncreature
  puts and 5 "all graveyards" cards read 0 with their words.
- The measurement behind the file (`impact/graveyard-supply/`): planned, its plan
  independently checked, run, re-derived blind and reconciled exactly (a draw-side flaw
  found by the re-derivation and fixed: 0.468863).
- The merge gate on `a2a8a1e3` (on main `dc6b44ce`): the whole pool compared with main's
  baseline: no number, link fact, link value, lane or need page moved on any of 35,447 cards
  (no scoring run); the source stamp equal; CI's checks passed.
- Coverage (`proof-kit coverage --summary --against` main's baseline, the rows made with
  this slice's own kit): played nonland cards covered by a number 34.2% to 34.5% of cards
  (3,806 to 3,849) and 40.0% to 40.2% of play weight: 43 cards newly covered (28 from unread:
  Zombify, Helping Hand; 15 from partly: Unearth), none leaving; unread 12.9% to 12.6%.
- Nothing reads `arrivals`.

