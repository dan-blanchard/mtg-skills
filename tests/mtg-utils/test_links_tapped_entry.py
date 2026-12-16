"""The price of a land entering tapped (ADR-0070's amendment "the price of a land
entering tapped"): the measured input (``data/tapped_land_price.json``), the read of
the chance a land enters untapped by kind and land-drop turn
(``card_classify.untapped_chance``, beside ``enters_untapped``), and the land's
negative mana link (``ManaLink`` kind ``tapped_entry``) the mana number reads.
Real cards only (``mtg_utils.testkit``); numbers through the public entry
(``mana_made``) on the real boards, each inside a two-sided range around a value
computed by hand (``~/mtg/tuner-work/cause-graph/impact/tapped-land-number/
hand-values.txt``)."""

from __future__ import annotations

import hashlib
import json
from importlib.resources import files

# ── The input: the measurement's own output, byte for byte ─────────────────────


def test_the_data_file_is_the_scripts_byte_for_byte():
    """``data/tapped_land_price.json`` is the output of
    ``impact/tapped-land-price/tapped_land_inputs.py`` over that folder's
    ``price.csv`` and ``conditional.csv``, copied unchanged: its digest is
    pinned."""
    raw = files("mtg_utils").joinpath("data/tapped_land_price.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "cb51ee621a0fa8528d6144e21579b0729e36a3564da757d41cf4e44161cf86d5"
    )


def test_the_input_holds_the_re_derived_figure():
    data = json.loads(
        files("mtg_utils").joinpath("data/tapped_land_price.json").read_text()
    )
    known = data["known_answers"]["use_4_held_out"]
    assert known["value"] == data["price"]["use"]["4"] == 0.612784
    assert known["spent"] == 7427724
    assert known["turns"] == data["price"]["basic_drops"]["4"] == 12121275
    assert data["read"] == "use"
    assert data["boards"] == {
        "limited": "measured",
        "brawl": "carried",
        "commander": "carried",
    }
