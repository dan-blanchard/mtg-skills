## Amendment, 2026-12-15: an adventure card's colours are its creature half's alone

An `adventure` record (an adventurer card or an omen card: the adapter files both under
that layout) carries both halves' colours combined at its top level, as Scryfall does, and
the shared read `card_colours.card_colours` (the amendment "a double-faced card's colours
are its front face's, in every read") answered that union. By the rules it is the card's
colours in no zone. This amendment makes the shared read answer the normal half's colours
alone (the coordinator's G172). `card_classify.get_colors` (the colours a card can be CAST
as) keeps the union. The adapter and the record shape are unchanged.

**The rules**, each looked up with `rules-lookup` (the 2026-06-19 Comprehensive Rules):

- CR 715.2: "The text that appears in the inset frame on the left defines alternative
  characteristics that the object may have while it's a spell. The card's normal
  characteristics appear as usual, although with a smaller text box on the right." 715.2a:
  an object that "has an Adventure" "has the alternative characteristics of an Adventure
  spell".
- CR 715.3b: "While on the stack as an Adventure, the spell has only its alternative
  characteristics."
- CR 715.4: "In every zone except the stack, and while on the stack not as an Adventure, an
  adventurer card has only its normal characteristics."
- CR 720.2, 720.3b and 720.4 say the same of an omen card ("In every zone except the stack,
  and while on the stack not as an Omen, an omen card has only its normal
  characteristics").
- CR 205.3k: "The spell types are Adventure, Arcane, Lesson, Omen, and Trap."
- The rulings agree (Kellan, Daring Traveler, 2023-11-10): "while it's in your graveyard,
  Kellan, Daring Traveler is a white creature card whose mana value is 2"; and "When
  casting a spell as an Adventure, use the alternative characteristics … The spell's color,
  mana cost, mana value, and so on are determined by only those alternative
  characteristics."

**The read.** For an `adventure` record, `card_colours` answers the colours of its one face
that is no Adventure or Omen spell (`card_colours.ALTERNATIVE_SPELL_TYPES`, the face's
subtypes by `type_line.split_type_line`): the inset half is the one whose alternative
characteristics are an Adventure or an Omen spell (CR 715.2a, 720.2a, 205.3k), so the
normal half is the other. No face index is assumed (on every record of the bulk it is the
first face, `layouts.json`). Where the faces name no single such face, the record's own
`colors` stand. The module now imports `type_line`, which the trees import already and
which imports nothing of the package, so the tree store's closure gains no module (its key changes with `card_colours.py`'s bytes).

**The census of layouts** (`layouts.py`, `layouts.json`, in
`~/mtg/tuner-work/cause-graph/impact/adventure-colours/`): of the layouts whose records
carry `card_faces`, four carry top-level colours. `split` (109) and `aftermath` (27): both
halves combined, right (CR 709.4). `flip` (26): equal to its first face's on every record.
`adventure` (167): 150 Adventures and 16 Omens, the union on every record, 42 records with
halves of different colours; the rules give an omen card the adventurer card's reading (CR
720.4), so no layout needed a ruling. One `adventure` record has no Adventure or Omen face:
Hela, Mistress of Darkness // Dark Tutor, whose inset half is a "Vengeance" sorcery (a
spell type the rules do not list; legal nowhere); it keeps its record's colours, black,
its halves' both. `transform`, `modal_dfc` and `prepare` carry none at the top (the earlier
amendment).

**The census of effects** (`records.py`, `effects.py`, `diff_effects.py`, `precons.py` and
their outputs):

- 42 records change colours, all `adventure` (36 legal in Commander, 40 in Historic
  Brawl). The normal half colorless (9): Glamdring, Foe-hammer (a blue Adventure), The
  Arkenstone (white), My Precious (black), five Town lands with a coloured Adventure
  (Ishgard, the Holy See; Midgar, City of Mako) and Value Town, a Town land legal nowhere. The normal half one colour,
  the inset half another (33): Mosswood Dreadknight green (Dread Whispers black); Kellan,
  Daring Traveler white (Journey On green); Disruptive Stormbrood green (its Omen, Petty
  Revenge, black). Each read from its text (`cards.txt`, `proof-kit card`): the colours of
  its normal half's mana cost (CR 105.2). `object_facts` reads the same 42 changes.
- Every commander need, both boards the kit dumps, asked of the 42 on main and on the slice
  (`effects-diff.txt`): only the "colorless spells" pages move. On Commander, Azlask, the
  Swelling Scourge; Kozilek, the Broken Reality; Liberator, Urza's Battlethopter; Omarthis,
  Ghostfire Initiate; Vannifar, Evolved Enigma and Zhulodok, Void Gorger each gain
  Glamdring, Foe-hammer, My Precious and The Arkenstone; on Historic Brawl the same less
  Omarthis and Zhulodok, plus Ugin, Eye of the Storms and Ugin, the Ineffable. Nothing
  leaves; the Town lands stay off (a land is no spell); Zhulodok's "colorless spells at 7+
  mana" takes none (each costs less). The commanders among the 42 (Kellan, Daring
  Traveler; Kellan, the Fae-Blooded; Hildibrand Manderville) keep their own needs.
- Other readers of the shared read: the Colorless / Eldrazi serve (`_is_colorless`) asks
  Eldrazi only, and none of the 42 is one; the proxies' colour tag prints the normal half's;
  the token sort reads no adventure. Tuner-only reads move and are seen only by scoring: the
  colour gate's counts (`card_gates.deck_profile`), the commander checks that read
  `object_facts`, and restricted mana (Multicolored mana no longer pays for Mosswood
  Dreadknight, neither of whose casts is multicolored; mana only for colorless spells now
  pays for Glamdring's Equipment cast).
- The quick comparison against main's baseline (`quick.log`, `quick-verdict.txt`; the need
  code equal to the baseline's, so the kit ran it): numbers 0 cards moved, link facts 0
  cards, 0 loose or errored, lanes 0, need pages 0 changed on both boards, the clean-card
  sample 0 of 600: "nothing the tuner reads moved, as far as a quick dump can see". The
  colorless pages above are no dumped input of a card (a need's predicate), so a quick
  dump carries them unseen, as in the earlier amendment; the census sees them.
- Of the 55 precons (`precons.txt`): Eldrazi Unbound's commander (Zhulodok, Void Gorger)
  has its "colorless spells" page move, and three hold a mover (Fae Dominion: Spellscorn
  Coven; Quandrix Unlimited: Elusive Otter; Temur Roar: Whirlwing Stormbrood).

**The proof.** `test_card_colours.py`: a colorless artifact with a coloured Adventure
(Glamdring), a creature whose Adventure is another colour (Mosswood Dreadknight), an omen
card (Disruptive Stormbrood), a same-colour adventurer unchanged (Bonecrusher Giant),
`get_colors` still both halves' (Mosswood Dreadknight), `object_facts` and the "colorless
spells" need (Omarthis) through their entries. Each failed with its condition removed
(`mutations.txt`: the adventure branch taken out; Omen dropped from the spell types; the
normal face's colours misread; `get_colors` made the shared read; the need and
`object_facts` put back to the record's `colors`). The whole mtg-utils suite: 16,474
passed, 973 skipped, 1 failed (`test_proof_kit.py::test_an_interrupt_keeps_the_lock_and_starts_nothing[2]`,
a signal-timing test of the kit this slice does not touch; it passes on its own, 3 of
3; the same test failed in the wipe-job-read slice's run
(`impact/wipe-job-read/pytest-mtg-utils.txt`) and passes in CI: a timing flake under load, in
the backlog); the whole deck-forge suite: 3,023 passed (each under an empty HOME and cache). The
standing checks: PASS (a/b 40 PASS, c PASS; `standing-checks-c37a7bfa.txt`).

**What stays known wrong.**

- On the stack as an Adventure or an Omen the card has the inset half's colours alone (CR
  715.3b, 720.3b); no record read answers that (`get_colors` gives both halves', a deck's
  casting colours).
- Hela, Mistress of Darkness // Dark Tutor reads its record's union (both halves black).

No test tells the subtype test from taking the first face: every adventure record lists its
normal half first (`layouts.json`), so the subtype test guards a record order the bulk does
not show (the independent review's mutation).

**Odd offers (both readings; settled at merge by the coordinator's G173: each as built).**

1. Restricted mana (`restricted_mana_pays`, "the spell cast") on an adventure card: (a) as
   built, the normal half's colours (the card cast as itself: mana only for colorless
   spells pays for Glamdring); (b) either cast, the mana paying if it can pay for one half
   cast (CR 715.3a: cast as an Adventure, only the alternative characteristics are
   evaluated).
2. `card_classify._among_permanents` (a "colors among permanents you control" mana source)
   reads `get_colors`, the union: (a) as built; (b) the shared read, since a permanent
   adventurer card has only its normal characteristics (CR 715.4): Mosswood Dreadknight on
   the battlefield is green alone. It joins the earlier amendment's odd offer 2, held until
   the back-face backlog line is taken.

### The independent review, the scoring run and the merge gate (the coordinator's, 2026-12-15)

- The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-adventure-colours.md`), by
  the reviewer of the slice before, who had recommended the reading and was told to judge the
  code: merge after text fixes, applied; no code changed. A face's subtypes come from its type
  line through the shared `split_type_line`; where both faces or neither carry the subtype the
  record's union stands; the six colorless-half cards that reach no colorless page are Town
  lands the land test excludes.
- The coordinator's G173: the odd offers as built.
- Scoring run N208 against N206 (the 55 precons): 0 changed pairs.
- The merge gate: the branch on main f23c0df8; ONE full dump of the head 82fc795b (the merged
  head's source and tests trees are equal to it; text followed) from main's checkout against
  main's baseline `8a7d83d6…`
  (`~/mtg/tuner-work/cause-graph/impact/adventure-colours/dump-82fc795b/`,
  `verdict-mine-82fc795b.txt`): nothing the kit dumps moved; the kit dumps neither
  `object_facts` nor the "colorless spells" need pages, so the builder's census above is the
  proof of what moved. CI's checks pass (16,475 passed in the mtg-utils suite, the interrupt
  test among them).

