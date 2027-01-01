"""PAID AS OFTEN AS USED: what an ability gives up of yours, and how often (ADR-0070's
amendment "one use, one payment").

A PAYMENT is a permanent or a card of your own given up for what follows: a cost ("{1},
Sacrifice this creature: ...", an additional cost of a spell; CR 118.1, 601.2h, 602.2b)
or an action an "if you do" waits on (CR 118.12). It is made once a use, so its count
reads the uses the numbers give what it buys, never more: the smaller of the payment's
own reading and the most uses any family counts, times what one use gives up. Where all
it buys is read at the condition value because it waits on the payment, so is the
payment (:attr:`Bought.chance`).

The most, never the sum: an ability that buys two things pays once, and one with OPTIONS
as often as any of them can be used (:func:`_any_of`: their chances independent), never
more often than it comes. A save of the ability's own card is counted only where it met
an answer: where it buys nothing else, the payment is made at the ability's own uses
(:attr:`Bought.saves`). A turning to the card's other face that was counted on the
card itself is paid as often as it was counted. What only kills is paid for as often as
it kills, whether or not the creature comes back; a spell's price with every cast. Where
nothing the ability buys has a number, or one of the numbers hands over no uses
(``families.Family.used``), the payment keeps its own rate and says so
(:data:`OWN_RATE`). It is a LOSS, one figure apart from every other of yours
(:data:`PAID`), never netted against what it buys.

The readers that WANT the permanent gone (a sacrifice or death theme's page, a death
need: ``impact.impact`` with no ``counted``) read the ability's own rate: there the
death is one more thing it buys, by the deck's own payoff.

A permanent that is no creature is a price too (ADR-0070's amendment "lands, tokens,
artifacts and life given up"), read into a part of its own kind (:func:`given`):
a use gives up what its cost counts (``DeathLink.gives``). A price that a creature or
something else can pay takes the something else where the board holds one on the turn
of the use, else the creature (:func:`split`). A price any permanent can pay takes a
land where nothing cheaper is there, never a creature. A card's own end has no figure
but for a land's: a land given up for its own ability is a land less from that turn, as
any other of yours, unless a land comes for it (``land_uses``). None has a token given
up for its own granted ability, nor a land the mana number already takes off what the
use brings. A life payment is a price as well (:func:`of_a_life`),
and buys nothing."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, NamedTuple

from mtg_utils._analysis.links import land_uses, own_counts, picks
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.cost_changes import FREE_CAST
from mtg_utils._analysis.links.effect_events import TAPS_ITSELF
from mtg_utils._analysis.links.labels import blinks
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from mtg_utils._analysis.links.boosts import BoostLink
    from mtg_utils._analysis.links.deaths import DeathLink
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._analysis.links.life import LifeLink
    from mtg_utils._analysis.links.mana import ManaLink

#: The part a payment's figure stands under, before its kind.
PAID = "yours: paid"
#: The words of a payment's figure: what it was paid for, or that it keeps its own rate.
PAID_FOR = "paid for"
TURNED = "its other face, as often as counted"
OWN_RATE = "paid at the ability's own rate: nothing it buys says how often it is used"
#: The same where all it buys is a save of its own card (:attr:`Bought.saves`).
SAVES_RATE = "paid at the ability's own rate: its save counts where it met an answer"
#: What the price of an equip buys (:func:`boost_impact.equips_paid`).
EQUIPS = "its equips: one with a creature there, one more each time its creature left"
#: The word of a price that is not paid: all it buys reads 0, and 0 is the answer.
NOTHING_BOUGHT = "not paid: nothing it buys is counted"
#: The words of a creature its own ability brings home (:func:`brings_itself_home`), and
#: the row that says how often it does.
BROUGHT_HOME = "brought home by its own ability: sometimes"
HOME_ROW = "R2E.home.n2"
#: The verb of an exploit's sacrifice, and what it buys (:func:`_exploits`).
EXPLOIT = "Exploit"
EXPLOITED = "its exploit"
#: The kinds of a price that is no creature, and the creature it may fall back on.
LAND = "land"
TOKEN = "token"
ARTIFACT = "artifact"
ENCHANTMENT = "enchantment"
CREATURE = "creature"

#: The end of the key of a choice between two prices (``choices``).
PRICE = "|price"
_YOURS = frozenset({"yours", "self"})
_NOTHING = float("inf")
#: The narrowings of a price the supply's columns still cover ("an artifact other than
#: <this>": the columns count the deck's others).
_READ = frozenset(
    {"Non:Land", "Non:Creature", "HasSupertype:Legendary", "DistinctFrom"}
)
#: How the supply names a column of artifact tokens of one kind (``tok_food``).
_NAMED_TOKEN = "tok_"


#: Uses by own turn of a seen copy.
Turns = tuple[tuple[int, float], ...]


@dataclass(frozen=True)
class Asked:
    """A payment no family has a link of, as :func:`bought` reads one: a price of the
    ability ``ability`` of the unit ``unit``."""

    unit: str
    ability: str
    delivery: str
    #: Which mode of a modal ability is paid for, ``None`` for the whole ability.
    mode: int | None = None
    optional: bool = False
    conditional: bool = False
    whose: str = "yours"
    use_kind: str = ""
    spends: tuple[tuple[str, int], ...] = ()


class Bought(NamedTuple):
    """What an ability's payment buys: the most uses a family's number counts
    (``None``: no number, or one that hands over none) and the families' labels."""

    uses: float | None
    what: tuple[str, ...]
    #: The share of those uses the numbers count what it buys on: the condition value
    #: where all of it waits on the payment itself ("you may sacrifice an artifact. When
    #: you do, ..."), and so the share of them that pay.
    chance: float = 1.0
    #: Whether the uses are COUNTED on the card itself, a turning to its other face
    #: (``back_face.counted``): it is paid as often as that, the payment's own reading
    #: aside (G760 (3)).
    counted: bool = False
    #: Whether all it buys is a save of its own card, which its number counts only where
    #: an answer was met: a use that met none is paid for all the same (CR 602.2b), so
    #: the uses are the ability's own (G778 (1)).
    saves: bool = False


def is_payment(link: DeathLink) -> bool:
    """Whether a leave link is a permanent of yours given up as a price: a cost, what
    an "if you do" waits on (``DeathLink.paid_on_resolution``), or the creature an
    exploit may take for its "when this creature exploits a creature" (CR 702.110a)."""
    offered = link.paid_on_resolution or link.verb == EXPLOIT
    return link.whose in _YOURS and (link.role == "cost" or offered)


def is_given_up(role: str, got: Any) -> bool:  # noqa: ANN401 - any family's link
    """Whether ``got``, a link of ``role`` in its family, is part of what a line is paid
    with: a cost, what an "if you do" waits on, a discard or life of yours."""
    paid = role == "cost" or getattr(got, "paid_on_resolution", False)
    return paid or _pays(got) or _life_paid(got)


def _pays(link: Any) -> bool:  # noqa: ANN401 - any family's link
    """Whether an effect link is itself something you give up: a discard of yours."""
    return getattr(link, "route", "") == "discard" and link.whose == "yours"


def _is_handed(link: Any) -> bool:  # noqa: ANN401
    return str(getattr(link, "delivery", "")).startswith("granted")


def bought(card: dict, link: Any, board: Board) -> Bought:  # noqa: ANN401
    """What the ability of ``link``, a payment, buys on ``board``, over the registry's
    families (:class:`Bought`): the links of the payment's own unit, or of its ability's
    key where a family's link names no unit."""
    from mtg_utils._analysis.links import ability_boost_impact as ab
    from mtg_utils._analysis.links import animated, at_once, back_face, fed, gates
    from mtg_utils._analysis.links import boost_impact as bi
    from mtg_utils._analysis.links import families as fa
    from mtg_utils._analysis.links import impact as im
    from mtg_utils._analysis.links import noncreature_impact as nc
    from mtg_utils._analysis.links import save_impact as sv
    from mtg_utils._analysis.links.boosts import card_boost_links
    from mtg_utils._analysis.links.draw_impact import link_cards

    row = fa.by_name("leave" if hasattr(link, "role") else "draw")
    unit = row.unit(link)
    if board.face is not None and board.face.comes:
        paying = gates.unit_named(card, unit)
        if paying is not None and back_face.turns_over(paying):
            return Bought(im.comings(card, board), (TURNED,), counted=True)
    equips = bi.equips_paid(card, unit, board)
    if equips is not None:
        return Bought(equips, (EQUIPS,), counted=True)
    if getattr(link, "verb", "") == EXPLOIT:
        exploits = _exploits(card, board)
        return Bought(exploits, (EXPLOITED,) if exploits is not None else ())
    # what the line does: whether it waits on the payment, its option, its family's
    # word, its uses, what it kills (none for another effect)
    does: list[tuple[bool, Any, str, float | None, float | None]] = []
    arms: dict[Any, int] = {}  # by its "instead", the first arm read a gate at a time
    placed: set[int] = set()  # those whose uses are the events they count
    taken: set[int] = set()  # those whose own count holds that the price was paid
    beside: set[int] = set()  # events read beside a counted effect
    # a one-turn boost whose uses are those it is paid for already
    priced = False
    needless: list[str] = []  # a save that nothing is seen to ask for
    zeros, gap = False, False  # an effect worth 0; one no number reads yet
    # the saves of its own card, by the answers they met
    saves: list[tuple[bool, Any, str, float | None, float | None]] = []
    # an ability an Aura or Equipment hands out buys what IT does, not the boost its
    # line gives beside it (Lunarch Mantle's +2/+2)
    handed = _is_handed(link) and any(
        _is_handed(got) and got.unit == unit for got in card_boost_links(card)
    )
    for fam in fa.FAMILIES:
        if fam.counted is None or fam.value is None or fam.name == "body":
            continue  # (the tokens counted are those whose bodies it buys)
        for side in fam.sides:
            for got in fam.counted(card, side):
                at = fam.unit(got)
                mine = at == unit if at else getattr(got, "ability", "") == link.ability
                if not mine or fam.role(got) == "cost" or _pays(got) or _life_paid(got):
                    continue
                if _another_mode(link, got):
                    continue
                if side == "yours" and not _comes_back(got):
                    continue  # what it takes of yours is a gain only as it comes home
                if handed and not _is_handed(got):
                    continue
                if getattr(got, "what", "") == FREE_CAST:
                    continue  # the mana of a card the draw link already buys
                if getattr(got, "verb", "") == TAPS_ITSELF:
                    continue  # its own tap is a drawback, not what it is paid for
                found = fam.value(card, got, side, board, lambda _status: None)
                if not found:
                    why = fam.why(card, got, board) if fam.why else ""
                    if why == sv.NEVER_LEAVES:
                        needless.append(fam.label or fam.name)
                    elif why in fa.AMOUNT_UNREAD:
                        pass  # it has uses, though nobody knows how much of it
                    elif _worth_nothing(got, why):
                        zeros = True
                    elif not getattr(got, "paid_on_resolution", False):
                        gap = True  # (the payment itself is none)
                    if why not in fa.AMOUNT_UNREAD:
                        continue
                # (a line used only while its price is there: ``gates.on``)
                used = fa.times_used(fam, card, gates.on(got, card), side, board)
                if fam.name == "protection" and got.protects == "self" and used:
                    option = getattr(got, "option", None)
                    waits = bool(getattr(got, "conditional", False))
                    saves.append((waits, option, fam.label or fam.name, used, None))
                    continue
                if found and used is not None and _only_its_rider(link, got):
                    # as often as the tap finds a creature, "if you do" once
                    used = min(used, found) * board.conditional
                if used and _seen_first(card, link, got):
                    used *= link_cards(got).gained / (got.amount or 1)
                if found and _its_own_land(link):
                    used = _with_its_target(fam.name, got, used, found, card, board)
                if used is None and at_once.own_made(link):
                    # a number that hands over no uses: one thing a use (a card put)
                    parts = fam.parts(card, got, side, board) if fam.parts else ()
                    used = next((n for _p, u, n in parts if u == fam.units[0]), None)
                kills_here = None
                if found and fam.name == "leave" and side == "theirs":
                    # a creature that comes back was there to be taken all the same
                    kept = (
                        im.kept_away(card, got, board)
                        if got.creature
                        else nc.in_a_library(card, got, board, "theirs")
                    )
                    kills_here = found / (kept or 1.0)
                if used is None and (
                    used := _placed(fam.name, link, got, card, board, found)
                ):
                    placed.add(len(does))
                waits = getattr(got, "conditional", False)
                if used is None and waits and does and fam.name == "made body":
                    # what comes only of what it buys already ("if excess damage was
                    # dealt this way, amass Goblins X"): no use of its own
                    continue
                own = fam.name == "boost" and ab.ability_link(got, card)
                priced = priced or (own and bool(got.price))
                if getattr(got, "alongside", False):
                    beside.add(len(does))
                if own_counts.holds_its_offer(card, got, board) or own_counts.is_sized(
                    card, got, board
                ):
                    # its size is the mean over every use, those not paid for among
                    # them: the price is asked "may you" no second time
                    taken.add(len(does))
                if used and (group := _weighed_arm(card, got)) is not None:
                    if group in arms:
                        # the two arms of one "instead" share the price's uses between
                        # them: one payment buys either
                        first = does[arms[group]]
                        does[arms[group]] = (
                            *first[:3],
                            (first[3] or 0) + used,
                            first[4],
                        )
                        continue
                    arms[group] = len(does)
                does.append(
                    (
                        bool(waits) and not gates.waits_on_what_it_gives(got),
                        getattr(got, "option", None),
                        fam.label or fam.name,
                        used,
                        kills_here,
                    )
                )
    asked = _on_resolution(link) and any(waits for waits, *_rest in does)
    asks = board.conditional if asked and not priced else 1.0
    # (a count that holds the share that paid is at the chance already)
    chance = 1.0 if taken else asks

    def used_at(at: int, used: float | None) -> float | None:
        """``used`` with the chance to be asked below, or already taken off: an event
        counted is at the condition already."""
        held = at in placed or at in taken
        if not used or held == bool(taken):
            return used
        return used / asks if held else used * asks

    does = [
        (*one[:3], used_at(at, one[3]), one[4])
        for at, one in enumerate(does)
        # the payment is the counted effect's, an event beside it only where none is
        if at not in beside or len(beside) == len(does)
    ]
    if asked:
        # what the line gives without the payment is not bought ("create two tokens.
        # You may sacrifice a creature. If you do, draw a card")
        does = [one for one in does if one[0]]
    if needless and not does:
        return Bought(0.0, tuple(needless))
    if zeros and not (gap or does or saves) and not fed.feeds_a_line(card, unit):
        # nobody pays for nothing: 0 beside 0
        return Bought(0.0, (NOTHING_BOUGHT,))
    if not (gap or does or saves) and _wakes_it(card, unit):
        return Bought(None, (animated.SOURCES[animated.WOKEN],))
    rate = fa.times_used(row, card, link, "yours", board) if row.name == "leave" else 0
    if saves and all(waits for waits, *_rest in does):
        # nothing else, or a rider some uses bring ("if the sacrificed creature was a
        # Human"): no number counts every use
        own_uses = _its_own_uses(card, unit, board) or rate
        said = tuple(dict.fromkeys(word for _waits, _option, word, *_rest in saves))
        return Bought(own_uses or None, said, saves=True)
    # beside another effect a save is one more thing a use may be for ("Choose one -")
    does += saves
    said = tuple(dict.fromkeys(word for _waits, _option, word, *_rest in does))
    paid = _logged(card, link, unit, board, read=True) if does else None
    if paid is not None:
        return Bought(paid, said, counted=True)
    most: dict[Any, float] = {}
    kills: dict[Any, float] = {}  # what each option kills
    more: set[Any] = set()  # the options that buy something else too
    for _waits, option, _word, used, found in does:
        most[option] = max(most.get(option, 0.0), used or 0.0)
        if found is None:
            more.add(option)
        else:
            kills[option] = max(kills.get(option, 0.0), found)
    for option in kills.keys() - more:
        if getattr(link, "delivery", "") != "spell":
            # what only kills: nobody pays for a use that finds nothing to kill (a
            # spell's price is paid with every cast)
            most[option] = min(most[option], kills[option] / chance)
    known = does and all(used is not None for *_kind, used, _kills in does)
    uses = _any_of(list(most.values()), rate or 0.0) if known else None
    if handed or not does:
        logged = _logged(card, link, unit, board, read=False)
        if logged is not None:
            uses = logged if uses is None else min(uses, logged)
    return Bought(uses, said, chance)


def _weighed_arm(card: dict, got: Any) -> Any:  # noqa: ANN401 - any family's link
    """What names the "instead" ``got`` is one arm of, where a gate reads the arm at its
    own chance already (its uses are that share of the line's); ``None`` for any other
    link, whose arms are each read at the line's uses."""
    from mtg_utils._analysis.links import gates

    branch = getattr(got, "branch", ())
    found = [b.group for b in branch if b.kind in ("instead", "otherwise")]
    if len(found) != 1 or not getattr(gates.on(got, card), "waits_for", ()):
        return None
    return (got.unit, found[0])


def _seen_first(card: dict, link: Any, got: Any) -> bool:  # noqa: ANN401
    """Whether the card that ``link``, a payment made as the ability resolves, buys
    leave to play lies there to be seen before it is made ("exile the top card of that
    player's library. Then you may sacrifice another creature or artifact. If you do,
    you may play the exiled card this turn"; CR 608.2c): it is made only for a card that
    is played."""
    from mtg_utils._analysis.links.gates import unit_named

    steps = getattr(link, "instruction", "").split("|")[2:-1]
    unit = unit_named(card, getattr(got, "unit", ""))
    if getattr(got, "route", "") != "play" or not _on_resolution(link) or unit is None:
        return False
    node, before = unit.node, []
    for step in steps:
        before.append(tag_of(getattr(node, "effect", None)))
        node = getattr(node, step, None)
    return "ExileTop" in before


def _logged(
    card: dict,
    link: Any,  # noqa: ANN401 - any family's link
    unit: str,
    board: Board,
    *,
    read: bool,
) -> float | None:
    """How often the line ``unit`` of ``link``, a payment, was paid by its own count:
    every logged use was paid for (CR 602.2b), whatever it then found. ``read``: whether
    a number of what it buys has a reading of its own; the count then stands only where
    it takes our reading's place and that number reads it too (G793). Else (an Aura
    moved for another permanent) there is no reading of the purchase to hold it to
    (G793 (2)), and the count, a ceiling as well, is the most it is paid. ``None``: no
    count, or one that does not hold that (an offer whose taken share nobody counted, a
    line the log lists short)."""
    from mtg_utils._analysis.links import prices

    held = getattr(own_counts.where_read(card, link, board), "own_use", None)
    if held is None or (held.accepted is None and _on_resolution(link)):
        return None
    if read:
        stands = held.holds and prices.bought_by_its_count(card, unit, board)
    else:
        short = held.mark in (own_counts.AT_LEAST, own_counts.REST, own_counts.KIND)
        stands = not short and not _uncounted(card, link, board)
    return sum(held.uses) * held.taken * held.ceiling_times if stands else None


def _exploits(card: dict, board: Board) -> float | None:
    """How often the exploit of ``card`` gives a creature up: as often as its "when this
    creature exploits a creature" goes off, which is each time it did (CR 702.110b).
    ``None``: it has no such line."""
    from mtg_utils._analysis.links import effect_events_impact as ei

    exploited = [
        ei.unit_uses(card, tree.name, index, board)
        for tree in trees_for(card)
        for index, unit in enumerate(tree.units)
        if unit.trigger_event == "exploited"
    ]
    return max(exploited, default=None)


def _worth_nothing(got: Any, why: str) -> bool:  # noqa: ANN401 - any family's link
    """Whether 0 IS the number of what a payment buys, by its family's word: a counter
    or a pump that gains the body nothing, a fighter nothing would hurt, a Treasure for
    the mana it cost. Mana of another colour is no such answer (it fixes, uncounted)."""
    from mtg_utils._analysis.links import ability_boost_impact as ab
    from mtg_utils._analysis.links import boost_impact as bi
    from mtg_utils._analysis.links import fight_impact as fi
    from mtg_utils._analysis.links import mana_use as mu
    from mtg_utils._analysis.links import trick_impact as tr

    if why == mu.NO_NET:
        return getattr(got, "kind", "") == "token"
    return why in {
        bi.NO_GAIN,
        tr.SMALL_PUMP,
        ab.KEEPS_ITS_SIZE,
        ab.ABOVE_ITS_WORTH,
        fi.UNHURT,
    }


def _buys_more(card: dict, unit: str) -> bool:
    """Whether a line does something besides its boost: another family has a link on it,
    whatever that reads; or its price sets off another line of the card ("Whenever
    another nontoken creature dies, draw a card")."""
    from mtg_utils._analysis.links import families as fa
    from mtg_utils._analysis.links import fed

    for fam in fa.FAMILIES:
        if fam.counted is None or fam.name in ("body", "boost"):
            continue
        for side in fam.sides:
            for got in fam.counted(card, side):
                if fam.unit(got) == unit and not is_given_up(fam.role(got), got):
                    return True
    if fed.feeds_a_line(card, unit):
        return True
    face, _bar, index = unit.rpartition("|")
    return any(
        at == int(index)
        for tree in trees_for(card)
        if tree.name == face
        for line in tree.units
        for at, _said in fed.does_it(tree, line)
    )


def _least_price(card: dict, unit: str) -> Callable[[int], float] | None:
    """What one use of the line ``unit`` gives up of yours on own turn t, in points of
    win chance, where its controller may leave it be: the least it can be. A creature
    as a 1/1 token of that turn, the cheapest there is, as one tapped for a price is
    read (``body_presence.crew_rent``), for good; a card in hand and a point of life at
    the least of their measured worths (``data/general_inputs.json``, ``given_up``).
    What has no such figure is taken for nothing: a permanent that is no creature, an X
    of life, the card itself. ``None``: no price."""
    from mtg_utils._analysis.links import body_presence as bp
    from mtg_utils._analysis.links import draw_impact as di
    from mtg_utils._analysis.links import families as fa
    from mtg_utils._analysis.links import life_impact as lim
    from mtg_utils._analysis.links.impact import inputs

    worth = inputs()["given_up"]
    flat = 0.0
    leave, draw, life = (fa.by_name(name) for name in ("leave", "draw", "life"))
    for card_given in di.card_draw_links(card):
        may = di.is_price(card_given) or card_given.declinable
        if may and draw.unit(card_given) == unit and _pays(card_given):
            flat += worth["card"]["value"] * (card_given.amount or 1)
    for paid in lim.counted_links(card):
        if life.unit(paid) == unit and _life_paid(paid) and lim.chosen_use(paid):
            flat += worth["life"]["value"] * (paid.amount or 0)
    creatures = [
        (link, _kinds(link))
        for link in _payments(card)
        if leave.unit(link) == unit
        and is_payment(link)
        and link.whose == "yours"
        and link.creature
        and link.to in ("graveyard", "exile")
        and link.delivery != "spell"
    ]
    if not (flat or creatures):
        return None

    def at(turn: int) -> float:
        token = bp.size_worth("yours", "neither", 1 + 1, turn, stock=True, token=True)
        return flat + token * sum(
            max(0, 1 - sum(_there(kinds, turn).values()) if kinds else 1)
            * (link.amount or price(link))
            for link, kinds in creatures
            if not (kinds and kinds.land)
        )

    return at


def at_a_loss(card: dict, link: BoostLink, board: Board, points: float) -> bool:
    """Whether nobody would use a line for the boost it gives for a turn (``points`` a
    use): its price may be left out, the boost is all it buys (:func:`_buys_more`), and
    the least the price can be worth (:func:`_least_price`), over the turns the line is
    used, is more. A choice nobody would take is worth 0, never less (G770 (4), G793
    (1)): the boost then reads 0, and so does its price (:func:`bought`)."""
    from mtg_utils._analysis.links import effect_events_impact as ei

    face, _bar, index = link.unit.rpartition("|")
    if not index.isdigit() or _is_handed(link):
        return False
    price_on = _least_price(card, link.unit)
    if price_on is None or _buys_more(card, link.unit):
        return False
    turns = ei.unit_use_turns(card, face, int(index), board)
    used = sum(n for _turn, n in turns)
    return bool(used) and points * used < sum(n * price_on(t) for t, n in turns)


def _wakes_it(card: dict, unit: str) -> bool:
    """Whether the ability of the unit named ``unit`` is another way to wake a Vehicle
    than its crew, a gain its own body counts (``animated``)."""
    from mtg_utils._analysis.links import animated

    how = animated.becomes(card)
    if how is None or how.kind != animated.WOKEN:
        return False
    _face, _bar, index = unit.rpartition("|")
    return index.isdigit() and int(index) in how.units


def _another_mode(link: Any, got: Any) -> bool:  # noqa: ANN401 - any family's link
    """Whether ``got`` stands in another mode than the one ``link`` pays for ("choose
    one: put a counter on it; or remove a counter ... If you do, draw a card")."""
    mode, option = getattr(link, "mode", None), getattr(got, "option", None)
    return mode is not None and option is not None and option.option != mode


def _its_own_uses(card: dict, unit: str, board: Board) -> float:
    """How often the ability of the unit named ``unit`` is used, read off its own line
    alone (``effect_events_impact.unit_uses``): what it pays with is asked for there."""
    from mtg_utils._analysis.links import effect_events_impact as ei

    face, _, index = unit.rpartition("|")
    return ei.unit_uses(card, face, int(index), board) if index.isdigit() else 0.0


def _placed(
    fam: str,
    link: Any,  # noqa: ANN401 - the payment, any family's link
    got: Any,  # noqa: ANN401 - what it buys
    card: dict,
    board: Board,
    found: float,
) -> float | None:
    """How often ``got``, whose number reads ``found``, comes where that number hands
    over no uses but counts an event a use: a creature's counters placed, a card put
    onto the battlefield, a printed number of tokens made, one of the events no other
    number reads. Nobody pays an ability's price for a card that is not there, or for
    counters with no creature to take them (CR 601.2c, 602.2b). ``None``: one use brings
    more than one, by a number no text prints, or ``link`` is a spell's own price, paid
    with every cast."""
    from mtg_utils._analysis.links import impact as im
    from mtg_utils._analysis.links.arriving_bodies import link_arrived
    from mtg_utils._analysis.links.boost_impact import link_boosted
    from mtg_utils._analysis.links.enters import beside_the_one
    from mtg_utils._analysis.links.families import EFFECT_EVENTS

    if getattr(link, "delivery", "") == "spell" and not _on_resolution(link):
        return None
    if fam == "boost" and got.held == "counter" and got.count and got.each_of == 1:
        if got.who not in ("self", "one"):
            return None
        return link_boosted(got, card, board).events / int(got.count) or None
    if fam == "enters" and (got.count == "one" or beside_the_one(got)):
        return sum(link_arrived(got, card, board).events[:-1]) or None
    if fam == EFFECT_EVENTS and (got.amount or 1) == 1:
        return found
    if fam == "token body" and got.count:
        return im.body_worth(card, got, board) / int(got.count) or None
    return None


def _comes_back(link: Any) -> bool:  # noqa: ANN401
    """Whether a leave link of yours is a gain: the card brought home to your hand, not
    where another arm of its instruction went first ("Otherwise, you may return this
    creature"), or a permanent of yours that leaves and comes back."""
    return _goes_home(link) or blinks(link)


def _goes_home(link: Any) -> bool:  # noqa: ANN401
    mine = link.whose == "self" and link.to == "hand" and link.role == "effect"
    return mine and not link.branch


def brings_itself_home(link: Any) -> bool:  # noqa: ANN401
    """Whether a leave link is a creature's own ability returning it to its owner's hand
    ("{1}{G}, {T}, Discard a card: Return this creature to its owner's hand"): what it
    gains stands on no number, so row :data:`HOME_ROW` says how often it is used."""
    return _goes_home(link) and link.creature and link.delivery == "activated"


def home_share(link: Any) -> float:  # noqa: ANN401
    """The share of its own uses a leave link is read at: row :data:`HOME_ROW`'s for a
    creature its own ability brings home, 1 for any other."""
    return qp.factor(qp.row(HOME_ROW)) if brings_itself_home(link) else 1.0


def share_lost(card: dict, link: DeathLink, board: Board) -> float:
    """The share of a leave link's own reading that is a loss of yours: its own uses'
    (:func:`home_share`), and for a creature that comes back, the turns it is away, as
    the opponents' are counted (``impact.kept_away``: of a creature returned to hand,
    what is lost is the turns until it is cast again). The card itself put away, or a
    price, is whole."""
    from mtg_utils._analysis.links import impact as im

    if link.whose == "self" or not link.creature or is_payment(link):
        return home_share(link)
    return im.kept_away(card, link, board)


def _life_paid(link: Any) -> bool:  # noqa: ANN401 - any family's link
    """Whether an effect link is life you pay: a price, like a discard."""
    return getattr(link, "route", "") == "pay" and link.whose == "yours"


def used_beside(card: dict, link: Any, board: Board) -> float | None:  # noqa: ANN401
    """How many times the OTHER effects of a boost's own ability are counted over a
    game, the most of them (what is given up for it is no effect of it): a boost bought
    by the same payment comes no more often than they do ("you may sacrifice an artifact
    or discard a card. If you do, draw a card and this creature gets +2/+0"); ``None``
    where no other effect of the ability holds a count of its uses by turn."""
    from mtg_utils._analysis.links import families as fa

    used = [
        fa.times_used(fam, card, got, side, board)
        for fam in fa.FAMILIES
        if fam.turns is not None and fam.counted is not None
        for side in fam.sides
        for got in fam.counted(card, side)
        if fam.unit(got) == link.unit
        and fam.role(got) != "cost"
        and not _pays(got)
        and not _life_paid(got)
        and not getattr(got, "paid_on_resolution", False)
        and not getattr(got, "alongside", False)
    ]
    return max((n for n in used if n), default=None)


def with_a_use(
    card: dict, places: tuple[str, ...], turns: Turns, board: Board
) -> Turns:
    """``turns`` of a price paid for mana, held to the mana that had a use, of the
    ability named one of ``places`` (its unit or its key): nobody pays for mana that
    empties unspent."""
    from mtg_utils._analysis.links import families as fa

    row, used = fa.by_name("mana"), sum(n for _t, n in turns)
    if row.counted is None or row.value is None or not used:
        return turns
    # (abilities of one {T} are used in turn: the most, never the sum)
    made = max(
        (
            row.value(card, got, None, board, lambda _s: None) / (got.amount or 1)
            for got in row.counted(card, None)
            if got.ability in places
        ),
        default=0.0,
    )
    return tuple((turn, n * min(1.0, made / used)) for turn, n in turns)


def _any_of(uses: list[float], rate: float) -> float:
    """How often an ability that comes ``rate`` times is used, of the ``uses`` each of
    its options would have alone (each at its full number, the owner's decision 122): as
    often as one or another finds what it needs, so an option that needs nothing takes
    every time it comes (Gorbag), and two narrow ones add up to what "artifact or
    enchantment" finds (Cankerbloom beside Cathar Commando)."""
    most = max(rate, *uses, 0.0)
    if not most:
        return 0.0
    return most * (1.0 - math.prod(1.0 - used / most for used in uses))


def _on_resolution(link: Any) -> bool:  # noqa: ANN401
    """Whether a payment is an action an "if you do" waits on, its own reading none that
    already says how often it is made. A life payment made as the ability resolves is
    one (``LifeLink.surface``: "you may pay 2 life. If you do")."""
    may = getattr(link, "paid_on_resolution", False) or getattr(link, "optional", False)
    on_resolution = (
        getattr(link, "route", "") == "pay"
        and getattr(link, "surface", "") == "resolution"
    )
    return (may or on_resolution) and not link.conditional


def _only_its_rider(link: Any, got: Any) -> bool:  # noqa: ANN401
    """Whether what a payment made as the ability resolves buys of a tap is what keeps
    the creature down ("Tap it, then you may sacrifice ... If you do, put a stun counter
    on" it, Vengeful Villagers): the tap itself comes without it (CR 608.2c)."""
    riders = getattr(got, "riders", ())
    return getattr(link, "role", "") == "effect" and any(r.conditional for r in riders)


def price(link: DeathLink) -> int:
    """How many permanents one use of a payment gives up where the link's own reading
    counts one a use: a price of N creatures (``DeathLink.sacrifices``). A link with
    an ``amount`` already reads it, and one that is no payment is one."""
    if not is_payment(link) or link.amount is not None:
        return 1
    return max(link.sacrifices, link.gives)


def counted(card: dict, board: Board) -> Callable[[DeathLink, float], float]:
    """What a link of ``card``'s gives up over a game, of its ``own`` reading: a
    payment's at most one a use of what it buys (module notes), then as many
    permanents as one use gives up (:func:`price`); any other link's as it is. A token
    given up for a token of the card's own is off the tokens it makes, once."""
    from mtg_utils._analysis.links.token_counts import counted_with_the_tokens
    from mtg_utils._analysis.links.ways import casualty_paid

    def read(link: DeathLink, own: float) -> float:
        if link.taken:
            # a casualty the card hands your spells: the share of those casts that pay
            own *= casualty_paid(link.taken)
        if link.delivery == "state" and link.whose == "self":
            return 0.0  # a Saga creature's own end: its body's stay stops there
        if counted_with_the_tokens(card, link):
            return 0.0
        if not is_payment(link):
            told = own and _said_by_its_body(card, link)
            return 0.0 if told else own * share_lost(card, link, board)
        if _a_land_will_do(link):
            return 0.0
        buys = bought(card, link, board)
        uses = buys.uses
        if uses is None and _uncounted(card, link, board):
            return 0.0
        logged = _logged(card, link, link.ability, board, read=False)
        if uses is None and logged is not None:
            own = min(own, logged)
        most = _NOTHING if uses is None else uses * (link.amount or 1)
        # a price names what is given up and finds it as often as it is paid: a
        # narrowing's weight ("two Saprolings", .1 of a creature) is a removal's
        # alone. A price it can do without (a Flare's other cost) and "you may sacrifice
        # a token" (its counted share: ``impact.asks_a_token``) keep their own reading
        named = bool(link.narrowed) and link.whose != "self"
        named = named and not (link.avoidable and link.delivery == "spell")
        a_token = link.role == "effect" and "Token" in link.narrowed
        named = named and not a_token and most != _NOTHING
        if a_token:
            # its counted share says whether one is there to give up: no second chance
            got = min(own, most * buys.chance)
        else:
            got = (most if named or buys.counted else min(own, most)) * buys.chance
        parts = split(card, link, board)
        if parts:
            got = min(got, parts.get(CREATURE, 0.0))
        return got * price(link)

    return read


def _a_land_will_do(link: DeathLink) -> bool:
    """Whether a price is a permanent of any kind put back in your hand ("return up to
    one other target permanent you control to its owner's hand. If you do, ..."): a land
    pays it and is played again, or a creature that does something as it enters; never a
    creature lost (:class:`Kinds`: what any permanent can pay takes a land)."""
    any_kind = "Permanent" in link.types and "Non:Land" not in link.narrowed
    return any_kind and link.to == "hand"


def _said_by_its_body(card: dict, link: DeathLink) -> bool:
    """Whether the body number already says that the card itself leaves: a sacrifice its
    own text forces, whose turn ends the body's stay (``CreatureBody.ends``: decayed,
    vanishing), one its controller brings on by what they choose to do
    (``own_limits.chosen_sacrifice``: a fourth pump, eight mana spent), and a shrink of
    itself by a count, whose size it reads by turn (nothing at 0; a 7/7 less a card in
    hand is no death). Said once: what is left is your OTHER creatures."""
    from mtg_utils._analysis.links import own_limits
    from mtg_utils._analysis.links.creature_body import card_body
    from mtg_utils._analysis.links.families import by_name
    from mtg_utils._analysis.links.gates import unit_named

    body = card_body(card) if link.whose == "self" else None
    if body is None or link.avoidable:
        # an option of its controller's is no loss of theirs: the line's own part
        return False
    if link.route == "shrink":
        return link.delivery == "static" and link.amount is None
    if link.route != "sacrifice":
        return False
    if body.ends is not None:
        return True
    unit = unit_named(card, by_name("leave").unit(link))
    if unit is None:
        return False
    return own_limits.chosen_sacrifice(unit.node, unit.trigger_event or "")


class Kinds(NamedTuple):
    """What a price that is no plain creature can be paid with."""

    token: str  # the supply's column of the token it asks for, "" for none
    artifact: bool
    enchantment: bool
    land: bool


def _its_own_land(link: Any) -> bool:  # noqa: ANN401
    """Whether ``link`` is a land given up for its own ability, which brings no land."""
    mine = getattr(link, "whose", "") == "self" and getattr(link, "role", "") == "cost"
    return mine and land_uses.gives_up(link.use_kind)


def _with_its_target(
    fam: str,
    got: Any,  # noqa: ANN401
    used: float | None,
    found: float,
    card: dict,
    board: Board,
) -> float | None:
    """How often a land is given up for ``got``, of the ``used`` its curve has: nobody
    gives one up for a card that is not there (a target is chosen before the cost is
    paid: CR 601.2c, 602.2b; a search whose library holds none), for counters with no
    creature to put them on, or while the ability's own condition does not hold. A look
    at the top cards is paid for whatever it shows."""
    if fam == "draw" and used is not None:
        there = got.route == "to_hand" and got.takes and not got.looked
        if there or got.conditional:
            return min(used, found / max(1, int(got.amount or 1)))
    if fam == "boost" and used is None and got.held == "counter" and got.count:
        from mtg_utils._analysis.links.boost_impact import link_boosted

        return link_boosted(got, card, board).events / int(got.count)
    if used is not None and getattr(got, "conditional", False):
        from mtg_utils._analysis.links import gates

        # "Activate only if ...": as often as what it buys (threshold)
        met = gates.share(got, card, board)
        if met is not None and fam not in ("leave", "boost"):
            return used  # (its uses are on those turns alone: ``gates.gated``)
        return used * (board.conditional if met is None else met)
    return used


def _kinds(link: DeathLink) -> Kinds | None:
    """What ``link``, a price or a pick of yours (:func:`picks.yours`), may be paid
    with besides a creature. ``None``: no payment of yours that loses a permanent, the
    card itself (but a land for its own ability), what a granted ability has its bearer
    give up of itself, a plain creature, or a narrowing the supply has no column for."""
    from mtg_utils._analysis.links import noncreature_impact as nc

    if _its_own_land(link):
        return Kinds("", artifact=False, enchantment=False, land=True)
    types = set(link.types)
    handed = link.role == "cost" and link.delivery.startswith("granted")
    if (
        not (is_payment(link) or picks.yours(link))
        or link.whose != "yours"
        or link.of_all
        or link.back
        or link.to not in ("graveyard", "exile")
        or (handed and link.acts_on == "itself")
        or types <= {"Creature", "Planeswalker"}
    ):
        return None
    tokens = nc.supply()["supply"]["yours"]["start"]["1"]["tokens"]["share"]
    token = ""
    for one in (*link.narrowed, *link.arm):
        kind, _colon, name = one.partition(":")
        if one == "Token":
            token = token or "ae_tok"
        elif kind == "Subtype" and f"tok_{name.lower()}" in tokens:
            token = f"tok_{name.lower()}"
        elif one not in _READ and not (kind == "Subtype" and types == {"Land"}):
            return None
    wide = "Permanent" in types
    return Kinds(
        token,
        wide or "Artifact" in types,
        wide or "Enchantment" in types,
        ("Land" in types or (wide and not token)) and "Non:Land" not in link.narrowed,
    )


def _there(kinds: Kinds, turn: float) -> dict[str, float]:
    """The share of your boards on ``turn`` with a token, artifact or enchantment to
    give (a token artifact taken as independent of a nontoken one)."""
    from mtg_utils._analysis.links import noncreature_impact as nc

    def at(column: str) -> float:
        return nc.yours_with(column, turn)

    if kinds.token:
        return {TOKEN: at(kinds.token)}
    out: dict[str, float] = {}
    if kinds.artifact:
        out[ARTIFACT] = 1 - (1 - at("art")) * (1 - at("art_tok"))
    if kinds.enchantment:
        out[ENCHANTMENT] = (
            at("ae_any") - out[ARTIFACT] if kinds.artifact else at("ench")
        )
    return out


def takes_or_discards(card: dict, link: DeathLink) -> bool:
    """Whether a permanent given up is one way to pay a price a discard also pays, and
    no life or mana does (``having.permanent_arm``): a cost, or what you may do as the
    ability resolves."""
    from mtg_utils._analysis.links import having
    from mtg_utils._analysis.links.choices import price_arms
    from mtg_utils._analysis.links.families import by_name

    if not is_payment(link) or not link.avoidable:
        return False
    face, _bar, index = by_name("leave").unit(link).rpartition("|")
    tree = next((t for t in trees_for(card) if t.name == face), None)
    if tree is None or not index.isdigit():
        return False
    arms = {kind for arm in price_arms(tree, tree.units[int(index)]) for kind in arm}
    return having.CARD in arms and not arms & {*having.FOR_MANA, having.LIFE}


def _netted(card: dict, link: DeathLink) -> bool:
    """Whether the mana number already takes the land given up off what the use
    brings."""
    from mtg_utils._analysis.links import mana_use
    from mtg_utils._analysis.links.mana import card_mana_links
    from mtg_utils._analysis.links.mana_impact import is_early_land

    if land_uses.beside_a_fetch(link.use_kind):
        # the land the mana number nets is the one that goes for a land
        return False
    # an extra land play beside a land given up has no number (Hearthhull): nothing
    # there takes the land off; nor has a mana token its own land is given up for
    # (Treasure Vault), nor one that gives less than it costs (Redrock Sentinel's
    # Treasure: its use is the card drawn)
    own = _its_own_land(link)
    return any(
        m.lands_lost
        and m.ability == link.ability
        and not is_early_land(m)
        and not (own and m.kind == "token")
        and mana_use.link_word(m) != mana_use.ABOVE_ITS_PRICE
        for m in card_mana_links(card)
    )


def _uncounted(card: dict, link: Any, board: Board) -> bool:  # noqa: ANN401
    """Whether the payment is the price of a trigger whose share of firings paid no
    file counts (``ability_boost_impact.PRICE_WORD``): what it buys reads nothing, so
    what it gives up reads nothing too (one use, one payment)."""
    from mtg_utils._analysis.links import ability_boost_impact as ab
    from mtg_utils._analysis.links import counter_impact as ci
    from mtg_utils._analysis.links import families as fa
    from mtg_utils._analysis.links.boosts import card_boost_links
    from mtg_utils._analysis.links.countering import card_countering_links

    row = fa.by_name("leave" if hasattr(link, "role") else "draw")
    unit = row.unit(link)
    if any(
        lk.unit == unit and ci.held_stops(card, lk, board) == 0
        for lk in card_countering_links(card)
    ):
        return True  # a counter held in play that no stop is counted for
    return any(
        lk.unit == unit and ab.price_word(lk)
        for lk in card_boost_links(card)
        if ab.ability_link(lk, card)
    )


def split(card: dict, link: DeathLink, board: Board) -> dict[str, float]:
    """What one payment, or one pick of yours for nothing (:func:`picks.yours`), gives
    up over a game by kind, before :func:`price`; :data:`CREATURE` is what is left for
    one. Empty: no price this reads."""
    from mtg_utils._analysis.links import gates, having
    from mtg_utils._analysis.links import noncreature_impact as nc

    kinds = _kinds(link)
    turns = nc.card_use_turns(card, link, board, "yours") if kinds else ()
    own = sum(used for _turn, used, _takes in turns)
    if kinds is None or not own:
        return {}
    if kinds.land and not link.creature and _netted(card, link):
        return {}
    if picks.yours(link):
        # given up for nothing, whenever its condition holds
        met = gates.share(link, card, board)
        made = own * (link.amount or 1) * (1 if met is None else met)
        row = picks.counted(picks.on(card, link, board), board, yours=True)
        if row is None and link.creature and not picks.takes_none(link, board):
            # lands and tokens barred: a creature when nothing lesser is there
            row = {
                CREATURE: sum(
                    used * picks.a_creature(link, board, round(turn), yours=True)
                    for turn, used, _takes in turns
                )
                / own
            }
        if row is not None:
            return _as_counted(made, row, _there(kinds, turns[0][0]), kinds)
    else:
        buys = bought(card, link, board)
        uses = buys.uses
        if uses is None and _uncounted(card, link, board):
            return {}
        if uses is None:
            uses = _logged(card, link, link.ability, board, read=False)
        made = (own if uses is None else min(own, uses)) * (link.amount or 1)
        made *= buys.chance
    if takes_or_discards(card, link):
        # "sacrifice an artifact or discard a card": one of the two
        given_up = (
            used * having.permanent_arm(link.types, round(turn), board)
            for turn, used, _takes in turns
        )
        made *= sum(given_up) / own
    if not link.creature and not (kinds.land and kinds.artifact):
        if kinds.token:
            return {TOKEN: made}
        if kinds.land:
            return {LAND: made}
        return {ARTIFACT if kinds.artifact else ENCHANTMENT: made}
    out = dict.fromkeys(_there(kinds, 1), 0.0)
    for turn, used, _takes in turns:
        for kind, there in _there(kinds, turn).items():
            out[kind] += made * there * used / own
    if kinds.token.startswith(_NAMED_TOKEN) and not link.arm:
        # a Food is no creature: with none there the price is paid its other way
        # (forage's three cards of your graveyard), and no permanent is lost
        return out
    if TOKEN in out and link.creature:
        # one of the card's own is given first, where it is still there
        fits = frozenset({kinds.token.removeprefix(_NAMED_TOKEN)})
        its_own = min(made, _tokens_it_brings(card, fits, link, board))
        out[TOKEN] = max(out[TOKEN], its_own * qp.step("even"))
    elif board.own_counts and _creature_or_artifact(link, kinds):
        # "another creature or artifact": its own Treasure or 1/1 goes first too (where
        # a card's own counts are read), and the average board pays the rest
        fits = frozenset(kind.lower() for kind in link.types)
        its_own = min(made, _tokens_it_brings(card, fits, link, board))
        if its_own:
            first = its_own * qp.step("even")
            out = {kind: gone * (1 - first / made) for kind, gone in out.items()}
            out[TOKEN] = first
    out[LAND if kinds.land else CREATURE] = made - sum(out.values())
    return out


def _as_counted(
    made: float, row: Mapping[str, float], there: Mapping[str, float], kinds: Kinds
) -> dict[str, float]:
    """``made`` picks of yours by the counted ``row`` (``picks.counted``): creatures and
    lands as counted, the rest among the kinds there are, as often as each is there."""
    out = {CREATURE: made * row["creature"], LAND: made * row.get("land", 0.0)}
    rest, some = made - sum(out.values()), sum(there.values())
    out |= {kind: rest * share / some for kind, share in there.items() if some}
    return out if kinds.land else {k: v for k, v in out.items() if k != LAND}


def _creature_or_artifact(link: DeathLink, kinds: Kinds) -> bool:
    """Whether ``link`` is paid with a creature or an artifact, any of them."""
    return link.creature and kinds.artifact and not (kinds.land or link.narrowed)


def _tokens_it_brings(
    card: dict, fits: frozenset[str], link: DeathLink, board: Board
) -> float:
    """How many tokens of a type in ``fits`` the card's triggers bring ("When this
    creature enters, create a Treasure token"): without a price of their own, as an
    activated ability's are not, nor what ``link``, the payment, itself buys. A trigger
    other cards set off as often as the log has it for the decks that hold the card."""
    from mtg_utils._analysis.links import effect_events_impact as ei
    from mtg_utils._analysis.links import fed, gates
    from mtg_utils._card_ir.crosswalk.reads import fixed_count

    at = gates.unit_of(card, link)
    pays = "" if at is None else f"{at[0].name}|{at[1]}"
    brought = 0.0
    for tree in trees_for(card):
        for index, unit in enumerate(tree.units):
            named = f"{tree.name}|{index}"
            if unit.origin != "trigger" or named == pays:
                continue
            many = sum(
                fixed_count(getattr(effect.node, "count", None)) or 1
                for effect in unit.effects
                if fits & {one.lower() for one in fed.token_made(tree, effect.node)}
            )
            if many:
                uses = ei.unit_uses(card, tree.name, index, board)
                logged = own_counts.use(card, named) if board.own_counts else None
                if logged is not None and logged.set_off == own_counts.PRINTED_ONLY:
                    uses = max(uses, sum(logged.uses) * logged.taken)
                brought += many * uses
    return brought


def _payments(card: dict) -> tuple[DeathLink, ...]:
    from mtg_utils._analysis.links import impact as im
    from mtg_utils._analysis.links.deaths import card_leave_links
    from mtg_utils._analysis.links.ways import is_price

    return tuple(
        link
        for link in card_leave_links(card, im.side_share("yours"))
        # what a way to cast the card is paid with (a kicker, bargain, "or pay {4}") is
        # charged on the casts that pay it (``families.price_paid``); an arm of a price
        # you may pay another way is no loss either, but for the times a discard cannot
        # pay it
        if not is_price(card, link)
        and (not is_an_arm(link) or takes_or_discards(card, link))
    )


def is_an_arm(link: DeathLink) -> bool:
    """Whether a payment is one arm of a price with another way ("sacrifice a creature,
    discard a card, or pay 4 life")."""
    choice = link.option.choice if link.option else ""
    return is_payment(link) and choice.endswith(PRICE)


def given(card: dict, board: Board) -> dict[str, tuple[float, list[DeathLink]]]:
    """:func:`split` over the card's payments and its picks of yours for nothing
    ("sacrifice a permanent unless ...") by kind, a creature's part aside, each times
    :func:`price`, with the links it reads, on each way to cast the card
    (``ways.card_ways``: they share out one cast)."""
    from mtg_utils._analysis.links.ways import card_ways

    out: dict[str, tuple[float, list[DeathLink]]] = {}
    for way, on in card_ways(card, board):
        for link in _payments(way):
            for kind, value in split(way, link, on).items():
                if kind == CREATURE:
                    continue
                total, links = out.get(kind, (0.0, []))
                out[kind] = (total + value * price(link), [*links, link])
    return out


def share(card: dict, link: Any, board: Board, own: float) -> float:  # noqa: ANN401
    """The share of a payment's ``own`` uses that what it buys counts."""
    buys = bought(card, link, board)
    uses = buys.uses
    if uses is None and _uncounted(card, link, board):
        return 0.0
    if uses is not None and own and (buys.counted or uses < own):
        return buys.chance * uses / own
    return buys.chance


def of_a_discard(card: dict, board: Board) -> Callable[[Any, float], float]:
    """:func:`share` of ``card``'s optional discards (``draw_impact.Paid``)."""
    return lambda link, own: share(card, link, board, own)


def free_colour(made: ManaLink, card: dict) -> bool:
    """Whether the same {T} makes a colour without the life (Haunted Screen: {W} or
    {B} free, the other three paid): no count says how often a turn wants which."""
    from mtg_utils._analysis.links.mana import card_mana_links

    return any(
        one.ability == made.ability
        and one.kind == made.kind == "mana"
        and one.colors
        and not any(what == "life" for what, _n in one.spends)
        for one in card_mana_links(card)
        if one != made
    ) and any(what == "life" for what, _n in made.spends)


@dataclass(frozen=True)
class _OfALife:
    """``life_impact.Paying`` of one card on one board."""

    card: dict
    board: Board

    def __call__(self, link: LifeLink, own: float, /) -> float:
        from mtg_utils._analysis.links import life_impact as lim
        from mtg_utils._analysis.links.impact import stays_as

        paid = share(self.card, link, self.board, own)
        made = lim.mana_it_buys(link, self.card)
        if made is not None and free_colour(made, self.card):
            paid *= qp.step("even")  # a free colour beside the paid ones
        if made is None or made.kind == "token":
            return paid  # a token waits for its use
        if stays_as(self.card) == "other_land":
            return paid  # a land is tapped each turn
        held = with_a_use(self.card, (made.ability,), ((0, own),), self.board)
        return paid * held[0][1] / own if own else paid

    def buys_more(self, ability: str) -> bool:
        """A mill is none: "mill three cards. Then you may pay {1} and 3 life" mills
        all the same."""
        from mtg_utils._analysis.card_reads import whole
        from mtg_utils._analysis.links.families import FAMILIES
        from mtg_utils._analysis.links.life_impact import body_links_by_ability

        card = whole(self.card)
        return ability in body_links_by_ability(card) or any(
            getattr(link, "ability", "") == ability
            for fam in FAMILIES
            if fam.counted is not None and fam.name not in ("life", "mill")
            for side in fam.sides
            for link in fam.counted(card, side)
        )


def of_a_life(card: dict, board: Board) -> _OfALife:
    """:func:`share` of ``card``'s life payments (``life_impact.life_moved``)."""
    return _OfALife(card, board)


def declined(card: dict, board: Board) -> frozenset[str]:
    """The abilities whose life payment the life number declines: their controller's
    choice, and no number reads what they buy."""
    from mtg_utils._analysis.links import life_impact as lim

    paid = of_a_life(card, board)
    return frozenset(
        link.ability
        for link in lim.counted_links(card)
        if link.route == "pay"
        and lim.chosen_use(link)
        and not paid.buys_more(link.ability)
    )


def words(card: dict, links: list[DeathLink], board: Board) -> tuple[str, ...]:
    """The words of a payments' figure: what each was paid for, or its own rate."""
    out = []
    for link in links:
        if picks.yours(link):
            out.append(picks.word(card, link, board))
            continue
        got = bought(card, link, board)
        if got.what:
            out.append(f"{PAID_FOR}: {', '.join(got.what)}")
        if got.saves or got.uses is None:
            out.append(SAVES_RATE if got.saves else OWN_RATE)
    return tuple(dict.fromkeys(out))
