"""The tuner orchestrator: ``HydratedDeck`` + injected ``search_fn`` → scorecard/swaps.

Skill-agnostic (ADR-0023): no ``ForgeState``, no FastAPI types. deck-forge's
``/api/tune`` adapts a ``ForgeState`` into these arguments; deck-wizard can call it
the same way.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from mtg_utils import _gc
from mtg_utils._analysis.budgets import banded_slot_budgets, template_of
from mtg_utils._analysis.colour_screw import FIXING_LINE
from mtg_utils._analysis.commander_need import Need, commander_needs, need_predicate
from mtg_utils._analysis.multipliers import commander_multipliers
from mtg_utils._analysis.signals import read_deck_signals
from mtg_utils._analysis.signals_index import ident_base_rates
from mtg_utils._tuner import commander_fit, grant_coverage, mana_base, metrics
from mtg_utils._tuner import swaps as swaps_mod
from mtg_utils._tuner.bracket import bracket_gate, suggestable_near_misses
from mtg_utils._tuner.calibration import calibration_for
from mtg_utils._tuner.classify import CardClass, classify_deck, commander_draws
from mtg_utils._tuner.issues import Sourcing, keep_search, top_issues
from mtg_utils._tuner.shape import infer_shape
from mtg_utils.card_classify import is_land
from mtg_utils.combo_search import combos_or_none
from mtg_utils.formats import Format, medium_is_digital
from mtg_utils.hydrated_deck import HydratedDeck
from mtg_utils.mana_audit import mana_audit

if TYPE_CHECKING:
    from mtg_utils._arena_meta.meta import MetaContext


#: The most missing meta-core cards offered as add issues at once.
META_CORE_ISSUES = 5
#: The mana value from which a commander's need for big spells (``Need.mana_floor``)
#: makes the deck's ramp the plan's fuel, never a trim: the top band
#: (``swaps._MV_BANDS``), six and up.
TOP_END_FLOOR = 6


@dataclass(frozen=True)
class TuneParams:
    """A Tune request: the build's ``medium`` and a purse. Everything the medium
    decides — the Game, the cost mode, the candidate pool — ``tune`` asks the Format
    (ADR-0045); a caller never pre-derives it.

    The purse carries both currencies and the medium picks one (``Format.cost_mode``):
    paper spends ``budget`` USD (``None`` = the owned-only zero-spend default); digital
    spends ``wildcard_budget``, the per-rarity Arena allowance ``{mythic, rare,
    uncommon, common}`` — one wildcard of the add's rarity, gated per tier (they don't
    swap), and ``None`` is the all-zero owned-only pass.

    ``paper_only`` is an explicit override of the candidate pool; ``None`` (the
    default) follows the medium: a paper build searches paper printings, a digital
    build Arena's."""

    budget: float | None = None
    max_swaps: int = 0
    shape_override: str | None = None
    suggest_commander: bool = False
    paper_only: bool | None = None
    medium: str | None = None
    wildcard_budget: Mapping[str, int] | None = None
    # The bracket the builder is AIMING for (ADR-0030). When set, the scorecard carries
    # a bracket-constraint gate; when None, the bracket axis is skipped entirely.
    target_bracket: int | None = None
    # Adds the builder has REJECTED: never proposed again, so the slot a rejected card
    # would have filled goes to the next-ranked candidate for the same issue (the run
    # is deterministic, so every other swap holds). Names, exactly as the bulk spells
    # them.
    exclude: frozenset[str] = frozenset()
    # ADR-0059: the deck's meta archetype on Arena's ladder (``arena_meta``'s
    # ``deck_context``, read from the cache by the caller). A digital build reads
    # it: its cut ranking replaces EDHREC play rate, and the core cards the deck
    # lacks become add issues. ``None`` tunes exactly as without it.
    meta: MetaContext | None = None
    # Phase C of the 2026-10-30 plan: swap tapped mana-only lands and surplus
    # basics for untapped lands in their colours, first in the tune, within the
    # land purse (``_tuner.mana_base``). Opt-in: measured on the recipe it costs
    # the plan's issues their swaps (the 25: 735 / 337 / 122 → 737 / 330 / 115
    # guide cuts / adds; held-out 20: adds flat, consensus adds -4) for 3 of 73
    # and 3 of 58 guide land rows matched, so a tune that wants its mana base
    # fixed asks for it (``deck-tune --land-swaps``).
    land_swaps: bool = False
    # The settle-up's order (``SwapContext.settle_order``): ``"gain"``, the
    # default, the largest rank gain first (Dan's decision, 2026-11-27), or
    # ``"swap"``, the swaps' own order.
    settle_order: str = "gain"


def _deck_identity(hd: HydratedDeck) -> str:
    """The deck's color identity — the commander's (the deck identity it enforces),
    or the union across the main deck's cards when there is no commander (never the
    sideboard's, and never an opened pool's). A colorless identity is ``"C"``
    (``card_search``'s colorless-only filter), never the empty string, which the
    search reads as no restriction: Zhulodok, Void Gorger's deck took Swords to
    Plowshares, Deadly Dispute and Etali as upgrades (Eldrazi Unbound,
    2026-11-02; CR 903.4 — a colorless commander's deck holds colorless cards)."""
    colors: set[str] = set()
    sources = hd.commanders or []
    records = [hd.by_name.get(e["name"]) for e in sources]
    records = [r for r in records if r] or hd.deck_records(zones=("cards",))
    for rec in records:
        colors.update(rec.get("color_identity") or [])
    if not colors and records:
        return "C"
    return "".join(sorted(colors))


def _fill_gap(hd: HydratedDeck, deck_size: int, land_floor: int) -> tuple[int, int]:
    """Open NONLAND slots in an under-sized deck: returns (fill_slots, land_gap).

    fill_slots is the nonland target (deck_size, less the land-band floor and
    commanders) minus the current nonland count -- the nonland adds the fill
    pass makes, capped by the deck's ACTUAL open slots (``deck_size - total``)
    so a COMPLETE deck never gets phantom fills. Since ADR-0041 the floor is
    the band MIN (Karsten-adjusted), so a full deck whose land count sits
    comfortably ABOVE the floor (the ADR-endorsed healthy state) can still
    read short on the raw nonland-target math; the open-slots cap is what
    actually stops the fill pass from appending pure adds past deck_size.
    land_gap is the lands still owed to the band floor, left to the land
    tooling (ADR-0041: the floor, not the band's comfortable-max top, so a
    deck already inside the band shows no shortfall).

    Lands are counted off the alias-resolved joined records (``hd.expanded``)
    rather than by comparing deck-entry names against a classified name set:
    a modal DFC land's deck entry can carry only its front-face name (e.g.
    "Cragcrown Pathway") while its record's own ``name`` is the full
    two-face string, so a name-set membership check silently drops it."""
    deck = hd.deck

    def qty(zone: str) -> int:
        return sum(int(e.get("quantity", 1)) for e in deck.get(zone) or [])

    num_cmd = len(deck.get("commanders") or [])
    total = qty("commanders") + qty("cards")
    lands = sum(1 for r in hd.expanded(zones=("cards",)) if is_land(r))
    nonland_target = deck_size - land_floor - num_cmd
    current_nonland = total - lands - num_cmd
    fill_slots = max(0, nonland_target - current_nonland)
    open_slots = max(0, deck_size - total)
    fill_slots = min(fill_slots, open_slots)
    land_gap = max(0, land_floor - lands)
    return fill_slots, land_gap


def _counted_total(deck: dict) -> int:
    """The deck's counted size — commanders + maindeck, the same zone walk
    ``_fill_gap`` and deck-forge's ``_overflow_warnings`` use."""
    return sum(
        int(e.get("quantity", 1))
        for zone in ("commanders", "cards")
        for e in deck.get(zone) or []
    )


def _game_changer_room(bracket: dict | None) -> int | None:
    """How many more Game Changers the swap proposer may add before breaching the
    target bracket's ceiling (ADR-0030: "the swap proposer respects the ceiling") —
    the gate's own ceiling less the gate's own count, so the two can't disagree about
    which cards count. NEGATIVE for a deck already over: cutting one Game Changer
    from a deck two over must not buy room to add another. ``None`` when nothing
    constrains it — no target bracket, a one-on-one game the brackets don't apply to,
    or brackets 4-5 (the gate reports no ceilings)."""
    gate = bracket or {}
    ceiling = (gate.get("ceilings") or {}).get("game_changers")
    if ceiling is None:
        return None
    return ceiling - (gate.get("counts") or {}).get("game_changers", 0)


def _bucket_counts(classes: Sequence[CardClass]) -> dict[str, int]:
    out: dict[str, int] = {}
    for c in classes:
        out[c.bucket] = out.get(c.bucket, 0) + 1
    return out


def _focus_public(focus_r: dict) -> dict:
    return {k: v for k, v in focus_r.items() if not k.startswith("_")}


# A tune builds trees, reads and pages beside the card pool's millions of
# containers and makes little cyclic garbage: at the default pace the collector
# mostly walks them (``_gc``).
@_gc.relaxed()
def tune(
    hd: HydratedDeck,
    *,
    search_fn: Callable[..., list[dict]],
    params: TuneParams,
    owned: Mapping[str, int] | None = None,
    combos_fn: Callable[[dict], dict] | None = None,
    resolve_object: Callable[[str], dict | None] | None = None,
    pool: Mapping[str, int] | None = None,
    values: bool = False,
) -> dict:
    """Diagnose the deck and (when ``max_swaps>0``) propose budgeted swaps.

    Every band and floor is the deck's FAMILY's (``Format.family``): the template
    (``budgets.template_of`` — a cube pool's limited deck takes the cube template)
    and the calibration (``calibration_for``), so a 60-card deck is measured
    against 60-card norms. The Commander-only axes —
    commander fit, grant coverage, the bracket gate, commander suggestions — are
    ``None`` / skipped outside the Commander family, never a silent no-op.

    A deck over its exact legal size (CR 903.5a / 903.12d) additionally gets
    ``size_cuts`` — legality-driven trim proposals, produced on every run
    regardless of ``max_swaps``; a size-minimum family (constructed, limited)
    reports a ``shortfall`` toward its target instead.

    ``pool`` (limited): the opened pool's name→quantity, which bounds every add and
    makes every pool card free.

    ``resolve_object`` (ADR-0025): the folded-object resolver, threaded into
    signal ranking so the tune scorecard sees the SAME commander lanes the
    engine's avenues show (the deck-forge route passes
    ``state.object_resolver``; the deck-tune CLI's ``None`` skips the fold).

    ``values`` (ADR-0073's amendment "the value readout"): the result gains a
    ``values`` block, what every number family says about each deck card in its own
    unit (``_analysis.value_readout``). It gates nothing: computed after the tune,
    read by nothing in it, and absent by default."""
    owned = dict(owned or {})
    if pool is not None:
        # A pool card is owned in the pool's quantity (or the caller's, if larger).
        for name, qty in pool.items():
            owned[name] = max(qty, owned.get(name, 0))
    deck = hd.deck
    commander_names = {e["name"] for e in deck.get("commanders") or []}
    deck_size = hd.format.deck_size
    fmt = hd.format.name
    template = template_of(hd)
    cal = calibration_for(hd.format.family)
    # The Game the deck plays (starting life, pod vs one opponent, whether commander
    # damage wins), from the Format under the build's medium — ``Format.game`` resolves
    # an override the format cannot honour, and every medium read below uses
    # ``game.medium`` so a raw caller value can't misread it.
    # Drives the closer read and the bracket gate's applicability.
    game = hd.format.game(params.medium)
    # What the medium decides, asked once: the candidate pool (a paper build buys
    # paper printings; a digital one Arena's) and the currency the purse spends.
    paper_only = (
        params.paper_only
        if params.paper_only is not None
        else hd.format.paper_only(game.medium)
    )
    if Format.cost_mode(game.medium) == "wildcards":
        budget, wildcard_budget = None, dict(params.wildcard_budget or {})
    else:
        budget, wildcard_budget = params.budget, None
    identity = _deck_identity(hd)
    # Exact-size legality (CR 903.5a / 903.12d): a deck PAST deck_size is never
    # legal in the Commander family, so the overflow is diagnosed on every run. A
    # size-minimum family (CR 100.2a) has no cap: it reports the shortfall to target.
    total = _counted_total(deck)
    exact = not hd.format.size_is_minimum
    overflow = max(0, total - deck_size) if exact else 0
    shortfall = max(0, deck_size - total)

    # Commander Spellbook is a network round-trip (about 0.5 s): it runs beside the
    # deck's own reads below, none of which needs its answer.
    with ThreadPoolExecutor(max_workers=1) as spellbook:
        combos_job = spellbook.submit(combos_or_none, combos_fn, deck)
        mana = mana_audit(hd)

        # ADR-0029: resolve signals through the Card IR (regex fallback when no
        # sidecar). One extraction pass yields both the ranked signals and the
        # task-#101 emerging-tribal payoff subjects.
        # The counted deck (commanders + main deck): a sideboard never shapes the
        # avenues or the classes.
        read = read_deck_signals(
            hd.deck_records(), commander_names, resolve_object=resolve_object
        )
        deck_signals, payoff_subjects = read.ranked, read.payoff_subjects
        deck_mana = hd.deck_mana
        # The board a commander's need pages count events on: the format's.
        need_board = deck_mana.board
        # ADR-0059: the ladder is a digital deck's population, so only a digital
        # build reads its meta archetype.
        meta = params.meta if medium_is_digital(game.medium) else None
        # The commander as a draw engine grades the deck's Granters and the
        # swap engine's candidates alike (ADR-0040 §2).
        draw_engine = commander_draws(hd, commander_names)
        classes = classify_deck(
            hd,
            deck_signals,
            commander_names,
            deck_mana=deck_mana,
            meta=meta,
            draw_engine=draw_engine,
        )
        combos = combos_job.result()
    combo_count = len((combos or {}).get("combos") or [])
    # Cards in a combo line are protected from the cut proposer (ADR-0029): the
    # deterministic core must not quietly cut a combo piece.
    combo_pieces = {
        name
        for combo in (combos or {}).get("combos") or []
        for name in combo.get("cards") or []
    }
    # The curve the deck actually plays: each nonland at its effective cost (a warp or
    # evoke card at the cheaper cost), so shape and efficiency read the real speed.
    nonland = [c for c in classes if c.bucket != "land"]
    avg_cmc = sum(c.cmc * c.quantity for c in nonland) / max(
        1, sum(c.quantity for c in nonland)
    )
    curve: Counter[int] = Counter()
    for c in nonland:
        curve[int(c.cmc)] += c.quantity

    shape_r = infer_shape(
        classes,
        avg_cmc=avg_cmc,
        combo_present=combo_count > 0,
        override=params.shape_override,
    )
    shape = shape_r.shape

    # ADR-0041: the lands row is mana_audit's own band — never a second derivation.
    # The rows are the family's template over the MAIN deck (a sideboard fills no
    # slot).
    budgets = banded_slot_budgets(
        hd.expanded(zones=("cards",)),
        mana["land_band"],
        deck_size=deck_size,
        shape=shape,
        template=template,
        deck_mana=deck_mana,
    )
    # ADR-0040 §1 (Grant-covered role, deck-forge GLOSSARY.md): does a commander's
    # own ability GRANT structurally cover a short Spine role for every recipient
    # body (the Sliver Weftwinder shape)? The band NUMBER is untouched — this only
    # annotates the short role's row; ``issues.Sourcing`` reads it and downgrades the
    # shortfall to advisory (sourcing nothing for it) without suppressing it.
    commander_records = [c.record for c in classes if c.bucket == "commander"]
    # What the commanders ask the deck for, read once for every reader below.
    all_needs = commander_needs(commander_records, need_board)
    if cal.commander_axes:
        for role, name in grant_coverage.covered_roles(commander_records).items():
            band = budgets.get(role)
            if band is not None and band["deviation"] < 0:
                band["grant_covered"] = True
                band["grant_covered_by"] = name
    # Whether a fringe play-rate may mark a card low-value (never one-on-one).
    condemns = cal.playrate_condemns(multiplayer=game.multiplayer)
    eff = metrics.efficiency(
        classes, shape=shape, avg_cmc=avg_cmc, deck_size=deck_size, cal=cal
    )
    foc = metrics.focus(
        classes,
        deck_size=deck_size,
        deck_signals=deck_signals,
        commander_idents=read.commander_idents,
        emitters=read.emitters,
        medium=game.medium,
        tribal_payoff_subjects=payoff_subjects,
        cal=cal,
        playrate_condemns=condemns,
        base_rates=ident_base_rates() if cal.playrate_meaningful else None,
    )
    # Focus now knows which avenues are built: an Engine card feeding only fed
    # ones is dead weight here (classification ran before focus could tell), so
    # it re-buckets as filler for every read below — the cut ranking, the
    # dead-weight count, the size cuts.
    fed_only = set(foc["fed_only_cards"])
    if fed_only:
        classes = [
            replace(c, bucket="filler") if c.name in fed_only else c for c in classes
        ]
    # A template row whose members are mostly cards the commander's lanes serve
    # is the lane counted by another name — Gimbal's twenty-one rocks are "ramp
    # over by 9", Morska's Clues "card draw over by 7" (2026-10-18) — so it is
    # reported and never trimmed (``lane_row``: the issue goes advisory, the row
    # is no cut pool), the Grant-covered shape on the over side.
    lane_members = set(foc.get("commander_lane_members") or ())
    if lane_members:
        for role, band in budgets.items():
            if role == "lands" or band["deviation"] <= 0 or band.get("advisory"):
                continue
            members = [
                c.name
                for c in swaps_mod.over_row_members(
                    classes, role, budgets, template=template
                )
            ]
            if members and len(lane_members.intersection(members)) * 2 >= len(members):
                band["lane_row"] = True
    # A ramp or card-draw row over its band under a commander whose plan is
    # its top end (a need for spells at six or more mana: Zhulodok's colorless
    # 7+ cascades) is the plan's fuel — reported and never trimmed, as a lane
    # row is. Eldrazi Unbound trimmed four rocks and three draw engines where
    # its guides add rocks, lands and draw (2026-11-01).
    if any((need.mana_floor or 0) >= TOP_END_FLOOR for need in all_needs):
        for role in ("ramp", "card_draw"):
            row = budgets.get(role)
            if row is not None and row["deviation"] > 0 and not row.get("advisory"):
                row["plan_fuel"] = True
    tmpl = metrics.template_deviation(budgets)
    meta_missing = meta.missing_from(c.name for c in classes) if meta else []
    wins = metrics.win_conditions(
        classes,
        shape=shape,
        combo_count=combo_count,
        deck_size=deck_size,
        game=game,
        cal=cal,
    )
    prot = metrics.protection(
        classes, shape=shape, deck_size=deck_size, voltron=wins["voltron"], cal=cal
    )
    # Commander fit only means something with a commander to fit (None otherwise —
    # the scorecard says so, the SPA renders nothing).
    cfit = metrics.commander_fit(classes, foc) if cal.commander_axes else None
    # The commander's need pages (ADR-0061): built once here so the upgrade
    # remedy (a need-supplying cut goes to its need's page) and the swap engine's
    # shared theme adds read the same pages. Only where play-rate orders a page
    # (the Commander family) and a tune will propose swaps.
    need_avenues: list[tuple[str, int, dict]] = []
    needs: tuple[Need, ...] = ()
    if params.max_swaps > 0 and cal.commander_axes and cal.playrate_meaningful:
        needs = all_needs
        need_avenues = swaps_mod.need_pages(
            needs,
            [c.record for c in classes for _ in range(max(1, c.quantity))],
            search_fn=search_fn,
            identity=identity,
            fmt=fmt,
            paper_only=paper_only,
        )
    # The mana-base plan (Phase C): the lands the tune may swap, read once here
    # for the issue list and the swap engine. A land on the plan — one a main
    # lane serves or a commander need counts — stays.
    land_plan = None
    land_pool: list[dict] = []
    fits_need = need_predicate(all_needs)
    mains = set(foc.get("mains") or ())
    on_plan = {
        c.name
        for c in classes
        if c.bucket == "land" and (mains.intersection(c.served) or fits_need(c.record))
    }
    # The fixing pass (ADR-0071): a deck whose colour screw is past the line
    # gets fixing land swaps on its own, with no flag, in every family (lands,
    # not roles: Competitive Brawl's too); a deck under the line is left alone.
    screw_block = mana.get("colour_screw") or {}
    fixing = None
    if params.max_swaps > 0 and float(screw_block.get("deck") or 0.0) > FIXING_LINE:
        fixing = mana_base.FixingSetup(
            cards=tuple((dict(r), q) for r, q in hd.deck_quantities(zones=("cards",))),
            commanders=tuple(dict(r) for r in commander_records),
            multiplayer=game.multiplayer,
            identity=(
                frozenset(
                    c for r in commander_records for c in r.get("color_identity") or ()
                )
                if commander_records
                else None
            ),
            keep=lambda r: r.get("name", "") in on_plan,
        )
        land_pool = swaps_mod.land_pool(
            search_fn=search_fn, identity=identity, fmt=fmt, paper_only=paper_only
        )
    if (
        params.land_swaps
        and params.max_swaps > 0
        and cal.commander_axes
        and cal.playrate_meaningful
    ):
        land_plan = mana_base.land_plan(
            [c.record for c in classes if c.bucket == "land"],
            mana,
            keep=lambda r: r.get("name", "") in on_plan,
            multiplayer=game.multiplayer,
        )
        if land_plan.cuts and not land_pool:
            land_pool = swaps_mod.land_pool(
                search_fn=search_fn, identity=identity, fmt=fmt, paper_only=paper_only
            )
    issues = top_issues(
        efficiency_r=eff,
        focus_r=foc,
        template_r=tmpl,
        wincons_r=wins,
        protection_r=prot,
        commander_r=cfit,
        sourcing=Sourcing(
            foc,
            deck_signals,
            budgets,
            game=game,
            keep=keep_search(commander_records) if cal.commander_axes else None,
            commander_idents=read.commander_idents,
            poisons=wins["poisons"],
            closer=metrics.closer_read(cal),
            need_avenues=need_avenues,
            protection_low=prot.get("status") == "low",
        ),
        near_misses=suggestable_near_misses(combos, params.target_bracket),
        meta_missing=[c for c in meta_missing if not c["land"]][:META_CORE_ISSUES],
        land_cuts=len(land_plan.cuts) if land_plan is not None and land_pool else 0,
        colour_screw=(
            (float(screw_block.get("deck") or 0.0), FIXING_LINE)
            if fixing is not None
            else None
        ),
        role_rows=hd.format.role_rows,
    )

    # ADR-0030: a target-bracket constraint gate, only when a target was chosen —
    # and only in the Commander family (WotC's brackets are a Commander construct).
    bracket = (
        bracket_gate(
            hd.records,
            params.target_bracket,
            combos=combos,
            multiplayer=game.multiplayer,
        )
        if params.target_bracket is not None and cal.commander_axes
        else None
    )

    # The cut checklist's near-untouchables: cards that copy the commander, double or
    # copy an ability it has, or lend it activated abilities from another zone. The
    # proposer never cuts one (the same protection combo pieces get).
    multipliers = (
        commander_multipliers(
            [c.record for c in classes if c.bucket != "commander"],
            [c.record for c in classes if c.bucket == "commander"],
        )
        if cal.commander_axes
        else {}
    )

    scorecard = {
        "shape": {
            "value": shape,
            "inferred": shape_r.inferred,
            "scores": {k: round(v, 2) for k, v in shape_r.scores.items()},
            "evidence": shape_r.evidence,
        },
        "efficiency": eff,
        "focus": _focus_public(foc),
        "template": tmpl,
        "wincons": wins,
        "protection": prot,
        "commander_fit": cfit,
        "top_issues": [issue.to_json() for issue in issues],
        "counts": _bucket_counts(classes),
        # Counted size vs the format's size: exact for the Commander family (CR
        # 903.5a / 903.12d — overflow > 0 means "N over legal size" and drives
        # `size_cuts` below), a target over a CR minimum otherwise (shortfall > 0
        # means "N to go").
        "size": {
            "total": total,
            "deck_size": deck_size,
            "exact": exact,
            "overflow": overflow,
            "shortfall": shortfall,
        },
        # ADR-0029 enrichment: surface the mechanical reads the spine no longer leaves
        # to the agent — full mana audit (not just the land count), the curve histogram,
        # and the combo list (not just a tally).
        "mana": mana,
        "curve": dict(sorted(curve.items())),
        "combos": combos or {"combos": []},
        "bracket": bracket,
        "commander_multipliers": multipliers,
        "meta": (
            {
                **meta.to_json(),
                "missing_core": meta_missing,
                "low_share": sorted(c.name for c in classes if c.meta_rare),
            }
            if meta is not None
            else None
        ),
    }

    # Win-con floor protection (ADR-0029, sibling to combo-piece protection): at/below
    # the heuristic win-con floor, don't let the proposer cut a card the SAME scorecard
    # counts as a finisher — that would drop it below the floor it just reported. A
    # synthetic voltron closer (ADR-0024 amendment) is its equipment/aura pieces, so
    # those are what it protects. Above the floor, marginal finishers stay trimmable.
    wincon_protect = (
        set(wins["cards"]) | set(wins["voltron_cards"])
        if wins["count"] <= wins["target"][0]
        else set()
    )
    protected = combo_pieces | wincon_protect | set(multipliers)

    # Over-legal-size cuts (legality-driven, so NOT gated on max_swaps — even a
    # max_swaps=0 scorecard run reports them): exactly `overflow` proposals (or
    # as many as safely exist) from the same lowest-value-first cut ranking the
    # swap engine uses. CR 903.5a makes 100 both the minimum AND maximum
    # Commander deck size (Brawl: exactly 60, CR 903.12d), so trimming to
    # deck_size is a legality fix, not a tuning choice.
    size_cut_list: list[dict] = []
    if overflow > 0:
        # The exact-size CR citation (CR 903.5a for the 100-card family, CR 903.12d
        # for Brawl) lives on the Format; other formats have no CR maximum.
        rule = hd.format.size_rule
        legal = (
            f"the legal {deck_size} ({rule})" if rule else f"the {deck_size}-card size"
        )
        size_cut_list = swaps_mod.size_cuts(
            classes,
            overflow=overflow,
            budgets=budgets,
            focus=swaps_mod.CutFocus.from_focus(foc),
            message=f"deck is {overflow} over {legal} — cut",
            protected=protected,
            medium=game.medium,
            playrate_condemns=condemns,
            # Maindeck-only: cutting a sideboard card wouldn't shrink the total.
            eligible={r.get("name", "") for r in hd.expanded(zones=("cards",))},
        )
        # A card already proposed as a size cut must not be double-proposed by
        # the regular paired-swap machinery below.
        protected = protected | {c["name"] for c in size_cut_list}

    swaps_out: dict = {
        "swaps": [],
        "spent": 0.0,
        "wildcards_spent": None,
        "note": None,
        "fixing": None,
    }
    if params.max_swaps > 0 and hd.has_records:
        # ADR-0041: the floor (not the band's comfortable-max top), so a deck
        # already inside its band never reports a phantom land shortfall.
        land_floor = int(mana["land_band"]["floor"])
        fill_slots, land_gap = _fill_gap(hd, deck_size, land_floor)
        swap_ctx = swaps_mod.SwapContext(
            budgets=budgets,
            focus_result=foc,
            deck_signals=deck_signals,
            commander_idents=read.commander_idents,
            emitters=read.emitters,
            commanders=commander_records,
            search_fn=search_fn,
            identity=identity,
            fmt=fmt,
            paper_only=paper_only,
            owned=owned,
            budget=budget,
            max_swaps=params.max_swaps,
            top_heavy=eff["verdict"] == "top-heavy",
            protection_target=prot["target"] if prot["wants_protection"] else 0,
            protection_count=prot["count"],
            draw_engine_commander=draw_engine,
            fill_slots=fill_slots,
            wildcard_budget=wildcard_budget,
            protected=protected,
            medium=game.medium,
            game_changer_room=_game_changer_room(bracket),
            template=template,
            max_copies=hd.format.max_copies,
            available=pool,
            playrate=cal.playrate_meaningful,
            playrate_condemns=condemns,
            curve_room=cal.curve_room,
            settle_order=params.settle_order,
            exclude=params.exclude,
            deck_mana=deck_mana,
            need_avenues=need_avenues,
            needs=needs,
            land_plan=land_plan,
            land_pool=land_pool,
            fixing=fixing,
            multiplayer=game.multiplayer,
        )
        swaps_out = swaps_mod.propose_swaps(classes, issues, swap_ctx)
        # The fill pass deliberately skips lands; flag any mana-base shortfall so the
        # user runs the land tooling (balance-lands), not Tune, to finish it.
        if land_gap > 0:
            land_note = (
                f"Also ~{land_gap} lands short — run Balance Lands to finish the "
                "mana base."
            )
            swaps_out["note"] = (
                f"{swaps_out['note']} {land_note}" if swaps_out["note"] else land_note
            )

    suggestions = None
    if params.suggest_commander and cal.commander_axes:
        suggestions = commander_fit.suggest_commanders(
            classes,
            deck_signals,
            viable_labels=[a["label"] for a in foc["viable_avenues"]],
            identity=identity,
            fmt=fmt,
            paper_only=paper_only,
            search_fn=search_fn,
            owned=set(owned),
        )

    result = {
        "scorecard": scorecard,
        # Legality-driven trims for an over-sized deck (empty when at/under
        # deck_size) — separate from `swaps` because they need no add, no
        # budget, and no max_swaps allowance.
        "size_cuts": size_cut_list,
        "swaps": swaps_out["swaps"],
        "spent": swaps_out["spent"],
        "wildcards_spent": swaps_out["wildcards_spent"],
        "swaps_note": swaps_out["note"],
        # ADR-0071: the deck's colour screw as the audit reads it, and the fixing
        # pass's account (before / after its swaps, the short colours, how many
        # swaps, why it stopped; None when the deck was under the line or no
        # swaps were asked for).
        "colour_screw": {
            "deck": screw_block.get("deck"),
            "line": FIXING_LINE,
            "past_line": float(screw_block.get("deck") or 0.0) > FIXING_LINE,
            "colours": screw_block.get("colours") or [],
            "fixing": swaps_out.get("fixing"),
        },
        "commander_suggestions": suggestions,
        # The adds this run was told never to propose (the builder's rejections).
        "excluded": sorted(params.exclude),
    }
    if values:
        # the value readout: after every decision of the tune, read by none of them
        from mtg_utils._analysis.value_readout import deck_values

        result["values"] = deck_values(
            hd.deck_records(),
            hd.format.board,
            plan_deck=[r for r, n in hd.deck_quantities() for _ in range(n)],
            commanders=[str(c.get("name") or "") for c in hd.commanders],
        )
    return result
