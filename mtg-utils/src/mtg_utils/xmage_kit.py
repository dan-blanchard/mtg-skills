"""``xmage-kit``: the XMage engine's card files beside our own records of the same
cards.

A developer command (ADR-0076, ``docs/xmage-kit.md``). It reads XMage's files as text
from outside the repository and our card data, so it never runs in CI on real data. It
compares and drafts only: no number reads it and it writes no card data.

    xmage-kit examples <piece> [--n N] [--unread] [--shapes] [--width W]
        # every card that uses one of XMage's classes: the printed paragraph, XMage's
        # tree, our record of that paragraph; no mapping needed
    xmage-kit draft "<card>" [--all] [--json]
        # each ability we leave unread as a draft of our record, with its holes
    xmage-kit compare <tree> [--piece P]      # every ability both read, side by side
    xmage-kit compare <base> <head>           # only what is new in head

XMage's folder is ``$MTG_SKILLS_XMAGE``, else ``~/mtg/tuner-work/engines/xmage/mage``.
Exit 2: no such folder, no card data, or NOTHING looked at; never 0 for those.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from mtg_utils._slice_kit import gitutil, roots
from mtg_utils._xmage import compare, drafts, examples, ours, source

DIFFERENT = 3
NOT_LOOKED = 2


def cmd_examples(a: argparse.Namespace) -> int:
    root = source.home()
    records = ours.Records.load()
    for line in examples.report(
        root,
        records,
        a.piece,
        limit=a.n,
        unread=a.unread,
        shapes=a.shapes,
        width=a.width,
    ):
        print(line)
    return 0


def cmd_draft(a: argparse.Namespace) -> int:
    root = source.home()
    records = ours.Records.load()
    for line in drafts.drafts(root, records, a.card, every=a.all, as_json=a.json):
        print(line)
    return 0


def _tree(given: str) -> str | Path:
    """A folder of a checkout as the checkout, anything else as a commit."""
    path = Path(given)
    return gitutil.toplevel(path) if path.is_dir() else given


def cmd_compare(a: argparse.Namespace) -> int:
    trees = [_tree(given) for given in (a.tree, a.head) if given]
    root, repo = roots.slice_kit_root(a.root), gitutil.checkout()
    found, lines = compare.report(root, repo, trees, piece=a.piece)
    print("\n".join(lines))
    return DIFFERENT if found else 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="xmage-kit", description="XMage's card files beside our records."
    )
    sub = p.add_subparsers(dest="command", required=True)
    e = sub.add_parser("examples", help="every card that uses one of XMage's classes")
    e.add_argument("piece", help="a class of XMage's, e.g. GainLifeEffect")
    e.add_argument("--n", type=int, default=10, help="how many to print (0: all)")
    e.add_argument(
        "--unread", action="store_true", help="only where ours is left unread"
    )
    e.add_argument(
        "--shapes", action="store_true", help="our records grouped by form, by number"
    )
    e.add_argument(
        "--width", type=int, default=600, help="letters of a tree or record (0: all)"
    )
    e.set_defaults(run=cmd_examples)
    d = sub.add_parser(
        "draft", help="a card's unread abilities as drafts of our records"
    )
    d.add_argument("card", help="a card's name")
    d.add_argument("--all", action="store_true", help="every ability, not the unread")
    d.add_argument("--json", action="store_true", help="the drafts in phase's own form")
    d.set_defaults(run=cmd_draft)
    c = sub.add_parser("compare", help="our records beside XMage's abilities")
    c.add_argument("tree", help="a worktree or a commit; the BASE where two are given")
    c.add_argument("head", nargs="?", help="then only what is new in this one")
    c.add_argument("--piece", help="only abilities that use this class of XMage's")
    c.add_argument("--root", help="the slice kit's work root")
    c.set_defaults(run=cmd_compare)
    return p


def main(argv: list[str] | None = None) -> None:
    a = parser().parse_args(argv)
    try:
        code = a.run(a)
    except (source.NothingReadError, roots.KitError) as exc:
        print(f"xmage-kit: {exc}", file=sys.stderr)
        code = NOT_LOOKED
    sys.exit(code)


if __name__ == "__main__":
    main()
