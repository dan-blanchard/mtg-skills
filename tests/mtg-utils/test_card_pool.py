"""Tests for CardPool — the one owner of the bulk and every index over it (ADR-0046).

The interface is the test surface: one name-index policy (cheapest priced game-layout
printing, text-bearing preferred, tokens and meld results never), ``by_id`` reaching
tokens, the per-format rarity index, the printing indexes, folded-object resolution,
the Arena alias map, per-process memoization, and the loud no-bulk failure.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import make_arena_card_db

from mtg_utils.arena_card_db import ENV_VAR
from mtg_utils.bulk_loader import clear_memory_cache
from mtg_utils.card_classify import is_meld_result
from mtg_utils.card_pool import CardPool, NoBulkError, is_game_card
from mtg_utils.card_search import filter_records
from mtg_utils.formats import FORMATS
from mtg_utils.testkit import mtgjson_printing, mtgjson_sets, test_card


def _card(name: str, **extra) -> dict:
    base = {
        "id": extra.pop("id", f"id-{name}"),
        "oracle_id": extra.pop("oracle_id", f"oid-{name}"),
        "name": name,
        "layout": "normal",
        "type_line": "Artifact",
        "oracle_text": f"{name} does a thing.",
        "legalities": {"commander": "legal"},
        "prices": {"usd": "1.00"},
    }
    base.update(extra)
    return base


def _bulk(tmp_path: Path, cards: list[dict], name: str = "bulk.json") -> Path:
    path = tmp_path / name
    path.write_text(json.dumps(cards), encoding="utf-8")
    return path


@pytest.fixture(autouse=True)
def _fresh_memo():
    CardPool.clear_memo()
    clear_memory_cache()
    yield
    CardPool.clear_memo()
    clear_memory_cache()


# --- loading -----------------------------------------------------------------------


def test_load_raises_no_bulk_error_naming_the_fix(tmp_path, monkeypatch):
    monkeypatch.setenv("MTG_SKILLS_CACHE_DIR", str(tmp_path / "empty"))
    monkeypatch.setenv("HOME", str(tmp_path / "nohome"))
    with pytest.raises(NoBulkError, match="download-mtgjson"):
        CardPool.load(None)
    with pytest.raises(NoBulkError, match="download-mtgjson"):
        CardPool.load(tmp_path / "missing.json")


def test_load_is_memoized_per_process(tmp_path):
    bulk = _bulk(tmp_path, [_card("Sol Ring")])
    assert CardPool.load(bulk) is CardPool.load(bulk)


def test_identity_tracks_the_bulk_file(tmp_path):
    bulk = _bulk(tmp_path, [_card("Sol Ring")])
    before = CardPool.load(bulk).identity
    assert before != "memory"
    assert CardPool.from_cards([]).identity == "memory"
    # A rewritten bulk (download-mtgjson refresh) changes the identity token.
    _bulk(tmp_path, [_card("Sol Ring"), _card("Arcane Signet")])
    CardPool.clear_memo()
    clear_memory_cache()
    assert CardPool.load(bulk).identity != before


# --- the ONE name-index policy -------------------------------------------------------


def test_by_name_folds_and_keeps_display_name():
    pool = CardPool.from_cards([_card("Lim-Dûl's Vault")])
    assert pool.by_name.get("lim-dul's vault")["name"] == "Lim-Dûl's Vault"
    assert pool.by_name.get("Nope") is None


def test_by_name_prefers_cheapest_priced_printing():
    pool = CardPool.from_cards(
        [
            _card("Sol Ring", id="a", prices={"usd": "9.00"}),
            _card("Sol Ring", id="b", prices={"usd": None}),
            _card("Sol Ring", id="c", prices={"usd": "1.00"}),
        ]
    )
    assert pool.by_name["Sol Ring"]["id"] == "c"


def test_by_name_prefers_a_printing_with_oracle_text_over_a_cheaper_blank():
    # The proxy path's rule folded into the one policy: a text-less placeholder
    # printing never wins the name, however cheap.
    pool = CardPool.from_cards(
        [
            _card("Chaos Orb", id="blank", oracle_text="", prices={"usd": "0.10"}),
            _card("Chaos Orb", id="text", prices={"usd": "500.00"}),
        ]
    )
    assert pool.by_name["Chaos Orb"]["id"] == "text"


def test_by_name_never_serves_tokens_or_memorabilia_but_by_id_does():
    token = _card("Soldier", id="tok", layout="token")
    memo = _card("Memo", id="memo", set_type="memorabilia")
    art = _card("Showcase", id="art", layout="art_series")
    pool = CardPool.from_cards([_card("Real Card"), token, memo, art])
    assert "Real Card" in pool.by_name
    for name in ("Soldier", "Memo", "Showcase"):
        assert name not in pool.by_name
    assert pool.by_id["tok"] is token
    assert pool.by_id["memo"] is memo
    assert not is_game_card(token)


def test_by_name_indexes_every_dfc_face():
    dfc = _card(
        "Bruna, the Fading Light // Brisela, Voice of Nightmares",
        card_faces=[
            {"name": "Bruna, the Fading Light"},
            {"name": "Brisela, Voice of Nightmares"},
        ],
    )
    pool = CardPool.from_cards([dfc])
    assert pool.by_name.get("Bruna, the Fading Light") is dfc
    assert pool.by_name.get("Brisela, Voice of Nightmares") is dfc


# --- rarity index ----------------------------------------------------------------


def test_rarity_index_takes_the_lowest_legal_rarity_and_is_memoized():
    pool = CardPool.from_cards(
        [
            _card("Lightning Bolt", id="a", rarity="rare", games=["arena", "paper"]),
            _card("Lightning Bolt", id="b", rarity="uncommon", games=["arena"]),
            _card("Lightning Bolt", id="c", rarity="common", games=["paper"]),
            _card("Banned One", rarity="common", legalities={"commander": "banned"}),
        ]
    )
    fmt = FORMATS["commander"]
    idx = pool.rarity_index(fmt, arena_only=True)
    assert idx["Lightning Bolt"]["rarity"] == "uncommon"
    assert "Banned One" not in idx
    assert pool.rarity_index(fmt, arena_only=True) is idx
    assert pool.rarity_index(fmt)["Lightning Bolt"]["rarity"] == "common"


# --- printings, folded objects, aliases ---------------------------------------------


def test_printings_keep_every_addable_printing_newest_first():
    old = _card("Sol Ring", id="old", released_at="1993-08-05")
    new = _card("Sol Ring", id="new", released_at="2024-01-01")
    token = _card("Soldier", id="tok", layout="token", oracle_id="oid-tok")
    pool = CardPool.from_cards([old, new, token])
    assert [p["id"] for p in pool.printings_by_oracle["oid-Sol Ring"]] == ["new", "old"]
    assert pool.printing_by_id["old"] is old
    assert "tok" not in pool.printing_by_id


def test_resolve_object_finds_dungeons_emblems_and_meld_results_by_front_face():
    dungeon = _card("Lost Mine of Phandelver", type_line="Dungeon")
    ring = _card("The Ring // The Ring Tempts You", type_line="Emblem // Emblem")
    brisela = test_card("Brisela, Voice of Nightmares")
    bruna = test_card("Bruna, the Fading Light")
    pool = CardPool.from_cards([dungeon, ring, brisela, bruna])
    assert pool.resolve_object("Lost Mine of Phandelver") is dungeon
    assert pool.resolve_object("The Ring") is ring
    assert pool.resolve_object("Brisela, Voice of Nightmares") is brisela
    assert pool.resolve_object("Bruna, the Fading Light") is None
    assert "Lost Mine of Phandelver" in pool.by_name  # addability is by_name's call


# --- meld results: an object, never a card (CR 712.4b, 701.42a) ---------------------


def test_the_pool_serves_no_meld_result_and_every_part():
    # A meld pair's combined back face is no card a deck can hold: the name index,
    # the printing indexes, a set's records and the search gate all drop it, and the
    # folded-object resolver serves it. Its two parts are cards and stay.
    result = test_card("Brisela, Voice of Nightmares")
    parts = [
        test_card("Bruna, the Fading Light"),
        test_card("Gisela, the Broken Blade"),
    ]
    for rec in (result, *parts):
        rec.update(set="emn", prices={"usd": "1.00"})
    result["id"] = "id-result"
    for part in parts:
        part["id"] = f"id-{part['name']}"
    pool = CardPool.from_cards([result, *parts])

    assert not is_game_card(result)
    assert "Brisela, Voice of Nightmares" not in pool.by_name
    assert result["oracle_id"] not in pool.printings_by_oracle
    assert "id-result" not in pool.printing_by_id
    assert pool.by_id["id-result"] is result  # still reachable by printing id
    assert pool.resolve_object("Brisela, Voice of Nightmares") is result
    for part in parts:
        assert is_game_card(part)
        assert pool.by_name[part["name"]] is part
        assert pool.resolve_object(part["name"]) is None
    assert [r["name"] for r in pool.set_records("emn")] == sorted(
        p["name"] for p in parts
    )

    found = filter_records([result, *parts], fmt=FORMATS["commander"], limit=10)
    assert sorted(r["name"] for r in found) == sorted(p["name"] for p in parts)


def _meld_record(name: str, layout: str = "meld", **parts: str) -> dict:
    return {
        "name": name,
        "layout": layout,
        "all_parts": [{"component": c, "name": n} for n, c in parts.items()],
    }


def test_is_meld_result_reads_the_records_own_parts_in_either_shape():
    # The MTGJSON adapter's shape: the result lists its two parts, each part its
    # result.
    assert is_meld_result(
        _meld_record(
            "Zorbo Melded", **{"Zorbo Left": "meld_part", "Zorbo Right": "meld_part"}
        )
    )
    assert not is_meld_result(
        _meld_record("Zorbo Left", **{"Zorbo Melded": "meld_result"})
    )
    # Scryfall's shape: every meld card lists all three, its own entry among them.
    trio = {
        "Zorbo Left": "meld_part",
        "Zorbo Right": "meld_part",
        "Zorbo Melded": "meld_result",
    }
    assert is_meld_result(_meld_record("Zorbo Melded", **trio))
    assert not is_meld_result(_meld_record("Zorbo Left", **trio))
    # Only a meld card can be one; a part list on another layout is not read.
    assert not is_meld_result(
        _meld_record("Zorbo Melded", "normal", **{"Zorbo Left": "meld_part"})
    )
    assert not is_meld_result(_meld_record("Zorbo Alone"))


def test_name_aliases_map_arena_names_to_canonical():
    pool = CardPool.from_cards(
        [
            _card("Masked Meower", printed_name="Skittering Kitten", games=["arena"]),
            _card("Paper Only", printed_name="Ignored", games=["paper"]),
        ]
    )
    assert pool.name_aliases == {"skittering kitten": "masked meower"}


def test_unreleased_ids_is_empty_for_an_ordinary_pool():
    assert CardPool.from_cards([_card("Sol Ring")]).unreleased_ids == frozenset()


class TestRarityIndex:
    def test_finds_lowest_rarity(self, tmp_path):
        cards = [
            {
                "name": "Dual Card",
                "rarity": "rare",
                "legalities": {"commander": "legal"},
            },
            {
                "name": "Dual Card",
                "rarity": "uncommon",
                "legalities": {"commander": "legal"},
            },
        ]
        bulk_path = tmp_path / "bulk.json"
        bulk_path.write_text(json.dumps(cards))
        index = CardPool.load(bulk_path).rarity_index(FORMATS["commander"])
        assert index["dual card"]["rarity"] == "uncommon"

    def test_filters_by_legality(self, tmp_path):
        cards = [
            {
                "name": "Arena Card",
                "rarity": "common",
                "legalities": {"brawl": "legal", "commander": "not_legal"},
            },
            {
                "name": "Arena Card",
                "rarity": "rare",
                "legalities": {"brawl": "legal", "commander": "not_legal"},
            },
        ]
        bulk_path = tmp_path / "bulk.json"
        bulk_path.write_text(json.dumps(cards))
        # Legal in brawl — should find common
        index = CardPool.load(bulk_path).rarity_index(FORMATS["historic_brawl"])
        assert index["arena card"]["rarity"] == "common"
        # Not legal in commander — should be absent
        index = CardPool.load(bulk_path).rarity_index(FORMATS["commander"])
        assert "arena card" not in index

    def test_treats_special_as_rare(self, tmp_path):
        cards = [
            {
                "name": "Special Card",
                "rarity": "special",
                "legalities": {"commander": "legal"},
            },
        ]
        bulk_path = tmp_path / "bulk.json"
        bulk_path.write_text(json.dumps(cards))
        index = CardPool.load(bulk_path).rarity_index(FORMATS["commander"])
        assert index["special card"]["rarity"] == "rare"

    def test_indexes_front_face_of_split_cards(self, tmp_path):
        cards = [
            {
                "name": "Fire // Ice",
                "rarity": "uncommon",
                "legalities": {"commander": "legal"},
            },
        ]
        bulk_path = tmp_path / "bulk.json"
        bulk_path.write_text(json.dumps(cards))
        index = CardPool.load(bulk_path).rarity_index(FORMATS["commander"])
        assert index["fire // ice"]["rarity"] == "uncommon"
        assert index["fire"]["rarity"] == "uncommon"

    def test_draft_set_reprints_count_like_any_printing(self, tmp_path):
        """Without Arena's card database, a J21 reprint is costed like any Arena
        printing: 866 of Arena's 894 J21/JMP printings are craftable. Unholy Heat
        costs a common through its J21 reprint, not the later Special Guests mythic."""
        data = mtgjson_sets(
            mtgjson_printing("Unholy Heat", "J21", "common", ["arena"]),
            mtgjson_printing("Unholy Heat", "SPG", "mythic", ["arena", "paper"]),
        )
        bulk_path = tmp_path / "AllPrintings.json"
        bulk_path.write_text(json.dumps(data))
        index = CardPool.load(bulk_path).rarity_index(
            FORMATS["competitive_brawl"], arena_only=True
        )
        assert index["unholy heat"]["rarity"] == "common"

    def test_arena_card_database_decides_the_rarity(self, tmp_path, monkeypatch):
        """With Arena's card database present, a card it lists costs the lowest
        rarity among its PRIMARY printings. Lightning Bolt's J21 common is not
        primary on Arena, so Bolt costs an uncommon. A card the database doesn't
        list keeps the MTGJSON answer."""
        data = mtgjson_sets(
            mtgjson_printing("Lightning Bolt", "J21", "common", ["arena"]),
            mtgjson_printing(
                "Lightning Bolt", "STA", "uncommon", ["arena", "mtgo", "paper"]
            ),
            mtgjson_printing("Reckless Charge", "J21", "common", ["arena"]),
        )
        bulk_path = tmp_path / "AllPrintings.json"
        bulk_path.write_text(json.dumps(data))
        db = make_arena_card_db(
            tmp_path / "Raw_CardDatabase_x.mtga",
            [
                (test_card("Lightning Bolt")["name"], 2, 0),
                (test_card("Lightning Bolt")["name"], 3, 1),
            ],
        )
        monkeypatch.setenv(ENV_VAR, str(db))
        index = CardPool.load(bulk_path).rarity_index(
            FORMATS["competitive_brawl"], arena_only=True
        )
        assert index["lightning bolt"]["rarity"] == "uncommon"
        assert index["reckless charge"]["rarity"] == "common"

    def test_draft_set_reprint_is_the_fallback_when_it_is_the_only_arena_printing(
        self, tmp_path
    ):
        """Reckless Charge exists on Arena only as its J21 reprint (its MH1 printing
        is paper/MTGO). Deferring to a "real" printing needs one on Arena; with none,
        the J21 printing IS the card's Arena cost, not a reason to report it missing."""
        data = mtgjson_sets(
            mtgjson_printing("Reckless Charge", "J21", "common", ["arena"]),
            mtgjson_printing(
                "Reckless Charge", "MH1", "common", ["mtgo", "paper"], reprint=False
            ),
        )
        bulk_path = tmp_path / "AllPrintings.json"
        bulk_path.write_text(json.dumps(data))
        index = CardPool.load(bulk_path).rarity_index(
            FORMATS["competitive_brawl"], arena_only=True
        )
        assert index["reckless charge"]["rarity"] == "common"


class TestRarityIndexCompetitiveBrawlKey:
    """Competitive Brawl reads its own ``competitivebrawl`` key, which legalizes
    cards ordinary Brawl bans (Force of Will, Mana Drain, ...), bans one of its own
    (Lutri) and bars others only from the command zone.
    The rarity index must honor the same answer ``check_format_legality`` does, or
    ``price-check`` reports owned, legal staples as "illegal or not on Arena"."""

    def _bulk(self, tmp_path):
        # Real records; rarity and availability are the per-printing facts the
        # snapshot omits (ADR-0056).
        cards = [
            {**test_card(name), "rarity": rarity, "games": games}
            for name, rarity, games in (
                ("Force of Will", "mythic", ["arena"]),
                ("Oko, Thief of Crowns", "mythic", ["arena"]),
                ("Lutri, the Spellchaser", "rare", ["arena"]),
                ("Counterspell", "uncommon", ["arena"]),
                ("Black Lotus", "mythic", ["paper"]),
            )
        ]
        bulk_path = tmp_path / "bulk.json"
        bulk_path.write_text(json.dumps(cards))
        return bulk_path

    def test_default_still_excludes_key_banned_cards(self, tmp_path):
        index = CardPool.load(self._bulk(tmp_path)).rarity_index(
            FORMATS["historic_brawl"], arena_only=True
        )
        assert "force of will" not in index
        assert "counterspell" in index

    def test_competitive_brawl_admits_key_banned_cards(self, tmp_path):
        index = CardPool.load(self._bulk(tmp_path)).rarity_index(
            FORMATS["competitive_brawl"], arena_only=True
        )
        assert index["force of will"]["rarity"] == "mythic"
        assert index["counterspell"]["rarity"] == "uncommon"
        # not_legal still means "not in the pool at all".
        assert "black lotus" not in index

    def test_competitive_brawl_own_bans_are_excluded(self, tmp_path):
        # Lutri is Competitive Brawl's one outright ban; Oko is banned only as a
        # commander, so a deck's 99 may craft it.
        index = CardPool.load(self._bulk(tmp_path)).rarity_index(
            FORMATS["competitive_brawl"], arena_only=True
        )
        assert "force of will" in index
        assert "lutri, the spellchaser" not in index
        assert index["oko, thief of crowns"]["rarity"] == "mythic"


def test_set_records_is_one_per_oracle_in_collector_order():
    first = _card("Alpha", set="hob", collector_number="12", id="a12")
    also = _card("Alpha", set="hob", collector_number="300", id="a300")  # a showcase
    other = _card("Beta", set="hob", collector_number="3", id="b3")
    elsewhere = _card("Gamma", set="m21", collector_number="1", id="g1")
    token = _card("Elf", set="thob", layout="token", oracle_id="oid-tok", id="t1")
    pool = CardPool.from_cards([also, elsewhere, first, other, token])
    assert [c["id"] for c in pool.set_records("HOB")] == ["b3", "a12"]
    assert pool.set_records("hob") is pool.set_records("HOB")  # memoized per code
    assert pool.set_records("nope") == []


def test_set_records_collector_order_reads_digits_then_the_raw_string():
    from mtg_utils.card_pool import _collector_key

    order = sorted(
        ["12a", "3", "A-123", "★", "12", "100"],
        key=lambda n: _collector_key({"collector_number": n}),
    )
    assert order == ["3", "12", "12a", "100", "A-123", "★"]


class TestByArenaId:
    """``by_arena_id``: an Arena card id -> every printing carrying it, built through
    the real MTGJSON adapter (mtga-import resolves Player.log ids through it)."""

    def test_arena_ids_index_their_printings(self, tmp_path):
        data = mtgjson_sets(
            mtgjson_printing(
                "Lightning Bolt", "J21", "uncommon", ["arena"], arena_id=72104
            ),
            mtgjson_printing("Lightning Bolt", "A25", "uncommon", ["paper"]),
            mtgjson_printing("Sol Ring", "C21", "uncommon", ["paper"]),
        )
        bulk_path = tmp_path / "AllPrintings.json"
        bulk_path.write_text(json.dumps(data))
        index = CardPool.load(bulk_path).by_arena_id
        assert list(index) == [72104]
        (bolt,) = index[72104]
        assert (bolt["name"], bolt["set"]) == ("Lightning Bolt", "j21")
