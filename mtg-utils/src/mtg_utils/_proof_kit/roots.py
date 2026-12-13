"""The two work roots, and the checkout the kit runs from.

``proof-kit``'s work root (``--root``, else ``$MTG_SKILLS_PROOF_KIT_DIR``, else
``~/mtg-skills-work/proof-kit``) holds the private cache (``cache/``), the baselines
(``baselines/<mtg-utils/src tree>/``), source copies taken with ``git archive`` while a
dump runs (``tmp/``), the dump lock and the record of kits proved equivalent.
``precon-score``'s (``--root``, else ``$MTG_SKILLS_PRECON_SCORE_DIR``, else
``~/mtg-skills-work/precon-score``) holds the private decks and guide articles
(``roots/<set>/``), the scoring cache (``cache-X/``), the run files and the scoring
lock.

Both defaults lie OUTSIDE the repo (a dump is about 400 MB and durable; the decks and
articles are private) and outside the normal cache (``~/.cache/mtg-skills``: a cache may
be cleared, and the kit's own cache must never be the user's). A root that is, lies in
or HOLDS the real cache (so ``/``, the home folder and ``~/.cache`` are no root) is
refused, the real cache found from ``$HOME`` and from the password database and
recognised by device and inode whatever the spelling
(``_kit_guard.real_cache_refusal``), before anything is made; so is a root in the repo.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from mtg_utils._proof_kit.workers._kit_guard import real_cache_refusal

PROOF_KIT_ENV = "MTG_SKILLS_PROOF_KIT_DIR"
PRECON_SCORE_ENV = "MTG_SKILLS_PRECON_SCORE_DIR"


class RootError(Exception):
    """A work root the kit refuses, or no checkout to run from."""


def checkout() -> Path:
    """The repo checkout this package's code comes from (its ``git`` top level)."""
    here = Path(__file__).resolve().parent
    out = subprocess.run(
        ["git", "-C", str(here), "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=False,
    )
    if out.returncode != 0:
        raise RootError(f"not run from a git checkout ({here}): the kit needs one")
    return Path(out.stdout.strip())


def _root(given: str | Path | None, env: str, leaf: str) -> Path:
    raw = given or os.environ.get(env) or Path.home() / "mtg-skills-work" / leaf
    spelled = Path(raw).expanduser()
    why = real_cache_refusal(spelled, name=f"work root {spelled}")
    if why:
        raise RootError(f"REFUSED: {why}")
    root = spelled.resolve()
    try:
        repo = checkout()
    except RootError:
        repo = None
    if repo is not None and (root == repo or repo in root.parents):
        raise RootError(
            f"work root {root} lies in the repo {repo}: dumps stay outside it"
        )
    return root


def proof_kit_root(given: str | Path | None = None) -> Path:
    return _root(given, PROOF_KIT_ENV, "proof-kit")


def precon_score_root(given: str | Path | None = None) -> Path:
    return _root(given, PRECON_SCORE_ENV, "precon-score")
