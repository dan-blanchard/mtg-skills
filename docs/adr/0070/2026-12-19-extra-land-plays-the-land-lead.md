## Amendment, 2026-12-19: extra land plays: the land lead

Slice M3 of `drafts/design-mana-that-had-a-use.md`. An extra land play (CR 305.2, 505.6b) or a
land card put from the hand (CR 305.4) is now read in MANA THAT HAD A USE
(`mana_use.mana_with_a_use`), off the LAND LEAD measured from the 17Lands replays (measurement
M-L, run 3: FDN and MKM). Until now these links read 0 with the word "an extra land play or a land
from the hand: slice M3's". Those that fit the measured lead now carry a figure. The rest keep a
word that names why. `mana_made` and its stated two-turn window (`EXTRA_LAND_TURNS`, the owner's
2026-11-30) are unchanged. They are shown beside the new figure and never added to it. The figure
is STATED with a printed range. Read "BEFORE ANYTHING READS THIS NUMBER" first.

### The owner's decisions it builds

- 3 and 17: the unit, mana that had a use.
- 13: a figure is never borrowed for another kind. So repeating, conditional and paid uses stay
  unsized.
- 14 and 65 (G236's Q2): on Brawl and Commander the board's own timing is used, and the cells
  are CARRIED from limited.
- 25: the status is the worst input carrying at least 1%, which here is STATED.
- 74, 75 and 88: the stated parts are QUICK PASS readings.
- The coordinator's rulings: G236 (measure the lead first, build once; Q3 lands from the
  graveyard out; the odd offers 1 (a), 2 (a), 3 (a), 4 (b)), G240 (kind D unsized), G247 and
  G252 (statics stated; a card's own draw never in the lead), G261 (the reading ends STATED:
  MIRROR is the point, 3 times STATE's gap is the lower end) and G267 (re-derived within a
  stated tolerance).

### The unit and the formula

The unit is mana that had a use, per seen copy over a game.

**ONCE.** This covers a play or put made as a spell resolves or as the card enters, counted
once. For a use on own turn t (the link's uses by turn, `mana_impact.uses`):

    worth(t) = m(t) x sum over h of mix_h(t) x sum over u >= t + w of [R(u) / R(t)] x S_land(u - t) x lead_h(t, u)

- `lead_h(t, u)` is the run's `L1_used_made`: the lead's lands in play on u whose mana had a use,
  per MADE play on t with h lands in hand before the drop (h2, h3, h4+). It is MIRROR, variant
  ALWAYS.
- `m(t)` is the made plays per cast.
- `mix_h(t)` is the made plays' mix of h. Both come from the own-turn casts of the one measured
  card, binned 1-2 / 3 / 4 / 5 / 6 / 7-8 / 9+.
- `w` is 1 for a land put tapped (G236's odd offer 1 (a): its own turn reads nothing), else 0.

**STATIC.** This covers a static "you may play an additional land on each of your turns", with
k = 1 or 2 plays. For a use on own turn t:

    worth(t) = sum over a of w(a | t) x sum over u >= t of [R(u) / R(t)] x S_land(u - t) x (Ls_k(a, t, u) - Ls_k(a, t - 1, u))

- `Ls_k(a, d, u)` is the run's `Ls_used_mix`, variant TAKEN (the take share inside), weighted by
  the hand at arrival. It is the lead on u with the source out on own turns a..d.
- `w(a | t)` is the share of the copies out on t that arrived on a (`impact.arrival_profiles`).
- An arrival past own turn 12 reads the a = 12 cells by its offsets, which is stated.

On every board, R and S_land are the board's own (`_lasting`).

### The rules (each line from `rules-lookup`)

| rule | text (as printed) | read as |
|---|---|---|
| 305.1 | "A player who has priority may play a land card from their hand during a main phase of their turn when the stack is empty. Playing a land is a special action..." | the land drop |
| 305.2 | "A player can normally play one land during their turn; however, continuous effects may increase this number." | `land_play` |
| 305.2a | "...compare the number of lands the player can play this turn with the number of lands they have already played this turn..." | k plays a turn |
| 305.4 | "Effects may also allow players to "put" lands onto the battlefield. This isn't the same as "playing a land" and doesn't count as a land played during the current turn." | a put from the hand: a land beyond the drop |
| 505.6b | "...if they haven't played a land this turn (unless an effect states the player may play additional lands)..." | `land_play` |

### Built from the shared reads, extended, never cloned

- No link fact is new. The number reads `kind`, `from_zone`, `delivery`, `repeatable`, `tapped`,
  `amount`, `whose`, `conditional`, `unpriced`, `lands_lost` and `x` / `open_count`.
- It uses `mana_impact`'s own machinery (`uses`, `_lasting`, `_wait`, `_stays`) and
  `impact.arrival_profiles`.
- The new entries are `mana_impact.is_early_land`, `lead_kind`, `lead_cells`, `_land_lead`,
  `_lead_once` and `_lead_static`, `impact.land_lead_input`, and `mana_use.card_link_word`.
- The inputs file is `data/land_lead.json`. It is written by
  `impact/extra-land-plays/plan2/land_lead_inputs.py` from the run's `land_lead.json`
  (sha256 `cc9c1ccd...`) and `report.txt` (`36306fb4...`), and its digest is pinned.

### The registry and the coverage words

The mana family's row is unchanged. `_mana_why` now reads `mana_use.card_link_word` (it takes the
card). The word "slice M3's" goes. Its links now read:

- sized and STATED;
- `SYMMETRIC` (M4's; G236 2 (a));
- `X_AMOUNT`;
- `PLAY_CONDITION`: "unsized: an extra land play or a land put from the hand under a condition:
  no cell of the land lead";
- `PLAY_NO_CELL`: "unsized: a repeating, event-opened or paid land put or extra land play (an
  opponent-paced one is slice M3c's): no cell of the land lead";
- `PLAY_LANDS_GIVEN`: "unsized: an extra land play on a card whose own text gives lands up: no
  cell of the land lead". This is The Gitrog Monster's upkeep sacrifice and Zell Dincht's
  end-step return (`links.mana.card_land_costs`).

### The census (main `3f8a2cc5c`, the played pool)

Rebased on main `6e86671ee`: the same counts (`census-rebased.txt`).

- 67 played cards carry the M3 word (65 NONLAND, 2 lands).
- 34 NONLAND gain a figure, 1.178% of nonland play weight. No land gains one.
- 12 NONLAND turn COVERED, 0.495% of nonland play weight, 0.247% of all. They are Exploration,
  Kami of Bamboo Groves, Arboreal Grazer, Captain Kathryn Janeway, Azusa, Till and Tend,
  Thalia and The Gitrog Monster, Plant Beans, Hugs, Flubs, Prismatic Undercurrents and Aesi.
- Unsized, NONLAND / lands, nonland weight:

| word | cards | nonland weight |
|---|---|---|
| `SYMMETRIC` | 2 / 0 | 0.000% |
| `PLAY_CONDITION` | 6 / 0 | 0.026% |
| `PLAY_LANDS_GIVEN` | 2 / 0 | 0.008% |
| `PLAY_NO_CELL` | 21 / 2 | 0.248% |

- No other family and no other card moved (`slice-kit census`, every family, three boards).

### The hand examples (`plan2/hand.py`: the run's own cells, the formula written out)

Each cell is the point (MIRROR, the upper end) / the low end.

| card | limited | Brawl | Commander |
|---|---|---|---|
| Explore (once, untapped) | 0.3933 / 0.3614 | 0.3460 / 0.3179 | 0.3375 / 0.3084 |
| Growth Spiral (a put, untapped) | 0.3933 / 0.3614 | 0.3460 / 0.3179 | 0.3375 / 0.3084 |
| Arboreal Grazer (a put, tapped) | 0.5992 / 0.5057 | 0.6065 / 0.5119 | 0.5521 / 0.4660 |
| Exploration (static) | 0.6372 / 0.5585 | 0.7674 / 0.6726 | 0.7150 / 0.6267 |
| Azusa (static, k = 2) | 0.5902 / 0.5172 | 0.5945 / 0.5210 | 0.5591 / 0.4900 |
| Dryad of the Ilysian Grove (static) | 0.4700 / 0.4119 | 0.4760 / 0.4172 | 0.4453 / 0.3903 |

- The low end for a once card is the own-turn part plus the later part x (1 - 0.1561).
- The low end for a static is the whole x (1 - 0.1236).
- Mana made, unchanged, on limited: Exploration 2.1926, Explore 0.5362, Arboreal Grazer 1.0712,
  Azusa 1.7455.

### Left out

- Lands played from the graveyard (Crucible of Worlds; G236 Q3: about 10 cards, 0.35%). There
  is no link for them.
- An opponent-paced put (Burgeoning: slice M3c).
- Symmetric plays (M4).
- A conditional, repeating, event-opened or paid play or put (kind D, G240).
- X and open counts.
- A card whose own text gives lands up.
- A hold model for a land-ahead player (decision 74).
- Cultivator Colossus's "repeat this process": only the first put is read (a floor; the
  coordinator's G288 keeps the floor).
- Azusa's Many Journeys' chapter I (a cast-turn one-shot by CR 714.3a and 714.2b): later.

### BEFORE ANYTHING READS THIS NUMBER

1. The figure rests on TWO SETS, FDN and MKM, and ONE MEASURED ONE-SHOT CARD, Tail the Suspect,
   whose casts give `m(t)` and the h mix. Every other one-shot card reads that card's per-cast
   figures, stated. Tail the Suspect draws no card (it Investigates) and its casters select for a
   land in hand: offers per cast are 1.09 to 1.84 times all games' spare-land share at own turns
   2 to 8 (the run's I4). So a creature cast for its body (Arboreal Grazer, Kami of Bamboo
   Groves, Cultivator Colossus) reads HIGH, least on turns 1 and 2, and a card that draws before
   or with its play may read LOW.
2. Every cell past the play's own turn is STATED. Only the offer turn's own cell (u = t) is
   measured, and no test separates MIRROR from STATE at any offset 1 to 8. Every static cell is
   stated, and so are the take share's bins 7-8 and 9+.
3. MIRROR is the UPPER END. STATE is NOT a bound. The lower end is three times STATE's gap, which
   the coordinator stated (G261): -15.6% on the stated one-shot cells (-9.1% on all one-shot
   cells; the ruling's -9.2% rounds 3 x 3.05%) and -12.4% on the static. -15.6% touches G240's
   15% line, and the coordinator accepted it with the range printed.
4. On HOB (outside the two sets), the one-shot Till and Tend's players held lands MORE, and so
   played fewer, than either model at offsets 3 to 5 (observed minus MIRROR -0.051 at k = 4,
   5.8 SE). They are a land ahead at own turns 5 to 7, where holding rises steeply with lands in
   play. MIRROR has no hold response. STATE's table never reaches a land-ahead player: main games
   have no lands entered = s. So both models over-read the lead there, and a hold model for a
   land-ahead player is the upgrade (backlog).
5. Nothing is claimed for other sets or other cards: not that the data favour MIRROR, and not
   that a land-ahead player does not hold more.
6. Brawl and Commander CARRY limited's cells. The 60- and 100-card decks (36 to 40 lands, ramp)
   may differ in either direction, and u > 12 rests on limited's few long games.
7. The take share is "measured, re-derived within 0.002" (G267: R2 3,010 / 3,636 against the
   re-deriver's 3,014 / 3,646). The CASE'S CUT is the run's own: Case of the Locked Hothouse's
   solved turns are out of the take, as a turn after one that ended with seven or more lands in
   play.
8. NOT RUN (decision 74): K1 on the six sets, S2 (land-faced MDFCs), the full 26-set pass and
   `measure twice` before a gate. The two-set run's byte equality was shown after the fact
   (REPEAT.txt).
9. The stated parts are QUICK PASS readings. Main has no QUICK PASS status yet, so they read
   STATED (backlog).
10. The figure is mana that had a use and is never added to `mana_made` (decision 3).
11. A second copy of a static reads its own k = 1, although two copies out together are k = 2
    (CR 305.2), so it over-reads; Oracle of Mul Daya's and Icetill Explorer's lands from the
    library or graveyard are not in the lead (under-read).

## Merged (2026-12-19)

- The merge gate on `2c44fc68b` (on main `ebe04d2be`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 0; none; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 104; mana 104 cards, 126 cells (changed word 104, gained a figure 42); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (7b5eea731755)
- CI's checks (run the way CI sees the machine): 9 suites done, 22392 tests passed (18914, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 48.7% (5,426), the land drop 0.3% (30), partly 42.8% (4,771), unread 8.2% (915), other 0.0% (0)
  - nonland, play-weighted: covered 54.7%, the land drop 1.7%, partly 36.1%, unread 7.5%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 66.7% (484), partly 28.2% (205), unread 3.7% (27), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 83.8%, partly 12.8%, unread 2.1%, other 0.0%
  - nonland: 14 cards changed class (0.53% of play weight); covered +12 (0.49%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Rebased twice (onto the quick pass's batch 0, then onto the ward slice); the whole suite was run on each rebased head before its gate (18,882 and 18,914 passed).
