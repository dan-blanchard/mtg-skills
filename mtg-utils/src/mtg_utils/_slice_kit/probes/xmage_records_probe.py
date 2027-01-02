"""xmage_records_probe.py: run by ``xmage-kit compare`` (``isolation.run_probe``) on a
TARGET tree's code (it imports only that tree's ``mtg_utils``). The argument is a JSON
file with the names of XMage's card files (``_xmage.source.card_key``); printed is one
JSON line for each card of the card-data the tree's ``PHASE_TAG`` names that bears one:
its faces' records, each the way every card's record goes
(``trees.corrected_record``)."""

import json
import re
import sys
import unicodedata
from pathlib import Path

from mtg_utils import _phase
from mtg_utils._card_ir import trees


def card_key(name: str) -> str:
    """``_xmage.source.card_key``, which the target tree may not have."""
    plain = unicodedata.normalize("NFKD", name.replace("Æ", "Ae").replace("æ", "ae"))
    return re.sub(r"[^a-z0-9]", "", plain.encode("ascii", "ignore").decode().lower())


def main() -> None:
    wanted = set(json.loads(Path(sys.argv[1]).read_text()))
    for blob in trees._record_blobs(_phase._card_data_path()).values():
        faces = json.loads(blob)
        keys = [card_key(face["name"]) for face in faces]
        if wanted.intersection((*keys, "".join(keys), "".join(reversed(keys)))):
            print(json.dumps([trees.corrected_record(face) for face in faces]))


if __name__ == "__main__":
    main()
