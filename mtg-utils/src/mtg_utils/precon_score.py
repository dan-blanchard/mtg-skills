"""``precon-score``: the tuner on the precon decks at one commit, against a base run.

A developer tool (ADR-0072) over private data (the decks and their upgrade guides),
never run in CI. See ``docs/proof-kit.md`` ("The scoring runs").

    precon-score quick <run> <commit> <base run>        # tune + the changed-swap lists
    precon-score full <run> <commit> <base run> [--sb-base <run>] [--no-ci]
    precon-score diff <a misses.json> <b misses.json> [--keys k1,k2]   # diffswaps.py

The scoring root is ``--root``, else ``$MTG_SKILLS_PRECON_SCORE_DIR``, else
``~/mtg-skills-work/precon-score``: ``roots/<set>/`` (the decks, articles, budgets),
``cache-X/`` (the private cache), and every run's files. One scoring run at a time on
this account (``precon-score.lock`` in the real mtg-skills cache root, or in
``$MTG_SKILLS_PROOF_KIT_LOCK_DIR``), held by every process the run starts.
"""

from __future__ import annotations

import argparse
import subprocess
import sys

from mtg_utils._proof_kit import cache as kit_cache
from mtg_utils._proof_kit import dump as kit_dump
from mtg_utils._proof_kit.lock import SCORE_LOCK, LockTimeout, held, lock_path
from mtg_utils._proof_kit.roots import RootError, checkout, precon_score_root
from mtg_utils._proof_kit.score import Run


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="precon-score",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument(
        "--root", help="the scoring root (else $MTG_SKILLS_PRECON_SCORE_DIR)"
    )
    p.add_argument(
        "--wait",
        type=float,
        default=3600,
        help="seconds to wait for another run's lock",
    )
    sub = p.add_subparsers(dest="command", required=True)
    for kind in ("quick", "full"):
        s = sub.add_parser(kind, help=f"the {kind} scoring run")
        s.add_argument("run", help="this run's tag (e.g. N170)")
        s.add_argument("commit")
        s.add_argument("base", help="the base run's tag")
        if kind == "full":
            s.add_argument("--sb-base", help="the last full run (default: the base)")
            s.add_argument("--no-ci", action="store_true", help="skip CI's checks")
    s = sub.add_parser("diff", help="the per-deck swap diff of two misses.json runs")
    s.add_argument("a")
    s.add_argument("b")
    s.add_argument("--keys")
    return p


def main(argv: list[str] | None = None) -> None:
    args = parser().parse_args(argv)
    with kit_dump.stop_on_signals():
        _main(args)


def _main(args: argparse.Namespace) -> None:
    try:
        repo = checkout()
        if args.command == "diff":
            script = repo / "docs" / "plans" / "precon-audit" / "diffswaps.py"
            cmd = [sys.executable, str(script), args.a, args.b]
            if args.keys:
                cmd += ["--keys", args.keys]
            sys.exit(subprocess.run(cmd, check=False).returncode)
        root = precon_score_root(args.root)
        run = Run(
            root,
            repo,
            args.command,
            args.run,
            args.commit,
            args.base,
            getattr(args, "sb_base", None),
            ci=not getattr(args, "no_ci", False),
        )
        with held(
            lock_path(SCORE_LOCK),
            f"{args.command} {args.run} (root {root})",
            wait=args.wait,
        ):
            sys.exit(run.go())
    except (RootError, kit_cache.CacheError, LockTimeout, ValueError) as exc:
        print(exc, file=sys.stderr)
        sys.exit(2)
    except KeyboardInterrupt:
        print("INTERRUPTED: the run stopped, its files incomplete", file=sys.stderr)
        sys.exit(130)


if __name__ == "__main__":
    main()
