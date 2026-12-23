"""The guards' memory: one SQLite file outside the repo, shared by every hook call."""

from __future__ import annotations

import fcntl
import os
import re
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Self

FOLDER_VAR = "MTG_SKILLS_GUARDS_DIR"
BUSY_SECONDS = 3.0

SCHEMA_VERSION = 1
SCHEMA = """
create table if not exists agents(id text primary key, session text, kind text,
  name text, tree text, verdict text, transcript text, started real, seen real,
  stopped real);
create table if not exists launches(n integer primary key, use text, session text,
  kind text, name text, tree text, verdict text, at real, agent text);
create table if not exists lookups(session text, agent text, at real, tool text,
  cards text, rules text, text text);
create table if not exists commits(agent text, tree text, at real);
create table if not exists checks(kind text, head text, base text, code integer,
  clean integer, at real, session text);
create table if not exists verdicts(head text, verdict text, path text, agent text,
  kind text, at real);
create table if not exists refusals(n integer primary key, at real, guard text,
  session text, agent text, step text, why text, exact text);
create table if not exists passes(n integer primary key, at real, agent text, why text,
  used real);
create table if not exists witnessed(what text, agent text, kind text, at real);
create table if not exists kept(what text primary key, at real, value text);
"""
#: A launch whose agent never showed itself gives its name back after this long, and
#: stops counting as a running agent (the app refused it after this guard let it go).
UNSEEN_SECONDS = 120.0


def folder() -> Path:
    """``$MTG_SKILLS_GUARDS_DIR``, else ``~/mtg-skills-work/guards``."""
    named = os.environ.get(FOLDER_VAR)
    return Path(named) if named else Path.home() / "mtg-skills-work" / "guards"


def _mark(where: Path, session: str) -> Path:
    return where / "sessions" / re.sub(r"[^\w-]", "_", session)


def is_marked(where: Path, session: str) -> bool:
    """Whether a session was seen doing development work (one file a session, so that
    any other session costs a look at a folder and never this database)."""
    return bool(session) and _mark(where, session).exists()


def mark(where: Path, session: str) -> None:
    mark_file = _mark(where, session)
    mark_file.parent.mkdir(parents=True, exist_ok=True)
    mark_file.touch()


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


@dataclass(frozen=True)
class Agent:
    """One agent the hooks have seen."""

    id: str
    session: str
    kind: str
    name: str
    tree: str
    verdict: str
    transcript: str
    started: float
    seen: float
    stopped: float | None


@dataclass(frozen=True)
class Refusal:
    """One step refused, and by which guard."""

    n: int
    guard: str
    step: str
    why: str


class State:
    """The open file. Use it as a context manager; every write commits at once."""

    def __init__(self, where: Path | None = None, *, forgetful: bool = False) -> None:
        """``forgetful``: in memory alone, for a step to be judged on a full disk."""
        self.where = where or folder()
        if not forgetful:
            self.where.mkdir(parents=True, exist_ok=True)
        file = ":memory:" if forgetful else str(self.where / "state.sqlite")
        self.db = sqlite3.connect(file, timeout=BUSY_SECONDS, isolation_level=None)
        self.db.execute("pragma synchronous=normal")
        if forgetful:
            self.db.executescript(SCHEMA)
        elif self._version() != SCHEMA_VERSION:
            self._create()

    def _version(self) -> int:
        return self.db.execute("pragma user_version").fetchone()[0]

    def _create(self) -> None:
        """Make the tables, one process at a time: five launches may come at once, and
        SQLite does not wait its turn for the change of journal."""
        with (self.where / "state.lock").open("w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if self._version() == SCHEMA_VERSION:
                return
            for left in reversed(range(100)):
                try:
                    self.db.execute("pragma journal_mode=wal")
                    break
                except sqlite3.OperationalError:
                    if not left:
                        raise
                    time.sleep(0.02)
            self.db.executescript(SCHEMA)
            self.db.execute(f"pragma user_version={SCHEMA_VERSION}")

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

    # -- the agents --------------------------------------------------------------

    def alone(self) -> None:
        """Hold the file until ``done``: two launches at once count each other."""
        self.db.execute("begin immediate")

    def done(self) -> None:
        self.db.execute("commit")

    def record_launch(
        self, use: str, session: str, kind: str, name: str, tree: str, verdict: str
    ) -> None:
        self.db.execute(
            "insert into launches(use, session, kind, name, tree, verdict, at)"
            " values (?,?,?,?,?,?,?)",
            (use, session, kind, name, tree, verdict, time.time()),
        )

    def forget_launch(self, use: str) -> None:
        """The app refused it, or it failed: its name is free again."""
        self.db.execute("delete from launches where use = ? and agent is null", (use,))

    def seed_name(self, name: str, agent: str, session: str) -> None:
        """A name an agent had before the hooks were on."""
        if not self.db.execute(
            "select 1 from launches where name = ? and agent = ?", (name, agent)
        ).fetchone():
            self.db.execute(
                "insert into launches(use, session, name, at, agent)"
                " values ('', ?, ?, 0, ?)",
                (session, name, agent),
            )

    def name_used(self, name: str) -> bool:
        return bool(
            self.db.execute(
                "select 1 from launches where name = ?"
                " and (agent is not null or at > ?)",
                (name, time.time() - UNSEEN_SECONDS),
            ).fetchone()
        )

    def started(
        self, agent: str, session: str, kind: str, transcript: str, use: str = ""
    ) -> None:
        """An agent begins, or goes on after a stop. Its launch is the one with this
        ``use``, else the oldest of its kind that no agent has claimed."""
        now = time.time()
        self.touch(agent, session, kind, transcript)
        found = self.db.execute(
            "select n, name, tree, verdict from launches where session = ?"
            " and (use = ? or (? = '' and kind = ? and agent is null and at > ?))"
            " order by n limit 1",
            (session, use or "-", use, kind, now - UNSEEN_SECONDS),
        ).fetchone()
        if found and (use or not self.agent(agent).name):
            n, name, tree, verdict = found
            self.db.execute(
                "update launches set agent = null where agent = ? and n != ?",
                (agent, n),
            )
            self.db.execute("update launches set agent = ? where n = ?", (agent, n))
            self.db.execute(
                "update agents set name = ?, tree = ?, verdict = ? where id = ?",
                (name, tree, verdict, agent),
            )

    def touch(self, agent: str, session: str, kind: str, transcript: str) -> None:
        """An agent did something: it runs."""
        now = time.time()
        self.db.execute(
            "insert into agents values (?,?,?,'','','',?,?,?,null)"
            " on conflict(id) do update set seen = excluded.seen, stopped = null",
            (agent, session, kind, transcript, now, now),
        )

    def adopt(
        self, agent: str, name: str, tree: str, verdict: str, started: float
    ) -> None:
        """An agent that ran before the hooks were on: what its transcript says."""
        self.db.execute(
            "update agents set name = ?, tree = ?, verdict = ?, started = ?"
            " where id = ? and name = ''",
            (name, tree, verdict, started, agent),
        )

    def stopped(self, agent: str) -> None:
        self.db.execute(
            "update agents set stopped = ? where id = ?", (time.time(), agent)
        )

    def session_over(self, session: str) -> None:
        self.db.execute(
            "update agents set stopped = ? where session = ? and stopped is null",
            (time.time(), session),
        )

    def agent(self, agent: str) -> Agent:
        """One agent by id or by name; an empty one where the hooks never saw it."""
        row = self.db.execute(
            "select * from agents where id = ? or (name = ? and name != '')"
            " order by started desc limit 1",
            (agent, agent),
        ).fetchone()
        return Agent(*row) if row else Agent("", "", "", "", "", "", "", 0.0, 0.0, 0.0)

    def running(self, silent_minutes: float) -> list[Agent]:
        """Every agent that runs, a launch the app has not begun yet among them. One
        silent that long, its transcript as still, is gone."""
        now = time.time()
        rows = self.db.execute("select * from agents where stopped is null")
        held = [Agent(*row) for row in rows]
        line = now - silent_minutes * 60
        held = [a for a in held if a.seen > line or _touched(a.transcript) > line]
        begun = self.db.execute(
            "select session, kind, name, tree, verdict, at from launches"
            " where agent is null and at > ?",
            (now - UNSEEN_SECONDS,),
        )
        return held + [
            Agent("", session, kind, name, tree, verdict, "", at, at, None)
            for session, kind, name, tree, verdict, at in begun
        ]

    # -- what an agent did -------------------------------------------------------

    def record_commit(self, agent: str, tree: str) -> None:
        self.db.execute(
            "insert into commits values (?,?,?)", (agent, tree, time.time())
        )

    def commit_trees(self, agent: str) -> list[str]:
        """The folders in which the hooks saw this agent commit."""
        rows = self.db.execute(
            "select distinct tree from commits where agent = ?", (agent,)
        )
        return [r[0] for r in rows]

    def record_lookup(
        self,
        session: str,
        agent: str,
        tool: str,
        cards: list[str],
        rules: list[str],
        text: str,
    ) -> None:
        self.db.execute(
            "insert into lookups values (?,?,?,?,?,?,?)",
            (
                session,
                agent,
                time.time(),
                tool,
                "\n".join(cards),
                "\n".join(rules),
                text,
            ),
        )

    def looked_up(
        self, session: str, agent: str | None, since: float = 0.0
    ) -> tuple[set[str], set[str]]:
        """The cards and the rule numbers looked up, by one agent or (``None``) by
        anyone in the session."""
        cards: set[str] = set()
        rules: set[str] = set()
        rows = self.db.execute(
            "select cards, rules from lookups where session = ? and at > ?"
            " and (? is null or agent = ?)",
            (session, since, agent, agent),
        )
        for some, more in rows:
            cards.update(some.split("\n"))
            rules.update(more.split("\n"))
        return cards - {""}, rules - {""}

    # -- refusals and passes -----------------------------------------------------

    def record_refusal(
        self, guard: str, session: str, agent: str, step: str, why: str, exact: str
    ) -> int:
        """Write a refusal down; its number is what a pass names."""
        got = self.db.execute(
            "insert into refusals(at, guard, session, agent, step, why, exact)"
            " values (?,?,?,?,?,?,?)",
            (time.time(), guard, session, agent, step, why, exact),
        )
        return int(got.lastrowid or 0)

    def refusal(self, n: int) -> Refusal | None:
        row = self.db.execute(
            "select n, guard, step, why from refusals where n = ?", (n,)
        ).fetchone()
        return Refusal(*row) if row else None

    def record_pass(self, n: int, agent: str, why: str) -> bool:
        """Let step ``n`` through once; ``False`` where it already was."""
        got = self.db.execute(
            "insert or ignore into passes values (?,?,?,?,null)",
            (n, time.time(), agent, why),
        )
        return got.rowcount == 1

    def take_pass(self, guard: str, session: str, exact: str) -> bool:
        """Use up a pass for this very step, if a checker gave one."""
        found = self.db.execute(
            "select p.n from passes p join refusals r on r.n = p.n where p.used is null"
            " and r.guard = ? and r.session = ? and r.exact = ? limit 1",
            (guard, session, exact),
        ).fetchone()
        if not found:
            return False
        got = self.db.execute(
            "update passes set used = ? where n = ? and used is null",
            (time.time(), found[0]),
        )
        return got.rowcount == 1

    # -- small things ------------------------------------------------------------

    def prune(self, days: float = 8.0) -> None:
        """Drop the look-ups no guard reads any more."""
        line = time.time() - days * 86400
        self.db.execute("delete from lookups where at < ?", (line,))

    def witness(self, what: str, agent: str, kind: str) -> None:
        """The hook saw this agent about to run ``what``: the program then asks."""
        self.db.execute(
            "insert into witnessed values (?,?,?,?)", (what, agent, kind, time.time())
        )

    def witnessed(self, what: str, within: float = 120.0) -> tuple[str, str] | None:
        """The agent and its kind that the hook saw begin ``what`` just now. It is told
        once: what the hook saw lets one command through, not the next minutes'."""
        found = self.db.execute(
            "select agent, kind from witnessed where what = ? and at > ?"
            " order by at desc limit 1",
            (what, time.time() - within),
        ).fetchone()
        self.db.execute("delete from witnessed where what = ?", (what,))
        return found

    def keep(self, what: str, value: str) -> None:
        self.db.execute(
            "insert or replace into kept values (?,?,?)", (what, time.time(), value)
        )

    def kept(self, what: str, minutes: float) -> str | None:
        """A value kept less than so many minutes ago."""
        row = self.db.execute(
            "select value from kept where what = ? and at > ?",
            (what, time.time() - minutes * 60),
        ).fetchone()
        return row[0] if row else None


def _touched(transcript: str) -> float:
    try:
        return Path(transcript).stat().st_mtime if transcript else 0.0
    except OSError:
        return 0.0
