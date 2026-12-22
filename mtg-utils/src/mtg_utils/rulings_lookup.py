"""Per-card rulings fetcher: local MTGJSON bulk first, Scryfall API fallback.

Per-card "rulings" are curated notes on how a card actually works — the
closest thing MTG has to case law. MTGJSON's ``AllPrintings`` (ADR-0033,
the card-data source of record) carries them on every printing; this
module aggregates them into a small oracle-id-keyed sidecar
(``mtg_utils._mtgjson.rulings_index``) and serves from it first — no
network round-trip when the card is in local bulk. When the card is
absent from local bulk (or no bulk is configured at all), it falls back
to the Scryfall API's ``/cards/:id/rulings`` endpoint, unchanged from
before this local-first rewire.

Cache layout (fallback path only): one JSON file per ``oracle_id`` at
``<cache_root>/scryfall/rulings/<oracle_id>.json`` holding the raw Scryfall
response, kept by the shared Scryfall client (``_scryfall``, ADR-0068).
``oracle_id`` is used (not ``id``) so rulings are shared across printings —
rulings are attached to the Oracle card, not an individual printing.

Freshness: rulings rarely change once a card is released. The fallback
cache is valid for 30 days, after which a re-fetch is triggered
automatically. Users can force a refresh with ``--refresh`` (local hits
are unaffected — the local sidecar's own freshness is tied to the bulk
file's mtime, not this TTL).

Output schema: every entry's ``rulings`` list uses the Scryfall shape —
``{"published_at": ..., "comment": ...}`` — regardless of source, so
consumers (the CLI's text report, the JSON sidecar) don't special-case
MTGJSON's ``{"date": ..., "text": ...}`` shape. Each entry also carries
an additive ``source`` field (``"mtgjson-bulk"`` or ``"scryfall-api"``).

Two reading modes are OFFLINE and never use the fallback (without a local
MTGJSON bulk they say so): ``--with-rules`` prints each card's text, its
rulings and, once a batch, the defining rules of its keywords;
``--grep`` searches every ruling of every card.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import TYPE_CHECKING, Any

import click
import requests

from mtg_utils import _scryfall, rules_lookup
from mtg_utils._mtgjson.rulings_index import RulingsIndex, load_rulings_index
from mtg_utils._name_index import NameIndex
from mtg_utils._sidecar import atomic_write_json, sha_keyed_path
from mtg_utils.bulk_loader import default_bulk_path
from mtg_utils.scryfall_lookup import lookup_single

if TYPE_CHECKING:
    from collections.abc import Callable

    from mtg_utils.card_pool import CardPool

#: The rulings cache's directory under the Scryfall cache (``_scryfall.cache_dir()``).
CACHE_SUBDIR = "rulings"

# 30 days — rulings are stable; the occasional errata-driven update is
# rare enough that a monthly re-fetch is more than sufficient.
_CACHE_TTL_SECONDS = 30 * 86400


def _cache_dir() -> Path:
    return _scryfall.cache_dir() / CACHE_SUBDIR


def _new_client() -> _scryfall.ScryfallClient:
    return _scryfall.ScryfallClient()


def _fetch_rulings(
    card_id: str,
    client: _scryfall.ScryfallClient,
    *,
    oracle_id: str,
    refresh: bool = False,
) -> list[dict]:
    """Scryfall's ``/cards/:id/rulings`` ``data`` list, cached per *oracle_id* for
    30 days (*refresh* re-fetches)."""
    body = client.get_json(
        f"/cards/{card_id}/rulings",
        cache=_scryfall.Cache(
            f"{CACHE_SUBDIR}/{oracle_id}.json", _CACHE_TTL_SECONDS, refresh
        ),
    )
    data = body.get("data") if isinstance(body, dict) else None
    if not isinstance(data, list):
        return []
    return data


def _normalize_local_rulings(entries: tuple[dict, ...]) -> list[dict]:
    """Normalize MTGJSON's ``{date, text}`` rulings to the Scryfall
    ``{published_at, comment}`` shape, so every consumer of this
    module's output sees one schema regardless of source."""
    return [
        {"published_at": r.get("date", ""), "comment": r.get("text", "")}
        for r in entries
    ]


def lookup_rulings(
    name: str,
    *,
    bulk_path: Path | None = None,
    bulk_index: NameIndex | None = None,
    pool: CardPool | None = None,
    rulings_index: RulingsIndex | None = None,
    refresh: bool = False,
    client: _scryfall.ScryfallClient | None = None,
) -> dict[str, Any]:
    """Return ``{name, oracle_id, rulings, source}`` for a single card.

    The local bulk data (via ``lookup_single``) is used first to resolve
    ``name`` to a canonical ``oracle_id`` — we don't hit ``/cards/named``
    for every rulings call. If the card isn't in bulk data the API
    fallback inside ``lookup_single`` handles it.

    Rulings themselves are served local-first too: when ``rulings_index``
    (or a ``rulings_index`` built lazily from ``bulk_path``) has an entry
    for the resolved ``oracle_id``, it's served directly — no network
    call at all. Otherwise this falls back to the Scryfall API exactly as
    before this local-first rewire, including its 30-day on-disk cache.

    Pass ``pool`` (or a bare ``bulk_index``) / ``rulings_index`` when looking
    up many cards in one session — each rebuild is non-trivial, which
    dominates the per-card cost on a commander-deck-sized batch.
    ``lookup_rulings_batch`` handles this automatically. A ``pool`` also
    resolves a name the bulk holds only as an object (a meld result) with no
    fetch (``CardPool.object_only``).

    Returns an entry whose ``rulings`` is an empty list when the card
    exists but has no rulings, and whose ``oracle_id`` is ``None`` when
    the card itself can't be resolved — callers can surface this as a
    missing-card warning without special-casing.
    """
    card = lookup_single(name, bulk_path=bulk_path, bulk_index=bulk_index, pool=pool)
    if card is None:
        return {"name": name, "oracle_id": None, "rulings": []}
    oracle_id = card.get("oracle_id")
    if not oracle_id:
        # Some Scryfall responses (e.g., tokens) lack oracle_id; skip
        # them rather than erroring so batch callers keep progressing.
        return {"name": name, "oracle_id": None, "rulings": []}
    card_id = card.get("id")

    if rulings_index is None and bulk_path is not None:
        rulings_index = load_rulings_index(bulk_path)
    if rulings_index is not None and oracle_id in rulings_index:
        local_rulings = _normalize_local_rulings(rulings_index[oracle_id])
        return {
            "name": name,
            "oracle_id": oracle_id,
            "rulings": local_rulings,
            "source": "mtgjson-bulk",
        }

    if not card_id:
        return {
            "name": name,
            "oracle_id": oracle_id,
            "rulings": [],
            "source": "scryfall-api",
        }

    if client is None:
        with _new_client() as own:
            rulings = _fetch_rulings(card_id, own, oracle_id=oracle_id, refresh=refresh)
    else:
        rulings = _fetch_rulings(card_id, client, oracle_id=oracle_id, refresh=refresh)
    return {
        "name": name,
        "oracle_id": oracle_id,
        "rulings": rulings,
        "source": "scryfall-api",
    }


def lookup_rulings_batch(
    names: list[str],
    *,
    bulk_path: Path | None = None,
    refresh: bool = False,
) -> list[dict]:
    """Fetch rulings for a list of card names, reusing a single client.

    Loads the bulk name index AND the local rulings sidecar exactly once
    and threads both through every per-card ``lookup_rulings`` call.
    Without this, each card triggered a fresh pickle-sidecar load — a
    100-card commander deck paid ~30s of avoidable I/O for the name
    index alone, and the API fallback was hit once per LOCAL MISS at
    worst rather than once per card.
    """
    pool: CardPool | None = None
    rulings_index: RulingsIndex | None = None
    if bulk_path is not None:
        # Import locally to keep the module import graph narrow for
        # consumers (e.g., the SKILL.md smoke tests) that never batch.
        from mtg_utils.card_pool import CardPool

        pool = CardPool.load(bulk_path)
        rulings_index = load_rulings_index(bulk_path)
    with _new_client() as client:
        return [
            lookup_rulings(
                name,
                pool=pool,
                rulings_index=rulings_index,
                refresh=refresh,
                client=client,
            )
            for name in names
        ]


# ---------------------------------------------------------------------------
# Text report
# ---------------------------------------------------------------------------


def render_text_report(results: list[dict]) -> str:
    total = sum(len(r["rulings"]) for r in results)
    lines = [
        f"rulings-lookup: {total} ruling(s) across {len(results)} card(s)",
        "",
    ]
    for entry in results:
        name = entry["name"]
        rulings = entry["rulings"]
        if entry["oracle_id"] is None:
            lines.append(f"  {name}: NOT FOUND")
            continue
        if not rulings:
            lines.append(f"  {name}: no rulings")
            continue
        lines.append(f"  {name}: {len(rulings)} ruling(s)")
        for ruling in rulings:
            when = ruling.get("published_at", "?")
            text = ruling.get("comment", "")
            lines.append(f"    [{when}] {text}")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Offline reading: cards with their rulings and rules; a search of every ruling
# ---------------------------------------------------------------------------

#: A ruling whose text stands on at least this many cards says little of any one
#: of them: it is printed after the card's own rulings.
_GENERIC_CARDS = 10

#: Keyword actions and keyword abilities (CR 701, 702), and the digital supplement.
_KEYWORD_RULE_RE = re.compile(r"^(70[12]\.\d+|DD\d+(\.\d+)?)")


def _local_data(bulk_path: Path | None) -> tuple[CardPool, RulingsIndex]:
    """The card pool and rulings index of the local MTGJSON bulk. No fallback."""
    from mtg_utils.card_pool import CardPool, NoBulkError

    try:
        pool = CardPool.load(bulk_path)
    except NoBulkError as exc:
        raise click.ClickException(str(exc)) from exc
    index = load_rulings_index(pool.path)
    if index is None:
        msg = (
            f"{pool.path} carries no rulings: this mode reads the local MTGJSON "
            "bulk only; run `download-mtgjson` (or pass --bulk-data)."
        )
        raise click.ClickException(msg)
    return pool, index


def _find_card(pool: CardPool, name: str) -> dict | None:
    return pool.by_name.get(name) or pool.resolve_object(name)


def _face_of(face: dict, card: dict) -> dict[str, str]:
    """One face's printed text; a single-faced card is its own face."""
    size = ""
    if face.get("power") is not None:
        size = f"{face['power']}/{face.get('toughness')}"
    return {
        "name": face.get("name") or card.get("name", ""),
        "mana_cost": face.get("mana_cost") or "",
        "type_line": face.get("type_line") or "",
        "size": size,
        "oracle_text": face.get("oracle_text") or "",
    }


def read_card(
    name: str,
    pool: CardPool,
    index: RulingsIndex,
    spread: Counter[str],
    max_rulings: int | None = None,
) -> dict[str, Any]:
    """One card's faces, keywords and rulings, the generic rulings last.

    *spread* counts the cards each ruling text stands on."""
    card = _find_card(pool, name)
    if card is None:
        return {"name": name, "oracle_id": None}
    faces = card.get("card_faces") or [card]
    keywords: dict[str, str] = {}
    for part in (card, *faces):
        for word in part.get("keywords") or []:
            keywords.setdefault(word.lower(), word)
    rulings = _normalize_local_rulings(index.get(card.get("oracle_id") or "", ()))
    rulings.sort(key=lambda r: spread[r["comment"]] >= _GENERIC_CARDS)
    return {
        "name": card["name"],
        "oracle_id": card.get("oracle_id"),
        "faces": [_face_of(f, card) for f in faces],
        "keywords": list(keywords.values()),
        "ruling_count": len(rulings),
        "rulings": rulings[:max_rulings],
    }


def _plain(text: str) -> str:
    """*text* in lower case with straight quotation marks."""
    for curly, straight in (("\u2019", "'"), ("\u201c", '"'), ("\u201d", '"')):
        text = text.replace(curly, straight)
    return text.lower()


def _ability_words(parsed: dict[str, Any]) -> list[str]:
    """CR 207.2c's list of the ability words, in lower case."""
    text = (rules_lookup.lookup_rule(parsed, "207.2c") or {}).get("text", "")
    listed = _plain(text).split("the ability words are ", 1)[-1].split(".", 1)[0]
    return [w.strip().removeprefix("and ") for w in listed.split(",")]


def _titled_rule(parsed: dict[str, Any], word: str) -> str | None:
    """The keyword rule whose own title is *word* ("Daybound and Nightbound" is two)."""
    titles = (
        (number, re.split(r", | and ", _plain(rule["text"]).rstrip(".")))
        for number, rule in parsed["rules"].items()
        if rule["kind"] == "rule" and _KEYWORD_RULE_RE.fullmatch(number)
    )
    return next((number for number, names in titles if word in names), None)


def _subrules(
    parsed: dict[str, Any], says: Callable[[str], bool], under: str = ""
) -> list[str]:
    """The keyword (CR 701, 702) and token (CR 111.10) subrules whose text *says* so."""
    return [
        number
        for number, rule in parsed["rules"].items()
        if rule["kind"] == "subrule"
        and number.startswith((under,) if under else ("701.", "702.", "111.10"))
        and says(_plain(rule["text"]))
    ]


def _referred_rule(parsed: dict[str, Any], entry: dict[str, Any], word: str) -> list:
    """The subrules of the rule a glossary *entry* names: those that open with *word*
    where the rule is about another one (CR 702.29e under "Cycling"), else its first."""
    refs = sorted(entry["see_rules"], key=lambda r: not _KEYWORD_RULE_RE.match(r))
    if not refs:
        return []
    keyword_rule = _KEYWORD_RULE_RE.match(refs[0])
    ref = keyword_rule.group(1) if keyword_rule else refs[0]
    if opens := _subrules(parsed, lambda text: text.startswith(word), ref):
        return opens[:2]
    if not rules_lookup.lookup_rule(parsed, ref + "a"):
        own = rules_lookup.lookup_rule(parsed, ref)
        return [ref] if own and own.get("text") else [ref + ".1"]
    return [ref + "a", ref + "b"]


def keyword_rules(parsed: dict[str, Any], keyword: str) -> dict[str, Any]:
    """``{keyword, rules, definition}``: the subrules that say what *keyword* means (the
    rule it titles, the rule its glossary entry names, the subrule that quotes it or
    defines its token), else the glossary's definition, else neither."""
    word = _plain(keyword)
    out: dict[str, Any] = {"keyword": keyword, "rules": [], "definition": ""}
    # "[Type]cycling" is CR 702.29e's: "Landcycling" and its kin have no entry.
    variant = "typecycling" if word.endswith("cycling") and word != "cycling" else word
    entry = rules_lookup.lookup_term(parsed, variant)
    if titled := _titled_rule(parsed, word):
        numbers = [titled + "a", titled + "b"]
    elif entry and entry["see_rules"]:
        numbers = _referred_rule(parsed, entry, variant)
    else:
        numbers = _subrules(
            parsed,
            lambda text: (
                f'"{word}' in text or text.startswith((f"a {word} t", f"an {word} t"))
            ),
        )[:2]
    for number in numbers:
        rule = rules_lookup.lookup_rule(parsed, number)
        if rule:
            out["rules"].append({"number": number, "text": rule["text"]})
    if not out["rules"] and entry:
        out["definition"] = entry["definition"]
    return out


def read_cards(
    names: list[str],
    *,
    pool: CardPool,
    index: RulingsIndex,
    parsed: dict[str, Any],
    max_rulings: int | None = None,
    known: frozenset[str] = frozenset(),
) -> dict[str, Any]:
    """Every card of the batch, then each of their keywords' rules once.

    *known* (lowercase) are keywords already read, which are left out."""
    spread = Counter(r["text"] for rulings in index.values() for r in rulings)
    cards = [read_card(n, pool, index, spread, max_rulings) for n in names]
    words: dict[str, str] = {}
    for card in cards:
        for word in card.get("keywords", []):
            words.setdefault(word.lower(), word)
    return {
        "effective_date": parsed.get("effective_date", ""),
        "cards": cards,
        "keywords": [
            keyword_rules(parsed, word)
            for key, word in words.items()
            if key not in known
        ],
        "ability_words": _ability_words(parsed),
        "seen": sorted(known | set(words)),
    }


def render_cards(result: dict[str, Any]) -> str:
    lines = [f"rulings-lookup: {len(result['cards'])} card(s)"]
    for card in result["cards"]:
        lines.append("")
        if card["oracle_id"] is None:
            lines.append(f"## {card['name']}: NOT FOUND in the local bulk")
            continue
        lines.append(f"## {card['name']}")
        for face in card["faces"]:
            head = [face["mana_cost"] or "-", face["type_line"], face["size"]]
            if len(card["faces"]) > 1:
                head.insert(0, face["name"])
            lines.append(" | ".join(h for h in head if h))
            lines.extend(f"  {t}" for t in face["oracle_text"].splitlines())
        shown = card["rulings"]
        if not card["ruling_count"]:
            lines.append("  Rulings: none")
            continue
        lines.append(f"  Rulings ({len(shown)} of {card['ruling_count']}):")
        lines.extend(f"   - [{r['published_at']}] {r['comment']}" for r in shown)
    if result["keywords"]:
        lines.append("")
        lines.append(f"# Rules (effective {result['effective_date']})")
    for word in result["keywords"]:
        said = " ".join(f"[{r['number']}] {r['text']}" for r in word["rules"])
        said = said or word["definition"].replace("\n", " ")
        said = said or (
            "an ability word: it has no rules text (CR 207.2c), read what the card says"
            if word["keyword"].lower() in result["ability_words"]
            else "not in the rules' keywords or glossary: try rules-lookup --grep"
        )
        lines.append(f"- {word['keyword']}: {said}")
    if result["seen"]:
        lines.append("")
        lines.append(f'Hand on: --known "{",".join(result["seen"])}"')
    return "\n".join(lines) + "\n"


def grep_rulings(
    pattern: re.Pattern[str],
    *,
    pool: CardPool,
    index: RulingsIndex,
    names: list[str] | None = None,
) -> dict[str, Any]:
    """Every ruling *pattern* matches, of every card or only of *names*."""
    titles: dict[str, str] = {}
    for card in pool.cards:
        if oid := card.get("oracle_id"):
            titles.setdefault(oid, card.get("name", ""))
    missing: list[str] = []
    wanted: set[str] | None = None
    if names is not None:
        wanted = set()
        for name in names:
            found = _find_card(pool, name)
            if found is None:
                missing.append(name)
            else:
                wanted.add(found.get("oracle_id") or "")
    hits = [
        {
            "name": titles.get(oid, oid),
            "published_at": r["date"],
            "comment": r["text"],
        }
        for oid, rulings in index.items()
        if wanted is None or oid in wanted
        for r in rulings
        if pattern.search(r["text"])
    ]
    hits.sort(key=lambda h: (h["name"], h["published_at"]))
    return {
        "pattern": pattern.pattern,
        "card_count": len({h["name"] for h in hits}),
        "ruling_count": len(hits),
        "not_found": missing,
        "hits": hits,
    }


def render_grep(result: dict[str, Any], limit: int) -> str:
    counts = f"{result['ruling_count']} ruling(s) on {result['card_count']} card(s)"
    lines = [f"rulings-lookup: {counts} match {result['pattern']!r}"]
    if result["not_found"]:
        lines.append(f"NOT FOUND: {'; '.join(result['not_found'])}")
    for hit in result["hits"][:limit]:
        text = " ".join(hit["comment"].split())
        lines.append(f"  {hit['name']} [{hit['published_at']}] {text}")
    if result["ruling_count"] > limit:
        lines.append(f"  ... {result['ruling_count'] - limit} more (raise --limit)")
    return "\n".join(lines) + "\n"


def _read_names_file(path: Path) -> list[str]:
    """A JSON name list or deck JSON, or one card name a line."""
    text = path.read_text(encoding="utf-8")
    if text.lstrip().startswith(("[", "{")):
        return _extract_names(json.loads(text))
    return [line.strip() for line in text.splitlines() if line.strip()]


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


@click.command()
@click.option(
    "--card",
    "card_names",
    multiple=True,
    help="Card name to look up (may be repeated).",
)
@click.option(
    "--batch",
    "batch_path",
    type=click.Path(exists=True, path_type=Path),
    default=None,
    help="JSON file: a list of card names OR a parsed deck JSON.",
)
@click.option(
    "--bulk-data",
    "bulk_path",
    type=click.Path(exists=True, path_type=Path),
    default=None,
    help=(
        "MTGJSON AllPrintings.json (or legacy Scryfall bulk) for local "
        "name resolution and local-first rulings; defaults to the "
        "auto-discovered download-mtgjson cache path if omitted."
    ),
)
@click.option(
    "--refresh",
    is_flag=True,
    help="Ignore the 30-day on-disk cache and force a fresh fetch.",
)
@click.option(
    "--output",
    "output_path",
    type=click.Path(dir_okay=False, path_type=Path),
    default=None,
    help="Override the default sha-keyed path for the full JSON sidecar.",
)
@click.option(
    "--with-rules",
    is_flag=True,
    help=(
        "With --card / --batch, offline: each card's text, its rulings, and once "
        "for the batch the defining rules of their keywords."
    ),
)
@click.option(
    "--max-rulings",
    type=click.IntRange(min=0),
    default=None,
    help="--with-rules: rulings per card, generic ones last. All if omitted.",
)
@click.option(
    "--known",
    default="",
    help="--with-rules: comma-separated keywords already read, left out.",
)
@click.option(
    "--rules-file",
    type=click.Path(path_type=Path),
    default=None,
    help="--with-rules: the comprehensive-rules*.txt. Defaults to newest match.",
)
@click.option(
    "--grep",
    "grep_pattern",
    default=None,
    help="Offline: regex (any case) over every ruling of every card.",
)
@click.option(
    "--names-file",
    type=click.Path(exists=True, path_type=Path),
    default=None,
    help="--grep: only these cards (JSON list, deck JSON, or a name a line).",
)
@click.option(
    "--limit",
    type=click.IntRange(min=0),
    default=40,
    show_default=True,
    help="--grep: hits printed (the sidecar holds all).",
)
def main(
    card_names: tuple[str, ...],
    batch_path: Path | None,
    bulk_path: Path | None,
    output_path: Path | None,
    rules_file: Path | None,
    max_rulings: int | None,
    known: str,
    grep_pattern: str | None,
    names_file: Path | None,
    limit: int,
    *,
    refresh: bool,
    with_rules: bool,
) -> None:
    """Fetch Scryfall per-card rulings for one or more cards."""
    if not with_rules and (max_rulings is not None or known or rules_file):
        msg = "--max-rulings, --known and --rules-file go with --with-rules"
        raise click.UsageError(msg)
    if grep_pattern is not None:
        if card_names or batch_path or with_rules:
            msg = "--grep takes no --card, --batch or --with-rules (use --names-file)"
            raise click.UsageError(msg)
        try:
            pattern = re.compile(grep_pattern, re.IGNORECASE)
        except re.error as exc:
            msg = f"bad --grep regex: {exc}"
            raise click.UsageError(msg) from exc
        wanted = _read_names_file(names_file) if names_file else None
        pool, index = _local_data(bulk_path)
        found = grep_rulings(pattern, pool=pool, index=index, names=wanted)
        key = ("grep", grep_pattern, pool.path, json.dumps(wanted))
        _emit(found, render_grep(found, limit), output_path, key)
        return
    if names_file is not None:
        msg = "--names-file goes with --grep"
        raise click.UsageError(msg)

    names: list[str]
    batch_content: str
    if batch_path is not None:
        batch_content = batch_path.read_text(encoding="utf-8")
        payload = json.loads(batch_content)
        names = _extract_names(payload)
    elif card_names:
        names = list(card_names)
        batch_content = ""
    else:
        msg = "Specify --card NAME (repeatable) or --batch <path>"
        raise click.UsageError(msg)

    if with_rules:
        pool, index = _local_data(bulk_path)
        try:
            rules_path = rules_lookup.resolve_rules_path(
                rules_file, input_path=batch_path
            )
        except FileNotFoundError as exc:
            raise click.ClickException(str(exc)) from exc
        result = read_cards(
            names,
            pool=pool,
            index=index,
            parsed=rules_lookup.load_rules(rules_path),
            max_rulings=max_rulings,
            known=frozenset(k.strip().lower() for k in known.split(",") if k.strip()),
        )
        key = ("with-rules", tuple(names), pool.path, rules_path, max_rulings, known)
        _emit(result, render_cards(result), output_path, key)
        return

    if bulk_path is None:
        bulk_path = default_bulk_path()

    try:
        results = lookup_rulings_batch(names, bulk_path=bulk_path, refresh=refresh)
    except requests.RequestException as exc:
        raise _scryfall.unreachable(
            "rulings the local bulk lacks",
            exc,
            offline=(
                "Rulings are served from the local bulk first: run `uv run "
                "download-mtgjson` to get or refresh it."
            ),
        ) from exc

    key = (tuple(names), bulk_path, refresh, batch_content)
    _emit(results, render_text_report(results), output_path, key)


def _emit(data: object, report: str, output_path: Path | None, key: tuple) -> None:
    """Write the full JSON sidecar, print the report and where the JSON is."""
    if output_path is None:
        output_path = sha_keyed_path("rulings-lookup", *key)
    else:
        output_path = output_path.resolve()
    atomic_write_json(output_path, data)
    click.echo(report, nl=False)
    click.echo(f"\nFull JSON: {output_path}")


def _extract_names(payload: list | dict) -> list[str]:
    """Thin shim over ``parse_deck.extract_deck_names`` (canonical impl).

    Kept module-local so existing callers / tests that import from this
    module still work.
    """
    from mtg_utils.parse_deck import extract_deck_names

    return extract_deck_names(payload)
