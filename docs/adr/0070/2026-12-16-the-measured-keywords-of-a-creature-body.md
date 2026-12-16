## Amendment, 2026-12-16: the measured keywords of a creature's body

Body slice 2 (the design `~/mtg/tuner-work/cause-graph/drafts/design-body-slices.md`,
section 4.2): each keyword a printed creature card prints that the measurement has a
column for adds its rent to its kind's (ADR-0070's amendment "the body presence of a
creature card"). Read by nothing: no lane, existing number, need page or swap moves,
and it is not scored.

### The owner's decisions it builds on (2026-12-15, by picker)

- (1) HASTE: "Price the arrival-turn attack": never the measured haste rate (negative
  early: it describes the cards that print haste). Not this slice (slice 4).
- (2) CELLS WHERE THE THREE ROUTES DISAGREE: "The cautious end, marked stated": the
  smallest in magnitude of the three routes when they share a sign, else 0; stated,
  counted apart.
- (3) PRINTED LIFELINK: "Yes: measured figure alone": a lifelinker's own value is its
  measured keyword figure; the life number's combat lifelink feeds plan value only
  (lifegain payoffs); a granted lifelink goes through the grants family.
- The coordinator's G182: keyword labels by turn BAND.

### The formulas

- A keyword's rate `r_j(t)`: the follow-up's model L coefficient of one more creature
  printing it, beside its kind's "with none of the keywords" (route B, pooled on the
  play and draw by route A's states; points of win chance).
- Its cell's label: its turn band's (the follow-up's `kw-table.csv`, the table the owner
  ruled on): held reads the turn's route B; "no rate offered" the cautious end of the
  turn's own three routes, `min(|B|, |A|, |A'|)` with their common sign, else 0, status
  `stated`; thin the turn's route B, marked thin (no keyword cell in turns 1 to 12 is
  thin); not identified (a column dropped from both rows) 0.
- Its rent, on its carrier kind's stay (STATED: the stay run is by kind, not by
  keyword; design section 7): `rho_{j|k}(12) = r_j(12) / sum_{u=12..20} s_k(u | 12)`,
  `rho_{j|k}(t) = r_j(t) - sum_{u>t} rho_{j|k}(u) s_k(u | t)`, flat past turn 12.
- The card: `presence = sum_t rho_k(t) w(t) + sum_j sum_t rho_{j|k}(t) w(t)`, over the
  columns it reads (`body_presence.keyword_columns`): menace, deathtouch, trample,
  vigilance, lifelink, first strike (`first_strike_only`: first strike and no double
  strike), double strike, defender. A card printing double strike reads double strike's
  column alone (the measurement's columns are separate; CR 702.4b: a creature with
  double strike assigns combat damage in both combat damage steps), never first strike's
  beside it. `Presence.sources` keeps the kind's rent and each keyword's apart;
  `Presence.parts` files every turn's product by its cell's status. Brawl and Commander
  carry limited's total, as slice 1's fix round 1 decided.

### The file

`data/body_presence.json` re-written by
`~/mtg/tuner-work/cause-graph/impact/body-slice-2/body_inputs.py` (slice 1's script with
the band labels), digest `32edd515ce6dfd40f426f0bf8e84e5ea388a14d27513ad2ed0006fd43c56835d`
re-pinned. Only the keyword cells and keyword rents move: 148 held, 66 stated (72 under
the per-turn labels), 2 not identified; the turn's own agreement is kept as
`label_turn`. The kind cells, the stay and the kind rents are unchanged. A test holds
every keyword cell to its band label and the owner's rule
(`test_a_keyword_cell_is_labelled_by_its_band`).

### The facts

`CreatureBody.keywords`: the front face's printed keywords, folded
(`ConceptTree.card_keywords`, `reads.normalised_keyword_name`). `attacks_with_defender`:
the new shared `reads.lets_itself_attack`, a "can attack as though it didn't have
defender" of its own on itself (a static, or the mode an activated or granted ability
adds: Backstreet Bruiser, Wall of Wonder) or a `RemoveKeyword` of `Defender` on itself
(Torpid Moloch); one walk with `lets_defenders_attack` (`_defender_attack_grants`), whose
answers and lanes are unchanged.

- Lifelink (decision 3): a printed lifelinker reads its measured rent alone; nothing
  from the life number is added. The life number's docstring now says so: its
  `COMBAT` status (combat lifelink, not sized) points to this number for a printed
  lifelinker's own value and, once sized, feeds plan value only.
- Defender: its measured (negative) rent is read once. A defender is no "can't attack"
  drawback body (slice 1's fix round 1 reads defender as a keyword: CR 702.3b), so the
  two never double. A defender whose own text lets it attack reads 0 there, marked
  (the design's 4.2: 57 cards).
- Not read here: haste (decision 1, slice 4: marked on the presence, 632 cards);
  flying and reach (the kind's, slice 1); indestructible, hexproof, ward, protection,
  the evasions and every keyword with no column (slices 3 and 8, M-D, M-H).

### The census (whole bulk, 35,447 game cards; `body-slice-2/census-out/census.txt`)

- 18,444 creature cards with a presence; 3,274 read a measured keyword (3,164 legal
  somewhere): trample 890, vigilance 719, menace 390, lifelink 380, first strike 379,
  deathtouch 345, defender 307, double strike 122; 224 read two or more.
- Each keyword's part on limited (legal cards, points): double strike median +3.56
  (+2.40 to +4.14), deathtouch +1.57, first strike +1.50 (the cautious end), vigilance
  +1.22, trample +1.08, menace +1.05, lifelink +0.88, defender -1.27 (-2.07 to 0).
- 2,827 cards read a stated keyword part (first strike's every band, menace yours 1-6,
  deathtouch and trample yours 7-12, vigilance yours 10-12, defender yours 4-12).
- The distribution on limited moves from max 18.212 to 20.376, mean 9.048 to 9.247.
  The twenty largest: Atraxa, Praetors' Voice 20.376 (flying large + deathtouch,
  vigilance, lifelink), Odric, Blood-Cursed 18.734, Spider-Man 2099 18.243,
  Sleep-Cursed Faerie 18.212, Chromanticore 18.188, Faithbound Judge 18.073, Dragon
  Sniper 17.574, then mana value 4 flying large bodies with vigilance or trample
  (17.345 to 17.449).
- The played pool: NEWLY COVERED (every unread row a measured keyword of this slice,
  flying or reach, at least one of this slice's, and a presence) 313 cards, play
  weight 0.0205 (trample 84, vigilance 78, deathtouch 65, menace 59, first strike 31,
  double strike 14), against the design's "alone 236 cards, 0.018" (which counted a
  card whose only unread row was one keyword; this count also takes the flying and
  reach rows slice 1 reads); and 74 more (0.0066) whose only other unread row is the
  life row of a printed lifelinker (counted apart: that row may hold other life text).

### The hand values (`body-slice-2/hand-recomputation.txt`; limited, Commander equal)

Each term the file's `rent["yours"][kind][min(t, 12)]` and
`keyword_rent["yours"][column][kind][min(t, 12)]` times `w(t)`; the tests hold each
source within 1e-5.

| card | printed | kind | kind part | keyword parts | presence |
|---|---|---|---|---|---|
| Vampire Nighthawk | mv 3, 2/3 flying, deathtouch, lifelink | flying medium | 11.959903 | deathtouch 1.783977, lifelink 0.876628 | 14.620508 |
| Colossal Dreadmaw | mv 6, 6/6 trample | neither large | 8.303456 | trample 0.837300 | 9.140756 |
| Serra Angel | mv 5, 4/4 flying, vigilance | flying large | 13.702217 | vigilance 1.184727 | 14.886945 |
| Fencing Ace | mv 2, 1/1 double strike | neither small | 8.853464 | double strike 3.881368 | 12.734831 |
| White Knight | mv 2, 2/2 first strike | neither small | 8.853464 | first strike 1.719089 (stated) | 10.572553 |
| Wall of Omens | mv 2, 0/4 defender | neither small | 8.853464 | defender -2.018571 | 6.834892 |
| Novice Knight | mv 1, 2/3 defender that attacks | neither medium | 14.484547 | defender 0 (marked) | 14.484547 |

Vampire Nighthawk (2/3, P+T 5) is a flying MEDIUM body, not small. First strike yours,
turns 1 to 6 (B, A, A' -> r): t1 +0.700, -1.188, -1.156 -> 0 (signs differ); t2 +2.634,
+2.756, +2.659 -> +2.634; t3 +3.049, +3.102, +2.930 -> +2.930; t4 +2.836, +2.307,
+2.018 -> +2.018; t5 +2.597, +1.823, +1.662 -> +1.662; t6 +2.527, +1.613, +1.551 ->
+1.551.

### What this number is not

- "The rate of the cards that print it": a printed keyword correlates with rarity and
  card quality ("often better, rarer cards with other text"); route B holds the deck and
  pilot, not the card, so the rate is an association, never the keyword's own worth.
- A granted keyword (an Aura, Equipment, an anthem) is not read: it was invisible to the
  measurement, and here it is the grants family's.
- One number across sizes: the small / not-small halves of deathtouch, trample and
  first strike (the follow-up's 5b) are INFO, not read.
- The menace interaction by the other side's creature count (the follow-up's section
  6) is held in the file (`info`) and not read.
- Nor a keyword a card's text only names (see known wrong).

### What stays known wrong

- A keyword the card's text only names (a grant to others, a choice, a count, a die)
  reads as printed: the record's keyword list (phase's `keywords`, the same as
  Scryfall's) holds every keyword the text names. 7 legal cards read a measured keyword
  they don't print (Odric, Blood-Cursed; Commander Mustard; Zur, Eternal Schemer; Mardu
  Thunderkite; Angelic Skirmisher; Steel Seraph; Celebr-8000), and 3 read a kind they
  don't have (Odric and Mwonvuli Beast Tracker as reach, Celebr-8000 as flying).
- A one-drop reads less for the same keyword: the keyword rents at turns 1-3 are
  negative in 70 cells (67 after fix round 1; deathtouch on neither small -2.06 at turn
  1), the early stocks' association again (Typhoid Rats' deathtouch 0.98, Vampire
  Nighthawk's 1.78). The owner kept the early turns as measured ("Keep as measured",
  body slice 1's fix round 1).
- (As first built; fixed in fix round 1.) The per-turn cautious end read above the
  band's route B in first strike yours turns 2 and 3 (+2.634 and +2.930 against the
  band's B +2.127 and its cautious end +1.477).
- A cast restriction's early turns are not read (Spider-Man 2099, which can't be cast
  in its first three turns, reads its mana value's arrival: 18.243).
- The keyword rents stand on the carrier kind's stay (stated); a keyworded body that
  stays longer or shorter than its kind is not read.

### Odd offers (both readings; nothing decided)

1. A "no rate offered" band: the cautious end of each turn's own three routes (as
   built), or the band's pooled cautious end applied to each of its turns (the design's
   example, first strike yours 4-6: +1.752 for the band, against the built turns'
   +2.018, +1.662, +1.551).
2. A defender that attacks only under a condition or a cost (Backstreet Bruiser, Wall of
   Wonder): 0 (as built), or its defender rent times the share of its turns it can attack.
   Novice Knight reads 14.485, a plain 2/3 one-drop, and ranks above Siege Rhino.
3. A card that prints both first strike and double strike: double strike's column alone
   (as built), or both columns (the measurement had no such card in a column of both).
4. The coverage gain: cards newly covered with flying and reach (313, as built), or
   the design's "alone" count (one keyword the card's only unread row).

### BEFORE ANYTHING READS THIS NUMBER

- Everything slice 1's amendment lists, and the other text's double count (decision 4):
  a keyword's rate holds its cards' other text too.
- The cast-restriction arrival (Spider-Man 2099) and named-but-absent keywords (Odric).
- The four odd offers above.
- Haste (slice 4), evasion and blocking (slice 3), protection keywords (slice 8).
- The keyword read from the card's own keyword abilities, not the record's name list
  (fix round 1: the tree cannot tell them apart on 586 creature cards; below).
- The cautious end never above the band's route B (odd offer 1; settled in fix round 1).
- A conditional defender's reading (odd offer 2; settled in fix round 1).
- The negative early keyword rents (a one-drop gets less for the same keyword): the
  owner kept the early turns as measured; revisited at the refit.

## Fix round 1 (2026-12-16)

The independent review (`drafts/review-body-slice-2.md`: MERGE AFTER TEXT FIXES plus
tests; two keyword cells and two rents re-derived from the measurement's own files, the
file diffed cell by cell, six creatures by hand to 2e-15). The coordinator's readings
(G186, on the reviewer's recommendations, following the owner's rulings while he
sleeps):

> (a) THE CAUTIOUS END IS THE BAND'S on every turn of the band: the owner ruled the rule
> while being shown the band figure ("first strike on turns 4-6 reads +1.75 instead of
> +2.66"); a per-turn reading sits ABOVE the band's plain figure on two turns (first
> strike yours turns 2 and 3: 2.63 and 2.93 against 2.13), which is not cautious.
> (b) A DEFENDER THAT CAN ATTACK ONLY UNDER A CONDITION OR BY PAYING A COST keeps
> defender's rent at the share of the time the condition FAILS: one minus the board's
> one condition value (`Board.conditional`, the owner's "one value for every
> condition"; read from the board, never typed); a defender whose own text lets it
> attack with NO condition reads no defender rent, as built.

### The fixes

- **(a) The band's cautious end.** A "no rate offered" keyword cell reads the cautious
  end of its band's pooled routes (`kw-table.csv`'s B, A, A') on each turn of the band.
  The file is re-written by `body-slice-2/body_inputs.py` (digest
  `b4afb0f5d1325a6c14545cfe0766347793692d509b6f79c1228eb2e5a005b8ea`); 59 stated cells
  and the keyword rents they solve to change, nothing else (the kinds, the stay, the
  kind rents and every held cell equal). First strike yours: turns 1-3 +1.477 (was 0,
  +2.634, +2.930), 4-6 +1.752 (the figure the owner was shown), menace yours 1-3 +0.995,
  4-6 +1.399.
- **(b) The conditional defender.** `reads.lets_itself_attack` tells `always` (a static
  of its own with no condition) from `conditionally` (a static's own condition, an
  activated ability's cost, a trigger's event), by structure; a conditional defender
  keeps defender's rent at `1 - Board.conditional` of the board it is read on. Of the
  310 creature defenders in the bulk, 57 attack conditionally and none always.
  Novice Knight by hand: kind 14.484547 (neither medium, mana value 1) plus defender
  `sum_t keyword_rent[defender][neither medium][min(t,12)] w(t) x (1 - 0.70)` =
  -0.396481; presence 14.088065 (it was 14.484547).
- **Keywords a card only names (item 3): STOPPED.** The tree cannot tell a printed
  keyword from a named one on these cards (`body-slice-2/named_keywords.py`,
  `named-keywords.txt`): phase's keyword list is the record's (it holds every keyword
  the text names), and the face's units name a keyword only where phase typed the
  clause that names it. Odric, Mardu Thunderkite, Angelic Skirmisher and Celebr-8000
  name their extra keywords in clauses phase leaves unparsed, so the tree shows no
  reference at all and reads them as printed; Commander Mustard and Steel Seraph print
  a keyword that their typed grants also name (vigilance; flying), so a rule "named in a
  unit, so not printed" would drop a printed one; Zur and Mwonvuli Beast Tracker would be
  right under that rule. Across the bulk, 586 creature cards (565 legal) hold a body
  keyword that a unit of theirs also names (flying 308: Cloud Elemental, Wind Dancer;
  trample 77; vigilance 50; deathtouch 40; Wurmcoil Engine), each ambiguous by structure.
  Nothing is built; the reading stays as before, listed for the coordinator. Arena's
  printed flags confirm it: Odric prints none; Zur, Mardu Thunderkite and Steel Seraph
  print only flying. Fix by a per-card correction row each, not a structural rule (the
  backlog).
- **The tests** the review's surviving mutations ask for: Boggart Brute's menace by
  hand (1.037161), the opposing side's keyword rent (Boggart Brute as an opponent's,
  menace 1.424577), a creature that lets its controller's defenders attack holds no such
  text on itself (Felothar the Steadfast), and the stated tail past turn 12 (Boggart
  Brute's 0.412146). Twenty scripted mutations each fail a test.

### The movers

On limited (Commander carries the same): 2,782 legal cards move. Without the
defenders, 2,480 move by a median 0.003 points; the largest moves are first strikers at
mana value 2 (Advance Scout, Black Knight 10.573 to 10.126: turns 2 and 3 no longer
above the band) and Kari Zev, Skyship Raider (11.711 to 11.162). The 57 conditional
defenders drop by 0.15 to 0.73 (Demon Wall 13.984 to 13.258; Backstreet Bruiser 12.792 to
12.171). The hand values now: Vampire Nighthawk 14.622938, Colossal Dreadmaw 9.141259,
Serra Angel 14.894419, Fencing Ace 12.734831, White Knight 10.126097, Wall of Omens
6.835356, Novice Knight 14.088065, Boggart Brute 11.317347.

### Notes

- For the coverage query (another slice): a printed lifelinker's lifelink row is
  covered by the body number (the owner's decision 3); the life row's other life text is
  not. The coverage query should split the life row into keyword lifelink (covered here)
  and other life text (still unread); the 74 cards above count only where their life row
  is the keyword alone.

## Coverage (the registry round, 2026-12-16)

The coverage query (merged to main the same night; CLAUDE.md: "a new link family adds
its registry row in the same slice") did not yet know the measured keywords this slice
prices: against main, "+0 cards covered", `keyword:Trample` 384 played cards unread.
The registry now reads them (`_proof_kit/workers/coverage.py`'s card row carries
`body.keywords`, read from `body_presence.keyword_columns`, the number's own set, and
`body.keyword_reasons`; `_proof_kit/coverage.py`'s `_body_keyword` classes the rows):

- Covered by the presence family, on a sized body: Menace, Deathtouch, Trample,
  Vigilance, Lifelink, First strike, Double strike, Defender, each with its own input:
  stated where a turn the copy can be out reads a "no rate offered" band at its
  cautious end, else the body's (carried off limited on the Brawl board the query
  reads). Printed lifelink is the body number's (the owner's "measured figure
  alone"); a lifelink the card grants is another unit's row and stays the life
  family's "waits on combat damage". Defender is priced now, so it leaves the
  no-value list's example of a restriction on the card itself.
- Not covered, with its reason word: haste on a sized body ("presence: haste: not read
  (its arrival-turn attack is slice 4)": 257 played cards, 1.99% of play weight), and
  every one of those keywords on a body the number leaves unread (its reason word: a
  drawback, a star or X size, toughness 0). A Vehicle's keywords stay unclassed by the
  body family (its facts carry none). A keyword a card only names counts as printed
  (the stop above: the tree cannot tell them apart).
- How the status is filed (the verification's note): the body's own part is filed at
  its board's status, though every presence holds a stated tail past turn 12; a keyword
  is stated where any turn the copy can be out reads a cautious-end band. By the
  keyword's rule every body would be stated.
- Known wrong: first strike printed beside double strike stays uncounted (the number
  reads double strike's own column and no first-strike rent beside it; the row says
  uncounted where it could say covered by the double-strike column: the backlog).

The headline (the gate dump of `f727ec67`, its rows made again by this worker,
`body-slice-2/coverage-after-registry.txt`; `--against` main's baseline `c6f919ed`):
nonland covered 32.8% of cards (3,657) and 38.2% of play weight; 401 nonland cards newly
covered (all from partly), 2.69% of play weight, of which 380 cards (2.48%) rest on a
stated input (the cautious-end bands), 12 on an `unknown` one from another family and 9
carried (`body-slice-2/coverage-gain.txt`: Sheoldred, the Apocalypse; Fury; Primeval
Titan; Baleful Strix). No card left the covered class.

## Merged (2026-12-16)

- The independent review (`drafts/review-body-slice-2.md`) and its two verifications (fix
  round 1; the coverage registry round), by a reviewer who did not write the slice: MERGE
  AFTER TEXT FIXES each time, the wording applied. The band figures, the conditional
  defender and the hand values equal the reviewer's own; the stop on keywords a card only
  names is honest (a per-card correction row each: the backlog).
- The merge gate on `1c1cc000` (on main `85873c53`): the whole pool compared with main's
  baseline: no number, link fact, link value, lane or need page moved on any of 35,447
  cards (no scoring run); the source stamp equal; CI's checks passed.
- Coverage (`proof-kit coverage --summary --against` main's baseline, the rows made with
  this slice's own kit, since the slice changes the kit's worker: a gate run from main's
  kit showed "+0"): played nonland cards covered by a number 29.2% to 32.8% of cards
  (3,256 to 3,657) and 35.5% to 38.2% of play weight; 401 cards from partly to covered,
  none leaving; of the covered weight 21.2 points now rest on a stated input (18.7
  before), 16.7 on an unknown one, 0.3 carried. Lands unchanged. Haste stays uncounted
  (257 played cards, 1.99% of play weight: slice 4).
- Nothing reads `presence`.
