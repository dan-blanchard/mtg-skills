"""``slice-kit``: the everyday tools of a slice's builder, reviewer and coordinator.

A developer command (ADR-0074, ``docs/slice-kit.md``) beside ``proof-kit``, which stays the
merge proof. It reads private data and never runs in CI on real data.

    slice-kit init <name> --base <commit> --outputs <dir> [--proof]  # declaration, proof
    slice-kit prove <proof.toml> --worktree W --out O [--baseline F] [--commit BRANCH --trailer F]
    slice-kit card <src> "<name>" ... [--board B] [--family F]
    slice-kit sample <src> (--word W | --family F) [--n N] [--seed S]
    slice-kit values <src> [--played | --all] [--out FILE]  # every family's figures, cached
    slice-kit census <A> <B> [--family F] [--board B]       # what moved between two trees
    slice-kit census --dumps <A> <B> [--family F] [--played]  # ... between two proof-kit dumps
    slice-kit mutate <src> (--patch F | --sed EXPR --file PATH) --tests "..."
    slice-kit pre-review <head> <base> --slice slice.toml   # exit 3: SEND BACK
    slice-kit repin <worktree> --marker "..."               # test values after a board input moved
    slice-kit tune-diff <A> <B> <deck.json>                 # the tuner's swaps on one deck, two commits
    slice-kit rebase <worktree> [pattern] [--slice slice.toml] | keep-both <file>
    slice-kit tokens <tasks dir> (--slice NAME | --match RE) [--log TSV] [--declaration F]
    slice-kit merge-text <gate json> <slice.toml> [--write --worktree W [--note T]]  # prints, or writes
    slice-kit wait (--pid P | --file F [--contains T] | --gone F) [--timeout S] [--every S]
    slice-kit merge <gated-head> <outputs-dir> <branch> --review <verdict.json> [--review ...]
                    [--remove OLD ...] [--main CHECKOUT]    # through GitHub's own checks
    slice-kit measure template OUT | twice SCRIPT --sets A,B | compare OLD NEW | lint-sql SCRIPT

The work root is ``--root``, ``$MTG_SKILLS_SLICE_KIT_DIR`` or else
``~/mtg-skills-work/slice-kit`` (refused inside a git worktree or the real cache), the
played pool ``--pool`` or ``$MTG_SKILLS_PLAYED_POOL``, the replay fact tables
``$MTG_SKILLS_REPLAY_FACTS``. A missing one of the last two is a one-line message naming
the variable.
"""

from __future__ import annotations

import argparse
import shlex
import sys
from pathlib import Path

from mtg_utils._slice_kit import card as card_mod
from mtg_utils._slice_kit import (
    census as census_mod,
)
from mtg_utils._slice_kit import (
    declaration,
    gitutil,
    merge,
    mergetext,
    mutate,
    prereview,
    prove,
    rebase,
    roots,
    tokens,
    values,
)
from mtg_utils._slice_kit import repin as repin_mod
from mtg_utils._slice_kit import tune_diff as tune_diff_mod
from mtg_utils._slice_kit import wait as wait_mod
from mtg_utils._slice_kit.measure import compare as compare_mod
from mtg_utils._slice_kit.measure import lint_sql as lint_mod
from mtg_utils._slice_kit.measure import twice as twice_mod
from mtg_utils._slice_kit.roots import KitError, StepFailed

TEMPLATE = Path(__file__).resolve().parent / "_slice_kit" / "measure" / "template.py"


def _root(a: argparse.Namespace) -> Path:
    return roots.slice_kit_root(a.root)


def _pool(a: argparse.Namespace) -> Path:
    return roots.played_pool(a.pool)


def cmd_init(a: argparse.Namespace) -> int:
    if not (a.proof and (Path(a.outputs).expanduser() / "slice.toml").is_file()):
        print(declaration.init(a.name, a.base, a.outputs))
    if a.proof:
        print(prove.init_proof(a.name, a.outputs))
    return 0


def cmd_prove(a: argparse.Namespace) -> int:
    from mtg_utils._proof_kit.gate import DEFAULT_POOL

    return prove.prove(
        a.proof,
        a.worktree,
        a.out,
        root=_root(a),
        pool=_pool(a),
        coverage_pool=a.coverage_pool or DEFAULT_POOL,  # the merge gate's own
        baseline=a.baseline,
        branch=a.commit,
        trailer=a.trailer,
        start=a.start,
        only=a.only,
    )


def cmd_card(a: argparse.Namespace) -> int:
    return card_mod.card(
        _root(a), gitutil.checkout(), a.src, a.names, a.board, a.family
    )


def cmd_sample(a: argparse.Namespace) -> int:
    from mtg_utils._proof_kit.roots import proof_kit_root

    pool_file = _pool(a)  # refuse a missing pool before looking for a baseline
    baseline = (
        Path(a.baseline)
        if a.baseline
        else card_mod.newest_baseline(proof_kit_root(None) / "baselines")
    )
    return card_mod.sample(
        _root(a),
        gitutil.checkout(),
        a.src,
        pool_file=pool_file,
        baseline=baseline,
        word=a.word,
        family=a.family,
        n=a.n,
        seed=a.seed,
        board=a.board,
    )


def cmd_values(a: argparse.Namespace) -> int:
    values.build(
        _root(a),
        gitutil.checkout(),
        a.src,
        kind="all" if a.all else "played",
        out=Path(a.out).expanduser() if a.out else None,
        limit=a.limit,
        pool_file=_pool(a),
        limited_file=roots.limited_pool(a.limited),
    )
    return 0


def cmd_census(a: argparse.Namespace) -> int:
    if a.dumps:
        from mtg_utils._proof_kit.roots import proof_kit_root

        rc = census_mod.dumps_census(
            a.a,
            a.b,
            bases=proof_kit_root(None) / "baselines",
            pool_file=_pool(a) if a.played else None,
            family=a.family,
            board=a.board,
            played=a.played,
            top=a.top if a.top is not None else 5,
        )
        return 2 if rc else 0
    root, repo = _root(a), gitutil.checkout()
    kind = "all" if a.all else "played"
    pool_file = _pool(a) if not (Path(a.a).is_file() and Path(a.b).is_file()) else None
    try:
        pa = census_mod.side(root, repo, a.a, kind, pool_file, print, a.limited)
        pb = census_mod.side(root, repo, a.b, kind, pool_file, print, a.limited)
    except KitError as exc:
        print(exc, file=sys.stderr)
        return 2
    rc = census_mod.values_census(
        pa,
        pb,
        family=a.family,
        board=a.board,
        top=a.top if a.top is not None else 15,
        seed=a.seed,
    )
    return 2 if rc else 0


def cmd_mutate(a: argparse.Namespace) -> int:
    return mutate.mutate(
        _root(a),
        gitutil.checkout(),
        a.src,
        tests=a.tests,
        patch=Path(a.patch).resolve() if a.patch else None,
        sed=a.sed,
        file=a.file,
    )


def cmd_pre_review(a: argparse.Namespace) -> int:
    root = _root(a)
    slice_file = (
        Path(a.slice) if a.slice else (Path(a.out) / "slice.toml" if a.out else None)
    )
    if slice_file is None or not slice_file.is_file():
        raise KitError(
            "REFUSED: no declaration: give --slice <slice.toml> (slice-kit init writes one)"
        )
    decl = declaration.load(slice_file, head=a.head, repo=gitutil.checkout())
    pool_file = _pool(a)  # refused: the census is never left out in silence
    return prereview.run(
        gitutil.checkout(),
        root,
        a.head,
        a.base,
        decl,
        family=a.family,
        board=a.board,
        pool=pool_file,
        sample=a.sample,
        seed=a.seed,
        out=a.out,
    )


def cmd_repin(a: argparse.Namespace) -> int:
    table = a.table or str(
        _root(a) / "repin" / (Path(a.worktree).resolve().name + ".repin.tsv")
    )
    return repin_mod.repin(
        gitutil.checkout(),
        a.worktree,
        a.marker,
        only=a.only,
        files_from=a.files_from,
        dry_run=a.dry_run,
        rounds=a.rounds,
        table=table,
    )


def cmd_tune_diff(a: argparse.Namespace) -> int:
    return tune_diff_mod.tune_diff(
        gitutil.checkout(),
        _root(a),
        a.a,
        a.b,
        a.deck,
        fmt=a.format,
        medium=a.medium,
        budget=a.budget,
        out=a.out,
        wait=a.wait,
        scoring_root=a.scoring_root,
    )


def cmd_rebase(a: argparse.Namespace) -> int:
    return rebase.rebase(
        a.worktree, a.pattern, checks=not a.no_checks, slice_toml=a.slice
    )


def cmd_keep_both(a: argparse.Namespace) -> int:
    return rebase.keep_both_file(a.file)


def cmd_tokens(a: argparse.Namespace) -> int:
    decl = declaration.load(a.declaration) if a.declaration else None
    return tokens.run(
        Path(a.tasks).expanduser(),
        match=a.match,
        slice_name=a.slice,
        log=Path(a.log).expanduser() if a.log else None,
        decl=decl,
    )


def cmd_merge_text(a: argparse.Namespace) -> int:
    head = a.head or (
        a.worktree
        if a.write and a.worktree and gitutil.is_worktree(a.worktree)
        else None
    )
    decl = declaration.load(a.declaration, head=head, repo=gitutil.checkout())
    if a.write:
        if not a.worktree:
            raise KitError("REFUSED: --write needs --worktree")
        for line in mergetext.write(
            a.gate, decl, Path(a.worktree).expanduser(), date=a.date, note=a.note
        ):
            print(line)
        return 0
    if a.worktree:
        raise KitError("REFUSED: --worktree goes with --write")
    print(mergetext.render(a.gate, decl, date=a.date, note=a.note), end="")
    return 0


def cmd_wait(a: argparse.Namespace) -> int:
    return wait_mod.wait(
        pid=a.pid,
        file=a.file,
        contains=a.contains,
        gone=a.gone,
        timeout=a.timeout,
        every=a.every,
    )


def cmd_merge(a: argparse.Namespace) -> int:
    main = (
        Path(a.main).expanduser().resolve()
        if a.main
        else merge.main_checkout(gitutil.checkout())
    )
    return merge.merge(
        a.head,
        Path(a.outputs).expanduser().resolve(),
        a.branch,
        a.remove,
        main=main,
        reviews=a.review,
    )


def cmd_measure(a: argparse.Namespace) -> int:
    if a.what == "template":
        out = Path(a.out).expanduser()
        if out.exists():
            raise KitError(f"REFUSED: {out} exists")
        out.write_text(TEMPLATE.read_text())
        print(out)
        return 0
    if a.what == "twice":
        return twice_mod.twice(
            a.script,
            a.sets,
            a.memory,
            _root(a) / "scratch" / "measure",
            python=a.python,
            script_args=[w for v in a.script_arg for w in shlex.split(v)],
        )
    if a.what == "compare":
        compare_mod.compare(a.old, a.new, a.rtol, a.ignore)
        return 0
    lint_mod.lint(a.script)
    return 0


def _common(p: argparse.ArgumentParser, *, pool: bool = False) -> None:
    p.add_argument(
        "--root",
        help="the work root (else $MTG_SKILLS_SLICE_KIT_DIR, else the default)",
    )
    if pool:
        p.add_argument("--pool", help="the played pool (else $MTG_SKILLS_PLAYED_POOL)")


LIMITED_HELP = "limited's pool, its own cards added (else $MTG_SKILLS_LIMITED_POOL)"


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="slice-kit", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="write a slice's declaration skeleton")
    p.add_argument("name")
    p.add_argument("--base", required=True)
    p.add_argument("--outputs", required=True)
    p.add_argument("--proof", action="store_true", help="also write proof.toml")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser(
        "prove",
        help="a work order's proof and build; exit 0 as expected, 3 differs, 1 a "
        "MUST failed",
    )
    p.add_argument("proof", help="proof.toml")
    p.add_argument("--worktree", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--baseline", help="the proof-kit baseline of the base")
    p.add_argument(
        "--coverage-pool",
        help="the pool step 11 reads, with is_land (default: the merge gate's)",
    )
    p.add_argument("--commit", metavar="BRANCH", help="commit on BRANCH and keep it")
    p.add_argument("--trailer", help="a file of the commit's attribution lines")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--from", dest="start", metavar="STEP")
    g.add_argument("--only", metavar="STEP,...")
    _common(p, pool=True)
    p.set_defaults(func=cmd_prove)

    p = sub.add_parser("card", help="a card's text, every family's number, its links")
    p.add_argument("src", help="a worktree directory or a commit")
    p.add_argument("names", nargs="+")
    p.add_argument("--board", default="limited")
    p.add_argument("--family")
    _common(p)
    p.set_defaults(func=cmd_card)

    p = sub.add_parser(
        "sample", help="played cards drawn by play weight, shown as `card` does"
    )
    p.add_argument("src")
    p.add_argument("--word")
    p.add_argument("--family")
    p.add_argument("--n", type=int, default=8)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--board", default="limited")
    p.add_argument("--baseline")
    _common(p, pool=True)
    p.set_defaults(func=cmd_sample)

    p = sub.add_parser(
        "values", help="every family's figures for the whole pool, cached"
    )
    p.add_argument("src")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--played", action="store_true")
    g.add_argument("--all", action="store_true")
    p.add_argument("--out")
    p.add_argument("--limit", type=int)
    p.add_argument("--limited", help=LIMITED_HELP)
    _common(p, pool=True)
    p.set_defaults(func=cmd_values)

    p = sub.add_parser("census", help="what moved between two trees (or two dumps)")
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("--dumps", action="store_true", help="A and B are proof-kit dumps")
    p.add_argument("--family")
    p.add_argument("--board")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--played", action="store_true")
    g.add_argument("--all", action="store_true")
    p.add_argument("--top", type=int)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--limited", help=LIMITED_HELP)
    _common(p, pool=True)
    p.set_defaults(func=cmd_census)

    p = sub.add_parser("mutate", help="does a test catch this change?")
    p.add_argument("src")
    p.add_argument("--patch")
    p.add_argument("--sed")
    p.add_argument("--file")
    p.add_argument("--tests", required=True)
    _common(p)
    p.set_defaults(func=cmd_mutate)

    p = sub.add_parser(
        "pre-review", help="the mechanical pre-review (exit 3: SEND BACK)"
    )
    p.add_argument("head", help="a worktree directory or a commit")
    p.add_argument("base")
    p.add_argument("--slice", help="the declaration (default <out>/slice.toml)")
    p.add_argument("--family")
    p.add_argument("--board")
    p.add_argument("--sample", type=int, default=0)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--out")
    _common(p, pool=True)
    p.set_defaults(func=cmd_pre_review)

    p = sub.add_parser(
        "repin", help="bring failing test values up to date, keeping each form"
    )
    p.add_argument("worktree")
    p.add_argument("--marker", required=True)
    p.add_argument("--only", action="append", default=[])
    p.add_argument("--files-from")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--rounds", type=int, default=1)
    p.add_argument("--table")
    _common(p)
    p.set_defaults(func=cmd_repin)

    p = sub.add_parser("tune-diff", help="the tuner's swaps on ONE deck at two commits")
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("deck")
    p.add_argument("--format")
    p.add_argument("--medium", choices=["paper", "digital"])
    p.add_argument("--budget", type=int)
    p.add_argument("--out")
    p.add_argument("--wait", type=float, default=0)
    p.add_argument(
        "--scoring-root", help="precon-score's root (else $MTG_SKILLS_PRECON_SCORE_DIR)"
    )
    _common(p)
    p.set_defaults(func=cmd_tune_diff)

    p = sub.add_parser(
        "rebase", help="replay a slice on main (backlog conflicts keep both sides)"
    )
    p.add_argument("worktree")
    p.add_argument("pattern", nargs="?", default="")
    p.add_argument("--no-checks", action="store_true")
    p.add_argument(
        "--slice",
        help="the declaration: also write census-rebased.txt beside it and set its base",
    )
    p.set_defaults(func=cmd_rebase)

    p = sub.add_parser(
        "keep-both", help="resolve every conflict block of a file keeping both sides"
    )
    p.add_argument("file")
    p.set_defaults(func=cmd_keep_both)

    p = sub.add_parser(
        "tokens", help="per agent of a slice: turns, context, token-reads"
    )
    p.add_argument("tasks", help="the tasks folder holding the agents' a*.output")
    p.add_argument("--slice", help="agents whose first line says SLICE: <name>")
    p.add_argument("--match", help="a regex on an agent's first prompt")
    p.add_argument("--declaration", help="slice.toml: the budgets")
    p.add_argument("--log", help="append one row an agent to this tsv")
    p.set_defaults(func=cmd_tokens)

    p = sub.add_parser(
        "merge-text", help="print the amendment's Merged section and the ADR index line"
    )
    p.add_argument("gate", help="gate-<head>.json")
    p.add_argument("declaration", help="slice.toml")
    p.add_argument("--date", help="YYYY-MM-DD (default today)")
    p.add_argument(
        "--write",
        action="store_true",
        help="append the section to the amendment and the index line to the ADR "
        "(in --worktree); commits nothing",
    )
    p.add_argument("--worktree", help="the worktree --write changes")
    p.add_argument(
        "--head",
        help="the slice's worktree or commit: its family names count as valid in `moves` "
        "(default: --worktree with --write)",
    )
    p.add_argument("--note", help="one extra bullet for the Merged section")
    p.set_defaults(func=cmd_merge_text)

    p = sub.add_parser(
        "wait",
        help="wait for a pid to end, a file to appear (or hold text), a path to go; "
        "exit 0 done, 4 timeout, 2 bad arguments",
    )
    p.add_argument("--pid", type=int)
    p.add_argument("--file")
    p.add_argument("--contains", help="with --file: the file's tail holds this text")
    p.add_argument("--gone", help="until this path no longer exists")
    p.add_argument("--timeout", type=float, default=wait_mod.DEFAULT_TIMEOUT)
    p.add_argument("--every", type=float, default=wait_mod.DEFAULT_EVERY)
    p.set_defaults(func=cmd_wait)

    p = sub.add_parser(
        "merge",
        help="the guarded merge: a passed gate, an independent review and GitHub's green "
        "checks on this very commit, then fast-forward main, push, land; up to 45 minutes; "
        "exit 0 done, 1 a step failed once the merge began (main is unchanged only "
        "if the merge step itself failed, and the message says so), 2 refused "
        "(main unmoved)",
    )
    p.add_argument("head", help="the gated head")
    p.add_argument("outputs", help="the folder holding gate-<head>.json")
    p.add_argument("branch")
    p.add_argument(
        "--review",
        action="append",
        default=[],
        help="a slice-reviewer's verdict.json that says MERGE (one is needed)",
    )
    p.add_argument("--remove", action="append", default=[], help="an old baseline")
    p.add_argument("--main", help="main's checkout (default: the repository's primary)")
    p.set_defaults(func=cmd_merge)

    p = sub.add_parser(
        "measure", help="the scaffold a replay-data measurement starts from"
    )
    ms = p.add_subparsers(dest="what", required=True)
    q = ms.add_parser("template")
    q.add_argument("out")
    q = ms.add_parser("twice")
    q.add_argument("script")
    q.add_argument("--sets", required=True)
    q.add_argument("--memory", default="1500MB")
    q.add_argument(
        "--python",
        help="the interpreter that runs the script (else $MTG_SKILLS_MEASURE_PYTHON)",
    )
    q.add_argument(
        "--script-arg",
        action="append",
        default=[],
        help="an extra argument for both runs of the script, e.g. --script-arg=--part=a "
        "(repeatable; a value is split like shell words)",
    )
    _common(q)
    q = ms.add_parser("compare")
    q.add_argument("old")
    q.add_argument("new")
    q.add_argument("--rtol", type=float, default=1e-9)
    q.add_argument("--ignore", nargs="*", default=[])
    q = ms.add_parser("lint-sql")
    q.add_argument("script")
    p.set_defaults(func=cmd_measure)
    return ap


def main(argv: list[str] | None = None) -> None:
    args = parser().parse_args(argv)
    try:
        code = args.func(args)
    except StepFailed as exc:  # a step failed after main was changed (merge)
        print(exc, file=sys.stderr)
        code = 1
    except KitError as exc:  # a refusal: nothing was changed
        print(exc, file=sys.stderr)
        code = 2
    sys.exit(code)


if __name__ == "__main__":
    main()
