"""``slice-kit merge-text``: the amendment's "## Merged" section and the ADR index line.

``merge-text <gate json> <slice.toml>`` PRINTS (it writes nothing unless ``--write`` is given: then it appends the section to the
amendment and inserts the index line into the ADR, in ``--worktree``, and commits nothing) what the
coordinator pastes at a merge: the merge gate's verdict lines, CI's counts and the coverage
move, from ``gate-<head>.json`` (written by ``proof-kit gate``), and the line of the ADR's
index for the declaration's amendment. A slice declared unscored whose gate says tuner-read
values moved gets a WARNING line.
"""

from __future__ import annotations

import datetime
import json
import re
from pathlib import Path

from mtg_utils._slice_kit.declaration import Declaration
from mtg_utils._slice_kit.roots import KitError

VERDICT_KEYS = (
    "numbers",
    "card_basics",
    "link_facts",
    "link_values",
    "family_values",
    "lanes",
    "need_pages",
    "verdict",
)


def load_gate(path: str | Path) -> dict:
    p = Path(path).expanduser()
    try:
        doc = json.loads(p.read_text())
    except (OSError, ValueError) as exc:
        raise KitError(f"REFUSED: cannot read the gate's JSON {p}: {exc}") from exc
    for key in ("head", "ok", "verdict", "ci"):
        if key not in doc:
            raise KitError(f"REFUSED: {p} is no gate JSON (no `{key}`)")
    return doc


def merged_section(
    gate: dict, decl: Declaration, *, date: str, note: str | None = None
) -> list[str]:
    head = gate["head"]
    verdict = gate["verdict"]
    lines = [f"### Merged ({date})", ""]
    state = (
        "passed"
        if gate.get("ok")
        else f"did NOT pass (exit {gate.get('exit')}, step {gate.get('failed_step')})"
    )
    lines.append(
        f"- The merge gate on `{head}` (on main `{gate.get('main', '?')}`) {state}: "
        f"{verdict.get('verdict_line', 'no verdict line')}."
    )
    for key in VERDICT_KEYS[:-1]:
        for ln in verdict.get(key, []):
            lines.append(f"  - {ln}")
    stamp = gate.get("source_stamp")
    if stamp:
        lines.append(
            f"  - source stamp: {'equal' if stamp.get('same') else 'DIFFERENT'} ({stamp.get('tree', '')[:12]})"
        )
    ci = gate["ci"]
    passed = ci.get("passed", [])
    ci_line = (
        f"- CI's checks (run the way CI sees the machine): {ci.get('suites_done', '?')} suites done, "
        f"{sum(passed)} tests passed ({', '.join(str(n) for n in passed)})"
    )
    problems = [
        *ci.get("failed", []),
        *(f"{n} test(s) failed" for n in ci.get("tests_failed", [])),
    ]
    lines.append(
        ci_line
        + (f"; FAILED: {'; '.join(problems)}" if problems else "; none failed")
        + "."
    )
    cov = gate.get("coverage")
    if cov:
        lines.append(
            "- Coverage (`proof-kit coverage --summary --against` the baseline):"
        )
        cols = cov.get("columns", [])
        for row, cells in cov.get("headline", {}).items():
            lines.append(
                f"  - {row}: "
                + ", ".join(f"{c} {cells.get(c, '')}" for c in cols if cells.get(c))
            )
        lines += [f"  - {ln}" for ln in cov.get("meter", [])]
        lines += [f"  - limited: {ln}" for ln in cov.get("meter_limited", [])]
        lines += [f"  {ln}" for ln in cov.get("against", []) if ln.startswith("- ")]
    else:
        lines.append("- Coverage: the gate JSON holds none.")
    if decl.scored:
        lines.append(
            "- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section."
        )
    elif verdict.get("tuner_read_moved"):
        lines.append(
            "- WARNING: the slice is declared unscored but the gate says TUNER-READ VALUES MOVED."
        )
    else:
        lines.append(
            "- Unscored: nothing the tuner reads moved, so no scoring run was needed."
        )
    if note:
        lines.append(f"- {note}")
    return lines


def index_line(decl: Declaration, *, date: str) -> str:
    if not (decl.amendment and decl.adr_title):
        raise KitError("REFUSED: the declaration names no `amendment` and `adr_title`")
    parts = Path(decl.amendment).parts
    where = (
        "/".join(parts[parts.index("adr") + 1 :])
        if "adr" in parts
        else Path(decl.amendment).name
    )
    return f"- {date}: [{decl.adr_title}]({where})"


def render(
    gate_path: str | Path,
    decl: Declaration,
    *,
    date: str | None = None,
    note: str | None = None,
) -> str:
    when = date or datetime.date.today().isoformat()  # noqa: DTZ011 (the local date, on purpose)
    gate = load_gate(gate_path)
    out = [
        "## The amendment's section (paste at its end)",
        "",
        *merged_section(gate, decl, date=when, note=note),
    ]
    out += [
        "",
        "## The ADR index line (paste in the ADR's list of amendments)",
        "",
        index_line(decl, date=when),
    ]
    return "\n".join(out) + "\n"


ADR_FILE = "docs/adr/0070-card-fit-is-derived-from-causes-and-waits.md"
INDEX_FORM = re.compile(r"^- \d{4}-\d{2}-\d{2}: \[")


def write(
    gate_path: str | Path,
    decl: Declaration,
    worktree: Path,
    *,
    date: str | None = None,
    note: str | None = None,
) -> list[str]:
    """Append the Merged section to the amendment and the index line to the ADR."""
    when = date or datetime.date.today().isoformat()  # noqa: DTZ011 (the local date, on purpose)
    gate = load_gate(gate_path)
    line = index_line(decl, date=when)
    amendment = worktree / decl.amendment
    adr = worktree / ADR_FILE
    for p in (amendment, adr):
        if not p.is_file():
            raise KitError(f"REFUSED: {p} does not exist")
    body = amendment.read_text()
    placeholder = re.search(r"^(#{2,3}) Merged \(DATE\)[ \t]*$", body, re.MULTILINE)
    if not placeholder and re.search(r"^## Merged", body, re.MULTILINE):
        raise KitError(f"REFUSED: {amendment} already holds a `## Merged` heading")
    adr_lines = adr.read_text().split("\n")
    if line in adr_lines:
        raise KitError(f"REFUSED: the ADR's index already holds `{line}`")
    last = max(
        (i for i, ln in enumerate(adr_lines) if INDEX_FORM.match(ln)), default=None
    )
    if last is None:
        raise KitError(f"REFUSED: {adr} has no index line of the form `- DATE: [`")
    section = merged_section(gate, decl, date=when, note=note)
    section[0] = f"## Merged ({when})"
    if placeholder:
        # the work-order template's placeholder section is replaced, to the next
        # heading of the same or a higher level (or the end of the file)
        depth = len(placeholder.group(1))
        rest = body[placeholder.end() :]
        nxt = re.search(rf"^#{{1,{depth}}} ", rest, re.MULTILINE)
        tail = rest[nxt.start() :] if nxt else ""
        head = body[: placeholder.start()].rstrip("\n")
        new = (head + "\n\n" if head else "") + "\n".join(section) + "\n"
        if tail:
            new += "\n" + tail
    else:
        new = body.rstrip("\n") + "\n\n" + "\n".join(section) + "\n"
    amendment.write_text(new)
    adr_lines.insert(last + 1, line)
    adr.write_text("\n".join(adr_lines))
    return [f"appended to {amendment}", f"index line after line {last + 1} of {adr}"]
