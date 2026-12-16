"""CLI: deck-tune — the deterministic tuner spine for deck-wizard Step 6 (ADR-0029).

A thin adapter over ``_tuner.tune`` — the SAME skill-agnostic core deck-forge runs at
``POST /api/tune`` (ADR-0023). It builds a ``HydratedDeck``, injects ``card_search`` as
``search_fn`` and ``combo-search`` as ``combos_fn``, ensures the Card IR sidecar, and
emits the scorecard + budgeted swaps as JSON.

    deck-tune <deck.json> [--bulk-data <path>] \
        [--budget N] [--max-swaps N] [--shape ...] [--bracket 1-5] [--land-swaps] \
        [--paper-only] \
        [--exclude <name>]... [--meta auto|off|<archetype>] [--collection <file>] \
        [--values]

Every format family: the template and every floor are the deck's family's
(``Format.family``), and the Commander-only axes — commander fit, the bracket gate —
are omitted from a 60-card or limited scorecard rather than reported empty.
"""

from __future__ import annotations

import functools
import json
from pathlib import Path

import click

from mtg_utils import card_search, combo_search, mark_owned
from mtg_utils._analysis.card_quality import attach_sidecars as attach_quality_sidecars
from mtg_utils._analysis.card_reads import attach_card_read_sidecar
from mtg_utils._analysis.ident_provenance import attach_provenance_sidecar
from mtg_utils._analysis.job_quality import attach_job_read_sidecar
from mtg_utils._tuner.tune import TuneParams, tune
from mtg_utils.card_pool import CardPool
from mtg_utils.deck_cli import (
    acquire_for_cli,
    bulk_data_option,
    cli_meta_context,
    meta_option,
    resolve_bulk_path,
    wildcards_option,
)
from mtg_utils.formats import PoolKind, resolve_deck_medium
from mtg_utils.hydrated_deck import HydratedDeck
from mtg_utils.theme_presets import seed_signal_key_index


def _ensure_ir() -> None:
    """Best-effort Card IR sidecar build before tune()'s first IR lookup (ADR-0029).

    Load-bearing: with no sidecar, EVERY tuner signal path degrades to regex, not just
    the patched extraction. A build failure is non-fatal — it degrades, loudly."""
    import sys

    from mtg_utils._deck_forge.production import ensure_card_ir

    try:
        ensure_card_ir()
    except (OSError, ValueError) as exc:  # corrupt/locked phase data → degrade
        print(
            f"deck-tune: Card IR unavailable ({exc}); using regex path.",
            file=sys.stderr,
        )


@click.command()
@click.argument("deck_json", type=click.Path(exists=True, path_type=Path))
@bulk_data_option
@click.option(
    "--budget", type=float, default=None, help="USD buy budget; omit = owned-only."
)
@click.option("--max-swaps", "max_swaps", default=0, show_default=True)
@click.option(
    "--shape",
    "shape_override",
    type=click.Choice(["aggro", "midrange", "control", "combo"]),
    default=None,
    help="Override the inferred deck shape.",
)
@click.option(
    "--bracket",
    "target_bracket",
    type=click.IntRange(1, 5),
    default=None,
    help="Target Commander bracket — runs the constraint gate (ADR-0030).",
)
@click.option(
    "--land-swaps",
    "land_swaps",
    is_flag=True,
    default=False,
    help="Fix the mana base first: swap tapped mana-only lands and surplus basics "
    "for untapped lands in their colours, within a quarter of the budget "
    "(ADR-0061's plan, Phase C). Counts against --max-swaps.",
)
@click.option(
    "--medium",
    "medium",
    type=click.Choice(["paper", "digital"]),
    default=None,
    help="Deck medium. Defaults to the deck JSON's medium, else by format, same as "
    "deck-forge's DeckSession: the Arena Brawl formats → digital, everything else → "
    "paper. Decides the game the "
    "scorecard reads, the currency (--budget USD vs --wildcards), the candidate "
    "pool, and whether a null EDHREC rank condemns a card (ADR-0040 §4).",
)
@wildcards_option(
    "Arena wildcard budget for a digital build, per rarity: "
    "'mythic=1,rare=4,uncommon=8,common=8'. Omit = owned-only."
)
@click.option(
    "--paper-only/--no-paper-only",
    "paper_only",
    default=None,
    help="Restrict swap-candidate search to paper-legal cards. Defaults to "
    "the inferred/explicit medium (off for digital, on for paper) when "
    "omitted, so it never silently fights --medium.",
)
@click.option(
    "--exclude",
    "exclude",
    multiple=True,
    help="A card never to propose as an add (repeatable) — the CLI's form of "
    "deck-forge's Reject: its slot goes to the next-ranked candidate.",
)
@meta_option("The tuner reads its card shares and core.")
@click.option(
    "--collection",
    "collection_path",
    type=click.Path(exists=True, path_type=Path),
    default=None,
    help="Collection (parsed JSON or Untapped/Moxfield CSV): a candidate add you "
    "own costs nothing, as in deck-forge with a Collection loaded.",
)
@click.option(
    "--compare-commanders",
    "compare_commanders",
    is_flag=True,
    default=False,
    help="Also run the tune under every other command zone the deck can field "
    "(each legend the format accepts, every legal partner pair) and rank them "
    "by post-tune commander fit, then issue load: 'commander_comparison' in the "
    "result. Advisory; proposes no switch.",
)
@click.option(
    "--cube",
    "pool_kind",
    flag_value="cube",
    default=None,
    help="Sealed / draft: treat the pool as a cube's for this run, over the "
    "deck JSON's pool_kind and the detection from its cards. A cube deck is "
    "measured against the cube template: the creature count is advisory and "
    "interaction has no ceiling.",
)
@click.option(
    "--no-cube",
    "pool_kind",
    flag_value="set",
    help="Sealed / draft: treat the pool as one set's for this run.",
)
@click.option(
    "--values",
    "values",
    is_flag=True,
    default=False,
    help="Also print what every number family says about each card of the deck, "
    "each in its own unit, with where each figure comes from and what no number "
    "reads (the 'values' block and a markdown table). Gates nothing; nothing is "
    "added up or converted.",
)
@click.option(
    "--output",
    "output",
    type=click.Path(),
    default=None,
    help="Write the JSON result here instead of stdout.",
)
def main(
    deck_json: Path,
    bulk_data: Path | None,
    *,
    budget: float | None,
    max_swaps: int,
    shape_override: str | None,
    target_bracket: int | None,
    land_swaps: bool,
    medium: str | None,
    wildcards: dict[str, int] | None,
    paper_only: bool | None,
    exclude: tuple[str, ...],
    meta: str,
    collection_path: Path | None,
    compare_commanders: bool,
    pool_kind: PoolKind | None,
    values: bool,
    output: str | None,
) -> None:
    """Diagnose DECK_JSON and (with --max-swaps) propose swaps."""
    bulk_path = resolve_bulk_path(bulk_data)
    hd = acquire_for_cli(deck_json, bulk_data)
    if pool_kind is not None:
        if hd.format.pool_bounded:
            hd = hd.with_pool_kind(pool_kind)
        else:
            click.echo(
                f"Note: {hd.format.name} has no opened pool; --cube / --no-cube "
                "ignored.",
                err=True,
            )
    by_name = hd.by_name

    def spellbook(deck: dict) -> dict:
        return combo_search.combo_search(
            HydratedDeck.from_parsed(deck, by_name=by_name)
        )

    # Commander Spellbook's round-trip (its critical path: 0.5-1.3 s measured
    # 2026-10-26, 1-2 s some days) is asked first, as soon as the deck's names are
    # known, so it overlaps everything after: the Card IR load, the seeding and
    # attaching below, the mirror classes the first stored tree imports, tune()'s
    # deck reads.
    combos_fn = combo_search.asked_early(spellbook, hd.deck)
    _ensure_ir()  # build the sidecar before tune()'s first ir_for lookup
    fmt = hd.format
    if target_bracket is not None and not fmt.has_commander:
        click.echo(
            f"Note: Commander brackets do not apply to {fmt.name}; --bracket ignored.",
            err=True,
        )
    # The medium resolves as deck-forge's DeckSession and deck-rank resolve it
    # (``resolve_deck_medium``: the flag, else the deck JSON's own ``medium``, else
    # the format's default — the Arena Brawl formats default digital); tune() asks
    # the Format for everything else the medium decides. Say which medium was
    # inferred so a paper table isn't tuned as Arena (the medium decides the game
    # the scorecard reads, the currency, the pool).
    effective_medium = resolve_deck_medium(fmt, hd.deck, medium)
    if medium is None and hd.deck.get("medium") is None and len(fmt.media) > 1:
        other = next(m for m in fmt.media if m != effective_medium)
        click.echo(
            f"Note: --medium not given; tuning {fmt.name} as {effective_medium!r} "
            f"(pass --medium {other} for the other).",
            err=True,
        )
    if medium is not None and effective_medium != medium:
        click.echo(
            f"Note: {fmt.name} is not played in {medium!r}; "
            f"using {effective_medium!r}.",
            err=True,
        )
    if budget is not None and fmt.cost_mode(effective_medium) == "wildcards":
        click.echo(
            "Note: a digital build spends Arena wildcards, not USD — --budget is "
            "ignored; pass --wildcards (e.g. rare=4,uncommon=8).",
            err=True,
        )

    # A pool-bounded deck (sealed / draft) searches its opened pool, never the bulk,
    # and every pool card is owned (ADR-0055).
    pool: dict[str, int] | None = None
    if fmt.pool_bounded:
        search = card_search.pool_search_fn(hd.deck_records(zones=("pool",)), fmt)
        pool = {}
        for entry, _rec in hd.entries(zones=("pool",)):
            pool[entry["name"]] = pool.get(entry["name"], 0) + int(
                entry.get("quantity", 1)
            )
    else:
        search = functools.partial(card_search.search_cards, bulk_path)
        # The ranking's per-ability attribution, the job reads' card values and
        # the other per-card tree reads (``card_reads``), persisted across tunes
        # over this bulk (each a third of a precon tune when computed live), and
        # the signals index the presets read, seeded before the tune reads the
        # deck's own cards (the first preset page would seed it anyway, after the
        # classification paid a live signal extraction for each of them) — the
        # hub's warm-up, in its order.
        seed_signal_key_index(bulk_path)
        attach_provenance_sidecar(bulk_path)
        attach_job_read_sidecar(bulk_path)
        attach_card_read_sidecar(bulk_path)
        attach_quality_sidecars(bulk_path)

    meta_ctx = cli_meta_context(hd, effective_medium, meta)
    params = TuneParams(
        budget=budget,
        max_swaps=max(0, max_swaps),
        shape_override=shape_override,
        paper_only=paper_only,
        # The raw choice (flag, else the deck JSON's): tune() resolves it through
        # the Format, to the same effective_medium.
        medium=medium if medium is not None else hd.deck.get("medium"),
        wildcard_budget=wildcards,
        target_bracket=target_bracket,
        land_swaps=land_swaps,
        exclude=frozenset(exclude),
        meta=meta_ctx,
    )
    # The owned map deck-forge's Collection slot gives the tuner, an alias row
    # credited to its canonical name too (``mark_owned.owned_names``).
    owned = (
        mark_owned.collection_owned_names(
            mark_owned.load_collection(collection_path),
            CardPool.load(bulk_path).by_name.get,
        )
        if collection_path is not None
        else None
    )
    result = tune(
        hd,
        search_fn=search,
        params=params,
        owned=owned,
        combos_fn=combos_fn,
        pool=pool,
        values=values,
    )
    if compare_commanders:
        from mtg_utils._tuner.compare_commanders import compare_commanders as compare

        result["commander_comparison"] = compare(
            hd,
            tune_fn=tune,
            search_fn=search,
            params=params,
            owned=owned,
            combos_fn=combos_fn,
            pool=pool,
        )

    text = json.dumps(result, indent=2)
    if output:
        Path(output).write_text(text + "\n", encoding="utf-8")
        click.echo(f"deck-tune: wrote {output}")
    else:
        click.echo(text)
    if values:
        # the readout's table: beside the written JSON, or on stderr so stdout
        # stays one JSON document
        click.echo(result["values"]["markdown"], err=not output)
