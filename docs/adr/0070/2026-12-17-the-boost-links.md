## Amendment, 2026-12-17: the boost links

Slice B0 of `drafts/design-boosts.md` (section 7): the boost family's LINKS, facts only. No
number reads them, no lane is switched to them (the boost lanes of ADR-0065 read the same
shared walks and are unchanged), and nothing the tuner reads moved. The five boost classes
of the census are the largest unread group of played cards; this slice gives every one of
their abilities a link or a named reason, so their coverage rows read "a link no number
counts" with a word by kind instead of unread.

### The owner's decisions it builds for

The rulings digest, "THE OWNER'S DECISIONS 29 TO 32": a P/T boost will read the body
file's band difference (29) and a lasting granted keyword its measured rent (30), both
stated, by a later slice; a ONE-TURN boost is unsized with a word until a measurement of
tricks exists (31: the link's `held` says "turn" or "next turn"); a counter put on "target
creature you control" goes on an average creature (32: the link says WHO and whether it
TARGETS).

### The link

`links/boosts.py`: `BoostLink` and `card_boost_links(card)` (memoised per tree and per
card, `card_read("boost_links")`), one link per instruction or static that changes a
creature's power or toughness or grants it a keyword. Its facts, each from a shared read:

- WHAT: `power` / `toughness` (for a counter, what ONE counter adds: CR 122.1a, "A +X/+Y
  counter ... adds X to that object's power and Y to that object's toughness"; the new
  shared `crosswalk.counter_pt`), `amount` (fixed, x, counted), `counter` and `count`,
  `keywords` (an `AddKeyword`'s, a keyword counter's: CR 122.1b).
- HOW IT IS HELD: `counter`, `static` (a static, or a resolving "for as long as"),
  `attached`, `turn` (CR 514.2), `next turn`, `perpetual`, `lasting` (no stated duration,
  CR 611.2a); phase's `duration` kept beside.
- WHO: `self`, `one`, `group`, `bearer` (`deaths.host_side`: an Equipment's creature is
  yours, CR 702.6a; an Aura's by its enchant restriction), `unknown`; `side` `yours`,
  `theirs`, `each` (a group of both sides: Bad Moon, its parts kept apart), `either` (one
  creature of either side); `narrowed` (`deaths._narrowing`'s tokens), `others` (phase's
  `Another`, which `_narrowing` drops), `targeted` (`crosswalk.chosen_target`).
- DELIVERY: `deaths.unit_delivery`'s vocabulary (spell, activated, triggered:<event>,
  static, replacement), `granted:trigger` / `granted:ability` for a growth an ability the
  card hands out makes on its holder (Sunbond), `repeatable` (`life._unit_way`), `mana_in`
  (an equip's), `unit` and `ability` (`deaths.ability_key`), `conditional`.
- `enters_with`: a replacement "enters with" (CR 614.1c). On the card itself it is its OWN
  body's size (the design's section 5: the body family reads printed size, never these).
- An `Attach` link: `moves` `itself` (equip; the card's own bearer boosts are copied onto it,
  the same facts, never a second boost) or `another`.
- `parked`: a recovered (parked) clause, no other fact read; closed in the tree, never here.

The shared read extended: `crosswalk.generic_effect_boosts(unit, raises_only=False)` yields
every static a `GenericEffect` confers (a keyword grant, a shrink), so the link reads the
modifications itself; the lanes call it as before.

A replacement whose `SelfRef` watches creatures enter over a filter is each entering
creature, `who` `one` with the filter's narrowing (Rhythm of the Wild's riot: phase's
`Moved` event; `crosswalk.object_recipient` reads only the `ChangeZone` one and says
"self"). The link reads it locally; the shared read is unchanged because the lanes read it
(the backlog).

### What is left out, and why (`card_left_out`, each pinned by a test)

- a counter that changes no power or toughness (charge, loyalty, quest, burden, ...): CR
  122.1a covers +X/+Y counters only;
- counters on a token the same ability makes: the token's arrival size, the token count's
  (the design's section 5.2);
- a -1/-1 counter that can land on yours: the leave family's kill or a drawback (a -1/-1
  counter only an opponent's creature takes is a link, a shrink);
- earthbend's counters, on the land it animates (Dan's ruling, 2026-11-27);
- a mana ability granted, and an Aura on a land: the mana family's;
- a change or grant that lands on no creature: a card in a graveyard ("target instant or
  sorcery card in your graveyard gains flashback", Snapcaster Mage), a noncreature, a
  player ("you gain protection from everything", The One Ring).

Protection grants (hexproof, indestructible, ward, shroud, protection, umbra armor) and
granted haste are LINKS with the fact; their words route them: "protection: its own slice"
and "haste (the arrival attack)".

### The registry

`Family("boost", label="boosts")` with no `counted`, `value` or `read`. `link_rows` now
fills a no-number family's `why` from its row (`boosts.link_word`), the words by kind:
counters, enters with counters (its own body), anthem, attached, keyword, one turn
(unsized until measured), protection: its own slice, haste (the arrival attack), a static
on itself, a shrink (opposing bodies are read by nothing yet), perpetual, parked clause,
other. A unit whose only links are boost links is class L; `ability_classes` gives an L
ability its reasons ("boost: counters"), and the coverage report lists them with class Z's
in "A link no number counts, by family and status word". No card changes class. The value
readout shows "boosts" with no figure and "no number yet".

### The census (played pool, nonland; `impact/boost-links-b0/census.py`, `census.txt`)

The five classes' rows match the design's exactly (704, 542, 437, 287, 286 cards); their
union is 1,974 cards, 14.35% of nonland play weight (1,997 with lands; the design's 2,065,
15.25% is its own union reading, not reproduced). EVERY unit of the five classes builds a
boost link or carries a named reason: no card is left bare.

The design's section-0 kinds, over the five classes and the four beside them (2,579 cards,
17.62%), a card in two where it has both:

| kind | here | the design's |
|---|---|---|
| anthems and lasting group grants | 492, 3.53% | 515, 3.64% |
| +1/+1 counters on another or a group | 438, 3.68% | 417, 3.56% |
| Auras and Equipment | 417, 2.72% | 412, 2.69% |
| +1/+1 counters on itself (enters with) | 414, 2.51% | 385, 2.41% |
| one-turn keyword grants | 351, 2.59% | 276, 1.95% |
| one-turn pumps | 401, 1.63% | 1.66% |
| counters that are not boosts | 230, 1.89% | 188, 1.16% |
| a static on itself | 160, 1.26% | 143, 1.16% |

Where they differ: a one-turn grant is counted on every card that makes one, wherever its
class sits (Psychic Frog's flying, The Wandering Emperor's first strike), and a group's
grant beside one creature's; the non-boost counters include the replacement:PutCounter
cards' (an artifact entering with charge counters); the self counters include the
replacement "enters with" bodies. Within the five classes the words are: counters 629
(4.59%), attached 396 (2.19%), protection 213 (2.11%), anthem 250 (1.87%), keyword 256
(1.67%), one turn 250 (1.40%), haste 90 (1.17%); left out: counters that change no P/T 168
(1.56%), lands on no creature 85 (1.07%).

### The lanes are not switched

No lane, label view, need page or other family's link reads `BoostLink`. The quick
comparison against main `d486fcfe7` moved nothing the tuner reads.

### Before anything reads this number

The family has no number. B1 (counters) waits on M-B0 (your creatures' size and keyword mix
by turn). Known: `deaths._narrowing` drops `Another` (the link's `others` carries it); a
granted ability's growth is read only for `PutCounter` and `Pump` on its holder; a granted
keyword to Auras or other noncreatures (Rashel's exalted) reads "lands on no creature";
Nissa, Who Shakes the World's counters on a noncreature land it animates read "lands on no
creature" (an odd offer, both readings in the slice's hand-back).
