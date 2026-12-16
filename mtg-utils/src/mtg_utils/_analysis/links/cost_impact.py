"""The cost-change number: the mana a card's cost changes are worth to its controller
over a game, per seen copy, in MANA (ADR-0070's amendment "the cost-change number";
``links.cost_changes``). Read by nothing yet.

Its parts are kept apart (:class:`ManaSaved`), each with a status (:class:`Part`):

- YOURS: mana saved on your own other spells.
  - A static while the card is out (a Medallion): the amount times your casts of
    matching spells each own turn it is out. The casts are the board's measured
    rates of a trigger on your own cast, by group (``general_inputs.json``'s
    ``cast_trigger.broad`` / ``.narrow``, ``per_turn_out`` and ``arrival_round``),
    read through the shared ``impact.use_turns`` over the card's own stay. The group
    is the one ``reads.cast_trigger_breadth`` names: broad for any spell, a
    noncreature spell, or an instant or sorcery spell; narrow for anything more
    specific. The rate is CARRIED: it was measured on cast triggers, and is read here
    for the matching casts a reduction touches.
  - A one-shot ("the next spell you cast this turn costs {1} less") at the uses its
    delivery gives (``life_impact.uses``, the count-once ceiling
    ``life_impact.reading``, ``life_impact.chance``): the amount once for the next
    spell, the turn's matching casts for a reduction that lasts the turn.
  - The amount is a CEILING. A generic reduction saves nothing on a spell with no
    generic mana in its cost (CR 118.7a), and no board input says how much generic
    mana your matching spells hold (stated).
  - A state condition reads the one condition value (``condition``).
- ABILITIES: your abilities' costs (equip, activated abilities, an action, the card's
  own ability). UNSIZED: which abilities the deck holds is a deck fact (``deck=``
  counts them), and how often each is used beside the reducer is unread.
- THEIRS: a symmetric reducer's saving to your opponents (their gain is your cost).
  UNSIZED: the board has no opposing cast rate.
- TAX_THEIRS: mana a tax makes an opponent pay. UNSIZED: no opposing cast rate.
- TAX_YOURS: a raise on your own other spells (``taxes_you``), NEGATIVE, at your own
  cast rate as YOURS.
- OWN_ARRIVAL: the card's own discount (affinity, "costs {1} less for each",
  offering, emerge, undaunted) and the pay-instead keywords (convoke, delve,
  improvise) change WHEN the card itself can be cast, not the mana you make: 0 mana
  here. Its status names where the arrival is read: ``links.cast_turn`` (a discount
  by the board's creatures), ``commander_cost`` (a commander's priced discount), or
  nothing (unpriced, this family's gap).

Every input comes from the board or ``data/general_inputs.json``; this module holds
no number but 0 and 1.
"""

from __future__ import annotations

import functools
import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from importlib.resources import files
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.costs import SELF_PAYING_KEYWORDS
from mtg_utils._analysis.links import legacy
from mtg_utils._analysis.links.cost_changes import CostLink, card_cost_links
from mtg_utils._analysis.links.deaths import (
    ability_blockers,
    delivery_blockers,
    unit_use_facts,
)
from mtg_utils._analysis.links.draw_impact import input_status
from mtg_utils._analysis.links.graveyard_moves import _USE_FIELDS, GraveyardLink
from mtg_utils._analysis.links.impact import (
    _figure,
    printed_value,
    stays_as,
    use_turns,
)
from mtg_utils._analysis.links.labels import (
    reduces_everyones_costs,
    reduces_your_costs,
    taxes_opponents,
    taxes_you,
)
from mtg_utils._analysis.links.life_impact import chance, reading, uses
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._analysis.links.life import LifeLink


@functools.cache
def own_cast_rates_input() -> Mapping[str, Any]:
    """The own-cast inputs (``data/own_cast_rates.json``, written by
    ``impact/own-cast-rates/cost_inputs.py`` from the own-cast-rates run's files,
    its digest pinned by a test): per side (yours, theirs) and whose turn (own,
    other), each kind's mean casts per turn and ``save`` 1..4 (the mean of
    min(a, generic) per turn), turns 1..20; the no-deck colour stand-in."""
    raw = files("mtg_utils").joinpath("data/own_cast_rates.json").read_text()
    return json.loads(raw)


#: The statuses, weakest last.
_ORDER: tuple[str, ...] = ("measured", "carried", "stated")

#: Why a part is unsized.
NO_OPPOSING_CASTS = "unsized: no opposing cast rate on the board"
NO_GROUP = "unsized: a narrowing the cast groups cannot place"
COUNTED = "unsized: a counted amount the board count is not read for"
NO_AMOUNT = "unsized: no mana amount"
ABILITIES_UNREAD = (
    "unsized: which abilities the deck holds, and how often each is used beside "
    "the reducer, is unread"
)
OWN_ARRIVAL_CAST_TURN = "its own arrival: read by links.cast_turn"
OWN_ARRIVAL_COMMANDER = "its own arrival: priced by commander_cost"
OWN_ARRIVAL_UNPRICED = "its own arrival: unpriced"
#: A keyword the tuner's curve cap prices per deck (``_analysis.costs.
#: cast_costs``: what THIS deck pays for a self-paying card, undaunted at its
#: pod's opponents), no number of this family.
OWN_ARRIVAL_CURVE_CAP = (
    "its own arrival: priced per deck by the tuner's curve cap (costs.cast_costs)"
)
#: Convoke, delve, improvise: part of the card's own cost paid by tapping or
#: exiling things, no discount; the curve cap prices it per deck.
PAYS_INSTEAD_CURVE_CAP = (
    "pays part of its own cost another way: priced per deck by the tuner's "
    "curve cap (costs.cast_costs)"
)

#: The keywords ``costs.cast_costs`` reads: its self-paying set (affinity,
#: convoke, delve, emerge, improvise) and its undaunted arm.
_CURVE_CAP_KEYWORDS: frozenset[str] = SELF_PAYING_KEYWORDS | {"Undaunted"}
#: A reason word: the amount is read as a ceiling on what the touched spells'
#: generic mana allows (CR 118.7a).
CEILING = "stated: the amount is a ceiling (the touched spells' generic mana unread)"

#: Why a floor on a cost is unsized: what it adds to a spell is the floor less
#: the spell's own cost, and the touched spells' costs are unread.
MINIMUM = "unsized: a floor on a cost: the touched spells' costs unread"

#: Why every sized YOURS and TAX_YOURS value is stated: the cast groups are the
#: cast TRIGGERS' (mostly rare filters; the broad group five card-sets), read
#: for a different population, your casts of the spells a reducer names.
RATE_POPULATION = "stated: the cast groups are cast triggers' (a different population)"

#: Why a reduction of coloured mana alone is unsized (``CostLink.coloured_only``):
#: it saves at most the coloured mana each touched spell asks, which no input
#: holds.
COLOURED_ONLY = (
    "unsized: a reduction of coloured mana alone: the touched spells' coloured "
    "mana unread"
)

#: Narrowings no cast group can place: spells that target something, cards an
#: effect hands a discount to, the spells a casting permission allows.
_UNPLACED: frozenset[str] = frozenset({"Targets", "Granted", "CastThisWay"})

#: The "what" of another spell's or ability's cost (the views' own).
_OTHERS: tuple[str, ...] = ("spells", "abilities", "ability:", "action:")

#: The "what" of an ability's cost (not a spell's).
_ABILITIES: tuple[str, ...] = ("abilities", "ability:", "action:", "its_ability")


@dataclass(frozen=True)
class Part:
    """One part of the number: its mana, how its inputs stand (``measured``,
    ``carried``, ``stated``; ``unsized`` where a link of it could not be sized;
    empty with no link), and why (reason words)."""

    value: float = 0.0
    status: str = ""
    why: tuple[str, ...] = ()


@dataclass(frozen=True)
class ManaSaved:
    """A card's cost changes over a game, per seen copy, in mana, by part."""

    yours: Part = field(default_factory=Part)
    abilities: Part = field(default_factory=Part)
    theirs: Part = field(default_factory=Part)
    tax_theirs: Part = field(default_factory=Part)
    tax_yours: Part = field(default_factory=Part)
    own_arrival: Part = field(default_factory=Part)


def _weakest(statuses: Iterable[str]) -> str:
    found = [s for s in statuses if s]
    if not found:
        return ""
    if "unsized" in found:
        return "unsized" if all(s == "unsized" for s in found) else _rank(found)
    return _rank(found)


def _rank(found: list[str]) -> str:
    sized = [s for s in found if s in _ORDER]
    return max(sized, key=_ORDER.index) if sized else "unsized"


def group(link: CostLink) -> str:
    """The cast group a reduction's spells fall in, as
    ``reads.cast_trigger_breadth`` names a cast trigger's: ``broad`` for any
    spell, a noncreature spell, or an instant or sorcery spell; ``narrow`` for
    anything more specific (a type, colour, subtype, mana value, a zone, a
    second spell each turn); ``""`` for a narrowing no group places
    (:data:`_UNPLACED`)."""
    if {t.split(":")[0] for t in link.narrowed} & _UNPLACED:
        return ""
    if not link.narrowed and not link.types:
        return "broad"
    if not link.types and link.narrowed == ("Non:Creature",):
        return "broad"
    if not link.narrowed and set(link.types) == {"Instant", "Sorcery"}:
        return "broad"
    return "narrow"


def _amount(link: CostLink) -> float | None:
    """A fixed amount's mana a spell: its generic and its coloured symbols (a
    coloured reduction the cost doesn't ask for reduces generic mana, CR
    118.7b); ``None`` for a counted amount or none."""
    if link.amount_kind != "fixed":
        return None
    total = float(link.amount or 0) + len(link.shards)
    return total or None


def _words(link: CostLink, which: str) -> tuple[str, ...]:
    """A sized part's reason words: its cast group, the group's population
    (STATED: cast triggers', read for a reducer's casts), and for a reduction the
    ceiling (CR 118.7a; a raise applies in full)."""
    words = (f"cast_trigger/{which}", RATE_POPULATION)
    return (*words, CEILING) if link.direction == "reduce" else words


def _casts(card: dict, board: Board, which: str) -> tuple[float, str]:
    """Your casts of a group's spells over the card's stay: the group's
    measured rate each own turn it is out and on the turn a copy arrives
    (``impact.use_turns``), and how that input stands (carried: it was measured
    on cast triggers)."""
    rates = _figure("cast_trigger", which)
    profile = use_turns(
        "triggered:cast_spell",
        printed_value(card),
        board,
        repeatable=True,
        rate=float(rates["per_turn_out"]["value"]),
        arrival_rate=float(rates["arrival_round"]["value"]),
        stays=stays_as(card),
    )
    status = input_status(f"cast_trigger/{which}", board)
    return sum(count for _turn, count in profile), (
        "carried" if status == "measured" else status
    )


def _condition(link: CostLink, board: Board) -> tuple[float, str]:
    """The one condition value for a state condition, and its status."""
    if not (link.conditional or link.opponent_decides):
        return 1.0, ""
    return float(_figure("condition", "value")), input_status("condition", board)


def _static_value(card: dict, link: CostLink, board: Board) -> Part:
    """A static's mana on your own spells over the card's stay: the amount (a
    ceiling) times your matching casts, times the condition value."""
    amount = _amount(link)
    if amount is None:
        return Part(status="unsized", why=(COUNTED if link.counts else NO_AMOUNT,))
    if link.coloured_only:
        return Part(status="unsized", why=(COLOURED_ONLY,))
    which = group(link)
    if not which:
        return Part(status="unsized", why=(NO_GROUP,))
    casts, status = _casts(card, board, which)
    held, held_status = _condition(link, board)
    return Part(
        value=amount * casts * held,
        status=_weakest((status, held_status, "stated")),
        why=_words(link, which),
    )


def _tax_on_you(card: dict, link: CostLink, board: Board) -> Part:
    """A raise on your own spells, negative: the amount on each of your matching
    casts. A floor ("costs at least three", ``minimum``) raises each spell by what
    it lacks of the floor: the touched spells' costs are unread, unsized."""
    if link.direction == "minimum":
        return Part(status="unsized", why=(MINIMUM,))
    found = _static_value(card, link, board)
    return Part(-found.value, found.status, found.why)


def _vehicle(card: dict, link: CostLink) -> GraveyardLink:
    """The one-shot link as the shared use machinery reads a link: its unit's use
    facts (``deaths.unit_use_facts``) and the conservative rule's words."""
    name, _, index = link.unit.rpartition("|")
    facts: dict[str, Any] = {}
    words: list[str] = []
    for tree in trees_for(dict(card)):
        if tree.name == name and index.isdigit() and int(index) < len(tree.units):
            unit = tree.units[int(index)]
            facts = {
                k: v for k, v in unit_use_facts(tree, unit).items() if k in _USE_FIELDS
            }
            words = list(ability_blockers(tree, unit))
    words += list(delivery_blockers(link.delivery, repeatable=link.repeatable))
    if link.conditional:
        words.append(legacy.A_CONDITION)
    return GraveyardLink(
        card=link.card,
        rule=link.rule,
        verb=link.verb,
        event="",
        zone_whose="",
        reach="one",
        amount=link.amount,
        what=(),
        narrowed=(),
        to="",
        delivery=link.delivery,
        repeatable=link.repeatable,
        conditional=link.conditional,
        own_condition=link.own_condition,
        cast_elsewhere=link.cast_elsewhere,
        optional=link.optional,
        opponent_decides=link.opponent_decides,
        branch=link.branch,
        ability=link.ability,
        unpriced=tuple(dict.fromkeys(words)),
        **facts,
    )


def _one_shot_value(card: dict, link: CostLink, board: Board) -> Part:
    """A one-shot reduction at the uses its delivery gives: the next spell's
    amount once a use (at most one matching cast that turn), a reduction that
    lasts the turn at the turn's matching casts."""
    amount = _amount(link)
    if amount is None:
        return Part(status="unsized", why=(COUNTED if link.counts else NO_AMOUNT,))
    which = group(link)
    if not which:
        return Part(status="unsized", why=(NO_GROUP,))
    rates = _figure("cast_trigger", which)
    per_turn = float(rates["per_turn_out"]["value"])
    spells = min(1.0, per_turn) if link.lasts == "next_spell" else per_turn
    life = cast("LifeLink", _vehicle(card, link))
    read = reading(life, card, board)
    used = sum(c for _t, c in uses(read, printed_value(card), board, stays_as(card)))
    status = input_status(f"cast_trigger/{which}", board)
    return Part(
        value=amount * spells * used * chance(read),
        status=_weakest(("carried" if status == "measured" else status, "stated")),
        why=_words(link, which),
    )


def _own_arrival(link: CostLink) -> Part:
    """The card's own discount or pay-instead keyword: no mana here, the arrival
    it changes named by where it is read."""
    if link.direction == "pay_instead":
        why = PAYS_INSTEAD_CURVE_CAP
    elif link.verb in _CURVE_CAP_KEYWORDS:
        why = OWN_ARRIVAL_CURVE_CAP
    elif link.self_read.startswith("count:") and link.counts.startswith(
        "ObjectCount:any:Creature"
    ):
        why = OWN_ARRIVAL_CAST_TURN
    elif link.self_read.startswith(("count:", "sum:")):
        why = OWN_ARRIVAL_COMMANDER
    else:
        why = OWN_ARRIVAL_UNPRICED
    return Part(status="unsized", why=(why,))


def _deck_abilities(link: CostLink, deck: Iterable[dict] | None) -> str:
    """How many deck cards hold an ability a reducer touches (a fact the part
    names; no mana is read from it)."""
    if deck is None:
        return ""
    head, _, named = link.what.partition(":")
    keyword = named if head == "ability" else ""
    count = 0
    for card in deck:
        if keyword:
            held = {str(k).lower() for k in card.get("keywords") or ()}
            count += keyword.lower() in held
            continue
        types = set((card.get("type_line") or "").split("—")[0].split())
        if link.types and not types & set(link.types):
            continue
        count += any(
            unit.origin == "ability"
            and unit.kind == "Activated"
            and getattr(unit.node, "is_mana_ability", None) is not True
            for tree in trees_for(dict(card))
            for unit in tree.units
        )
    return f"deck cards holding a touched ability: {count}"


def _sum(parts: list[Part]) -> Part:
    if not parts:
        return Part()
    return Part(
        value=sum(p.value for p in parts),
        status=_weakest(p.status for p in parts),
        why=tuple(dict.fromkeys(w for p in parts for w in p.why)),
    )


def _face(link: CostLink) -> str:
    return link.unit.rpartition("|")[0] or link.card


def mana_saved(
    card: dict, board: Board, deck: Iterable[dict] | None = None
) -> ManaSaved:
    """The mana ``card``'s cost changes are worth to its controller over a game on
    ``board``, per seen copy, by part (:class:`ManaSaved`); each face's links
    added, the best face taken by YOURS. ``deck`` names the cards whose
    abilities an ability reducer could touch (counted, not sized)."""
    deck = list(deck) if deck is not None else None
    faces: dict[str, dict[str, list[Part]]] = {}
    for link in card_cost_links(card):
        parts = faces.setdefault(_face(link), {})
        for name, part in _link_parts(card, link, board, deck):
            parts.setdefault(name, []).append(part)
    if not faces:
        return ManaSaved()
    best = max(faces.values(), key=lambda f: _sum(f.get("yours", [])).value)
    return ManaSaved(**{name: _sum(found) for name, found in best.items()})


def link_status(link: CostLink) -> str:
    """The word a link's number gives where it sizes the link at 0, read off the
    link's facts alone (as ``life_impact.link_status``): its own arrival and where
    that arrival is read; an ability's cost; an opponent's part; a counted amount;
    a narrowing no cast group places; ``""`` for a link the number sizes."""
    if link.what == "itself":
        return _own_arrival(link).why[0]
    if link.what.startswith(_ABILITIES):
        return ABILITIES_UNREAD
    if taxes_opponents(link) and not taxes_you(link):
        if link.symmetric and link.what.startswith(_OTHERS):
            # its own part on your spells, sized below as a tax on you
            if link.direction == "minimum":
                return MINIMUM
        else:
            return NO_OPPOSING_CASTS
    if link.direction == "reduce" and link.whose not in ("yours", "each"):
        return NO_GROUP
    if _amount(link) is None:
        return COUNTED if link.counts else NO_AMOUNT
    if link.coloured_only:
        return COLOURED_ONLY
    if not group(link):
        return NO_GROUP
    return ""


def link_parts(
    card: dict, link: CostLink, board: Board, deck: Iterable[dict] | None = None
) -> list[tuple[str, Part]]:
    """One link's parts (:class:`ManaSaved`'s names) and their values on
    ``board``: the per-link reading :func:`mana_saved` adds up, and the coverage
    rows read."""
    return _link_parts(card, link, board, list(deck) if deck is not None else None)


def _link_parts(
    card: dict, link: CostLink, board: Board, deck: list[dict] | None
) -> list[tuple[str, Part]]:
    """Which parts one link adds to."""
    if link.what == "itself":
        # the card's own spell, cheaper or dearer (a discount, strive) or paid
        # another way (convoke, delve, improvise): when it arrives
        return [("own_arrival", _own_arrival(link))]
    if link.what.startswith(_ABILITIES):
        fact = _deck_abilities(link, deck)
        return [
            (
                "abilities",
                Part(
                    status="unsized", why=(ABILITIES_UNREAD, *([fact] if fact else ()))
                ),
            )
        ]
    one_shot = link.lasts in ("next_spell", "this_turn")
    if reduces_your_costs(link) or (
        link.direction == "reduce" and link.whose == "yours" and one_shot
    ):
        value = (
            _one_shot_value(card, link, board)
            if one_shot
            else _static_value(card, link, board)
        )
        return [("yours", value)]
    if reduces_everyones_costs(link):
        return [
            ("yours", _static_value(card, link, board)),
            ("theirs", Part(status="unsized", why=(NO_OPPOSING_CASTS,))),
        ]
    if taxes_you(link):
        return [("tax_yours", _tax_on_you(card, link, board))]
    if taxes_opponents(link):
        theirs = ("tax_theirs", Part(status="unsized", why=(NO_OPPOSING_CASTS,)))
        if link.symmetric and link.what.startswith(_OTHERS):
            # a tax on every player's spells costs you too: your own matching
            # casts, as a tax on you alone (the coordinator's G188), the
            # opponents' share apart
            return [("tax_yours", _tax_on_you(card, link, board)), theirs]
        return [theirs]
    return [("yours", Part(status="unsized", why=(NO_GROUP,)))]


__all__ = [
    "ABILITIES_UNREAD",
    "CEILING",
    "COLOURED_ONLY",
    "COUNTED",
    "MINIMUM",
    "NO_GROUP",
    "NO_OPPOSING_CASTS",
    "OWN_ARRIVAL_CAST_TURN",
    "OWN_ARRIVAL_COMMANDER",
    "OWN_ARRIVAL_CURVE_CAP",
    "OWN_ARRIVAL_UNPRICED",
    "PAYS_INSTEAD_CURVE_CAP",
    "RATE_POPULATION",
    "ManaSaved",
    "Part",
    "group",
    "link_parts",
    "link_status",
    "mana_saved",
    "own_cast_rates_input",
]
