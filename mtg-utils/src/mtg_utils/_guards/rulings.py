"""Guard 4, the ruling: no ruling on a card or a rule that nobody looked up.

A ruling goes into the digest by ``note.py ruling`` alone, and ends with two lines that
name what was looked up. The hook saw every look-up of the session, so it can tell.
"""

from __future__ import annotations

import os
import re
import time

from . import lookups
from .config import Refuse, parsed
from .shell import Command
from .state import State

GUARD = "ruling"

EXAMPLES = (
    (
        "refuse",
        "Bash",
        {"command": "python3 -I {note} ruling 'x' <<'E'\nIt draws a card.\nE"},
    ),
    (
        "pass",
        "Bash",
        {
            "command": "python3 -I {note} ruling 'x' <<'E'\nIt draws a card.\n"
            "Cards looked up: none, because it is about no card\n"
            "Rules looked up: none, because it is about no rule\nE"
        },
    ),
)

_LINES = re.compile(r"Cards looked up:(.*?)\n\s*Rules looked up:(.*)\Z", re.DOTALL)
_NONE = re.compile(r"none,? because\s+\S.{9,}", re.DOTALL)
_WRITES = re.compile(
    r"write|['\"](?:[awx]b?\+?|r\+b?)['\"]|\bdump\b|replace\(|rename|copy|move"
)
_READ_CARDS = 'read_cards.py "<name>"'
_READ_RULES = "rules-lookup --rule <n>"


def _text_of(command: Command) -> str | None:
    """The ruling's text as the shell will hand it over, where it can be seen."""
    if command.here is not None:
        return command.here
    path = command.path(command.reads) if command.reads else None
    fed = command.fed
    if path is None and fed is not None and fed.name == "cat" and len(fed.words) == 2:
        path = fed.path(fed.words[1])
        if fed.here is not None:
            return fed.here
    if path is None and fed is not None and fed.name in ("echo", "printf"):
        return " ".join(fed.words[1:]).replace("\\n", "\n")
    if path is None:
        return fed.here if fed is not None and fed.name == "cat" else None
    try:
        with open(path, encoding="utf-8") as f:  # noqa: PTH123
            return f.read()
    except OSError:
        return None


def _named(line: str, looked: set[str]) -> tuple[set[str], list[str]]:
    """The names of a ``Cards looked up`` line: those looked up, and the others.

    A name may hold a comma, so the pieces between commas are joined while the longer
    one is a card that was looked up.
    """
    held: set[str] = set()
    unknown: list[str] = []
    for part in re.split(r"[;\n]", re.sub(r"\([^)]*\)", "", line)):
        pieces = [p.strip() for p in part.split(",")]
        at = 0
        while at < len(pieces):
            for end in range(len(pieces), at, -1):
                name = lookups.key(", ".join(pieces[at:end])).removeprefix("and ")
                if name in looked:
                    held.update(lookups.key(f) for f in lookups.faces(name))
                    break
            else:
                end = at + 1
                if lookups.key(pieces[at]):
                    unknown.append(pieces[at].strip(" ."))
            at = end
    return held, unknown


def check(text: str, state: State, session: str, settings: dict) -> str | None:
    """What a ruling's text lacks, or ``None``."""
    found = _LINES.search(text.rstrip())
    if not found:
        return (
            "a ruling ends with two lines, `Cards looked up: <names; ...>` and `Rules"
            " looked up: <numbers, ...>` (or `none, because <why>`)"
        )
    since = time.time() - settings["lookup_hours"] * 3600
    cards, rules = state.looked_up(session, None, since)
    body = text[: found.start()]
    first, second = found.group(1).strip(), found.group(2).strip()
    held, unknown = (set(), []) if _NONE.fullmatch(first) else _named(first, cards)
    wrong = [f"not looked up in the last day: {n}" for n in unknown]
    names = lookups.pool(settings["names"])
    if names is not None:
        bare = [n for n in lookups.names_in(body, names) if lookups.key(n) not in held]
        wrong += [f"named in the text, not in `Cards looked up`: {n}" for n in bare]
    listed = set() if _NONE.fullmatch(second) else set(lookups.numbers(second))
    if not listed and not _NONE.fullmatch(second):
        wrong.append("`Rules looked up:` names no rule")
    wrong += [
        f"rule not looked up in the last day: {n}"
        for n in sorted(listed)
        if not lookups.rule_known(n, rules)
    ]
    wrong += [
        f"cited in the text, not in `Rules looked up`: CR {n}"
        for n in sorted(lookups.cited(body, bare=True))
        if not lookups.rule_known(n, listed)
    ]
    if not wrong:
        return None
    more = f" (and {len(wrong) - 8} more)" if len(wrong) > 8 else ""
    return "; ".join(wrong[:8]) + f"{more}. Run {_READ_CARDS} or {_READ_RULES}"


def _digest_written(command: Command, digest: str) -> bool:
    """Whether a command changes the digest itself."""
    base = digest.rsplit("/", 1)[-1]
    if any(command.path(w) == digest for w in command.writes):
        return True
    words = command.words
    name = command.name
    if base not in " ".join(words) + (command.here or ""):
        return False
    if name in ("tee", "truncate", "rm", "mv", "ed", "ex", "patch", "shred"):
        return any(command.path(w) == digest for w in words[1:])
    if name in ("cp", "rsync", "install", "ln"):
        return command.path(words[-1]) == digest
    if name in ("sed", "perl") and any(
        w.startswith("-") and not w.startswith("--") and "i" in w for w in words[1:]
    ):
        return any(command.path(w) == digest for w in words[1:])
    if name.startswith(("python", "node", "ruby", "perl")):
        return _code_writes(command.here or " ".join(words[1:]), base)
    return False


def _code_writes(code: str, base: str) -> bool:
    """Whether a program's text writes the file of this name: at once, or by the name
    it gave the file. A text that only speaks of the file does not end on a quote."""
    for found in re.finditer(re.escape(base) + r"['\"]", code):
        after = code[found.end() : found.end() + 60].split("\n", maxsplit=1)[0]
        if _WRITES.search(after):
            return True
        line = code[code.rfind("\n", 0, found.start()) + 1 : found.start()]
        named = re.findall(r"(\w+)\s*=(?!=)", line)
        if named:
            it = re.escape(named[-1])
            by_name = rf"\b{it}\.(?:write|rename|unlink|open\(\s*['\"][awx])"
            held = re.split(rf"\b{it}\s*=(?!=)", code[found.end() :])[0]
            if re.search(rf"{by_name}|\bopen\(\s*{it}\s*,\s*['\"][awx]", held):
                return True
    return False


def guard(event: dict, state: State, settings: dict) -> Refuse | None:
    digest = settings["digest"]
    way = "the digest is written by `note.py ruling \"<title>\" <<'EOF'` alone"
    if event["tool_name"] != "Bash":
        path = str(event["tool_input"].get("file_path") or "")
        same = os.path.realpath(path) == os.path.realpath(digest)
        return Refuse(way) if path and same else None
    text = str(event["tool_input"].get("command") or "")
    program = settings["note"].rsplit("/", 1)[-1]
    if program not in text and digest.rsplit("/", 1)[-1] not in text:
        return None
    for command in parsed(event):
        words = command.words
        at = next((k for k, w in enumerate(words) if w.endswith(program)), None)
        if at is not None and words[at + 1 : at + 2] == ["ruling"]:
            ruling = _text_of(command)
            if ruling is None:
                return Refuse("give the ruling's text by a heredoc: it cannot be seen")
            title = " ".join(words[at + 2 : at + 3])
            session = str(event.get("session_id") or "")
            why = check(f"{title}\n{ruling}", state, session, settings)
            if why:
                return Refuse(why)
        elif _digest_written(command, digest):
            return Refuse(way)
    return None
