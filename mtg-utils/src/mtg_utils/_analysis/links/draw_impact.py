"""The card-draw number: the cards a card is expected to gain its controller.

Over a game, that is. A card link (``links.draws``) says how a card's text puts
cards at a player's disposal. This turns a link's facts into a count, the
sister of the mana number (``links.mana_impact``) and built on the same
machinery: a :class:`~links.impact.Board` for what a game looks like, its
arrival and stays (``impact.use_turns``, ``impact.paced``), the shared summing
rule (``impact.sum_by_ability``). Every input number is read from the data file
``data/draws.json`` (E37, written by ``~/mtg/tuner-work/cause-graph/impact/
e37_draw_inputs.py``) or from the ``Board``; this module holds none of its own.

The owner's rulings of 2026-12-01 and 2026-12-02 (ADR-0070, the amendments on
the card family) it implements:

* cards GAINED, not netting the card itself: what a use puts into your hand or
  makes playable, less the cards of your hand the same use takes (discards,
  put-backs, a wheel's hand); a sacrifice or life paid takes nothing (rulings
  1, 7);
* yours only (``labels.gains_cards`` / ``selects_cards``: you, every player,
  or a player you pick); another player's gain is a fact (ruling 2);
* a card seen or swapped beyond what is kept (``DrawLink.filters``) at the
  stated quarter (ruling 3);
* a Clue's crack a card, at its own measured cracking table composed with the
  board's game length; Blood and Map on the Clue's table, carried, each crack
  by its token's rule: a Blood a card drawn and one discarded (a filtered
  card), a Map an explore (ruling 4);
* a play from outside the hand by its window, stated (ruling 5); a tutor to
  hand and a return to hand gained, a tutor to the top selection only (6);
* abilities that each spend the card (cycling against casting) are
  alternatives, by the shared summing rule (ruling 8);
* one flat measured share of a cast-delivered link's amount; a conditional
  link its condition's value in place of it, never times it; a use-delivered
  link the measured cards per use; a cycling card its measured cycled share by
  route; a cast trigger its group's measured rate, the arrival turn at its
  own; an activated ability the one use-rate table (``Board.use_rate``).

The conservative rule (Dan's decision, 2026-11-29) as the other numbers read
it: a link counts each turn the card is out only where its ``unpriced`` is
empty and the board reads what its trigger watches; anything else counts once,
in the share of games that reach its turn, and :func:`held_back` says which
test failed. Plan E35's R6 (``draws.json``'s ``not_in_this_file``) adds the
card family's own: a trigger the measurements left thin (another event than a
step, the card's own combat, a land of yours, a creature of yours leaving, a
player drawing or your own cast) and an optional trigger count once. Nothing
reads this number yet: the ``card_draw`` role, its row and its search are
unchanged.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from typing import Any, NamedTuple

from mtg_utils._analysis.costs import X_COST_VALUE
from mtg_utils._analysis.links.draws import Branch, DrawLink, card_draw_links
from mtg_utils._analysis.links.impact import (
    Board,
    Stays,
    at_chapter,
    leave_turns,
    own_turn_step,
    paced,
    printed_value,
    stays_as,
    sum_by_ability,
    transformed_once,
    use_turns,
)
from mtg_utils._analysis.links.labels import gains_cards, selects_cards
from mtg_utils._analysis.links.mana_impact import UNCOUNTED, rules_rate
from mtg_utils.card_classify import is_land


@cache
def inputs() -> Mapping[str, Any]:
    """The card-draw number's inputs: ``data/draws.json``'s entries (E37), each
    with its ``status``, ``per``, ``population``, ``source`` and per-board
    flags; a number reads only the figures marked ``reads: true``."""
    path = files("mtg_utils").joinpath("data/draws.json")
    return json.loads(path.read_text(encoding="utf-8"))["entries"]


def _figure(*path: str) -> Any:  # noqa: ANN401 — a JSON leaf: a number, a table
    """One figure of :func:`inputs` by its keys."""
    node: Any = inputs()
    for key in path:
        node = node[key]
    return node


def input_status(name: str, board: Board, link: DrawLink | None = None) -> str:
    """How an input stands on ``board``: ``measured``, ``carried``,
    ``stated`` or ``provisional``, from the file (the nearest ``boards`` flag
    along its keys, a ``carried`` or ``stated`` status below it kept), or
    the stated values this module reads from elsewhere (``Board``'s
    :attr:`~links.impact.Board.spare_mana`, the shared X and an uncounted
    amount). With ``link``, an input the file measured is ``carried`` for a
    link outside the population it was measured on (:func:`_measured_on`)."""
    if name in _ELSEWHERE:
        return _ELSEWHERE[name]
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
    ``name`` on, as each entry words it: ``cast_delivered`` its four groups
    (unconditional, mandatory, fixed-amount draws of yours a spell or an enters
    trigger delivers, an enters trigger's of one card; every other route is
    its ``carried_on_limited``); ``ability.cards_per_use`` activated abilities
    with no {T}, a mana cost and an amount of one on the battlefield (its
    ``carried_to``: {T} abilities, triggers, other kinds and amounts);
    ``cast_trigger`` its measured card-sets (``applies_to``: "a link outside
    them reads its class's value, carried"); ``cycling`` a nonland card's
    cycling of {2} (``other_costs``: the route's {2} value, carried). Any
    other input: yes."""
    head, _, rest = name.partition("/")
    if head == "cast_delivered":
        enters = link.delivery == "triggered:enters" and link.amount == 1
        return (
            link.route == "draw"
            and link.verb == "Draw"
            and link.whose == "yours"
            and link.amount_kind == "fixed"
            and not (link.conditional or link.optional or link.opponent_decides)
            and link.discards == 0
            and link.returned == 0
            and not link.hand
            and (link.delivery == "spell" or enters)
        )
    if head == "ability.cards_per_use":
        return (
            link.delivery == "activated"
            and not link.tap
            and link.mana_in > 0
            and link.amount == 1
            and not link.conditional
            and not link.from_hand
        )
    if head == "cast_trigger":
        cards = _figure("cast_trigger", rest, "cards")
        names = {str(card).rpartition(" (")[0] for card in cards}
        return link.card in names or any(n.split(" // ")[0] == link.card for n in names)
    if head == "cycling" and rest != "lands":
        # the entry's key names the cost it was measured on ("plain_2": {2})
        _route, _, mana = rest.rpartition("_")
        return mana.isdigit() and link.mana_in == int(mana)
    return True


#: The inputs read from outside the file, each stated: an X in a cost
#: (``costs.X_COST_VALUE``, Dan's decision, 2026-11-29), an amount counted off
#: what no board carries (``mana_impact.UNCOUNTED``), the share of your mana an
#: ability with no measured use rate takes (``Board.spare_mana``), and the
#: smaller of exclusive outcomes no chance is read for (a vote, nothing
#: measuring votes; a die with a modifier, more than one die or flip: the
#: owner's ruling R13 of 2026-12-02 for the vote, the conservative reading for
#: the rest).
_ELSEWHERE: dict[str, str] = {
    "X_COST_VALUE": "stated",
    "UNCOUNTED": "stated",
    "Board.spare_mana": "stated",
    "the smaller outcome": "stated",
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
    (``crack.map``: the deck's remaining land share, CR 701.44a: "If a land
    card is revealed this way, that player puts that card into their hand").
    With none, an explore's land is not read: the revealed card counts as one
    filtered card."""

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


def counted_links(
    card: dict, *, accepts: Callable[[DrawLink], bool] | None = None
) -> list[DrawLink]:
    """The card's links the number counts: in the gaining or the selecting
    label (``labels.gains_cards``, ``labels.selects_cards``: yours, every
    player's, or a player you pick); with ``accepts``, only those it admits."""
    return [
        link
        for link in card_draw_links(card)
        if (gains_cards(link) or selects_cards(link))
        and (accepts is None or accepts(link))
    ]


# ── what one use is worth ───────────────────────────────────────────────────


@cache
def _hand_rows() -> tuple[int, int]:
    """The first and last own turn ``hand_by_turn``'s table holds."""
    turns = [int(key) for key in _figure("hand_by_turn", "table")]
    return min(turns), max(turns)


def _hand_at(turn: int) -> float:
    """The cards in your hand at the start of your own turn ``turn`` after the
    natural draw (``hand_by_turn``, the table's last row held past it)."""
    first, last = _hand_rows()
    row = _figure("hand_by_turn", "table", str(min(max(turn, first), last)))
    return float(row["start_after_draw"])


def _given_up(link: DrawLink, turn: int, note: Note) -> float:
    """The hand a wheel gives up (``wheel``: the hand at the start of its turn
    after the natural draw, less the wheel itself where it is a spell cast
    from that hand)."""
    _note(note, "wheel")
    _note(note, "hand_by_turn")
    own = 1.0 if link.cast else 0.0
    return max(0.0, _hand_at(turn) - own)


def _amount(link: DrawLink, turn: int, note: Note) -> float:
    """The cards one use names: its fixed number (the most, for "up to"); an
    X at the shared stated X; a count of what a wheel discarded as the hand
    given up; any other count at the stated :data:`~mana_impact.UNCOUNTED`."""
    if link.amount is not None:
        return float(link.amount)
    if link.amount_kind == "x":
        _note(note, "X_COST_VALUE")
        return X_COST_VALUE
    if link.per_discarded and link.hand:
        return _given_up(link, turn, note)
    _note(note, "UNCOUNTED")
    return UNCOUNTED


def _window_share(link: DrawLink, note: Note) -> float:
    """The share of a play from outside the hand that is played (the owner's
    ruling 5, stated): until the end of your next turn, with no end or cast
    free the longer window's; this turn only, and every other window, the
    shorter's (the rulings name no other: read as the shorter, listed)."""
    if link.free or link.window in ("next_turn", "none"):
        _note(note, "stated/impulse_until_end_of_next_turn")
        return _figure("stated", "impulse_until_end_of_next_turn", "value")
    _note(note, "stated/impulse_this_turn")
    return _figure("stated", "impulse_this_turn", "value")


def _explore(deck: DrawDeck | None) -> Cards:
    """One explore (CR 701.44a): a land revealed to the hand at the deck's land
    share, the rest a filtered card (``crack.map``); with no deck, one
    filtered card."""
    share = deck.land_share if deck is not None else 0.0
    return Cards(gained=share, filtered=1.0 - share)


#: The crack of each token the card family makes, by the token's rule
#: (``crack.*``): a Clue draws a card (CR 111.10f), a Blood discards one and
#: draws one (111.10g), a Map's creature explores (111.10s).
def _crack(token: str, deck: DrawDeck | None, note: Note) -> Cards:
    _note(note, f"crack.{token.lower()}")
    if token == "Blood":
        # drawn and discarded: no card gained, the discard a filtered card
        # (the owner's ruling 3: a loot of 1 filters 1)
        discarded = float(_figure("crack.blood", "discarded"))
        return Cards(
            gained=float(_figure("crack.blood", "drawn")),
            taken=discarded,
            filtered=discarded,
        )
    if token == "Map":
        return _explore(deck)
    return Cards(gained=float(_figure("crack.clue", "value")))


def clue_cracks(made_on: int, board: Board, *, opponents_half: bool = False) -> float:
    """The cracks a Clue made on your own turn ``made_on`` (or on the
    opponent's turn after it) is expected to see over the rest of the game:
    the measured table (``clue.ST``) composed with the board's own reaches as
    ``clue.composition`` words it, a made turn or round past the table read
    at its last row (``clue.fallback``)."""
    st = _figure("clue", "ST")
    half = "opp" if opponents_half else "own"
    made = st["made_turn_share"][half]
    keys = sorted(int(key) for key in made)
    row = made[str(min(max(made_on, keys[0]), keys[-1]))]

    def reach(turn: int) -> float:
        return board.reaches[turn] if 0 <= turn < len(board.reaches) else 0.0

    if reach(made_on) <= 0:
        return 0.0
    # a Clue made on the opponent's half: its game reaches your next turn
    # (stated in ``clue.composition``)
    kept = 1.0 if opponents_half else reach(made_on + 1) / reach(made_on)
    cracks = kept * row["completes"] + (1 - kept) * row["ends"]
    out = kept * (1 - row["completes"] - row["dep_completes"])
    rounds = st["round_rate"]
    last = int(st["last_round"])
    turn = made_on + 1
    while out > 0 and reach(turn) > 0:
        rate = rounds[str(min(turn, last))]
        goes_on = reach(turn + 1) / reach(turn)
        cracks += out * (goes_on * rate["completes"] + (1 - goes_on) * rate["ends"])
        out *= goes_on * (1 - rate["completes"] - rate["leaves_unused"])
        turn += 1
    return cracks


def _opponents_turns(link: DrawLink, board: Board) -> float:
    """The share of a link's uses that fall on an opponent's turn, where its
    facts say so: a trigger on an opponent drawing or at a step of an
    opponent's turn (all of them), on every player's (theirs of the round);
    else none (an activated ability is taken as used on your own turn)."""
    each = board.opponents / (board.opponents + 1)
    if link.rated_by == "draws:opponents" or (link.step and link.turns == "opponents"):
        return 1.0
    if link.whose != "each" and (
        link.rated_by == "draws:each" or (link.step and link.turns == "each")
    ):
        return each
    return 0.0


def link_cards(
    link: DrawLink,
    board: Board,
    turn: int = 1,
    *,
    deck: DrawDeck | None = None,
    note: Note = None,
) -> Cards:
    """The cards one use of ``link`` on your own turn ``turn`` moves, before
    the share of uses that deliver them (:func:`delivered_share`): by route,
    a draw or a move to hand its amount; an explore by :class:`DrawDeck`; a
    play its amount at its window's stated share, a play off the top of the
    library the stated cards a turn; a Clue, Blood or Map token each made at
    its expected cracks (:func:`clue_cracks`) times its crack (``crack.*``);
    a selection its filtered cards only. Cards the same use takes from your
    hand, and those it filters, beside them."""
    filtered = float(link.filters or 0)
    taken = 0.0
    if link.discards:
        taken += float(link.discards)
    elif link.discards is None:
        # a counted discard ("discard any number of cards"): as many as the
        # use counts (a wheel's hand), else the stated uncounted amount
        _note(note, "UNCOUNTED")
        taken += UNCOUNTED
    if link.returned:
        taken += float(link.returned)
    if link.hand and not link.discarded_later:
        taken += _given_up(link, turn, note)
    if link.route == "select":
        return Cards(taken=taken, filtered=filtered)
    if link.route == "token":
        made = _amount(link, turn, note)
        _note(note, "clue" if link.verb == "Clue" else "clue_rate_carried_to")
        late = _opponents_turns(link, board)
        cracks = sum(
            share * clue_cracks(turn, board, opponents_half=half)
            for half, share in ((False, 1 - late), (True, late))
            if share
        )
        return _crack(link.verb, deck, note).times(made * cracks) + Cards(
            taken=taken, filtered=filtered
        )
    if link.verb in ("Explore", "ExploreAll"):
        return _explore(deck).times(_amount(link, turn, note)) + Cards(
            taken=taken, filtered=filtered
        )
    if _off_the_top(link):
        # "you may play lands and cast spells from the top of your library"
        _note(note, "stated/play_off_the_top")
        gained = float(_figure("stated", "play_off_the_top", "value"))
    elif link.route == "play":
        gained = _amount(link, turn, note) * _window_share(link, note)
    else:
        gained = _amount(link, turn, note)
    if link.discarded_later:
        # the hand drawn is discarded at the next end step (Memory Jar): this
        # turn's cards only, read as an impulse this turn (the hand set aside
        # comes back)
        _note(note, "stated/impulse_this_turn")
        gained *= _figure("stated", "impulse_this_turn", "value")
    return Cards(gained=gained, taken=taken, filtered=filtered)


def _off_the_top(link: DrawLink) -> bool:
    """Whether a link is a static play off the top of your library ("you may
    play lands and cast spells from the top of your library" — Future Sight),
    read at the stated cards a turn in play."""
    return (
        link.route == "play"
        and link.delivery == "static"
        and link.from_zone == "Library"
    )


def _taken(link: DrawLink) -> Branch | None:
    """The innermost "instead" or "otherwise" whose arm its condition gives
    (``taken``) the link sits in, else ``None``."""
    for branch in reversed(link.branch):
        if branch.kind in _CONDITIONED and branch.arm == "taken":
            return branch
    return None


#: The exclusive outcomes a condition picks between (``draws.Branch.kind``).
_CONDITIONED: frozenset[str] = frozenset({"instead", "otherwise", "if_not"})


def _weighed(link: DrawLink, branch: Branch) -> bool:
    """Whether a link in the arm of a conditioned outcome its condition does
    not give (``rest``) is weighed by the rest of the condition's value: yes,
    save in an "if you don't" a link that already reads the doing it asks
    about at its own value (an optional link, one another player decides, a
    play at its window's share: Bane, Lord of Darkness's "target opponent may
    have you draw a card. If they don't, …") — counted at that value, not
    weighed twice — and a dig's keep (:func:`_found_dig`)."""
    if branch.kind != "if_not":
        return True
    return not (
        link.optional
        or link.opponent_decides
        or link.route == "play"
        or _found_dig(link)
    )


def _found_dig(link: DrawLink) -> bool:
    """Whether a link is a dig's keep to a hand (a ``Dig`` with the cards it
    looked at, typed or not: Contagious Vorrac's "look at the top four …
    You may reveal a land card from among them and put it into your hand"),
    read as found, as every typed dig is read (the owner's ruling of
    2026-12-02, fix G): an "if you don't" asking about it then gives
    nothing; a typed dig's hit rate from the deck is the next slice's."""
    return link.route == "to_hand" and link.verb == "Dig" and link.looked is not None


def _condition_key(branch: Branch) -> str:
    """The condition value an "instead" or "otherwise" reads: ``own`` where its
    condition is its controller's own, ``other`` otherwise."""
    return "own" if branch.own else "other"


def delivered_share(link: DrawLink, board: Board, *, note: Note = None) -> float:
    """The share of a use's cards that are delivered: a conditional link (or
    one another player can stop) its condition's value IN PLACE OF the rest,
    never times it — ``condition.own`` where its condition is the
    controller's own to choose (``DrawLink.own_condition``), ``condition.other``
    otherwise, an optional one ``condition.may``; the arm an "instead" or an
    "otherwise" condition gives (``DrawLink.branch``) that condition's value
    the same way, its other arm weighed by the rest (:func:`_by_unit`; the
    owner's ruling R13 of 2026-12-02); a link a cast delivers (the spell, the
    card's own entering or casting) the one flat ``cast_delivered`` share;
    any other the measured cards per use (``ability.cards_per_use``), the
    opponent's figure for the uses on an opponent's turn."""
    taken = _taken(link)
    if taken is not None and not link.opponent_decides:
        which = _condition_key(taken)
        _note(note, f"condition/{which}")
        return float(_figure("condition", which, "value"))
    if link.conditional or link.opponent_decides:
        which = "own" if link.own_condition and not link.opponent_decides else "other"
        _note(note, f"condition/{which}")
        return float(_figure("condition", which, "value"))
    if link.optional:
        _note(note, "condition/may")
        return float(_figure("condition", "may", "value"))
    if _cast_delivered(link):
        _note(note, "cast_delivered")
        return float(_figure("cast_delivered", "value"))
    _note(note, "ability.cards_per_use")
    late = _opponents_turns(link, board)
    own = float(_figure("ability.cards_per_use", "own", "value"))
    theirs = float(_figure("ability.cards_per_use", "opp", "value"))
    return (1 - late) * own + late * theirs


def _cast_delivered(link: DrawLink) -> bool:
    """Whether a cast delivers the link: the spell's own (and a delayed trigger
    it sets up), cascade's (``DrawLink.cast``), or a trigger at the card's own
    moment of entering or being cast that does not repeat."""
    return link.cast or (
        link.own_moment
        and link.delivery.startswith("triggered")
        and not link.repeatable
    )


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
    on each opponent's one an opponent; where the active player gains ("that
    player draws" — whose ``each``), only your own turn's is yours."""
    if link.whose == "each":
        # the active player gains: yours only on your own turn
        return 0.0 if link.turns == "opponents" else 1.0
    return {"each": board.opponents + 1.0, "opponents": float(board.opponents)}.get(
        link.turns, 1.0
    )


def _own_step(link: DrawLink) -> str:
    """The step a trigger waits for on your own turns (``impact.own_turn_
    step``), and the step of one on every player's turn where only the active
    player gains (:func:`_step_rate`: yours on your own turn only, so the cast
    turn's passed step is no use, as ``impact.PASSED_STEPS`` reads for the
    other numbers — Howling Mine)."""
    if link.turns == "each" and link.whose == "each":
        return link.step
    return own_turn_step(link)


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
    rules' (:func:`_step_rate`), a trigger on your own cast its group's
    measured rate (``cast_trigger.broad`` / ``.narrow``) and on the turn the
    card arrives that group's arrival rate, an activated ability the one
    measured use-rate table (``Board.use_rate``; the share of your mana,
    stated, where the table has no kind for it: an X), a trigger the card's
    own combat, a land of yours, a creature of yours leaving or a player
    drawing sets off as the other numbers rate it. A link on a face the card
    reaches by transforming counts once, a turn later; one on the card's own
    leaving on the turn it leaves (``impact.leave_turns``); a Saga's chapter
    on its chapter's turn (``impact.at_chapter``, the removal number's)."""
    if link.back_face:
        return transformed_once(mana_value, board)
    if link.own_death:
        token = link.delivery.startswith("granted:")
        return leave_turns(
            mana_value, board, "creature" if token else stays, token=token
        )
    repeatable = link.repeatable and not held_back(link, board)
    start = mana_value if link.hosted is None else max(mana_value, link.hosted)
    activated = link.delivery in ("activated", "loyalty")
    rate: float | None = None
    arrival: float | None = None
    if link.combat:
        rate = board.combat_rate(link.combat)
    elif link.rated_by:
        rate = rules_rate(link, board)
    elif link.spells and repeatable:
        _note(note, f"cast_trigger/{link.spells}")
        group = _figure("cast_trigger", link.spells)
        rate = float(group["uses_per_turn_out"]["value"])
        arrival = float(group["uses_arrival_round"]["value"])
    if repeatable and activated and not link.use_kind and link.loyalty is None:
        _note(note, "Board.spare_mana")
    profile = use_turns(
        link.delivery,
        start,
        board,
        repeatable=repeatable,
        mana=max(0, link.mana_in - link.x) if activated else None,
        loyalty=link.loyalty if link.delivery == "loyalty" else None,
        loyalty_wait=link.loyalty_wait,
        x=link.x if activated else 0,
        attacked=link.attacked,
        rate=rate,
        stays=stays,
        wait=int(link.sick),
        step=_own_step(link),
        landfall=link.landfall,
        event=link.rate_event,
        use_kind=link.use_kind,
        arrival_rate=arrival,
    )
    if repeatable and link.delivery == "triggered:phase":
        each = _step_rate(link, board)
        profile = tuple((turn, count * each) for turn, count in profile)
    profile = at_chapter(profile, link.chapter)
    total = sum(count for _turn, count in profile)
    if total <= 0:
        return ()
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


def _cycling_of(link: DrawLink, card: dict) -> DrawLink | None:
    """The cycling a link is or rides on: the link itself where it is the
    card's cycling, the card's cycling link for a trigger on cycling the card
    itself ("When you cycle Krosan Tusker"), else ``None``."""
    if link.cycling:
        return link
    if link.delivery == "triggered:cycled" and link.own_moment:
        return next((one for one in card_draw_links(card) if one.cycling), None)
    return None


def _cycled_share(cycling: DrawLink, card: dict, note: Note) -> float:
    """A cycling card's cycled share by the route of its cycling keyword
    (``cycling``, measured on {2}; every other cost reads its route's,
    carried): plain cycling's draw (CR 702.29a), typecycling's search (CR
    702.29e: "basic landcycling" among them), a land with cycling its own."""
    entry = (
        "lands"
        if is_land(card)
        else "plain_2"
        if cycling.route == "draw"
        else "landcycling_2"
    )
    _note(note, f"cycling/{entry}")
    return float(_figure("cycling", entry, "cycled"))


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
    a static play off the top of the library none: its stated cards a turn
    are what it plays) and, for a cost that discards a second copy of the
    card, how often a game sees one. A cycling link: one card at the card's
    measured cycled share a seen copy (``cycling``), and a trigger on cycling
    the card as often, by its cycling keyword's route. A link in an outcome
    of exclusive ones is weighed against the others in :func:`_by_unit`."""
    for branch in link.branch:
        if branch.kind in _CONDITIONED and branch.arm != "taken":
            if _weighed(link, branch):
                _note(note, f"condition/{_condition_key(branch)}")
        elif (
            branch.kind not in _CONDITIONED
            and branch.kind != "labels"
            and branch.share is None
        ):
            _note(note, "the smaller outcome")
    cycling = _cycling_of(link, card)
    if cycling is not None:
        share = _cycled_share(cycling, card, note)
        if link.cycling:
            return Cards(gained=share)
        return link_cards(link, board, deck=deck, note=note).times(
            share * delivered_share(link, board, note=note)
        )
    profile = uses(link, printed_value(card), board, stays_as(card), note=note)
    total = Cards()
    for turn, count in profile:
        total += link_cards(link, board, turn, deck=deck, note=note).times(count)
    chance = board.second_copy() if link.needs_copy else 1.0
    delivered = 1.0 if _off_the_top(link) else delivered_share(link, board, note=note)
    return total.times(chance * delivered)


def _by_unit(scored: list[tuple[float, DrawLink]]) -> list[tuple[float, DrawLink]]:
    """Links of one ability unit added (Opt's scry and its draw are one use),
    exclusive outcomes weighed (:func:`_expected`), the best of its modes
    (modes chosen at random are outcomes, weighed); each unit then a link the
    shared summing rule takes (the E36 plan check's change 8: attribute by
    unit, not by ``ability``, which merges a card's {T} abilities)."""
    units: dict[str, dict[int | None, list[tuple[float, DrawLink]]]] = {}
    for got, link in scored:
        random = any(branch.kind == "random" for branch in link.branch)
        units.setdefault(link.unit or link.ability, {}).setdefault(
            None if random else link.mode, []
        ).append((got, link))
    return [
        max(
            ((_expected(pairs), pairs[0][1]) for pairs in modes.values()),
            key=lambda pair: pair[0],
        )
        for modes in units.values()
    ]


def _expected(pairs: list[tuple[float, DrawLink]], depth: int = 0) -> float:
    """The worth of links that resolve together, their exclusive outcomes
    (``DrawLink.branch``, outermost first) weighed by chance, never added (the
    owner's ruling R13 of 2026-12-02): links in no outcome at this depth
    added; each group of outcomes by :func:`_outcomes` over its arms, each arm
    the same way one level in."""
    total = 0.0
    groups: dict[int, dict[str, list[tuple[float, DrawLink]]]] = {}
    for got, link in pairs:
        if len(link.branch) <= depth:
            total += got
            continue
        branch = link.branch[depth]
        groups.setdefault(branch.group, {}).setdefault(branch.arm, []).append(
            (got, link)
        )
    for arms in groups.values():
        total += _outcomes(arms, depth)
    return total


def _outcomes(arms: dict[str, list[tuple[float, DrawLink]]], depth: int) -> float:
    """One group of exclusive outcomes, its links by arm (an arm with no
    counted link worth nothing), by R13: an "instead" or "otherwise" the arm
    its condition gives (already at the condition's value,
    :func:`delivered_share`) and the other arm at the rest of it
    (:func:`_weighed`), an "if you don't" after a dig's keep the dig as found
    and its own arm nothing (:func:`_found_dig`); a die's rows, a coin flip's
    win and loss and a mode chosen at random each at its chance by the rules
    (``Branch.share``: CR 706.1a, 705.1), several flips at once that times
    (``Branch.times``, R16); friend or foe the controller's own choice, the
    best label for them, as a spell's modes (R16); a vote, and outcomes no
    chance is read for (a die with a modifier, several dice, flips until a
    loss), the smaller (stated)."""
    heads = {name: pairs[0][1].branch[depth] for name, pairs in arms.items()}
    head = next(iter(heads.values()))
    if head.kind in _CONDITIONED:
        rest = arms.get("rest", [])
        if head.kind == "if_not" and any(_found_dig(link) for _got, link in rest):
            return _expected(rest, depth + 1)
        value = float(_figure("condition", _condition_key(head), "value"))
        weighed = [pair for pair in rest if _weighed(pair[1], head)]
        kept = [pair for pair in rest if not _weighed(pair[1], head)]
        return (
            _expected(arms.get("taken", []), depth + 1)
            + _expected(kept, depth + 1)
            + (1 - value) * _expected(weighed, depth + 1)
        )
    values = {name: _expected(pairs, depth + 1) for name, pairs in arms.items()}
    complete = len(values) >= head.arms
    if head.kind == "labels":
        largest = max(values.values())
        return largest if complete else max(largest, 0.0)
    if head.kind != "vote" and all(h.share is not None for h in heads.values()):
        return head.times * sum(
            (h.share or 0.0) * values[name] for name, h in heads.items()
        )
    smallest = min(values.values())
    return smallest if complete else min(smallest, 0.0)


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
    links = counted_links(card, accepts=accepts)
    if not links:
        return (0.0, None)
    scored = [(link_draws(link, card, board, deck=deck).worth, link) for link in links]
    total = sum_by_ability(_by_unit(scored), event_rate=board.event_rate)
    best = max(scored, key=lambda pair: pair[0])
    return (total, best[1]) if total > 0 else (0.0, None)


def cards_gained(card: dict, board: Board, *, deck: DrawDeck | None = None) -> float:
    """The cards ``card`` is expected to gain its controller over a game on
    ``board`` (:func:`draw_impact`), in ``deck`` where it is known
    (:class:`DrawDeck`)."""
    return draw_impact(card, board, deck=deck)[0]
