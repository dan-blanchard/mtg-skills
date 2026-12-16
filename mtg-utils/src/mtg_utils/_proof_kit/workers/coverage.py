"""THE COVERAGE ROWS: one row per ABILITY UNIT of every card the bulk's ``by_name`` holds
(one per oracle_id, the cards and order of ``facts.py``), with the links each family
builds FROM THAT UNIT'S OWN instructions and each link's number on the Brawl board. A
readout (``proof-kit coverage``, ``_proof_kit/coverage.py``): it gates nothing, and the
verdict does not compare it. One JSON line per card, so two trees compare line by line:

    {"name": ..., "land": bool, "trees": int, "units": [UNIT, ...],
     "keywords": [{"face", "keyword", "dup", "links": [LINK, ...]}, ...],
     "unplaced": [LINK, ...], "conditions_unplaced": int,
     "casting_options": [[face, kind], ...] (phase's other ways to cast a face that no
     keyword names: an alternative cost, a free cast, a flash permission),
     "errors": {family: str}}

AN ABILITY UNIT is one ``AbilityUnit`` of a ``ConceptTree`` (``trees_for``): one entry of
phase's ``abilities`` (a spell's own instructions, or one mode of a modal spell; an
activated ability), ``triggers``, ``static_abilities`` or ``replacements``, or a
keyword's own effect payload (``origin`` ``keyword``). Its key is ``<tree name>|<index
in tree.units>``, the key the card-draw, life, countering and enters links carry as
``unit``. A made token's own tree is no ability of the card (``is_face`` false); its
links go to the face unit that makes the token. A printed keyword
(``ConceptTree.card_keywords``) is one more ability of its face, unless a unit phase
built for it carries it (the kit decides that from ``cr``; ``_proof_kit/coverage.py``).

UNIT = {"face", "tree", "unit", "is_face", "origin", "kind", "event" (a trigger's
derived event), "mode" (a static's or trigger's mode, a replacement's mode),
"repl_event" (a replacement's event), "ability" (``deaths.ability_key``), "zone" (an
activated ability's zone), "types" / "subtypes" (its face's card types and subtypes),
"counters" (the counter kind of each ``PutCounter`` effect), "effects" / "statics" / "costs" (the role nodes' phase tags,
in order), "deep" (every typed tag under the unit), "affected" (a static's affected
filter's tag), "moves" ([origin, destination, target tag] of each ``ChangeZone``
effect), "cr" (phase's "CR 702.Nx" marker of a unit it built for a keyword, the rule
number only; "" for none), "built" (the unit has no description: phase built it),
"parked" ([name, description] of each ``Unimplemented`` node), "conditions" (phase's
``unparsed_condition`` warnings placed on the unit: the warning's description holds the
unit's own description, both phase's strings), "waits" ([event, whose] of
``deaths.unit_death_waits`` and ``unit_leave_waits``), "links": [LINK, ...]}

LINK = {"family", "side" (the removal number's side, else null), "verb", "role"
("cost" where the link reads a payment of the ability: a leave link's ``role`` "cost",
a life link's payment ``surface``; else "effect", or a leave link's "static"), "value" (the family's number for the
link on the Brawl board, null where the family has no number or does not count the
link), "state" ("sized": a number not 0; "unsized": 0 or not counted; "no number": the
family has none yet), "why" (an unsized link's word: "not counted", "0", or the family's
own status word), "once" (the first count-once word, ``unpriced``), "input" (measured /
carried / stated: the worst input the family's own note says the number read; "" where
the family notes none or has no per-link status), and for a sized link of a family that
words them (the enters family's) "inputs": each input with its own status, the worst
first ("stated: the delivered share (0.95, the owner's G6); the supply measured on
limited, carried elsewhere")}

THE REGISTRY (``FAMILIES``): one row a family: its link function (the card's built
links, per side where the number is read per side), its counted links and number
function (or none), its status reader (the input notes, or none), its unit reader (the
key a link names its unit by) and its role reader. A new family is one row.

    (the kit's runner: _proof_kit.dump.run_worker) coverage.py <out.jsonl.gz> [name=<card> ...]
"""

from __future__ import annotations

if __name__ == "__main__":
    import _kit_guard  # the kit's own guard, beside this script (never the target's)

    _kit_guard.check()  # before any import of mtg_utils: refuses an unsafe cache

import gzip
import json
import re
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, fields, replace

import mtg_utils
from mtg_utils._analysis.links import bodies as bl
from mtg_utils._analysis.links import countering as co
from mtg_utils._analysis.links import deaths
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import enters as en
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import life as li
from mtg_utils._analysis.links import life_impact as lim
from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.trees import phase_face_names, phase_records_for, trees_for

BOARD = im.BOARDS["brawl"]  # the census's board (its choice K2)
# a life payment as a cost of the ability (``LifeLink.surface``): an activation cost, an
# additional or alternative cost, a keyword's cost. "resolution" / "unless" / "static"
# are paid as the ability does its work.
LIFE_COST_SURFACES = frozenset({"activation", "additional", "alternative", "keyword"})
CR_MARK = re.compile(r"^CR (702\.\d+[a-z]?)")
RANK = {"stated": 3, "carried": 2, "measured": 1}


@dataclass(frozen=True)
class Family:
    """One family's row: how its links are built, counted, numbered and placed."""

    name: str
    #: the card's built links (``side`` is ``None`` for a family with no sides)
    built: Callable[[dict, str | None], Sequence[object]]
    #: the subset its number counts, in the built order; ``None``: no number yet
    counted: Callable[[dict, str | None], Sequence[object]] | None = None
    #: the number of one counted link: (card, link, side, note) -> float
    value: Callable[[dict, object, str | None, Callable[[str], None]], float] | None = (
        None
    )
    #: an input's status for a link: (input name, link) -> measured / carried / stated
    status: Callable[[str, object], str] | None = None
    #: the family's own word for a link it counts at 0 (``""`` for none)
    why: Callable[[object], str] | None = None
    #: the unit key a link names: "<face>|<index>", "<face>|kw:<keyword>", or ""
    unit: Callable[[object], str] = lambda link: str(getattr(link, "unit", "") or "")
    #: "effect", or "cost" for a link that reads a payment of its ability
    role: Callable[[object], str] = lambda _link: "effect"
    #: the sides its number reads (the removal number's two)
    sides: tuple[str | None, ...] = (None,)
    #: a sized link's inputs in words, each with its own status (the row's
    #: ``inputs``): (card, link) -> str; ``None`` for a family with none
    note: Callable[[dict, object], str] | None = None


def _leave_unit(link) -> str:
    if link.unit_index >= 0:
        return f"{link.card}|{link.unit_index}"
    return _kw_key(link.ability)


def _kw_key(ability: str) -> str:
    face, _, rest = (ability or "").partition("|")
    return f"{face}|{rest}" if rest.startswith("kw:") else ""


#: A mana link whose 0 is the mana number's definition, not an unsized reading: the
#: mana number counts mana BEYOND the land drops (``mana_impact``: a land's own
#: mana is what it adds past the one mana its land drop gives), so a land's own
#: plain mana reads 0 by design. The family exposes no status for it
#: (``mana_impact._land_drop`` is private): told by the link's own facts, a
#: ``mana`` link of a face that is a land (``land_source``), not a back face
#: reached by transforming; and a fetch land (the coordinator's G185): a ``land``
#: link of a land face whose same use gives up a land (``lands_lost`` at least 1),
#: the land found standing for the land given up ("less any land the same use gives
#: up, so a fetch land is nothing"). Either only where its number reads 0: a search
#: that nets a land beyond the drop is sized, as any link.
LAND_DROP = "the land drop: zero by the mana number's definition"


def _land_drop(link) -> bool:
    if not link.land_source or link.back_face:
        return False
    return link.kind == "mana" or (link.kind == "land" and link.lands_lost >= 1)


#: A land's own tapped entry (``mana.TAPPED_ENTRY``, the price of one mana less than
#: its land drop on the turn it is played: ADR-0070's amendment "the price of a land
#: entering tapped"); a target older than its merge has none.
TAPPED_ENTRY = "tapped_entry"


def _mana_value(card, link, _side, note) -> float:
    """The mana number's reading of one link; a land's tapped entry notes its
    input's status (``mana_impact.tapped_entry_status``: the price measured on
    limited and carried to Brawl, the chance measured, carried, stated or a
    rule's)."""
    if link.kind == TAPPED_ENTRY:
        note(mi.tapped_entry_status(link, card, BOARD))
    return abs(mi.link_mana(link, card, BOARD))


def _mana_why(link) -> str:
    """A mana link's word where its number reads 0: the land drop (a land's own
    mana), or a tapped entry's own word (a shock land's: the owner's question 4;
    a land a card's own text takes a land with as it enters: slice A4's)."""
    if _land_drop(link):
        return LAND_DROP
    if link.kind == TAPPED_ENTRY and link.unpriced:
        return str(link.unpriced[0])
    return ""


def _draw_value(card, link, _side, note) -> float:
    got = di.link_draws(link, card, BOARD, note=note)
    return max(abs(got.worth), got.gained)


def _life_value(card, link, _side, note) -> float:
    return max(abs(x) for x in lim.link_moved(link, card, BOARD, note=note))


FAMILIES: tuple[Family, ...] = (
    Family(
        "leave",
        built=lambda card, side: deaths.card_leave_links(card, im.side_share(side)),
        counted=lambda card, side: im.counted_links(card, share=im.side_share(side)),
        value=lambda card, link, side, _note: abs(
            im.card_link_impact(card, link, BOARD, side)
        ),
        unit=_leave_unit,
        role=lambda link: link.role,
        sides=("theirs", "yours"),
    ),
    Family(
        "draw",
        built=lambda card, _side: di.card_draw_links(card),
        counted=lambda card, _side: di.counted_links(card),
        value=_draw_value,
        status=lambda name, link: di.input_status(name, BOARD, link),
        unit=lambda link: link.unit or _kw_key(link.ability),
    ),
    Family(
        "mana",
        built=lambda card, _side: mi.card_mana_links(card),
        counted=lambda card, _side: mi.counted_links(card),
        value=_mana_value,
        # a noted name is the input's own status (a land's tapped entry only)
        status=lambda name, _link: name,
        why=_mana_why,
        unit=lambda _link: "",  # no unit: placed by its ability key (``_mana_units``)
    ),
    Family(
        "body",
        built=lambda card, _side: bl.card_body_links(card),
        counted=lambda card, _side: im.arms_held(
            list(bl.card_body_links(card)), bl.body_arms_read(card)
        ),
        value=lambda card, link, _side, _note: abs(im.body_worth(card, link, BOARD)),
        unit=lambda _link: (
            ""
        ),  # no unit: placed by the units' token walk (``_body_units``)
    ),
    Family(
        "life",
        built=lambda card, _side: li.card_life_links(card),
        counted=lambda card, _side: lim.counted_links(card),
        value=_life_value,
        status=lambda name, link: lim.input_status(name, BOARD, link),
        why=lim.link_status,
        unit=lambda link: link.unit or _kw_key(link.ability),
        role=lambda link: "cost" if link.surface in LIFE_COST_SURFACES else "effect",
    ),
    Family(
        "countering",
        built=lambda card, _side: co.card_countering_links(card),
        unit=lambda link: link.unit or _kw_key(link.ability),
    ),
    Family(
        "enters",
        built=lambda card, _side: en.card_enter_links(card),
        unit=lambda link: link.unit or _kw_key(link.ability),
    ),
)

#: CARD NUMBERS: a family whose number reads the card as a whole, not a link of a
#: unit: one row a family, ``read(card)`` -> the card's ``body``-like record or None.
#: The creature body (``body_presence.presence``, main b1e81d10): a creature card's
#: printed body has no ability unit of its own, so the card row carries it as
#: ``body`` (its face, its number on the Brawl board, its status: measured /
#: carried / unread, its kind, why it is unread, its marks, and whether the kind
#: reads flying or reach), and the kit makes it one row of kind "body".
CARD_FAMILIES: tuple[tuple[str, Callable[[dict], dict | None]], ...] = ()


def _body(card: dict) -> dict | None:
    got = bp.presence(card, BOARD, "yours")
    if got.unread == bp.NOT_A_CREATURE:
        return None
    body = bp.card_body(card)
    face = str(card.get("name") or "").split(" // ")[0]
    return {
        "face": face,
        "value": got.value,
        "status": got.status,
        "kind": got.kind or "",
        "unread": got.unread,
        "marks": list(got.marks),
        "flying": bool(body.flying),
        "reach": bool(body.reach),
        **_body_keywords(card, body, got),
    }


#: The input status of a measured keyword's rent that stands on a "no rate offered"
#: band cell (its cautious end, the owner's decision 2): stated.
_STATED = "stated"


def _body_keywords(card: dict, body, got) -> dict:
    """The printed keywords the body number prices (body slice 2,
    ``body_presence.keyword_columns``, the number's own set: never retyped here)
    with each one's input: stated where a turn the copy can be out reads a stated
    cell (the cautious end), else the body's own status (measured, or carried off
    the board it was measured on); printed haste priced by its arrival-turn attack
    (body slice 4, ``body_presence.arrival_attack``), with the attack's own status
    (body slice 4b: measured on limited, carried elsewhere, stated for menace; 4c:
    carried rates on the board's own arrival); and
    the printed
    keywords it knows and does not read, each with its reason word: a haste that
    attack prices at 0 or leaves unread (the rule's word; a target older than
    slice 4, the measured rate's), every one of them on a body it leaves unread
    (the body's reason). A keyword a card only
    names reads as printed (phase's keyword list is the record's; the tree cannot
    tell them apart: the body slice 2 amendment's stop). A target older than body
    slice 2 gives neither."""
    if not hasattr(bp, "keyword_columns"):
        return {}
    # the measured columns the number leaves unread (haste: the owner's decision 1),
    # each named in the inputs file as the printed keyword it measures
    columns = set(bp.body_presence_input()["keywords"]["yours"])
    unread = columns - set(bp.KEYWORD_COLUMNS.values())
    printed = [
        k for k in sorted(body.keywords) if k in bp.KEYWORD_COLUMNS or k in unread
    ]
    # haste's arrival-turn attack (body slice 4): a priced attack covers the
    # keyword (its input the attack's own status), one priced at 0 by a rule
    # keeps that rule's word
    attack = bp.arrival_attack(card, BOARD) if hasattr(bp, "arrival_attack") else None
    if got.unread or got.status == "unread":
        word = f"{PRESENCE}: {got.unread or '0'}"
        # a body unread only because it sacrifices itself still makes its
        # arrival-turn attack (the fix round's G190): its haste row is covered
        # by that attack, the body and its other keywords stay unread
        arrival = (
            {k: attack.status for k in printed if k == bp.HASTE}
            if attack is not None and attack.life > 0
            else {}
        )
        reasons = {k: word for k in printed if k not in arrival}
        # one whose attack its own sacrifice comes before or with (body slice
        # 4b: champion's, one on its own attack) says so on its haste row
        if attack is not None and attack.reason and attack.reason != got.unread:
            reasons.update(
                {
                    k: f"{PRESENCE}: haste: {attack.reason}"
                    for k in reasons
                    if k == bp.HASTE
                }
            )
        return {"keywords": {}, "keyword_reasons": reasons, "arrival": arrival}
    reasons = {k: f"{PRESENCE}: {bp.HASTE_MARK}" for k in printed if k in unread}
    haste: dict[str, str] = {}
    if attack is not None:
        for k in [k for k in printed if k == bp.HASTE]:
            if attack.life > 0:
                haste[k] = attack.status
                reasons.pop(k, None)
            elif attack.reason:
                reasons[k] = f"{PRESENCE}: haste: {attack.reason}"
    read = set(bp.keyword_columns(body))
    turns = [t for t, w in bp.weights(card, bp.read_on(BOARD)) if w > 0]
    inputs = {}
    for keyword in printed:
        column = bp.KEYWORD_COLUMNS.get(keyword)
        if column not in read:
            continue
        stated = any(bp.keyword_status("yours", column, t) == _STATED for t in turns)
        inputs[keyword] = _STATED if stated else got.status
    return {"keywords": {**inputs, **haste}, "keyword_reasons": reasons}


#: The presence family's name in a reason word (the classifier's ``PRESENCE``).
PRESENCE = "presence"


try:  # a family a target tree older than its merge does not have (main b1e81d10)
    from mtg_utils._analysis.links import body_presence as bp
except ImportError:  # pragma: no cover - an older target
    pass
else:
    CARD_FAMILIES += (("body", _body),)

#: The cost number's statuses a part's input can have (``cost_impact.Part``).
COST_STATUSES = frozenset({"measured", "carried", "stated"})


def _cost_value(card, link, _side, note) -> float:
    """The cost number's reading of one link (``cost_impact.link_parts``): the
    largest of its parts in mana, each sized part's status noted (the part's own
    ``Part.status``: measured on limited for a measured kind of spell, yours or
    the opponents' (``data/own_cast_rates.json``), carried on Brawl and Commander
    and for a colour's no-deck stand-in, stated for a narrowing no kind measures,
    read on the carried cast-trigger groups).
    A part it leaves at 0 (its own arrival, an ability's cost, an opponent's
    part, a counted amount) gives its word by ``cost_impact.link_status``."""
    parts = ci.link_parts(card, link, BOARD)
    for _name, part in parts:
        if part.status in COST_STATUSES and part.value:
            note(part.status)
    return max((abs(part.value) for _name, part in parts), default=0.0)


try:  # a family a target tree older than its merge does not have (main 33fbdbc9)
    from mtg_utils._analysis.links import cost_changes as cc
except ImportError:  # pragma: no cover - an older target
    pass
else:
    try:  # its number (the cost-change number), on a target that has it
        from mtg_utils._analysis.links import cost_impact as ci
    except ImportError:  # pragma: no cover - an older target
        FAMILIES += (
            Family(
                "cost",
                built=lambda card, _side: cc.card_cost_links(card),
                unit=lambda link: link.unit or _kw_key(link.ability),
            ),
        )
    else:
        FAMILIES += (
            Family(
                "cost",
                built=lambda card, _side: cc.card_cost_links(card),
                # every link is read: a card's own discount at 0 with its word,
                # "its own arrival", and where that arrival is read
                # (``links.cast_turn``, ``commander_cost``) or "unpriced"
                counted=lambda card, _side: cc.card_cost_links(card),
                value=_cost_value,
                # a noted name is the part's own status
                status=lambda name, _link: name,
                why=ci.link_status,
                unit=lambda link: link.unit or _kw_key(link.ability),
            ),
        )

try:  # a family a target tree older than its merge does not have (main d07f5675)
    from mtg_utils._analysis.links import graveyard_impact as gi
    from mtg_utils._analysis.links import graveyard_moves as gm
except ImportError:  # pragma: no cover - an older target
    pass
else:
    FAMILIES += (
        Family(
            "graveyard",
            built=lambda card, _side: gm.card_graveyard_links(card),
            counted=lambda card, _side: gi.counted_links(card),
            # the cards moved (theirs, yours); the one input it reads is the
            # graveyard's, measured for yours and carried for an opponent's
            # (``graveyard_impact.input_status``, the source of
            # ``GraveyardMoved.status``)
            value=lambda card, link, _side, note: (
                note("graveyard"),
                max(abs(x) for x in gi.link_moved(link, card, BOARD)),
            )[1],
            status=lambda _name, link: gi.input_status(link),
            unit=lambda link: link.unit or _kw_key(link.ability),
        ),
    )


try:  # a number a target tree older than its merge does not have (the counter C1;
    # its own name: ``ci`` is the cost number's)
    from mtg_utils._analysis.links import counter_impact as cn
except ImportError:  # pragma: no cover - an older target
    pass
else:
    #: the counter number's curve statuses as the kit's input ranks
    _COUNTER_INPUT = {cn.MEASURED_OWN: "measured", cn.CARRIED: "carried"}

    def _counter_value(card, link, _side, note) -> float:
        # the MEASURED stops (the number's term; the inferred term is a part
        # apart, never this row's value); its input the curve's status
        got = cn.link_measured(card, link, BOARD)
        if got.value:
            note(_COUNTER_INPUT.get(got.status, "stated"))
        return got.value

    FAMILIES = tuple(
        replace(
            fam,
            # every link is counted, each read 0 with its word where the
            # number does not size it (on the Brawl board, every one in C1:
            # "unsized: lifted boards wait on slice C2")
            counted=lambda card, _side: co.card_countering_links(card),
            value=_counter_value,
            status=lambda name, _link: name,
            why=lambda link: cn.link_word_alone(link, BOARD),
        )
        if fam.name == "countering"
        else fam
        for fam in FAMILIES
    )


try:  # a number a target tree older than its merge does not have (the arrivals A1)
    from mtg_utils._analysis.links import arrivals_impact as ar
except ImportError:  # pragma: no cover - an older target
    pass
else:

    def _arrivals_inputs(card, link) -> str:
        # the part read's inputs, each with its own status, the worst first:
        # "stated: the delivered share (0.95, the owner's G6); the supply
        # measured on limited, carried elsewhere"
        got = ar.link_arrivals(link, card, BOARD)
        return ar.input_line(got.presence_inputs if got.events.presence else got.inputs)

    def _arrivals_value(card, link, _side, note) -> float:
        # the presence where it has one (points), else the largest event part
        # (cards); its input the status of the part read (the supply's on the
        # Brawl board: carried; the presence's: stated, the kind mix read low)
        got = ar.link_arrivals(link, card, BOARD)
        if got.events.presence:
            note(got.presence_status)
            return got.events.presence
        value = max(got.events[:-1], default=0.0)
        if value:
            note(got.status)
        return value

    FAMILIES = tuple(
        replace(
            fam,
            # every link is counted, each read 0 with its word where the number
            # does not size it (slice A1 sizes one-shot reanimation and
            # each-player puts from a graveyard)
            counted=lambda card, _side: en.card_enter_links(card),
            value=_arrivals_value,
            status=lambda name, _link: name,
            why=ar.link_word,
            note=_arrivals_inputs,
        )
        if fam.name == "enters"
        else fam
        for fam in FAMILIES
    )


try:  # a number a target tree older than its merge does not have (the count of
    # noncreature removals, slice A1)
    from mtg_utils._analysis.links import noncreature_impact as nc
except ImportError:  # pragma: no cover - an older target
    pass
else:

    def _leave_counted(card, side):
        """The removal number's counted links and, beside them, the leave links
        it does not count (``creature`` false) that the count of noncreature
        removals sizes (``noncreature_impact.counted_links``), in the built
        order; the rest keep "not counted"."""
        share = im.side_share(side)
        built = list(deaths.card_leave_links(card, share))
        removal = im.counted_links(card, share=share)
        mine = nc.counted_links(card, side)
        placed = dict(zip(positions(removal, built), removal, strict=True))
        placed.update(zip(positions(mine, built), mine, strict=True))
        return [placed[i] for i in sorted(placed)]

    def _leave_value(card, link, side, note) -> float:
        # a link the removal number counts keeps its reading; any other is the
        # count of noncreature removals' (events, every kind and the artifact
        # or enchantment creatures added), its input the part's status
        if link.creature:
            return abs(im.card_link_impact(card, link, BOARD, side))
        got = nc.link_removed(card, link, BOARD, side)
        if got.status:
            note(got.status)
        return got.kinds.total + got.creatures.total

    FAMILIES = tuple(
        replace(
            fam,
            counted=_leave_counted,
            value=_leave_value,
            status=lambda name, _link: name,
            why=lambda link: "" if link.creature else nc.zero_word(link, BOARD),
        )
        if fam.name == "leave"
        else fam
        for fam in FAMILIES
    )


def positions(counted, built) -> list[int]:
    """Each counted link's position in the list it was counted from (``linkvals.py``'s
    reading: as itself, as an equal, or as equal but for ``branch``)."""
    out, j = [], 0
    for link in counted:
        while j < len(built) and not (
            built[j] is link
            or built[j] == link
            or (
                "branch" in {f.name for f in fields(built[j])}
                and replace(built[j], branch=link.branch) == link
            )
        ):
            j += 1
        if j == len(built):
            raise LookupError("a counted link not in the built list")
        out.append(j)
        j += 1
    return out


def link_rows(fam: Family, card: dict) -> list[tuple[object, dict]]:
    """Every built link of ``fam`` with its record (no unit yet)."""
    out = []
    for side in fam.sides:
        built = list(fam.built(card, side))
        counted = {}
        if fam.counted is not None:
            got = list(fam.counted(card, side))
            # a family that counts every link, each read again (the life number's
            # ``counted_links``: a link held at once a round), keeps the built order
            where = range(len(got)) if len(got) == len(built) else positions(got, built)
            counted = dict(zip(where, got, strict=True))
        for i, link in enumerate(built):
            row = {
                "family": fam.name,
                "side": side,
                "verb": str(getattr(link, "verb", "") or ""),
                "role": fam.role(link),
                "value": None,
                "state": "no number",
                "why": "",
                "once": next(iter(getattr(link, "unpriced", ()) or ()), ""),
                "input": "",
            }
            if fam.value is not None:
                if i not in counted:
                    row.update(state="unsized", why="not counted")
                else:
                    noted: list[str] = []
                    value = fam.value(card, counted[i], side, noted.append)
                    own = fam.why(counted[i]) if fam.why is not None else ""
                    row["value"] = value
                    if value:
                        row["state"] = "sized"
                        if fam.note is not None:
                            row["inputs"] = fam.note(card, counted[i])
                    else:
                        row.update(state="unsized", why=own or "0")
                    if fam.status is not None and noted:
                        got_status = [fam.status(n, counted[i]) for n in noted]
                        row["input"] = max(
                            got_status, key=lambda s: RANK.get(s, 0), default=""
                        )
            out.append((link, row))
    return out


def mode_name(m) -> str:
    if m is None:
        return ""
    if isinstance(m, str):
        return m
    key = getattr(m, "key", None)
    if key:
        return str(key)
    return str(tag_of(m) or type(m).__name__)


def unit_row(tree, ti: int, idx: int, unit, *, is_face: bool) -> dict:
    node = unit.node
    desc = str(getattr(node, "description", "") or "")
    mark = CR_MARK.match(desc)
    aff = getattr(node, "affected", None)
    moves = []
    for c in unit.effects:
        if tag_of(c.node) == "ChangeZone":
            moves.append(
                [
                    str(getattr(c.node, "origin", None) or ""),
                    str(getattr(c.node, "destination", None) or ""),
                    str(tag_of(getattr(c.node, "target", None)) or ""),
                ]
            )
    return {
        "face": tree.name,
        "tree": ti,
        "unit": idx,
        "is_face": is_face,
        "origin": unit.origin,
        "kind": unit.kind or "",
        "event": unit.trigger_event or "",
        "mode": mode_name(getattr(node, "mode", None)),
        "repl_event": mode_name(getattr(node, "event", None))
        if unit.origin == "replacement"
        else "",
        "ability": deaths.ability_key(tree, idx, unit),
        "zone": str(getattr(node, "activation_zone", "") or ""),
        "effects": [tag_of(c.node) or "" for c in unit.effects],
        "statics": [tag_of(c.node) or "" for c in unit.statics],
        "costs": [tag_of(c.node) or "" for c in unit.costs],
        "deep": sorted({t for n in unit.iter_typed() if (t := tag_of(n))}),
        "affected": str(tag_of(aff) or "") if aff is not None else "",
        "types": list(tree.card_types),
        "subtypes": list(tree.card_subtypes),
        "counters": [
            str(getattr(c.node, "counter_type", "") or "")
            for c in unit.effects
            if tag_of(c.node) == "PutCounter"
        ],
        "moves": moves,
        "cr": mark.group(1) if mark else "",
        "built": not desc,
        "parked": [
            [
                str(getattr(n, "name", "") or ""),
                str(getattr(n, "description", "") or "")[:120],
            ]
            for n in unit.iter_typed()
            if tag_of(n) == "Unimplemented"
        ],
        "conditions": 0,
        "waits": [
            [w.event, w.whose]
            for w in (
                *deaths.unit_death_waits(tree, unit),
                *deaths.unit_leave_waits(tree, unit),
            )
        ],
        "links": [],
        "_desc": desc,
    }


def _mana_units(rows_by_key: dict[str, dict], units: list[dict], link, row) -> str:
    """A mana link names no unit, only its ability key, which several units of a face
    share (every {T} ability keys ``tap``): the key's units, those typing the link's
    verb first, taken in order as their links come (``mana._tree_links`` builds them
    unit by unit)."""
    ability = str(link.ability or "")
    kw = _kw_key(ability)
    if kw:
        return kw
    face, _, key = ability.partition("|")
    key = key.removeprefix("alt:")
    mine = [u for u in units if u["ability"] == f"{face}|{key}"]
    if not mine:
        return ""
    typed = [u for u in mine if row["verb"] and row["verb"] in u["deep"]] or mine
    seen = rows_by_key.setdefault(f"{ability}/{row['verb']}", {"n": -1})
    seen["n"] += 1
    u = typed[min(seen["n"], len(typed) - 1)]
    return f"{u['face']}|{u['unit']}"


def _guarded(read, card: dict, errors: dict[str, str], name: str):
    try:
        return read(card)
    except Exception as exc:  # noqa: BLE001
        errors[name] = f"ERR {type(exc).__name__}: {str(exc)[:160]}"
        return None


def card_row(card: dict) -> dict:
    oid = str(card.get("oracle_id") or "")
    trees = trees_for(dict(card))
    faces = {x.lower() for x in phase_face_names(oid)}
    units: list[dict] = []
    body_slots: list[str] = []  # the unit of each body link, in the built order
    keywords: list[dict] = []
    for ti, tree in enumerate(trees):
        is_face = tree.name.lower() in faces or (not faces and ti == 0)
        seen_kw: set[str] = set()
        for idx, unit in enumerate(tree.units):
            units.append(unit_row(tree, ti, idx, unit, is_face=is_face))
            body_slots += [f"{tree.name}|{idx}"] * sum(
                1
                for _c, node in deaths.instructions(unit.effects)
                if deaths.makes_creature_tokens(tree, unit, node)
            )
        if is_face:
            for kw in tree.card_keywords:
                norm = re.sub(r"[^a-z]", "", kw.lower())
                # phase can list a keyword twice ("Escape" and "escape"): the second
                # is marked, its links go to the first
                keywords.append(
                    {
                        "face": tree.name,
                        "keyword": kw,
                        "dup": norm in seen_kw,
                        "links": [],
                    }
                )
                seen_kw.add(norm)
    by_key = {f"{u['face']}|{u['unit']}": u for u in units}
    face_trees = sum(
        1
        for i, t in enumerate(trees)
        if t.name.lower() in faces or (not faces and i == 0)
    )
    # a made token's links go to the face unit that makes it (the census's U4)
    maker = next(
        (
            u
            for u in units
            if u["is_face"] and {"Token", "CopyTokenOf"} & set(u["deep"])
        ),
        None,
    )
    errors: dict[str, str] = {}
    unplaced: list[dict] = []
    mana_seen: dict[str, dict] = {}
    for fam in FAMILIES:
        try:
            pairs = link_rows(fam, card)
        except LookupError as exc:
            errors[fam.name] = f"LOOSE {type(exc).__name__}: {exc}"[:200]
            continue
        except Exception as exc:  # noqa: BLE001
            errors[fam.name] = f"ERR {type(exc).__name__}: {str(exc)[:160]}"
            continue
        built_n = 0
        for link, row in pairs:
            if fam.name == "body":
                key = body_slots[built_n] if built_n < len(body_slots) else ""
                built_n += 1
                if built_n == len(pairs) and len(pairs) != len(body_slots):
                    errors["body"] = (
                        f"UNALIGNED {len(pairs)} links, {len(body_slots)} slots"
                    )
            elif fam.name == "mana":
                key = _mana_units(mana_seen, units, link, row)
            else:
                key = fam.unit(link)
            face, _, rest = key.partition("|")
            if rest.startswith("kw:"):
                name = re.sub(r"[^a-z]", "", rest[3:].lower())
                hit = next(
                    (
                        k
                        for k in keywords
                        if k["face"] == face
                        and not k["dup"]
                        and re.sub(r"[^a-z]", "", k["keyword"].lower()) == name
                    ),
                    None,
                )
                if hit is not None:
                    hit["links"].append(row)
                    continue
                unplaced.append({**row, "key": key})
                continue
            u = by_key.get(key)
            if u is not None and not u["is_face"]:
                u = maker
            if u is None:
                unplaced.append({**row, "key": key})
                continue
            u["links"].append(row)
    unplaced_conditions = 0
    casting: list[list[str]] = []  # an other way to cast a face that no keyword names
    for rec in phase_records_for(oid):
        rec_name = str(rec.get("name") or "")
        if rec_name.lower() in faces or not faces:
            for opt in rec.get("casting_options") or ():
                if isinstance(opt, dict):
                    casting.append([rec_name, str(opt.get("kind") or "")])
        for w in rec.get("parse_warnings") or ():
            gap = (w.get("gap") or {}) if isinstance(w, dict) else {}
            if gap.get("kind") != "unparsed_condition":
                continue
            text = str(w.get("description") or "")
            hit = next(
                (
                    u
                    for u in units
                    if u["is_face"] and u["_desc"] and u["_desc"][:40] in text
                ),
                None,
            )
            if hit is None:
                unplaced_conditions += 1
            else:
                hit["conditions"] += 1
    for u in units:
        del u["_desc"]
    front = str(card.get("type_line") or "").partition(" // ")[0]
    return {
        "name": card["name"],
        "land": "Land" in front.split(),
        "trees": face_trees,
        "units": units,
        "keywords": keywords,
        "unplaced": unplaced,
        "conditions_unplaced": unplaced_conditions,
        "casting_options": casting,
        **{name: _guarded(read, card, errors, name) for name, read in CARD_FAMILIES},
        "errors": errors,
    }


def main(argv: list[str]) -> None:
    from mtg_utils._analysis import write_back
    from mtg_utils.card_pool import CardPool

    out = argv[0]
    names = {a[5:] for a in argv[1:] if a.startswith("name=")}
    print(mtg_utils.__file__, flush=True)
    _kit_guard.check_target(mtg_utils)  # the target tree's mtg_utils, not the kit's
    write_back.detach_all()
    pool = CardPool.load(None)
    cards = sorted(
        {r["oracle_id"]: r for r in pool.by_name.values()}.values(),
        key=lambda r: r["name"],
    )
    if names:
        cards = [c for c in cards if c["name"] in names]
    t0 = time.time()
    n_units = n_bad = 0
    with gzip.open(out, "wt") as fh:
        for i, card in enumerate(cards):
            try:
                row = card_row(card)
            except Exception as exc:  # noqa: BLE001
                row = {
                    "name": card["name"],
                    "error": f"ERR {type(exc).__name__}: {str(exc)[:200]}",
                }
            if row.get("error") or row.get("errors"):
                n_bad += 1
            n_units += len(row.get("units") or ())
            fh.write(json.dumps(row, sort_keys=True) + "\n")
            if i % 5000 == 0:
                print(i, round(time.time() - t0), n_units, n_bad, flush=True)
    print(
        "done",
        len(cards),
        "units",
        n_units,
        "with an error",
        n_bad,
        round(time.time() - t0),
        flush=True,
    )


if __name__ == "__main__":
    main(sys.argv[1:])
