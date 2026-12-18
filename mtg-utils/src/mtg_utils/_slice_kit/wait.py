"""``slice-kit wait``: wait for a background job without matching process names.

A process-name loop matches its own command line and never ends. This waits on a process
id (``os.kill(pid, 0)``), on a file (that appears, optionally holding a text in its tail)
or on a path that goes away. It needs no work root and reads no private path.
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable
from pathlib import Path

from mtg_utils._slice_kit.roots import KitError

DEFAULT_TIMEOUT = 540.0
DEFAULT_EVERY = 10.0
TAIL_BYTES = 65536


def pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def file_ready(path: Path, contains: str | None) -> bool:
    if not path.exists():
        return False
    if contains is None:
        return True
    try:
        with path.open("rb") as fh:
            fh.seek(0, os.SEEK_END)
            fh.seek(max(0, fh.tell() - TAIL_BYTES))
            tail = fh.read().decode("utf-8", errors="replace")
    except OSError:
        return False
    return contains in tail


def wait(
    *,
    pid: int | None = None,
    file: str | None = None,
    contains: str | None = None,
    gone: str | None = None,
    timeout: float = DEFAULT_TIMEOUT,
    every: float = DEFAULT_EVERY,
    say: Callable[[str], None] = print,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> int:
    chosen = [x for x in (pid, file, gone) if x is not None]
    if len(chosen) != 1:
        raise KitError("REFUSED: give exactly one of --pid, --file, --gone")
    if contains is not None and file is None:
        raise KitError("REFUSED: --contains goes with --file")
    if timeout < 0 or every <= 0:
        raise KitError("REFUSED: --timeout must be >= 0 and --every > 0")
    if pid is not None:
        if pid <= 0:
            raise KitError("REFUSED: --pid must be a positive process id")
        what = f"process {pid} still running"

        def holds() -> bool:
            return not pid_alive(pid)
    elif file is not None:
        path = Path(file).expanduser()
        what = f"{path} " + (
            f"not holding {contains!r}" if contains is not None else "not there"
        )

        def holds() -> bool:
            return file_ready(path, contains)
    else:
        gpath = Path(str(gone)).expanduser()
        what = f"{gpath} still there"

        def holds() -> bool:
            return not gpath.exists()

    start = clock()
    while True:
        if holds():
            say(f"done after {int(clock() - start)} s")
            return 0
        elapsed = clock() - start
        if elapsed >= timeout:
            say(f"TIMEOUT after {int(elapsed)} s (still waiting: {what})")
            return 4
        sleep(min(every, max(timeout - elapsed, 0.01)))
