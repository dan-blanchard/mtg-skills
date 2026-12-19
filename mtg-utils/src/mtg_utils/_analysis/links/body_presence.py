"""The body presence of a printed creature card: what the creature is worth for
being on the battlefield (ADR-0070's amendment "the body presence of a creature
card"; the design ``drafts/design-body-slices.md`` sections 1 and 4.1; the
owner's model of 2026-12-15, "Rent per turn on the battlefield", "Measure
presence by kind of body").

THE FACTS are ``links.creature_body``'s (:func:`card_body`). THE BAND is the
printed P+T's, by the inputs file's edges. THE KIND: flying (with or without
reach) by band, else reach (one kind across sizes), else neither by band. A
size above the size line (``meta.size_line``: the largest printed P+T whose
creatures had at least the measurement's thin floor of creature-turns) reads
large, marked ``carried size``.

THE MEASURED KEYWORDS (body slice 2, ADR-0070's amendment "the measured
keywords of a creature's body"; the design's 4.2): each keyword the card prints
that the measurement has a column for (:data:`KEYWORD_COLUMNS`: menace,
deathtouch, trample, vigilance, lifelink, first strike, double strike, defender)
adds its rent, ``sum_t rho_{j|kind}(t) * w(t)``: what one more creature printing
it adds to a creature of its kind (the follow-up's model L, "the rate of the
cards that print it"), solved on the carrier kind's stay (stated); its cell's
status is its turn band's label (a "no rate offered" band reads the cautious end,
the owner's decision 2). A printed lifelinker's value is its measured rent alone
(the owner's decision 3: the life number's combat lifelink feeds plan value
only). A defender whose own text lets it attack with no condition reads 0 there;
one that attacks only under a condition, a cost or an event keeps defender's rent
at one less the board's one condition value (fix round 1, G186); each marked. Haste is
not read (slice 4); a keyword with no column (indestructible, hexproof, ward,
the evasions) is a later slice's. :attr:`Presence.sources` keeps the kind's rent
and each keyword's apart.

THE NUMBER (:func:`presence`): points of a percent of the chance of winning per
seen copy: the sum over own turns ``t`` of the kind's rent ``rho(t)`` (the
inputs file's ``rent``, past turn 12 the turn-12 rent, STATED) times ``w(t)``,
the copy's chance of being out at the end of own turn ``t``
(:func:`impact.turn_weights` with the creature stay: the board's arrival
``Board.arrival`` and stay ``Board.stay_by_copy`` / the creature curve, each
times the share of games that reach ``t``). The game's length is counted ONCE,
in ``w``: the rent is solved with the stay ``s`` alone (the file's README).
GROSS of the creature's other text (the owner's decision 4); an association,
deck and pilot held (never a cause); measured on limited. On a board this
number's inputs file does not mark measured (:func:`has_measured_stay`: Brawl
and Commander today) a body reads the board's OWN cast timing (``Board.arrival``
and its reach: the share of seen copies cast on each own turn) and the measured
board's WORTH of each cast (its stay per copy and the chance its game goes on
from the cast turn), marked ``carried`` (the owner's decision 94 of 2026-12-19,
"own timing, carried worth", his decision 14 as haste already reads it; it
replaces "Carry each body's total" of 2026-12-15; :func:`profiles`); the
per-turn rents on that board's own survival curve stay declined, and a body
stay measured there, written into the file, switches its own reading on. Its parts
by the status of the rate cell each turn reads (:attr:`Presence.parts`: held,
thin, stated, and the stated tail past turn 12) are kept apart.

Read by nothing: no lane, number, need page or swap reads it. The token count's
tokens are not bodies here: a made token's presence is slice 5's, through its
``BodyLink`` (``impact.bodies``), never this card's own. This module holds no
number but 0 and 1: every value comes from ``data/body_presence.json``
(:func:`impact.body_presence_input`).
"""

from __future__ import annotations

import functools
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from mtg_utils._analysis.links.creature_body import (
    NOT_A_CREATURE,
    SACRIFICED_AS_IT_ENTERS,
    SACRIFICED_ON_ITS_ATTACK,
    SACRIFICES_ITSELF,
    CreatureBody,
    card_body,
)
from mtg_utils._analysis.links.impact import (
    BOARDS,
    LIMITED,
    Board,
    arrival_class,
    arrival_profiles,
    body_presence_input,
    from_turn,
    printed_value,
)
from mtg_utils._card_ir.crosswalk.reads import (
    ATTACKS_ALWAYS,
    ATTACKS_CONDITIONALLY,
)
from mtg_utils.formats import FORMATS

#: The kind classes, the inputs file's kind names' first word, and the reach
#: kind (one kind across sizes).
_FLIER = "flying"
_NEITHER = "neither"
_REACH = "reach"
#: The side a card's own body is read on, and the opposing side (one FEWER).
SIDES = ("yours", "theirs")
#: The inputs file's status of a board whose bodies it measured.
_MEASURED = "measured"
#: The mark of a body that can't block and keeps its presence (fix round 2).
CANT_BLOCK_MARK = "can't block: its blocking loss unread"
#: The mark of a body read on a board this number does not measure (the
#: owner's decision 94, "own timing, carried worth"; :func:`profiles`).
CARRIED_WORTH_MARK = (
    "own timing, carried worth: the measured board's worth per cast on this"
    " board's own arrival"
)

#: The printed keywords the measurement has a column for (body slice 2; the
#: follow-up's model L), folded (``reads.normalised_keyword_name``) -> the
#: inputs file's column. First strike's column is ``first_strike_only`` ("first
#: strike and no double strike"): a card printing double strike reads double
#: strike's column alone (CR 702.4b: a creature with double strike assigns
#: combat damage in the first combat damage step and again in the second, so
#: first strike adds nothing beside it), never first strike's too.
KEYWORD_COLUMNS: dict[str, str] = {
    "menace": "menace",
    "deathtouch": "deathtouch",
    "trample": "trample",
    "vigilance": "vigilance",
    "lifelink": "lifelink",
    "firststrike": "first_strike_only",
    "doublestrike": "double_strike",
    "defender": "defender",
}
_DOUBLE_STRIKE = "doublestrike"
_FIRST_STRIKE = "firststrike"
#: A keyword that holds another's whole effect (folded names): double strike
#: assigns combat damage in the first combat damage step as first strike does
#: and again in the second (CR 702.4b), so a creature that prints the second
#: gains from the first only the difference.
INCLUDES: dict[str, str] = {_DOUBLE_STRIKE: _FIRST_STRIKE}
_DEFENDER = "defender"
#: Haste's measured column is not read (the owner's decision 1 of 2026-12-15:
#: haste is the arrival-turn attack, :func:`arrival_attack`, body slice 4).
HASTE = "haste"
HASTE_MARK = "haste: its measured rate not read (the arrival-turn attack instead)"
#: A defender whose own text lets it attack with no condition and no cost
#: reads no defender rent (the design's 4.2: "defenders that attack", 0,
#: marked); one that attacks only under a condition, a cost or an event keeps
#: it at the share of the time the condition fails, one less the board's one
#: condition value (``Board.conditional``; the coordinator's G186, the
#: owner's "one value for every condition").
DEFENDER_ATTACKS_MARK = "defender that attacks: its defender rent read as 0"
DEFENDER_SOMETIMES_MARK = (
    "defender that attacks under a condition or a cost: its defender rent at "
    "one less the board's condition value"
)
#: The keyword rents' stay is their carrier kind's (stated: M-S is by kind).
KEYWORD_STAY_MARK = "keyword rents on the carrier kind's stay (stated)"
#: The breakdown's key for the kind's own rent.
KIND_SOURCE = "kind"


def band(size: int) -> str:
    """The size band of a printed P+T, by the inputs file's edges
    (``meta.bands``: the measurement's small / medium / large)."""
    for name, edge in body_presence_input()["meta"]["bands"].items():
        lo, hi = edge["lo"], edge["hi"]
        if (lo is None or size >= lo) and (hi is None or size <= hi):
            return name
    raise ValueError(size)


def kind_of(body: CreatureBody) -> str | None:
    """The body's kind (the inputs file's kind name), ``None`` with no presence:
    flying by band (with or without reach), else reach, else neither by band."""
    if body.unread or not body.creature or body.size is None:
        return None
    if body.flying:
        return f"{_FLIER} {band(body.size)}"
    if body.reach:
        return _REACH
    return f"{_NEITHER} {band(body.size)}"


def out_of_population(body: CreatureBody) -> bool:
    """A size above the size line (``meta.size_line``: the largest printed
    P+T whose creatures had at least the measurement's thin floor of
    creature-turns): read at its band's rates, marked carried ("a group's
    figure belongs to the cards it was measured on")."""
    line = body_presence_input()["meta"]["size_line"]["pt"]
    return body.size is not None and body.size > line


def rated_turns() -> int:
    """The last own turn with a rate of its own (``meta.turns.rated``); past
    it the rent is that turn's, STATED."""
    return int(body_presence_input()["meta"]["turns"]["rated"][-1])


def rent(side: str, kind: str, turn: int) -> float:
    """The kind's rent per own turn on the battlefield at the end of own turn
    ``turn`` (the inputs file's ``rent``): past the last rated turn, that
    turn's (the stated flat tail)."""
    return float(
        body_presence_input()["rent"][side][kind][str(min(turn, rated_turns()))]
    )


def keyword_columns(body: CreatureBody) -> tuple[str, ...]:
    """The inputs file's keyword columns ``body`` reads: each measured keyword
    it prints (:data:`KEYWORD_COLUMNS`), first strike only without double
    strike; haste never (:data:`HASTE_MARK`)."""
    return columns_of(body.keywords)


def columns_of(keywords: Iterable[str]) -> tuple[str, ...]:
    """The inputs file's keyword columns a set of folded keywords reads (a
    printed body's, :func:`keyword_columns`, or a grant's, the boost number's):
    each measured keyword (:data:`KEYWORD_COLUMNS`), first strike only without
    double strike (CR 702.4b); haste never (:data:`HASTE_MARK`)."""
    printed = set(keywords)
    if _DOUBLE_STRIKE in printed:
        printed.discard(_FIRST_STRIKE)
    return tuple(
        column for keyword, column in KEYWORD_COLUMNS.items() if keyword in printed
    )


def keyword_rent(side: str, column: str, kind: str, turn: int) -> float:
    """A measured keyword's rent per own turn on the battlefield, on its
    carrier kind's stay (the inputs file's ``keyword_rent``: what one more
    creature printing it adds to a creature of its kind, solved as the kind's
    rent is; turn 12's past it, stated)."""
    cells = body_presence_input()["keyword_rent"][side][column][kind]
    return float(cells[str(min(turn, rated_turns()))])


def keyword_stock(side: str, column: str, turn: int) -> float:
    """A measured keyword's STOCK at the end of own turn ``turn`` (the inputs
    file's ``keywords``: what one more creature printing it is worth, its
    future included, on the keyword's own kind mix; turn 12's past it,
    stated), the stock beside :func:`keyword_rent`'s rent, as the kinds'
    ``kinds`` beside their ``rent``."""
    cells = body_presence_input()["keywords"][side][column]["turns"]
    return float(cells[str(min(turn, rated_turns()))]["r"])


def keyword_status(side: str, column: str, turn: int) -> str:
    """The status of the keyword cell a turn's rent stands on (its band's
    label, the coordinator's G182): ``held``, ``thin``, ``stated`` (the
    cautious end, the owner's decision 2), ``not identified``; ``stated tail``
    past the last rated turn."""
    if turn > rated_turns():
        return "stated tail"
    cells = body_presence_input()["keywords"][side][column]["turns"]
    return str(cells[str(turn)]["status"])


def rate_status(side: str, kind: str, turn: int) -> str:
    """The status of the rate cell a turn's rent stands on: ``held``,
    ``thin``, ``stated`` (the cautious end), or ``stated tail`` past the last
    rated turn."""
    if turn > rated_turns():
        return "stated tail"
    return str(body_presence_input()["kinds"][side][kind][str(turn)]["status"])


def board_status(board: Board) -> str:
    """``measured`` on the board the rates were measured on, ``carried`` on the
    others (``meta.boards``)."""
    return str(body_presence_input()["meta"]["boards"][board.name])


def has_measured_stay(board: Board) -> bool:
    """Whether this number's own inputs measure bodies on ``board``: the inputs
    file's ``meta.boards`` entry for it is ``measured`` (fix round 2: the switch
    is this file's, not ``Board.stay_by_copy``, which other families own, so a
    stay per copy measured on Commander for another number does not bring back
    the per-turn rents the owner declined). A board measured here reads a body
    on its own arrival and stay; any other reads its own arrival and the
    measured board's worth per cast (:func:`profiles`)."""
    return board_status(board) == _MEASURED


def measured_board() -> Board:
    """The board the rates were measured on (``meta.boards``' ``measured``
    entry, one of ``impact.BOARDS``)."""
    boards = body_presence_input()["meta"]["boards"]
    (name,) = (name for name, status in boards.items() if status == _MEASURED)
    return BOARDS[name]


def read_on(board: Board) -> Board:
    """The board a body's WORTH per cast is read on: ``board`` itself where
    this number's inputs measure bodies on it (:func:`has_measured_stay`); else
    the measured board, whose stay per copy, chance the game goes on and one
    condition value a body carries (the owner's decision 94, "own timing,
    carried worth": never another board's one survival curve). The timing is
    always ``board``'s own (:func:`profiles`), a second cast's (``impact.Again``,
    the owner's decision 83) included."""
    return board if has_measured_stay(board) else measured_board()


@dataclass(frozen=True)
class Presence:
    """A card's presence: ``value`` in points of win chance per seen copy;
    ``status`` ``measured`` / ``carried`` / ``unread``; ``kind`` the body's kind;
    ``parts`` the value by the status of the rate cell each turn read;
    ``marks`` the labels it carries; ``unread`` why there is none."""

    value: float
    status: str
    kind: str | None = None
    parts: Mapping[str, float] | None = None
    marks: tuple[str, ...] = ()
    unread: str = ""
    #: The value by source: the kind's rent (:data:`KIND_SOURCE`) and each
    #: measured keyword's column (body slice 2).
    sources: Mapping[str, float] | None = None
    #: Haste's arrival-turn attack (body slice 4), in ONE OPPONENT'S LIFE
    #: POINTS, not win-chance points: a record of its own, never a key of
    #: :attr:`sources` or :attr:`parts` and never in :attr:`value`, so no reader
    #: that sums the points can sum it (the value layer prices a life point);
    #: ``None`` for a card that prints no haste.
    arrival_attack: ArrivalAttack | None = None


#: The status of a card with no presence.
UNREAD = "unread"


# ── haste: the arrival-turn attack (body slice 4) ─────────────────────────────


@dataclass(frozen=True)
class ArrivalAttack:
    """Haste's arrival-turn attack (the owner's decision 1 of 2026-12-15,
    "Price the arrival-turn attack"; the design's 4.4; read off its own
    measured rates since body slice 4b): a haste body can attack the turn it
    arrives (CR 702.10b, 302.6), damage no kind's rent holds, since a rent is
    collected at the end of a turn it is out and every later turn's attacks are
    in the kind's stock. Per seen copy, over the own turns t a copy is cast on:
    ``life = sum_t arrived(t) x A(kind, t) x (1 - B(kind, t)) x power x
    strikes``, in ONE OPPONENT'S LIFE POINTS (damage events the value layer
    prices: on Brawl and Commander at its own starting-life scale, the design's
    section 2).

    ``arrived(t)``: the share of seen copies cast on own turn t
    (``Board.arrival``); ``A`` and ``B``: the inputs file
    ``data/haste_arrival.json``'s ARRIVAL row for the body's kind and the band
    of t (:func:`arrival_cell`): of the copies of printed-haste creatures cast,
    the share that attacked that turn, and of those the share blocked,
    MEASURED on limited (a thin cell reads its kind's row pooled over the bands,
    marked); with printed menace, ``B`` is the smaller of that and the body
    file's measured menace row (a rule, STATED). What is not measured: what an
    attack hit (a player, a planeswalker or a battle: the lists do not say), a
    blocked attack dealing the player nothing (a blocked trampler's excess is
    not counted). ``power``: printed power less the -1/-1 counters it enters
    with; ``strikes``: two for double strike (CR 702.4b: it assigns combat
    damage in both combat damage steps), else one. ``by_turn``: each turn's
    ``(t, arrived, A, B)``; ``attack_rate`` and ``blocked``: their means
    weighted by ``arrived`` (INFO). ``status``: ``measured`` on limited,
    ``carried`` on another board (each body's limited total), ``stated`` for a
    menace body's B or an attack of 0 by a rule (a defender, entering tapped,
    power 0), ``unread`` for a body the family leaves unread or infect's
    damage, which is no life point; ``reason`` why it is 0 or unread."""

    life: float
    status: str
    reason: str = ""
    arrived: float = 0
    attack_rate: float = 0
    attack_status: str = ""
    blocked_row: str = ""
    blocked: float = 0
    power: int = 0
    strikes: int = 0
    by_turn: tuple[tuple[int, float, float, float], ...] = ()
    #: Limited's starting life over this board's (:func:`life_scale`): the
    #: design's section 2 rule for a part whose unit is an opponent's life
    #: point, applied by the value layer, never here (stated: a point's worth
    #: taken as proportional to the life it comes off).
    life_scale: float = 1
    marks: tuple[str, ...] = ()

    @property
    def in_limited_life(self) -> float:
        """:attr:`life` in limited's life points (times :attr:`life_scale`)."""
        return self.life * self.life_scale


#: The printed keywords the arrival-turn attack reads (folded).
_DOUBLE = "doublestrike"
_TRAMPLE = "trample"
_MENACE = "menace"
_DASH = "dash"
_INFECT = "infect"
#: The status of an attack of 0 by a rule, and of a menace body's attack (its
#: B a stated rule over two measured rows).
STATED = "stated"
#: A priced arrival-turn attack of 0, and why (each by structure).
NO_ATTACK_DEFENDER = "defender: it can't attack (CR 702.3b)"
NO_ATTACK_TAPPED = "it enters tapped (CR 508.1a: attackers must be untapped)"
NO_ATTACK_POWER = "power 0"
#: An arrival-turn attack left unread: its damage is no life point.
NO_LIFE_INFECT = (
    "infect: its damage to a player is poison counters, not life (CR 702.90b)"
)
#: The marks of an arrival-turn attack.
TRAMPLE_MARK = "trample: a blocked attack read as no damage (stated)"
MENACE_MARK = (
    "menace: B the smaller of its kind's arrival row and the body file's menace"
    " row (stated rule)"
)
POOLED_MARK = "a thin band: its kind's arrival row pooled over the bands"
SACRIFICED_MARK = (
    "sacrifices itself: the attack comes first (CR 500.1, 512.1, 603.2b), its"
    " presence unread"
)
LIFE_UNIT_MARK = "life points of one opponent, priced by the value layer"
#: On a board the inputs do not measure: the board's own arrival, limited's A and
#: B (the owner's decision 14 of 2026-12-16, "own timing, carried worth").
OWN_TIMING_MARK = (
    "carried worth: limited's attack and blocked shares on this board's own arrival"
)
#: A body that only sacrifices itself whose attack stays unread (body slice
#: 4b): the sacrifice comes as it enters (champion's trigger: kept by a choice
#: the number does not read) or on its own attack.
SACRIFICED_ON_ENTERING_WORD = (
    "sacrifices itself as it enters unless a choice keeps it (champion): unread"
)
SACRIFICED_ON_ATTACK_WORD = "sacrifices itself on its own attack: unread"
DASH_MARK = "dash: its haste is the grants family's, not read here"
#: The arrival row the number reads, and where a cell's read came from.
_ARRIVAL_ROW = "arrival"
_OWN = "own"


@functools.cache
def haste_arrival_input() -> Mapping[str, Any]:
    """The arrival-turn attack's inputs (``data/haste_arrival.json``, written by
    ``~/mtg/tuner-work/cause-graph/impact/haste-arrival-attack/haste_inputs.py``
    from that run's own output files, each named with its sha256 in
    ``sources``): the ARRIVAL row's A and B by kind and the caster's own-turn
    band, each with the run's status and the cell the number reads
    (``read``), the pooled rows, the INFO rows and the known answers."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/haste_arrival.json")
    return json.loads(path.read_text())


def arrival_band(turn: int) -> str:
    """The inputs file's band holding own turn ``turn`` (its ``bands``' ends,
    an open end past the last)."""
    for name, (low, high) in haste_arrival_input()["bands"].items():
        if low <= turn and (high is None or turn <= high):
            return str(name)
    raise ValueError(f"no band holds own turn {turn}")


def arrival_cell(kind: str, turn: int) -> Mapping[str, Any]:
    """The ARRIVAL row's cell for an attacker of ``kind`` cast on own turn
    ``turn``: its ``read`` (the A and B the number reads, and where each came
    from: its own cell, or its kind pooled over the bands for a thin one)."""
    return haste_arrival_input()[_ARRIVAL_ROW][kind][arrival_band(turn)]


def starting_life(board_name: str) -> int:
    """The starting life of every format played on the board ``board_name``
    (``Format.life_total``: CR 103.4 twenty, 903.7 Commander's forty, 103.4d a
    two-player Brawl game's twenty-five); one value or an error."""
    lives = {f.life_total for f in FORMATS.values() if f.board == board_name}
    if len(lives) != 1:
        raise ValueError(f"no one starting life on {board_name}: {sorted(lives)}")
    return lives.pop()


def life_scale(board: Board) -> float:
    """Limited's starting life over ``board``'s (the design's section 2: a point
    of an opponent's life on Commander is limited's times 20/40, on Brawl
    20/25; each attack damages one opponent)."""
    return starting_life(LIMITED.name) / starting_life(board.name)


def arrival_turns(card: dict, board: Board) -> tuple[tuple[int, float], ...]:
    """Each own turn a seen copy of ``card`` is cast on, with the share of
    seen copies cast then (``Board.arrival``: the share among games that reach
    the turn times that reach)."""
    return tuple(
        (turn, share * board.reaches[turn])
        for turn, share in board.arrival.turns(
            printed_value(card), board.reaches, arrival_class("creature")
        )
    )


def arrived(card: dict, board: Board) -> float:
    """The share of seen copies of ``card`` cast at all (:func:`arrival_turns`,
    summed)."""
    return sum(share for _turn, share in arrival_turns(card, board))


def attack_kind(body: CreatureBody) -> str | None:
    """The kind an attack is read for: the body's (:func:`kind_of`), or, where
    the body's only drawback is that it sacrifices itself (the family's word,
    ``creature_body.SACRIFICES_ITSELF``: its forced sacrifice, an upkeep cost's)
    and no such sacrifice comes as it enters or on its own attack
    (``CreatureBody.sacrificed_when``, body slice 4b), the kind it would have
    with none (the attack is made before the sacrifice: the combat phase comes
    before the ending phase, CR 500.1, whose end step, CR 512.1, sets off an "at
    the beginning of the end step" trigger as it begins, CR 603.2b; an upkeep
    cost's comes on a later turn; the coordinator's G190); ``None`` for every
    other unread body (:func:`attack_unread`)."""
    kind = kind_of(body)
    if kind is None and not attack_unread(body):
        return kind_of(replace(body, unread=""))
    return kind


def attack_unread(body: CreatureBody) -> str:
    """Why a body the family leaves unread makes no priced attack: its own
    word, or for one that only sacrifices itself, the moment that comes before
    or with the attack (champion's enters trigger: the body is kept by a choice
    the number does not read; a sacrifice on its own attack); ``""`` where it
    attacks first."""
    if body.drawbacks != (SACRIFICES_ITSELF,):
        return body.unread or NOT_A_CREATURE
    if SACRIFICED_AS_IT_ENTERS in body.sacrificed_when:
        return SACRIFICED_ON_ENTERING_WORD
    if SACRIFICED_ON_ITS_ATTACK in body.sacrificed_when:
        return SACRIFICED_ON_ATTACK_WORD
    return ""


def attack_blocked(kind: str, turn: int, body: CreatureBody) -> float:
    """``B`` for an attacker of ``kind`` cast on own turn ``turn``: its arrival
    cell's (:func:`arrival_cell`), or with printed menace the smaller of that and
    the body file's measured menace row (the arrival run does not split menace:
    the merged rule's stated reading, the coordinator's G190)."""
    blocked = float(arrival_cell(kind, turn)["read"]["blocked"])
    if _MENACE not in body.keywords:
        return blocked
    return min(
        blocked, float(body_presence_input()["blocked"]["rows"][_MENACE]["share"])
    )


def arrival_attack(
    card: dict, board: Board, *, body: CreatureBody | None = None
) -> ArrivalAttack | None:
    """Haste's arrival-turn attack of ``card`` on ``board`` (:class:`ArrivalAttack`),
    or ``None`` where its body prints no haste (a granted or dashed haste is the
    grants family's). On every board its OWN timing (``Board.arrival``: the
    share of seen copies cast on each own turn) and the measured board's worth
    of each event (limited's A and B for the kind and the band of each cast
    turn, ``data/haste_arrival.json``): the owner's decision 14 of 2026-12-16,
    "own timing, carried worth", which overturns the coordinator's G190 (2) (the
    body's whole limited total carried). On a board the inputs file does not
    mark measured (``meta.boards``) the status is ``carried`` (the rates),
    marked :data:`OWN_TIMING_MARK`; ``life_scale`` is the board's own, offered
    beside it. The bands are limited's own turns: a Commander turn reads the band
    it falls in, and the last band (``10+``) holds every later turn. ``body``: the
    body read in place of the card's printed one (a haste its own static gives
    it, the boost number's quick pass, batch Q3)."""
    attack = _arrival_attack(card, board, body)
    if attack is None or not attack.life or board_status(board) == _MEASURED:
        return attack
    return replace(attack, marks=(*attack.marks, OWN_TIMING_MARK))


def _arrival_attack(
    card: dict, board: Board, body: CreatureBody | None = None
) -> ArrivalAttack | None:
    """:func:`arrival_attack` on a board this number measures."""
    body = body or card_body(card)
    if HASTE not in body.keywords:
        return None
    kind = attack_kind(body)
    if kind is None:
        return ArrivalAttack(0, UNREAD, reason=attack_unread(body))
    defender = KEYWORD_COLUMNS[_DEFENDER]
    if defender in keyword_columns(body) and body.attacks_with_defender != (
        ATTACKS_ALWAYS
    ):
        return ArrivalAttack(0, STATED, reason=NO_ATTACK_DEFENDER)
    if body.enters_tapped:
        return ArrivalAttack(0, STATED, reason=NO_ATTACK_TAPPED)
    if _INFECT in body.keywords:
        return ArrivalAttack(0, UNREAD, reason=NO_LIFE_INFECT)
    power = (body.power or 0) - body.counters
    if power <= 0:
        return ArrivalAttack(0, STATED, reason=NO_ATTACK_POWER)
    strikes = 1 + (_DOUBLE in body.keywords)
    menace = _MENACE in body.keywords
    by_turn = []
    pooled = False
    for turn, share in arrival_turns(card, board):
        read = arrival_cell(kind, turn)["read"]
        pooled = pooled or (read["from_A"], read["from_B"]) != (_OWN, _OWN)
        by_turn.append(
            (turn, share, float(read["attack"]), attack_blocked(kind, turn, body))
        )
    share = sum(row[1] for row in by_turn)
    marks = [LIFE_UNIT_MARK]
    if menace:
        marks.append(MENACE_MARK)
    if pooled:
        marks.append(POOLED_MARK)
    if body.unread:
        marks.append(SACRIFICED_MARK)
    if _TRAMPLE in body.keywords:
        marks.append(TRAMPLE_MARK)
    return ArrivalAttack(
        life=sum(s * a * (1 - b) for _t, s, a, b in by_turn) * power * strikes,
        status=STATED if menace else board_status(board),
        arrived=share,
        attack_rate=sum(s * a for _t, s, a, _b in by_turn) / share if share else 0,
        attack_status=board_status(board),
        blocked_row=f"{_ARRIVAL_ROW}: {kind}" + (f" or {_MENACE}" if menace else ""),
        blocked=sum(s * b for _t, s, _a, b in by_turn) / share if share else 0,
        power=power,
        strikes=strikes,
        by_turn=tuple(by_turn),
        life_scale=life_scale(board),
        marks=tuple(marks),
    )


def profiles(
    card: dict, board: Board
) -> tuple[tuple[int, tuple[tuple[int, float], ...]], ...]:
    """The copy's weights by own turn kept apart by the own turn it is cast on
    (the owner's decision 94, "own timing, carried worth"): on a board this
    number measures, :func:`impact.arrival_profiles` with the creature stay; on
    another, the board's OWN timing (``arrived(c)``: the share of seen copies
    cast on own turn ``c``, ``Board.arrival`` times the board's reach) and
    :func:`read_on`'s worth of a cast on ``c``: own turn ``t`` weighs
    ``arrived(c) x reach_on(t) / reach_on(c) x`` the share still out ``t - c``
    turns on (``impact.from_turn`` on that board). A cast turn the measured
    board's games never reach is read as nothing."""
    on = read_on(board)
    mana_value = printed_value(card)
    if on is board:
        return arrival_profiles(mana_value, board, "creature")
    return tuple(
        (
            cast,
            from_turn(
                cast,
                on,
                "creature",
                0,
                mana_value,
                share * board.reaches[cast] / on.reaches[cast],
            ),
        )
        for cast, share in board.arrival.turns(
            mana_value, board.reaches, arrival_class("creature")
        )
        if cast < len(on.reaches) and on.reaches[cast] > 0
    )


def weights(card: dict, board: Board) -> tuple[tuple[int, float], ...]:
    """``w(t)``: each own turn the copy can be out and its chance to be out at
    that turn's end, :func:`profiles` summed by turn (on a measured board
    :func:`impact.turn_weights` at the card's mana value with the creature stay;
    the share of games that reach the turn is in it, once)."""
    out: dict[int, float] = {}
    for _cast, profile in profiles(card, board):
        for turn, weight in profile:
            out[turn] = out.get(turn, 0.0) + weight
    return tuple(sorted(out.items()))


def presence(
    card: dict,
    board: Board,
    side: str = "yours",
    *,
    turns_out: Sequence[tuple[int, float]] | None = None,
) -> Presence:
    """The body presence of a printed creature card on ``board``: the sum over
    own turns of its kind's rent times the copy's chance of being out
    (:func:`weights`: ``board``'s own timing, :func:`read_on`'s worth per cast;
    ``side`` ``yours``: your own copy;
    ``theirs``: an opponent's, the rate of one FEWER, read by nothing); the
    status is ``board``'s own (``carried`` where the rates were not
    measured). ``turns_out``: the copy's weights by own turn in place of
    :func:`weights` (the protection number's protected stay); its haste attack
    is then not read."""
    if side not in SIDES:
        raise ValueError(side)
    body = card_body(card)
    kind = kind_of(body)
    if kind is None:
        return Presence(0, UNREAD, unread=body.unread or NOT_A_CREATURE)
    columns = keyword_columns(body)
    on = read_on(board)
    defender = KEYWORD_COLUMNS[_DEFENDER]
    held = defender in columns and body.attacks_with_defender == ATTACKS_ALWAYS
    sometimes = (
        defender in columns and body.attacks_with_defender == ATTACKS_CONDITIONALLY
    )
    # the share of the time defender's rent holds: all of it, the share a
    # condition fails (one less the board's one condition value), or none
    held_share = 0 if held else (1 - on.conditional) if sometimes else 1
    parts: dict[str, float] = {}
    sources: dict[str, float] = {KIND_SOURCE: 0}
    for turn, weight in weights(card, board) if turns_out is None else turns_out:
        part = rate_status(side, kind, turn)
        share = rent(side, kind, turn) * weight
        parts[part] = parts.get(part, 0) + share
        sources[KIND_SOURCE] += share
        for column in columns:
            part = keyword_status(side, column, turn)
            share = keyword_rent(side, column, kind, turn) * weight
            if column == defender:
                share *= held_share
            parts[part] = parts.get(part, 0) + share
            sources[column] = sources.get(column, 0) + share
    meta = body_presence_input()["meta"]
    marks = [str(meta["label"]), "gross"]
    if columns:
        marks.append(KEYWORD_STAY_MARK)
    if held:
        marks.append(DEFENDER_ATTACKS_MARK)
    if sometimes:
        marks.append(DEFENDER_SOMETIMES_MARK)
    if HASTE in body.keywords:
        marks.append(HASTE_MARK)
    elif _DASH in body.keywords:
        marks.append(DASH_MARK)
    if out_of_population(body):
        marks.append("carried size")
    if on is not board:
        marks.append(CARRIED_WORTH_MARK)
    if body.cant_block:
        marks.append(CANT_BLOCK_MARK)
    return Presence(
        value=sum(parts.values()),
        status=board_status(board),
        kind=kind,
        parts=parts,
        marks=tuple(marks),
        sources=sources,
        arrival_attack=(
            arrival_attack(card, board)
            if side == SIDES[0] and turns_out is None
            else None
        ),
    )
