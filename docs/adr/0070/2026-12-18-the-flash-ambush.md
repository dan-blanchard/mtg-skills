## Amendment, 2026-12-18: the flash ambush: a flash creature's arrival on the opponent's turn

A flash creature with no counted kill is read as an AMBUSH: three events per seen copy, never
added (opposing creatures killed, your creatures kept, life points you keep), from M-F (the
measurement of flash arrivals). It is not a rent. The module `links/ambush_impact.py`, entry
`ambush(card, board)`, and a card-level family `ambush` ("flash ambush") covering the printed Flash
row. Read by nothing the tuner uses (`test_nothing_reads_the_number`); not scored.

### The owner's decisions it builds on

66 (the ambush; a rent refused; noncreatures and the counted kills unsized); 13 (a figure only
inside its population: the life-link, counter and star rules); 14 and 65 (own timing, carried
worth); 25 (stated); G215 (the timing mix carried: the departure); G229 (the flash line where a
number moves with it is a slice of its own, odd offer 8; end-step flash reads nothing extra;
grants and cost flash keep their words).

### The unit and the formula

Events per seen copy, three parts never added. Band b of the printed body (power + toughness by
`body_presence.band`: small <= 4, medium 5..7, large >= 8); tau in {`oppo_attack`,
`oppo_noattack`}; `s_b(tau)` the band's arrival share by timing, `s'_b` the same over ids with no
life link, `K_b`, `L_b` the cell's events per single arrival.

    kills_b = sum_tau s_b(tau) * K_b(tau)                       [creatures removed]
    life_b  = sum_tau s'_b(tau) * L_b(tau)  (0 with a life link of its own) [life points]
    kept    = 0, KEPT_IN_ERROR                                  [your creatures kept]
    off limited: each part x cast_by(mv, board, creature) / cast_by(mv, LIMITED, creature)

The cover is `max(kills, life)`, never a sum. Per band on limited: small kills 0.101385, life
0.312906; medium 0.113000 / 0.291657; large 0.116295 / 0.351499. Every sized part is STATED (the
23.8% of arrivals that are not single own-rule arrivals carry the single figure); the events and
shares are measured on limited and carried to Brawl and Commander; the cast count is the board's.

### The rules (from rules-lookup)

- 702.8a: "Flash is a static ability that functions in any zone from which you could play the card
  it's on. 'Flash' means 'You may play this card any time you could cast an instant.'"
- 702.8b: "Multiple instances of flash on the same object are redundant."
- 117.1a: "A player may cast an instant spell any time they have priority. A player may cast a
  noninstant spell during their main phase any time they have priority and the stack is empty."
- 508.2: "Second, the active player gets priority."
- 509.1a: "The chosen creatures must be untapped and they can't also be battles."
- 302.6 limits attacking and {T} / {Q} abilities only; nothing in it stops a block.

### Built from the shared reads, extended, never cloned

`creature_body.card_body` / `_front_tree`; `body_presence.band` (the run's edges; a test compares
the files); `trick_impact.other_families`; the registry's leave `read` on limited (M-F's row K, the
run's check EQUAL 16 = 16); `impact.cast_by`.

### The inputs file

`data/flash_ambush.json`, written by `make_inputs.py` from the run's JSON (sha256 `2c293ee8...8b21`),
its report (`4ec71009...2974`) and the blind re-derivation's answer (`0e7107fd...749c`); file sha256
`cdd9aa03...7836`. The cells are kept; INFO is kept (rows K and C, the unread bound, the placebo);
the thin rule (a thin cell reads `MAIN|ALL`): none is thin.

### The registry and the coverage words

A second `CardFamily("ambush", label="flash ambush")` with three Figures: `theirs, killed by an
ambush` (creatures removed), `yours, kept by an ambush` (your creatures kept), `yours, life kept by
an ambush` (life points); a part at 0 carries its word, an unsized card's word on its first part.
The words: `NONCREATURE` (84 cards), `COUNTED_KILL` (28), `COUNTER_LINK` (16), `STAR_BODY` (0),
`KEPT_IN_ERROR`, `OWN_LIFE_LINK` (11). A printed Flash row on the ambush's face is class A (families
`ambush`, input stated) or Z with `ambush: <word>`; the census's rules are untouched (they keep the
Flash row as a timing permission).

### The census

Population on the played pool (`plan/pop_census.txt`): sized 163 cards, 1.03% of nonland play
weight (small 85, 0.63%; medium 56, 0.31%; large 22, 0.10%); out: noncreature or not the front face
84 (0.63%), counted kill 28 (0.44%), countering link 16 (0.08%), star body 0. The Unagi of Kyoshi
Island was MAIN in the run; today's tree gives it a countering link: out.

Values census (`slice-kit census a5c1bba5f d9b2c348c --played`, `census-rebased.txt`, after the
rebase onto the count of taps; the same figures as before it): only `flash ambush`
moves, on each of brawl, commander and limited `cells 443 differ 443 cards 291 gained 315 lost 0
status_chg 0 word_chg 128`.

Coverage, from the merge gate's dump (`coverage-28c35d83e.txt`, against main's baseline after the
count of taps): nonland covered 43.3% of cards (4,825), 49.3% of play weight (48.8% before); 61
cards changed class (0.47% of play weight): 59 newly covered, none lost. (The builder's own dump,
before the rebase, read 52 partly to covered, 0.44%: main has gained the count of taps since.) Every new covered input is stated.

### The hand examples

From `hand.txt` (kills, life): Spectral Sailor limited 0.101385 / 0.312906, Brawl 0.094772 /
0.292497 (x0.934774), Commander 0.096145 / 0.296734; Restoration Angel limited 0.113000 /
0.291657, Brawl 0.082906 / 0.213984, Commander 0.089833 / 0.231864; Jin-Gitaxias, Core Augur
limited 0.116295 / 0.351499, Brawl 0.063235 / 0.191125, Commander 0.086007 / 0.259952; Night Nurse,
Healer of Heroes (printed lifelink) life 0, kills 0.101385; Brazen Borrower // Petty Theft (a
counted kill, row K) reads nothing with its word.

### BEFORE ANYTHING READS THIS NUMBER

1. Three EVENTS per seen copy, each in its own unit, never added to one another or to any family's
   (removal's kills, the trick's kept, the life number's points): the cover is the largest part.
2. AS PLAYED, less matched quiet turns: the user chose the moment (good blocks read high; an
   arrival before attackers reads low on life kept); the placebo bounds only "a spell was cast";
   the bias is not one-signed (G215, the check's section C).
3. `saved` is inside the control's error (about +-0.05 an arrival; per seen the run's figure is a
   range [+0.0032, +0.0041] pooled): it reads 0 with its word; its cells stay in the file.
4. Per seen copy is STATED: about 23.8% of arrivals carry the single figure; the unread `left`
   copies (countered or killed before blocks, or discards) count 0, their bound INFO (+3.4% on
   kills, +28.6% on saved pooled).
5. Brawl and Commander are CARRIED: the events and the timing mix are limited's, the cast count the
   board's; on Commander an opponent's attack may not be at you, so the carried events read high
   there while more opponent turns raise the share (the check's section F).
6. Life kept is in life points unscaled by the board's starting life (the trick's damage rule): its
   worth is the value layer's.
7. The population: front creature faces; a back face's Flash row stays unread; a card with a
   countering link of any kind is out, WARD TOO (M-F's row C held the stops; two played cards, The
   Unagi of Kyoshi Island and Aboleth Spawn, hold only ward, which the counter number files as
   protection: the run measured the Unagi in the main population, so they are KNOWN LEFT OUT until
   a slice of their own sizes them by their band: backlog), as is one with a removal figure of its own on
   the opponents' side on limited (row K); a star or X body is out and no legal card reaches it
   today; granted flash and flash for a cost keep their own groups.
8. Overlaps to come (the check's change 7): when a one-shot protection number or an ability's
   one-turn boost number lands, the ambush's life kept on those cards (protection 13, boost 30 of
   M-F's card-sets) overlaps them: the backlog.
9. The no-attack timing is read as measured: kills +0.015 and life kept -0.006 an arrival, both
   inside the control's error. It adds about 3% to the kills and takes about 0.4% from life kept.
10. The lanes are not switched; nothing the tuner reads moves (`test_nothing_reads_the_number`).
11. Presence credits a flash creature that died on its arrival turn a stay it never had (backlog).
12. Only the flash face's own links count: a modal double-faced card whose other face pays life
    (Hydroelectric Specimen // Hydroelectric Laboratory) keeps its life kept.

### Odd offers, as the coordinator decided them

All nine as (a), as built: `saved` 0 with its word; the no-attack timing read as measured; any life
link of its own takes life kept away; the counted kill is M-F's own rule (28); any countering link
(16); a star or X body unsized; life kept unscaled off limited; the flash line where a number
already moves with it is a slice of its own (G229.1); the Flash row of a card outside the
population is Z with the ambush's word.

### Left out

Noncreature flash (84 cards); the counted kills (28: their row K INFO, attack kills +0.585 an
arrival); the countering cards (16); the flash line where a number moves with it (G229: its own
slice); flash permissions and cost flash; the opposing side's flash (unmeasurable: the hand).

## Merged (2026-12-18)

- The merge gate on `28c35d83e` (on main `a5c1bba5f`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 0; none; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 647; flash ambush 647 cards, 2190 cells (changed word 647, gained a figure 374); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (cc8950a1d3bc)
- CI's checks (run the way CI sees the machine): 9 suites done, 21987 tests passed (18509, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 43.3% (4,825), the land drop 0.3% (29), partly 47.3% (5,274), unread 9.1% (1,014), other 0.0% (0)
  - nonland, play-weighted: covered 49.3%, the land drop 1.7%, partly 40.3%, unread 8.6%, other 0.0%
  - lands, cards (726): covered 1.2% (9), the land drop 65.2% (473), partly 29.9% (217), unread 3.7% (27), other 0.0% (0)
  - lands, play-weighted: covered 0.9%, the land drop 83.0%, partly 14.0%, unread 2.1%, other 0.0%
  - nonland: 61 cards changed class (0.47% of play weight); covered +59 (0.47%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- a new number, the flash ambush (decision 66): a flash creature's arrival on the opponent's turn, per seen copy, in three units never added (their creatures killed, yours kept: 0 inside its error, your life kept); measured on limited (M-F, re-derived), carried on Brawl and Commander; the lanes not switched
