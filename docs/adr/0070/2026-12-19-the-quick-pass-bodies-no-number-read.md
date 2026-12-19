## Amendment, 2026-12-19: the quick pass: bodies no number read

Bodies a card makes that are no token (an earthbend's land creature, a face-down 2/2) read as one more creature of their band arriving with the card, in points of win chance, QUICK PASS (`made_body_impact.made_bodies(card, board)`; a new card-level family `made body`, label `bodies made (no token)`). The owner's decisions 13, 14, 74, 75, 82 (no generic family for these), 88; G263, G265, G281 (a 0 with a word is no zero answer), G292 and G299 (a put whose recipient or type is unread is not read); G307 (the odd offers, each (a)). NOT SCORED; read by nothing the tuner reads.

### The unit and the formula

Per seen copy, in points of win chance, a link `l` of kind `k`: `made(l) = n_l x c_l x sum_a A(a) r_{K(l)}(a)`.

- `n_l`: bodies one use makes (an earthbend 1; manifest's printed count; manifest dread 1, CR 701.62a; cloak's count).
- `c_l = life_impact.chance(l)`: the delivered share (`general_inputs.json` `delivered_share`), times the one condition value for a condition, another player's decision or a weighed arm; 0 for a cast elsewhere.
- `A(a) = arrivals_impact.arrival_rows(card, board)`: the share of copies cast on own turn `a` (`Board.arrival`) times the share of games that reach `a`.
- `r_K(a) = arrivals_impact.stock(K, a)`: `data/body_presence.json` `kinds.yours[K][a]["r"]` (past turn 12, turn 12's).
- `K(l)`: the row kind `neither` by `body_presence.band` of P+T: an earthbend's is `0 + N + N` (CR 701.66a); a face-down body's `2 + 2` (CR 708.2a).

| input | read by | file, key | limited | Brawl / Commander |
|---|---|---|---|---|
| `r_K(a)` | `arrivals_impact.stock` | `data/body_presence.json` `kinds.yours` | measured (held / thin cells) | carried |
| `A(a)` | `arrivals_impact.arrival_rows` | `Board.arrival`, `Board.reaches` | measured | the board's own (stated) |
| `c_l` | `life_impact.chance` | `general_inputs.json` | stated / measured | as limited |
| body size and kind | `made_body_impact.size`, `kind_of` | `data/quick_pass.json` rows A5.1, A5.2 | stated (the rule's) | stated |

Status of every sized part: QUICK PASS. No new number typed; no new measurement.

### The rules (from `rules-lookup`)

```
701.66a. “Earthbend N” means “Target land you control becomes a 0/0 land creature with haste in addition to its other types. Put N +1/+1 counters on it. When that land dies or is put into exile, return it to the battlefield tapped under your control.”
701.40a. To manifest a card, turn it face down. It becomes a 2/2 face-down creature card with no text, no name, no subtypes, and no mana cost. Put that card onto the battlefield face down. That permanent is a manifested permanent for as long as it remains face down. The effect defining its characteristics works while the card is face down and ends when it’s turned face up.
701.62a. “Manifest dread” means “Look at the top two cards of your library. Manifest one of them, then put the cards you looked at that were not manifested this way into your graveyard.” See rule 701.40, “Manifest.”
701.58a. To cloak a card, turn it face down. It becomes a 2/2 face-down creature card with ward {2}, no name, no subtypes, and no mana cost. Put that card onto the battlefield face down. That permanent is a cloaked permanent for as long as it remains face down. The effect defining its characteristics works while the card is face down and ends when it’s turned face up.
708.2a. If a face-up permanent is turned face down by a spell or ability that doesn’t list any characteristics for that object, it becomes a 2/2 face-down creature with no text, no name, no subtypes, and no mana cost. A permanent that enters the battlefield face down also has these characteristics unless otherwise specified by the effect that put it onto the battlefield face down or allowed it to be cast face down. T
702.92a. Living weapon is a triggered ability. “Living weapon” means “When this Equipment enters, create a 0/0 black Phyrexian Germ creature token, then attach this Equipment to it.”
702.182a. Job select is a triggered ability. “Job select” means “When this Equipment enters, create a 1/1 colorless Hero creature token, then attach this Equipment to it.”
702.163a. For Mirrodin! is a triggered ability. “For Mirrodin!” means “When this Equipment enters, create a 2/2 red Rebel creature token, then attach this Equipment to it.”
111.10i. An Incubator token is a double-faced token. Its front face is a colorless Incubator artifact with “{2}: Transform this token.” Its back face is a 0/0 colorless Phyrexian artifact creature named Phyrexian Token.
701.36a. To populate means to choose a creature token you control and create a token that’s a copy of that creature token.
702.116a. Myriad is a triggered ability that may also create a delayed triggered ability. “Myriad” means “Whenever this creature attacks, for each opponent other than defending player, you may create a token that’s a copy of this creature that’s tapped and attacking that player or a planeswalker they control. If one or more tokens are created this way, exile the tokens at end of combat.”
```

### The shared reads used, none cloned

`reads.earthbend_effects`, `reads.effect_is_delayed`, `deaths.event_facts`, `bodies._record_facts`, `arrivals_impact.stock` / `arrival_rows`, `life_impact.chance`, `body_presence.band`.

### The registry row and the words

`Family("made body", units=(WIN_POINTS,), label="bodies made (no token)")` in `links/families.py`. Sized: a `MadeBodyLink` of kind `earthbend` with fixed counters or `face down` with a fixed count, used AT THE CARD'S ARRIVAL (a spell, or a trigger on the card's own entering or cast, not from the graveyard; no back-face or own-leaving guard: no card in the whole card data exercises one, the fix round's search `impact/quick-pass/a5/fix1/hunt_all.txt`), not in a delayed trigger, and (face down) under your own control. Words (0): `LATER` (widened: also an enters trigger that names other cards, as Verdant Dread's, and a door's unlock, as Weight Room's, CR 709.5h: both fire as their card arrives, read by no rule here), `COUNTED` (also a spell with {X} in its mana cost: phase drops "X times"), `OTHER_PLAYER` (a recipient on the tree that is not yours, unless the instruction enters the body under your control, `enters_under: You`: Etrata, Cybership, Orochi Soul-Reaver are `LATER`, the target there being whose library), `RECIPIENT_UNREAD` (a face-down body with no recipient on the tree in a unit that also counters a spell or removes a permanent, the tags the removal and countering links route: Fear of Impostors, Unwanted Remake), `NO_NEW_BODY` (a face-down body whose cards are permanents already on the battlefield, a tracked set chosen with no zone: Expose the Culprit); row words `EARTHBEND_BODY`, `FACE_DOWN_BODY`. The keyword rows of living weapon, job select and For Mirrodin! are carried by the Equipment's own token trigger (`ability_classes.OWN_CARRIER_TAGS`, `OWN_CARRIER_KEYWORDS`; CR 702.92a, 702.182a, 702.163a); the Germ under the Equipment stays the boost family's `OWN_BEARER`, so no card is covered by that alone.

### The census and the coverage (PREDICTED)

`slice-kit census 4db44aff6 <worktree> --played` after the fix round (`impact/quick-pass/a5/fix1/census-base.txt`): one family, `bodies made (no token)`, 62 cells a board, 62 differ, 22 gained, 0 lost, 186 cells in all (the build's: 26 gained; the fix round took four figures out: Fear of Impostors, Unwanted Remake, Valgavoth's Onslaught, Expose the Culprit). Coverage, MEASURED on the fix head by `classify(card_row)` over the played pool on its own base 4db44aff6 (a copy of the review's script, `impact/quick-pass/a5/fix1/coverage_classes.txt`): nonland covered 5,724 (59.030%) -> 5,735 (59.228%), +11 cards, +0.198 points; 351 nonland cards (3.436%) at quick pass; lands 494 -> 494; lost 0. Gained: Badgermole Cub; Dai Li Indoctrination (its discard mode already counted on this base); Earth Kingdom General; Threats Around Every Corner; Earthbending Student; Break Down the Door; Dai Li Agents; Twist Reality; Earthbending Lesson; Manifest Dread; Sandbenders' Storm. The build predicted +11 / +0.198 against c90bbf260 with Valgavoth's Onslaught in place of Dai Li Indoctrination; the review measured +12 / +0.202 with Valgavoth's; the fix leaves it unsized.

### Hand examples (per seen copy, limited / Brawl / Commander, `impact/quick-pass/a5/hand.py`; the code agrees to +-3% in the tests)

Badgermole Cub 9.0435 / 8.1883 / 7.8699; Toph, the Blind Bandit 7.2388 / 6.0991 / 6.1502; Bumi, Unleashed (P+T 8, large) 11.1624 / 8.1596 / 8.9962; Manifest Dread 6.6002 / 5.4313 / 5.7038.

### BEFORE ANYTHING READS THIS NUMBER

1. Fear of Impostors ("counter target spell. Its controller manifests dread") and Unwanted Remake ("Destroy target creature. Its controller manifests dread"): phase drops the recipient (no `target` on their `ManifestDread`), so a face-down body made in a unit that also counters or removes reads `RECIPIENT_UNREAD`, unsized. The rule is wider than those two: four legal cards that are not played and whose body is plainly yours read it too (Glitch Interpreter; Stay Hidden, Stay Silent; Under the Skin; Unnerving Grasp: their unit holds a bounce, a shuffle-away or a graveyard return beside the manifest dread), unsized, never a wrong figure (backlog: the dropped recipient, a correction-layer row).
2. Valgavoth's Onslaught's "manifest dread X times" and every spell with {X} in its mana cost (Wildcall, not played: its X is counters on one body, its figure is out too) read `COUNTED`, unsized: phase writes no count (`ManifestDread()`), so the fallback is the card's cost.
3. A mode of a modal spell is read as chosen, here as in every family: HIGH. Five cards sum exclusive outcomes across families (Sandbenders' Storm, Dai Li Indoctrination, Break Down the Door, Twist Reality, Expose the Culprit's cloak mode is now out); one rule for modes across the families is a backlog line (G314.7).
4. An earthbend's land creature taps for mana and is read as a full body: HIGH; its haste and cloak's ward {2} are unread: LOW; a manifested creature card turned face up and the +1/+1 counters a Room's door or Valgavoth's Onslaught puts on the body are unread: LOW. The smallest band holds a 1/1 and a 2/2 alike: HIGH for a 1/1. Apart from the band, a made body reads route B's rent over its kind's average stay where a printed body reads its rent over its own turns out: on limited a vanilla of the same size and mana value read this way is from 0.3% below to 9% above its printed presence (Grizzly Bears 9.04 beside 8.85, Hill Giant 9.38 beside 8.61, Rumbling Baloth 12.58 beside 12.62): mostly HIGH. That is why Badgermole Cub's 1/1 reads 9.04 above its own 2/2 body's 8.85 (the made body's route against the presence route, G314.8; the band is the same for both). Its return to the battlefield tapped when it dies or is exiled (CR 701.66a) is unread: LOW. Two earthbends in one text may target one land (one body) and are read as two (Cracked Earth Technique, Dai Li Agents): HIGH; Solid Ground's own replacement makes its earthbend a 4/4: LOW.
5. The rents are printed creatures' and tokens' by kind (route B), the body's stay its kind's average.
6. A body made later than the card's arrival is unsized (`LATER`) until its use turns are read through `life_impact.uses`.
6a. Left out by the fix round, with counts: a recipient-less face-down body beside a counter or a removal (2 played cards, 4 legal unplayed), an {X}-cost spell's bodies (1 played card, 1 legal unplayed), a face-down body of permanents already on the battlefield (1 played card), and awaken and a planeswalker's land animation (Part the Waterveil, Nissa, Who Shakes the World: no link, the backlog).
7. The token count does not count these bodies: a death theme's fodder misses them (the scored slice of offer 3).

### The odd offers as decided (G307)

1 self-animation: unsized, not built (a use rate of another kind). 2 later face-down makers: 0 with `LATER`. 3 self-copies, incubate, populate, myriad, tokens for another player: a scored token-count slice of its own (the tuner reads `impact.bodies`). 4 a living weapon's keyword row: carried by the Equipment's own token trigger. 5 cloak's ward: not carried.

### Left out

Self-animation (5 cards, 0.182%); a base P/T set on another creature (the boost family's); the token count's missing makers; noncreature copies and plain noncreature tokens (the mana family's and their own); digital conjure (arrivals / draws batches); evasion, toxic, wither, infect (G263.4).

## Merged (2026-12-19)

- The merge gate on `1930431b748f9aac67de77cd10eb9f796f5072c5` (on main `73892863d`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 12065; boost 10806, protection 2366; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 4583; arrivals 931 cards, 1935 cells (changed status 3, changed word 931, gained a figure 589, moved 2); bodies made (no token) 109 cards, 132 cells (changed word 65, gained a figure 44); boosts 2075 cards, 4685 cells (changed status 77, changed word 2057, gained a figure 1027, lost a figure 7, moved 85); counterspells 61 cards, 343 cells (changed word 61, gained a figure 54); effect events 1467 cards, 4461 cells (changed word 110, gained a figure 1370); protection 28 cards, 87 cells (changed status 1, changed word 14, gained a figure 15, lost a figure 3, moved 1); second cast 20 cards, 75 cells (changed word 18, gained a figure 20); cards whose readout raised: base 0, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (8857d25410ca)
- CI's checks (run the way CI sees the machine): 9 suites done, 22922 tests passed (19444, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 57.0% (6,354), the land drop 0.3% (32), partly 36.7% (4,090), unread 6.0% (666), other 0.0% (0)
  - nonland, play-weighted: covered 62.3%, the land drop 1.8%, partly 30.8%, unread 5.2%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.3% (503), partly 26.0% (189), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.2%, partly 11.4%, unread 2.1%, other 0.0%
  - nonland: 753 cards changed class (5.73% of play weight); covered +663 (5.12%), -1 (0.07%)
  - lands: 22 cards changed class (1.51% of play weight); covered +19 (1.47%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Merged as one of seven batches stacked on main 73892863d (arrivals, one-turn boosts, counters, bodies no number read, lasting boosts, cast locks, the generic events family; the stack's own review: drafts/review-stack2.md, G340); the gate's figures are the whole stack's, against the baseline e73334c6.
