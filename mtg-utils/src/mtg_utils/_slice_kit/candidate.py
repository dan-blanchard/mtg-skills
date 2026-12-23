"""A commit on GitHub under a branch of its own until its checks are green or red.

``slice-kit merge`` pushes the tip to ``candidate/<slug>``, asks GitHub for the check runs of
THAT commit (``gh api``) and moves main only on green. One run of a job decides nothing
alone: every run this push started must be green, for every job, and the ``REQUIRED`` ones
must have run. A run from an earlier push of the same commit (a merge cut short, a flaky
test) counts only until this push's own run of that job is there, and never when it is red.
"""

from __future__ import annotations

import json
import re
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from mtg_utils._slice_kit import gitutil
from mtg_utils._slice_kit.roots import KitError

#: The jobs of ``.github/workflows/ci.yml`` (a test holds the two equal).
REQUIRED = ("test", "deck-forge-dist")
EVERY, LIMIT = 30.0, 45 * 60.0
_FINE = frozenset({"success", "neutral", "skipped"})


@dataclass(frozen=True)
class Run:
    """One check run of a commit, as GitHub tells it."""

    id: int
    name: str
    done: bool
    ended: str
    url: str

    @property
    def green(self) -> bool:
        """A required job must have succeeded; another may have had nothing to do."""
        if not self.done:
            return False
        return self.ended == "success" or (
            self.name not in REQUIRED and self.ended in _FINE
        )


def branch_of(outputs: Path) -> str:
    """``candidate/<the outputs folder's name>``, as git allows a branch to be called."""
    slug = re.sub(r"[^A-Za-z0-9_-]+", "-", outputs.resolve().name).strip("-")
    if not slug:
        raise KitError(f"REFUSED: {outputs} gives the candidate branch no name")
    return f"candidate/{slug}"


def runs(main: Path, sha: str) -> list[Run]:
    """The commit's check runs; none for a commit GitHub does not know yet."""
    where = f"repos/{{owner}}/{{repo}}/commits/{sha}/check-runs?per_page=100"
    try:
        r = subprocess.run(
            ["gh", "api", where], cwd=main, capture_output=True, text=True, check=False
        )
    except OSError as e:
        raise KitError(f"`gh` does not run: {e}") from None
    if r.returncode:
        if "HTTP 422" in r.stderr:
            return []
        why = " ".join(r.stderr.split())[:200] or f"exit {r.returncode}"
        raise KitError(f"`gh` cannot read the checks: {why}")
    try:
        told = json.loads(r.stdout)["check_runs"]
        return [
            Run(
                one["id"],
                one["name"],
                one["status"] == "completed",
                one["conclusion"] or "",
                one["html_url"] or "",
            )
            for one in told
        ]
    except (ValueError, KeyError, TypeError):
        raise KitError("`gh` answered with something that lists no checks") from None


def judged(told: list[Run], before: frozenset[int]) -> tuple[Run | None, list[str]]:
    """The first red run, and the jobs still waited for (none of either: green)."""
    waiting = []
    for name in sorted({*REQUIRED, *(run.name for run in told)}):
        mine = sorted((r for r in told if r.name == name), key=lambda r: r.id)
        fresh = [run for run in mine if run.id not in before]
        for run in fresh:
            if run.done and not run.green:
                return run, []
        if not all(run.green for run in fresh or mine[-1:]) or not mine:
            waiting.append(name)
    return None, waiting


def wait(
    main: Path,
    sha: str,
    before: frozenset[int],
    *,
    every: float,
    limit: float,
    say: Callable[[str], None],
) -> str | None:
    """Ask until the commit is green (``None``), red or out of time (why, in a line).

    A question GitHub does not answer is asked again: only the time limit ends it.
    """
    end, said = time.monotonic() + limit, ""
    while True:
        try:
            red, waiting = judged(runs(main, sha), before)
        except KitError as e:
            red, waiting, now = None, [str(e)], f"asking again: {e}"
        else:
            now = f"waiting for {', '.join(waiting)}"
        if red is not None:
            return f"`{red.name}` is red on GitHub ({red.ended}): {red.url}"
        if not waiting:
            return None
        if now != said:
            say(now)
            said = now
        if time.monotonic() + every > end:
            return (
                f"GitHub's checks were not green after {limit / 60:.0f} minutes ({now})"
            )
        time.sleep(every)


def standing(main: Path) -> list[str]:
    """Every candidate branch on origin."""
    r = gitutil.run(main, "ls-remote", "--heads", "origin", "refs/heads/candidate/*")
    refs = [line.partition("\t")[2] for line in r.stdout.splitlines()]
    return [ref.removeprefix("refs/heads/") for ref in refs if ref]


def delete(main: Path, branch: str) -> str | None:
    """Take the candidate branch off origin; why not, in a line, where it stayed."""
    r = gitutil.run(main, "push", "-q", "origin", "--delete", f"refs/heads/{branch}")
    if r.returncode == 0 or "remote ref does not exist" in r.stderr:
        return None
    return " ".join(r.stderr.split())[:200] or f"exit {r.returncode}"
