"""``links/turn_events.py``: what happens in a turn, counted once for every family."""

from __future__ import annotations

import hashlib
import json
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import turn_events as te

#: The measured file as ``impact/turn-events/make.py`` wrote it (2026-12-23).
_DIGEST = "41e6b235c30695587105d9a9e088368b549deab5619c0eebf8f3944d2c68ad5b"


def test_the_file_is_the_counted_one():
    raw = files("mtg_utils").joinpath("data/turn_events.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == _DIGEST


def _counted(name: str) -> dict:
    path = files("mtg_utils").joinpath(f"data/{name}")
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("turn", [3, 5, 7])
def test_life_gained_is_the_boost_familys_own_count(turn):
    """The same event, counted before for the boosts over every set: the sets that ask
    for it gain more life than all sets together, never less than half as much more."""
    pooled = _counted("event_rates.json")["events"]["gained"]["own"]["share"][turn - 1]
    asked = te.at_least("gained", 1, turn)
    assert pooled < asked < 2 * pooled


def test_shares_fall_with_the_number_asked():
    for event in te.known():
        for turn in (3, 7, 12):
            shares = [te.at_least(event, n, turn) for n in range(5)]
            assert shares == sorted(shares, reverse=True), event
            assert 0 <= shares[-1] <= shares[0] <= 1, event


def test_a_mean_is_at_least_the_share_with_one():
    for event in te.known():
        for after in (False, True):
            mean = te.per_turn(event, 6, after=after)
            assert mean >= te.at_least(event, 1, 6, after=after) - 0.0002, event


def test_a_sets_own_mechanic_is_read_in_its_own_sets():
    """Delirium is asked for by Duskmourn's cards almost alone. Counted, four card types
    lie in an average deck's graveyard there on .21 of seventh turns; the game's own log
    says it holds at 2.5 times those odds (no column holds a mill or a surveil)."""
    counted = 0.2082
    logged = 2.5 * counted / (1 - counted + 2.5 * counted)
    assert te.at_least("delirium", 4, 7) == pytest.approx(logged, abs=0.002)


def test_what_is_expended_is_the_mana_spent_on_spells():
    """ "Whenever you expend four" counts the mana spent to cast spells (CR 700.14), less
    than all the mana spent on the turn."""
    assert te.at_least("spell_mana", 4, 7) < te.at_least("mana_spent", 4, 7)


def test_an_attack_before_the_cast_is_waited_for():
    """Raid as the card is cast: its player attacks first (about eight casts in ten),
    more often than such a turn has an attack at all."""
    cast = te.as_cast("attackers", 1, 5)
    assert cast is not None
    assert te.at_least("attackers", 1, 5) < cast < 0.95
    assert te.as_cast("delirium", 4, 5) is None


def test_late_turns_read_the_last_counted_one():
    assert te.per_turn("spells", 30) == te.per_turn("spells", 12)
    assert te.per_turn("spells", 0) == 0


def test_void_as_cast_leaves_out_the_cards_own_kill():
    """Void is looked at before the card's own effect, so a removal spell's own kill is
    taken out: .80 of those casts with it, under a half without."""
    share = [te.as_cast("nonland_leaves_any", 1, t) for t in range(1, 13)]
    assert max(share) < 0.7
    assert share[5] == pytest.approx(0.5955, abs=0.001)
