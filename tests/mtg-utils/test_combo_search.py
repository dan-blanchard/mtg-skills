"""Tests for Commander Spellbook combo search."""

import json
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from mtg_utils.combo_search import (
    _card_matches_query,
    _is_format_legal,
    _unmet_templates,
    asked_early,
    combo_search,
    combos_or_none,
    discover_main,
    main,
    search_combos,
)
from mtg_utils.formats import FORMATS
from mtg_utils.hydrated_deck import HydratedDeck
from mtg_utils.testkit import test_card


def _cs_hd(deck):
    return HydratedDeck.from_parsed(deck)


SAMPLE_DECK = {
    "commanders": [{"name": "Korvold, Fae-Cursed King", "quantity": 1}],
    "cards": [
        {"name": "Viscera Seer", "quantity": 1},
        {"name": "Blood Artist", "quantity": 1},
        {"name": "Reassembling Skeleton", "quantity": 1},
        {"name": "Ashnod's Altar", "quantity": 1},
        {"name": "Sol Ring", "quantity": 1},
        {"name": "Isochron Scepter", "quantity": 1},
        {"name": "Command Tower", "quantity": 1},
    ],
}


class TestComboSearch:
    def test_extracts_full_combos(self, sample_combo_response):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = sample_combo_response
        mock_resp.raise_for_status = MagicMock()

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.post.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            result = combo_search(_cs_hd(SAMPLE_DECK))

        assert len(result["combos"]) == 1
        combo = result["combos"][0]
        assert combo["cards"] == [
            "Viscera Seer",
            "Blood Artist",
            "Reassembling Skeleton",
            "Ashnod's Altar",
        ]
        assert "Infinite colorless mana" in combo["result"]
        assert combo["bracket_tag"] == "B3"

    def test_post_uses_a_hard_timeout(self, sample_combo_response):
        # Regression: an unbounded Spellbook call wedged the deck-forge hub (combos run
        # inline on the async event loop). Every request must carry a timeout.
        from mtg_utils.combo_search import SPELLBOOK_TIMEOUT

        mock_resp = MagicMock()
        mock_resp.json.return_value = sample_combo_response
        mock_resp.raise_for_status = MagicMock()
        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.post.return_value = mock_resp
            mock_requests.Session.return_value = mock_session
            combo_search(_cs_hd(SAMPLE_DECK))
            assert (
                mock_session.post.call_args.kwargs.get("timeout") == SPELLBOOK_TIMEOUT
            )

    def test_timeout_degrades_to_empty_combos(self):
        # A stalled/raised request must NOT propagate — combo search degrades to empty.
        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.post.side_effect = Exception(
                "HTTPSConnectionPool: read timed out"
            )
            mock_requests.Session.return_value = mock_session
            result = combo_search(_cs_hd(SAMPLE_DECK))
        assert result == {"combos": [], "near_misses": []}

    def test_extracts_near_misses_with_missing_card(self, sample_combo_response):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = sample_combo_response
        mock_resp.raise_for_status = MagicMock()

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.post.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            result = combo_search(_cs_hd(SAMPLE_DECK))

        assert len(result["near_misses"]) == 2
        # First near-miss (by popularity): combo-3 with Dramatic Reversal or Isochron Scepter missing
        # Second: combo-2 with Gravecrawler missing
        nm_last = result["near_misses"][-1]
        assert nm_last["missing_card"] == "Gravecrawler"
        assert "Infinite death triggers" in nm_last["result"]

    def test_near_misses_sorted_by_popularity(self, sample_combo_response):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = sample_combo_response
        mock_resp.raise_for_status = MagicMock()

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.post.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            result = combo_search(_cs_hd(SAMPLE_DECK))

        # combo-3 (popularity 12000) should come before combo-2 (popularity 8000)
        assert (
            result["near_misses"][0]["popularity"]
            > result["near_misses"][1]["popularity"]
        )

    def test_respects_max_near_misses(self, sample_combo_response):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = sample_combo_response
        mock_resp.raise_for_status = MagicMock()

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.post.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            result = combo_search(_cs_hd(SAMPLE_DECK), max_near_misses=1)

        assert len(result["near_misses"]) == 1

    def test_returns_empty_on_api_error(self):
        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.post.side_effect = Exception("Connection refused")
            mock_requests.Session.return_value = mock_session

            result = combo_search(_cs_hd(SAMPLE_DECK))

        assert result == {"combos": [], "near_misses": []}

    def test_returns_empty_on_http_error(self):
        mock_resp = MagicMock()
        mock_resp.status_code = 500
        mock_resp.raise_for_status.side_effect = Exception("Server Error")

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.post.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            result = combo_search(_cs_hd(SAMPLE_DECK))

        assert result == {"combos": [], "near_misses": []}

    def test_returns_empty_for_empty_deck(self, sample_combo_empty_response):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = sample_combo_empty_response
        mock_resp.raise_for_status = MagicMock()

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.post.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            result = combo_search(_cs_hd({"commanders": [], "cards": []}))

        assert result == {"combos": [], "near_misses": []}

    def test_filters_to_commander_legal_only(self, sample_combo_response):
        sample_combo_response["results"]["included"][0]["legalities"]["commander"] = (
            False
        )

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = sample_combo_response
        mock_resp.raise_for_status = MagicMock()

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.post.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            result = combo_search(_cs_hd(SAMPLE_DECK))

        assert len(result["combos"]) == 0

    def test_handles_feature_dict_in_produces(self):
        """Test that produces entries with feature dict format are handled."""
        response = {
            "results": {
                "included": [
                    {
                        "uses": [
                            {"card": {"name": "Card A"}, "zoneLocations": "B"},
                            {"card": {"name": "Card B"}, "zoneLocations": "B"},
                        ],
                        "produces": [
                            {"feature": {"name": "Infinite mana"}},
                            {"feature": {"name": "Infinite damage"}},
                        ],
                        "description": "Combo desc",
                        "identity": "BR",
                        "manaNeeded": "{B}{R}",
                        "bracketTag": "B3",
                        "popularity": 5000,
                        "legalities": {"commander": True},
                    }
                ],
                "almostIncluded": [],
            }
        }

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = response
        mock_resp.raise_for_status = MagicMock()

        deck = {
            "commanders": [],
            "cards": [
                {"name": "Card A", "quantity": 1},
                {"name": "Card B", "quantity": 1},
            ],
        }

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.post.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            result = combo_search(_cs_hd(deck))

        assert len(result["combos"]) == 1
        assert "Infinite mana" in result["combos"][0]["result"]
        assert "Infinite damage" in result["combos"][0]["result"]

    def test_handles_null_popularity_in_near_misses(self):
        """A near-miss with popularity=None must not crash the sort (regression)."""
        response = {
            "results": {
                "included": [],
                "almostIncluded": [
                    {
                        "uses": [
                            {"card": {"name": "Have A"}, "zoneLocations": "B"},
                            {"card": {"name": "Have B"}, "zoneLocations": "B"},
                            {"card": {"name": "Missing Null"}, "zoneLocations": "B"},
                        ],
                        "produces": [{"feature": {"name": "Win the game"}}],
                        "bracketTag": "B4",
                        "popularity": None,
                        "legalities": {"commander": True},
                    },
                    {
                        "uses": [
                            {"card": {"name": "Have A"}, "zoneLocations": "B"},
                            {"card": {"name": "Have B"}, "zoneLocations": "B"},
                            {"card": {"name": "Missing Pop"}, "zoneLocations": "B"},
                        ],
                        "produces": [{"feature": {"name": "Win the game"}}],
                        "bracketTag": "B4",
                        "popularity": 9000,
                        "legalities": {"commander": True},
                    },
                ],
            }
        }

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = response
        mock_resp.raise_for_status = MagicMock()

        deck = {
            "commanders": [],
            "cards": [
                {"name": "Have A", "quantity": 1},
                {"name": "Have B", "quantity": 1},
            ],
        }

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.post.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            result = combo_search(_cs_hd(deck))

        # No crash; null popularity is coerced to 0 and sorted last.
        assert len(result["near_misses"]) == 2
        assert result["near_misses"][0]["missing_card"] == "Missing Pop"
        assert result["near_misses"][0]["popularity"] == 9000
        assert result["near_misses"][-1]["missing_card"] == "Missing Null"
        assert result["near_misses"][-1]["popularity"] == 0

    def test_sends_correct_post_body(self, sample_combo_response):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = sample_combo_response
        mock_resp.raise_for_status = MagicMock()

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.post.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            combo_search(_cs_hd(SAMPLE_DECK))

        call_kwargs = mock_session.post.call_args
        body = call_kwargs[1]["json"] if "json" in call_kwargs[1] else call_kwargs[0][1]
        assert "Korvold, Fae-Cursed King" in str(body["commanders"])
        assert "Viscera Seer" in str(body["main"])


# invariant: with as many as asked the offer was made before, too
@pytest.mark.parametrize(("limit", "further"), [(1, True), (10, False)])
def test_a_larger_limit_is_offered_only_where_as_many_came_as_asked(
    sample_combo_response, capsys, limit, further
):
    variant = sample_combo_response["results"]["included"][0]
    variant["legalities"]["commander"] = False
    mock_resp = MagicMock()
    mock_resp.json.return_value = {"results": [variant]}

    with patch("mtg_utils.combo_search.requests") as mock_requests:
        mock_requests.Session.return_value.get.return_value = mock_resp
        assert search_combos(cards=["X"], format="commander", limit=limit) == []

    said = capsys.readouterr().err
    assert "1 of the 1 combos asked for left out" in said
    assert ("a larger --limit looks further" in said) is further


class TestFormatAwareLegality:
    def test_filters_by_deck_format(self, sample_combo_response):
        """When deck has format='brawl', check standardbrawl legality key."""
        sample_combo_response["results"]["included"][0]["legalities"][
            "standardbrawl"
        ] = True
        sample_combo_response["results"]["included"][0]["legalities"]["commander"] = (
            False
        )

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = sample_combo_response
        mock_resp.raise_for_status = MagicMock()

        brawl_deck = {
            "format": "brawl",
            "deck_size": 60,
            "commanders": [{"name": "Korvold, Fae-Cursed King", "quantity": 1}],
            "cards": [
                {"name": "Viscera Seer", "quantity": 1},
                {"name": "Blood Artist", "quantity": 1},
                {"name": "Reassembling Skeleton", "quantity": 1},
                {"name": "Ashnod's Altar", "quantity": 1},
            ],
        }

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.post.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            result = combo_search(_cs_hd(brawl_deck))

        assert len(result["combos"]) == 1

    def test_spellbook_camel_case_keys_match_the_format_key(self):
        """Spellbook camel-cases the keys MTGJSON spells in lower case."""
        variant = {
            "legalities": {
                "brawl": False,
                "competitiveBrawl": True,
                "standardBrawl": False,
            }
        }
        assert _is_format_legal(variant, FORMATS["competitive_brawl"].legality_key)
        assert not _is_format_legal(variant, FORMATS["brawl"].legality_key)
        assert not _is_format_legal(variant, FORMATS["historic_brawl"].legality_key)

    def test_defaults_to_commander_legality(self, sample_combo_response):
        """Deck without format field uses commander legality."""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = sample_combo_response
        mock_resp.raise_for_status = MagicMock()

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.post.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            result = combo_search(_cs_hd(SAMPLE_DECK))

        assert len(result["combos"]) == 1

    def test_near_misses_use_format_legality(self, sample_combo_response):
        """Near-misses also filter by format legality."""
        for nm in sample_combo_response["results"]["almostIncluded"]:
            nm["legalities"]["commander"] = False
            nm["legalities"]["standardbrawl"] = True

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = sample_combo_response
        mock_resp.raise_for_status = MagicMock()

        brawl_deck = {
            "format": "brawl",
            "commanders": [{"name": "Korvold, Fae-Cursed King", "quantity": 1}],
            "cards": [
                {"name": "Viscera Seer", "quantity": 1},
                {"name": "Blood Artist", "quantity": 1},
                {"name": "Reassembling Skeleton", "quantity": 1},
                {"name": "Ashnod's Altar", "quantity": 1},
                {"name": "Sol Ring", "quantity": 1},
                {"name": "Isochron Scepter", "quantity": 1},
            ],
        }

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.post.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            result = combo_search(_cs_hd(brawl_deck))

        assert len(result["near_misses"]) == 2


class TestCLI:
    def test_text_report_and_json_file(self, tmp_path, sample_combo_response):
        from conftest import json_from_cli_output

        deck_path = tmp_path / "deck.json"
        deck_path.write_text(json.dumps(SAMPLE_DECK))
        output_path = tmp_path / "out.json"

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = sample_combo_response
        mock_resp.raise_for_status = MagicMock()

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.post.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            runner = CliRunner()
            result = runner.invoke(main, [str(deck_path), "--output", str(output_path)])

        assert result.exit_code == 0, result.output
        assert "combo-search:" in result.output
        assert "Full JSON:" in result.output

        data = json_from_cli_output(result)
        assert "combos" in data
        assert "near_misses" in data

    def test_max_near_misses_flag(self, tmp_path, sample_combo_response):
        from conftest import json_from_cli_output

        deck_path = tmp_path / "deck.json"
        deck_path.write_text(json.dumps(SAMPLE_DECK))
        output_path = tmp_path / "out.json"

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = sample_combo_response
        mock_resp.raise_for_status = MagicMock()

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.post.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            runner = CliRunner()
            result = runner.invoke(
                main,
                [
                    str(deck_path),
                    "--max-near-misses",
                    "1",
                    "--output",
                    str(output_path),
                ],
            )

        assert result.exit_code == 0, result.output
        data = json_from_cli_output(result)
        assert len(data["near_misses"]) == 1


SAMPLE_VARIANTS_RESPONSE = {
    "results": [
        {
            "uses": [
                {"card": {"name": "Scurry Oak"}, "quantity": 1, "zoneLocations": "B"},
                {
                    "card": {"name": "Ivy Lane Denizen"},
                    "quantity": 1,
                    "zoneLocations": "B",
                },
            ],
            "produces": [
                {"name": "Infinite creature tokens"},
            ],
            "description": "1. Scurry Oak + Ivy Lane Denizen = infinite tokens.",
            "identity": "G",
            "manaNeeded": "",
            "bracketTag": "B3",
            "popularity": 24384,
            "legalities": {"commander": True, "standardbrawl": False, "brawl": True},
        },
    ],
}


class TestSearchCombos:
    def _mock_get(self, response_data, status_code=200, *, raise_error=False):
        """Create a mock session whose .get() returns the given response."""
        mock_resp = MagicMock()
        mock_resp.status_code = status_code
        mock_resp.json.return_value = response_data
        if raise_error:
            mock_resp.raise_for_status.side_effect = Exception("Server Error")
        else:
            mock_resp.raise_for_status = MagicMock()
        return mock_resp

    def test_builds_query_from_result(self):
        mock_resp = self._mock_get(SAMPLE_VARIANTS_RESPONSE)

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.get.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            search_combos(result="Infinite creature tokens")

        call_kwargs = mock_session.get.call_args
        q = (
            call_kwargs[1]["params"]["q"]
            if "params" in call_kwargs[1]
            else call_kwargs[0][1]["q"]
        )
        assert 'result:"Infinite creature tokens"' in q

    def test_builds_query_from_card(self):
        mock_resp = self._mock_get(SAMPLE_VARIANTS_RESPONSE)

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.get.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            search_combos(cards=["Scurry Oak"])

        call_kwargs = mock_session.get.call_args
        q = call_kwargs[1]["params"]["q"]
        assert 'card:"Scurry Oak"' in q

    def test_builds_query_from_multiple_cards(self):
        mock_resp = self._mock_get(SAMPLE_VARIANTS_RESPONSE)

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.get.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            search_combos(cards=["Scurry Oak", "Ivy Lane Denizen"])

        call_kwargs = mock_session.get.call_args
        q = call_kwargs[1]["params"]["q"]
        assert 'card:"Scurry Oak"' in q
        assert 'card:"Ivy Lane Denizen"' in q

    def test_builds_query_with_color_identity(self):
        mock_resp = self._mock_get(SAMPLE_VARIANTS_RESPONSE)

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.get.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            search_combos(color_identity="BG")

        call_kwargs = mock_session.get.call_args
        q = call_kwargs[1]["params"]["q"]
        assert "ci:BG" in q

    def test_combines_all_query_parts(self):
        mock_resp = self._mock_get(SAMPLE_VARIANTS_RESPONSE)

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.get.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            search_combos(
                result="Infinite creature tokens",
                cards=["Scurry Oak"],
                color_identity="G",
            )

        call_kwargs = mock_session.get.call_args
        q = call_kwargs[1]["params"]["q"]
        assert 'result:"Infinite creature tokens"' in q
        assert 'card:"Scurry Oak"' in q
        assert "ci:G" in q

    def test_normalizes_response(self):
        mock_resp = self._mock_get(SAMPLE_VARIANTS_RESPONSE)

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.get.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            combos = search_combos(result="Infinite creature tokens")

        assert len(combos) == 1
        combo = combos[0]
        assert combo["cards"] == ["Scurry Oak", "Ivy Lane Denizen"]
        assert combo["result"] == ["Infinite creature tokens"]
        assert combo["identity"] == "G"
        assert combo["mana_needed"] == ""
        assert combo["bracket_tag"] == "B3"
        assert combo["popularity"] == 24384

    def test_returns_empty_on_api_error(self):
        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.get.side_effect = Exception("Connection refused")
            mock_requests.Session.return_value = mock_session

            result = search_combos(result="Infinite creature tokens")

        assert result == []

    def test_returns_empty_on_http_error(self):
        mock_resp = self._mock_get({}, status_code=500, raise_error=True)

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.get.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            result = search_combos(result="Infinite creature tokens")

        assert result == []

    def test_respects_ordering_param(self):
        mock_resp = self._mock_get(SAMPLE_VARIANTS_RESPONSE)

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.get.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            search_combos(result="Infinite creature tokens", ordering="-popularity")

        call_kwargs = mock_session.get.call_args
        assert call_kwargs[1]["params"]["ordering"] == "-popularity"

    def test_respects_limit_param(self):
        mock_resp = self._mock_get(SAMPLE_VARIANTS_RESPONSE)

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.get.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            search_combos(result="Infinite creature tokens", limit=25)

        call_kwargs = mock_session.get.call_args
        assert call_kwargs[1]["params"]["limit"] == 25


class TestGameWinningClassifier:
    """Pin the is_game_winning heuristic.

    The classifier is deliberately narrow (matches 'infinite' and
    'win the game'). Synonyms like 'game-ending' or 'lethal damage'
    currently label as VALUE — this is a known limitation, not a bug.
    If the heuristic is ever broadened, update these tests too.
    """

    def test_infinite_is_game_winning(self):
        from mtg_utils.combo_search import is_game_winning

        assert is_game_winning({"result": ["Infinite damage"]})
        assert is_game_winning({"result": ["Infinite creature tokens"]})
        assert is_game_winning({"result": ["Infinite mana", "Draw the deck"]})

    def test_win_the_game_is_game_winning(self):
        from mtg_utils.combo_search import is_game_winning

        assert is_game_winning({"result": ["Win the game"]})

    def test_non_infinite_value_interactions_are_not_game_winning(self):
        from mtg_utils.combo_search import is_game_winning

        assert not is_game_winning({"result": ["Extra mana of any color"]})
        assert not is_game_winning({"result": ["Untap all lands"]})
        assert not is_game_winning({"result": []})

    def test_narrow_heuristic_misses_synonyms(self):
        """Document that the narrow heuristic intentionally misses synonyms
        like 'game-ending' and 'lethal damage to each opponent'. A future
        broadening of is_game_winning should delete this test and replace
        it with expanded positive cases."""
        from mtg_utils.combo_search import is_game_winning

        assert not is_game_winning({"result": ["Game-ending pressure"]})
        assert not is_game_winning({"result": ["Lethal damage to each opponent"]})


class TestDiscoverCLI:
    def test_text_report_and_json_file(self, tmp_path):
        from conftest import json_from_cli_output

        output_path = tmp_path / "out.json"

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = SAMPLE_VARIANTS_RESPONSE
        mock_resp.raise_for_status = MagicMock()

        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.get.return_value = mock_resp
            mock_requests.Session.return_value = mock_session

            runner = CliRunner()
            result = runner.invoke(
                discover_main,
                [
                    "--result",
                    "Infinite creature tokens",
                    "--output",
                    str(output_path),
                ],
            )

        assert result.exit_code == 0, result.output
        assert "combo-discover:" in result.output
        assert "Scurry Oak" in result.output
        assert "Full JSON:" in result.output

        data = json_from_cli_output(result)
        assert len(data) == 1
        assert data[0]["cards"] == ["Scurry Oak", "Ivy Lane Denizen"]

    @staticmethod
    def _discover(tmp_path, *args, second="Wood Elves"):
        """``combo-discover`` over one combo of two cards, Blood Artist and *second*."""
        pair = [{"card": {"name": n}} for n in ("Blood Artist", second)]
        resp = MagicMock(status_code=200)
        resp.json.return_value = {
            "results": [{**SAMPLE_VARIANTS_RESPONSE["results"][0], "uses": pair}]
        }
        with patch("mtg_utils.combo_search.requests") as mock_requests:
            session = mock_requests.Session.return_value
            session.get.return_value = resp
            result = CliRunner().invoke(
                discover_main, [*args, "--output", str(tmp_path / "out.json")]
            )
        return result, session

    @staticmethod
    def _downloaded(tmp_path, monkeypatch, *artist_printings):
        """The downloaded card data: Wood Elves on both platforms, and Blood Artist in
        one printing for each list of platforms."""
        artist, elves = test_card("Blood Artist"), test_card("Wood Elves")
        bulk = tmp_path / "bulk.json"
        bulk.write_text(
            json.dumps(
                [{**elves, "games": ["arena", "paper"]}]
                + [{**artist, "games": games} for games in artist_printings]
            )
        )
        monkeypatch.setattr("mtg_utils.card_pool.default_bulk_path", lambda: bulk)

    @pytest.mark.parametrize(
        ("flag", "printings", "kept"),
        [
            ("--arena-only", [["paper"]], 0),
            ("--arena-only", [["arena"]], 1),
            # Reprinted on paper alone since: the older printing is still on Arena.
            ("--arena-only", [["arena"], ["paper"]], 1),
            ("--paper-only", [["arena"]], 0),
            ("--paper-only", [["paper"]], 1),
            ("--paper-only", [["paper"], ["arena"]], 1),
        ],
    )
    def test_the_platform_filter_works_without_being_told_where_the_data_is(
        self, tmp_path, monkeypatch, flag, printings, kept
    ):
        self._downloaded(tmp_path, monkeypatch, *printings)

        result, _ = self._discover(tmp_path, "--card", "Blood Artist", flag)

        assert result.exit_code == 0, result.output
        assert len(json.loads((tmp_path / "out.json").read_text())) == kept
        # What a filter leaves out is said: ten asked for and none shown is no "none".
        assert ("1 of the 1 combos asked for left out" in result.output) == (not kept)

    @pytest.mark.parametrize(
        ("written", "kept"),
        [("Lord of the Nazgul", 1), ("A Card Nobody Printed", 0)],
    )
    def test_a_name_without_its_accent_is_found_and_an_unknown_one_left_out(
        self, tmp_path, written, kept
    ):
        lord, artist = test_card("Lord of the Nazgûl"), test_card("Blood Artist")
        bulk = tmp_path / "bulk.json"
        bulk.write_text(json.dumps([{**c, "games": ["arena"]} for c in (lord, artist)]))

        args = ("--card", "Blood Artist", "--arena-only", "--bulk-data", str(bulk))
        result, _ = self._discover(tmp_path, *args, second=written)

        assert result.exit_code == 0, result.output
        assert len(json.loads((tmp_path / "out.json").read_text())) == kept

    @pytest.mark.parametrize("flag", ["--arena-only", "--paper-only"])
    def test_a_platform_filter_it_cannot_apply_is_refused_not_dropped(
        self, tmp_path, monkeypatch, flag
    ):
        monkeypatch.setattr("mtg_utils.card_pool.default_bulk_path", lambda: None)

        result, session = self._discover(tmp_path, "--card", "Blood Artist", flag)

        assert result.exit_code == 1
        assert "download-mtgjson" in result.output
        assert not session.get.called
        assert not (tmp_path / "out.json").exists()

    # invariant: it passed before a filter looked for the card data, and must go on
    def test_without_a_platform_filter_no_card_data_is_needed(
        self, tmp_path, monkeypatch
    ):
        monkeypatch.setattr("mtg_utils.card_pool.default_bulk_path", lambda: None)

        result, _ = self._discover(tmp_path, "--card", "Blood Artist")

        assert result.exit_code == 0, result.output

    def test_a_token_of_the_same_name_is_no_printing(self, tmp_path, monkeypatch):
        bulk = tmp_path / "bulk.json"
        artist = {**test_card("Blood Artist"), "games": ["paper"]}
        token = {**artist, "layout": "token", "games": ["arena"]}
        elves = {**test_card("Wood Elves"), "games": ["arena"]}
        bulk.write_text(json.dumps([artist, token, elves]))

        args = ("--card", "Blood Artist", "--arena-only", "--bulk-data", str(bulk))
        result, _ = self._discover(tmp_path, *args)

        assert result.exit_code == 0, result.output
        assert json.loads((tmp_path / "out.json").read_text()) == []

    def test_the_search_itself_refuses_a_platform_without_card_data(self):
        with pytest.raises(ValueError, match="bulk_path"):
            search_combos(cards=["Scurry Oak"], arena_only=True)


def _mock_combo_search(api_response, deck, *, hydrated=None):
    resp = MagicMock(status_code=200)
    resp.json.return_value = api_response
    resp.raise_for_status = MagicMock()
    with patch("mtg_utils.combo_search.requests") as mock_requests:
        session = MagicMock()
        session.post.return_value = resp
        mock_requests.Session.return_value = session
        return combo_search(HydratedDeck.from_parsed(deck, records=hydrated))


# Real cards from the testkit snapshot (ADR-0056): the template matcher reads
# the real keyword list and type line.
_PERSIST_CREATURE = test_card("Murderous Redcap")
_VANILLA = test_card("Grizzly Bears")
_CMDR = {
    "name": "Cmdr",
    "type_line": "Legendary Creature — Elf",
    "keywords": [],
    "oracle_text": "",
}
# A near-miss whose only named card is Moritte, but which also REQUIRES a persist
# creature (a template) — the exact shape that wrongly read as "one card away".
_MORITTE_VARIANT = {
    "uses": [{"card": {"name": "Moritte of the Frost"}}],
    "requires": [
        {
            "quantity": 1,
            "template": {
                "name": "Persist Creature",
                "scryfallQuery": "keyword:persist t:creature",
            },
        }
    ],
    "produces": [{"feature": {"name": "Infinite ETB"}}],
    "legalities": {"commander": True},
    "popularity": 100,
}
_API = {"results": {"included": [], "almostIncluded": [_MORITTE_VARIANT]}}


def _deck(card_names):
    return {
        "format": "commander",
        "commanders": [{"name": "Cmdr"}],
        "cards": [{"name": n} for n in card_names],
        "sideboard": [],
    }


class TestTemplateMatching:
    def test_keyword_and_type(self):
        assert (
            _card_matches_query(_PERSIST_CREATURE, "keyword:persist t:creature") is True
        )
        assert _card_matches_query(_VANILLA, "keyword:persist t:creature") is False

    def test_oracle_quoted(self):
        ring = {"oracle_text": "When this enters, the Ring tempts you."}
        assert _card_matches_query(ring, 'o:"the Ring tempts you"') is True
        assert (
            _card_matches_query({"oracle_text": "Draw."}, 'o:"the Ring tempts you"')
            is False
        )

    def test_legal_filter_ignored(self):
        q = "keyword:persist t:creature legal:commander"
        assert _card_matches_query(_PERSIST_CREATURE, q) is True

    def test_unknown_predicate_fails_closed(self):
        assert (
            _card_matches_query(_PERSIST_CREATURE, "mana:{G} keyword:persist") is False
        )

    def test_unmet_templates(self):
        deck = [_PERSIST_CREATURE, _VANILLA]
        met = [
            {"name": "Persist", "query": "keyword:persist t:creature", "quantity": 1}
        ]
        unmet = [
            {"name": "Undying", "query": "keyword:undying t:creature", "quantity": 1}
        ]
        assert _unmet_templates(met, deck) == []
        assert _unmet_templates(unmet, deck) == unmet
        # quantity-aware: one persist creature does not satisfy a 2-quantity template.
        two = [
            {"name": "Persist", "query": "keyword:persist t:creature", "quantity": 2}
        ]
        assert _unmet_templates(two, deck) == two


_ASHNOD = test_card("Ashnod's Altar")
_RHYTHM = test_card("Rhythm of the Wild")
# An INCLUDED variant whose named `uses` are present but which also REQUIRES a persist
# creature (a template). Spellbook returns it in `included` even when the template isn't
# satisfied — the bug that listed an unassemblable combo as present.
_INCLUDED_TEMPLATE_VARIANT = {
    "uses": [
        {"card": {"name": "Ashnod's Altar"}},
        {"card": {"name": "Rhythm of the Wild"}},
    ],
    "requires": [
        {
            "quantity": 1,
            "template": {
                "name": "Persist Creature",
                "scryfallQuery": "keyword:persist t:creature",
            },
        }
    ],
    "produces": [{"feature": {"name": "Infinite colorless mana"}}],
    "legalities": {"commander": True},
    "popularity": 100,
}
_API_INCLUDED = {
    "results": {"included": [_INCLUDED_TEMPLATE_VARIANT], "almostIncluded": []}
}


class TestIncludedTemplateValidation:
    def test_included_combo_dropped_when_template_unsatisfied(self):
        # Deck has both named pieces but NO persist creature → the combo cannot assemble,
        # so it must NOT be reported as a present combo (it would mis-fire the bracket
        # gate's two-card-combo axis, combo_count, and combo-piece cut protection).
        result = _mock_combo_search(
            _API_INCLUDED,
            _deck(["Ashnod's Altar", "Rhythm of the Wild"]),
            hydrated=[_CMDR, _ASHNOD, _RHYTHM],
        )
        assert result["combos"] == []

    def test_included_combo_kept_when_template_satisfied(self):
        # Same combo, but the deck now fields a persist creature → genuinely assemblable.
        result = _mock_combo_search(
            _API_INCLUDED,
            _deck(["Ashnod's Altar", "Rhythm of the Wild", "Murderous Redcap"]),
            hydrated=[_CMDR, _ASHNOD, _RHYTHM, _PERSIST_CREATURE],
        )
        assert len(result["combos"]) == 1

    def test_included_combo_kept_without_hydration_legacy(self):
        # With no hydrated deck data we can't validate templates → keep legacy behavior
        # (don't silently drop combos we can't check).
        result = _mock_combo_search(
            _API_INCLUDED, _deck(["Ashnod's Altar", "Rhythm of the Wild"])
        )
        assert len(result["combos"]) == 1


class TestNearMissTemplateValidation:
    def test_dropped_when_card_and_template_both_missing(self):
        # missing Moritte AND a persist creature → 2 away, not a near-miss.
        result = _mock_combo_search(_API, _deck([]), hydrated=[_CMDR])
        assert result["near_misses"] == []

    def test_kept_as_card_near_miss_when_template_satisfied(self):
        # deck has a persist creature → only Moritte missing → 1-card near-miss.
        result = _mock_combo_search(
            _API, _deck(["Murderous Redcap"]), hydrated=[_CMDR, _PERSIST_CREATURE]
        )
        assert len(result["near_misses"]) == 1
        assert result["near_misses"][0]["missing_card"] == "Moritte of the Frost"

    def test_template_near_miss_when_only_template_missing(self):
        # deck has Moritte but no persist creature → 1-template near-miss.
        moritte = test_card("Moritte of the Frost")
        result = _mock_combo_search(
            _API, _deck(["Moritte of the Frost"]), hydrated=[_CMDR, moritte]
        )
        assert len(result["near_misses"]) == 1
        assert result["near_misses"][0]["missing_template"] == "Persist Creature"


class TestPoolBoundedDeck:
    """A sealed / draft deck's sideboard is its unused pool: the combo engine reads
    the cards it runs, never what it left in the pool (ADR-0055)."""

    def test_posts_the_main_deck_only(self, sample_combo_response):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = sample_combo_response
        mock_resp.raise_for_status = MagicMock()
        deck = {
            "format": "sealed",
            "commanders": [],
            "cards": [{"name": "Viscera Seer", "quantity": 1}],
            "sideboard": [{"name": "Blood Artist", "quantity": 1}],
            "pool": [
                {"name": "Viscera Seer", "quantity": 1},
                {"name": "Blood Artist", "quantity": 1},
            ],
        }
        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.post.return_value = mock_resp
            mock_requests.Session.return_value = mock_session
            combo_search(_cs_hd(deck))
        payload = mock_session.post.call_args.kwargs["json"]
        assert payload["main"] == [{"card": "Viscera Seer"}]

    def test_a_near_miss_needs_its_missing_card_in_the_pool(
        self, sample_combo_response
    ):
        """A pool-bounded deck completes a near-miss only with a card it opened: one
        naming any other card is dropped, and before the popularity cut, so the
        completion the pool holds is never crowded out by a likelier one it
        doesn't (a powered-cube draft deck's five near-misses all named cards
        outside its pool, 2026-11-02)."""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = sample_combo_response
        mock_resp.raise_for_status = MagicMock()
        cards = SAMPLE_DECK["commanders"] + SAMPLE_DECK["cards"]
        deck = {
            "format": "draft",
            "commanders": [],
            "cards": cards,
            "sideboard": [{"name": "Gravecrawler", "quantity": 1}],
            "pool": [*cards, {"name": "Gravecrawler", "quantity": 1}],
        }
        with patch("mtg_utils.combo_search.requests") as mock_requests:
            mock_session = MagicMock()
            mock_session.post.return_value = mock_resp
            mock_requests.Session.return_value = mock_session
            # Unbounded, the likelier near-miss (missing Dramatic Reversal) leads.
            open_deck = {**deck, "format": "modern", "pool": []}
            for variant in sample_combo_response["results"]["almostIncluded"]:
                variant["legalities"]["modern"] = True
            unbounded = combo_search(_cs_hd(open_deck), max_near_misses=1)
            pooled = combo_search(_cs_hd(deck), max_near_misses=1)
        assert [n["missing_card"] for n in unbounded["near_misses"]] != ["Gravecrawler"]
        assert [n["missing_card"] for n in pooled["near_misses"]] == ["Gravecrawler"]

    def test_a_generic_piece_must_be_something_the_pool_holds(self):
        # The deck runs Moritte and is one persist creature short: a near-miss
        # only when the pool holds a persist creature to bring in.
        moritte = test_card("Moritte of the Frost")

        def near_misses(*pool_only):
            names = ["Moritte of the Frost", *(c["name"] for c in pool_only)]
            deck = {
                "format": "sealed",
                "commanders": [],
                "cards": [{"name": "Moritte of the Frost"}],
                "sideboard": [],
                "pool": [{"name": n} for n in names],
            }
            return _mock_combo_search(_API, deck, hydrated=[moritte, *pool_only])[
                "near_misses"
            ]

        assert near_misses(_VANILLA) == []
        assert [n["missing_template"] for n in near_misses(_PERSIST_CREATURE)] == [
            "Persist Creature"
        ]

    def test_the_pool_answers_to_a_cards_whole_name_and_its_front_face(self):
        from mtg_utils.combo_search import _held, _pool_names

        pathway = test_card("Branchloft Pathway // Boulderloft Pathway")

        def pooled(name, records=None):
            deck = {"format": "draft", "cards": [], "pool": [{"name": name}]}
            return _pool_names(HydratedDeck.from_parsed(deck, records=records))

        whole, front = pathway["name"], "Branchloft Pathway"
        # With no card data the pool's own spelling is all there is: either
        # spelling of the card matches either spelling in the pool.
        for typed in (whole, front):
            names = pooled(typed)
            assert _held(whole, names)
            assert _held(front, names)
            assert not _held("Grindstone", names)
        # With its record, every face answers.
        assert _held("Boulderloft Pathway", pooled(whole, [pathway]))


def test_asked_early_hands_back_the_answer_already_on_the_way():
    """The deck it was started for gets the one early answer (or its failure);
    any other deck is asked afresh."""
    import threading

    started = threading.Event()
    asked: list[dict] = []

    def combos_fn(deck: dict) -> dict:
        asked.append(deck)
        started.set()
        if deck.get("fail"):
            raise RuntimeError("Spellbook is down")
        return {"combos": [deck["name"]]}

    deck, other = {"name": "early"}, {"name": "later"}
    ask = asked_early(combos_fn, deck)
    assert started.wait(5)  # running before anyone asks
    assert ask(deck) == {"combos": ["early"]}
    assert ask(other) == {"combos": ["later"]}
    assert asked == [deck, other]

    failing = {"name": "x", "fail": True}
    assert combos_or_none(asked_early(combos_fn, failing), failing) is None
