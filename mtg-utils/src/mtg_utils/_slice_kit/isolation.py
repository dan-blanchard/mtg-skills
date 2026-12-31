"""The isolation every probe runs in, ONE helper (what ``_run.sh`` was).

A probe runs a source tree's code, and that code writes caches and may reach for the
network. So: the tree is a scratch copy made by ``git archive`` (a worktree directory is
read in place, no bytecode written), HOME is an empty folder, the network is closed to it
(``_proof_kit.cache.NO_NETWORK``), and the card cache is either empty (the tests a
subcommand runs) or the work root's private ``cache/`` with the real card data linked in
read only by the proof kit's own ``prepare`` (a probe that reads real cards). The real
uv cache is kept, so ``uv`` still works. Scratch lives under ``<root>/scratch/`` and is
removed after.
"""

from __future__ import annotations

import contextlib
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Generator, Sequence
from pathlib import Path

from mtg_utils._proof_kit import cache as kit_cache
from mtg_utils._slice_kit import gitutil, roots
from mtg_utils._slice_kit.roots import KitError

PROBES = Path(__file__).resolve().parent / "probes"
TREE_PATHS = ("mtg-utils/src", "tests/fixtures/phase_mirror_schema.json")
#: The developers' pages: a test that reads one fails on other code for its words, never
#: for want of the page.
PAGE_PATHS = ("docs", "AGENTS.md", "CLAUDE.md", ".claude")
#: What a scratch copy that runs tests holds.
TEST_PATHS = (
    "mtg-utils/src",
    "tests/mtg-utils",
    "tests/fixtures",
    "tests/conftest.py",
    *PAGE_PATHS,
)


def scratch_dir(root: Path) -> Path:
    d = root / "scratch"
    d.mkdir(parents=True, exist_ok=True)
    return d


def uv_cache() -> str:
    return os.environ.get("UV_CACHE_DIR") or str(Path.home() / ".cache" / "uv")


@contextlib.contextmanager
def tree(
    repo: Path, src: str | Path, root: Path, paths: Sequence[str] = TREE_PATHS
) -> Generator[Path]:
    """The source tree to run: a worktree in place, else a commit's ``git archive``."""
    if gitutil.is_worktree(src):
        yield Path(src).resolve()
        return
    d = Path(tempfile.mkdtemp(prefix="src.", dir=scratch_dir(root)))
    try:
        extract(repo, str(src), paths, d)
        yield d
    finally:
        shutil.rmtree(d, ignore_errors=True)


@contextlib.contextmanager
def checkout(repo: Path, rev: str, root: Path) -> Generator[Path]:
    """A checkout of ``rev`` in scratch, for what an archive cannot answer: a test that asks
    git which files there are. It shares the repo's objects and has none of its hooks."""
    d = Path(tempfile.mkdtemp(prefix="head.", dir=scratch_dir(root)))
    try:
        for cmd in (
            ["clone", "-q", "--shared", "--no-checkout", str(repo), str(d)],
            ["-C", str(d), "checkout", "-q", "--detach", rev],
        ):
            r = subprocess.run(
                ["git", *cmd], capture_output=True, text=True, check=False
            )
            if r.returncode:
                raise KitError(f"no checkout of {rev}: {r.stderr.strip()[:200]}")
        yield d
    finally:
        shutil.rmtree(d, ignore_errors=True)


def share_indexes(cache: Path, shared: Path) -> None:
    """Hard link into ``cache`` each index file (``*.pkl`` beside a linked data file)
    that ``shared`` holds for the same data file (same inode) and ``cache`` lacks, so it
    is built once. Every writer renames a new file into place, so writing one anew in
    either cache leaves the other's bytes alone. Where no link can be made, nothing
    happens: the index is built as it was."""
    for folder, pattern in kit_cache.LINKED:
        for data in (cache / folder).glob(pattern):
            twin = shared / folder / data.name
            try:
                if not data.samefile(twin):
                    continue
            except OSError:
                continue
            for index in (shared / folder).glob(f"{data.name}.*pkl"):
                if not index.is_symlink():
                    with contextlib.suppress(OSError):
                        os.link(index, cache / folder / index.name)


def _link_card_data(cache: Path, say: Callable[[str], object]) -> None:
    """Link the real card data into ``cache``; say which files it keeps though the real
    cache holds a newer one of that name (a download puts a NEW file in place)."""
    _made, stale = kit_cache.prepare(cache)
    if stale:
        say(
            f"OLD CARD DATA: {cache} keeps {', '.join(stale)}, which a download has "
            "replaced: delete it there to read the new"
        )


def card_data(root: Path, say: Callable[[str], object] = print) -> str:
    """The stamp (``cache.data_stamp``) of the card data in the work root's private
    cache, linked in first: what :func:`run_probe`'s code reads. ``say`` is told of a
    file a download has replaced since it was linked."""
    cache = root / "cache"
    try:
        _link_card_data(cache, say)
    except kit_cache.CacheError as exc:
        raise KitError(str(exc)) from exc
    return kit_cache.data_stamp(cache)


def private_cache(root: Path, source: Path) -> Path:
    """The work root's private card cache, made on first use, refused when unsafe, and
    checked to hold the phase data ``source`` needs (the kit downloads nothing)."""
    cache = root / "cache"
    try:
        _link_card_data(cache, lambda line: print(line, file=sys.stderr))
        why, _notes = kit_cache.phase_refusal(cache, source)
    except kit_cache.CacheError as exc:
        raise KitError(str(exc)) from exc
    if why:
        raise KitError(f"REFUSED: {why}")
    share_indexes(cache, roots.default_root() / "cache")
    return cache


def env(
    home: Path,
    cache: Path,
    *,
    source: Path | None = None,
    probe: bool = False,
) -> dict[str, str]:
    """The closed environment: empty HOME, the given cache, no network, real uv cache."""
    e = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "VIRTUAL_ENV")}
    e.update(kit_cache.NO_NETWORK)
    e.update(
        HOME=str(home),
        MTG_SKILLS_CACHE_DIR=str(cache),
        UV_CACHE_DIR=uv_cache(),
        PYTHONDONTWRITEBYTECODE="1",
    )
    if source is not None:
        e["PYTHONPATH"] = str(source / "mtg-utils" / "src")
    if probe:
        e.update(MTG_SKILLS_TREE_STORE="none", MTG_SKILLS_CARD_IR_SPANS="none")
    return e


@contextlib.contextmanager
def empty_home(root: Path) -> Generator[Path]:
    d = Path(tempfile.mkdtemp(prefix="home.", dir=scratch_dir(root)))
    try:
        yield d
    finally:
        shutil.rmtree(d, ignore_errors=True)


def run_probe(
    root: Path,
    repo: Path,
    src: str | Path,
    probe: str,
    args: Sequence[str],
    *,
    capture: bool = False,
) -> subprocess.CompletedProcess[str]:
    """Run ``probes/<probe>`` on ``src``'s code under the closed environment, with the
    private card cache. The probe imports only the TARGET tree's ``mtg_utils``."""
    with tree(repo, src, root) as source, empty_home(root) as home:
        cache = private_cache(root, source)
        return subprocess.run(
            [sys.executable, str(PROBES / probe), *args],
            env=env(home, cache, source=source, probe=True),
            cwd=source,
            text=True,
            capture_output=capture,
            check=False,
        )


PYTEST_OVERRIDE: list[str] | None = (
    None  # a test's own runner, e.g. [python, -m, pytest]
)


def pytest_cmd(repo: Path) -> list[str]:
    """The pytest the kit runs a tree's tests with: this checkout's environment, as is."""
    if PYTEST_OVERRIDE is not None:
        return list(PYTEST_OVERRIDE)
    return ["uv", "run", "--no-sync", "--project", str(repo / "mtg-utils"), "pytest"]


def existing_paths(repo: Path, rev: str, paths: Sequence[str]) -> list[str]:
    """The ``paths`` that ``rev`` holds (``git archive`` refuses one it lacks)."""
    out = []
    for p in paths:
        r = subprocess.run(
            ["git", "-C", str(repo), "cat-file", "-e", f"{rev}:{p}"],
            capture_output=True,
            check=False,
        )
        if r.returncode == 0:
            out.append(p)
    return out


def extract(repo: Path, rev: str, paths: Sequence[str], dest: Path) -> None:
    """``git archive rev paths | tar -x -C dest`` (only the paths the rev holds)."""
    keep = existing_paths(repo, rev, paths)
    if not keep:
        raise KitError(f"{rev} holds none of {list(paths)}")
    arch = subprocess.run(
        ["git", "-C", str(repo), "archive", rev, *keep],
        capture_output=True,
        check=False,
    )
    if arch.returncode:
        raise KitError(f"git archive {rev}: {arch.stderr.decode()[:200]}")
    if subprocess.run(
        ["tar", "-x", "-C", str(dest)], input=arch.stdout, check=False
    ).returncode:
        raise KitError(f"cannot unpack the archive of {rev}")


def test_env(home: Path, scratch: Path) -> dict[str, str]:
    """An empty HOME and cache, the network closed, the real uv cache kept: how the
    tests of a scratch copy run (``PYTHONPATH`` is the copy's source)."""
    return env(home, home / "cache", source=scratch)
