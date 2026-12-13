"""The QUICK dump: the installed ``dump_quick.sh`` (in-between comparisons only, never a
merge proof: ``docs/proof-kit.md``, the quick mode's blind spots)."""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path

from mtg_utils._proof_kit.dump import (
    FAILED,
    QUICK_MARK,
    REFUSED,
    _err,
    _say,
    _side_by_side,
    date_line,
    dump,
    run_worker,
    source_refusal,
    stamp,
)
from mtg_utils._proof_kit.sources import git
from mtg_utils._proof_kit.workers._kit_guard import real_cache_refusal

# the clean-card sample of a quick dump: fixed seed and size, written into QUICK
SAMPLE_SEED = 20261212
SAMPLE_SIZE = 300
# a quick dump is refused when the head's need code differs from the baseline's, and
# marked UNVERIFIED when these links modules do (paths under mtg-utils/src)
NEED_CODE = tuple(
    f"mtg_utils/_analysis/{f}"
    for f in ("need_reads.py", "need_model.py", "need_builders.py", "commander_need.py")
)
WARN_CODE = tuple(
    f"mtg_utils/_analysis/links/{f}" for f in ("impact.py", "bodies.py", "deaths.py")
)


def _srcdiff(repo: Path, tree: str, source: Path, paths: Sequence[str]) -> list[str]:
    """The file names that differ between the head's ``mtg-utils/src`` and ``tree``."""
    out = []
    for p in paths:
        listed = git(repo, "ls-tree", "-r", tree, "--", p, check=False).split()
        t = listed[2] if len(listed) >= 3 else ""
        f = source / "mtg-utils" / "src" / p
        h = (
            git(repo, "hash-object", "--no-filters", str(f), check=False)
            if f.is_file()
            else ""
        )
        if not t or t != h:
            out.append(Path(p).name)
    return out


def quick(
    repo: Path,
    root: Path,
    source: Path,
    out: Path,
    base: Path,
    cache: Path,
    tree: str | None = None,
) -> int:
    """``dump_quick.sh <root> <out> <baseline dir> [<tree>]``: a QUICK dump, for
    in-between comparisons only (never a merge proof; docs/proof-kit.md)."""
    why = source_refusal(source) or real_cache_refusal(out, name=f"the output {out}")
    if why:
        _err(f"REFUSED: {why}")
        return REFUSED
    source, out, base = source.resolve(), out.resolve(), base.resolve()
    baselines = (root / "baselines").resolve()
    if out == baselines or baselines in out.parents:
        _err(f"REFUSED: {out} is under {baselines}: a baseline is always a FULL dump.")
        return REFUSED
    if out == base:
        _err("REFUSED: the output folder is the baseline")
        return REFUSED
    if out.exists() and any(out.iterdir()):
        _err(
            f"REFUSED: {out} exists and is not empty. A quick dump always goes to a "
            "new folder."
        )
        return REFUSED
    for f in ("DONE", "KITHASH", "DATA", "SRCHASH", "pool.json", "facts.jsonl.gz",
              "lanes.json", "needs.json.gz", "needs-brawl.json.gz"):  # fmt: skip
        if not ((base / f).is_file() and (base / f).stat().st_size):
            _err(f"REFUSED: baseline {base} has no {f}: not a finished full dump")
            return REFUSED
    if (base / "QUICK").exists():
        _err(f"REFUSED: baseline {base} is a QUICK dump; every baseline is a full run")
        return REFUSED
    if (stamp(base, "KITHASH") or "").startswith(QUICK_MARK):
        _err(f"REFUSED: baseline {base} carries a quick KITHASH")
        return REFUSED
    tree = tree or base.name
    if git(repo, "cat-file", "-t", tree, check=False) != "tree":
        if tree != base.name:
            _err(f"REFUSED: {tree} (the tree given) is no tree git knows in {repo}")
        else:
            _err(
                f"REFUSED: the baseline folder's name {base.name} is no tree git "
                "knows: "
                "pass the baseline's mtg-utils/src tree (--tree)"
            )
        return REFUSED
    needdiff = _srcdiff(repo, tree, source, NEED_CODE)
    if needdiff:
        _err(
            f"REFUSED: the head's need code differs from the baseline's (tree {tree}): "
            f"{' '.join(needdiff)}. Every clean card's page rows may change: run the "
            "full dump."
        )
        return REFUSED
    warndiff = _srcdiff(repo, tree, source, WARN_CODE)

    out.mkdir(parents=True, exist_ok=True)
    rc = dump(source, out, cache, "quick")
    # from here on the folder is marked quick, whatever the dump did
    (out / "DONE").unlink(missing_ok=True)
    kh = stamp(out, "KITHASH")
    if kh:
        (out / "KITHASH").write_text(QUICK_MARK + kh + "\n")
    quick_stamp = out / "QUICK"
    quick_stamp.write_text(
        f"QUICK dump IN PROGRESS (not a full dump, no merge proof); baseline {base}\n"
    )
    if rc != 0:
        _err(f"quick dump FAILED in its four steps: {out}")
        quick_stamp.write_text(
            f"QUICK dump FAILED in its four steps; baseline {base}\n"
        )
        return FAILED
    for s in ("KITHASH", "DATA"):
        a = stamp(base, s) or ""
        b = (stamp(out, s) or "").removeprefix(QUICK_MARK)
        if a != b:
            _err(
                f"REFUSED: {s} differs from the baseline's ({a} vs {b}): re-dump the "
                "baseline under this kit and data"
            )
            quick_stamp.write_text(
                f"QUICK dump REFUSED ({s} differs); baseline {base}\n"
            )
            return REFUSED

    env = {"QUICK_SAMPLE_SEED": str(SAMPLE_SEED), "QUICK_SAMPLE_SIZE": str(SAMPLE_SIZE)}
    results: dict[str, int] = {}

    def qstep(name: str, fmt: str) -> None:
        target = out / name
        log = out / (name.removesuffix(".json.gz") + ".log")
        rc = run_worker(
            source, "needs_quick.py", (str(target), str(base), str(out), fmt),
            log, cache,
            env=env, timed=True,
        )  # fmt: skip
        results[fmt] = rc
        if rc != 0:
            _err(f"FAILED: needs_quick.py {fmt} (see {log})")
            target.unlink(missing_ok=True)

    _side_by_side(
        lambda: qstep("needs.json.gz", "commander"),
        lambda: qstep("needs-brawl.json.gz", "historic_brawl"),
    )
    logs = [out / "needs.log", out / "needs-brawl.log"]
    if not all(
        (out / f).is_file() and (out / f).stat().st_size
        for f in ("needs.json.gz", "needs-brawl.json.gz", "quick-commander.json",
                  "quick-historic_brawl.json")
    ):  # fmt: skip
        quick_stamp.write_text(
            f"QUICK dump FAILED in its need pages; baseline {base}\n"
        )
        _err(f"quick dump FAILED: {out} (no QUICK pages)")
        return FAILED

    def grep(prefix: str) -> list[str]:
        return [
            line
            for log in logs
            if log.exists()
            for line in log.read_text(errors="replace").splitlines()
            if line.startswith(prefix)
        ]

    samples = grep("SAMPLE ")
    notvalid = ""
    if len(samples) != 2:
        notvalid = (
            "QUICK NOT VALID: the clean-card sample did not report for both formats; "
            "run the full dump"
        )
    elif any(" differ=0 " not in s for s in samples):
        moved = []
        for s in samples:
            if " differ=0 " in s:
                continue
            fmt = s.split()[1]
            differ = s.split(" differ=", 1)[1].split(" ", 1)[0]
            names = s.split(" names=", 1)[1] if " names=" in s else ""
            moved.append(f"{fmt}: {differ} cards, {names}")
        notvalid = (
            f"QUICK NOT VALID: a clean card moved, run the full dump (sample seed "
            f"{SAMPLE_SEED}: {';'.join(moved)})"
        )
    lines = []
    if notvalid:
        lines.append(notvalid)
    lines += [
        (
            "QUICK dump: NOT a full dump and no merge proof (the full dump run is the "
            "gate before every merge)."
        ),
        f"baseline (patched from): {base}",
        (
            f"baseline SRCHASH {stamp(base, 'SRCHASH')} COMMIT "
            f"{stamp(base, 'COMMIT') or 'unknown'} tree {tree}"
        ),
        (
            "need code (need_reads.py need_model.py need_builders.py "
            "commander_need.py): equal to the baseline's"
        ),
    ]
    if warndiff:
        lines.append(
            f"UNVERIFIED: changed from the baseline: {' '.join(warndiff)} (a "
            "warning: they "
            "hold readings the dumps do not record)"
        )
    else:
        lines.append(
            "links code (impact.py bodies.py deaths.py): equal to the baseline's"
        )
    lines.append(
        "per format: dirty cards (whole pool), dirty commanders, needs recomputed in "
        "full, needs patched:"
    )
    lines += [
        "  " + s.removeprefix("[quick] quick done ") for s in grep("[quick] quick done")
    ]
    lines.append(
        f"clean-card sample (seed {SAMPLE_SEED}, {SAMPLE_SIZE} per format; cards, rows "
        "compared, cards that differ):"
    )
    lines += ["  " + s for s in samples]
    lines.append(date_line().rstrip("\n"))
    quick_stamp.write_text("\n".join(lines) + "\n")
    _say("\n".join(lines))
    for log, name in zip(logs, ("needs", "needs-brawl"), strict=True):
        if log.exists():
            for line in log.read_text(errors="replace").splitlines():
                if "real" in line or "maximum resident" in line:
                    # dump_quick.sh's `tr -s ' '`: runs of spaces squeezed, the
                    # leading one kept
                    _say(f"  {name}:{re.sub(' +', ' ', line)}")
    _say(f"quick dump done: {out} (QUICK, no DONE)")
    if notvalid:
        _say(notvalid)
    return 0
