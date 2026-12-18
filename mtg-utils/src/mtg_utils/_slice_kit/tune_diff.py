"""``slice-kit tune-diff``: the tuner's swaps on ONE deck at two commits.

Runs the scoring kit's own machinery (``_proof_kit``): the private ``cache-X`` of the
scoring root (refused when absent or unsafe; nothing is downloaded), the scoring lock
(``locked: retry``, or ``--wait S`` waits), a detached worktree under the scoring root's
``trees/``, the commit's own ``misses.py`` and ``diffswaps.py``, ``PYTHONHASHSEED=0``. It
builds a signals index at each commit, so it is a heavy run (about 5 minutes) and a
developer's, never a test's. Commander Spellbook is closed (no network): no combos at
either commit. ``--format`` / ``--medium`` tune a COPY of the deck with those fields set (an
Arena-medium deck spends only wildcards: no swap without a paper medium and ``--budget``).
Prints the swaps only in A, only in B, the unchanged count and the scorecard rows that
differ; its files go to ``--out`` (default ``<slice-kit root>/tune-diff/run-<pid>``).
"""

import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

from mtg_utils._proof_kit import cache as kit_cache
from mtg_utils._proof_kit import lock as kit_lock
from mtg_utils._proof_kit.lock import SCORE_LOCK, LockTimeout, held, lock_path
from mtg_utils._proof_kit.roots import RootError, precon_score_root
from mtg_utils._proof_kit.score import CACHE
from mtg_utils._slice_kit import isolation

NAME = "Deck"


def sh(cmd, **kw):
    return subprocess.run(cmd, check=False, text=True, **kw)


def one(repo, root, cache, label, commit, deck, budget, out, medium):
    tree = root / "trees" / f"tdiff-{label}-{os.getpid()}"
    work = root / f"tdiff-work-{label}-{os.getpid()}"
    if tree.exists() or work.exists():
        raise SystemExit(f"REFUSED: {tree} or {work} exists")
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    env.update(PYTHONHASHSEED="0", MTG_SKILLS_CACHE_DIR=str(cache))
    if medium:
        env["TUNE_DIFF_MEDIUM"] = medium
    tree.parent.mkdir(parents=True, exist_ok=True)
    add = sh(
        ["git", "-C", str(repo), "worktree", "add", "--detach", str(tree), commit],
        capture_output=True,
    )
    if add.returncode:
        raise SystemExit(f"worktree failed {commit}: {add.stderr[-200:]}")
    try:
        d = work / "decks" / NAME
        d.mkdir(parents=True)
        shutil.copy(deck, d / "deck.json")
        (work / "articles").mkdir()
        (work / "articles" / f"{NAME}.md").write_text("")
        if budget is not None:
            (work / "budgets.json").write_text(json.dumps({NAME: budget}))
        mu = tree / "mtg-utils"
        t0 = time.time()
        with (out / f"index-{label}.log").open("w") as fh:
            rc = sh(
                ["uv", "run", "build-signals-index"],
                cwd=mu,
                env=env,
                pass_fds=kit_lock.pass_fds(),
                stdout=fh,
                stderr=subprocess.STDOUT,
            ).returncode
        if rc:
            raise SystemExit(f"index failed at {commit}: see {out}/index-{label}.log")
        print(f"[{label}] index {time.time() - t0:.0f}s", flush=True)
        with (out / f"tune-{label}.log").open("w") as fh:
            rc = sh(
                [
                    "uv",
                    "run",
                    "python",
                    str(isolation.PROBES / "tune_one.py"),
                    str(tree / "docs/plans/precon-audit/misses.py"),
                    str(work),
                ],
                cwd=mu,
                env=env,
                pass_fds=kit_lock.pass_fds(),
                stdout=fh,
                stderr=subprocess.STDOUT,
            ).returncode
        if rc:
            raise SystemExit(
                f"tune failed at {commit}: {(out / f'tune-{label}.log').read_text()[-600:]}"
            )
        shutil.copy(work / "misses.json", out / f"misses-{label}.json")
        shutil.copy(work / "tune-extra.json", out / f"extra-{label}.json")
        shutil.copy(work / "scorecards.json", out / f"scorecard-{label}.json")
        print(f"[{label}] done {time.time() - t0:.0f}s", flush=True)
    finally:
        sh(
            ["git", "-C", str(repo), "worktree", "remove", "--force", str(tree)],
            capture_output=True,
        )
        sh(["git", "-C", str(repo), "worktree", "prune"])
        shutil.rmtree(work, ignore_errors=True)


def rows(sc):
    """The template rows' counts and bands, flattened to path -> value."""
    flat = {}

    def walk(x, p):
        if isinstance(x, dict):
            for k, v in x.items():
                walk(v, f"{p}.{k}" if p else k)
        elif isinstance(x, (int, float, str, bool)) or x is None:
            flat[p] = x
        elif isinstance(x, list) and all(isinstance(i, (int, float)) for i in x):
            flat[p] = x

    walk(sc.get("template") or {}, "template")
    return flat


def tune_diff(
    repo,
    slice_root,
    a,
    b,
    deck_path,
    *,
    fmt=None,
    medium=None,
    budget=None,
    out=None,
    wait=0.0,
    scoring_root=None,
    say=print,
):
    """Run it; the exit code (0, 2 refused, 3 locked)."""
    t0 = time.time()
    try:
        root = precon_score_root(scoring_root)
        cache = root / CACHE
        if not cache.exists():
            raise SystemExit(
                f"REFUSED: no private cache {cache} (this tool downloads nothing)"
            )
        kit_cache.mark(cache)
        kit_cache.refuse(cache)
        outdir = (
            pathlib.Path(out).expanduser()
            if out
            else slice_root / "tune-diff" / f"run-{os.getpid()}"
        )
        outdir.mkdir(parents=True, exist_ok=True)
        deck = json.loads(pathlib.Path(deck_path).expanduser().read_text())
        if fmt:
            deck["format"] = fmt
        if medium:
            deck["medium"] = medium
        tmp = outdir / "deck-copy.json"
        tmp.write_text(json.dumps(deck))
        for c in (a, b):
            if sh(
                ["git", "-C", str(repo), "rev-parse", "--verify", c + "^{commit}"],
                capture_output=True,
            ).returncode:
                raise SystemExit(f"no such commit: {c}")
        with held(
            lock_path(SCORE_LOCK),
            f"tune-diff {a[:9]} {b[:9]}",
            wait=wait,
            say=lambda m: say(m),
        ):
            say(f"deck format: {deck.get('format')}; out {outdir}")
            one(repo, root, cache, "A", a, tmp, budget, outdir, medium)
            one(repo, root, cache, "B", b, tmp, budget, outdir, medium)
    except LockTimeout:
        say("locked: retry")
        return 3
    except (RootError, kit_cache.CacheError) as e:
        print(e, file=sys.stderr)
        return 2
    ra, rb = (json.loads((outdir / f"misses-{x}.json").read_text())[NAME] for x in "AB")
    sa, sb = ra["swaps"], rb["swaps"]
    ka = {(s[1], s[2]) for s in sa}
    kb = {(s[1], s[2]) for s in sb}
    say(f"swaps: A {len(sa)}, B {len(sb)}, unchanged {len(ka & kb)}")
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "diffswaps", repo / "docs/plans/precon-audit/diffswaps.py"
    )
    assert spec is not None
    assert spec.loader is not None
    ds = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ds)
    for ln in ds.diff({NAME: ra}, {NAME: rb}):
        say(ln)
    ca, cb = (json.loads((outdir / f"scorecard-{x}.json").read_text()) for x in "AB")
    fa, fb = rows(ca), rows(cb)
    diff = [
        (k, fa.get(k), fb.get(k))
        for k in sorted(set(fa) | set(fb))
        if fa.get(k) != fb.get(k)
    ]
    say(f"scorecard rows differing: {len(diff)}")
    for k, x, y in diff[:25]:
        say(f"  {k}: {x} -> {y}")
    say(f"wall {time.time() - t0:.0f}s; files in {outdir}")
    return 0
