## Amendment, 2026-12-14: four phase misparses the exile-removal key exposed

The review of the removal keys' part one (`~/mtg/tuner-work/cause-graph/drafts/review-removal-keys-1.md`,
finding 1) found four cards phase mistypes, whose links the `exile_removal` key then served
as exile removal; main's removal number already read three of them as removing opposing
permanents. The owner had that slice merged with the four logged and this one next ("THE
REMOVAL KEYS, PART ONE: MERGE NOW, FIX NEXT"). Each is fixed at its cause, one
structure-keyed row of `_card_ir/misparsed_shapes` with its `retirement_canary`, a commit
of its own, and nothing else: no read, link field, number, lane or view changes. Outputs:
`~/mtg/tuner-work/cause-graph/impact/exile-misparses/` (the row census `rowcensus.txt` by
`rowcensus.py`, the phase-record censuses `census.txt`, `forms.txt`, `tokcensus.txt`,
`tokforms.txt`, `digforms.txt`; a quick dump per row, `row1-quick/` to `row3-quick/`; the
full dump of the last code commit, `2be3e959/`, and `verdict-2be3e959.txt` against main's
baseline `kit/baselines/f525b87a…`, main 27d472db; hand values `hand.py`, `hand-nahiri.txt`).
Card texts are `kit/card.sh` (`cards-four.txt`); rule texts `rules-lookup` on the 2026-06-19
rules file (`rules.txt`). Three new readers of the shared clause grammar carry the
description checks: `self_exile_transformed`, `copies_each_chosen`,
`tokens_created_with_the_card`.

### The rulings it applies (quoted from the rulings digest)

- G124: "A transformed return (Ajani, Nacatl Pariah; Elesh Norn) IS a blink as a link fact:
  the permanent left and came back (CR 400.7), as main already reads Kytheon; the later maker
  view takes transformed returns out by G122 (1)."
- G66 and G122 (3): removal is a permanent that leaves and does not come straight back to
  its controller; the owner's "keep own-target uses".

### Row 1: a self-exile returned transformed, typed on the earlier target (64a885be)

Chandra, Fire of Kaladesh: "{T}: Chandra deals 1 damage to target player or planeswalker. If
Chandra has dealt 3 or more damage this turn, exile her, then return her to the battlefield
transformed under her owner's control." Phase types an unconditional `ChangeZone` to `Exile`
of `ParentTarget` (the damage's target) and swallows the condition and the return (parse
warning `SwallowedClause`). The row writes Jace, Vryn's Prodigy's form: the exile of
`SelfRef`, then a `ChangeZone` of its `ParentTarget` to the `Battlefield` with
`enter_transformed`, each under "~ has dealt 3 or more damage this turn" in phase's form
(`QuantityComparison` of `DamageDealtThisTurn` with the card as `source`: Whirling Dervish).
Key: an exile of `ParentTarget` after a body naming an object, no condition, nothing after
it; the structure takes 63 faces, the grammar (`self_exile_transformed`) Chandra's alone.

Moved: her exile link, `whose` `either` to `self`, `back` `blink`, `types` Planeswalker to
Creature, no longer `removes`; no number (the numbers are the back face's
[−2], "Chandra deals 2 damage to target creature", as before: theirs 0.5686 / 0.6490 /
0.6725, yours 0.6485 / 0.7153 / 0.6192 on limited / Brawl / Commander; the {T} ability's
damage reaches only a player or planeswalker and counts no creature), no row answer. Lanes: `exile_removal|you|` out; `self_blink|you|`,
`blink_flicker|you|enabler`, `permanent_etb|you|put` in, the keys her Magic Origins siblings
(Kytheon, Hero of Akros; Jace, Vryn's Prodigy; Liliana, Heretical Healer) hold on main; the
maker view takes them out later (G122 (1)). Need pages: 15 Commander "creatures that leaves"
pages, which read blinks, now count her self-blink beside the damage: 0.6192 / 0.8332 to
1.2450 / 1.4591, places 1,903–4,215 to 275–1,389 (Jace 0.6417, Kytheon 0.9384 on the same
pages).

### Row 2: token copies parked, their haste and delayed exile typed on the chosen creatures (80f8dec4)

Hate Mirage: "Choose up to two target creatures you don't control. For each of those
creatures, create a token that's a copy of that creature. Those tokens gain haste. Exile them
at the beginning of the next end step." Phase parks the copies (`unparsed_quantity`) and
types the haste grant and the delayed exile on `ParentTarget`, the opponents' creatures. The
tokens are the caster's (CR 111.2). The row writes Twinflame's copy (`CopyTokenOf` of
`ParentTarget`, one each, owned by the `Controller`) and Saheeli, the Gifted's [-7] grant (on
`LastCreated`, `Permanent`) and delayed exile (of the `TrackedSet`, from the battlefield,
`uses_tracked_set`). The structure takes Hate Mirage alone; the grammar
(`copies_each_chosen`) reads the parked clause the row writes.

Moved: the exile link `theirs`/one/targeted to `yours`/all/`tokens_only`, not `removes`; a
body link. Theirs 0.6842 / 0.6978 / 0.7697 to 0, out of every removal row; bodies 0 to
0.7380 / 0.7667 / 0.8416 (by hand: one token a cast, the token count taking "up to two" as
one, at `impact.cast_by(4)`). Lanes: `exile_removal|you|`, `keyword_grant_target|you|` and
`|haste` out, `end_step_sacrifice|you|` in: Twinflame's keys. Need pages (Commander): its
bodies on the token pages, and the weak tail of "creatures that leaves" on 13 pages (2 on
main, place 9,631; now 5,602–8,501). Its targeting of creatures you don't control is real (a
crime as cast, CR 700.13); it leaves the crimes page with its exile key, and the crimes
serve's slice should read its target, not a link (the backlog).

### Row 3: "tokens created with this creature" with the link dropped (d59117fb)

Tetravus ("you may exile any number of tokens created with this creature") and Faerie
Artisans ("Then exile all other tokens created with this creature"): phase types a typeless
`Typed` `Token` filter with no controller, any player's tokens. The ability refers only to the
tokens the card's own ability made (CR 607.2c); where every token instruction of the face is
its controller's own, those are its controller's (CR 111.2). Phase has no form for "created
with"; the row writes the filter's `controller: You`, its form for a token of yours
(Chitterspitter's "you may sacrifice a token"), wider than the text on your own side only.
Key: an instruction on such a filter (`Token`, `Another` at most) on a face whose token
instructions are all its controller's; the structure takes five faces (Cheer, Killer
Service, Stangg, Echo Warrior besides), the grammar (`tokens_created_with_the_card`) the two.

Moved: each exile link `either` to `yours` (Tetravus one, Faerie Artisans all), not `removes`.
Theirs 0.2072 / 0.4576 / 1.2137 (Tetravus) and 0.2285 / 0.2982 / 1.2600 (Faerie Artisans) to
0, both out of every removal row; yours unchanged (0.2713 / 0.6964 / 0.8982; 0.2981 / 0.4210 /
0.6992). Lanes: Tetravus's `exile_removal|you|` out (it leaves the crimes page too); Faerie
Artisans's none. No wipe-row answer moves (none held one). All three leave the
`removal-label` preset, and Faerie Artisans also leaves `sweep-label`: its old link reached
`all`, so on main it stood on 14 board-wipe candidate pages of 9 scoring decks (N165: places
27–61 of the 80-card head); it was never added. On the two Commander pages that watch any
permanent leaving (Super Shredder; Zenos yae Galvus), Tetravus goes from 2.7305 to 2.2979
(place 299 to 509) and Faerie Artisans from 3.2481 to 1.9881 (place 218 to 615): each value
is the "any" side plus the bodies it makes. HELD: Arcane Artisan ("that player
creates"), Dual Nature ("its controller creates") and Tombstone Stairwell (each player
creates) make tokens another player owns, so their tokens can be anyone's; Saproling Burst's
token instruction is parked. They keep main's reading (Commander theirs 1.2859 / 1.1208 /
1.1900 / 1.1895, in every removal row) until a link fact says which tokens a card made.

### Row 4: a dug card's exile typed on an earlier target (2be3e959)

Nahiri's Warcrafting: "Nahiri's Warcrafting deals 5 damage to target creature, planeswalker,
or battle. Look at the top X cards of your library, where X is the excess damage dealt this
way. You may exile one of those cards. …" Phase types the exile on `ParentTarget` right after
the `Dig`, and every read binds it to the damaged permanent. The card exiled is in the
library, no permanent (CR 110.1). The row writes Dimir Machinations's form, the exile of the
`TrackedSet` the `Dig` set aside, where a body before it names an object; no description
check: of the eleven faces with an exile of `ParentTarget` right after a `Dig` it is the only
one with an earlier object, and on the other ten (Ancestral Knowledge, Ashiok, Wicked
Manipulator, Clone Shell, Psychic Surgery, Puresight Merrow, Sealed Fate, The Celestial
Toymaker, Thoughtpicker Witch, Urianger Augurelt, Vivien, Champion of the Wilds)
`ParentTarget` names only the dug card: the row leaves them alone, and nothing a lane or link
reads on them moves.

Moved: its exile link is gone, the damage links stay. The number is now the damage link's own
(`hand-nahiri.txt`: uses x per_use): theirs 0.7247 / 0.7291 / 0.7897 to 0.6924 / 0.6973 /
0.7728 (0.7628 x 0.9078, 0.7915 x 0.8810, 0.8568 x 0.9019), yours 0.7920 / 0.7968 / 0.8631 to
0.7579 / 0.7635 / 0.8275; it stays in every removal row. Lanes: `exile_removal|you|` out. Its
card-draw links (the look, the play) are unchanged.

The commit also holds the simplify pass over the four rows (one shared
exile-of-`ParentTarget` predicate, one grammar scan for the self-transform and its condition,
a shared number and "~" parser in the grammar, the token row's cheap check first): no
behaviour change, the row census equal before and after.

### The proof

The full dump of 2be3e959 against main's baseline (`verdict-2be3e959.txt`): numbers moved on
exactly the cards above (theirs: Faerie Artisans, Hate Mirage, Nahiri's Warcrafting, Tetravus;
yours: Nahiri's Warcrafting; bodies: Hate Mirage; the removal row: Faerie Artisans, Hate Mirage,
Tetravus, on every board; no wipe-row answer); link facts on five cards (leave 5, body 1,
labels 3), none loose; lanes on four (Chandra, Hate Mirage, Nahiri's Warcrafting, Tetravus);
the table scan 31 rows, none not ok. Need pages: Commander 36 in order (Tetravus, Faerie Artisans and Hate Mirage also move on pages among
the 36; Chandra's 15
"creatures that leaves" pages; Nahiri's Warcrafting's 21 "the commander leaving the
battlefield" pages, 0.8631 to 0.8275, place 3,299 to 3,958, and its 15 "creatures that
leaves" pages, places 3,986–8,089 to 4,661–8,405), 144 in values: the 36, and 108 more where Hate
Mirage's bodies enter off the page; Historic Brawl 20 (Nahiri's Warcrafting: 9 "commander leaving" pages, 0.7968 to 0.7635,
place 1,554 to 1,761; 11 "creatures that leaves"). No need page changes in its top 10 or top
25 on either board (`topn-2be3e959.txt`). VERDICT: TUNER-READ VALUES MOVED (scoring run
needed): the scoring run decides whether a swap moves.

`misparsed_shapes` holds 48 rows (44 before), each but one with its canary.

### The review and the scoring run (2026-12-14)

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-exile-misparses.md`): merge
after text fixes (applied above); every phase face's corrected record compared, head against
main: they differ on exactly these 5 of 36,351; each moved number recomputed by hand; none of
the 55 scoring decks holds one of the five cards. Scoring run N167 (quick, against N165 =
main): no precon's swaps change.

