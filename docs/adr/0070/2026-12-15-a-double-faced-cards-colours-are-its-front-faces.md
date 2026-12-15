## Amendment, 2026-12-15: a double-faced card's colours are its front face's, in every read

A `transform`, `modal_dfc` or `prepare` record carries no top-level `colors` (the adapter
keeps Scryfall's shape: the colours sit on `card_faces`), and seven readers asked
`record.get("colors")` with no face fallback, so such a card read as colorless: in the
object facts every filter match of an object reads (`trees.object_facts`), in the tuner's
colour gate, in a commander's "colorless spells" needs, in restricted mana and in two
proxy displays. Two other readers already fell back to the front face, each its own way.
This amendment adds ONE shared read, `mtg_utils.card_colours.card_colours`, and every
reader that means "this card's colours" takes it. The adapter and the record shape are
unchanged.

**The rules**, each looked up with `rules-lookup` (the 2026-06-19 Comprehensive Rules):

- CR 105.2: "An object is the color or colors of the mana symbols in its mana cost,
  regardless of the color of its frame. An object's color or colors may also be defined by
  a color indicator or a characteristic-defining ability." 105.2c: "A colorless object has
  no color."
- CR 202.2: "An object is the color or colors of the mana symbols in its mana cost,
  regardless of the color of its frame." 202.2e: "An object may have a color indicator
  printed to the left of the type line. That object is each color denoted by that color
  indicator."
- CR 712.8a: "While a double-faced card is outside the game or in a zone other than the
  battlefield or stack, it has only the characteristics of its front face."
- CR 712.8d: "While a double-faced permanent has its front face up, it has only the
  characteristics of its front face." (712.8c: a nonmodal double-faced spell normally has
  its front face up on the stack; 712.11: "A double-faced spell is cast with its front face
  up by default.")
- CR 722.2: a preparation card's inset frame "defines alternative characteristics that the
  object may have while it's a spell. The card's normal characteristics appear as usual";
  its rulings: "A preparation card is a creature card in every zone."
- CR 709.4: "In every zone except the stack, the characteristics of a split card are those
  of its two halves combined." CR 715.4: "In every zone except the stack, and while on the
  stack not as an Adventure, an adventurer card has only its normal characteristics."
- CR 702.114a: devoid "means 'This object is colorless.'"

**The readers** (the census, `~/mtg/tuner-work/cause-graph/impact/double-faced-colours/readers.md`):

| reader | what it means | on main, for a coloured double-faced record | now |
|---|---|---|---|
| `_card_ir/trees.object_facts` | the card as an object, any zone | colorless | `card_colours` |
| `_tuner/card_gates.deck_profile` (`color:<x>`) | the deck card's colours | none counted | `card_colours` |
| `need_builders._spell_floor_need` ("colorless … spells at N+ mana") | the spell cast | colorless (a supplier) | `card_colours` |
| `need_builders` `colorless_matters` ("colorless spells") | the spell cast | colorless (a supplier) | `card_colours` |
| `card_classify.restricted_mana_pays` | the spell cast (its front face's type line already) | colorless | `card_colours` |
| `proxy_print._color_tag` | the front face the proxy prints | "C" | `card_colours` |
| `deck.discover_tokens`' sort | a (double-faced) token's colours | colorless | `card_colours` |
| `signal_specs/_shared._is_colorless` | the card's colours | front face's (a copy) | `card_colours` |
| `job_quality/board_wipe._colours` | a commander's colours on the battlefield | front face's (a copy) | deleted; its callers take `card_colours` |
| `card_classify.get_colors` | the colours a card can be CAST as: an MDFC as either face | unchanged, on purpose | |
| `links/impact._face_colours` | ONE named face (the face whose tree a link is on) | unchanged, on purpose | |

**The shared read.** `card_colours(record) -> frozenset[str] | None`: the record's own
`colors` where it carries them (a single-faced card's; a split or aftermath card's halves
combined, CR 709.4; a flip card's; a meld card's, whose record is one face; an adventurer
card's as the record unions them, below), else its FIRST face's (`card_faces[0]`, the
front: the adapter sorts the faces by side), else `None` where the record states no colour
(a record built without one; `_is_colorless` keeps "not colorless" for it). A colour
indicator's colours are in `colors` already (MTGJSON's and Scryfall's `colors` both hold
them): over the whole bulk no record carries a `color_indicator` colour outside the read,
so the top-level `color_indicator` is not read again. It lives in its own module, beside
`type_line.py` and for the same reason: `object_facts` reads it, and the trees store keys
by the import closure of `_card_ir.trees`, which importing `card_classify` (itself an
importer of the trees) would widen to the crosswalk and make a cycle; the module imports
nothing of the package. A face-down permanent has no record (CR 708.2a: "no mana cost",
so no colour by 202.2), so the read has nothing to answer for it.

What it answers per layout, over the 35,447 records: `normal` and the other single-faced
layouts, the record's own; `transform` (394 records, 368 with a coloured front face),
`modal_dfc` (99, 87) and `prepare` (72, 72): the front face's, where the old reads gave
none; `split` and `aftermath`: both halves' (CR 709.4; 52 and 21 records whose union
differs from the first half); `flip` (26): the record's, equal to its first face's on
every record; `meld` (14): the record's own (a meld card's record is its front face);
`adventure` (167, 42 of them with halves of different colours): the record's union of
both halves, left as it was (below).

**The census of effects** (`records.py`, `effects.py`, their `.json`, in the outputs
folder; `quick.log`, `quick-verdict.txt`):

- 527 records change colours in `object_facts` (368 transform, 87 modal_dfc, 72 prepare;
  516 legal in Commander), each from none to its front face's: Etali, Primal Conqueror is
  red (its back face red and green), Valki, God of Lies black (Tibalt, Cosmic Impostor black
  and red), Bloodline Recollector black. Right by CR 712.8a, 712.8d and 722.2.
- The commander needs that test "colorless" (both formats the kit dumps): on Commander,
  Azlask, the Swelling Scourge; Kozilek, the Broken Reality; Liberator, Urza's
  Battlethopter; Omarthis, Ghostfire Initiate; Vannifar, Evolved Enigma and Zhulodok, Void
  Gorger ("colorless spells") each lose 443 suppliers (339 transform, 67 prepare, 37
  modal_dfc), and Zhulodok's "colorless spells at 7+ mana" loses three (Etali, Primal
  Conqueror; Jadzi, Oracle of Arcavios; Ultra Magnus, Tactician); on Historic Brawl the
  same commanders less Omarthis and Zhulodok, plus Ugin, Eye of the Storms and Ugin, the
  Ineffable, each lose 376. No supplier enters and no commander's own colours change.
  Each leaver is a coloured front face cast as a coloured spell (CR 712.11, 712.8c): right. A modal double-faced card's back face may be cast instead (CR 712.11b); no card of the bulk has a coloured front and a colorless nonland back face, so none is a colorless spell missed.
  The quick dump cannot see these pages: a need's predicate is no dumped input of the
  card, so no supplier is dirty and the pages are carried.
- The quick comparison (`quick-verdict.txt`): the kit REFUSES a quick dump whose need code
  differs from the baseline's (`need_builders.py`: `quick-refused.log`), and a full dump is
  the coordinator's. So it ran on the slice with `need_builders.py` put back to main's (a
  temporary commit, reset after): numbers 0 cards moved, link facts 0 cards, 0 loose or
  errored, lanes 0, need pages 0 changed on both boards, the clean-card sample 0 of 600,
  "nothing the tuner reads moved, as far as a quick dump can see". No link, number or lane
  reads `object_facts` or the other fixed readers; the census agrees: no class there.
- Tuner-only reads move too and are seen only by scoring: the commander checks that read
  `object_facts` (`_tuner/metrics`, `roles`, `multipliers`, `job_quality/protection`,
  `curve_cap`, `cut_check`'s keywords), the colour gate's counts, and Multicolored and
  Colorless restricted mana in the colour screw (Pillar of the Paruns now pays for Arlinn,
  the Pack's Hope).

**The proof.** `test_card_colours.py`: the shared read on a transform card (Etali), a
modal double-faced card (Valki), a colorless double-faced card (Treasure Map), a
preparation card, a devoid card (Eldrazi Displacer), a card coloured by its indicator
(Ancestral Vision) and a single-faced card; and each fixed reader through its public entry
(`object_facts`, `deck_profile`, `commander_needs` + `satisfies` for both colorless needs,
`restricted_mana_pays`); the proxy colour tag (`compute_layout`) and the token sort
(`discover_tokens`) in the proxy-printer suite. Each failed with its condition removed
(the face fallback taken out of the read, and each reader put back to `record.get("colors")`
one at a time: `mutations.txt`). The whole mtg-utils suite: 16,469 passed, 973
skipped; the whole deck-forge suite: 3,023 passed (each under an empty HOME and cache).
The standing checks: PASS (a/b 40 PASS, c PASS; `standing-checks-ef57fd02.txt`).
Of the 55 precons, Eldrazi Unbound's commander (Zhulodok, Void Gorger) has both colorless
pages move, and five hold a mover of `object_facts` (Lorehold Spirit, Prismari Artistry,
Quandrix Unlimited, Silverquill Influence, Witherbloom Pestilence: their preparation
cards); no precon holds a number, link or lane mover.

**What stays known wrong.**

- A double-faced card whose BACK face is a land is no "colorless spells" supplier however
  colorless its front (Treasure Map): the need's land test reads both faces' type words;
  nine Commander-family colorless spells are so excluded (Azor's Gateway, Conqueror's Galleon,
  Dowsing Dagger, Drowner of Truth, Golden Guardian, Matzalantli, the Great Door, Primal
  Amulet, Thaumatic Compass, Treasure Map), older than this amendment.
- An MDFC played with its back face up (a land, CR 712.12) or a transformed permanent has
  its back face's colours (CR 712.8e); every record read here answers the front face's.
- An adventurer card reads both halves' colours (below).

**Odd offers (both readings; settled at merge by the coordinator's G172).** G172: an
adventure card's colours are its creature half's alone (CR 715.4), built in the NEXT slice (the
backlog), this one merging with the record's union as built, known wrong on 42 records
(Glamdring, My Precious and The Arkenstone read coloured and miss the "colorless spells"
pages); `_among_permanents` keeps `get_colors` until the back-face backlog line is taken.

1. An adventurer card's colours (42 records with halves of different colours, Mosswood
   Dreadknight green and black): (a) the record's union, as built and as Scryfall carries
   it, which is no zone's colours of the card (on the stack as an Adventure it has the
   Adventure's alone, CR 715.3b; elsewhere the creature half's alone, CR 715.4); (b) the creature half's
   alone, CR 715.4 ("an adventurer card has only its normal characteristics" in every zone
   but the stack as an Adventure). The backlog line stays.
2. `card_classify._among_permanents` (a "colors among permanents you control" mana source:
   Bloom Tender) reads `get_colors`, which unions an MDFC's two faces: (a) as built, either
   face may be the one on the battlefield; (b) the front face's, as `card_colours`, the face
   it enters with unless played as a land.

### The independent review, the scoring run and the merge gate (the coordinator's, 2026-12-15)

- The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-double-faced-colours.md`):
  merge after text fixes, applied; no code changed. Its own grep of the readers equals the
  table; the shared read returning the record's own `colors` only fails 10 named tests; the
  leavers of the "colorless spells" pages are cast as coloured spells by their front faces'
  costs and Cryptolith Fragment, colorless on its front, stays; the census of the need pages
  is a real recount of both boards; `card_colours.py` imports nothing of the package, so the
  tree store's key changes once and its import closure gains one file.
- The coordinator's G172: the adventure colours are the next slice; `_among_permanents` as
  built.
- Scoring run N207 against N206 (the 55 precons): 0 changed pairs.
- The merge gate: the branch on main 0db3795e; ONE full dump of the head 500091f5 (the merged
  head's source and tests trees are equal to it; text followed) from main's checkout against
  main's baseline `3cd8df35…`
  (`~/mtg/tuner-work/cause-graph/impact/double-faced-colours/dump-500091f5/`,
  `verdict-mine-500091f5.txt`): nothing the kit dumps moved (numbers, link facts, link values,
  lanes, the impact-ordered need pages, card basics: none); the kit dumps neither
  `object_facts` nor the "colorless spells" need pages, so the builder's census above is the
  proof of what moved. CI's checks pass (16,469 passed in the mtg-utils suite).

