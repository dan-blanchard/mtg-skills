"""Cards for later (batch cards-later): a card kept from the cards looked at is there as
often as one of its kind is (row LK.1, the ruling G576), and a card the same line set
aside for you to play is a card gained (the ruling G572). Figures by hand."""

from __future__ import annotations

import hashlib
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import card_kinds as ck
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links.creature_body import GRAVE
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils.testkit import test_card


def _link(name: str, route: str):
    return next(one for one in card_draw_links(test_card(name)) if one.route == route)


def test_the_file_is_the_scripts() -> None:
    """``impact/cards-later/kinds_in_decks.py``'s output with the lands recounted and
    the powers added by ``fix/powers_lands.py`` and the copies of a card's own name by
    ``impact/counts3-d/add_named.py``, to the byte."""
    raw = files("mtg_utils.data").joinpath("kinds_in_decks.json").read_bytes()
    digest = "5ca6262d8847c6b2ae6794a9d8b16f5e251786373bd88a43525cb7d29df56b82"
    assert hashlib.sha256(raw).hexdigest() == digest


@pytest.mark.parametrize(
    ("name", "takes", "chance", "casts", "seen"),
    [
        # an artifact is 0.060 of a deck: 1 - 0.94 ** 4 = 0.219; a two-drop; a quarter
        # for the others of the kind that are there: (4 x 0.060 - 0.219) / 4
        # how much of the kind the card's own set plays (nonland share x .575 nonland
        # cards): AFR .0853, 1 - .951 ** 4
        ("Ingenious Smith", (("types:Artifact",),), 0.182, (0.872, 0.753), 0.004),
        # an enchantment 0.042: 1 - 0.958 ** 6 = 0.227
        # MKM .0955: 1 - .945 ** 6; the rest of the mean .33 passed over, a quarter
        ("Case File Auditor", (("types:Enchantment",),), 0.287, (0.838, 0.654), 0.011),
        # Dwarves and Equipment, 0.09 of the spells of the sets that play them
        # HOB .1978: 1 - .886 ** 4
        ("Dáin's Company", (("kinds:Dwarf|Equipment",),), 0.383, (0.872, 0.753), 0.018),
    ],
)
def test_a_typed_look_finds_its_kind_as_often_as_it_is_there(
    name, takes, chance, casts, seen
) -> None:
    assert _link(name, "to_hand").takes == takes
    for board, cast in zip((LIMITED, BRAWL), casts, strict=True):
        got = di.cards_gained(test_card(name), board)
        assert got == pytest.approx((chance + seen) * 0.95 * cast, rel=0.02)


def test_a_look_is_the_quick_pass_s_reading() -> None:
    noted: list[str] = []
    di.link_cards(_link("Ingenious Smith", "to_hand"), note=noted.append)
    assert di.LOOKED_TAKE in noted


def test_a_look_that_keeps_two_finds_the_second_less_often() -> None:
    """Tazri, Beacon of Unity keeps up to two of the six: more than the chance of one,
    less than twice it."""
    look = _link("Tazri, Beacon of Unity", "to_hand")
    assert (look.looked, look.amount) == (6, 2)
    assert di._finds(look) < di.cards_kept(look) < 2 * di._finds(look)


def test_a_bound_on_the_power_takes_part_of_the_creatures() -> None:
    """ "A creature card with power 3 or less" (Water Tribe Rallier): 0.80 of the
    creature CARDS of a deck, a two-faced card by its front face (0.86 of the creatures
    on a board on turn 5)."""
    whole = di._arm_share(("creature",))
    small = di._arm_share(("creature", "power:LE:3"))
    assert whole == pytest.approx(0.343, abs=0.002)
    assert small == pytest.approx(0.796 * whole, rel=0.002)
    # 1 - (1 - 0.2734) ** 4 = 0.721, and 4 x 0.2734 - 0.721 more that fit
    # its price is there on .720 uses a seen copy by hand, 0.721 + 0.373 / 4 cards a use, 0.95 of them: 0.557
    rallier = test_card("Water Tribe Rallier")
    assert di.cards_gained(rallier, LIMITED) == pytest.approx(0.557, abs=0.002)


def test_a_mana_value_cuts_the_spells_of_a_kind_and_never_its_lands() -> None:
    """ "A Plains card or a creature card with mana value 3 or less" (Airlift Chaplain;
    a land's mana value is 0, CR 202.3a): 0.413 x 0.425 of a deck are Plains."""
    whole = di._arm_share(("kinds:Plains",))
    assert whole == pytest.approx(0.175, abs=0.002)
    assert di._arm_share(("kinds:Plains", "mv<=3")) == pytest.approx(whole)
    humans = di._arm_share(("kinds:Human",))
    assert di._arm_share(("kinds:Human", "mv<=3")) == pytest.approx(
        0.690 * humans, rel=0.01
    )


def test_a_card_set_aside_is_as_likely_there_as_its_own_kind() -> None:
    """ "Target noncreature, nonland card from your graveyard" (Practiced Scrollsmith):
    the stock of ``data/graveyard_counts.json`` its filter asks for."""
    link = _link("Practiced Scrollsmith", "play")
    assert link.grave_kind == "noncreature"
    chance = bp.buried_any(f"{GRAVE}yours:noncreature", LIMITED, 4)
    assert di._found(link, LIMITED, 5) == pytest.approx(chance)


# invariant: a look that keeps any card
def test_a_look_that_names_no_kind_is_certain() -> None:
    got = di.cards_gained(test_card("Impulse"), LIMITED)
    assert got == pytest.approx(1.3005, abs=1e-3)


def test_any_number_of_a_kind_nothing_reads_can_be_none() -> None:
    """ "You may put any number of snow permanent cards from among them into your
    hand": of six cards perhaps none (G795 (4))."""
    card = test_card("Glacial Revelation")
    (link,) = di.counted_links(card)
    assert di.unread_word(link, card, LIMITED) == di.MAY_BE_NONE
    assert di.cards_gained(card, LIMITED) == 0


# invariant: a land or a draw, one card whichever comes; it fails with the arm weighed
# at the condition value
def test_what_an_if_you_did_not_draws_is_the_looks_other_half() -> None:
    """Inscribed Tablet: a land among five, else a card drawn: always one card, and four
    seen: (1 + (5 x 0.425 - 0.937) x 0.25) x the delivered share x its uses."""
    links = card_draw_links(test_card("Inscribed Tablet"))
    look = next(one for one in links if one.verb == "Dig")
    assert di._finds(look) == pytest.approx(1 - 0.575**5, abs=1e-6)
    assert di.cards_gained(test_card("Inscribed Tablet"), LIMITED) == pytest.approx(
        1.0850, abs=1e-3
    )


def test_a_subtype_is_read_in_the_decks_of_its_own_sets() -> None:
    """A Human is 0.164 of every set's spells and 0.219 of those its own sets play; a
    Plains two fifths of the lands of a deck that plays it."""
    assert ck.of_spells("kinds:Human") == pytest.approx(0.219, abs=0.002)
    assert ck.of_spells("kinds:Human") > ck.table()["subtypes"]["Human"]
    assert (ck.of_spells("kinds:Plains"), ck.of_lands("kinds:Human")) == (0.0, 0.0)
    assert ck.of_lands("kinds:Plains") == pytest.approx(0.413, abs=0.002)


@pytest.mark.parametrize(
    ("name", "zone", "window", "grave", "limited", "brawl"),
    [
        # a three-drop, 0.838 casts, 0.95, three quarters played by the next turn's end,
        # times the chance a spell lies in the graveyard (0.42; Brawl 0.35)
        ("Practiced Scrollsmith", "Graveyard", "next_turn", "yours", 0.251, 0.162),
        # one milled a use and played that turn, half the time
        ("Ark of Hunger", "Library", "turn", "", 0.608, 0.534),
    ],
)
def test_a_card_set_aside_to_play_is_a_card_gained(
    name, zone, window, grave, limited, brawl
) -> None:
    link = _link(name, "play")
    assert (link.from_zone, link.window, link.grave) == (zone, window, grave)
    assert (link.amount, link.amount_kind) == (1, "fixed")
    assert di.cards_gained(test_card(name), LIMITED) == pytest.approx(limited, abs=0.01)
    assert di.cards_gained(test_card(name), BRAWL) == pytest.approx(brawl, abs=0.01)


# invariant: a creature that left the battlefield and comes back is no card gained
def test_a_permanent_exiled_to_be_cast_again_is_no_draw() -> None:
    links = card_draw_links(test_card("Norin, Swift Survivalist"))
    assert not [one for one in links if one.route == "play"]


def test_the_two_arms_of_a_choice_are_added() -> None:
    """ "An artifact creature card or Vehicle card" (Szarekh, the Silent King)."""
    take = _link("Szarekh, the Silent King", "to_hand")
    arms = [di._arm_share(arm) for arm in take.takes]
    assert len(arms) == 2
    assert di.take_share(take) == pytest.approx(sum(arms))


def test_a_basic_land_type_counts_every_land_that_has_it() -> None:
    """A look for "a Forest card" finds a dual land too (the ruling G596 (4))."""
    assert ck.of_lands("kinds:Forest") == pytest.approx(0.4053, abs=0.0005)


def test_any_number_of_a_kind_passes_over_none_it_could_have_taken() -> None:
    """Marina Vendrell reveals seven and keeps the enchantments (the ruling G596 (1))."""
    got = di.link_cards(_link("Marina Vendrell", "to_hand"))
    # .277 of the nonland cards its set (DSK) plays, .575 of a deck
    assert got.gained == pytest.approx(7 * 0.277 * 0.575, rel=0.02)
    # every card of the kind is kept: none it could have taken is passed over
    assert got.filtered == pytest.approx(0)


@pytest.mark.parametrize("name", ["Ajani's Influence", "Monumental Henge"])
def test_a_look_for_a_kind_no_share_says_is_unsized(name) -> None:
    """ "A white card", "a historic card": no certain find (the ruling G596 (2))."""
    assert di.milled_word(_link(name, "to_hand")) == di.LOOKED_KIND
    assert di.cards_gained(test_card(name), LIMITED) == 0


@pytest.mark.parametrize(
    ("name", "looked", "amount", "takes"),
    [
        ("Break Out", 6, 1, (("creature",),)),
        # "up to two": one of them is the land that goes onto the battlefield
        ("Zimone's Experiment", 5, 1, (("creature",),)),
        ("Knight-Errant of Eos", 6, 2, (("creature", "unread"),)),
    ],
)
def test_a_card_a_second_instruction_moves_keeps_the_looks_kind(
    name, looked, amount, takes
) -> None:
    link = _link(name, "to_hand")
    assert (link.looked, link.amount, link.takes, link.filters) == (
        looked,
        amount,
        takes,
        0,
    )
    assert di.cards_kept(link) < amount


def test_a_look_at_as_many_cards_as_your_lands_finds_more_later() -> None:
    """Seismic Sense: a creature or land among the top X, X the lands you control."""
    link = _link("Seismic Sense", "to_hand")
    assert 0 < di.cards_kept(link, 1) < di.cards_kept(link, 6) < 1


# invariant: a look phase types as keeping none names no number to read
def test_a_look_that_keeps_none_leaves_its_put_alone() -> None:
    """Explore the Vastlands: the put is not read as none of the five."""
    link = _link("Wandering Archaic // Explore the Vastlands", "to_hand")
    assert link.amount != 0
