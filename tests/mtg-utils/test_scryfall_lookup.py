"""Tests for Scryfall card lookup."""

import json
from pathlib import Path

import click
import pytest
from click.testing import CliRunner

from mtg_utils import _scryfall
from mtg_utils.card_pool import CardPool
from mtg_utils.scryfall_lookup import (
    build_digest,
    display_fields,
    lookup_cards,
    lookup_single,
    main,
)
from mtg_utils.testkit import test_card


class TestLookupSingle:
    def test_finds_card_by_exact_name(self, sample_bulk_data):
        result = lookup_single("Viscera Seer", bulk_path=sample_bulk_data)
        assert result is not None
        assert result["name"] == "Viscera Seer"
        assert (
            result["oracle_text"]
            == "Sacrifice a creature: Scry 1. (Look at the top card of your library. You may put that card on the bottom.)"
        )
        assert result["mana_cost"] == "{B}"
        assert result["cmc"] == 1.0
        assert result["game_changer"] is False

    def test_lookup_preserves_edhrec_rank(self, sample_bulk_data):
        # The tuner's card-quality / fringe logic reads edhrec_rank; hydration must
        # carry it through (it was silently dropped from CARD_FIELDS, making every
        # hydrated card look unranked → fringe → wrongly cut by the swap proposer).
        result = lookup_single("Viscera Seer", bulk_path=sample_bulk_data)
        assert result["edhrec_rank"] == 253

    def test_lookup_preserves_power_and_toughness(self, sample_bulk_data):
        # The MTGJSON adapter maps power/toughness, but CARD_FIELDS used to drop
        # them, leaving every hydrated card blind to creature size. That is merely
        # awkward for Commander and disqualifying for Limited, where P/T is the
        # single most important stat — it forced a manual bulk-data stream to
        # recover 67 cards' bodies during a Sealed build.
        result = lookup_single("Viscera Seer", bulk_path=sample_bulk_data)
        assert result["power"] == "1"
        assert result["toughness"] == "1"

        korvold = lookup_single("Korvold, Fae-Cursed King", bulk_path=sample_bulk_data)
        assert korvold["power"] == "4"
        assert korvold["toughness"] == "4"

    def test_double_faced_card_keeps_its_faces(self, sample_bulk_data):
        # The adapter writes top-level P/T only for {flip, adventure}; transform,
        # modal_dfc and meld carry power/toughness/mana_cost/colors ONLY on
        # card_faces. Projecting P/T without card_faces therefore left every MDFC
        # blind to size anyway, and killed playtest._card_pips's card_faces
        # fallback (its docstring exists to stop MDFC pools under-reporting screw).
        result = lookup_single("Blackbloom Rogue", bulk_path=sample_bulk_data)
        assert result is not None
        assert "power" not in result, "top-level P/T is absent on an MDFC"
        faces = result["card_faces"]
        assert faces[0]["power"] == "2"
        assert faces[0]["toughness"] == "3"
        assert faces[0]["mana_cost"] == "{2}{B}"

    def test_noncreature_has_no_power_or_toughness_keys(self, sample_bulk_data):
        # ONE record shape (ADR-0046): the bulk's own record, keys absent when the
        # card has no such field — the same shape the hub joins, never a None-filled
        # projection. Only the terminal projection (display_fields) None-fills.
        result = lookup_single("Rhystic Study", bulk_path=sample_bulk_data)
        assert "power" not in result
        assert "toughness" not in result
        shown = display_fields(result)
        assert shown["power"] is None
        assert shown["toughness"] is None

    def test_finds_split_card_by_full_name(self, sample_bulk_data):
        result = lookup_single("Fire // Ice", bulk_path=sample_bulk_data)
        assert result is not None
        assert result["name"] == "Fire // Ice"

    def test_finds_split_card_by_front_face(self, sample_bulk_data):
        result = lookup_single("Fire", bulk_path=sample_bulk_data)
        assert result is not None
        assert result["name"] == "Fire // Ice"

    def test_identifies_game_changer(self, sample_bulk_data):
        result = lookup_single("Rhystic Study", bulk_path=sample_bulk_data)
        assert result is not None
        assert result["game_changer"] is True

    def test_a_meld_result_answers_from_the_pools_object_record(
        self, tmp_path, scryfall_wire
    ):
        # The bulk holds a meld result as an object (never a card): no miss, so no
        # Scryfall call; its text is a fair question.
        name = "Brisela, Voice of Nightmares"
        bulk = tmp_path / "bulk.json"
        bulk.write_text(json.dumps([{**test_card(name), "id": "id-r"}]), "utf-8")
        result = lookup_single(name, bulk_path=bulk)
        assert scryfall_wire.sent == []
        assert result is not None
        assert result["name"] == name
        assert result["oracle_text"] == test_card(name)["oracle_text"]
        assert lookup_single(name, pool=CardPool.load(bulk)) is result

    def test_api_fallback_when_not_in_bulk(self, sample_bulk_data, scryfall_wire):
        scryfall_wire.route(
            "/cards/named",
            {
                "id": "newly-printed-card-id",
                "name": "Newly Printed Card",
                "oracle_text": "Does something new.",
                "mana_cost": "{2}{W}",
                "cmc": 3.0,
                "type_line": "Creature — Human",
                "keywords": [],
                "colors": ["W"],
                "color_identity": ["W"],
                "legalities": {"commander": "legal"},
                "prices": {"usd": "1.00", "usd_foil": "3.00"},
                "game_changer": False,
            },
        )

        result = lookup_single("Newly Printed Card", bulk_path=sample_bulk_data)

        assert result is not None
        assert result["id"] == "newly-printed-card-id"
        assert result["name"] == "Newly Printed Card"
        assert scryfall_wire.urls() == [
            "https://api.scryfall.com/cards/named?fuzzy=Newly+Printed+Card"
        ]

    def test_returns_none_when_not_found(self, sample_bulk_data, scryfall_wire):
        scryfall_wire.route("/cards/named", (404, b'{"object": "error"}'))

        result = lookup_single("Totally Fake Card", bulk_path=sample_bulk_data)

        assert result is None


class TestLookupBatch:
    def test_looks_up_multiple_cards(self, sample_bulk_data, tmp_path):
        names_path = tmp_path / "names.json"
        names_path.write_text(json.dumps(["Viscera Seer", "Sol Ring", "Blood Artist"]))

        results, cache_path, _ = lookup_cards(
            names_path, bulk_path=sample_bulk_data, cache_dir=tmp_path / "cache"
        )
        assert len(results) == 3
        result_names = {r["name"] for r in results}
        assert result_names == {"Viscera Seer", "Sol Ring", "Blood Artist"}
        assert cache_path.exists()
        assert cache_path.is_absolute()

    def test_caches_results(self, sample_bulk_data, tmp_path):
        names_path = tmp_path / "names.json"
        names_path.write_text(json.dumps(["Viscera Seer", "Sol Ring"]))
        cache_dir = tmp_path / "cache"

        # First call — populates cache
        results1, path1, _ = lookup_cards(
            names_path, bulk_path=sample_bulk_data, cache_dir=cache_dir
        )
        assert len(results1) == 2

        # Second call with the SAME bulk_path reads from cache. (Cache key
        # now includes bulk_path by mtime+size, so swapping bulk files
        # correctly busts the cache — verified separately below.)
        results2, path2, _ = lookup_cards(
            names_path, bulk_path=sample_bulk_data, cache_dir=cache_dir
        )
        assert results2 == results1
        assert path2 == path1

    def test_cache_key_busted_by_bulk_data_change(self, sample_bulk_data, tmp_path):
        """A different bulk data file must land at a different cache path."""
        names_path = tmp_path / "names.json"
        names_path.write_text(json.dumps(["Viscera Seer"]))
        cache_dir = tmp_path / "cache"

        _, path1, _ = lookup_cards(
            names_path, bulk_path=sample_bulk_data, cache_dir=cache_dir
        )

        # Duplicate the bulk data to a new file with a different path
        alt_bulk = tmp_path / "alt-bulk.json"
        alt_bulk.write_bytes(sample_bulk_data.read_bytes())

        _, path2, _ = lookup_cards(names_path, bulk_path=alt_bulk, cache_dir=cache_dir)

        # Different bulk_path → different mtime → different cache key
        assert path1 != path2

    def test_corrupt_cache_is_recomputed(self, sample_bulk_data, tmp_path):
        """A truncated/corrupt cache file is unlinked and recomputed."""
        names_path = tmp_path / "names.json"
        names_path.write_text(json.dumps(["Viscera Seer"]))
        cache_dir = tmp_path / "cache"

        # First call populates the cache
        _, path1, _ = lookup_cards(
            names_path, bulk_path=sample_bulk_data, cache_dir=cache_dir
        )
        assert path1.exists()

        # Corrupt it
        path1.write_text("not valid json")

        # Second call notices, unlinks, recomputes
        results, path2, _ = lookup_cards(
            names_path, bulk_path=sample_bulk_data, cache_dir=cache_dir
        )
        assert results[0]["name"] == "Viscera Seer"
        assert path2 == path1
        # File is now valid JSON again
        json.loads(path2.read_text())

    def test_a_batch_file_lives_a_day_and_expired_ones_are_pruned(
        self, sample_bulk_data, tmp_path
    ):
        import os

        from mtg_utils.scryfall_lookup import BATCH_CACHE_SECONDS

        names_path = tmp_path / "names.json"
        names_path.write_text(json.dumps(["Viscera Seer"]))
        cache_dir = tmp_path / "cache"
        _, path, _ = lookup_cards(
            names_path, bulk_path=sample_bulk_data, cache_dir=cache_dir
        )
        stale = cache_dir / "hydrated-0000000000000000.json"
        stale.write_text("[]")
        old = path.stat().st_mtime - BATCH_CACHE_SECONDS - 60
        for p in (path, stale):
            os.utime(p, (old, old))
        path.write_text("[]")  # an expired file is not served...
        os.utime(path, (old, old))

        results, again, _ = lookup_cards(
            names_path, bulk_path=sample_bulk_data, cache_dir=cache_dir
        )
        assert again == path
        assert results[0]["name"] == "Viscera Seer"  # ...it is rebuilt
        assert path.stat().st_mtime > old
        assert not stale.exists()  # and another expired file is pruned

    def test_empty_cache_dir_falls_back_to_default(self, sample_bulk_data, tmp_path):
        """An empty-string cache_dir is treated as unset, not as CWD."""
        names_path = tmp_path / "names.json"
        names_path.write_text(json.dumps(["Viscera Seer"]))

        # Simulate an empty-string --cache-dir coming from a misconfigured
        # shell variable. Click would construct Path("") which is a real
        # footgun the scryfall_lookup guard handles.
        empty = Path("")  # noqa: PTH201 — intentional test of the guard
        _, path, _ = lookup_cards(
            names_path,
            bulk_path=sample_bulk_data,
            cache_dir=empty,
        )
        # The Scryfall cache's lookup/ dir (redirected under tests), never $TMPDIR.
        assert path.parent == (_scryfall.cache_dir() / "lookup").resolve()

    def test_includes_not_found_as_none(
        self, sample_bulk_data, tmp_path, scryfall_wire
    ):
        names_path = tmp_path / "names.json"
        names_path.write_text(json.dumps(["Viscera Seer", "Totally Fake Card"]))
        scryfall_wire.route("/cards/named", (404, b"{}"))

        results, _, _ = lookup_cards(
            names_path, bulk_path=sample_bulk_data, cache_dir=tmp_path / "cache"
        )

        found = [r for r in results if r is not None]
        assert len(found) == 1

    def test_a_scryfall_error_on_one_name_is_that_name_missing(
        self, sample_bulk_data, tmp_path, scryfall_wire
    ):
        # One 503 on the cache-miss path lands the name in ``missing`` instead of
        # aborting the batch, and the batch is not cached, so a rerun retries it.
        names_path = tmp_path / "names.json"
        names_path.write_text(json.dumps(["Viscera Seer", "Brand New Card"]))
        cache_dir = tmp_path / "cache"
        scryfall_wire.route("/cards/named", (503, b"Server Error"))

        results, cache_path, names = lookup_cards(
            names_path, bulk_path=sample_bulk_data, cache_dir=cache_dir
        )

        assert [r["name"] if r else None for r in results] == ["Viscera Seer", None]
        assert build_digest(results, names)["missing"] == ["Brand New Card"]
        assert not cache_path.exists()


class TestLookupBatchDeckJSON:
    def test_refuses_a_deck_json_and_names_deck_hydrate(
        self, sample_bulk_data, tmp_path
    ):
        # ADR-0046: a deck hydrates itself through its sidecar; the batch tool serves
        # name lists (candidate verification) only.
        deck_json = {
            "commanders": [{"name": "Korvold, Fae-Cursed King", "quantity": 1}],
            "cards": [{"name": "Sol Ring", "quantity": 1}],
        }
        batch_path = tmp_path / "deck.json"
        batch_path.write_text(json.dumps(deck_json))

        with pytest.raises(click.ClickException, match="deck-hydrate"):
            lookup_cards(
                batch_path, bulk_path=sample_bulk_data, cache_dir=tmp_path / "cache"
            )

    def test_accepts_a_cube_json(self, sample_bulk_data, tmp_path):
        # cube-wizard hydrates its cube JSON here (ADR-0046 scoped cube-wizard out
        # of the deck seam); only a parsed DECK is turned away.
        cube = {
            "name": "Test Cube",
            "cards": [{"name": "Sol Ring", "quantity": 1}],
            # a commander / PDH cube's commanders live in their own pool
            "commander_pool": [{"name": "Thrasios, Triton Hero", "quantity": 1}],
        }
        batch_path = tmp_path / "cube.json"
        batch_path.write_text(json.dumps(cube))
        results, _cache, names = lookup_cards(
            batch_path, bulk_path=sample_bulk_data, cache_dir=tmp_path / "cache"
        )
        assert names == ["Sol Ring", "Thrasios, Triton Hero"]
        assert results[0] is not None
        assert results[0]["name"] == "Sol Ring"

    def test_still_accepts_name_list(self, sample_bulk_data, tmp_path):
        names_path = tmp_path / "names.json"
        names_path.write_text(json.dumps(["Viscera Seer", "Sol Ring"]))

        results, _, _ = lookup_cards(
            names_path, bulk_path=sample_bulk_data, cache_dir=tmp_path / "cache"
        )
        assert len(results) == 2


class TestRarityField:
    def test_lookup_includes_scryfall_card_id(self, sample_bulk_data):
        result = lookup_single("Sol Ring", bulk_path=sample_bulk_data)
        assert result["id"] == "ddd-sol-ring"

    def test_lookup_keeps_rarity(self, tmp_path):
        bulk_path = tmp_path / "bulk.json"
        bulk_path.write_text(
            json.dumps([{**test_card("Sol Ring"), "rarity": "uncommon", "prices": {}}])
        )
        result = lookup_single("Sol Ring", bulk_path=bulk_path)
        assert result["rarity"] == "uncommon"
        assert "rarity" in display_fields(result)


class TestBulkIndexCheapestPrinting:
    def test_prefers_cheapest_printing(self, tmp_path):
        cards = [
            {
                **test_card("Steam Vents"),
                "prices": {"usd": "1300.00", "usd_foil": None},
            },
            {
                **test_card("Steam Vents"),
                "prices": {"usd": "13.00", "usd_foil": "20.00"},
            },
        ]
        bulk_path = tmp_path / "bulk.json"
        bulk_path.write_text(json.dumps(cards))
        index = CardPool.load(bulk_path).by_name
        assert float(index["steam vents"]["prices"]["usd"]) == 13.00

    def test_prefers_priced_over_null(self, tmp_path):
        cards = [
            {**test_card("Sol Ring"), "prices": {"usd": None, "usd_foil": None}},
            {**test_card("Sol Ring"), "prices": {"usd": "1.50", "usd_foil": "5.00"}},
        ]
        bulk_path = tmp_path / "bulk.json"
        bulk_path.write_text(json.dumps(cards))
        index = CardPool.load(bulk_path).by_name
        assert float(index["sol ring"]["prices"]["usd"]) == 1.50

    def test_skips_tokens(self, tmp_path):
        cards = [
            {
                "name": "Soldier",
                "layout": "token",
                "legalities": {},
                "prices": {"usd": None},
            },
            {
                "name": "Real Card",
                "legalities": {"commander": "legal"},
                "prices": {"usd": "1.00"},
            },
        ]
        bulk_path = tmp_path / "bulk.json"
        bulk_path.write_text(json.dumps(cards))
        index = CardPool.load(bulk_path).by_name
        assert "soldier" not in index
        assert "real card" in index

    def test_standalone_wins_front_face_key_over_split(self, tmp_path):
        """Looking up 'Bind' should return the standalone card, not 'Bind // Liberate'."""
        cards = [
            {**test_card("Bind // Liberate"), "prices": {"usd": "0.50"}},
            # the real standalone Bind, a near miss on the split card's front face
            {**test_card("Bind"), "prices": {"usd": "1.00"}},
        ]
        bulk_path = tmp_path / "bulk.json"
        bulk_path.write_text(json.dumps(cards))
        index = CardPool.load(bulk_path).by_name
        assert index["bind"]["name"] == "Bind"
        assert index["bind // liberate"]["name"] == "Bind // Liberate"

    def test_split_front_face_alias_when_no_standalone(self, tmp_path):
        """Looking up 'Fire' should return 'Fire // Ice' when no standalone 'Fire' exists."""
        cards = [
            {**test_card("Fire // Ice"), "prices": {"usd": "0.25"}},
        ]
        bulk_path = tmp_path / "bulk.json"
        bulk_path.write_text(json.dumps(cards))
        index = CardPool.load(bulk_path).by_name
        assert index["fire"]["name"] == "Fire // Ice"
        assert index["fire // ice"]["name"] == "Fire // Ice"


_WIRE_CARD = {
    "id": "wire-card-id",
    "name": "Viscera Seer",
    "oracle_text": "From the wire.",
    "mana_cost": "{B}",
    "cmc": 1.0,
    "type_line": "Creature — Vampire Wizard",
    "keywords": [],
    "colors": ["B"],
    "color_identity": ["B"],
    "legalities": {"commander": "legal"},
    "prices": {"usd": "9.99"},
    "game_changer": False,
}


class TestCLILocalFirst:
    """Without ``--bulk-data`` the CLI reads the downloaded bulk when there is one,
    and asks Scryfall only for a name it doesn't hold (or under ``--online``)."""

    @pytest.fixture
    def bulk(self, monkeypatch, sample_bulk_data):
        monkeypatch.setattr(
            "mtg_utils.scryfall_lookup.default_bulk_path", lambda: sample_bulk_data
        )
        return sample_bulk_data

    @pytest.fixture
    def no_bulk(self, monkeypatch):
        monkeypatch.setattr("mtg_utils.scryfall_lookup.default_bulk_path", lambda: None)

    def test_a_single_name_is_read_from_the_downloaded_bulk(self, bulk, scryfall_wire):
        result = CliRunner().invoke(main, ["Viscera Seer"])
        assert result.exit_code == 0, result.output
        assert json.loads(result.output)["name"] == "Viscera Seer"
        assert scryfall_wire.urls() == []

    def test_a_name_the_bulk_lacks_is_asked_of_scryfall(self, bulk, scryfall_wire):
        scryfall_wire.route(
            "/cards/named", {**_WIRE_CARD, "name": "Newly Printed Card"}
        )
        result = CliRunner().invoke(main, ["Newly Printed Card"])
        assert result.exit_code == 0, result.output
        assert json.loads(result.output)["name"] == "Newly Printed Card"
        assert len(scryfall_wire.urls()) == 1

    def test_online_skips_the_bulk(self, bulk, scryfall_wire):
        scryfall_wire.route("/cards/named", _WIRE_CARD)
        result = CliRunner().invoke(main, ["Viscera Seer", "--online"])
        assert result.exit_code == 0, result.output
        assert json.loads(result.output)["oracle_text"] == "From the wire."
        assert len(scryfall_wire.urls()) == 1

    def test_with_no_bulk_downloaded_scryfall_is_asked(self, no_bulk, scryfall_wire):
        scryfall_wire.route("/cards/named", _WIRE_CARD)
        result = CliRunner().invoke(main, ["Viscera Seer"])
        assert result.exit_code == 0, result.output
        assert json.loads(result.output)["oracle_text"] == "From the wire."

    def test_a_batch_reads_the_downloaded_bulk_too(self, bulk, tmp_path, scryfall_wire):
        names = tmp_path / "names.json"
        names.write_text(json.dumps(["Viscera Seer", "Sol Ring"]))
        result = CliRunner().invoke(
            main, ["--batch", str(names), "--cache-dir", str(tmp_path / "cache")]
        )
        assert result.exit_code == 0, result.output
        assert json.loads(result.output)["missing"] == []
        assert scryfall_wire.urls() == []

    def test_online_and_bulk_data_together_is_a_usage_error(self, sample_bulk_data):
        result = CliRunner().invoke(
            main, ["Viscera Seer", "--online", "--bulk-data", str(sample_bulk_data)]
        )
        assert result.exit_code == 2
        assert "mutually exclusive" in result.output


class TestCLI:
    def test_single_card_output(self, sample_bulk_data):
        runner = CliRunner()
        result = runner.invoke(
            main, ["Viscera Seer", "--bulk-data", str(sample_bulk_data)]
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["name"] == "Viscera Seer"

    def test_batch_output_is_envelope(self, sample_bulk_data, tmp_path):
        names_path = tmp_path / "names.json"
        names_path.write_text(json.dumps(["Viscera Seer", "Sol Ring", "Command Tower"]))
        cache_dir = tmp_path / "cache"

        runner = CliRunner()
        result = runner.invoke(
            main,
            [
                "--batch",
                str(names_path),
                "--bulk-data",
                str(sample_bulk_data),
                "--cache-dir",
                str(cache_dir),
            ],
        )
        assert result.exit_code == 0, result.output

        envelope = json.loads(result.output)
        assert set(envelope.keys()) == {"cache_path", "card_count", "missing", "digest"}
        assert envelope["card_count"] == 3
        assert envelope["missing"] == []
        assert "categories" in envelope["digest"]
        assert "avg_cmc_nonland" in envelope["digest"]
        assert "curve" in envelope["digest"]

        # The envelope should be small — no per-card data, just aggregates.
        assert "oracle_text" not in result.output
        assert len(result.output) < 1500  # ~400 bytes typical, 1500 is generous

        # The cache file at cache_path must exist and contain the full
        # hydrated card list with all CARD_FIELDS per card.
        cache_path = Path(envelope["cache_path"])
        assert cache_path.exists()
        assert cache_path.is_absolute()
        cached = json.loads(cache_path.read_text())
        assert len(cached) == 3
        viscera = next(c for c in cached if c["name"] == "Viscera Seer")
        assert (
            viscera["oracle_text"]
            == "Sacrifice a creature: Scry 1. (Look at the top card of your library. You may put that card on the bottom.)"
        )
        assert viscera["mana_cost"] == "{B}"

        # produced_mana field survives the projection (regression: was being
        # stripped, which broke land-color detection in downstream tools).
        cmd_tower = next(c for c in cached if c["name"] == "Command Tower")
        assert cmd_tower["produced_mana"] == ["B", "G", "R", "U", "W"]
        sol_ring = next(c for c in cached if c["name"] == "Sol Ring")
        assert sol_ring["produced_mana"] == ["C"]

    def test_batch_envelope_lists_missing_cards(
        self, sample_bulk_data, tmp_path, scryfall_wire
    ):
        names_path = tmp_path / "names.json"
        names_path.write_text(
            json.dumps(["Viscera Seer", "Totally Fake Card", "Sol Ring"])
        )
        cache_dir = tmp_path / "cache"
        scryfall_wire.route("/cards/named", (404, b"{}"))

        runner = CliRunner()
        result = runner.invoke(
            main,
            [
                "--batch",
                str(names_path),
                "--bulk-data",
                str(sample_bulk_data),
                "--cache-dir",
                str(cache_dir),
            ],
        )

        assert result.exit_code == 0, result.output
        envelope = json.loads(result.output)
        assert envelope["missing"] == ["Totally Fake Card"]
        assert envelope["card_count"] == 3  # total, including the missing one

    def test_batch_envelope_categorizes_deck(self, sample_bulk_data, tmp_path):
        names_path = tmp_path / "names.json"
        # Mix of creature, artifact, land, instant, sorcery, enchantment
        names_path.write_text(
            json.dumps(
                [
                    "Viscera Seer",  # creature
                    "Sol Ring",  # artifact
                    "Command Tower",  # land
                    "Deadly Rollick",  # instant
                    "Cultivate",  # sorcery
                    "Dictate of Erebos",  # enchantment
                ]
            )
        )
        cache_dir = tmp_path / "cache"

        runner = CliRunner()
        result = runner.invoke(
            main,
            [
                "--batch",
                str(names_path),
                "--bulk-data",
                str(sample_bulk_data),
                "--cache-dir",
                str(cache_dir),
            ],
        )
        assert result.exit_code == 0, result.output
        envelope = json.loads(result.output)
        cats = envelope["digest"]["categories"]
        assert cats["creatures"] >= 1
        assert cats["artifacts"] >= 1
        assert cats["lands"] >= 1
        assert cats["instants"] >= 1
        assert cats["sorceries"] >= 1
        assert cats["enchantments"] >= 1


class TestBuildDigest:
    def test_classifies_types(self):
        results = [
            test_card("Forest"),
            test_card("Llanowar Elves"),
            test_card("Counterspell"),
        ]
        digest = build_digest(results, ["Forest", "Llanowar Elves", "Counterspell"])
        assert digest["categories"]["lands"] == 1
        assert digest["categories"]["creatures"] == 1
        assert digest["categories"]["instants"] == 1
        assert digest["missing"] == []

    def test_missing_cards_populate_missing_list(self):
        results = [
            test_card("Forest"),
            None,
        ]
        digest = build_digest(results, ["Forest", "Bogus"])
        assert digest["missing"] == ["Bogus"]
        assert digest["categories"]["lands"] == 1

    def test_avg_cmc_excludes_lands(self):
        results = [
            test_card("Forest"),
            {"name": "Creature", "type_line": "Creature", "cmc": 4},
            {"name": "Instant", "type_line": "Instant", "cmc": 2},
        ]
        digest = build_digest(results, ["Forest", "Creature", "Instant"])
        assert digest["avg_cmc_nonland"] == 3.0  # (4+2)/2

    def test_curve_bucketing(self):
        results = [
            {"name": "A", "type_line": "Creature", "cmc": 1},
            {"name": "B", "type_line": "Creature", "cmc": 1},
            {"name": "C", "type_line": "Creature", "cmc": 9},
        ]
        digest = build_digest(results, ["A", "B", "C"])
        assert digest["curve"]["1"] == 2
        assert digest["curve"]["7+"] == 1
