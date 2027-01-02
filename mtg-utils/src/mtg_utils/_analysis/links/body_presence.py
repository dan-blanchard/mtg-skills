"""The body presence of a printed creature card: what the creature is worth for
being on the battlefield (ADR-0070's amendment "the body presence of a creature
card"; the design ``drafts/design-body-slices.md`` sections 1 and 4.1; the
owner's model of 2026-12-15, "Rent per turn on the battlefield", "Measure
presence by kind of body").

THE FACTS are ``links.creature_body``'s (:func:`card_body`). THE SIZE (ADR-0070's
amendment "a body is worth its size, point by point"): a body reads the inputs file's
``curve`` at its own power and toughness (:func:`rent_of`, :func:`stock_of`,
:func:`figures_of`, the one reader), by its class: flying (with or without reach),
else reach, else neither. A size above the size line (``meta.size_line``: the largest
printed P+T whose creatures had at least the measurement's thin floor of
creature-turns) goes on along the curve, marked ``carried size``. THE KIND, class by
BAND of size (small, medium, large by the file's edges; reach one kind), is left to
what was counted by kind and holds no size (:func:`rent`): a keyword's stay, a mix of
creatures, a share of blocks, haste's arrival.

THE MEASURED KEYWORDS (body slice 2, ADR-0070's amendment "the measured
keywords of a creature's body"; the design's 4.2): each keyword the card prints
that the measurement has a column for (:data:`KEYWORD_COLUMNS`: menace,
deathtouch, trample, vigilance, lifelink, first strike, double strike, defender)
adds its rent, ``sum_t rho_{j|kind}(t) * w(t)``: what one more creature printing
it adds to a creature of its size (``curve.keyword_rent``, fitted beside the curve;
:func:`keyword_rent_of`), solved on the carrier kind's stay (stated), with its cell's
own status. A printed lifelinker's value is its measured rent alone
(the owner's decision 3: the life number's combat lifelink feeds plan value
only). A defender whose own text lets it attack with no condition reads 0 there;
one that attacks only under a condition, a cost or an event keeps defender's rent
at one less the board's one condition value (fix round 1, G186); each marked. Haste is
not read (slice 4); a keyword with no column (indestructible, hexproof, ward,
the evasions) is a later slice's. :attr:`Presence.sources` keeps the kind's rent
and each keyword's apart.

THE NUMBER (:func:`presence`): points of a percent of the chance of winning per
seen copy: the sum over own turns ``t`` of the body's rent ``rho(t)`` (the
curve's, past turn 12 the turn-12 rent, STATED) times ``w(t)``,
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

BODIES THAT ARE NOT THE CREATURE PRINTED (the slice "bodies with no number"; QUICK
PASS, rows B1.1 to B1.5 of ``data/quick_pass.json``; the owner's decision 156).
B1.1, a body its own +1/+1 counters give (a printed toughness of 0, an X paid):
the size it enters with. B1.2, a size that counts lands, creatures, basic land
types or devotion: at each level of the count on each turn (:func:`levels_on`,
"own timing"). B1.3, a Vehicle: on each own turn it is out (another permanent's
arrival and stay), the share of turns your creatures have power N or more together
(:func:`crewable`, the board's count spread and power table) times its body's
rents LESS the cheapest creatures that crew it (:func:`crew_rent`, at a token's
rents: a body without its text; CR 702.122a),
never below 0: a player crews only when it pays. B1.4, a Spacecraft: its body from
the turn your greatest power a turn has charged it (CR 702.184a, 722.2b) less the
creature tapped each turn until then, never below 0 a copy. B1.5, "can't attack
(or block) unless …": on the share of the time the condition fails (one less the
one condition value), a defender (no attack) or nothing (neither). B5.2, a creature
that enters tapped: half the rent of the own turn it arrives on taken off (no block on
the opponent's next turn, CR 509.1a). A card cast face down is ``links.face_down``'s.

Read by nothing: no lane, number, need page or swap reads it. The token count's
tokens are not bodies here: a made token's presence is slice 5's, through its
``BodyLink`` (``impact.bodies``), never this card's own. This module holds no
number but 0 and 1: every value comes from ``data/body_presence.json``
(:func:`impact.body_presence_input`).
"""

from __future__ import annotations

import functools
import itertools
import json
import math
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from importlib.resources import files
from typing import Any

from mtg_utils._analysis.costs import X_COST_VALUE
from mtg_utils._analysis.links import (
    card_kinds,
    gates,
    having,
    how_many,
    own_limits,
    own_sizes,
    star_sizes,
    turn_events,
)
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.creature_body import (
    CREATURES_AND_ARTIFACTS,
    GRAVE,
    LAID,
    NOT_A_CREATURE,
    SACRIFICED_AS_IT_ENTERS,
    SACRIFICED_ON_ITS_ATTACK,
    SACRIFICES_ITSELF,
    X_PAID,
    CreatureBody,
    SizeCount,
    TappedEntry,
    _back_tree,
    _front_tree,
    card_body,
    front_cost,
)
from mtg_utils._analysis.links.impact import (
    BOARDS,
    LIMITED,
    Again,
    Board,
    Face,
    OneTurn,
    arrival_class,
    arrival_profiles,
    body_presence_input,
    cast_by,
    evasion_input,
    from_turn,
    printed_value,
    stays_as,
    turn_weights,
)
from mtg_utils._analysis.links.mana_impact import count_on
from mtg_utils._card_ir.crosswalk.reads import (
    ATTACKS_ALWAYS,
    ATTACKS_CONDITIONALLY,
    ability_cost,
    final_chapter,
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
#: The status of a size past the size line, as the curve goes on.
CARRIED = "carried"
#: The row of a body that can't block, and its breakdown's key: it loses what a
#: defender loses (the owner's words of 2026-12-15, ruling G710).
NO_BLOCK_ROW = "R2T.S2.w3"
NO_BLOCK_SOURCE = "it can't block"
#: The row of a creature its own text returns to its owner's hand each end step.
HOME_ROW = "R2T.S2.b6"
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
#: The breakdown's key for the rent of the body's own size.
KIND_SOURCE = "kind"
#: The breakdown's key for the creatures a Vehicle's crew or a Spacecraft's station
#: taps (below 0).
TAPPED_SOURCE = "the creatures tapped for it"
#: The quick pass's rows of the bodies that are not the creature printed.
COUNTERS_ROW = "B1.1"
COUNTED_ROW = "B1.2"
GRAVE_ROW = "BD.1"
LAID_ROW = "BD.2"
CREW_ROW = "B1.3"
STATION_ROW = "B1.4"
UNLESS_ROW = "B1.5"
#: A body of another size on your own turn (row BC.5).
OWN_TURN_ROW = "BC.5"
OWN_TURN_SOURCE = "its size on your turn"
#: The row of a body that enters tapped, and the breakdown's key for what it loses.
TAPPED_ROW = "B5.2"
#: A creature cast at its sneak cost (``ConceptTree.card_alt_costs``' kind, the counts'
#: name), and the row of that arrival.
_SNEAK, SNEAK, SNEAK_ROW = "sneak", "Sneak", "B5.6"
#: The same of a creature cast at its impending cost.
_IMPENDING = "impending"
SNEAKED = (
    "sneaked in tapped, attacking and unblocked: its power, with what its own statics"
    " give it, less the counted power of the attacker given back, at the counted share"
    " of its casts"
)
#: The row of what stun counters, or a turn that is not yours, make of it.
STUNNED_ROW = "R2T.tapped"
FLASH = "flash"
UNTAPS_NEXT = "it enters tapped"
#: The rows of the card's own evasion, of a body that doesn't untap during its
#: untap step, and of one that untaps during each other player's (B5b).
EVASION_ROW = "B5b.1"
UNTAP_ROW = "B5b.2"
EACH_STEP_ROW = "B5b.3"
#: The words those rows read, and the breakdown's key for the evasion premium.
#: A body that can block only creatures with flying: what its other blocks were worth.
FLIERS_ROW = "R2T.G4.b2"
FLIERS_SOURCE = "it can block only creatures with flying"

EVASION_SOURCE = "evasion"
SLOW_UNTAP = "it doesn't untap during its untap step"
EACH_STEP_UNTAP = "it untaps during each other player's untap step"
_VIGILANCE = "vigilance"
_MENACE_KIND = "menace"
_PLAIN = "plain"
#: A Vehicle's or Spacecraft's answer of 0: its body is worth no more than the
#: creatures that would have to be tapped for it, so they are not.
NO_BETTER = "its body is worth no more than the creatures tapped for it"


def nothing(body: CreatureBody) -> str:
    """Why a read body is worth 0: no better than the creatures tapped for it, or ended
    by its own text before a turn of its stay has passed."""
    return own_limits.NO_TURN if body.ends is not None else NO_BETTER


#: The restriction that leaves a body its block.
_CANT_ATTACK = "CantAttack"
_YOUR_CREATURES = frozenset({"creatures", "creatures:others"})
_GREATEST_POWER = "power:yours"
_COLOURS = "colours"
_ARTIFACT = "Type:Artifact"


def band(size: int) -> str:
    """The size band of a printed P+T, by the inputs file's edges
    (``meta.bands``: the measurement's small / medium / large)."""
    for name, edge in body_presence_input()["meta"]["bands"].items():
        lo, hi = edge["lo"], edge["hi"]
        if (lo is None or size >= lo) and (hi is None or size <= hi):
            return name
    raise ValueError(size)


def kind_of(body: CreatureBody) -> str | None:
    """A creature body's kind (the inputs file's kind name), ``None`` with no
    presence or for a permanent that is a creature only when crewed or charged:
    flying by band (with or without reach), else reach, else neither by band; a
    counted size at the board's usual count (:func:`usual`)."""
    if unread(body) or not body.creature:
        return None
    return _kind(usual(body))


def class_of(body: CreatureBody) -> str:
    """The body's class, the curve's: a flier (with or without reach), else a creature
    with reach, else neither."""
    if body.flying:
        return _FLIER
    return _REACH if body.reach else _NEITHER


def _kind(body: CreatureBody) -> str:
    """The kind of a body of fixed size, a creature's or a Vehicle's."""
    name = class_of(body)
    return name if name == _REACH else f"{name} {band(body.size or 0)}"


def unread(body: CreatureBody) -> str:
    """Why the body has no presence, ``""`` where it has one: its own word
    (``CreatureBody.unread``), but for a combat restriction of its own under a
    condition the quick pass reads (row B1.5, ``quick_pass.admits``)."""
    if body.unless is not None and (
        body.unless.lifts is not None or qp.admits(body.unless)
    ):
        return ""
    if body.ends is not None:
        return ""
    if body.unread or body.size is not None:
        return body.unread
    return NOT_A_CREATURE


def quick_rows(body: CreatureBody) -> tuple[str, ...]:
    """The quick pass's rows that read ``body``, ``()`` for the creature printed."""
    return tuple(
        row
        for row, reads in (
            (COUNTERS_ROW, body.from_counters),
            (
                _counted_row(body.counted),
                body.counted is not None and not body.counted.entering,
            ),
            (CREW_ROW, body.crew is not None),
            (STATION_ROW, body.station is not None),
            (UNLESS_ROW, body.unless is not None and body.unless.lifts is None),
            (EVASION_ROW, evasion_share(body, 1) > 0),
            (UNTAP_ROW, bool(body.untap_units)),
            (EACH_STEP_ROW, _extra_vigilance(body)),
            (FLIERS_ROW, bool(body.only_fliers)),
            (NO_BLOCK_ROW, body.cant_block),
            (HOME_ROW, body.goes_home),
            (own_limits.ENDS_ROW, body.ends is not None),
            (own_sizes.CHOICE_ROW, body.chosen),
            *(
                (own_limits.row_of(body.unless.lifts), True)
                for _once in (0,)
                if body.unless is not None and body.unless.lifts is not None
            ),
        )
        if reads
    )


def _counted_row(count: SizeCount | None) -> str:
    """The row that reads a size counted on every turn, by what it counts."""
    key = "" if count is None else count.key
    if key.startswith(LAID):
        return LAID_ROW
    if key.startswith(own_sizes.OWN):
        return own_sizes.ROW
    return GRAVE_ROW if key.startswith(GRAVE) else COUNTED_ROW


def evasion_share(body: CreatureBody, condition: float, turn: int = 0) -> float:
    """The greatest ``x`` among the body's own evasions, never two added: the
    share of the premium it reads (0 with none, or with kinds that read 0); a
    partial kind under a condition at ``condition`` of its ``x``, the share of
    the time it holds (``Board.conditional``), or where it asks a level of a
    graveyard's cards at the counted chance of it on own turn ``turn``
    (``CreatureBody.evasion_levels``; 0 for a level no file holds)."""
    kinds = evasion_input()["kinds"]
    levels = {unit: (key, least) for unit, key, least in body.evasion_levels}

    def holds(unit: int) -> float:
        if unit not in levels:
            return condition
        got = having.buried_at_least(*levels[unit], turn) if turn else 1
        return got or 0

    return max(
        (
            float(kinds[e.kind]["x"])
            * (holds(e.unit) if e.conditional or e.unit in levels else 1)
            for e in body.evasions
        ),
        default=0,
    )


def _extra_vigilance(body: CreatureBody) -> bool:
    """Whether untapping in each other player's untap step adds vigilance's rent
    (CR 702.20b): the body doesn't print vigilance already."""
    return bool(body.each_step_units) and _VIGILANCE not in keyword_columns(body)


def _still_blocked(body: CreatureBody, size: str) -> float:
    """The share of a plain body's blocks that a flier or a menace creature
    still meets (the body file's ``blocked`` rows; the smaller for both): the
    premium of its evasion is on those attacks only."""
    rows = body_presence_input()["blocked"]["rows"]
    kinds = [f"{_FLIER} {size}"] if body.flying else []
    if _MENACE_KIND in body.keywords:
        kinds.append(_MENACE_KIND)
    if not kinds:
        return 1.0
    least = min(float(rows[k]["share"]) for k in kinds)
    return least / float(rows[f"{_PLAIN} {size}"]["share"])


def blocked_share(body: CreatureBody) -> float:
    """The share of the attacks of creatures of this body's size that were blocked (the
    body file's ``blocked`` rows), with its flying or menace those such a creature
    met."""
    size = band(body.size or 0)
    rows = body_presence_input()["blocked"]["rows"]
    return _still_blocked(body, size) * float(rows[f"{_PLAIN} {size}"]["share"])


def _premium(
    side: str, body: CreatureBody, turn: int, share: float, *, token: bool
) -> float:
    """The points the evasion premium adds at the end of own turn ``turn``: what flying
    adds to a body of the same power and toughness (the curve's line for fliers less
    neither's, the file's "evasion premium"), at the share of a plain body's blocks the
    evasion avoids (the kind's ``x``) over the share flying avoids at its band of size.
    On a single early turn it may take: a turn's rents are solved to give a whole stay's
    worth back."""
    size = band(body.size or 0)
    plain = replace(body, flying=False, reach=False, keywords=frozenset())
    adds = flying_adds(side, plain, turn, token=token)
    avoided = 1 - _still_blocked(replace(plain, flying=True), size)
    return adds * share / avoided * _still_blocked(body, size)


# ── a counted size ────────────────────────────────────────────────────────────


def share_at_least(mean: float, cost: float) -> float:
    """The share of games whose whole amount, split around ``mean``, is ``cost`` or
    more (1 at a cost of 0)."""
    return sum(share for level, share in split_levels(max(0.0, mean)) if level >= cost)


def split_levels(mean: float) -> tuple[tuple[int, float], ...]:
    """A mean count as the two whole counts around it, with their shares."""
    low = math.floor(mean)
    return ((low, 1 - (mean - low)), (low + 1, mean - low))


def levels_on(
    key: str, card: dict, board: Board, turn: int
) -> tuple[tuple[int, float], ...]:
    """A count's levels on own turn ``turn``: your creature count's spread given
    one there (``Board.spread``, ``out``: the body, or the creature a boost lands
    on, is one), one fewer for "other"; any other count at its mean
    (``mana_impact.count_on``) split between the two levels around it."""
    if key in _YOUR_CREATURES:
        less = 1 if key == "creatures:others" else 0
        return tuple(
            (n - less, share) for n, share in board.spread("yours", turn, out=True)
        )
    if own := having.own_basics(key, card.get("color_identity") or (), turn, board):
        return own
    return split_levels(count_on(key, board, turn, card))


@functools.lru_cache(maxsize=1)
def graveyard_counts_input() -> Mapping[str, Any]:
    """``data/graveyard_counts.json``: the mean cards of a kind in each side's graveyard
    at the end of an own turn (``impact/bodies-2/make_counts.py``)."""
    path = files("mtg_utils").joinpath("data", "graveyard_counts.json")
    return json.loads(path.read_text(encoding="utf-8"))


@functools.lru_cache(maxsize=1)
def returns_at_the_cast_input() -> Mapping[str, Any]:
    """``data/returns_at_the_cast.json``: by the kind of card returned, the share of
    casts on which your graveyard held one
    (``impact/returns-at-the-cast/make_data.py``)."""
    path = files("mtg_utils").joinpath("data", "returns_at_the_cast.json")
    return json.loads(path.read_text(encoding="utf-8"))


def buried(key: str, board: Board, turn: int) -> float:
    """The cards a :data:`creature_body.GRAVE` key counts at the end of own turn
    ``turn``: yours, every opponent's (``Board.opponents``), or all of them."""
    whose, kind = key.removeprefix(GRAVE).split(":")
    means = graveyard_counts_input()["means"]
    graves = {SIDES[0]: 1, SIDES[1]: board.opponents}
    return sum(
        number * means[side][kind][min(turn, len(means[side][kind])) - 1]
        for side, number in graves.items()
        if whose in (side, "every")
    )


def buried_share(kinds: str, asked: int, board: Board, turn: int) -> float:
    """The share of ``asked`` cards of one of ``kinds`` (joined by ``+``) your graveyard
    can give at the end of own turn ``turn``: the chance of one or more, of two or more
    and so on, meaned (Poisson's over the file's means, as :func:`buried_any`)."""
    if turn < 1:
        return 0
    mean = sum(buried(f"{GRAVE}yours:{k}", board, turn) for k in kinds.split("+"))
    return mean_share(mean, asked)


def mean_share(mean: float, asked: int) -> float:
    """:func:`buried_share` where ``mean`` cards of the kind are there on average."""
    term = below = math.exp(-mean)
    got = 1 - below
    for n in range(1, asked):
        term *= mean / n
        below += term
        got += 1 - below
    return got / asked


def buried_any(key: str, board: Board, turn: int) -> float:
    """The chance that at the end of own turn ``turn`` a :data:`creature_body.GRAVE`
    key counts one card or more: the file holds means, read as Poisson's (stated);
    none before your first turn."""
    return 1 - math.exp(-buried(key, board, turn)) if turn >= 1 else 0


def _size_levels(
    count: SizeCount, board: Board, turn: int
) -> tuple[tuple[int, float], ...]:
    """:func:`levels_on` for a body's own count: an X is the mana you have that
    turn less the card's other mana, over its ``{X}`` (the coordinator's G258);
    the basic land types among your lands are counted in the sets that play the card;
    the colours of mana spent are the row's stated two (an average deck's),
    never the card's colour identity (a cost elsewhere on it is not spent)."""
    if count.key == CREATURES_AND_ARTIFACTS:
        return _with_artifacts(count, board, turn)
    if count.key == X_PAID:
        return how_many.x_paid(count.mana_value, count.x_symbols, board, turn)
    if count.key.startswith(LAID):
        return ((int(count.key.removeprefix(LAID)), 1),)
    if count.key.startswith(GRAVE):
        return split_levels(buried(count.key, board, turn))
    if count.key.startswith(star_sizes.STAR):
        return split_levels(star_sizes.mean(count.key, board, turn))
    if count.key.startswith(own_sizes.OWN):
        return own_sizes.levels(count.key, count.mana_value, board, turn)
    if count.key == _COLOURS:
        return split_levels(qp.factor(qp.row(COUNTED_ROW)))
    card = {"color_identity": count.colours, "name": count.asker}
    if count.key.startswith((how_many.NEW, having.YOURS)):
        return how_many.levels_of(
            count.key, card, board, turn, out=True, itself=count.itself
        )
    return levels_on(count.key, card, board, turn)


def _with_artifacts(
    count: SizeCount, board: Board, turn: int
) -> tuple[tuple[int, float], ...]:
    """Your creatures, and beside them your artifacts that are none: the artifacts you
    have out less the artifact creatures (both counted, ``kinds_held.json``), and the
    maker where it is one (:attr:`SizeCount.beside`). A board that counts no kind keeps
    the creatures alone."""
    creatures = _size_levels(replace(count, key="creatures"), board, turn)
    if not having.counted_on(board):
        return creatures

    def mean(levels: tuple[tuple[int, float], ...]) -> float:
        return sum(n * share for n, share in levels)

    artifacts = having.levels(_ARTIFACT, board, turn, out=False, itself=False)
    animate = []
    for least in range(1, having.kinds_held()["meta"]["most"] + 1):
        got = having.chance(
            having.CREATURE + having.AND + _ARTIFACT,
            least,
            board,
            turn,
            out=False,
            itself=False,
        )
        animate.append(got or 0.0)
    others = split_levels(max(0.0, mean(artifacts) - sum(animate)))
    out: dict[int, float] = {}
    for n, share in creatures:
        for more, chance in others:
            total = n + more + count.beside
            out[total] = out.get(total, 0.0) + share * chance
    return tuple(sorted(out.items()))


def _cast_for(count: SizeCount) -> float:
    """The mana the card is cast for (``impact.printed_value``)."""
    return count.mana_value + (X_COST_VALUE if count.x_symbols else 0)


def _entering_levels(count: SizeCount, board: Board) -> dict[int, float]:
    """The levels of a count taken as the card enters, weighed by the own turn
    each copy arrives on."""
    casts = [
        (turn, share * board.reaches[turn])
        for turn, share in board.arrival.turns(
            _cast_for(count), board.reaches, arrival_class("creature")
        )
    ]
    total = sum(cast for _turn, cast in casts)
    out: dict[int, float] = {}
    for turn, cast in casts:
        for level, share in _size_levels(count, board, turn):
            out[level] = out.get(level, 0.0) + cast / total * share
    return out


def _at(body: CreatureBody, level: int) -> CreatureBody:
    """``body`` with its counted size fixed at ``level``."""
    count = body.counted
    if count is None:
        return body
    many = level // count.one_for
    return replace(
        body,
        power=(body.power or 0) + count.power * many,
        toughness=(body.toughness or 0) + count.toughness * many,
        counted=None,
    )


@functools.cache
def usual(body: CreatureBody) -> CreatureBody:
    """A counted size at its mean level on the measured board, rounded: over the
    turns it arrives on, or the turns it is out (the one fixed body the other
    families' numbers read: a boost's step from it, its kind); any other body."""
    count = body.counted
    if count is None:
        return body
    board = measured_board()
    if count.entering:
        levels = _entering_levels(count, board)
        return _at(body, round(sum(n * share for n, share in levels.items())))
    turns = turn_weights(_cast_for(count), board, "creature")
    mean = sum(
        weight * n * share
        for turn, weight in turns
        for n, share in _size_levels(count, board, turn)
    )
    return _at(body, round(mean / sum(weight for _turn, weight in turns)))


# ── the creatures a Vehicle or a Spacecraft taps ──────────────────────────────


@functools.cache
def _power_together(table: tuple[float, ...], count: int, needed: int) -> float:
    """The chance that ``count`` creatures, each of a power drawn from ``table``
    (index N: the share with power N or less), have ``needed`` or more together."""
    if needed <= 0:
        return 1.0
    if not count:
        return 0.0
    below = total = 0.0
    for power, share in enumerate((*table, 1.0)):
        total += (share - below) * _power_together(table, count - 1, needed - power)
        below = share
    return total


def crewable(needed: int, board: Board, turn: int) -> float:
    """The share of own turns ``turn`` on which your creatures together have power
    ``needed`` (CR 702.122a: "Tap any number of other untapped creatures you
    control with total power N or greater", one that arrived this turn among them:
    CR 302.6 stops only a cost with {T}): the board's spread of your creature
    count (``Board.spread``) and its power table (``Board.power_at_most``), each
    creature's power its own draw (stated)."""
    return sum(
        share * _power_together(board.power_at_most, count, needed)
        for count, share in board.spread("yours", turn)
    )


def own_taps(card: dict, *, back: bool = False) -> tuple[int, ...]:
    """The activated abilities of ``card``'s front face (``back``: of the other) that
    pay {T} (CR 107.5: "Tap this permanent"), by their place among its units; one that
    gives the card itself up costs it no later turn by its tap, and is none of them."""
    tree = _back_tree(card) if back else _front_tree(card)
    costs = (
        (at, ability_cost(getattr(unit.node, "cost", None)))
        for at, unit in enumerate(() if tree is None else tree.units)
        if unit.origin == "ability"
    )
    return tuple(at for at, cost in costs if cost.tap and not cost.spends_itself)


def _mana_taps(card: dict, board: Board) -> dict[int, dict[int, float]]:
    """How often each line of ``card`` that pays {T} for mana was tapped on each own
    turn, by the line's place: the mana number's uses, as often as their mana had a use
    (``mana_use.link_used``), on the turns it had one. What the line makes at once is
    one tap's."""
    from mtg_utils._analysis.links import mana_impact, mana_use

    lines: dict[int, dict[int, float]] = {}
    front, tapped = _front_tree(card), own_taps(card)
    for link in mana_impact.counted_links(card):
        at = gates.unit_of(card, link) if link.tap else None
        if at is None or at[0] is not front or at[1] not in tapped:
            continue
        share, made = mana_use.saved_share(board), max(1, link.amount or 0)
        on = {
            turn: count * share(turn, made)
            for turn, count in mana_impact.card_use_turns(link, card, board)
        }
        had, total = mana_use.link_used(link, card, board)[0] / made, sum(on.values())
        if total and had > sum(lines.get(at[1], {}).values()):
            lines[at[1]] = {turn: had * n / total for turn, n in on.items()}
    return lines


def charged_for_its_taps(body: CreatureBody) -> bool:
    """Whether the turns an ability of its own taps ``body`` are taken off what it is
    worth: a Vehicle's are, unless it has vigilance, which attacks untapped (CR
    702.20b). A creature's are not yet: whether its tap costs it the attack alone or the
    block too is counted nowhere, and the readout says so (``errs.of_its_taps``)."""
    return body.crew is not None and _VIGILANCE not in keyword_columns(body)


def tapped_for_itself(card: dict, board: Board) -> dict[int, float]:
    """The share of the copies of ``card`` out on each own turn that an ability of their
    own has tapped that turn: each line that pays {T} for it (:func:`own_taps`) at its
    own counted uses, or those its kind is read at
    (``effect_events_impact.unit_use_turns``); of the lines that make mana, the one
    whose mana had a use most often. Never more than all: a permanent untaps once a
    round (CR 502.3)."""
    from mtg_utils._analysis.links.effect_events_impact import unit_use_turns

    tree, mana = _front_tree(card), _mana_taps(card, board)
    if tree is None:
        return {}
    taps = dict(max(mana.values(), key=lambda on: sum(on.values()), default={}))
    for at in own_taps(card):
        if at in mana:
            continue
        for turn, count in unit_use_turns(card, tree.name, at, board):
            taps[turn] = taps.get(turn, 0.0) + count
    out: dict[int, float] = {}
    for turn, weight in weights(card, board):
        out[turn] = out.get(turn, 0.0) + weight
    return {
        turn: min(1.0, count / out[turn])
        for turn, count in taps.items()
        if out.get(turn)
    }


def _plain_rent(side: str, power: int, turn: int) -> float:
    """The rent of a plain creature of that power and as much toughness: the one
    tapped (stated; no evasion, no keyword, no text), at a token's rents, the curve's
    one body without a card's text, which a tapped creature keeps."""
    return size_worth(side, _NEITHER, power + power, turn, token=True)


def crew_rent(side: str, needed: int, turn: int) -> float:
    """The rents of the cheapest plain creatures of total power ``needed``: what
    crewing gives up that turn (the owner's decision 156, "less that of the
    creature that crews it")."""
    cheapest = [0.0]
    for total in range(1, needed + 1):
        cheapest.append(
            min(
                _plain_rent(side, power, turn) + cheapest[total - power]
                for power in range(1, total + 1)
            )
        )
    return cheapest[needed]


def out_of_population(body: CreatureBody) -> bool:
    """A size above the size line (``meta.size_line``: the largest printed
    P+T whose creatures had at least the measurement's thin floor of
    creature-turns): the curve goes on past it the same way, marked carried ("a
    group's figure belongs to the cards it was measured on")."""
    line = body_presence_input()["meta"]["size_line"]["pt"]
    return body.size is not None and body.size > line


def rated_turns() -> int:
    """The last own turn with a rate of its own (``meta.turns.rated``); past
    it the rent is that turn's, STATED."""
    return int(body_presence_input()["meta"]["turns"]["rated"][-1])


def rent(side: str, kind: str, turn: int) -> float:
    """The KIND's rent per own turn on the battlefield at the end of own turn
    ``turn`` (the inputs file's ``rent``, one figure a band of sizes), for a mix that
    holds kinds and no sizes; a body whose size is known reads :func:`rent_of`. Past
    the last rated turn, that turn's (the stated flat tail)."""
    return float(
        body_presence_input()["rent"][side][kind][str(min(turn, rated_turns()))]
    )


def _cell[V](cells: Mapping[str, V], turn: int) -> V:
    """What a table by own turn holds for ``turn``: past the last rated turn, that
    turn's."""
    return cells[str(min(turn, rated_turns()))]


def _listed(row: Mapping[str, Sequence[float]], size: int, what: str) -> float:
    """A list of the curve at ``size`` points in all. Past the list's end each further
    point adds once more what its last size has over the one before it, in a stock and
    in a rent alike."""
    listed = row[what]
    if size <= len(listed):
        return float(listed[size - 1])
    *_smaller, before, last = listed
    return float(last + (size - len(listed)) * (last - before))


def _by_size(
    side: str, name: str, size: int, turn: int, *, stock: bool, token: bool
) -> list[tuple[str, float]]:
    """(the file's status, points) of the curve's line for the class ``name`` at
    ``size`` points in all, as much power as toughness; for a ``token`` the line solved
    on its class's mean stay (its reader knows no mana value) and the token's own step;
    nothing for a size of 0: no body."""
    if size <= 0:
        return []
    of = body_presence_input()["curve"][side][name]
    row, step = _cell(of, turn), of["token"]
    what = "stock" if stock else "rent"
    line = "token rent" if token and not stock else what
    rows = [(str(row["status"]), _listed(row, size, line))]
    if token:
        each = _cell(step[f"b {what}"], turn)
        rows.append(
            (_cell(step["status"], turn), _cell(step[f"a {what}"], turn) + each * size)
        )
    return rows


def size_worth(
    side: str,
    name: str,
    size: int,
    turn: int,
    *,
    stock: bool = False,
    token: bool = False,
) -> float:
    """What one more body of the class ``name`` is worth where only its power and
    toughness TOGETHER are known (``size``, read as much power as toughness): one own
    turn's rent, or its ``stock`` at the end of the turn; :func:`rent_of` and
    :func:`stock_of` for a body whose power and toughness are known."""
    rows = _by_size(side, name, size, turn, stock=stock, token=token)
    return sum(points for _status, points in rows)


def _stands_at(body: CreatureBody) -> tuple[int, int]:
    """The power and toughness a body comes with: each -1/-1 counter it enters with
    takes one from each (CR 122.1a)."""
    return (
        max(0, (body.power or 0) - body.counters),
        max(0, (body.toughness or 0) - body.counters),
    )


def figures_of(
    side: str,
    body: CreatureBody,
    turn: int,
    *,
    stock: bool = False,
    token: bool = False,
) -> tuple[tuple[str, float], ...]:
    """(status, points) of each figure the curve (the inputs file's ``curve``) gives one
    more body of this size, a card's or a ``token``'s, at the end of own turn ``turn``,
    its rent or its ``stock``: the line of its class at power and toughness together
    (:func:`_by_size`); power less toughness, times the class's skew; for a body of
    power 0 its own step, its toughness read no further than the file says (it assigns
    no combat damage, CR 510.1a). Each with the file's own status, ``stated tail`` past
    the last rated turn, ``carried`` past the size line."""
    power, toughness = _stands_at(body)
    name, what = class_of(body), "stock" if stock else "rent"
    of = body_presence_input()["curve"][side][name]
    none, skew = of["power 0"], of["skew"]
    if not power:
        toughness = min(toughness, none["toughness read as at most"])
    rows = _by_size(side, name, power + toughness, turn, stock=stock, token=token)
    if not rows:
        return ()
    if power != toughness:
        points = (power - toughness) * _cell(skew[what], turn)
        rows.append((_cell(skew["status"], turn), points))
    if not power:
        rows.append((_cell(none["status"], turn), _cell(none[what], turn)))
    late, past = turn > rated_turns(), out_of_population(body)
    return tuple(
        ("stated tail" if late else CARRIED if past else str(status), float(points))
        for status, points in rows
    )


def rent_of(side: str, body: CreatureBody, turn: int, *, token: bool = False) -> float:
    """What one more body of this size, ``token`` or card, is worth for the one own turn
    ``turn`` it is out (:func:`figures_of`; the body alone, no keyword)."""
    return sum(points for _said, points in figures_of(side, body, turn, token=token))


def stock_of(side: str, body: CreatureBody, turn: int, *, token: bool = False) -> float:
    """What one more body of this size is worth at the end of own turn ``turn``, the
    turns it still stays included (:func:`figures_of`)."""
    figures = figures_of(side, body, turn, stock=True, token=token)
    return sum(points for _said, points in figures)


def flying_adds(
    side: str,
    body: CreatureBody,
    turn: int,
    *,
    stock: bool = False,
    token: bool = False,
) -> float:
    """What flying adds to a body of this power and toughness that does not fly: the
    curve's line for fliers less its own class's, a turn's rent or the ``stock``."""
    read = stock_of if stock else rent_of
    flier = replace(body, flying=True)
    return read(side, flier, turn, token=token) - read(side, body, turn, token=token)


#: The two kinds of point the file's ``step`` holds apart.
POWER, TOUGHNESS = "P", "T"


@functools.lru_cache(maxsize=1)
def _most_power() -> int:
    """The starting life of the board the file's figures were measured on."""
    return starting_life(measured_board().name)


@functools.cache
def _each_point(
    side: str, name: str, turn: int, *, stock: bool
) -> tuple[float, float, float]:
    """What the file's ``step`` says of one point of power, of one of toughness and of
    one past the size it bends at."""
    of, what = body_presence_input()["step"][side][name], "stock" if stock else "rent"
    power, toughness, bend = (
        _cell(of[k][what], turn) for k in (POWER, TOUGHNESS, "bend")
    )
    return power, toughness, bend


@functools.cache
def _saved_by_more(held: int, more: int) -> float:
    """What ``more`` points of toughness alone save a creature of toughness ``held``, as
    many times what the first of them does: a creature deals damage by its power (CR
    510.1a), so each further one is worth the share of the counted powers that it then
    survives and did not before (``Board.power_at_most``), never above the first, the
    measured point (HIGH on a creature of toughness 1, LOW against two blockers)."""
    least = measured_board().power_at_most
    of_power = [now - before for before, now in itertools.pairwise((0.0, *least))]
    first = of_power[held] if held < len(of_power) else 0.0
    if not first:
        return 1.0
    return sum(min(1.0, one / first) for one in of_power[held : held + more])


@functools.cache
def step_at(
    side: str,
    name: str,
    size: float,
    power: float,
    toughness: float,
    turn: int,
    *,
    stock: bool = False,
    held: float | None = None,
) -> float:
    """What ``power`` and ``toughness`` points more add to a creature ALREADY OUT of the
    class ``name`` whose power and toughness together are ``size``, measured on the same
    creature with and without them (the inputs file's ``step``, STATED): for the one own
    turn ``turn`` (an anthem's, an Equipment's), or from it on (``stock``: a counter's).
    Each point of power and of toughness at its own figure, one that lies past the size
    the file bends at with the ``bend`` too; a point taken is the same with its sign.
    NEVER a difference of two bodies' rents (:func:`rent_of`): between two cards the
    size holds the card, and the bigger one's shorter stay. No more power is
    added than a player has life at the start of the game it was measured on: no hit
    takes more (CR 104.3b; the cap is our own decision). A boost of toughness ALONE
    says what toughness the creature has (``held``): each point after the first is then
    worth what it still saves (:func:`_saved_by_more`). Kept: it is the file's own
    figure for these numbers, whichever card asks."""
    power = min(power, _most_power())
    bends_at = body_presence_input()["step"]["meta"]["past size"]
    past = max(0, size + power + toughness - bends_at) - max(0, size - bends_at)
    each = _each_point(side, name, turn, stock=stock)
    added = sum(
        points * one for points, one in zip((power, toughness, past), each, strict=True)
    )
    if held is None or power or toughness <= 1:
        return added
    return added * _saved_by_more(max(1, round(held)), round(toughness)) / toughness


def step_of(
    side: str,
    body: CreatureBody,
    power: float,
    toughness: float,
    turn: int,
    *,
    stock: bool = False,
    alone: bool = False,
) -> float:
    """:func:`step_at` for a body of known power and toughness, as it stands without
    them; ``alone``, of a boost that gives toughness and no power. No more is taken than
    it has; one with no power before nor after gains nothing by toughness past what the
    curve reads of it (``power 0``: it assigns no combat damage, CR 510.1a)."""
    name = class_of(body)
    had, held = _stands_at(body)
    has, holds = max(0, had + power), max(0, held + toughness)
    if not had and not has:
        none = body_presence_input()["curve"][side][name]["power 0"]
        most = none["toughness read as at most"]
        held, holds = min(held, most), min(holds, most)
    raised, stands = (has - had, holds - held), held if alone else None
    return step_at(side, name, had + held, *raised, turn, stock=stock, held=stands)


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


def keyword_rent_of(side: str, column: str, kind: str, turn: int) -> float:
    """A measured keyword's rent per own turn on the battlefield for a body whose size
    the curve reads (its ``keyword_rent``: fitted beside the size itself, so it holds
    none of it), on its carrier kind's stay; turn 12's past it, stated."""
    cells = body_presence_input()["curve"]["keyword_rent"][side][column][kind]
    return float(_cell(cells, turn))


def _keyword_cell(side: str, column: str, turn: int) -> Mapping[str, Any]:
    """A keyword's own cell beside the curve: its stock ``r`` and its ``status``."""
    return _cell(body_presence_input()["curve"]["keywords"][side][column], turn)


def keyword_stock_of(side: str, column: str, turn: int) -> float:
    """:func:`keyword_rent_of`'s stock at the end of own turn ``turn``, on the
    keyword's own kind mix (turn 12's past it, stated)."""
    return float(_keyword_cell(side, column, turn)["r"])


def keyword_status_of(side: str, column: str, turn: int) -> str:
    """The file's own status of the figure :func:`keyword_rent_of` stands on, ``stated
    tail`` past the last rated turn."""
    if turn > rated_turns():
        return "stated tail"
    return str(_keyword_cell(side, column, turn)["status"])


def keyword_rent(side: str, column: str, kind: str, turn: int) -> float:
    """A measured keyword's rent per own turn on the battlefield, beside the KIND's
    rent and not beside the curve (:func:`keyword_rent_of`), on its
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


def _own_status(parts: Mapping[str, float], board: Board) -> str:
    """On the measured board the file's own status of a body's largest part
    (:attr:`Presence.parts`): stated (the flat tail's too), carried, else measured;
    ``carried`` on any other board."""
    on_board = board_status(board)
    if on_board != _MEASURED or not parts:
        return on_board
    largest = max(parts, key=lambda part: parts[part])
    return next((s for s in (STATED, CARRIED) if largest.startswith(s)), _MEASURED)


def quick_status(body: CreatureBody, otherwise: str) -> str:
    """The status the table's row gives a quick reading of ``body``
    (:func:`quick_rows`), ``otherwise`` where no row reads it."""
    rows = quick_rows(body)
    return str(qp.row(rows[0])["status"]) if rows else otherwise


def on_its_body[P](part: P, card: dict) -> P:
    """``part`` (another number's figure on the card's own body) marked quick pass
    where that body is a quick reading (:func:`quick_rows`)."""
    rows = quick_rows(card_body(card))
    return qp.marked(part, qp.row(rows[0])) if rows else part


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
    entry): limited's, without the cards' own counts, for its figures are carried
    to the boards that have none."""
    boards = body_presence_input()["meta"]["boards"]
    (name,) = (name for name, status in boards.items() if status == _MEASURED)
    return LIMITED if name == LIMITED.name else BOARDS[name]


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
    ``status`` ``measured`` / ``carried`` / ``quick pass`` / ``unread``; ``kind``
    the body's kind (a counted size's usual one);
    ``parts`` the value by the status of the rate cell each turn read;
    ``marks`` the labels it carries; ``unread`` why there is none."""

    value: float
    status: str
    kind: str | None = None
    parts: Mapping[str, float] | None = None
    marks: tuple[str, ...] = ()
    unread: str = ""
    #: The value by source: its size's rent (:data:`KIND_SOURCE`) and each
    #: measured keyword's column (body slice 2).
    sources: Mapping[str, float] | None = None
    #: Haste's arrival-turn attack (body slice 4), in ONE OPPONENT'S LIFE
    #: POINTS, not win-chance points: a record of its own, never a key of
    #: :attr:`sources` or :attr:`parts` and never in :attr:`value`, so no reader
    #: that sums the points can sum it (the value layer prices a life point);
    #: ``None`` for a card that prints no haste.
    arrival_attack: ArrivalAttack | None = None
    #: A card that can be cast face down (``links.face_down``): the points of each of
    #: its two castings (``choices.CASTINGS``), alternatives and never added, and the
    #: one :attr:`value` reads; ``None`` and ``""`` for any other card.
    castings: Mapping[str, float] | None = None
    casting: str = ""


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
            printed_value(card), board.reaches, arrival_class(stays_as(card))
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
    other unread body (:func:`attack_unread`); a Vehicle's, crewed as it arrives,
    its own."""
    if body.crew is not None and not unread(body):
        return _kind(body)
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
    body = usual(body or card_body(card))
    # a Spacecraft is no creature before it is charged: no haste of its own to read
    if HASTE not in body.keywords or body.station is not None:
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
    free = 1.0 if body.unless is None else read_on(board).conditional
    for turn, share in arrival_turns(card, board):
        read = arrival_cell(kind, turn)["read"]
        pooled = pooled or (read["from_A"], read["from_B"]) != (_OWN, _OWN)
        able = free if body.crew is None else crewable(body.crew, board, turn)
        attack = float(read["attack"]) * able
        by_turn.append((turn, share, attack, attack_blocked(kind, turn, body)))
    share = sum(row[1] for row in by_turn)
    status = STATED if menace else board_status(board)
    marks = [LIFE_UNIT_MARK]
    if menace:
        marks.append(MENACE_MARK)
    if pooled:
        marks.append(POOLED_MARK)
    if body.drawbacks == (SACRIFICES_ITSELF,):
        marks.append(SACRIFICED_MARK)
    if _TRAMPLE in body.keywords:
        marks.append(TRAMPLE_MARK)
    return ArrivalAttack(
        life=sum(s * a * (1 - b) for _t, s, a, b in by_turn) * power * strikes,
        # the attack is made before its own sacrifice: no quick reading of the stay
        status=quick_status(replace(card_body(card), ends=None), status),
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


def sneaked(card: dict) -> float:
    """The share of ``card``'s casts that come in attacking (CR 702.190b): those paid
    at its sneak cost as it was counted; 0 for a card with none."""
    from mtg_utils._analysis.links.cost_impact import paid_share

    tree = _front_tree(card)
    if tree is None or all(alt.kind != _SNEAK for alt in tree.card_alt_costs):
        return 0
    return paid_share(SNEAK, card)


def sneaked_attack(card: dict, board: Board) -> ArrivalAttack | None:
    """The attack of a creature sneaked in, in one opponent's life points as haste's is
    (:func:`arrival_attack`; row :data:`SNEAK_ROW`): it is attacking and unblocked (CR
    508.4d) and hits for its whole power, with what its own statics give it there
    (``boost_impact.its_own_statics``), in the place of the unblocked attacker given
    back for it (CR 702.190a), whose power is counted (``turn_events.given_back``); a
    creature smaller than that one takes less than was given up; ``None`` for a card
    never sneaked."""
    from mtg_utils._analysis.links.boost_impact import its_own_statics

    share, body = sneaked(card), usual(card_body(card))
    if not share or not body.creature:
        return None
    if _INFECT in body.keywords:
        return ArrivalAttack(0, UNREAD, reason=NO_LIFE_INFECT)
    printed = max(0, (body.power or 0) - body.counters)
    turns = arrival_turns(card, board)
    given = {turn: its_own_statics(card, board, turn) for turn, _seen in turns}

    def strikes(turn: int) -> int:
        return 1 + (_DOUBLE in body.keywords | given[turn][1])

    return ArrivalAttack(
        life=sum(
            seen
            * share
            * (
                max(0, printed + given[turn][0]) * strikes(turn)
                - turn_events.given_back()
            )
            for turn, seen in turns
        ),
        status=str(qp.row(SNEAK_ROW)["status"]),
        arrived=sum(seen for _turn, seen in turns),
        attack_rate=share,
        power=printed,
        strikes=max(map(strikes, given), default=1),
        by_turn=tuple((turn, seen, share, 0.0) for turn, seen in turns),
        life_scale=life_scale(board),
        marks=(LIFE_UNIT_MARK, SNEAKED),
    )


def last_chapter(card: dict) -> int:
    """The final chapter of a card whose front face is a Saga creature, else 0."""
    front = _front_tree(card)
    if front is None or not front.is_type("Creature"):
        return 0
    return final_chapter(front) if "Saga" in front.card_subtypes else 0


def _own_end(card: dict, board: Board) -> int:
    """The turn of its own stay a body its own text ends is gone on, as
    :func:`_until` counts them (one past the ends of turns it sees), 0 for one that
    stays or a cast that escapes it (``impact.Again``)."""
    ends = card_body(card).ends
    if ends is None or (ends[1] and isinstance(board.arrival, Again)):
        return 0
    return ends[0] + 1


def _until(last: int, board: Board) -> Face:
    """The stay of a Saga creature, which its controller sacrifices once chapter
    ``last`` has left the stack (CR 715.4, 704.5s), in the first main phase of its own
    turn ``last - 1`` turns after it came (CR 715.3c): there at the end of the turns
    before that one, so it never attacks on it."""
    turns = range(max(len(board.reaches), len(read_on(board).reaches)))
    row = tuple(1.0 if later >= last - 1 else 0.0 for later in turns)
    return Face(turned=tuple(row for _arrived in turns))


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
    board's games never reach is read as nothing. A Vehicle or a Spacecraft arrives
    and stays as another permanent (``impact.stays_as``)."""
    if board.face is None and (last := last_chapter(card) or _own_end(card, board)):
        board = replace(board, face=_until(last, board))
    on = read_on(board)
    mana_value = printed_value(card)
    stays = stays_as(card)
    if isinstance(board.face, OneTurn):
        # it can't attack on the turn it comes (CR 302.6; with haste: arrival_attack)
        # and is gone before it could block
        return ()
    if on is board:
        return arrival_profiles(mana_value, board, stays)
    on = replace(on, face=board.face)
    return tuple(
        (
            cast,
            from_turn(
                cast,
                on,
                stays,
                0,
                mana_value,
                share * board.reaches[cast] / on.reaches[cast],
            ),
        )
        for cast, share in board.arrival.turns(
            mana_value, board.reaches, arrival_class(stays)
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


def _time_counters(card: dict) -> int:
    """The N of a front face with impending ("Impending N—[cost]", CR 702.176a), else
    0."""
    tree = _front_tree(card)
    for alt in tree.card_alt_costs if tree is not None else ():
        count = str(alt.cost).partition("\u2014")[0].strip()
        if alt.kind == _IMPENDING and count.isdigit():
            return int(count)
    return 0


def creature_weights(card: dict, board: Board) -> tuple[tuple[int, float], ...]:
    """:func:`weights` of the turns the copy is a CREATURE on: all of them, but for a
    card with impending (CR 702.176a). A cast your lands do not pay the mana cost for
    was made at the impending cost: no creature till the last of its N time counters
    goes, one at the end step of each of your turns from that one on, so its body is an
    arrival's ``N - 1`` turns later (it blocks from then, and attacks on your next
    turn). HIGH: a cast for the low cost with the lands for the other, to cast something
    beside it, is counted nowhere and read as the full one; what takes an enchantment in
    between is not read."""
    late = _time_counters(card) - 1
    if late < 1:
        return weights(card, board)
    reaches = read_on(board).reaches
    out: dict[int, float] = {}
    for cast, profile in profiles(card, board):
        paid = sum(
            q for lands, q in having.lands_out(cast) if lands >= printed_value(card)
        )
        for turn, weight in profile:
            out[turn] = out.get(turn, 0.0) + paid * weight
            if (then := turn + late) < len(reaches) and reaches[turn]:
                lasts = weight * reaches[then] / reaches[turn]
                out[then] = out.get(then, 0.0) + (1 - paid) * lasts
    return tuple(sorted(out.items()))


def _held_back(body: CreatureBody, board: Board) -> tuple[float, float]:
    """(the share of the time defender's rent holds, the share the body is worth
    anything). A printed defender: all of it, none where its own text lets it
    attack, the share a condition fails (one less the board's one condition value)
    where it attacks under one. Row B1.5: "can't attack unless …" the same share;
    "can't attack or block unless …" the whole body at the condition value."""
    fails = 1 - board.conditional
    untaps = 1.0
    if body.untap_units:
        untaps = float(evasion_input()["untaps_at_a_price"]["share"])
    if KEYWORD_COLUMNS[_DEFENDER] in keyword_columns(body):
        lets = body.attacks_with_defender
        held = {ATTACKS_ALWAYS: 0.0, ATTACKS_CONDITIONALLY: fails}
        return held.get(lets, 1.0), untaps
    if body.unless is None:
        return 0.0, untaps
    if body.unless.mode == _CANT_ATTACK:
        return fails, untaps
    return 0.0, board.conditional * untaps


def _held_on(
    card: dict, body: CreatureBody, board: Board
) -> Callable[[int], tuple[float, float]]:
    """:func:`_held_back` on each own turn: where the board answers what lifts the
    card's own restriction (``own_limits``), the counted chance it holds on the turn of
    the attack and, for one on blocking too, of the block before it, half each."""
    held = _held_back(body, read_on(board))
    own = body.unless is not None and body.unless.lifts is None
    lets = body.attacks_with_defender == ATTACKS_CONDITIONALLY
    if (own or lets) and (asked := gates.on_its_attack(card, board)) is not None:
        # the one reader of a condition, on the turn it would attack
        mode, there = asked
        untaps = _held_back(replace(body, unless=None), read_on(board))[1]
        if mode == gates.LETS_IT_ATTACK:
            return lambda turn: (1 - there(turn), untaps)
        if mode == gates.NO_ATTACK:
            return lambda turn: (there(turn), untaps)
        return lambda turn: (0.0, (1 - there(turn)) * untaps)
    if body.unless is None or body.unless.lifts is None:
        return lambda _turn: held
    ages: dict[int, dict[int, float]] = {}
    for cast, profile in profiles(card, board):
        for turn, weight in profile:
            at = ages.setdefault(turn, {})
            at[turn - cast] = at.get(turn - cast, 0.0) + weight

    def of(turn: int) -> list[tuple[int, float]]:
        rows = ages.get(turn) or {0: 1.0}
        whole = sum(rows.values())
        return [(age, weight / whole) for age, weight in rows.items() if whole]

    lets = own_limits.free(body.unless.lifts, board, of)
    alone = body.unless.mode == _CANT_ATTACK

    def on(turn: int) -> tuple[float, float]:
        fights = lets(turn)
        if alone:
            return 1 - fights[0], held[1]
        return 0.0, sum(fights) / len(fights)

    return on


def _blocks_lost(body: CreatureBody, condition: float) -> tuple[str, float]:
    """(the breakdown's key, the share of its blocks a body never makes): all of them
    where it can't block (row ``R2T.S2.w3``; at ``condition`` where that stands under
    one), and all but the counted share it keeps where it can block only creatures with
    flying (row ``R2T.G4.b2``; none kept where it couldn't block one, CR 702.9b). One
    that goes back to its owner's hand each end step (row :data:`HOME_ROW`) is never
    there on the opponent's turn."""
    if body.goes_home:
        return NO_BLOCK_SOURCE, 1.0
    if body.cant_block:
        return NO_BLOCK_SOURCE, condition if body.cant_block_when else 1.0
    if not body.only_fliers:
        return "", 0.0
    keeps = float(evasion_input()["blocks_only_fliers"]["blocks"])
    return FLIERS_SOURCE, 1 - (keeps if body.flying or body.reach else 0.0)


def _as_read(side: str, body: CreatureBody) -> CreatureBody:
    """``body`` at the size the curve reads it at (:func:`figures_of`): a power of 0
    has its toughness read no further than the file says, so its keywords' rents
    (defender's) are those of that size's band."""
    if max(0, (body.power or 0) - body.counters):
        return body
    of = body_presence_input()["curve"][side][class_of(body)]["power 0"]
    most = of["toughness read as at most"] + body.counters
    return replace(body, toughness=min(body.toughness or 0, most))


def _rents(
    side: str,
    body: CreatureBody,
    turn: int,
    held_back: float,
    condition: float,
    *,
    token: bool = False,
) -> list[tuple[str, str, float]]:
    """(source, its cell's status, points) of ``body`` (a fixed size), a card's or a
    ``token``'s, at the end of own turn ``turn``: what its size is worth
    (:func:`figures_of`) and each measured keyword's rent, defender's at
    ``held_back``, the share of the time it can't attack, and its evasion's
    premium (:func:`evasion_share` at ``condition``)."""
    kind = _kind(_as_read(side, body))
    rows = [
        (KIND_SOURCE, status, points)
        for status, points in figures_of(side, body, turn, token=token)
    ]
    defender = KEYWORD_COLUMNS[_DEFENDER]
    columns = keyword_columns(body)
    if held_back and defender not in columns:
        columns = (*columns, defender)
    if _extra_vigilance(body):
        columns = (*columns, _VIGILANCE)
    for column in columns:
        points = keyword_rent_of(side, column, kind, turn)
        if column == defender:
            points *= held_back
        rows.append((column, keyword_status_of(side, column, turn), points))
    share = evasion_share(body, condition, turn)
    if share:
        points = _premium(side, body, turn, share, token=token)
        rows.append((EVASION_SOURCE, STATED, points))
    if body.own_turn is not None and held_back < 1:
        # on your turn, half of the round, the points its other size has more, as much
        # power as toughness: over a round a point of toughness is worth the more, but
        # as it blocks, and nothing says how much of either is the attack's (LOW)
        more = (sum(body.own_turn) - (body.size or 0)) / len((POWER, TOUGHNESS))
        points = step_of(side, body, more, more, turn) * qp.factor(qp.row(OWN_TURN_ROW))
        rows.append((OWN_TURN_SOURCE, STATED, points * (1 - held_back)))
    why, lost = _blocks_lost(body, condition)
    if lost:
        # not blocking costs what not attacking does, and never more than there is
        whole = sum(points for _source, _part, points in rows)
        gone = min(-keyword_rent_of(side, defender, kind, turn), whole)
        rows.append((why, STATED, -lost * max(0.0, gone)))
    return rows


def waits_untapped(body: CreatureBody) -> bool:
    """Whether entering tapped costs the body its first block, or more with stun
    counters (rows B5.2 and R2T.tapped): a creature with a unit that says how it
    enters tapped, and that can block at all (CR 509.1a) or is kept from attacking
    too by its stun counters."""
    return (
        body.creature
        and bool(body.tapped_units)
        and (not body.cant_block or bool(body.tapped_entry.stun))
        and not body.untap_units
    )


@functools.cache
def ambush_inputs() -> Mapping[str, Any]:
    """The ambush figures (``data/flash_ambush.json``, written by
    ``~/mtg/tuner-work/cause-graph/impact/flash-ambush-number/plan/make_inputs.py``
    from the run M-F, each source named with its sha256): per band, the arrival
    shares by timing and the events per single arrival; measured on limited,
    carried to Brawl and Commander."""
    path = files("mtg_utils").joinpath("data/flash_ambush.json")
    return json.loads(path.read_text(encoding="utf-8"))


def on_their_turn(card: dict, body: CreatureBody) -> float:
    """The share of a flash creature's casts made on the opponent's turn: its band's
    counted arrivals there (limited's, carried elsewhere) over limited's casts of a
    seen copy of its mana value, never above 1; 0 for a body with no flash (row
    R2T.tapped)."""
    body = usual(body)
    if FLASH not in body.keywords or body.power is None or body.toughness is None:
        return 0
    row = ambush_inputs()["rows"][f"MAIN|{band(body.power + body.toughness)}"]
    cast = cast_by(printed_value(card), LIMITED, stays_as(card))
    return min(1, sum(row["share"].values()) / cast) if cast else 0


def _stays_tapped(
    card: dict, entry: TappedEntry, board: Board, cast: int, rounds: int
) -> float:
    """The chance that a body cast on own turn ``cast`` holds ``rounds`` stun
    counters or more as it enters (CR 122.1d: each replaces one untap, a whole
    round)."""
    if not entry.stun_x:
        return float(entry.stun >= rounds)
    cost = float(card.get("cmc") or 0)
    symbols = front_cost(card).count("{X}")
    return sum(
        share
        for x, share in how_many.x_paid(cost, symbols, board, cast)
        if entry.stun + entry.stun_x * x >= rounds
    )


def _entered_tapped(
    side: str, card: dict, body: CreatureBody, board: Board, held_back: float
) -> list[tuple[str, str, float]]:
    """What a body loses by entering tapped (row B5.2): the row's half of the rents
    of the own turn it arrives on, its block on the opponent's next turn; and (row
    R2T.tapped) the whole rents of one round more for each stun counter, or, where it
    enters tapped only on a turn that is not yours, the half on the share of its casts
    made there."""
    entry = body.tapped_entry
    half = 0.0 if body.cant_block else qp.factor(qp.row(TAPPED_ROW))
    if entry.on_theirs:
        half *= on_their_turn(card, body)
    whole = qp.factor(qp.row(STUNNED_ROW))
    counted = bool(entry.stun)
    rows = []
    for cast, profile in profiles(card, board):
        for turn, weight in profile:
            after = turn - cast
            if after:
                lost = whole * _stays_tapped(card, entry, board, cast, after)
            else:
                lost = half * (
                    _stays_tapped(card, entry, board, cast, 1) if counted else 1
                )
            if not lost:
                continue
            rows += [
                (UNTAPS_NEXT, part, -lost * points * share * weight)
                for at, share in bodies_on(body, board, turn)
                for _source, part, points in _rents(
                    side, at, turn, held_back, board.conditional
                )
            ]
    return rows


def rents_on(
    body: CreatureBody,
    board: Board,
    turn: int,
    side: str = "yours",
    *,
    token: bool = False,
) -> list[tuple[str, str, float]]:
    """(source, its cell's status, points) of a creature's body, a card's or a
    ``token``'s, on own turn ``turn``, whatever turn it arrived on: its rents at each
    size it can have there; a Vehicle's less the creatures that crew it
    (:func:`_crewed`)."""
    held_back, able = _held_back(body, read_on(board))
    return [
        (source, part, points * share * able)
        for at, share in bodies_on(body, board, turn)
        for source, part, points in (
            _rents(side, at, turn, held_back, board.conditional, token=token)
            if at.crew is None
            else _crewed(side, at, at.crew, board, turn, held_back, token=token)
        )
    ]


def rents_by_kind(body: CreatureBody, board: Board, turn: int) -> float:
    """The rents on own turn ``turn`` of a body of yours by its KIND, at each size it
    can have there, with its keywords' and its evasion's (``gamma`` times the plain
    band's rent), for a token that lives by its counters, which the boost number adds
    to it. :func:`rents_on` for every other."""
    gammas = evasion_input()["gamma"].values()
    firsts = [(int(b["turns"].split("-")[0]), float(b["gamma"])) for b in gammas]
    gamma = max(first for first in firsts if first[0] <= turn)[1]
    total = 0.0
    for at, held in bodies_on(body, board, turn):
        kind, size = _kind(at), band(at.size or 0)
        words = (keyword_rent("yours", c, kind, turn) for c in keyword_columns(at))
        avoids = evasion_share(at, board.conditional, turn) * _still_blocked(at, size)
        plain = rent("yours", f"{_NEITHER} {size}", turn)
        total += held * (
            rent("yours", kind, turn) + sum(words) + gamma * avoids * plain
        )
    return total


def tally(
    rows: Iterable[tuple[str, str, float]],
) -> tuple[dict[str, float], dict[str, float]]:
    """A reading's rows summed by the status of their cells, and by source."""
    parts: dict[str, float] = {}
    sources: dict[str, float] = {KIND_SOURCE: 0}
    for source, part, points in rows:
        parts[part] = parts.get(part, 0) + points
        sources[source] = sources.get(source, 0) + points
    return parts, sources


def bodies_on(
    body: CreatureBody, board: Board, turn: int
) -> tuple[tuple[CreatureBody, float], ...]:
    """The fixed bodies ``body`` is on own turn ``turn`` and their shares: a counted
    size at each level of its count, one of toughness 0 left out (CR 704.5f)."""
    count = body.counted
    if count is None:
        return ((body, 1.0),)
    levels = (
        _entering_levels(count, board).items()
        if count.entering
        else _size_levels(count, board, turn)
    )
    return tuple(
        (at, share)
        for at, share in ((_at(body, level), share) for level, share in levels)
        if share and (at.toughness or 0) > 0
    )


def _crewed(
    side: str,
    body: CreatureBody,
    needed: int,
    board: Board,
    turn: int,
    held_back: float,
    *,
    token: bool = False,
    tapped_itself: float = 0.0,
) -> list[tuple[str, str, float]]:
    """A Vehicle's rows on own turn ``turn`` (row B1.3): its body's rents less the
    creatures that crew it, on the share of turns it can be crewed; none where it
    is worth no more than they are. A turn on which an ability of its own taps it
    (``tapped_itself``: :func:`tapped_for_itself`) is none of them: an attack taps the
    creature (CR 508.1f) and a tapped one neither attacks nor blocks, so one untapping
    gives the attack or the {T}. A turn nobody can crew it loses nothing by the tap, so
    those take the taps first. LOW where the attack would have been the better use of
    the turn (``errs.of_its_taps``)."""
    rows = _rents(side, body, turn, held_back, board.conditional, token=token)
    tapped = crew_rent(side, needed, turn)
    if sum(points for _s, _p, points in rows) <= tapped:
        return []
    share = min(crewable(needed, board, turn), 1 - tapped_itself)
    rows.append((TAPPED_SOURCE, STATED, -tapped))
    return [(source, part, points * share) for source, part, points in rows]


def charged_by(card: dict, needed: int, board: Board) -> Callable[[int], float]:
    """The share of a Spacecraft's copies out on an own turn that hold the ``needed``
    charge counters by then, charged as its body's number charges it
    (:func:`_charging`: a copy whose charging costs more than it brings never does)."""
    out: dict[int, float] = {}
    ready: dict[int, float] = {}
    for profile, turns, _rows in _charging(
        "yours", card, card_body(card), needed, board
    ):
        for turn, weight in profile:
            out[turn] = out.get(turn, 0.0) + weight
            if turn in turns:
                ready[turn] = ready.get(turn, 0.0) + weight
    return lambda turn: ready.get(turn, 0.0) / out[turn] if out.get(turn) else 0.0


def _charging(
    side: str, card: dict, body: CreatureBody, needed: int, board: Board
) -> Iterable[
    tuple[Sequence[tuple[int, float]], set[int], list[tuple[str, str, float]]]
]:
    """A Spacecraft's copies by cast turn (row B1.4): each, from the turn it arrives,
    taps the creature of your greatest power (``Board.your_greatest_power``, on the
    turns there is one) until the charge counters are there; from that turn on its
    body's rents, less that creature's on each turn it was tapped. A copy whose
    charging gives up more than the body brings is not charged. Each copy's turns, the
    own turns it stands charged on and its rows: none of either where it is not."""
    for _cast, profile in profiles(card, board):
        charges = 0.0
        ready: set[int] = set()
        rows: list[tuple[str, str, float]] = []
        for turn, weight in profile:
            if charges < needed:
                charges += count_on(_GREATEST_POWER, board, turn)
                power = math.floor(board.on_turn(board.your_greatest_power, turn))
                tapped = _plain_rent(side, max(1, power), turn)
                there = board.at_least("yours", 1, turn)
                rows.append((TAPPED_SOURCE, STATED, -tapped * there * weight))
            if charges >= needed:
                ready.add(turn)
                rows += [
                    (source, part, points * share * weight)
                    for at, share in bodies_on(body, board, turn)
                    for source, part, points in _rents(
                        side, at, turn, 0.0, board.conditional
                    )
                ]
        kept = charges >= needed and sum(points for _s, _p, points in rows) > 0
        yield (profile, ready, rows) if kept else (profile, set(), [])


def creatures_to_charge(needed: int, board: Board, turn: int) -> tuple[int, float]:
    """How many times a permanent with station taps the creature of your greatest power,
    from own turn ``turn`` on, until ``needed`` charge counters are there (CR
    702.184a), and that creature's rents on the first of those turns."""
    charges, taps = 0.0, 0
    power = math.floor(board.on_turn(board.your_greatest_power, turn))
    while charges < needed:
        charges += max(1.0, count_on(_GREATEST_POWER, board, turn + taps))
        taps += 1
    return taps, _plain_rent("yours", max(1, power), turn)


def _charged(
    side: str, card: dict, body: CreatureBody, needed: int, board: Board
) -> list[tuple[str, str, float]]:
    """A Spacecraft's rows (:func:`_charging`)."""
    return [
        row
        for _profile, _ready, rows in _charging(side, card, body, needed, board)
        for row in rows
    ]


def presence(
    card: dict,
    board: Board,
    side: str = "yours",
    *,
    turns_out: Sequence[tuple[int, float]] | None = None,
) -> Presence:
    """The body presence of a printed creature card on ``board``: the sum over
    own turns of its size's rent times the copy's chance of being out
    (:func:`weights`: ``board``'s own timing, :func:`read_on`'s worth per cast;
    ``side`` ``yours``: your own copy;
    ``theirs``: an opponent's, the rate of one FEWER, read by nothing); the
    status is ``board``'s own (``carried`` where the rates were not
    measured), quick pass for a body that is not the creature printed
    (:func:`quick_rows`: the module's rows B1). ``turns_out``: the copy's weights
    by own turn in place of :func:`weights` (the protection number's protected
    stay); its haste attack and its arrival's own loss (row B5.2) are then not read."""
    if side not in SIDES:
        raise ValueError(side)
    body = card_body(card)
    why = unread(body)
    if why:
        return Presence(0, UNREAD, unread=why)
    # what its size or its bar asks for, in the sets the card is played in
    board = card_kinds.at_home(card, board)
    on = read_on(board)
    held = _held_on(card, body, board)
    itself = tapped_for_itself(card, board) if charged_for_its_taps(body) else {}
    if body.station is not None:
        rows = _charged(side, card, body, body.station, board)
    else:
        rows = [
            (source, part, points * share * able * weight)
            for turn, weight in (
                creature_weights(card, board) if turns_out is None else turns_out
            )
            for held_back, able in (held(turn),)
            for at, share in bodies_on(body, board, turn)
            for source, part, points in (
                _rents(side, at, turn, held_back, board.conditional)
                if at.crew is None
                else _crewed(
                    side,
                    at,
                    at.crew,
                    board,
                    turn,
                    held_back,
                    tapped_itself=itself.get(turn, 0.0),
                )
            )
        ]
    tapped = turns_out is None and waits_untapped(body)
    if tapped:
        rows += _entered_tapped(side, card, body, board, _held_back(body, on)[0])
    elif turns_out is None and (slyly := sneaked(card)) and not body.cant_block:
        # tapped too, on those casts: the same first block
        lost = _entered_tapped(side, card, body, board, _held_back(body, on)[0])
        rows += [(source, part, points * slyly) for source, part, points in lost]
    parts, sources = tally(rows)
    columns = keyword_columns(body)
    marks = [str(body_presence_input()["meta"]["label"]), "gross"]
    if columns:
        marks.append(KEYWORD_STAY_MARK)
    if KEYWORD_COLUMNS[_DEFENDER] in columns:
        if body.attacks_with_defender == ATTACKS_ALWAYS:
            marks.append(DEFENDER_ATTACKS_MARK)
        if body.attacks_with_defender == ATTACKS_CONDITIONALLY:
            marks.append(DEFENDER_SOMETIMES_MARK)
    if HASTE in body.keywords:
        marks.append(HASTE_MARK)
    elif _DASH in body.keywords:
        marks.append(DASH_MARK)
    if out_of_population(usual(body)):
        marks.append("carried size")
    if on is not board:
        marks.append(CARRIED_WORTH_MARK)
    marks += [str(qp.row(row)["mark"]) for row in quick_rows(body)]
    status = quick_status(body, _own_status(parts, board))
    if tapped:
        plain = body.tapped_entry == TappedEntry()
        row = qp.row(TAPPED_ROW if plain else STUNNED_ROW)
        status = str(row["status"])
        marks.append(str(row["mark"]))
    elif UNTAPS_NEXT in sources:
        row = qp.row(SNEAK_ROW)
        status = str(row["status"])
        marks.append(str(row["mark"]))
    return Presence(
        value=sum(parts.values()),
        status=status,
        kind=_kind(usual(body)),
        parts=parts,
        marks=tuple(marks),
        sources=sources,
        arrival_attack=(
            arrival_attack(card, board)
            if side == SIDES[0] and turns_out is None
            else None
        ),
    )
