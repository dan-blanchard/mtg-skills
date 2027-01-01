"""COVERAGE as a standing query: which abilities of which cards a family's number reads.

The finish line (the owner's decisions of 2026-12-15): every ability of every PLAYED
card is COVERED, that is it has a link with a number in some family, or it is on the
short reviewed no-value list; a stated number counts, counted apart. A one-off census
measured it once (``~/mtg/tuner-work/cause-graph/drafts/coverage-census.md``); this
module makes it a query over any full dump:

- THE ROWS (``workers/coverage.py``, the step ``add_rows``): one row per ability unit of
  every card, with the links each family builds from that unit's own instructions and
  each link's number on the Brawl board. The row of a card and the registry of families
  it reads are the TARGET tree's (``_analysis/links/families.py``, the neutral module
  the value readout reads too), so its ``SRCHASH`` covers them. Written beside a full
  dump as ``coverage.jsonl.gz``, stamped ``COVERHASH`` (the worker's bytes). Neither is
  in ``KITHASH`` nor compared by the verdict: a readout, so a change to it invalidates
  no baseline (ADR-0072's amendment "coverage rows"). ``--board limited|commander``
  writes a second file, ``coverage-<board>.jsonl.gz`` (stamp ``COVERHASH-<board>``);
  every row and the stamp name the board, and rows of another board are refused.
- THE CLASSIFICATION (``classify``, ``_analysis/links/ability_classes.py``, the
  value readout's too): a pure function of one card's rows and ``Rules``.
  The default rules are the census's with its independent check's corrections and the
  owner's no-value list; ``Rules.census()`` is the census's own definitions, read off
  the same rows, so the two headlines can be put side by side and every difference
  attributed (``attribute``).
- THE QUERY (``proof-kit coverage``, ``report`` / ``diff``): the headline, the work list
  by class with its "alone" counts, the parser's share, and a diff against another dump.

No card name and no card text is read here: the classes are phase's structure (tags,
modes, the affected filter, a ChangeZone's zones and target), and a keyword's own unit
is told by phase's "CR 702.N" marker against CR 702's section names
(``KEYWORD_SECTIONS``, the Comprehensive Rules of 2026-11-06).
"""

from __future__ import annotations

import csv
import gzip
import json
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, replace
from pathlib import Path

from mtg_utils._analysis.links.ability_classes import (
    CENSUS_FAMILIES,
    DEFAULT,
    OWED,
    QUICK,
    A,
    Ability,
    B,
    D,
    E,
    G,
    L,
    N,
    R,
    Rules,
    U,
    V,
    W,
    X,
    Z,
    card_class,
    classify,
    covered_input,
    norm,
    not_priced,
    priced,
)
from mtg_utils._analysis.links.answers import said
from mtg_utils._proof_kit import duckrun
from mtg_utils._proof_kit import dump as kit_dump

ROWS = "coverage.jsonl.gz"
STAMP = "COVERHASH"
WORKER = "coverage.py"  # in ``dump.WORKERS``
BOARDS = ("limited", "brawl", "commander")
DEFAULT_BOARD = "brawl"  # the target's ``families.COVERAGE_BOARD``


class BoardError(Exception):
    """Rows of another board than the one asked for."""


def _suffix(board: str) -> str:
    return "" if board == DEFAULT_BOARD else f"-{board}"


def rows_name(board: str = DEFAULT_BOARD) -> str:
    return ROWS.replace(".", f"{_suffix(board)}.", 1)


def stamp_name(board: str = DEFAULT_BOARD) -> str:
    return STAMP + _suffix(board)


# ── the dump's rows and the pool ────────────────────────────────────────────────
def read_rows(dump_dir: Path, board: str = DEFAULT_BOARD) -> dict[str, dict]:
    p = Path(dump_dir) / rows_name(board)
    if not p.is_file():
        opt = "" if board == DEFAULT_BOARD else f" --board {board}"
        raise FileNotFoundError(
            f"{p} does not exist: dump the tree with this kit (`proof-kit dump`), or "
            "add "
            f"the rows to a finished dump (`proof-kit coverage-rows <source> <dump>"
            f"{opt}`)"
        )
    with gzip.open(p, "rt") as fh:
        rows = {(r := json.loads(line))["name"]: r for line in fh if line.strip()}
    # rows from before the board was stamped are the Brawl board's
    other = {r.get("board", DEFAULT_BOARD) for r in rows.values()} - {board}
    if other:
        raise BoardError(
            f"REFUSED: {p} holds rows of the {', '.join(sorted(other))} board, not "
            f"{board}: rows of two boards are never compared"
        )
    return rows


@dataclass(frozen=True)
class PoolCard:
    weight: float
    land: bool


def read_pool(path: Path) -> tuple[dict[str, PoolCard], dict[str, str]]:
    """The played pool: ``name``, ``play_weight`` (or ``weight``) and ``is_land`` per
    card, from .parquet (by pyarrow where importable, else by the kit's DuckDB
    script), .jsonl or .csv; and, where the file carries it, each card's
    ``card_class`` as an earlier census put it (its known answer)."""
    path = Path(path)
    rows: list[dict]
    if path.suffix == ".parquet":
        try:
            import pyarrow.parquet as pq  # ty: ignore[import-not-found]

            rows = pq.read_table(path).to_pylist()
        except ImportError:
            rows = _parquet_by_duckdb(path)
    elif path.suffix == ".csv":
        with path.open() as fh:
            rows = list(csv.DictReader(fh))
    else:
        rows = [json.loads(x) for x in path.read_text().splitlines() if x.strip()]
    out, old = {}, {}
    for r in rows:
        w = r.get("play_weight", r.get("weight"))
        land = r.get("is_land")
        if isinstance(land, str):
            land = land.strip().lower() in ("1", "true", "yes")
        out[str(r["name"])] = PoolCard(float(w or 0.0), bool(land))
        if r.get("card_class"):
            # the census called a card covered by its proposed C alone "covered (C
            # only)"; its C is the no-value list here
            old[str(r["name"])] = str(r["card_class"]).replace(
                "covered (C only)", "covered (counted elsewhere only)"
            )
    return out, old


def _parquet_by_duckdb(path: Path) -> list[dict]:
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "pool.jsonl"
        argv = duckrun.command("pool_rows.py")
        if argv is None:
            raise SystemExit(duckrun.NO_UV)
        r = subprocess.run(
            [*argv, str(path), str(out)], text=True, capture_output=True, check=False
        )
        if r.returncode or not out.is_file():
            raise SystemExit(f"cannot read the pool {path}: {r.stderr[-200:]}")
        return [json.loads(x) for x in out.read_text().splitlines() if x.strip()]


def whole_bulk(rows: dict[str, dict]) -> dict[str, PoolCard]:
    """No pool: every card of the dump, each its share of its side (lands apart)."""
    lands = [n for n, r in rows.items() if r.get("land")]
    rest = [n for n in rows if n not in set(lands)]
    out = {n: PoolCard(1 / len(rest), land=False) for n in rest}
    out.update({n: PoolCard(1 / len(lands), land=True) for n in lands})
    return out


# ── the query ────────────────────────────────────────────────────────────────────
@dataclass
class Census:
    """Every pool card's abilities and class under one set of rules."""

    abilities: dict[str, list[Ability]]
    classes: dict[str, str]
    pool: dict[str, PoolCard]

    @classmethod
    def of(
        cls, rows: dict[str, dict], pool: dict[str, PoolCard], rules: Rules = DEFAULT
    ) -> Census:
        abil = {
            n: classify(rows[n], rules)
            if n in rows
            else [Ability("", -1, X, "X not in the dump", "X not in the dump")]
            for n in pool
        }
        return cls(abil, {n: card_class(a) for n, a in abil.items()}, pool)


HEAD = ("covered", "covered (the land drop)", "partly", "unread", "other")
PARKED_INSIDE = "D1 a parked clause inside a covered ability"
SILENT_INSIDE = "S an effect of a covered ability nobody answers for"
COVERED = frozenset({"covered", "covered (the land drop)"})


def _bucket(c: str) -> str:
    return c if c in HEAD else "other"


def _only_silent(cen: Census, name: str) -> bool:
    """Whether the card would be READ but for effects nobody answers for (G553)."""
    heard = [replace(a, silent=()) for a in cen.abilities[name]]
    return cen.classes[name] not in COVERED and card_class(heard) in COVERED


def silent_words(cen: Census, names: list[str], tot: float) -> list[str]:
    """The ten heaviest "effect | word" of the cards ``names`` (those left out of READ
    for an effect nobody answers for), by play, a card once a kind."""
    cards: dict[str, set[str]] = defaultdict(set)
    for n in names:
        for a in cen.abilities[n]:
            for name, word in zip(a.silent, a.silent_words, strict=True):
                cards[f"{said(name)} | {word}"].add(n)
    share = {k: sum(cen.pool[n].weight for n in v) / tot for k, v in cards.items()}
    return [
        f"    {share[k]:.2%} of play, {len(cards[k]):,} cards: {k}"
        for k in sorted(cards, key=lambda k: (-share[k], k))[:10]
    ]


def headline(cen: Census) -> list[str]:
    """The table (covered by a number; covered resting on the land drop; partly;
    unread; other), then per side the covered cards by their input, and the lines of
    the abilities that have a link and no counting number (``pending``)."""
    lines = []
    for land in (False, True):
        names = [n for n, p in cen.pool.items() if p.land == land]
        tot = sum(cen.pool[n].weight for n in names) or 1.0
        side = "lands" if land else "nonland"
        read = [n for n in names if cen.classes[n] in COVERED]
        for label, got in (
            ("READ", read),
            ("PRICED", [n for n in names if priced(cen.abilities[n])]),
            ("OWED", [n for n in read if any(a.owed for a in cen.abilities[n])]),
            ("SILENT, left out of READ", [n for n in names if _only_silent(cen, n)]),
        ):
            share = sum(cen.pool[n].weight for n in got) / tot
            lines.append(
                f"{label} ({side}): {share:.1%} of play "
                f"({len(got):,} of {len(names):,} cards)"
            )
            if label.startswith("SILENT"):
                lines += silent_words(cen, got, tot)
    lines += [
        "",
        "| pool | covered | the land drop | partly | unread | other |",
        "|---|---|---|---|---|---|",
    ]
    for land in (False, True):
        names = [n for n, p in cen.pool.items() if p.land == land]
        tot_w = sum(cen.pool[n].weight for n in names) or 1.0
        cards = Counter(_bucket(cen.classes[n]) for n in names)
        wts: defaultdict[str, float] = defaultdict(float)
        for n in names:
            wts[_bucket(cen.classes[n])] += cen.pool[n].weight
        kind = "lands" if land else "nonland"
        lines.append(
            f"| {kind}, cards ({len(names):,}) | "
            + " | ".join(
                f"{cards[h] / max(len(names), 1):.1%} ({cards[h]:,})" for h in HEAD
            )
            + " |"
        )
        lines.append(
            f"| {kind}, play-weighted | "
            + " | ".join(f"{wts[h] / tot_w:.1%}" for h in HEAD)
            + " |"
        )
    lines.append("")
    lines.append(
        "Covered by a number, by input (each covered card's WORST input: quick pass, "
        "then stated, then "
        "`unknown` (the removal, mana and token numbers note none), then carried, "
        "then measured; the land drop is no input):"
    )
    for land in (False, True):
        names = [n for n, p in cen.pool.items() if p.land == land]
        tot = sum(cen.pool[n].weight for n in names) or 1.0
        cov = [n for n in names if cen.classes[n] == "covered"]
        by_in = Counter(covered_input(cen.abilities[n]) for n in cov)
        w_in: defaultdict[str, float] = defaultdict(float)
        for n in cov:
            w_in[covered_input(cen.abilities[n])] += cen.pool[n].weight
        lines.append(
            f"- {'lands' if land else 'nonland'}: "
            + ", ".join(
                f"{s} {by_in[s]:,} ({w_in[s] / tot:.1%})"
                for s in ("measured", "carried", "stated", "unknown", QUICK)
            )
        )
    quick = []
    for land in (False, True):
        names = [n for n, p in cen.pool.items() if p.land == land]
        tot = sum(cen.pool[n].weight for n in names) or 1.0
        got = [
            n
            for n in names
            if cen.classes[n] == "covered" and covered_input(cen.abilities[n]) == QUICK
        ]
        w = sum(cen.pool[n].weight for n in got) / tot
        quick.append(f"{'lands' if land else 'nonland'} {len(got):,} ({w:.1%})")
    lines.append(
        "Covered by a quick-pass reading (the owner's decisions 74 and 75; counted "
        "apart, upgradable): " + ", ".join(quick)
    )
    other = Counter(
        cen.classes[n]
        for n, p in cen.pool.items()
        if not p.land and _bucket(cen.classes[n]) == "other"
    )
    if other:
        lines.append(
            "Other (nonland): "
            + ", ".join(f"{k} {v:,}" for k, v in sorted(other.items()))
        )
    lines.append("")
    lines += pending(cen)
    return lines


def read_not_priced(cen: Census) -> list[str]:
    """The nonland cards READ and not PRICED, by why: the learned kinds first (the
    games' to teach), then what lines are OWED (ours to make)."""
    by: defaultdict[tuple[bool, str], list[str]] = defaultdict(list)
    tot = 0.0
    for n, p in cen.pool.items():
        if p.land:
            continue
        tot += p.weight
        if cen.classes[n] not in COVERED:
            continue
        for why in not_priced(cen.abilities[n]):
            owed = why in OWED
            by[(owed, f"OWED: {why}" if owed else why)].append(n)
    lines = ["| kind | cards | play | top cards |", "|---|---|---|---|"]
    weigh = {k: sum(cen.pool[n].weight for n in ns) for k, ns in by.items()}
    for k in sorted(by, key=lambda k: (k[0], -weigh[k], k[1])):
        top = sorted(by[k], key=lambda n: (-cen.pool[n].weight, n))[:4]
        lines.append(
            f"| {k[1]} | {len(by[k]):,} | {weigh[k] / (tot or 1.0):.1%} | "
            f"{'; '.join(top)} |"
        )
    return lines


def worklist(cen: Census, *, land: bool = False, top: int = 40) -> list[str]:
    """The census's table 3: each class (group) of the abilities that are not covered,
    with the play weight of the cards holding it and of the cards it ALONE keeps from
    being covered."""
    abil = Counter()
    cards: dict[str, set[str]] = defaultdict(set)
    alone: dict[str, set[str]] = defaultdict(set)
    for n, p in cen.pool.items():
        if p.land != land:
            continue
        open_ = [a for a in cen.abilities[n] if a.cls not in (A, G, N, R, V)] + [
            replace(a, group=PARKED_INSIDE)
            for a in cen.abilities[n]
            if a.cls in (A, G) and a.parked
        ]
        open_ += [
            replace(a, group=f"{SILENT_INSIDE}: {said(name)}")
            for a in cen.abilities[n]
            for name in a.silent
        ]
        for a in open_:
            abil[a.group] += 1
            cards[a.group].add(n)
        groups = {a.group for a in open_}
        if len(groups) == 1:
            alone[next(iter(groups))].add(n)
    w = lambda s: sum(cen.pool[n].weight for n in s)  # noqa: E731
    order = sorted(cards, key=lambda g: (-w(cards[g]), g))
    lines = [
        "| # | class | abil. | cards | play wt | alone cards (wt) |",
        "|---|---|---|---|---|---|",
    ]
    for i, g in enumerate(order[:top], 1):
        lines.append(
            f"| {i} | {g} | {abil[g]:,} | {len(cards[g]):,} | {w(cards[g]):.3f} "
            f"| {len(alone[g]):,} ({w(alone[g]):.3f}) |"
        )
    return lines


def parser_share(cen: Census) -> list[str]:
    """The parser's side of the gap (D: a parked clause counted WHEREVER it sits, an
    unparsed quantity or condition, an empty unit, no trees) against the links' side
    (every other uncovered class)."""
    nl = {n: p for n, p in cen.pool.items() if not p.land}
    parked = {n for n in nl if any(a.parked for a in cen.abilities[n])}
    d = {n for n in nl if any(a.cls == D for a in cen.abilities[n])}
    links = {n for n in nl if any(a.cls in (B, L, U, E, Z) for a in cen.abilities[n])}
    w = lambda s: sum(nl[n].weight for n in s)  # noqa: E731
    return [
        (
            f"parked clause wherever it sits: {len(parked):,} cards, "
            f"{w(parked):.4f} of play weight"
        ),
        (
            f"parser (D, or a parked clause anywhere): {len(d | parked):,} cards, "
            f"{w(d | parked):.4f}"
        ),
        f"links' side (B, L, U, E, Z): {len(links):,} cards, {w(links):.4f}",
    ]


def _covered_if(
    abilities: list[Ability], family: str | None = None, *, uncounted: bool = False
) -> bool:
    """Whether a card would be COVERED once ``family`` (every pending family where
    ``None``) has a number, or (``uncounted``) once its numbers count the links they
    do not count yet: each such L or Z ability read as A."""

    def ok(a: Ability) -> bool:
        if a.cls == L and not uncounted:
            return family is None or family in a.families.split(",")
        if a.cls == Z:
            return uncounted
        return a.cls in (A, G, N, R, W)

    return (
        all(ok(a) for a in abilities)
        and any(a.cls in (A, G, L, Z, W) for a in abilities)
        and not any(a.parked or a.silent for a in abilities if a.cls in (A, G, L, W, Z))
    )


def pending(cen: Census) -> list[str]:
    """The abilities with a link and no counting number, each kind its own line: Z
    (a link its family's number does not count yet) and, per family with links and
    no number yet, L (ward's keyword rows apart: the countering family's): the cards
    that hold such an ability, their play weight, and how many of those would be
    fully covered once that number counts them."""
    lines = []
    for land in (False, True):
        names = [n for n, p in cen.pool.items() if p.land == land]
        tot = sum(cen.pool[n].weight for n in names) or 1.0
        w = lambda s, tot=tot: sum(cen.pool[n].weight for n in s) / tot  # noqa: E731
        kind = "lands" if land else "nonland"
        held = [n for n in names if any(a.cls == Z for a in cen.abilities[n])]
        if held:
            would = [
                n
                for n in held
                if cen.classes[n] not in COVERED
                and _covered_if(cen.abilities[n], uncounted=True)
            ]
            lines.append(
                f"- {kind}: has a link, its number does not count it yet: "
                f"{len(held):,} cards ({w(held):.1%} of play weight); {len(would):,} "
                f"of them ({w(would):.1%}) fully covered once it counts them"
            )
        zs = {n for n in names if any(a.cls == Z for a in cen.abilities[n])}
        ls = {n for n in names if any(a.cls == L for a in cen.abilities[n])}
        if zs or ls:
            both = zs & ls
            lines.append(
                f"  ({kind}: the uncounted-link and the facts-no-number lines OVERLAP, "
                f"{len(both):,} cards ({w(both):.1%}) in both, and every card in them "
                "sits inside partly or unread: never add them to the table)"
            )
        fams = sorted(
            {
                f
                for n in names
                for a in cen.abilities[n]
                if a.cls == L
                for f in a.families.split(",")
            }
        )
        for f in [*fams, None]:
            held = [
                n
                for n in names
                if any(
                    a.cls == L and (f is None or f in a.families.split(","))
                    for a in cen.abilities[n]
                )
            ]
            if not held:
                continue
            would = [
                n
                for n in held
                if cen.classes[n] not in COVERED and _covered_if(cen.abilities[n], f)
            ]
            label = f or "any pending family"
            lines.append(
                f"- {kind}, {label}: has facts, no number yet: {len(held):,} cards "
                f"({w(held):.1%} of play weight); {len(would):,} of them "
                f"({w(would):.1%}) fully covered once it has a number"
            )
            if f == "countering":
                ward = [
                    n
                    for n in held
                    if any(
                        a.cls == L and norm(a.keyword) == "ward"
                        for a in cen.abilities[n]
                    )
                ]
                lines.append(
                    f"  - of which ward (its keyword's countering link): "
                    f"{len(ward):,} cards ({w(ward):.1%})"
                )
    return lines


def lands_lost(legacy: Census, now: Census, top: int = 10) -> list[str]:
    """The lands the census's rules call covered and the corrected ones do not, by
    cause: each card's first ability that the census's rules read as covered (A or
    its proposed no-value C) and the corrected ones do not, named by the two
    readings' classes; ten lands by play weight each."""
    tot = sum(p.weight for p in now.pool.values() if p.land) or 1.0
    by: dict[str, list[str]] = defaultdict(list)
    for n, p in now.pool.items():
        if not p.land or legacy.classes[n] != "covered" or now.classes[n] in COVERED:
            continue
        before = {(a.face, a.unit, a.keyword): a for a in legacy.abilities[n]}
        cause = "other"
        for a in now.abilities[n]:
            if a.cls in (A, G, N, R):
                continue
            b = before.get((a.face, a.unit, a.keyword))
            if b is None:
                if a.unit == -1:
                    cause = (
                        f"a keyword the census's U2 dropped, an ability now ({a.group})"
                    )
                    break
                continue
            if b.sub.startswith("C2 restriction on itself (enters tapped)"):
                cause = (
                    "enters tapped and its kin: off the no-value list by the "
                    f"owner's decision ({a.group})"
                )
            elif b.cls == A and a.cls == L:
                cause = "its only effect link is of a family with no number yet"
            elif b.cls == A:
                cause = (
                    "its only link reads a payment (the check's pattern 1): "
                    "the effect is unread"
                )
            else:
                cause = f"census {b.sub} -> now {a.group}"
            break
        by[cause].append(n)
    lines = [
        "| cause | lands | land play wt | ten by play weight |",
        "|---|---|---|---|",
    ]
    for cause, ns in sorted(
        by.items(), key=lambda kv: -sum(now.pool[n].weight for n in kv[1])
    ):
        ns.sort(key=lambda n: -now.pool[n].weight)
        wt = sum(now.pool[n].weight for n in ns) / tot
        lines.append(f"| {cause} | {len(ns):,} | {wt:.1%} | {'; '.join(ns[:top])} |")
    return lines


def uncounted(cen: Census, *, land: bool = False, top: int = 5) -> list[str]:
    """Classes Z and L by family and status word: for each "<family>: <word>" the
    cards holding an ability whose link no number counts for that reason (Z: its
    family's number does not count it; L: its family has facts and no number yet,
    with the word its registry row gives by kind: "boost: counters"), their play
    weight, and the top cards by play weight."""
    by: dict[str, set[str]] = defaultdict(set)
    for n, p in cen.pool.items():
        if p.land != land:
            continue
        for a in cen.abilities[n]:
            if a.cls in (Z, L):
                for r in a.reasons:
                    by[r].add(n)
    tot = sum(p.weight for p in cen.pool.values() if p.land == land) or 1.0
    w = lambda s: sum(cen.pool[n].weight for n in s) / tot  # noqa: E731
    lines = [
        "| family: status word | cards | play wt | top cards |",
        "|---|---|---|---|",
    ]
    for r, ns in sorted(by.items(), key=lambda kv: -w(kv[1])):
        names = sorted(ns, key=lambda n: -cen.pool[n].weight)
        lines.append(f"| {r} | {len(ns):,} | {w(ns):.2%} | {'; '.join(names[:top])} |")
    return lines


def class_counts(cen: Census) -> Counter[str]:
    return Counter(
        a.sub for n, p in cen.pool.items() if not p.land for a in cen.abilities[n]
    )


def diff(a: Census, b: Census) -> list[str]:
    """Which pool cards changed class between two censuses, and how much play weight."""
    moves: dict[tuple[str, str], list[str]] = defaultdict(list)
    for n in a.pool:
        x, y = a.classes.get(n, "absent"), b.classes.get(n, "absent")
        if x != y:
            moves[(x, y)].append(n)
    lines = [
        "| from | to | cards | play wt (nonland) | top cards |",
        "|---|---|---|---|---|",
    ]
    for (x, y), ns in sorted(
        moves.items(),
        key=lambda kv: -sum(a.pool[n].weight for n in kv[1] if not a.pool[n].land),
    ):
        ns.sort(key=lambda n: -a.pool[n].weight)
        wt = sum(a.pool[n].weight for n in ns if not a.pool[n].land)
        lines.append(f"| {x} | {y} | {len(ns):,} | {wt:.4f} | {'; '.join(ns[:5])} |")
    if not moves:
        lines.append("| (no card changed class) | | | | |")
    return lines


# ── the old census's own rows, for the known answer ─────────────────────────────
def attribute(
    rows: dict[str, dict], pool: dict[str, PoolCard], old: dict[str, str] | None = None
) -> list[str]:
    """The census's headline beside the corrected one, every difference attributed:
    (c) OTHER, the census's own rules on these rows against the census's own classes
    (``old``: name -> card class, from its ``pool.parquet``) — the links changed since
    its baseline, and what its text tests read that these structural ones do not; (a)
    the check's CORRECTIONS (the corrected rules on the census's families); (b) the
    FAMILIES landed since (life's number, the countering and enters links)."""
    legacy = Census.of(rows, pool, Rules.census())
    corrected = Census.of(rows, pool, replace(Rules(), families=CENSUS_FAMILIES))
    now = Census.of(rows, pool, Rules())
    out = []
    if old is not None:
        census = Census(legacy.abilities, {n: old.get(n, "absent") for n in pool}, pool)
        out += ["### the census as published (its own classes)", *headline(census), ""]
        out += [
            "### (c) other: the census's rules on these rows, against its own classes",
            *diff(census, legacy),
            "",
        ]
    out += ["### the census's rules on these rows", *headline(legacy), ""]
    out += [
        "### (a) the check's corrections and the lines counted elsewhere",
        *diff(legacy, corrected),
        "",
    ]
    out += [
        "### (b) the families landed since (life's number; countering, enters)",
        *diff(corrected, now),
        "",
    ]
    out += ["### now", *headline(now), ""]
    out += [
        "### Lands covered by the census's rules and not now, by cause",
        *lands_lost(legacy, now),
    ]
    return out


def diff_totals(a: Census, b: Census) -> list[str]:
    """One line a side: the cards that changed class and their play weight, and
    the net move of covered."""
    lines = []
    for land in (False, True):
        ns = [n for n, p in a.pool.items() if p.land == land]
        moved = [n for n in ns if a.classes.get(n) != b.classes.get(n)]
        tot = sum(a.pool[n].weight for n in ns) or 1.0
        gained = [n for n in moved if b.classes.get(n) in COVERED]
        lost = [n for n in moved if a.classes.get(n) in COVERED]
        w = lambda s, tot=tot: sum(a.pool[n].weight for n in s) / tot  # noqa: E731
        lines.append(
            f"- {'lands' if land else 'nonland'}: {len(moved):,} cards changed class "
            f"({w(moved):.2%} of play weight); covered +{len(gained):,} "
            f"({w(gained):.2%}), -{len(lost):,} ({w(lost):.2%})"
        )
    return lines


def summary(
    rows: dict[str, dict],
    pool: dict[str, PoolCard] | None,
    against: dict[str, dict] | None = None,
) -> Iterator[str]:
    """One screen for the merge log: the headline, the families with facts and no
    number, the top ten of the work list, and with ``against`` the cards and play
    weight that changed class."""
    whole = pool is None
    pool = pool if pool is not None else whole_bulk(rows)
    cen = Census.of(rows, pool)
    what = "the whole bulk" if whole else "the played pool"
    yield f"## Coverage ({what}: {len(pool):,} cards)"
    yield from headline(cen)
    yield ""
    yield "## Read and not priced (nonland)"
    yield from read_not_priced(cen)
    yield ""
    yield "## The work list's top ten (nonland)"
    yield from worklist(cen, top=10)
    yield ""
    yield "## A link no number counts, by family and status word (nonland)"
    yield from uncounted(cen)
    if against is not None:
        yield ""
        yield "## Against the other dump"
        before = Census.of(against, pool)
        yield from diff_totals(before, cen)
        yield from diff(before, cen)


def report(
    rows: dict[str, dict],
    pool: dict[str, PoolCard] | None,
    against: dict[str, dict] | None = None,
) -> Iterator[str]:
    whole = pool is None
    pool = pool if pool is not None else whole_bulk(rows)
    cen = Census.of(rows, pool)
    what = "the whole bulk, each card weighted alike" if whole else "the played pool"
    yield f"## Coverage ({what}: {len(pool):,} cards)"
    yield from headline(cen)
    yield ""
    yield "## Read and not priced (nonland)"
    yield from read_not_priced(cen)
    yield ""
    yield (
        "## The work list (nonland; alone = the cards this class alone keeps from "
        "covered)"
    )
    yield from worklist(cen)
    yield ""
    yield "## A link no number counts, by family and status word"
    yield "Nonland:"
    yield from uncounted(cen)
    yield "Lands:"
    yield from uncounted(cen, land=True)
    yield ""
    yield "## Lands"
    yield from worklist(cen, land=True, top=12)
    yield ""
    yield "## The parser's share (nonland)"
    yield from parser_share(cen)
    yield ""
    yield "## Abilities by class (nonland)"
    for k, v in sorted(class_counts(cen).items(), key=lambda kv: -kv[1]):
        yield f"- {k}: {v:,}"
    unplaced = Counter(
        lk["family"] for n in pool if n in rows for lk in rows[n].get("unplaced") or ()
    )
    errs = Counter(f for n in pool if n in rows for f in rows[n].get("errors") or {})
    yield ""
    yield (
        f"Links on no unit (listed, not classed): {dict(unplaced)}; a family's read "
        f"failed: {dict(errs)}"
    )
    if against is not None:
        yield ""
        yield "## Against the other dump (which cards changed class)"
        before = Census.of(against, pool)
        yield from diff_totals(before, cen)
        yield from diff(before, cen)


# ── the step: the rows beside a full dump ──────────────────────────────────────
def coverhash(board: str = DEFAULT_BOARD) -> str:
    """The coverage rows' stamp: the bytes of the worker that makes them and of the
    script that shares its cards over processes (the kit checkout's, which every dump
    runs; the row of a card it writes is the target's ``families.card_row``, covered by
    the dump's ``SRCHASH``) and the board."""
    read = b"".join((kit_dump.WORKERS / n).read_bytes() for n in (WORKER, "_split.py"))
    return f"{kit_dump.sha1(read)} {board}"


def add_rows(source: Path, out: Path, cache: Path, board: str = DEFAULT_BOARD) -> int:
    """Run the coverage worker on ``source`` into ``out`` (a finished dump of that
    source: ``SRCHASH`` equal), stamped ``COVERHASH`` and recorded in ``MADE``; rows of
    another worker are made again. 0 made, 1 failed, 2 refused."""
    out, source = Path(out), Path(source)
    if not (out / "DONE").exists() or kit_dump.stamp(
        out, "SRCHASH"
    ) != kit_dump.srchash(source):
        print(f"REFUSED: {out} is no finished dump of {source}", file=sys.stderr)
        return kit_dump.REFUSED
    made = out / "MADE"
    name, mark = rows_name(board), stamp_name(board)
    rows = out / name
    recorded = made.read_text().splitlines() if made.exists() else []
    if (
        kit_dump.stamp(out, mark) == coverhash(board)
        and rows.is_file()
        and f"{name} {kit_dump.sha256_file(rows)}" in recorded
    ):
        return 0
    rows.unlink(missing_ok=True)
    (out / mark).unlink(missing_ok=True)
    tmp = out / ".tmp"
    tmp.mkdir(exist_ok=True)
    log = out / f"coverage{_suffix(board)}.log"
    try:
        args = [str(tmp / name), f"board={board}", *kit_dump.jobs_args()]
        rc = kit_dump.run_worker(source, WORKER, args, log, cache)
        made_now = tmp / name
        if rc != 0 or not (made_now.is_file() and made_now.stat().st_size):
            print(f"FAILED: the coverage rows (see {log})", file=sys.stderr)
            return kit_dump.FAILED
        made_now.replace(rows)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    with made.open("a") as fh:
        fh.write(f"{name} {kit_dump.sha256_file(rows)}\n")
    (out / mark).write_text(coverhash(board) + "\n")
    lines = log.read_text(errors="replace").splitlines() if log.exists() else []
    print((lines[-1] if lines else "")[:120], flush=True)
    return 0


def stamps_differ(a: Path, b: Path, board: str = DEFAULT_BOARD) -> str | None:
    name = stamp_name(board)
    x, y = kit_dump.stamp(Path(a), name), kit_dump.stamp(Path(b), name)
    if x != y:
        return (
            f"NOTE: the two dumps' rows were made by different coverage workers ({x} / "
            f"{y}): a class change may be the worker's"
        )
    return None
