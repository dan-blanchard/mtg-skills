"""The guides under ``.claude/skills/`` name only what is there.

An agent starts with a guide and does what it says, so a path, a function or a command
that has moved sends it wrong (the idea is phase-rs's ``check-skill-doc.sh``). Every
backticked thing in a guide, and in an agent file that starts with one, is of a KIND this
file knows, and each kind is looked up. Names of the parser's core are looked up where
``_card_ir/oracle/`` stands, the method notes' folder where ``_guards/methods.py`` does.
Paths outside the repo are looked up on the machine that has them.
"""

from __future__ import annotations

import ast
import re
import shlex
import subprocess
import tomllib
from functools import cache
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SRC = REPO / "mtg-utils/src/mtg_utils"
CORE = SRC / "_card_ir/oracle"
SKILLS = REPO / ".claude/skills"
GUIDES = sorted(SKILLS.glob("*/SKILL.md"))
AGENTS = sorted((REPO / ".claude/agents").glob("*.md"))
LONGEST = 250

#: Where a path in a guide may begin.
ROOTS = (REPO, REPO / "mtg-utils", SRC, SRC / "_card_ir", CORE)
#: A path that a slice still on its way brings, and the file that says it has landed.
AWAITS = {"docs/dev/methods": SRC / "_guards/methods.py"}
#: The parser's modules by the name a guide calls them.
MODULES = {
    "comb": "../_combinators.py",
    "oracle": "__init__.py",
    **{f"oracle_{m}": f"oracle_{m}.py" for m in ("nom", "target", "condition")},
    **{f"oracle_{m}": f"oracle_{m}.py" for m in ("static", "replacement", "dispatch")},
    "oracle_trigger": "oracle_trigger.py",
    **{m: f"{m}.py" for m in ("context", "doc", "walk", "assembly", "shapes", "slots")},
    **{
        m: f"oracle_effect/{m}.py"
        for m in ("body", "imperative", "sequence", "subject", "token", "zone_change")
    },
}
#: Names said without their module: where each is bound.
BARE = {
    "ParseContext.it": "context.ParseContext.it",
    "ParseContext.that": "context.ParseContext.that",
    "ARMS": "imperative.ARMS",
    "RULES": "oracle_trigger.RULES",
}
#: Words of a language, of a note's head or of a search, which name nothing here.
WORDS = {
    *("re", "startswith", "find", "split", "index", "in", "alt"),
    *("files:", "kind:", "parser", "table", "measured", "allowed"),
    *("DECISION n (the owner, ...)", "G<n> (the coordinator's, ...)"),
}
SUFFIXES = (".py", ".md", ".json", ".toml")
FENCE = re.compile(r"^\s*```\n(.*?)^\s*```$", re.MULTILINE | re.DOTALL)
#: Shell programs a guide may call that are not the repo's.
SHELL = {"git", "grep", "python3", "uv", "pgrep"}


def scripts() -> dict[str, str]:
    held = tomllib.loads((REPO / "mtg-utils/pyproject.toml").read_text())
    return held["project"]["scripts"]


def source(script: str) -> str:
    """The code a script of ours runs: its module, and the package beside it."""
    module = scripts()[script].partition(":")[0].removeprefix("mtg_utils.")
    home = SRC / f"{module.replace('.', '/')}.py"
    return "\n".join(
        f.read_text() for f in [home, *home.parent.glob(f"_{home.stem}/*.py")]
    )


def told(path: Path) -> list[str]:
    """What stands in backticks outside the fenced blocks."""
    return re.findall(r"`([^`\n]+)`", FENCE.sub("", path.read_text()))


def commands(path: Path) -> list[str]:
    """Every command line: in a fenced block, or in backticks."""
    fenced = [
        ln for block in FENCE.findall(path.read_text()) for ln in block.split("\n")
    ]
    return [
        *(ln for ln in fenced if ln.strip() and not ln.lstrip().startswith("#")),
        *(t for t in told(path) if kind(t) == "command"),
    ]


def kind(token: str) -> str | None:
    """What a backticked thing is."""
    first = token.split(maxsplit=1)[0]
    if token in WORDS or token.startswith(("$", "~/")):
        return "outside" if "/" in token or token.startswith("$") else "word"
    if first in SHELL or first in scripts():
        return "command"
    if token.startswith("--"):
        return "option"
    if (SKILLS / token).is_dir():
        return "guide"
    if token.startswith("test_") and token.isidentifier():
        return "test"
    if "/" in token or token.endswith(SUFFIXES) or token.startswith("mtg_utils."):
        return "path"
    module, _, name = token.partition(".")
    if token in BARE or (module in MODULES and name):
        return "name"
    return "constant" if token in {"CHANGED", "retirement_canary"} else None


def missing_path(token: str) -> bool:
    """Whether the part of a path in front of its first placeholder is not there."""
    path = re.split(r"[<*]|YYYY", token)[0].rstrip("/")
    if path.startswith("mtg_utils."):
        path = f"{path.partition('.')[2].replace('.', '/')}.py"
    if any(path.startswith(p) and not by.is_file() for p, by in AWAITS.items()):
        return False
    if ("oracle" in path or path.endswith("said_otherwise.py")) and not CORE.is_dir():
        return False
    return not any((root / path).exists() for root in ROOTS)


@cache
def bound(path: Path) -> frozenset[str]:
    """The names a module binds, and ``Class.name`` for what its classes hold."""
    out: set[str] = set()

    def walk(body: list[ast.stmt], front: str) -> None:
        for node in body:
            match node:
                case ast.FunctionDef(name=name):
                    out.add(front + name)
                case ast.ClassDef(name=name, body=held):
                    out.add(front + name)
                    walk(held, f"{front}{name}.")
                case ast.AnnAssign(target=ast.Name(id=name)):
                    out.add(front + name)
                case ast.Assign(targets=targets):
                    out.update(front + t.id for t in targets if isinstance(t, ast.Name))

    walk(ast.parse(path.read_text()).body, "")
    return frozenset(out)


FILES = [*GUIDES, *AGENTS]
#: The developers' own pages; ``test_dev_map.py`` holds the map.
DEV_PAGES = [
    REPO / "AGENTS.md",
    REPO / "CLAUDE.md",
    *(p for p in sorted((REPO / "docs/dev").glob("*.md")) if p.name != "map.md"),
]
#: A file a page names that each machine has for itself and git does not hold.
LOCAL = {".claude/settings.local.json"}


@pytest.fixture(params=FILES, ids=lambda p: p.parent.name + "/" + p.name)
def page(request) -> Path:
    return request.param


def test_there_are_guides_to_check():
    assert {p.parent.name for p in GUIDES} >= {"parser-rules", "new-method"}
    assert sum(len(told(p)) + len(commands(p)) for p in GUIDES) > 100


def test_every_backticked_thing_is_of_a_known_kind(page):
    assert [t for t in told(page) if kind(t) is None] == []


def test_every_path_a_page_names_is_there(page):
    named = [t for t in told(page) if kind(t) == "path"]
    for line in commands(page):
        named += re.findall(
            r"(?<![\w./*-])(?:mtg-utils|tests|docs|src)/[\w./*<-]+", line
        )
    assert [t for t in named if missing_path(t)] == []


# invariant: they were true when this began to be asked
@pytest.mark.parametrize("doc", DEV_PAGES, ids=lambda p: p.name)
def test_every_path_a_developers_page_names_is_there(doc):
    named = [
        t
        for t in told(doc)
        if re.match(r"(mtg-utils|tests|docs|\.claude|\.github)/[^ ]*$", t)
    ]
    for line in commands(doc):
        named += re.findall(r"(?<![\w./*~-])(?:mtg-utils|tests|docs)/[\w./*<-]+", line)
    assert [t for t in named if t not in LOCAL and missing_path(t)] == []


def test_every_command_and_option_a_page_names_is_there(page):
    held, bad = scripts(), []
    for line in commands(page):
        words = shlex.split(re.sub(r"\s#\s.*", "", line), comments=False)
        at = next((i for i, w in enumerate(words) if w in held), None)
        if at is None:
            if "uv" in words and "pytest" not in words and "run" in words:
                bad.append(line)  # a script nobody declares
            continue
        said = source(words[at])
        asked = [w for w in words[at + 1 :] if w.startswith("--")]
        if words[at] in ("slice-kit", "proof-kit", "dev-guards"):
            asked += [w for w in words[at + 1 : at + 2] if w != "..."]
        bad += [f"{words[at]} {w}" for w in asked if f'"{w}"' not in said]
    assert bad == []


def test_an_option_said_alone_is_one_of_a_command_of_its_page(page):
    lines = [ln.split() for ln in commands(page)]
    ours = [source(w) for ln in lines for w in ln if w in scripts()]
    alone = [t.split()[0] for t in told(page) if kind(t) == "option"]
    bad = [
        t
        for t in alone
        if not any(t in ln for ln in lines) and not any(f'"{t}"' in s for s in ours)
    ]
    assert bad == []


@pytest.mark.skipif(not CORE.is_dir(), reason="the parser's core is not merged yet")
def test_every_name_of_the_parsers_core_is_there(page):
    tests = "\n".join(p.read_text() for p in (REPO / "tests/mtg-utils").glob("*.py"))
    bad = []
    for token in told(page):
        module, _, name = BARE.get(token, token).partition(".")
        if kind(token) == "name" and name not in bound(CORE / MODULES[module]):
            bad.append(token)
        if kind(token) == "test" and f"def {token}(" not in tests:
            bad.append(token)
        if kind(token) == "constant" and token not in tests:
            bad.append(token)
    assert bad == []


OUTSIDE = Path("~/mtg/tuner-work").expanduser()


@pytest.mark.skipif(not OUTSIDE.is_dir(), reason="not the working machine")
def test_every_path_outside_the_repo_is_there(page):
    engines = sorted((OUTSIDE / "engines").glob("phase-main-*"))
    where = {"$WORK": str(OUTSIDE / "cause-graph"), "$PHASE": str(engines[-1])}
    bad = []
    for said in re.findall(r"(?:\$WORK|\$PHASE|~)/[\w./-]+\*?", page.read_text()):
        front, _, rest = said.partition("/")
        path = Path(where.get(front, front), rest.rstrip(".")).expanduser()
        if not list(path.parent.glob(path.name)):
            bad.append(said)
    assert bad == []


@pytest.mark.parametrize("guide", GUIDES, ids=lambda p: p.parent.name)
def test_a_guide_is_short_and_kept_from_users(guide):
    """``npx skills add`` offers what it finds in ``.claude/skills`` to everybody who
    installs the deck skills; ``internal`` keeps a guide out."""
    text = guide.read_text()
    head = text.split("---\n")[1]
    assert f"name: {guide.parent.name}\n" in head
    assert "metadata:\n  internal: true\n" in head
    assert len(text.splitlines()) < LONGEST
    assert "/Users/" not in text


def test_an_agent_starts_with_guides_that_are_there():
    asked = {
        path.stem: re.findall(
            r"^  - ([\w-]+)$", path.read_text().split("---\n")[1], re.MULTILINE
        )
        for path in AGENTS
    }
    assert asked["parser-builder"] == ["parser-rules"]
    assert asked["method-checker"] == ["new-method"]
    names = {guide.parent.name for guide in GUIDES}
    assert {name for held in asked.values() for name in held} <= names


def test_other_agents_find_the_same_guides():
    link = REPO / ".agents/skills"
    assert link.is_symlink()
    assert link.resolve() == SKILLS
    listed = subprocess.run(
        ["git", "-C", str(REPO), "ls-files", "-s", ".agents", ".claude/skills"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert "120000" in listed
    assert all(str(g.relative_to(REPO)) in listed for g in GUIDES)
