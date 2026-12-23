"""The guards' memory: one SQLite file outside the repo, shared by every hook call."""

from __future__ import annotations

import os
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Self

FOLDER_VAR = "MTG_SKILLS_GUARDS_DIR"
BUSY_SECONDS = 3.0

SCHEMA = """
create table if not exists sessions(id text primary key, since real);
create table if not exists agents(id text primary key, session text, kind text,
  name text, tree text, started real, seen real, stopped real);
create table if not exists lookups(session text, agent text, at real, tool text,
  text text);
create table if not exists checks(kind text, head text, base text, code integer,
  clean integer, at real, session text);
create table if not exists verdicts(head text, verdict text, path text, agent text,
  kind text, at real);
create table if not exists refusals(n integer primary key, at real, guard text,
  session text, agent text, step text, why text);
create table if not exists passes(n integer primary key, at real, agent text, why text,
  used real);
"""


def folder() -> Path:
    """``$MTG_SKILLS_GUARDS_DIR``, else ``~/mtg-skills-work/guards``."""
    named = os.environ.get(FOLDER_VAR)
    return Path(named) if named else Path.home() / "mtg-skills-work" / "guards"


@dataclass(frozen=True)
class Check:
    """One run of a check: what ran, on which commit, how it ended."""

    kind: str
    head: str
    base: str
    code: int
    clean: bool
    at: float


@dataclass(frozen=True)
class Handed:
    """A verdict file a reviewer handed back, as the hook saw it."""

    head: str
    verdict: str
    path: str
    agent: str
    kind: str
    at: float


class State:
    """The open file. Use it as a context manager; every write commits at once."""

    def __init__(self, where: Path | None = None) -> None:
        self.where = where or folder()
        self.where.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(
            self.where / "state.sqlite", timeout=BUSY_SECONDS, isolation_level=None
        )
        self.db.execute("pragma journal_mode=wal")
        self.db.executescript(SCHEMA)

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.db.close()

    def record_check(
        self, kind: str, head: str, base: str, code: int, *, clean: bool
    ) -> None:
        """Write down that a check (such as ``pre-review``) ran on a commit."""
        session = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
        self.db.execute(
            "insert into checks values (?,?,?,?,?,?,?)",
            (kind, head, base, code, int(clean), time.time(), session),
        )

    def checks(self, kind: str, head: str) -> list[Check]:
        """Every run of one check on one commit, the newest first."""
        rows = self.db.execute(
            "select kind, head, base, code, clean, at from checks"
            " where kind = ? and head = ? order by at desc",
            (kind, head),
        )
        return [Check(k, h, b, c, bool(ok), at) for k, h, b, c, ok, at in rows]

    def record_verdict(
        self, head: str, verdict: str, path: Path, agent: str, kind: str
    ) -> None:
        """Write down a verdict as its reviewer hands back (the hook's call)."""
        self.db.execute(
            "insert into verdicts values (?,?,?,?,?,?)",
            (head, verdict, str(path), agent, kind, time.time()),
        )

    def verdicts(self, head: str) -> list[Handed]:
        """The verdicts handed back on one commit, the newest first."""
        rows = self.db.execute(
            "select head, verdict, path, agent, kind, at from verdicts"
            " where head = ? order by at desc",
            (head,),
        )
        return [Handed(*row) for row in rows]
