"""``proof-kit quick-verdict <baseline> <quick dump>``: ``verdict_quick.sh``, ported.

``verdict`` unchanged over a QUICK dump, bracketed by a banner saying this is a quick
comparison and no merge proof. The verdict's own VERDICT line always reads PROOF NOT
VALID on a quick dump (no DONE, a quick KITHASH): by design. The QUICK READING line
under it repeats that verdict with exactly those two items taken out, and only when the
quick folder's real kit hash equals the baseline's; any other item stays. REFUSED when
the quick dump's QUICK stamp names another baseline than the one passed. A "QUICK NOT
VALID" line in the stamp (a clean card of the seeded sample moved, or no sample) is said
FIRST and LAST, and the QUICK READING line says NOT VALID; an "UNVERIFIED:" line
(impact.py / bodies.py / deaths.py differ from the baseline) prefixes the QUICK READING
line.
"""

from __future__ import annotations

import io
import re
from contextlib import redirect_stdout
from pathlib import Path

from mtg_utils._proof_kit.dump import QUICK_MARK, stamp
from mtg_utils._proof_kit.verdict import verdict

BANNER = (
    "=== QUICK COMPARISON (need pages recomputed for changed cards only): NO MERGE "
    "PROOF; "
    "one full dump.sh run is the gate before every merge ==="
)


def reading(line: str, expect: tuple[str, str], prefix: str, nc: str) -> str:
    """The QUICK READING line from the VERDICT line, the two quick items out."""
    head = "VERDICT: PROOF NOT VALID: "
    if not line.startswith(head):
        return (
            f"{prefix}QUICK READING: unexpected verdict line (a quick dump always "
            "reads "
            f"not valid): {line}{nc}"
        )
    rest, _, moved = line[len(head) :].partition(" | also moved: ")
    items = [i for i in rest.split("; ") if i not in expect]
    if items:
        return (
            f"{prefix}QUICK READING: NOT VALID beyond the quick marks: "
            f"{'; '.join(items)}"
            f"{' | also moved: ' + moved if moved else ''}{nc}"
        )
    if moved:
        return f"{prefix}QUICK READING: tuner-read values moved: {moved}{nc}"
    return (
        f"{prefix}QUICK READING: nothing the tuner reads moved, as far as a quick "
        "dump can "
        f"see{nc}"
    )


def quick_verdict(base_dir: str, quick_dir: str) -> int:
    base, q = Path(base_dir).resolve(), Path(quick_dir).resolve()
    qs = q / "QUICK"
    if not qs.exists():
        print(BANNER)
        print(
            f"REFUSED: {q} has no QUICK stamp: use `proof-kit verdict` for full dumps"
        )
        print(BANNER)
        return 2
    text = qs.read_text()
    m = re.search(r"^baseline \(patched from\): (.*)$", text, re.MULTILINE)
    qb = m.group(1) if m else ""
    if qb != str(base):
        print(BANNER)
        print(
            f"REFUSED: {q} was patched from {qb or 'an unnamed baseline'}, not from "
            f"{base}: its pages carry that baseline's rows for unchanged cards. "
            "Compare it with the baseline it names."
        )
        print(BANNER)
        return 2
    notvalid = next(
        (ln for ln in text.splitlines() if ln.startswith("QUICK NOT VALID")), ""
    )
    if not re.search(r"^clean-card sample", text, re.MULTILINE):
        notvalid = (
            "QUICK NOT VALID: no clean-card sample in this quick dump (made before the "
            "sample "
            "existed); run the full dump"
        )
    m = re.search(
        r"^UNVERIFIED: changed from the baseline: (.*) \(a warning", text, re.MULTILINE
    )
    unver = m.group(1) if m else ""
    if notvalid:
        print(notvalid)
    print(BANNER)
    for ln in text.splitlines():
        print(f"  QUICK: {ln}")
    buf = io.StringIO()
    with redirect_stdout(buf):
        verdict(str(base), str(q))
    output = buf.getvalue().rstrip("\n")
    print(output)
    kq, kb = stamp(q, "KITHASH") or "", stamp(base, "KITHASH") or ""
    lasts = [ln for ln in output.splitlines() if ln.startswith("VERDICT: ")]
    last = lasts[-1] if lasts else ""
    nc = ""
    if " || NOT CHECKED: " in last:
        last, _, tail = last.partition(" || NOT CHECKED: ")
        nc = f" || NOT CHECKED: {tail}"
    expect = (
        f"{q.name} has no DONE (dump unfinished or failed)",
        (
            f"KITHASH differs or is missing ({kb} vs {kq}): the two sides were not "
            "dumped by the same kit over the same card data"
        ),
    )
    prefix = f"UNVERIFIED (changed from the baseline: {unver}): " if unver else ""
    if notvalid:
        print(f"{prefix}QUICK READING: {notvalid}{nc}")
    elif kq.removeprefix(QUICK_MARK) != kb:
        print(
            f"{prefix}QUICK READING: NOT VALID: the quick dump's kit ({kq}) is not the "
            f"baseline's ({kb}){nc}"
        )
    else:
        print(reading(last, expect, prefix, nc))
    print(BANNER)
    if notvalid:
        print(notvalid)
    return 0
