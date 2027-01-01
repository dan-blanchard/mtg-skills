"""A body is worth its size, point by point (ADR-0070's amendment of 2026-12-24; the
measurement ``~/mtg/tuner-work/cause-graph/impact/mend-body-sizes/notes.md``): the
one reader of the inputs file's ``curve`` (``links.body_presence.rent_of``,
``stock_of``), a card's own body through the public ``presence``, and the bodies other
families read. Real cards only; every range two-sided, around a value worked by hand
from the file's lists (the working stands beside it)."""

from __future__ import annotations

import dataclasses
import hashlib
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import animated, new_shape
from mtg_utils._analysis.links.body_presence import (
    SIDES,
    crew_rent,
    figures_of,
    keyword_rent_of,
    presence,
    rent_of,
    rents_on,
    stock_of,
    weights,
)
from mtg_utils._analysis.links.creature_body import CreatureBody, card_body
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED
from mtg_utils._analysis.links.lock_impact import creatures_locked
from mtg_utils._analysis.links.made_body_impact import made_bodies
from mtg_utils._analysis.links.takes_impact import creatures_taken
from mtg_utils._analysis.links.token_bodies import card_token_body_links
from mtg_utils._analysis.links.token_body_impact import token_bodies
from mtg_utils._analysis.links.token_counts import lives_by_more
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

_CLASSES = ("neither", "flying", "reach")
_TURNS = range(1, 13)
#: The list's last size.
_LISTED = 14


def _of_size(name: str, power: int, toughness: int) -> CreatureBody:
    """A real card's body of the class, at the size asked."""
    card = {
        "neither": "Grizzly Bears",
        "flying": "Wind Drake",
        "reach": "Giant Spider",
    }[name]
    return dataclasses.replace(
        card_body(test_card(card)), power=power, toughness=toughness
    )


# ── The file and its one reader ───────────────────────────────────────────────


def test_the_curve_was_added_and_nothing_older_moved():
    """The blocks by kind are byte for byte the file's before the curve (its digest was
    pinned until 2026-12-24): what mixes kinds and holds no size still reads them."""
    raw = files("mtg_utils").joinpath("data/body_presence.json").read_bytes()
    older, curve = raw.split(b',\n "curve": {', 1)
    assert hashlib.sha256(older + b"\n}\n").hexdigest() == (
        "b4afb0f5d1325a6c14545cfe0766347793692d509b6f79c1228eb2e5a005b8ea"
    )
    assert curve.count(b'\n "step": {') == 1


@pytest.mark.parametrize(
    ("name", "side", "turn", "token", "rent", "stock"),
    [
        # a 2/2, own turn 4: the lists at size 4, nothing else
        ("Grizzly Bears", "yours", 4, False, 3.858263, 13.595205),
        # the same as a token: 3.807723 + (-1.546912 + 4 x .183873);
        # 13.595205 + (-4.148961 + 4 x .39027)
        ("Grizzly Bears", "yours", 4, True, 2.996303, 11.007324),
        # a 2/1: size 3, and one point more power than toughness at -.024312 (-.2363)
        ("Savannah Lions", "yours", 4, False, 3.243351, 11.63765),
        # a 0/4: size 4, four points less power (4 x .024312, 4 x .2363), and the step
        # of a body of power 0 (.56725; 1.484955)
        ("Wall of Omens", "yours", 4, False, 4.522761, 16.02536),
        # 18/6: size 24, ten points past the list, each .226261 (.599584) more, twelve
        # more points of power than toughness
        ("Yargle and Multani", "yours", 4, False, 12.644373, 29.191719),
    ],
)
def test_the_reader_by_hand(name, side, turn, token, rent, stock):
    body = card_body(test_card(name))
    assert rent_of(side, body, turn, token=token) == pytest.approx(rent, abs=2e-6)
    assert stock_of(side, body, turn, token=token) == pytest.approx(stock, abs=2e-6)


@pytest.mark.parametrize("side", SIDES)
@pytest.mark.parametrize("name", _CLASSES)
def test_a_wall_past_the_fourth_point_of_toughness_reads_the_fourth(side, name):
    """A body of power 0 assigns no combat damage (CR 510.1a): its toughness past 4
    adds nothing, and it is never worth more than the same toughness with power 1."""
    for turn in _TURNS:
        for token in (False, True):
            four = stock_of(side, _of_size(name, 0, 4), turn, token=token)
            for toughness in range(5, _LISTED):
                wall = _of_size(name, 0, toughness)
                assert stock_of(side, wall, turn, token=token) == four
                assert rent_of(side, wall, turn, token=token) == rent_of(
                    side, _of_size(name, 0, 4), turn, token=token
                )
            for toughness in range(1, _LISTED):
                more = _of_size(name, 1, toughness)
                less = _of_size(name, 0, toughness)
                gained = stock_of(side, more, turn, token=token) - stock_of(
                    side, less, turn, token=token
                )
                assert gained > -2e-6, (turn, toughness)


@pytest.mark.parametrize("token", [False, True])
@pytest.mark.parametrize("side", SIDES)
@pytest.mark.parametrize("name", _CLASSES)
def test_no_body_falls_when_a_point_of_size_is_added(name, side, token):
    """Every size to 14 and past the list, each class, both sides, every own turn: what
    a body is worth from a turn on never falls with a point of power or of toughness."""
    for turn in (*_TURNS, 15):
        for size in range(1, _LISTED + 6):
            for power in range(size):
                was = stock_of(
                    side, _of_size(name, power, size - power), turn, token=token
                )
                for body in (
                    _of_size(name, power + 1, size - power),
                    _of_size(name, power, size - power + 1),
                ):
                    now = stock_of(side, body, turn, token=token)
                    assert now > was - 2e-6, (turn, power, size - power)


#: Where one turn's RENT falls as a body of as much power as toughness grows: the
#: file's own words ("where a rent falls with size"). A turn's rents are solved so that,
#: over the turns a body stays, they give its stock back; the stock never falls.
_FALLS = {
    ("yours", "neither", 1),
    ("theirs", "neither", 1),
    ("yours", "flying", 1),
    ("yours", "flying", 2),
    ("theirs", "flying", 2),
    ("yours", "reach", 2),
    ("theirs", "reach", 2),
    ("theirs", "flying", 3),
}


def test_a_turns_rent_falls_with_size_only_where_the_file_says():
    found = {
        (side, name, turn)
        for side in SIDES
        for name in _CLASSES
        for turn in _TURNS
        for half in range(1, _LISTED)
        if rent_of(side, _of_size(name, half + 1, half + 1), turn)
        < rent_of(side, _of_size(name, half, half), turn)
    }
    assert found == _FALLS


def test_each_figure_carries_the_files_own_status():
    """Yours, neither, own turn 6: the line of the class is held; what more power than
    toughness adds, and power 0, are stated. A flier's line is stated, own turns past
    12 are the stated tail, a size past the size line is carried."""
    said = lambda name, turn: [  # noqa: E731
        word for word, _points in figures_of("yours", card_body(test_card(name)), turn)
    ]
    assert said("Grizzly Bears", 6) == ["held"]
    assert said("Grizzly Bears", 3) == ["stated"]
    assert said("Savannah Lions", 6) == ["held", "stated"]
    assert said("Wall of Omens", 6) == ["held", "stated", "stated"]
    assert said("Wind Drake", 6) == ["stated"]
    assert said("Grizzly Bears", 13) == ["stated tail"]
    assert said("Yargle and Multani", 6) == ["held", "stated"]
    past = _of_size("neither", 13, 12)
    assert [word for word, _points in figures_of("yours", past, 6)] == [
        "carried",
        "carried",
    ]


def test_a_body_with_no_point_of_size_is_none():
    nobody = _of_size("neither", 0, 0)
    assert figures_of("yours", nobody, 4) == ()
    assert rent_of("yours", nobody, 4) == stock_of("yours", nobody, 4) == 0


# ── A card's own body ─────────────────────────────────────────────────────────

_BOARDS = (LIMITED, BRAWL, COMMANDER)


@pytest.mark.parametrize(
    ("name", "worth"),
    [
        # nothing but a body, limited: the list's rent at its size, own turn by own
        # turn, times the copy's chance to be out (``weights``). The measurement's own
        # table (its notes, point 6) says 11.23, 11.70, 12.08, 10.65, 13.18: the same
        # sums on the arrivals of the version before this one's.
        ("Fugitive Wizard", 11.252),
        ("Grizzly Bears", 11.745),
        ("Rumbling Baloth", 12.212),
        ("Kindercatch", 10.892),
        # 0/8: the 0/4's row whole
        ("Caelorna, Coral Tyrant", 13.229),
    ],
)
def test_a_plain_creature_is_worth_its_size_over_the_game(name, worth):
    assert presence(test_card(name), LIMITED).value == pytest.approx(worth, abs=5e-3)


def test_the_counters_a_creature_enters_with_come_off_its_size():
    """Gnarlbark Elm, a 3/4 for three that enters with two -1/-1 counters, is a 1/2
    (CR 122.1a): the list at size 3 less one point of the skew, own turn 4 3.267663 +
    .024312, 8.127 over the turns it is out; a 2/2 for three has 9.21, a 3/4 13.30."""
    elm = test_card("Gnarlbark Elm")
    body = card_body(elm)
    assert (body.power, body.toughness, body.counters) == (3, 4, 2)
    assert rent_of("yours", body, 4) == pytest.approx(3.291975, abs=1e-6)
    assert rent_of("yours", body, 4) == rent_of("yours", _of_size("neither", 1, 2), 4)
    assert 8.12 < presence(elm, LIMITED).value < 8.14


@pytest.mark.parametrize("board", _BOARDS, ids=lambda board: board.name)
@pytest.mark.parametrize(
    ("bigger", "smaller"),
    [
        # 2/2 and 1/1 for {W} and {U}: one band until this reading
        ("Isamaru, Hound of Konda", "Fugitive Wizard"),
        # 7/7 and 5/5 for six mana: one band too
        ("Vorstclaw", "The Lady of the Mountain"),
    ],
)
def test_the_bigger_of_two_plain_creatures_of_one_cost_is_worth_more(
    bigger, smaller, board
):
    more = presence(test_card(bigger), board).value
    less = presence(test_card(smaller), board).value
    assert less > 0
    assert 1.1 * less < more < 1.5 * less


@pytest.mark.parametrize("board", _BOARDS, ids=lambda board: board.name)
@pytest.mark.parametrize("side", SIDES)
def test_a_whole_game_never_falls_with_size(board, side):
    """Every plain body from 1/1 to 8/8 at one mana value: a point of power or of
    toughness never makes the card's own number smaller, though a single turn's rent
    may fall (the file's "where a rent falls with size")."""
    for name, cost in (("Grizzly Bears", 2), ("Rumbling Baloth", 4)):
        turns = weights(test_card(name), board)
        for kind in _CLASSES:
            worth = {
                (power, toughness): sum(
                    weight * rent_of(side, _of_size(kind, power, toughness), turn)
                    for turn, weight in turns
                )
                for power in range(1, 9)
                for toughness in range(1, 9)
            }
            for (power, toughness), points in worth.items():
                for more in ((power + 1, toughness), (power, toughness + 1)):
                    if more in worth:
                        assert worth[more] > points, (cost, kind, power, toughness)


def test_cant_be_blocked_is_measured_by_what_flying_adds_at_the_same_size():
    """Phantom Warrior, a 2/2 for three that can't be blocked: over the game a 2/2
    without a word reads 9.211 at its cost and a 2/2 flier 10.738 (Wind Drake); it
    avoids .9594 of a plain body's blocks where a small flier avoids .7257, so its
    premium is (10.738 - 9.211) x .9594 / .7257 = 2.019."""
    got = presence(test_card("Phantom Warrior"), LIMITED)
    assert got.sources is not None
    assert got.sources["kind"] == pytest.approx(9.211, abs=5e-3)
    assert got.sources["evasion"] == pytest.approx(2.019, abs=5e-3)
    flier = presence(test_card("Wind Drake"), LIMITED).value
    assert flier == pytest.approx(10.738, abs=5e-3)
    assert got.value > flier


def test_the_creatures_that_crew_are_paid_at_their_size():
    """Own turn 6, at a token's rents (a body without its text): crew 1 taps a 1/1
    (2.327), crew 2 a 2/2 (3.649) and not two 1/1s (4.653), crew 3 a 3/3 (4.972)."""
    paid = [crew_rent("yours", needed, 6) for needed in (1, 2, 3)]
    assert paid == pytest.approx([2.327, 3.649, 4.972], abs=5e-4)


def test_a_keyword_beside_a_known_size_holds_none_of_it():
    """Colossal Dreadmaw's trample on own turn 6: .957 a turn beside the curve, where
    the figure fitted beside the bands (1.146) held the size inside a band too."""
    body = card_body(test_card("Colossal Dreadmaw"))
    (rent,) = [
        points
        for source, _said, points in rents_on(body, LIMITED, 6)
        if source == "trample"
    ]
    assert rent == keyword_rent_of("yours", "trample", "neither large", 6)
    assert 0.95 < rent < 0.96


# ── A body another family makes ───────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "worth"),
    [
        # two 1/1s: the list solved on a token's mean stay at size 2 and the token's own
        # step there, over the turns a token made on each own turn is out
        # (``token_stay``), each own turn at the spell's arrival: 2 x 4.6351
        ("Raise the Alarm", 9.270),
        ("Hordeling Outburst", 12.063),
        # one 3/3
        ("Splicer's Skill", 8.088),
    ],
)
def test_a_token_is_a_tokens_body_at_its_size(name, worth):
    got = token_bodies(test_card(name), LIMITED).body
    assert got == pytest.approx(worth, abs=5e-3)


# invariant: the figure the base's code reads, by hand from the curve
def test_an_evasive_tokens_premium_is_read_on_a_tokens_line():
    """Expendable Lackey leaves a 1/1 Fish that can't be blocked: what flying adds to
    a TOKEN 1/1 (3.47 were it read on a card's line)."""
    got = token_bodies(test_card("Expendable Lackey"), LIMITED).body
    assert got == pytest.approx(3.542, abs=0.01)


# invariant: the figure the base's code reads, by hand from the curve
def test_a_token_that_lives_by_its_counters_stays_beside_them_by_kind():
    """A 0/0 kept alive by a printed number of +1/+1 counters (Additive Evolution's
    three) or by its maker's own raise (Master of Waves' +1/+1 on Elementals): what
    keeps it alive is the boost number's, so the body under it is read by its kind, as
    a 1/1 of the small band, never as a 0/1 on the curve. The Master's leave with him:
    by hand .65 to .75 of the 14.3 they are worth if they stayed."""
    for name, worth in (("Additive Evolution", 4.391), ("Master of Waves", 9.715)):
        card = test_card(name)
        (link,) = card_token_body_links(card)
        assert lives_by_more(link)
        assert not link.sized_by
        got = token_bodies(card, LIMITED).body
        assert got == pytest.approx(worth, abs=5e-3)


# invariant: the figure the base's code reads, by hand from the curve
def test_counters_that_are_a_counted_size_are_read_on_the_curve():
    """Manifestation Sage's Fractal has as many counters as your hand holds: a counted
    size, read on the curve. Serpentine Curve's X nobody counts as a size: by kind."""
    for name, worth, sized in (
        ("Manifestation Sage", 8.871, True),
        # invariant: the Curve's figure is the base's
        ("Serpentine Curve", 4.955, False),
    ):
        card = test_card(name)
        (link,) = card_token_body_links(card)
        assert bool(link.sized_by) is sized
        got = token_bodies(card, LIMITED).body
        assert got == pytest.approx(worth, abs=5e-3)


@pytest.mark.parametrize(
    ("name", "worth"),
    [
        # an Army of 1/1 and of 2/2 (tokens): the stock at size 2 and 4 with the token's
        # step, over the spell's arrival (5.1142, 6.1707), at the .95 a spell resolves
        ("Deceive the Messenger", 4.858),
        ("Foray of Orcs", 5.862),
        # a land of 4/4 (a card): 11.6499 x .95, no token's step
        ("Earthbending Lesson", 11.067),
    ],
)
def test_a_made_body_is_its_own_size_a_token_or_a_card(name, worth):
    got = made_bodies(test_card(name), LIMITED).value
    assert got == pytest.approx(worth, abs=5e-3)


def test_a_body_you_give_an_opponent_costs_its_own_size():
    """Hunted Troll's four 1/1 fliers for an opponent: 32.361 x .95 of their stock."""
    got = made_bodies(test_card("Hunted Troll"), LIMITED).theirs
    assert got == pytest.approx(-30.743, abs=5e-3)


@pytest.mark.parametrize(
    ("name", "taken"),
    [
        # what the Aura leaves is worth its own size to its player: a 0/4 (15.620 of
        # stock on own turn 4) is more than a 0/1 (9.648), where both were one band's
        # 10.636 less a defender's
        ("Lignify", 1.422),
        ("Darksteel Mutation", 3.778),
        # a 3/3 (18.009) leaves next to nothing taken from any kind
        ("Kenrith's Transformation", 0.450),
    ],
)
def test_a_lock_leaves_a_body_of_the_size_it_sets(name, taken):
    got = creatures_locked(test_card(name), LIMITED).body.value
    assert got == pytest.approx(taken, abs=5e-3)


def test_a_creature_taken_at_the_size_the_card_sets():
    """Coerced to Kill makes what it takes a 1/1: a plain 1/1's stock over its own turns
    (4.381; the small band's was 4.102)."""
    got = creatures_taken(test_card("Coerced to Kill"), LIMITED).gained
    assert got == pytest.approx(4.381, abs=5e-3)


def test_a_permanent_that_becomes_a_creature_is_a_card_of_its_size():
    """Ride the Shoopuf becomes a 7/7 and Rangers' Refueler a 4/4 for good: a card's
    rents, with no token's step."""
    for name, worth in (("Ride the Shoopuf", 3.716), ("Rangers' Refueler", 10.771)):
        got = animated.presence(test_card(name), LIMITED).value
        assert got == pytest.approx(worth, abs=5e-3)


def test_a_new_shape_is_worth_more_inside_a_band_too():
    """Evolved Sleeper, a 1/1 whose text makes it a 2/2 for good: one band before, so
    its new shape was worth nothing."""
    (tree,) = trees_for(test_card("Evolved Sleeper"))
    got = new_shape.points(test_card("Evolved Sleeper"), tree, LIMITED)
    assert got == pytest.approx(1.688, abs=5e-3)


def test_what_a_new_bodys_words_add_is_no_share_of_one_turns_rent():
    """Case of the Gorgon's Kiss, solved, is a 4/4 with deathtouch and lifelink for good:
    each new share of the copies solved (.1 of a cast's own turn, .09 more on the next)
    times a 4/4's stock (21.1 on own turn 3, 15.2 on 7) times what the two words make of
    it over the turns left (1.1 to 1.2). A bare 4/4's rent of own turn 1 is .36: a share
    of that one turn made the words cost it four bodies."""
    case = test_card("Case of the Gorgon's Kiss")
    assert 4.95 < animated.presence(case, LIMITED).value < 5.09


def test_a_face_down_card_is_a_card_and_no_token():
    """Ransom Note cloaks the top card, a 2/2 (CR 708.2a): the stock of a card's 2/2
    (13.595 on own turn 4), not a token's (11.007)."""
    got = made_bodies(test_card("Ransom Note"), LIMITED).value
    assert got == pytest.approx(10.401, abs=5e-3)
