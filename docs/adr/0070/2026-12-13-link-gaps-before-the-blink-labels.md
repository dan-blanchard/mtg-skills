## Amendment, 2026-12-13: before the blink lanes become labels: the link gaps the census found

The census of the blink lanes against the leave links
(`~/mtg/tuner-work/cause-graph/drafts/design-blink-label.md`, its class (b) and slice 0)
found cards where the links miss or misread an exile and its return. This slice closes
those gaps in the links, by structure, and nothing else: no key, lane, view or reader, and
none of the owner's boundaries for the blink family ("THE BLINK FAMILY'S BOUNDARIES",
2026-12-13, and G122: a card that blinks only itself is no maker; your own until-leaves
exile is a delayed blink; a transformed return is no blink; an exile returned under your
control is removal) is built here: the links only say what the cards do. Each gap is one
commit. Proofs with the proof kit over every card the bulk holds (35,447), outputs in
`~/mtg/tuner-work/cause-graph/impact/blink-link-gaps/` (one `noneeds` dump per commit,
`verdict-*.txt`, `diff-*.txt` from `diffdump.py`; main's baseline `kit/baselines/dd208ce1…`,
main 40cf5d5c). Card texts are the repository's own lookups (`kit/card.sh`); rules are
`rules-lookup` on the 2026-06-19 rules file (`rules.txt`). Hand values are the number's own
pieces (`hand.py`: uses and `per_use`).

A leave link's `back` says whether the permanent comes back, and `impact(..., blinks=False)`
(the default, the removal number) does not count a blink as leaving: a self-exile read as no
blink was counted as your own creature leaving for good. So gap (i) moves the removal
number's own side; the "leaves the battlefield" pages read blinks (`blinks=True`) and see the
same links as before.

### Gap (i): a self-exile whose return names the card itself (cb1cd9f4)

Phase writes "Exile this creature. Return it to the battlefield …" with the card itself
(`SelfRef`) both times (Aetherling, Flickering Spirit, the Sagas' "Exile this Saga, then
return it to the battlefield …", transformed or "(front face up)") where "return it" elsewhere is a back-reference (Obzedat, Ghost
Council). `_comes_back` read only the back-reference. `reads.returns_what_it_took` is now the
one read, shared with `reads.removes_its_card`: a back-reference (`BLINK_RETURNS`), or the
same one-object reference the move named, from the zone the move put it in or from no stated
zone (CR 400.7: "An object that moves from one zone to another becomes a new object with no
memory of, or relation to, its previous existence"). Unearth ("Return this card from your
graveyard to the battlefield. … Exile it at the beginning of the next end step" — Dregscape
Zombie) returns from the graveyard before the exile and stays no blink: a first build without
the zone moved 57 unearth cards and was not kept (`diff-g1-wip.txt`).

A self-blink the card hands out is the holder's: `_comes_back` reads an ability with no unit
from its own definition's chain (Estrid's Invocation's granted upkeep trigger; Far Traveler's
"Commander creatures you own have 'At the beginning of your end step, exile up to one target
tapped creature you control, then return it …'", which main read with a link and `back ""`),
and a soulbond pair (phase's `SourceOrPaired`) holds it as a creature you control, the card's
own types on the holder's side (Deadeye Navigator, CR 702.95a: "for as long as both remain
creatures on the battlefield under your control"): one link, `yours`, `blink`.

Reached (`verdict-g1-wip2-vs-main.txt`; recounted by the review,
`review-blink-link-gaps/mine/A-link-moves.txt`): leave links on 70 cards, every one a
self-exile and return. 79 links on 69 cards go from `back ""` to `blink`: the 39 Saga links
(35 flip Sagas and the 4 Summon Sagas, each a chapter's), 22 activated self-blinks (21 of a
creature and Crystal Fragments's, an Equipment's), 5 on a cast, 3 on an enters, 3 at a step
(Kimoyo Beads's among them), 2 on a dies, 2 on a draw, Norin the Wary's attack trigger (its
other link is one of the 5 on a cast) and the 2 granted ones whose links stood (Estrid's
Invocation, Far Traveler); the 70th card is Deadeye Navigator, whose granted link is new.

The Saga links are two shapes, which the link itself does not tell apart (it carries no
"transformed" fact): the tree's `enter_transformed` is true on the 29 front-face Sagas'
returns ("Exile this Saga, then return it to the battlefield transformed under your
control." — Fable of the Mirror-Breaker) and on the creature fronts' (Elesh Norn's "Exile
Elesh Norn, then return it to the battlefield transformed"), and false on the 10 back-face
Sagas' that return "(front face up)" (The Argent Etchings's chapter III: "Exile this Saga,
then return it to the battlefield (front face up)."; Bahamut, Warden of Light; Shiva, Warden
of Ice; Phoenix, Warden of Fire; Esper Terra; The Great Synthesis; The True Scriptures; The
Great Work; The Grand Evolution; Fate Reforged), told apart only by the link's `back_face`.
The later maker view that takes transformed returns out (G122 (1)) needs both
(`returns-transformed.txt` in the review's folder). Lanes 0; the removal and wipe rows 0.
The removal number on your own side on 30 cards, theirs on none:

| card | main (limited / Brawl / Commander) | now | hand |
|---|---|---|---|
| Norin the Wary, Saltskitter | 1.0 / 1.0 / 1.0 (Saltskitter 0.9626 on limited) | 0 | the blink was the only counted link |
| Ajani, Nacatl Pariah | 1.7911 / 1.6526 / 1.9908 | 0.7911 / 0.6526 / 0.9908 | its other ability's 0.6759 uses x 1.4658 on Commander |
| Ghost Council of Orzhova | 1.0852 / 1.7614 / 1.6643 | 0.5426 / 0.8807 / 0.8322 | "{1}, Sacrifice a creature": uses 0.8807 / 0.8322 x one creature |
| Sol'Kanar the Tainted | 1.4052 / 1.5193 / 1.5796 | 0.6753 / 0.7195 / 0.7197 (main's again after fix round 1: the return is an opponent's) | its damage: 0.8599 uses x 0.8370 on Commander |
| Elesh Norn // The Argent Etchings | 0.8494 / 1.3039 / 1.4767 | 0.5189 / 0.6519 / 0.8560 | the Saga's destroy: 0.3643 uses x 2.3497 |

and to 0 on every board: Aethergeode Miner, Anurid Brushhopper, Argent Sphinx, Djinn of the
Fountain, Far Traveler, Fleeting Spirit, Flickering Spirit, Grist, Voracious Larva, Hikari,
Twilight Guardian, Liliana, Heretical Healer, Nezahal, Primal Tide, Nissa, Vastwood Seer,
Noctis, Heir Apparent, Ojutai Exemplars, Sheoldred // The True Scriptures, Stenn, Paranoid
Partisan, Tamiyo, Inquisitive Student, Urabrask (and MagicConsecrated Sphinx, legal nowhere,
and Phoenix of Iteration and Teysa of the Ghost Council, legal in Historic Brawl and
Competitive Brawl, not Commander); partly: Jin-Gitaxias
(1.4836 to 1.0063 on Commander: its Saga's bounce, 0.3880 uses x 2.5935), Vorinclex (0.9378
to 0.7455: its fight), Shorecrasher Elemental (Brawl 0.9813 to 0.8760). The transformed
returns are blink links like Kytheon's on main; whether one is served as a blink is the views'
slice (the owner's boundaries).

Held: Frenetic Sliver ("All Slivers have '{0}: … flip a coin. If you win the flip, exile this
permanent and return it …'": the shared effect walk drops a flip outcome that removes the card
itself as its own drawback, `reads.is_own_drawback`, which every lane reads; no link);
Cosmic Intervention ("If a permanent you control would be put into a graveyard from the
battlefield this turn, exile it instead. Return it …": a replacement, CR 614.1a, makes no
permanent leave, it changes where one that leaves goes, and phase writes the replaced object
as the card itself; no link shape holds it).

### Gap (ii): a return of the trigger's own object (c1e4dc94)

`reads.returns_what_it_took` reads the trigger's own object (`TriggeringSource`) as a
one-object reference (Gossip's Talent: "you may exile it, then return it"). No link moves:
a move of a trigger's own object is read only on the four events
`deaths._EVENTS_ON_THE_BATTLEFIELD` names. A trial build adding combat damage (`damage_kind`
`CombatOnly`; CR 510.2) and attacks (CR 508.1a) (`verdict-g2-trial-vs-g1.txt`) gave Gossip's
Talent, Jecht, Reluctant Guardian and Meandering Towershell their blink links and moved ten
cards that are no blink: self-bounces on your side (Cartographer's Hawk 0 to 0.9189 on
Commander, Leyline Phantom 0.8599, Bob, Reluctant HYDRA Agent 0.6417, Kaito, Dancing Shadow
0.6038, Startled Awake, Jeskai Infiltrator, Alrund, Circus of the Sun) and two removals into
the removal row on every board (Contempt 0.8027, Hixus, Prison Warden 0.5600 theirs), with
the DEATH L48 row's recount off by one. Not of this gap's shape: held for the coordinator.

### Gap (iii): no link at all

Meandering Towershell ("Whenever this creature attacks, exile it. Return it …") is gap (ii)'s
event read, held with it; Far Traveler is closed by gap (i); Kaya, Ghost Assassin ("[0]:
Exile Kaya or up to one target creature. Return that card …"): phase types the "Exile Kaya"
arm alone and no node holds the creature arm, held (her own blink link stands); The Best of
Both Worlds ("III — Exile the Borg assimilated with this Saga, then return it …"): phase
writes the exile's object as `Any` and chapter I's "Assimilate" unparsed, held.

### Gap (iv): the creatures that crewed a Vehicle are yours (ac374f2b)

Crew taps "other untapped creatures you control" (CR 702.122a), and only the Vehicle's
controller activates it (CR 602.2: "Only an object's controller … can activate its activated
ability"). `_your_creatures_by_what_they_did` reads phase's `CrewedThisTurn` of
`CrewedSource` as it reads saddle's. Two cards (`verdict-g4-vs-g2.txt`): Golden Argosy's blink
`either` to `yours` (no number); Getaway Car's bounce ("return up to one target creature that
crewed it this turn to its owner's hand") `either` to `yours`: theirs 0.4006 / 0.2920 / 0.7025
to 0, out of the removal row on every board (hand: no link takes an opposing creature); your
side unchanged.

### Gap (v): "any number of target" (670e5620)

Phase types "any number of target creatures" (and "any number of creatures you control",
chosen on resolution) as a `multi_target` range with no `max` (CR 601.2c: "If the spell has a
variable number of targets, the player announces how many targets they will choose");
`reads.effect_target_count` reads 1 and the link reach `one`. A count its controller chooses
is no sweep, so `reach` stays `one`; `DeathLink.any_number` (`reads.effect_takes_any_number`)
carries the count. Nothing reads it: the removal number does not count blinks, and a leaves
page reads a blink at `targets` 1. 34 cards carry it (8 blinks: Another Round, Brago, King
Eternal, Eerie Interlude, Morningtide's Light, Nahiri's Resolve, Semester's End, Silver Surfer,
Cosmic Voyager, Yorion, Sky Nomad; 3 until-leaves exiles; 6 destroys, Descent of the Dragons
among them; 16 other moves; Inversion Behemoth's shrink). Verdict (`verdict-g5-vs-g4.txt`):
no number moves; the link facts differ only by the new field.

### CR 400.7 (e1b00a84)

`_RETURN_TARGET_TAGS` and the removal and exile-removal walks cited CR 603.6e for a blink;
`rules-lookup --rule 603.6e` is "Some Auras have triggered abilities that trigger on the
enchanted permanent leaving the battlefield". The comments now cite CR 400.7.

### The simplify pass (4f694c29)

One read of an instruction's owner-wrapper `multi_target` range (`reads._owner_multi_target`,
behind `effect_targets_optional`, `effect_target_count` and `effect_takes_any_number`), the
crew check over the filter's properties once, the soulbond holder in two cases, `_comes_back`
taking `root` always. Its dump equals the gap (v) dump in every number, link fact and lane.
Left (the backlog): `lanes._shared._SELF_BLINK_RETURN_TAGS` repeats the tags of
`BLINK_RETURNS` and the one-object references (a lane file, not touched here).

### The proof

The full dump of 4f694c29 against main (`verdict-4f694c29-vs-main.txt`): numbers on 31 cards
(your own side on gap (i)'s 30, the opponents' side and the removal row on Getaway Car; no
wipe row; `movers-vs-main.txt`); link facts on 9,888 cards, every one by the new
`any_number` field alone save the 72 cards of gaps (i) and (iv) (`diffdump.py` with the field
dropped); lanes 0; the table scan 31 rows, every one ok. Need pages: 39 of 503 Commander and
2 of 342 Historic Brawl pages change in order (20 in values), none in its top 10 or top 25
(`topn.txt`, `topn-brawl.txt`). The changes are Deadeye Navigator on 39 Commander pages (its
first leave link: the kit computes pages only over cards with a link, so the blink-reading
"leaves the battlefield" pages gain it low down, places 998 to 4781 on 36 ranked pages and
412 to 450 on 3 alphabetical ones), Getaway Car on 36 and Golden Argosy on 2 (the review's
query, `review-blink-link-gaps/mine/H-three.txt`). On 34 of Getaway Car's
pages it shifts one place only because Deadeye Navigator entered above it; its own value
moves on the 2 "creatures that leaves" pages whose wait is on any side (Zenos yae Galvus,
Super Shredder), 0.7941 to 0.4778, its bounce now of your own creature (on Historic Brawl's
2 such pages 0.5221 to 0.3537). Golden Argosy on the same 2 Commander pages: 2.3868 to 0.8518
(place 475 to 3412); on Historic Brawl 0.9255 to 0.5417 (place 1058 to 2409). No ranked page changes its top 10 or top 25. The gap (i) self-blinks move no page: a leaves page
reads blinks (`blinks=True`) and counted their links before. No `legacy` row is deleted,
split or added. CI's checks the way CI sees the machine (`ci-4f694c29.txt`): ruff, format and
`ty` clean; mtg-utils 15,194 passed, 963 skipped, and every skill's suite passed. The standing
checks (`standing-checks-4f694c29.txt`, moved into the slice's folder): PASS (a/b 40 PASS, c
PASS).

### Fix round 1: a return under an opponent's control (2ac97667)

The review (`~/mtg/tuner-work/cause-graph/drafts/review-blink-link-gaps.md`) found Sol'Kanar
the Tainted ("• Exile Sol'Kanar, then return it to the battlefield under an opponent's
control.") read as a blink: phase types the mode's return as a plain `ChangeZone` to the
battlefield with no `enters_under`, so by CR 110.2a ("that object enters the battlefield
under that player's control unless the effect states otherwise") every read took it back to
its controller. Main already read Zuko, Conflicted ("• Exile Zuko, then return him to the
battlefield under an opponent's control.") the same way. The coordinator's G124: a
self-exile that returns under an opponent's control is no blink for its controller (G66's
test as G122 (3) states it: the permanent does not come back to them).

- **The row.** `misparsed_shapes` writes the return's `enters_under` as `Opponent`, the value
  phase types for "enters under the control of an opponent of your choice" (Xantcha, Sleeper
  Agent's replacement); phase writes no `ChangeZone` with another player's `enters_under`.
  Keyed on a mode (`mode_abilities`, its text the `modal.mode_descriptions` entry in the
  same place) exiling `SelfRef` whose next body returns what it took
  (`reads.returns_what_it_took`) with no `enters_under`, the mode's text read by the shared
  clause grammar (`clause_grammar.returns_to_an_opponent`). The structure alone takes four
  modes of the bulk; the description check leaves Ojutai Exemplars's and MagicConsecrated
  Sphinx's ("under its owner's control") and takes the two cards
  (`impact/blink-link-gaps/fix1-rowcensus.txt`; `fix1-census.txt`, `fix1-opp.txt`: no other
  card phase parses returns a card it exiled under an opponent's control).
  `test_self_exile_returned_to_an_opponent_canary` fails once phase writes the controller.
- **The read.** `reads.returns_what_it_took` takes the return's `enters_under` and refuses a
  return under an opponent's control (`OPPONENT_ACTOR_TAGS`): one read, for
  `deaths._comes_back` (the link's `back`) and `reads.removes_its_card` alike (the card's
  own trigger now removes it, `False` where it read `None`; `unit_repeats` was already
  `False`, each mode once a game).
- **What moved** (the full dump `fix1-2ac97667/`, `verdict-fix1-2ac97667-vs-4f694c29.txt`):
  the removal number on your own side on the two cards and nothing else; the link facts on
  the two cards' self-exile links, `back` `blink` to `""` and no other field; one lane key,
  Zuko's `permanent_etb|you|put` gone (the lane read the return's back-reference as another
  card put under your control; it is the card itself, under an opponent's: a page-only doer
  key, which opens no avenue); no need page, row answer or table row. Hand values (the
  number's own pieces, `hand.py`), limited / Brawl / Commander:

| card | main | slice | now | hand |
|---|---|---|---|---|
| Sol'Kanar the Tainted | 1.4052 / 1.5193 / 1.5796 | 0.6753 / 0.7195 / 0.7197 | 1.4052 / 1.5193 / 1.5796 | the damage mode 0.6753 / 0.7195 / 0.7197 plus the card leaving, one use 0.7298 / 0.7998 / 0.8599 x the card |
| Zuko, Conflicted | 0 / 0 / 0 | 0 / 0 / 0 | 0.5921 / 0.6880 / 0.6417 | one use x the card |

Each mode is chosen once a game ("choose one that hasn't been chosen": phase's
`NoRepeatThisGame`, read by `reads.unit_repeats`), so the self-exile counts once, in the
games that reach its turn; Zuko's trigger is at the first main phase, which its cast turn
has passed, so it goes off on the first turn after the card arrives while it is still out
(`impact.once_after`). Against main (`verdict-fix1-2ac97667-vs-main.txt`) the slice's
numbers now move on Getaway Car and on 30 cards' own side, Zuko among them and Sol'Kanar no
longer. Housemeld and Vindictive Triumph (an opponent's creature returned under YOUR
control, G122 (3), the views' slice) read as before: Housemeld's exile `back blink`, 0 on
either side (0.7381 / 0.7667 / 0.8416 with blinks); Vindictive Triumph's `back blink`
either side, its delayed exile of the returned permanent 0.7628 / 0.7915 / 0.8568 on your
side. Tests: the two cards' links and numbers, the read, the canary; each fails with its
fix removed (`fix1-mutations.txt`).

### The verification, the rebase and the scoring run (2026-12-14)

The fix round's independent verification (`~/mtg/tuner-work/cause-graph/drafts/verify-blink-link-gaps-fix1.md`):
merge, no text fix; the row rewrites only Sol'Kanar the Tainted and Zuko, Conflicted on a
walk of the whole bulk, and only those two cards' own side and Zuko's one lane key moved by
the round. The slice was rebased onto main 97d3f94c (one conflict, the backlog: both
entries kept). On the rebased code CI's checks pass (`ci-fc4b35b7.txt`: 15,217 passed,
every skill suite passed) and the merge-gate dump against that main's baseline reads as the
slice's own verdict did: your own side on 30 cards, Getaway Car's opponents' side and
removal-row answer, one lane key (Zuko, Conflicted), need pages 39 / 39 on Commander and
2 / 20 on Historic Brawl, no ranked page's top 10 or 25. Scoring run N164 (quick, against
N163 = main): no precon's swaps change.

