"""The slots of our own that a parked instruction, amount or condition needs: each by the
card that prints it, by lines phase reads with the slot's words put in, and by the
sentences one word away that stay unread. ``test_oracle_slots`` holds what is true of
every slot."""

import copy

import pytest
from test_links_silent_clauses import _silent
from test_oracle_slots import (
    _nodes,
    _of,
    _phases,
    _place,
    _put,
    _record,
    _written,
)

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import card_kinds, how_many
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.families import card_row
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.links.token_bodies import card_token_body_links
from mtg_utils._card_ir.oracle import read_own_words
from mtg_utils._card_ir.oracle.walk import links, places
from mtg_utils._card_ir.trees import corrected_record
from mtg_utils.testkit import test_card, test_signals

# ── a double-faced card, taken of the cards looked at ───────────────────────────

DOUBLE_FACED = {**_of("Card"), "properties": [{"type": "DoubleFaced"}]}


def _said(node: object) -> object:
    """``node`` without what stands at rest."""
    if isinstance(node, dict):
        return {k: _said(v) for k, v in node.items() if v not in (None, False, [], {})}
    return [_said(v) for v in node] if isinstance(node, list) else node


def _dig(rec: dict) -> dict:
    [look] = [n for n in _nodes(rec) if n.get("type") == "Dig"]
    return look


def _look(card: str, was: str = "", now: str = "") -> tuple[dict, dict]:
    """The look of ``card`` as phase has it, and as our rule writes it where the take
    is parked: its words with ``now`` for ``was`` between the look and the rest, as
    phase leaves Overgrown Pest's."""
    rec = copy.deepcopy(_record(card))
    phases = _dig(rec)
    [place] = [p for p in places(rec) if any(_dig_in(b) for b in links(p.head))]
    assert was in place.words
    words = place.words.replace(was, now) if was else place.words
    [take] = [s for s in words.split(". ") if "from among them" in s]
    pest = _record("Overgrown Pest")["triggers"][0]["execute"]
    bare = copy.deepcopy(pest)
    bare["effect"]["count"] = phases["count"]
    bare["sub_ability"]["effect"]["description"] = take
    [body] = [b for b in links(place.head) if _dig_in(b)]
    bare["sub_ability"]["sub_ability"]["sub_ability"] = body["sub_ability"]
    body.update(effect=bare["effect"], sub_ability=bare["sub_ability"])
    (place.trig or place.head)["description"] = words
    return phases, _dig(read_own_words(rec))


def _dig_in(body: dict) -> bool:
    return body["effect"]["type"] == "Dig"


LOOKS = [
    ("Adventure Awaits", "a creature card", "a double-faced card", _of("Creature")),
    ("Adventurous Impulse", "land card", "double-faced card", _of("Land")),
    ("Adaptive Omnitool", "an artifact card", "a double-faced card", _of("Artifact")),
]


@pytest.mark.parametrize(
    "card",
    [
        "Calix, Destiny's Hand",
        "Quandrix Apprentice",
        "Domri, Chaos Bringer",
        "Pictures of Spider-Man",
        "Reality Heist",
        "Tazri, Beacon of Unity",
    ],
)
def test_a_take_of_a_look_is_written_as_phase_writes_it(card):
    typed, ours = _look(card)
    assert _said(ours) == _said(typed)


@pytest.mark.parametrize(("card", "was", "now", "phases"), LOOKS)
def test_a_double_faced_card_changes_the_one_part_of_a_look(card, was, now, phases):
    typed, ours = _look(card)
    assert _said(ours) == _said(typed), "our reading of the words phase reads itself"
    typed, ours = _look(card, was, now)
    assert _said(ours) == _put(_said(typed), phases, DOUBLE_FACED) != _said(typed)


def test_overgrown_pest_takes_a_land_or_a_double_faced_card():
    look = _dig(corrected_record(_record("Overgrown Pest")))
    either = {"type": "Or", "filters": [_of("Land"), DOUBLE_FACED]}
    assert _said(look["filter"]) == either
    said = ("destination", "keep_count", "up_to", "rest_destination", "rest_order")
    assert [look[k] for k in said] == ["Hand", 1, True, "Library", "random"]
    # with another kind in the phrase's stead the rest of it is read too
    pest = copy.deepcopy(_record("Overgrown Pest"))
    [trig] = pest["triggers"]
    take = trig["execute"]["sub_ability"]["effect"]
    for held in (trig, take):
        words = held["description"].replace("double-faced", "creature")
        held["description"] = words
    either = {"type": "Or", "filters": [_of("Land"), _of("Creature")]}
    assert _said(_dig(read_own_words(pest))["filter"]) == either


@pytest.mark.parametrize(
    ("was", "now", "read"),
    [
        ("a creature card", "up to two double-faced cards", False),  # "put it"
        ("a creature card", "a double-faced creature card", True),
        ("a creature card", "a double-faced creature or land card", False),
        ("a creature card", "a land or double-faced creature card", True),
        ("a creature card", "any number of double-faced cards", False),
        ("a creature card", "a double-faced card or land", False),
        ("a creature card", "a double-faced creature", False),
        ("into your hand", "onto the battlefield", False),
        ("You may reveal", "You reveal", False),
        ("the bottom", "the top", False),
        ("in a random order", "in any order", True),
        ("the top five", "the top four", False),  # the look has five
    ],
)
def test_other_words_of_a_take_are_not_read(was, now, read):
    typed, ours = _look("Adventure Awaits", was, now)
    assert (ours["destination"] == "Hand") == read
    assert typed["destination"] == "Hand"


@pytest.mark.parametrize("card", ["Coralhelm Chronicler", "You Meet in a Tavern"])
def test_a_take_with_a_word_nobody_reads_stays_parked(card):
    """ "A card with a kicker ability"; "any number of creature cards"."""
    parked = {n.get("name") for n in _nodes(corrected_record(_record(card)))}
    assert "dig_from_among_filter" in parked


def test_the_share_of_double_faced_cards_is_the_sets_own():
    # the nonland cards of a March of the Machine deck: its battles, its Phyrexians
    assert 0.15 <= card_kinds.double_faced("Overgrown Pest") <= 0.18
    # a card no counted set plays: the plain mean of the 25 sets
    assert 0.015 <= card_kinds.double_faced("") <= 0.03


def test_overgrown_pest_finds_a_land_or_a_double_faced_card():
    [look] = card_draw_links(test_card("Overgrown Pest"))
    # a deck of 17 lands in 40, and .165 of the rest: one of five looked at
    share = 17 / 40 + 23 / 40 * 0.165
    assert di.take_share(look) == pytest.approx(share, abs=0.02)
    assert di.cards_kept(look) == pytest.approx(1 - (1 - share) ** 5, abs=0.02)
    # .97 a time it enters, .8 of the copies seen are cast: .78 a copy
    assert 0.94 <= di.link_cards(look, 4).gained <= 0.98
    every = di.link_draws(look, test_card("Overgrown Pest"), LIMITED)
    assert 0.74 <= every.gained <= 0.82


# ── a look at a face-down creature ──────────────────────────────────────────────

FACE_DOWN = {**_of("Creature"), "properties": [{"type": "FaceDown"}]}


@pytest.mark.parametrize(
    ("card", "starts", "was", "target"),
    [
        ("Nosy Goblin", "{T}", "Destroy target face-down", FACE_DOWN),
        ("Murder", "Destroy", "Destroy target", _of("Creature")),
        ("Assassinate", "Destroy", "Destroy target tapped", None),
    ],
)
def test_a_look_in_the_place_of_a_kill_changes_the_one_effect(
    card, starts, was, target
):
    place = _place(card, starts)
    read = _phases(place)
    assert _written(place, place.words) == read
    target = target or {**_of("Creature"), "properties": [{"type": "Tapped"}]}
    phases = {"type": "Destroy", "target": target}
    looks = {"type": "LookAtFaceDown", "target": FACE_DOWN}
    changed = _put(read, phases, looks)
    assert changed != read
    now = place.words.replace(was, "Look at target face-down")
    assert _written(place, now) == changed


@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("Look at target face-down creature.", True),
        ("Look at target creature.", False),
        ("Look at target face-down creature an opponent controls.", True),
        ("Look at target face-up creature.", False),
        ("Look at each face-down creature.", False),
        ("Look at target face-down creature any time.", False),
        ("You may look at target face-down creature.", True),
        ("Look at target face-down creature or player's hand.", False),
        ("Look at target opponent's hand.", False),
        ("Look at target face-down creature, then draw a card.", True),
    ],
)
def test_other_words_of_a_look_are_not_read(words, read):
    place = _place("Smoke Teller", "{1}{U}")
    assert (_written(place, "{1}{U}: " + words) is not None) == read


@pytest.mark.parametrize("card", ["Smoke Teller", "Aven Soulgazer"])
def test_a_look_is_information_alone(card):
    """A stated zero: the unit is filed, and nothing of the card stays parked."""
    assert "Unimplemented" not in {
        n.get("type") for n in _nodes(corrected_record(_record(card)))
    }
    got = ac.classify(card_row(test_card(card), LIMITED))
    assert [a.sub for a in got if a.sub.startswith("N18")] == ["N18 information alone"]
    assert _silent(test_card(card)) == set()
    # and it is still a card that asks for face-down creatures
    assert "facedown_matters" in {s.key for s in test_signals(card)}


# ── how many doors are unlocked ─────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("create an X/X blue Spirit creature token, where X is the number of {}", True),
        (
            "create two X/X blue Spirit creature tokens, where X is the number of {}",
            True,
        ),
        (
            "create an X/1 blue Spirit creature token, where X is the number of {}",
            False,
        ),
        ("create an X/X blue Spirit creature token for each of the {}", False),
        ("draw cards equal to the number of {}", True),
        ("create an X/X blue Spirit creature token", False),
    ],
)
@pytest.mark.parametrize(
    ("doors", "counts"),
    [
        ("unlocked doors among Rooms you control", True),
        ("doors among Rooms you control", False),
        ("locked doors among Rooms you control", False),
        ("unlocked doors among permanents you control", False),
        ("unlocked doors", False),
        ("unlocked doors of Rooms you control", False),
    ],
)
def test_other_words_beside_the_doors_are_not_read(words, read, doors, counts):
    place = _place("Misty Salon", "When you unlock")
    spoken = "When you unlock this door, " + words.format(doors) + "."
    assert (_written(place, spoken) is not None) == (read and counts)


def test_a_token_of_x_by_x_is_written_as_phase_writes_it():
    """Seed Guardian: "an X/X green Elemental creature token, where X is ..."."""
    place = _place("Seed Guardian", "When ~ dies")
    assert _written(place, place.words) == _phases(place)


def test_misty_salons_spirit_is_one_by_one_at_least():
    """The door just unlocked is one of them (CR 709.5c); no file counts more."""
    [link] = card_token_body_links(test_card("Smoky Lounge // Misty Salon"))
    assert link.sized_by == how_many.DOORS
    for turn in (2, 5, 8):
        levels = how_many.levels(how_many.DOORS, LIMITED, turn, out=False, itself=False)
        assert levels == ((1, 1.0),)
