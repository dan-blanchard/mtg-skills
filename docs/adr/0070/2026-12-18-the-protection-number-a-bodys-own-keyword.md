## Amendment, 2026-12-18: the protection number: a body's own keyword

Slice P1 sizes a lasting protective keyword on a creature card's own body (printed or an
unconditional static: hexproof, shroud, untargetable, indestructible): 42 played cards, 0.43%
of nonland play weight. `links/protection_impact.protected(card, board)`. Read by nothing the
tuner uses (`test_nothing_reads_the_number`); not scored.

### The owner's decisions it builds on

37 (unsized until M-P1: now landed), 38 (the redirected removal its own part), 39 (carried on
Brawl and Commander with the body's presence, limited's cause shares), 40 (points with answers
stopped beside); 13 (a borrowed figure is unsized: ward, qualities, noncreatures), 14 and 18;
G209 (a conditional self-grant is a link, unsized by its condition); and section 8's six odd
offers, all decided as RECOMMENDED (G213): 1a the token row left out of each cell; 2a `yours`
on the attributed shares with the split's addition a stated part apart; 3a the redirected
answer built now by turn on the board's own spread; 4a your own sweeps and untargeted
one-creature answers stopped (CR 702.12b); 5a shroud sized as hexproof with `SHROUD_COST`
marked; 6a combat deaths stopped by indestructible, marked `COMBAT_READ`.

### The unit

Points of win chance per seen copy. The gain is a change of the stay inside this number only:
no other family's stay moves (design section 5 item 5).

### The formula

A copy cast on own turn `a`, `k` own turns later; `S_a(k)` its share still out among the games
still going (`Board.stay_by_copy`); `w_a(t) = arr_a * reach(t) * S_a(t - a)` (`impact.
arrival_profiles`); `j = k` the step (departures between own turns `a+j-1` and `a+j`; 7 and
later pooled); `kind` the body's kind (`body_presence.kind_of`).

    phi(j)    = sum over causes c stopped by the card's sized links of pi_c(kind, j)
    S'_a(0)   = S_a(0)                                   (the cast turn: never protected)
    S'_a(k)   = S'_a(k-1) * [ r_k + phi(k) * max(0, 1 - r_k) ],   r_k = S_a(k) / S_a(k-1)
    yours     = presence(card, weights S') - presence(card, weights S)
    stops     = sum_a sum_k arr_a * reach(a+k) * S'_a(k-1) * max(0, 1 - r_k) * phi(k)
    split     = yours on split_pi - yours on pi
    redirected= - presence(card, weights p(t) * [w'_aimed(t) - w(t)]),
                p(t) = Board.untapped_others(1, t) = at_least(yours, 2, t) / at_least(yours, 1, t)

The stopped share of step `k`'s departures stays and from then on leaves at the copy's own
later rates; the body earns its per-turn rents (kind and keyword columns) on those turns.
GAME END is not a cause: `S` is conditional on the game going on, so M-P1's `e` and `d` are
not read. A step where the table RISES (`r_k > 1`) has no departure and stops nothing; the kept stay rises with it by the same ratio (the
design's product with h = 0 would hold it flat: 0.0005 on Toski).

| input | what | read by | file / key | status (limited / Brawl, Commander) |
|---|---|---|---|---|
| `pi_c(kind, j)` | share of your `kind` creatures' departures in step `j` that are cause `c` | `protection_impact.shares` | `data/protection_inputs.json` `shares[kind][j]["attributed"]` | measured / carried |
| split | the busy turns' departures split among their candidates | `shares(..., "split")` | `...["split"]` | stated |
| the kinds a cause can be | `protection.STOPS`' vocabulary per cause | `stopped` | `causes[c]["kinds"]`, `aimed`, `opponents` | the rules' table |
| `S_a(k)`, `arr_a`, `reach` | the copy's stay and arrival | `arrival_profiles`, `Board.reaches` | `stay.json`, `arrival.json` | measured / carried |
| rents | the body's kind rent and keyword rents per turn | `body_presence.presence(..., turns_out=)` | `body_presence.json` | measured / carried |
| `p(t)` | another creature of yours beside it | `Board.untapped_others(1, t)` | `spreads.py` | measured / stated |

Which causes each keyword stops (a cause is stopped only when EVERY kind it can be is stopped
by one of the card's links, a link stopping by aim only where its `aimed_by` reaches the
cause's side; all M-P1 aimed causes are the opponents'):

- hexproof (CR 702.11b), shroud (702.18a), untargetable (101.2): `aimed_destroy`,
  `aimed_damage` (with `.fight`, `.under_toughness`), `aimed_exile`, `aimed_bounce`,
  `aimed_shrink`, `aimed_mixed`.
- indestructible (702.12b; not 701.21a's sacrifice, not 704.5f's toughness 0): `aimed_destroy`,
  `aimed_damage` (+ subs), `sweep_destroy`, `sweep_damage`, `own_sweep_destroy`,
  `own_sweep_damage`, `unaimed_one.destroy`, `unaimed_one.damage`, `combat`. Not `aimed_mixed`,
  exile, bounce, -X/-X, edicts, sweeps' other.
- two keywords: the union, once (design 2.1). Never stopped: `other_died`, `left_not_dying`,
  `transformed`, `unattr_unknown`, `unattr_all_aimed`, `unattr_mixed`.

### The rules

(`rules-lookup` output, `plan/rules.txt`)

- 702.11b. “Hexproof” on a permanent means “This permanent can’t be the target of spells or abilities your opponents control.”
- 702.18a. Shroud is a static ability. “Shroud” means “This permanent or player can’t be the target of spells or abilities.”
- 702.12b. A permanent with indestructible can’t be destroyed. Such permanents aren’t destroyed by lethal damage, and they ignore the state-based action that checks for lethal damage (see rule 704.5g).
- 701.21a. To sacrifice a permanent, its controller moves it from the battlefield directly to its owner’s graveyard. A player can’t sacrifice something that isn’t a permanent, or something that’s a permanent they don’t control. Sacrificing a permanent doesn’t destroy it, so regeneration or other effects that replace destruction can’t affect this action.
- 704.5f. If a creature has toughness 0 or less, it’s put into its owner’s graveyard. Regeneration can’t replace this event.
- 704.5g. If a creature has toughness greater than 0, it has damage marked on it, and the total damage marked on it is greater than or equal to its toughness, that creature has been dealt lethal damage and is destroyed. Regeneration can replace this event.
- 101.2. When a rule or effect allows or directs something to happen, and another effect states that it can’t happen, the “can’t” effect takes precedence.
- 702.21a. Ward is a triggered ability. Ward [cost] means “Whenever this permanent becomes the target of a spell or ability an opponent controls, counter that spell or ability unless that player pays [cost].”
- 702.16b. A permanent or player with protection can’t be targeted by spells with the stated quality and can’t be targeted by abilities from a source with the stated quality.
- 115.1. Some spells and abilities require their controller to choose one or more targets for them. The targets are object(s) and/or player(s) the spell or ability will affect. These targets are declared as part of the process of putting the spell or ability on the stack. The targets can’t be changed except by another spell or ability that explicitly says it can do so.

### The measurement and its input file

M-P1 (`impact/stay-ends`, re-derived 2026-12-17; F1 at_risk 35,949,443.1, dep 8,951,523.5,
aimed 0.356 reproduced by the writer). `data/protection_inputs.json` is written by the saved
script `impact/protection-number-p1/protection_inputs.py` (sha256 `37d8750f...`; sources
`stay_ends.json`, `report.txt`, the script); never hand-edited. The token row (`n0_token`) is
out of each cell and the rest divided by one less its share. Game end is not a cause. **The
ward row is NOT copied: PROVISIONAL and grain-sensitive (0.075 to 0.173); ward's own slice
re-reads it before anything builds on it; no stated stand-in.**

### Built from the shared reads, extended, never cloned

`body_presence.presence`'s `turns_out` parameter (the weights in place of `weights(card, on)`;
no haste attack when given); `impact.arrival_profiles`; `Board.untapped_others`;
`protection.STOPS` / `aimed_by` / `link_word`.

### The registry and the coverage words

The protection family's row gains a value, status, why, note and read: figures `yours`,
`split`, `redirected` (points) and `answers stopped`. A link's value is `yours` for THAT LINK
ALONE; the card's figures are the union. Unsized words (links / cards / nonland play weight,
`scope.txt`): ward or a becomes-target counter 124 / 123 / 1.066%; a noncreature's protected
stay 19 / 19 / 0.969%; protection or hexproof from a quality 55 / 43 / 0.349%; an unread body
31 / 31 / 0.223%; a conditional self-grant 31 / 29 / 0.207%; a face other than the front
9 / 9 / 0.116%; a self save with no stop share (`NOT_READ`) 0 played. P0's words kept: one
shot 325 / 263 / 2.583%; a grant ("the grants' slice (P2)") 166 / 149 / 1.777%; can't be
countered 69 / 64 / 1.293%; you 59 / 54 / 0.809%; parked clause 8 / 8 / 0.026%.

### The census

Sized: 42 played cards (23 printed indestructible, 18 printed hexproof, 1 shroud), 0.432% of
nonland play weight. Heaviest `yours`: Ulamog, the Ceaseless Hunger 2.63; Toski 2.31; Avacyn
3.28; Galactus 3.27; Sylvan Caryatid 1.01; Carnage Tyrant 1.85; Zetalpa 4.27; The Sentry 6.00.
The design's "about 2.6%" counted ward, qualities, conditional grants and noncreatures, all
unsized here.

### The hand examples

Hand values from `plan/hand.py` (shares from `stay_ends.json`, rents from `body_presence.json`);
range 1% either side; turn-5 term = rent x (kept - built weight).

| test | card (board) | yours / split / redirected / stops | turn 5 (L) |
|---|---|---|---|
| keeps its destroyed and combat departures | Toski (L / B / C) | 2.3107 / 0.1179 / -0.5032 (B -0.3911, C -0.4697) / 0.3561 | 2.9584 x (0.3323 - 0.2848) = 0.1407 |
| keeps its aimed departures | Carnage Tyrant (L / C) | 1.8504 / 0.1763 / -1.7306 (C -1.6393) / 0.1188 | 7.6076 x (0.0825 - 0.0772) = 0.0403 |
| keyword rents ride on the stay | Avacyn (L); Sylvan Caryatid (L) | 3.2822 / 0.2592 / -1.6060 / 0.1636; Caryatid 1.0052, -0.9067 | 9.0059 x (0.0781 - 0.0740) = 0.0371 |
| shroud as hexproof, cost marked | Wall of Denial (L) | 5.8178 / 0.6007 / -5.3797 | 7.7502 x (0.3902 - 0.3235) = 0.5172 |

Excluded neighbours: token row kept (Toski 1.8339, Carnage 1.8250); combat not stopped (Toski
0.6435); split as the part (2.4286); pooled redirect (Toski -0.4109).

### BEFORE ANYTHING READS THIS NUMBER

1. Combat deaths stopped by indestructible are a STATED step: M-P1's combat share is
   measured on creatures WITHOUT the keyword; that the indestructible creature would have been
   in those same combats and lived is stated. It is most of the number: Toski 2.31 with it,
   0.64 without (72%); a large flier about 44%.
2. M-P1's attribution: single-cast turns; a death in combat with no removal cast is combat
   (read as lethal damage: a -X/-X trick there is counted stopped by indestructible, 704.5f
   says otherwise); busy turns split by a stated rule.
3. Your side is seen WORSE (M-P1's report): an opponent's flash creature killing yours reads
   "no candidate"; aimed shares lean LOW, the hexproof number under-reads.
4. The shares are by kind and step, not mana value; the token row is left out of a kind cell,
   but tokens' attributed departures stay in it (offer 1).
5. The body worth is GROSS: a printed-indestructible creature's kind rent holds its kind's
   average protection (design 5.1): a partial double count, printed, never removed.
6. The cast turn is never protected (no stint enters and leaves in one turn).
7. Behaviour is held: a protected creature attacks and blocks as an unprotected one did.
8. The redirected part's "same worth" is stated; its chance is your board's spread by turn
   (Commander's rough); it reads the split's aimed causes: the gain of the aimed causes
   stopped ON THE SPLIT READING (so it stands against yours + split). It states "same worth"
   for the answer that lands elsewhere: the pessimistic end (Carnage Tyrant +1.85 beside
   -1.73), never netted.
9. Brawl and Commander carry limited's gain and shares (decision 39): three opponents are not
   three times the removal aimed at you.
10. Unsized, 0 with a word: ward (provisional row), protection / hexproof from a quality,
   conditional self-grants, back faces (a face other than the front, a modal double-faced
   card's too), noncreatures, unread bodies, every grant, one-shot,
   can't be countered and you.

### Odd offers, as the coordinator decided them (G213)

1. Token row: (a) left out of each cell, the rest divided by one less its share (`TOKEN_OUT`).
2. Busy turns: (a) `yours` on the attributed shares (measured), the split's addition its own
   stated part apart.
3. Redirected answer: (a) built now, by turn on the board's own spread, the aimed causes' kept
   worth, stated, apart.
4. Own sweeps and untargeted one-creature answers: (a) stopped (CR 702.12b).
5. Shroud: (a) sized as hexproof, `SHROUD_COST` marked.
6. Combat and indestructible: (a) stopped, marked `COMBAT_READ`.

### Left out

Ward (its own slice), qualities (needs the cause colours by cell), noncreature stays (design
2.7), grants (P2), one-shots (P3), can't be countered (P4), you.

## Merged (2026-12-18)

- Built from a work order (`drafts/work-order-protection-p1.md`), reviewed independently
  (one wrong card reading: a hexproof printed only on a back face was sized on the front;
  one test gap; three of text), a fix round by a third agent (the link's own fact: a link
  on any face but the front is a back-face link, whatever the layout), verified by the
  reviewer. The merge gate on `c3a08d8c3` (`proof-kit gate`;
  `impact/protection-number-p1/gate-c3a08d8c3.json`): against main `14b9e6f23`'s baseline
  NUMBERS none, lanes 0, need pages 0: nothing the tuner reads moved, so no scoring run;
  LINK FACTS differ on 13 cards (the back-face fact); FAMILY VALUES: protection alone, 139
  cards of the whole pool gain a figure; CI's checks passed (17,851 and 3,023 tests).
- COVERAGE: 17 played nonland cards change class, all to covered (+0.15% of play weight),
  none from it; played nonland cards covered by a number 45.1% of play weight (45.0%
  before), partly 42.6%, unread 10.6%. The other 25 sized cards each hold another unread
  ability.
