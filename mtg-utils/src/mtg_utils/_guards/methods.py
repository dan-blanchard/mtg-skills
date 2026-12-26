"""Method notes: the half page a new data file needs before it may stand.

``docs/dev/methods/README.md`` says when one is needed and what its parts say. This
module reads a note, and ``dev-guards verdict <note> <word> "<why>"`` writes a method
checker's word into it and into the guards' state. The state keeps the word under the
note's DIGEST, the sha256 of all it says but the ruling itself: a note edited after its
ruling is a note nobody has ruled on, and ``slice-kit merge`` refuses it.
"""

from __future__ import annotations

import hashlib
import os
import re
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

FOLDER = "docs/dev/methods/"
KINDS = ("table", "measured")
#: Until 2026-12-25 a parser file needed a note too: those that were ruled on stand.
OLD_KIND = "parser"
WORDS = ("allowed", "refused", "ask the owner")
PENDING = "pending"
CHECKER = "method-checker"
PARTS = (
    "WHAT IT DOES",
    "WHY NOTHING WE HAVE CAN DO IT",
    "WHAT THE OWNER SAID ABOUT IT",
    "HOW IT ENDS",
)
#: What a method checker writes; the rest of the note is what is ruled on.
_RULING = ("verdict", "by", "date", "why")
_SAID = ("title", "files", "kind", "script", "sha256")
_LISTS = ("files", "sha256")
_KEY = re.compile(r"([a-z0-9]+):(?:\s+(.*))?")
_ITEM = re.compile(r"\s*-\s+(.*)")
_SHA256 = re.compile(r"[0-9a-f]{64}")
#: A copy of phase's source as a note names it, and where a whole one has its parser.
_COPY = re.compile(r"[~/][\w./~-]*/engines/[\w.-]*\w")
_PARSER = "crates/*/src/parser"
USAGE = 'usage: dev-guards verdict <note> <allowed|refused|"ask the owner"> "<why>"\n'


@dataclass(frozen=True)
class Note:
    """One note as it stands on disk."""

    path: Path
    title: str
    files: tuple[str, ...]
    kind: str
    verdict: str
    by: str
    date: str
    why: str
    script: str
    sha256: tuple[str, ...]
    digest: str


def is_note(path: str) -> bool:
    """Whether a repo path is a method note (not the folder's README or template)."""
    folder, _, name = path.rpartition("/")
    return (
        f"{folder}/" == FOLDER
        and name.endswith(".md")
        and name != "README.md"
        and not name.startswith("_")
    )


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_of(path: Path) -> str:
    return sha256(path.read_bytes())


def read(path: Path) -> Note:
    """The note at ``path``, or one line of ``ValueError`` saying what it lacks."""
    front, body = _parted(path.read_text(encoding="utf-8"))
    held = _front(front)
    one = {k: v for k, v in held.items() if isinstance(v, str)}
    lists = {k: _listed(held.get(k, ())) for k in _LISTS}
    kind, verdict = one.get("kind", ""), one.get("verdict", "")
    if not one.get("title"):
        raise ValueError("it has no title")
    if not lists["files"]:
        raise ValueError(
            "it names no file: `files:` lists each by its path in the repo"
        )
    if kind not in KINDS and not (kind == OLD_KIND and verdict in WORDS):
        raise ValueError(f'its kind is "{kind}", not one of {", ".join(KINDS)}')
    if kind == "measured":
        _measured(one, lists["files"], lists["sha256"])
    elif verdict not in (PENDING, *WORDS):
        said = ", ".join((PENDING, *WORDS))
        raise ValueError(f'its verdict is "{verdict}", not one of {said}')
    for part in PARTS:
        if not _part(body, part):
            raise ValueError(f'its part "{part}" is missing or empty')
    return Note(
        path=path,
        title=one["title"],
        files=lists["files"],
        kind=kind,
        verdict=verdict,
        by=one.get("by", ""),
        date=one.get("date", ""),
        why=one.get("why", ""),
        script=one.get("script", ""),
        sha256=lists["sha256"],
        digest=_digest(front, body),
    )


def _measured(one: dict[str, str], files: Sequence[str], sums: Sequence[str]) -> None:
    if not one.get("script"):
        raise ValueError("a measured note names the script that wrote its files")
    if len(sums) != len(files):
        raise ValueError(
            f"a measured note gives a sha256 a file, in the order of `files:` "
            f"({len(files)} file(s), {len(sums)} sum(s))"
        )
    for said in sums:
        if not _SHA256.fullmatch(said):
            raise ValueError(f'"{said[:20]}" is no sha256')


def _parted(text: str) -> tuple[list[str], str]:
    """The lines between the two ``---``, and what follows them."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---" or "---" not in lines[1:]:
        raise ValueError("it does not open with its front matter between two --- lines")
    end = lines.index("---", 1)
    return lines[1:end], "\n".join(lines[end + 1 :])


def _front(lines: Sequence[str]) -> dict[str, str | list[str]]:
    held: dict[str, str | list[str]] = {}
    key = ""
    for line in lines:
        if not line.strip():
            continue
        if item := _ITEM.fullmatch(line):
            under = held.get(key)
            if not isinstance(under, list):
                raise ValueError(f'"{line.strip()[:40]}" stands under no list')
            under.append(item[1].strip())
            continue
        said = _KEY.fullmatch(line.rstrip())
        if said is None or said[1] not in (*_SAID, *_RULING):
            raise ValueError(f'its front matter holds "{line.strip()[:40]}"')
        key, value = said[1], (said[2] or "").strip()
        if key in held:
            raise ValueError(f"it says `{key}:` twice")
        held[key] = [] if key in _LISTS and not value else value
    return held


def _listed(held: str | Sequence[str]) -> tuple[str, ...]:
    return (held,) if isinstance(held, str) else tuple(held)


def _part(body: str, part: str) -> str:
    """What stands under the heading ``part``."""
    under, told = False, []
    for line in body.splitlines():
        heading = line.strip("# ").rstrip(".").upper()
        if line.startswith("#") and heading in PARTS:
            under = heading == part
        elif under:
            told.append(line)
    return "\n".join(told).strip()


def _digest(front: Sequence[str], body: str) -> str:
    """The sha256 of what the note says, its ruling apart."""
    return sha256("\n".join([*_unruled(front), "---", body.rstrip()]).encode())


def _unruled(front: Sequence[str]) -> list[str]:
    ruling = tuple(f"{key}:" for key in _RULING)
    return [line.rstrip() for line in front if not line.startswith(ruling)]


def copies_searched(path: Path) -> list[str]:
    """The copies of phase's source the note says its search read."""
    _, body = _parted(path.read_text(encoding="utf-8"))
    return sorted(set(_COPY.findall(_part(body, PARTS[1]))))


def holds_the_parser(copy: str) -> bool:
    """Whether phase's parser stands in ``copy``. Beside the copies stand folders of
    card data, or of a few files of one version: a search there finds nothing, whatever
    phase has."""
    return any(Path(copy).expanduser().glob(_PARSER))


def rule(path: Path, word: str, why: str, *, today: str | None = None) -> Note:
    """Write a method checker's ``word`` on the note at ``path``: into the state first
    (what the merge compares), then into the note. Which kind of agent asks is not
    something a program can see: the hook writes it down as the command begins, and
    without that nothing is ruled."""
    from mtg_utils._guards.state import State

    if word not in WORDS:
        raise ValueError(f'"{word}" is not one of {", ".join(WORDS)}')
    if not is_note("/".join(path.resolve().parts[-4:])):
        raise ValueError(f"a method note stands in {FOLDER}")
    why = " ".join(why.split())
    if not why:
        raise ValueError("say why in one line")
    note = read(path)
    if note.kind == "measured":
        raise ValueError("a measured note needs no ruling: its script and sum hold it")
    copies = copies_searched(path)
    if word == "allowed" and copies and not any(map(holds_the_parser, copies)):
        raise ValueError(
            f"its search in phase read {', '.join(copies)}: no crates/ there holds "
            "phase's parser, so it found nothing whatever phase has"
        )
    with State() as state:
        seen = state.witnessed("verdict")
        if seen is None or seen[1] != CHECKER:
            raise ValueError(
                f"only a {CHECKER} agent rules on a method, and the hook must see it"
            )
        session = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
        state.record_verdict(note.digest, word, path.resolve(), session, CHECKER)
    ruling = {
        "verdict": word,
        "by": CHECKER,
        "date": today or time.strftime("%Y-%m-%d"),
        "why": why,
    }
    front, body = _parted(path.read_text(encoding="utf-8"))
    said = [f"{key}: {value}" for key, value in ruling.items()]
    text = "\n".join(["---", *_unruled(front), *said, "---", body.rstrip(), ""])
    path.write_text(text, encoding="utf-8")
    return read(path)


def main(argv: Sequence[str] | None = None) -> int:
    """``verdict <note> <word> "<why>"``. Exit 0 written, 2 not."""
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 4 or args[0] != "verdict":
        sys.stderr.write(USAGE)
        return 2
    import sqlite3

    path = Path(args[1])
    try:
        note = rule(path, args[2], args[3])
    except (OSError, ValueError, sqlite3.Error) as fault:
        sys.stderr.write(f"{path}: {fault}\n")
        return 2
    sys.stdout.write(f"{path.name}: {note.verdict} ({', '.join(note.files)})\n")
    if not copies_searched(path):
        sys.stdout.write(
            "NOT CHECKED: it names no copy of phase's source, so nobody can say what "
            "its search in phase read\n"
        )
    return 0
