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
- counters on a land the same ability animates, earthbend's included (Dan's ruling,
  2026-11-27; widened by the fix round to the same shape written out: Nissa, Who Shakes
  the World);
- a counter on a noncreature that its own static counts (Comforting Counsel, Banner of
  Kinship): the static's link holds the boost (the fix round);
- a mana ability granted: the mana family's;
- an Aura on a land: no creature's body (the mana or the leave family's);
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
held unread (no number sizes it), a token's, unread, other. A unit whose only links are boost links is class L; `ability_classes` gives an L
ability its reasons ("boost: counters"), and the coverage report lists them with class Z's
in "A link no number counts, by family and status word". No card changes class. The value
readout shows "boosts" with no figure and "no number yet".

### The census (played pool, nonland; `impact/boost-links-b0/census.py`, `census.txt`)

The five classes' rows match the design's exactly (704, 542, 437, 287, 286 cards); their
union is 1,974 cards, 14.35% of nonland play weight (1,997 with lands; the design's 2,065 is not a set of cards: the same five rows give 1,974, the review's `e.py`). EVERY unit of the five classes builds a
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
comparison against main `d486fcfe7` moved nothing the tuner reads. The fix round's quick
comparison (`fix-round/quick-verdict.txt`): numbers none, link facts 0, lanes 0, need pages
0 on both boards; its first run, with the attacker rule in the shared walk, moved Crown of
Doom's lane and 7 cards' death and leave facts (`quick-verdict-1-shared-walk.txt`), so the
rule is the links' own.

### Before anything reads this number

The family has no number. B1 (counters) waits on M-B0 (your creatures' size and keyword mix
by turn). Known: `deaths._narrowing` drops `Another` (the link's `others` carries it); a
granted ability's growth is read only for `PutCounter` and `Pump` on its holder; a granted
keyword to Auras or other noncreatures (Rashel's exalted) reads "lands on no creature";
Nissa, Who Shakes the World's counters on a noncreature land it animates read "lands on no
creature" (an odd offer, both readings in the slice's hand-back; the fix round leaves them
out under earthbend's reason, widened).

The review's list (2026-12-17), each part since closed or narrowed by the fix round below:
"`held` reads `lasting` where phase drops the duration of a delayed trigger's or a keyword's
one-turn effect (enlist, CR 702.154a; Garruk, Curse Breaker; Jace, Reality Sculptor; about
40 cards, 0.24%) and of 7 perpetual cards; an enters trigger's 'attach it to' reads
`moves=another` (Embercleave, Mithril Coat; about 30 cards); a Role token's static (CR
111.10m) is unread (Royal Treatment); 'those creatures' after a group placement reads
who=unknown (Elspeth, Storm Slayer); a counter a noncreature's own static reads is a
'counters' link on itself at 0/0 (Comforting Counsel, Banner of Kinship: 17 cards)."

Still open after the fix round, by card and field:
- `held`: 6 perpetual cards read `lasting` (Unbreakable Remnant, Coalition Construct: phase
  writes `Permanent` beside an `Unimplemented` perpetual marker), and about 10 cards whose
  text states a duration somewhere still hold a `lasting` link (`fix-round/residual-lasting.txt`:
  Liliana, Waker of the Dead; Rionya, Fire Dancer; Clamor Shaman), each to read by card; a
  delayed trigger's lasting grant reads `unread` too (Solar Array's sunburst on a spell).
- `who`: Thieving Skydiver's "attach it to this creature" reads who=unknown (phase writes the
  `Attach` target as `ParentTarget`, not `SelfRef`: a `misparsed_shapes` row); Bristly Bill,
  Spine Sower's "double the number of +1/+1 counters on each creature you control" reads
  who=one (phase types the group as one object chosen on resolution); Kalonian Hydra, Court
  of Garenbrig and Hulk, Strongest There Is read one creature for their groups the same way.
- the word against the fact: `link_word` gives a shrink, a protection grant and haste their
  own word before "held unread" (Harald Unites the Elves; Jace, Reality Sculptor): a number
  reads `held`, never the word.
- `whose`: Tasha, Unholy Archmage's -2 ward on the creature put under your control reads
  side=theirs, targeted.
- left out: Broadcast Takeover's "they gain haste" on artifacts reads "lands on no creature"
  (`reads.filter_can_name_creature` on an artifact filter).
- a token's boost: 26 played cards (0.15%) read "boost: a token's, unread" until the token's
  text is read from the known-tokens data.

### The fix round (G208; the review of 2026-12-17)

The review read forty played cards (26 right, 3 minor, 11 wrong or missing) and said NOT
YET; the coordinator's G208 added the held and self-attach faults and the token word. Each
fix keys on phase's nodes (`impact/boost-links-b0/fix-round/`: `diff.py` → `diff.txt`
against the review's `alllinks.jsonl`):
1. X's sign: a boost by X keeps it (`BoostLink.x_signs`, `reads.chosen_x_sign`): -X/-X is a
   shrink (9 played cards, 0.29%: Toxic Deluge, Black Sun's Twilight, Exude Toxin).
2. Doubling: `DoublePT` / `DoublePTAll` (CR 701.10b) and `MultiplyCounter` (CR 701.10e) build
   links, amount `multiplied` with its `factor` (43 played cards, 0.53%; 14 had no link:
   Tifa Lockhart, Unnatural Growth, Bulk Up); a doubling of a counter that changes no body
   is left out (The Millennium Calendar).
3. Held: a granted pump's duration is read on its wrapper (6 cards, lasting to turn:
   Nurturing Presence); an effect of a delayed triggered ability (CR 603.7) and a pump or
   doubling with no duration in the tree are held `unread`, word "held unread (no number
   sizes it)" (26 cards, 0.16%, lasting to unread: Garruk, Curse Breaker; Jace, Reality
   Sculptor; Massacre Girl; enlist). `crosswalk.in_delayed_trigger` is new.
4. Self-attach: an Equipment or Aura whose own trigger opens with "attach it" moves itself
   and carries its bearer's boost (29 cards, 0.16%: Embercleave, Mithril Coat).
5. A token's boost: an Aura or Equipment token the card makes is a link with
   `token_unread` (26 cards, 0.15%: Royal Treatment, Monstrous Rage, Blacksmith's Talent).
6. The two reason words: `LAND_AURA` now says no creature's body (21 cards:
   Ossification); a creature that attacks you is another player's (CR 506.2, 508.1a; read
   in the links' `_recipient`: the shared `crosswalk._event_object` moved a lane, Crown of
   Doom, and the death family's facts on 7 cards, so it stays as it was), so Tasha, Unholy Archmage's -1/-1 counters are a shrink (4
   cards move to `theirs`: Tamiyo, Inquisitive Student; Jace, Reality Sculptor).
7. Section A by shape: "those creatures" after a group read through
   `reads.group_grant_statics` (12 cards: Elspeth, Storm Slayer; Mob Rule); `targeted` holds
   for a target of either side (`crosswalk.chosen_target(any_side=True)`, the lanes'
   default unchanged) and for an "it" that names an earlier target (108 cards, 0.82%: Basri
   Ket, Gaea's Gift, Shambling Ghast, The Wandering Emperor); a noncreature's counter its own
   static counts is left out (12 cards: Comforting Counsel, Banner of Kinship, Door of
   Destinies); counters on a land the same ability animates join earthbend's reason (3
   cards: Nissa, Who Shakes the World; Roaring Earth; Argothian Uprooting). Thieving Skydiver
   is listed above, by card.

The census again (`fix-round/census-after/census.txt`): the five classes' rows are
unchanged (704, 542, 437, 287, 286; union 1,974, 14.35%); `effect:PutCounter` units 584
link / 123 reason before, 575 / 132 after; cards with no link and no reason 0; parked 35
(0.19%).

### Merged (2026-12-17)

- The owner's decisions the facts serve (2026-12-16, 29 to 32): a size boost reads the body
  file's band difference, stated; a granted keyword its printed rent, stated; a one-turn
  boost is unsized until measured; a counter on "target creature you control" goes on an
  average creature. No number is built here.
- The independent review (`drafts/review-boosts-b0.md`), by a reviewer who did not write the
  slice, read forty played cards from their text: 26 right at first, NOT YET for three code
  faults (the sign of X; doubling built no link; "each other" pinned by no test), to which
  the coordinator added two a later number would have sized wrongly (G208: one-turn boosts
  read as lasting; an Equipment or Aura attaching itself). A third agent fixed them; the
  reviewer verified: 39 of the forty read right, the fortieth (Thieving Skydiver, a phase
  misparse) listed by card with the other open faults above.
- The merge gate on `b82ae0502` (on main `b0cca9305`): the whole pool compared with main's
  baseline: no number, link fact of another family, lane or need page moved on any of
  35,447 cards (no scoring run); the source stamp equal; CI's checks passed.
- Coverage (`proof-kit coverage --summary --against` main's baseline, the rows made with
  this slice's own kit): no card changes class (42.5% of played nonland weight by a
  number). 2,860 played nonland cards (18.5% of play weight) now carry a boost link with no
  number; 1,688 of them (10.8%) are fully covered once it has one. By word: counters 6.32%
  of play weight; one turn (unsized until measured) 4.15%; attached 2.49%; protection
  (its own slice) 2.46%; an anthem 2.00%; a keyword 1.93%; haste (the arrival attack)
  1.26%.
- The lanes (`effect_boost`, `self_boost`, `boosts_others`) are NOT switched.

