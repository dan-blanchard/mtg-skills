"""HOW MANY creature tokens one use makes, and HOW OFTEN a repeating maker's condition
holds (ADR-0070's amendment "how many tokens a card makes"; the coordinator's G592
(3)): what ``impact.body_worth`` reads for the token count and ``token_body_impact``
for the tokens' points, both on the own turn each token is made.

A NUMBER the text counts (``BodyLink.counts``) is its mean on that turn, by the one
reading every family asks (``how_many.levels_of``): the tokens are as many as the count,
so its mean is the whole answer. An ``{X}`` paid is the mana left after the card's other
cost, on the turns a card of its printed value is cast (``impact.printed_value``).
A CONDITION on a repeating maker (``BodyLink.asks``) holds at its counted share of
turns, and so does the second of an event in a turn (``BodyLink.later_event``). A
repeating maker under a condition NOTHING counts goes off ONCE, at the one condition
value, in the count and in its points alike (the owner's decision 220;
:func:`once_if_uncounted`, asked in one place, ``impact.body_worth``). A timing word
("during your turn") is no condition, and a price alone none: a price a trigger asks
first keeps its repeating reading in the count (one beside a condition does not) and
has no points, with a word, as a number of the card's own other copies has none. A
number nothing counts is one token. A count
or condition the card's own text brings about is not answered by an average deck's
figure (:func:`_own_supply`). The SIZE a token has as it is made
(:func:`bodies_on`) is read by the same counts, on the same turn. This module
holds no number but 0 and 1."""

from __future__ import annotations

from dataclasses import replace
from enum import IntEnum, auto
from functools import cache
from typing import TYPE_CHECKING, NamedTuple, cast

from mtg_utils._analysis.costs import X_COST_VALUE
from mtg_utils._analysis.links import fed, gates, having, how_many, how_often
from mtg_utils._analysis.links.holds import (
    ITS_KILLS,
    NOT,
    WITH_ITS_MANA,
    filter_arms,
    of_a_turn,
)
from mtg_utils._card_ir.crosswalk import tag_of
from mtg_utils._card_ir.crosswalk.core import ConceptTree, _iter_typed_nodes
from mtg_utils._card_ir.crosswalk.reads import (
    effect_wrapper_field,
    filter_core_types,
    filter_subtypes,
    fixed_count,
    list_field,
    normalised_keyword_name,
    replacement_event_tag,
    replacement_qty_mod,
    replacement_token_owner_scope,
    trigger_watched,
    unit_repeats,
)
from mtg_utils._card_ir.mirror.runtime import MISSING
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
    from typing import Any

    from mtg_utils._analysis.links.bodies import BodyLink, PricedEvent
    from mtg_utils._analysis.links.boosts import BoostLink
    from mtg_utils._analysis.links.creature_body import CreatureBody
    from mtg_utils._analysis.links.deaths import DeathLink
    from mtg_utils._analysis.links.how_many import Spread
    from mtg_utils._analysis.links.impact import Board, Stays
    from mtg_utils._analysis.links.token_bodies import TokenBodyLink

    type OnTurn = Callable[[int], float]

#: The events a condition asks of THIS TURN beside ``having``'s, by the row of
#: ``data/event_rates.json`` that counts them: a permanent of yours left the
#: battlefield (revolt), you cast a second spell.
LEFT = "leaves_any"
SECOND_SPELL = "second_spell"
SECOND_DRAW = "second_draw"
#: The kind of token whose spending is counted for the card that makes it.
TREASURE = "Subtype:Treasure"
#: You discarded a card this turn; or a player did ("if a player discarded"): the
#: one row, the opponent's turns at your own turns' share, by symmetry (stated).
DISCARDED = "discarded"
ANY_DISCARDED = "discarded:anyone"
#: An artifact of yours went to a graveyard from the battlefield (a priced trigger's).
ARTIFACT_GONE = "leaves_artifact"
#: The row of a price a trigger asks before it makes its token.
PRICE_ROW = "R2T.G9"
#: You attacked this turn (raid): ``data/turn_counts.json``'s ``attackers``.
ATTACKED = "attacked"
#: "Whenever you gain life": the row that counts it.
GAINED = "gained"
#: One token for each opponent.
OPPONENTS = "opponents"
#: One token for each other permanent with the card's own name.
OWN_COPIES = "own_copies"
#: How often one of them is out: stated (no file counts how many copies a deck runs).
OWN_COPIES_ROW = "R2T.S6.b3"
#: The narrowing "with a +1/+1 counter on it" and the counter, as the links write them.
PLUS_COUNTER = "P1P1"
PLUS_COUNTED = f"Counters:GE:1:{PLUS_COUNTER}"
#: A noncreature permanent of a type entered under your control, by its row.
ENTERED = {"Artifact": "enters_artifact", "Enchantment": "enters_enchantment"}
#: Why a second maker is not added to the first, as a sheet says it: the card's
#: alternative (``impact.sum_key``).
NOT_ADDED = "a second maker on an event nobody counted: not added to the first"
#: Two makers of one legendary token (``token_body_impact``).
ONE_AT_A_TIME = (
    "two makers of one legendary token, one of which stays (CR 704.5j): the better one"
)
#: What a removal's own side does not charge (:func:`counted_with_the_tokens`).
GIVEN_FOR_A_TOKEN = "given up for a token of its own: counted off the tokens it makes"
_EVENTS = {having.GAINED, LEFT, SECOND_SPELL, *ENTERED.values()}
#: The counts of an own turn's end a condition asks a number of: what happened that
#: turn, the cards in your hand, the creature cards in your graveyard.
COUNTED_AT_THE_END = (
    how_many.DIED,
    how_many.DRAWN,
    how_many.THEIR_LOSS,
    how_many.HAND,
    how_many.NONLAND,
    how_many.LAND_NAMES,
    having.BURIED,
)
_CREATURES = ("creatures", "creatures:others")
#: The core types a token's own line may give it beside "creature" (CR 111.10).
_CORE_TYPES = frozenset({"Artifact", "Creature", "Enchantment", "Land"})
#: The narrowing that names a creature type, as the removal links write it.
_OF_KIND = "Subtype:"
#: The predefined token whose uses were counted as its own (:func:`used_share`).
FOOD = "Food"


def _own_x(card: dict, link: BodyLink) -> tuple[int, float]:
    """(the ``{X}`` symbols, the other mana) of the cost whose X the number is: the
    ability's own, else the link's face's; ``(0, 0)`` with none."""
    if link.delivery == "activated":
        return link.x, float(link.mana or 0)
    return face_x(card, link.card)


def held(card: dict, link: BodyLink, key: str) -> bool:
    """Whether anything holds the number ``key`` names for the line that makes
    ``link``'s token: not one nobody counts, nor an X that no ``{X}`` of its cost pays
    (a loyalty ability's, that of another spell)."""
    if key == how_many.PAID_X:
        return bool(_own_x(card, link)[0])
    return key != how_many.SOME


def face_x(card: dict, name: str) -> tuple[int, float]:
    """(the ``{X}`` symbols, the other mana) of the cost of ``card``'s face ``name``;
    ``(0, 0)`` with none."""
    from mtg_utils._analysis.links.cast_turn import _cost_value

    faces = card.get("card_faces") or (card,)
    face = next((f for f in faces if f.get("name") == name), card)
    cost = str(face.get("mana_cost") or card.get("mana_cost") or "")
    symbols = cost.count("{X}")
    return symbols, float(_cost_value(cost)) if symbols else 0.0


def cast_for(card: dict, link: BodyLink) -> float:
    """The mana the card is cast for: with an X its tokens are counted by, its printed
    value (``impact.printed_value``: an X is paid), else its mana value."""
    from mtg_utils._analysis.links.impact import printed_value

    paid = link.delivery != "activated" and how_many.PAID_X in (
        link.counts,
        getattr(link, "sized_by", ""),
    )
    paid = paid or bool(_entered_with(card, link))
    return printed_value(card) if paid else float(card.get("cmc") or 0)


def _entered_with(card: dict, link: BodyLink) -> Spread:
    """The counters a card enters with by the X of its own cost, for a number that
    counts the counters on it: the X its cast is read at (``costs.X_COST_VALUE``, spread
    over its symbols), and none it gains later (LOW); ``()`` for any other number."""
    from mtg_utils._analysis.links.body_presence import split_levels

    if link.counts != having.OWN_COUNTERS or not _unsaid_counters(card):
        return ()
    symbols, _other = face_x(card, link.card)
    return split_levels(X_COST_VALUE / symbols) if symbols else ()


def _unsaid_counters(card: dict) -> bool:
    """Whether the card enters with counters its text gives no number for."""
    from mtg_utils._analysis.links.boosts import card_boost_links

    return any(
        lk.enters_with and lk.who == "self" and lk.amount != "fixed"
        for lk in card_boost_links(card)
    )


def _present(card: dict, link: BodyLink) -> bool:
    """Whether the card is a permanent of yours that is out as the tokens are made:
    an ability's of its own battlefield, never a spell's, its own leaving's or a
    graveyard's."""
    from mtg_utils._analysis.links.impact import stays_as

    gone = link.graveyard or link.delivery in ("spell", "on_resolution")
    ended = link.delivery in ("triggered:dies", "triggered:leaves", "triggered:cast")
    return not gone and not ended and stays_as(card) != "spell"


def _there(card: dict, link: BodyLink) -> bool:
    """Whether it is out (:func:`_present`) and a creature."""
    from mtg_utils._analysis.links.impact import stays_as

    return _present(card, link) and stays_as(card) == "creature"


def makes_token(card: dict, subtype: str) -> bool:
    """Whether the card's own text makes a token of ``subtype``."""
    return any(
        tag_of(node) == "Token" and subtype in list_field(node, "types")
        for tree in trees_for(dict(card))
        for unit in tree.units
        for node in _iter_typed_nodes(unit.node)
    )


def gives_kind(card: dict, subtype: str) -> bool:
    """Whether the card's own text makes other permanents of ``subtype``: a token, one
    of yours that becomes one of the kind beside its other types, or a second of the
    card itself (:func:`_copied_as_cast`)."""
    return (
        makes_token(card, subtype)
        or _copied_as_cast(card, subtype)
        or any(
            tag_of(node) == "AddSubtype" and getattr(node, "subtype", None) == subtype
            for tree in trees_for(dict(card))
            for unit in tree.units
            for node in _iter_typed_nodes(unit.node)
        )
    )


def _copied_as_cast(card: dict, subtype: str) -> bool:
    """Whether the card is a permanent of ``subtype`` that copies its own spell as it is
    cast: the copy becomes a token beside it (CR 608.3f)."""
    return any(
        subtype in tree.card_subtypes
        and unit.trigger_event == "cast_spell"
        and tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"
        and any(tag_of(effect.node) == "CopySpell" for effect in unit.effects)
        for tree in trees_for(dict(card))
        for unit in tree.units
    )


def _own_supply(card: dict, link: BodyLink) -> bool:
    """Whether the link's condition or number is one the card's own text brings
    about: life you gain (its lifelink among it), or a permanent of a subtype it
    makes itself. The counted figure is an average deck's without this card, so it
    does not answer."""
    from mtg_utils._analysis.links.life import card_life_links

    asked = link.asks[0] if link.asks else ""
    if asked == having.GAINED and any(
        life.route == "gain" and life.whose == "yours" for life in card_life_links(card)
    ):
        return True
    if gates.brings_its_own(asked, card, link):
        return True
    return asked.startswith(how_many.PERMANENT) and makes_token(
        card, asked.split(":")[-1]
    )


def _is_one(card: dict, link: BodyLink, kind: str) -> bool:
    from mtg_utils._analysis.links.boost_impact import is_named

    tokens = tuple(t for t in kind.split(having.AND) if t != having.CREATURE)
    return is_named(tokens, cast("BoostLink", link), card)


def standing(card: dict, link: BodyLink, key: str) -> tuple[bool, bool]:
    """(whether the card is a creature of yours out as the token is made, whether it is
    itself one of what ``key`` counts), as ``how_many.levels_of`` asks them."""
    itself = _present(card, link) and how_many.counts_itself(
        key, lambda kind: _is_one(card, link, kind)
    )
    return _there(card, link), itself


def x_on(card: dict, link: BodyLink, board: Board, turn: int) -> Spread:
    """The ``{X}`` paid for the use on own turn ``turn`` (``how_many.x_paid``), ``()``
    where no cost of the link asks one."""
    symbols, other = _own_x(card, link)
    return how_many.x_paid(other, symbols, board, turn) if symbols else ()


def _a_mana_from(card: dict, link: BodyLink) -> str:
    """The counted land subtype whose mana, spent to cast the card, is counted for one
    token each ("for each mana from a Cave spent to cast it" — Bat Colony; no more
    than the card's cost), ``""`` for any other count."""
    if (at := gates.unit_of(card, link)) is None:
        return ""
    for effect in at[0].units[at[1]].effects:
        qty = getattr(getattr(effect.node, "count", None), "qty", None)
        metric = getattr(qty, "metric", None)
        if tag_of(qty) == "ManaSpentToCast" and tag_of(metric) == "FromSource":
            kinds = filter_subtypes(getattr(metric, "source_filter", None))
            if len(kinds) == 1 and having.lands_counted(kinds[0]):
                return kinds[0]
    return ""


def _attached_to_it(card: dict, link: BodyLink) -> str:
    """The key of what is attached to the card itself, where one token is made for each
    ("for each Aura and Equipment attached to Valduk, create a 3/1"; ``how_many.
    ANY_OF``: one, where you have any: HIGH where it is on another creature, LOW where
    there are two), ``""`` for any other count."""
    from mtg_utils._analysis.links.boosts import _record_key

    if (at := gates.unit_of(card, link)) is None:
        return ""
    unit = at[0].units[at[1]]
    for effect in unit.effects if link.count is None else ():
        number = effect_wrapper_field(unit.node, effect.node, "repeat_for")
        key = _record_key(getattr(number, "qty", None))
        if tag_of(effect.node) == "Token" and key.startswith(how_many.ANY_OF):
            return key
    return ""


def levels(card: dict, link: BodyLink, board: Board, turn: int) -> Spread:
    """How many tokens a use on own turn ``turn`` makes, as (number, share); ``()``
    where nothing answers."""
    from mtg_utils._analysis.links import own_counts
    from mtg_utils._analysis.links.body_presence import split_levels
    from mtg_utils._analysis.links.boost_impact import stated_amount

    kind = _a_mana_from(card, link)
    if kind and having.counted_on(board):
        # the average deck's lands of the kind, not those of the decks that hold the
        # card, whose own logged size is left unread
        from mtg_utils._analysis.links.impact import printed_value

        return having.lands_of_a_kind(kind, turn, int(printed_value(card)))
    size = own_counts.size_of_a_use(card, link, board, own_counts.TOKENS)
    if size is not None:
        return split_levels(size)
    key, out = link.counts or _attached_to_it(card, link), _there(card, link)
    if key == OWN_COPIES:
        from mtg_utils._analysis.links import quick_pass as qp  # it reads impact

        there = qp.factor(qp.row(OWN_COPIES_ROW))
        return ((link.count_times, there), (0, 1 - there))
    if not key or _own_supply(card, link):
        return ()
    if key == OPPONENTS:
        found: Spread = ((int(board.opponents), 1.0),)
    elif key == how_many.PAID_X:
        found = x_on(card, link, board, turn)
        if link.each_of_x:
            found = tuple((n * n, share) for n, share in found)
    elif key.startswith(having.OWN):
        # an X of counters it enters with is the X its cast is read at, and none at
        # all says that what it gains later is unread, never that it makes no token
        unsaid = key == having.OWN_COUNTERS and _unsaid_counters(card)
        said = 0 if unsaid else stated_amount(key, card)
        found = ((said, 1.0),) if said else _entered_with(card, link)
    elif key in _CREATURES and not out:
        found = board.spread("yours", turn, out=False)
    elif key == how_many.THEIR_DEAD and link.turns == "each":
        # read once a round it is your own turn's (the ruling of 2026-12-11); a line
        # whose own log counts each player's step takes the mean of the two
        both = link.own_use is not None or not link.once_a_round
        dead = how_many.their_dead(board, turn, each_step=both)
        found = ((0, 1 - dead), (1, dead))
    else:
        _out, itself = standing(card, link, key)
        found = how_many.levels_of(
            key, card, board, turn, out=out, itself=itself, asker=link
        )
        found = how_many.at_least_one(found, key, card)
        if link.delivery == "spell" and key in (how_many.DIED, how_many.DIED_ANY):
            found = how_many.on_a_turn_picked(found, turn)
    return tuple((n * link.count_times, share) for n, share in found)


def number_on(card: dict, link: BodyLink, board: Board) -> OnTurn | None:
    """The mean number of tokens by own turn; ``None`` for a printed number, and for a
    count nothing answers (the token count then reads one)."""
    if link.count is not None or not _counted(card, link, board):
        return None
    return lambda turn: sum(
        n * share for n, share in levels(card, link, board, min(turn, _last(board)))
    )


def _last(board: Board) -> int:
    return len(board.reaches) - 1


def _counted(card: dict, link: BodyLink, board: Board) -> bool:
    return any(levels(card, link, board, t) for t in range(1, _last(board) + 1))


def _in_a_round(link: BodyLink, own: OnTurn, after: OnTurn) -> OnTurn:
    """An event's share of turns for one use of ``link`` a round: a step's own turns
    (each player's: both turns' added), your turn's for an ability you use or an attack,
    any other moment the mean of the two."""
    if link.turns == "each":
        return lambda turn: own(turn) + after(turn)
    if link.turns == "opponents":
        return after
    if link.step or link.combat or link.delivery == "activated":
        return own
    both = (own, after)
    return lambda turn: sum(side(turn) for side in both) / len(both)


def _draws(card: dict) -> bool:
    """Whether the card's own text draws you a card: an average deck's second draw of
    a turn does not answer for it (as :func:`_own_supply`)."""
    from mtg_utils._analysis.links.draws import card_draw_links

    return any(d.route == "draw" and d.whose == "yours" for d in card_draw_links(card))


def _attacked(turn: int) -> float:
    """The share of own turns ``turn`` on which any creature of yours attacks."""
    rows = having.turn_counts()["attackers"]
    return rows[str(min(turn, len(rows)))][0]


def _priced(card: dict, event: PricedEvent) -> OnTurn:
    """How often a round brings ``event`` and its price is paid: the counted events, a
    second player's as many again, what the card's own text brings beside them, the
    one condition value for the price (row ``R2T.G9``) and once more for the card being
    of the kind asked (its player picks which goes)."""
    from mtg_utils._analysis.links import quick_pass as qp
    from mtg_utils._analysis.links.boost_impact import event_rates

    rows = event_rates()["events"]
    value = qp.factor(qp.row(PRICE_ROW))
    paid = value * (value if event.of_a_kind else 1)

    def on(row: Mapping[str, Any], turn: int) -> float:
        sides = [row[side]["mean"] for side in ("own", "after") if side in row]
        return sum(float(by[min(turn, len(by)) - 1]) for by in sides)

    each = 1 + event.anyones
    own = _own_discards(card) if event.row == DISCARDED else 0.0
    gives = event.row == ARTIFACT_GONE and _gives_artifacts(card)

    def share(turn: int) -> float:
        brought = own + (value * on(rows["enters_artifact"], turn) if gives else 0.0)
        return paid * (each * on(rows[event.row], turn) + brought)

    return share


def _own_discards(card: dict) -> float:
    """The cards the card's own text has you discard, a turn it is out."""
    from mtg_utils._analysis.links.draw_impact import card_use_turns
    from mtg_utils._analysis.links.draws import card_draw_links
    from mtg_utils._analysis.links.impact import (
        LIMITED,
        printed_value,
        stays_as,
        turns_out,
    )

    gone = sum(
        lk.discards * sum(n for _turn, n in card_use_turns(lk, card, LIMITED))
        for lk in card_draw_links(card)
        if lk.whose == "yours" and lk.discards
    )
    return gone / turns_out(printed_value(card), LIMITED, stays_as(card))


def _gives_artifacts(card: dict) -> bool:
    """Whether an ability of the card's gives up an artifact of yours: one a turn that
    came, where its player would (the condition value)."""
    from mtg_utils._analysis.links.deaths import card_leave_links

    return any(
        lk.role == "cost" and lk.verb == "Sacrifice" and lk.types == ("Artifact",)
        for lk in card_leave_links(card)
    )


def later_event(
    card: dict, link: BodyLink, board: Board | None = None
) -> OnTurn | None:
    """How often a round brings the second of an event in a turn that a repeating
    maker waits for (``BodyLink.later_event``), your turn's and the opponent's added,
    or your attack with any creature (your own turn's), or a spell the card's own mana
    helps pay (:func:`_paid_by_it`): that IS its use, no share of one. ``None`` for any
    other link, one a condition or a price gates besides (but an event counted beside
    its price: :func:`_priced`), and an event no file counts for this card."""
    if link.priced_event is not None and link.repeatable and not link.branch:
        return _priced(card, link.priced_event)
    if link.asks and link.asks[0] == WITH_ITS_MANA and link.repeatable:
        return None if link.price or link.branch else _paid_by_it(card, link, board)
    gated = link.gated or link.price or link.opponent_decides or link.branch
    if gated or not link.repeatable or link.on_turns == "other":
        return None
    if link.later_event == ATTACKED:
        return _attacked
    if link.later_event == GAINED:
        return _gains(card, link, board)
    theirs = link.on_turns == "their"
    return second_in_a_turn(card, link.later_event, theirs=theirs, board=board)


def _paid_by_it(card: dict, link: BodyLink, board: Board | None) -> OnTurn | None:
    """How often a turn it is out brings a spell of the types the trigger of ``link``
    names, for "whenever you cast an artifact or creature spell using mana produced by"
    the card: ONE a turn at most, for it taps once, and its player pays such a spell
    with it whenever there is one (HIGH); of several types the one most often cast (LOW:
    an artifact creature is both, and nobody counted either). ``None`` for a trigger
    that names no type."""
    at = gates.unit_of(card, link)
    watched = None if at is None else trigger_watched(at[0].units[at[1]].node)
    kinds = {t for arm in filter_arms(watched) for t in filter_core_types(arm)}
    casts = [replace(how_often.casts_of((k,), ()), once=True) for k in sorted(kinds)]
    if not casts:
        return None
    return lambda turn: max(
        how_often.on_turn(one, cast("Board", board), turn)[0] for one in casts
    )


def _gains(card: dict, link: BodyLink, board: Board | None) -> OnTurn | None:
    """How often a round you gain life while the card is out, your turn's alone where it
    asks that, and the gains the card itself brings with its arrival (the Food it makes,
    eaten as often as counted: :func:`used_share`), spread over the turns it is out: its
    maker's "whenever you gain life"."""
    from mtg_utils._analysis.links.impact import (
        LIMITED,
        cast_by,
        printed_value,
        turn_weights,
    )
    from mtg_utils._analysis.links.life import card_life_links

    rows = having.event_curves(GAINED) or {}
    sides = ("own",) if link.on_turns == "own" else ("own", "after")
    turns = turn_weights(printed_value(card), LIMITED, "creature")
    cast = cast_by(printed_value(card), LIMITED, "creature")
    rounds = sum(weight for _turn, weight in turns) / cast
    brought = sum(
        (got.made or 0) * used_share(card, (got.verb,), board or LIMITED)
        for got in card_life_links(card)
        if got.route == "gain"
        and got.whose == "yours"
        and got.delivery.startswith("granted:token")
    )
    return lambda turn: (
        brought / rounds
        + sum(
            float(rows[side]["mean"][min(turn, len(rows[side]["mean"])) - 1])
            for side in sides
        )
    )


def is_counted(event: str) -> bool:
    """Whether a file counts the event a later-of-its-kind trigger waits for."""
    from mtg_utils._analysis.links.boost_impact import event_rates

    return event in event_rates()["events"]


def second_in_a_turn(
    card: dict, event: str, *, theirs: bool = False, board: Board | None = None
) -> OnTurn | None:
    """How often a round brings the later one of its kind in a turn that ``event`` names
    (``boosts.later_event_row``), for this card: ``None`` for a card whose own draws
    bring it, and for an event no file counts. With ``board``, the turn the card arrives
    brings only what comes on the opponent's turn after it: the spell or the draw before
    it was not seen (as ``how_often.over`` reads every other event)."""
    from mtg_utils._analysis.links.impact import printed_value, stays_as

    if event == SECOND_DRAW and _draws(card):
        return None
    side = "their" if theirs else ""
    if board is None:
        return counted_second(event, side)
    return since_it_came(event, printed_value(card), board, stays_as(card), side)


def since_it_came(
    event: str, mana_value: float, board: Board, stays: Stays, on_turns: str = ""
) -> OnTurn | None:
    """:func:`counted_second` over the turns a card is out: of the copies that arrive on
    an own turn, the opponent's turn after it alone."""
    from mtg_utils._analysis.links.impact import arrival_profiles

    whole = counted_second(event, on_turns)
    after = counted_second(event, on_turns, after=True)
    if whole is None or after is None:
        return None
    came: dict[int, float] = {}
    out: dict[int, float] = {}
    for first, turns in arrival_profiles(mana_value, board, stays):
        for turn, weight in turns:
            out[turn] = out.get(turn, 0.0) + weight
            came[turn] = came.get(turn, 0.0) + (weight if turn == first else 0.0)

    def on(turn: int) -> float:
        new = came[turn] / out[turn] if out.get(turn) else 0.0
        return whole(turn) * (1 - new) + after(turn) * new

    return on


def counted_second(
    event: str, on_turns: str = "", *, after: bool = False
) -> OnTurn | None:
    """How often a round brings the second of an event in a turn (a row of
    ``event_rates.json``), your turn's and the opponent's added, by own turn (``after``:
    the opponent's alone); ``None`` where no row counts it."""
    from mtg_utils._analysis.links.boost_impact import event_rates

    # "a player ... their second spell" names both sides' rows: one, read twice below
    named = event.partition("+")[0] if on_turns == "their" else event
    row = event_rates()["events"].get(named)
    if row is None:
        return None
    # "during their turn": each player's own turns, the opponent's as your own
    sides = ("own", "own") if on_turns == "their" else ("own", "after")
    shares = [row[side]["share"] for side in sides[int(after) :] if side in row]
    return lambda turn: sum(float(by[min(turn, len(by)) - 1]) for by in shares)


def holds(card: dict, link: BodyLink, board: Board) -> OnTurn | None:
    """How often the condition of a repeating maker holds as it goes off, by own turn;
    ``None`` for a link with none, one that happens once, or one no file answers."""
    from mtg_utils._analysis.links.boost_impact import event_rates
    from mtg_utils._analysis.links.impact import printed_value, stays_as

    if (later := later_event(card, link, board)) is not None:
        return later
    if (counted := gates.counted_condition(link, card)) is not None:
        # "you may pay {1}. When you do", as the card itself arrives; the death this
        # turn of the creature the same card pumps
        return gates.when(counted, cast_for(card, link), board, "")
    # "you may pay {1}. If you do" beside it: nobody counts how often that is paid
    paid = board.conditional if link.price else 1.0
    if link.conditional and link.asks and link.asks[0] == having.BURIED:
        # "if there are two or more creature cards in your graveyard": counted by turn,
        # for a maker that goes off once too
        kind, least, _others = link.asks
        return lambda turn: (
            paid
            * sum(
                share
                for n, share in how_many.levels_of(
                    kind, card, board, turn, out=False, itself=False
                )
                if n >= least
            )
        )
    if link.conditional and link.asks and link.asks[0] in gates.DIED:
        # "if a creature died this turn", for a maker that goes off once too
        kind, least, _others = link.asks
        at = gates.moment(link)
        return lambda turn: paid * gates.died(kind, least, turn, at)
    if (filled := _filled_by_its_chapters(card, link)) is not None:
        return filled(board)
    if not (link.repeatable and link.conditional) or link.opponent_decides:
        return None
    # an arm of an exclusive choice: its chance is ``outcomes_chance``'s
    if link.branch or link.price or link.asks is None:
        return None
    if (its_own := _one_of_its_own(card, link, board)) is not None:
        return its_own
    if _own_supply(card, link):
        return None
    kind, least, others = link.asks
    if of_a_turn(kind) or kind == ITS_KILLS:
        kind = gates.asked_by(kind, card)
        gate = gates.Gate(kind, least, when=gates.looked_at(link, kind))
        return gates.when(gate, printed_value(card), board, stays_as(card))
    counted_here = kind in _EVENTS or having.enters(kind)
    row = having.event_curves(kind, board) if counted_here else None
    if kind in (DISCARDED, ANY_DISCARDED):
        own_row = event_rates()["events"][DISCARDED]
        row = {**own_row, "after": own_row["own"]} if kind == ANY_DISCARDED else own_row
    if row is not None:

        def side(name: str) -> OnTurn:
            if name not in row:
                return lambda _turn: 0.0
            share = row[name]["share"]
            return lambda turn: float(share[min(turn, len(share)) - 1])

        return _in_a_round(link, side("own"), side("after")) if least == 1 else None
    if kind == ATTACKED:
        return _attacked
    if kind in COUNTED_AT_THE_END:

        def tail(turn: int) -> float:
            held = how_many.levels_of(kind, card, board, turn, out=False, itself=False)
            return sum(share for n, share in held if n >= least)

        return tail
    out = _there(card, link)
    itself = out and not others and _is_one(card, link, kind)

    def there(turn: int) -> float | None:
        return having.chance(kind, least, board, turn, out=out, itself=itself)

    return None if there(1) is None else cast("OnTurn", there)


def _filled_by_its_chapters(
    card: dict, link: BodyLink
) -> Callable[[Board], OnTurn] | None:
    """How often "then if you control four or more Treasures, sacrifice this Saga. If
    you do, ..." holds as a chapter comes, on a Saga whose own chapters make the
    Treasures; ``None`` for any other line. Its chapters have made one more by each:
    those still wanting are the average deck's, and what they made stands but for the
    share spent by then, spread evenly over the turns the game had left. STATED: a
    player who spends one spends them all."""
    from mtg_utils._analysis.links import own_counts
    from mtg_utils._analysis.links.bodies import what_is_asked
    from mtg_utils._analysis.links.boosts import _conditions
    from mtg_utils._analysis.links.deaths import event_facts

    at = gates.unit_of(card, link)
    if not (link.chapter and link.last_act and link.conditional) or at is None:
        return None
    tree, index = at
    unit = tree.units[index]
    asked = {
        what_is_asked(cond)
        for effect in unit.effects
        for cond in _conditions(unit, effect.node)
        if tag_of(cond) is not None
    } - {None}
    if len(asked) != 1:
        return None
    ((kind, least, _others),) = cast("set[tuple[str, int, bool]]", asked)
    made = [
        (int(cast("Any", event_facts(tree, tree.units[on])).get("chapter") or 0), many)
        for its_tree, on, _node, many in _things(card, (kind,))
        if its_tree is tree
    ]
    made = [(on, many) for on, many in made if on and on <= link.chapter]
    if not made:
        return None
    whole = sum(many for _on, many in made)

    def on_board(board: Board) -> OnTurn:
        spent = (
            own_counts.treasures_spent(card)[0]
            if kind == TREASURE
            else used_share(card, {kind}, board, gone=True)
        )

        def there(turn: int) -> float:
            stand = 0.0
            for on, many in made:
                came = turn - link.chapter + on
                left = sum(board.reaches[came:]) / (board.reaches[came] or 1)
                gone = spent * min(1.0, (turn - came) / left) if left else spent
                stand += many * (1 - gone) / whole
            if whole >= least:
                return stand
            more = having.chance(
                kind, least - whole, board, turn, out=False, itself=False
            )
            return stand * (more or 0.0)

        return cache(there)

    return on_board


def _at_its_chapter(card: dict, link: BodyLink, board: Board) -> BodyLink:
    """``link`` with its line's own count on the turns of its own chapter. The log lists
    the chapters of one paragraph ("II, III") as one line, and what is not the first
    one's stands on each in equal parts (``own_counts``): each comes its number of turns
    after the Saga, in the games that get there (``impact.at_chapter``), so all the line
    did is shared out by that."""
    from mtg_utils._analysis.links import own_counts
    from mtg_utils._analysis.links.arrivals_impact import arrival_rows
    from mtg_utils._analysis.links.bodies import card_body_links
    from mtg_utils._analysis.links.impact import at_chapter

    counted = link.own_use
    if counted is None or not counted.holds or link.chapter <= 1:
        return link
    line = own_counts.use(card, link.line)
    alike = {
        one.chapter
        for one in card_body_links(card)
        if one.chapter > 1
        and (other := own_counts.use(card, one.line)) is not None
        and line is not None
        and other.uses == line.uses
    }
    if len(alike) <= 1:
        return link
    came = arrival_rows(card, board)
    comes = {n: dict(at_chapter(came, n, board)) for n in alike}
    whole = sum(q for one in comes.values() for q in one.values())
    if not whole:
        return link
    share = sum(counted.uses) * len(alike) / whole
    mine = comes[link.chapter]
    uses = tuple(share * mine.get(turn, 0.0) for turn in range(1, len(board.reaches)))
    return replace(link, own_use=counted._replace(uses=uses))


def _one_of_its_own(card: dict, link: BodyLink, board: Board) -> OnTurn | None:
    """How often "if you control one or more Eggs" holds on a card whose own lines make
    the Eggs, as its line comes on own turn N: one of them stands beside it
    (:func:`own_tokens`, for the copies that came on each turn, those just made with
    them), or one of the average deck's where a file counts the kind. What the line
    gives up itself ("sacrifice an Egg, then create ...") is gone for its later
    comings, for as long as it would have stood. ``None`` for more than one asked, for
    a condition that names no kind ANOTHER line of the card makes (one that asks for
    what it makes itself, Sliver Hive's "only if you control a Sliver", waits for a
    first from elsewhere)."""
    from mtg_utils._analysis.links.body_presence import read_on
    from mtg_utils._analysis.links.boost_impact import _stays
    from mtg_utils._analysis.links.token_bodies import AVERAGE, card_token_body_links

    kind, least, _others = cast("tuple[str, int, bool]", link.asks)
    named = tuple(t for t in kind.split(having.AND) if t != having.CREATURE)
    subtypes = [t for t in named if t.startswith("Subtype:")]
    others = any(
        made.ability != link.ability
        and made.source != AVERAGE
        and is_named(card, made, named)
        for made in card_token_body_links(card)
    )
    if least != 1 or kind.startswith(NOT) or not subtypes or not others:
        return None
    paid = sum(
        one.paid.amount or 1
        for one in _given_up(card)
        if one.paid.ability == link.ability
    )
    copies, there_too = _copies(card, board), _there(card, link)

    def beside(came: int, turn: int) -> float:
        """The chance for the copies that ``came`` on that turn."""
        used: dict[int, float] = {}
        for on in range(came, turn + 1):
            made = own_tokens(
                card,
                named,
                board,
                on,
                at=moment(link),
                face=link.card,
                came=came,
                but=link.ability,
            )
            own = sum(one.count for one in made)
            for before, times in used.items():
                there = _stays(before, read_on(board), "creature", None)
                own -= paid * times * there.get(on, 0.0)
            used[on] = min(1.0, max(0.0, own))
        return used[turn]

    def there(turn: int) -> float:
        out = copies.out(turn)
        its_own = sum(
            row.get(turn, 0.0) * beside(came, turn)
            for came, row in copies.rows.items()
            if row.get(turn)
        )
        decks = having.chance(kind, least, board, turn, out=there_too, itself=False)
        return 1 - (1 - (decks or 0.0)) * (1 - its_own / out) if out else 0.0

    return cache(there)


def saddled_share(link: BodyLink) -> float:
    """The counted share of a Mount's attacks made while saddled
    (``turn_counts.json``), 1 for a trigger that does not ask it."""
    return float(having.turn_counts()["saddled"]) if link.saddled else 1.0


def watched_share(link: BodyLink, board: Board) -> float:
    """The share of your creatures' deaths a maker's trigger waits for (row
    ``R2T.G4.watched.b2``), as the removal number reads its own (``Board.names``): "a
    nontoken creature", "a legendary creature", one with a +1/+1 counter on it. Where
    the card puts such a counter on a creature of yours itself, at least one of them has
    one."""
    if not link.repeatable:
        # one firing in all: some death of that kind comes (Bridge from Below)
        return 1.0
    share = 1.0
    for token in link.watched:
        named = board.names((token,))
        if token == PLUS_COUNTED and link.puts_counters:
            named = max(named, 1 / board.your_creatures)
        share *= named
    return share


def _uncounted(card: dict, link: BodyLink, board: Board) -> bool:
    """Whether no file counts what gates a repeating maker. The second draw of a turn a
    card's own lines bring is counted: the average deck's row and those lines beside it
    (``fed.on``)."""
    later = link.later_event not in ("", ATTACKED) and not how_often.brought(link)
    gated = link.gated or link.opponent_decides or later
    if link.branch or not (link.repeatable and gated):
        return False
    if link.own_condition and link.asks is None and not (link.price or later):
        # "you may have an opponent gain control of ... When you do": your own act, made
        # anew each time the trigger comes (Iroh, Tea Master), at the condition value
        return False
    if link.uncounted_event and link.hosted is not None:
        # how often its wearer dies nobody counted, whatever answers the condition
        return True
    if gates.reads_all(link, card, board):
        return False
    return holds(card, link, board) is None


def once_if_uncounted(card: dict, link: BodyLink, board: Board) -> BodyLink:
    """``link`` as ``impact.body_worth`` reads it, for the count and for the points: a
    repeating maker under a condition no file counts goes off ONCE, at the one
    condition value (the owner's decision 220), times the counted share of a part a file
    does count (``gates.settled``), and never more often than its repeating reading (as
    ``impact.count_once_ceiling`` holds the other numbers)."""
    from mtg_utils._analysis.links.impact import body_worth

    if (link.price and not link.gated) or not _uncounted(card, link, board):
        return link
    if link.own_use is not None and link.own_use.holds:
        return link  # its line's own count says how often it goes off
    once = replace(link, repeatable=False, conditional=True, held_share=None)
    once = gates.settled(once, card, board)
    return min((once, link), key=lambda one: body_worth(card, one, board, held=False))


def _asked_by_the_line(card: dict, link: BodyLink) -> bool:
    """Whether what ``link`` asks (``BodyLink.asks``) is its whole line's condition,
    without which that is never used (``gates.conditions_of_the_line``)."""
    from mtg_utils._analysis.links.bodies import what_is_asked

    at = gates.unit_of(card, link)
    if at is None or link.asks is None:
        return False
    tree, index = at
    return link.asks in map(
        what_is_asked, gates.conditions_of_the_line(tree.units[index])
    )


def _left_by_its_count(card: dict, link: BodyLink, board: Board) -> OnTurn:
    """The share of the uses of ``link``, one with its line's own count on it, that the
    count does not hold, by own turn: what is asked as the ability resolves (CR 608.2c)
    and another player's decision at their chance, the outcomes it sits in weighed.
    Where the condition is the line's own (``Use.asked``), the outcomes alone; where an
    offer follows it ("if a creature died this turn, you may pay {1}. If you do"), the
    offer alone: every count, a ceiling too, holds the line's event and its own
    condition (CR 603.4)."""
    from mtg_utils._analysis.links.impact import body_chance

    counted = cast("Any", link.own_use)
    if counted.asked and not link.opponent_decides:
        link = replace(link, conditional=False)
    link = replace(link, priced_event=None, later_event="")
    if _asked_by_the_line(card, link):
        link = replace(link, asks=None, held_share=None)  # (its counted share with it)
    there = holds(card, link, board) if link.conditional else None
    if there is not None:
        link = replace(link, conditional=False)
    chance = body_chance(link, board)
    return lambda turn: chance * (1 if there is None else there(turn))


def at_its_count(
    card: dict, link: BodyLink, board: Board, used: Sequence[tuple[int, float]]
) -> tuple[tuple[int, float], ...]:
    """``used``, ``(own turn, uses)`` of ``link`` by our own reading, at its line's own
    count (``own_counts.on``, ``own_counts.level``), beside which only what the count
    does not hold is taken off (:func:`_left_by_its_count`). Tokens "for each muster
    counter on this enchantment" its own line puts there grow by the counted uses."""
    from mtg_utils._analysis.links import own_counts
    from mtg_utils._analysis.links.growing import grown, of_line
    from mtg_utils._analysis.links.impact import stays_as

    if link.own_use is None:
        return tuple(used)
    link = _at_its_chapter(card, link, board)
    left = _left_by_its_count(card, link, board)
    before = tuple((turn, n / left(turn)) for turn, n in used if left(turn))
    level = own_counts.level(link, before)
    grows = of_line(card, link.line) if link.count is None else None
    if cast("Any", link.own_use).holds and grows is not None:
        level = grown(level, grows, cast_for(card, link), board, stays_as(card))
    return tuple((turn, n * left(turn)) for turn, n in level)


def reads_once(card: dict, links: Sequence[BodyLink], board: Board) -> bool:
    """Whether one of ``links`` is read at one firing (:func:`once_if_uncounted`)."""
    read = [fed.on(link, card, board) for link in links]
    return any(once_if_uncounted(card, link, board) != link for link in read)


def number_unread(card: dict, link: BodyLink, board: Board) -> bool:
    """Whether the number of tokens is one nothing counts: read as ONE."""
    return link.count is None and not _counted(card, link, board)


def asks_price(link: BodyLink) -> bool:
    """Whether a repeating maker's trigger asks a price before it makes the token: its
    uses at the condition value (row ``R2T.G9``)."""
    return bool(link.price) and link.repeatable and not link.branch


def beside_words(links: Sequence[BodyLink]) -> tuple[str, ...]:
    """Why a card's second maker is not added to its first (:data:`NOT_ADDED`)."""
    from mtg_utils._analysis.links.impact import sum_key

    keys = {sum_key(link) for link in links}
    waits = [(face, key) for face, key in keys if key.startswith("alt:")]
    beside = any(face == other and key != a for face, key in waits for other, a in keys)
    return (NOT_ADDED,) if beside else ()


class _Given(NamedTuple):
    """An ability of the card that gives up a token of a kind it names for tokens of
    its own: the leave link of what it gives up, the links of what it makes, and those
    of the lines that made what it gives up."""

    paid: DeathLink
    buys: tuple[TokenBodyLink, ...]
    fed_by: tuple[TokenBodyLink, ...]


def _given_up(card: dict) -> tuple[_Given, ...]:
    from mtg_utils._analysis.links.deaths import card_leave_links
    from mtg_utils._analysis.links.token_bodies import card_token_body_links

    makers = card_token_body_links(card)
    if len({link.ability for link in makers}) <= 1:
        return ()
    out: list[_Given] = []
    for paid in card_leave_links(card, "you"):
        kinds = {
            k.removeprefix(_OF_KIND) for k in paid.narrowed if k.startswith(_OF_KIND)
        }
        if not (paid.route == "sacrifice" and paid.whose == "yours" and kinds):
            continue
        buys = tuple(link for link in makers if link.ability == paid.ability)
        others = (link for link in makers if link.ability != paid.ability)
        fed_by = tuple(link for link in others if kinds <= set(link.kinds))
        if buys and fed_by:
            out.append(_Given(paid, buys, fed_by))
    return tuple(out)


def counted_with_the_tokens(card: dict, paid: DeathLink) -> bool:
    """Whether what a leave link of ``card`` gives up is off the tokens the card makes
    already (:func:`given_to_another`, :func:`left_alone`), so no removal's loss (G770
    (3), G777 (3): one price, one family)."""
    from mtg_utils._analysis.links.token_bodies import card_token_body_links

    if any(_which(one.paid) == _which(paid) for one in _given_up(card)):
        return True
    return sweeps_its_own(paid) and any(
        made.swept_at == paid.chapter
        if paid.chapter
        else made.ends_the_last and made.ability == paid.ability
        for made in card_token_body_links(card)
    )


def sweeps_its_own(link: DeathLink) -> bool:
    """Whether a leave link takes away every creature of yours of a kind the card's own
    lines make, as a repeating ability ("exile all other Nightmare tokens you control")
    or as a Saga's chapter: the turns of the tokens the same ability or an earlier
    chapter made end there (:func:`left_alone`)."""
    return (
        link.own_kind
        and link.whose == "yours"
        and link.reach == "all"
        and link.role == "effect"
        and bool(link.chapter or (link.repeatable and "Token" in link.narrowed))
    )


def _which(paid: DeathLink) -> tuple[object, ...]:
    """What tells one leave link of a card from its others, whatever its line's count
    has lifted of what it asks (``own_counts.on``): it is no other link by that."""
    return (paid.card, paid.ability, paid.route, paid.role, paid.whose, paid.narrowed)


def given_to_another(card: dict, board: Board) -> Mapping[str, float]:
    """PER TOKEN MADE, by the ability that makes it: how often another of the card's
    makers gives it up for its own ("sacrifice an Egg, then create a 3/3 green Dinosaur
    creature token"): so many a use, at the buying line's own uses, over the tokens of
    the kind the card makes. Only a kind the line names: what gives up any creature
    takes one of the average deck's, which the removal number charges. LOW: the turns
    the token stood first."""
    from mtg_utils._analysis.links.impact import body_worth

    given: dict[str, float] = {}
    for paid, buys, fed_by in _given_up(card):
        made = sum(body_worth(card, link, board) for link in fed_by)
        uses = max(body_worth(card, replace(link, count=1), board) for link in buys)
        gone = uses * (paid.amount or 1)
        for ability in {link.ability for link in fed_by} if made > 0 else ():
            given[ability] = min(1.0, given.get(ability, 0.0) + gone / made)
    return given


def gives_up(
    card: dict, kind: str, *, or_any: bool = False, but: str | None = None
) -> bool:
    """Whether a line of the card, of either half, names a token of ``kind`` ("Food") of
    yours as what it sacrifices; ``or_any``: or an artifact of any kind, which each
    predefined token is (CR 111.10). ``but``: an ability that is not asked."""
    from mtg_utils._analysis.links.deaths import card_leave_links

    halves = [half for half in (card, card.get(gates.OTHER_HALF)) if half]
    return any(
        link.route == "sacrifice"
        and link.whose == "yours"
        and link.ability != but
        and (
            f"{_OF_KIND}{kind}" in link.narrowed
            or (or_any and "Artifact" in link.types and not link.narrowed)
        )
        for half in halves
        for link in card_leave_links(half, "you")
    )


def used_share(
    card: dict, named: Collection[str], board: Board, *, gone: bool = False
) -> float:
    """PER PREDEFINED TOKEN the card makes, of a kind ``named`` holds: how often its own
    ability is used over the rest of the game. A Food's was counted
    (``general_inputs.json``'s ``food_eaten``): in the decks of the sets that play the
    card, those with a payer for a card that gives Foods up itself, whose share holds
    what is given up instead of eaten (one Food is one or the other, CR 701.21a), else
    every deck's. Any other kind's is the Clue's (``token_cracked``). ``gone``: how
    often the token has left by the game's end, a Food given up among them."""
    from mtg_utils._analysis.links import card_kinds
    from mtg_utils._analysis.links.impact import _figure

    if FOOD not in named:
        return float(_figure("token_cracked", "value"))
    counted = _figure("food_eaten")
    decks = "payer" if gives_up(card, FOOD) else "all"
    asker = card_kinds.asker(str(card.get("name") or ""), board)
    held = [
        (part, counted["sets"][at][decks])
        for at, part in card_kinds.sets_of(asker)
        if decks in counted["sets"].get(at, ())
    ]
    held = held or [(1.0, counted["pooled"][decks])]
    share = sum(
        part * (row["eaten"] + (row["given"] if gone else 0)) for part, row in held
    )
    return share / sum(part for part, _row in held)


def lives_by_more(link: TokenBodyLink) -> bool:
    """A 0/0 its maker puts counters on, or raises by a static of its own, lives (CR
    704.5f)."""
    return bool(link.countered or link.raised) and link.body.toughness == 0


def alive(link: TokenBodyLink) -> CreatureBody:
    """The token's body, a 0/0 that lives by its counters or a raise the lowest band's:
    the counters and the raise are the boost number's, by a band's step, so the body
    under them is read by its kind too (``token_body_impact._body_price``)."""
    if lives_by_more(link):
        return replace(link.body, unread="", toughness=1)
    return link.body


class OwnToken(NamedTuple):
    """The creature tokens one line of a card makes that stand beside it on an own turn:
    how many, and the body each has."""

    made: TokenBodyLink
    count: float


class Moment(IntEnum):
    """When in your own turn a line comes (CR 500.1, 506.1)."""

    #: On an earlier turn: no line's, but what a creature that can attack was made at.
    OLDER = auto()
    MAIN = auto()
    #: A step before the attack.
    BEFORE = auto()
    ATTACK = auto()
    DAMAGE = auto()
    END = auto()


_AT_STEP = {"BeginCombat": Moment.BEFORE, "End": Moment.END}
_AT_EVENT = {
    "triggered:attacks": Moment.ATTACK,
    "triggered:enters or attacks": Moment.ATTACK,
    "triggered:deals_damage": Moment.DAMAGE,
}


def moment(link: object) -> Moment:
    """When in your own turn a line of the card comes (a main phase for any act of
    yours and any event that names no step)."""
    if step := getattr(link, "step", ""):
        return _AT_STEP.get(step, Moment.MAIN)
    return _AT_EVENT.get(getattr(link, "delivery", ""), Moment.MAIN)


def on_your_turn(made: BodyLink) -> bool:
    """Whether the line makes its tokens on your own turn before you attack: as the card
    comes, by an act of yours in a main phase, at a step before the attack, or by a land
    played; of any other event no file says when (LOW)."""
    if made.step:
        return moment(made) <= Moment.BEFORE and made.turns in ("", "yours")
    return made.landfall or made.delivery in (
        "spell",
        "on_resolution",
        "activated",
        "triggered:enters",
    )


def makes_of(card: dict, narrowed: Sequence[str], *, chosen: bool = True) -> bool:
    """Whether a line of the card's own makes a token ``narrowed`` names that a count of
    it reads (:func:`own_number`); ``chosen``: one an option of a choice makes, which
    the count leaves out, is one too."""
    from mtg_utils._analysis.links.token_bodies import AVERAGE, card_token_body_links

    return any(
        made.source != AVERAGE
        and (chosen or _whatever_chosen(made))
        and is_named(card, made, narrowed)
        for made in card_token_body_links(card)
    ) or bool(_things(card, narrowed) or _twin(card, narrowed))


def _whatever_chosen(made: TokenBodyLink) -> bool:
    """Whether a token is made whatever its controller chooses: by no mode, and by none
    of a planeswalker's abilities, of which one is used a turn (CR 606.3)."""
    from mtg_utils._analysis.links.choices import is_given_up

    return made.option is None or is_given_up(made.option)


def makes_things(card: dict, narrowed: Sequence[str]) -> bool:
    """Whether what the card makes of a kind is no creature (:func:`_things`)."""
    return bool(_things(card, narrowed))


def _twin(card: dict, narrowed: Sequence[str]) -> bool:
    """Whether the card came with a second of itself of the one kind ``narrowed`` names
    (:func:`_copied_as_cast`), there as long as it is."""
    one = narrowed[0] if len(narrowed) == 1 else ""
    return one.startswith(_OF_KIND) and _copied_as_cast(
        card, one.removeprefix(_OF_KIND)
    )


def _things(
    card: dict, narrowed: Sequence[str]
) -> tuple[tuple[ConceptTree, int, object, int], ...]:
    """The instructions of the card's lines that make a predefined token that is no
    creature (a Food, a Clue: CR 111.10) of the one kind ``narrowed`` names: its face,
    its line, the instruction, how many a use."""
    if len(narrowed) != 1:
        return ()
    kinds = {
        arm.rpartition(":")[-1]
        for arm in narrowed[0].removeprefix("Either:").split("|")
    }
    return tuple(
        (
            tree,
            index,
            effect.node,
            fixed_count(getattr(effect.node, "count", None)) or 1,
        )
        for tree in trees_for(dict(card))
        for index, unit in enumerate(tree.units)
        for effect in unit.effects
        if (made := fed.token_made(tree, effect.node))
        and made & fed.PREDEFINED
        and "Creature" not in made
        and made & kinds
    )


def turns_into(tree: ConceptTree, narrowed: Sequence[str]) -> bool:
    """Whether a line of ``tree``'s card turns a creature of yours into the kind
    ``narrowed`` names (:func:`_turns`)."""
    return bool(_turns(trees_for({"oracle_id": tree.oracle_id}) or (tree,), narrowed))


def _turns(
    trees: Iterable[ConceptTree], narrowed: Sequence[str]
) -> tuple[tuple[ConceptTree, int, object], ...]:
    """The instructions of a card's lines that turn a creature of yours they target
    into the one creature type ``narrowed`` names, for good ("It becomes a Bear in
    addition to its other types"): its face, its line, the instruction. The card's own
    change is its body's."""
    if len(narrowed) != 1 or not having.is_creature_type(narrowed[0]):
        return ()
    kind = narrowed[0].removeprefix(_OF_KIND)
    return tuple(
        (tree, index, effect.node)
        for tree in trees
        for index, unit in enumerate(tree.units)
        for effect in unit.effects
        if tag_of(effect.node) == "GenericEffect"
        and getattr(effect.node, "duration", None) == "Permanent"
        for static in list_field(effect.node, "static_abilities")
        if tag_of(getattr(static, "affected", None)) == "ParentTarget"
        and any(
            tag_of(mod) == "AddSubtype" and str(getattr(mod, "subtype", "")) == kind
            for mod in list_field(static, "modifications")
        )
    )


def turned_into(
    card: dict, narrowed: Sequence[str], board: Board, turn: int, *, at: Moment
) -> float:
    """How many creatures of yours the card's own lines turned into the kind
    ``narrowed`` names (:func:`_turns`) are there on own turn ``turn``, for each copy
    out then: one a use, each staying as a creature does, no more than your others."""
    from mtg_utils._analysis.links.body_presence import read_on
    from mtg_utils._analysis.links.boost_impact import _stays
    from mtg_utils._analysis.links.deaths import event_facts
    from mtg_utils._analysis.links.effect_events_impact import unit_use_turns

    found = _turns(trees_for(dict(card)), narrowed)
    if not found:
        return 0.0
    copies, total = _copies(card, board), 0.0
    for tree, index, node in found:
        unit = tree.units[index]
        again = unit_repeats(unit, tree, attacks_again=True)
        when = _AT_STEP.get(str(event_facts(tree, unit).get("step")), Moment.MAIN)
        for on, times in unit_use_turns(card, tree.name, index, board, node):
            if on < turn or (on == turn and when < at):
                there = _stays(on, read_on(board), "creature", None).get(turn, 0.0)
                total += times * there * copies.share(on, turn, 0, again=again)
    others = sum(n * p for n, p in board.spread("yours", turn, out=True))
    return min(total, others)


def _things_alive(
    card: dict,
    narrowed: Sequence[str],
    board: Board,
    turn: int,
    *,
    at: Moment,
    but: str,
    came: int | None,
    waits: bool,
) -> float:
    """How many predefined tokens of a kind the card's own lines have made are still
    there on own turn ``turn``, for each copy out then (:func:`_Copies`): made at their
    line's uses on an earlier turn, or earlier in this one (``at``), each gone as often
    as a made one is counted gone (:func:`used_share`), spread evenly over the turns the
    game has left (stated)."""
    from mtg_utils._analysis.links.deaths import event_facts
    from mtg_utils._analysis.links.effect_events_impact import unit_use_turns
    from mtg_utils._analysis.links.impact import PASSED_STEPS

    copies, total = _copies(card, board, came, waits=waits), 0.0
    for tree, index, node, many in _things(card, narrowed):
        if f"{tree.name}|{index}" == but:
            continue
        unit = tree.units[index]
        used = used_share(card, fed.token_made(tree, node), board, gone=True)
        facts = cast("dict[str, Any]", event_facts(tree, unit))
        lag = max(0, (facts.get("chapter") or 0) - 1)
        begins = facts.get("step") in PASSED_STEPS
        when = _AT_STEP.get(facts.get("step", ""), Moment.MAIN)
        again = unit_repeats(unit, tree, attacks_again=True)
        for on, times in unit_use_turns(
            card, tree.name, index, board, node, unfed=True
        ):
            if on > turn or (on == turn and not (begins or when < at)):
                continue
            if not board.reaches[on]:
                continue  # no game of the board's lasts so long (Brawl's last turn)
            left = sum(board.reaches[on:]) / board.reaches[on]
            there = 1 - used * min(1.0, (turn - on) / left)
            total += times * many * there * copies.share(on, turn, lag, again=again)
    return total


class _Copies(NamedTuple):
    """The copies of a card by the turn each came, each with its weight on every later
    own turn (``impact.arrival_profiles``), and the arrival a question is asked of
    (``None``: every one; with ``waits`` those of an earlier turn alone, for a use that
    a creature new that turn can't make, CR 302.6)."""

    rows: Mapping[int, Mapping[int, float]]
    came: int | None
    reaches: tuple[float, ...]
    waits: bool = False

    def out(self, turn: int) -> float:
        held = self.rows if self.came is None else (self.came,)
        return sum(self._of(a).get(turn, 0.0) for a in held if self._able(a, turn))

    def _able(self, came: int, turn: int) -> bool:
        return not (self.waits and came == turn)

    def _of(self, came: int) -> Mapping[int, float]:
        return self.rows.get(came) or {}

    def share(self, on: int, turn: int, lag: int, *, again: bool) -> float:
        """For what a line does on own turn ``on``, how much of it stands beside each
        copy asked of that is out on ``turn``: a line that comes ``again`` is every
        copy's that was out, one that comes once, ``lag`` turns after its card, those
        copies' alone (a chapter's uses are not scaled by its Saga's stay,
        ``impact.at_chapter``: what they brought is there beside the Sagas that are)."""
        first = on - lag
        if not self.reaches[on]:
            return 0.0  # no game lasts so long, so no copy is out
        went = tuple(self.rows) if again else (first,)
        asked = went
        if self.came is not None:
            asked = (self.came,) if again or first == self.came else ()
        then = sum(self._of(a).get(on, 0.0) for a in went)
        if lag and not again and first > 0:
            then = self._of(first).get(first, 0.0)
            then *= self.reaches[on] / self.reaches[first]
        out = self.out(turn)
        still = sum(
            self._of(a).get(turn, 0.0)
            for a in asked
            if self._of(a).get(on) and self._able(a, turn)
        )
        return still / then / out if then and out else 0.0


#: What comes as the card itself does: the spell, and its entering.
_WITH_THE_CARD = frozenset({"spell", "triggered:enters"})


def _once_as_it_comes(link: object) -> bool:
    """Whether a line comes once, as the card itself does."""
    return getattr(link, "delivery", "") in _WITH_THE_CARD and not getattr(
        link, "repeatable", False
    )


def _made_with_the_card(made: TokenBodyLink) -> bool:
    """Whether a token is made as the card comes or by a chapter of it: a line that
    enters and attacks makes its first ones so."""
    return bool(
        made.chapter
        or _once_as_it_comes(made)
        or made.delivery == "triggered:enters or attacks"
    )


def came_on(asker: object, turn: int) -> int | None:
    """The turn the copies came whose line ``asker`` comes on own turn ``turn``: a
    chapter is asked of those that came so many turns before (CR 715.3c), a line that
    comes once as the card does of those of that very turn; ``None``: of every copy
    out."""
    chapter = getattr(asker, "chapter", 0)
    if chapter:
        return None if getattr(asker, "read_ahead", 0) else turn - chapter + 1
    return turn if _once_as_it_comes(asker) else None


def comes_alone(card: dict, asker: object) -> bool:
    """Whether a permanent's line ``asker`` comes as the card does, beside nothing the
    card makes later (:func:`own_tokens`, ``with_the_card``)."""
    from mtg_utils._analysis.links.impact import stays_as

    return stays_as(card) != "spell" and _once_as_it_comes(asker)


def waits(asker: object, board: Board) -> bool:
    """Whether a use of a line waits out the summoning sickness of its card
    (``impact.sick_wait``), so that no copy new that turn makes it."""
    from mtg_utils._analysis.links.impact import sick_wait

    return bool(
        getattr(asker, "sick", False) and sick_wait(cast("Any", asker), board)[0]
    )


def _copies(
    card: dict, board: Board, came: int | None = None, *, waits: bool = False
) -> _Copies:
    from mtg_utils._analysis.links.impact import (
        arrival_profiles,
        printed_value,
        stays_as,
    )

    held = arrival_profiles(printed_value(card), board, stays_as(card))
    return _Copies({a: dict(r) for a, r in held}, came, board.reaches, waits)


def own_number(
    card: dict, narrowed: Sequence[str], asker: object, board: Board, turn: int
) -> float:
    """How many tokens ``narrowed`` names the card's own lines have made that stand
    beside it as its line ``asker`` counts them (:func:`own_tokens`,
    :func:`_things_alive`). A line that counts what it makes itself is followed once
    (G756): what it made before at the number it reads without its own, and what
    another counting line makes at that number too."""
    link = cast("Any", asker)
    unit, ability = getattr(link, "unit", ""), getattr(link, "ability", "")
    came = came_on(link, turn)
    later = waits(asker, board)
    own = own_tokens(
        card,
        narrowed,
        board,
        turn,
        at=moment(link),
        unit="",
        face=str(getattr(link, "card", "")),
        ability=ability,
        followed=bool(getattr(link, "followed", False)),
        came=came,
        waits=later,
        with_the_card=comes_alone(card, link),
    )
    at = moment(link)
    things = _things_alive(
        card, narrowed, board, turn, at=at, but=unit, came=came, waits=later
    )
    return sum(one.count for one in own) + things + int(_twin(card, narrowed))


def _face_of(card: dict, made: TokenBodyLink) -> tuple[ConceptTree, tuple[str, ...]]:
    """What a token is as a face of its own, and its colours: a copy of the card is the
    card (CR 707.2)."""
    from mtg_utils._analysis.links.impact import _face_colours
    from mtg_utils._analysis.links.token_bodies import ITSELF

    if made.source == ITSELF:
        for tree in trees_for(dict(card)):
            if tree.name == made.card:
                return tree, _face_colours(card, tree.name) or ()
    cores = tuple(k for k in made.kinds if k in _CORE_TYPES)
    face = ConceptTree(
        name=made.card,
        oracle_id="",
        card_types=tuple(dict.fromkeys(("Creature", *cores))),
        card_subtypes=tuple(k for k in made.kinds if k not in _CORE_TYPES),
        card_supertypes=("Legendary",) if made.one_of_a_name else (),
        power=made.body.power,
        toughness=made.body.toughness,
    )
    return face, made.colours


def is_named(card: dict, made: TokenBodyLink, narrowed: Sequence[str]) -> bool:
    """Whether a token of the card's own is what a group's narrowing asks, token by
    token, "Goblin or Orc" by either; ``False`` where the read can't tell (a state no
    maker says)."""
    from mtg_utils._analysis.links.deaths import card_meets_narrowing

    left: list[str] = []
    for token in narrowed:
        kind, _, rest = token.partition(":")
        if kind in ("Another", "Token", "Attacking"):
            continue  # an attack's share is its reader's
        if kind == "NonToken":
            return False
        if kind in ("WithKeyword", "WithoutKeyword"):
            has = normalised_keyword_name(rest) in made.body.keywords
            if has != (kind == "WithKeyword"):
                return False
            continue
        left.append(token)
    face, colours = _face_of(card, made)
    return card_meets_narrowing(face, tuple(left), colours, types=True) is True


def own_tokens(
    card: dict,
    narrowed: Sequence[str],
    board: Board,
    turn: int,
    *,
    at: Moment = Moment.END,
    unit: str = "",
    face: str = "",
    ability: str = "",
    followed: bool = False,
    came: int | None = None,
    waits: bool = False,
    but: str = "",
    with_the_card: bool = False,
) -> tuple[OwnToken, ...]:
    """The creature tokens of the kind ``narrowed`` names that the card's own lines have
    made and that stand beside it on own turn ``turn``, FOR EACH COPY OUT THEN (a spell:
    for each cast that turn): the one reader of what a card's group, amount or event
    finds of its own (G770 (2)). Each is made at the turn and as often as the token
    count reads it (``impact.body_worth``), stays as a made token does, and is counted
    on the copies still out: for a line that comes once as the card comes, those that
    came that turn, for one that repeats, all that were out. One made on ``turn``
    itself is there where its line comes no later in the turn than ``at``
    (:func:`moment`); a line of the unit ``unit`` makes one use's before it asks.
    ``with_the_card``: the line asking comes as the card does, so only what comes with
    the card is there (not asked of a spell, whose tokens are of that cast);
    ``face``: the face that asks; ``ability``: the ability that counts them, whose own
    of that very turn come after its count; ``came``: the arrival turn of the copies
    asked of, where the asker says it; ``waits``: of those that came on an earlier turn
    alone (:func:`waits`); ``but``: an ability whose tokens are left out. A maker whose
    number is itself such a count
    makes what it reads without the card's own (``TokenBodyLink.followed``), and none
    for one so read; what feeds a maker's own event is left out: a loop is followed once
    (G756; LOW). None of a token gone at its
    turn's end but on that turn, none its card's own end makes, none of a copy of an
    unknown creature (LOW)."""
    from mtg_utils._analysis.links.token_bodies import AVERAGE, card_token_body_links

    out: list[OwnToken] = []
    for made in card_token_body_links(card):
        if (
            made.source == AVERAGE
            or made.own_death
            or made.cast_elsewhere
            or (face and made.card != face)
            or (followed and made.counts)
            or (but and made.ability == but)
            or (with_the_card and not _made_with_the_card(made))
            or not _whatever_chosen(made)
            or not is_named(card, made, narrowed)
        ):
            continue
        counts_first = bool(ability) and made.ability == ability
        this_use = made.unit == unit
        same = not this_use and moment(made) <= at and not counts_first
        once = fed.unfed(replace(made, followed=True) if made.counts else made)
        count = _of_one_use(card, once, board, turn) if this_use else 0.0
        if made.repeatable or not this_use:
            count += alive_on(
                card, once, board, turn, same=same, came=came, waits=waits
            )
        if count:
            out.append(OwnToken(made, count))
    return tuple(out)


def _of_one_use(card: dict, made: TokenBodyLink, board: Board, turn: int) -> float:
    """How many tokens one use on own turn ``turn`` makes."""
    times = its_own_times(card, made)
    if made.count:
        return float(times * made.count)
    return times * sum(n * share for n, share in levels(card, made, board, turn))


def its_own_times(card: dict, made: BodyLink) -> int:
    """How many times as many creature tokens a line makes for its own card's "if one or
    more tokens would be created under your control, twice that many are created
    instead" (CR 614.1a), 1 for a card without one. Not for a line that comes when the
    card is no longer there, nor for a legendary token, one of which stays (CR
    704.5j)."""
    gone = made.own_death or made.cast_elsewhere or made.graveyard
    if gone or getattr(made, "one_of_a_name", False):
        return 1
    times = 1
    for tree in trees_for(card):
        for unit in tree.units if tree.name == made.card else ():
            node, changed = unit.node, replacement_qty_mod(unit.node)
            if (
                unit.origin == "replacement"
                and replacement_event_tag(node) == "CreateToken"
                and replacement_token_owner_scope(node) != "Opponent"
                and changed is not None
                and changed[0] == "Times"
                and getattr(node, "condition", None) in (None, MISSING)
            ):
                times *= changed[1]
    return times


def one_at_a_time(made: TokenBodyLink) -> bool:
    """Whether each token of a repeating line ends the one its last use made: a
    legendary one of the same name (CR 704.5j), or one the ability itself takes away. A
    line that makes one only where none is there ends none, and a walker that paid
    loyalty for one has to earn it back first: its next is left out (HIGH)."""
    asks_none = made.asks is not None and made.asks[0].startswith(NOT)
    paid = made.loyalty is not None and made.loyalty < 0
    named = bool(made.one_of_a_name) and not (asks_none or paid)
    return made.repeatable and (named or made.ends_the_last)


def left_alone(
    card: dict, made: TokenBodyLink, board: Board, turn: int
) -> Mapping[int, float]:
    """For a token ``made`` makes on own turn ``turn``, the share of each later own turn
    on which no line of its own card has taken it away. Where each ends the last
    (:func:`one_at_a_time`), the next use does, made as often as the card still out then
    makes one (its turns taken as independent: HIGH where some games use it far more);
    a line the board reads as going off once (:func:`once_if_uncounted`) has no next.
    The chapter that sweeps its kind (``TokenBodyLink.swept_at``) ends every one, for a
    chapter is not scaled by its Saga's stay (``impact.at_chapter``; LOW where the Saga
    was removed first). Empty: nothing does."""
    from mtg_utils._analysis.links.impact import _body_as_used

    reaches = board.reaches
    if made.swept_at:
        ends = turn + made.swept_at - made.chapter
        return {at: float(at < ends) for at in range(turn + 1, len(reaches))}
    if not one_at_a_time(made):
        return {}
    read, uses = _body_as_used(card, made, board, held=True)
    if not read.repeatable:
        return {}
    copies, used = _copies(card, board), dict(uses)
    came = [row for a, row in copies.rows.items() if a <= turn and row.get(turn)]
    here = sum(row[turn] for row in came)
    out: dict[int, float] = {}
    alone = 1.0
    for at in range(turn + 1, len(reaches)):
        if not (here and reaches[at]):
            break
        stands = sum(row.get(at, 0.0) for row in came) / here
        stands *= reaches[turn] / reaches[at]
        then = copies.out(at)
        alone *= 1 - stands * min(1.0, used.get(at, 0.0) / then if then else 0.0)
        out[at] = alone
    return out


def alive_on(
    card: dict,
    made: TokenBodyLink,
    board: Board,
    turn: int,
    *,
    same: bool = True,
    came: int | None = None,
    waits: bool = False,
) -> float:
    """How many of the tokens ``made`` makes are alive on own turn ``turn``, for each
    copy of the card out then (those that ``came`` on that turn, where given; with
    ``waits`` those of an earlier one);
    ``same``: one made that very turn is."""
    from mtg_utils._analysis.links.body_presence import read_on
    from mtg_utils._analysis.links.boost_impact import _stays
    from mtg_utils._analysis.links.impact import body_worth, stays_as

    copies = _copies(card, board, came, waits=waits)
    if stays_as(card) == "spell":
        # its tokens are those of this very cast
        casts = copies.rows.get(turn, {}).get(turn, 0.0)
        made_now = body_worth(card, made, board, lambda on: float(on == turn))
        return made_now / casts if casts and same else 0.0
    if not copies.out(turn):
        return 0.0
    lag = max(0, made.chapter - 1)

    def stands(on: int) -> float:
        if on > turn or (on == turn and not same) or (made.one_turn and on < turn):
            return 0.0
        alive = _stays(on, read_on(board), "creature", None).get(turn, 0.0)
        alive *= left_alone(card, made, board, on).get(turn, 1.0)
        return alive * copies.share(on, turn, lag, again=made.repeatable)

    alive = body_worth(card, made, board, stands)
    # a line that comes once makes no more than its number
    most = (made.count or 0) * its_own_times(card, made)
    return min(alive, most) if most and not made.repeatable else alive


def size_levels(card: dict, link: TokenBodyLink, board: Board, turn: int) -> Spread:
    """The sizes a token counted as it is made (``TokenBodyLink.sized_by``) has on own
    turn ``turn``, as (power and toughness, share); ONE where no file of the board
    answers (row ``R2T.G1``). A creature that counts your graveyard's creature cards as
    it dies is one more beside those already there (CR 608.2h: counted as the effect
    is applied)."""
    from mtg_utils._analysis.links import body_presence as bp
    from mtg_utils._analysis.links.token_bodies import GREATEST

    key, itself = link.sized_by, False
    if key == how_many.PAID_X:
        found = x_on(card, link, board, turn)
    elif key == GREATEST:
        some = board.at_least("yours", 1, turn)
        greatest = bp.split_levels(board.on_turn(board.your_greatest_power, turn))
        found = tuple((n, share * some) for n, share in greatest)
    elif key == having.BURIED and link.own_death:
        found = tuple((n + 1, share) for n, share in having.buried(turn))
    else:
        out, itself = standing(card, link, key)
        found = how_many.levels_of(
            key, card, board, turn, out=out, itself=itself, asker=link
        )
    return tuple((n * link.size_times, s) for n, s in found) or ((1, 1.0),)


def bodies_on(
    card: dict, link: TokenBodyLink, board: Board, turn: int
) -> tuple[tuple[CreatureBody, float], ...]:
    """The bodies a token made on own turn ``turn`` can have, with their shares: a 0/0
    is none (CR 704.5f). Counters it gets as it is made come on top of its printed
    size."""
    if not link.sized_by:
        return ((alive(link), 1.0),)
    power, toughness = (
        (link.body.power or 0, link.body.toughness or 0) if link.laid else (0, 0)
    )
    return tuple(
        (replace(link.body, power=power + n, toughness=toughness + n, unread=""), share)
        for n, share in size_levels(card, link, board, turn)
        if toughness + n
    )
