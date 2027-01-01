"""THE COVERAGE ROWS: one row per ABILITY UNIT of every card the bulk's ``by_name`` holds
(one per oracle_id, the cards and order of ``facts.py``), with the links each family
builds FROM THAT UNIT'S OWN instructions and each link's number on the Brawl board. A
readout (``proof-kit coverage``, ``_proof_kit/coverage.py``): it gates nothing, and the
verdict does not compare it. One JSON line per card, so two trees compare line by line.

The row of one card, its shape and THE REGISTRY of families it reads (one row a
family: its link function, its counted links and number, its status and unit readers,
its role) are the TARGET tree's: ``mtg_utils._analysis.links.families`` (``card_row``,
``FAMILIES``, ``CARD_FAMILIES``), the neutral module the value readout reads too
(ADR-0073's amendment "the value readout"), so a new family is declared once, in the
tree whose numbers it reads. A target older than that registry has no
``families``: this worker refuses it, and its rows are made by its own checkout's kit.

    (the kit's runner: _proof_kit.dump.run_worker) coverage.py <out.jsonl.gz>
        [board=limited|brawl|commander] [name=<card> ...] [--jobs=N]

``--jobs=N`` over 1 shares the cards out over N processes (``_split.py``): the same file.
"""

from __future__ import annotations

if __name__ == "__main__":
    import _kit_guard  # the kit's own guard, beside this script (never the target's)

    _kit_guard.check()  # before any import of mtg_utils: refuses an unsafe cache

import gzip
import json
import sys
import time

import mtg_utils

try:  # the target's registry (its rows on its own numbers)
    from mtg_utils._analysis.links.families import card_row
except ImportError:  # pragma: no cover - a target older than the registry
    sys.exit(
        "coverage.py: the target has no mtg_utils._analysis.links.families (older "
        "than the families registry): add its rows with its own checkout's kit"
    )

__all__ = ["card_row", "main"]


def main(argv: list[str]) -> None:
    from mtg_utils._analysis import write_back
    from mtg_utils.card_pool import CardPool

    out = argv[0]
    names = {a[5:] for a in argv[1:] if a.startswith("name=")}
    board = next((a[6:] for a in argv[1:] if a.startswith("board=")), "brawl")
    if board == "brawl":  # the target's own default, ``families.COVERAGE_BOARD``
        on: tuple = ()
    else:
        from mtg_utils._analysis.links.impact import BOARDS

        on = (BOARDS[board],)
    print(mtg_utils.__file__, flush=True)
    _kit_guard.check_target(mtg_utils)  # the target tree's mtg_utils, not the kit's
    write_back.detach_all()
    pool = CardPool.load(None)
    cards = sorted(
        {r["oracle_id"]: r for r in pool.by_name.values()}.values(),
        key=lambda r: r["name"],
    )
    if names:
        cards = [c for c in cards if c["name"] in names]
    t0 = time.time()
    n_units = n_bad = 0

    def make(card: dict) -> dict:
        try:
            row = card_row(card, *on)
        except Exception as exc:  # noqa: BLE001
            row = {
                "name": card["name"],
                "error": f"ERR {type(exc).__name__}: {str(exc)[:200]}",
            }
        row["board"] = board
        return row

    made = map(make, cards)
    if any(a.startswith("--jobs=") for a in argv):
        import _split  # beside this script

        made = _split.rows(cards, make, _split.jobs_of(argv))
    with gzip.open(out, "wt") as fh:
        # strict: not one card may be missing from the file in silence
        for i, (_, row) in enumerate(zip(cards, made, strict=True)):
            if row.get("error") or row.get("errors"):
                n_bad += 1
            n_units += len(row.get("units") or ())
            fh.write(json.dumps(row, sort_keys=True) + "\n")
            if i % 5000 == 0:
                print(i, round(time.time() - t0), n_units, n_bad, flush=True)
    print(
        "done",
        len(cards),
        "units",
        n_units,
        "with an error",
        n_bad,
        round(time.time() - t0),
        flush=True,
    )


if __name__ == "__main__":
    main(sys.argv[1:])
