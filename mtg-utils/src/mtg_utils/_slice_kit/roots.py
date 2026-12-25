"""The slice kit's one work root and the private paths its subcommands read.

Nothing private is typed in: the work root (``--root`` / ``$MTG_SKILLS_SLICE_KIT_DIR``,
else ``~/mtg-skills-work/slice-kit``, one for everybody, so a values table, a card cache
and its indexes are made once), the played pool (``--pool`` / ``$MTG_SKILLS_PLAYED_POOL``), the replay fact tables
(``$MTG_SKILLS_REPLAY_FACTS``, with the folder of the module that opens them in
``$MTG_SKILLS_REPLAY_TIDY``). A missing one is a one-line message naming the variable.

The work root is refused when it lies inside a git worktree (the kit writes values
caches, scratch copies and pre-review outputs there), or is, lies in or holds the real
card cache (the proof kit's own refusal, ``_kit_guard.real_cache_refusal``).
"""

from __future__ import annotations

import os
from pathlib import Path

from mtg_utils._proof_kit.workers._kit_guard import real_cache_refusal

ROOT_ENV = "MTG_SKILLS_SLICE_KIT_DIR"
POOL_ENV = "MTG_SKILLS_PLAYED_POOL"
LIMITED_ENV = "MTG_SKILLS_LIMITED_POOL"
FACTS_ENV = "MTG_SKILLS_REPLAY_FACTS"
TIDY_ENV = "MTG_SKILLS_REPLAY_TIDY"


class KitError(Exception):
    """A refusal or a missing input: the message is the one line printed."""


class StepFailed(KitError):  # noqa: N818
    """A step failed AFTER main was changed: the command exits 1, not 2 (a refusal)."""


def need(given: str | Path | None, env: str, option: str, what: str) -> Path:
    """``given``, else ``$env``; else a one-line refusal naming both."""
    raw = given or os.environ.get(env)
    if not raw:
        raise KitError(f"REFUSED: no {what}: give {option} or set ${env}")
    return Path(raw).expanduser()


def _in_a_worktree(p: Path) -> Path | None:
    for d in (p, *p.parents):
        if (d / ".git").exists():
            return d
    return None


def default_root() -> Path:
    """The work root where neither ``--root`` nor the variable names one."""
    return Path.home() / "mtg-skills-work" / "slice-kit"


def slice_kit_root(given: str | Path | None = None) -> Path:
    """The work root, or ``KitError``. It is not made here."""
    spelled = Path(given or os.environ.get(ROOT_ENV) or default_root()).expanduser()
    why = real_cache_refusal(spelled, name=f"work root {spelled}")
    if why:
        raise KitError(f"REFUSED: {why}")
    root = spelled.resolve()
    inside = _in_a_worktree(root)
    if inside is not None:
        raise KitError(
            f"REFUSED: work root {root} lies in the git worktree {inside}: the kit's "
            "caches and copies stay outside every checkout"
        )
    return root


def played_pool(given: str | Path | None = None) -> Path:
    p = need(given, POOL_ENV, "--pool", "played pool file")
    if not p.is_file():
        raise KitError(
            f"REFUSED: the played pool {p} is not a file (--pool / ${POOL_ENV})"
        )
    return p


def limited_pool(given: str | Path | None = None) -> Path | None:
    """Limited's own pool, where given or set; ``None`` where neither."""
    raw = given or os.environ.get(LIMITED_ENV)
    if not raw:
        return None
    p = Path(raw).expanduser()
    if not p.is_file():
        raise KitError(
            f"REFUSED: the limited pool {p} is not a file (--limited / ${LIMITED_ENV})"
        )
    return p


def replay_facts() -> Path:
    p = need(None, FACTS_ENV, "", "replay facts folder")
    if not p.is_dir():
        raise KitError(f"REFUSED: ${FACTS_ENV} = {p} is not a folder")
    return p


def replay_tidy() -> Path:
    p = need(None, TIDY_ENV, "", "folder holding replay_tidy.py")
    if not (p / "replay_tidy.py").is_file():
        raise KitError(f"REFUSED: ${TIDY_ENV} = {p} holds no replay_tidy.py")
    return p
