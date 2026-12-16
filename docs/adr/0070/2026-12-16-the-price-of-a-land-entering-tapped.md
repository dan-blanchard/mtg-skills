## Amendment, 2026-12-16: the price of a land entering tapped

A land that enters tapped gives one mana less than its land drop on the turn it is played,
and that mana is lost only where it had a use. This slice reads that as a NEGATIVE mana link
of the land, priced by a measured share, and read by the mana number (`mana_made`). Nothing
outside `_analysis/links/` reads `mana_made`, so no lane, need page, row or swap moves; the
tuner's land passes read `card_classify.enters_untapped` and
`enters_tapped_unconditionally`, whose answers are unchanged on every card of the bulk
(below). The design that binds it: `~/mtg/tuner-work/cause-graph/drafts/
design-removal-leftovers-and-tapped-lands.md`, PART B.

**The rules** (`rules-lookup`):
- CR 614.1d: "Continuous effects that read '[This permanent] enters . . .' or '[Objects]
  enter [the battlefield] . . .' are replacement effects."
- CR 603.6d: "[This permanent] enters tapped" is "a static ability—not a triggered
  ability—whose effect occurs as part of the event that puts the permanent onto the
  battlefield."
- CR 502.3: the active player untaps their permanents in their untap step; so a land played
  tapped stays tapped through the opponent's turn after it as well.
- CR 107.5: "A permanent that's already tapped can't be tapped again to pay the cost."
- CR 305.2: "A player can normally play one land during their turn".
- CR 119.4: a player may pay life "only if their life total is greater than or equal to the
  amount of the payment" (the shock land's choice).
- CR 102.2 (a bond land's "two or more opponents": in a two-player game a player's opponent
  is the other player); CR 103.1 (the starting player is chosen); CR 712.12 (a modal
  double-faced card played as a land enters with its land face up).

**The unit.** Mana per land drop, BELOW the land drops: the mana number's own scale (mana
beyond the land drops), so the link is negative and is added to the land's other mana keys.

**The file** `data/tapped_land_price.json` (sha256 `cb51ee62…86d5`, pinned by
`test_links_tapped_entry.py`), written byte for byte by
`~/mtg/tuner-work/cause-graph/impact/tapped-land-price/tapped_land_inputs.py` from that
run's `price.csv` and `conditional.csv` (each named with its sha256 in `provenance`, with
`report.txt` and the re-derivation's `answer.txt`). It holds `use(t)`, the FORCED price, on
the held-out cut (no nonland mana source of the user's in play: the check's author's
ruling) and on all turns beside it, `as_played(t)`, play and draw apart, by own turn 1..10
(the plan's turns) and 11..20 (the run's INFO rows, carried beside); each conditional
kind's measured share of drops that entered untapped, by own turn; the boards' flags
(`measured` on limited, `carried` to Brawl and Commander, direction not known); and the
known answers: `use(4)` 0.612784 = 7,427,724 of 12,121,275, re-derived equal by a second
agent (and 0.628010 on all turns); the run's own known answers all pass as ruled. The
script asserts both before it writes.

| own turn | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| use(t), forced | 0.2416 | 0.7404 | 0.6991 | 0.6128 | 0.5459 | 0.4683 | 0.4083 | 0.3638 | 0.3238 | 0.2856 |
| as_played(t) | (1, read as use(1)) | 0.1795 | 0.5797 | 0.5494 | 0.4827 | 0.4414 | 0.3795 | 0.3307 | 0.2895 | 0.2499 |

**The read** (the design's B.2, extended, not cloned). `card_classify.tapped_entries(tree)`
is the ONE walk of a card's own replacements that bear on its tapped entry (a `MayCost`
choice, a `RevealFromHand`, a tap of the card itself with its condition:
`reads.taps_itself_entering`, `reads.entry_condition`), and `enters_untapped` now reads it.
`untapped_key(entry)` names how its chance is read, `untapped_on(key, turn, opponents=)`
gives the chance the land enters untapped as the land drop of own turn `t`, and
`untapped_chance(record, turn, opponents=)` multiplies a card's entries (two read as
independent, stated). By kind (the design's B.1):

| kind | key | the chance | status |
|---|---|---|---|
| K1 enters tapped | `SetTapState` | 0 | rule |
| K2 pay 2 life or tapped (a shock) | `MayCost` | 1: the player pays when the mana has a use | rule; the owner's question 4 |
| K3a check land | `sub_any` | the file, by own turn | measured / carried |
| K3b basic land; legendary creature; Equipment; Mount or Vehicle | `basic_any`, `leg_cre`, `equip`, `mount_vehicle` | the file | measured / carried |
| K3c fast land | `other_le` | the file | measured / carried |
| K3d slow land | `other_ge` | the file | measured / carried |
| K3d battle land | `basic_ge` | the slow land's share | stated |
| K3z "If you control two or more other lands" (Den of the Bugbear) | `if_other_ge` | the file | measured / carried |
| K3z a player at 13 or less life | `life_le` | the file | measured / carried |
| K4 reveal | `reveal` | the file | measured / carried |
| K3e bond land | `opponents` | 1 with two or more opponents, else 0 | rule |
| K3f Starting Town | `early:3` | 1 on own turns 1..3, else 0 | rule |
| K3f the starting player | `starting` | `1 - 1/(opponents + 1)`: one seat of the game's | stated |
| anything else (a planeswalker, a coloured permanent, Mystic Sanctuary's three Islands, an opponent's eight lands) | `never` | 0, as `enters_untapped` reads it | stated |

`reads.taps_itself_entering` gains `declinable=` (a shock land's tap is its `MayCost`
mode's `decline` effect); `_count_condition_met` reads `_count_kind`.

**The read's proof.** `enters_untapped` in four decks (none; basics; typed duals, Urborg
and tribal cards; Forests, shock lands and a creature land) and two player counts, and
`enters_tapped_unconditionally` in two, on all 35,447 cards of the bulk's `by_name`, main's
copy against the branch's: 0 differences in 354,470 answers, both outputs byte for byte
equal (`~/mtg/tuner-work/cause-graph/impact/tapped-land-number/read_proof.py`,
`read_proof.txt`; 57 cards' answers differ across the eight contexts, so every branch was
taken). Re-checked by the reviewer on 717 lands with a replacement x five real precon lists
and no deck x two player counts, plus `enters_tapped_unconditionally`: 10,038 answers, 0
differences.

**The link and the formula.** `mana.TAPPED_ENTRY`: one link per tapped entry of a face
played as a land drop (a land face, not one reached by transforming, never a token's tree),
keyed to its replacement unit (`deaths.ability_key`), `amount` and `net` -1, `whose`
yours, `delivery` replacement. It is no member of the mana family's label
(`labels.MANA_KINDS` leaves it out: it makes no mana), so `ramp_links` never sees it.
`mana_impact.counted_links` takes it, and

    price = - sum over own turns t of  P(t) x (1 - u(t)) x use(t)

where `P(t)` is the share of a game's land drops made on own turn `t`:
`Board.land_drop_on(t) x Board.reaches[t]` over their sum (`mana_impact.land_drop_turns`;
the board's measured land-drop rate, limited's on every board; stated: a land is any one
of the game's land drops), `u(t)` the read's chance, multiplied over the card's entries,
and `use(t)` the file's (`mana_impact.tapped_price_on`; past turn 20 its last value). The
price is added PAST the mana number's floor at 0, which still holds every other part
exactly as before: a land's plain mana reads 0 by definition, so a tapped land reads its
price, and a land that makes more than its drop (Castle Garenbrig) reads its plain number
less the price. Two words read 0: a shock land's (`mana.SHOCK_WORD`, the owner's question
4) and a land whose own text takes a land as it enters (`mana.BOUNCE_WORD`: a bounce land,
Arid Archway, Lotus Field; its net with `card_land_costs` is slice A4's).

The owner's two switches: `mana_impact.TAPPED_PRICE_READ` (`use`, the recommended reading
of question 5; `as_played` the other, reading `use(1)` at own turn 1, where the file's
as-played is 1 by construction), and question 4 as the shock link's word (its other
reading, "the cheaper of the two at a stated life-for-mana rate", needs a rate no file
holds; the life number has no link for a shock land's payment and its payment arithmetic
does not take one without a new rule, so the life part is unbuilt).
`TAPPED_PRICE_READ` is read as a default argument at import: it is a source constant, not
a run-time switch.

A nonland that enters tapped (Coldsteel Heart; 129 cards with such a replacement, 43 of
them with a mana number above 0) gets no link: the mana number already holds the card's
own activated mana ability a turn where the card enters tapped (`mana_impact._wait`:
`enters_tapped`), the arrival-turn use the design asked to check.

**The census** (`~/mtg/tuner-work/cause-graph/impact/tapped-land-number/census.txt`, the
scripts beside it; the played pool `coverage/out/pool.csv`): 827 cards with a tapped
entry; 690 lands with a link; 442 of them played (40.82% of land play weight), 402 played
and sized (31.89%). Means by kind, forced on limited / Brawl / Commander:

| kind | bulk | played | land weight | forced | as played |
|---|---|---|---|---|---|
| K1 unconditional | 508 | 293 | 15.23% | -0.491 / -0.485 / -0.470 | -0.367 / -0.362 / -0.355 |
| K2 shock (0, its word) | 27 | 27 | 8.71% | 0 | 0 |
| K3a check land | 25 | 25 | 5.86% | -0.102 / -0.101 / -0.094 | -0.075 / -0.074 / -0.069 |
| K3d slow land | 15 | 15 | 4.67% | -0.150 / -0.149 / -0.136 | -0.065 / -0.064 / -0.059 |
| K3c fast land | 11 | 11 | 1.81% | -0.248 / -0.245 / -0.252 | -0.224 / -0.221 / -0.227 |
| K3b basic / matching | 17 | 11 | 1.32% | -0.275 / -0.272 / -0.259 | -0.199 / -0.196 / -0.189 |
| K3z creature land | 5 | 5 | 1.08% | -0.358 / -0.354 / -0.351 | -0.316 / -0.312 / -0.310 |
| K4 reveal | 21 | 15 | 0.65% | -0.234 / -0.231 / -0.230 | -0.198 / -0.195 / -0.196 |
| read as tapped (`never`) | 26 | 19 | 0.54% | -0.509 / -0.503 / -0.488 | -0.380 / -0.376 / -0.368 |
| K3f Starting Town | 1 | 1 | 0.36% | -0.256 / -0.252 / -0.259 | -0.231 / -0.227 / -0.233 |
| K3f the starting player | 4 | 3 | 0.28% | -0.254 / -0.252 / -0.122 | -0.190 / -0.188 / -0.092 |
| K3d battle land | 10 | 10 | 0.23% | -0.150 / -0.149 / -0.136 | -0.065 / -0.064 / -0.059 |
| K3z life at most | 10 | 4 | 0.08% | -0.413 / -0.408 / -0.380 | -0.294 / -0.290 / -0.272 |
| K3e bond land | 10 | 3 | 0.00% | -0.509 / -0.503 / 0 | -0.380 / -0.376 / 0 |

(K1's mean includes the 18 bounce lands at 0.) `mana_made` moves on 645 cards of the
bulk, every one with a tapped-entry link, none upward; on every other card it is equal,
and the life number on all 1,280 lands of the bulk is equal (`mana_all.py` on main's copy
and the branch's).

**Hand values** (`hand-values.txt`: by hand from the file and the boards' `land_drop`
and `reaches`, not the number's code; the code's `mana_made` equal to six places), forced
and as played, limited / Brawl / Commander:

| land | kind | forced | as played |
|---|---|---|---|
| Azorius Guildgate | K1 plain tapped dual | -0.5086 / -0.5030 / -0.4876 | -0.3804 / -0.3755 / -0.3682 |
| Glacial Fortress | K3a check land | -0.1023 / -0.1012 / -0.0936 | -0.0748 / -0.0740 / -0.0686 |
| Spirebluff Canal | K3c fast land | -0.2483 / -0.2447 / -0.2517 | -0.2243 / -0.2206 / -0.2267 |
| Deserted Beach | K3d slow land | -0.1504 / -0.1491 / -0.1362 | -0.0645 / -0.0640 / -0.0585 |
| Port Town | K4 reveal land | -0.2338 / -0.2306 / -0.2303 | -0.1981 / -0.1951 / -0.1959 |
| Hallowed Fountain | K2 shock land | 0, its word | 0 |
| Raging Ravine | K1 creature land | -0.5086 / -0.5030 / -0.4876 | -0.3804 / -0.3755 / -0.3682 |
| Den of the Bugbear | K3z creature land | -0.3582 / -0.3538 / -0.3513 | -0.3159 / -0.3115 / -0.3098 |

The slow land's as-played price is under half of its forced one (the run's line: at own
turn 2, where slow lands are mostly played tapped, as-played(2) is 0.18 against use(2)
0.74): the owner's question 5.

**The proof.** Lint, format and `uvx ty check src/` clean; the whole mtg-utils suite (17,015
passed, 973 skipped) and the whole deck-forge suite (3,023 passed) under an empty HOME and
cache. Tests: `test_links_tapped_entry.py` (the file's digest and known answer; the read's
answers as before; each kind's key by structure; the rules' chances; the measured chance by
own turn; the link keyed to its unit and outside the label; the hand values inside 0.002 on
the three boards; the as-played switch; the shock's and the bounce land's words; the price
past the floor; the land-drop shares; the status) and two in `test_proof_kit_coverage.py`;
15 mutations, each caught by its named test
(`~/mtg/tuner-work/cause-graph/impact/tapped-land-number/mutations.txt`). Five existing
tests now read a land's plain mana apart from its tapped entry (`accepts=`): the land-drop
and fetch tests of `test_links_mana_impact.py`, Evendo's (G53) and Krosan Verge's hand
values. The quick comparison against the baseline `09dff1b6` (`quick-verdict.txt`):
"NUMBERS: 35447 cards, 850728 cells; cards moved per value: mana 645"; "LINK FACTS: cards
differing 690; mana 690; loose or errored: 0"; "LANES: 35447 cards; changed 0"; both need
boards "pages changed in order 0; per-card values changed 0"; the clean-card samples differ
on 0; "QUICK READING: nothing the tuner reads moved, as far as a quick dump can see". The
mana number of lands is meant to move and only it moved. The standing checks
(`standing-checks-ed290a41.txt`): a/b PASS (40), c PASS, PASS.

**BEFORE ANYTHING READS THIS NUMBER.**
- The owner's questions 4 and 5 are open: the number reads the forced price and a shock
  land loses no mana. A reader states which it reads.
- `use(t)` is limited's, CARRIED to Brawl and Commander, direction not known (higher
  curves push it up, more mana rocks and longer games down). Tempo is outside a mana price
  (a turn the land costs can delay a whole spell).
- `P(t)` is stated (any land drop alike), from limited's land-drop rate on every board.
- The conditional kinds' shares are as played (players choose when to play a check land),
  not forced.
- A bounce land's tapped entry reads 0 until slice A4 nets it with the land it returns.
- The price counts mana that had a use (the measured use(t)); the rest of `mana_made`
  counts mana made, which runs two to three times what players were seen to spend. A
  reader adding a deck's rocks and tapped lands mixes the two units.
- Forced x P(t) (any land drop alike) is the no-choice upper bound; as-played belongs with
  the turns tapped lands were really played on (the file's `tapped_drops`), not with P(t).

**What stays known wrong** (the backlog):
- A modal double-faced card whose land face enters tapped (Bala Ged Recovery // Bala Ged
  Sanctuary, Hagra Mauling // Hagra Broodpit) pays the full price, though it is cast as a
  spell some of the time; the share played as a land is unmeasured.
- Captivating Crossroads's "during your first three turns" is not in the tree: read as the
  starting player on every turn.
- 26 lands read as always tapped (`never`): conditions no measurement covers (the
  planeswalker Commons and Annexes, Taiga Stadium's coloured permanent, Argoth's legendary
  green creature, Mystic Sanctuary and the Cottages' three typed lands, the Turbulent
  lands' opponent's eight lands); `enters_untapped` reads them the same.
- The 26 'never' lands include typed three-land conditions (Mystic Sanctuary, Witch's
  Cottage, Gingerbread Cabin, Idyllic Grange, Dwarven Mine) that are mostly met late in a
  mono-colour deck: their price is an over-read.
- The battle lands read the slow lands' share (basics counted as lands).
- `Board.tapped_land_cost` / `tapped_land_net` (E25 item 11a, the same-deck spending gap,
  which the run's INFO 3e calls demand, not price) stay unread.
- A shock land's 2 life is in no number.

**Coverage.** `proof-kit coverage <a full --noneeds dump of this tree> --pool
coverage/out/pool.csv --against 09dff1b6 --summary`
(`~/mtg/tuner-work/cause-graph/impact/tapped-land-number/coverage-summary.txt`; the two
dumps' rows made by different coverage workers, this slice's being the mana row's input
note and word): lands, 295 cards changed class (26.91% of land play weight), covered +288
(+26.48%), -0: 301 from partly to "covered (the land drop)" (Deserted Beach, Shattered
Sanctum, Meticulous Archive, Undercity Sewers, Bojuka Bog), 7 Gates from unread to partly
(their tapped entry sized, their other text unread), Sunken Citadel from partly to
covered; nonland, 14 cards (0.36%, modal double-faced cards whose land face enters
tapped) covered +14. Lands now: covered 2.2% / the land drop 67.4% / partly 28.9% /
unread 1.5% of cards (1.0% / 76.3% / 20.2% / 2.4% of play weight). The shock lands stay
uncovered with the owner's question 4's word (1.46% of nonland weight on the modal
double-faced shocks; the 27 shock lands' replacements likewise). How the land drop and the
price sit together: the land's {T} ability stays G (its mana is the drop's, 0 by
definition), its replacement is A with a sized negative price (input carried on the Brawl
board), so a tapped dual is "covered (the land drop)", the class the land-drop lands
already held when they had no tapped entry.

**Merged (2026-12-16).**
- The independent review (`drafts/review-tapped-land-number.md`), by a reviewer who did not
  write the slice: MERGE AFTER TEXT FIXES, the wording applied. Seven hand values equal the
  code's (limited forced / as-played / Commander: Guildgate -0.5086 / -0.3804 / -0.4876;
  Glacial Fortress -0.1023 / -0.0748 / -0.0936; Spirebluff Canal -0.2483 / -0.2243 /
  -0.2517; Deserted Beach -0.1504 / -0.0645 / -0.1362; Port Town -0.2338 / -0.1981 /
  -0.2303; Hallowed Fountain 0 with its word; Den of the Bugbear -0.3582 / -0.3159 /
  -0.3513). The read's proof was re-run by the reviewer on real precon lists (10,038
  answers, 0 differences); the rewritten walk keeps the old first-match order. The
  reviewer's judgement, and the owner's rule for skipping one: no scoring run.
- The merge gate on `ec6ce11c` (on main `cfb40dba`): the whole pool compared with main's
  baseline: the mana number moved on 645 cards and the mana link facts on 690, all lands or
  land faces with a tapped entry (meant: `mana_made` is read by nothing); no other number
  (removal, cards, bodies, life), no lane and no need page moved on any of 35,447 cards;
  the source stamp equal; CI's checks passed.
- Coverage (`proof-kit coverage --summary --against` main's baseline, the rows made with
  this slice's own kit): played LANDS covered: "the land drop" class 27.8% to 67.4% of
  lands (202 to 489) and 49.9% to 76.3% of land play weight; 288 lands newly covered
  (26.48% of land weight), none leaving; partly 46.3% to 20.2%; 14 modal double-faced
  spells with a tapped land face newly covered (0.36% of nonland weight: 40.0% covered by
  a number plus 0.4% on the land-drop line).
- The owner's questions 4 (a shock land's 2 life) and 5 (the forced price, as built, or
  the as-played one: the reviewer leans as-played, weighted by the turns tapped lands
  were really played) are open; each is one constant.

