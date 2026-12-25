"""A reviewer's verdict: one small JSON file a commit, in closed words.

``{"slice": "...", "head": "<40 hex digits>", "verdict": "MERGE", "cards_read": [...],
"rules_read": [...], "report": "<path>"}``. The hand-back hook reads it as its reviewer
hands back and keeps it in the state; ``slice-kit merge`` reads it again and compares.
Where ``cards_read`` is empty, ``no_cards`` says why. ``report`` is a whole path, or one
from the verdict file's own folder.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

MERGE = "MERGE"
#: A review of a head, then a verification of a plan or of a figure.
WORDS = (
    MERGE,
    "MEND FIRST",
    "SEND BACK",
    "STANDS",
    "STANDS WITH MENDS",
    "DOES NOT STAND",
)
_HEAD = re.compile(r"[0-9a-f]{40}")
#: The head of a reviewer launched with ``TREE: none``: a recount works from no commit.
NO_COMMIT = "none"


@dataclass(frozen=True)
class Verdict:
    """One verdict file, every key of it checked."""

    path: Path
    slice: str
    head: str
    verdict: str
    cards_read: tuple[str, ...]
    rules_read: tuple[str, ...]
    report: Path
    no_cards: str


def read(path: Path, *, no_commit: bool = False) -> Verdict:
    """The verdict at ``path``, or one line of ``ValueError`` saying what is wrong.

    ``no_commit``: its reviewer works from no tree, so ``head`` may be "none". The merge
    never says so: such a verdict counts for none."""
    path = Path(path).expanduser()
    try:
        held = json.loads(path.read_text(encoding="utf-8"))
    except OSError:
        raise ValueError(f"{path}: there is no such file") from None
    except ValueError:
        raise ValueError(f"{path}: it is not JSON") from None
    if not isinstance(held, dict):
        raise ValueError(f"{path}: it is no JSON object")  # noqa: TRY004  # the one error

    def wrong(what: str) -> ValueError:
        return ValueError(f"{path}: {what}")

    def text(key: str) -> str:
        said = held.get(key)
        if not isinstance(said, str) or not said.strip():
            raise wrong(f"`{key}` is missing or empty")
        return said.strip()

    def texts(key: str) -> tuple[str, ...]:
        said = held.get(key)
        if not isinstance(said, list) or not all(
            isinstance(one, str) and one.strip() for one in said
        ):
            raise wrong(f"`{key}` is no list of names")
        return tuple(said)

    name, head, word = text("slice"), text("head"), text("verdict")
    if not _HEAD.fullmatch(head) and not (no_commit and head == NO_COMMIT):
        raise wrong(f"`head` is no whole commit (40 hex digits): {head[:50]}")
    if word not in WORDS:
        raise wrong(f'`verdict` is "{word[:50]}", not one of {", ".join(WORDS)}')
    cards, rules = texts("cards_read"), texts("rules_read")
    if not cards and not str(held.get("no_cards") or "").strip():
        raise wrong(
            'no card was read: `cards_read` names them, or `"no_cards"` says why'
        )
    report = path.resolve().parent / Path(text("report")).expanduser()
    if not report.is_file() or not report.stat().st_size:
        raise wrong(f"there is no report at {report}")
    return Verdict(
        path=path.resolve(),
        slice=name,
        head=head,
        verdict=word,
        cards_read=cards,
        rules_read=rules,
        report=report,
        no_cards=str(held.get("no_cards") or "").strip(),
    )
