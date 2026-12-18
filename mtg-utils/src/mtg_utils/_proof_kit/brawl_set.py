"""The optional fourth scoring set: Brawl decks tuned on Arena wildcards.

(The owner's decisions 53 and 54.) The lists are committed under ``docs/plans/precon-audit/brawl-set/``; the built set
stays in the scoring root:
``roots/brawl/`` holds ``decks/<name>/deck.json`` (copies), empty ``articles/``
(``misses.py`` reads one a deck, the set has no guide), ``budgets.json`` and
``manifest.json`` (each file's sha256, its group, and the digest of the source folder's
``SHA256SUMS``). ``build`` never writes outside the scoring root and refuses a root
inside the repo checkout. The tune is ``score_tune.py``'s; the diff is ``diff_lines``,
which reads only the files a run wrote.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
from collections.abc import Callable, Mapping
from pathlib import Path
from types import ModuleType

#: the name of the set under ``roots/``
SET = "brawl"
#: THE PURSE (the owner's decision 54): one fixed Arena wildcard allowance for every
#: deck and every run, so a diff never moves for the purse. Not the tuner's.
PURSE = {"mythic": 4, "rare": 8, "uncommon": 12, "common": 12}
#: the groups of the lists folder: the sub-folders of ``lists/`` and ``own/``
GROUPS = ("own", "historic_brawl", "competitive_brawl")
MANIFEST = "manifest.json"


class BrawlSetError(Exception):
    """A list or folder the set refuses; the message names it."""


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _sources(folder: Path) -> list[tuple[str, Path]]:
    """``(group, file)`` for every list in the folder: ``lists/<format>/*.json`` and
    ``own/*.json``, in a fixed order."""
    found: list[tuple[str, Path]] = []
    for group, d in (
        ("own", folder / "own"),
        ("historic_brawl", folder / "lists" / "historic_brawl"),
        ("competitive_brawl", folder / "lists" / "competitive_brawl"),
    ):
        if d.is_dir():
            found += [(group, p) for p in sorted(d.glob("*.json"))]
    return found


def _check_sums(folder: Path, sources: list[tuple[str, Path]]) -> str:
    """The digest of the folder's ``SHA256SUMS``. Every line must match its file, and
    every list found must be named by a line: a list the sums do not name is refused
    (never copied unverified); the message counts files found against lines."""
    sums = folder / "SHA256SUMS"
    if not sums.is_file():
        raise BrawlSetError(f"{folder} has no SHA256SUMS")
    named: dict[str, str] = {}
    for line in sums.read_text().splitlines():
        if line.strip():
            digest, _, rel = line.partition("  ")
            named[rel.strip()] = digest
    count = f"{len(sources)} files found, {len(named)} lines in SHA256SUMS"
    unnamed = [
        str(p.relative_to(folder))
        for _g, p in sources
        if str(p.relative_to(folder)) not in named
    ]
    if unnamed:
        raise BrawlSetError(
            "\n".join(f"{rel} is not in SHA256SUMS" for rel in unnamed) + f"\n({count})"
        )
    for rel, digest in named.items():
        f = folder / rel
        if not f.is_file() or _sha(f) != digest:
            raise BrawlSetError(f"SHA256SUMS does not match {rel} ({count})")
    return _sha(sums)


def _prepare(
    root: Path,
    folder: Path,
    out: Path,
    audit: Callable[[Path], list[str]],
    repo: Path | None,
    *,
    replace: bool,
) -> tuple[list[tuple[str, Path]], str]:
    """Every refusal, raised before anything is written; the sources and the digest."""
    if repo is not None and root.is_relative_to(repo.resolve()):
        raise BrawlSetError(f"the scoring root {root} lies inside the repo")
    if not folder.is_dir():
        raise BrawlSetError(f"{folder} is not a folder")
    sources = _sources(folder)
    if not sources:
        raise BrawlSetError(f"{folder} holds no lists (own/*.json, lists/<format>/)")
    digest = _check_sums(folder, sources)
    stems = [p.stem for _g, p in sources]
    if len(set(stems)) != len(stems):
        raise BrawlSetError("two lists share a name")
    refused = []
    for _group, p in sources:
        if not json.loads(p.read_text()).get("format"):
            refused.append(f"{p.name}: the list names no format")
            continue
        bad = audit(p)
        if bad:
            refused.append(f"{p.name}: refused by the legality audit: {bad[0]}")
    if refused:  # every refused list, named, before anything is written
        raise BrawlSetError("\n".join(refused))
    if out.exists():
        if not replace:
            raise BrawlSetError(f"{out} exists (--replace rebuilds it)")
        if not (out / MANIFEST).is_file():
            raise BrawlSetError(f"{out} is not a brawl set this tool built")
        shutil.rmtree(out)
    return sources, digest


def build(
    root: Path,
    folder: Path,
    audit: Callable[[Path], list[str]],
    *,
    repo: Path | None = None,
    replace: bool = False,
    say: Callable[[str], object] = print,
) -> int:
    """Build ``roots/brawl/`` from ``folder``; ``audit(deck.json)`` returns the legality
    violations of one list (empty: legal). Returns 0, or 2 on a refusal."""
    root, folder = root.resolve(), folder.resolve()
    out = root / "roots" / SET
    try:
        sources, digest = _prepare(root, folder, out, audit, repo, replace=replace)
    except (BrawlSetError, OSError, ValueError) as exc:
        say(f"REFUSED: {exc}")
        return 2
    (out / "articles").mkdir(parents=True)
    files = {}
    for group, p in sources:
        d = out / "decks" / p.stem
        d.mkdir(parents=True)
        shutil.copyfile(p, d / "deck.json")
        (out / "articles" / f"{p.stem}.md").write_text("")
        files[p.stem] = {"group": group, "sha256": _sha(p)}
    (out / "budgets.json").write_text("{}")
    (out / MANIFEST).write_text(
        json.dumps({"source_sums_sha256": digest, "decks": files}, indent=1)
    )
    say(
        f"brawl set: {len(files)} decks in {out / 'decks'} (lists digest {digest[:12]})"
    )
    return 0


def manifest(root: Path) -> dict:
    p = root / "roots" / SET / MANIFEST
    return json.loads(p.read_text()) if p.is_file() else {}


def present(root: Path) -> bool:
    return (root / "roots" / SET / "decks").is_dir()


# ------------------------------------------------------------------ the floor line


def under_floor(rows: Mapping | None) -> bool | None:
    """Whether a deck's removal row reads under its floor: ``None`` when the deck's
    row is not in events (no measured floor)."""
    row = (rows or {}).get("interaction") or {}
    if row.get("measure") != "events" or "events_floor" not in row:
        return None
    return row["events"] < row["events_floor"]


def floor_line(before: Mapping | None, after: Mapping) -> str:
    """``decks under the removal floor (the decks as submitted, before their swaps):
    base run X, this run Y of N`` over the decks whose row is in events at ``after``.
    Both counts read the deck AS SUBMITTED (the scorecard is built before the swaps),
    each at its own commit; ``before`` is the base run's scorecards, or ``None`` (an
    older base run recorded none: ``base run not recorded``)."""
    decks = [d for d, rows in after.items() if under_floor(rows) is not None]
    y = sum(1 for d in decks if under_floor(after[d]))
    if before is None:
        x = "base run not recorded"
    else:
        x = f"base run {sum(1 for d in decks if under_floor(before.get(d)))}"
    return (
        "decks under the removal floor (the decks as submitted, before their swaps): "
        f"{x}, this run {y} of {len(decks)}"
    )


def read_scorecards(sroot: Path) -> dict:
    """The rows a run's shim saved, by deck (skipped decks have none)."""
    d = sroot / "scorecards"
    return {p.stem: json.loads(p.read_text()) for p in sorted(d.glob("*.json"))}


# ------------------------------------------------------------------ the diff


def _diffswaps(repo: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "diffswaps", repo / "docs" / "plans" / "precon-audit" / "diffswaps.py"
    )
    assert spec is not None
    assert spec.loader is not None
    ds = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ds)
    return ds


def _flat(rows: Mapping | None) -> dict[str, object]:
    return {
        f"{row}.{k}": v
        for row, vals in (rows or {}).items()
        for k, v in vals.items()
        if k != "measure"
    }


def diff_lines(
    repo: Path,
    base: Mapping | None,
    run: Mapping,
    base_cards: Mapping | None,
    run_cards: Mapping,
    meta: Mapping,
    skipped: Mapping[str, str],
    lists_digest: str,
) -> list[str]:
    """The brawl diff, line by line. ``base`` is the base run's misses (``None``: no
    brawl file at the base, "no base: first run"); ``meta`` the manifest's decks."""
    ds = _diffswaps(repo)
    group = {d: (meta.get(d) or {}).get("group", "?") for d in run}
    sizes = {g: sum(1 for v in group.values() if v == g) for g in GROUPS}
    lines = [
        "# brawl set: Arena wildcards, each deck in its own format, nothing owned",
        "purse (every deck, every run): "
        + ", ".join(f"{k} {PURSE[k]}" for k in PURSE)
        + " wildcards",
        "Commander Spellbook closed: no network, no combos, at every commit",
        f"lists digest (SHA256SUMS): {lists_digest}",
        f"decks tuned: {len(run) - len(skipped)} of {len(run)}",
        (
            "A Competitive Brawl deck gets no role-row swaps by design "
            "(Format.role_rows False): that is not a fault."
        ),
    ]
    lines += [f"skipped {d}: {why}" for d, why in sorted(skipped.items())]
    if base is None:
        lines += ["no base: first run (the base run kept no brawl file)"]
        changed: set[str] = set()
    else:
        changed = set()
        for deck in sorted(run):
            a, b = base.get(deck), run[deck]
            if a is None:
                lines.append(f"## {deck}: only in B")
                continue
            ka = {(s[1], s[2]) for s in a["swaps"]}
            kb = {(s[1], s[2]) for s in b["swaps"]}
            sub = ds.diff({deck: a}, {deck: b})[:-1]
            lines.append(
                f"## {deck}: swaps in A {len(ka)}, in B {len(kb)}, "
                f"unchanged {len(ka & kb)}"
            )
            lines += [ln for ln in sub if not ln.startswith("## ")]
            if ka != kb:
                changed.add(deck)
            fa, fb = _flat((base_cards or {}).get(deck)), _flat(run_cards.get(deck))
            moved = [
                (k, fa.get(k), fb.get(k))
                for k in sorted(set(fa) | set(fb))
                if fa.get(k) != fb.get(k)
            ]
            if base_cards is None:
                lines.append("  scorecard rows: base not recorded")
            elif moved:
                lines.append(f"  scorecard rows differing: {len(moved)}")
                lines += [f"    {k}: {x} -> {y}" for k, x, y in moved[:25]]
        lines.append(ds.diff(base, dict(run))[-1])
    by = {g: sum(1 for d in changed if group.get(d) == g) for g in GROUPS}
    lines.append(
        f"decks with a changed swap: {len(changed)} of {len(run)} (own {by['own']} of "
        f"{sizes['own']}, historic {by['historic_brawl']} of "
        f"{sizes['historic_brawl']}, "
        f"competitive {by['competitive_brawl']} of {sizes['competitive_brawl']})"
    )
    lines.append(floor_line(base_cards, run_cards))
    return lines
