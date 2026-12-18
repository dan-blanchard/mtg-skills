"""The slice's declaration: a small TOML file per slice, kept OUTSIDE the repo.

``slice-kit init <name> --base <commit> --outputs <dir>`` writes a commented skeleton to
``<dir>/slice.toml``. ``pre-review`` (hard finding b), ``tokens`` (the budgets) and
``merge-text`` (the amendment and the ADR index line) read it.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from mtg_utils._slice_kit.roots import KitError

ROLES = ("plan", "build", "review", "fix", "tool")
DEFAULT_BUDGETS = {"plan": 20, "build": 8, "review": 15, "fix": 8, "tool": 5}
KEYS = ("name", "base", "moves", "scored", "amendment", "adr_title", "budgets")

SKELETON = """\
# The slice's declaration (ADR-0074). Kept outside the repo, in the slice's outputs folder.
# pre-review, tokens and merge-text read it.

# The slice's name: the `SLICE:` of every agent's launch prompt.
name = "{name}"

# The commit the slice starts from.
base = "{base}"

# The families (and boards) the slice declares it moves in the played pool's census:
# "protection" (any board) or "protection/limited" (one board). EMPTY MEANS NONE: any
# family that moves and is not named here is a hard finding of pre-review.
moves = []

# True when the slice changes what the tuner reads, so a scoring run is needed.
scored = false

# The amendment's file (a new file under docs/adr/0070/) and the title of its line in
# the ADR's index. Empty for a slice with no amendment.
amendment = ""
adr_title = ""

# Token budgets per role, in millions of token-reads (the owner's decision 55).
[budgets]
plan = {plan}
build = {build}
review = {review}
fix = {fix}
tool = {tool}
"""


@dataclass(frozen=True)
class Declaration:
    name: str
    base: str
    moves: tuple[str, ...] = ()
    scored: bool = False
    amendment: str = ""
    adr_title: str = ""
    budgets: dict[str, float] = field(default_factory=lambda: dict(DEFAULT_BUDGETS))

    def declares(self, family: str, board: str) -> bool:
        """Does ``moves`` name this family (a name part, as ``--family`` takes it) on
        this board? An entry ``family`` covers every board, ``family/board`` one."""
        for entry in self.moves:
            fam, _, brd = entry.partition("/")
            if fam.lower() in family.lower() and (not brd or brd == board):
                return True
        return False


def load(path: str | Path) -> Declaration:
    p = Path(path).expanduser()
    try:
        raw = tomllib.loads(p.read_text())
    except OSError as exc:
        raise KitError(f"REFUSED: cannot read the declaration {p}: {exc}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise KitError(f"REFUSED: {p} is not valid TOML: {exc}") from exc
    unknown = sorted(set(raw) - set(KEYS))
    if unknown:
        raise KitError(
            f"REFUSED: {p} has unknown key(s) {unknown} (keys: {list(KEYS)})"
        )
    for key in ("name", "base"):
        if not isinstance(raw.get(key), str) or not raw[key]:
            raise KitError(f"REFUSED: {p} needs a non-empty string `{key}`")
    moves = raw.get("moves", [])
    if not isinstance(moves, list) or not all(isinstance(m, str) for m in moves):
        raise KitError(f"REFUSED: {p}: `moves` is a list of strings")
    blank = [m for m in moves if not m.partition("/")[0].strip()]
    if blank:
        raise KitError(
            f"REFUSED: {p}: `moves` entry {blank[0]!r} names no family (an empty entry would declare every family)"
        )
    if not isinstance(raw.get("scored", False), bool):
        raise KitError(f"REFUSED: {p}: `scored` is true or false")
    budgets: dict[str, float] = dict(DEFAULT_BUDGETS)
    given = raw.get("budgets", {})
    if not isinstance(given, dict) or set(given) - set(ROLES):
        raise KitError(f"REFUSED: {p}: [budgets] holds only {list(ROLES)}")
    for role, value in given.items():
        if isinstance(value, bool) or not isinstance(value, int | float) or value <= 0:
            raise KitError(f"REFUSED: {p}: budget {role} is a positive number")
        budgets[role] = value
    return Declaration(
        name=raw["name"],
        base=raw["base"],
        moves=tuple(moves),
        scored=raw.get("scored", False),
        amendment=str(raw.get("amendment", "")),
        adr_title=str(raw.get("adr_title", "")),
        budgets=budgets,
    )


def init(name: str, base: str, outputs: str | Path) -> Path:
    out = Path(outputs).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    path = out / "slice.toml"
    if path.exists():
        raise KitError(f"REFUSED: {path} exists: a declaration is written once")
    path.write_text(SKELETON.format(name=name, base=base, **DEFAULT_BUDGETS))
    return path
