"""``slice-kit tokens``: per agent of a slice, what it cost to run.

For each agent transcript in a tasks folder: its model, turns, largest context, token-reads
(input + cache read + cache write, summed over turns: what the agent cost to run) and
output tokens. Cost weights are NOT applied (Opus reads cost more than Sonnet's): compare
within a model, or weigh by hand. Transcripts are read line by line and never printed.

An agent is part of a slice when the FIRST LINE of its launch prompt reads
``SLICE: <name>  ROLE: plan|build|review|fix|tool`` (``--slice`` names the slice), or when
``--match <regex>`` finds the regex in its first prompt (an agent without the line).
``--log table.tsv`` appends one row an agent (slice, role, model, turns, largest context,
token-reads, output); with ``--declaration`` the output ends with a line a role against the
slice's budget (``review 12.4M of 15M``; ``plan 38.2M of 35M: OVER``).
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from mtg_utils._slice_kit.declaration import DEFAULT_BUDGETS, ROLES, Declaration
from mtg_utils._slice_kit.roots import KitError

HEADER_LINE = re.compile(r"^\s*SLICE:\s*(\S+)\s+ROLE:\s*(" + "|".join(ROLES) + r")\b")
LOG_COLUMNS = (
    "slice",
    "role",
    "model",
    "turns",
    "largest_context",
    "token_reads",
    "output",
)


@dataclass(frozen=True)
class Agent:
    file: str
    first: str
    model: str
    turns: int
    largest: int
    reads: int
    out: int

    @property
    def tag(self) -> tuple[str, str] | None:
        m = HEADER_LINE.match(self.first.lstrip().split("\n", 1)[0])
        return (m.group(1), m.group(2)) if m else None


def read_agent(path: Path) -> Agent:
    first, model = None, ""
    turns = largest = reads = out = 0
    seen: set = set()
    with path.open(errors="replace") as fh:
        for line in fh:
            try:
                o = json.loads(line)
            except ValueError:
                continue
            msg = o.get("message") or {}
            if first is None and o.get("type") == "user":
                c = msg.get("content")
                first = (
                    " ".join(x.get("text", "") for x in c if isinstance(x, dict))
                    if isinstance(c, list)
                    else str(c or "")
                )
            u = msg.get("usage")
            if not u or msg.get("id") in seen:
                continue
            seen.add(msg.get("id"))
            model = msg.get("model", model)
            i = (
                u.get("input_tokens", 0)
                + u.get("cache_read_input_tokens", 0)
                + u.get("cache_creation_input_tokens", 0)
            )
            turns += 1
            largest = max(largest, i)
            reads += i
            out += u.get("output_tokens", 0)
    return Agent(path.name, first or "", model, turns, largest, reads, out)


def agents(tasks: Path) -> list[Agent]:
    files = sorted(tasks.glob("a*.output"), key=lambda f: f.stat().st_mtime)
    return [read_agent(f) for f in files]


def select(
    found: list[Agent], *, match: str | None = None, slice_name: str | None = None
) -> list[Agent]:
    if not match and not slice_name:
        raise KitError(
            "REFUSED: give --slice NAME (agents whose first line says SLICE:) or --match REGEX"
        )
    pat = re.compile(match, re.IGNORECASE) if match else None
    out = []
    for a in found:
        if not a.first:
            continue
        by_line = (
            slice_name is not None and a.tag is not None and a.tag[0] == slice_name
        )
        by_regex = pat is not None and pat.search(a.first) is not None
        if by_line or by_regex:
            out.append(a)
    return out


def table(rows: list[Agent]) -> list[str]:
    lines = [
        f"{'agent':10}{'model':13}{'turns':>6}{'max ctx':>9}{'reads':>9}{'out':>7}  prompt"
    ]
    for a in rows:
        model = a.model.replace("claude-", "")[:12]
        prompt = " ".join(a.first.split())[:70]
        lines.append(
            f"{a.file[:9]:10}{model:13}{a.turns:>6}{a.largest // 1000:>8}k"
            f"{a.reads / 1e6:>8.1f}M{a.out // 1000:>6}k  {prompt}"
        )
    by: dict[str, int] = {}
    for a in rows:
        key = a.model.replace("claude-", "")[:12]
        by[key] = by.get(key, 0) + a.reads
    lines.append(
        "reads by model: " + str({k: f"{v / 1e6:.1f}M" for k, v in by.items()})
    )
    return lines


def log_rows(rows: list[Agent], path: Path, slice_name: str | None) -> int:
    """Append one tab-separated row an agent (a header first, in a new file)."""
    new = not path.exists() or path.stat().st_size == 0
    with path.open("a") as fh:
        if new:
            fh.write("\t".join(LOG_COLUMNS) + "\n")
        for a in rows:
            tag = a.tag
            name, role = tag or (slice_name or "", "")
            fh.write(
                "\t".join(
                    (
                        name,
                        role,
                        a.model.replace("claude-", ""),
                        str(a.turns),
                        str(a.largest),
                        str(a.reads),
                        str(a.out),
                    )
                )
                + "\n"
            )
    return len(rows)


def budget_lines(rows: list[Agent], decl: Declaration | None) -> list[str]:
    budgets = decl.budgets if decl else DEFAULT_BUDGETS
    lines = []
    for role in ROLES:
        mine = [a for a in rows if a.tag and a.tag[1] == role]
        if not mine:
            continue
        total = sum(a.reads for a in mine) / 1e6
        over = ": OVER" if total > budgets[role] else ""
        lines.append(f"{role} {total:.1f}M of {budgets[role]:g}M{over}")
        lines += [
            f"  TWICE OVER: {a.file[:9]} read {a.reads / 1e6:.1f}M, past twice the {role} budget: stop it and replace it with a fresh agent"
            for a in mine
            if a.reads / 1e6 > 2 * budgets[role]
        ]
    return lines


def run(
    tasks: Path,
    *,
    match: str | None,
    slice_name: str | None,
    log: Path | None,
    decl: Declaration | None,
    say: Callable[[str], object] = print,
) -> int:
    if not tasks.is_dir():
        raise KitError(f"REFUSED: {tasks} is not a folder")
    rows = select(
        agents(tasks),
        match=match,
        slice_name=slice_name or (decl.name if decl else None),
    )
    for ln in table(rows):
        say(ln)
    if log is not None:
        n = log_rows(rows, log, slice_name or (decl.name if decl else None))
        say(f"logged {n} row(s) to {log}")
    for ln in budget_lines(rows, decl):
        say(ln)
    return 0
