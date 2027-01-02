"""The card-draw number: the cards a card is expected to gain its controller.

Over a game, that is. A card link (``links.draws``) says how a card's text puts
cards at a player's disposal. This turns a link's facts into a count, the
sister of the mana number (``links.mana_impact``) and built on the same
machinery: a :class:`~links.impact.Board` for what a game looks like, its
arrival and stays (``impact.use_turns``, ``impact.paced``), the shared summing
rule (``impact.sum_by_ability``). Every input number is read from the general
inputs file ``data/general_inputs.json`` (written by ``~/mtg/tuner-work/
cause-graph/impact/general_inputs.py`` from E37's re-derived figures) or from
the ``Board``; this module holds none of its own.

One general formula (the owner's rulings of 2026-12-02, ADR-0070's amendment
"one general formula for every effect" and the backlog entry of that name):
the times an ability goes off, by how it is delivered, x the one general share
of its text a use delivers x the amount on the card or a count off the board x
the chance of a branch or condition. The owner's rulings of 2026-12-01 and
2026-12-02 on the card family it implements:

* cards GAINED, not netting the card itself: what a use puts into your hand or
  makes playable, less the cards of your hand the same use takes (discards,
  put-backs, a wheel's hand); a sacrifice or life paid takes nothing (rulings
  1, 7);
* yours only (``labels.gains_cards`` / ``selects_cards``: you, every player,
  or a player you pick); another player's gain is a fact (ruling 2);
* a card seen or swapped beyond what is kept (``DrawLink.filters``) at the
  stated quarter (ruling 3);
* a Clue, Blood or Map token at the one measured share cracked per token made
  (G5), each crack by its token's rule: a Clue a card, a Blood a card drawn
  and one discarded (a filtered card), a Map an explore (ruling 4);
* a play from outside the hand by its window, stated (ruling 5); a tutor to
  hand and a return to hand gained, a tutor to the top selection only (6);
* abilities that each spend the card (cycling against casting) are
  alternatives, by the shared summing rule (ruling 8);
* one delivered share, 0.95, for every gaining use, cast-delivered or not
  (G6); a conditional link, or one another player can stop, that share times
  the one condition value, whoever's the condition is; an optional one ("you
  may") as an unconditional one (the owner's rulings of 2026-12-02, the
  amendment "one value for every condition"); a cycling card the one measured
  cycled share (a land's its own); a cast trigger the average deck's count of
  its casts (ruling G731); an activated ability the one use-rate table
  (``Board.use_rate``).

The conservative rule (Dan's decision, 2026-11-29) as the other numbers read
it: a link counts each turn the card is out only where its ``unpriced`` is
empty and the board reads what its trigger watches; anything else counts once,
in the share of games that reach its turn, and :func:`held_back` says which
test failed. Plan E35's R6 adds the card family's own: a trigger the
measurements left thin (another event than a step, the card's own combat, a
land of yours, a creature of yours leaving, a player drawing or your own cast)
and an optional trigger count once. Nothing reads this number yet: the
``card_draw`` role, its row and its search are unchanged.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from functools import cache
from math import log, prod
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from mtg_utils._analysis.costs import X_COST_VALUE
from mtg_utils._analysis.links import (
    at_once,
    fed,
    gates,
    having,
    how_many,
    how_often,
    land_uses,
    own_counts,
    rare_conditions,
    shares,
    taken_together,
    ways_inputs,
)
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import card_kinds as ck
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.creature_body import (
    GRAVE,
    _counts_itself,
    back_is_creature,
)
from mtg_utils._analysis.links.deaths import (
    EXERTED,
    card_leave_links,
    wait_skipped_by,
)
from mtg_utils._analysis.links.draws import (
    A_ROUND,
    COLOURLESS,
    DIGITAL_TO_HAND,
    DOUBLE_FACED,
    LANDS_LOOKED,
    LEGENDARY,
    LOOK_VERBS,
    MANA_VALUES,
    NO_ABILITIES,
    NO_MORE_THAN,
    NONARTIFACT,
    NOT_LEGENDARY,
    ONE_OF_EACH,
    PLAYS_WHAT_ANOTHER_EXILES,
    PUT_THIS_TURN,
    SEARCH,
    SEEKS_AS_MANY,
    TAKES_KEYWORD,
    TAKES_KINDS,
    TAKES_NOT,
    TAKES_POWER,
    TAKES_TYPES,
    UNREAD,
    DrawLink,
    card_draw_links,
    loss_condition,
)
from mtg_utils._analysis.links.five_colours import COLOURS
from mtg_utils._analysis.links.impact import (
    Board,
    Stays,
    _figure,
    arrival_profiles,
    as_it_ends,
    at_chapter,
    bounce_away_input,
    cast_turns,
    count_once_ceiling,
    counter_input,
    drawn_again,
    impact,
    inputs,
    is_split,
    leave_turns,
    on_its_leaving,
    own_turn_step,
    paced,
    passed_step_share,
    printed_value,
    refill_of,
    repeat_reading,
    sick_wait,
    stays_as,
    sum_by_ability,
    transformed_once,
    use_turns,
    wait_routes,
    whole_way,
    withheld,
)
from mtg_utils._analysis.links.labels import gains_cards, selects_cards
from mtg_utils._analysis.links.life_impact import counted_uses, reading
from mtg_utils._analysis.links.mana_impact import (
    UNCOUNTED,
    comes_that_turn,
    rules_rate,
)
from mtg_utils._analysis.links.outcomes import (
    CONDITIONED,
    add,
    combine,
    taken,
    turned_down,
    weighed,
)
from mtg_utils._card_ir.crosswalk.reads import (
    ITS_HIT,
    WAITS_NTH,
    chapter_number,
    tag_of,
)
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.card_classify import is_land

if TYPE_CHECKING:
    from mtg_utils._analysis.links.deaths import DeathLink
    from mtg_utils._analysis.links.life import LifeLink


def input_status(name: str, board: Board, link: DrawLink | None = None) -> str:
    """How an input stands on ``board``: ``measured``, ``carried`` or
    ``stated``, from the file (the nearest ``boards`` flag along its keys, a
    ``carried`` or ``stated`` status below it kept), or
    the stated values this module reads from elsewhere (``Board``'s
    :attr:`~links.impact.Board.spare_mana`, the shared X and an uncounted
    amount). With ``link``, an input the file measured is ``carried`` for a
    link outside the population it was measured on (:func:`_measured_on`)."""
    if name in _ELSEWHERE:
        return _ELSEWHERE[name]
    if name in _BY_BOARD:
        return _BY_BOARD[name][board.name]
    node: Any = inputs()
    status = ""
    for key in name.split("/"):
        node = node.get(key) if isinstance(node, Mapping) else None
        if not isinstance(node, Mapping):
            break
        boards = node.get("boards")
        if isinstance(boards, Mapping):
            status = str(boards.get(board.name, status))
        if node.get("status") in ("carried", "stated") and status in ("measured", ""):
            status = str(node["status"])
    if status == "measured" and link is not None and not _measured_on(name, link):
        return "carried"
    return status


def _measured_on(name: str, link: DrawLink) -> bool:
    """Whether ``link`` is inside the population the file measured input
    ``name`` on, as each entry words it: ``cycled/nonland`` a cycling of the mana it was
    measured at (``measured_on_mana``: {2}); ``token_cracked`` the token it
    was measured on (``measured_on``: a Clue; Blood and Map carried). Any
    other input: yes. ``condition`` its measured population: a one-shot draw
    or library search to the hand a cast or the card's enters trigger
    delivers (E39); carried to a return, a dig, and a repeatable, by-use or
    token link (E39 left returns and digs out, their bases failing held-out:
    ``drafts/review-e39.md``)."""
    if name == "condition":
        return (
            not link.repeatable
            and (
                link.route == "draw"
                or (link.route == "to_hand" and link.verb == "SearchLibrary")
            )
            and link.delivery in ("spell", "triggered:enters")
        )
    if name == "cycled/nonland":
        return link.mana_in == _figure("cycled", "nonland", "measured_on_mana")
    if name == "token_cracked":
        return link.verb == _figure("token_cracked", "measured_on")
    return True


#: The reading of a card a digital-only instruction puts into your hand (a
#: seek, a conjure, a draft: ``draws.DIGITAL_TO_HAND``) as one card gained, as
#: a draw's: the owner's decision 70 of 2026-12-18, stated.
DIGITAL_CARD = "a digital card gained"

#: The inputs read from outside the file, each stated: an X in a cost
#: (``costs.X_COST_VALUE``, Dan's decision, 2026-11-29), an amount counted off
#: what no board carries (``mana_impact.UNCOUNTED``), the share of your mana an
#: ability with no measured use rate takes (``Board.spare_mana``), the
#: smaller of exclusive outcomes no chance is read for (a vote, nothing
#: measuring votes; a die with a modifier, more than one die or flip: the
#: owner's ruling R13 of 2026-12-02 for the vote, the conservative reading for
#: the rest), and a digital card read as a card gained (:data:`DIGITAL_CARD`).
_ELSEWHERE: dict[str, str] = {
    "X_COST_VALUE": "stated",
    "UNCOUNTED": "stated",
    "Board.spare_mana": "stated",
    "the smaller outcome": "stated",
    DIGITAL_CARD: "stated",
    own_counts.COUNTED_USES: "measured",
}

#: Notes what a link reads (:func:`input_status` names), or ``None``.
Note = Callable[[str], None] | None


def _note(note: Note, name: str) -> None:
    if note is not None:
        note(name)


@dataclass(frozen=True)
class DrawDeck:
    """What the number may know of the deck a card is in: its land cards
    over its cards, the share an explore or a Map's crack reveals a land at
    (``crack/map``: the deck's remaining land share, CR 701.44a: "If a land
    card is revealed this way, that player puts that card into their hand").
    With none, the share is the stated one of lands in a hand (:func:`_explore`)."""

    land_share: float


class Cards(NamedTuple):
    """Cards one use, or a link over a game, moves: ``gained`` into your hand
    or made playable, ``taken`` from your hand by the same use (a discard, a
    put-back, a wheel's hand), ``filtered`` (seen or swapped beyond what is
    kept)."""

    gained: float = 0.0
    taken: float = 0.0
    filtered: float = 0.0

    def __add__(self, other: object) -> Cards:  # type: ignore[override]
        if not isinstance(other, Cards):
            return NotImplemented
        return Cards(*(a + b for a, b in zip(self, other, strict=True)))

    def times(self, by: float) -> Cards:
        """Each count times ``by``."""
        return Cards(*(a * by for a in self))

    @property
    def worth(self) -> float:
        """The number's value: gained less taken, a filtered card at the
        owner's stated quarter (rulings 1 and 3)."""
        quarter = _figure("stated", "filtered_card", "value")
        return self.gained - self.taken + quarter * self.filtered


def _comes(link: DrawLink) -> bool:
    """Whether a number may count ``link``: not a payoff at an Nth counter, which
    waits (``reads.waits_for_a_nth_counter``)."""
    return WAITS_NTH not in link.unpriced


def counted_links(
    card: dict, *, accepts: Callable[[DrawLink], bool] | None = None
) -> list[DrawLink]:
    """The card's links the number counts: in the gaining or the selecting
    label (``labels.gains_cards``, ``labels.selects_cards``: yours, every
    player's, or a player you pick); with ``accepts``, only those it admits."""
    return [
        link
        for link in card_draw_links(card)
        if _comes(link)
        and (gains_cards(link) or selects_cards(link))
        and (accepts is None or accepts(link))
    ]


# ── what one use is worth ───────────────────────────────────────────────────


@cache
def _hand_rows() -> tuple[int, int]:
    """The first and last own turn ``hand_by_turn``'s table holds."""
    turns = [int(key) for key in _figure("hand_by_turn", "value")]
    return min(turns), max(turns)


def _hand_at(turn: int) -> float:
    """The cards in your hand at the start of your own turn ``turn`` after the
    natural draw (``hand_by_turn``, the table's last row held past it)."""
    first, last = _hand_rows()
    return float(_figure("hand_by_turn", "value", str(min(max(turn, first), last))))


def _given_up(link: DrawLink, turn: int, note: Note) -> float:
    """The hand a wheel gives up (``hand_by_turn``'s rule: the hand at the
    start of its turn after the natural draw, less the wheel itself where it
    is a spell cast from that hand)."""
    _note(note, "hand_by_turn")
    own = 1.0 if link.cast else 0.0
    return max(0.0, _hand_at(turn) - own)


def _amount(
    link: DrawLink, turn: int, note: Note, counted: float | None = None
) -> float:
    """The cards one use names: its fixed number (the most, for "up to"); an
    X at the shared stated X; a count of what a wheel discarded as the hand
    given up, "that many" of a counted discard as the cards the use discards; a count
    a file answers at ``counted`` (:func:`_counted`, row :data:`COUNTED_ROW`); any
    other at the stated :data:`~mana_impact.UNCOUNTED`, a floor, where its least is one
    (a count that can be none has no number: :func:`amount_word`)."""
    if link.amount is not None and link.each_color:
        # a card of each color: of the two a deck plays (row R2.1's, stated)
        return link.amount * float(qp.row(COUNTED_LOSS_ROW)["colours"]) / len(COLOURS)
    if link.amount is not None:
        return float(link.amount)
    if link.amount_kind == "x":
        _note(note, "X_COST_VALUE")
        return X_COST_VALUE
    if link.per_discarded and link.hand:
        return _given_up(link, turn, note)
    if link.per_discarded and link.discards:
        # "discard up to two cards, then draw that many": as many as the same use
        # discards, read at the same most
        return float(link.discards)
    if link.counts == SPENT:
        # converge: the two colours a deck plays (row R2.1's, stated)
        return float(qp.row(COUNTED_LOSS_ROW)["colours"])
    if counted is not None:
        _note(note, AMOUNT_COUNTED)
        return counted
    _note(note, "UNCOUNTED")
    return UNCOUNTED


def _narrowed(arm: tuple[str, ...], turn: int, note: Note) -> float:
    """The part of an arm's cards a narrowing no deck's share is held of leaves: a
    keyword ("a creature card with flying") at its share of the creatures entering on
    own turn ``turn`` (``boost_inputs.json``'s ``mix``: of creatures cast, tokens among
    them, not of the cards still in a hand), any other at the one condition value
    (G4 of the plan's words); 1 for an arm all read."""
    if UNREAD not in arm:
        return 1.0
    named = [word for word in arm if word.startswith(TAKES_KEYWORD)]
    counted = _keyword_counted(named, turn)
    return _condition(note) if counted is None else counted


def _keyword_counted(named: list[str], turn: int) -> float | None:
    """The share of the creatures entering on own turn ``turn`` that have the one
    keyword ``named`` holds (``keyword:flying``); ``None`` for one nobody counts."""
    from mtg_utils._analysis.links.boost_impact import boost_inputs

    entering = boost_inputs()["mix"]["entry"]
    cell = entering[str(min(max(turn, 1), len(entering)))]
    if len(named) != 1:
        return None
    held = cell.get(named[0].removeprefix(TAKES_KEYWORD))
    return sum(held.values()) if isinstance(held, dict) else None


def _lets_off(link: DrawLink, turn: int, note: Note) -> float:
    """How many cards of a discard one card of a kind saves ("Then discard two cards
    unless you discard an artifact card"): all but one, at the chance that your hand
    after the draw holds one of the kind (:func:`_arm_share`, the shares of a deck). The
    card itself has left the hand where it is a spell, or enters as it was cast. An arm
    with a narrowing is read by :func:`_narrowed`."""
    _note(note, "hand_by_turn")
    share = sum(
        _narrowed(a, turn, note) * (_arm_share(a, link.card) or 0.0)
        for a in link.unless
    )
    own = 1.0 if link.cast or link.own_moment else 0.0
    held = max(0, round(_hand_at(turn) - own + (link.amount or 0)))
    share = min(1.0, share)
    return ((link.discards or 0) - 1) * having.tail(held, share, 1)


def _past_the_event(link: DrawLink) -> DrawLink:
    """A replacement's link less the one event it replaces (:attr:`DrawLink.
    repeats_event`): one card of a draw, one explore, one whole connive (its card and
    its discard, CR 701.50a). That event never happens and the modified one occurs
    instead (CR 614.6), so what it gave is no gain of the card's."""
    looted = 1 if link.verb == "Connive" else 0
    return replace(
        link,
        amount=(link.amount or 0) - 1,
        discards=(link.discards or 0) - looted,
        filters=(link.filters or 0) - looted,
        repeats_event=False,
    )


def _empty_handed(turn: int) -> float:
    """Row R2.3: how often an opponent's hand is empty on your turn ``turn``: how often
    a player's is at the end of an own turn (``how_many.board_counts``' ``hand``)."""
    held = dict(having.or_more(how_many.board_counts()["hand"], turn))
    return qp.factor(qp.row(EMPTY_HAND_ROW)) * held.get(0, 0.0)


def _costs_at_least(least: int, asker: str) -> float:
    """The share of the instants and sorceries a deck plays that cost ``least`` or more:
    how often "if five or more mana was spent to cast that spell" is met."""

    def spells(kinds: frozenset[str], _value: int) -> bool:
        return bool(kinds & {"Instant", "Sorcery"})

    def share(at: str) -> float:
        some = ck.played(lambda k, v: spells(k, v) and v >= least, at)
        return some / ck.played(spells, at)

    return ck.settled(share, asker)


def _window_share(link: DrawLink, note: Note) -> float:
    """The share of a play from outside the hand that is played (the owner's
    ruling 5, stated): until the end of your next turn, with no end or cast
    free the longer window's, as a later turn the tree does not name (LOW for one that
    lasts longer); this turn only, and every other window, the shorter's (the rulings
    name no other: read as the shorter, listed)."""
    long = link.free or link.window in ("next_turn", "none", "untyped")
    _note(note, f"stated/{_LONGER if long else _SHORTER}")
    return _figure("stated", _LONGER if long else _SHORTER, "value")


#: The stated shares of ruling 5, by the time a card may be played.
_LONGER, _SHORTER = "impulse_until_end_of_next_turn", "impulse_this_turn"


def permitted_share(window: str) -> float:
    """The share of the cards an ability lets you cast later, their price to be paid,
    that are cast (:func:`_window_share`'s two): until the turn ends the shorter's, for
    longer (as long as you control the permanent too) the longer's."""
    name = _SHORTER if window == "turn" else _LONGER
    return float(_figure("stated", name, "value"))


def _explore(deck: DrawDeck | None, note: Note = None) -> Cards:
    """One explore (CR 701.44a): a land revealed to the hand at the deck's land
    share, the rest a filtered card (``crack/map``); with no deck, at the stated
    share of lands (``stated/hand_land_share``)."""
    if deck is not None:
        share = deck.land_share
    else:
        _note(note, LAND_SHARE)
        share = float(_figure("stated", "hand_land_share", "value"))
    return Cards(gained=share, filtered=1.0 - share)


def _as_many_as_its_uses(link: DrawLink, card: dict, board: Board) -> DrawLink:
    """``link``, or, for "discard any number of cards, then draw that many" whose uses
    were counted (``own_counts.size_of_a_use``), the exchange of as many as it drew."""
    if link.discards is not None or link.discards_as_many or link.amount is not None:
        return link
    if own_counts.size_of_a_use(card, link, board, own_counts.CARDS) is None:
        return link
    return replace(link, discards=0, discards_as_many=True)


#: The crack of each token the card family makes, by the token's rule
#: (``crack``): a Clue draws a card (CR 111.10f), a Blood discards one and
#: draws one (111.10g), a Map's creature explores (111.10s).
def amount_word(link: DrawLink, card: dict, board: Board) -> str:
    """Why a gain of a counted number of cards, or one beside a counted discard, has no
    number (:data:`MAY_BE_NONE`, :data:`GIVES_UP_SOME`): no file holds what it counts,
    and it can be none (:attr:`DrawLink.amount_least`, ruling G795 (4)); or a zero of
    its own (:data:`GIVEN_BACK`); ``""`` for any other link."""
    if link.route in ("select", "discard") or link.own_name:
        return ""  # (how many copies of its own a deck holds is counted)
    if link.counts == _FROM_THAT_HAND:
        return GIVEN_BACK
    link = _as_many_as_its_uses(link, card, board)
    if link.discards is None and not (link.amount_least or link.discards_as_many):
        return GIVES_UP_SOME
    if link.amount is not None:
        return ""
    if link.milled != 0 or _by_chance(link) or _off_the_top(link):
        return ""
    if link.per_discarded and (link.hand or link.discards):
        return ""
    counts = link.amount_kind == "counted" and link.counts not in ("", SPENT)
    if not (counts or link.amount_kind == "open") or link.amount_least:
        return ""
    return "" if _counted(link, card, board, 1) is not None else MAY_BE_NONE


def _payer_word(link: DrawLink, card: dict, board: Board) -> str:
    """Why an ability whose gain is yours and whose price is another player's
    (:attr:`DrawLink.to_granter`) has no number: how often they pay is told by its own
    count alone (``own_counts``), never by a rate of what you use; ``""`` for any other
    link and for one that is counted."""
    if not link.to_granter:
        return ""
    counted = own_counts.where_read(card, link, board).own_use
    return THEY_PAY if counted is None else ""


#: The word of a look whose line casts one of the cards seen for free: one unit, one
#: thing gained, the cast (Cosmic Cube).
LOOK_OF_A_CAST = "0: the look of its own free cast, counted with the cast"


def _free_cast_of_a_look(link: DrawLink) -> bool:
    return link.route == "play" and bool(link.free and link.looked)


def _look_of_a_cast(link: DrawLink, card: dict) -> str:
    cast_here = link.route == "select" and any(
        _free_cast_of_a_look(one) and one.unit == link.unit
        for one in card_draw_links(card)
    )
    return LOOK_OF_A_CAST if cast_here else ""


def _without_its_look(link: DrawLink, card: dict) -> DrawLink:
    """``link``, a free cast from a look that is a link of its own in the same unit,
    with none of the cards looked at beside the card cast."""
    looked = _free_cast_of_a_look(link) and any(
        one.route == "select" and one.unit == link.unit for one in card_draw_links(card)
    )
    return replace(link, filters=0) if looked else link


def unread_word(link: DrawLink, card: dict, board: Board) -> str:
    """Why a gain has no number: who pays for it (:func:`_payer_word`), its take
    (:func:`milled_word`), the condition it waits for (``gates.since_word``) or its
    amount (:func:`amount_word`); ``""`` for one that has."""
    return (
        _look_of_a_cast(link, card)
        or _payer_word(link, card, board)
        or milled_word(link)
        or gates.chosen_name_word(link, card)
        or gates.since_word(own_counts.where_read(card, link, board), card)
        or amount_word(link, card, board)
    )


def _crack(token: str, deck: DrawDeck | None, note: Note) -> Cards:
    _note(note, f"crack/{token.lower()}")
    if token == "Blood":
        # drawn and discarded: no card gained, the discard a filtered card
        # (the owner's ruling 3: a loot of 1 filters 1)
        discarded = float(_figure("crack", "blood", "discarded"))
        return Cards(
            gained=float(_figure("crack", "blood", "drawn")),
            taken=discarded,
            filtered=discarded,
        )
    if token == "Map":
        return _explore(deck, note)
    return Cards(gained=float(_figure("crack", "clue", "value")))


def link_cards(
    link: DrawLink,
    turn: int = 1,
    *,
    deck: DrawDeck | None = None,
    note: Note = None,
    lost: float | None = None,
    seen: how_many.Spread | None = None,
    counted: float | None = None,
    hand: float | None = None,
) -> Cards:
    """The cards one use of ``link`` on your own turn ``turn`` moves, before
    the share of uses that deliver them (:func:`delivered_share`): by route,
    a draw or a move to hand its amount; an explore by :class:`DrawDeck`; a
    play its amount at its window's stated share, a play off the top of the
    library the stated cards a turn; a Clue, Blood or Map token each made at
    the measured share cracked (``token_cracked``) times its crack
    (``crack``); a selection its filtered cards only. Cards the same use takes from your
    hand, and those it filters, beside them. ``lost``: how often a loss under a
    condition is made, where a count answers it (:func:`_made`). ``seen``: how many
    cards a counted scry, surveil or look sees, with shares (:func:`_seen`);
    ``counted``: what a counted amount comes to (:func:`_counted`); ``hand``: the hand
    a wheel gives up, where a count of hands answers (:func:`_small_hand`)."""
    if link.repeats_event:
        link = _past_the_event(link)
    filtered = float(link.filters or 0)
    taken = 0.0
    if link.discards:
        taken += float(link.discards)
    elif link.discards_as_many:
        taken += _amount(link, turn, note, counted)
        filtered += taken
    elif link.discards is None:
        # a counted discard ("discard any number of cards"): as many as the
        # use counts (a wheel's hand), else the stated uncounted amount
        _note(note, "UNCOUNTED")
        taken += UNCOUNTED
    if link.or_pays and link.discards:
        # "sacrifice an artifact or discard a card": one of the two
        kept = 1 - having.other_arm(link.or_pays, turn)
        taken, filtered = taken * kept, filtered * kept
    if link.returned:
        taken += float(link.returned)
    # "discard your hand, then draw that many cards plus one": the hand is made
    # good, and ``amount`` is the cards past it (``draws._own_count``)
    made_good = link.counts == "Offset" and link.amount is not None
    filtered += _exchanged(link, turn, note)
    if link.loss_if or (link.unless_paid and lost is not None):
        # "Then discard a card unless …": how seldom you have as many as it asks
        # (:func:`_made`) or a spell of yours costs that much, else the one condition
        # value; "unless you pay": there too
        if lost is not None:
            share = lost
        elif link.spent_under:
            share = 1 - _costs_at_least(link.spent_under, link.card)
        else:
            share = _condition(note)
        taken, filtered = taken * share, filtered * share
    if link.unless and link.discards:
        let_off = _lets_off(link, turn, note)
        taken, filtered = taken - let_off, max(0.0, filtered - let_off)
    if link.hand and not link.discarded_later and not made_good:
        gone = _given_up(link, turn, note) if hand is None else hand
        if link.hand_played:
            # exiled and still yours to play for a while: what is not played is lost
            gone *= 1 - permitted_share(link.hand_played)
        taken += gone
    if link.route == "select":
        if seen is not None:
            _note(note, SEEN_COUNTED)
            filtered += _mean(seen)
        if link.looked is not None:
            # the cards of a look that another link of its line takes from
            _note(note, LOOKED_TAKE)
            filtered += _others_that_fit(link, turn)
        if link.top_is:
            # one card, left where the line does not take it
            _note(note, TOP_KIND)
            filtered *= 1 - _on_top(link) * qp.factor(qp.row(TOP_ROW))
        return Cards(taken=taken, filtered=filtered)
    if link.route == "token":
        made = _amount(link, turn, note, counted)
        _note(note, "token_cracked")
        cracked = float(_figure("token_cracked", "value"))
        return _crack(link.verb, deck, note).times(made * cracked) + Cards(
            taken=taken, filtered=filtered
        )
    if link.verb in ("Explore", "ExploreAll"):
        return _explore(deck, note).times(_amount(link, turn, note, counted)) + Cards(
            taken=taken, filtered=filtered
        )
    if _off_the_top(link):
        # "you may play lands and cast spells from the top of your library"
        _note(note, "stated/play_off_the_top")
        gained = float(_figure("stated", "play_off_the_top", "value"))
        gained *= _of_the_top(link, turn, note)
    elif link.route == "play":
        gained = _amount(link, turn, note, counted) * _window_share(link, note)
        if link.takes and not _exiled_from_a_grave(link):
            gained *= _one_seen(link, turn, seen, note)
        if link.unsorted_top and link.play_mode == "cast":
            # "you may cast it": a land among them is no spell (CR 305.9)
            _note(note, "stated/hand_land_share")
            # a scry has left a spell there where either of two cards is one (STATED:
            # a scry of one keeps it or takes the next; LOW for a longer one)
            gained *= 1 - (1 - spell_share()) ** (1 + int(link.arranged))
        if link.spent_least:
            gained *= _costs_at_least(link.spent_least, link.card)
        if link.from_zone == "Graveyard":
            _note(note, CAST_FROM_GRAVE)
    elif link.milled != 0 or _by_chance(link):
        gained = cards_kept(link, turn, note)
        if _by_chance(link):
            filtered = 0.0 if link.left_beside else _others_that_fit(link, turn)
    else:
        if link.verb in DIGITAL_TO_HAND:
            # a seek, a conjure or a draft into your hand: a card gained, as
            # a draw's (the owner's decision 70, stated)
            _note(note, DIGITAL_CARD)
        gained = _amount(link, turn, note, counted)
        if seen is not None:
            # "Look at the top X cards of your library. Put one of those cards into your
            # hand": those left, and no more taken than it sees
            _note(note, SEEN_COUNTED)
            most = gained
            gained = sum(share * min(most, n) for n, share in seen)
            filtered += _mean(seen) - gained
    if link.their_hand_empty:
        gained *= _empty_handed(turn)
    if link.top_is:
        # row R2D.G2.c1: the card on top is one of the kind as often as a deck's are
        _note(note, TOP_KIND)
        there = _on_top(link) * qp.factor(qp.row(TOP_ROW))
        gained *= there
        filtered += (1 - there) * link.buries
    if link.discarded_later:
        # the hand drawn is discarded at the next end step (Memory Jar): this
        # turn's cards only, read as an impulse this turn (the hand set aside
        # comes back)
        _note(note, "stated/impulse_this_turn")
        gained *= _figure("stated", "impulse_this_turn", "value")
    return Cards(gained=gained, taken=taken, filtered=filtered)


def _value_fits(word: str, value: int) -> bool:
    """Whether a mana value is inside the bound ``word`` (``draws.MANA_VALUES``)."""
    bound, _, named = word.partition("=")
    if bound == "mv<":
        return value <= int(named)
    if bound == "mv>":
        return value >= int(named)
    return value in {int(one) for one in named.split("|")}


def _deck_share(words: tuple[str, ...], asker: str = "") -> float | None:
    """The share of a deck's cards ``DrawLink.takes_filter``'s words admit: its lands
    at the stated land share, its other cards by what a limited deck plays
    (``card_kinds.played``); ``None`` for a term neither reads."""
    limits = [word for word in words if word.startswith(MANA_VALUES)]
    named = [set(w[len(TAKES_TYPES) :].split("|")) for w in words if TAKES_TYPES in w]
    if (
        set(words)
        - {*limits, "creature", "noncreature", "nonland", "permanent", NONARTIFACT}
        - {word for word in words if TAKES_TYPES in word}
    ):
        return None

    def takes(kinds: frozenset[str], value: int) -> bool:
        return (
            all(_value_fits(word, value) for word in limits)
            and all(want & kinds for want in named)
            and ("nonland" not in words or ck.LAND not in kinds)
            and ("creature" not in words or ck.CREATURE in kinds)
            and ("noncreature" not in words or ck.CREATURE not in kinds)
            and (NONARTIFACT not in words or "Artifact" not in kinds)
            and ("permanent" not in words or not kinds & {"Instant", "Sorcery"})
        )

    land = float(_figure("stated", "hand_land_share", "value"))
    return land * takes(frozenset({ck.LAND}), 0) + (1 - land) * ck.played(takes, asker)


def _arm_share(words: tuple[str, ...], asker: str = "") -> float | None:
    """:func:`_arm_share_in` of the sets that play the asking card where it differs
    from the pooled share (``card_kinds.settled``)."""
    if _arm_share_in(words) is None:
        return None
    return ck.settled(lambda at: _arm_share_in(words, at) or 0.0, asker)


def _arm_share_in(words: tuple[str, ...], asker: str = "") -> float | None:
    """The share of a deck's cards one arm of a take admits
    (:func:`draws._arm_words`): :func:`_deck_share` of its types and mana value; a
    subtype's share of the decks of the sets that play it (``data/kinds_in_decks.json``;
    a basic land type's of the lands of a deck that plays it), a mana value cutting the
    spells alone (a land's is 0, CR 202.3a); a bound on the power by the share of a
    deck's creature cards inside it; what a card must not be taken off
    (:func:`_barred_share`). ``None`` where nothing of the arm is read, or a term that
    is not stands beside no more than what it must not be."""
    kinds = [w for w in words if w.startswith(TAKES_KINDS)]
    powers = [w for w in words if w.startswith(TAKES_POWER)]
    asked = [w for w in words if w.startswith(TAKES_KEYWORD)]
    barred = [w for w in words if w.startswith(TAKES_NOT)]
    apart = {*kinds, *powers, *asked, UNREAD, NO_ABILITIES, COLOURLESS, *_OF_NONLAND}
    rest = tuple(w for w in words if w not in apart and w not in barred)
    of_nonland = _OF_NONLAND.keys() & set(words)
    only_barred = barred and UNREAD not in words
    if not kinds and not powers and not rest and not of_nonland and not only_barred:
        return None
    share = _deck_share((*rest, "nonland") if of_nonland else rest, asker)
    if share is None:
        return None
    if kinds:
        land = float(_figure("stated", "hand_land_share", "value"))
        spells = (*rest, "nonland")
        plain = tuple(w for w in spells if not w.startswith(MANA_VALUES))
        whole = _deck_share(plain, asker)
        cut = (_deck_share(spells, asker) or 0.0) / whole if whole else 1.0
        named = ck.of_spells(kinds[0], asker) * (1 - land) * cut
        share = ck.of_lands(kinds[0]) * land + named
    for word in barred:
        share = max(0.0, share - _barred_share(word, share, rest, asker))
    for word in powers:
        share *= ck.of_power(word)
    for word in of_nonland:
        share *= _OF_NONLAND[word](asker)
    if COLOURLESS in words and UNREAD not in words:
        dear = _dear_colourless_share(rest) if not (kinds or powers) else None
        share = share * _colourless_share() if dear is None else dear
    return share


def _barred_share(word: str, share: float, rest: tuple[str, ...], asker: str) -> float:
    """What a word of :data:`draws.TAKES_NOT` takes off the ``share`` of a deck's cards
    an arm admits by its types and mana value (``rest``): of its spells the part that is
    legendary; a subtype's own share of the deck (a card of the subtype and of no type
    the arm asks is taken off as well: low by a hair)."""
    if word != NOT_LEGENDARY:
        kind = f"{TAKES_KINDS}{word.removeprefix(TAKES_NOT)}"
        return _arm_share_in((kind, *rest), asker) or 0.0
    spells = min(share, _deck_share((*rest, "nonland"), asker) or 0.0)
    return spells * (ck.spell_share(ck.LEGENDARY, asker) or 0.0)


#: An arm's words that are counted of the nonland cards alone.
_OF_NONLAND: dict[str, Callable[[str], float]] = {
    LEGENDARY: lambda asker: ck.spell_share(ck.LEGENDARY, asker) or 0.0,
    DOUBLE_FACED: ck.double_faced,
}


def _dear_colourless_share(rest: tuple[str, ...]) -> float | None:
    """The share of your casts that have no colour and the one mana value or more
    ``rest`` asks ("a colorless card with mana value 7 or greater"), where the casts of
    just those are counted (``casts_by_set``, ``colourless|7``): a share of the casts
    of the sets with cards that ask, never the colourless share of the casts times the
    share of cards that dear, which are far more often colourless; ``None`` for any
    other."""
    from mtg_utils._analysis.links.cost_impact import casts_by_turn
    from mtg_utils._analysis.links.how_often import casts_by_set

    if len(rest) != 1 or not rest[0].startswith(_AT_LEAST):
        return None
    counted = casts_by_set()["kinds"].get(f"{COLOURLESS}|{rest[0][len(_AT_LEAST) :]}")
    if counted is None:
        return None
    return sum(counted["yours"]["own"]) / sum(casts_by_turn("yours", "own", "all"))


#: A take's word for a mana value or more.
_AT_LEAST = "mv>="


@cache
def _colourless_share() -> float:
    """The share of the spells you cast on your own turns that have no colour
    (``cost_impact.casts_by_turn``): what a deck of the sets with cards that ask for
    them holds."""
    from mtg_utils._analysis.links.cost_impact import casts_by_turn

    none, every = (casts_by_turn("yours", "own", k) for k in ("colourless", "all"))
    return sum(none) / sum(every)


def takes_share(takes: tuple[tuple[str, ...], ...]) -> float | None:
    """The share of a deck's cards a filter's arms take (``draws.take_arms``), every
    term read; ``None`` where one is not."""
    # a card of no colour: the one term beside the words a look reads
    arms = [tuple(w for w in a if w != UNREAD) if COLOURLESS in a else a for a in takes]
    read = [None if UNREAD in arm else _arm_share(arm) for arm in arms]
    known = [one for one in read if one is not None]
    return min(1.0, sum(known)) if len(known) == len(read) else None


def _one_held(takes: tuple[tuple[str, ...], ...], hand: float) -> float:
    """The chance a hand of ``hand`` cards holds one the arms take (IN_HAND_ROW)."""
    return qp.factor(qp.row(IN_HAND_ROW)) * (
        1 - (1 - (takes_share(takes) or 0.0)) ** hand
    )


def in_your_hand(
    takes: tuple[tuple[str, ...], ...], turn: int, delivery: str = ""
) -> float:
    """:func:`_one_held` of your own hand on your own turn ``turn``, less the card
    itself where it left that hand for this (its own arrival, or a spell)."""
    return _one_held(takes, max(0.0, _hand_at(turn) - (delivery in _CAST_NOW)))


#: The deliveries of a card cast from the hand that very turn.
_CAST_NOW = frozenset({"spell", "triggered:enters"})


def take_share(link: DrawLink) -> float | None:
    """The share of a deck's cards ``link`` may keep of the cards it looked at or the
    same line milled: its arms' (``DrawLink.takes``) added. A look drops a term nothing
    reads and keeps the rest of its arm (high); a milled take and a search leave such an
    arm out and are unsized where no arm is left (:data:`MILLED_KIND`)."""
    strict = link.milled != 0 or link.verb == SEARCH
    arms = [a for a in link.takes if not (strict and UNREAD in a)]
    read = [got for a in arms if (got := _arm_share(a, link.card)) is not None]
    if not link.takes:
        return 1.0
    return min(1.0, sum(read)) if read else None


def milled_word(link: DrawLink) -> str:
    """Why a take from the milled cards or the cards looked at has no number, or a
    return of a card put there this turn (:data:`MILLED_X`, :data:`MILLED_KIND`,
    :data:`LOOKED_KIND`, :data:`LOOKED_X`, :data:`PUT_THIS_TURN`,
    :data:`ONE_OF_EACH`), ``""`` where it has one or is no such link."""
    for word in (PUT_THIS_TURN, ONE_OF_EACH):
        if word in link.unpriced:
            return word
    if link.milled is None:
        return MILLED_X
    if link.milled:
        return MILLED_KIND if take_share(link) is None else ""
    if link.from_zone == "Graveyard":
        unread = _of_no_kind(link) and _buried_mean(link, None, 0) is None
        return RETURNED_KIND if unread else ""
    if link.route != "to_hand" or link.verb not in LOOK_VERBS or not link.takes:
        return ""
    if all(set(arm) == {UNREAD} for arm in link.takes):
        return LOOKED_KIND
    if link.looked is None and link.counts != LANDS_LOOKED:
        return LOOKED_X
    return ""


def _seeks(link: DrawLink) -> bool:
    """Whether a link is a search for a kind of card (CR 701.23a)."""
    return link.verb == SEARCH and bool(link.takes)


def _takes_lands(arm: tuple[str, ...]) -> bool:
    """Whether an arm takes a land card, or one of a basic land type: every deck that
    plays the search holds one."""
    return any(
        ck.LAND in word.removeprefix(TAKES_TYPES).split("|")
        or (word.startswith(TAKES_KINDS) and ck.of_lands(word) > 0)
        for word in arm
    )


def _there(n: int, share: float, nth: float) -> float:
    """The chance that ``n`` cards hold ``nth`` or more of a kind, a part of a card
    between the two whole numbers beside it."""
    low = int(nth)
    part = nth - low
    return (1 - part) * having.tail(n, share, low) + part * having.tail(
        n, share, low + 1
    )


def _sought(link: DrawLink, before: float, n: int) -> float | None:
    """Row SL.1: of the cards one search asks for, the share a library of ``n`` cards
    holds after ``before`` searches of the same card took theirs; ``None`` for a kind
    nothing reads. A search that may take a land is sure of it. A number equal to the
    arms ("a basic land card and a Shrine card") asks one of each."""
    asks = link.amount if isinstance(link.amount, int) and link.amount > 0 else 1
    each = len(link.takes) == asks and asks > 1
    groups = [(arm,) for arm in link.takes] if each else [link.takes]
    many = 1 if each else asks
    got: list[float] = []
    for group in groups:
        if any(map(_takes_lands, group)):
            got.append(many)
            continue
        share = take_share(replace(link, takes=group))
        if share is not None:
            nth = [before * many + j + 1 for j in range(many)]
            got.append(sum(_there(n, share, one) for one in nth))
    return sum(got) / asks if got else None


def _sought_apart(link: DrawLink) -> bool:
    """Whether a search asks for a kind no arm of which the composition reads (a card
    by name, "with defender", "with no abilities"): row R2D.G4's."""
    return _seeks(link) and _sought(link, 0.0, 0) is None


def _own_copies(link: DrawLink, before: float, card: dict, board: Board) -> float:
    """Of the cards one search for the card's own name asks for (one, where it takes as
    many as there are), the counted share it finds (``card_kinds.own_copies``): over all
    looks where the line's own count holds those of the copies it found too."""
    asks = link.amount if isinstance(link.amount, int) and link.amount > 0 else 0
    paid = link.delivery == "activated"
    row = ck.PAID_COPY if paid else ck.ONE_COPY if asks == 1 else ck.EVERY_COPY
    if link.own_use is not None and link.own_use.holds:
        return ck.own_copies_a_look(row, asks, card, board) / max(asks, 1)
    return ck.own_copies(row, before, asks, card, board) / max(asks, 1)


def _sought_unread(link: DrawLink, before: float, n: int) -> float:
    """Row R2D.G4: of the cards one such search asks for, the share it finds: its kind
    without the term nothing reads (:func:`_there`; a card by its name alone, any
    card), times the condition value once for that card and once more for each card of
    the kind found before it (the searches before took ``before`` times as many)."""
    asks = link.amount if isinstance(link.amount, int) and link.amount > 0 else 1
    rest = tuple(
        tuple(w for w in arm if w != UNREAD and not w.startswith(TAKES_KEYWORD))
        for arm in link.takes
    )
    share = take_share(replace(link, takes=rest)) if all(rest) else None
    value = float(_figure("condition", "value"))
    nth = [before * asks + j + 1 for j in range(asks)]
    there = [1.0 if share is None else _there(n, share, one) for one in nth]
    got = sum(value**one * found for one, found in zip(nth, there, strict=True))
    return got / asks * qp.factor(qp.row(NARROWED_ROW))


def library_left(board: Board, turn: int) -> int:
    """The cards of a library on own turn ``turn``, yours or an opponent's: the deck
    less the starting hand and a card drawn each turn (CR 100.2b, 103.5, 903.5a: row
    SL.1's ``library``). What was milled or drawn besides is left out: HIGH."""
    row = qp.row(SOUGHT_ROW)["library"]
    return max(0, int(row[board.name]) - int(row["hand"]) - turn)


def _of_no_kind(link: DrawLink) -> bool:
    """Whether a return from your graveyard names a kind no file counts there."""
    return bool(
        link.route == "to_hand"
        and link.from_zone == "Graveyard"
        and link.whose == "yours"
        and link.takes
        and not link.milled
        and not link.grave_kind
    )


#: The cards a graveyard's means are counted by, and which cards each holds.
_GRAVES: tuple[tuple[str, tuple[str, ...], frozenset[str]], ...] = (
    ("creature", (), frozenset({ck.CREATURE})),
    (
        "permanent",
        ("creature", "land"),
        frozenset({"Artifact", "Battle", "Enchantment", "Planeswalker"}),
    ),
    ("spells", (), frozenset({"Instant", "Sorcery"})),
)


#: What each kind of card a graveyard is counted by asks of a card, in the words of an
#: arm (``draws._arm_words``), and the kinds of a graveyard it holds
#: (:data:`_BURIED_AS`).
_COUNTED_AS: dict[str, frozenset[str]] = {
    "all": frozenset(),
    "creature": frozenset({"creature"}),
    "land": frozenset({f"{TAKES_TYPES}Land"}),
    "noncreature": frozenset({"noncreature", "nonland"}),
    "permanent": frozenset({"permanent"}),
    "spells": frozenset({f"{TAKES_TYPES}Instant|Sorcery"}),
}
#: A graveyard's cards by kind: the key its mean is counted by, the keys inside that one
#: which are apart, and the words such a card meets.
_BURIED_AS: tuple[tuple[str, tuple[str, ...], tuple[str, ...]], ...] = (
    ("creature", (), ("creature",)),
    ("land", (), (f"{TAKES_TYPES}Land",)),
    ("permanent", ("creature", "land"), ("permanent", "noncreature", "nonland")),
    ("spells", (), (f"{TAKES_TYPES}Instant|Sorcery",)),
)


def _narrow_return(link: DrawLink) -> tuple[str, ...]:
    """The words of the one arm of a return from your graveyard that asks more of a card
    than the kind the graveyard is counted by ("creature card with mana value 3 or
    less", "Rat creature cards"), ``()`` for any other link: a second arm is a second
    kind of card, there or not, and a card of each colour is read as such."""
    if link.route != "to_hand" or link.from_zone != "Graveyard" or link.each_color:
        return ()
    kind = _COUNTED_AS.get(link.grave_kind)
    if kind is None or link.milled != 0 or len(link.takes) != 1:
        return ()
    arm = link.takes[0]
    return arm if frozenset(arm) - kind else ()


def _of_the_small(words: tuple[str, ...], turn: int) -> float | None:
    """Of the creature cards in your graveyard before own turn ``turn + 1``, the share
    of the mana value or less that ``words`` ask: those that lie there, not those a deck
    plays, for small creatures die first. The counted chances that one is there
    (``graveyard_supply.json``, ``share_le`` over ``share``) read as Poisson's; ``None``
    without such a bound, or with one the file has no cell for."""
    from mtg_utils._analysis.links.arrivals_impact import supply_cell

    asked = [w.removeprefix(NO_MORE_THAN) for w in words if w.startswith(NO_MORE_THAN)]
    cell = supply_cell("yours", turn + 1)
    small = cell["share_le"].get(asked[0]) if asked else None
    if small is None or not 0 < cell["share"] < 1:
        return None
    return min(1.0, log(1 - small) / log(1 - cell["share"]))


def _of_the_kind(link: DrawLink, board: Board, turn: int) -> float:
    """Row RK.1: of the cards of the counted kind in your graveyard at the end of own
    turn ``turn``, the share a return that asks more of them may take
    (:func:`_narrow_return`): each kind of card there (:data:`_BURIED_AS`) by the share
    of such cards in a deck that meet every word a file answers, but a bound on the
    creature cards' mana value by those that lie there (:func:`_of_the_small`)."""
    arm = _narrow_return(link)
    words = tuple(w for w in arm if w != UNREAD and not w.startswith(TAKES_KEYWORD))
    unbound = tuple(w for w in words if not w.startswith(NO_MORE_THAN))
    small = _of_the_small(words, turn)
    there = fits = 0.0
    for key, less, held in _BURIED_AS:
        mean = bp.buried(f"{GRAVE}yours:{key}", board, turn) - sum(
            bp.buried(f"{GRAVE}yours:{one}", board, turn) for one in less
        )
        counted = _arm_share((*_COUNTED_AS[link.grave_kind], *held), link.card)
        if not counted:
            continue
        there += mean
        by_supply = small is not None and key == "creature"
        met = _arm_share((*(unbound if by_supply else words), *held), link.card) or 0.0
        fits += mean * met / counted * (small if by_supply else 1.0)
    return min(1.0, fits / there) if there else 0.0


def _narrowed_find(link: DrawLink, found: float, board: Board, turn: int) -> float:
    """``found``, the chance that a card of the counted kind is there for a return on
    own turn ``turn``, for a return that asks more of it (:func:`_narrow_return`): as
    often as one of its cards does (Poisson's, as the counts' own reading); where a term
    is read by nothing, the step the row states for it ("with no abilities": few of a
    deck's creature cards), else the condition value, as a search so narrowed (row
    R2D.G4)."""
    arm = _narrow_return(link)
    if not arm or found >= 1:
        return found
    got = 1 - (1 - found) ** _of_the_kind(link, board, turn - 1)
    if UNREAD not in arm:
        return got
    steps = qp.row(RETURNED_ROW)["things"]
    stated = [qp.step(steps[word]) for word in arm if word in steps]
    return got * (stated[0] if stated else _condition(None))


def _read_in_part(link: DrawLink) -> list[tuple[str, ...]]:
    """The arms of a return no arm of which is read whole ("enchantment card that isn't
    a God"), each less its unread term; ``[]`` for any other, and where nothing of one
    is read."""
    if not link.takes or not all(UNREAD in arm for arm in link.takes):
        return []
    rest = [tuple(word for word in arm if word != UNREAD) for arm in link.takes]
    return [arm for arm in rest if arm and not arm[0].startswith(TAKES_KEYWORD)]


def _unbarred(arm: tuple[str, ...]) -> tuple[str, ...]:
    """The words of an arm but those that say what a card must not be."""
    return tuple(word for word in arm if not word.startswith(TAKES_NOT))


def _buried_mean(link: DrawLink, board: Board | None, turn: int) -> float | None:
    """Row RK.1: how many cards of the kind a return names your graveyard holds at the
    end of own turn ``turn``: of its creature cards, its other nonland permanent cards
    and its instants and sorceries, the share of each that is of the kind in a deck; a
    subtype's or a power's, its share of the nonland permanent cards; less, for an arm
    that says what a card must not be, that part of the arm's cards in a deck. ``None``
    where no arm is read."""
    arms = [arm for arm in link.takes if UNREAD not in arm] or _read_in_part(link)
    sized = [arm for arm in arms if _arm_share(arm) is not None]
    if not sized:
        return None
    if board is None or turn < 1:
        return 0.0
    land = float(_figure("stated", "hand_land_share", "value"))
    total = 0.0
    pooled = 0.0
    held = 0.0
    for kind, less, types in _GRAVES:
        mean = bp.buried(f"{GRAVE}yours:{kind}", board, turn) - sum(
            bp.buried(f"{GRAVE}yours:{one}", board, turn) for one in less
        )
        barred = frozenset({ck.CREATURE}) if less else frozenset()

        def inside(
            kinds: frozenset[str],
            _value: int,
            types: frozenset[str] = types,
            barred: frozenset[str] = barred,
        ) -> bool:
            return bool(kinds & types) and not kinds & barred

        part = ck.played(inside)
        if "Instant" not in types:
            pooled += mean
            held += part
        for arm in sized:
            named = [w.removeprefix(TAKES_TYPES) for w in arm if TAKES_TYPES in w]
            plain = _unbarred(arm)
            if len(named) == len(plain) == 1:
                want = set(named[0].split("|"))
                both = ck.played(
                    lambda k, v, want=want, inside=inside: (
                        inside(k, v) and bool(want & k)
                    )
                )
                whole = _arm_share(plain, link.card) or 0.0
                kept = (_arm_share(arm, link.card) or 0.0) / whole if whole else 1.0
                total += mean * both / part * kept
    for arm in sized:
        plain = _unbarred(arm)
        if len(plain) != 1 or TAKES_TYPES not in plain[0]:
            total += pooled * min(
                1.0, (_arm_share(arm, link.card) or 0.0) / (1 - land) / held
            )
    return total


def _by_chance(link: DrawLink) -> bool:
    """Whether a look keeps only a card of a kind its deck holds a counted share of (a
    ``Dig`` with a filter: Ingenious Smith's artifact card among four). "Any number" of
    a kind with a term nothing reads (Glacial Revelation's snow) is not."""
    whole = link.amount is not None or not any(UNREAD in arm for arm in link.takes)
    return bool(
        whole
        and link.route == "to_hand"
        and link.verb in LOOK_VERBS
        and (link.looked or link.counts == LANDS_LOOKED)
        and link.takes
        and take_share(link) is not None
    )


def _looked_at(link: DrawLink, turn: int) -> tuple[tuple[int, float], ...]:
    """How many cards ``link`` looks at or mills on own turn ``turn``, with shares."""
    n = link.milled or link.looked
    if not n and link.counts == LANDS_LOOKED:
        return tuple(having.lands_out(turn))
    return ((n, 1.0),) if n else ()


def _others_that_fit(link: DrawLink, turn: int) -> float:
    """The cards of the kind ``link`` may take among those it looks at, beyond the ones
    it keeps (:func:`cards_kept`): the choice a look gives is among the cards you could
    have taken (the coordinator's G721, under the owner's rulings 1 and 3)."""
    share = take_share(link) or 0.0
    there = sum(weight * n * share for n, weight in _looked_at(link, turn))
    return max(there - cards_kept(link, turn), 0.0)


def cards_kept(link: DrawLink, turn: int = 1, note: Note = None) -> float:
    """The cards of the kind it may keep that ``link`` finds among the N looked at (row
    LK.1) or milled (row MT.1), as many as it may keep: the sum over j up to that many
    of the chance that j or more of the N are there, which for one card is
    ``1 - (1 - s) ** n``, with s the kind's share of a deck (:func:`take_share`). A
    look at as many cards as you have lands (Seismic Sense) is weighed over the lands
    you have on own turn ``turn``."""
    share = take_share(link)
    seen = _looked_at(link, turn)
    if not seen or share is None:
        return 0.0
    _note(note, MILLED_TAKE if link.milled else LOOKED_TAKE)
    row = qp.row(MILLED_ROW if link.milled else LOOKED_ROW)
    return qp.factor(row) * sum(
        weight * having.tail(n, share, j + 1)
        for n, weight in seen
        for j in range(n if link.amount is None else min(link.amount, n))
    )


def _off_the_top(link: DrawLink) -> bool:
    """Whether a link is a static play off the top of your library ("you may
    play lands and cast spells from the top of your library" — Future Sight),
    read at the stated cards a turn in play."""
    return (
        link.route == "play"
        and link.delivery == "static"
        and link.from_zone == "Library"
    )


def _of_the_top(link: DrawLink, turn: int, note: Note) -> float:
    """The part of the stated cards a turn a permission for one KIND of card on top of
    your library keeps ("you may cast artifact spells from the top of your library"):
    what a deck holds of the cards it admits over what it holds of spells, never more
    than 1, in the sets that play the card (:func:`_arm_share`); 1 for a permission for
    any card. An arm by a keyword alone ("spells with flash or flying") is the creature
    cards with it (:func:`_narrowed`), and one with another term nobody counts
    ("creature spells of the chosen type") what is read of it at the condition value; a
    keyword nobody counts is left out, and where no arm is read the condition value
    stands."""
    if not link.takes:
        return 1.0
    _note(note, TOP_KIND)
    known: list[float] = []
    for arm in link.takes:
        named = [word for word in arm if word.startswith(TAKES_KEYWORD)]
        keyword = bool(named) and {UNREAD, *named} == set(arm)
        share = _arm_share((ck.CREATURE.lower(),) if keyword else arm, link.card)
        if share is None or (named and not _keyword_counted(named, turn)):
            continue
        known.append(share * _narrowed(arm, turn, note))
    if not known:
        return _condition(note)
    spells = 1 - float(_figure("stated", "hand_land_share", "value"))
    return min(1.0, sum(known) / spells) * qp.factor(qp.row(TOP_ROW))


def _exiled_from_a_grave(link: DrawLink) -> bool:
    """Whether a standing permission is for a kind of card that another ability of the
    card exiles out of a graveyard ("You may cast Dinosaur creature spells from among
    cards you own exiled with this creature")."""
    return link.route == "play" and link.delivery == "static" and bool(link.grave)


def _reads_its_own_doing(link: DrawLink) -> bool:
    """Whether a link in the other arm of an "if you don't" already reads the
    doing it asks about at its own value (``outcomes.weighed``): one another
    player decides, a play at its window's share (Bane, Lord of Darkness's
    "target opponent may have you draw a card. If they don't, …") and a
    dig's keep (:func:`_found_dig`), a card kept from the cards looked at or
    milled at the chance one is there (:func:`cards_kept`), and one under a condition of
    its own ("draw a card if you control a creature with a counter on it. If you don't
    draw a card this way, ..."). The controller's own
    optional link reads no value of its own (the owner's ruling of 2026-12-02: a "you
    may" is no condition), so it is weighed."""
    return (
        link.opponent_decides
        or link.conditional
        or link.route == "play"
        or link.milled != 0
        or _by_chance(link)
        or _found_dig(link)
    )


def _found_dig(link: DrawLink) -> bool:
    """Whether a link is a dig's keep to a hand that takes ANY card of those it looked
    at (Impulse), or whose number or kind nothing reads: read as found, so that an
    "if you don't" asking about it gives nothing. One that names a kind is read at the
    chance that a card of it is there (:func:`_by_chance`; the ruling G576)."""
    kept = link.route == "to_hand" and link.verb == "Dig" and link.looked is not None
    return kept and not _by_chance(link)


def _finds(link: DrawLink) -> float:
    """The chance that a card kept from the cards looked at or milled is there, which an
    "if you didn't put a card into your hand this way" (Adventure Awaits) asks about: 1
    for one read as found (:func:`_found_dig`), 0 for any other link."""
    if _found_dig(link):
        return 1.0
    if not link.milled and not _by_chance(link):
        return 0.0
    n = link.milled or link.looked or 0
    return having.tail(n, take_share(link) or 0.0, 1)


def looks_for(link: object) -> bool:
    """Whether ``link`` takes a card of a kind from among those milled, looked at or
    searched for, which need not be there."""
    if not isinstance(link, DrawLink):
        return False
    return bool(link.milled) or _by_chance(link) or _seeks(link)


def may_miss(link: object) -> bool:
    """Whether a use of ``link`` may bring no card, by a share this number reads: a kind
    :func:`looks_for`, a condition, another player's choice. Any other is its player's
    own free choice ("You may cast it. If you don't, ..."), each arm whole (the owner's
    ruling FREE-DECLINE, ``outcomes.free_decline``), as is every link of another
    family."""
    return isinstance(link, DrawLink) and bool(
        looks_for(link)
        or link.top_is
        or link.conditional
        or link.opponent_decides
        or getattr(link, "waits_for", ())
    )


def comes(link: DrawLink, board: Board, turn: int) -> float:
    """How often one use of ``link`` on own turn ``turn`` brings its card, past what its
    gates ask (``waits_for``), for the arm of the same line that comes where it does not
    (``gates.missed``). The general share delivered is a loss of the card, not of the
    find: it is left out."""
    share = delivered_share(link) / float(_figure("delivered_share", "value"))
    if link.milled or _by_chance(link):
        kind = take_share(link) or 0.0
        there = sum(w * having.tail(n, kind, 1) for n, w in _looked_at(link, turn))
        return share * there
    if _seeks(link):
        size = _sought_unread if _sought_apart(link) else _sought
        return share * (size(link, 0.0, library_left(board, turn)) or 0.0)
    return share * (_on_top(link) if link.top_is else 1.0)


def _on_top(link: DrawLink) -> float:
    """The chance that the card on top of your library is one ``link`` asks for
    (``DrawLink.top_is``): the kind's share of a deck, in the sets that play it."""
    return min(1.0, sum(_arm_share(arm, link.card) or 0.0 for arm in link.top_is))


def _condition(note: Note) -> float:
    """The one condition value (``condition``), whoever's the condition is."""
    _note(note, "condition")
    return float(_figure("condition", "value"))


def _held(
    threshold: tuple[str, int] | None,
    link: DrawLink,
    card: dict,
    board: Board,
    turn: int,
) -> float | None:
    """The counted chance that you have as many of a kind as ``threshold`` asks on own
    turn ``turn`` (``how_many.levels_of``: a permanent that is out is one of its own
    kind); ``None`` where no file answers, or none so many: there the tokens the card
    makes itself raise the one condition value, once for each asked, and never lower
    it."""
    if threshold is None or not threshold[0]:
        return None
    key, least = threshold
    stays = stays_as(card)
    itself = bool(stays) and any(
        _counts_itself(key, tree) for tree in trees_for(card) if tree.name == link.card
    )
    out = stays == ck.CREATURE.lower()

    def chance(asker: DrawLink | None) -> float | None:
        spread = how_many.levels_of(
            key, card, board, turn, out=out, itself=itself, asker=asker
        )
        so_many = [share for n, share in spread if n >= least]
        return sum(so_many) if so_many else None

    held = chance(link)
    if held is None or chance(None) is not None or held > _condition(None) ** least:
        return held
    return None


def _mean(spread: how_many.Spread) -> float:
    """The mean of a count's levels."""
    return sum(n * share for n, share in spread)


def _one_seen(
    link: DrawLink, turn: int, seen: how_many.Spread | None, note: Note
) -> float:
    """Row R2D.G4.c1: the chance that the cards looked at hold one that may be exiled
    and cast ("You may exile a nonland card from among them"): its kind's share of a
    deck, a narrowing nobody counts at the condition value (:func:`_narrowed`)."""
    _note(note, ONE_OF_THE_LOOK)
    n = link.looked if link.looked is not None else round(_mean(seen or ()))
    share = sum(
        _narrowed(a, turn, note) * (_arm_share(a, link.card) or 0.0) for a in link.takes
    )
    return having.tail(n, min(1.0, share), 1) * qp.factor(qp.row(ONE_SEEN_ROW))


def counted_look(
    link: DrawLink, card: dict, board: Board, turn: int
) -> how_many.Spread | None:
    """Row R2D.G1.c1: how many cards a counted scry, surveil or look sees on own turn
    ``turn`` ("where X is the number of artifacts you control"), with shares: what it
    counts (``how_many.levels_of``), the times it is counted, an X at the shared stated
    X; ``None`` for any other link."""
    if link.looks_at is None:
        return None
    key, times = link.looks_at
    if key == how_many.X:
        return ((round(X_COST_VALUE) * times, 1.0),)
    stays = stays_as(card)
    itself = bool(stays) and any(
        _counts_itself(key, tree) for tree in trees_for(card) if tree.name == link.card
    )
    out = stays == ck.CREATURE.lower()
    spread = how_many.levels_of(
        key, card, board, turn, out=out, itself=itself, asker=link
    )
    factor = qp.factor(qp.row(SEEN_ROW))
    return tuple((n * times, share * factor) for n, share in spread) or None


def _counted(link: DrawLink, card: dict, board: Board, turn: int) -> float | None:
    """How many cards a counted amount comes to on own turn ``turn``
    (``how_many.one_use``, row :data:`COUNTED_ROW`), or as many as its own uses drew
    where those were counted (``own_counts.Use.cards``, ``size_of_a_use``); ``None`` for
    "that many" of an event and where no file answers."""
    own = getattr(own_counts.where_read(card, link, board), "own_use", None)
    if own is not None and own.cards is not None:
        return own.cards
    if (
        size := own_counts.size_of_a_use(card, link, board, own_counts.CARDS)
    ) is not None:
        return size
    if link.amount_at is None or link.amount_at[0] == how_many.SOME:
        return None
    got = how_many.one_use(link.amount_at, link, card, board, turn)
    return None if got is None else got * qp.factor(qp.row(COUNTED_ROW))


def _exchanged(link: DrawLink, turn: int, note: Note) -> float:
    """The cards a use changes for others, a look at a quarter each (G431), where its
    line discards any number of them, or puts any number on the bottom of your library,
    and "then draw that many cards plus one": as many as the card's own uses did
    (``own_counts.Use.exchanged``), else half of the hand (stated), without the
    permanent that asks as it enters."""
    counted = getattr(link.own_use, "exchanged", None)
    if counted is not None:
        return counted
    discards = link.route == "draw" and link.amount is not None and not link.hand
    if link.counts != "Offset" or not (discards or link.returned is None):
        return 0.0
    held = _given_up(link, turn, note) - (1 if link.own_moment else 0)
    return qp.step("even") * max(0.0, held)


def _small_hand(link: DrawLink, card: dict, board: Board, turn: int) -> float | None:
    """The hand given up on own turn ``turn`` for a fixed number of cards that is less
    than the average hand on the turn the card comes ("discard your hand, then draw two
    cards"): the mean of the counted hands with fewer cards than it draws. Its player
    picks the moment (casts it, kicks it, says yes to "you may") and gives up no larger
    one; the uses are those that were made. A card whose own uses were counted gives up
    the hands counted there (``own_counts.hand_given``). ``None`` for a wheel of
    seven or of every player's, which takes the hand there is (ruling 7), and where no
    file counts hands."""
    if not link.hand or link.whose != "yours":
        return None
    given = own_counts.hand_given(card, link, board)
    if given is not None:
        return given
    if link.counts or link.amount is None:
        return None
    if link.amount >= _hand_at(max(1, round(printed_value(card)))):
        return None
    spread = how_many.levels_of(
        how_many.HAND, card, board, turn, out=False, itself=False, asker=link
    )
    small = [(n, share) for n, share in spread if n < link.amount]
    there = sum(share for _n, share in small)
    return sum(n * share for n, share in small) / there if there else None


def _made(
    link: DrawLink, card: dict, board: Board, turn: int, note: Note
) -> float | None:
    """How often a loss "unless you have N of a kind" is made on own turn ``turn``, or
    one under another condition over the turns its line is used (``gates.share_asked``),
    or one "unless you pay", paid when it can be: the card's own casts where they were
    counted, else the ladder's step; ``None`` where no count answers (the one condition
    value is read). A discard its own casts were counted to make is that count."""
    made = own_counts.discard_made(card, link, board)
    if made is not None:
        _note(note, DISCARD_COUNTED)
        return made
    held = _held(link.loss_unless, link, card, board, turn)
    if held is not None:
        return 1 - held
    if link.unless_paid:
        own = ways_inputs.discarded_unless_paid(str(card.get("oracle_id") or ""))
        if own is not None and board.own_counts:
            _note(note, PAID_OFF_COUNTED)
            return own
        _note(note, PAID_OFF)
        return qp.step("sometimes")
    if not link.loss_if or link.spent_under:
        return None
    unit = gates.unit_named(card, link.unit)
    asked = None if unit is None else loss_condition(unit)
    made = None if asked is None else gates.share_asked(asked, link, card, board)
    if made is not None and board.own_counts:
        _note(note, LET_OFF)
    return made


def _by_your_discards(link: DrawLink) -> bool:
    """Whether a link goes off at your counted discards: nothing but that event is
    unpriced on it."""
    return link.your_discard and link.repeatable and not link.conditional


def _met(link: DrawLink, card: dict, board: Board, turn: int, note: Note) -> float:
    """Row R2.4: how often the one condition of a gain that asks several of a kind is
    met on own turn ``turn``: its counted chance, else the one condition value once
    for each asked (G3 of the plan's words: three Lessons, the value cubed); how often
    you have a permanent of the kind a line must aim at for it (``aims_at``); 1 for
    any other link, whose condition :func:`delivered_share` reads, and for the other
    arm of the two. A link read at your discards: the counted discards of that round
    (``event_rates.json``), a rate and no chance."""
    if (
        link.own_use is None
        and (share := own_counts.met(card, link, board)) is not None
    ):
        return share  # the card's own casts, in place of the condition it asks
    if _by_your_discards(link) and link.delivery == "triggered:phase":
        return having.a_round("discarded", turn)
    if link.aims_at:
        # "If you controlled that permanent, draw a card": where you have one to aim at
        there = _held((link.aims_at, 1), link, card, board, turn)
        return 1.0 if there is None else there
    if link.threshold is None or (link.branch and taken(link.branch) is None):
        return 1.0
    held = _held(link.threshold, link, card, board, turn)
    read = _condition(note) ** link.threshold[1] if held is None else held
    return qp.factor(qp.row(SEVERAL_ROW)) * read


def _met_over(link: DrawLink, card: dict, board: Board) -> float | None:
    """:func:`_met` over the turns its uses fall on; ``None`` for a link without one."""
    profile = _use_profile(link, card, board) if link.threshold else ()
    uses_ = sum(count for _turn, count in profile)
    if not uses_:
        return None
    return sum(n * _met(link, card, board, turn, None) for turn, n in profile) / uses_


def _is_gated(link: DrawLink) -> bool:
    """Whether a use of the link is taken at the one condition value."""
    if link.their_hand_empty or link.their_board_empty:
        return False
    if link.threshold and (taken(link.branch) is not None or not link.branch):
        # read a turn at a time (:func:`_met`), its one condition
        return False
    if taken(link.branch) is not None and not link.top_is:
        return True
    return link.conditional and not link.spent_least and not link.top_is


def delivered_share(link: DrawLink, *, note: Note = None) -> float:
    """The share of a use's cards that are delivered: the one general
    ``delivered_share``, a cast's and a use's alike (the owner's ruling G6 of
    2026-12-02), times the one condition value (:func:`_condition`) for a
    conditional link, one another player can stop and the arm an "instead"
    or an "otherwise" condition gives (``DrawLink.branch``,
    ``outcomes.taken``; its other arm weighed by the rest,
    ``outcomes.combine``, the owner's ruling R13 of 2026-12-02). An optional
    link ("you may") reads as an unconditional one (the owner's rulings of
    2026-12-02, the amendment "one value for every condition"). A link gated
    on a cast from another zone than the hand (``DrawLink.cast_elsewhere``: a
    flashback cast) delivers nothing on the cast counted, a cast from the
    hand. A static play off the top of the library takes no delivered share
    (its stated cards a turn are what it plays) and the condition value
    where a condition gates it ("As long as The Lunar Whale attacked this
    turn, you may play the top card of your library")."""
    if link.cast_elsewhere:
        return 0.0
    share = 1.0
    if not _off_the_top(link):
        # a static play off the top of the library takes none: its stated
        # cards a turn are what it plays
        _note(note, "delivered_share")
        share = float(_figure("delivered_share", "value"))
    if link.their_hand_empty or link.their_board_empty:
        # read at how often a hand is empty (row R2.3), or their side holds no creature
        # (row R2D.S1.w3), its only condition
        return share
    if gated := _is_gated(link):
        share *= _condition(note)
    if (held := rare_conditions.a_card_to_discard(link)) is not None:
        _note(note, rare_conditions.CARD_TO_DISCARD)
        share *= held
    if (given := rare_conditions.their_answer(link, "card")) is not None:
        _note(note, rare_conditions.THEIR_CHOICE)
        return share * given
    arm = taken(link.branch) is not None or turned_down(link)
    if link.opponent_decides and not (gated and arm):
        # their choice beside the line's own condition (the arm they pick is one)
        taken_up = _condition(note)
        share *= 1 - taken_up if link.in_place else taken_up
    return share


# ── how often ───────────────────────────────────────────────────────────────


def held_back(link: DrawLink, board: Board) -> tuple[str, ...]:
    """Why a repeatable link counts once: the conservative rule's tests that
    failed (:attr:`DrawLink.unpriced`, plan E35's R6 among them:
    ``draws._number_words``) and a watched object the board has no share for;
    empty where it counts each turn."""
    if not link.repeatable:
        return ()
    words = list(link.unpriced)
    if not board.reads(link.watched):
        words.append("a watched object the board has no share for")
    return tuple(words)


def _step_rate(link: DrawLink, board: Board) -> float:
    """A step trigger's uses a round by the rules (plan E35's R6: "each own
    turn out, or each turn for 'each'"): on every player's turn one a turn,
    on each opponent's one an opponent, on one player's (``"one"``: "enchanted
    opponent's end step" — Tenuous Truce) one a round; where the active player
    gains ("that player draws" — whose ``each``), only your own turn's is
    yours."""
    if link.whose == "each":
        # the active player gains: yours only on your own turn
        return 0.0 if link.turns == "opponents" else 1.0
    return {"each": board.opponents + 1.0, "opponents": float(board.opponents)}.get(
        link.turns, 1.0
    )


def _own_step(link: DrawLink) -> str:
    """The step a trigger waits for on your own turns (``impact.own_turn_
    step``), the step of one on every player's turn where only the active
    player gains (:func:`_step_rate`: yours on your own turn only, so the cast
    turn's passed step is no use, as ``impact.PASSED_STEPS`` reads for the
    other numbers — Howling Mine), and the step of one player's turn where
    that player is one the controller picks and the gain is read as yours
    (``whose`` ``chosen``: Curse of Obsession's "enchanted player's draw
    step", Super Intelligence's "the upkeep of enchanted creature's
    controller"): your own step, timed as Phyrexian Arena's. A trigger at the
    beginning of a step goes off as the step begins (CR 603.2b: "When a phase
    or step begins, all abilities that trigger 'at the beginning of' that
    phase or step trigger"), so a card cast after that step has begun waits
    for the next one. One read as another player's (Tenuous Truce's enchanted
    opponent) comes round after the cast and does not wait."""
    if (link.turns, link.whose) in (("each", "each"), ("one", "chosen")):
        return link.step
    return own_turn_step(link)


def _repeats(link: DrawLink, board: Board, stays: Stays) -> bool:
    """Whether :func:`uses` counts a link again and again in one game: a
    repeatable one that nothing holds back (:func:`held_back`) and that is used
    neither on a face the card reaches by transforming nor on the card's own
    leaving. Otherwise the turns of its profile are the turns its one use may
    fall on."""
    return bool(
        not link.back_face
        and not on_its_leaving(link, stays)
        and link.repeatable
        and not held_back(link, board)
    )


@gates.gated(held_back)
def uses(
    link: DrawLink,
    mana_value: float,
    board: Board,
    stays: Stays = "",
    *,
    note: Note = None,
) -> tuple[tuple[int, float], ...]:
    """How many times ``link`` is expected to be used on each of your turns,
    as ``(turn, uses)``, by the other numbers' machinery
    (``impact.use_turns``, ``impact.paced``): one held back
    (:func:`held_back`) once, in the share of games that reach its turn; a
    repeatable one each turn the card is out at its rate: a step trigger the
    rules' (:func:`_step_rate`), a trigger on your own cast the average deck's
    count of such casts (``link.rate_event``: ``how_often``, ruling G731), an
    activated ability the one
    measured use-rate table (``Board.use_rate``; the share of your mana,
    stated, where the table has no kind for it: an X), a trigger the card's
    own combat, a land of yours, a creature of yours leaving or a player
    drawing sets off as the other numbers rate it. A link on a face the card
    reaches by transforming counts once, a turn later; one on the card's own
    leaving on the turn it leaves (``impact.leave_turns``); a Saga's chapter
    on its chapter's turn (``impact.at_chapter``, the removal number's)."""
    if link.back_face:
        once = transformed_once(mana_value, board, link.loyalty_wait, link.loyalty)
        return at_once.on_turns(link, board, once)
    if board.given_fires and link.given_event is not None:
        return at_once.on_turns(link, board, board.given_fires)
    if on_its_leaving(link, stays):
        # on the card's own leaving; an ability of a permanent that works
        # only from the graveyard, once, when it is there
        token = link.delivery.startswith("granted:")
        gone = leave_turns(
            mana_value, board, "creature" if token else stays, token=token
        )
        if isinstance(link.rate_event, how_often.Event):
            # "Whenever a Demon you control enters, return this card from your
            # graveyard to your hand": when its event first comes after it is there
            reach = board.reaches
            gone = how_often.first(
                link.rate_event,
                board,
                [
                    (left, [(t, n * reach[t] / reach[left]) for t in later])
                    for left, n in gone
                    for later in (range(left, len(reach)),)
                ],
            )
        return at_once.on_turns(link, board, gone)
    if link.second_of:
        # "If this is the second time this ability has resolved this turn": as often as
        # your own turn brings two of what it watches, from the turn it arrives
        out: dict[int, float] = {}
        for _arrived, weights in arrival_profiles(mana_value, board, stays):
            for turn, weight in weights:
                second = having.second_enters(link.second_of, turn)
                out[turn] = out.get(turn, 0.0) + weight * second
        return tuple(sorted(out.items()))
    repeatable = _repeats(link, board, stays)
    start = mana_value if link.hosted is None else max(mana_value, link.hosted)
    activated = link.delivery in ("activated", "loyalty")
    rate: float | None = None
    if link.combat:
        rate = board.combat_rate(link.combat)
    elif link.rated_by and not how_often.is_counted(link.rate_event):
        rate = rules_rate(link, board)
    if repeatable and activated and not link.use_kind and link.loyalty is None:
        _note(note, "Board.spare_mana")
    wait, arrival_share = sick_wait(link, board)
    step = _own_step(link)
    phase_step = repeatable and link.delivery == "triggered:phase"
    each = _step_rate(link, board) if phase_step else 1.0
    if phase_step and not step:
        # counted on every player's turn (:func:`_step_rate`): the arrival
        # turn's own passed step is not
        arrival_share = passed_step_share(link, each, share=arrival_share)
    profile = use_turns(
        link.delivery,
        start,
        board,
        repeatable=repeatable,
        mana=max(0, link.mana_in - link.x) if activated else None,
        loyalty=(
            link.loyalty
            if link.delivery == "loyalty" or link.loyalty_wait != 0
            else None
        ),
        loyalty_wait=link.loyalty_wait,
        x=link.x if activated else 0,
        attacked=link.attacked,
        rate=rate,
        stays=stays,
        wait=wait,
        arrival_share=arrival_share,
        step=step,
        landfall=link.landfall,
        event=link.rate_event,
        use_kind=link.use_kind,
        refill=refill_of(link),
        exerted=link.untapped_by == EXERTED,
        animation=link.animation,
    )
    if phase_step:
        profile = tuple((turn, count * each) for turn, count in profile)
    profile = at_chapter(profile, link.chapter, board)
    total = sum(count for _turn, count in profile)
    if total <= 0:
        return ()
    held = rare_conditions.a_card_to_discard(link)
    if held is not None:
        # the hand is counted (:func:`delivered_share`), so the card it asks for holds
        # it to no single use
        supplies = tuple(one for one in link.spends if one[0] != "discard")
        link = replace(link, spends=supplies)
    bounded = paced(
        total,
        link,
        mana_value,
        board,
        repeatable=repeatable,
        start=start,
        stays=stays,
        profile=profile,
    )
    return tuple((turn, count * bounded / total) for turn, count in profile)


# ── a link, a card ──────────────────────────────────────────────────────────


def _rides_on_cycling(link: DrawLink, card: dict) -> bool:
    """Whether a link is the card's cycling or rides on it: a trigger on
    cycling the card itself ("When you cycle Krosan Tusker") of a card that
    has cycling."""
    if link.cycling:
        return True
    return (
        link.delivery == "triggered:cycled"
        and link.own_moment
        and any(one.cycling for one in card_draw_links(card))
    )


def _cycling_counted(card: dict) -> bool:
    """Whether the card's cycling has a count of its own."""
    cycling = {
        (tree.name, index)
        for link in card_draw_links(card)
        if link.cycling and (at := gates.unit_of(card, link)) is not None
        for tree, index in (at,)
    }
    return any(
        one.counted and (one.tree.name, one.index) in cycling
        for one in shares.lines_of(card)
    )


def cycled_share(card: dict, board: Board, note: Note = None) -> float:
    """A cycling card's cycled share (``cycled``): the one pooled figure for a
    nonland card, plain cycling (CR 702.29a) and typecycling (CR 702.29e)
    alike, measured at {2} and carried to every other cost; a land with
    cycling its own, by what the land is (``land_uses.cycled``). On a board
    that reads own counts, a nonland card whose casts are counted and whose
    cycling is not is cycled as the pooled population was of the copies it did
    not cast (``cycled.nonland.cast``), on what the card's casts and its other
    counted uses from the hand leave in the hand (G804)."""
    entry = "land" if is_land(card) else "nonland"
    _note(note, f"cycled/{entry}")
    own = land_uses.cycled(card) if entry == "land" else None
    if own is not None:
        return own
    pooled = float(_figure("cycled", entry, "value"))
    if entry == "land" or not board.own_counts or _cycling_counted(card):
        return pooled
    if (left := shares.left_in_hand(card)) is None:
        return pooled
    return pooled * left / (1 - float(_figure("cycled", entry, "cast", "value")))


def cycled_turns(card: dict, board: Board) -> tuple[tuple[int, float], ...]:
    """One average copy's cyclings by own turn: its cycled share, on the turns it would
    be cast on (a card is cycled in place of its cast)."""
    turns = cast_turns(printed_value(card), board, stays_as(card))
    total = sum(q for _t, q in turns)
    share = cycled_share(card, board)
    return tuple((t, q * share / total) for t, q in turns) if total else ()


def _cycled(link: DrawLink, card: dict, board: Board, note: Note) -> float:
    """How often a seen copy's cycling, or a line that rides on it, is used: at its own
    count where ``board`` reads one, else :func:`cycled_share`, at most what the counted
    casts leave of the copies (``shares``)."""
    own = own_counts.on(card, link, board)
    share = cycled_share(card, board, own_counts.told(own, note))
    return sum(count for _turn, count in own_counts.level(own, ((1, share),)))


#: The word of a draw its card's own line replaces: a zero answer.
NEVER_DRAWN = "a draw its own line replaces with none (CR 614.6)"


def never_drawn(link: DrawLink, card: dict) -> bool:
    """Whether ``link`` is a draw of yours the card's own line replaces with no draw
    whenever it can be made ("If you would draw a card, exile the top card of your
    library face down instead" beside "Draw seven cards": Asmodeus the Archfiend). The
    replaced event never happens (CR 614.6); what comes of the cards later is its own
    line's to count."""
    if link.route != "draw" or link.whose != "yours" or link.delivery == "replacement":
        return False
    return any(
        unit.origin == "replacement"
        and str(getattr(unit.node, "event", "")) == "Draw"
        and tag_of(getattr(unit.node, "mode", None)) == "Mandatory"
        and getattr(unit.node, "condition", None) is None
        and str(getattr(unit.node, "valid_player", None)) != "Opponent"
        and not any(tag_of(node) == "Draw" for node in unit.iter_typed())
        for tree in trees_for(dict(card))
        for unit in tree.units
    )


def link_draws(
    link: DrawLink,
    card: dict,
    board: Board,
    *,
    deck: DrawDeck | None = None,
    note: Note = None,
) -> Cards:
    """The cards ``link`` is expected to move for ``card``'s controller over a
    game: each use (:func:`uses`) at what it moves on its turn
    (:func:`link_cards`), times the delivered share (:func:`delivered_share`;
    a static play off the top of the library none, its condition's value
    only) and, for a cost that discards a second copy of the
    card, how often a game sees one. A cycling link: one card at the card's
    measured cycled share a seen copy (``cycled``), and a trigger on cycling
    the card as often. A link in an outcome
    of exclusive ones is weighed against the others in :func:`_by_unit`. A
    use with two routes, one of which skips its summoning-sickness wait,
    reads each route's cards at its weight (``impact.wait_routes``)."""
    if never_drawn(link, card):
        return Cards()
    unread = unread_word(link, card, board)
    link = _without_its_look(_as_many_as_its_uses(link, card, board), card)
    if unread == MAY_BE_NONE and link.hand and not link.optional:
        # how many it brings nobody knows; the hand it is drawn for goes all the same
        none = replace(link, amount=0, amount_kind="fixed", counts="", amount_at=None)
        return link_draws(none, card, board, deck=deck, note=note)
    if unread or unturned(link, card):
        return Cards()
    for branch in link.branch:
        if branch.kind in CONDITIONED and branch.arm != "taken":
            if branch.held is None and weighed(
                branch, reads_its_own_doing=_reads_its_own_doing(link)
            ):
                _note(note, "condition")
        elif (
            branch.kind not in CONDITIONED
            and branch.kind != "labels"
            and branch.share is None
        ):
            _note(note, "the smaller outcome")
    if _rides_on_cycling(link, card):
        share = _cycled(link, card, board, note)
        if link.cycling:
            return Cards(gained=share)
        return link_cards(link, deck=deck, note=note).times(
            share * delivered_share(link, note=note)
        )
    if link.put_from:
        from mtg_utils._analysis.links.arrivals_impact import put_from_elsewhere

        _note(note, BACK_TO_THE_HAND)
        return Cards(gained=put_from_elsewhere(link.unit, card, board))
    routes = wait_routes(link, board, skip_wait(link, card))
    if len(routes) > 1:
        _note(note, "condition")
    got = sum(
        (
            _ceilinged(read, card, board, deck=deck, note=note).times(weight)
            for weight, read in routes
        ),
        Cards(),
    )
    if link.own_exile and got.gained:
        # the card of your hand it exiled comes back: never more than it exiled
        gone = sum(link_lost(card, x, board).yours for x in lost_links(card))
        _note(note, LOST_READING)
        got = got.times(min(1.0, gone / got.gained))
    if (aside := _set_aside(link, card, board, note)) is not None and got.gained:
        got = got.times(min(1.0, aside / got.gained))
    return got


def _set_aside(link: DrawLink, card: dict, board: Board, note: Note) -> float | None:
    """The cards the card's other lines exile over a game that can be played by
    ``link``, a standing permission to play them ("you may play cards you don't own with
    stash counters on them from exile"): never more are played. Where whoever they are
    taken from picks them, or chance does, a land or a card there is no mana for lies
    among them, so the ladder's ``even`` of them is played (HIGH where the card seldom
    lives to your next turn); each of those your own ability aims at is your pick, for
    the play. ``None`` for any other link, and where the graveyard number counts one of
    those exiles not at all."""
    from mtg_utils._analysis.links.fed import _EXILES_OFF_THE_TOP
    from mtg_utils._analysis.links.graveyard_impact import counted_links, link_moved

    if PLAYS_WHAT_ANOTHER_EXILES not in link.unpriced:
        return None
    exiling = [
        f"{tree.name}|{index}"
        for tree in trees_for(card)
        for index, unit in enumerate(tree.units)
        for one in unit.effects
        if getattr(one.node, "destination", None) == "Exile"
        or tag_of(one.node) in _EXILES_OFF_THE_TOP
    ]
    moves = [one for one in counted_links(card) if one.to == "exile"]
    if not exiling or sorted(one.unit for one in moves) != sorted(exiling):
        return None
    if not all(one.targeted for one in moves):
        _note(note, HALF_ARE_PLAYED)
    return sum(
        (got.theirs + got.yours) * (1.0 if one.targeted else qp.step("even"))
        for one in moves
        for got in (link_moved(one, card, board),)
    )


def skip_wait(link: DrawLink | LifeLink, card: dict) -> str:
    """``deaths.wait_skipped_by`` of the ability unit a link's use facts come
    from (``DrawLink.unit``: its face's name and the unit's index), which
    the card-draw link and the life link do not carry as a field (the removal,
    mana and body links do: ``skip_wait``); ``""`` for a use that does not wait."""
    if not link.sick:
        return ""
    face, _, index = link.unit.rpartition("|")
    if not index.isdigit():
        return ""
    for tree in trees_for(card):
        if tree.name == face and int(index) < len(tree.units):
            return wait_skipped_by(tree, tree.units[int(index)])
    return ""


def spell_share() -> float:
    """The share of the cards off the top of a library that are spells: all but the
    lands (stated, ``hand_land_share``)."""
    return 1 - float(_figure("stated", "hand_land_share", "value"))


def cast_share(link: DrawLink) -> float:
    """The share of the cards a free cast's draw link reads that are cast: a card
    cast off the top or kept in hand (discover, CR 701.57a) counts whole as a card,
    but saves its mana only where it is cast, at the share of a free cast
    (:func:`_window_share`); a play from outside the hand already reads that share."""
    return 1.0 if link.route == "play" else _window_share(link, None)


def _ceilinged(
    link: DrawLink,
    card: dict,
    board: Board,
    *,
    deck: DrawDeck | None = None,
    note: Note = None,
) -> Cards:
    """:func:`link_draws` for one route of the link: counting once a ceiling
    on what it reads repeating at its own rate."""
    link = own_counts.on(card, fed.on(gates.on(link, card), card, board), board)
    once = _over_a_game(link, card, board, deck=deck, note=note)
    repeating = own_counts.at_its_rate(link, _at_its_rate(link, board, stays_as(card)))
    # counting once is a ceiling (the owner's ruling of 2026-12-02): the
    # reading with fewer uses, whatever a use is worth — a use that loses
    # cards takes no more uses for it (``impact.count_once_ceiling``)
    read = count_once_ceiling(
        link, repeating, lambda one: _uses_over_a_game(one, card, board)
    )
    if repeating is None or read is not repeating:
        return once
    # the repeat reading stands: note what it reads too
    return _over_a_game(repeating, card, board, deck=deck, note=note)


def _by_attacks(
    link: DrawLink, card: dict, board: Board, note: Note
) -> tuple[tuple[int, float], ...]:
    """The uses of a delayed trigger on each attack of a kind of creature that turn
    (:attr:`DrawLink.attack_of`): as often as its ability goes off, times that turn's
    attackers of yours that are of the kind (``having``), and the card itself where it
    is one and is there to attack: a Saga is, but as its last chapter resolves (CR
    715.4), whether it does the one condition value (LOW: it is soon gone and no
    blocker worth keeping back)."""
    from mtg_utils._analysis.links.body_presence import last_chapter
    from mtg_utils._analysis.links.effect_events_impact import unit_use_turns

    face, _, index = link.unit.rpartition("|")
    tree = next(one for one in trees_for(card) if one.name == face)
    chapter = chapter_number(tree.units[int(index)].node)
    kinds = link.attack_of.removeprefix("Subtype:").split("|")
    there = 1 < chapter < last_chapter(card) and tree.is_type("Creature")
    itself = there and not set(kinds).isdisjoint(tree.card_subtypes)
    own = _condition(note) if itself else 0.0

    def attacks(turn: int) -> float:
        share = having.hitter_share(link.attack_of, turn, board) or 0.0
        return own + share * having.attackers_a_turn(turn)

    return tuple(
        (turn, count * attacks(turn))
        for turn, count in unit_use_turns(card, face, int(index), board)
    )


def _for_that_turn(
    link: DrawLink, card: dict, board: Board
) -> tuple[tuple[int, float], ...]:
    """The uses of a trigger that lasts the turn its line is used and waits for a
    creature that line names: a delayed one on its hit (:attr:`DrawLink.its_hit`), or
    one handed to it (:attr:`DrawLink.lent_waits`). As often as that line itself goes
    off, each time in the share its log shows followed by the hit
    (``own_counts.followed_up``), else in what such a creature does that turn
    (``mana_impact.comes_that_turn``)."""
    from mtg_utils._analysis.links.effect_events_impact import unit_use_turns

    face, _, index = link.unit.rpartition("|")
    own = own_counts.followed_up(card, link, board)
    waits = link.lent_waits or ITS_HIT

    return tuple(
        (turn, count * comes_that_turn(waits, turn, own))
        for turn, count in unit_use_turns(card, face, int(index), board)
    )


def _use_profile(
    link: DrawLink, card: dict, board: Board, *, note: Note = None
) -> tuple[tuple[int, float], ...]:
    """When one reading of a link is used over a game, ``(turn, uses)``
    (:func:`uses`, at the card's printed mana value and arrival class), at its line's
    own count where ``board`` reads one."""
    if makers := _makes_what_it_replaces(link, card):
        made: dict[int, float] = {}
        for one in makers:
            maker = own_counts.on(card, fed.on(gates.on(one, card), card, board), board)
            for turn, count in _use_profile(maker, card, board, note=note):
                met = count * _met(maker, card, board, turn, None)
                made[turn] = made.get(turn, 0.0) + met
        return tuple(sorted(made.items()))
    if link.its_hit or (link.lent_waits and link.own_use is None):
        return _for_that_turn(link, card, board)
    if link.attack_of:
        return _by_attacks(link, card, board, note)
    board = as_it_ends(card, link, board)
    note = own_counts.told(link, note)
    ours = own_counts.before_its_gates(link)
    profile = uses(ours, printed_value(card), board, stays_as(card), note=note)

    def left(turn: int) -> float:
        """Of the uses of ``turn``, what the number leaves for a condition of the line,
        which its count holds, or for the discards of that round."""
        rated = _by_your_discards(link)
        if not (rated or (link.own_use is not None and link.own_use.asked)):
            return 1.0
        gated = _condition(None) if _is_gated(link) and not rated else 1.0
        return gated * _met(link, card, board, turn, None)

    if link.second_of and link.own_use is not None:
        # the line's count holds each time it went off, the first of a turn too
        again = tuple(
            n * own_counts.second_share(link, turn)
            for turn, n in enumerate(link.own_use.uses, start=1)
        )
        link = replace(link, own_use=link.own_use._replace(uses=again))
    level = own_counts.level(link, profile, left)
    return own_counts.at_its_gates(link, level, card, board)


def _makes_what_it_replaces(link: DrawLink, card: dict) -> list[DrawLink]:
    """The card's own lines that make the event of yours a replacement waits for ("If a
    creature you control would connive, instead you draw a card, then that creature
    connives" above "target creature you control connives"): each of their uses is one
    such event (CR 614.6), so it comes as often as they do, and LOW by what another card
    of the deck brings. A draw is no such event: every turn has one of its own."""
    if link.delivery != "replacement" or link.replaces in ("", "Draw"):
        return []
    if link.replaces_whose != "yours":
        return []
    return [
        one
        for one in card_draw_links(card)
        if one.verb == link.replaces
        and one.whose == "yours"
        and one.delivery != "replacement"
        and one.unit != link.unit
    ]


def _delivered(link: DrawLink, card: dict, board: Board, *, note: Note = None) -> float:
    """The share of a use's cards one reading delivers: a second copy's
    chance where it discards one (its own count holds that), times
    :func:`delivered_share`. A spell's return whose cards are counted takes no
    share: the count is of the cards that reached the hand over all its casts,
    those that never resolved among them."""
    counted = link.own_use is not None and link.own_use.holds
    chance = board.second_copy() if link.needs_copy and not counted else 1.0
    if own_counts.return_is_counted(card, link, board):
        return chance
    return chance * delivered_share(link, note=note)


def _uses_over_a_game(link: DrawLink, card: dict, board: Board) -> float:
    """How many times one reading of a link is expected to deliver over a
    game: what :func:`_over_a_game` multiplies a use's cards by."""
    profile = _use_profile(link, card, board)
    met = sum(count * _met(link, card, board, turn, None) for turn, count in profile)
    return met * _delivered(link, card, board)


def _as_it_counters(link: DrawLink, card: dict, board: Board, note: Note) -> float:
    """The share of a spell's casts, as every spell of its cost is cast, on which the
    counter it is stops a spell: it is cast at a spell alone (CR 601.2c), and what else
    it does comes with that one ("Counter target creature spell. Draw a card"). A
    counter narrowed by what that spell targets itself ("that targets you or a permanent
    you control": Hindering Light) reads the ladder's middle step: it is cast at each
    such spell, one that can't be countered among them, and the counter number holds a
    part of those alone. 1 for any other link; for the card's own logged casts, each
    made at such a spell (``counter_impact.each_had_its_spell``); for another line or
    mode of the spell (Bind to Secrecy's conjured card); beside a counter "unless its
    controller pays":
    what else that one does comes when they pay as well, and the counter number holds no
    such cast; and beside a counter that number does not size (Remand's, a delay):
    nothing says how often it is cast, and the draw is made all the same."""
    from mtg_utils._analysis.links.counter_impact import (
        each_had_its_spell,
        names_its_target,
        share_of_its_casts,
    )
    from mtg_utils._analysis.links.countering import card_countering_links

    beside = [
        one
        for one in card_countering_links(card)
        if (one.unit, one.option) == (link.unit, link.option) and not one.unless_cost
    ]
    if link.delivery != "spell" or not beside or each_had_its_spell(beside, board):
        return 1.0
    if all(map(names_its_target, beside)):
        _note(note, WITH_WHAT_IT_GUARDS)
        return qp.step("even")
    share = share_of_its_casts(card, link.ability, board)
    if not share:
        return 1.0
    _note(note, WITH_ITS_COUNTER)
    return share


def _over_a_game(
    link: DrawLink,
    card: dict,
    board: Board,
    *,
    deck: DrawDeck | None = None,
    note: Note = None,
) -> Cards:
    """:func:`link_draws` for one reading of a link that does not ride on
    cycling."""
    total = Cards()
    before = 0.0
    # a once-only use's turns are alternatives: no search came before it
    again = _repeats(link, board, stays_as(card))
    countered = _as_it_counters(link, card, board, note)
    stock = _stock(link, card, board) if again else None
    for turn, used in _use_profile(link, card, board, note=note):
        count = used * _met(link, card, board, turn, note) * countered
        lost = _made(link, card, board, turn, note)
        seen = counted_look(link, card, board, turn)
        named = _counted(link, card, board, turn)
        got = link_cards(
            link,
            turn,
            deck=deck,
            note=note,
            lost=lost,
            seen=seen,
            counted=named,
            hand=_small_hand(link, card, board, turn),
        )
        if _seeks(link):
            # its costs are paid whatever the library holds
            apart = _sought_apart(link)
            if not all(map(_takes_lands, link.takes)):
                _note(note, SOUGHT_NARROWED if apart else SOUGHT_TAKE)
            if link.own_name:
                found = _own_copies(link, before, card, board)
            else:
                size = _sought_unread if apart else _sought
                found = size(link, before, library_left(board, turn)) or 0.0
            if again:
                before += count
            part = got._replace(
                gained=got.gained * found, filtered=got.filtered * found
            )
            total += part.times(count)
            continue
        found = (
            1.0
            if own_counts.return_was_there(card, link)
            or own_counts.is_sized(card, link, board)
            else _found(link, board, turn, note=note)
            / _one_target_there(link, card, board, turn)
        )
        if stock is not None and count:
            there, out = stock(turn)
            left = max(0.0, there - before) / (got.gained or 1)
            found = min(found, left / out if out else 0.0, left / count)
            before += got.gained * found * count
        if link.route == "to_hand" and link.grave_kind and link.discard_when == "after":
            # a return, THEN a discard: the discard is made whatever was there. One
            # paid as a cost, or made first as the return's price, is paid only where
            # the return has its card (targets before costs: CR 601.2c, 601.2h, 602.2b)
            total += got._replace(gained=got.gained * found).times(count)
        else:
            total += got.times(count * found)
    return total.times(_delivered(link, card, board, note=note))


def _stock(
    link: DrawLink, card: dict, board: Board
) -> Callable[[int], tuple[float, float]] | None:
    """The bound on a repeating return of creature cards from your graveyard to your
    hand: the creature cards that have reached it while the card is out, and the games
    it is out in, by own turn, as the arrivals number bounds a repeated return to the
    battlefield (``arrivals_impact._cap``: what lies there as the card comes and the
    refill of each round since; LOW for a card whose other lines fill it). ``None`` for
    any other link, for an ability that mills first (its own cards lie there: Overlord
    of the Balemurk), and for one whose counted uses had their card."""
    from mtg_utils._analysis.links.arrivals_impact import _END, _END_STEP, _MOMENT, _cap

    if link.route != "to_hand" or link.grave_kind != "creature":
        return None
    if link.milled or link.mills_first or own_counts.return_was_there(card, link):
        return None
    return _cap(card, board, "yours", _END if link.step == _END_STEP else _MOMENT)


def _one_target_there(link: DrawLink, card: dict, board: Board, turn: int) -> float:
    """The chance that a card for one mode or another of ``link``'s spell lies in your
    graveyard on own turn ``turn``, where each of its modes returns a target from there
    ("Choose one or both — Return target Villain card ...; return target Hero card
    ..."): a mode without its target can't be chosen (CR 700.2a), so the card's own
    logged casts are the casts that had one, and a mode's chance is its share of those.
    1 for any other spell, and where the casts are its kind's. The two kinds are taken
    to lie there each for itself (stated)."""
    if link.option is None or not (board.own_counts and own_counts.of(card)):
        return 1.0
    modes: dict[int, DrawLink] = {
        one.option.option: one
        for one in card_draw_links(card)
        if one.option is not None
        and one.option.choice == link.option.choice
        and one.delivery == "spell"
        and (one.route, one.from_zone) == ("to_hand", "Graveyard")
        and not (one.up_to or one.mills_first)
    }
    if len(modes) < link.option.printed:
        return 1.0
    none = prod(1 - _found(one, board, turn) for one in modes.values())
    return 1 - none if none < 1 else 1.0


def _found(link: DrawLink, board: Board, turn: int, *, note: Note = None) -> float:
    """The chance a use on own turn ``turn`` finds its card: for a cast from a
    graveyard, that the turn before left one there. For a return from your graveyard to
    your hand made as the card is cast (a spell's, or its own enters), of a kind and a
    number of cards ``data/returns_at_the_cast.json`` holds, the share of such casts
    that had one (players wait for it: the owner's ruling G605; HIGH against such cards'
    own cast rate); any other return reads the share of the cards it asks for that were
    there at the end of the turn before (LOW: it reads no waiting)."""
    asked = link.amount if isinstance(link.amount, int) and link.amount > 0 else 1
    if link.this_turn:
        # row R2D.this-turn.e3: a permanent of yours went that turn (or the turn
        # before yours, for a use at any time)
        _note(note, RETURNED_TAKE)
        from mtg_utils._analysis.links.boost_impact import event_rates

        went = event_rates()["events"]["leaves_creature"]
        sides = ("own", "after") if link.this_turn == A_ROUND else ("own",)
        shares = [went[side]["share"] for side in sides]
        gone = [float(by[min(max(turn, 1), len(by)) - 1]) for by in shares]
        return 1 - prod(1 - share for share in gone)
    if _exiled_from_a_grave(link):
        # row RK.1's mean, a turn at a time: the cards of the kind that came there since
        # your turn before (those there as the permanent arrives left out: LOW; the
        # exile's own mana left out: HIGH, as a card waits there and in exile for it)
        _note(note, RETURNED_TAKE)
        last = turn - 1
        now = _buried_mean(link, board, last) or 0.0
        return max(now - (_buried_mean(link, board, last - 1) or 0.0), 0.0)
    if _of_no_kind(link) or link.mills_first:
        # row RK.1, the kind by what a deck plays; row RM.1, the ability's own mill
        # first: the card was there the turn before, or is among the cards milled
        _note(note, RETURNED_TAKE)
        if link.grave_kind:
            held = bp.buried_share(link.grave_kind, asked, board, turn - 1)
            held = _narrowed_find(link, held, board, turn)
        else:
            mean = _buried_mean(link, board, turn - 1)
            if mean is None:
                return 0.0
            held = bp.mean_share(mean, asked)
            if _read_in_part(link):
                held *= _condition(None)  # the term nothing reads, as a search's
        share = take_share(link) or 0.0
        nth = range(1, asked + 1)
        milled = sum(having.tail(link.mills_first, share, j) for j in nth) / asked
        return 1 - (1 - held) * (1 - milled)
    if link.route == "to_hand" and link.grave_kind:
        key = link.grave_kind if asked == 1 else f"{link.grave_kind}x{asked}"
        at_cast = bp.returns_at_the_cast_input()["kinds"].get(key)
        if (
            at_cast
            and isinstance(link.amount, int)
            and (link.delivery == "spell" or link.own_moment)
        ):
            _note(note, "returns_at_the_cast")
            found = at_cast["share"]
        else:
            _note(note, "found_at_the_end_of_the_turn_before")
            found = bp.buried_share(link.grave_kind, asked, board, turn - 1)
        if _narrow_return(link):
            _note(note, RETURNED_TAKE)
        return _narrowed_find(link, found, board, turn)
    if link.route != "play" or link.from_zone != "Graveyard" or _off_the_top(link):
        return 1.0
    kind = link.grave_kind or "spells"
    return bp.buried_any(f"{GRAVE}{link.grave}:{kind}", board, turn - 1)


def card_use_turns(
    link: DrawLink, card: dict, board: Board
) -> tuple[tuple[int, float], ...]:
    """When the number uses ``link`` over a game, ``(own turn, uses)`` per seen copy, on
    the reading the count-once ceiling takes (:func:`_ceilinged`), before the wait a
    summoning-sick use takes (``impact.wait_routes``)."""
    link = own_counts.on(card, fed.on(gates.on(link, card), card, board), board)
    read = count_once_ceiling(
        link,
        _at_its_rate(link, board, stays_as(card)),
        lambda one: _uses_over_a_game(one, card, board),
    )
    return _use_profile(read, card, board)


def _at_its_rate(link: DrawLink, board: Board, stays: Stays) -> DrawLink | None:
    """``link`` read repeating at its own rate (``impact.repeat_reading``;
    :func:`held_back`'s words, a watched object the board has no share for
    among them), or ``None`` where there is no such reading or :func:`uses`
    still counts it once (a face reached by transforming, a use on the
    card's leaving)."""
    if link.back_face or on_its_leaving(link, stays):
        return None
    if _by_your_discards(link):
        # each of your turns out, at the discards that round brings (:func:`_met`)
        return replace(
            link, delivery="triggered:phase", step="End", turns="", unpriced=()
        )
    return repeat_reading(
        link,
        held_back(link, board),
        use_kind=link.use_kind,
        # its own combat, a land of yours, a creature of yours leaving, a
        # rate the rules give (``rated_by``), your own cast (``spells``)
        event_rated=bool(
            link.combat
            or link.landfall
            or link.rate_event
            or link.rated_by
            or link.spells
        ),
    )


def _by_unit(
    scored: list[tuple[float, DrawLink]], board: Board, card: dict
) -> list[tuple[float, DrawLink]]:
    """Links of one ability unit added (Opt's scry and its draw are one use),
    exclusive outcomes weighed (``outcomes.combine``, its arms each link at
    its chance, ``together`` added), the best of its modes (modes chosen at
    random are outcomes, weighed); each unit then a link the shared summing
    rule takes (the E36 plan check's change 8: attribute by unit, not by
    ``ability``, which merges a card's {T} abilities)."""
    units: dict[str, dict[int | None, list[tuple[float, DrawLink]]]] = {}
    for got, link in scored:
        random = any(branch.kind == "random" for branch in link.branch)
        units.setdefault(link.unit or link.ability, {}).setdefault(
            None if random else link.mode, []
        ).append((got, link))

    def value(pairs: list[tuple[float, DrawLink]]) -> float:
        """The arm a condition gives at what its links read (:func:`_met_over`)."""
        counted = gates.arm_share((link for _got, link in pairs), card, board)
        if counted is not None:
            return counted
        arms = (link for _got, link in pairs if taken(link.branch) is not None)
        read = (_met_over(link, card, board) for link in arms)
        return next((one for one in read if one is not None), _condition(None))

    read = [
        (
            combine(
                pairs,
                value=value(pairs),
                together=add,
                reads_its_own_doing=_reads_its_own_doing,
                reads_its_share=gates.weighs_its_arm(card),
                found=_finds,
                opponents=board.opponents,
            ),
            pairs[0][1],
        )
        for modes in units.values()
        for pairs in modes.values()
    ]
    return taken_together.of_each_unit(
        read,
        card,
        board,
        worth=lambda got: got,
        plus=lambda one, more: one + more,
        times=lambda got, share: got * share,
    )


def draw_impact(
    card: dict,
    board: Board,
    *,
    deck: DrawDeck | None = None,
    accepts: Callable[[DrawLink], bool] | None = None,
) -> tuple[float, DrawLink | None]:
    """The card's cards gained over a game and its largest link: each counted
    link's worth (:func:`link_draws`), added within its ability unit (the best
    of its modes), then over the card's abilities by the shared summing rule
    (``impact.sum_by_ability``: separate abilities added, the best within one,
    a use from the hand the alternative to casting, the best face)."""
    from mtg_utils._analysis.links import faces

    apart = card.get("layout") == "adventure" or is_split(card)
    if apart and (halves := faces.reads(card, board)):
        # each half at its own counted casts, shares of the same copies seen: they add
        got = [
            draw_impact(one.card, one.board, accepts=accepts, deck=deck)
            for one in halves
        ]
        best = max(got, key=lambda pair: pair[0])
        return faces.joined(halves, [each for each, _link in got]), best[1]
    links = counted_links(card, accepts=accepts)
    if not links:
        return (0.0, None)
    scored = [(link_draws(link, card, board, deck=deck).worth, link) for link in links]
    total = sum_by_ability(
        own_counts.counted_apart(card, _by_unit(scored, board, card), board),
        event_rate=board.event_rate,
    )
    best = max(scored, key=lambda pair: pair[0])
    return (total, best[1]) if total > 0 else (0.0, None)


def cards_gained(card: dict, board: Board, *, deck: DrawDeck | None = None) -> float:
    """The cards ``card`` is expected to gain its controller over a game on
    ``board`` (:func:`draw_impact`), in ``deck`` where it is known
    (:class:`DrawDeck`)."""
    return draw_impact(card, board, deck=deck)[0]


#: Row EV.1's word (``quick_pass.json``), on the opponents' half of a draw for everyone.
FOR_EVERYONE = "quick pass EV.1: the opponents draw as many as you"


#: ``DrawLink.also`` of "You and target opponent each draw two cards".
ONE_OPPONENT = "opponent"


def for_everyone(link: DrawLink) -> bool:
    """Whether every player draws by the link ("each player draws a card", "that player
    draws a card" on every player's upkeep; CR 121.1), or one opponent puts a card into
    their hand beside you (Keen Duelist). A draw handed to a permanent is not one: its
    controller alone draws, whoever that is."""
    one = link.also == ONE_OPPONENT and link.route == "to_hand"
    return (
        one
        or (
            (link.whose == "each" or link.also == ONE_OPPONENT) and link.route == "draw"
        )
    ) and not link.delivery.startswith("granted")


#: The draw a promised gift gives the chosen opponent (``draws``' verb).
_GIFT = "GiftDelivery"


def _goes_to_an_opponent(link: DrawLink) -> bool:
    """Whether what a line gives goes to an opponent alone: one it names, or the
    controller of an object it names ("Destroy target creature. Its controller draws a
    card"), whom the life number reads as an opponent too (``life_impact._side``) unless
    only your objects qualify."""
    if link.whose == "controller_of":
        return link.target_side != "yours"
    return link.whose == "theirs"


def theirs_alone(link: DrawLink) -> bool:
    """Whether a line has an opponent draw, and you not ("target opponent draws a card":
    Thought-Knot Seer), by the card's own instruction or by a token made for them ("its
    controller creates a Clue token", CR 111.10f). A promised gift (CR 702.174e) is
    not one: whether it is promised is the ways to cast's to say."""
    named = link.amount_kind == "counted" and link.whose == "controller_of"
    return (
        _goes_to_an_opponent(link)
        and link.verb != _GIFT
        and link.route in ("draw", "token")
        and (bool(link.amount) or named)
        and not link.delivery.startswith("granted")
        and _comes(link)
    )


def theirs_drawn(link: DrawLink, card: dict, board: Board) -> float:
    """The cards an opponent draws by such a line: as often as you would where it named
    you (row R2D.theirs.c3), a Clue or a Map of theirs at that token's own rate, a count
    nobody holds as ONE; a part of its own, never netted."""
    if not theirs_alone(link):
        return 0.0
    got = link_draws(replace(link, whose="yours"), card, board).gained
    return got * qp.factor(qp.row(THEY_DRAW_ROW))


#: What the draw a move into its owner's library costs them is read from.
OLD_CARD_DRAWN = (
    "carried: a card put into its owner's library is drawn again in place of a new one,"
    " counted on every creature 17Lands' users had put there"
)


def theirs_not_drawn(card: dict, board: Board) -> float:
    """:func:`draws_not_drawn`, both parts."""
    return sum(draws_not_drawn(card, board))


def permanent_words(card: dict) -> tuple[str, ...]:
    """The words of the draw a permanent of theirs that is no creature costs."""
    from mtg_utils._analysis.links import noncreature_impact as nc

    costs = bounce_away_input()["draw_it_costs"]
    links = [x for x in nc.counted_links(card, "theirs") if x.place in costs]
    words = (nc.library_words(link, drawn=True) for link in links)
    return tuple(sorted(frozenset().union(*words)))


def draws_not_drawn(card: dict, board: Board) -> tuple[float, float]:
    """The new cards your opponents do not draw because ``card`` put a permanent of
    theirs where they draw it again (CR 121.1: a draw is the top card of the library),
    below zero, a creature's and another permanent's apart: once a creature really put
    there (the removal number's own events, ``impact.impact`` with ``tucks_whole``), as
    often as its owner was counted to draw it again within three draws, less how often
    they draw another copy of a creature that was killed (``impact.drawn_again``; the
    digest's G780, G784). None for the bottom and for a library shuffled (what is drawn
    is as good as another card), none for a token (it never comes back, CR 111.8), none
    for a return to hand. A permanent that is no creature reads the same share, and only
    nontoken ones are counted (``noncreature_impact``). The turns are those of each way
    and face the removal number reads (``impact.impact``), each its own."""
    from mtg_utils._analysis.links import faces
    from mtg_utils._analysis.links import noncreature_impact as nc
    from mtg_utils._analysis.links.ways import best_ways

    costs = bounce_away_input()["draw_it_costs"]
    if not any(link.place in costs for link in card_leave_links(card)):
        return 0.0, 0.0
    turned = faces.reads(card, board)
    if turned:
        return _added(draws_not_drawn(one.card, one.board) for one in turned)

    def put_there(way: dict, on: Board) -> float:
        return impact(way, on, "theirs", tucks_whole=True)[0]

    whole = whole_way(card, board)
    ways = (whole,) if whole else best_ways(card, board, put_there)
    if len(ways) > 1:  # they share out one cast, as the removal number's
        return _added(draws_not_drawn(way, on) for way, on in ways)
    priced, on_turns = ways[0]

    def old_ones(link: DeathLink, put: float) -> float:
        cost = costs.get(link.place)
        if not cost:
            return 0.0
        return put * drawn_again(priced, link, on_turns) * cost["cards"]

    creatures = impact(card, board, "theirs", counted=old_ones, tucks_whole=True)[0]
    others = [
        (nc.link_events(card, on, board, "theirs") * share, on)
        for on in nc.counted_links(card, "theirs")
        if (share := drawn_again(priced, on, on_turns))
    ]
    others = own_counts.counted_apart(card, others, board)
    return 0.0 - creatures, 0.0 - sum_by_ability(others, event_rate=board.event_rate)


def _added(parts: Iterable[tuple[float, float]]) -> tuple[float, float]:
    got = tuple(parts)
    return sum(a for a, _ in got), sum(b for _, b in got)


def theirs_gained(
    card: dict, board: Board, *, accepts: Callable[[DrawLink], bool] | None = None
) -> float:
    """Row EV.1: the cards your opponents draw by the draws for everyone: what your
    own side reads of those same lines (every link of theirs that is everyone's: a
    Memory Jar's return beside its draw; a net loss reads 0 on both sides), by
    symmetry, for each of them; for an event whose victim is one of them
    (:attr:`DrawLink.of_opponents`) for the others alone. With ``accepts``, only
    the lines of the links it admits. Never netted against yours."""
    row = qp.row("EV.1")
    total = 0.0
    for attacked, players in (
        (False, board.opponents),
        (True, board.opponents - 1),
    ):
        lines = {
            link.unit
            for link in counted_links(card, accepts=accepts)
            if for_everyone(link) and link.of_opponents == attacked
        }

        def read(link: DrawLink, *, lines: set[str] = lines) -> bool:
            return link.unit in lines and link.whose == "each"

        total += draw_impact(card, board, accepts=read)[0] * players

    def with_you(link: DrawLink) -> bool:
        return for_everyone(link) and link.whose != "each"

    # the options of one choice stand each at its full figure (Ertai Resurrected's two)
    alone = [
        (theirs_drawn(link, card, board), link)
        for link in card_draw_links(card)
        if (accepts is None or accepts(link)) and theirs_alone(link)
    ]
    if alone:
        total += sum_by_ability(
            own_counts.counted_apart(card, _by_unit(alone, board, card), board),
            event_rate=board.event_rate,
        )
    if any(accepts is None or accepts(one) for one in card_draw_links(card)):
        # "You and target opponent each draw": the one opponent's half
        total += draw_impact(
            card,
            board,
            accepts=lambda one: with_you(one) and (accepts is None or accepts(one)),
        )[0]
    return total * qp.factor(row)


# ── the cards a hand loses (the quick pass's draws batch) ─────────────────────
#
# ADR-0070's amendment "the quick pass: an opponent's cards lost" (the owner's
# decisions 74, 75 and 88; the coordinator's G263, offers 1, 2 and 8 (a)). A
# ``discard`` link (``draws.ROUTES``: CR 701.9a) is read in two parts in cards,
# never added to each other nor to :func:`cards_gained`, nor netted against it:
# THEIRS, the cards an opponent's hand loses, and YOURS, the cards of your own
# hand a discard outside a gain of yours gives up. Per use on your own turn t:
#
# * a discard its player chooses, or at random (CR 701.9b): ``min(n, h(t))``, n
#   its count, h(t) the hand: an opponent's ``Board.their_hand``, yours
#   ``hand_by_turn`` (:func:`_hand_at`);
# * a card you choose from a revealed hand (701.9b's "another player"): the
#   chance the hand holds one the filter admits, ``1 - (1 - s(t)) ** h(t)``, s
#   its hit share (:func:`hit_share`);
#
# times the players: each opponent ``Board.opponents``, one player (a target, a
# trigger's) one; a target player, or a player the parse names with no side,
# read as ONE OPPONENT (:data:`TARGET_PLAYER`, as the taps and mill numbers read
# a target player); times the uses over a game by the shared machinery
# (``life_impact.counted_uses`` on ``life_impact.reading``, offer 8), times the one
# delivered share (:func:`delivered_share`). Every part is QUICK PASS.

#: The status the quick pass marks its readings with: ``families.QUICK`` (the
#: value of ``ability_classes.QUICK``, which this module cannot import:
#: ``ability_classes`` imports ``cost_impact``, which imports this module).
QUICK = "quick pass"

#: The quick pass's reading of a discard (its status :data:`QUICK`).
LOST_READING = "the quick pass's reading of a card a hand loses"
_ELSEWHERE[LOST_READING] = QUICK

#: The quick pass's reading of a card taken into the hand from the cards just milled,
#: its row, and the words of the takes it does not read.
MILLED_TAKE = "the quick pass's reading of a card taken from the cards just milled"
_ELSEWHERE[MILLED_TAKE] = QUICK
MILLED_ROW = "MT.1"
#: Row R2D.hand.l0148: a card of a kind exiled from your own hand, given up or plotted.
IN_YOUR_HAND = "the quick pass's reading of a card of a kind in your hand"
_ELSEWHERE[IN_YOUR_HAND] = QUICK
IN_HAND_ROW = "R2D.hand.l0148"
#: Row LK.1: a card kept from the cards looked at, by the kind it has to be (G576).
LOOKED_TAKE = "the quick pass's reading of a card kept from the cards looked at"
_ELSEWHERE[LOOKED_TAKE] = QUICK
LOOKED_ROW = "LK.1"
#: Row R2D.G1.c1: a scry, a surveil or a look at a counted number of cards.
COUNTED_ROW = "R2D.G1.h10"
#: What a part says where its amount is a count a file answers (:func:`_counted`).
AMOUNT_COUNTED = "a counted number of cards, at the count on the turn of the use"
_ELSEWHERE[AMOUNT_COUNTED] = QUICK
SEEN_COUNTED = "the quick pass's reading of a counted scry, surveil or look"
_ELSEWHERE[SEEN_COUNTED] = QUICK
SEEN_ROW = "R2D.G1.c1"
#: Row R2D.G2.c1: a card put into your hand where the card on top is of a kind.
TOP_KIND = "the quick pass's reading of what the card on top of your library is"
_ELSEWHERE[TOP_KIND] = QUICK
TOP_ROW = "R2D.G2.c1"
#: A card given up "unless you pay": nobody counts how often it is paid for, and who can
#: pay mostly does.
PAID_OFF = (
    "a card given up unless you pay: on the ladder's step for a payment you may make "
    "(LOW: where the deck pays easily)"
)
_ELSEWHERE[PAID_OFF] = QUICK
#: The same, as the card's own casts tell (``ways_inputs.discarded_unless_paid``).
PAID_OFF_COUNTED = "a card given up unless you pay: counted on its own casts"
_ELSEWHERE[PAID_OFF_COUNTED] = "measured"
#: A card given up unless something else holds, by how often the average deck has it.
LET_OFF = (
    "a card given up unless you have what lets you off: the average board's chance "
    "(LOW: a deck that plays the card has it more often, and its player waits for it)"
)
_ELSEWHERE[LET_OFF] = "carried"
#: The same, as the card's own casts tell (``own_counts.discard_made``).
DISCARD_COUNTED = (
    "a card given up unless you have what lets you off: counted on its own casts"
)
_ELSEWHERE[DISCARD_COUNTED] = "measured"
#: A standing permission to play what the card's other lines exile (:func:`_set_aside`).
HALF_ARE_PLAYED = (
    "at most half of the cards its other lines exile are taken as played, stated: "
    "lands lie among them (HIGH: where the card seldom lives to your next turn)"
)
_ELSEWHERE[HALF_ARE_PLAYED] = QUICK
#: The inputs that err one way, said beside the cards gained.
ERR_ONE_WAY = (PAID_OFF, LET_OFF, HALF_ARE_PLAYED)
#: Row R2D.G4.c1: a card exiled from the cards looked at, that you may cast.
ONE_OF_THE_LOOK = "the quick pass's reading of a card exiled from the cards looked at"
_ELSEWHERE[ONE_OF_THE_LOOK] = QUICK
ONE_SEEN_ROW = "R2D.G4.c1"
#: Row R2D.theirs.c3: a line that has an opponent draw, and you not.
THEY_DRAW = "the quick pass's reading of a line that has an opponent draw"
_ELSEWHERE[THEY_DRAW] = QUICK
THEY_DRAW_ROW = "R2D.theirs.c3"
#: Row SL.1: a search for a kind of card, by what a deck holds of it.
SOUGHT_TAKE = "the quick pass's reading of a search for a kind of card"
_ELSEWHERE[SOUGHT_TAKE] = QUICK
SOUGHT_ROW = "SL.1"
#: Row R2D.G4: a search for a card by its name or by a term the composition lacks.
SOUGHT_NARROWED = "the quick pass's reading of a search for a kind nobody counts"
_ELSEWHERE[SOUGHT_NARROWED] = QUICK
NARROWED_ROW = "R2D.G4"
#: Rows RK.1, RM.1 and R2D.this-turn.e3 (a card put there this turn): a return from
#: your graveyard of a kind no file counts there, or after the same ability's own mill.
RETURNED_TAKE = "the quick pass's reading of a return of a kind, or after its own mill"
_ELSEWHERE[RETURNED_TAKE] = QUICK
RETURNED_ROW = "RK.1"
#: A card the same ability put onto the battlefield and returns to your hand.
BACK_TO_THE_HAND = "as many as the arrivals number puts from outside your hand"
_ELSEWHERE[BACK_TO_THE_HAND] = "stated"
#: What else a counterspell does, as often as it counters (:func:`_as_it_counters`).
WITH_ITS_COUNTER = "as often as the counter number has the spell stop one"
_ELSEWHERE[WITH_ITS_COUNTER] = QUICK
#: Beside a counter of a spell aimed at what is yours.
WITH_WHAT_IT_GUARDS = "as often as a spell is aimed at what it guards, stated at half"
_ELSEWHERE[WITH_WHAT_IT_GUARDS] = QUICK
RETURNED_KIND = "unsized: a return of a kind of card no graveyard was counted by"
MILLED_X = "unsized: a card taken from a counted number of milled cards"
MILLED_KIND = "unsized: a kind of milled card the deck's composition does not hold"
LOOKED_KIND = (
    "unsized: a kind of card looked at that the deck's composition does not hold"
)
LOOKED_X = "unsized: a card of a kind kept from a counted number of cards looked at"

#: The quick pass's reading of an instant or sorcery cast from a graveyard (row CG.1):
#: a card gained, at the stated share of a card outside the hand that is played in time.
CAST_FROM_GRAVE = "the quick pass's reading of a spell cast from a graveyard"
_ELSEWHERE[CAST_FROM_GRAVE] = QUICK
#: Its word on a face no turning is counted for (G527 (3)).
NO_TURNING = "unsized: a back that is no creature: no turning of it is counted"


def unturned(link: DrawLink, card: dict) -> bool:
    """A spell cast from a graveyard by a back face that is no creature."""
    return (
        link.back_face
        and link.route == "play"
        and link.from_zone == "Graveyard"
        and not back_is_creature(card)
    )


THEY_PAY = "unsized: another player pays for it, and nobody counted how often"
MAY_BE_NONE = "unsized: a number of cards that can be none, which no file holds"
GIVES_UP_SOME = "unsized: it then discards a counted number of cards that can be none"

#: Words: why a discard link counts 0 (unsized).
X_OR_COUNTED = "unsized: an X or counted discard"
UNREAD_FILTER = "unsized: a filter the deck mix does not read"
SEVERAL_CHOSEN = "unsized: several cards chosen from a revealed hand"
EVERY_PLAYERS_STEP = (
    "unsized: a step trigger on every player's turn (whose hand is not read)"
)
UNREAD_PLAYER = "unsized: whose hand is not read"
AN_OUTCOME = "unsized: an exclusive outcome the quick pass does not weigh"
OWNER_MAY_PLAY = "unsized: its owner may still play it: taxed, not lost"
MADE_GOOD = "unsized: a hand discarded and made good card for card"
PRICE_ONLY = "unsized: its price is read, its effect is not"
#: "Instead you scry 1, then that creature explores": the explore itself.
AS_IT_WOULD_HAVE = (
    "0: the event it replaces comes as it would have: nothing more of it (CR 614.6)"
)
#: "If this spell was cast from a graveyard, draw a card": of a flashback cast alone.
AT_ITS_SECOND_CAST = "0: only of its cast from a graveyard, whose own number holds it"
#: "Exile the cards of that name ... draws a card for each card exiled from their hand
#: this way": nobody counts the cards it takes from that hand.
GIVEN_BACK = "0: a card drawn for each card the same line takes from that hand"
_FROM_THAT_HAND = "ExiledFromHandThisResolution"
#: "Discard a card or pay 3 life": one price, and the way without the card costs less.
PAID_OTHERWISE = "not counted: the price's other way costs less than a card"
#: Words: a sized reading's stated choices.
TARGET_PLAYER = "quick pass: a player the card names, read as one opponent"
EXILED = (
    "quick pass: a card exiled from a revealed hand read as lost "
    "(a later return, where the card has one, unread)"
)
EXILED_UNTIL = (
    "quick pass: a card exiled from a revealed hand until this card leaves read as "
    "lost for the share of the game it is away"
)

#: The inputs a discard part reads, by the name :func:`input_status` is asked
#: for: the land share is the file's (``stated.hand_land_share``, stated on every
#: board), the opposing cast mix and one opponent's hand are read off the board
#: and stand by board (G293.6: the mix measured on limited, carried on Brawl and
#: Commander; the hand measured on limited, the engine's rough counts on Brawl and
#: Commander, which this module's three statuses can only call stated).
LAND_SHARE = "stated/hand_land_share"
CAST_MIX = "the opposing cast mix"
OPPOSING_HAND = "Board.their_hand"
_BY_BOARD: dict[str, dict[str, str]] = {
    CAST_MIX: {"limited": "measured", "brawl": "carried", "commander": "carried"},
    OPPOSING_HAND: {"limited": "measured", "brawl": "stated", "commander": "stated"},
}

#: The opposing cast mix's columns a filter's kind reads (``counter_input()["mix"]``:
#: an opponent's mean casts by kind on their own turn t).
_MIX: dict[str, str] = {
    "creature": "mean_creature",
    "noncreature": "mean_noncreature",
    "permanent": "mean_instant_sorcery",
}


def _mix(turn: int, column: str) -> float:
    """One column of the opposing cast mix over its ``mean_any`` on turn ``turn``
    (its first and last rows held past it)."""
    rows = counter_input()["mix"]
    turns = sorted(int(key) for key in rows)
    row = rows[str(min(max(turn, turns[0]), turns[-1]))]
    return float(row[column]) / float(row["mean_any"])


def _types_share(types: tuple[str, ...], turn: int) -> float:
    """The share of the opposing cast mix of ONE of ``types``: the mix's creature
    column and its noncreature one, each split inside by what a deck plays
    (``card_kinds``): the mix is what was measured; the pool file only splits each
    of its two columns."""
    want = frozenset(types)

    def inside(*, creature: bool) -> float:
        def of(kind: frozenset[str]) -> bool:
            return (ck.CREATURE in kind) is creature

        every = ck.played(lambda kind, _mv: of(kind))
        return ck.played(lambda kind, _mv: of(kind) and bool(want & kind)) / every

    return _mix(turn, _MIX["creature"]) * inside(creature=True) + _mix(
        turn, _MIX["noncreature"]
    ) * inside(creature=False)


def hit_share(words: tuple[str, ...], board: Board, turn: int) -> float | None:
    """The share of an opponent's hand a revealed-hand filter admits on turn
    ``turn`` (G263 offer 1 (a)), ``None`` where it is not read: any card 1; a
    NONLAND card the board's stated nonland share (``Board.hand_land_share``); a
    nonland card of one kind more that share times the kind's share of the
    opposing cast mix (creature, noncreature, a permanent: not an instant or a
    sorcery; a mana value N or less); on limited ONE OF several core types, the
    mix split by what a deck plays (:func:`_types_share`). Two kinds at once, a kind
    that also admits lands, and an unread term are not read."""
    if "unread" in words:
        return None
    kinds = [word for word in words if word != "nonland"]
    if len(kinds) > 1:
        return None
    nonland = 1 - board.hand_land_share
    if not kinds:
        return nonland if words else 1.0
    kind = kinds[0]
    if kind.startswith(TAKES_TYPES):
        if not ck.stands(board):
            return None
        types = tuple(kind.removeprefix(TAKES_TYPES).split("|"))
        return nonland * _types_share(types, turn)
    if kind != "creature" and "nonland" not in words and not kind.startswith("mv>="):
        return None
    if kind.startswith("mv>="):
        # a floor admits no land (CR 202.3a): the rest of the nonland cards
        under = f"mean_mv_le{int(kind[len('mv>=') :]) - 1}"
        if under not in counter_input()["mix"]["1"]:
            return None
        return nonland * (1 - _mix(turn, under))
    if kind.startswith("mv<="):
        column = f"mean_mv_le{kind[len('mv<=') :]}"
        if column not in counter_input()["mix"]["1"]:
            return None
        return nonland * _mix(turn, column)
    share = _mix(turn, _MIX[kind])
    return nonland * (1 - share if kind == "permanent" else share)


class Lost(NamedTuple):
    """The cards one discard link takes over a game: ``theirs`` (an opponent's
    hand), ``yours`` (your own), never added."""

    theirs: float = 0.0
    yours: float = 0.0


def lost_links(card: dict) -> list[DrawLink]:
    """The card's ``discard`` links (``draws``: a card a hand loses that no gain of
    its player's carries)."""
    return [
        link
        for link in card_draw_links(card)
        if _comes(link) and link.route == "discard"
    ]


def family_links(card: dict) -> list[DrawLink]:
    """The links the card-draw family's parts count, in their built order: the
    gaining and selecting ones (:func:`counted_links`) and the discards
    (:func:`lost_links`)."""
    return [
        link
        for link in card_draw_links(card)
        if _comes(link)
        and (
            gains_cards(link)
            or selects_cards(link)
            or link.route == "discard"
            or theirs_alone(link)
        )
    ]


#: Quick pass: a discard the text counts, and an opponent's empty hand.
COUNTED_LOSS_ROW = "R2.1"
EMPTY_HAND_ROW = "R2.3"
#: "Each opponent who can't (sacrifice a creature) discards a card".
NO_CREATURE_ROW = "R2D.S1.w3"
SEVERAL_ROW = "R2.4"
#: The counts of a discard row R2.1 reads: half a hand, a whole hand, the colours of
#: mana spent.
HALF, WHOLE, SPENT = "DivideRounded", "HandSize", "ManaSpentToCast"


def _counted_loss(link: DrawLink) -> float | None:
    """Row R2.1: what a counted discard asks: a share of the hand (``half``: "discards
    half the cards in their hand"; ``whole``: "discards their hand") or, for the colours
    of mana spent, the row's stated two, under 0 so that it is told from a share.
    So are the creatures the card devoured, ONE for each time they count
    (``how_many.DEVOURED``; :func:`_taken` takes it at the chance that one is there).
    "Discard any number of cards" is ONE: each card buys one more of what follows
    ("up to that many target creatures", "twice for each card discarded this way"),
    which is counted for one. ``None`` for any other count."""
    if link.up_to and link.whose == "yours" and link.counts == WHOLE:
        return -1.0
    if link.up_to or link.declinable:
        return None
    if link.amount_at is not None and link.amount_at[0] == how_many.DEVOURED:
        return -float(link.amount_at[1])
    row = qp.row(COUNTED_LOSS_ROW)
    read = {HALF: row["half"], WHOLE: row["whole"], SPENT: -float(row["colours"])}
    return read.get(link.counts) if link.amount_kind == "counted" else None


def _arm_share_of(link: DrawLink) -> float | None:
    """How often a discard in an arm of a choice is the one made: the arm the
    condition gives at the one condition value, the other at the rest (:func:`outcomes.
    arm_value`, one figure for both); a discard its own success is asked about ("For
    each opponent who can't, you draw a card") always. ``None`` for an outcome with a
    die, a vote or a coin in it, and for a discard of yours. One its player may refuse
    ("each player may discard a card. Each player who doesn't loses 3 life") is made at
    the rest, as the life number reads the refusal at the value."""
    if not link.branch:
        return 1.0
    if len(link.branch) > 1 or link.branch[0].kind not in CONDITIONED:
        return None
    if link.whose == "yours":
        # your own discard in one arm of two: the gain beside it carries the other
        return None
    branch = link.branch[0]
    value = float(_figure("condition", "value"))
    if branch.kind == "if_not" and branch.arm != "taken":
        # what the condition asks about: a discard it could refuse is made as often as
        # "each player who doesn't" is not charged
        return 1 - value if link.optional else 1.0
    return value if branch.arm == "taken" else 1 - value


def _made_good(card: dict, link: DrawLink) -> bool:
    """Whether the whole hand ``link`` discards is made good by the same instruction
    ("discards all the cards in their hand, then seeks that many"): no card is lost, as
    a wheel's reads nothing of an opponent's."""
    return link.counts == WHOLE and any(
        SEEKS_AS_MANY in other.unpriced
        and (other.unit, other.option) == (link.unit, link.option)
        for other in card_draw_links(card)
    )


def lost_word(card: dict, link: DrawLink, board: Board) -> str:
    """Why a discard link counts 0, ``""`` where it is sized."""
    if _made_good(card, link):
        return MADE_GOOD
    if link.amount is None and _counted_loss(link) is None:
        return X_OR_COUNTED
    offered = rare_conditions.their_answer(link, "card") is not None
    unread = link.avoided or _arm_share_of(link) is None
    if unread and not link.their_board_empty and not offered:
        return AN_OUTCOME
    if link.owner_plays:
        return OWNER_MAY_PLAY
    if link.takes and takes_share(link.takes) is None:
        return UNREAD_FILTER
    if having.other_arm(link.or_pays, 1) == 1:
        return PAID_OTHERWISE
    if link.whose in ("controller_of", "either") and not link.one_player:
        return UNREAD_PLAYER
    if link.whose == "each" and link.delivery == "triggered:phase":
        return EVERY_PLAYERS_STEP
    if link.chooser:
        if link.amount != 1:
            return SEVERAL_CHOSEN
        if hit_share(link.takes_filter, board, 1) is None:
            return UNREAD_FILTER
    return ""


def _players(link: DrawLink, board: Board) -> tuple[float, float]:
    """(opponents whose hands lose cards, whether yours does) per use."""
    if link.whose == "yours":
        return 0.0, 1.0
    theirs = 1.0 if link.one_player else float(board.opponents)
    return theirs, 1.0 if link.whose == "each" else 0.0


def _taken(link: DrawLink, hand: float, board: Board, turn: int) -> float:
    """The cards one use takes from a hand of ``hand`` cards (module notes)."""
    if link.chooser:
        share = hit_share(link.takes_filter, board, turn) or 0.0
        return 1 - (1 - share) ** hand
    if link.takes:
        # a card of a kind from your own hand: one, where the hand holds it
        return in_your_hand(link.takes, turn, link.delivery)
    if link.amount is None:
        part = _counted_loss(link) or 0.0
        if link.amount_at is not None and link.amount_at[0] == how_many.DEVOURED:
            part *= how_many.one_to_devour(board, turn)
        return qp.factor(qp.row(COUNTED_LOSS_ROW)) * (
            part * hand if part > 0 else min(-part, hand)
        )
    return min(float(link.amount or 0), hand)


def _given_profile(
    link: DrawLink, card: dict, board: Board
) -> tuple[tuple[int, float], ...]:
    """When a discard link is used over a game, ``(turn, uses)``
    (``life_impact.counted_uses`` on ``life_impact.reading``, offer 8); a discard that
    is the ``spends`` supply of another link of the same ability (Party Thrasher's
    "you may discard a card. If you do, exile the top two cards": the play's
    cost) is used no more often than THAT link is (:func:`_use_profile`, the
    play's own profile: its supply and its hold cap it), never more cards given
    up than uses of what they pay for (G293.5)."""
    # when it is used asks nothing of how many cards it takes (row R2.1's count)
    timed = replace(link, amount=link.amount or 1, amount_kind="fixed")
    read = reading(cast("LifeLink", timed), card, board)
    own = counted_uses(read, card, board)
    paid = [
        other
        for other in card_draw_links(card)
        if other.route != "discard"
        and other.unit == link.unit
        and any(kind == "discard" for kind, _each in other.spends)
    ]
    if not paid:
        return own
    # (both read the one count of their line, where it has one)
    bought = own_counts.on(card, paid[0], board)
    cap = dict(_use_profile(bought, card, board))
    held = rare_conditions.a_card_to_discard(bought) or 1.0
    return tuple((turn, min(count, cap.get(turn, 0.0) * held)) for turn, count in own)


def is_price(link: DrawLink) -> bool:
    """Whether a discard link is what an ability's own cost takes (CR 602.1a)."""
    at = (link.route, link.discard_when, link.delivery)
    return at == ("discard", "cost", "activated")


def price_only(card: dict, link: DrawLink, board: Board) -> bool:
    """Whether a discard link's only figure is a price: an optional discard of
    yours ("you may discard a card. If you do …") with no part of an opponent's,
    which pays for an effect this number does not read (G293.4): the coverage row
    does not count its unit by itself (:data:`PRICE_ONLY`). A discard you must
    make (a drawback) covers its unit, and so does a card exiled for another ability
    of the card (:attr:`DrawLink.whole_line`): nothing of its own line is unread."""
    if link.whole_line or not link.declinable or lost_word(card, link, board):
        return False
    got = link_lost(card, link, board)
    return got.yours > 0 and not got.theirs


#: The share of the uses of a discard you choose to make, or of an ability's cost, that
#: what it pays for counts: (link, its own uses) -> share (``paid.share``, handed in by
#: the registry).
Paid = Callable[[DrawLink, float], float]


def link_lost(
    card: dict,
    link: DrawLink,
    board: Board,
    *,
    note: Note = None,
    paid: Paid | None = None,
) -> Lost:
    """The cards ``link`` takes over a game on ``board``, per seen copy (module
    notes): 0 where :func:`lost_word` names why; ``paid``: :data:`Paid`. A condition a
    gate answers cuts the uses and is not asked for a second time at the one value."""
    link = own_counts.on(card, gates.on(link, card), board)
    if lost_word(card, link, board):
        return Lost()
    _note(note, LOST_READING)
    theirs, yours = _players(link, board)
    profile = _given_profile(link, card, board)
    if link.their_board_empty:
        empty = own_counts.cast_on_no_creature(card) if board.own_counts else None
        f = qp.factor(qp.row(NO_CREATURE_ROW))
        profile = tuple(
            (
                turn,
                count * f * (1 - board.at_least("theirs", 1, turn))
                if empty is None
                else count * empty,
            )
            for turn, count in profile
        )
    share = delivered_share(
        replace(link, branch=(), conditional=link.conditional and not link.branch),
        note=note,
    ) * (1.0 if link.their_board_empty else _arm_share_of(link) or 0.0)
    if link.chooser and link.takes_filter:
        _note(note, LAND_SHARE)
        if any(word != "nonland" for word in link.takes_filter):
            _note(note, CAST_MIX)
    if theirs:
        _note(note, OPPOSING_HAND)
    lost_theirs = sum(
        count * _taken(link, board.on_turn(board.their_hand, turn), board, turn)
        for turn, count in profile
    )
    lost_yours = sum(
        count
        * _taken(link, _hand_at(turn), board, turn)
        * (1 - having.other_arm(link.or_pays, turn))
        for turn, count in profile
    )
    if yours and paid is not None and (link.declinable or is_price(link)):
        # a card given up for what an "if you do" waits on, or as an ability's cost: one
        # use, one payment
        used = sum(n for _t, n in profile)
        if link.takes:
            # its own reading asks whether the hand holds such a card, which is what the
            # line waits on: no second chance ("an artifact or creature card")
            lost_yours = min(lost_yours, paid(link, used) * used * (link.amount or 1))
        else:
            lost_yours *= paid(link, used)
    elif yours and is_price(link):
        lost_yours *= _as_often_as_it_returns(card, link, board, profile)
    if link.until_leaves:
        # back in the hand when the card leaves (Deep-Cavern Bat)
        share *= withheld(card, board)
    return Lost(theirs * lost_theirs * share, yours * lost_yours * share)


def exiled_with_it(card: dict, board: Board) -> float | None:
    """The chance that a copy that came exiled a card of your hand with its own ability
    (Chrome Mox, Ugin's Labyrinth): how often the hand holds one of the kind when it
    may; ``None`` for a card with no such exile."""
    own = [link for link in lost_links(card) if link.whole_line]
    if not own:
        return None
    met = sum(link_lost(card, link, board).yours for link in own)
    whole = sum(link_lost(card, replace(link, takes=()), board).yours for link in own)
    return met / whole if whole else 0.0


def _as_often_as_it_returns(
    card: dict, link: DrawLink, board: Board, profile: Sequence[tuple[int, float]]
) -> float:
    """The share of an ability's uses whose price is paid where what it buys is the
    card's own return ("Discard two cards: Return this card from your graveyard to the
    battlefield"): as often as it returns (``arriving_bodies``), 1 for any other."""
    from mtg_utils._analysis.links.arriving_bodies import link_arrived
    from mtg_utils._analysis.links.enters import card_enter_links

    back = [
        link_arrived(one, card, board).events.yours
        for one in card_enter_links(card)
        if one.unit == link.unit and one.from_zone == "graveyard"
    ]
    uses_ = sum(n for _turn, n in profile)
    return min(1.0, max(back) / uses_) if back and uses_ else 1.0


@dataclass(frozen=True)
class CardsLost:
    """A card's discards over a game on one board, per seen copy: two parts in
    cards, never added (module notes); ``words`` the stated choices of the sized
    links, ``left`` the words of the links counted 0."""

    theirs: float = 0.0
    yours: float = 0.0
    words: tuple[str, ...] = ()
    left: tuple[str, ...] = ()


def _arms_added(read: list[tuple[DrawLink, Lost]]) -> list[tuple[DrawLink, Lost]]:
    """``read`` with the arms of one outcome added on its first link (each is
    worth its own arm's share, and one of them is made)."""
    out: list[tuple[DrawLink, Lost]] = []
    at: dict[object, int] = {}
    for link, got in read:
        group = link.branch[0].group if link.branch else None
        if group is None or group not in at:
            if group is not None:
                at[group] = len(out)
            out.append((link, got))
            continue
        first, had = out[at[group]]
        added = Lost(had.theirs + got.theirs, had.yours + got.yours)
        out[at[group]] = (first, added)
    return out


def cards_lost(card: dict, board: Board, *, paid: Paid | None = None) -> CardsLost:
    """``card``'s cards an opponent's hand loses and cards of your own hand given
    up over a game on ``board`` (:class:`CardsLost`): each part's links summed as
    the other numbers sum them (``impact.sum_by_ability``: separate abilities
    added, the best within one)."""
    read = [
        (link, link_lost(card, link, board, paid=paid)) for link in lost_links(card)
    ]
    read = _arms_added(read)
    theirs = sum_by_ability(
        own_counts.counted_apart(
            card, [(got.theirs, link) for link, got in read if got.theirs], board
        ),
        event_rate=board.event_rate,
    )
    yours = sum_by_ability(
        own_counts.counted_apart(
            card, [(got.yours, link) for link, got in read if got.yours], board
        ),
        event_rate=board.event_rate,
    )
    words: list[str] = []
    for link, got in read:
        if got.theirs and (link.whose in ("chosen", "either")):
            words.append(TARGET_PLAYER)
        if got.theirs and link.verb == "ChangeZone" and link.chooser:
            words.append(EXILED_UNTIL if link.until_leaves else EXILED)
    left = [lost_word(card, link, board) for link, _got in read]
    return CardsLost(
        theirs,
        yours,
        tuple(dict.fromkeys(words)),
        tuple(dict.fromkeys(word for word in left if word)),
    )
