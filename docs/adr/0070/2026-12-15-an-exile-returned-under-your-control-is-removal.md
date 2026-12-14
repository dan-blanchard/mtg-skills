## Amendment, 2026-12-15: an exile returned under your control is removal

An exile of an opponent's permanent that the same ability returns under YOUR control read
as a blink (`back` `blink`), so as no removal and as 0 opposing creatures removed:
Housemeld ("Exile target creature. The exiled card perpetually becomes an enchantment. At
the beginning of your next end step, put it onto the battlefield under your control.") and
Vindictive Triumph ("Exile target creature or planeswalker. If that permanent's mana value
was 3 or less, return it to the battlefield tapped under your control. Exile it at the
beginning of the next end step."). The coordinator's G122 (3), which this slice builds: "An
exile returned under YOUR control is removal by the label, not a blink: the permanent does
not come back to its controller." The amendment "the blink labels: three facts and a view
per key" left `removes` unchanged for this slice. Outputs:
`~/mtg/tuner-work/cause-graph/impact/removes-under-you/` (card texts from `proof-kit card`,
rule texts from `rules-lookup` on the 2026-06-19 rules file; `run.sh`, the runner on scratch
`git archive`s; `probe.py` → `probe-before-b94fd5cb.txt`, `probe-after-f1f6984c.txt`;
`order.py`; the census `census.py` → `census-before-b94fd5cb.json.gz`,
`census-after-f1f6984c.json.gz`, `compare.py` → `census.txt`; `hand.py` → `hand.txt`;
`mutations.txt`; the pytest outputs; the quick comparison and the standing checks).

### The rules

- CR 400.7: "An object that moves from one zone to another becomes a new object with no
  memory of, or relation to, its previous existence."
- CR 108.3: "The owner of a card in the game is the player who started the game with it in
  their deck."
- CR 108.4: "A card doesn't have a controller unless that card represents a permanent or
  spell; in those cases, its controller is determined by the rules for permanents or
  spells."
- CR 110.2: "A permanent's owner is the same as the owner of the card that represents it
  (unless it's a token; see rule 111.2). A permanent's controller is, by default, the
  player under whose control it entered the battlefield."
- CR 110.2a: "If an effect instructs a player to put an object onto the battlefield, that
  object enters the battlefield under that player's control unless the effect states
  otherwise."

So the permanent an opponent controlled leaves, and what comes back is a new object
(400.7) whose controller is the player the effect puts it under (110.2, 110.2a): you, not
the player who controlled it. The opponent's permanent does not come back to them, G66's
own test for a blink. A permanent of yours the same ability takes comes back under your
control, as a blink does.

### The fact (181c3c6d)

`deaths.kept_by_you(link)`: `back` is `blink` (the same ability returns what it exiled,
`reads.blink_return`), `under` is `you` (`reads.return_control`, the return's
`enters_under`), and `whose` is `theirs` or `either` (the link can take an opponent's
permanent). Stated once, read by two places:

- `labels.removes` takes a link `back` `blink` only where `kept_by_you` holds; every view
  built on it follows (`removes_one`, `exiles_one`, `removes_for_the_row`,
  `commits_a_crime`, `removal_links`, `key_view_links`). `labels.blinks` already refused
  such a link (`under` `you` only with `whose` `self` or `yours`), so no link is in a blink
  view and a removal view (`test_no_blink_view_is_removal` holds).
- Your own side: a link that can take either side's permanent (both cards' links are
  `whose` `either`) is a blink of your own permanent, returned under your control. The
  number reads it so (below); the blink views are unchanged, so neither card becomes a
  blink maker (an odd offer below).

The edict label (`labels.gives_up`) keeps its `back != "blink"`: no link with a `giver` is
`kept_by_you` on the bulk.

### The number (f1f6984c)

`impact.counted_links`: without `blinks`, a `kept_by_you` link is counted, read as the
exile of an opponent's creature it is (`dataclasses.replace(link, whose="theirs")`). On
the `theirs` side it takes the existing reading of a plain targeted exile: a one-shot
spell its player times (`timed`), a single-target removal of an opposing creature at
`Board.kill_level` (`_levelled`), cast by the arrival row of a removal spell
(`spell_class` → `removal_spell`, which reads `labels.removes`); on the `yours` side
`_sides` gives no side, so a creature of yours it takes counts as no removal (a blink);
on the `any` side the opponents' part alone. With `blinks` (a leave wait) the link is read
as before, on either side. No new reading.

The condition on Vindictive Triumph's return ("If that permanent's mana value was 3 or
less") gates no part of the exile: the links carry it on the return alone (the exile
link's `conditional` is `False` before and after; `reads.blink_return` finds the return
whether or not it is conditioned, and the exiled permanent leaves its controller in
either arm). Nothing changed there.

Because `spell_class` reads `labels.removes`, both cards' blink readings (`blinks=True`)
move a little too: the spell now arrives as a removal spell (E29's removal row) where it
arrived as an instant or sorcery.

### The census (every card the bulk holds once, 35,447; main b94fd5cb against f1f6984c)

Leave links with `under` `you` and `back` set that can take an opponent's permanent: 2
links on 2 cards (each on both shares): Housemeld and Vindictive Triumph, `whose`
`either`. Every other `under` link is the same before and after (788 on both shares).
For the 231 cards with a `back` `blink` link (the only links the change reads), the
watched key idents, the removal number on every board, side and `blinks`, the removal and
wipe rows and the interaction job read; `removes` over the whole bulk (6,185 → 6,187
cards). Only the two move:

| card | removes | keys in | removal rows | job read | Commander theirs | yours | theirs, blinks |
|---|---|---|---|---|---|---|---|
| Housemeld | no → yes | `exile_removal\|you\|`, `crime_makers\|you\|` | none → all three | none → 0.28 | 0 → 0.7697 | 0 → 0 | 0.7701 → 0.7697 |
| Vindictive Triumph | no → yes | `exile_removal\|you\|`, `crime_makers\|you\|` | none → all three | none → 0.56 | 0 → 0.7897 | 0.8568 → 0.8568 | 0.7840 → 0.7897 |

Limited and Brawl theirs: Housemeld 0 → 0.6842 / 0.6978, Vindictive Triumph 0 → 0.7247 /
0.7291. Neither gains `removal|you|` (a plain exile is none of `removes_one`'s routes; its
key is `exile_removal`), `blink_flicker` or `self_blink`; neither enters a wipe row. Mystifying
Maze and Flickerwisp (returned under the OWNER's control) and Cloudshift (your own creature
returned under your control) do not move. Housemeld is legal in Alchemy, Historic,
Timeless, Historic Brawl and Competitive Brawl, not Commander; Vindictive Triumph is legal
in Commander.

### The hand recomputation (`hand.py` → `hand.txt`, Commander, theirs)

Vindictive Triumph: one use (a one-shot instant, timed, one target, no condition on the
exile) of one opposing creature at `KILL_LEVEL` 0.915 (E31, measured on limited's kill
spells and carried to every board, Dan's rulings of 2026-12-01), in the share of seen
copies cast: the Commander board's arrival row `removal|3` summed over own turns 1 to 20,
0.86307 (E29 v1.1, modelled with limited's hold, stated). 0.915 × 0.86307 = 0.78971,
range [0.7847, 0.7947]; the code reads 0.789709. Housemeld at mana value 4: 0.915 ×
0.84125 = 0.76974; the code reads 0.769744.

### What stays known wrong

- What you GAIN is not counted: the creature (or Housemeld's enchantment) that enters
  under your control is no body, mana or card the numbers read.
- Vindictive Triumph's "Exile it at the beginning of the next end step" is a link of
  `whose` `yours` (0.8568 on Commander's `yours` side before and after): it exiles the
  permanent you took, which an opponent owns, read as a creature of your own removed:
  right where it was aimed at your own creature; and the end-step link carries no
  condition though it follows the conditional return (mana value 3 or less), so its
  `yours` 0.8568 is read in full.
- A return that states no controller reads `under` `owner` (the backlog's entry; Unyielding
  Gatekeeper): were it read `you` with `whose` `either`, `kept_by_you` would make it
  removal though only your own permanent returns.

### The odd offer, decided (G142, the coordinator's under the owner's delegation): reading A

- Housemeld and Vindictive Triumph can be aimed at your own creature, which returns under
  your control: a blink. Reading A (as built): they stay out of the blink views and the
  `blink_flicker` key, as today (the blink views refuse `under` `you` with `whose`
  `either`); the number reads your side as a blink. Reading B ("keep own-target uses"):
  a blink of your own permanent is a blink maker however else the link reads, so both
  gain `blink_flicker|you|enabler` and the "Blink / flicker" pages; no number moves.
  Decided: no maker. Housemeld's creature comes back an enchantment and no creature
  (G124), and Vindictive Triumph's is exiled again at the next end step.

### The proof

- Tests on real cards (`tests/mtg-utils/test_links_removes_under_you.py`, 10; Vindictive
  Triumph added to the card snapshot by `build-card-snapshot`, no other card changed):
  Housemeld and Vindictive Triumph are removal and exile removal and no blink maker, with
  `exile_removal|you|` and `crime_makers|you|` and no blink key; their Commander `theirs`
  number lies inside the hand value's range and their best link is the `kept_by_you`
  one; Housemeld's `yours` number is 0 and with `blinks` above 0; Flickerwisp and
  Mystifying Maze (under the owner's control) and Cloudshift (your own creature, under
  your control) are unchanged. Each was shown to fail (`mutations.txt`): with the fix
  removed (`removes` and `counted_links` as on main) 6 fail; with `removes` taking every
  blink that can take an opponent's permanent, Flickerwisp and Mystifying Maze fail; with
  the number counting the link on both sides, Housemeld's own side fails; with
  `kept_by_you` dropping its `whose` guard, Cloudshift fails.
- Lint, format and `uvx ty check src/` clean. The whole suites under an empty HOME and
  cache (9b2f02ed): mtg-utils 16,106 passed, 973 skipped; deck-forge 3,023 passed.
- The quick comparison against main b94fd5cb's baseline (`quick-467e0080`,
  `quick-verdict.txt`): the movers are the census's two cards and no others (events,
  removal row, `theirs`, label booleans, lanes: Housemeld and Vindictive Triumph only;
  clean-card samples 300 a format, no difference). Need pages: 36 Commander and 20
  Historic Brawl pages ("creatures that leaves", "the commander leaving the
  battlefield") change only by the two cards' values with `blinks` (the removal-spell
  arrival above: Vindictive Triumph 0.8568 → 0.86307 on Commander), every other card
  keeping its relative order (`needs_diff.py`, `needs_values.py` → `needs-values.txt`).
  A quick dump is no merge proof: the full dump is the coordinator's.
- The standing checks (9b2f02ed, `standing-checks-9b2f02ed.txt`): PASS (a/b 40 PASS,
  c PASS).

### Fix round 1 (dcc6400c)

The merge gate's full dump found the proof not valid for one reason the quick comparison
cannot see: the kit's link-values worker raised `LOOSE LookupError: a counted link not in
the built list` on both cards, because the number counted
`dataclasses.replace(link, whose="theirs")`, a copy no builder made (the kit matches every
counted link to a built one, as itself, as an equal or as equal but for `branch`). Now
`impact.counted_links` returns the built link itself (`whose` `either`, `under` `you`,
`back` `blink` as the text gives them), and the side is decided where it is read:
`impact.read_side(link, side, blinks=)` reads a `kept_by_you` link without `blinks` on
`theirs` for the `theirs` and `any` sides and on none for `yours` (a blink of your own:
0), and with `blinks` on the side asked; `impact` and `_each_share` read every counted
link through it. No number moved: the census re-run on a scratch archive of dcc6400c is
equal in every field to `census-after-f1f6984c` (`census-dcc6400c-vs-f1f6984c.txt`: both
cards' 18 numbers, rows, keys and job read, and the 229 other cards with a blink link),
and the quick comparison against the same baseline (`quick-dcc6400c`,
`quick-verdict-dcc6400c.txt`) moves the same two cards, with `pool.json`, `lanes.json`,
the facts and both need-page files equal to `quick-467e0080`'s; loose or errored links
0. New tests: every link `counted_links` returns, on each side's share with and without
`blinks`, is a built one, for the two cards and for every card of the snapshot (about 8
s); all three fail on f1f6984c's `impact.py` (`mutations.txt`). The whole suites
(dcc6400c): mtg-utils 16,109 passed, 973 skipped; deck-forge 3,023 passed.

### The independent review, the scoring run and the merge

- The review (`~/mtg/tuner-work/cause-graph/drafts/review-removes-under-you.md`, a fresh
  agent): MERGE AFTER TEXT FIXES (applied above). The five rules quoted match
  `rules-lookup`; neither card returns the permanent to the opponent, and Vindictive
  Triumph's "if" gates only the return; `kept_by_you` is one condition on link facts; the
  removal row, the exile-removal and crime views take both cards and the targeted key
  neither, as for any plain exile; no link sits in a blink view and a removal view at
  once. Of the 50 cards with a "returned under your control" link only these two can
  take an opponent's permanent (30 return only themselves, 18 only your own); exactly
  two cards move. Its hand recomputation, Vindictive Triumph on Commander: the kill
  level 0.915 times the arrival row `removal|3`, 0.86307, = 0.78971 (the code:
  0.789709), Murder's own number on that board.
- Scoring run N184 against N183 (the 55 precons): 0 changed pairs.
- The FIRST merge-gate dump (`dump-9edd85ab/`, `verdict-mine-9edd85ab.txt`) said PROOF
  NOT VALID: the number counted `replace(link, whose="theirs")`, an altered copy no
  builder built, and the kit's link-values worker raised "a counted link not in the
  built list" for both cards; a quick comparison cannot see that. Fix round 1 (above)
  counts the built link and reads its side in `impact.read_side`, with no number moving
  and a test of the invariant over the whole snapshot. The reviewer's addendum: MERGE
  (for a link that is not `kept_by_you`, `read_side` returns the side asked; the census
  after the fix equals the one before in all 4,158 cells of 231 cards; with the pre-fix
  `impact.py` three of the new tests fail). Its two latent notes are in the backlog.
- The coordinator's run on the frozen head 6cdb3359: lint, format and types clean; the
  whole mtg-utils suite 16,106 passed and the whole deck-forge suite 3,023 passed, under
  an empty HOME and cache.
- The merge gate: the branch rebased onto main 185ed2dc (a delayed trigger's check); ONE
  full dump of the rebased head from main's checkout against main's baseline `6edc21f7…`
  (`~/mtg/tuner-work/cause-graph/impact/removes-under-you/dump-562af3ff/`,
  `verdict-mine-562af3ff.txt`): numbers, link facts, link values and lanes on the two
  cards and no others, none loose or errored; card basics none; need pages 36 on the
  Commander board and 20 on Historic Brawl's, by the two cards' values.

