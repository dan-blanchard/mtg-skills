"""Your own creature in the fight your card starts (ADR-0070's amendment "your own creature
in a fight"): real cards through the registry's entry, each inside a range around the
figure worked by hand: the counted loss a cast (``data/own_fighter.json``) times the casts
a copy seen makes (``data/arrival.json``: about .79 at two and three mana, .65 at six)."""

import hashlib
from importlib import resources

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import families as f
from mtg_utils._analysis.links import fight_impact as fi
from mtg_utils._analysis.links import impact as im

UNCOUNTED = "how often your creature dies in its fight is uncounted"


def _removal(name: str, board: im.Board = im.LIMITED) -> dict[str, f.Figure]:
    got = f.figures_of(f.by_name("leave"), testkit.test_card(name), board, None)
    return {one.part: one for one in got}


def _lost(name: str, board: im.Board = im.LIMITED) -> f.Figure:
    return _removal(name, board)[f.YOUR_FIGHTER]


@pytest.mark.parametrize(
    ("name", "by_hand", "status"),
    [
        # an instant that gives no toughness: .231 a cast, .789 casts
        ("Prizefight", 0.182, "measured"),
        ("Decisive Denial", 0.182, "stated"),  # one mode of two, its whole figure
        ("Swift Kick", 0.173, "measured"),  # +1/+0, four mana: .748 casts
        # an instant with +1/+1 only in your own main phase, or always: .156
        ("Tail Swipe", 0.123, "measured"),
        ("Temur Charm", 0.124, "quick pass"),
        # a sorcery: .070, with toughness always, at times, by a Role, or never
        ("Savage Smash", 0.055, "measured"),
        ("Savage Punch", 0.055, "measured"),
        ("Curse of the Werefox", 0.055, "measured"),
        ("Bushwhack", 0.055, "quick pass"),
        # an Equipment that starts the fight as it arrives: the sorcery's
        ("Novel Nunchaku", 0.056, "stated"),
        # the creature it returns fights: .32 a cast, .653 casts at six mana
        ("Back for More", 0.209, "measured"),
    ],
)
def test_your_creature_in_the_fight_is_a_loss_of_its_own(name, by_hand, status):
    got = _lost(name)
    # so narrow that the chance the kill finds a creature (.88 of theirs, .96 of yours)
    # shows when it is multiplied in: every cast has a fighter, the loss is a cast's
    assert got.value == pytest.approx(by_hand, abs=0.0012)
    assert got.status == status
    assert not got.words


def test_the_fight_is_no_kill_aimed_at_your_own_and_the_kill_stands():
    """Read as a creature taken of yours whatever the fight, Savage Smash would lose
    .76 of one; the loss is no part of the kill either."""
    got = _removal("Savage Smash")
    assert got["theirs"].value == pytest.approx(0.70, abs=0.02)
    assert 0.045 < got[f.YOUR_FIGHTER].value < 0.065
    assert f.AIMED_AT_YOUR_OWN not in got


def test_a_toughness_beyond_any_power_loses_nothing_and_says_so():
    got = _lost("Chelonian Tackle")
    assert (got.value, got.status, got.words) == (0, "measured", (fi.UNHURT,))


# invariant: a fight no count is like has no figure, on the base too; it fails when an
# arriving creature reads the cell of another body
@pytest.mark.parametrize(
    "name",
    [
        "Abomination, Terrifying Titan",  # a later fight by an ability
        "Faunsbane Troll",
        "Bloodrage Alpha",  # it arrives and makes another creature fight
        "Foe-Razer Regent",  # its own fight as it arrives, a body nobody counted
        "Blizzard Brawl",  # indestructible at times: no cell holds it
        "Ancient Animus",  # an instant's counter on a legendary creature alone
        "Hog-Monkey Rampage",  # its counter is a clause nobody has read
    ],
)
def test_a_fight_no_count_is_like_keeps_its_word(name):
    # invariant: no count holds a fight of their kind
    got = _lost(name)
    assert got.value == 0
    assert got.words == (UNCOUNTED,)


@pytest.mark.parametrize(
    ("name", "by_hand", "status"),
    [
        # a counted loss a cast (G780 (4)) times the casts a copy seen makes
        ("Affectionate Indrik", 0.0841, "measured"),  # .605 x .139
        ("Kraul Harpooner", 0.0908, "measured"),  # .8735 x .104
        # .7441 x .095 over every cast, those that never paid the bargain too: not
        # .0785, the figure of a 4/4 that always fights on the casts that pay
        ("Agatha's Champion", 0.0707, "measured"),
        ("Kogla and Yidaro", 0.0224, "measured"),  # .605 x .037, one mode of two
        ("Wolverine, Fierce Fighter", 0.0239, "measured"),  # .7953 x .030
        ("Hivespine Wolverine", 0.0067, "measured"),  # .7441 x .009
        # another creature of yours fights: .6699 x .009, counted once
        ("Invasion of Muraganda // Primordial Plasm", 0.0060, "stated"),
    ],
)
def test_a_creature_that_fights_as_it_arrives_reads_its_own_count(
    name, by_hand, status
):
    got = _lost(name)
    assert got.value == pytest.approx(by_hand, abs=0.0002)
    assert got.status == status
    assert not got.words


def test_a_fight_with_anyones_creature_keeps_its_aim_at_your_own_beside_the_loss():
    """It may fight "up to one other target creature": yours too, if you want that."""
    got = _removal("Wolverine, Fierce Fighter")
    assert got[f.AIMED_AT_YOUR_OWN].value == pytest.approx(0.69, abs=0.02)
    assert 0.02 < got[f.YOUR_FIGHTER].value < 0.03


def test_a_card_of_the_counted_shape_reads_its_cell_on_its_own_board():
    """Pheres-Band Brawler is a 4/4 for six that always fights: .139 of the casts Brawl
    makes of it, the cell carried."""
    got = _lost("Pheres-Band Brawler", im.BRAWL)
    assert got.value == pytest.approx(0.059, abs=0.004)
    assert got.status == "carried"


def test_another_board_has_its_own_casts_and_the_loss_is_carried():
    """Brawl casts about .60 of the copies it sees at two mana: .231 of that."""
    got = _lost("Prizefight", im.BRAWL)
    assert got.value == pytest.approx(0.139, abs=0.02)
    assert got.status == "carried"


def test_the_line_itself_reads_the_loss():
    row = f.card_row(testkit.test_card("Savage Punch"), im.LIMITED)
    links = [k for u in row["units"] for k in u["links"] if k["verb"] == "Fight"]
    (mine,) = [k for k in links if k["side"] == "yours"]
    assert mine["value"] == pytest.approx(0.055, abs=0.01)


def test_the_counts_are_the_saved_ones():
    """``impact/words-k/write_fights.py`` wrote them from the two counts, and
    ``impact/words-8/write_arrivals.py`` the arrivals from theirs."""
    raw = resources.files("mtg_utils.data").joinpath("own_fighter.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest().startswith("bb2dd3a28c627c2f")
    for cell in fi.table()["cells"].values():
        assert cell["run"]["lost"] == pytest.approx(cell["recount"]["lost"], abs=0.004)
    for cell in fi.table()["arrivals"]:
        assert cell["lost"] == pytest.approx(cell["recount"]["lost"], abs=0.0031)
