"""The eight skills' pages name only what is there.

The same idea as ``test_guides_are_true.py``, whose readers this file uses, for the pages
users are served: each command is one the skill ships, each option one that command's own
click or argparse definition holds, each path, preset, format, step, heading and route is
there, and what a page says of a card's legality stands in the card snapshot. A backticked
thing of no known kind fails with its line. Nothing here runs a command or reads the card
data: the card snapshot and the sources are committed.
"""

from __future__ import annotations

import ast
import difflib
import json
import re
import shlex
import tomllib
from functools import cache
from pathlib import Path

import pytest
from test_guides_are_true import REPO, SRC, bound

from mtg_utils import theme_presets
from mtg_utils.cube_config import CUBE_FORMAT_CONFIGS
from mtg_utils.formats import FORMATS
from mtg_utils.testkit import test_card

SKILL_NAMES = re.findall(
    r"\S+",
    "cube-wizard deck-forge deck-strat deck-wizard "
    "lgs-search proxy-printer rules-lawyer twohg-guide",
)
PAGES = {name: REPO / name / "SKILL.md" for name in SKILL_NAMES}
ROUTES = SRC / "_deck_forge/app.py"
SNAPSHOT = REPO / "tests/fixtures/card_snapshot.json"

#: Programs a page may call that the repo does not ship.
SHELL = {
    *(
        "uv",
        "npm",
        "python3",
        "python",
        "curl",
        "cd",
        "cat",
        "jq",
        "awk",
        "grep",
        "head",
    ),
    "while",
}
#: Tools of the agent that reads the page, their parameters where no program of ours can
#: hold them, and built-ins said like a command.
TOOLS = {
    *("Read", "Write", "Edit", "Grep", "Agent", "AskUserQuestion", "WebSearch"),
    *("WebFetch", "Skill(rules-lawyer, ...)", "get_page_text", "read_network_requests"),
    "publish_files",
    # twohg-guide: the Artifact and publish_files tools' parameters
    *("file_path", "root", "files", "description", "url", "slug", "as"),
}
#: Words that name nothing the repo holds: the whole closed list, each with why.
WORDS = {
    "NM/NR/NU/NC",  # deck-wizard: the shape of its compact wildcard count
    "Nx",  # lgs-search: the count in front of a list's line, any number
    "_PCT",  # lgs-search: the tail of a second constant, said after the first
    "card_stats_limited_by_set_v2",  # twohg-guide: a query of Untapped's service
    "claude-artifacts",  # twohg-guide: a server of the agent's, not of ours
    "cubeJSON",  # cube-wizard: CubeCobra's name for one of its exports
    "run_in_background",  # deck-forge: an option of the agent's own tools
    "run_in_background=True",  # lgs-search: the same option, with its value
}
#: File names a tool or an agent writes into the user's working directory or caches.
SCRATCH = re.findall(
    r"\S+",
    """
    deck.json deck.hydrated.json new-deck.json new-deck.hydrated.json cube.json
    cube-hydrated.json cuts.json adds.json sideboard-cuts.json sideboard-adds.json
    candidates.json collection.json collection-csv.json combo-search.json tune.json
    proposal-check.json audit-claims.json pet-cards.json cube-cuts.json
    cube-adds.json cube-themes.json cube-candidates.json names.json combo-pieces.json
    fit-candidates.json foo.json scan.json stats.json premium-sealed.json
    premium-draft.json wildcards.json files.json lgs-cart-allocation.json loc_en.json
    cards.json my-deck.json affinity.json input.txt cards.pdf tokens.pdf
    cube-cards.pdf index.html absolute-path-to-STRATEGY-GUIDE.md STRATEGY-GUIDE.md
    comprehensive-rules-YYYYMMDD.txt
    """,
)
#: Where a user's machine keeps files: the first part of a path that is not in the repo.
PLACES = (
    "<",
    "$",
    "~/",
    "/path/to",
    "chrome://",
    "http",
    "local/",
    "attributed/",
    "crates/",
)
#: Folders of ``$MTG_SKILLS_CACHE_DIR`` a page may name, each found in the source.
CACHES = {"attributed-art", "ascii-art-fetcher", "scryfall"}

#: A word said like a command or a preset: ``deck-tune``, ``card-search``.
HYPHENATED = r"[a-z]+(-[a-z0-9]+)+"

#: A fenced block with its language; the guides' pattern knows bare fences alone.
FENCE = re.compile(
    r"^[ \t]*```([\w-]*)\n(.*?)^[ \t]*```[ \t]*$", re.MULTILINE | re.DOTALL
)
HEADING = re.compile(r"^#{2,6} +(.+)$", re.MULTILINE)
STEP = re.compile(
    r"\b(Step|Phase)s?[ -](\d+[a-g]?(?:(?:\s*(?:to|and|or|[-–/,])\s*)\d+[a-g]?)*)"
)
#: A method may stand before the backticks of its path: GET `/api/snapshot`.
ROUTE = re.compile(
    r"(GET|POST|PUT|DELETE)?[\s`]*(?:https?://[\w.:]+)?(/api/[\w\-/{}<>]+)"
)
SEE = re.compile(
    r"(?:\b[Ss]ee|\blisted under|\bunder) (?:the )?\*{0,2}"
    r"([A-Z][\w'-]*(?: (?:[A-Z&\d][\w'-]*|>(?: [`A-Z][\w`-]*)+|the|of))+)"
)


def near(word: str, held: object) -> str:
    """What to write instead: the held names closest to the one said."""
    found = difflib.get_close_matches(word, list(held), 3, 0.4)
    return f"; write {' or '.join(found)}" if found else ""


# --- readers ------------------------------------------------------------------


def lines(page: Path) -> list[tuple[int, str]]:
    """The lines outside the fenced blocks, numbered."""
    text = FENCE.sub(lambda m: "\n" * m[0].count("\n"), page.read_text())
    return list(enumerate(text.split("\n"), 1))


def told(page: Path) -> list[tuple[int, str]]:
    """What stands in backticks outside the fenced blocks, with its line."""
    return [(n, t) for n, ln in lines(page) for t in re.findall(r"`([^`\n]+)`", ln)]


def fenced(page: Path) -> list[tuple[int, str, str]]:
    """``(line, language, command)`` of every fenced block, continuations joined."""
    text, out = page.read_text(), []
    for found in FENCE.finditer(text):
        start = text[: found.start()].count("\n") + 2
        held, first = "", None
        for i, line in enumerate(found[2].split("\n")):
            first = start + i if first is None else first
            held += line.strip().removesuffix("\\")
            if not line.rstrip().endswith("\\"):
                if held and not held.startswith("#"):
                    out.append((first, found[1], held))
                held, first = "", None
    return out


@cache
def shipped(skill: str) -> dict[str, str]:
    held = tomllib.loads((REPO / skill / "pyproject.toml").read_text())
    return held["project"]["scripts"]


@cache
def every_script() -> frozenset[str]:
    return frozenset(
        name for skill in [*SKILL_NAMES, "mtg-utils"] for name in shipped(skill)
    )


def module_file(dotted: str) -> Path:
    home = SRC / dotted.removeprefix("mtg_utils.").replace(".", "/")
    return (
        home.with_suffix(".py")
        if home.with_suffix(".py").is_file()
        else (home / "__init__.py")
    )


@cache
def tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text())


def strings(node: ast.AST) -> set[str]:
    return {
        n.value
        for n in ast.walk(node)
        if isinstance(n, ast.Constant) and isinstance(n.value, str)
    }


def flags(node: ast.AST) -> set[str]:
    """The options a decorator or ``add_argument`` call declares."""
    said = [a for a in getattr(node, "args", []) if isinstance(a, ast.Constant)]
    return {
        part.split(" ")[0]
        for a in said
        if str(a.value).startswith("-")
        for part in str(a.value).split("/")
        if part.startswith("-")
    }


@cache
def options(skill: str, script: str) -> frozenset[str]:
    """What the command's own definition declares, its subcommands' options included."""
    dotted, _, entry = shipped(skill)[script].partition(":")
    path = module_file(dotted)
    found, todo = {"--help"}, [entry]
    functions = {n.name: n for n in tree(path).body if isinstance(n, ast.FunctionDef)}
    helpers = functions | {
        n.name: n
        for n in tree(SRC / "deck_cli.py").body
        if isinstance(n, ast.FunctionDef)
    }
    while todo:
        name = todo.pop()
        for mark in functions[name].decorator_list:
            call = mark.func if isinstance(mark, ast.Call) else mark
            if isinstance(call, ast.Name | ast.Attribute):
                said = getattr(call, "id", None) or call.attr
                if said == "option":
                    found |= flags(mark)
                elif said in helpers:
                    found |= {
                        s
                        for s in strings(helpers[said])
                        if re.fullmatch(r"--[\w-]+", s)
                    }
        todo += [
            f.name
            for f in functions.values()
            for d in f.decorator_list
            if f"{name}.command(" in ast.unparse(d)
            or f"{name}.group(" in ast.unparse(d)
        ]
    for node in ast.walk(tree(path)):
        if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == (
            "add_argument"
        ):
            found |= flags(node)
    return frozenset(found)


#: A docstring or a comment (skipped), a one-line string literal, or a word of the code.
LEXEME = re.compile(
    r'"""(?s:.*?)"""|#[^\n]*|"((?:\\.|[^"\\\n])*)"|'
    r"'((?:\\.|[^'\\\n])*)'|([A-Za-z_]\w*)"
)


@cache
def sources() -> tuple[str, ...]:
    return tuple(path.read_text() for path in SRC.rglob("*.py"))


@cache
def vocabulary() -> frozenset[str]:
    """Every identifier and every string the code holds: the fields it writes and reads."""
    out: set[str] = set()
    for text in sources():
        for double, single, word in LEXEME.findall(text):
            out.add(word or double or single)
    for said in [v for v in out if "_" in v]:
        out.update(re.findall(r"\b[A-Z]+(?:_[A-Z]+)+\b", said))
    for path in (REPO / "deck-forge/frontend/src").rglob("*"):
        if path.suffix in (".svelte", ".ts", ".js"):
            out |= set(re.findall(r"[A-Za-z_]\w+", path.read_text()))
    return frozenset(out)


@cache
def choices() -> frozenset[str]:
    """The values a ``click.Choice`` of the code offers."""
    out: set[str] = set()
    for text in sources():
        for said in re.findall(r"\bChoice\(\s*([^)]*)", text):
            if said.startswith(("[", "(")):
                out |= set(re.findall(r'"([^"]+)"', said))
            elif name := re.match(r"(?:list\()?([A-Z_]+)", said):
                for other in sources():
                    for held in re.findall(
                        rf"(?m)^{name[1]}\b[^=\n]*= *[\[(]([^\])]*)", other
                    ):
                        out |= set(re.findall(r'"([^"]+)"', held))
    return frozenset(out)


@cache
def routes() -> frozenset[tuple[str, str]]:
    found = re.findall(r"@app\.(\w+)\(\"(/api/[^\"]*)\"", ROUTES.read_text())
    return frozenset((method.upper(), _bare(path)) for method, path in found)


def _bare(path: str) -> str:
    return re.sub(r"\{[^}]*\}|<[^>]*>", "{}", path.rstrip("/"))


def formats_known() -> set[str]:
    return (
        set(FORMATS)
        | set(CUBE_FORMAT_CONFIGS)
        | {f.legality_key for f in FORMATS.values() if f.legality_key}
    )


#: A command of another skill that a page may send the reader to, where its section
#: names that skill: the whole closed list.
LENT = {
    "cube-wizard": {"proxy-print": "proxy-printer", "fetch-art": "proxy-printer"},
    "deck-wizard": {"proxy-print": "proxy-printer", "fetch-art": "proxy-printer"},
    "deck-forge": {"lgs-search": "lgs-search"},
    "deck-strat": {"price-check": "deck-wizard"},
    "rules-lawyer": {"cut-check": "deck-wizard", "legality-audit": "deck-wizard"},
}


def section(page: Path, at: int) -> str:
    """The page from the heading above line *at* to the next one."""
    text = page.read_text().split("\n")
    heads = [i for i, ln in enumerate(text) if re.match(r"#{2,6} ", ln)]
    start = max([i for i in heads if i < at], default=0)
    return "\n".join(text[start : min([i for i in heads if i >= at], default=None)])


def lent(skill: str, at: int) -> dict[str, str]:
    """The commands of other skills a line may name, with the skill that ships each."""
    near = section(PAGES[skill], at)
    return {c: owner for c, owner in LENT.get(skill, {}).items() if owner in near}


# --- kinds --------------------------------------------------------------------


def names(token: str) -> bool:
    """A dotted name its module binds, or one every part of which the code says."""
    parts = token.removeprefix("mtg_utils.").split(".")
    for at in range(len(parts) - 1, 0, -1):
        home = module_file(".".join(parts[:at]))
        if not home.is_file() and at == 1:
            found = list(SRC.rglob(f"{parts[0]}.py"))
            home = found[0] if len(found) == 1 else home
        if home.is_file():
            return ".".join(parts[at:]) in bound(home)
    return not token.startswith("mtg_utils.") and all(p in vocabulary() for p in parts)


def kind(token: str) -> str | None:
    """What a backticked thing of a skill's page is; None is a choice to make."""
    first = token.split(maxsplit=1)[0]
    if token in WORDS:
        return "word"
    if token in TOOLS or token.split("(", maxsplit=1)[0] in TOOLS:
        return "tool"
    if token.startswith("!"):
        return "command"
    if first.startswith("/") and first[1:] in SKILL_NAMES:
        return "skill"
    if ROUTE.match(token):
        return "route"
    if first.endswith("-") and first[:-1] in every_script():
        return "text"  # the front of a file name
    if "|" in token and all(p in vocabulary() for p in token.split("|")):
        return "name"  # the choices of an option
    if first in SHELL or first in every_script() or first == "login":
        return "command"
    if token.startswith("--"):
        return "option"
    if token in SKILL_NAMES:
        return "skill"
    if re.fullmatch(
        r"(\{[^}]*\}[,\s]*)+.*|[\d.+±\- ]+|\d+-series|(\d+[MRUC]/?)+|\[.*\]|\(.*\)|\"[^\"]*\"",
        token,
    ):
        return "text"  # a mana cost, a number, a bracketed or a quoted example
    if token in theme_presets.PRESETS or token in formats_known() | choices():
        return "registry"
    if re.fullmatch(r"\{[\w:\"\[\], |.]+\}", token):
        keys = re.findall(r"[A-Za-z_]\w+", token)
        return "name" if all(k in vocabulary() for k in keys) else None
    if re.fullmatch(r"[\w-]+(\.[\w-]+)*\.(com|gg|org|net)", token):
        return "host" if any(token in v for v in vocabulary()) else None
    if looks_like_path(token):
        return "path"
    if re.fullmatch(HYPHENATED, token):
        return None  # said like a preset or a command: it must be one
    if token.lstrip(".") in vocabulary() or re.sub(
        r"(\[\]|:|=.*|\(\)|\+)$", "", token
    ) in (vocabulary()):
        return "name"
    if re.fullmatch(r"[\w.]+\.\w+(\(.*\))?", token) and names(
        token.split("(", maxsplit=1)[0]
    ):
        return "name"
    return "phrase" if phrase(token) else None


def phrase(token: str) -> bool:
    """A line of output, an expression or a pattern a page quotes: its every word of
    four letters or more with an underscore is one the code says. A hyphenated first
    word of several is a command, and ``kind`` has taken the real ones."""
    if re.match(rf"{HYPHENATED} ", token) or not re.search(
        r"[ =<>():{}\\\[\]\"]", token
    ):
        return False
    return all(w in vocabulary() for w in re.findall(r"\b[a-z]+(?:_[a-z]+)+\b", token))


def looks_like_path(token: str) -> bool:
    return (
        " " not in token
        and "=" not in token
        and (
            "/" in token
            or token.startswith(("$", "~"))
            or token.endswith((".py", ".md", ".json", ".toml", ".txt", ".pdf", ".html"))
        )
    )


def missing_path(token: str, skill: str) -> bool:
    """Whether a named path is neither in the repo nor a place of a user's machine."""
    if token.startswith(PLACES):
        cache_of = re.match(
            r"(?:\$MTG_SKILLS_CACHE_DIR|~/\.cache/mtg-skills)/([\w-]+)", token
        )
        if cache_of:
            return cache_of[1] not in CACHES
        inner = re.match(r"<(?:wd|working-dir|scratch)>/(?:publish/)?(.+)", token)
        if inner is None:
            return False
        token = inner[1]
    if token in SCRATCH or token.startswith("data/<"):
        return False
    if token.startswith("mtg_utils"):
        path, _, attr = token.partition(":")
        if path.startswith("mtg_utils/"):
            return missing_path(f"mtg-utils/src/{path}", skill) or (
                bool(attr) and attr not in bound(REPO / "mtg-utils/src" / path)
            )
        return not names(path)
    if adr := re.fullmatch(r"docs/adr/(\d{4})", token):
        return not list((REPO / "docs/adr").glob(f"{adr[1]}-*.md"))
    if re.search(r"[<*{(]", token):
        token = re.split(r"[<*{(]", token)[0].rpartition("/")[0]
        if not token:
            return False
    roots = (REPO, REPO / skill, REPO / "mtg-utils", SRC, SRC / "data")
    if any((root / token).exists() for root in roots):
        return False
    if not re.search(r"\w\.(py|md|json|toml|txt|pdf|html)$", token):
        if token.startswith("/"):  # the end of a URL the code builds
            return not any(token in v for v in vocabulary())
        return token not in vocabulary()  # an extension or a folder's suffix
    return "/" in token or not any(SRC.rglob(token))


# --- the checks ---------------------------------------------------------------


@pytest.fixture(params=SKILL_NAMES)
def skill(request) -> str:
    return request.param


def test_there_are_skills_to_check():
    assert all(page.is_file() for page in PAGES.values())
    assert sum(len(told(p)) + len(fenced(p)) for p in PAGES.values()) > 1000
    print(f"closed lists: {len(WORDS)} plain words, {len(TOOLS)} tools")
    assert len(WORDS) + len(TOOLS) < 70


def test_every_backticked_thing_of_a_skill_is_of_a_known_kind(skill):
    bad = [
        f"{skill}/SKILL.md:{n}: `{t}` is no command, preset, format, field or path: "
        "use the name the code holds, or add it to WORDS"
        for n, t in told(PAGES[skill])
        if kind(t) is None
    ]
    assert bad == []


def test_every_path_a_skill_names_is_there(skill):
    named = [(n, t) for n, t in told(PAGES[skill]) if kind(t) == "path"]
    for n, _, line in fenced(PAGES[skill]):
        named += [
            (n, t)
            for t in re.findall(
                r"(?<![\w./*<-])(?:mtg-utils|tests|docs|src)/[\w./*<-]+", line
            )
        ]
    bad = [
        f"{skill}/SKILL.md:{n}: the link {t} leads nowhere: name a file of the repo"
        for n, line in lines(PAGES[skill])
        for t in re.findall(r"\]\((?!http|#)([^)#]+)", line)
        if not (REPO / skill / t).exists()
    ]
    bad += [
        f"{skill}/SKILL.md:{n}: {t} is not there: name the file as it is in the repo, "
        "or add a file a tool writes to SCRATCH"
        for n, t in named
        if missing_path(t, skill)
    ]
    assert bad == []


def commands(skill: str) -> list[tuple[int, str, bool]]:
    """``(line, command, from a shell block)`` of a page."""
    out = [
        (n, line, lang in ("bash", "sh"))
        for n, lang, line in fenced(PAGES[skill])
        if lang not in ("json", "js")
    ]
    spans = [(n, t, False) for n, t in told(PAGES[skill])]
    return out + [s for s in spans if kind(s[1]) == "command"]


def words_of(line: str) -> list[str]:
    line = re.sub(r"(^|\s)#\s.*", "", line).replace("\\|", "|")
    try:
        return shlex.split(line)
    except ValueError:
        return line.split()


def segments(words: list[str]) -> list[list[str]]:
    out: list[list[str]] = [[]]
    depth = 0
    for word in words:
        if word in ("&&", "||", ";", "|", "&", "→", "\\→") and depth == 0:
            out.append([])
            continue
        depth += word.count("[") - word.count("]")
        out[-1].append(word)
    return out


def refused_here(skill: str, at: int) -> bool:
    """A command a page lists under **Don't apply**, to say it is not to be used."""
    near = section(PAGES[skill], at).split("\n")
    line = PAGES[skill].read_text().split("\n")[at - 1]
    return line in near[next((i for i, x in enumerate(near) if "**Don't" in x), 999) :]


def test_every_command_and_option_a_skill_names_is_there(skill):
    bad = []
    for n, line, shell in commands(skill):
        for words in segments(words_of(line.lstrip("! "))):
            at = next((i for i, w in enumerate(words) if w in every_script()), None)
            if at is None:
                head = words[0] if words else ""
                quiet = head.startswith(("-", "<", "[", "'", '"', "do"))
                # a hyphenated first word is a command in any fence
                named = re.fullmatch(HYPHENATED, head)
                if (shell or named) and head and not quiet and head not in SHELL:
                    bad.append(
                        f"{n}: {head} is no command this skill ships; a program the "
                        "repo does not ship: add it to SHELL"
                    )
                continue
            script = words[at]
            owner = skill if script in shipped(skill) else lent(skill, n).get(script)
            if owner is None and refused_here(skill, n):
                continue
            if owner is None:
                bad.append(
                    f"{n}: {skill} ships no {script}: name one of its own, or the "
                    "skill that ships it, in this section"
                )
                continue
            for word in words[at + 1 :]:
                flag = word.strip("[]().,:…").split("=")[0]
                said = re.fullmatch(r"-{1,2}[a-zA-Z][\w-]*", flag)
                if said and flag not in options(owner, script):
                    bad.append(
                        f"{n}: {script} has no {flag}; it has "
                        f"{' '.join(sorted(options(owner, script)))}"
                    )
    assert [f"{skill}/SKILL.md:{b}" for b in bad] == []


def test_an_option_said_alone_is_one_of_a_command_of_its_skill(skill):
    bad = []
    for n, t in told(PAGES[skill]):
        if kind(t) != "option":
            continue
        flag = t.split()[0].split("=")[0]
        here = dict.fromkeys(shipped(skill), skill) | lent(skill, n)
        if not any(flag in options(owner, s) for s, owner in here.items()):
            bad.append(f"{skill}/SKILL.md:{n}: no command of {skill} has {flag}")
    assert bad == []


def test_every_preset_format_and_mode_a_skill_says_is_held(skill):
    """A value behind ``--preset``, ``--format`` and their kin, and a name said as a
    preset in the sentence, is one the registry holds."""
    said = [
        (n, m)
        for n, ln, _ in commands(skill)
        for m in re.findall(
            r"--(format|cube-format|preset(?![ =]<)|archetype-group)[ =](<?[\w\-|,=]+)",
            ln,
        )
    ]
    said += [
        (n, ("preset", t))
        for n, ln in lines(PAGES[skill])
        for t in re.findall(r"`([a-z][\w-]*)` presets?\b|\bpreset `([a-z][\w-]*)`", ln)
        for t in t
        if t
    ]
    bad = []
    for n, (what, value) in said:
        if value.startswith("<") and "|" not in value:
            continue  # a placeholder
        if what == "preset":
            bad += [
                f"{n}: no preset {v}{near(v, theme_presets.PRESETS)}"
                for v in [value]
                if v not in theme_presets.PRESETS
            ]
        elif what == "archetype-group":
            group = value.partition("=")[2]
            bad += [
                f"{n}: no preset {v}{near(v, theme_presets.PRESETS)}"
                for v in group.split(",")
                if v and not v.isupper() and v not in theme_presets.PRESETS
            ]
        elif skill != "cube-wizard" or what == "cube-format":
            held = CUBE_FORMAT_CONFIGS if what == "cube-format" else formats_known()
            bad += [
                f"{n}: no format {v}; one of {' '.join(sorted(held))}"
                for v in value.removeprefix("<").split("|")
                if v and v.islower() and v not in held and v not in ("fmt", "csv")
            ]
    assert [f"{skill}/SKILL.md:{b}" for b in bad] == []


def headings(skill: str) -> list[str]:
    return [h.replace("`", "") for h in HEADING.findall(PAGES[skill].read_text())]


def numbered(skill: str) -> set[str]:
    """``Step 6``, ``Step 6a``, ``Phase 2``: the numbers the page's headings give."""
    out = set()
    for heading in headings(skill):
        if found := re.match(r"(Step|Phase) (\d+[a-g]?)\b", heading):
            out.add(f"{found[1]} {found[2]}")
        if found := re.match(r"(\d+[a-g])[.:]", heading):
            out.add(f"Step {found[1]}")
    return out


def test_every_step_and_phase_a_skill_refers_to_is_there(skill):
    bad = []
    for n, line in lines(PAGES[skill]):
        for found in STEP.finditer(line):
            front = line[: found.start()]
            said = re.findall(
                rf"\b({'|'.join(SKILL_NAMES)})\b[`)]*(?:'s| —? ?its)? $", front
            )
            owner = said[-1] if said else skill
            for number in re.findall(r"\d+[a-g]?", found[2]):
                if f"{found[1]} {number}" not in numbered(owner):
                    bad.append(
                        f"{skill}/SKILL.md:{n}: {owner} has no {found[1]} {number}; it "
                        f"has {' '.join(sorted(numbered(owner)))}; another skill's is "
                        f"written with its name: deck-wizard's {found[1]} 9"
                    )
    assert bad == []


def test_a_step_said_with_its_title_is_the_step_of_that_title(skill):
    """``Step 6f (Sideboard Evaluation)`` and the progress list's ``Step 7: Pre-Grill``:
    the heading of that number holds the title's first word."""
    by_number = {}
    for heading in headings(skill):
        if found := re.match(r"(Step|Phase) (\d+[a-g]?)[.:—] *(.+)", heading):
            by_number[f"{found[1]} {found[2]}"] = found[3]
        elif found := re.match(r"(\d+[a-g])[.:] *(.+)", heading):
            by_number[f"Step {found[1]}"] = found[2]
    bad = []
    for n, line in lines(PAGES[skill]):
        for found in re.finditer(
            r"\b((?:Step|Phase) \d+[a-g]?)(?: \(|: )([A-Z][\w-]+)", line
        ):
            title = by_number.get(found[1])
            if not line.startswith(("#", "**")) and title and found[2] not in title:
                bad.append(f"{skill}/SKILL.md:{n}: {found[1]} is {title!r}")
    assert bad == []


def test_every_heading_a_skill_sends_the_reader_to_is_there(skill):
    held = [h.lower() for h in headings(skill)]
    bad = []
    for n, line in lines(PAGES[skill]):
        for said in SEE.findall(line):
            for piece in said.replace("`", "").split(" > "):
                part = re.sub(r"\s+(table|section|of|the)$", "", piece).lower()
                if re.match(r"(step|phase|cr)\b", part):
                    continue
                if not any(part in h or h in part for h in held):
                    bad.append(
                        f"{skill}/SKILL.md:{n}: no heading says {part!r}{near(part, held)}"
                    )
    assert bad == []


def sent(line: str) -> str | None:
    """The method a line of code sends where no method word stands before the path;
    ``curl`` with neither ``-X`` nor a body is a GET."""
    if re.search(r"requests\.post|-X POST", line):
        return "POST"
    if "requests.get" in line:
        return "GET"
    if not re.search(r"\bcurl\b", line):
        return None
    body = re.search(r" (?:-d|-F|--data[\w-]*|--form|--json)\b", line)
    return "POST" if body else "GET"


def test_every_route_the_hubs_page_names_is_one_of_the_hub():
    skill = "deck-forge"
    held = {path for _, path in routes()}
    bad = []
    for n, line in enumerate(PAGES[skill].read_text().split("\n"), 1):
        for found in ROUTE.finditer(line):
            method, path = found[1], _bare(found[2])
            method = method or sent(line)
            if path not in held:
                hint = near(path, held)
                bad.append(f"{skill}/SKILL.md:{n}: no route {path}{hint}")
            elif method and (method, path) not in routes():
                said = sorted(m for m, p in routes() if p == path)
                bad.append(f"{skill}/SKILL.md:{n}: {path} is {said}, not {method}")
    assert bad == []


# --- what a page says of a format ---------------------------------------------


#: What a page says of named cards: the words it says it in, and the legality each card
#: has in the snapshot. A sentence with "banned" or "restricted" in it that names a card
#: stands here, so a new claim is a choice.
CLAIMS = [
    (
        "deck-wizard",
        "bans (Mana Drain, Demonic Tutor, Fierce Guardianship, Ancient Tomb, Chrome Mox",
        {
            "competitivebrawl": {
                "legal": [
                    "Mana Drain",
                    "Demonic Tutor",
                    "Fierce Guardianship",
                    "Ancient Tomb",
                    "Chrome Mox",
                ]
            }
        },
    ),
    (
        "deck-wizard",
        "cards legal in the 99 that can't lead a deck — Oko, Ragavan, Nadu",
        {
            "competitivebrawl": {
                "restricted": [
                    "Oko, Thief of Crowns",
                    "Ragavan, Nimble Pilferer",
                    "Nadu, Winged Wisdom",
                ]
            }
        },
    ),
    (
        "deck-wizard",
        "(paper Nadu is banned as a commander under `competitivebrawl`; Harald",
        {
            "competitivebrawl": {
                "restricted": ["Nadu, Winged Wisdom"],
                "legal": ["Harald, King of Skemfar"],
            }
        },
    ),
    (
        "deck-wizard",
        "Auto-include in Commander/EDH on paper. Not legal in Brawl or Historic Brawl",
        {
            "standardbrawl": {"not_legal": ["Sol Ring"]},
            "brawl": {"not_legal": ["Sol Ring"]},
        },
    ),
    (
        "deck-wizard",
        (
            "Sol Ring, Skullclamp and Hour of Reckoning aren't on Arena at all "
            "(`not_legal`), and Mana Drain, Fierce Guardianship and Chrome Mox are "
            "`banned`, while Triumph of the Hordes is legal"
        ),
        {
            "brawl": {
                "not_legal": ["Sol Ring", "Skullclamp", "Hour of Reckoning"],
                "banned": ["Mana Drain", "Fierce Guardianship", "Chrome Mox"],
                "legal": ["Triumph of the Hordes"],
            }
        },
    ),
    (
        "deck-wizard",
        (
            "Pioneer and Historic ban Polluted Delta and Windswept Heath; Timeless "
            "allows them, and Misty Rainforest and Verdant Catacombs too"
        ),
        {
            "pioneer": {"banned": ["Polluted Delta", "Windswept Heath"]},
            "historic": {"banned": ["Polluted Delta", "Windswept Heath"]},
            "timeless": {
                "legal": [
                    "Polluted Delta",
                    "Windswept Heath",
                    "Misty Rainforest",
                    "Verdant Catacombs",
                ]
            },
        },
    ),
    (
        "deck-wizard",
        "| timeless |",
        {"timeless": {"restricted": ["Demonic Tutor", "Necropotence"]}},
    ),
]


@cache
def legalities() -> dict[str, dict[str, str]]:
    held = json.loads(SNAPSHOT.read_text())["cards"]
    return {name: card["scryfall"].get("legalities", {}) for name, card in held.items()}


@pytest.mark.parametrize("claim", CLAIMS, ids=lambda c: f"{c[0]}:{c[1][:24]}")
def test_what_a_skill_says_of_a_cards_legality_is_so(claim):
    owner, words, facts = claim
    test_card("Harald, King of Skemfar")  # named only by a claim: in the snapshot
    assert words in PAGES[owner].read_text(), (
        f"{owner}: say {words!r} or drop the claim"
    )
    wrong = [
        f"{card} is {legalities()[card].get(key)} in {key}, not {status}"
        for key, by in facts.items()
        for status, cards in by.items()
        for card in cards
        if legalities()[card].get(key, "not_legal") != status
    ]
    assert wrong == []


def test_no_skill_says_a_card_is_banned_outside_the_claims(skill):
    """A sentence on banned or restricted cards that names a card must be a claim."""
    said = [c[1] for c in CLAIMS if c[0] == skill]
    text = PAGES[skill].read_text()
    named = [n for n in legalities() if " " in n or n in ("Skullclamp", "Necropotence")]
    bad = []
    for n, line in lines(PAGES[skill]):
        if not re.search(r"\b(banned|bans|restricted|not legal|legal in)\b", line):
            continue
        cards = [c for c in named if re.search(rf"\b{re.escape(c)}\b", line)]
        if cards and not any(w in text and w.split("\n")[0] in line for w in said):
            bad.append(f"{skill}/SKILL.md:{n}: add to CLAIMS: {cards}")
    assert bad == []


def test_the_formats_table_of_deck_wizards_page_is_the_codes():
    """Each format's row says its deck size, sideboard and legality key, and where the
    page says which key is which Brawl's, it says the code's."""
    text = PAGES["deck-wizard"].read_text()
    rows = re.findall(
        r"^\| (\w+) \| (\d+)[^|\n]*\|[^|\n]*\| ([^|\n]+?) \|[^|\n]*\| ([^|\n]+?) \|",
        text,
        re.MULTILINE,
    )
    cap = {0: "No", None: "the unused pool"}
    assert {row: tuple(said) for row, *said in rows} == {
        f.name: (
            str(f.deck_size),
            cap.get(f.sideboard_size, str(f.sideboard_size)),
            f.legality_key or "pool containment",
        )
        for f in FORMATS.values()
    }
    keys = {f.label: f.legality_key for f in FORMATS.values()}
    explained = re.findall(
        r"`(\w+)` for (Historic Brawl|Competitive Brawl|Brawl)\b", text
    )
    assert {"Brawl", "Historic Brawl"} <= {name for _, name in explained}
    assert [(key, name) for key, name in explained if keys[name] != key] == []


def test_a_restricted_list_is_said_where_there_is_one():
    """The formats table in ``AGENTS.md`` and in deck-wizard's page: a format whose
    cards a restricted list holds says one copy, and each table says of the two that
    have one."""
    held = legalities()
    have = {
        key: any(card.get(key) == "restricted" for card in held.values())
        for key in ("vintage", "timeless", "modern", "legacy", "pioneer", "historic")
    }
    assert have["vintage"]
    assert have["timeless"]
    for name in ("AGENTS.md", "deck-wizard/SKILL.md"):
        rows = re.findall(
            r"^\| (\w+) \| \d+ \| ((?:4|1 \(|none)[^|]*?) \|",
            (REPO / name).read_text(),
            re.MULTILINE,
        )
        said = {row: "restricted=1" in copies for row, copies in rows}
        assert {f: said[f] for f in have} == have, name


# --- the checks on made-up pages ----------------------------------------------


def refusal(monkeypatch, tmp_path, skill: str, text: str, check) -> str:
    """What *check* says of *skill* when its page reads *text*."""
    page = tmp_path / "SKILL.md"
    page.write_text(text)
    monkeypatch.setitem(PAGES, skill, page)
    with pytest.raises(AssertionError) as caught:
        check(skill)
    return str(caught.value)


def test_a_command_that_is_gone_is_refused_with_its_arguments(monkeypatch, tmp_path):
    said = refusal(
        monkeypatch,
        tmp_path,
        "deck-forge",
        "Run `commander-search --is-commander x`.\n",
        test_every_backticked_thing_of_a_skill_is_of_a_known_kind,
    )
    assert "commander-search" in said


def test_a_command_that_is_gone_is_refused_in_a_fence_with_no_language(
    monkeypatch, tmp_path
):
    said = refusal(
        monkeypatch,
        tmp_path,
        "deck-wizard",
        "```\nformat-audit deck.json\n```\n",
        test_every_command_and_option_a_skill_names_is_there,
    )
    assert "format-audit is no command" in said


# invariant: holds this file's own check on a made-up page; no code of ours moves it.
def test_a_claim_beside_a_claim_is_still_to_be_listed(monkeypatch, tmp_path):
    said = refusal(
        monkeypatch,
        tmp_path,
        "deck-wizard",
        next(c[1] for c in CLAIMS if c[1].startswith("Sol Ring"))
        + "\nSol Ring is legal in Historic Brawl.\n",
        test_no_skill_says_a_card_is_banned_outside_the_claims,
    )
    assert "SKILL.md:2: add to CLAIMS" in said


# invariant: holds this file's own check on a made-up page; no code of ours moves it.
@pytest.mark.parametrize(
    "line",
    [
        "Recommend with POST `/api/snapshot`.",
        "curl -fsS http://127.0.0.1:8765/api/agent/heartbeat",
    ],
    ids=["before the backticks", "curl without -X POST"],
)
def test_a_route_sent_by_the_wrong_method_is_refused(monkeypatch, tmp_path, line):
    said = refusal(
        monkeypatch,
        tmp_path,
        "deck-forge",
        line + "\n",
        lambda _: test_every_route_the_hubs_page_names_is_one_of_the_hub(),
    )
    assert "/api/" in said
    assert ", not " in said


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("| Arena | standardbrawl |", "| Arena | brawl |"),
        ("| pioneer | 60 | 4 | 15 |", "| pioneer | 60 | 4 | No |"),
        ("| brawl | 60 |", "| brawl | 100 |"),
        ("`brawl` for Historic Brawl", "`standardbrawl` for Historic Brawl"),
    ],
    ids=["key", "sideboard", "size", "key explained"],
)
def test_a_wrong_formats_table_is_refused(monkeypatch, tmp_path, old, new):
    text = PAGES["deck-wizard"].read_text()
    assert old in text
    refusal(
        monkeypatch,
        tmp_path,
        "deck-wizard",
        text.replace(old, new),
        lambda _: test_the_formats_table_of_deck_wizards_page_is_the_codes(),
    )
