"""The protection number, slice P1: what a LASTING protective keyword on a creature
card's own body is worth, per seen copy (``links.protection``; ADR-0070's amendment
"the protection number: a body's own keyword"; the design
``drafts/design-protection.md`` sections 1, 2.1, 4, 5 and 7's P1; the owner's
decisions 37 to 40).

THE UNIT (decision 40): points of win chance, the body family's
(``links.body_presence``): the creature's presence recomputed on the stay its
protection keeps, less its presence as built; the answers stopped beside, as
events, never added.

WHAT IT STOPS (the rules' table in ``links.protection``: a link's ``stops`` and
``aimed_by``): hexproof every answer an opponent aims at it (CR 702.11b), shroud
every aimed answer (CR 702.18a), an untargetable shield the aimed answers it names
(CR 101.2), indestructible destruction and lethal damage, combat's included
(CR 702.12b; not exile, bounce, sacrifice or -X/-X). The measurement M-P1
(``data/protection_inputs.json``, written by
``~/mtg/tuner-work/cause-graph/impact/protection-number-p1/protection_inputs.py``)
gives, for YOUR creatures of each body kind and each step ``j`` (own turns after
the arrival turn; 7 and later pooled), the share of the departures each cause is,
and the kinds of answer each cause can be. A cause is stopped only when every kind
it can be is stopped by one of the card's links (a link stopping by aim only where
its ``aimed_by`` reaches the cause's side); a card with two keywords takes the union
of their causes, once (the design's 2.1). Unattributed departures, deaths with no
candidate outside combat, creatures leaving alive with no candidate and transforms
are never stopped. The row of a TOKEN's departure with no candidate is left out of
the cell (a card is never a token).

THE STAY (the design's 2.1): a copy cast on own turn ``a`` is still out ``k`` own
turns later with share ``S(k)`` (``body_presence.profiles``: the board's own cast
timing and the body family's worth board's, ``body_presence.read_on``, stay per
copy by mana value and cast turn, conditional on the game going on; the game's
length is in that board's reach). Its
step leave rate is ``h_k = 1 - S(k)/S(k-1)`` (none where the table rises). The
protected stay keeps the stopped share of each step's departures:

    phi(j)    = sum over stopped causes c of pi_c(kind, j)
    S_phi(0)  = S(0)
    S_phi(k)  = S_phi(k-1) * [S(k)/S(k-1) + phi(k) * h_k]
    gain      = presence on S_phi - presence on S            (the body family's rents)
    stops     = sum_k reach(a+k) * S_phi(k-1) * h_k * phi(k)  (events, beside)

each arrival weighted as the body family weights it. The turn the copy is cast
(``S(0)``) is never protected: M-P1 sees no stint that enters and leaves in one
turn.

THE PARTS: ``yours`` on the attributed shares (measured on limited); ``split``, the
busy turns' departures split among their own turn's candidates (M-P1's split rule,
STATED, counted apart: the design's 2.1); ``redirected`` (decision 38), the answer
an opponent no longer aims at it taking another creature of yours, its own part,
never netted: minus the share of your turns with another creature of yours beside
it (the board's own spread, by turn) times the gain of the AIMED causes stopped ON THE
SPLIT READING (so it stands against yours + split), on the same worth
(stated: the design's Q1); ``stops`` the answers stopped.

BRAWL AND COMMANDER (decisions 18, 39): the gain rides on the body's CARRIED
presence, limited's cause shares included, marked carried; the redirected part
reads the board's own spread (the design's 4).

WARD (slice P5, ADR-0070's amendment "can't be countered: the countered share"; the
owner's decision 87, a QUICK PASS): a printed ward {N}, N = 1, 2 or 3, on the card's
own creature body stops the share ``ward_drop_N`` of the answers an opponent aims at
it (``data/ward_share.json``: the forced casts at a ward-N creature lost unpaid,
CR 702.21a), read as a hexproof that works that share of the time: each step's
stopped share is ``phi_rest + ward_drop_N x (phi_with_ward - phi_rest)``
(:func:`shares`). STATED (quick pass: deterrence unread, it reads LOW); the mana
paid per forced cast is printed beside as the tax on the opponents (INFO, never
added). Ward paid in life, cards or a sacrifice, ward above 3, a granted ward and a
becomes-target counter that is not ward read 0 with their words.

"CAN'T BE COUNTERED" (slice P4, ``links.uncounterable_impact``): its kept points
added to the points, its other kept parts and a group's counters dodged beside.

UNSIZED, 0 with a word: the wards above, a quality (protection from, hexproof from), a
conditional self-grant, a face other than the front, a noncreature or an unread
body, a save no cause share reads, and every kind ``links.protection`` already words
(a grant, a one-shot, can't be countered, you, a parked clause).

GRANTS TO OTHERS (slice P2, ADR-0070's amendment "the protection number: grants to
others"; the owner's decisions 13, 14, 18, 24, 25, 32; G221): a lasting hexproof,
shroud or indestructible grant (CR 702.11b, 702.18a, 702.12b) to a group of your
creatures, to the creature an Equipment is attached to (CR 301.5c, 704.5n: it
stays when its creature leaves) or to the creature an Aura enchants (CR 303.4c,
704.5m: it leaves with it). Each is paired by unit with its boost static
(``boosts``: who it reaches, its side, its narrowing). With ``s(k, j) = h(k, j)
(1 - tau(k, j)) phi(k, j)`` the stopped departures per creature-turn at risk (the
token row kept in the cell and never stopped, G221.2) and ``sbar(k)`` its at-risk
weighted mean over the steps (pooled, stated):

    group      sum_u w(u) n(u) g(u) E_mix[ sbar(k) stock(k, u+1) ]
    Equipment  sum_u w(u) P1(u) g(u) E_board[ sbar(k) stock(k, u+1) ]
    Aura       sum_a A(a) P1(a) E_board[ sum_j (S'_j - S_j) rent(k, a+j) R(a+j)/R(a) ]

``w`` the source's turns out (the boost number's ``_profile``), ``n`` and the mix
the group's reach (``boost_impact.group_reach``), ``P1`` one creature of yours out,
``g(u) = R(u+1)/R(u)`` the game going on, ``S'`` the Aura's bearer's kept stay by
the same step as the self part's (:func:`kept_step`, its steps from the Aura's
cast); each times the static's delivered share (``life_impact.chance``). The first
order: a kept creature is worth its unprotected future; the second order
(``sbar phibar / (1 - phibar)``) is INFO, an upper end, never added. Split and
stops as for the self part; the redirected answer on an Equipment's and an Aura's
creature as for the self part (the board's spread), a group's unsized with its mark
(G221.4). An equip carries a mirror link (``links.protection``), its value the
static's, counted once; its equips' mana that had a use is INFO here only where the
boost number prices none (G221.1). Brawl and Commander: own timing for the turns
out, the count, the cast and the spread; the shares, mix, stocks and rents carried
(G221.5). Every grant part is stated.

Read by nothing: no lane, row, need page or swap reads it. This module holds no
number but 0 and 1.
"""

from __future__ import annotations

import functools
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import fed, gates, having, own_limits
from mtg_utils._analysis.links import protection as pr
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links import uncounterable_impact as uk
from mtg_utils._analysis.links.arrivals_impact import arrival_rows, stock
from mtg_utils._analysis.links.boost_impact import (
    _FLYING,
    _NEITHER,
    _REACH,
    _STATIC_VERB,
    _as_life,
    _asked,
    _attached_kind,
    _count,
    _kind,
    _measured,
    _moves_on,
    _narrow_cells,
    _profile,
    _size_of,
    _turn_key,
    bearer_word,
    boost_inputs,
    group_reach,
    pick_reach,
)
from mtg_utils._analysis.links.boosts import (
    ATTACHED,
    STATIC,
    BoostLink,
    card_boost_links,
    folded_keywords,
)
from mtg_utils._analysis.links.boosts import link_word as boost_word
from mtg_utils._analysis.links.cost_impact import (
    OPPONENTS_CARRIED,
    THEIRS_FLOOR,
    own_cast_rates_input,
)
from mtg_utils._analysis.links.cost_impact import _measured as _cast_rates
from mtg_utils._analysis.links.creature_body import card_body
from mtg_utils._analysis.links.holds import YOUR_TURN
from mtg_utils._analysis.links.impact import (
    LIMITED,
    Board,
    _figure,
    printed_value,
    stays_as,
)
from mtg_utils._analysis.links.life_impact import chance, input_status
from mtg_utils._analysis.links.protection import ProtectionLink
from mtg_utils._analysis.signal_base import _singularize
from mtg_utils._card_ir.creature_types import CREATURE_TYPES
from mtg_utils._card_ir.trees import trees_for

#: The number's units (``families.WIN_POINTS``, ``families.ANSWERS_STOPPED``).
UNIT = "points of win chance"
STOPS_UNIT = "answers stopped"

MEASURED = "measured"
CARRIED = "carried"
STATED = "stated"

# ── the inputs, by name (a sized link's ``inputs``) ─────────────────────────────
SHARES = "the cause shares of your creatures' departures (M-P1)"
SPLIT = "the busy turns' departures split among their candidates (M-P1's rule)"
STAY = "the copy's arrival and stay (the body family's)"
RENTS = "the body's rents (the body family's)"
SPREAD = "another creature of yours beside it, by turn (the board's spread)"
SAME_WORTH = "the redirected answer takes a creature of the same worth"
POOLED_STEPS = "the stopped share pooled over the creatures' steps (their ages)"
FIRST_ORDER = "a kept creature is worth its unprotected future (first order)"
EQUIPPED = "attached whenever a creature of yours is out (stated until M-E)"
FRESH_BEARER = "the enchanted creature read as fresh at the Aura's cast"
CAST = "the Aura's cast turns (the board's arrival)"

# ── the words: why a link reads 0 ───────────────────────────────────────────────
WARD_TAX = "ward paid in life, cards or a sacrifice: no figure read"
WARD_ABOVE = "ward above 3: no figure read"
WARD_EITHER = "ward paid in one of two ways, as the player likes: no figure read"
ON_TARGET = "a becomes-target counter that is not ward: no figure read"
GRANTED_WARD = "a granted ward: its figure was read on printed ward alone (decision 13)"
QUALITY = "protection or hexproof from a quality: the answers' qualities unread"
#: A creature type hardly any answer has (row S2.1's share 0): a chosen 0, quick pass.
NO_SUCH_ANSWER = "protection from a kind of card hardly any answer is: none stopped"
CONDITIONAL = "a conditional self-grant: its condition unread"
#: Row R2P.G2.w3: one whose condition few games meet, at a step of the ladder.
SELDOM_HOLDS = "a conditional self-grant: its condition seldom holds"
#: "As long as it entered this turn" (Crew Captain): row :data:`ARRIVAL_ROW`.
ARRIVAL_TURN = "a self-grant for the turn it entered alone"
ARRIVAL_ROW = "R2P.G10"
_ENTERED = "SourceEnteredThisTurn"
BACK_FACE = "on a face other than the front: that face's body unread"
SHIELD = "a shield counter on itself: one answer stopped, then gone (CR 122.1c)"
NOT_READ = "a save on itself no measured cause share reads"
NONCREATURE = "a noncreature's protected stay: unread"
SPELL_STAY = "a spell's protection of your permanents for a time: unread"
UNREAD_BODY = "an unread body: the body family's unread kind"
GRANT_NOT_READ = (
    "a grant no measured cause share reads: umbra armor, regeneration, a damage shield"
)
CONDITIONAL_GRANT = "a conditional grant: its condition unread"
CHOSEN_GRANT = "a granted save on a chosen creature: the one-shots' slice (P3)"
SPELL_GRANT = "a spell's grant: its set fixed as it resolves (CR 611.2c): P3's"
NONCREATURE_GRANT = (
    "a grant to noncreature permanents: a noncreature's protected stay: unread"
)
THEIRS_GRANT = "a grant to an opponent's creatures: theirs, unread"
#: A cast lock the quick pass does not read (batch A6), by why.
LOCK_OWN = "a cast lock on your own casts: a cost, unread"
LOCK_EVERYONE = "a cast lock on every player: its sides unread"
LOCK_WINDOW = "a cast lock in a window the cast rates do not split: unread"
LOCK_CONDITIONAL = "a conditional cast lock: its condition unread"
WORDS: tuple[str, ...] = (
    SHIELD,
    WARD_TAX,
    WARD_ABOVE,
    WARD_EITHER,
    ON_TARGET,
    GRANTED_WARD,
    QUALITY,
    NO_SUCH_ANSWER,
    CONDITIONAL,
    SELDOM_HOLDS,
    BACK_FACE,
    NOT_READ,
    NONCREATURE,
    SPELL_STAY,
    UNREAD_BODY,
    GRANT_NOT_READ,
    CONDITIONAL_GRANT,
    CHOSEN_GRANT,
    SPELL_GRANT,
    NONCREATURE_GRANT,
    THEIRS_GRANT,
    LOCK_OWN,
    LOCK_EVERYONE,
    LOCK_WINDOW,
    LOCK_CONDITIONAL,
)

# ── the marks ────────────────────────────────────────────────────────────────────
GROSS = "the body's worth is gross: it holds its kind's average protection"
TOKEN_OUT = "a token's departure with no candidate left out (a card is never a token)"
COMBAT_READ = (
    "a death in combat read as lethal damage and stopped: a stated step "
    "(the share is of creatures without the keyword)"
)
NEVER_STOPPED = (
    "unattributed departures, deaths with no candidate outside combat and the cast "
    "turn's own: never stopped"
)
SHROUD_COST = "shroud blocks your own targets: a cost, unsized"
SPLIT_INFO = "stated: the busy turns' split, counted apart"
REDIRECT_INFO = (
    "stated: the redirected answer, its own part, never netted (decision 38)"
)
STOPS_INFO = "events: answers stopped, never added to the points"
LOCK_INFO = (
    "events: the opposing casts a cast lock forbids (quick pass), never added to "
    "the points or the answers stopped"
)
#: How a read cast lock stands (batch A6): its input and its errors.
LOCK_READ = (
    "each opponent's casts on your own turns out (own_cast_rates.json "
    "theirs/other/all), the arrival turn 0"
)
LOCK_FLOOR = (
    "a floor: their casts outside a main phase of their own turn are closed too, unread"
)
TOKENS_IN = (
    "a grant reaches tokens: their departures with no candidate kept in the cell, "
    "never stopped"
)
CREATURES_ONLY = "a group counts its creatures only: its noncreatures' stays unread"
GROUP_REDIRECT = (
    "the group's redirect: the creatures outside the group unread (unsized)"
)
EQUIPS_BOOSTS = "the equips' mana: the boost family's"
UNDER_READ = (
    "an Aura cast with no creature of yours out reads nothing for that cast (G217)"
)
SECOND_INFO = "stated: the second order, an upper end, never added to the points"
WARD_SHARE = (
    "ward's share of the aimed answers lost unpaid (quick pass: deterrence unread)"
)
#: The status of the ward share, in one place (decision 87's quick pass: stated): the
#: part's status, the card's, and the input row's.
WARD_STATUS = STATED
#: a ward paid otherwise read at a measured mana ward's share (row B9.5)
WARD_AS_READ = (
    "a ward paid otherwise read at a mana ward's share: its own unmeasured, LOW"
)
WARD_LIFE_AS_READ = (
    "a ward paid in life read at ward {2}'s share: life can nearly always be paid, HIGH"
)
SHIELD_SPENT = (
    "a shield counter spent on damage that would not have killed: unread, HIGH"
)
#: the formulas of this number's own quick-pass rows (``data/quick_pass.json``)
_WARD_ROW = "ward as a mana ward"
_SHIELD_ROW = "one answer a counter"
_GRANTED_ROW = "a granted ward"
_READ_HERE: frozenset[str] = frozenset({"lifted", _WARD_ROW, _SHIELD_ROW, _GRANTED_ROW})
#: Protection or hexproof from a quality the row's ``share_of`` holds (row S2.1).
_QUALITY_ROW = "a quality's share of the answers"
#: The row that counts those shares, by id: a group's for a turn (:func:`group_share`).
QUALITY_ROW = "S2.1"
_READ_HERE |= {_QUALITY_ROW}
#: A grant to a narrowed group no cell holds, at the share it names (row R2P.G4).
_READ_HERE |= {"the share the narrowing names"}
#: What :func:`_as_the_row_reads` puts before a quality the row reads.
_SHARED = "its share: "


def ward_thin(cost: str, data: Mapping[str, Any]) -> str:
    """The word of a thin ward cell (``data/ward_share.json``'s ``thin``): the cost and
    the forced casts the figure rests on, from the file."""
    return f"thin: ward {cost}'s figure is over {data['forced_casts']} forced casts"


WARD_TARGETS = "three opponents' choice of target unread (carried)"
WARD_TAX_INFO = (
    "INFO: ward's tax, the mana the opponents pay per forced cast (stated), never added"
)

#: The verbs whose stops the measured causes read.
SIZED: frozenset[str] = frozenset(
    {"hexproof", "shroud", "untargetable", "indestructible", "ward", "shield counter"}
)
#: phase's cost tag of a ward paid in mana (``ProtectionLink.tax``)
_MANA_TAX = "Mana"
#: and of one paid in one of several ways: the cheapest of them is what it asks
_EITHER_TAX = "OneOf"
_PREVENT = "prevent_damage"
_UMBRA = "umbra armor"
_PRINTED_ON = "keyword"
SELDOM_ROW = "R2P.G2.w3"
_WARDS: frozenset[str] = frozenset({"ward", "counter_on_target"})
_TOKEN_OUT = {"attributed": "token_left_out", "split": "token_left_out_split"}
_GROUP_WHO = "group"
_BEARER_WHO = "bearer"
_ATTACHED_GRANT = "attached"
_SPELL = "spell"
_INDESTRUCTIBLE = "indestructible"
_SHROUD = "shroud"
_ATTRIBUTED = "attributed"
_SPLIT = "split"


@functools.cache
def protection_inputs() -> Mapping[str, Any]:
    """The cause shares (``data/protection_inputs.json``): by body kind and step,
    the attributed and the split readings, each cause's kinds of answer."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/protection_inputs.json")
    return json.loads(path.read_text(encoding="utf-8"))


@functools.cache
def ward_inputs() -> Mapping[str, Any]:
    """The ward figures (``data/ward_share.json``): by N, the share lost unpaid,
    its forced casts and the mana paid per forced cast."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/ward_share.json")
    return json.loads(path.read_text(encoding="utf-8"))


def ward_word(link: ProtectionLink) -> str:
    """Why a ward or a becomes-target counter reads 0 (``""``: a printed mana ward
    the file holds)."""
    if link.verb != "ward":
        return ON_TARGET
    if link.tax == _EITHER_TAX:
        return WARD_EITHER
    if link.tax != _MANA_TAX:
        return WARD_TAX
    if str(link.tax_mana) not in ward_inputs()["ward"]:
        return WARD_ABOVE
    return ""


def ward_drop(link: ProtectionLink) -> float:
    """``ward_drop_N`` of a sized ward (0 for any other link)."""
    if link.verb not in _WARDS or ward_word(link):
        return 0.0
    return float(ward_inputs()["ward"][str(link.tax_mana)]["drop"])


@dataclass(frozen=True)
class Part:
    """One protection link's reading: its points ALONE (the attributed shares;
    0 where unsized, with its word), its status."""

    unit: str
    ability: str
    verb: str
    value: float = 0.0
    status: str = ""
    word: str = ""


@dataclass(frozen=True)
class Protected:
    """A card's protection number: ``yours`` (points, the card's sized links
    together on the attributed shares), ``split`` (the busy turns' addition,
    stated, apart), ``redirected`` (points, at most 0, stated, apart, never
    netted), ``stops`` (answers stopped per seen copy, events, beside), every
    link's :class:`Part`, the unsized links' words, marks, inputs, status."""

    yours: float
    split: float
    redirected: float
    stops: float
    status: str
    parts: tuple[Part, ...]
    words: tuple[str, ...]
    marks: tuple[str, ...] = ()
    inputs: tuple[tuple[str, str], ...] = ()
    unit: str = UNIT
    #: the grants' second order (points, INFO, stated, never added)
    second: float = 0.0
    #: an Equipment's equips' mana that had a use, where the boost number prices
    #: none (INFO, the mana family's unit, never added)
    asked: float = 0.0
    #: ward's tax on the opponents: mana per seen copy (INFO, stated, never added)
    tax: float = 0.0
    #: "can't be countered" (slice P4): every kept part (name, value, unit, status),
    #: its points ones already in ``yours``, the others beside, never added
    uncountered: tuple[tuple[str, float, str, str], ...] = ()
    #: a one-shot save's events per seen copy (slice P3a, ``save_impact``), each in
    #: its own unit, beside the points and never added: your creatures kept,
    #: opposing creatures killed, your life points kept, the opponent's life points
    kept: float = 0.0
    kills: float = 0.0
    life: float = 0.0
    damage: float = 0.0
    #: the status of those events (``save_impact.saves``'s)
    kept_status: str = ""
    #: a cast lock's events per seen copy (batch A6, quick pass): the opposing casts
    #: its window forbids, beside the points and the answers stopped, never added
    locks: float = 0.0


@dataclass(frozen=True)
class _Grant:
    """One sized grant unit's parts (points, each apart), its answers stopped,
    its second order and equips' mana (INFO), marks and inputs."""

    yours: float
    split: float
    redirected: float
    stops: float
    second: float
    asked: float
    marks: tuple[str, ...]
    inputs: tuple[tuple[str, str], ...]
    #: ward's tax on the opponents (INFO; the own body's reading alone holds one)
    tax: float = 0.0


@dataclass(frozen=True)
class _Stay:
    """A copy's weights by own turn as built and protected, and the answers
    stopped."""

    base: tuple[tuple[int, float], ...]
    kept: tuple[tuple[int, float], ...]
    stops: float


def _armor(link: ProtectionLink) -> bool:
    """An Aura's printed umbra armor on the creature it enchants (CR 702.89a): it
    stops the first destruction, and goes."""
    return (
        link.verb == _UMBRA
        and link.protects == _ATTACHED_GRANT
        and link.delivery == _PRINTED_ON
    )


def _sizes(link: ProtectionLink) -> bool:
    """Whether the measured causes read what ``link`` stops: a sized verb, umbra
    armor, a static's whole shield of the card's own body, or of all noncombat
    damage to your other creatures."""
    if link.verb != _PREVENT:
        return link.verb in SIZED or _armor(link) or _by_share(link)
    if link.protects == _GROUP_WHO:
        return link.others and link.shield == "noncombat"
    return bool(link.shield) and link.protects == "self"


def unsized_word(link: ProtectionLink, card: dict) -> str:
    """Why the number reads ``link`` at 0 (``""``: it is sized)."""
    word = pr.link_word(link)
    if word == pr.CAST_LOCK_WORD:
        return cast_lock_word(link)
    if word == pr.ONE_SHOT:
        # the save number imports this module: read it at call time
        from mtg_utils._analysis.links import save_impact

        return save_impact.save_word(link, card)
    if word == pr.A_GRANT:
        return grant_word(link, card)
    if word == pr.CANT_BE_COUNTERED:
        return uk.why(link, card)
    if word != pr.OWN_BODY:
        return word
    if link.back_face:
        return BACK_FACE
    if link.conditional:
        if link.seldom:
            return SELDOM_HOLDS
        return ARRIVAL_TURN if link.condition == _ENTERED else CONDITIONAL
    if link.verb in _WARDS and ward_word(link):
        return ward_word(link)
    if (link.quality or link.verb == "protection") and not _by_share(link):
        return QUALITY
    if link.once and link.counters:
        return SHIELD
    if not _sizes(link) or link.once:
        return NOT_READ
    body = card_body(card)
    if bp.kind_of(body) is None:
        if body.creature:
            return UNREAD_BODY
        # a spell has no stay of its own to protect
        return SPELL_STAY if stays_as(card) == "spell" else NONCREATURE
    return ""


#: The windows a cast lock closes that the cast rates read: your own turn
#: (``theirs/other``), and "only as a sorcery", whose closed casts include
#: every one on your turn (CR 307.1, 117.1a; read as that floor).
_LOCK_WINDOWS: dict[str, tuple[str, ...]] = {
    "DuringYourTurn": (),
    "NotSorcerySpeed": (LOCK_FLOOR,),
}


def cast_lock_word(link: ProtectionLink) -> str:
    """Why a cast lock reads 0 (``""``: it is read): another face's, under a
    condition, on your own or every player's casts, or a window the cast rates do
    not split."""
    if link.back_face:
        return BACK_FACE
    if link.conditional:
        return LOCK_CONDITIONAL
    if link.locks != "Opponents":
        return LOCK_OWN if link.locks == "Controller" else LOCK_EVERYONE
    if link.window not in _LOCK_WINDOWS:
        return LOCK_WINDOW
    return ""


def cast_lock(link: ProtectionLink, card: dict, board: Board) -> Part:
    """A read cast lock's events per seen copy: each opponent's mean casts on
    your own turns while the card is out (``cost_impact``'s reading of the
    cast-rate file, the arrival turn 0), times the opponents; quick pass."""
    value = _cast_rates(card, board, "theirs", "all", "mean", "own") * board.opponents
    return Part(link.unit, link.ability, link.verb, value=value, status=qp.QUICK)


def lock_words(link: ProtectionLink, board: Board) -> tuple[str, ...]:
    """A read cast lock's words: its input, its floor, the opponents carried."""
    carried = (OPPONENTS_CARRIED,) if board.opponents > 1 else ()
    return (LOCK_READ, THEIRS_FLOOR, *_LOCK_WINDOWS[link.window], *carried)


def _static_of(link: ProtectionLink) -> ProtectionLink:
    """An equip's mirror read as the static it copies (its unit)."""
    return replace(link, unit=link.mirrors, mirrors="")


def _paired(
    link: ProtectionLink, card: dict, *, lifted: bool = False
) -> BoostLink | None:
    """The card's boost static of the grant's unit that grants its keyword to a
    group or to the creature it is attached to (who it reaches, its side, its
    narrowing: the boost link's facts); with ``lifted``, its condition lifted
    (``quick_pass.lifted``)."""
    b = next(
        (
            b
            for b in card_boost_links(card)
            # a printed keyword's armor is on whom the card's own static reaches
            if (_armor(link) or b.unit == link.unit)
            and link.token == bool(b.token)
            and (b.verb == _STATIC_VERB or link.token)
            and b.held in (STATIC, ATTACHED)
            and (b.who in (_GROUP_WHO, _BEARER_WHO) or link.token)
            and (_armor(link) or link.token or link.verb in folded_keywords(b))
        ),
        None,
    )
    if b is None and _armor(link):
        # an Aura that gives its creature nothing but its armor
        b = BoostLink(
            card=link.card,
            rule=link.rule,
            verb=_STATIC_VERB,
            held=ATTACHED,
            who=_BEARER_WHO,
            side="yours",
            delivery="static",
            repeatable=True,
            unit=link.unit,
        )
    if b is None and link.protects == _GROUP_WHO and _sizes(link) and link.shield:
        # a shield is no boost: whom it reaches is its own filter's (your others)
        b = BoostLink(
            card=link.card,
            rule=link.rule,
            verb=_STATIC_VERB,
            held=STATIC,
            who=_GROUP_WHO,
            side=link.whose,
            others=link.others,
            delivery="static",
            repeatable=True,
            unit=link.unit,
        )
    return qp.lifted(b) if lifted and b is not None else b


def _by_share(link: ProtectionLink) -> bool:
    """Whether a quick-pass row reads ``link``'s quality as a share of the answers."""
    return link.quality.startswith(_SHARED)


#: The one condition value (``data/general_inputs.json``): a quality no share counts.
ONE_CONDITION = float(_figure("condition", "value"))


@functools.cache
def answers_by_type_input() -> Mapping[str, Any]:
    """The share of limited's aimed answers that have each card type
    (``data/answers_by_type.json``: this repo's removal figures by play)."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/answers_by_type.json")
    return json.loads(path.read_text(encoding="utf-8"))


#: A quality that is a card type or a creature type, and the one a fight is made of.
_OF_A_TYPE, _OF_CREATURES = "CardType:", "CardType:creatures"


def _answers_with(quality: str, row: Mapping[str, Any]) -> float | None:
    """The share of the opponents' aimed answers that have ``quality`` (CR 702.16a,
    702.11d): stated by ``row``, S2.1 (a colour), counted for a card type
    (:func:`answers_by_type_input`), 0 for a creature type, which hardly any answer has;
    ``None`` where nothing says it."""
    stated = row["share_of"].get(quality)
    share = answers_by_type_input()["share"].get(quality) if stated is None else stated
    if share is not None:
        return float(share)
    kind = quality.removeprefix(_OF_A_TYPE)
    return 0.0 if kind != quality and _singularize(kind) in CREATURE_TYPES else None


def _quality_share(links: Sequence[ProtectionLink], row: Mapping[str, Any]) -> float:
    """The share of the answers that have one of the links' qualities, each quality
    once (:func:`_answers_with`), never above all of them (every other row: all); one
    nothing says a share for at the one condition value, and so protection from
    creatures on the card's own body: that reading holds its fights too, which the
    aimed answers say nothing of."""
    if row["formula"] != _QUALITY_ROW:
        return 1.0
    found: dict[str, float] = {}
    for link in links:
        quality = link.quality.removeprefix(_SHARED)
        fights = link.protects == "self" and quality == _OF_CREATURES
        share = None if fights else _answers_with(quality, row)
        found[quality] = ONE_CONDITION if share is None else share
    return min(1.0, sum(found.values()))


def _given_quality(link: ProtectionLink) -> ProtectionLink:
    """``link``, a protection or hexproof from a quality given to another creature, as
    its share of the answers is read: what is aimed alone, as a plain hexproof there
    (CR 702.11b, 702.16b); a block, a sweep's damage and a death in combat that a
    protection stops too are unread (LOW: G765 (2))."""
    aimed = tuple(kind for kind in link.stops if kind in pr.AIMED)
    return replace(link, quality=f"{_SHARED}{link.quality}", stops=aimed)


def group_share(link: ProtectionLink) -> float | None:
    """The share of the answers a printed quality has that an ability gives your group
    for a turn; ``None`` for one nothing counts a share for."""
    if link.protects != _GROUP_WHO or not link.quality:
        return None
    return _answers_with(link.quality, qp.row(QUALITY_ROW))


#: The row of a quality its controller chooses in answer to the spell (:func:`chosen`).
CHOSEN_ROW = "R2P.G4.w4"


def chosen(link: ProtectionLink) -> float | None:
    """The share of the answers a quality chosen as the ability is used has (CR
    702.16a): its controller names what is aimed at the creature, so all but the
    answers with no colour at all; ``None`` for a quality printed on the card."""
    if link.lasting not in ("activated", "triggered"):
        return None
    share = qp.row(CHOSEN_ROW)["share_of"].get(link.quality)
    return None if share is None else float(share)


def _on_a_creature(card: dict) -> bool:
    """Whether what ``card`` is attached to is a creature: an Aura's Enchant line
    names one (CR 303.4a), or it has none (an Equipment)."""
    types = [t.card_enchant_core_types for t in trees_for(dict(card))]
    return all("Creature" in t for t in types if t)


#: "Permanents you control with counters on them": a counter of any kind.
WITH_COUNTERS = ("Counters:GE:1",)


def _with_counters(card: dict, board: Board, n: float) -> float:
    """How many of ``n`` creatures of yours have a counter on them: the board's stated
    share; at least one where the card itself puts one on a creature every turn."""
    puts = any(
        one.held == bi.COUNTER and one.repeatable and one.who == "one"
        for one in bi.card_boost_links(card)
    )
    return max(n * board.with_counter, min(n, 1.0) if puts else 0.0)


def grant_word(link: ProtectionLink, card: dict, *, lifted: bool = False) -> str:
    """Why the number reads a lasting grant to another creature at 0 (``""``:
    sized: a group of yours, an Equipment's or an Aura's creature); with
    ``lifted``, its static's condition lifted (the quick pass's reading)."""
    if link.mirrors:
        return grant_word(_static_of(link), card, lifted=lifted)
    if link.back_face and not link.token:
        return BACK_FACE
    if link.verb in _WARDS and (not lifted or ward_word(link)):
        return GRANTED_WARD
    if (link.quality or link.verb == "protection") and not _by_share(link):
        return QUALITY
    if not _sizes(link) or (link.once and not _armor(link)):
        return GRANT_NOT_READ
    if link.conditional:
        return CONDITIONAL_GRANT
    if link.protects == "chosen":
        return CHOSEN_GRANT
    if stays_as(card) == _SPELL and not link.token:
        return SPELL_GRANT
    b = _paired(link, card, lifted=lifted)
    if b is None:
        return bi.WHOM_UNREAD if link.protects == _ATTACHED_GRANT else NONCREATURE_GRANT
    if link.protects == _ATTACHED_GRANT:
        if link.token:
            # the token's own creature: whom the ability that makes it names
            return "" if b.side == "yours" and not b.narrowed else bi.WHOM_UNREAD
        if link.verb in _WARDS and not _on_a_creature(card):
            return NONCREATURE_GRANT
        # an Equipment that brings its first creature moves on as any other (row B4.1)
        return bearer_word(b, card, first=_attached_kind(card) == bi.EQUIPMENT)
    if b.side == "theirs":
        return THEIRS_GRANT
    if b.token_unread:
        return boost_word(b)
    narrowed = _narrow_cells(b)[1]
    if narrowed and not (
        lifted
        and narrowed == bi.NO_CELL
        and (b.narrowed == WITH_COUNTERS or bi.share_there(b, card, LIMITED))
    ):
        return narrowed
    if b.conditional:
        return CONDITIONAL_GRANT
    if b.granted:
        return bi.GRANTED
    return ""


def _admits(link: ProtectionLink, kind: str, cause: Mapping[str, Any]) -> bool:
    if kind not in link.stops:
        return False
    if not cause["aimed"] or not link.aimed_by:
        return True
    return link.aimed_by == "anyone" or bool(cause["opponents"])


def stopped(links: Sequence[ProtectionLink], cause: Mapping[str, Any]) -> bool:
    """Whether ``links`` together stop a cause: every kind of answer it can be
    is stopped by one of them (none: never)."""
    kinds = cause["kinds"]
    return bool(kinds) and all(
        any(_admits(link, kind, cause) for link in links) for kind in kinds
    )


def shares(
    links: Sequence[ProtectionLink], kind: str, reading: str, *, aimed: bool = False
) -> tuple[float, ...]:
    """``phi(j)`` by step (the inputs' steps, the last pooling the rest): the
    share of your ``kind`` creatures' departures ``links`` stop (with ``aimed``,
    the aimed causes alone), on the ``reading`` (attributed, split); a sized
    ward stops the causes only it stops at its share ``ward_drop_N`` (slice P5)."""
    rest = tuple(link for link in links if link.verb not in _WARDS)
    phi = _stopped(rest, kind, reading, aimed=aimed)
    for ward in links:
        drop = ward_drop(ward)
        if drop:
            full = _stopped((*rest, ward), kind, reading, aimed=aimed)
            phi = tuple(p + drop * (f - p) for p, f in zip(phi, full, strict=True))
    return phi


def _stopped(
    links: Sequence[ProtectionLink], kind: str, reading: str, *, aimed: bool = False
) -> tuple[float, ...]:
    data = protection_inputs()
    causes = data["causes"]
    return tuple(
        sum(
            share
            for name, share in data["shares"][kind][step][reading].items()
            if stopped(links, causes[name]) and (causes[name]["aimed"] or not aimed)
        )
        for step in data["meta"]["steps"]
    )


def kept_step(
    held: float, stays: float, leaves: float, kept: float
) -> tuple[float, float]:
    """One step of a protected stay: of ``held``, ``stays`` stays and ``leaves``
    leaves, of which the share ``kept`` is stopped; (held after, saved)."""
    saved = held * leaves * kept
    return held * stays + saved, saved


def kept_stay(
    card: dict,
    board: Board,
    phi: Sequence[float],
    holds: Callable[[int, int], float] = lambda _cast, _turn: 1.0,
    counters: int = 0,
) -> _Stay:
    """The copy's weights by own turn as built and on the protected stay (the
    module's formula), on the body family's board, and the answers stopped.
    ``holds``: the share of the copies cast on a turn that still have the protection
    after own turn ``turn`` (all, but for a face-down creature's ward, and the share
    of a round a save an ability brings covers: ``save_impact``). ``counters``: the
    answers it stops before it is gone (a shield counter, CR 122.1c); 0: no limit."""
    on = bp.read_on(board)
    base: dict[int, float] = {}
    kept: dict[int, float] = {}
    stops = 0.0
    for cast, profile in bp.profiles(card, board):
        before: float | None = None
        # the copies by the counters they have spent (one row where none is spent)
        rows = [0.0] * (counters + 1)
        for turn, weight in profile:
            reach = on.reaches[turn]
            out = weight / reach if reach else 0.0
            if before is None:
                rows[0] = out
            else:
                # a front that turns over leaves nothing (``impact.Face``): only the
                # rest of the drop is a departure an answer could be stopped at
                up = board.face.still_up(cast, turn - cast) if board.face else 1.0
                ratio = out / before / up if before and up else 0.0
                share = phi[min(turn - cast, len(phi)) - 1] * holds(cast, turn - 1)
                came = 0.0
                for spent, held in enumerate(rows):
                    stopped_here = 0.0 if counters and spent == counters else share
                    after, saved = kept_step(
                        held * up, ratio, max(0.0, 1 - ratio), stopped_here
                    )
                    rows[spent] = after - saved + came if counters else after
                    came = saved
                    stops += saved * reach
            before = out
            base[turn] = base.get(turn, 0.0) + weight
            kept[turn] = kept.get(turn, 0.0) + sum(rows) * reach
    return _Stay(tuple(sorted(base.items())), tuple(sorted(kept.items())), stops)


def _worth(card: dict, board: Board, turns: Sequence[tuple[int, float]]) -> float:
    return bp.presence(card, board, turns_out=turns).value


def _gain(card: dict, board: Board, stay: _Stay) -> float:
    return _worth(card, board, stay.kept) - _worth(card, board, stay.base)


def _redirected(card: dict, board: Board, stay: _Stay) -> float:
    """Minus the share of your turns with another creature of yours beside this
    one (``Board.untapped_others(1, turn)``: the spread's two or more over one or
    more, the board's own) times the protected worth of each turn."""
    base = dict(stay.base)
    return -_worth(
        card,
        board,
        [
            (turn, board.untapped_others(1, turn) * (weight - base[turn]))
            for turn, weight in stay.kept
        ],
    )


# ── a grant to others (slice P2) ─────────────────────────────────────────────────
def _rows(kind: str) -> tuple[Mapping[str, Any], ...]:
    data = protection_inputs()
    return tuple(data["shares"][kind][step] for step in data["meta"]["steps"])


def _kinds() -> tuple[str, ...]:
    return tuple(protection_inputs()["shares"])


def _kept_shares(
    links: Sequence[ProtectionLink], kind: str, reading: str, *, aimed: bool = False
) -> tuple[float, ...]:
    """``(1 - tau(k, j)) phi(k, j)`` by step: the stopped share of the whole cell,
    the token row in it and never stopped (G221.2)."""
    phi = shares(links, kind, reading, aimed=aimed)
    tau = _TOKEN_OUT[reading]
    return tuple((1 - row[tau]) * p for row, p in zip(_rows(kind), phi, strict=True))


def _pooled(
    links: Sequence[ProtectionLink], kind: str, reading: str, *, aimed: bool = False
) -> float:
    """``sbar(k)``: the stopped departures per creature-turn at risk, the steps
    pooled by their at-risk creature-turns (stated: a group's creatures are of
    every age)."""
    rows = _rows(kind)
    kept = _kept_shares(links, kind, reading, aimed=aimed)
    return sum(
        r["at_risk"] * r["h_dep"] * k for r, k in zip(rows, kept, strict=True)
    ) / sum(r["at_risk"] for r in rows)


def _second(links: Sequence[ProtectionLink], kind: str) -> float:
    """``sbar phibar / (1 - phibar)``: the second order's factor, ``phibar`` the
    stopped share of the departures pooled by departures (INFO)."""
    rows = _rows(kind)
    kept = _kept_shares(links, kind, _ATTRIBUTED)
    phibar = sum(r["dep"] * k for r, k in zip(rows, kept, strict=True)) / sum(
        r["dep"] for r in rows
    )
    if phibar >= 1:
        return 0.0
    return _pooled(links, kind, _ATTRIBUTED) * phibar / (1 - phibar)


def _on_cell(cell: Mapping[str, Any], value: Mapping[str, float]) -> float:
    """``E_cell[f]``: a mix cell's average of a value by body kind (flying and
    neither by band, reach its one kind, the unread share 0)."""
    total = 0.0
    for fly in (_FLYING, _NEITHER):
        for key, share in cell[fly].items():
            if share:
                total += float(share) * value[_kind(_size_of(key), fly)]
    return total + float(cell[_REACH]) * value[_REACH]


def _goes_on(board: Board, turn: int) -> float:
    """``g(u)``: the share of games reaching own turn ``turn`` that reach the
    next (0 past the board's last)."""
    reaches = board.reaches
    if turn + 1 >= len(reaches) or not reaches[turn]:
        return 0.0
    return reaches[turn + 1] / reaches[turn]


def kept_worth(board: Board, turn: int) -> float:
    """``V(t)``: your average creature kept on the opponent's turn after own turn
    ``turn``, at its kind's stock from the next own turn on the board's mix cell,
    times the share of games that go on (:func:`_first_order`'s first-order
    worth, :func:`_goes_on`)."""
    cell = boost_inputs()["mix"]["board"][_turn_key(turn)]
    worth = {k: stock(k, turn + 1) for k in _kinds()}
    return _on_cell(cell, worth) * _goes_on(board, turn)


def _first_order(
    links: Sequence[ProtectionLink],
    rows: Sequence[tuple[int, float, Mapping[str, Any], float]],
) -> tuple[float, float, float, float, float]:
    """(yours, split, redirected, stops, second) over ``rows`` of (own turn,
    creatures protected that turn, their mix cell, the spread share): each kept
    creature at its kind's stock from the next own turn."""
    kinds = _kinds()
    att = {k: _pooled(links, k, _ATTRIBUTED) for k in kinds}
    spl = {k: _pooled(links, k, _SPLIT) for k in kinds}
    aim = {k: _pooled(links, k, _SPLIT, aimed=True) for k in kinds}
    sec = {k: _second(links, k) for k in kinds}
    yours = split = redirected = stops = second = 0.0
    for turn, x, cell, spread in rows:
        worth = {k: stock(k, turn + 1) for k in kinds}
        yours += x * _on_cell(cell, {k: att[k] * worth[k] for k in kinds})
        split += x * _on_cell(cell, {k: spl[k] * worth[k] for k in kinds})
        stops += x * _on_cell(cell, att)
        second += x * _on_cell(cell, {k: sec[k] * worth[k] for k in kinds})
        if spread:
            redirected -= (
                x * spread * _on_cell(cell, {k: aim[k] * worth[k] for k in kinds})
            )
    return yours, split - yours, redirected, stops, second


def _bearer(
    kind: str,
    arrived: int,
    kept: Sequence[float],
    board: Board,
    *,
    spread: bool = False,
    once: bool = False,
) -> tuple[float, float]:
    """An Aura's creature of ``kind`` from the Aura's cast on own turn ``arrived``:
    (the rents its kept stay adds, the answers stopped), read as fresh, by the
    self part's step (:func:`kept_step`) on M-P1's hazards; with ``spread``, each
    turn times the share with another creature of yours (the redirect); with
    ``once``, the first answer stopped spends it (:func:`kept_stay`'s one counter)."""
    reaches = board.reaches
    hazards = tuple(r["h_dep"] for r in _rows(kind))
    held = base = 1.0
    spent = worth = stops = 0.0
    for turn in range(arrived + 1, len(reaches)):
        j = min(turn - arrived, len(kept)) - 1
        h = hazards[j]
        after, saved = kept_step(held - spent, 1 - h, h, kept[j])
        spent = kept_step(spent, 1 - h, h, 0.0)[0] + (saved if once else 0.0)
        held = spent + (after - saved if once else after)
        base, _saved = kept_step(base, 1 - h, h, 0.0)
        share = reaches[turn] / reaches[arrived]
        if spread:
            share *= board.untapped_others(1, turn)
        worth += (held - base) * bp.rent("yours", kind, turn) * share
        stops += saved * share
    return worth, stops


def _aura(
    links: Sequence[ProtectionLink],
    card: dict,
    board: Board,
    rows: Sequence[tuple[int, float]] | None = None,
) -> tuple[float, float, float, float]:
    """(yours, split, redirected, stops) of an Aura's grant: each arrived turn's
    share (``arrival_rows``) with a creature of yours out, on the board-weighted
    mix (G221.3); ``rows``: the own turns an Aura token comes to a creature of yours on
    (:func:`_token_rows`)."""
    kinds = _kinds()
    att = {k: _kept_shares(links, k, _ATTRIBUTED) for k in kinds}
    spl = {k: _kept_shares(links, k, _SPLIT) for k in kinds}
    aim = {k: _kept_shares(links, k, _SPLIT, aimed=True) for k in kinds}
    yours = split = redirected = stops = 0.0
    once = any(_armor(link) for link in links)
    if rows is None:
        rows = [
            (t, share * _count(board, t)["p_at_least_1"])
            for t, share in arrival_rows(card, board)
        ]
    for arrived, x in rows:
        if not board.reaches[arrived]:
            continue
        cell = boost_inputs()["mix"]["board"][_turn_key(arrived)]
        got = {k: _bearer(k, arrived, att[k], board, once=once) for k in kinds}
        yours += x * _on_cell(cell, {k: got[k][0] for k in kinds})
        stops += x * _on_cell(cell, {k: got[k][1] for k in kinds})
        split += x * _on_cell(
            cell, {k: _bearer(k, arrived, spl[k], board, once=once)[0] for k in kinds}
        )
        redirected -= x * _on_cell(
            cell,
            {
                k: _bearer(k, arrived, aim[k], board, spread=True, once=once)[0]
                for k in kinds
            },
        )
    return yours, split - yours, redirected, stops


def _token_rows(
    b: BoostLink, card: dict, board: Board, noted: list[str]
) -> list[tuple[int, float]]:
    """The own turns an Aura token is put on a creature of yours, as the boost number
    reads them (row B4.3): its maker's uses, each where there is such a creature."""
    uses, _once = _profile(b, card, board, noted)
    return [(t, q * pick_reach(b, card, board, t)[0]) for t, q in uses]


def _equips_asked(
    card: dict, board: Board, profile: tuple[tuple[int, float], ...]
) -> float:
    """The equips' mana that had a use (the boost number's ``_asked``, the
    cheapest equip's): asked here only where the boost number prices none
    (G221.1; :func:`_grant` marks which family counts it)."""
    return min(
        (
            got
            for e in card_boost_links(card)
            if _moves_on(e) and (got := _asked(e, card, board, profile))
        ),
        default=0.0,
    )


def _on_your_turn(
    there: Callable[[int], float], card: dict, board: Board
) -> Callable[[int], float]:
    """``there`` for a protection that is there on your own turns alone."""
    gate = gates.Gate(YOUR_TURN, when=gates.AS_YOURS_LEAVES)
    yours = gates.when(gate, printed_value(card), board, stays_as(card))
    return there if yours is None else lambda turn: there(turn) * yours(turn)


def _grant(
    links: Sequence[ProtectionLink],
    card: dict,
    board: Board,
    *,
    lifted: bool = False,
    of: float = 1.0,
) -> _Grant:
    """One sized grant unit's :class:`_Grant` on ``board`` (the module's grant
    formulas); with ``lifted``, its static's condition lifted (the quick pass);
    ``of``: the share of the answers it stops (:func:`_quality_share`)."""
    b = _paired(links[0], card, lifted=lifted)
    if b is None:  # never: a sized grant has its static (:func:`grant_word`)
        return _Grant(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, (), ())
    # a narrowing no cell holds: the whole group's reading at the share it names
    there = None
    counters = lifted and b.narrowed == WITH_COUNTERS
    if lifted and b.narrowed and _narrow_cells(b)[1] == bi.NO_CELL:
        there = None if counters else bi.share_there(b, card, board)
        if there is not None and bi.PUT_THIS_TURN in b.narrowed:
            # it ends with your turn: of what would take yours, the part that comes then
            there = _on_your_turn(there, card, board)
        b = replace(b, narrowed=())
    level = b.asks is not None and b.asks[0] == gates.LEVEL
    at_level = bi.holding(b, card, board) if level else None
    noted: list[str] = []
    here = bp.board_status(board)
    mix = MEASURED if _measured(board) else CARRIED
    count = MEASURED if _measured(board) else STATED
    shares_status = str(protection_inputs()["meta"]["boards"][board.name])
    spread = here if here == MEASURED else STATED
    marks = [TOKENS_IN, NEVER_STOPPED]
    inputs: list[tuple[str, str]] = [(SHARES, shares_status)]
    asked = second = 0.0
    token = links[0].token
    if token or (
        links[0].protects == _ATTACHED_GRANT and _attached_kind(card) == bi.AURA
    ):
        rows = _token_rows(b, card, board, noted) if token else None
        yours, split, redirected, stops = _aura(links, card, board, rows)
        marks.append(UNDER_READ)
        inputs += [
            (CAST, spread),
            (bi.COUNT, count),
            (bi.MIX, mix),
            (RENTS, here),
            (bi.ON_AVERAGE, STATED),
            (FRESH_BEARER, STATED),
            (SPREAD, spread),
            (SAME_WORTH, STATED),
        ]
    else:
        profile, _once = _profile(b, card, board, noted)
        if links[0].protects == _ATTACHED_GRANT:
            rows = [
                (
                    turn,
                    w * _count(board, turn)["p_at_least_1"] * _goes_on(board, turn),
                    boost_inputs()["mix"]["board"][_turn_key(turn)],
                    board.untapped_others(1, turn),
                )
                for turn, w in profile
            ]
            if bi.boosted(card, board).asked:
                marks.append(EQUIPS_BOOSTS)
            else:
                asked = _equips_asked(card, board, profile)
            if asked:
                marks.append(bi.EQUIP_ASKED)
            inputs += [
                (bi.ON_AVERAGE, STATED),
                (EQUIPPED, STATED),
                (SPREAD, spread),
                (SAME_WORTH, STATED),
            ]
            if asked:
                inputs += [(bi.EQUIPS, STATED), (bi.EQUIP_PRICE, STATED)]
        else:
            rows = []
            for turn, w in profile:
                n, cell = group_reach(b, card, board, turn)
                n *= there(turn) if there else 1.0
                n = _with_counters(card, board, n) if counters else n
                n *= at_level(turn) if at_level else 1.0
                rows.append((turn, w * n * _goes_on(board, turn), cell, 0.0))
            marks += [CREATURES_ONLY, GROUP_REDIRECT]
            inputs += bi.narrowed_rows(b, board)
        yours, split, redirected, stops, second = _first_order(links, rows)
        inputs += [
            (bi.COUNT, count),
            (bi.MIX, mix),
            (bi.STOCKS, here),
            (POOLED_STEPS, STATED),
            (FIRST_ORDER, STATED),
        ]
    share = of * chance(_as_life(b), note=noted.append)
    if any(link.verb == _INDESTRUCTIBLE for link in links):
        marks.append(COMBAT_READ)
    if any(link.verb == _SHROUD for link in links):
        marks.append(SHROUD_COST)
    if b.side == "either":
        marks.append(bi.EITHER)
    if b.side == "each":
        marks.append(bi.ANTHEM_THEIRS)
    inputs += [(SPLIT, STATED)]
    inputs += [
        (name, input_status(name, board, _as_life(b)) or STATED)
        for name in dict.fromkeys(noted)
    ]
    return _Grant(
        yours=yours * share,
        split=split * share,
        redirected=redirected * share,
        stops=stops * share,
        second=second * share,
        asked=asked,
        marks=tuple(marks),
        inputs=tuple(dict.fromkeys(inputs)),
    )


def _grant_units(card: dict) -> dict[str, tuple[ProtectionLink, ...]]:
    """The card's sized grants by unit (an equip's mirror counted on its
    static, never again)."""
    units: dict[str, list[ProtectionLink]] = {}
    for link in pr.card_protection_links(card):
        if (
            link.protects != "self"
            and not link.mirrors
            and link.verb not in (uk.VERB, pr.CAST_LOCK)
            and pr.link_word(link) != pr.ONE_SHOT
            and not unsized_word(link, card)
        ):
            units.setdefault(link.unit, []).append(link)
    return {unit: tuple(links) for unit, links in units.items()}


def _sized(card: dict) -> tuple[ProtectionLink, ...]:
    return tuple(
        link
        for link in pr.card_protection_links(card)
        if link.protects == "self"
        and pr.link_word(link) != pr.ONE_SHOT
        and not unsized_word(link, card)
    )


# ── the quick pass (decision 80: ``quick_pass``) ─────────────────────────────────


def _granted(link: ProtectionLink) -> bool:
    return pr.link_word(link) == pr.A_GRANT


def _quick_row(link: ProtectionLink, card: dict) -> Mapping[str, Any] | None:
    """The quick-pass row that reads ``link``'s word (its condition admitted, and
    its grant's static's too), ``None`` where none does."""
    word = unsized_word(link, card)
    if not word:
        return None
    if word == ARRIVAL_TURN:
        return qp.row(ARRIVAL_ROW)
    if word == SELDOM_HOLDS:
        # the step is said for the very conditions the table's ``out`` keeps from .7
        row = qp.row(SELDOM_ROW)
        if link.seldom == own_limits.UNCOUNTED:
            return row
        turns = bp.weights(card, LIMITED)
        held = sum(
            w
            * (having.chance(link.seldom, 1, LIMITED, t, out=False, itself=False) or 0)
            for t, w in turns
        )
        return {**row, "factor": {"value": held / sum(w for _t, w in turns)}}
    if word == CONDITIONAL and ward_word(link) == WARD_ABOVE:
        # its ward is a row's own too: the condition's row, the ward as that row says
        return qp.row_for(qp.PROTECTION, word, link)
    b = _paired(_static_of(link) if link.mirrors else link, card)
    row = qp.row_for(qp.PROTECTION, word, link, *([b] if b is not None else []))
    return row if row is not None and row["formula"] in _READ_HERE else None


def _as_the_row_reads(link: ProtectionLink, row: Mapping[str, Any]) -> ProtectionLink:
    """``link`` as its row sizes it: a ward paid otherwise as the row's mana ward (its
    ``ward_as`` by the tax's tag, ``other`` for every other), a shield counter as one
    that stops its count, else its condition lifted."""
    if row["formula"] == _WARD_ROW:
        by = row["ward_as"]
        return replace(link, tax=_MANA_TAX, tax_mana=int(by.get(link.tax, by["other"])))
    if row["formula"] == _SHIELD_ROW:
        return replace(link, once=False)
    if row["formula"] == _QUALITY_ROW:
        if _granted(link):
            return _given_quality(link)
        return replace(link, quality=f"{_SHARED}{link.quality}")
    lifted = qp.lifted(link)
    if lifted.verb in _WARDS and ward_word(lifted) == WARD_ABOVE:
        above = qp.row_for(qp.PROTECTION, WARD_ABOVE, lifted)
        return _as_the_row_reads(lifted, above) if above is not None else lifted
    return lifted


def _lifted_part(
    link: ProtectionLink, card: dict, board: Board, share: float = 1.0
) -> Part:
    """``link``'s reading with its condition lifted (its own static's for a grant):
    its points alone, as :func:`link_protected` reads a sized link (``share``: of the
    answers it stops, :func:`_quality_share`)."""
    granted = _granted(link)
    word = grant_word(link, card, lifted=True) if granted else unsized_word(link, card)
    if word:
        return Part(link.unit, link.ability, link.verb, word=word)
    if granted:
        unit = _quick_units(card)[link.mirrors or link.unit]
        got = _grant(unit, card, board, lifted=True, of=share)
        return Part(link.unit, link.ability, link.verb, value=got.yours, status=STATED)
    got = _self_reading(card, board, (link,), share)
    return Part(link.unit, link.ability, link.verb, value=got.yours, status=STATED)


def _quick_read(link: ProtectionLink, card: dict, board: Board) -> Part | None:
    """A quick-pass row's reading of ``link`` (``quick_pass.quick`` of its lifted
    reading), ``None`` where no row reads it or the lifted link is still unsized."""
    row = _quick_row(link, card)
    if row is None:
        return None
    read = _as_the_row_reads(link, row)
    # a grant's figure is its unit's: "protection from red and from blue" together
    given = _granted(link) and row["formula"] == _QUALITY_ROW
    unit = _quick_units(card).get(link.mirrors or link.unit) if given else None
    share = _quality_share(unit or (link,), row)
    if not share and not unsized_word(read, card):
        return Part(link.unit, link.ability, link.verb, word=NO_SUCH_ANSWER)
    got = _lifted_part(read, card, board, share)
    if not got.value or got.word:
        return None
    if (held := _held(read, row, card, board)) is None:
        return qp.quick(got, row)
    return qp.marked(replace(got, value=got.value * held), row)


def _quick_links(
    card: dict,
) -> tuple[tuple[ProtectionLink, Mapping[str, Any]], ...]:
    """The card's links a quick-pass row reads, each lifted, with its row (an
    equip's mirror counted on its static; a lifted link still unsized left out)."""
    out = []
    for link in pr.card_protection_links(card):
        row = None if link.mirrors else _quick_row(link, card)
        if row is None:
            continue
        lk = _as_the_row_reads(link, row)
        word = (
            grant_word(lk, card, lifted=True)
            if _granted(lk)
            else unsized_word(lk, card)
        )
        if not word and _quality_share((lk,), row):
            out.append((lk, row))
    return tuple(out)


def _quick_units(card: dict) -> dict[str, tuple[ProtectionLink, ...]]:
    """The card's quick grants by unit, their conditions lifted."""
    units: dict[str, list[ProtectionLink]] = {}
    for link, _row in _quick_links(card):
        if link.protects != "self":
            units.setdefault(link.unit, []).append(link)
    return {unit: tuple(links) for unit, links in units.items()}


def _ward_note(card: dict, row: Mapping[str, Any]) -> str:
    """The mark of a ward paid otherwise: life's (a tax ``ward_as`` names) its own."""
    life = any(
        link.verb in _WARDS and link.protects == "self" and link.tax in row["ward_as"]
        for link in pr.card_protection_links(card)
    )
    return WARD_LIFE_AS_READ if life else WARD_AS_READ


def _held(
    link: ProtectionLink, row: Mapping[str, Any], card: dict, board: Board
) -> float | None:
    """How often what a lifted ``link`` waits for is there where the row reads it at the
    one condition value and a file counts it (``gates.share``: during your turn, two
    creatures dead this turn), or it is counted from the events of the card's own lines
    (``fed.tally_share``); ``None`` for any other row or condition."""
    if row["factor"].get("ref") != ["condition", "value"]:
        return None
    asked = replace(link, conditional=True)
    share = gates.share(asked, card, board)
    return fed.tally_share(asked, card, board) if share is None else share


def tallied_words(card: dict, board: Board) -> tuple[str, ...]:
    """What a lifted link's figure says where its condition is counted from the events
    of the card's own lines (``fed.tally_word``), each once."""
    words = {
        fed.tally_word(link, card, board): None
        for link, row in _quick_links(card)
        if gates.share(replace(link, conditional=True), card, board) is None
        and _held(link, row, card, board) is not None
    }
    return tuple(filter(None, words))


def _scaled(
    got: _Grant, row: Mapping[str, Any], card: dict, held: float | None
) -> _Grant:
    """``got`` as a quick-pass reading: its points and answers stopped times the
    row's factor, or how often its condition is counted there (:func:`_held`), the row's
    id among its inputs (``quick_pass.quick``)."""
    f = qp.factor(row) if held is None else held
    noted = SHIELD_SPENT if row["formula"] == _SHIELD_ROW else ""
    if row["formula"] == _WARD_ROW:
        noted = _ward_note(card, row)
    return replace(
        got,
        marks=(*got.marks, *([noted] if noted else [])),
        yours=got.yours * f,
        split=got.split * f,
        redirected=got.redirected * f,
        stops=got.stops * f,
        second=got.second * f,
        # what a ward paid otherwise costs them is no mana: unread
        tax=0.0 if row["formula"] == _WARD_ROW else got.tax * f,
        inputs=(*got.inputs, (str(row["id"]), qp.QUICK)),
    )


def _quick_grants(card: dict, board: Board) -> dict[str, _Grant]:
    """The card's quick-pass readings as grant units, apart from the sized ones
    (keyed ``quick pass|<unit>``): its lasting keywords on its own body together,
    and each grant unit, their conditions lifted, times the row's factor."""
    out: dict[str, _Grant] = {}
    pairs = _quick_links(card)
    own: dict[
        tuple[str, float | None], list[tuple[ProtectionLink, Mapping[str, Any]]]
    ] = {}
    for link, row in pairs:
        if link.protects == "self":
            held = _held(link, row, card, board)
            own.setdefault((str(row["id"]), held), []).append((link, row))
    for (row_id, held), read in own.items():
        links = tuple(link for link, _row in read)
        got = _self_reading(card, board, links, _quality_share(links, read[0][1]))
        apart = "" if held is None else f"|{links[0].unit}"
        out[f"{qp.QUICK}|self|{row_id}{apart}"] = _scaled(got, read[0][1], card, held)
    rows = {link.unit: (row, _held(link, row, card, board)) for link, row in pairs}
    for unit, unit_links in _quick_units(card).items():
        row, held = rows[unit]
        of = _quality_share(unit_links, row)
        got = _grant(unit_links, card, board, lifted=True, of=of)
        out[f"{qp.QUICK}|{unit}"] = _scaled(got, row, card, held)
    return out


def link_protected(
    link: ProtectionLink,
    card: dict,
    board: Board,
    grants: Mapping[str, _Grant] | None = None,
) -> Part:
    """One link's :class:`Part` on ``board``: its points alone on the attributed
    shares (a grant: its unit's, an equip's mirror its static's; ``grants`` the
    card's sized grant units where already read); a quick-pass row's reading
    where one reads its word (decision 80); 0 with its word where unsized."""
    quick = _quick_read(link, card, board)
    if quick is not None:
        return quick
    word = unsized_word(link, card)
    if word:
        paired = _paired(_static_of(link) if link.mirrors else link, card)
        word = qp.out_word(qp.PROTECTION, word, link, *([paired] if paired else []))
        return Part(link.unit, link.ability, link.verb, word=word)
    if link.verb == pr.CAST_LOCK:
        return cast_lock(link, card, board)
    if link.verb == uk.VERB:
        value, status, word = uk.link_value(link, card, board)
        return Part(
            link.unit, link.ability, link.verb, value=value, status=status, word=word
        )
    if pr.link_word(link) == pr.ONE_SHOT:
        # the save number imports this module: read it at call time
        from mtg_utils._analysis.links import save_impact

        got = save_impact.link_save(link, card, board)
        value, status, word = got.points, got.status, got.word
        return Part(
            link.unit, link.ability, link.verb, value=value, status=status, word=word
        )
    if link.protects != "self":
        unit = link.mirrors or link.unit
        got = (grants or {}).get(unit) or _grant(_grant_units(card)[unit], card, board)
        return Part(link.unit, link.ability, link.verb, value=got.yours, status=STATED)
    kind = str(bp.kind_of(card_body(card)))
    stay = kept_stay(card, board, shares((link,), kind, _ATTRIBUTED))
    part = Part(
        link.unit,
        link.ability,
        link.verb,
        value=_gain(card, board, stay),
        status=WARD_STATUS if ward_drop(link) else bp.board_status(board),
    )
    return bp.on_its_body(part, card)


def protected(card: dict, board: Board) -> Protected:
    """``card``'s protection number on ``board`` (the module's formula): its sized
    links together, the split and redirected parts apart, the answers stopped
    beside, every link's :class:`Part`."""
    links = pr.card_protection_links(card)
    grants = _quick_grants(card, board) | {
        unit: _grant(unit_links, card, board)
        for unit, unit_links in _grant_units(card).items()
    }
    parts = tuple(link_protected(link, card, board, grants) for link in links)
    words = tuple(dict.fromkeys(p.word for p in parts if p.word))
    own = replace(
        _with_kept(
            card,
            board,
            _with_saves(card, board, _protected_self(card, board, parts, words)),
        ),
        locks=sum(p.value for p in parts if p.verb == pr.CAST_LOCK),
    )
    if not grants:
        return own
    return Protected(
        yours=own.yours + sum(g.yours for g in grants.values()),
        split=own.split + sum(g.split for g in grants.values()),
        redirected=own.redirected + sum(g.redirected for g in grants.values()),
        stops=own.stops + sum(g.stops for g in grants.values()),
        status=qp.QUICK
        if any(s == qp.QUICK for g in grants.values() for _n, s in g.inputs)
        else STATED,
        parts=parts,
        words=words,
        marks=tuple(
            dict.fromkeys([*own.marks, *(m for g in grants.values() for m in g.marks)])
        ),
        inputs=tuple(
            dict.fromkeys(
                [*own.inputs, *(r for g in grants.values() for r in g.inputs)]
            )
        ),
        second=sum(g.second for g in grants.values()),
        asked=min((g.asked for g in grants.values() if g.asked), default=0.0),
        kept=own.kept,
        kills=own.kills,
        life=own.life,
        damage=own.damage,
        locks=own.locks,
        tax=own.tax + sum(g.tax for g in grants.values()),
        uncountered=own.uncountered,
    )


def _with_kept(card: dict, board: Board, own: Protected) -> Protected:
    """``own`` with the card's "can't be countered" (slice P4,
    ``uncounterable_impact.kept``): its kept points added to ``yours``, a group's
    counters dodged to the answers stopped, every kept part beside."""
    got = uk.kept(card, board)
    if not got.status:
        return own
    return replace(
        own,
        yours=own.yours + got.points,
        stops=own.stops + got.dodged,
        status=uk.worst(own.status, got.status),
        inputs=tuple(dict.fromkeys([*own.inputs, *got.inputs])),
        uncountered=got.parts,
    )


def _with_saves(card: dict, board: Board, own: Protected) -> Protected:
    """``own`` with the card's one-shot saves (slice P3a, ``save_impact.saves``):
    their points added to ``yours``, their events beside."""
    # the save number imports this module: read it at call time
    from mtg_utils._analysis.links import save_impact

    got = save_impact.saves(card, board)
    if not got.status:
        return own
    return replace(
        own,
        yours=own.yours + got.points,
        status=uk.worst(own.status, got.status),
        marks=tuple(dict.fromkeys([*own.marks, *got.marks])),
        inputs=tuple(dict.fromkeys([*own.inputs, *got.inputs])),
        kept=got.kept,
        kept_status=got.status,
        kills=got.kills,
        life=got.life,
        damage=got.damage,
    )


def _protected_self(
    card: dict, board: Board, parts: tuple[Part, ...], words: tuple[str, ...]
) -> Protected:
    """The card's own body's part (slice P1): its sized links together."""
    sized = _sized(card)
    if not sized:
        return Protected(0.0, 0.0, 0.0, 0.0, "", parts, words)
    got = _self_reading(card, board, sized)
    own = Protected(
        yours=got.yours,
        split=got.split,
        redirected=got.redirected,
        stops=got.stops,
        status=WARD_STATUS
        if any(ward_drop(link) for link in sized)
        else bp.board_status(board),
        parts=parts,
        words=words,
        marks=got.marks,
        inputs=got.inputs,
        tax=got.tax,
    )
    return bp.on_its_body(own, card)


def _turn_it_entered(card: dict) -> Callable[[int], float]:
    """How much of the round the rest of the turn it entered holds. Cast on your own
    turn, the share of the round's opposing instants and sorceries that fall there; with
    flash it comes on theirs, half a round, as a save its arrival brings."""
    from mtg_utils._analysis.links.ability_boost_impact import ability_boost_rates

    if "Flash" in (card.get("keywords") or ()):
        half = ability_boost_rates()["read"]["half_round"]["turn"]["own"]
        return lambda _turn: half

    def share(turn: int) -> float:
        yours, theirs = (
            float(by[min(turn, len(by)) - 1])
            for by in (
                own_cast_rates_input()["theirs"][window]["instant_sorcery"]["mean"]
                for window in ("other", "own")
            )
        )
        return yours / (yours + theirs)

    return share


def _self_reading(
    card: dict, board: Board, links: Sequence[ProtectionLink], share: float = 1.0
) -> _Grant:
    """The card's own body's reading of ``links`` together (slice P1's formula; of what
    they stop, ``share``: :func:`_quality_share`):
    its points on the attributed shares, the busy turns' split, the redirected
    answer, the answers stopped, marks and inputs."""
    kind = str(bp.kind_of(card_body(card)))
    status = bp.board_status(board)
    counters = sum(link.counters for link in links)
    holds: dict[str, Any] = {}
    if all(link.condition == _ENTERED for link in links):
        there = _turn_it_entered(card)
        holds["holds"] = lambda cast, turn: there(turn) if turn == cast else 0.0

    def stay(reading: str, *, aimed: bool = False) -> _Stay:
        phi = [share * p for p in shares(links, kind, reading, aimed=aimed)]
        return kept_stay(card, board, phi, counters=counters, **holds)

    attributed = stay(_ATTRIBUTED)
    split = stay(_SPLIT)
    aimed = stay(_SPLIT, aimed=True)
    gain = _gain(card, board, attributed)
    marks = [GROSS, TOKEN_OUT, NEVER_STOPPED]
    wards = [link for link in links if ward_drop(link)]
    inputs = [
        (SHARES, status),
        (STAY, status),
        (RENTS, status),
        (SPLIT, STATED),
        (SPREAD, status if status == MEASURED else STATED),
        (SAME_WORTH, STATED),
    ]
    tax = 0.0
    for ward in wards:
        data = ward_inputs()["ward"][str(ward.tax_mana)]
        alone = kept_stay(card, board, shares((ward,), kind, _ATTRIBUTED))
        tax += alone.stops / ward_drop(ward) * float(data["mana_per_cast"])
        if data["thin"]:
            word = ward_thin(str(ward.tax_mana), data)
            marks.append(word)
            inputs.append((word, WARD_STATUS))
    if wards:
        inputs.append((WARD_SHARE, WARD_STATUS))
        if board.name != "limited":
            marks.append(WARD_TARGETS)
    if any(
        link.verb == "indestructible" or (link.shield and pr.COMBAT in link.stops)
        for link in links
    ):
        marks.append(COMBAT_READ)
    if any(link.verb == _SHROUD for link in links):
        marks.append(SHROUD_COST)
    return _Grant(
        yours=gain,
        split=_gain(card, board, split) - gain,
        redirected=_redirected(card, board, aimed),
        stops=attributed.stops,
        second=0.0,
        asked=0.0,
        marks=tuple(dict.fromkeys(marks)),
        inputs=tuple(inputs),
        tax=tax,
    )


__all__ = [
    "UNIT",
    "WORDS",
    "Part",
    "Protected",
    "grant_word",
    "kept_stay",
    "kept_step",
    "kept_worth",
    "link_protected",
    "protected",
    "protection_inputs",
    "shares",
    "stopped",
    "unsized_word",
    "ward_drop",
    "ward_inputs",
    "ward_word",
]
