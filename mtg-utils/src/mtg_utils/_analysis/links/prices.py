"""PRICES NO EFFECT'S NUMBER HOLDS (ADR-0070's amendment "every price is charged by
somebody"): what a line of a card asks of your board that is no permanent, card or life
given up, so that ``paid`` and the families' own prices leave it: creatures of yours
TAPPED for it (saddle, CR 702.171a; enlist, CR 702.154a; "tap two untapped creatures you
control"), +1/+1 COUNTERS taken off a creature of yours, and the mana that KEEPS a card
(cumulative upkeep, CR 702.24a). Each is a figure of its own below 0, never netted
against what the line brings.

HOW OFTEN: as often as what the line buys is counted (``paid.bought``), on the turns the
line is used (``effect_events_impact.unit_use_turns``: another creature has to be there
where the supply says so); a line that buys nothing counted is not paid for
(:data:`NOTHING_BOUGHT`).

HOW MUCH. A creature tapped in your own turn before combat: a plain creature's rents of
that round, as a Vehicle's crew costs (``body_presence.crew_rent``: a token's rents, the
cheapest creatures that will do), HIGH where the one tapped would have stayed at home.
One tapped for an attack after the attackers are chosen (enlist, "whenever this creature
attacks, you may tap ...") had not attacked: its block of the next round alone, half a
round (row B5.2 of ``data/quick_pass.json``). So has one tapped for what needs no
attack this turn, paid after combat (G789 (1)), and one a saddled attack untaps again
loses its attack alone. A player pays only where it pays: where
all a line brings is points, the price is never more than they are, as a crewed
Vehicle's body never reads below 0 (row B1.3). NO FIGURE, a word: a creature tapped at
instant speed, for nothing that needs your own turn (it is tapped at the opponent's end
of turn, :data:`AT_THEIR_END`), after combat, or for a spell's additional cost
(:data:`FOR_A_CAST`; a sorcery's second cast bought by taps has one, their block:
:func:`_tapped_again`), and where a land, an artifact or a permanent that lies idle pays
(:data:`IDLE_PAYS`). A creature's own {T} is no price here (the owner's decision of
2026-12-15: a body is read gross); where it is spent at sorcery speed alone, so that it
gives up an attack or a block (outlast, CR 702.107a), that is said
(:data:`ITS_OWN_TAP`).

Life you may pay for a cut of what a spell costs ("you may pay 2 life. Those spells cost
{G} less to cast", CR 118.8): paid where the mana it cuts had a use, stated and LOW.

A counter taken off: what it adds to the creature it is on, for the turns left (the body
file's ``step``, as a counter placed: ``body_presence.step_at``); the last one of a body
that is nothing without it, the whole creature. Cumulative upkeep: 1 mana, then 2,
then 3, on each turn the card is still out, at the share of a mana that had a use
(``mana_impact.tapped_price_on``), beside an Equipment's equip mana.

Every value comes from a pinned file or the board; no number of its own but 0 and 1."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any

from mtg_utils._analysis.card_reads import of_part, whole
from mtg_utils._analysis.links import animated, gates, having, land_uses, own_counts
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import choices as ch
from mtg_utils._analysis.links import effect_events_impact as ei
from mtg_utils._analysis.links import paid as pa
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.back_face import is_turned_at_its_count
from mtg_utils._analysis.links.back_face import turns_over as _turns_it_over
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.cast_turn import second_cast
from mtg_utils._analysis.links.cost_changes import card_cost_links
from mtg_utils._analysis.links.cost_impact import link_parts
from mtg_utils._analysis.links.creature_body import card_body
from mtg_utils._analysis.links.deaths import ability_key, ability_use_kind
from mtg_utils._analysis.links.impact import (
    arrival_class,
    arrival_profiles,
    cast_again,
    cast_turns,
    printed_value,
    stays_as,
)
from mtg_utils._analysis.links.mana_impact import tapped_price_on
from mtg_utils._analysis.links.supplies import (
    cost_count,
    entering_counters,
    others_tapped,
)
from mtg_utils._analysis.links.terms import terms
from mtg_utils._analysis.links.ways import beside_price
from mtg_utils._card_ir.crosswalk.reads import (
    at_instant_speed,
    cost_mana_value,
    filter_predicates,
    iter_cost_leaves,
    list_field,
    or_arms,
    tag_of,
)
from mtg_utils._card_ir.trees import phase_records_for, trees_for

if TYPE_CHECKING:
    from mtg_utils._analysis.links.deaths import DeathLink
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._analysis.links.terms import Payment, TermsKey
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit
    from mtg_utils._card_ir.trees import ConceptTree

    type Turns = tuple[tuple[int, float], ...]

#: What a price takes, by the terms record's word (``terms.What``).
TAPPED = "other_permanents_tapped"
OWN_COUNTERS, OTHER_COUNTERS = "own_counters", "other_counters"
KEPT = "mana"
YARD = "graveyard_cards"
ITSELF = "the_card"
OWN_TAP = "tap_self"
LIFE = "life"
#: What another family's figure holds (``paid.given``, ``draw_impact.cards_lost``,
#: ``life_impact.life_moved``): said here only where it is not paid.
_GIVEN = {
    "discard": "a card discarded",
    LIFE: "life paid",
    ITSELF: "the card itself",
    "named_sacrifice": "a permanent of yours given up",
    "plain_creature": "a creature of yours given up",
    "return": "a permanent of yours returned to its owner's hand",
}
#: The leaves a cast from another zone asks beside its mana, by what they take.
_ASKED = {
    "Discard": "discard",
    "PayLife": LIFE,
    "Sacrifice": "named_sacrifice",
}
#: Any other price of such a cast (cards exiled, counters taken off).
ELSE = "other"
#: The words of a figure, and of a price that has none.
CREW = "creatures of yours tapped before combat, as a crew is (high: one may stay home)"
BLOCK = "a creature that did not attack, tapped: its block of that round"
COUNTER = "a +1/+1 counter taken off: its step for the turns left"
OTHER_KIND = "a counter of another kind is no step of size: no price"
UPKEEP = "INFO: the mana that keeps it, on the turns it is kept, never added"
LAND_GONE = "the land itself, exiled for its own ability: a land a use"
AFTER_COMBAT = "tapped after combat for what needs no attack: their block alone"
UNTAPPED_AGAIN = "untapped again by what it buys: their attack alone, half a round"
CHARGED = (
    "creatures that stay home tapped to charge it (station), their block alone: the"
    " copies charged are no more than its uses (high)"
)
CHARGED_COUNTED = (
    "creatures that stay home tapped to charge it (station), their block alone,"
    " as often as the log counted the taps, charged or not"
)
GIVEN_UP = "the creature tapped is the one given up: charged once, as a permanent"
CAPPED = "paid only where it pays: no more than the points it brings"
NOTHING_BOUGHT = pa.NOTHING_BOUGHT
OPEN = "open: what it buys has no number yet, so neither has the price"
AT_THEIR_END = "tapped at the opponent's end of turn or after combat: no price"
FOR_A_CAST = "creatures tapped as a spell is cast: which would have fought is not read"
THE_BODYS = "it buys the card's own body: the creatures tapped are not taken off"
IN_PLACE = (
    "a permanent given in place of its mana, handed out apart with the mana it saves"
)
IDLE_PAYS = "a land, an artifact or an idle permanent pays: no price"
YARD_FREE = "priced at nothing: no number gives a card in your graveyard a worth"
FORAGE_FREE = (
    "priced at nothing: three cards of your graveyard go before a Food, and no number "
    "gives those a worth"
)
ITS_OWN_TAP = (
    "priced at nothing: a creature's points hold its other text too, a use that taps "
    "it among them"
)
FOR_A_CUT = "life paid for a cheaper spell, where the mana it cuts had a use (low)"
A_CAST_ALLOWED = "open: asked of each cast it allows, and nobody counts those here"

#: Station (CR 702.184a) and the counter it puts.
_STATION, _CHARGE, _THRESHOLD = "Station", "charge", "CounterThreshold"
_SADDLE, _SADDLED, _ENLISTED = "Saddle", "IsSaddled", "Enlisted"
_BECOMES_SADDLED, _SADDLER = "BecomesSaddled", "SaddledSource"
_UPKEEP_LEAF, _TAP_LEAF, _COUNTER_LEAF = "PerCounter", "TapCreatures", "RemoveCounter"
_PLUS_ONE, _EXILED, _FORAGE = "P1P1", "Exile", "Forage"
#: The events of your own attack, after the attackers are chosen (CR 508.1).
_ATTACKS = frozenset({"Attacks", "AttackersDeclared", "YouAttack", _ENLISTED})
#: The steps of a turn from which a creature tapped has fought already.
_AFTER_COMBAT = frozenset({"End", "PostCombatMain", "EndCombat", "Cleanup"})
_MODES = "mode_abilities"
#: The families whose figure is in points of win chance, as a creature's rent is, and
#: the draw links that hand over no card.
_IN_POINTS = ("boost", "token body", "protection")
_LOOKS = frozenset({"Scry", "Surveil"})
#: What a +1/+1 counter adds to: power and toughness.
_BOTH = len(("power", "toughness"))


@dataclass(frozen=True)
class Price:
    """One price of one line: what it takes, how often a game, and its figure."""

    unit: str
    what: str
    leaf: str
    count: int | None
    uses: float = 0.0
    #: Points of win chance, mana that had a use for :data:`KEPT`, the lands gone for
    #: :data:`ITSELF`, or life for :data:`LIFE`; below 0.
    value: float = 0.0
    word: str = ""
    #: The option of a choice whose line asks it (``choices.Option``), ``None`` for
    #: a price asked whatever is chosen.
    option: ch.Option | None = None


def _option(card: dict, unit: str, key: TermsKey) -> ch.Option | None:
    """The mode of a modal ability that asks the payment at ``key``."""
    if _MODES not in key.path:
        return None
    mode = int(key.path[key.path.index(_MODES) + 1])
    return next(
        (
            one
            for one in ch.card_options(card)
            if one.choice == unit and one.option == mode
        ),
        None,
    )


def _place(tree: ConceptTree, key: TermsKey) -> int | None:
    """Where in ``tree.units`` the unit of ``key`` stands (a key counts within its own
    origin: the first trigger, the first ability)."""
    return next(
        (
            at
            for at, unit in enumerate(tree.units)
            if unit.origin == key.origin and unit.index == key.unit
        ),
        None,
    )


def _mode(unit: AbilityUnit) -> str:
    """The event a trigger waits for, ``""`` for any other unit."""
    mode = getattr(unit.node, "mode", None)
    return (tag_of(mode) or str(mode)) if unit.origin == "trigger" else ""


def _leaf(unit: AbilityUnit, key: TermsKey, one: Payment) -> object | None:
    """The typed cost leaf of a payment, by its key."""
    node: Any = unit.node
    if key.path[0] == "costs":
        node = getattr(node, "cost", None)
    else:
        for step in key.path:
            if node is None:
                return None
            if not isinstance(step, int):
                node = getattr(node, step, None)
            elif isinstance(node, (list, tuple)):
                node = node[step]
            else:  # a cost handed out is one leaf or a composite, no list
                break
    if tag_of(node) == one.leaf:
        return node
    leaves = (leaf for leaf in iter_cost_leaves(node) if tag_of(leaf) == one.leaf)
    return next(leaves, None)


def _types(filt: object) -> frozenset[str]:
    """The core types one filter's words name, over its arms."""
    found: set[str] = set()

    def read(words: object) -> None:
        for word in words if isinstance(words, (list, tuple)) else (words,):
            if isinstance(word, str):
                found.add(word)
            elif (inner := getattr(word, "data", None)) is not None:
                read(inner)

    for arm in or_arms(filt):
        read(getattr(arm, "type_filters", None) or ())
    return frozenset(found)


def _why_not(card: dict, asked: pa.Asked, board: Board) -> str:
    """Why a line is not paid for: all it buys is worth 0, or no number reads it."""
    buys = pa.bought(card, asked, board)
    return NOTHING_BOUGHT if buys.uses == 0 else OPEN


def _line_turns(card: dict, face: str, index: int, board: Board) -> Turns:
    """When one line is used, by the reading its purchases have: its own count only
    where a number of what it buys reads that count (``own_counts.READ_BY``)."""
    if board.own_counts and not bought_by_its_count(card, f"{face}|{index}", board):
        board = replace(board, own_counts=False)
    return ei.unit_use_turns(card, face, index, board)


def bought_by_its_count(card: dict, unit: str, board: Board) -> bool:
    """Whether a number of what the line ``unit`` buys reads the line's own count, the
    creature it turns the card over to among them: what it is paid with is no
    purchase."""
    from mtg_utils._analysis.links import families as fa

    def is_of_it(named: str, got: object) -> bool:
        """A link of mana or of a cost names its line by the ability's key alone."""
        if named:
            return named == unit
        at = gates.unit_of(card, got)
        return at is not None and f"{at[0].name}|{at[1]}" == unit

    if board.own_counts and is_turned_at_its_count(card, unit):
        return True
    return any(
        getattr(own_counts.where_read(card, got, board), "own_use", None) is not None
        for row in fa.FAMILIES
        if row.counted is not None
        for side in row.sides
        for got in row.counted(card, side)
        if is_of_it(row.unit(got), got) and not pa.is_given_up(row.role(got), got)
    )


def paid_at_its_kinds_rate(card: dict, link: DeathLink, board: Board) -> bool:
    """Whether ``link`` is a permanent given up as a price whose purchase reads no count
    (:func:`bought_by_its_count`): then nor does the price."""
    at = gates.unit_of(card, link) if pa.is_payment(link) else None
    if at is None:
        return False
    return not bought_by_its_count(card, f"{at[0].name}|{at[1]}", board)


def _bought(card: dict, asked: pa.Asked, board: Board) -> tuple[Turns, bool]:
    """(when a game the line is paid for: as often as what it buys is counted, on the
    turns it is used; whether all it buys is points)."""
    face, _bar, index = asked.unit.rpartition("|")
    own = _line_turns(card, face, int(index), board)
    buys = pa.bought(card, asked, board)
    total = sum(n for _t, n in own)
    if not buys.what or not total or buys.uses == 0:
        return (), False
    uses = total if buys.uses is None else buys.uses * buys.chance
    points = _all_points(card, asked.unit, set(buys.what))
    points = points and not _gains_life(card, asked.unit, board)
    return tuple((turn, n * uses / total) for turn, n in own), points


def _all_points(card: dict, unit: str, bought: set[str]) -> bool:
    """Whether all a line buys is points, the rent's own unit: boosts and the bodies of
    tokens (:data:`_IN_POINTS`). Cards milled are no gain a price is paid for
    (``paid.of_a_life``), and a scry or surveil beside them counts as the mill does."""
    from mtg_utils._analysis.links import families as fa

    over = {"mill", *(fa.by_name(n).label or n for n in _IN_POINTS)}
    draw = fa.by_name("draw")
    if draw.counted is not None:
        verbs = {
            got.verb
            for side in draw.sides
            for got in draw.counted(card, side)
            if draw.unit(got) == unit
        }
        if verbs and verbs <= _LOOKS:
            over.add(draw.label or draw.name)
    return bought <= over


def _gains_life(card: dict, unit: str, board: Board) -> bool:
    """Whether a boost of the line gains you life beside its points (CR 702.15b): the
    lifelink it gives for the turn is no point a price could be held under."""
    from mtg_utils._analysis.links import ability_boost_impact as ab

    return any(
        ab.link_ability_boost(link, card, board).drained > 0
        for link in card_boost_links(card)
        if link.unit == unit and ab.ability_link(link, card)
    )


def _points(card: dict, unit: str, board: Board) -> float:
    """The points of win chance one line brings over a game (:data:`_IN_POINTS`)."""
    from mtg_utils._analysis.links import families as fa

    total = 0.0
    for row in (fa.by_name(name) for name in _IN_POINTS):
        if row.counted is None or row.value is None:
            continue
        links = [got for got in row.counted(card, None) if row.unit(got) == unit]
        total += sum(
            row.value(card, got, None, board, lambda _s: None) for got in links
        )
    return total


def _creatures(leaf: object, count: int, board: Board, turn: int) -> float:
    """How many creatures a tap of ``count`` takes on own turn ``turn``: all of them, or
    what your artifacts there leave over for a price an artifact pays as well."""
    if "Artifact" not in _types(getattr(leaf, "filter", None)):
        return float(count)
    there = (
        having.chance("Type:Artifact", n, board, turn, out=False, itself=False) or 0.0
        for n in range(1, count + 1)
    )
    return max(0.0, count - sum(there))


def _held_to_your_turn(tree: ConceptTree, unit: AbilityUnit, *, buys_mana: bool) -> str:
    """Why a tap at the ability of ``unit`` has no figure, ``""`` for one held to your
    own turn before combat is over: at sorcery speed, by an event of your turn, or for
    mana, which is spent there."""
    if unit.kind == "Activated":
        own = buys_mana or not at_instant_speed(tree, unit)
        return "" if own else AT_THEIR_END
    phase = getattr(unit.node, "phase", None)
    late = (tag_of(phase) or str(phase)) in _AFTER_COMBAT
    return AT_THEIR_END if late or _mode(unit) == "DamageDone" else ""


def _tapped(
    card: dict, tree: ConceptTree, at: int, key: TermsKey, one: Payment, board: Board
) -> Price:
    """Creatures of yours tapped as an ability's cost, or as it resolves."""
    unit = tree.units[at]
    name = f"{tree.name}|{at}"
    got = Price(name, TAPPED, one.leaf, one.count)
    if one.when == "cast":
        return replace(got, word=FOR_A_CAST)
    leaf = _leaf(unit, key, one)
    filt = getattr(leaf, "filter", None)
    named = cost_count(getattr(getattr(leaf, "requirement", None), "count", None))
    types = _types(filt)
    creatures = not types or "Creature" in types or "Token" in filter_predicates(filt)
    if leaf is None or named is None or not creatures or "Land" in types:
        return replace(got, word=IDLE_PAYS)
    spend = others_tapped(tree, leaf, ("tapped", named))
    tokens = "Token" in filter_predicates(filt)  # the card asking is none
    count = spend[1] if spend is not None and not tokens else named
    asked = pa.Asked(
        name,
        ability_key(tree, at, unit),
        "activated" if unit.kind == "Activated" else "triggered",
        optional=one.when == "resolution",
    )
    turns, points = _bought(card, asked, board)
    if not turns:
        woken = animated.becomes(card)
        whole = woken is not None and at in woken.units
        whole = whole or _turns_it_over(unit)
        word = THE_BODYS if whole else _why_not(card, asked, board)
        return replace(got, count=count, word=word)
    buys_mana = any("mana" in word for word in pa.bought(card, asked, board).what)
    if word := _held_to_your_turn(tree, unit, buys_mana=buys_mana):
        return replace(got, count=count, uses=sum(n for _t, n in turns), word=word)
    if buys_mana:
        turns = pa.with_a_use(card, (name, asked.ability), turns, board)
    if _mode(unit) in _ATTACKS:
        share, word = _half(), BLOCK
    elif _needs_this_attack(card, name):
        share, word = 1.0, CREW
    else:  # paid after combat by what stayed home: its block alone (G789 (1))
        share, word = _half(), AFTER_COMBAT
    paid = share * sum(
        n * _creatures(leaf, count, board, turn) * bp.crew_rent("yours", 1, turn)
        for turn, n in turns
    )
    return _charged(
        replace(got, count=count, word=word), card, turns, paid, board, points=points
    )


def _needs_this_attack(card: dict, unit: str) -> bool:
    """Whether what a line buys ends with the turn (a pump until end of turn), so its
    payers are tapped before combat and give their attack as well as their block."""
    return any(
        link.unit == unit and link.held == "turn" for link in card_boost_links(card)
    )


def _untaps_yours(tree: ConceptTree, index: int) -> bool:
    """Whether a saddled attack untaps your creatures, those that saddled it among
    them (Unswerving Sloth): they lose their attack alone."""
    return any(
        tag_of(state) == "Untap"
        and tag_of(target) == "Typed"
        and getattr(target, "controller", None) == "You"
        and "Creature" in _types(target)
        for node in tree.units[index].iter_typed()
        if tag_of(node) == "SetTapState"
        for state, target in [
            (getattr(node, "state", None), getattr(node, "target", None))
        ]
    )


def _half() -> float:
    """What a creature tapped after the attack loses of a round: its block."""
    return qp.factor(qp.row(bp.TAPPED_ROW))


def _charged(
    got: Price, card: dict, turns: Turns, paid: float, board: Board, *, points: bool
) -> Price:
    """``got`` at ``paid`` points; no more than all it buys where that is points."""
    most = _points(card, got.unit, board) if points else paid
    if paid > most:
        got = replace(got, word=f"{got.word}; {CAPPED}")
    return replace(
        got, uses=sum(n for _t, n in turns), value=-max(0.0, min(paid, most))
    )


def _asks_saddled(unit: AbilityUnit) -> float:
    """The share of a line's uses that ask its Mount saddled (CR 702.171b): all of them
    where its trigger waits for it, or takes a creature that saddled it (CR 702.171c);
    the counted share of a Mount's attacks where its words alone tell the two apart
    ("if this creature is saddled"); 0 for any other line."""
    waits = _SADDLED in filter_predicates(getattr(unit.node, "valid_card", None))
    named = {tag_of(node) for node in unit.iter_typed()}
    if waits or _mode(unit) == _BECOMES_SADDLED or _SADDLER in named:
        return 1.0
    return float(having.turn_counts()["saddled"]) if _SADDLED in named else 0.0


def _not_given_up(
    card: dict, unit: AbilityUnit, board: Board, needed: int, used: Turns
) -> float:
    """The share of a saddling's creatures that are not given up by the line itself
    ("you may sacrifice a creature that saddled it", CR 702.171c): one sacrificed is
    charged once, as the permanent it is, and its tap with it."""
    if not any(tag_of(node) == _SADDLER for node in unit.iter_typed()):
        return 1.0
    from mtg_utils._analysis.links import families as fa

    given = sum(
        f.value
        for f in fa.figures_of(fa.by_name("leave"), card, board, None)
        if f.part == pa.PAID
    )
    tapped = needed * sum(n for _t, n in used)
    return max(0.0, 1 - given / tapped) if tapped else 1.0


def _keyword_taps(card: dict, tree: ConceptTree, board: Board) -> list[Price]:
    """A Mount's saddle, on the counted share of its attacks made saddled, and enlist,
    on the attacks that find another creature."""
    out: list[Price] = []
    needed = dict(tree.card_keyword_amounts).get(_SADDLE)
    for index, unit in enumerate(tree.units):
        saddled = _asks_saddled(unit)
        enlists = _mode(unit) == _ENLISTED
        if not (saddled and needed) and not enlists:
            continue
        name = f"{tree.name}|{index}"
        asked = pa.Asked(name, ability_key(tree, index, unit), "triggered:attacks")
        got = Price(name, TAPPED, _SADDLE if saddled else _ENLISTED, needed)
        used = _line_turns(card, tree.name, index, board)
        _turns, points = _bought(card, asked, board)
        if not _turns:
            out.append(replace(got, word=_why_not(card, asked, board)))
            continue
        if saddled and needed:
            used = tuple((t, n * saddled) for t, n in used)
            paid = sum(n * bp.crew_rent("yours", int(needed), t) for t, n in used)
            got = replace(got, word=CREW)
            paid *= _not_given_up(card, unit, board, int(needed), used)
            if _untaps_yours(tree, index):  # half a round: untapped to block
                paid, got = _half() * paid, replace(got, word=UNTAPPED_AGAIN)
        else:
            used = tuple((t, n * board.untapped_others(1, t)) for t, n in used)
            paid = _half() * sum(n * bp.crew_rent("yours", 1, t) for t, n in used)
            got = replace(got, count=1, word=BLOCK)
        out.append(_charged(got, card, used, paid, board, points=points))
        if not paid:
            out[-1] = replace(out[-1], word=GIVEN_UP)
    # one saddling (one creature enlisted) serves every line that asks for it: the most
    return [max(out, key=lambda p: -p.value)] if out else []


def _charges_asked(unit: AbilityUnit) -> int:
    """The charge counters an ability asks of its own permanent ("12+ | ..."), 0 where
    it asks none."""
    for bar in list_field(unit.node, "activation_restrictions"):
        asked = getattr(bar, "data", None)
        if tag_of(bar) == _THRESHOLD and (
            getattr(getattr(asked, "counters", None), "data", None) == _CHARGE
        ):
            least = getattr(asked, "minimum", None)
            return least if isinstance(least, int) else 0
    return 0


def _station_taps(card: dict, tree: ConceptTree, board: Board) -> list[Price]:
    """What it takes to charge a permanent with station that is no creature then (a
    Planet; a Spacecraft's body pays for its own: ``body_presence``), on the line its
    charge counters unlock: creatures of yours tapped before that line's uses, by no
    more copies than used it."""
    if _STATION not in tree.card_keywords or card_body(card).station is not None:
        return []
    out: list[Price] = []
    of = stays_as(card)
    for index, unit in enumerate(tree.units):
        needed = _charges_asked(unit)
        if not needed:
            continue
        name = f"{tree.name}|{index}"
        if not own_counts.is_counted(card, name, board):
            # how often such a line is reached nobody knows: neither is its price
            out.append(Price(name, TAPPED, _STATION, needed, word=OPEN))
            continue
        used = _line_turns(card, tree.name, index, board)
        asked = pa.Asked(name, ability_key(tree, index, unit), "activated")
        _turns, points = _bought(card, asked, board)
        plays = sum(n for _turn, n in cast_turns(printed_value(card), board, of))
        many = sum(n for _turn, n in used)
        held = min(1.0, plays / many) if many else 0.0
        paid = 0.0
        word = CHARGED
        if counted := own_counts.station_taps(card) if board.own_counts else ():
            # the taps the log counted, in place of the uses of the line they unlock
            word = CHARGED_COUNTED
            for turn, taps in enumerate(counted, start=1):
                if taps:
                    paid += (
                        _half() * taps * bp.creatures_to_charge(needed, board, turn)[1]
                    )
        else:
            for turn, count in used:
                taps, rent = bp.creatures_to_charge(needed, board, round(turn))
                paid += _half() * taps * rent * count * held
        got = Price(name, TAPPED, _STATION, needed, word=word)
        out.append(_charged(got, card, used, paid, board, points=points))
    return [max(out, key=lambda p: -p.value)] if out else []


def _printed(card: dict) -> int:
    """The power and toughness printed on the front face, together."""
    front = next(iter(card.get("card_faces") or [card]))
    sizes = (str(front.get(k) or card.get(k) or "") for k in ("power", "toughness"))
    return sum(int(size) for size in sizes if size.isdigit())


def _makes_mana(unit: AbilityUnit) -> bool:
    """Whether the line adds mana (an instruction: the cost's mana is none)."""
    return any(tag_of(getattr(n, "effect", None)) == "Mana" for n in unit.iter_typed())


def _each_of(unit: AbilityUnit) -> int:
    """The permanents a counter is taken off, one each ("from each of two creatures
    you control"): those the line chose first."""
    return next(
        (
            int(getattr(node, "min", 1) or 1)
            for node in unit.iter_typed()
            if tag_of(node) == "ChooseObjectsIntoTrackedSet"
        ),
        1,
    )


def _counter(
    card: dict, tree: ConceptTree, at: int, key: TermsKey, one: Payment, board: Board
) -> Price | None:
    """A +1/+1 counter taken off a creature of yours; ``None`` for another kind, a store
    of uses that no board misses."""
    unit = tree.units[at]
    kind = getattr(_leaf(unit, key, one), "counter_type", None)
    kind = getattr(kind, "data", kind)
    body = bp.usual(card_body(card))
    # any counter ("remove a counter from ..."): a +1/+1 counter, the one there most
    if kind not in (_PLUS_ONE, None) or not body.creature:
        return None
    path = key.path
    asked = pa.Asked(
        name := f"{tree.name}|{at}",
        ability_key(tree, at, unit),
        "activated" if one.when == "activation" else "triggered",
        mode=int(path[path.index(_MODES) + 1]) if _MODES in path else None,
        optional=one.when == "resolution",
    )
    got = Price(name, one.what, one.leaf, one.count)
    turns, points = _bought(card, asked, board)
    if not turns:
        return replace(got, word=_why_not(card, asked, board))
    # "remove a counter" of a card that enters with another kind alone: that kind
    if (
        kind is None
        and entering_counters(tree, None) is not None
        and entering_counters(tree, _PLUS_ONE) is None
    ):
        return replace(got, word=OTHER_KIND)
    # taken off for mana: paid only where the mana had a use (G789 (5))
    if _makes_mana(unit):
        turns = pa.with_a_use(card, (name, asked.ability), turns, board)
    # a counter is one more power and one more toughness (CR 122.1a)
    size, step = body.size or 0, _BOTH * (one.count or 1) * _each_of(unit)
    if size == _printed(card):
        size += step  # the size read holds no counter: the one taken off was on it
    fly, left, off = bp.class_of(body), size - step, step / _BOTH

    def worth(turn: int) -> float:
        if left <= 0:  # its last toughness: the whole creature (CR 704.5f)
            return bp.size_worth("yours", fly, size, turn, stock=True)
        return bp.step_at("yours", fly, left, off, off, turn, stock=True)

    paid = sum(n * worth(turn) for turn, n in turns)
    return _charged(replace(got, word=COUNTER), card, turns, paid, board, points=points)


def _kept(
    card: dict, tree: ConceptTree, at: int, key: TermsKey, one: Payment, board: Board
) -> Price:
    """Cumulative upkeep's mana (CR 702.24a): one more each upkeep it is still out."""
    base = getattr(_leaf(tree.units[at], key, one), "base", None)
    each = cost_mana_value(getattr(base, "cost", base)) or 1
    paid = uses = 0.0
    for cast, weights in arrival_profiles(printed_value(card), board, stays_as(card)):
        for turn, share in weights:
            if turn > cast:
                uses += share
                paid += share * (turn - cast) * each * tapped_price_on(turn, "use")
    name = f"{tree.name}|{at}"
    return Price(name, KEPT, one.leaf, one.count, uses, -paid, UPKEEP)


def _ends_its_land(tree: ConceptTree, at: int) -> bool:
    return land_uses.gives_up(ability_use_kind(tree, tree.units[at]))


def _land_exiled(
    card: dict, tree: ConceptTree, at: int, one: Payment, board: Board
) -> Price:
    """A land whose own ability exiles it: a land a use, as one sacrificed is
    (``paid.given``, whose links know a sacrifice alone)."""
    name = f"{tree.name}|{at}"
    asked = pa.Asked(name, ability_key(tree, at, tree.units[at]), "activated")
    own = sum(n for _t, n in _line_turns(card, tree.name, at, board))
    used = own * pa.share(card, asked, board, own)
    word = LAND_GONE if used else _why_not(card, asked, board)
    return Price(name, ITSELF, one.leaf, one.count, used, -used, word)


def _unpaid(
    card: dict, tree: ConceptTree, at: int, one: Payment, board: Board
) -> Price | None:
    """A price another family's figure holds, where it is not paid; ``None`` where it
    is."""
    unit = tree.units[at]
    asked = pa.Asked(
        name := f"{tree.name}|{at}",
        ability_key(tree, at, unit),
        "activated" if unit.kind == "Activated" else "triggered",
        optional=one.when == "resolution",
    )
    buys = pa.bought(card, asked, board).what
    word = NOTHING_BOUGHT if buys == (NOTHING_BOUGHT,) else ""
    if (
        one.what == LIFE
        and "life" not in buys
        and asked.ability in pa.declined(card, board)
    ):
        word = word or OPEN
    return Price(name, one.what, one.leaf, one.count, word=word) if word else None


def _price_of(
    card: dict, tree: ConceptTree, at: int, key: TermsKey, one: Payment, board: Board
) -> Price | None:
    """The price a payment of the unit at ``at`` is here, ``None`` for one another
    family's figure holds."""
    if one.what == TAPPED and one.leaf == _TAP_LEAF:
        return _tapped(card, tree, at, key, one, board)
    if one.what in (OWN_COUNTERS, OTHER_COUNTERS) and one.leaf == _COUNTER_LEAF:
        return _counter(card, tree, at, key, one, board)
    if one.what == YARD:
        return Price(f"{tree.name}|{at}", YARD, one.leaf, one.count, word=YARD_FREE)
    if one.what == KEPT and one.leaf == _UPKEEP_LEAF:
        return _kept(card, tree, at, key, one, board)
    if (
        one.what == OWN_TAP
        and tree.is_type("Creature")
        and not at_instant_speed(tree, tree.units[at])
    ):
        return Price(f"{tree.name}|{at}", OWN_TAP, one.leaf, None, word=ITS_OWN_TAP)
    if one.what == ITSELF and one.leaf == _EXILED and _ends_its_land(tree, at):
        return _land_exiled(card, tree, at, one, board)
    if one.what in _GIVEN and one.when in ("activation", "resolution"):
        return _unpaid(card, tree, at, one, board)
    return None


def _foraged(tree: ConceptTree) -> list[Price]:
    """The forage a line has you do (CR 701.61a): no payment of the line's typed terms,
    for what waits on it stands on another line ("Whenever you forage")."""
    return [
        Price(f"{tree.name}|{index}", YARD, _FORAGE, None, word=FORAGE_FREE)
        for index, unit in enumerate(tree.units)
        if any(tag_of(effect.node) == _FORAGE for effect in unit.effects)
    ]


def _second_cast_taps(card: dict, board: Board) -> list[Price]:
    """The creatures a second cast taps in place of its mana ("Flashback—Tap three
    untapped creatures you control"). A sorcery's are tapped after combat, as often as
    the spell is cast again (``impact.cast_again``): their block alone (G789 (1))."""
    out: list[Price] = []
    for record in phase_records_for(str(card.get("oracle_id") or "")):
        for held in record.get("keywords") or ():
            for kind, cost in held.items() if isinstance(held, dict) else ():
                data = cost.get("data") if isinstance(cost, dict) else None
                if not isinstance(data, dict) or data.get("type") != _TAP_LEAF:
                    continue
                many = (data.get("requirement") or {}).get("count")
                unit = f"{record['name']}|{kind}"
                got = Price(unit, TAPPED, _TAP_LEAF, many, word=FOR_A_CAST)
                out.append(_tapped_again(card, record["name"], got, board))
    return out


def _tapped_again(card: dict, face: str, got: Price, board: Board) -> Price:
    """``got``, the taps that buy a second cast of the sorcery ``face``, with its
    figure; one of an instant, or of a cost nobody typed, keeps its word."""
    again = second_cast(card, printed_value(card))
    sorcery = any(t.name == face and "Sorcery" in t.card_types for t in trees_for(card))
    if again is None or again.cost is None or not sorcery or not got.count:
        return got
    own = own_counts.of(card) if board.own_counts else None
    on = own_counts.once(card, cast_again(board, again.cost, again.kind, own))
    kind = arrival_class(stays_as(card))
    turns = [
        (turn, share * on.reaches[turn])
        for turn, share in on.arrival.turns(again.cost, on.reaches, kind)
    ]
    paid = sum(n * got.count * bp.crew_rent("yours", 1, turn) for turn, n in turns)
    return replace(
        got,
        uses=sum(n for _t, n in turns),
        value=-_half() * paid,
        word=AFTER_COMBAT,
    )


def _of_casts_allowed(tree: ConceptTree) -> list[Price]:
    """What a permission to cast cards from another zone asks for each of them ("by
    sacrificing a creature in addition to paying its other costs"): no line counts those
    casts by what they cost. The card's own return is charged where it is counted
    (``enters.EnterLink``: a card, life, a permanent)."""
    out: list[Price] = []
    for index, unit in enumerate(tree.units):
        permission = getattr(getattr(unit.node, "mode", None), "inner", None)
        extra = getattr(permission, "extra_cost", None)
        own = tag_of(getattr(unit.node, "affected", None)) == "SelfRef"
        for leaf in iter_cost_leaves(getattr(extra, "cost", None)):
            tag = tag_of(leaf) or ""
            what = _ASKED.get(tag, ELSE)
            if not (own and tag in _ASKED):
                name = f"{tree.name}|{index}"
                out.append(Price(name, what, tag, None, word=A_CAST_ALLOWED))
    return out


def _life_for_a_cut(card: dict, board: Board) -> list[Price]:
    """The life you may pay to have your spells cost less (``CostLink.extra``), once
    for each cut whose mana had a use."""
    out: list[Price] = []
    for link in card_cost_links(card):
        what, _colon, life = link.extra.partition(":")
        cut = (link.amount or 0) + len(link.shards)
        if not (link.optional and link.whose == "yours" and what == LIFE and cut):
            continue
        saved = dict(link_parts(card, link, board)).get("yours_used")
        uses = saved.value / cut if saved is not None else 0.0
        lost = -uses * int(life)
        out.append(Price(link.unit, LIFE, link.verb, int(life), uses, lost, FOR_A_CUT))
    return out


def prices(card: dict, board: Board) -> tuple[Price, ...]:
    """Every price of ``card`` no effect's number holds, one a line and kind; of a part
    of the card (``card_reads.part_of``), those its own lines ask."""
    full = whole(card)
    out: list[Price] = []
    for tree in trees_for(full):
        for key, one in terms(tree).payments.items():
            if (at := _place(tree, key)) is None:
                continue
            if (got := _price_of(full, tree, at, key, one, board)) is not None:
                option = _option(full, f"{tree.name}|{at}", key)
                out.append(replace(got, option=option))
        out += [*_keyword_taps(full, tree, board), *_of_casts_allowed(tree)]
        out += _station_taps(full, tree, board)
        out += _foraged(tree)
    out += [*_second_cast_taps(full, board), *_life_for_a_cut(full, board)]
    return of_part(card, tuple(out))


#: The words of a price that has no figure (:func:`no_figure_says`), and what it takes.
NO_FIGURE = "a price no figure holds"
_TAKES = {
    TAPPED: "other permanents of yours tapped",
    YARD: "cards of your graveyard exiled",
    OWN_COUNTERS: "of its own counters removed",
    OTHER_COUNTERS: "counters removed from permanents of yours",
    OWN_TAP: "the creature itself tapped",
    ELSE: "cards or counters of yours",
}


def no_figure_says(card: dict, board: Board) -> tuple[str, ...]:
    """The prices ``card`` asks that no family's figure holds, one a line of the card,
    each with why. Words for a reader; nothing here is a number."""
    out: list[str] = []
    other = beside_price(card)
    held = board.own_counts and own_counts.of(card) is not None
    if other is not None and other.gives and not held:
        # (where its own casts are read, ``families.price_paid`` holds it)
        out.append(f"{NO_FIGURE}, {card['name']}: {IN_PLACE}")
    for one in prices(card, board):
        if not one.value:
            count = "" if one.count is None else f"{one.count} "
            face, _bar, unit = one.unit.rpartition("|")
            takes = _GIVEN.get(one.what) or f"{count}{_TAKES[one.what]}"
            if one.leaf == _SADDLE:  # its number is their power (CR 702.171a)
                takes = f"creatures of yours with power {count}tapped"
            out.append(f"{NO_FIGURE}, {face} unit {unit}: {takes} ({one.word})")
    return tuple(dict.fromkeys(out))


__all__ = [
    "AFTER_COMBAT",
    "AT_THEIR_END",
    "BLOCK",
    "CAPPED",
    "COUNTER",
    "CREW",
    "FOR_A_CAST",
    "FOR_A_CUT",
    "GIVEN_UP",
    "IDLE_PAYS",
    "IN_PLACE",
    "ITSELF",
    "ITS_OWN_TAP",
    "LAND_GONE",
    "LIFE",
    "NOTHING_BOUGHT",
    "NO_FIGURE",
    "OPEN",
    "OTHER_KIND",
    "THE_BODYS",
    "UNTAPPED_AGAIN",
    "UPKEEP",
    "Price",
    "no_figure_says",
    "prices",
]
