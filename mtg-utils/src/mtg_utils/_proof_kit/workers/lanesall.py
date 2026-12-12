"""Reviewer copy of terms-1/lanes.py over the WHOLE bulk (legality filter dropped). Terms slice 1, lanes identical (slice 2e's lanes.py over the WHOLE
Commander-legal pool, not a sample): the production ``extract_signals`` (every
signal's key, scope, subject, confidence and text) and ``card_classify``'s
answers (``own_land_colors(strict=True)``, ``mana_source``, ``color_sources``,
``is_land``, ``is_creature``, ``land_fetch_profile``) plus two tuner reads, as
JSON so two trees' runs can be diffed.

    (the kit's runner: _proof_kit.dump.run_worker) lanesall.py <out.json>
"""

import json
import sys
import time

import _kit_guard  # the kit's own guard, beside this script (never the target's)

_kit_guard.check()  # before any import of mtg_utils: refuses an unsafe cache
import mtg_utils
from mtg_utils import card_classify as cc
from mtg_utils._analysis import write_back
from mtg_utils._analysis.card_reads import makes_tokens_repeatedly
from mtg_utils._analysis.signals import extract_signals
from mtg_utils._tuner.metrics import limited_closer_reason
from mtg_utils.card_pool import CardPool
from mtg_utils.formats import get_format

print(mtg_utils.__file__, flush=True)
_kit_guard.check_target(mtg_utils)  # the target tree's mtg_utils, not the kit's
OUT = sys.argv[1]
t0 = time.time()
write_back.detach_all()
pool = CardPool.load(None)
fmt = get_format("commander")
legal = sorted(
    {r["oracle_id"]: r for r in pool.by_name.values()}.values(),
    key=lambda r: r["name"],
)
basics = [pool.by_name[n] for n in ("Plains", "Island", "Swamp", "Mountain", "Forest")]
deck = cc.DeckLands.of(basics, identity="WUBRG")
lim = get_format("sealed").game()


def sig(s) -> str:
    return "|".join(
        str(getattr(s, f, ""))
        for f in ("key", "scope", "subject", "confidence", "text")
    )


def safe(fn):
    try:
        return fn()
    except Exception as exc:  # noqa: BLE001
        return f"ERR {type(exc).__name__}: {exc}"


out = {}
for i, card in enumerate(legal):
    out[card["name"]] = {
        "signals": safe(lambda: sorted({sig(s) for s in extract_signals(card)})),
        "cc": safe(
            lambda: [
                sorted(cc.own_land_colors(card, deck, strict=True)),
                repr(cc.mana_source(card, deck)),
                sorted(cc.color_sources(card)),
                cc.is_land(card),
                cc.is_creature(card),
                repr(cc.land_fetch_profile(card)),
            ]
        ),
        "tuner": safe(
            lambda: [
                makes_tokens_repeatedly(card),
                repr(limited_closer_reason(card, game=lim)),
            ]
        ),
    }
    if i % 4000 == 0:
        print(i, round(time.time() - t0), flush=True)
json.dump(out, open(OUT, "w"), indent=0, sort_keys=True)
print("done", len(out), round(time.time() - t0), flush=True)
