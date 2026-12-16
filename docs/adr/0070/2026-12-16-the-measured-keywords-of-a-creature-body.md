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

### What stays known wrong

- A card whose text names keywords it does not have reads them, as phase's and the
  record's keyword lists give them (Odric, Blood-Cursed: menace, deathtouch, trample,
  lifelink, double strike, and the reach kind: 18.734).
- A cast restriction's early turns are not read (Spider-Man 2099, which can't be cast
  in its first three turns, reads its mana value's arrival: 18.243).
- Defenders that attack only after their own condition or cost read their defender rent
  as 0 whatever the condition (a stated reading of the design's "0, marked").
- The keyword rents stand on the carrier kind's stay (stated); a keyworded body that
  stays longer or shorter than its kind is not read.
- The keyword cells' "no rate offered" takes the cautious end per turn; at turn 1
  first strike's routes differ in sign and read 0.

### Odd offers (both readings; nothing decided)

1. A "no rate offered" band: the cautious end of each turn's own three routes (as
   built), or the band's pooled cautious end applied to each of its turns (the design's
   example, first strike yours 4-6: +1.752 for the band, against the built turns'
   +2.018, +1.662, +1.551).
2. A defender that attacks only under a condition or a cost (Backstreet Bruiser, Wall of
   Wonder): 0 (as built), or its defender rent times the share of its turns it can attack.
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
