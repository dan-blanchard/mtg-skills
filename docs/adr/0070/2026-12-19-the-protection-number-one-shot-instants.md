## Amendment, 2026-12-19: the protection number: one-shot protection instants

An instant that saves one chosen creature of yours (hexproof, shroud, protection, ward,
indestructible, regeneration; alone, with a one-turn pump, or with a lasting rider) is read from
the protection saves measurement M-P3: per seen copy over a game, your creatures kept, priced at
the kept creature's worth in points of win chance, the protection family's number; beside it,
never added, opposing creatures killed in the combat the save won, your life points kept and the
opponent's life points lost. The module `links/save_impact.py` (entry `saves(card, board)`, one
link `link_save`, the row rule `save_row`), dispatched from `protection_impact.link_protected`;
its points are added to `protected(card, board).yours`, its events are new parts of `Protected`
(`kept`, `kills`, `life`, `damage`). Every other one-shot protection link reads 0 with a truer
word. Read by nothing the tuner uses (`test_nothing_reads_the_number` in the protection, trick and
save tests); not scored.

### The owner's decisions it builds on

40 (protection is worth points of win chance; the events beside it, never added); 73 (one-shot
protection instants are CARRIED to Brawl and Commander as the tricks and the flash ambush are:
limited's per-cast figures and frame mix, times the board's own casts, the kept creature on the
board's own cast turns and game length, the mix and stocks limited's (G253.2), all stated; it
replaces the one-shot half of decision 39 for the row ONE (every kind outside it stays unsized on
every board); the one-opponent
reading is a lower end with three opponents); 13 (a figure only inside the population it was
measured on: every kind outside the row reads 0 with a word); 14, 61, 65 and 66 (own timing,
carried worth); 25 (a number's status is its worst input among those carrying at least 1% of its value: WORTH
and CARRIED_CASTS are stated, so every part is stated, limited's included); 37 to 39
(the protection links and their earlier numbers). The coordinator's G249 (the plan's eleven odd
offers, each (a), listed below) and "M-P3: RECONCILED" (the run stands; its figures re-derived).

### The unit and the formula

For a card in row ONE, sub-row `s` (kw, pt, ctr) and verb group `g` (aimed, destroy), each event
`e` (kept, kills, life kept, damage) per seen copy on limited:

    E_e(s, g) = sum over frames f of share_{ONE|s|g}(f) * fig_e(f)
      f = R|oppo_noattack (one opposing aimed removal, no attack): fig from ONE|ALL|g
      f = C|... (no removal): fig from ONE|s|ALL; a ctr cell skips the attack frames
      every other frame: 0 (unread)
    fig_e(f) = the frame's figure where read; 0 where printed and not read; a frame the run pools
               over a whose-turn reads that frame
    points = E_kept * V-bar
    V-bar  = sum_t a(t) V(t) / sum_t a(t);  V(t) = E_mix(t)[stock(k, t + 1)] * g(t)

`a(t)`: the share of seen copies cast on own turn `t` (`impact.cast_turns`: `Board.arrival`, the
instant-or-sorcery class, the card's mana value). `V(t)`: `protection_impact.kept_worth`, P2's
first-order worth of your average creature kept on the opponent's turn after own turn `t`, its
kind's stock from the next turn on the board's mix cell, times the share of games that go on. A
ctr cell reads kept alone (G249.6); a card whose face holds a life link reads no life kept
(G249.8). On Brawl and Commander every event is multiplied by the board's casts of a seen copy
over limited's (`cast_by(board) / cast_by(LIMITED)`, same class and mana value), and `V-bar` is
read on the board's own cast turns and game length (`Board.reaches`); the mix and the stocks are
limited's, carried.

| input | what | where | limited | Brawl, Commander |
|---|---|---|---|---|
| `PER_CAST` | a save's events per single cast, by frame | `protection_saves.json` `frames` | measured | carried |
| `FRAME_MIX` | a seen copy's casts by frame | `cells.*.share` | measured | carried |
| `CARRIED_CASTS` | the single-cast figure carried to multi-cast and busy turns | | stated | stated |
| `CASTS` | a seen copy's casts by own turn | `Board.arrival` | measured | stated |
| `WORTH` | the kept creature is your average creature, first order | `kept_worth` | stated | stated |
| `MIX` | your creatures' kind mix by turn | `boost_inputs.json` `mix.board` | measured | carried |
| `STOCKS` | the kinds' stocks | `body_presence.json` | measured | carried |

Every sized part is STATED on every board.

### The rules (from rules-lookup)

| rule | text it rests on |
|---|---|
| 702.11b | "Hexproof" on a permanent means "This permanent can't be the target of spells or abilities your opponents control." |
| 702.18a | "Shroud" means "This permanent or player can't be the target of spells or abilities." |
| 702.16b | A permanent or player with protection can't be targeted by spells with the stated quality and can't be targeted by abilities from a source with the stated quality. |
| 702.12b | A permanent with indestructible can't be destroyed. Such permanents aren't destroyed by lethal damage. |
| 701.19a | Regenerate: "The next time [permanent] would be destroyed this turn, instead remove all damage marked on it and its controller taps it." |
| 702.21a | Ward: counter the spell or ability that targets it unless that player pays the cost. |
| 608.2b | A resolving spell checks whether its targets are still legal. |
| 514.2 | All "until end of turn" and "this turn" effects end in the cleanup step. |
| 117.1a | An instant may be cast any time its controller has priority; a noninstant spell only in a main phase with the stack empty. |
| 702.26b | A phased-out permanent is treated as though it does not exist. |
| 615.1 | Prevention effects act like shields around whatever they affect. |
| 709.4, 709.3a | A split card's characteristics are its halves combined outside the stack; only the chosen half is cast. |

### Built from the shared reads, extended, never cloned

`impact.cast_turns` (new, beside `cast_by`, which is now its sum: the same floats);
`protection_impact.kept_worth` (P2's `_on_cell` and `_goes_on`); `trick_impact.face_types` and
`trick_impact.other_families` (the face's types, a leave or life link on the face);
`boosts.card_boost_links` (the sub-row's `held`, `power`, `toughness`, the modal `key_units`).

### The inputs file

`mtg_utils/data/protection_saves.json`, written by
`~/mtg/tuner-work/cause-graph/impact/protection-p3a/saves_inputs.py` from the run's
`protection_saves.json` (sha256 `7288a00c33246e656d41c5e3fc2f1c3e412ad20d25a351e4272d227b60438e6e`),
its `report.txt` (`7182989a21f2409286acabf26560fdf3346844ad511a25c3d575ad3ca30abc34`) and the
reconciliation (`2b930fa52b986ee5c694e7cd2a00f4a8fdc14491d270cadab323a9e69cc8ed1a`); the file's
sha256 `aab51ab7160008b7773742a4e7e5aaf0e45e59dbfb9113beff659d2a1d3fde15`, pinned by
`test_links_save_impact.py`. Its known answers: every ONE row's own per-seen events from its own
frames (worst 5.6e-17), the plan's three cells, F1 (kept 0.723062, n 37,633).

### The registry and the coverage words

The protection family's units gain `CREATURES_KEPT`, `CREATURES_REMOVED` and `LIFE_POINTS`;
`_protection_read` gains four figures (each `SAVE_INFO`): "yours, kept by a save", "theirs,
killed in the saved combat", "your life kept by a save", "their life lost in the saved combat".
A sized one-shot link's value is its ability's points (the card counts them once). The words
replacing "one shot: unsized until measured (M-P3)" (`save_impact.WORDS`): an activated save on
itself or on another (G249.9: worth by the turns it is available, a design first); a loyalty
save; a triggered save; a sorcery-speed save; a parked clause; a save on a back face or an adventure's spell; a modal
save; a leave link on the face (a sacrifice cost, a removal it grants); a damage-prevention save; phasing out; no save verb; a
conditional save; a group save (thin); not one chosen creature. The link's own word in
`links.protection` is unchanged.

### The census

On main `be3a101fc` against the slice (the played pool): the protection family moves on 44
nonland cards on each board (0 lands), each gaining points and its events; every other played
card holding the one-shot word changes only its word. No other family moves. Coverage on the
Brawl board: 28 nonland cards move to a covered class (27 to covered, Sejiri Shelter // Sejiri
Glacier to covered (the land drop)), 0.250% of nonland play weight; no other card's class
changes.

### The hand examples

`~/mtg/tuner-work/cause-graph/impact/protection-p3a/plan/hand.py` (from the inputs file and the
boards, never the number's code), points per seen copy (limited / Brawl / Commander):

| card | cell | kept (limited) | points |
|---|---|---|---|
| Blossoming Defense | pt/aimed, mana value 1 | 0.048618 | 0.426520 / 0.356862 / 0.405521 |
| Horrid Vigor | kw/destroy, mana value 2 | 0.052486 | 0.454355 / 0.359574 / 0.410436 |
| Snakeskin Veil | ctr/aimed, mana value 1 | 0.043815 | 0.384386 / 0.321609 / 0.365461 |

V-bar on limited 8.772881 (mana value 1) and 8.656760 (2); the board's casts over limited's 0.8305
(Brawl) and 0.9310 (Commander) at mana value 1. Snakeskin Veil keeps its boost number (the
counter, 1.44 points on limited) beside: two families' parts, never summed.

### BEFORE ANYTHING READS THIS NUMBER

1. KNOWN LOW: 47.4% of row ONE's seen copies are cast in frames M-P3 gives no figure (among
   them own-turn casts 24.8%, a removal with an attack 6.0%, the rest of the removal frames
   about 10%); they read 0 (M-P3b and M-P3c in the backlog); by cell, 21.6% (kw/aimed) to 70.2%
   (pt/destroy) of seen copies read 0.
2. The kept creature is SELECTED (the one worth saving); V-bar prices the average creature: it
   reads it low.
3. One opponent's removal: on Commander more opponents aim more answers, so the carried figure
   is a lower end (decision 73), marked `ONE_OPPONENT`.
4. Per seen copy is STATED: the figure per single cast is carried to multi-cast and busy turns.
5. AS PLAYED, less matched quiet turns: the user chose the moment (G215).
6. Brawl and Commander are CARRIED: the per-cast events and the frame mix are limited's; only the
   casts and the cast turns are the board's; the mix and the stocks are limited's.
7. Negative and pooled figures are read as the run reads them (G249.10; G218.4): a ctr cell's
   no-attack kept is -0.026 a cast.
8. A split card's cast timing reads its combined mana value (CR 709.4, the shared
   `printed_value`): Destined // Lead's V-bar at 6, not 2 (backlog).
9. The redirect is netted inside kept (the run's change 14): this departs from the letter of
   decision 38 (the redirected removal its own part, never netted): the measurement compares
   against a control and cannot split the removal the opponent aimed elsewhere instead.
10. Tamiyo's Safekeeping (any permanent) and Loran's Escape (an artifact or a creature) keep
    their figure: both are among the run's own cards; a save of a noncreature is not counted:
    they read low (G259).
11. Eldritch Immunity's overload mode (a group save) is an open unit of its own; its base
    mode, one target, is what is sized (G259).

### Odd offers, as the coordinator decided them (G249, each (a))

(1) An instant // land card reads its cell as is (a copy played as a land reads never cast).
(2) Adventure faces: the run's face rule, which left them out ("parked or back face", the run's
report: Bofur, Reliable Guardian // Concerted Care): a back face reads 0 with its word. (3)
"Removal ability" = every ability id. (4) Royal Treatment ctr, Water Wings kw. (5) A pump with a
protective keyword is wholly this family's (the trick keeps 0 with "a protective rider"; a
keyword-only save keeps "a one-turn keyword with no P/T"). (6) ctr reads kept only, from the
no-attack frames. (7) A kicked or X one-shot is read by the row's facts, marked `KICKED_OR_X`.
(8) Life kept is INFO on a card whose face holds a life link, marked `LIFE_INFO`. (9) Kills are a
part beside, never added. (10) Negative and pooled figures as the run reads them. (11) The
truer words land here.

### Left out

The group, activated, modal, triggered, loyalty, sorcery-speed, fog, phasing and back-face saves
(unsized with their words); the answers a save stopped as a count of its own (the run gives
none); the own-turn and attack frames (M-P3b, M-P3c).

## Merged (2026-12-19)

- The merge gate on `6517d5099` (on main `f49e93e5a`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 0; none; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1007; protection 1007 cards, 1287 cells (changed word 1007, gained a figure 95); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (07ed89ca6d68)
- CI's checks (run the way CI sees the machine): 9 suites done, 22117 tests passed (18639, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 43.9% (4,894), the land drop 0.3% (30), partly 47.2% (5,256), unread 8.6% (962), other 0.0% (0)
  - nonland, play-weighted: covered 49.9%, the land drop 1.7%, partly 40.2%, unread 8.2%, other 0.0%
  - lands, cards (726): covered 1.2% (9), the land drop 65.3% (474), partly 29.8% (216), unread 3.7% (27), other 0.0% (0)
  - lands, play-weighted: covered 0.9%, the land drop 83.0%, partly 13.9%, unread 2.1%, other 0.0%
  - nonland: 30 cards changed class (0.25% of play weight); covered +28 (0.25%), -0 (0.00%)
  - lands: 0 cards changed class (0.00% of play weight); covered +0 (0.00%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- One-shot protection instants on one chosen creature get a number (M-P3, decision 73: carried to Brawl and Commander, stated); every other one-shot kind keeps a truer word.
