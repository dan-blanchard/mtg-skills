"""``proof-kit``: whole-pool dumps of a source tree, kept baselines, and their verdicts.

A developer tool (ADR-0072): it runs a source tree's code over the whole card pool,
needs the local card data, and never runs in CI. It serves the rule "an independent
review before merging anything that changes a number or a tune": a dump records every
per-card value the tuner reads, and ``verdict`` says whether anything the tuner reads
moved between two dumps. See ``docs/proof-kit.md``.

    proof-kit dump <source> <out> [--noneeds]   # a full dump (worktree, folder, commit)
    proof-kit baseline <commit>                 # main's full dump, kept once per merge
    proof-kit verdict <base dump> <head dump>   # what moved; the VERDICT line
    proof-kit quick <source> <out> <baseline>   # a QUICK dump (in-between checks only)
    proof-kit quick-verdict <baseline> <quick>  # the verdict over a quick dump
    proof-kit cmp pool|facts|lanes|needs <a> <b>   # one dump file against another
    proof-kit duck-build|duck-diff|duck-query|duck-proof ...  # DuckDB tables
    proof-kit gate <head> <outputs> <baseline> [--score RUN BASE]   # the merge gate
    proof-kit land <gated head> <outputs> [--remove <old baseline>]  # after the merge
    proof-kit adopt --prove <old dump> <new dump> | adopt <old baseline>...
    proof-kit cleanup <dir in the root>... [--baseline <tree>]... [--delete]
    proof-kit card "<name>" ...                 # oracle text and rulings (see below)
    proof-kit kithash
    proof-kit coverage <dump> [--pool P] [--against <dump>] [--attribute]
    proof-kit coverage-rows <source> <dump>     # the coverage rows of a finished dump

The work root is ``--root``, else ``$MTG_SKILLS_PROOF_KIT_DIR``, else
``~/mtg-skills-work/proof-kit``: its private cache and its baselines. The dump lock is
one per user account (``proof-kit.lock`` in the real mtg-skills cache root, or in
``$MTG_SKILLS_PROOF_KIT_LOCK_DIR``), taken by ``dump``, ``quick``, ``baseline``,
``adopt`` and ``cleanup``, and held by every worker they start. A root, a dump's output
folder or a DuckDB database that is, lies in or holds the real cache is refused before
anything is made. Ctrl-C (or ``SIGTERM``) starts no further worker, ends the running
ones and exits non-zero with no ``DONE``; the lock is free when the last worker exits.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from mtg_utils._proof_kit import adopt as kit_adopt
from mtg_utils._proof_kit import cache as kit_cache
from mtg_utils._proof_kit import cleanup as kit_cleanup
from mtg_utils._proof_kit import coverage as kit_coverage
from mtg_utils._proof_kit import duckrun
from mtg_utils._proof_kit import dump as kit_dump
from mtg_utils._proof_kit import gate as kit_gate
from mtg_utils._proof_kit.cmp import cmp
from mtg_utils._proof_kit.dump import dump, kithash
from mtg_utils._proof_kit.lock import DUMP_LOCK, LockTimeout, held, lock_path
from mtg_utils._proof_kit.quick import quick
from mtg_utils._proof_kit.quick_verdict import quick_verdict
from mtg_utils._proof_kit.roots import RootError, checkout, proof_kit_root
from mtg_utils._proof_kit.sources import Source, SourceError, baseline
from mtg_utils._proof_kit.verdict import verdict
from mtg_utils._proof_kit.workers._kit_guard import real_cache_refusal

DUCK_SCRIPTS = {
    "duck-build": "duck_build.py",
    "duck-diff": "duck_diff.py",
    "duck-query": "duck_query.py",
    "duck-proof": "duck_proof.py",
}


def _card_text(raw: str) -> None:
    """What ``card.sh`` printed from ``scryfall-lookup``'s JSON."""
    try:
        d = json.loads(raw)
    except ValueError:
        print("LOOKUP FAILED (check the exact name)")
        return
    faces = d.get("card_faces") or [d]
    print("name:", d.get("name"))
    print("mana cost:", d.get("mana_cost"))
    print("type:", d.get("type_line"))
    for f in faces:
        if len(faces) > 1:
            print(
                "-- face:",
                f.get("name"),
                "|",
                f.get("mana_cost"),
                "|",
                f.get("type_line"),
            )
        print("oracle text:")
        print(f.get("oracle_text") or "")
        if f.get("power") is not None:
            print("P/T:", f.get("power"), "/", f.get("toughness"))
        if f.get("loyalty"):
            print("loyalty:", f.get("loyalty"))
    legal = [k for k, v in (d.get("legalities") or {}).items() if v == "legal"]
    print("legal in:", ", ".join(legal) or "nowhere")


def _cache(root: Path) -> Path:
    """The work root's private cache, the card data linked in, refused if unsafe."""
    cache = root / "cache"
    _made, stale = kit_cache.prepare(cache)
    for f in stale:
        print(
            f"NOTE: the private cache's {f} is not the real cache's current file (a "
            "new "
            "download): the kit keeps the data it has (DATA names it); remove the file "
            "from the private cache to take the new data, and re-dump the baselines.",
            file=sys.stderr,
        )
    kit_cache.refuse(cache)
    return cache


def _refuse_in_the_real_cache(path: str | Path, what: str) -> None:
    why = real_cache_refusal(Path(path).expanduser(), name=f"{what} {path}")
    if why:
        raise kit_cache.CacheError(f"REFUSED: {why}")


def _locked(args: argparse.Namespace, root: Path, what: str):  # noqa: ANN202
    """The account's one dump lock (whatever the root), for the whole command."""
    return held(lock_path(DUMP_LOCK), f"{what} (root {root})", wait=args.wait)


def cmd_dump(args: argparse.Namespace, root: Path) -> int:
    _refuse_in_the_real_cache(args.out, "the output")
    with _locked(args, root, f"dump {args.source} -> {args.out}"):
        cache = _cache(root)
        with Source(args.source, checkout(), root / "tmp") as src:
            rc = dump(src, Path(args.out), cache, "noneeds" if args.noneeds else "")
            if rc == 0:  # the coverage rows, a readout beside a finished dump
                rc = kit_coverage.add_rows(src, Path(args.out), cache)
            return rc


def cmd_coverage_rows(args: argparse.Namespace, root: Path) -> int:
    _refuse_in_the_real_cache(args.dump, "the dump")
    with _locked(args, root, f"coverage rows {args.source} -> {args.dump}"):
        cache = _cache(root)
        with Source(args.source, checkout(), root / "tmp") as src:
            return kit_coverage.add_rows(src, Path(args.dump), cache, args.board)


def cmd_coverage(args: argparse.Namespace, _root: Path) -> int:
    rows = kit_coverage.read_rows(Path(args.dump), args.board)
    pool, old = kit_coverage.read_pool(Path(args.pool)) if args.pool else (None, {})
    against = None
    if args.against:
        against = kit_coverage.read_rows(Path(args.against), args.board)
        note = kit_coverage.stamps_differ(
            Path(args.against), Path(args.dump), args.board
        )
        if note:
            print(note)
    show = kit_coverage.summary if args.summary else kit_coverage.report
    for line in show(rows, pool, against):
        print(line)
    if args.attribute:
        print()
        print("## The census's headline beside this one, every difference attributed")
        for line in kit_coverage.attribute(
            rows, pool or kit_coverage.whole_bulk(rows), old or None
        ):
            print(line)
    return 0


def _board(s: argparse.ArgumentParser, cov) -> None:  # noqa: ANN001
    s.add_argument(
        "--board",
        choices=cov.BOARDS,
        default=cov.DEFAULT_BOARD,
        help="the board every number is read on (default %(default)s)",
    )


def cmd_quick(args: argparse.Namespace, root: Path) -> int:
    _refuse_in_the_real_cache(args.out, "the output")
    with _locked(args, root, f"quick dump {args.source} -> {args.out}"):
        cache = _cache(root)
        with Source(args.source, checkout(), root / "tmp") as src:
            return quick(
                checkout(),
                root,
                src,
                Path(args.out),
                Path(args.baseline),
                cache,
                args.tree,
            )


def cmd_baseline(args: argparse.Namespace, root: Path) -> int:
    with _locked(args, root, f"baseline {args.commit}"):
        return baseline(checkout(), args.commit, root, _cache(root))


def cmd_verdict(args: argparse.Namespace, _root: Path) -> int:
    verdict(args.base, args.head)
    return 0


def cmd_quick_verdict(args: argparse.Namespace, _root: Path) -> int:
    return quick_verdict(args.base, args.quick)


def cmd_cmp(args: argparse.Namespace, _root: Path) -> int:
    cmp(args.mode, args.a, args.b)
    return 0


def cmd_duck(args: argparse.Namespace, _root: Path) -> int:
    argv = duckrun.command(DUCK_SCRIPTS[args.command])
    if argv is None:
        print(duckrun.NO_UV)
        return 2
    if args.command == "duck-build":  # it writes beside the dump, or to --out
        for arg in args.rest:
            path = arg.split("=", 1)[1] if arg.startswith("--out=") else arg
            if not path.startswith("-"):
                _refuse_in_the_real_cache(path, "duck-build's")
    return subprocess.run([*argv, *args.rest], check=False).returncode


def cmd_adopt(args: argparse.Namespace, root: Path) -> int:
    if args.prove and len(args.dirs) != 2:
        print(
            "adopt --prove <old kit's full dump> <this kit's full dump of the same "
            "tree>"
        )
        return 2
    with _locked(args, root, "adopt"):
        if args.prove:
            return kit_adopt.prove(root, Path(args.dirs[0]), Path(args.dirs[1]))
        repo = checkout()
        rc = 0
        for d in args.dirs:
            rc = max(rc, kit_adopt.adopt(root, Path(d), repo=repo))
        return rc


def cmd_cleanup(args: argparse.Namespace, root: Path) -> int:
    with _locked(args, root, "cleanup"):
        return kit_cleanup.cleanup(
            root,
            [Path(d) for d in args.dirs],
            baselines=args.baseline,
            delete=args.delete,
        )


def cmd_gate(args: argparse.Namespace, root: Path) -> int:
    """The merge gate (``gate.sh``, ported): ``_proof_kit/gate.py``."""
    _refuse_in_the_real_cache(args.outputs, "the outputs folder")

    def dump_head(head: str, out: Path) -> int:  # the kit's dump, under its lock
        ns = argparse.Namespace(
            source=head, out=str(out), noneeds=False, wait=args.wait
        )
        return cmd_dump(ns, root)

    plan = kit_gate.Plan(
        head=args.head,
        outputs=Path(args.outputs).expanduser().resolve(),
        baseline=Path(args.baseline).expanduser().resolve(),
        repo=checkout(),
        review_copy=Path(
            args.review_copy
            or os.environ.get(kit_gate.REVIEW_COPY_ENV)
            or kit_gate.DEFAULT_REVIEW_COPY
        ).expanduser(),
        pool=Path(args.pool).expanduser(),
        score=tuple(args.score) if args.score else None,  # type: ignore[arg-type]
        suite_file=Path(args.suite_file).expanduser().resolve()
        if args.suite_file
        else None,
        ci_after=args.ci_after,
    )
    return kit_gate.gate(plan, kit_gate.Hooks(dump=dump_head))


def cmd_land(args: argparse.Namespace, root: Path) -> int:
    """The step after a merge (``adopt.sh``, ported): ``_proof_kit/gate.py``."""
    repo = checkout()

    def register() -> int:
        return cmd_baseline(argparse.Namespace(commit="main", wait=args.wait), root)

    def duck_build(path: Path) -> int:
        return cmd_duck(
            argparse.Namespace(command="duck-build", rest=[str(path)]), root
        )

    def remove(tree: str) -> int:
        with _locked(args, root, f"cleanup {tree}"):
            return kit_cleanup.cleanup(root, [], baselines=[tree], delete=True)

    return kit_gate.land(
        args.head,
        Path(args.outputs).expanduser().resolve(),
        repo=repo,
        root=root,
        remove=args.remove,
        hooks=kit_gate.LandHooks(
            register=register, duck_build=duck_build, remove=remove
        ),
    )


def cmd_card(args: argparse.Namespace, _root: Path) -> int:
    """The installed ``card.sh``: per name, oracle text and rulings
    (``scryfall-lookup``, ``rulings-lookup``), read from the local card data first; a
    name it lacks is asked of Scryfall (the normal tools, under your normal cache)."""
    bindir = Path(sys.executable).parent
    for name in args.names:
        print(f"### {name}", flush=True)
        look = subprocess.run(
            [str(bindir / "scryfall-lookup"), name],
            capture_output=True,
            text=True,
            check=False,
        )
        _card_text(look.stdout)
        print("--- rulings (rulings-lookup)", flush=True)
        rul = subprocess.run(
            [str(bindir / "rulings-lookup"), "--card", name],
            capture_output=True,
            text=True,
            check=False,
        )
        print(
            "\n".join(
                ln for ln in rul.stdout.splitlines() if not ln.startswith("Full JSON")
            )
        )
        print(flush=True)
    return 0


def cmd_kithash(_args: argparse.Namespace, _root: Path) -> int:
    print(kithash())
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="proof-kit",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--root", help="the work root (else $MTG_SKILLS_PROOF_KIT_DIR)")
    p.add_argument(
        "--wait",
        type=float,
        default=3600,
        help="seconds to wait for another dump's lock (default 3600)",
    )
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("dump", help="a full dump of one source tree")
    s.add_argument("source", help="a folder holding mtg-utils/src, or a git revision")
    s.add_argument("out", help="the dump folder (new, or one this kit dumped)")
    s.add_argument("--noneeds", action="store_true", help="skip the need pages")
    s.set_defaults(func=cmd_dump)
    s = sub.add_parser("baseline", help="a merged commit's full dump, kept once")
    s.add_argument("commit")
    s.set_defaults(func=cmd_baseline)
    s = sub.add_parser("verdict", help="two dumps compared (the merge gate's verdict)")
    s.add_argument("base")
    s.add_argument("head")
    s.set_defaults(func=cmd_verdict)
    s = sub.add_parser("quick", help="a QUICK dump against a baseline (no merge proof)")
    s.add_argument("source")
    s.add_argument("out")
    s.add_argument("baseline")
    s.add_argument(
        "--tree", help="the baseline's mtg-utils/src tree (default its name)"
    )
    s.set_defaults(func=cmd_quick)
    s = sub.add_parser("quick-verdict", help="the verdict over a quick dump")
    s.add_argument("base")
    s.add_argument("quick")
    s.set_defaults(func=cmd_quick_verdict)
    s = sub.add_parser("cmp", help="one dump file against another, in detail")
    s.add_argument("mode", choices=("pool", "facts", "lanes", "needs"))
    s.add_argument("a")
    s.add_argument("b")
    s.set_defaults(func=cmd_cmp)
    for name, script in DUCK_SCRIPTS.items():
        s = sub.add_parser(name, help=f"the DuckDB script {script}", add_help=False)
        s.add_argument("rest", nargs=argparse.REMAINDER)
        s.set_defaults(func=cmd_duck)
    s = sub.add_parser("adopt", help="take an older kit's baselines over")
    s.add_argument(
        "--prove", action="store_true", help="compare <old> <new> and record"
    )
    s.add_argument("dirs", nargs="+")
    s.set_defaults(func=cmd_adopt)
    s = sub.add_parser(
        "cleanup", help="list (or delete) dump folders inside the work root"
    )
    s.add_argument("dirs", nargs="*", help="folders inside the work root to clean")
    s.add_argument(
        "--baseline",
        action="append",
        default=[],
        metavar="TREE",
        help="a baseline to remove, named one by one (<root>/baselines/<TREE>)",
    )
    s.add_argument("--delete", action="store_true", help="remove (default: list)")
    s.set_defaults(func=cmd_cleanup)
    s = sub.add_parser(
        "gate",
        help="the merge gate: a frozen copy, a whole-pool dump, the verdict, the "
        "coverage, CI and an optional scoring run, saved under <outputs>",
    )
    s.add_argument("head", help="the slice's head commit")
    s.add_argument("outputs", help="the slice's outputs folder")
    s.add_argument("baseline", help="the baseline dump to compare with")
    s.add_argument(
        "--score",
        nargs=2,
        metavar=("RUN", "BASE_RUN"),
        help="a quick precon-score run and the run it is compared with",
    )
    s.add_argument(
        "--review-copy",
        help="the worktree frozen at <head> (else $GATE_REVIEW_COPY, else "
        "~/repos/mtg-skills-review-b)",
    )
    s.add_argument("--pool", default=str(kit_gate.DEFAULT_POOL), help="the played pool")
    s.add_argument(
        "--suite-file",
        help="the whole mtg-utils suite's result on <head> (its name holds the first "
        "nine characters), taken instead of a second run",
    )
    s.add_argument(
        "--ci-after",
        action="store_true",
        help="CI after the coverage, not beside the dump",
    )
    s.set_defaults(func=cmd_gate)
    s = sub.add_parser(
        "land",
        help="after the merge and the push: the gate's dump becomes main's baseline",
    )
    s.add_argument("head", help="the gated head")
    s.add_argument("outputs", help="the folder the gate wrote to")
    s.add_argument(
        "--remove",
        action="append",
        default=[],
        metavar="BASELINE",
        help="an old baseline (tree name or folder) to remove, named one by one",
    )
    s.set_defaults(func=cmd_land)
    s = sub.add_parser(
        "card",
        help="oracle text and rulings of several cards (local data first, then "
        "Scryfall under your normal cache)",
    )
    s.add_argument("names", nargs="+")
    s.set_defaults(func=cmd_card)
    s = sub.add_parser("kithash", help="this kit's KITHASH")
    s.set_defaults(func=cmd_kithash)
    s = sub.add_parser(
        "coverage", help="which abilities a family's number reads (the finish line)"
    )
    s.add_argument("dump", help="a full dump holding coverage.jsonl.gz")
    s.add_argument(
        "--pool",
        help="the played pool (.parquet, .jsonl or .csv: name, play_weight, is_land); "
        "default the whole bulk",
    )
    s.add_argument("--against", help="another dump: which cards changed class")
    s.add_argument(
        "--summary",
        action="store_true",
        help="one screen for the merge log: the headline, the families with facts "
        "and no number, the top ten classes, and with --against what changed",
    )
    s.add_argument(
        "--attribute",
        action="store_true",
        help="the census's rules beside the corrected ones, every difference "
        "attributed (the pool's card_class column, where present, is the census's own)",
    )
    _board(s, kit_coverage)
    s.set_defaults(func=cmd_coverage)
    s = sub.add_parser(
        "coverage-rows", help="add the coverage rows to a finished dump of <source>"
    )
    s.add_argument("source")
    s.add_argument("dump")
    _board(s, kit_coverage)
    s.set_defaults(func=cmd_coverage_rows)
    return p


def main(argv: list[str] | None = None) -> None:
    args = parser().parse_args(argv)
    with kit_dump.stop_on_signals():
        _main(args)


def _main(args: argparse.Namespace) -> None:
    try:
        root = proof_kit_root(args.root)
        sys.exit(args.func(args, root))
    except (
        RootError,
        kit_cache.CacheError,
        LockTimeout,
        SourceError,
        kit_coverage.BoardError,
    ) as exc:
        print(exc, file=sys.stderr)
        sys.exit(2)
    except KeyboardInterrupt:
        print(
            "INTERRUPTED: no further worker started, the running ones ended; no DONE "
            "written (the lock is free once the last worker has exited)",
            file=sys.stderr,
        )
        sys.exit(130)


if __name__ == "__main__":
    main()
