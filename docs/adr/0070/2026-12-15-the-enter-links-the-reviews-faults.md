## Amendment, 2026-12-15: the enter links: the review's faults fixed at their cause

The independent review of the enters family's links (the amendment "the enters family's
links"; `~/mtg/tuner-work/cause-graph/drafts/review-enter-links.md`) read 38 cards in
full. It found 11 wrong facts on 10 cards, ten more parse gaps and two test gaps. The
coordinator's G179 read the five odd offers. This slice fixes the faults before the
arrivals number reads `lasts`, `count`, `zone_whose` or `under`. **Nothing reads the
links**: no number, lane, row, need page or swap moves, and the leave, death, mana and
token links are untouched (the quick comparison, below).

**The rules**, looked up with `rules-lookup` (the 2026-06-19 Comprehensive Rules), beside
the first amendment's:

- CR 702.84a: "Unearth [cost]" means "[Cost]: Return this card from your graveyard to the
  battlefield. It gains haste. Exile it at the beginning of the next end step. If it would
  leave the battlefield, exile it instead of putting it anywhere else."
- CR 607.2b: "If an object has an ability printed on it that generates a replacement
  effect which causes one or more cards to be exiled and an ability printed on it that
  refers either to 'the exiled cards' or to cards 'exiled with [this object],' these
  abilities are linked." 614.14 says the same from the replacement's side. Gisa's and The
  Darkness Crystal's exiles are replacements: 607.2b and 614.14 beside 607.2a.
- CR 400.7: a card put into a graveyard from a library is a new object, so "When this card
  is put into your graveyard from your library" happens once a copy.
- CR 110.2a for "that player … put it onto the battlefield".

**The faults, each fixed at its cause** (`links/enters.py` unless named):

1. *Unearth.* phase types unearth as an activated ability: the return, a `GenericEffect`
   giving haste to the card itself, a delayed exile at the next end step, an
   `AddTargetReplacement` exiling it if it would leave. The link now reads the card's own
   "it" (`SelfRef` where the put is the card itself) as it read a returned card's.
   - `grants` Haste, `lasts` `ChangeZone`, and a new fact `exiled_if_it_leaves`.
   - 57 of the 58 unearth cards carry all three. Salvation Colossus's unearth, paid in
     energy, phase leaves untyped: no link.
2. *`lasts` is the turn only.* It reads a delayed sacrifice or exile whose condition is a
   next step (`AtNextPhase`). Animate Dead's "When this Aura leaves the battlefield, that
   creature's controller sacrifices it" is a new fact of its own, `leaves_with_it`
   (`Sacrifice`; with Dance of the Dead).
3. *Once-an-object own moves.* The shared `reads.triggers_once_an_object` gains
   `own_moves` (default `False`: its other callers read it as before). With it, the read
   takes a trigger on the card's own move between two zones off the battlefield. Narcomoeba
   is no longer `repeatable`.
4. *The one-card facts:*
   - `count` `up_to` with a new fact `amount` (the most): from the put's own or the
     finding target choice's `multi_target` (Tooth and Nail, Brought Back; 67 links);
   - `zone_whose`:
     - through `ChooseFromZone`'s `zone_owner` (Cauldron's Gift);
     - an opponent scope's own graveyard (Tempt with Immortality's second put: theirs);
     - 13 links in all;
   - `under` `other` for a search by another player (Arcum Dagsson; CR 110.2a);
   - a granted dies-return's holder typed by the granting static, or by the target of the
     `GenericEffect` it sits in (Fake Your Own Death and 17 more: `creature`, `types`
     Creature);
   - one put typed twice is one link. Genesis Wave's and Saheeli's Directive's dig is
     followed by a move of its own tracked set to the battlefield: declined as `again`.
     Writing the second move right in the tree (a `misparsed_shapes` row) would make it
     a move to the graveyard, which the graveyard-fill need reads: another family. So the
     link reads it once instead.
   - STOPPED: the untyped "under its owner's control" (Open the Vaults, Abduction, Gift of
     Immortality). phase has a form: `enters_under` `ParentTargetOwner` on 2 cards of its
     data, beside `You` 344, `Opponent` 4, `ScopedPlayer` 2. A `misparsed_shapes` row
     would write it, with a grammar reader for the clause and its canary. But every reader
     of `enters_under` would see it, and the recursion lanes would move: the default
     `reads.graveyard_recursion` drops a put not under your control
     (`puts_under_your_control`), so `creature_recursion` and `permanent_recast` would
     lose these cards. That is another family's read, so it is stopped on, for a scored
     slice of its own.
5. *The wrongly declined.*
   - The until-leaves boundary is now exact: a put of a card's linked exile, on a trigger
     of the card's own leaving, is the leave family's only where the card exiles a
     permanent from the battlefield (an exile with no other zone named, or a
     replacement's).
     - Underworld Sentinel and Trove Warden (cards exiled from a graveyard) are now links.
     - So is Caldera Breaker. Its cards are lands, whose type sits on the exile and is
       unread: known wrong.
     - Oblivion Ring, Fiend Hunter and Journey to Nowhere stay declined.
     - The leave links do not change: the quick comparison's link facts.
   - A land-only put is judged on the raw core types where the filter names any. Kamahl's
     Druidic Vow's "land and/or legendary permanent cards" holds a `Permanent` arm, so it
     is a link.
6. *The ten parse gaps*, each STOPPED, each a clause phase leaves `Unimplemented`:
   - Necromancy (the Aura's becoming-an-Aura grant parks the whole ability). Animate
     Dead's typed form exists, but a `misparsed_shapes` row would add the delayed
     sacrifice the leave family reads.
   - Can't Stay Away (its quoted grant parked).
   - Custodi Soulcaller (an X binding no reader writes).
   - Legion's Chant (a total-mana-value cap).
   - Perennial Gravewarden, Nether Shadow and Krovikan Vampire (a condition phase types in
     no form).
   - Patriarch's Bidding and Necromantic Selection (unparsed verb arguments).
   - Revival Experiment (a quantity "for each permanent type").
   - None has a typed form to write without a grammar reader of its own, and the two with
     a form would change the leave family's tree.
7. *The views by G179* (`links/labels.py`):
   - `cheats_in` is now the hand only.
   - `puts_from_library` is a view of its own. It takes any put from your library: a
     search, a dig, a reveal. A dig or a reveal needs no card in hand either, the review's
     reason for the split.
   - `each_player_puts`: `under` `each`, named for what it says, since Show and Tell is no
     return. Living Death and Exhume are in it and not in `reanimates`.
   - `returns_its_exile`: `named_by` `linked`, under you. Gisa's and The Darkness
     Crystal's cards never reach a graveyard (the replacement exiles them instead, 614.1a),
     so they are no reanimation by `reanimates`' zone.
   - Gemstone Caverns stays out of `begins_in_play`: its put is land-only, the mana
     family's, so it has no enter link.
8. *The two test gaps:* Living Death and Exhume are pinned out of `reanimates`; the shared
   read's default refusal of an opponent's graveyard is pinned by Misinformation (by the
   owners) and by Reanimate's move with its filter's controller set to an opponent (a
   machinery case: no card of the bulk types an opponent-controlled graveyard filter). The
   review's M2 and M3 now fail.

**The census, before and after** (the whole bulk; `enter-link-fixes/facts.py` on main
ffaf1a8b and on this branch, `diff.py`, output `before-after.txt`):

- Cards with links: 1,601 before, 1,605 after.
- Links added: Underworld Sentinel, Trove Warden, Caldera Breaker, Kamahl's Druidic Vow.
- Links removed: the second puts of Genesis Wave and Saheeli's Directive.
- Facts changed:

  | fact | links | note |
  |---|---|---|
  | `count` | 67 | |
  | `grants` | 59 | unearth |
  | `lasts` | 59 | unearth in; Animate Dead and Dance of the Dead out |
  | `creature` and `types` | 18 | holders |
  | `zone_whose` | 13 | |
  | `repeatable` | 1 | Narcomoeba |
  | `under` | 1 | Arcum Dagsson |

- New facts set: `amount` 64, `exiled_if_it_leaves` 58, `leaves_with_it` 2.

The views:

| view | before | after |
|---|---|---|
| `reanimates` | 645 | 645 (unchanged) |
| `returns_itself` | 279 | 279 (unchanged) |
| `begins_in_play` | 19 | 19 (unchanged) |
| `cheats_in` | 456 | 151 (305 library puts left) |
| `puts_from_library` (new) | — | 319 |
| `each_player_puts` (new) | — | 28 |
| `returns_its_exile` (new) | — | 31 |

Twenty were read from text (`view-sample-texts.txt`):
- each-player: Living Death, Exhume, Bringer of the Last Gift, Orzhova, Over the Top;
- linked returns: Promise of Tomorrow, Shelob, Dread Weaver, Purgatory, Death in Heaven,
  Mechtitan Core, Vault 13: Dweller's Journey;
- library: Guidelight Pathmaker, Bitterheart Witch, Tom Bombadil, Captain Jean-Luc Picard,
  Jace, Multiverse Architect;
- out of `cheats_in`: Urborg Panther, Light-Paws, Emperor's Voice, Bag of Tricks.

Two of the linked returns are permanents exiled from the battlefield by a cost (Mechtitan
Core) or by a chapter, not the card's own leaving (Vault 13). The boundary reads only the
card's own leave trigger: known wrong. The design's units are all still linked
(`census/units.txt`: every core unit of R1 to R3 and C1 to C4; C3's kin 76 of 95 with
Caldera Breaker).

**The proof.**

- Tests (`test_links_enters.py`, 16 new, 35 in all): each fault above on its card, and the
  two test gaps.
- Twenty-one scripted mutations, one fact each, among them the review's M2 and M3
  (`enter-link-fixes/mutate.py`, `mutations.txt`): every one fails its test.
- The quick comparison against main's baseline `0daf8946…`: nothing the tuner reads moved
  (`quick-verdict.txt`).

**What stays known wrong** (the backlog):

- The stopped cards (items 4 and 6).
- Mechtitan Core and Vault 13: Dweller's Journey (above).
- Caldera Breaker's lands.
- Salvation Colossus's unearth.
- The first amendment's list, less what this slice closed.

**What the number will need**, the review's five inputs added:
- the opponents' graveyards for R2, per turn, and which creatures they hold;
- an unearth or "until end of turn" stay as one turn's body (`lasts`,
  `exiled_if_it_leaves`; `leaves_with_it` as the putting card's own stay);
- the hit rate of a dig (Collected Company, Genesis Wave);
- the X of a counted narrowing (Birthing Pod);
- a linked exile's own supply count (Gisa, The Darkness Crystal, Underworld Sentinel).

**No new odd offer was decided.** Two readings are the builder's, listed for the
coordinator:
1. `puts_from_library` takes a dig and a reveal, not only a search. The other reading is
   searches alone.
2. The each-player view is named `each_player_puts`, not "returns", since Show and Tell is
   in it.

## The verification, the merge gate and the merge (the coordinator, 2026-12-15)

The reviewer of the links slice, not the fixer, verified this one
(`~/mtg/tuner-work/cause-graph/drafts/review-enter-links.md`, "Fix slice verification"): MERGE
AFTER TEXT FIXES. Unearth right on five cards (CR 702.84a's quotation matches); `lasts` and
`leaves_with_it` right on Animate Dead, Dance of the Dead, Sneak Attack, Whip of Erebos and
Gruesome Encore; Narcomoeba once, no other card's `repeatable` changed
(`triggers_once_an_object(own_moves=...)` defaults to False); the stops honest: typing "under
its owner's control" into the tree would drop the class from the recursion lanes (about 45
cards, about 14 of them in `reanimates`: a scored slice); the boundary with the leave and mana
families right; the views right (Living Death and Exhume were never in `reanimates`); the
review's M2 and M3 now fail named tests, and a new mutation fails
`test_each_player_puts_are_no_reanimation[Living Death]`.

Added to what stays known wrong (and to the backlog):
- Back for Seconds got WORSE in this slice: it reads "from hand, up to two" and sits in
  `cheats_in`; its text puts one card from your graveyard (its bargained mode two).
- Kamahl's Druidic Vow has its link, but `types` reads Land alone.
- `exiled_if_it_leaves` is read only for unearth; Whip of Erebos and Gruesome Encore say the
  same thing and do not carry it.
- Five more battlefield exiles sit in `returns_its_exile` than this amendment names: Cold
  Storage, Endless Sands, Northampton Farm, Mysterious Limousine, Mirror of Life Trapping.
- A test gap: nothing pins a dig (Collected Company) into `puts_from_library` (the reviewer's
  mutation M5 survived). The coordinator's reading (G180, the reviewer's recommendation): digs
  stay in that view beside searches (neither needs a card in hand; the hit rate is the
  number's), and the each-player view keeps the name `each_player_puts`.

The merge gate on `00312341`: the whole pool compared with main's baseline: no number, link
fact, link value, lane or need page moved on any of 35,447 cards (so no leave, death, mana or
token link changed; no scoring run); the source stamp equal; CI's checks passed (16,695 tests
in the main suite).
