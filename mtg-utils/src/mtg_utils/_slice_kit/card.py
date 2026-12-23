"""``slice-kit card`` and ``slice-kit sample``: a card's numbers, and cards drawn by weight.

``card <src> "Sol Ring" ... [--board B] [--family F]`` prints per card its oracle text,
its coverage class, every family's number as the value readout shows it, and the abilities
no number reads; with ``--family``, that family's built links field by field.
``sample <src> --word W | --family F [--n N] [--seed S]`` draws played cards by play
weight from the newest finished baseline's coverage rows and prints each as ``card``
does. Both run the probe (``probes/card_probe.py``) on ``src``'s code in the kit's
isolation.
"""

from __future__ import annotations

from pathlib import Path

from mtg_utils._slice_kit import isolation, pool
from mtg_utils._slice_kit.roots import KitError


def newest_baseline(baselines: Path) -> Path:
    """The newest baseline folder that is DONE and holds ``coverage.jsonl.gz``."""
    if baselines.is_dir():
        for d in sorted(
            (p for p in baselines.iterdir() if p.is_dir()),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        ):
            if (d / "DONE").is_file() and (d / "coverage.jsonl.gz").is_file():
                return d
    raise KitError(
        f"REFUSED: no finished baseline with coverage rows under {baselines}: "
        "give --baseline DIR"
    )


def card(
    root: Path, repo: Path, src: str, names: list[str], board: str, family: str | None
) -> int:
    args = ["card", *names, "--board", board]
    if family:
        args += ["--family", family]
    return isolation.run_probe(root, repo, src, "card_probe.py", args).returncode


def sample(
    root: Path,
    repo: Path,
    src: str,
    *,
    pool_file: Path,
    baseline: Path,
    word: str | None,
    family: str | None,
    n: int,
    seed: int,
    board: str,
) -> int:
    if not (word or family):
        raise KitError("sample: give --word or --family")
    args = ["sample", "--baseline", str(baseline), "--n", str(n), "--seed", str(seed)]
    args += ["--board", board]
    if word:
        args += ["--word", word]
    if family:
        args += ["--family", family]
    with pool.weights_file(root, pool.weights(pool_file)) as w:
        return isolation.run_probe(
            root, repo, src, "card_probe.py", [*args, "--weights", str(w)]
        ).returncode


def card_text(
    root: Path, repo: Path, src: str, names: list[str], board: str, family: str | None
) -> str:
    """``card``'s output as text (the pre-review's ``sample.txt``)."""
    args = ["card", *names, "--board", board]
    if family:
        args += ["--family", family]
    r = isolation.run_probe(root, repo, src, "card_probe.py", args, capture=True)
    return r.stdout + (r.stderr[-300:] if r.returncode else "")
