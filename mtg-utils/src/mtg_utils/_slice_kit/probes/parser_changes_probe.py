"""parser_changes_probe.py: run by ``slice-kit pre-review`` (``isolation.run_probe``) on a
TARGET tree's code (it imports only that tree's ``mtg_utils``). Every card record of the
card-data the tree's ``PHASE_TAG`` names goes the way every card's record takes
(``trees.corrected_record``); printed is one JSON line: ``looked``, the records asked, and
``changed``, the names of those our own parser (``oracle.read_own_words``) changes."""

import json

from mtg_utils import _phase
from mtg_utils._card_ir import oracle, trees


def main() -> None:
    data = json.loads(_phase._card_data_path().read_text())
    records = [
        r
        for r in (data.values() if isinstance(data, dict) else data)
        if isinstance(r, dict) and r.get("name")
    ]
    changed: set[str] = set()
    real = oracle.read_own_words

    def spied(rec: dict) -> dict:
        after = real(rec)
        if after is not rec and after != rec:
            changed.add(rec["name"])
        return after

    oracle.read_own_words = spied  # ``corrected_record`` imports it at each call
    for rec in records:
        trees.corrected_record(rec)
    print(json.dumps({"looked": len(records), "changed": sorted(changed)}))


if __name__ == "__main__":
    main()
