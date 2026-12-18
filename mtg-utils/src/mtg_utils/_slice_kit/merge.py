"""``slice-kit merge``: the guarded merge of a gated slice onto main.

``merge <gated-head> <outputs-dir> <branch> [--remove <old baseline> ...] [--main <checkout>]``
REFUSES (exit 2, one line, nothing changed) unless ``<outputs-dir>/gate-<gated-head>.json``
exists, names the same commit in its own ``head`` and says the merge gate passed (``ok``
true, ``exit`` 0, no ``failed_step``); main's checkout is on ``main`` and clean;
``<branch>`` (read to one sha, once) contains the gated head; the tip differs from the
gated head ONLY in the file ``CLAUDE.md`` and in ``*.md`` files under ``docs/`` (the
merge text; a rename counts as a delete and an add); and main fast-forwards to it. Then,
in order: fast-forward main to that sha, push ``origin main`` (never forced), ``sync``,
``proof-kit land`` with the ``--remove`` list. Each step's last line is printed. A step
that fails AFTER the merge began raises ``StepFailed``: exit 1, naming the step and the
state main is left in. Exit 0: done; 1: failed after main changed; 2: refused. It never
deletes a branch.
(2026-12-18: a slice whose gate had failed was pushed; this is the guard.)
"""

from __future__ import annotations

import json
import subprocess
from collections.abc import Callable, Sequence
from pathlib import Path

from mtg_utils._slice_kit import gitutil
from mtg_utils._slice_kit.roots import KitError, StepFailed

LAND = ("uv", "run", "proof-kit", "land")
SYNC = ("uv", "sync", "-q")


def merge_text_only(path: str) -> bool:
    """Whether a changed path is merge text: ``CLAUDE.md`` or a markdown file under ``docs/``.

    Nothing else: the gate's scoring step RUNS ``docs/plans/precon-audit/*.py``.
    """
    return path == "CLAUDE.md" or (path.startswith("docs/") and path.endswith(".md"))


def main_checkout(start: Path) -> Path:
    """The primary checkout of the repository ``start`` is in (never a linked worktree)."""
    common = gitutil.out(
        start, "rev-parse", "--path-format=absolute", "--git-common-dir"
    )
    return Path(common.strip()).parent


def _refuse(why: str) -> KitError:
    return KitError(f"REFUSED: {why}")


def _sha(main: Path, rev: str) -> str | None:
    """The full sha of ``rev`` as a commit in main's checkout, or ``None``."""
    r = gitutil.run(main, "rev-parse", "--verify", "-q", f"{rev}^{{commit}}")
    return r.stdout.strip() if r.returncode == 0 else None


def _passed(path: Path, head: str, main: Path) -> None:
    if not path.is_file():
        raise _refuse(f"no {path}")
    try:
        g = json.loads(path.read_text())
    except ValueError:
        raise _refuse(f"{path} is not JSON") from None
    if not (
        isinstance(g, dict)
        and g.get("ok") is True
        and g.get("exit") == 0
        and not g.get("failed_step")
    ):
        raise _refuse(f"the merge gate did not pass for {head}")
    # the file's own head, not only its name: another commit's JSON under this name
    full = _sha(main, head)
    said = g.get("head")
    if full is None or not isinstance(said, str) or _sha(main, said) != full:
        raise _refuse(f"{path} is for {said!r}, not for {head}")


def _last_line(text: str) -> str:
    lines = [ln for ln in text.strip().splitlines() if ln.strip()]
    return lines[-1][:160] if lines else ""


def merge(
    head: str,
    outputs: Path,
    branch: str,
    remove: Sequence[str] = (),
    *,
    main: Path,
    land_cmd: Sequence[str] = LAND,
    sync_cmd: Sequence[str] = SYNC,
    say: Callable[[str], None] = print,
) -> int:
    # the branch is read ONCE: every check below and the merge use this sha, so a commit
    # made while the command runs cannot ride in
    tip = _sha(main, branch)
    if tip is None:
        raise _refuse(f"{branch} is not a branch or commit")
    _passed(outputs / f"gate-{head}.json", head, main)
    cur = gitutil.run(main, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if cur != "main":
        raise _refuse(f"main's checkout is on {cur or 'no branch'}, not main")
    if gitutil.out(main, "status", "--short").strip():
        raise _refuse("main's checkout is not clean")
    if gitutil.run(main, "merge-base", "--is-ancestor", head, tip).returncode:
        raise _refuse(f"{branch} does not contain the gated head {head}")
    changed = gitutil.out(
        main, "diff", "--name-only", "--no-renames", "-z", head, tip
    ).split("\0")
    other = [p for p in changed if p and not merge_text_only(p)]
    if other:
        first = ", ".join(other[:5])
        raise _refuse(
            f"{branch} differs from the gated head outside docs and CLAUDE.md: {first}"
        )
    if gitutil.run(main, "merge-base", "--is-ancestor", "HEAD", tip).returncode:
        raise _refuse(f"{branch} is not a fast-forward of main")

    def step(name: str, argv: Sequence[str], cwd: Path, state: str) -> None:
        r = subprocess.run(
            list(argv), cwd=cwd, capture_output=True, text=True, check=False
        )
        say(f"{name}: {_last_line(r.stdout + chr(10) + r.stderr)}")
        if r.returncode:
            raise StepFailed(f"FAILED at {name} (exit {r.returncode}): {state}")

    step(
        "merge",
        ["git", "merge", "--ff-only", tip],
        main,
        "main is unchanged",
    )
    say(gitutil.out(main, "log", "--oneline", "-1").strip()[:90])
    step(
        "push",
        ["git", "push", "origin", "main"],
        main,
        "main IS merged locally but NOT pushed; push it by hand once the cause is fixed",
    )
    if sync_cmd:
        step(
            "sync",
            sync_cmd,
            main / "mtg-utils",
            "main is merged and pushed; sync failed, so `proof-kit land` did not run",
        )
    step(
        "land",
        [*land_cmd, head, str(outputs), *(a for r in remove for a in ("--remove", r))],
        main / "mtg-utils",
        "main is merged and pushed; `proof-kit land` did not finish, run it by hand",
    )
    return 0
