"""The count of generic events: the effects no family reads, counted as EVENTS per
seen copy over a game, one part an effect and a side, never added across kinds or
sides; QUICK PASS throughout (the owner's decisions 74, 75 and 82; ADR-0070's
amendment "the quick pass: the generic events family"). No worth.

It reads the generic event links (``links.effect_events``) the registry counts: the
units no other family reads (``families._effect_events_built``); nothing the tuner
reads reads it.

ONE LINK's uses over a game ``q(t)`` by own turn are the shared machinery's
(``life_impact.uses`` on the reading the count-once ceiling takes,
``life_impact.reading``), as the counts of taps and mills read them: a one-shot's
cast turns, an activated ability's turns out at the board's use rate, a loyalty
ability's own route, a trigger at its event's rate or, on an event no board reads,
once (:data:`COUNTED_ONCE`), each board on its own timing (decision 14). ``N`` is
the effect's typed count a use (1 where none is typed; an untap of all your creatures
the ones that attacked, :func:`_untapped`; another group read as one,
:data:`GROUP_AS_ONE`), ``c`` the one condition value (``Board.conditional``) for a
condition the ability states, read on the link with its condition LIFTED
(``quick_pass.lifted``) only where ``quick_pass.admits`` takes the condition in,
and ``P`` the opponents a use reaches (``Board.opponents``; one for one player):

* YOURS = sum_t q(t) x N x c, for an effect of no player reach (the controller's)
  and for each player's;
* THEIRS = sum_t q(t) x N x P x c, for each opponent's, a triggering opponent's
  and each player's; a target player's is read as one opponent
  (:data:`TARGET_PLAYER`).

Unsized, 0 with a word: a side the reads cannot place, an effect another player
decides, a meld's other card (:data:`COUNTERPART`), X or a counted number, a
condition the quick pass does not read, an effect in an ability the card hands
out. Every sized part is QUICK PASS (G265),
whatever its inputs. A card's links are summed per part as the other numbers sum
them (``impact.sum_by_ability``).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, NamedTuple, cast

from mtg_utils._analysis.links import (
    fed,
    gates,
    having,
    how_many,
    how_often,
    own_counts,
    token_counts,
    turn_events,
)
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.answers import NO_CONDITION
from mtg_utils._analysis.links.boost_impact import before_its_other_arm, holding
from mtg_utils._analysis.links.boosts import (
    ATTACHED,
    PAID_THEN,
    BoostLink,
    card_boost_links,
)
from mtg_utils._analysis.links.cost_impact import own_casts
from mtg_utils._analysis.links.deaths import _narrowing, card_leave_links
from mtg_utils._analysis.links.draw_impact import (
    IN_YOUR_HAND,
    UNREAD_FILTER,
    in_your_hand,
    permitted_share,
    takes_share,
)
from mtg_utils._analysis.links.effect_events import (
    ANY_OF,
    BLANKED_A_ROUND,
    DEFENSE,
    DOOR_LOCK,
    EACH_PAYMENT,
    GROUP,
    LOSES,
    OF_A_KIND,
    OTHERS,
    STORM,
    UNTAP,
    WITH_COUNTER,
    X_AMOUNT,
    EffectEventLink,
    card_effect_event_links,
    plain_use,
)
from mtg_utils._analysis.links.graveyard_moves import card_graveyard_links
from mtg_utils._analysis.links.how_many import PERMANENT, answered, board_counts, levels
from mtg_utils._analysis.links.impact import (
    arrival_profiles,
    card_link_impact,
    cast_by,
    impact,
    outcomes_chance,
    outcomes_weighed,
    printed_value,
    rated_by_its_stay,
    stays_as,
    sum_by_ability,
)
from mtg_utils._analysis.links.life_impact import as_it_ends, reading, uses
from mtg_utils._analysis.links.mana_impact import tapped_price_on
from mtg_utils._analysis.links.outcomes import arm_chance, arm_value, taken
from mtg_utils._analysis.links.supplies import (
    cost_spend,
    others_tapped,
    tapped_beside,
)
from mtg_utils._analysis.links.token_counts import face_x
from mtg_utils._card_ir.crosswalk.reads import (
    fixed_count,
    iter_cost_leaves,
    names_attached_object,
    tag_of,
)
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._analysis.links.life import LifeLink
    from mtg_utils._card_ir.trees import ConceptTree

# ── words: unsized (a link counted 0) ─────────────────────────────────────────────
UNREAD_SIDE = "unsized: whose player the effect reaches is not read"
OPPONENT_DECIDES = "unsized: another player decides whether it happens"
X_COUNT = "unsized: X events a use (the X chosen is not read)"
COUNTED_AMOUNT = "unsized: a counted number of events a use"
CONDITION_OUT = "unsized: a condition the quick pass does not read"
GRANTED = "unsized: an effect in an ability the card grants (its uses are not read)"
# ── words: stated readings a sized link carries ───────────────────────────────────
TARGET_PLAYER = "stated: a target player read as an opponent (one player)"
GROUP_AS_ONE = "stated: an effect on a group read as one event"
GROUP_TAPPED = (
    "counted: your attackers of that turn, the creatures an untap of all finds tapped"
    " (LOW: a creature tapped for mana or by an opponent; HIGH: vigilance)"
)
COUNTED_ONCE = "stated: counted once"
MOST_TARGETS = (
    "HIGH: an event for each target its words allow ('up to three', 'one or two'), as"
    " if all were there and chosen"
)
PAID_EACH_TIME = (
    "stated: an optional payment read as paid at the condition value (HIGH)"
)
#: A win that waits for an opponent to lose, on a board of one opponent.
WON_ALREADY = "a win as the one opponent loses: the game is won already (CR 104.2a)"
NEXT_SPELL = (
    "stated: waits for your next instant or sorcery that turn, at your counted casts"
)
NEXT_ABILITY = (
    "stated: waits for you to activate such an ability that turn, by its step a turn"
)
PICKY = "stated: a target the board does not always hold, at the condition value"
OWN_X = "stated: X as the lands leave mana for that turn (HIGH: nothing else is cast)"
PAID_FIRST = "stated: nothing on the turns its own energy pays for (LOW: other cards')"


PICKED = "a target of yours of a kind, at the counted chance you have one, else .7"
#: An untap of the creature the same instructions make bigger (:func:`_a_tricks_own`).
TRICKS_TARGET = (
    "stated: a trick's own target is tapped as often as any creature of yours (LOW: its"
    " caster picks the moment)"
)
#: An untap of up to so many target creatures by a spell (:func:`_each`).
AN_ATTACKS_TARGETS = (
    "stated: as many of its targets as an attack has tapped, as if always cast on a"
    " turn with one (HIGH: a trick is cast on other turns too, and finds fewer tapped)"
)
PICKED_FROM = "counted: a card of the kind in your graveyard, by own turn"
#: Counters taken off a permanent of theirs (:data:`WITH_COUNTER`).
COUNTER_THERE = (
    "stated: a creature of theirs with a counter to take, at the board's share of one"
    " (LOW in a set of counters; a planeswalker's or a Saga's are uncounted)"
)
COUNTERPART = (
    "stated: needs the other card of its meld pair, as seldom seen as a second copy"
)
#: The effect that needs one other card of the deck (CR 713.1a).
MELD = "Meld"

WORDS: tuple[str, ...] = (
    NEXT_SPELL,
    WON_ALREADY,
    PICKY,
    COUNTER_THERE,
    TRICKS_TARGET,
    AN_ATTACKS_TARGETS,
    UNREAD_SIDE,
    OPPONENT_DECIDES,
    X_COUNT,
    COUNTED_AMOUNT,
    CONDITION_OUT,
    GRANTED,
    COUNTERPART,
    TARGET_PLAYER,
    GROUP_AS_ONE,
    GROUP_TAPPED,
    COUNTED_ONCE,
    PAID_EACH_TIME,
    OWN_X,
    PAID_FIRST,
)

#: Every sized part's status (``quick_pass.QUICK``).
QUICK = qp.QUICK
YOURS = "yours"
THEIRS = "theirs"
_YOURS: frozenset[str] = frozenset({YOURS, "each"})
_THEIRS: frozenset[str] = frozenset({THEIRS, "each", "target_player"})
_STATIC = "static"
#: A survival trigger's condition and moment (``terms.condition_leaf``).
_TAPPED, _AT_A_STEP = "SourceIsTapped", "triggered:phase"
#: The narrowing of a creature that is tapped (``deaths._narrowing``).
_ONE_TAPPED = "Tapped"


_A_STEP = "triggered:phase"
_END = "End"


@dataclass(frozen=True)
class LinkEvents:
    """One link's events over a game on one board, per seen copy; ``word`` why it
    counts 0 (``""`` where sized)."""

    yours: float = 0.0
    theirs: float = 0.0
    word: str = ""
    words: frozenset[str] = frozenset()


#: An effect that does nothing but where its condition holds ("if it's suspected, it's
#: no longer suspected"; "all suspected creatures are no longer suspected"), stated or
#: not, and how often: a suspected creature there, uncounted (HIGH where nothing of the
#: set suspects one).
_ITS_OWN_CONDITION = {"Unsuspect": "seldom"}


def _of_its_own(link: EffectEventLink) -> str:
    """The step of :data:`_ITS_OWN_CONDITION` for ``link``; ``""`` for any other effect
    and for one on the card itself, whose own line says when. A copy for each payment
    (:data:`EACH_PAYMENT`: no count holds how often one is paid) is one copy on three
    casts in ten: LOW in a deck of energy for Reiterating Bolt, HIGH in any other."""
    if link.how_many == EACH_PAYMENT:
        return "sometimes"
    itself = link.acts_on == "itself"
    return "" if itself else _ITS_OWN_CONDITION.get(link.verb, "")


def _admitted(link: EffectEventLink) -> bool:
    counted = link.second_of or _of_its_own(link)
    if link.own_condition and link.asks is not None and taken(link.branch) is not None:
        # the arm an "instead" gives: its condition is the link's own, read once
        link = replace(link, branch=())
    return not link.conditional or bool(counted) or qp.admits(link)


def _own_x(card: dict, link: EffectEventLink) -> tuple[int, float]:
    """(the ``{X}`` symbols, the other mana) of the cost the link's X is paid in: the
    ability's own (its mana counts each symbol one), else its face's."""
    if link.how_many != X_AMOUNT:
        return 0, 0.0
    if link.delivery == "activated":
        return link.x, float(link.mana_in - link.x)
    paid = link.delivery == "spell" or link.own_moment
    return face_x(card, link.card) if paid else (0, 0.0)


#: What an untap's group says of its creatures that the count of attackers holds
#: already.
_THAT_ATTACK = frozenset({"Attacking", "AttackedThisTurn"})
#: The triggers of a card that attacks itself (a creature is exerted as it does).
_IT_ATTACKS = frozenset({"triggered:attacks", "triggered:exerted"})


def _untapped(link: EffectEventLink, board: Board, turn: int) -> float | None:
    """The creatures one untap of a group untaps on own turn ``turn``. Only a tapped
    permanent can be untapped (CR 701.26b) and yours are tapped by attacking (CR
    508.1f): the attackers of that turn, of a turn with an attack where the untap's
    player picks it or its line attacks (an opponent's are the mirror of yours, ruling
    G724.2), times the share of your creatures that are of its kind; ``None`` for a
    creature type (its share is its own set's, another file's), where no file holds the
    kind, and for any other effect."""
    if link.group is None or any("Subtype:" in kind for kind in link.group):
        return None
    there = turn_events.attackers(turn, board, together=link.chosen)
    if OTHERS in link.group and link.delivery in _IT_ATTACKS:
        there -= 1  # the card itself is one of them
    for kind in set(link.group) - _THAT_ATTACK - {OTHERS}:
        share = having.creature_share(kind, turn, board)
        if share is None:
            return None
        there *= share
    return there


#: The ladder's step of the turns on which a battle stands: .38 to .49 of the turns
#: Etched Host Doombringer was cast in MOM's logs.
BATTLE_STANDS = "even"


def _each(card: dict, link: EffectEventLink, board: Board, turn: int) -> float:
    """The events of one use on own turn ``turn``: its printed number, the creatures an
    untap of all of them, or of up to so many, finds tapped (:func:`_untapped`,
    ``having.tapped_by_your_attack``), the X that turn's lands
    leave mana for (``how_many.x_paid``), or for storm the other spells of the turn it
    is cast on (``how_many.BESIDE_IT``: the asking cards' own casts; HIGH where one is
    cast after it, LOW without an opponent's, and LOW by half and more for a card whose
    player builds a turn of spells)."""
    if link.verb == STORM:
        cast = how_many.levels(how_many.BESIDE_IT, board, turn, out=False, itself=False)
        return sum(n * share for n, share in cast)
    if link.count is not None and link.verb == DEFENSE and link.option is not None:
        # a mode: its card's count is the whole choice's, and a battle must stand
        return link.count * qp.step(BATTLE_STANDS)
    if link.count is not None and link.fewer and link.of_creatures:
        # "untap up to four target creatures": those its player's attack has tapped
        attacked = link.delivery in _IT_ATTACKS
        return having.tapped_by_your_attack(turn, link.count, itself=attacked)
    if link.count is not None:
        tapped = _untapped(link, board, turn)
        if tapped is not None:
            return link.count * tapped
        return link.count * (permitted_share(link.permitted) if link.permitted else 1)
    symbols, other = _own_x(card, link)
    return sum(n * share for n, share in how_many.x_paid(other, symbols, board, turn))


#: The win :data:`WON_ALREADY` is a zero of.
_AS_ONE_LOSES = ("WinTheGame", "triggered:losesgame")


def zero_word(card: dict, link: EffectEventLink, board: Board) -> str:
    """Why this number counts ``link`` 0 by its own facts, or ``""``."""
    if (link.verb, link.delivery) == _AS_ONE_LOSES and board.opponents <= 1:
        return WON_ALREADY
    if link.delivery == _STATIC:
        return GRANTED
    if word := gates.chosen_name_word(link, card):
        return word
    if link.alongside and link.dropped_condition:
        # never read as certain: the line stays open
        return NO_CONDITION
    if not link.side:
        return UNREAD_SIDE
    if link.opponent_decides:
        return OPPONENT_DECIDES
    if link.count is None and not _own_x(card, link)[0]:
        return X_COUNT if link.how_many == X_AMOUNT else COUNTED_AMOUNT
    if not _admitted(link):
        return CONDITION_OUT
    if link.takes and takes_share(link.takes) is None:
        return UNREAD_FILTER
    return ""


def link_words(link: EffectEventLink, board: Board) -> frozenset[str]:
    """The stated readings a sized link carries on ``board``."""
    out: set[str] = set()
    if link.side == "target_player":
        out.add(TARGET_PLAYER)
    if link.how_many == GROUP:
        sized = _untapped(link, board, 1) is not None
        out.add(GROUP_TAPPED if sized else GROUP_AS_ONE)
    if link.fewer:
        tapped = link.of_creatures and link.delivery not in _IT_ATTACKS
        out.add(AN_ATTACKS_TARGETS if tapped else MOST_TARGETS)
    if link.pays:
        out.add(PAID_EACH_TIME)
    if link.waits:
        out.add(NEXT_SPELL)
    if link.awaits:
        out.add(NEXT_ABILITY)
    if link.takes:
        out.add(IN_YOUR_HAND)
    if link.picked_from:
        out.add(PICKED_FROM)
    elif link.picky:
        counter = link.picks == WITH_COUNTER
        out.add(COUNTER_THERE if counter else PICKED if link.picks else PICKY)
    if link.verb == MELD:
        out.add(COUNTERPART)
    if link.count is None:
        out.add(OWN_X)
    if link.paid_first is not None:
        out.add(PAID_FIRST)
    read = qp.lifted(link) if link.conditional else link
    if token_counts.is_counted(link.later_event):
        read = replace(read, unpriced=())  # at its event's own count
    out.update(f"{COUNTED_ONCE}: {why}" for why in read.unpriced)
    return frozenset(out)


def _held_chance(
    link: EffectEventLink, card: dict, board: Board
) -> Callable[[int], float] | None:
    """The counted chance, by own turn, that you have what the link's condition asks
    (``boost_impact.holding``); ``None`` where no file answers."""
    if step := _of_its_own(link):
        return lambda _turn: qp.step(step)
    if link.asks is None:
        return None
    asker = BoostLink(
        card=link.card,
        rule="",
        verb=link.verb,
        unit=link.unit,
        delivery=link.delivery,
        turns=link.turns,
        sorcery_speed=link.sorcery_speed,
        asks=link.asks,
    )
    return holding(asker, card, board)


def _at_first(
    link: EffectEventLink,
    uses_of: tuple[tuple[int, float], ...],
    held: Callable[[int], float] | None,
    card: dict,
    board: Board,
    *,
    once: bool,
) -> tuple[tuple[int, float], ...] | None:
    """``uses_of`` of a line that waits each turn and is used ``once``, on the turns
    what its condition asks is first there, by its counted chance ``held``
    (``gates.at_first``). ``None`` for any other line, whose uses take the chance of
    their own turn, and for uses that are the line's own count: that holds the turns it
    waited."""
    if not once or held is None or link.asks is None:
        return None
    if link.own_use is not None and link.own_use.holds:
        return None
    first = gates.asked_to_use(link, card)
    gate = gates.Gate(link.asks[0], when=gates.moment(link), to_use=first)
    if not gates.waits_to_be_used(link, (gate,)):
        return None
    copy = printed_value(card), board, stays_as(card)
    return gates.at_first([(gate, held)], uses_of, link, *copy)


def _later_event(
    card: dict, link: EffectEventLink, board: Board
) -> Callable[[int], float] | None:
    """How often a round brings the second of an event in a turn the link's trigger
    waits for ("whenever you draw your second card each turn"), where a file counts it
    (``token_counts.later_event``, the token makers' own read); what the card's own
    lines feed is read in the uses themselves (``fed.on``)."""
    return token_counts.second_in_a_turn(
        card, link.later_event, theirs=link.anyones_event, board=board
    )


def _once_unpaid(card: dict, paid: int, board: Board) -> tuple[tuple[int, float], ...]:
    """The firings of a step of your turn past the ``paid`` first ones: a copy's own
    turns out later than that (its arrival turn has passed the step)."""
    mana_value, stays = printed_value(card), stays_as(card)
    return tuple(
        (turn, weight)
        for came, weights in arrival_profiles(mana_value, board, stays)
        for turn, weight in weights
        if turn - came > paid
    )


def _some_there(key: str, turn: int) -> float:
    """The counted chance on own turn ``turn`` that your graveyard holds a card of the
    kind ``key`` counts (``having.counted``)."""
    return sum(share for n, share in having.counted(key, turn) if n)


class _Share(NamedTuple):
    """One thing a use waits for."""

    #: Its chance on an own turn, or the same on every turn.
    on: Callable[[int], float] | float
    #: Whether the line's own count holds it: without it no use is logged.
    counted: bool


def _uses(link: EffectEventLink, card: dict, board: Board) -> tuple:
    """``(turn, q)`` of the link's uses (its condition lifted where it states one),
    with the one condition value for that condition; none for a use gated on a cast
    from another zone than the hand. Where ``board`` reads the line's own count, the
    uses are the count's, and only what it does not hold is taken off them."""
    link = own_counts.on(card, gates.beside(link, card), board)
    if link.cast_elsewhere:
        return ()
    if link.paid_first is not None:
        # (the log counts every firing, the paid ones too)
        link = replace(link, own_use=None)
    read = qp.lifted(link) if link.conditional else link
    # "at your second main phase, if this creature is tapped" (survival): it attacked,
    # so never on the turn it arrives (CR 302.6), as a boost of the kind is read
    survived = link.condition == _TAPPED and link.delivery == _AT_A_STEP
    if survived:
        read = replace(read, sick=True)
    later = _later_event(card, link, board)
    if later is not None:
        # once a turn out at most, as an end step's trigger is, on the counted share of
        # them (``token_counts.since_it_came``: the turn it arrives is held to it there)
        read = replace(read, delivery=_A_STEP, step=_END, unpriced=())
    life = reading(cast("LifeLink", read), card, board)
    ends = as_it_ends(card, cast("LifeLink", link), board)
    got = uses(life, printed_value(card), ends, stays_as(card))
    if link.paid_first is not None:
        got = _once_unpaid(card, link.paid_first, board)
    asks = link.conditional or link.verb in _ITS_OWN_CONDITION
    held = _held_chance(link, card, board) if asks else None
    first = _at_first(link, got, held, card, board, once=not life.repeatable)
    if first is not None:
        # those uses are net of the condition, which is not asked again below
        got, held = first, _always
    shares = _waits_for(link, card, board, held, survived=survived, later=later)
    if link.own_use is not None:
        counted = [share for share in shares if share.counted]
        got = own_counts.level(link, got, lambda turn: _all_of(counted, turn))
        if link.own_use.holds:
            shares = [share for share in shares if not share.counted]
    if link.verb == MELD:
        # the two become one once, not on every turn
        times = sum(n for _t, n in got)
        most = cast_by(printed_value(card), board, stays_as(card))
        got = tuple((t, n * min(1, most / times)) for t, n in got) if times else got
    return tuple((turn, count * _all_of(shares, turn)) for turn, count in got)


#: When a trick is cast, or the Aura that is one comes: its player's own moment.
_A_TRICKS_MOMENT = frozenset({"spell", "triggered:enters"})


def _a_tricks_own(card: dict, link: EffectEventLink) -> bool:
    """Whether ``link`` untaps the one creature a trick's own boost is on ("target
    creature gets +2/+2 ... Untap it"), or the one an Aura or Equipment comes onto and
    boosts for as long as it is there: cast for the boost, it finds its target tapped
    or not. An untap of several counts the tapped ones already (:func:`_each`)."""
    several = link.group is not None or (link.fewer and link.of_creatures)
    if link.verb != UNTAP or several or link.delivery not in _A_TRICKS_MOMENT:
        return False
    on_host = _untaps_its_host(card, link)
    return any(
        one.unit == link.unit or (on_host and one.held == ATTACHED)
        for one in card_boost_links(card)
    )


def _untaps_its_host(card: dict, link: EffectEventLink) -> bool:
    """Whether the ability of ``link`` untaps the permanent its Aura or Equipment is on
    ("untap enchanted permanent")."""
    unit = gates.unit_named(card, link.unit)
    return any(
        tag_of(effect.node) == "SetTapState"
        and names_attached_object(getattr(effect.node, "target", None))
        for effect in getattr(unit, "effects", ())
    )


def _all_of(shares: Sequence[_Share], turn: int) -> float:
    return math.prod(
        one.on if isinstance(one.on, (int, float)) else one.on(turn) for one in shares
    )


def _always(_turn: int) -> float:
    return 1.0


def _a_counted_copy(card: dict, link: EffectEventLink, board: Board) -> bool:
    """Whether ``link`` is the spell a card prepares (CR 723.3c), read on the casts of
    its copy that were counted."""
    from mtg_utils._analysis.links import faces

    counted = own_counts.of(card) if board.own_counts else None
    if counted is None or not counted.prepared:
        return False
    return faces.copy_mana(card, link.card, board) > 0


def _waits_for(
    link: EffectEventLink,
    card: dict,
    board: Board,
    held: Callable[[int], float] | None,
    *,
    survived: bool,
    later: Callable[[int], float] | None,
) -> list[_Share]:
    """All a use of ``link`` waits for beside its event and its price; ``held``: the
    counted chance of its condition (:func:`_held_chance`)."""
    counted = link.own_use
    offered = counted is not None and counted.accepted is not None
    asked = counted is not None and counted.asked
    aimed = own_counts.aimed(card, link)
    out: list[_Share] = []
    if link.verb == MELD:
        # its condition is the other card itself, seen as seldom as a second copy of a
        # card: asked before the line triggers (CR 603.4), and nobody pays for the
        # ability of one half alone
        out.append(_Share(board.second_copy_seen, counted=True))
        if link.pays:
            out.append(_Share(board.conditional, offered))
    elif link.second_of:
        # "if this is the second time this ability has resolved this turn": the share of
        # its uses that are not the turn's first, as a boost under it is read
        out.append(_Share(lambda t: own_counts.second_share(link, t), counted=False))
    elif held is not None:
        # what the condition asks is counted by turn: that share, not the one value
        out.append(_Share(held, asked))
    elif survived:
        out.append(_Share(board.attack_rate, counted=True))
    elif link.condition in PAID_THEN and "tapped" in dict(link.spends):
        # "you may tap three untapped creatures. If you do": the uses are the turns you
        # have them, and tapping them costs no more
        pass
    elif link.conditional:
        # a part a file counts beside one nobody does keeps its share (``gates.share``)
        part = gates.share(link, card, board)
        out.append(_Share(board.conditional if part is None else part, asked))
    if not link.conditional and (arm := taken(link.branch)) is not None:
        # the arm an "instead" or an "if you don't" gives: the condition's value, once
        out.append(_Share(arm_value(arm, board.conditional), counted=False))
    if any((arm.kind, arm.arm) == ("otherwise", "rest") for arm in link.branch) and (
        first := before_its_other_arm(link.unit, card, board)
    ):
        out.append(_Share(first, counted=False))
    if link.takes:
        out.append(
            _Share(lambda t: in_your_hand(link.takes, t, link.delivery), offered)
        )
    if (tapped := _kind_tapped(link, card)) is not None:
        out.append(
            _Share(lambda t: _there_to_tap(*tapped, card, board, t), counted=True)
        )
    if link.picked_from:
        out.append(_Share(lambda t: _some_there(link.picked_from, t), aimed))
    elif link.picks and _held(link, card, board, 1) is not None:
        out.append(_Share(lambda t: cast("float", _held(link, card, board, t)), aimed))
        if link.verb == DOOR_LOCK:
            # that a door of it is still locked is stated, at the one condition value
            out.append(_Share(board.conditional, aimed))
    elif link.picky:
        out.append(_Share(board.conditional, aimed))
    if link.verb == BLANKED_A_ROUND:
        # "up to one target" of theirs: the line triggers, and is counted, with none of
        # them there (CR 115.6)
        out.append(_Share(lambda t: board.at_least("theirs", 1, t), aimed))
    if _a_tricks_own(card, link):
        # only a tapped permanent can be untapped (CR 701.26b): the share a "target
        # tapped creature" is read by; the line's own log counts its uses, never what
        # they found
        out.append(_Share(board.names((_ONE_TAPPED,)), counted=False))
    if later is not None:
        out.append(_Share(later, counted=True))
    if link.variant == LOSES:
        # the turn it is given is one attack: "when it deals combat damage to a player"
        out.append(_Share(board.combat_rate("damage_player"), counted=False))
    waits = link.waits or bool(link.awaits)
    followed = own_counts.followed_up(card, link, board) if waits else None
    if followed is not None:
        # its own trigger has a number in the log: how many of the uses it followed
        out.append(_Share(followed, counted=False))
    elif waits and not _a_counted_copy(card, link, board):
        # "when you next cast an instant or sorcery spell this turn", in the card's
        # sets (nobody casts a prepared copy for nothing: its counted casts hold that
        # spell); a logged use of an ability was paid for with that spell in hand, or
        # with the ability it waits for there to be used
        paid = counted is not None and counted.holds and link.delivery == "activated"
        comes = (
            (lambda _t: how_often.placed_share(link.awaits))
            if link.awaits
            else (lambda t: own_casts("instant_sorcery", t, board))
        )
        out.append(_Share(comes, paid))
    return out


def _kind_tapped(link: EffectEventLink, card: dict) -> tuple[str, int] | None:
    """The one kind of creature an ability's cost taps, and how many ("Tap an untapped
    legendary creature you control"), where a file counts the kind by number. Not of a
    line that adds mana: the mana number reads its uses without it, and a price and what
    it buys stand at one number of uses (G793)."""
    unit = gates.unit_named(card, link.unit)
    if any(tag_of(effect.node) == "Mana" for effect in getattr(unit, "effects", ())):
        return None
    for leaf in iter_cost_leaves(getattr(getattr(unit, "node", None), "cost", None)):
        if tag_of(leaf) != "TapCreatures":
            continue
        kinds = _narrowing(getattr(leaf, "filter", None))
        requirement = getattr(leaf, "requirement", None)
        many = fixed_count(getattr(requirement, "count", None))
        if len(kinds) == 1 and having.counted_kind(kinds[0]) and many:
            return kinds[0], many
    return None


def _there_to_tap(kind: str, many: int, card: dict, board: Board, turn: int) -> float:
    """The counted chance on own turn ``turn`` of ``many`` creatures of ``kind``."""
    out = "Creature" in str(card.get("type_line") or "")
    there = having.creatures(kind, many, board, turn, out=out, itself=False)
    return board.conditional if there is None else there


def _one_of(picks: str, board: Board, turn: int) -> float | None:
    """The counted chance that you have a permanent of one of the subtypes on own turn
    ``turn`` (``board_counts.json``), a kind no file counts read as none (LOW);
    ``None`` where none is counted."""
    held = [
        1 - dict(levels(key, board, turn, out=False, itself=False)).get(0, 0)
        for kind in picks.split(ANY_OF)
        if kind in board_counts()["permanents"]
        and answered(key := PERMANENT + kind, board)
    ]
    return 1 - math.prod(1 - share for share in held) if held else None


def _held(link: EffectEventLink, card: dict, board: Board, turn: int) -> float | None:
    """The counted chance that you have the creature its target asks for on own turn
    ``turn`` (``having.chance``); ``None`` where no file holds it. A use there is once
    (Escape Tunnel's sacrifice) waits for its best turn: the best chance from ``turn``
    on, in the games that last till then."""
    out = "Creature" in str(card.get("type_line") or "")
    if link.verb in OF_A_KIND:
        return _one_of(link.picks, board, turn)
    if link.picks == WITH_COUNTER:
        named = board.with_counter
        return 1 - board.none_named(THEIRS, named, board.opponents, turn=turn)
    there = having.chance(link.picks, 1, board, turn, out=out, itself=False)
    if there is None or link.repeatable or link.delivery != "activated":
        return there
    later = range(turn, len(board.reaches))
    return max(
        cast("float", having.chance(link.picks, 1, board, t, out=out, itself=False))
        * (board.reaches[t] / board.reaches[turn])
        for t in later
        if board.reaches[turn]
    )


def _used(link: EffectEventLink, card: dict, board: Board) -> float:
    """``sum_t q(t)`` on the link (:func:`_uses`)."""
    return sum(count for _turn, count in _uses(link, card, board))


def played_turns(card: dict, unit: str, board: Board) -> tuple[tuple[int, float], ...]:
    """``(turn, q)`` of the plays unit ``unit`` of ``card`` allows of a card set aside
    (hideaway, CR 702.75a), as this number counts them; none where it leaves the
    play uncounted."""
    return tuple(
        used
        for link in card_effect_event_links(card)
        if link.unit == unit
        and link.verb == "CastFromZone"
        and link_events(card, link, board).yours
        for used in _uses(link, card, board)
    )


def link_asked(card: dict, link: EffectEventLink, board: Board) -> float:
    """The mana the link's optional payments take over a game, in mana that had a
    use: what each asks, at each use, at the price of one mana asked on that turn
    (``mana_impact.tapped_price_on``, the equips' and pump abilities' call); 0
    where the link is left unsized."""
    if not link.asked or zero_word(card, link, board):
        return 0.0
    return link.asked * sum(
        q * tapped_price_on(turn, "use") for turn, q in _uses(link, card, board)
    )


def unit_uses(
    card: dict,
    face: str,
    index: int,
    board: Board,
    said: object = None,
    *,
    unfed: bool = False,
) -> float:
    """The uses of one ability per seen copy (:func:`unit_use_turns`, summed)."""
    used = unit_use_turns(card, face, index, board, said, unfed=unfed)
    return sum(count for _turn, count in used)


def unit_use_turns(
    card: dict,
    face: str,
    index: int,
    board: Board,
    said: object = None,
    *,
    unfed: bool = False,
    again: bool = False,
) -> tuple[tuple[int, float], ...]:
    """When one ability is used, ``(turn, count)`` per seen copy, read off the ability
    alone, or how often it does ``said``, one of its instructions
    (``effect_events.plain_use``); ``unfed``: what the card's other lines bring of its
    event left out; ``again``: with the uses after its first one, of an ability whose
    modes are each taken once in a game."""
    return tuple(
        (turn, used * _payers(tree, index, link, board, turn))
        for tree in trees_for(dict(card))
        if tree.name == face
        for plain in (plain_use(tree, index, said),)
        for link in (replace(plain, repeatable=True) if again else plain,)
        for turn, used in _uses(fed.unfed(link) if unfed else link, card, board)
    )


def _payers(
    tree: ConceptTree, index: int, link: EffectEventLink, board: Board, turn: int
) -> float:
    """The share of own turn ``turn`` the creatures a payment made as the line
    resolves taps are there ("you may tap two untapped creatures you control"); 1
    where the link's own spends hold them already (an activation's cost)."""
    if any(kind == "tapped" for kind, _each in link.spends):
        return 1.0
    share = 1.0
    for node in tree.units[index].iter_typed():
        if tag_of(node) != "TapCreatures":
            continue
        spent = others_tapped(tree, node, cost_spend(node))
        for _kind, each in (spent,) if spent else tapped_beside(tree, node):
            share = min(share, board.untapped_others(each, turn))
    return share


def _bought(card: dict, link: EffectEventLink, board: Board) -> float | None:
    """How often you give a permanent of yours away where that is the price of a token
    ("you may have target opponent gain control of target permanent you control. When
    you do, create ..."): once for each token it buys, at the token count's own uses;
    ``None`` for any other event."""
    if link.verb != "GiveControl" or not link.optional or link.side != YOURS:
        return None
    from mtg_utils._analysis.links.bodies import links_of, token_makers
    from mtg_utils._analysis.links.impact import body_worth
    from mtg_utils._card_ir.trees import trees_for

    made = [
        body_worth(card, body, board) / max(1, body.count or 1)
        for tree in trees_for(card)
        for index, _node, body in links_of(tree, token_makers)
        if f"{tree.name}|{index}" == link.unit and body.own_condition
    ]
    return max(made, default=None)


#: phase's verb of a removal's every-target form, paid by its overload cost.
_OVERLOAD = "Overload"


def taken_before(card: dict, link: EffectEventLink, board: Board) -> float | None:
    """How many permanents of an opponent's the instruction before ``link``'s takes over
    a game, where ``link`` is done once for each of them by its controller
    (:attr:`EffectEventLink.done_to`: "for each land destroyed this way, its controller
    may search"): the removal's own figure; ``None`` where it is not."""
    if not link.done_to:
        return None
    from mtg_utils._analysis.links import noncreature_impact as nc

    before = [one for one in card_leave_links(card) if link.done_to == one.instruction]
    if not before:
        return None
    if len(before) > 1 and any(one.verb == _OVERLOAD for one in before):
        # one target or each (CR 702.96a): the ways to cast it share out one cast,
        # and the removal's own figure sums them
        return abs(impact(card, board, THEIRS)[0])
    return max(
        abs(card_link_impact(card, one, board, THEIRS))
        if one.creature
        else nc.link_events(card, one, board, THEIRS)
        for one in before
    )


def _exiled_first(card: dict, link: EffectEventLink, board: Board) -> float:
    """The share of the uses of a line that lets you cast the one card it has just
    exiled from a graveyard ("exile up to one noncreature, nonland card from that
    player's graveyard. ... you may cast the exiled card") that found a card to exile:
    the graveyard number's own figure of that exile; 1 for a card from anywhere else."""
    from mtg_utils._analysis.links import graveyard_impact as gi

    for one in card_graveyard_links(card):
        if (
            one.unit == link.unit
            and one.to == "exile"
            and one.reach != "all"
            and link.verb in one.then
        ):
            moved = gi.link_moved(one, card, board)
            uses = math.fsum(q for _turn, q in _uses(link, card, board))
            return min(1.0, max(moved.yours, moved.theirs) / uses) if uses else 0.0
    return 1.0


def _host_stays(card: dict, link: EffectEventLink, board: Board) -> float:
    """The share of the copies still there in your next main phase, for a card you may
    cast as long as you control the permanent (``permitted``'s ``host``): its price is
    paid on a later turn than the permanent's own. Half of what is gone by the end of
    that turn is gone by then (stated: their turn and your attack take as much each);
    that the game lasts till then is the permission's own share. 1 for any other
    window."""
    if link.permitted != "host":
        return 1.0
    now = gone = 0.0
    for came, rows in arrival_profiles(printed_value(card), board, stays_as(card)):
        out = dict(rows)
        if came + 1 not in out or not board.reaches[came + 1]:
            continue
        now += out[came]
        later = out[came + 1] * board.reaches[came] / board.reaches[came + 1]
        gone += out[came] - later
    return 1 - gone / (now + now) if now else 0.0


def link_events(card: dict, link: EffectEventLink, board: Board) -> LinkEvents:
    """``link``'s events over a game on ``board``, per seen copy, each side (the
    module docstring): 0 with its word where the number leaves it unsized
    (:func:`zero_word`)."""
    word = zero_word(card, link, board)
    if word:
        return LinkEvents(word=word)
    each = _bought(card, link, board)
    if each is None:
        each = taken_before(card, link, board)
    if each is None:
        each = sum(
            q * _each(card, link, board, turn) for turn, q in _uses(link, card, board)
        )
        if link.permitted:
            each *= _exiled_first(card, link, board) * _host_stays(card, link, board)
    players = 1 if link.one_player else board.opponents
    words = link_words(link, board)
    if own_counts.followed_up(card, link, board) is not None:
        words -= {NEXT_SPELL}  # counted, on the card's own uses
    if _a_tricks_own(card, link):
        words |= {TRICKS_TARGET}
    return LinkEvents(
        yours=each if link.side in _YOURS else 0.0,
        theirs=each * players if link.side in _THEIRS else 0.0,
        words=words,
    )


@dataclass(frozen=True)
class Events:
    """A card's generic events over a game on one board, per seen copy: one part
    per (effect, side), never added (module docstring)."""

    #: ((effect, side), events), in the links' order
    parts: tuple[tuple[tuple[str, str], float], ...] = ()
    #: the stated readings of the sized links
    words: tuple[str, ...] = ()
    #: (word, effect) of each link counted 0 with a word
    left: tuple[tuple[str, str], ...] = ()
    #: the mana the payments ask (:func:`link_asked`), each unit's once
    asked: float = 0.0


#: phase's tags for an effect that confers a static, for a while or for good: it types
#: one sentence as several ("becomes a 3/2 creature. It can't be blocked"; "the same is
#: true for first strike, double strike, ...": Mutable Pupa; "can't cast instant or
#: sorcery spells, and can't activate abilities": Abeyance), so two in one use are one,
#: save what only the turn's second use confers (:func:`_once_more`).
CONFERS = ("GenericEffect", "ApplyPerpetual", "AddRestriction")


#: The outcomes the rules give their chance (a coin's side, CR 705.1; a die's row, CR
#: 706.1a): no count of a line's uses says which one came.
_BY_CHANCE = frozenset({"flip", "die"})


def events(
    card: dict, board: Board, links: Sequence[EffectEventLink] | None = None
) -> Events:
    """``card``'s generic events over a game on ``board``, per seen copy
    (:class:`Events`), over ``links`` (the registry's counted links:
    ``families.effect_event_links``)."""
    if links is None:
        from mtg_utils._analysis.links import families as fm

        links = fm.effect_event_links(card)
    read = [(link, link_events(card, link, board)) for link in links]
    keys = list(
        dict.fromkeys(
            (link.verb, side)
            for link, got in read
            for side, value in ((YOURS, got.yours), (THEIRS, got.theirs))
            if value
        )
    )
    parts = []
    for verb, side in keys:
        sized = [
            (
                getattr(got, side) * outcomes_chance(link, board, _BY_CHANCE),
                rated_by_its_stay(_as_a_line(link)),
            )
            for link, got in read
            if link.verb == verb and getattr(got, side)
        ]
        apart = own_counts.counted_apart(card, sized, board)
        if verb.startswith(CONFERS):
            apart = [(got, _once_more(link)) for got, link in apart]
        else:
            apart = outcomes_weighed(apart, board, _BY_CHANCE, card=card)
        parts.append(((verb, side), sum_by_ability(apart, event_rate=board.event_rate)))
    asked: dict[str, float] = {}
    for link, _got in read:
        # one payment a unit, however many effects it buys
        asked[link.unit] = max(asked.get(link.unit, 0.0), link_asked(card, link, board))
    words = {w for _link, got in read for w in got.words}
    left = [(got.word, link.verb) for link, got in read if got.word]
    return Events(
        parts=tuple(parts),
        words=tuple(sorted(words)),
        left=tuple(dict.fromkeys(left)),
        asked=sum(asked.values()),
    )


def _as_a_line(link: EffectEventLink) -> EffectEventLink:
    """``link`` under its own line's key where a spell has several and no choice is
    between them: the lines of one spell are each done as it resolves (CR 608.2c), so
    the raid copy of Howl of the Horde is one more event, not the first again."""
    if link.delivery != "spell" or link.option or link.branch:
        return link
    return replace(link, ability=link.unit)


def _once_more(link: EffectEventLink) -> EffectEventLink:
    """``link`` under a key of its own where it is what a line confers the second time
    it resolves in a turn (Sizzling Soloist): that use confers the line's first effect
    as well, so the two are two events. An "instead" gives the one for the other."""
    if not link.second_of or link.branch:
        return link
    return replace(link, ability=f"{link.ability}|{link.second_of}")


def outcome_chance(link: EffectEventLink, board: Board) -> float:
    """The chance of the exclusive outcomes the link sits in (a die's row, CR 706.1a;
    a coin's side, CR 705.1; ``outcomes.arm_chance``), for a link read by itself: the
    card's own sum (``impact.sum_by_ability``) weighs its arms."""
    chance = 1.0
    for arm in link.branch:
        chance *= arm_chance(arm, value=board.conditional)
    return chance


def link_value(card: dict, link: EffectEventLink, board: Board) -> tuple[float, str]:
    """One link's number for the coverage row, with its status: the larger of its
    two sides, never their sum, at :func:`outcome_chance`; QUICK PASS where sized, 0
    where unsized."""
    got = link_events(card, link, board)
    value = max(got.yours, got.theirs)
    value *= outcome_chance(link, board)
    return value, (QUICK if value else "")


__all__ = [
    "CONDITION_OUT",
    "COUNTED_AMOUNT",
    "COUNTED_ONCE",
    "COUNTERPART",
    "GRANTED",
    "GROUP_AS_ONE",
    "GROUP_TAPPED",
    "OPPONENT_DECIDES",
    "PAID_EACH_TIME",
    "QUICK",
    "TARGET_PLAYER",
    "UNREAD_SIDE",
    "WON_ALREADY",
    "WORDS",
    "X_COUNT",
    "Events",
    "LinkEvents",
    "events",
    "link_events",
    "link_value",
    "link_words",
    "outcome_chance",
    "played_turns",
    "zero_word",
]
