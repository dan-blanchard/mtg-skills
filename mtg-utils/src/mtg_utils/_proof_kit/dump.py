"""The whole-pool dump of ONE source tree, and the runner every worker goes through.

A port of the installed kit's ``dump.sh`` and its runner ``terms-1/run.sh`` (the quick
dump is ``quick.py``, the baseline ``sources.py``): the same steps in the same order,
the same files, stamps and refusals (``docs/proof-kit.md``). What changed is how it
runs, not what it makes:

- THE TARGET'S CODE. A worker (``workers/*.py``) is a plain script run by file path with
  ``sys.executable`` (the kit checkout's environment) and ``PYTHONPATH`` set to the
  TARGET tree's ``mtg-utils/src`` only, so ``import mtg_utils`` is the target's; the
  worker checks that (``_kit_guard.check_target``). Nothing of the kit is imported from
  the target.
- THE PRIVATE CACHE. Every worker runs with ``MTG_SKILLS_CACHE_DIR`` the work root's
  ``cache/`` (``cache.prepare`` links the card data in), ``MTG_SKILLS_TREE_STORE=none``,
  ``MTG_SKILLS_CARD_IR_SPANS=none``, ``PYTHONHASHSEED=0``, and the network closed to
  it (``cache.NO_NETWORK``); the cache is refused before any step (``cache.refuse``)
  and again by each worker (``_kit_guard.check``), and so is a cache missing the phase
  data of the target's ``PHASE_TAG`` (``cache.phase_refusal``: a dump never downloads).
- THE SOURCE. A source with no ``mtg-utils/src/mtg_utils`` package, or no ``.py`` file
  in it, is refused before any stamp is written (``source_refusal``): its workers would
  import some other ``mtg_utils`` and stamp an empty ``SRCHASH``.
- ORCHESTRATION in Python: the steps' two tracks are threads running subprocesses, the
  need pages three processes side by side, as before (measured peaks: the quick phase
  4.9 GB, the need pages 6.2 GB, under the owner's 7 GB for a dump); the wait for
  another dump is the account's one dump lock (``lock.held``), which the CLI takes
  around a whole command and every worker inherits (``lock.pass_fds``).
- AN INTERRUPT STARTS NOTHING. Ctrl-C (or ``SIGTERM``, which the CLIs turn into the same
  interrupt: ``stop_on_signals``) sets a stop flag (``stop``) that every track and every
  step checks before it starts a worker, and ends the running workers as a group (each
  runs in its own process group: ``SIGTERM``, then ``SIGKILL`` after ``GRACE_SECONDS``);
  the command exits non-zero with no ``DONE`` written, and the lock (never unlocked
  explicitly) is free when the last worker has exited.
- THE OUTPUT FOLDER. A dump's ``<out>`` that is, lies in or holds the real cache is
  refused before anything is made (``_kit_guard.real_cache_refusal``).

STAMPS (each a file in the dump folder): ``SRCHASH`` (the target's ``mtg-utils/src``:
every ``*.py``, ``*.json`` and ``*.toml`` file, ``shasum`` lines over the sorted ``./``
paths, hashed: the installed definition, so the same tree stamps the same), ``KITHASH``
(``kithash``: the bytes of what can change a dump's bytes, ``STAMPED``: the nine workers
that write dump files, ``needs_quick.py`` included, their ``_split.py``, this module and
``quick.py``; not
the guard, ``cache.py`` or the lock, whose safety fixes must not invalidate every
baseline), ``DATA`` (``cache.data_stamp``), ``MADE`` (each file a step
moved into place, with its sha256), ``DONE`` (a finished full dump), ``QUICK`` (a quick
dump's report; its ``KITHASH`` is ``QUICK-not-a-full-dump:<kit hash>``), ``COMMIT`` (a
baseline's).
"""

from __future__ import annotations

import contextlib
import hashlib
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Generator, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import IO

from mtg_utils._proof_kit import cache as kit_cache
from mtg_utils._proof_kit import lock as kit_lock
from mtg_utils._proof_kit.workers._kit_guard import real_cache_refusal

HERE = Path(__file__).resolve().parent
WORKERS = HERE / "workers"
# the files KITHASH covers, in this order: the installed kit's eight workers in its
# order, the quick dump's worker, then what replaced its runner and dump.sh (this
# module) and dump_quick.sh (quick.py). What cannot change a dump's bytes is left out
# (the guard, cache.py, lock.py), so a safety fix keeps every baseline comparable.
STAMPED = (
    *(
        WORKERS / f
        for f in (
            "poolall.py",
            "facts.py",
            "lanesall.py",
            "tablescan.py",
            "linkvals.py",
            "poolx.py",
            "needs.py",
            "needs_merge.py",
            "needs_quick.py",
            "values.py",
            "_split.py",
        )
    ),
    HERE / "dump.py",
    HERE / "quick.py",
)
# every dump file a step makes; MADE records each one a step of this stamp moved in
FILES = (
    "pool.json",
    "facts.jsonl.gz",
    "lanes.json",
    "scan.txt",
    "scan.json",
    "linkvals.jsonl.gz",
    "poolx.json",
    "values.jsonl.gz",
    "needs.json.gz",
    "needs-brawl.json.gz",
    "needs.part0.json.gz",
    "needs.part1.json.gz",
)
QUICK_MARK = "QUICK-not-a-full-dump:"
JOBS_ENV = "MTG_SKILLS_KIT_JOBS"  # processes of values.py and coverage.py, no other's
REFUSED, FAILED = 2, 1


def sha1(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest()


# SRCHASH over no file at all: this port's (``sha1`` of no lines) and the installed
# shell's (``xargs shasum`` with no file reads standard input, so one ``-`` line); a
# dump stamped with either (or with nothing) ran on no source tree
EMPTY_SRCHASHES = frozenset({sha1(b""), sha1(f"{sha1(b'')}  -\n".encode())})


def source_refusal(source: Path) -> str | None:
    """Why ``source`` is no tree a dump can run (``None``: it is)."""
    pkg = source / "mtg-utils" / "src" / "mtg_utils"
    if not source.is_dir():
        return f"the source {source} does not exist"
    if not pkg.is_dir():
        return f"the source {source} holds no mtg-utils/src/mtg_utils package"
    if not any(pkg.rglob("*.py")):
        return f"the source {source}'s mtg-utils/src/mtg_utils holds no .py file"
    return None


def empty_srchash(value: str | None) -> bool:
    """A ``SRCHASH`` stamp that names no source (missing, empty, or no file hashed)."""
    return not value or value in EMPTY_SRCHASHES


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def kithash() -> str:
    return sha1(b"".join(p.read_bytes() for p in STAMPED))


def srchash(root: Path) -> str:
    """``find . -name '*.py' -o -name '*.json' -o -name '*.toml' | LC_ALL=C sort | xargs
    shasum | shasum`` in ``<root>/mtg-utils/src`` (regular files)."""
    src = root / "mtg-utils" / "src"
    paths = []
    for d, _dirs, files in os.walk(src):
        for f in files:
            p = Path(d) / f
            if (
                p.suffix in (".py", ".json", ".toml")
                and p.is_file()
                and not p.is_symlink()
            ):
                paths.append("./" + p.relative_to(src).as_posix())
    paths.sort(key=lambda s: s.encode())
    lines = "".join(f"{sha1((src / p[2:]).read_bytes())}  {p}\n" for p in paths)
    return sha1(lines.encode())


def stamp(d: Path, name: str) -> str | None:
    p = d / name
    return p.read_text().strip() if p.exists() else None


def date_line() -> str:
    """What ``date`` prints (``DONE`` holds it)."""
    return time.strftime("%a %b %e %H:%M:%S %Z %Y") + "\n"


# THE STOP FLAG: once set (an interrupt), this process starts no worker again
_STOP = threading.Event()
_RUNNING: set[subprocess.Popen] = set()
_RUNNING_LOCK = threading.Lock()
GRACE_SECONDS = 30.0  # a running worker's time to end after SIGTERM, then SIGKILL
STOPPED = 130  # what a worker the stop flag kept from starting returns


def stop() -> None:
    """Start no worker again, and end the running ones as a group (each its own
    process group: ``SIGTERM``, then ``SIGKILL`` after ``GRACE_SECONDS``)."""
    with _RUNNING_LOCK:
        _STOP.set()
        procs = list(_RUNNING)
    for sig in (signal.SIGTERM, signal.SIGKILL):
        for p in procs:
            if p.poll() is None:
                with contextlib.suppress(ProcessLookupError, PermissionError):
                    os.killpg(p.pid, sig)
        deadline = time.monotonic() + GRACE_SECONDS
        for p in procs:
            with contextlib.suppress(subprocess.TimeoutExpired):
                p.wait(timeout=max(0.0, deadline - time.monotonic()))
        if all(p.poll() is not None for p in procs):
            return


def _interrupt(signum: int, _frame: object) -> None:
    raise KeyboardInterrupt(f"signal {signum}")


@contextlib.contextmanager
def stop_on_signals() -> Generator[None]:
    """While in it, ``SIGTERM`` is the same interrupt as Ctrl-C (the CLIs run in it), so
    a terminated run also starts nothing and ends its workers. Outside the main thread
    (where no handler can be set) it changes nothing."""
    if threading.current_thread() is not threading.main_thread():
        yield
        return
    before = signal.signal(signal.SIGTERM, _interrupt)
    try:
        yield
    finally:
        signal.signal(signal.SIGTERM, before)


def _spawn(
    cmd: Sequence[str], *, stdout: IO[str], stderr: int, cwd: Path, env: dict[str, str]
) -> int:
    """Run ``cmd`` in its own process group, holding the lock's descriptor; ``STOPPED``
    without starting it once the stop flag is set. An interrupt while it runs sets the
    flag and ends it (``stop``)."""
    with _RUNNING_LOCK:
        if _STOP.is_set():
            return STOPPED
        p = subprocess.Popen(
            cmd,
            stdout=stdout,
            stderr=stderr,
            cwd=cwd,
            env=env,
            start_new_session=True,
            pass_fds=kit_lock.pass_fds(),
        )
        _RUNNING.add(p)
    try:
        return p.wait()
    except BaseException:
        stop()
        raise
    finally:
        with _RUNNING_LOCK:
            _RUNNING.discard(p)


def run_worker(
    source: Path,
    script: str,
    args: Sequence[str],
    log: Path,
    cache: Path,
    *,
    env: dict[str, str] | None = None,
    timed: bool = False,
) -> int:
    """Run ``workers/<script>`` on ``source``'s code under the private cache, output to
    ``log``: the installed ``run.sh`` (and ``/usr/bin/time -l`` where ``timed``, on
    macOS alone: ``-l`` is BSD time's flag, and GNU time, which a Linux runner has at
    the same path, refuses it and fails the worker)."""
    src = source / "mtg-utils" / "src"
    run_env = {
        **os.environ,
        "PYTHONPATH": str(src),
        "PROOF_KIT_SOURCE": str(src),
        "MTG_SKILLS_TREE_STORE": "none",
        "MTG_SKILLS_CARD_IR_SPANS": "none",
        "MTG_SKILLS_CACHE_DIR": str(cache),
        "PYTHONHASHSEED": "0",
        **(env or {}),
    }
    run_env.update(kit_cache.NO_NETWORK)
    cmd = [sys.executable, str(WORKERS / script), *args]
    if timed and sys.platform == "darwin" and Path("/usr/bin/time").exists():
        cmd = ["/usr/bin/time", "-l", *cmd]
    with log.open("w") as fh:
        fh.write(f"cache dir: {cache} (the proof kit's private cache)\n")
        fh.flush()
        return _spawn(
            cmd,
            stdout=fh,
            stderr=subprocess.STDOUT,
            cwd=source / "mtg-utils",
            env=run_env,
        )


def jobs_args() -> list[str]:
    """``--jobs=N`` for ``values.py`` and ``coverage.py`` from ``JOBS_ENV`` (none where
    it is absent or 1). The other workers are never given it."""
    n = int(os.environ.get(JOBS_ENV) or 1)
    return [f"--jobs={n}"] if n > 1 else []


def _say(msg: str) -> None:
    print(msg, flush=True)


def _err(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


@dataclass
class _Run:
    """One dump.sh run: the output folder, its temporary folder and MADE."""

    source: Path
    out: Path
    cache: Path
    failed: bool = False
    lock: threading.Lock = field(default_factory=threading.Lock)

    @property
    def tmp(self) -> Path:
        return self.out / ".tmp"

    def made(self, name: str) -> bool:
        p = self.out / "MADE"
        f = self.out / name
        return (
            p.exists()
            and f.exists()
            and f"{name} {sha256_file(f)}" in p.read_text().splitlines()
        )

    def step(self, outs: Sequence[str], script: str, *args: str) -> bool:
        if _STOP.is_set():  # interrupted: no step starts
            self.failed = True
            return False
        if all(
            (self.out / f).is_file() and (self.out / f).stat().st_size for f in outs
        ):
            return True
        base = outs[0]
        for suf in (".gz", ".jsonl", ".json", ".txt"):
            base = base.removesuffix(suf)
        log = self.out / f"{base}.log"  # needs.part0.json.gz -> needs.part0.log
        for f in outs:
            (self.tmp / f).unlink(missing_ok=True)
        if run_worker(self.source, script, args, log, self.cache) != 0:
            _err(f"FAILED: {script} {' '.join(args)} (see {log})")
            self.failed = True
            return False
        for f in outs:
            t = self.tmp / f
            if not (t.is_file() and t.stat().st_size):
                _err(f"FAILED: {script} {' '.join(args)} wrote no {f} (see {log})")
                self.failed = True
                return False
        for f in outs:
            (self.tmp / f).replace(self.out / f)
            line = f"{f} {sha256_file(self.out / f)}\n"
            with self.lock, (self.out / "MADE").open("a") as fh:
                fh.write(line)
        return True

    def track(self, steps: Sequence[tuple[Sequence[str], str, Sequence[str]]]) -> None:
        for outs, script, args in steps:  # a failed step does not stop the next
            if _STOP.is_set():  # an interrupt does
                self.failed = True
                return
            self.step(outs, script, *args)


def _side_by_side(*calls: Callable[[], object]) -> None:
    """Run ``calls`` in threads and wait for them all. An interrupt (in the main thread)
    sets the stop flag, ends the running workers and waits for the threads, then goes
    on up."""
    threads = [threading.Thread(target=c) for c in calls]
    try:
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    except BaseException:
        stop()
        for t in threads:
            if t.ident is not None:
                t.join()
        raise


def dump(source: Path, out: Path, cache: Path, mode: str = "") -> int:
    """``dump.sh <root> <out> [noneeds | quick]``: 0 done, 1 failed, 2 refused."""
    if mode not in ("", "noneeds", "quick"):
        raise ValueError(mode)
    why = source_refusal(source) or real_cache_refusal(out, name=f"the output {out}")
    if why:
        _err(f"REFUSED: {why}")
        return REFUSED
    out.mkdir(parents=True, exist_ok=True)
    out, source = out.resolve(), source.resolve()
    kit_cache.refuse(cache)
    why, notes = kit_cache.phase_refusal(cache, source)
    if why:
        _err(f"REFUSED: {why}")
        return REFUSED
    for note in notes:
        _say(note)
    src_hash = srchash(source)
    if empty_srchash(src_hash):
        _err(f"REFUSED: the source {source} hashes no file (an empty SRCHASH)")
        return REFUSED
    stamps = {
        "SRCHASH": src_hash,
        "KITHASH": kithash(),
        "DATA": kit_cache.data_stamp(cache),
    }
    if not (out / "SRCHASH").exists() and any(out.iterdir()):
        _err(f"REFUSED: {out} holds files but no source stamp. Use a new folder.")
        return REFUSED
    for name, val in stamps.items():
        have = stamp(out, name)
        if have is not None and have != val:
            _err(
                f"REFUSED: {out} was dumped from another {name} ({have}, now {val}). "
                "Use a new folder."
            )
            return REFUSED
    jobs = jobs_args()  # read here: a bad number stops the dump before any step
    run = _Run(source, out, cache)
    for f in FILES:
        if (out / f).exists() and not run.made(f):
            _err(
                f"REFUSED: {out / f} was not made by the proof kit's dump under this "
                "stamp (MADE does not record it with its sha256). Remove it, or use a "
                "new folder."
            )
            return REFUSED
    for name, val in stamps.items():
        (out / name).write_text(val + "\n")
    (out / "DONE").unlink(missing_ok=True)
    shutil.rmtree(run.tmp, ignore_errors=True)
    run.tmp.mkdir()
    t = str(run.tmp)
    lanes = (("lanes.json",), "lanesall.py", (f"{t}/lanes.json",))
    scan = (("scan.txt", "scan.json"), "tablescan.py", (f"{t}/scan",))
    pool = (("pool.json",), "poolall.py", (f"{t}/pool.json",))
    facts = (("facts.jsonl.gz",), "facts.py", (f"{t}/facts.jsonl.gz",))
    # every family's figures (the value readout over the registry), full and quick alike
    values = (
        ("values.jsonl.gz",),
        "values.py",
        (f"{t}/values.jsonl.gz", *jobs),
    )
    t_quick = time.monotonic()
    if mode == "quick":
        # tier a only, two tracks: lanes -> scan | pool -> facts -> values
        _side_by_side(
            lambda: run.track((lanes, scan)),
            lambda: run.track((pool, facts, values)),
        )
    else:
        # tier a and tier b: lanes -> scan -> link values | pool -> facts -> poolx
        # -> values
        linkvals = (("linkvals.jsonl.gz",), "linkvals.py", (f"{t}/linkvals.jsonl.gz",))
        poolx = (("poolx.json",), "poolx.py", (f"{t}/poolx.json",))
        _side_by_side(
            lambda: run.track((lanes, scan, linkvals)),
            lambda: run.track((pool, facts, poolx, values)),
        )
    _say(f"quick phase ({mode or 'full'}): {round(time.monotonic() - t_quick)} s")
    t_needs = time.monotonic()
    if mode == "":
        brawl = lambda: run.step(  # noqa: E731
            ("needs-brawl.json.gz",),
            "needs.py",
            f"{t}/needs-brawl.json.gz",
            "historic_brawl",
        )
        if (
            not (out / "needs.json.gz").is_file()
            or not (out / "needs.json.gz").stat().st_size
        ):
            parts = [
                lambda i=i: run.step(
                    (f"needs.part{i}.json.gz",),
                    "needs.py",
                    f"{t}/needs.part{i}.json.gz",
                    f"shard={i}/2",
                )
                for i in (0, 1)
            ]
            _side_by_side(brawl, *parts)
            p0, p1 = out / "needs.part0.json.gz", out / "needs.part1.json.gz"
            if all(p.is_file() and p.stat().st_size for p in (p0, p1)):
                run.step(
                    ("needs.json.gz",),
                    "needs_merge.py",
                    f"{t}/needs.json.gz",
                    str(p0),
                    str(p1),
                )
                if (out / "needs.json.gz").is_file() and (
                    out / "needs.json.gz"
                ).stat().st_size:
                    p0.unlink()
                    p1.unlink()
        else:
            brawl()
        _say(f"need-page phase: {round(time.monotonic() - t_needs)} s")
    need = [
        "pool.json",
        "facts.jsonl.gz",
        "lanes.json",
        "scan.txt",
        "scan.json",
        "values.jsonl.gz",
    ]
    if mode != "quick":
        need += ["linkvals.jsonl.gz", "poolx.json"]
    if mode == "":
        need += ["needs.json.gz", "needs-brawl.json.gz"]
    fail = run.failed
    for f in need:
        if not ((out / f).is_file() and (out / f).stat().st_size):
            fail = True
        elif not run.made(f):
            _err(f"FAILED: {out / f} is not recorded in MADE")
            fail = True
    shutil.rmtree(run.tmp, ignore_errors=True)
    for f in (
        "pool",
        "facts",
        "lanes",
        "scan",
        "linkvals",
        "poolx",
        "values",
        "needs",
        "needs-brawl",
    ):
        log = out / f"{f}.log"
        if log.exists():
            lines = log.read_text(errors="replace").splitlines()
            _say((lines[-1] if lines else "")[:120])
    if fail:
        _err(f"dump FAILED: {out} (no DONE written)")
        return FAILED
    if mode == "quick":  # a quick dump is never a full one: no DONE, ever
        _say(f"quick steps done: {out} (no DONE: a quick dump is no full dump)")
        return 0
    (out / "DONE").write_text(date_line())
    _say(f"dump done: {out}")
    return 0
