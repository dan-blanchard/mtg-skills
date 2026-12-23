"""One heavy run at a time on this machine, whoever starts it and whatever its root.

In place of the installed kit's ``pgrep`` guard (a process-name pattern that waited up
to an hour for any other dump): ``held`` takes an exclusive ``flock`` on a lock file,
waiting (``wait`` seconds, then ``LockTimeout``) while another process holds it. The
holder writes who it is into the file, and a waiter prints it once.

ONE LOCK FILE PER USER ACCOUNT, not per work root (``lock_path``): ``proof-kit.lock``
(a full, quick or baseline dump, and ``adopt`` and ``cleanup``: never two at once on
this machine, the owner's 7 GB budget being one dump's) and ``precon-score.lock`` (one
scoring run at a time), both in the user's real mtg-skills cache root as the password
database names it (``_kit_guard.account_cache_root``, so a changed ``HOME`` does not
move it), or in ``$MTG_SKILLS_PROOF_KIT_LOCK_DIR`` where set (the tests). A lock file
is no card data, and no worker sees that folder. The two locks do not exclude each
other: a scoring run and a dump may overlap, as they did before.

THE WORKERS HOLD THE LOCK TOO. An ``flock`` belongs to the open file description, which
a child process shares when it inherits the descriptor: every subprocess a locked run
starts is given it (``pass_fds()``). ``held`` NEVER UNLOCKS: on the way out it closes
its own descriptor (after a normal finish it first empties the file of its line), so
the lock is free when the last process holding the description exits, whatever stopped
the holder (a normal finish, Ctrl-C, ``SIGTERM``, ``SIGKILL``). An explicit unlock would
free it for every holder at once, workers still running included.
"""

from __future__ import annotations

import fcntl
import os
import threading
import time
from collections.abc import Callable, Generator
from contextlib import contextmanager
from pathlib import Path

from mtg_utils._proof_kit.workers._kit_guard import account_cache_root

LOCK_DIR_ENV = "MTG_SKILLS_PROOF_KIT_LOCK_DIR"
DUMP_LOCK = "proof-kit"
SCORE_LOCK = "precon-score"
WAIT_SECONDS = 3600  # the installed guard's limit: an hour
POLL_SECONDS = 15  # the installed guard's poll


# the descriptors of the locks this process holds, handed to every worker it starts
_HELD: list[int] = []


def lock_path(name: str) -> Path:
    """The account's one lock file ``<name>.lock`` (``DUMP_LOCK``, ``SCORE_LOCK``)."""
    where = os.environ.get(LOCK_DIR_ENV)
    return (Path(where) if where else account_cache_root()) / f"{name}.lock"


# a thread told which descriptors to hand on (``passing``)
_LOCAL = threading.local()


def pass_fds() -> tuple[int, ...]:
    """The lock descriptors this process holds, for ``subprocess``'s ``pass_fds``."""
    fds = getattr(_LOCAL, "fds", None)
    return tuple(_HELD) if fds is None else fds


@contextmanager
def passing(fds: tuple[int, ...]) -> Generator[None]:
    """This thread's subprocesses get ``fds`` and no others: a thread that runs beside
    another run's lock must not hand that lock on, nor a descriptor closed meanwhile."""
    _LOCAL.fds = fds
    try:
        yield
    finally:
        _LOCAL.fds = None


class LockTimeout(Exception):  # noqa: N818 - a timeout, not an error of the caller's
    """Another run held the lock for longer than the wait."""


@contextmanager
def held(
    path: Path,
    what: str,
    *,
    wait: float = WAIT_SECONDS,
    poll: float = POLL_SECONDS,
    say: Callable[[str], object] = print,
) -> Generator[None]:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        deadline = time.monotonic() + wait
        told = False
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise LockTimeout(
                        f"TIMED OUT: {path} still held after {wait:.0f} s "
                        f"({_holder(fd) or 'holder unknown'})"
                    ) from None
                if not told:
                    say(f"waiting for {path} ({_holder(fd) or 'holder unknown'})")
                    told = True
                time.sleep(poll)
        os.ftruncate(fd, 0)
        os.pwrite(fd, f"pid {os.getpid()} {what} since {time.ctime()}\n".encode(), 0)
        _HELD.append(fd)
        try:
            yield
        except BaseException:
            _HELD.remove(fd)  # its line stays: a worker may still hold the lock
            raise
        _HELD.remove(fd)
        os.ftruncate(fd, 0)  # finished: every worker was waited for
    finally:
        os.close(fd)  # never LOCK_UN: the last holder's exit frees the lock


def _holder(fd: int) -> str:
    try:
        return os.pread(fd, 4096, 0).decode(errors="replace").strip()
    except OSError:
        return ""
