"""EVERY FAMILY'S FIGURES, for every card the bulk's ``by_name`` holds (one per oracle_id,
the cards and order of ``facts.py``), on the three boards (``impact.BOARDS``): the value
readout (``_analysis/value_readout.card_readout``, the registry ``links/families.py``
behind it), one row per figure. A family added to the registry appears here with no change
to this file. One JSON line per card, so two trees compare line by line:

    {"name": ..., "rows": [ROW, ...], "errors": [str, ...]}

ROW = [board, family, part, unit, value, status, info, words]

- ``family``: the readout's name for it (``FamilyReadout.family``: the family's label).
- ``part``, ``unit``, ``value``, ``status``: the figure as the readout gives it (a figure
  whose value is 0 is not a figure: the readout leaves it out). ``status`` is measured /
  carried / stated / inferred / unrecorded.
- ``info``: true where a word of the figure starts with ``INFO`` (a figure printed beside
  a number and never added to it: mana made, counters placed, a lower end).
- ``words``: the figure's words joined by "; ". A figure with no value is one more row, its
  ``part``, ``unit`` and ``status`` empty, ``value`` null and ``words`` one word a row: the
  word the family gives for a link it leaves at 0 (unsized, "no number yet").
- ``errors``: what the readout raised for the card, per board and family; the rows of the
  families that read stay.

    (the kit's runner: _proof_kit.dump.run_worker) values.py <out.jsonl.gz> [--sample N]
        [--jobs=N]

``--jobs=N`` over 1 shares the cards out over N processes (``_split.py``): the same file.
"""

from __future__ import annotations

if __name__ == "__main__":
    import _kit_guard  # the kit's own guard, beside this script (never the target's)

    _kit_guard.check()  # before any import of mtg_utils: refuses an unsafe cache
import gzip
import json
import random
import sys
import time

import mtg_utils

try:  # the target's registry and readout (its figures on its own numbers)
    from mtg_utils._analysis import value_readout as vr
    from mtg_utils._analysis.links.impact import BOARDS
except ImportError:  # pragma: no cover - a target older than the value readout
    sys.exit(
        "values.py: the target has no mtg_utils._analysis.value_readout (older than "
        "the families registry): its values cannot be dumped by this kit"
    )

INFO = "INFO"


def figure_rows(readout) -> list[list]:
    """One card's readout on one board as the dump's rows (no I/O: the tests call it)."""
    rows = []
    for fr in readout.families:
        for f in fr.figures:
            rows.append(
                [
                    readout.board,
                    fr.family,
                    f.part,
                    f.unit,
                    float(f.value),
                    f.status or "",
                    any(w.startswith(INFO) for w in f.words),
                    "; ".join(f.words),
                ]
            )
        # the words the family leaves at 0, always (also beside a figure): a link that
        # comes, goes or changes its word next to an unchanged figure must show
        rows.extend(
            [readout.board, fr.family, "", "", None, "", False, w] for w in fr.left
        )
    return rows


def card_row(card: dict, boards: dict) -> dict:
    rows, errors = [], []
    for bname, board in boards.items():
        try:
            r = vr.card_readout(card, board)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{bname}: ERR {type(exc).__name__}: {str(exc)[:200]}")
            continue
        rows += figure_rows(r)
        errors += [f"{bname}: {e}" for e in r.errors]
    return {"name": card["name"], "rows": rows, "errors": errors}


def main() -> None:
    from mtg_utils._analysis import write_back
    from mtg_utils.card_pool import CardPool

    out = sys.argv[1]
    sample = (
        int(sys.argv[sys.argv.index("--sample") + 1]) if "--sample" in sys.argv else 0
    )
    names = [a[5:] for a in sys.argv[2:] if a.startswith("name=")]
    print(mtg_utils.__file__, flush=True)
    _kit_guard.check_target(mtg_utils)  # the target tree's mtg_utils, not the kit's
    write_back.detach_all()
    pool = CardPool.load(None)
    cards = sorted(
        {r["oracle_id"]: r for r in pool.by_name.values()}.values(),
        key=lambda r: r["name"],
    )
    if sample:
        cards = sorted(
            random.Random(20261202).sample(cards, sample), key=lambda r: r["name"]
        )
    if names:
        cards = [c for c in cards if c["name"] in names]
    t0 = time.time()
    n_rows = n_err = 0

    def make(card: dict) -> dict:
        return card_row(card, BOARDS)

    made = map(make, cards)
    if any(a.startswith("--jobs=") for a in sys.argv):
        import _split  # beside this script

        made = _split.rows(cards, make, _split.jobs_of(sys.argv))
    with gzip.open(out, "wt") as fh:
        # strict: not one card may be missing from the file in silence
        for i, (card, row) in enumerate(zip(cards, made, strict=True)):
            n_rows += len(row["rows"])
            n_err += len(row["errors"])
            for e in row["errors"]:
                print("BAD", card["name"], e[:160], flush=True)
            fh.write(json.dumps(row, sort_keys=True) + "\n")
            if i % 5000 == 0:
                print(i, round(time.time() - t0), n_rows, n_err, flush=True)
    print(
        "done",
        len(cards),
        "rows",
        n_rows,
        "errors",
        n_err,
        round(time.time() - t0),
        flush=True,
    )


if __name__ == "__main__":
    main()
