"""Face down, and tapped (ADR-0070's amendment of 2026-12-22): a morph's body is the
better of its two castings, a creature that enters tapped loses half its first turn's
rent. Each expected value was worked by hand before the code (``impact/
face-down-evasion/hand.py``), read through the public entry on real cards."""

from dataclasses import replace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import choices as ch
from mtg_utils._analysis.links import face_down as fd
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.creature_body import CreatureBody
from mtg_utils._analysis.links.impact import BOARDS

GUDUL = testkit.test_card("Abomination of Gudul")
GUIDE = testkit.test_card("Abzan Guide")
ANGEL = testkit.test_card("Exalted Angel")
WALKER = testkit.test_card("Dog Walker")
ASSAILANT = testkit.test_card("Alley Assailant")
RETURNER = testkit.test_card("Diminished Returner")
CUTTHROAT = testkit.test_card("Zombie Cutthroat")
KNIGHT = testkit.test_card("Novice Knight")
BEARS = testkit.test_card("Grizzly Bears")
FAMILIAR = testkit.test_card("Forum Familiar")
AKROMA = testkit.test_card("Akroma, Angel of Fury")
REAPER = testkit.test_card("Ebonblade Reaper")
SMUGGLER = testkit.test_card("Bubble Smuggler")
KIRIN = testkit.test_card("Misthoof Kirin")
MOROII = testkit.test_card("Nightdrinker Moroii")
URSAGUANA = testkit.test_card("Rampaging Ursaguana")
HYDRA = testkit.test_card("Hooded Hydra")
CRAB = testkit.test_card("Eddymurk Crab")


def _body(card: dict, board: str = "limited") -> bp.Presence:
    return fd.presence(card, BOARDS[board])


@pytest.mark.parametrize(
    ("card", "board", "up", "down"),
    [
        (GUDUL, "limited", 7.6569, 10.6791),  # from the code
        (GUDUL, "brawl", 5.535, 9.067),
        (GUIDE, "limited", 9.3112, 12.5044),  # from the code
        (GUIDE, "commander", 8.068, 11.096),
        (ANGEL, "limited", 11.0656, 15.9085),  # from the code
        (ANGEL, "brawl", 8.142, 13.249),
    ],
)
def test_a_dear_morph_reads_its_face_down_casting(card, board, up, down):
    got = _body(card, board)
    assert got.castings == pytest.approx({"face up": up, "face down": down}, abs=2e-3)
    assert got.value == pytest.approx(down, abs=2e-3)
    assert (got.casting, got.status) == ("face down", "quick pass")


def test_a_cheap_disguise_reads_its_printed_body_and_its_ward_adds_a_little():
    """Dog Walker, a 3/1 for {R}{W}: 10.154 face up; face down 7.6698 and the ward."""
    got = _body(WALKER)
    assert got.value == pytest.approx(10.195, abs=2e-3)  # from the code
    assert (got.casting, got.status) == ("face up", "measured")
    assert got.castings is not None
    assert 7.6705 < got.castings["face down"] < 7.6698 + 0.2


# invariant: a creature with no morph, and a morph whose cost is no mana, keep theirs
@pytest.mark.parametrize("card", [BEARS, CUTTHROAT, KNIGHT])
def test_a_card_with_no_second_casting_does_not_move(card):
    for board in BOARDS.values():
        assert fd.presence(card, board) == bp.presence(card, board)


@pytest.mark.parametrize("board", list(BOARDS))
@pytest.mark.parametrize("card", [GUDUL, GUIDE, ANGEL, WALKER, ASSAILANT, FAMILIAR])
def test_a_morph_is_never_worth_less_than_its_printed_body(card, board):
    printed = bp.presence(card, BOARDS[board]).value
    got = _body(card, board)
    assert got.value >= printed
    assert got.castings is not None
    assert got.castings["face up"] == printed


@pytest.mark.parametrize("board", list(BOARDS))
def test_entering_tapped_takes_half_the_first_turns_rent(board):
    on = BOARDS[board]
    got = bp.presence(RETURNER, on)
    kind = str(got.kind)
    first = sum(
        weight * bp.rent("yours", kind, turn)
        for cast, profile in bp.profiles(RETURNER, on)
        for turn, weight in profile
        if turn == cast
    )
    whole = sum(
        w * bp.rent("yours", kind, turn) for turn, w in bp.weights(RETURNER, on)
    )
    assert first > 1
    assert got.value == pytest.approx(whole - first / 2)
    assert got.status == "quick pass"


def test_a_face_down_casting_is_not_tapped():
    """Alley Assailant enters tapped; cast face down it has no text (CR 708.2a)."""
    assert bp.UNTAPS_NEXT in (bp.presence(ASSAILANT, BOARDS["limited"]).sources or {})
    down = fd._face_down(ASSAILANT, BOARDS["limited"], *fd.turning(ASSAILANT))
    assert bp.UNTAPS_NEXT not in (down.sources or {})


def _by_unit(card: dict) -> dict[object, ac.Ability]:
    return {a.keyword or a.unit: a for a in ac.classify(fm.card_row(card))}


@pytest.mark.parametrize(
    ("card", "row", "read"),
    [
        (GUDUL, "Morph", "quick pass"),
        (WALKER, "Disguise", "quick pass"),
        (RETURNER, 1, "quick pass"),
        (KNIGHT, 0, "stated"),
    ],
)
def test_the_meter_counts_the_ability_the_body_reads(card, row, read):
    found = _by_unit(card)[row]
    assert (found.cls, found.input) == (ac.A, read)


def test_the_turned_up_ability_and_each_body_go_with_their_casting():
    """Dog Walker's Dogs come when it is turned face up: the second casting's alone."""
    assert ch.card_options(WALKER) == (
        ch.Option("Dog Walker|cast", 0, 1, 2),
        ch.Option("Dog Walker|cast", 1, 1, 2),
    )
    both, up, down = vr.option_readouts(WALKER, BOARDS["limited"])
    names = [{f.family: f.figures for f in o.families} for o in (both, up, down)]
    assert ["creature body" in n for n in names] == [False, True, True]
    assert ["tokens" in n for n in names] == [False, False, True]
    assert names[1]["creature body"][0].value == pytest.approx(
        10.195, abs=2e-3
    )  # from the code
    assert names[2]["creature body"][0].value < 8


def _by_option(card: dict, board: str = "limited") -> dict:
    """(option, or None) -> family -> its figures' values by part."""
    return {
        None if o.option is None else o.option.option: {
            f.family: {g.part: g.value for g in f.figures}
            for f in o.families
            if f.figures
        }
        for o in vr.option_readouts(card, BOARDS[board])
    }


@pytest.mark.parametrize(
    ("board", "kept", "colours"),
    [("limited", 0.1824, 1.6882), ("brawl", 0.100, 0.920)],  # from the code
)
def test_cant_be_countered_is_the_face_up_casting_and_reads_its_body(
    board, kept, colours
):
    """Cast face down Akroma can be countered (CR 702.37c, 708.4); protection from white
    and from blue is the body's, two colours of five (the quick pass's row S2.1)."""
    got = _by_option(AKROMA, board)
    assert got[0]["protection"]["yours"] == pytest.approx(kept, abs=1e-3)
    assert got[None]["protection"]["yours"] == pytest.approx(colours, abs=1e-3)
    assert "protection" not in got[1]


@pytest.mark.parametrize("board", list(BOARDS))
def test_a_tie_between_the_castings_is_face_up(board):
    got = _body(REAPER, board)
    assert got.castings is not None
    assert got.castings["face down"] == pytest.approx(got.castings["face up"])
    assert got.casting == "face up"
    assert got.status != "quick pass"


def test_what_happens_as_it_is_turned_face_up_is_the_face_down_casting():
    got = _by_option(SMUGGLER)
    assert got[1]["boosts"]["yours"] == pytest.approx(
        6.1471, abs=2e-3
    )  # own-turns  ; from the code
    assert "boosts" not in got[0]
    assert "boosts" not in got[None]


def test_when_it_enters_is_the_face_up_casting_alone():
    got = _by_option(MOROII)
    assert got[0]["life"]["yours"] == pytest.approx(-2.2666, abs=2e-3)  # from the code
    assert "life" not in got[1]
    assert "life" not in got[None]


def test_megamorph_is_turned_face_up_with_its_counter():
    assert _body(KIRIN).value == pytest.approx(13.171, abs=2e-3)  # from the code


def test_a_face_down_casting_has_no_haste_as_it_arrives():
    got = _by_option(URSAGUANA)
    arrival = "arrival attack (one opponent)"
    assert arrival in got[0]["creature body"]
    assert arrival not in got[1]["creature body"]
    whole = fm.CARD_FAMILIES[0].read(URSAGUANA, BOARDS["limited"], None)
    assert len(whole) == 1


def test_counters_it_would_enter_with_leave_the_keyword_unread():
    """CR 708.8: turned face up, they are never put on it."""
    assert fd.turning(HYDRA) is None
    assert _body(HYDRA).castings is None


def test_tapped_only_on_their_turn_costs_the_share_cast_there():
    # row R2T.tapped (packet effects-2): 8.437 untapped, less .615 cast x .80 on the
    # opponent's turn x half of a large body's 7.1, less the games over by then
    got = bp.presence(CRAB, BOARDS["limited"])
    assert (got.sources or {})[bp.UNTAPS_NEXT] == pytest.approx(-1.65, rel=0.1)
    assert got.value == pytest.approx(8.4979 - 1.528, abs=2e-3)  # from the code


def test_a_tapped_body_that_cant_block_loses_no_block():
    """Machinery: no printed creature does both."""
    body = CreatureBody(creature=True, power=1, toughness=1, tapped_units=(0,))
    assert bp.waits_untapped(body)
    assert not bp.waits_untapped(replace(body, cant_block=True))
