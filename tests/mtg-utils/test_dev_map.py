"""``docs/dev/map.md`` stays current (ADR-0074): every ``file:line`` it names points at an
existing file with at least that many lines, and every backticked repo path exists.

A reference moves or goes stale when a slice moves a name; this fails then, so the page is
updated in the commit that moves it. A bare file name (``enters.py:403``) is looked up among
the tracked files and passes when ANY file of that name is long enough, which is as strict
as a name that is not unique can be.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MAP = REPO / "docs" / "dev" / "map.md"
LINE_REF = re.compile(
    r"(?<![\w/.-])((?:[\w.-]+/)*[\w.-]+\.(?:py|json|md|toml|sh|txt)):(\d+)(?:-(\d+))?"
)
BACKTICKED = re.compile(r"`([^`\s]+)`")
REPO_ROOTS = ("mtg-utils/", "tests/", "docs/", "deck-forge/")


def tracked() -> list[str]:
    out = subprocess.run(
        ["git", "-C", str(REPO), "ls-files"], capture_output=True, text=True, check=True
    )
    return out.stdout.splitlines()


def length(rel: str) -> int:
    return len((REPO / rel).read_text(errors="replace").splitlines())


def candidates(ref: str, files: list[str]) -> list[str]:
    if (REPO / ref).is_file():
        return [ref]
    return [f for f in files if f == ref or f.endswith("/" + ref)]


def test_the_map_exists_and_names_its_sections():
    text = MAP.read_text()
    for heading in (
        "## 1. A link family",
        "## 3. The board",
        "## 6. Tests",
        "## 9. Traps",
    ):
        assert heading in text


def test_every_file_and_line_the_map_names_exists():
    files = tracked()
    refs = LINE_REF.findall(MAP.read_text())
    assert len(refs) > 10  # a regex that finds almost none is broken
    bad = []
    for path, first, last in refs:
        hits = candidates(path, files)
        need = int(last or first)
        if not any(length(h) >= need for h in hits):
            bad.append(
                f"{path}:{first}"
                + (f"-{last}" if last else "")
                + (" (no such file)" if not hits else " (past the end)")
            )
    assert bad == []


def test_every_backticked_repo_path_exists():
    text = MAP.read_text()
    bad = []
    seen = 0
    for token in BACKTICKED.findall(text):
        path = token.split(":")[0].rstrip("/,.;")
        if not path.startswith(REPO_ROOTS) or any(c in path for c in "*<>{}$()"):
            continue
        seen += 1
        if not (REPO / path).exists():
            bad.append(path)
    assert seen > 10
    assert bad == []


def test_the_map_names_no_private_path():
    text = MAP.read_text()
    assert "/Users/" not in text


def test_the_process_files_exist_and_the_glossary_is_one_line_a_term():
    dev = REPO / "docs" / "dev"
    for name in (
        "rules.md",
        "map.md",
        "work-order-template.md",
        "review-brief-template.md",
        "glossary.md",
    ):
        assert (dev / name).is_file(), name
    terms = [
        ln
        for ln in (dev / "glossary.md").read_text().splitlines()
        if ln.startswith("- **")
    ]
    named = [ln.split("**")[1] for ln in terms]
    for term in (
        "SLICE",
        "WORK ORDER",
        "PRE-REVIEW",
        "MERGE GATE",
        "BASELINE",
        "BASE RUN",
        "LAND",
        "REPIN",
        "CENSUS",
        "SCORED SLICE",
        "HARD FINDING",
        "DECLARATION",
    ):
        assert term in named, term
    text = (dev / "glossary.md").read_text()
    # one line a term: each entry is a single list line, continued lines are indented
    assert all(
        ln.startswith(("- **", "  ", "#", "One line")) or not ln.strip()
        for ln in text.splitlines()
    )
    assert (REPO / "docs" / "slice-kit.md").is_file()
    assert (
        REPO / "docs" / "adr" / "0074-the-slice-kit-and-the-slice-process.md"
    ).is_file()
    assert "| 0074 |" in (REPO / "docs" / "adr" / "README.md").read_text()


def test_the_rules_name_every_tool_as_slice_kit_and_no_private_path():
    for name in (
        "rules.md",
        "work-order-template.md",
        "review-brief-template.md",
        "glossary.md",
    ):
        text = (REPO / "docs" / "dev" / name).read_text()
        assert "/Users/" not in text, name
        assert "tools/box" not in text, name
        assert "tools/measure" not in text, name
        for old in (
            "card.sh",
            "sample.sh",
            "census.sh",
            "census_any.sh",
            "mutate.sh",
            "repin.sh",
            "review_pre.sh",
            "gate.sh",
            "adopt.sh",
            "rebase.sh",
            "tune_diff.sh",
            "values.sh",
        ):
            assert old not in text, (name, old)
