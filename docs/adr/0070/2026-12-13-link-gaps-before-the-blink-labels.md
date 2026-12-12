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
(`SelfRef`) both times (Aetherling, Flickering Spirit, the flip Sagas' "Exile this Saga, then
return it … transformed") where "return it" elsewhere is a back-reference (Obzedat, Ghost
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

Reached (`verdict-g1-wip2-vs-main.txt`): leave links on 70 cards (`back ""` to `blink`), every
one a self-exile and return: 35 flip Sagas and the 4 Summon Sagas, 22 activated creature
self-blinks, 5 on a cast, 3 on an enters, 2 on a dies, 2 on a draw, 2 at a step, Kimoyo Beads,
Crystal Fragments, and the three granted ones (Deadeye Navigator's link is new). Lanes 0; the
removal and wipe rows 0. The removal number on your own side on 30 cards, theirs on none:

| card | main (limited / Brawl / Commander) | now | hand |
|---|---|---|---|
| Norin the Wary, Saltskitter | 1.0 / 1.0 / 1.0 (Saltskitter 0.9626 on limited) | 0 | the blink was the only counted link |
| Ajani, Nacatl Pariah | 1.7911 / 1.6526 / 1.9908 | 0.7911 / 0.6526 / 0.9908 | its other ability's 0.6759 uses x 1.4658 on Commander |
| Ghost Council of Orzhova | 1.0852 / 1.7614 / 1.6643 | 0.5426 / 0.8807 / 0.8322 | "{1}, Sacrifice a creature": uses 0.8807 / 0.8322 x one creature |
| Sol'Kanar the Tainted | 1.4052 / 1.5193 / 1.5796 | 0.6753 / 0.7195 / 0.7197 | its damage: 0.8599 uses x 0.8370 on Commander |
| Elesh Norn // The Argent Etchings | 0.8494 / 1.3039 / 1.4767 | 0.5189 / 0.6519 / 0.8560 | the Saga's destroy: 0.3643 uses x 2.3497 |

and to 0 on every board: Aethergeode Miner, Anurid Brushhopper, Argent Sphinx, Djinn of the
Fountain, Far Traveler, Fleeting Spirit, Flickering Spirit, Grist, Voracious Larva, Hikari,
Twilight Guardian, Liliana, Heretical Healer, Nezahal, Primal Tide, Nissa, Vastwood Seer,
Noctis, Heir Apparent, Ojutai Exemplars, Sheoldred // The True Scriptures, Stenn, Paranoid
Partisan, Tamiyo, Inquisitive Student, Urabrask (and MagicConsecrated Sphinx, Phoenix of
Iteration, Teysa of the Ghost Council, legal in no Commander format); partly: Jin-Gitaxias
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
"leaves the battlefield" pages gain it low down), Getaway Car on 36 (its bounce now of your
own creature) and Golden Argosy on 2. The gap (i) self-blinks move no page: a leaves page
reads blinks (`blinks=True`) and counted their links before. No `legacy` row is deleted,
split or added. CI's checks the way CI sees the machine (`ci-4f694c29.txt`): ruff, format and
`ty` clean; mtg-utils 15,194 passed, 963 skipped, and every skill's suite passed. The standing
checks (`standing-checks-4f694c29.txt`, moved into the slice's folder): PASS (a/b 40 PASS, c
PASS).
