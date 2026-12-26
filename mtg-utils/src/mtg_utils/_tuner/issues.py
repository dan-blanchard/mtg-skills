"""Tuning issues — a diagnosis that carries its own remedy.

The scorecard's metrics say what is wrong; an :class:`Issue` also says what the swap
engine may DO about it: a :class:`Remedy` (where the add comes from, which cut pool
pays for it, how candidates are ranked) or ``None`` — nothing to source, the issue
is for the builder to read.

:class:`Sourcing` is the one place that decision is made. The swap engine has three
sourcing paths — the issue loop, the dead-weight drain, the under-sized-deck fill —
and each used to re-decide it (which search a kind gets, whether a Grant-covered role
sources anything); a rule added on one path was forgotten on another. Now all three
read the same answer: an issue's ``remedy``, or :meth:`Sourcing.role_spec` for the
fill pass.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from typing import TYPE_CHECKING, NamedTuple

from mtg_utils._analysis import signal_keys
from mtg_utils._analysis.budgets import events_row
from mtg_utils._analysis.card_reads import makes_tokens_repeatedly
from mtg_utils._analysis.commander_need import satisfies
from mtg_utils._analysis.lanes import TOKEN_SUBTYPE_PAYOFF_KEYS
from mtg_utils._analysis.links.deaths import DeathWait, card_death_waits
from mtg_utils._analysis.links.impact import Board, as_a_label, bodies, impact
from mtg_utils._analysis.links.labels import (
    makes_you_sacrifice,
    pays_off_your_sacrifice,
)
from mtg_utils._analysis.multipliers import Commander, multiplier_reasons
from mtg_utils._analysis.roles import ROLE_SEARCH, protects
from mtg_utils._analysis.signal_specs import (
    _TOKEN_DOUBLER_EXTRA,
    Serve,
    SignalSpec,
    avenue_spec_for,
)
from mtg_utils._card_ir.crosswalk import token_doubler_kinds
from mtg_utils._card_ir.crosswalk.reads import (
    filter_predicates,
    trigger_def_event,
    watches_itself,
)
from mtg_utils._card_ir.trees import trees_for
from mtg_utils._tuner.metrics import CALIBRATION_GAME, _cares_keys, is_wincon_card
from mtg_utils.card_classify import (
    classifying_type_line,
    is_creature_or_planeswalker,
)
from mtg_utils.combo_search import ends_the_game
from mtg_utils.deck import split_type_line

if TYPE_CHECKING:
    from collections.abc import Collection, Mapping, Sequence

    from mtg_utils._tuner.classify import CardClass
    from mtg_utils.formats import Game


#: Each template row's search. A counted role is sourced by the search ``roles``
#: exports beside the predicate it counts by (``roles.ROLE_SEARCH``, ADR-0051), so
#: "fills the role" and "suggested for the role" cannot drift; the constructed /
#: limited rows that are plain facts (type line, mana value) are sourced by the
#: same fact: a creature, a card at that cost.
ROW_SEARCH: dict[str, dict] = {
    **ROLE_SEARCH,
    "creatures": {"card_type": "Creature"},
    "two_drops": {"cmc_min": 2, "cmc_max": 2},
    "three_drops": {"cmc_min": 3, "cmc_max": 3},
}
# Protection is SOURCED by the same preset ``roles.protects`` COUNTS it by (ADR-0051):
# a self-hexproof creature fills no protection slot, so it isn't suggested for one.
PROTECTION_SEARCH = {"preset_names": ("protects-board",)}
WINCON_SEARCH = {"oracle": r"wins the game|an additional combat phase|deals damage"}


def _subtype_words(record: Mapping) -> frozenset[str]:
    """The card's front-face subtypes, lower-cased."""
    _types, subtypes = split_type_line(classifying_type_line(dict(record)))
    return frozenset(s.lower() for s in subtypes)


def _tribe_member_filter(kind: str) -> Callable[..., bool]:
    """A page filter admitting the tribe's members: a creature card of the
    subtype, or a changeling (CR 702.73a: every creature type). A Kindred card
    of the type is no member: Diviner's Wand, a "Kindred Artifact — Wizard
    Equipment", took a Wizard's slot under Nalia, whose party counts only
    creatures (CR 700.8; Party Time, 2026-11-02)."""
    want = kind.lower()

    def member(card: Mapping, **_kw: object) -> bool:
        if "Creature" not in (card.get("type_line") or ""):
            return False
        return want in _subtype_words(card) or "Changeling" in (
            card.get("keywords") or ()
        )

    return member


def _tribe_source(tribe: tuple[str, dict]) -> UpgradeSource:
    """The tribe slot's source (:meth:`Sourcing.tribe_spec`): its page, no
    job, named "a <Kind>"."""
    kind = tribe[0]
    article = "an" if kind[:1].lower() in "aeiou" else "a"
    return UpgradeSource(tribe[1], None, f"{article} {kind}")


#: An Equipment-typed card on any face: what a voltron page drops under a
#: commander whose own suit is Auras (:meth:`Sourcing.avenue`). Every face:
#: Harvest Hand is a voltron card for its back face, Scrounged Scythe, an
#: Equipment, and took Snake Umbra's slot under Ellivere (Virtue and Valor,
#: 2026-11-02).
def _is_equipment(card: Mapping, **_kw: object) -> bool:
    faces = card.get("card_faces") or ()
    return "Equipment" in classifying_type_line(dict(card)) or any(
        "Equipment" in (f.get("type_line") or "") for f in faces
    )


def _is_voltron_spec(spec: SignalSpec) -> bool:
    """A voltron page: its serve types Equipment, or its search is the ``equip``
    preset (the gear-attachers' page, whose serve is the attachers' idents)."""
    return "equipment" in spec.serve.types or "equip" in (
        spec.search.get("preset_names") or ()
    )


def _fodder_lead(card: Mapping) -> tuple[bool, bool]:
    """The polymorph fodder page's order (``swaps._ranked_pool``'s ``_lead``):
    a maker whose token comes every turn (``card_reads.makes_tokens_repeatedly``)
    before a one-shot (Raise the Alarm), and among those one that is no flip
    (Bitterblossom, Goblin Assault) before a creature or planeswalker (Loyal
    Apprentice, Saheeli, Sublime Artificer), which the polymorph reveals too;
    play-rate within each. One body a turn for the polymorph is the plan, and a
    maker that is no flip costs the plan nothing; a two-mana spell is two bodies
    once. Dan's call (2026-11-01) over the instants-and-sorceries page that
    scored one guide add more."""
    record = dict(card)
    return (not makes_tokens_repeatedly(record), is_creature_or_planeswalker(record))


def _event_page_kind(
    makes: Callable[[dict, Board], float],
    pays_off: Callable[[DeathWait], bool],
    board: Board,
    card: dict,
) -> tuple[str, float]:
    """A card's kind on an event theme's page (``swaps._ranked_pool``'s
    ``_kinds``), with the number its kind is ordered by: a ``maker`` of the
    event by how many it is expected to make over a game (the impact number),
    a ``payoff`` waiting for it (no number: the page's own order stands),
    ``fodder`` by the creature tokens it is expected to make
    (``impact.bodies``), or ``other``."""
    made = makes(card, board)
    if made > 0:
        return "maker", made
    if any(pays_off(wait) for wait in card_death_waits(card)):
        return "payoff", 0.0
    made = bodies(card, board)
    return ("fodder", made) if made > 0 else ("other", 0.0)


def _sacrifices_made(card: dict, board: Board) -> float:
    """The sacrifices of your own creatures a card is expected to make over a
    game: the impact number over its sacrifice-outlet links."""
    return impact(card, board, "yours", accepts=makes_you_sacrifice)[0]


def _own_deaths_made(card: dict, board: Board) -> float:
    """The deaths of your own creatures a card is expected to make over a
    game: what a deck built on "whenever a creature you control dies" turns
    on itself."""
    return impact(card, as_a_label(board), "yours", dies=True)[0]


def _waits_for_a_death(wait: DeathWait) -> bool:
    return wait.event == "dies"


#: The themes about an event the links count, by signal key: how a card on
#: the theme's page is sorted into makers, payoffs and fodder, the kinds the
#: page is reordered within (``_kinds``; Dan's decision, 2026-11-29).
EVENT_THEME_KEYS: dict[str, Callable[[Board, dict], tuple[str, float]]] = {
    signal_keys.SACRIFICE_OUTLETS: partial(
        _event_page_kind, _sacrifices_made, pays_off_your_sacrifice
    ),
    signal_keys.SACRIFICE_PAYOFFS: partial(
        _event_page_kind, _sacrifices_made, pays_off_your_sacrifice
    ),
    "death_matters": partial(_event_page_kind, _own_deaths_made, _waits_for_a_death),
}


#: What an upgrade's reason calls a polymorph deck's flip slot
#: (:meth:`Sourcing.flip_spec`): "upgrade a flip: …".
FLIP_SLOT = "a flip"


def _fixed_cost(card: Mapping, **_kw: object) -> bool:
    """Whether the card's cost has no X. A printed mana value counts X as 0 (CR
    202.3e), so Secure the Wastes' {X}{W} reads as one mana and makes no bodies
    at that price."""
    return "{X}" not in (card.get("mana_cost") or "")


#: The ``commander_keeps`` page: the cards that end the turn at instant speed
#: (``end_the_turn|you|instant``), each then read against the commander
#: (:func:`keep_search`).
_KEEP_SERVE = Serve(signal_idents=frozenset({"end_the_turn|you|instant"}))


def _pays_off_tokens_leaving(record: Mapping) -> bool:
    """Whether the commander's own trigger watches its tokens leave or die:
    Zurgo Stormrender's "Whenever a creature token you control leaves the
    battlefield" is paid by the end-step sacrifice of its mobilize tokens, so
    keeping them is no plan — Sundial of the Infinite took Gix, Yawgmoth
    Praetor's slot in Mardu Surge (2026-11-02)."""
    for tree in trees_for(dict(record)):
        for unit in tree.units:
            if unit.origin != "trigger":
                continue
            if trigger_def_event(unit.node) not in ("leaves", "dies", "sacrificed"):
                continue
            valid = getattr(unit.node, "valid_card", None)
            if "Token" in filter_predicates(valid):
                return True
    return False


def keep_search(commanders: Sequence[Mapping]) -> dict | None:
    """The ``commander_keeps`` issue's search, or ``None`` when no commander's
    permanents go at the next end step (``multipliers.Commander``'s
    ``sacrifices_at_end_step``): the end-the-turn page held to the cards that keep
    them every turn (``multipliers``' ``"keep"`` family — Sundial of the
    Infinite under Saheeli, Radiant Creator; CR 725.1b). Every guide whose
    commander makes such tokens adds Sundial (four precons, 2026-10-30)."""
    cmds = [
        cmd
        for cmd, record in zip(map(Commander, commanders), commanders, strict=True)
        if cmd.sacrifices_at_end_step and not _pays_off_tokens_leaving(record)
    ]
    if not cmds:
        return None

    def keeps(card: Mapping, **_kw: object) -> bool:
        return any(
            r.family == "keep" for cmd in cmds for r in multiplier_reasons(card, cmd)
        )

    return {"_serve": _KEEP_SERVE, "_filter": keeps}


#: The key the token doublers emit (``_TOKEN_DOUBLER_EXTRA``'s serve).
_DOUBLER_KEY = "token_doubling"
#: The predefined-token makers (CR 111.10) and the token each makes, an
#: artifact with that subtype: ``treasure_makers`` → Treasure.
_PREDEFINED_TOKEN_KINDS = {
    f"{kind}_makers": kind.title() for kind in TOKEN_SUBTYPE_PAYOFF_KEYS
}


def _doubles_a_kind(card: Mapping, kinds: Collection[tuple[str, str]]) -> bool:
    """Whether ``card``'s token doubling reaches one of ``kinds`` — ``(subtype,
    card type)`` pairs, a Clue's ``("Clue", "Artifact")``, a Gremlin token's
    ``("Gremlin", "Creature")``: a doubler of every token, of that subtype or of
    that card type (``crosswalk.token_doubler_kinds``). Ojer Taq triples only
    creature tokens, so it doubles no Clue. A card whose doubling names no kind
    (a doubler an effect sets up, Kaya, Geist Hunter's -2) passes."""
    found = [k for tree in trees_for(dict(card)) for k in token_doubler_kinds(tree)]
    if not found:
        return True
    return any(
        (not subtypes and not cores) or sub in subtypes or core in cores
        for subtypes, cores in found
        for sub, core in kinds
    )


# Efficiency curve issues → a CMC band to add into, scoped to the deck's main theme.
_EFFICIENCY_BANDS: dict[str, dict] = {
    "thin top-end": {"cmc_min": 6},
    "thin early game": {"cmc_max": 2},
    "top-heavy": {"cmc_max": 3},
}

# Cut pools a remedy may draw from (the swap engine routes ``cut_candidates`` in).
CUT_GENERIC = "generic"  # filler, then low-value, then stranded
CUT_FILLER = "filler"  # filler + low-value only — the dead-weight drain
# The deep lane's least-played members (``swaps.cut_candidates``' last tier):
# the slot a Spine fill, a closer or a game-ending piece may take once the
# generic pool is dry, never an emerging theme's or a value line's.
CUT_LANE = "lane"
# The upgrade slots (``focus``'s ``upgrade_cards``): drawn by the upgrade issue,
# each for a better-played card doing the same job, and — one doing no job — by
# a ``lane_ok`` remedy before a lane slot (``swaps.propose_swaps``).
CUT_UPGRADE = "upgrade"
# The upgrade slots doing no job (``upgrade_job`` is None): a Spine fill, a
# closer or a game-ending piece (``Remedy.lane_ok``) whose own pool is dry takes
# one before a lane slot — the upgrade issue would trade it for a theme card
# anyway (``swaps.propose_swaps``).
CUT_UPGRADE_JOBLESS = "upgrade_jobless"
# The last upgrade slots (``focus``'s ``popular_upgrade_cards``): drawn by the
# upgrade issue only once ``CUT_UPGRADE`` and ``CUT_LANE`` are dry.
CUT_UPGRADE_POPULAR = "upgrade_popular"

# The order a Spine card's job is read in when it holds several roles: the
# scarcer job first (a sweeper that also draws is upgraded as a sweeper).
UPGRADE_ROLE_ORDER = ("board_wipe", "interaction", "card_draw", "ramp")


_CUT_OVER_PREFIX = "over:"


def cut_over(role: str) -> str:
    """The cut pool holding ``role``'s over-band excess (a ``role_over`` trim cuts from
    THAT role, so it isn't derailed onto filler). Also the cut REASON the swap engine
    tags such a card with — one spelling, written here."""
    return f"{_CUT_OVER_PREFIX}{role}"


def over_role(pool_or_reason: str) -> str | None:
    """The role named by a :func:`cut_over` pool / reason, else None."""
    if pool_or_reason.startswith(_CUT_OVER_PREFIX):
        return pool_or_reason.removeprefix(_CUT_OVER_PREFIX)
    return None


class UpgradeSource(NamedTuple):
    """An upgrade's add search (:meth:`Sourcing.upgrade_spec`): the spec, and the
    job the add must do (:func:`upgrade_job` — a template role or
    ``"protection"``), or ``None`` for a card with no job, upgraded on the main
    theme."""

    spec: dict
    job: str | None
    #: What the slot is when it is neither a job nor the theme: a polymorph
    #: deck's flip (:meth:`Sourcing.flip_spec`).
    what: str | None = None

    @property
    def label(self) -> str:
        """The job as the swap's reason names it."""
        if self.what:
            return self.what
        return self.job.replace("_", " ") if self.job else "the main theme"


def polymorph_flip_types(
    commander_idents: Collection[tuple[str, str, str]],
) -> frozenset[str]:
    """The card types a polymorph commander puts onto the battlefield, read off
    its own signals (``read_deck_signals``' ``commander_idents``): the subjects
    of its ``cheat_into_play`` when it also wants fodder (``wants_fodder``, the
    lane's polymorph read). Jace, Multiverse Architect's -3 reveals "until you
    reveal a creature or planeswalker card": Creature and Planeswalker. Empty
    for any other commander."""
    if not any(key == "wants_fodder" for key, _scope, _sub in commander_idents):
        return frozenset()
    return frozenset(
        subject.lower()
        for key, scope, subject in commander_idents
        if key == "cheat_into_play" and scope == "you" and subject
    )


def is_flip(card: Mapping, flip_types: frozenset[str]) -> bool:
    """Whether ``card`` is one the deck's polymorph flips into: its front face
    holds one of ``flip_types``."""
    if not flip_types:
        return False
    types, _subtypes = split_type_line(classifying_type_line(dict(card)))
    return not flip_types.isdisjoint(t.lower() for t in types)


#: The effect concepts that do each template job, for :func:`incidental_job`.
_JOB_CONCEPTS: Mapping[str, frozenset[str]] = {
    "interaction": frozenset(
        {"destroy", "deal_damage", "bounce", "counter", "sacrifice"}
    ),
    "card_draw": frozenset({"draw"}),
    "ramp": frozenset({"ramp"}),
}


def incidental_job(record: Mapping, job: str) -> bool:
    """Whether ``record`` carries ``job`` only as a trigger rider: every unit
    doing the job's effect is a trigger watching something other than the
    card's own entering (Terror of the Peaks' damage when another creature
    enters; Rhystic Study's draw when an opponent casts). A spell, an activated
    ability or a self-ETB (Ravenous Chupacabra, Shriekmaw, Mulldrifter) is the
    job itself. Structure alone cannot tell a payoff rider from an engine —
    both watch other events — so :func:`upgrade_job` asks this only of a card
    serving the deck's plan (``on_plan``): a rider on a main-lane card is the
    plan's payoff, upgraded on the plan; an engine serving no main lane keeps
    its job (measured 2026-10-30: the trigger-origin read alone, C10, called
    Rhystic Study incidental and lost the job pages their best draw)."""
    concepts = _JOB_CONCEPTS.get(job)
    if concepts is None:
        return False
    carriers = [
        unit
        for tree in trees_for(dict(record))
        for unit in tree.units
        if any(c.concept in concepts for c in unit.effects)
    ]
    if not carriers:
        return False
    return all(
        unit.origin == "trigger"
        and not (trigger_def_event(unit.node) == "enters" and watches_itself(unit.node))
        for unit in carriers
    )


def upgrade_job(
    roles: Collection[str],
    record: Mapping,
    *,
    on_plan: bool = False,
    short_rows: Collection[str] = (),
) -> str | None:
    """The one job an upgrade keeps: a card's scarcest template role
    (``UPGRADE_ROLE_ORDER``), else protection, else none. Read the same way for
    the cut and for each candidate, so a counterspell that also draws is never
    a card-draw upgrade. ``on_plan`` says the card serves one of the deck's main
    lanes: then a role it carries only as a trigger rider (:func:`incidental_job`)
    is no job — the card is the plan's payoff with a rider, and its slot is
    upgraded on the plan (the theme or a need page), not the job page —
    unless that job's own row is short (``short_rows``): Synapse Sliver's
    combat draw keeps the card-draw page while Sliver Swarm's draw is two
    short (2026-11-02). Another short row (ramp) says nothing of the rider."""
    for role in UPGRADE_ROLE_ORDER:
        if role in roles and not (
            on_plan and role not in short_rows and incidental_job(record, role)
        ):
            if role == "board_wipe" and not _sweeps_creatures(record):
                continue
            return role
    return "protection" if protects(dict(record)) else None


def _sweeps_creatures(record: Mapping) -> bool:
    """Whether the wipe read sees ``record`` sweep creatures, or can't read it
    (no trees). A board-wipe role it sees no creature sweep in is no wipe job:
    Maelstrom Pulse's "all other permanents with the same name" (a targeted
    kill's tail) went to Massacre Girl under Hazel's tokens, and Dismantling
    Wave's artifact-and-enchantment cycling to Sunfall under Captain America's
    Heroes (2026-11-02); their job is interaction."""
    from mtg_utils._analysis.card_reads import has_trees
    from mtg_utils._analysis.job_quality import read_for

    read = read_for("board_wipe")
    if read is None or not has_trees(dict(record)):
        return True
    features = read.features(dict(record))
    return bool(features) and features.get("creatures", 0) > 0


@dataclass(frozen=True)
class Remedy:
    """What the swap engine does about an issue.

    ``spec`` is the candidate search for the add. ``cut_from`` names the cut pool that
    pays for it. ``spine`` marks a Spine fill: ranked efficiency-first (cheapest
    does-the-job) under the ADR-0040 role-fix guard, where every other add ranks
    synergy-first. ``drain`` marks a multi-swap remedy — dead weight and an
    over-band trim swap until their pool or the swap budget runs out (the upgrade
    slots, sourced per cut through ``spec_for_cut``, always do). The upgrade
    drain and an over-band trim (``cut_from`` an over pool) take each cut
    before its add, which keeps the cut's mana-value band (``swaps.over_band``)."""

    spec: dict
    cut_from: str = CUT_GENERIC
    spine: bool = False
    drain: bool = False
    #: Whether, with ``cut_from`` dry, the add may take a slot from the deep
    #: lane's least-played members (``CUT_LANE``): a Spine fill, a closer, a
    #: game-ending combo piece — the swaps a guide makes at a tribal lane's
    #: expense. An emerging theme or a value line never trades a lane card.
    lane_ok: bool = False
    #: A remedy whose add depends on the cut (the upgrade drain): each cut is
    #: traded for a card this names the search for (:meth:`Sourcing.upgrade_spec`
    #: — the cut's own job), and ``spec`` is unused.
    spec_for_cut: Callable[[CardClass], UpgradeSource | None] | None = None


# An issue's optional wire fields, in the scorecard's key order.
_WIRE_FIELDS = (
    "role",
    "label",
    "subkind",
    "severity",
    "count",
    "advisory",
    "grant_covered",
)


# A missing meta-core card's severity per unit of share (ADR-0059): a card in
# nearly every list of the archetype (8) ranks with dead weight, a 40% one (3) is
# a nudge.
META_CORE_SEVERITY = 8


@dataclass(frozen=True)
class Issue:
    """One ranked finding. ``remedy is None`` means the engine sources nothing for it.

    ``advisory`` is the scorecard's marker for a finding no swap can fix (a plan or a
    commander, not a slot) — a label for readers; the engine reads ``remedy``."""

    kind: str
    severity: int
    message: str
    remedy: Remedy | None = None
    role: str | None = None
    label: str | None = None
    subkind: str | None = None
    count: int | None = None
    advisory: bool | None = None
    grant_covered: bool | None = None
    #: The deck cards an add for this issue needs kept: a near-miss combo's
    #: pieces already in the deck. Engine-only, never on the wire.
    relies_on: tuple[str, ...] = ()

    def to_json(self) -> dict:
        """The scorecard's wire shape: the set fields, never the remedy."""
        out: dict = {"kind": self.kind}
        for key in _WIRE_FIELDS:
            value = getattr(self, key)
            if value is not None:
                out[key] = value
        out["message"] = self.message
        return out


class Sourcing:
    """Where adds come from for THIS deck — the one owner of "is it actionable".

    Built from the focus result, the deck's signals and the slot budgets (whose short
    rows ``tune`` annotates with ``grant_covered``)."""

    def __init__(
        self,
        focus_result: Mapping,
        deck_signals: list,
        budgets: Mapping[str, dict],
        *,
        game: Game = CALIBRATION_GAME,
        keep: dict | None = None,
        commander_idents: Collection[tuple[str, str, str]] = (),
        emitters: Mapping[tuple[str, str, str], Collection[str]] | None = None,
        poisons: bool = False,
        need_avenues: Sequence[tuple[str, int, dict]] = (),
        protection_low: bool = False,
        closer: Callable[..., bool] = is_wincon_card,
    ) -> None:
        self._focus = focus_result
        #: The commander's need pages (ADR-0061; ``swaps.need_avenues``): label,
        #: depth and spec, shared with the mains by :meth:`theme_avenues`.
        self._need_avenues = tuple(need_avenues)
        #: Whether the deck is under its protection target (the scorecard's
        #: protection read): a flip whose job is protection keeps a flip's slot
        #: only while it isn't.
        self._protection_low = protection_low
        self._signals = deck_signals
        self._budgets = budgets
        self._game = game
        #: The ``commander_keeps`` search (:func:`keep_search`), or None.
        self.keep = keep
        #: The idents the commander itself emits, and the deck cards emitting
        #: each ident (``read_deck_signals``): :meth:`multiplier_avenue`'s read.
        self._commander_idents = frozenset(commander_idents)
        self._emitters = emitters or {}
        # Read once (its page filter is one object, so the swap engine's page
        # memo holds it).
        self._multiplier: tuple[str, int, dict] | None = None
        self._multiplier_read = False
        #: The deck gives poison counters (``metrics.win_conditions``), so a
        #: proliferator is a closer (``is_wincon_card``).
        self._poisons = poisons
        #: The family's closer test (``metrics.closer_read``): what the closer
        #: search is narrowed to, the read the closer count makes.
        self._closer = closer

    # ── Spine roles ─────────────────────────────────────────────────────────────

    def grant_cover(self, role: str) -> str | None:
        """The commander whose ability grant covers this short role (ADR-0040 §1 —
        deck-forge GLOSSARY.md "Grant-covered role"), or None. ``""`` when covered by
        an unnamed grant."""
        band = self._budgets.get(role) or {}
        if not band.get("grant_covered"):
            return None
        return band.get("grant_covered_by", "")

    def role_spec(self, role: str) -> dict | None:
        """The search that fills a template row — None for a row nothing sources
        (``lands`` is the land tooling's; an ``advisory`` row is a fact to read, never
        a slot to fill) and for a Grant-covered one: the commander's own grant already
        covers it, so no path burns budget on a generic fill."""
        if self.grant_cover(role) is not None:
            return None
        if (self._budgets.get(role) or {}).get("advisory"):
            return None
        return ROW_SEARCH.get(role)

    def short_roles(self) -> list[str]:
        """Sourceable Spine roles below their floor, worst shortfall first."""
        short = [
            (band.get("deviation", 0), role)
            for role, band in self._budgets.items()
            if band.get("deviation", 0) < 0 and self.role_spec(role) is not None
        ]
        return [role for _, role in sorted(short, key=lambda pair: pair[0])]

    # ── Avenues ─────────────────────────────────────────────────────────────────

    def avenue(self, label: str) -> dict | None:
        """The candidate search for an avenue label: its spec's search, carrying
        the spec's serving predicate (``_serve``), which pages the theme in
        place of the search's pattern (``swaps._run_search``). The polymorph
        fodder page of a commander that wants fodder carries its order too
        (``_lead``: :func:`_fodder_lead`), whether a trim or a theme add asks
        it."""
        for sig in self._signals:
            spec = avenue_spec_for(sig)
            if spec is not None and spec.label == label:
                out = {**spec.search, "_serve": spec.serve, "_avenue": label}
                if (
                    sig.key == "wants_fodder"
                    and (sig.key, sig.scope, sig.subject) in self._commander_idents
                ):
                    out["_lead"] = _fodder_lead
                if sig.key in EVENT_THEME_KEYS:
                    # An event theme's page is reordered within its kinds.
                    out["_kinds"] = EVENT_THEME_KEYS[sig.key]
                if _is_voltron_spec(spec) and self.aura_commander:
                    # A voltron page under a commander whose own suit is Auras
                    # (Ellivere's Virtuous Roles) holds no Equipment: the page
                    # by play-rate was Hammer of Nazahn, Thran Power Suit and
                    # Basilisk Collar where her guides add Auras and
                    # enchantress draw (Virtue and Valor, 2026-11-01).
                    out["_filter"] = lambda c, **_kw: not _is_equipment(c)
                return out
        return None

    @property
    def aura_commander(self) -> bool:
        """Whether the commander's own lane is Auras and not Equipment: it emits
        an ``aura_*`` ident (``aura_matters``: Ellivere's Role tokens) and no
        ``equipment`` one."""
        keys = {key for key, _scope, _subject in self._commander_idents}
        return any(k.startswith("aura_") for k in keys) and not any(
            "equip" in k for k in keys
        )

    def theme_avenues(self) -> list[tuple[str, int, dict]]:
        """The avenues the deck's theme adds are shared over (``Sourcing.theme``):
        every MAIN avenue with a search — its label, depth and spec — in the
        focus read's rank order. A sub keeps none: shared over every viable
        avenue by depth, the generic subs' pages (Combat, Spellslinger,
        Artifacts) took the adds (2026-10-24, the 25 precons: 35 guide-matching
        adds against 50); over the mains, a deck reading two (Squirreled
        Away's Squirrels and Sacrifice, Virtue and Valor's Enchantments and
        Voltron) adds for both. A tribe the commander holds shares them too,
        whatever its tier (``focus``'s ``commander_tribes``): its page is the
        tribe's own members, which no other page holds (Disa the Restless's
        Lhurgoyfs and changelings beside her graveyard main). The token
        doublers join them under a token-making commander
        (:meth:`multiplier_avenue`)."""
        tribes = set(self._focus.get("commander_tribes") or ())
        out = []
        for a in self._focus["viable_avenues"]:
            if a.get("tier") != "main" and a["label"] not in tribes:
                continue
            spec = self.avenue(a["label"])
            if spec is not None:
                out.append((a["label"], a["depth"], spec))
        if not self._multiplier_read:
            self._multiplier = self.multiplier_avenue()
            self._multiplier_read = True
        if self._multiplier is not None:
            out.append(self._multiplier)
        # The commander's needs (ADR-0061): a page per specific need, beside the
        # mains, each asking by its depth as the mains do.
        out.extend(self._need_avenues)
        return out

    def fodder_spec(self) -> dict | None:
        """The fodder avenue of a commander that wants it (``wants_fodder``, the
        polymorph shape: ``lanes.mana_and_wipes._polymorph_fodder``), whatever its
        tier; None under any other commander."""
        for sig in self._signals:
            if (
                sig.key == "wants_fodder"
                and (sig.key, sig.scope, sig.subject) in self._commander_idents
                and (spec := avenue_spec_for(sig)) is not None
            ):
                return self.avenue(spec.label)
        return None

    def fodder_trim_spec(self) -> dict | None:
        """Where a polymorph commander's trimmed slot goes: the fodder page
        (:meth:`fodder_spec` — the makers a polymorph deck can run, repeatable
        first, :func:`_fodder_lead`), with no X in the cost (:func:`_fixed_cost`).
        The fodder lane may be a sub, and only mains share the theme adds
        (:meth:`theme_avenues`), so a trim is how the page is reached.

        Before 2026-11-01 the page was the two-mana instants and sorceries making
        two or more tokens at once, which scored one guide add more on Multiverse
        Reforged (Raise the Alarm; 30 / 14 / 4 against 30 / 14 / 3, 2026-10-30)
        and filled Dan's Jace tune with Dragon Fodder, Krenko's Command and
        Frontline Rush. Measured then and still true: the lane's whole page in
        play-rate order reaches Bastion of Remembrance, Adeline, Marionette
        Apprentice and Ophiomancer first; the repeatable-first order is what
        changes it."""
        fodder = self.fodder_spec()
        if fodder is None:
            return None
        return {**fodder, "_filter": _fixed_cost}

    def multiplier_avenue(self) -> tuple[str, int, dict] | None:
        """The other side of the commander's token output: the token doublers
        (``signal_specs._TOKEN_DOUBLER_EXTRA``, CR 614.1a — Doubling Season,
        Parallel Lives, Anointed Procession), one theme add, when the commander
        itself makes tokens. It holds a lane whose spec pairs the doublers with
        it (a token maker's, a token copier's, a tokens payoff's sub-avenues) or a
        predefined-token maker whose payoff side names them (``metrics``'
        ``_cares_keys``: Morska's Clues, a Treasure maker's). No search reached
        them: the deck's token makers open their own lanes, often below the
        viable floor, and a doubler serves no main (Tinker Time's Doubling
        Season and Parallel Lives, Squirreled Away's Primal Vigor).

        Its depth is the deck's makers of what the commander makes, so it is
        asked once the mains have taken that many adds each; ``_cap`` holds it
        to one add. A doubler limited to a token kind the commander does not make
        is filtered out (:func:`_doubles_a_kind`: Ojer Taq's creature tokens
        under a Clue maker, CR 111.10).

        Measured on the 25 precons (2026-10-30, against 715 / 329 / 114 swaps /
        guide cuts / guide adds): 720 / 329 / 116, held-out 297 / 139 / 36
        (35), Jace unchanged; the commander's maker lanes alone, without the
        Clue / Treasure link, 115. Opened by DENSITY instead (five or more deck
        makers, the commander's or not) it lost, 710 / 327 / 109: Jace's
        polymorph fodder took Kaya, Geist Hunter over Archfiend of Depravity
        and Nezahal; the commander's or twelve deck makers, 712 / 326 / 114.
        The other multipliers on the same terms lost held-out adds: with the
        counter doublers 117 adds but held-out 31 (World Shaper's Hardened
        Scales cost three), with the ETB-trigger doublers, trigger copiers and
        damage / mana amplifiers too 116 and 31; two adds off the page, 115."""
        depth = 0
        kinds: set[tuple[str, str]] = set()
        any_kind = False
        for sig in self._signals:
            if (sig.key, sig.scope, sig.subject) not in self._commander_idents:
                continue
            spec = avenue_spec_for(sig)
            paired = spec is not None and _TOKEN_DOUBLER_EXTRA in spec.extras
            kind = _PREDEFINED_TOKEN_KINDS.get(sig.key)
            if not paired and not (kind and _DOUBLER_KEY in _cares_keys(sig.key)):
                continue
            makers = set().union(
                *(
                    names
                    for (key, scope, _subject), names in self._emitters.items()
                    if key == sig.key and scope == sig.scope
                )
            )
            depth = max(depth, len(makers))
            if kind is not None:
                kinds.add((kind, "Artifact"))
            elif sig.key == signal_keys.TOKEN_MAKER:
                kinds.add((sig.subject, "Creature"))
            else:
                any_kind = True
        if not depth:
            return None
        label = _TOKEN_DOUBLER_EXTRA.label
        spec = {
            **_TOKEN_DOUBLER_EXTRA.search,
            "_serve": _TOKEN_DOUBLER_EXTRA.serve,
            "_avenue": label,
            "_cap": 1,
        }
        if not any_kind:
            wanted = frozenset(kinds)
            spec["_filter"] = lambda card, **_kw: _doubles_a_kind(card, wanted)
        return label, depth, spec

    def theme(self) -> dict:
        """The deck's theme add search: the main avenue's, marked (``_share``)
        so the swap engine shares the theme's adds over the main avenues
        (:meth:`theme_avenues`); ``{}`` with no viable avenue."""
        main = self.main_avenue()
        return {**main, "_share": True} if main else {}

    def main_avenue(self) -> dict:
        """The deck's main-theme serve spec, or an empty (identity-only) spec."""
        viable = self._focus["viable_avenues"]
        if viable:
            return self.avenue(viable[0]["label"]) or {}
        return {}

    def on_plan(self, card: CardClass) -> bool:
        """Whether ``card`` serves one of the deck's main lanes (the
        ``on_plan`` a trigger rider's job is read under, :func:`upgrade_job`)."""
        mains = self._focus.get("mains") or ()
        return bool(set(card.served).intersection(mains))

    def tribe_spec(self, record: Mapping) -> tuple[str, dict] | None:
        """``(subtype, page)`` for a card of one of the commander's tribes
        (``focus``'s ``commander_tribes``: the tribal avenue the commander
        holds), the page being that tribe's own search; None for any other
        card. The tribe is read off the avenue's search (``card_type``), the
        card off its front-face subtypes."""
        words = _subtype_words(record)
        for label in self._focus.get("commander_tribes") or ():
            spec = self.avenue(label)
            kind = (spec or {}).get("card_type")
            if spec is None or not isinstance(kind, str) or kind.lower() not in words:
                continue
            if ("token_maker", "you", kind) in self._commander_idents:
                # A tribe the commander populates by itself (Quintorius makes
                # the Spirits he buffs) is not a slot to keep: its guides cut
                # the weak Spirits for engines, not for other Spirits.
                continue
            # The tribe's own members (a changeling is every creature type,
            # CR 702.73a), never the page's support (Herald's Horn took a
            # Dinosaur's slot, 2026-11-01).
            return kind, {**spec, "_filter": _tribe_member_filter(kind)}
        return None

    @property
    def tribe_kinds(self) -> frozenset[str]:
        """The commander's tribes' creature types, lower-cased (the
        ``card_type`` of each ``commander_tribes`` avenue's search; empty with
        none) — what :func:`commander_need.typal_payoff_for` keeps a tribe
        payoff by."""
        kinds: set[str] = set()
        for label in self._focus.get("commander_tribes") or ():
            kind = (self.avenue(label) or {}).get("card_type")
            if isinstance(kind, str):
                kinds.add(kind.lower())
        return frozenset(kinds)

    def is_fodder(self, record: Mapping) -> bool:
        """Whether the card is a polymorph commander's fodder (:meth:`fodder_spec`'s
        serve); never under any other commander."""
        fodder = self.fodder_spec()
        return fodder is not None and fodder["_serve"].matches(dict(record))

    @property
    def flip_types(self) -> frozenset[str]:
        """The card types the commander's polymorph flips into
        (:func:`polymorph_flip_types`); empty under any other commander."""
        return polymorph_flip_types(self._commander_idents)

    def flip_spec(self) -> dict | None:
        """The page a polymorph deck's flip is upgraded on: the commander's own
        typed cheat avenues (``signal_specs.core._cheat_subject_spec`` for each
        type it flips into — the creature one's payoff arm is the big creatures
        worth cheating in, the planeswalker one's the planeswalkers), as ONE
        serve (the arms OR, as a serve's do), held to the flips (:func:`is_flip`)
        so the cheats themselves stay off it. None under any other commander,
        or with no typed cheat signal in the deck."""
        flips = self.flip_types
        if not flips:
            return None
        specs = [
            spec
            for sig in self._signals
            if sig.key == "cheat_into_play"
            and sig.scope == "you"
            and sig.subject.lower() in flips
            and (spec := avenue_spec_for(sig)) is not None
        ]
        if not specs:
            return None
        serves = [spec.serve for spec in specs]
        serve = Serve(
            power_min=max(
                (s.power_min for s in serves if s.power_min is not None), default=None
            ),
            types=frozenset().union(*(s.types for s in serves)),
            signal_idents=frozenset().union(*(s.signal_idents for s in serves)),
        )
        # The flips, less the fodder: a cheap planeswalker that makes a token
        # every turn (Saheeli, Sublime Artificer) is fodder, and fodder is no
        # upgrade of a bomb's slot (Archon of Cruelty's, 2026-11-01).
        return {
            **specs[0].search,
            "_serve": serve,
            "_avenue": specs[0].label,
            "_filter": lambda c, **_kw: is_flip(c, flips) and not self.is_fodder(c),
        }

    def upgrade_spec(self, card: CardClass) -> UpgradeSource | None:
        """Where the upgrade of ``card`` comes from: its job (:func:`upgrade_job`),
        else the main theme. None when neither is sourceable here. Under a
        polymorph commander a flip with no job (an off-plan bomb) is upgraded
        on the flips' page (:meth:`flip_spec`): the slot stays a flip. The
        guides trade the Jace precon's off-plan bombs for better ones (Terror
        of the Peaks, Archfiend of Depravity, Agent of Treachery, Nezahal) and
        name its thin creature count a weakness; upgraded on the main theme,
        Dan's tune (2026-11-01) cut twelve of its nineteen flips for token
        makers and added one. A flip WITH a job keeps the flips' page too while
        its row is in band or over (Niv-Mizzet, Ghost Counsel's draw under
        Jace, card draw 14 of 10-12: the deck needs no more draw, it needs its
        flip); a short row keeps the job page, since the deck needs the job."""
        # A rider job on a plan card is the plan's (``incidental_job``) —
        # unless the deck is short of that very job (``upgrade_job``'s
        # ``short_rows``).
        short_rows = {
            r
            for r in card.roles
            if (self._budgets.get(r) or {}).get("deviation", 0) < 0
        }
        job = upgrade_job(
            card.roles,
            card.record,
            on_plan=self.on_plan(card),
            short_rows=short_rows,
        )
        if job is None:
            # A flip that is no fodder (Overlord of the Mistmoors makes two
            # Insects once, and is a seven-mana flip first) keeps a flip's slot,
            # before the need pages read its tokens.
            if (
                is_flip(card.record, self.flip_types)
                and not self.is_fodder(card.record)
                and (flip := self.flip_spec())
            ):
                return UpgradeSource(flip, None, FLIP_SLOT)
            # A member of the commander's tribe keeps a tribe slot: its upgrade
            # comes off the tribe's own page (its members, which no other page
            # holds), never the main theme's. Disa's Lhurgoyfs went to "Your
            # graveyard"'s page — Six, Life from the Loam, Aftermath Analyst —
            # where the guides add Lhurgoyfs and changelings (2026-11-01).
            if (tribe := self.tribe_spec(card.record)) is not None:
                return _tribe_source(tribe)
            # NOT a held-lane slot: routing a cut on one of the commander's own
            # lanes to that lane's page (every held lane, then the primary
            # alone) was measured 2026-11-01 and held back — it kept Winter's
            # Hornet Queen a reanimation target (Avenger of Zendikar) but sent
            # Felothar's toughness cuts to the butts' page and Quintorius's
            # graveyard cuts to the lands staples (the 25: 733 / 341 / 121 →
            # 728 / 338 / 120 for every lane, 728 / 339 / 125 for the primary;
            # held-out 578 / 252 / 101 → 577 / 250 / 96 both). The flips and
            # the tribes above are the slots that stay.
            # A theme cut that supplies one of the commander's needs is upgraded
            # off that need's page (ADR-0061): the slot keeps doing what the
            # commander asks, with a better card — never the shared cap. A cut
            # with a job keeps its job page: routed to the need page first, the
            # held-out 20 lost 3 guide adds, 4 cuts and 17 swaps (2026-10-30, C1),
            # the need page holding no better-played card for many job cuts.
            for _label, _depth, nspec in self._need_avenues:
                need = nspec.get("_need")
                if need is not None and satisfies(card.record, need):
                    return UpgradeSource(
                        {k: v for k, v in nspec.items() if k != "_cap"}, None
                    )
            spec = None
        elif (
            # A flip whose job is protection keeps a flip's slot too, unless
            # the deck is short on protection: Serra's Emissary went to
            # Rootborn Defenses under Jace (Multiverse Reforged, 2026-11-02)
            # — "flips upgrade to flips" (2026-11-01).
            (job != "protection" or not self._protection_low)
            and is_flip(card.record, self.flip_types)
            and not self.is_fodder(card.record)
            and (self._budgets.get(job) or {}).get("deviation", 0) >= 0
            and (flip := self.flip_spec())
        ):
            return UpgradeSource(flip, None, FLIP_SLOT)
        elif (
            job != "protection"
            and (self._budgets.get(job) or {}).get("deviation", 0) >= 0
            and (tribe := self.tribe_spec(card.record)) is not None
        ):
            # A tribe member WITH a job keeps the tribe's page too while its
            # row is in band or over, as a flip does: Aryel, Knight of
            # Windgrace's removal under Sidar Jabari went to An Offer You Can't
            # Refuse, and the Knights deck lost a Knight (Cavalry Charge,
            # 2026-11-01); a short row keeps the job page.
            return _tribe_source(tribe)
        elif job == "protection":
            spec = PROTECTION_SEARCH
        else:
            spec = self.role_spec(job)
        if spec is not None:
            return UpgradeSource(spec, job)
        main = self.theme()
        return UpgradeSource(main, None) if main else None

    # ── Dead weight ─────────────────────────────────────────────────────────────

    def has_redeploy_target(self) -> bool:
        """Is there somewhere productive to redeploy a dead-weight slot — a viable
        theme to deepen, or a short role the engine can source (so never ``lands``,
        and never a Grant-covered one)?"""
        return bool(self._focus.get("viable_avenues")) or bool(self.short_roles())

    def redeploy(self) -> dict | None:
        """Where a dead-weight slot goes: deepen the main theme if there is one, else
        fill the worst-short sourceable role. None when neither exists (nothing better
        to add than the filler being replaced, so don't churn)."""
        main = self.theme()
        if main:
            return main
        short = self.short_roles()
        return self.role_spec(short[0]) if short else None

    # ── The decision ────────────────────────────────────────────────────────────

    def remedy_for(
        self,
        kind: str,
        *,
        role: str | None = None,
        label: str | None = None,
        subkind: str | None = None,
        terminal: bool = False,
    ) -> Remedy | None:
        if kind == "role_short":
            spec = self.role_spec(role or "")
            return Remedy(spec, spine=True, lane_ok=True) if spec is not None else None
        if kind == "protection_short":
            return Remedy(PROTECTION_SEARCH, spine=True, lane_ok=True)
        if kind == "wincon_short":
            # A closer ON the main lane: the search is the main avenue's (the
            # closer read alone has no theme, and found Bruce Banner for Sliver
            # Swarm and Clown Car for Living Energy, 2026-10-18 — the guides add
            # The First Sliver, Craterhoof, Aurelia), narrowed to the cards the
            # wincons metric would count (``is_wincon_card``, the one closer
            # read). A lane whose page holds no closer sources nothing and the
            # shortfall stays reported (Sliver Swarm); only with no main theme
            # at all does the closer regex page the search.
            game = self._game
            poisons = self._poisons
            closer = self._closer
            return Remedy(
                {
                    **(self.main_avenue() or WINCON_SEARCH),
                    "_filter": lambda c, **_kw: closer(c, game=game, poisons=poisons),
                },
                lane_ok=True,
            )
        if kind == "upgrade":
            return Remedy(
                {},
                cut_from=CUT_UPGRADE,
                drain=True,
                lane_ok=True,
                spec_for_cut=self.upgrade_spec,
            )
        if kind == "dead_weight":
            spec = self.redeploy()
            if spec is None:
                return None
            return Remedy(spec, cut_from=CUT_FILLER, drain=True)
        if kind == "spread_thin":
            viable = self._focus["viable_avenues"]
            spec = self.theme() if viable else None
            return Remedy(spec) if spec else None
        if kind == "under_supported_theme":
            # "Commit" to the emerging theme: add more cards that feed it.
            spec = self.avenue(label or "")
            return Remedy(spec) if spec is not None else None
        if kind == "role_over":
            # Trim the excess: the cut comes from the over role, and the trim
            # drains it — the pool holds exactly the excess (``cut_candidates``),
            # so a row over by fourteen trims fourteen. One trim per issue left
            # Animated Army's ramp 13 over its band; draining took 13 guide cuts
            # more, adds flat (25 precons, 2026-10-25). The add deepens the
            # commander's own lane when the deck has one (it is the main theme and
            # the first viable avenue — a polymorph commander's trimmed rock becomes
            # a polymorph piece, not a card for whichever direction is emerging),
            # else an under-supported emerging theme if any (commit while trimming),
            # else the main theme. The engine's full-role filter keeps it from
            # re-filling the role being trimmed. Under a polymorph commander the
            # add is a cheap token spell (:meth:`fodder_trim_spec`). A row that IS
            # the commander's lane (``lane_row``: most of its members are cards a
            # held avenue serves — Gimbal's rocks, Morska's Clues, Bello's animated
            # rocks) is a fact to read, never a trim: no remedy, as for a Grant-covered
            # short row.
            row = self._budgets.get(role) or {}
            if row.get("lane_row") or row.get("plan_fuel"):
                return None
            spec = self.fodder_trim_spec()
            held = self._focus.get("commander_avenues") or []
            if spec is None and held:
                spec = self.avenue(held[0])
            if spec is None:
                emerging = self._focus.get("emerging", [])
                spec = self.avenue(emerging[0]["label"]) if emerging else None
            if spec is None:
                spec = self.main_avenue()
            return Remedy(spec, cut_from=cut_over(role or ""), drain=True)
        if kind == "commander_keeps":
            # One card that keeps what the commander makes: one swap, which may
            # take a jobless upgrade slot or a lane slot as a closer does — by
            # then the dead-weight drain has emptied the generic pool.
            return Remedy(self.keep, lane_ok=True) if self.keep is not None else None
        if kind in ("near_miss_combo", "meta_core_missing"):
            # One named card: the combo's missing piece, or a core card of the
            # deck's meta archetype. Search for exactly that card. A game-ending
            # piece (``terminal``) may take a lane slot.
            return Remedy({"name": label}, lane_ok=terminal) if label else None
        if kind == "efficiency":
            # A curve problem is fixed by adding a synergistic card at the missing CMC
            # band (a thin top-end wants a 6+ MV finisher on the main theme, etc.).
            band = _EFFICIENCY_BANDS.get(subkind or "")
            if band is None:
                return None
            return Remedy({**self.main_avenue(), **band})
        # commander_misfit, voltron_no_commander_damage: no swap fixes a commander or
        # a plan.
        return None

    def issue(
        self,
        kind: str,
        *,
        severity: int,
        message: str,
        role: str | None = None,
        label: str | None = None,
        subkind: str | None = None,
        count: int | None = None,
        advisory: bool | None = None,
        terminal: bool = False,
        relies_on: tuple[str, ...] = (),
    ) -> Issue:
        """An :class:`Issue` of ``kind`` with its remedy decided (``terminal``:
        a near-miss whose line ends the game; ``relies_on``: the deck cards its
        add needs kept)."""
        covered = None
        if kind == "role_short":
            # A Grant-covered role keeps its literal shortfall but downgrades to
            # advisory — never suppressed (ADR-0040 §1).
            covered = self.grant_cover(role or "") is not None
            advisory = covered
        return Issue(
            kind=kind,
            severity=severity,
            message=message,
            remedy=self.remedy_for(
                kind, role=role, label=label, subkind=subkind, terminal=terminal
            ),
            role=role,
            label=label,
            subkind=subkind,
            count=count,
            advisory=advisory,
            grant_covered=covered,
            relies_on=relies_on,
        )


def top_issues(
    *,
    efficiency_r: dict,
    focus_r: dict,
    template_r: dict,
    wincons_r: dict,
    protection_r: dict,
    commander_r: dict | None,
    sourcing: Sourcing,
    near_misses: Sequence[Mapping] = (),
    meta_missing: Sequence[Mapping] = (),
    land_cuts: int = 0,
    role_rows: bool = True,
    colour_screw: tuple[float, float] | None = None,
) -> list[Issue]:
    """Rank the scorecard's findings by severity, each with its remedy decided.
    ``commander_r`` is None outside the Commander family (no commander to misfit).
    ``role_rows`` is the format's (``Format.role_rows``): where a deck is
    measured against no role rows (Competitive Brawl), a card with no theme and
    no template job is not filler, so there is no dead weight to replace.
    ``near_misses`` are combo-search's one-card-away combos the deck may complete
    (``tune`` drops the game-winning ones a low target bracket forbids).
    ``meta_missing`` are core cards of the deck's meta archetype it lacks
    (``{name, share}``, ADR-0059)."""
    issues: list[Issue] = []

    if colour_screw is not None:
        # ADR-0071: past the colour-screw line the deck's lands come first; the
        # swap engine's fixing pass reads the measure directly (no remedy).
        deck_screw, line = colour_screw
        issues.append(
            sourcing.issue(
                "fixing",
                severity=13,
                count=1,
                message=f"colour screw {deck_screw:.1%} is past the line {line:.0%}: "
                "spells can't be cast on time for lack of colour — swap in lands "
                "that make the short colours",
            )
        )

    if land_cuts:
        # The mana base first (Phase C of the 2026-10-30 plan): tapped mana-only
        # lands and surplus basics the swap engine's own pass trades for untapped
        # lands in their colours (``swaps.propose_swaps``), before any plan issue.
        # No remedy here: the pass reads the land plan directly.
        issues.append(
            sourcing.issue(
                "mana_base",
                severity=12,
                count=land_cuts,
                message=f"{land_cuts} lands enter tapped and only make mana (or are "
                "basics beyond the colour demand) — swap for untapped lands in "
                "their colours",
            )
        )

    def row_name(role: str, b: dict) -> str:
        return (b.get("label") or role.replace("_", " ")).lower()

    for role, b in template_r["short"].items():
        deficit = -b["deviation"]
        message = (
            f"{row_name(role, b)} short by {deficit} "
            f"({b['current']}/{b['min']}-{b['max']})"
        )
        if events_row(b):
            # A row measured in events: what the deck's removal is expected
            # to do over a game, against the floor.
            message = (
                f"{row_name(role, b)}: expects to remove about {b['events']:g} "
                f"opposing permanents a game, under the {b['events_floor']:g} it "
                f"wants (about {deficit} more removal cards; it holds "
                f"{b['current']})"
            )
        by = sourcing.grant_cover(role)
        if by is not None:
            message += f" — covered by {by}'s ability grant"
        issues.append(
            sourcing.issue(
                "role_short",
                role=role,
                # A row in events can be short by many cards (an empty one by
                # two dozen); it weighs no more than the row's own card band
                # could be short (``band_floor``: the template's floor for it).
                severity=min(deficit, b["band_floor"]) if events_row(b) else deficit,
                message=message,
            )
        )
    for role, b in template_r["over"].items():
        message = (
            f"{row_name(role, b)} over by {b['deviation']} "
            f"({b['current']}/{b['min']}-{b['max']})"
        )
        if b.get("lane_row"):
            message += " — mostly the commander's own lane, not a trim"
        elif b.get("plan_fuel"):
            message += " — the plan's top end runs on it, not a trim"
        issues.append(
            sourcing.issue(
                "role_over",
                role=role,
                severity=b["deviation"],
                message=message,
                advisory=True if b.get("lane_row") else None,
            )
        )

    # Dead weight: cards that serve no avenue AND fill no template role. Swapping a
    # do-nothing card for an on-theme / role card is almost always the highest-value
    # move, so it ranks above template trims — but only when there's somewhere
    # productive to redeploy (a viable theme to deepen or a short Spine role to fill);
    # with no target it's not an issue at all (the swap engine has nothing better to
    # add). A couple of off-theme good-stuff cards is normal, so a small tolerance
    # keeps this from churning a healthy deck.
    # Dead weight = do-nothing fillers PLUS barely-played fringe theme cards (the
    # upgrade targets the bucket test alone misses, e.g. a vanilla beater in a go-wide
    # deck). Both are replaced with stronger on-theme/role cards.
    dead = focus_r.get("filler", 0) + focus_r.get("low_value", 0)
    filler_tol = 2
    # "No avenue and no template job" judges a card against a template: in a
    # format with no role rows (Competitive Brawl: cEDH on Arena) it called the
    # ladder lists' tutors, discard and lock pieces filler — Demonic Tutor,
    # Thoughtseize, Blood Moon — and cut them for theme cards (Dan's decision,
    # 2026-11-28).
    if role_rows and dead > filler_tol and sourcing.has_redeploy_target():
        excess = dead - filler_tol
        issues.append(
            sourcing.issue(
                "dead_weight",
                # Ranks above theme-refocus (spread_thin) and template trims: replacing
                # a do-nothing card with an on-theme/role card is higher-value and only
                # ever cuts filler, so it should consume the swap budget before any pass
                # that risks churning a functional card.
                severity=7 + min(excess, 3),
                count=excess,
                message=f"{dead} cards are dead weight (no avenue/role, or barely "
                "played) — replace with stronger on-theme cards",
            )
        )

    # The upgrade slots rank last: every other issue spends the swap budget
    # first, and the rest goes to trading off-lane cards few decks play for the
    # staples that do their jobs — the bulk of an upgrade guide's list.
    upgrades = sum(
        len(focus_r.get(key) or ())
        for key in ("upgrade_cards", "lane_upgrade_cards", "popular_upgrade_cards")
    )
    if upgrades:
        issues.append(
            sourcing.issue(
                "upgrade",
                severity=1,
                count=upgrades,
                message=f"{upgrades} cards are little played for what they do — "
                "trade each for a better-played card doing the same job",
            )
        )

    for e in focus_r.get("emerging", []):
        issues.append(
            sourcing.issue(
                "under_supported_theme",
                label=e["label"],
                severity=2,
                message=f"{e['label']} ({e['depth']}) is an under-supported theme — "
                "commit more or cut it",
            )
        )

    if focus_r["verdict"] == "SPREAD-THIN":
        issues.append(
            sourcing.issue(
                "spread_thin",
                severity=4 + len(focus_r["stranded_avenues"]),
                message=f"spread thin — {len(focus_r['viable_avenues'])} viable "
                f"avenues, {focus_r['filler']} filler",
            )
        )

    if wincons_r["status"] == "low":
        issues.append(
            sourcing.issue(
                "wincon_short",
                severity=3 + (wincons_r["target"][0] - wincons_r["count"]),
                message=f"≈{wincons_r['count']} closers — "
                f"usually wants {wincons_r['target'][0]}-{wincons_r['target'][1]}",
            )
        )
    if wincons_r.get("voltron_needs_real_damage"):
        # The equip/aura density reads as voltron, but this game has no
        # 21-commander-damage rule (CR 903.10a is Commander's extra loss rule; Brawl
        # games don't use it, CR 903.12h), so the plan closes only by dealing the whole
        # starting life. Severity ranks how much the builder should change course — 2
        # here (read your closers differently) vs 5 for commander_misfit (you may have
        # the wrong commander).
        issues.append(
            sourcing.issue(
                "voltron_no_commander_damage",
                severity=2,
                advisory=True,
                message=f"voltron plan, but no commander-damage rule in this game — "
                f"it must deal the full {wincons_r.get('life')} life; count real "
                "evasion and reach as the closers",
            )
        )

    if protection_r["status"] == "low":
        issues.append(
            sourcing.issue(
                "protection_short",
                severity=2 + (protection_r["target"] - protection_r["count"]),
                message=f"{protection_r['count']} protection — "
                f"this Shape usually wants ~{protection_r['target']}",
            )
        )

    if efficiency_r["verdict"] != "ok":
        issues.append(
            sourcing.issue(
                "efficiency",
                subkind=efficiency_r["verdict"],
                severity=3,
                message=f"curve: {efficiency_r['verdict']}",
            )
        )

    # One completion per set of pieces the deck holds: Shard of the
    # Nightbringer's line completes with Vito or with Sanguine Bond, and both
    # went in for two bodies (Necron Dynasties, 2026-11-02) — the second is
    # the same payoff again.
    completed: set[frozenset[str]] = set()
    for near in near_misses:
        missing = near.get("missing_card")
        if not missing:
            continue  # a missing generic requirement isn't one card to add
        others = [c for c in near.get("cards") or [] if c != missing]
        held = frozenset(others)
        if held in completed:
            continue
        completed.add(held)
        result = ", ".join(near.get("result") or []) or "a combo"
        terminal = ends_the_game(near)
        issues.append(
            sourcing.issue(
                "near_miss_combo",
                label=missing,
                # One card that completes a game-ENDING line is about the best
                # single swap there is: it ranks above dead weight (7-10), so its cut
                # comes from the filler first. A value line is a nudge: on any
                # "infinite" the 25 precons audited 2026-10-18 got Jumbo Cactuar
                # beside Swords to Plowshares, Tidespout Tyrant beside Sol Ring in
                # seven decks and Repercussion beside Blasphemous Act in four, and
                # no upgrade article agreed with one of them.
                severity=9 if terminal else 2,
                message=f"{missing} completes {' + '.join(others)} → {result}",
                terminal=terminal,
                relies_on=tuple(others),
            )
        )

    if sourcing.keep is not None:
        # The commander's tokens kept every turn: Sundial of the Infinite under
        # Saheeli, Radiant Creator (her copies stay). A nudge (2), as a value
        # near-miss is.
        issues.append(
            sourcing.issue(
                "commander_keeps",
                severity=2,
                message="the commander's end-step sacrifices go — an "
                "instant-speed end of the turn keeps them",
            )
        )

    for card in meta_missing:
        share = float(card["share"])
        issues.append(
            sourcing.issue(
                "meta_core_missing",
                label=card["name"],
                severity=max(1, round(META_CORE_SEVERITY * share)),
                message=f"{card['name']} is in {share:.0%} of the meta archetype's "
                "ladder lists",
            )
        )

    if commander_r is not None and commander_r["misfit"]:
        # Severity 5 because it questions the whole build, where the voltron advisory
        # above (2) only re-reads the closers.
        issues.append(
            sourcing.issue(
                "commander_misfit",
                severity=5,
                advisory=True,
                message="commander serves "
                f"{len(commander_r['serves_viable'])}/{commander_r['viable_count']} "
                "viable avenues — the deck may be built for a different commander",
            )
        )

    issues.sort(key=lambda i: i.severity, reverse=True)
    return issues
