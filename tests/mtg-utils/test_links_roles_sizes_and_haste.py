"""ADR-0070's amendment "a Role on the creature named before, a token's counted size, and
haste for the turn" (slice words-4): real cards through the public entries on the real
boards, each inside a range around a figure worked by hand before the code ran
(``~/mtg/tuner-work/cause-graph/impact/words-4/table.tsv``; the Roles' by its
``hand_roles.py``: the casts by turn, a creature of yours there, the band step of the
creatures you have, off the data files alone; the tokens' by ``hand_sizes.py``: a body
of each size over its stay from the turn it is made; the hasty attacks' by
``hand_haste.py``)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import arriving_bodies as arb
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import token_body_impact as tbi
from mtg_utils._analysis.links import token_counts
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.creature_body import CreatureBody
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.links.token_bodies import card_token_body_links

LIMITED, BRAWL = BOARDS["limited"], BOARDS["brawl"]


def card(name: str) -> dict:
    return testkit.test_card(name)


def _near(value: float, hand: float, by: float = 0.02) -> bool:
    return hand * (1 - by) < value < hand * (1 + by)


def _figure(name: str, family: str, part: str, board=LIMITED) -> float:
    """What the readout says of ``name`` in one part of one family; 0 for none."""
    return sum(
        figure.value
        for one in vr.card_readout(card(name), board).families
        if one.family == family
        for figure in one.figures
        if figure.part == part
    )


def _not_read(name: str, board=LIMITED) -> bool:
    return bool(vr.card_readout(card(name), board).not_read)


# ── a Role attached to "it" ──────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "hand", "by"),
    [
        ("Monstrous Rage", 2.901, 0.02),  # +1/+1 and trample from its cast
        ("Royal Treatment", 1.696, 0.02),  # +1/+1; its ward {1} is read by nothing
        # their creature is 1/1 for as long as it stays: the hand takes one kind's stay
        ("Vantress Transmuter // Croaking Curse", 1.315, 0.12),
    ],
)
def test_a_role_goes_on_the_creature_the_line_names_before_it(name, hand, by):
    assert _near(_figure(name, "boosts", "yours"), hand, by)
    assert not _not_read(name)


def test_a_role_on_the_card_put_there_is_in_that_bodys_size():
    """Return Triumphant: .602 creatures come back; the Young Hero's counter comes with
    the first attack, a turn later. Its boost is no number beside the arrival's."""
    returned = card("Return Triumphant")
    assert not [link for link in card_boost_links(returned) if link.token_unread]
    (put,) = [link for link in card_enter_links(returned) if link.role]
    assert (put.role, put.role_later) == (1, 1)
    now = arb.link_arrived(replace(put, role_later=0), returned, LIMITED)
    later = arb.link_arrived(put, returned, LIMITED)
    assert 0.05 < now.events.presence - later.events.presence < 0.11
    presence = _figure("Return Triumphant", "arrivals", "yours, the arrivals' presence")
    assert _near(presence, 5.340 + 1.211, 0.03)
    assert not _not_read("Return Triumphant")


# invariant: these Roles name their creature themselves, or every Rat at once
def test_the_other_roles_stay():
    assert _near(_figure("Curse of the Werefox", "boosts", "yours"), 2.928)
    witch = card("Twisted Sewer-Witch")
    (role,) = [link for link in card_boost_links(witch) if link.token_unread]
    assert bi.link_boosted(role, witch, LIMITED).value == 0


# ── the counters something counts on a token just made ───────────────────────────
BODIES = "creature tokens' bodies"


# each by hand from the file's curve: the sum over the own turns it is made on (its
# casts there, .95 a spell resolves) of the sizes counted there, each at its share, of a
# token's rents over the turns it stays (``curve``: ``token rent``, the token's own step,
# power less toughness where they differ)
# invariant: the figure the base's code reads, by hand from the curve
@pytest.mark.parametrize(
    ("name", "hand", "by"),
    [
        # as many as your lands; one token, .84 cast x .85 that a land came that turn x .7
        # that their number is prime = .50 (.59 without the land)
        ("Zimone, All-Questioning", 7.53, 0.03),
        # as many as your differently named lands; the uses' turns are the code's own
        ("Emil, Vastlands Roamer", 1.13, 0.03),
        ("Wild Hypothesis", 9.60, 0.03),  # X: every land but one
        ("Fractal Anomaly", 4.81, 0.03),  # the cards drawn this turn
        # a 1/1 and one more counter at each use: the uses before it, and this one too
        ("Alien Invasion", 16.75, 0.03),
        ("Iroh, Tea Master", 17.44, 0.03),
        ("Intrude on the Mind", 8.59, 0.03),  # a 3/3 flier
        # the back of a land: a 1/1 and a counter for each land
        ("Zanarkand, Ancient Metropolis // Lasting Fayth", 5.19, 0.03),
    ],
)
def test_counted_counters_are_the_size_of_the_token(name, hand, by):
    assert _near(_figure(name, BODIES, "yours"), hand, by)
    assert not _not_read(name)


@pytest.mark.parametrize(
    "name", ["Zimone, All-Questioning", "Wild Hypothesis", "Alien Invasion"]
)
def test_the_same_counters_are_no_boost_beside_the_size(name):
    placed = [
        link
        for link in card_boost_links(card(name))
        if link.on_made and link.amount != "fixed"
    ]
    assert placed
    for link in placed:
        part = bi.link_boosted(link, card(name), LIMITED)
        assert (part.value, part.word) == (0, bi.ITS_SIZE)


# invariant: the base's tokens stand within their own rents
@pytest.mark.parametrize(
    "name",
    [
        "Zimone, All-Questioning",
        "Wild Hypothesis",
        "Fractal Anomaly",
        "Iroh, Tea Master",
        "Intrude on the Mind",
    ],
)
def test_no_token_is_worth_more_than_a_creature_card_of_its_size(name):
    """The card's figure against plain creature bodies of the sizes counted on each turn
    it can be made, over the same turns: the counters are in the size alone, so never
    more than the card's body, and within five parts in a hundred of the same sum over a
    token's own rents."""
    (link,) = [one for one in card_token_body_links(card(name)) if one.laid]
    seen = set()

    def plain(turn: int, *, token: bool) -> float:
        total = 0.0
        for body, share in token_counts.bodies_on(card(name), link, LIMITED, turn):
            seen.add(body.power)
            alone = CreatureBody(
                creature=True,
                power=body.power,
                toughness=body.toughness,
                flying=link.body.flying,
                keywords=link.body.keywords,
            )
            total += share * sum(
                there * points
                for at, there in tbi.token_stay(turn, LIMITED, one_turn=False)
                for _source, _part, points in bp.rents_on(
                    alone, LIMITED, at, token=token
                )
            )
        return total

    def worth(*, token: bool) -> float:
        return im.body_worth(
            card(name), link, LIMITED, lambda turn: plain(turn, token=token)
        )

    most, own = worth(token=False), worth(token=True)
    figure = _figure(name, BODIES, "yours")
    assert own * 0.95 < figure <= most + 1e-9
    assert len(seen) > 1
    assert min(seen) > 0


# invariant: a printed number is the boost number's, a count no file holds stays open
def test_the_counters_that_are_not_a_counted_size():
    assert _near(_figure("Additive Evolution", BODIES, "yours"), 4.391)
    assert _near(_figure("Additive Evolution", "boosts", "yours"), 7.012)
    assert _near(
        _figure("Snarl Song", BODIES, "yours"), 8.67
    )  # two 2/2 tokens, at a token's rents
    assert _near(_figure("Slime Against Humanity", BODIES, "yours"), 6.511)
    assert _not_read("Slime Against Humanity")


# invariant: they were open before; read as ONE they would lose their word for nothing
@pytest.mark.parametrize(
    "name", ["Kasmina, Enigma Sage", "Primo, the Unbounded", "Lattice Library"]
)
def test_a_token_whose_number_no_file_holds_keeps_its_word(name):
    """The X of a loyalty ability, the damage dealt, the counters on the card: the
    token stands at the least size and its counters stay open."""
    assert not any(link.laid for link in card_token_body_links(card(name)))
    assert _not_read(name)


def test_counters_on_the_card_itself_for_what_it_mills_and_what_left():
    """Ooze Patrol: the creature cards buried and those of the two it mills (without the
    mill 3.67). Kutzil's Flanker: the creatures that died, of those that left."""
    assert _near(_figure("Ooze Patrol", "boosts", "yours"), 4.33)
    assert _near(_figure("Kutzil's Flanker", "boosts", "yours"), 0.392)


# ── haste for the turn, given to another body ────────────────────────────────────
ATTACKS = "theirs, attacks of your creatures it gives haste"
OWN_ATTACK = "theirs, its own haste's arrival attack"


# invariant: tokens that stay keep the figure they had
@pytest.mark.parametrize(
    ("name", "hand"),
    [
        ("Rally at the Hornburg", 0.571),  # every Human: its two Soldiers
        ("Midnight Mayhem", 0.808),  # three Gremlins; menace and lifelink unread
        ("Artistic Process", 1.200),  # a 3/3 flier, one of three options
        ("Song of Totentanz", 1.328),  # as many Rats as the X paid
        # half of the artifacts lost go on a turn of yours, three in four spells
        ("Krenko, Baron of Tin Street", 0.103),
        # (MOM casts .76 of the average deck's instants and sorceries)
        ("Baral and Kari Zev", 0.247),
    ],
)
def test_the_tokens_a_line_makes_attack_the_turn_it_gives_them_haste(name, hand):
    assert _near(_figure(name, "boosts", ATTACKS), hand)
    assert not _not_read(name)


def test_haste_beside_a_card_drawn_waits_for_a_creature_of_that_turn():
    assert _near(_figure("Expedite", "boosts", OWN_ATTACK), 0.348)
    assert not _not_read("Expedite")


# invariant: the tokens of an ability were read, and so was a card put there for the
# turn
@pytest.mark.parametrize(
    ("name", "part", "before"),
    [
        ("Mardu Monument", ATTACKS, 0.733),
        # Pull at its own six mana (CR 709.3a): .418 x .658 / .526 of the copies cast
        ("Push // Pull", OWN_ATTACK, 0.52),
    ],
)
def test_the_haste_read_before_stays(name, part, before):
    assert _near(_figure(name, "boosts", part), before)


# invariant: the figure the base's code reads, by hand from the curve
@pytest.mark.parametrize(
    ("name", "body"),
    [
        # by hand: the token's rent on the turn it is made, at the file's size and
        # step, for your own half of that round
        ("Salt Road Skirmish", 1.504),  # two 1/1 Warriors of that turn alone
        ("Harried Dronesmith", 2.524),  # a 1/1 Thopter that flies, each turn
        ("Old Hob, Alleycat Blues", 2.547),  # a 2/2, each turn
        ("Molten Duplication", 1.53),  # a copy, TK.2
        ("Devastating Onslaught", 3.44),
    ],
)
def test_a_token_of_one_turn_attacks_once_by_its_body(name, body):
    assert _figure(name, "boosts", ATTACKS) == 0
    assert _figure(name, "boosts", OWN_ATTACK) == 0
    assert _near(_figure(name, "creature tokens' bodies", "yours"), body)
    assert not _not_read(name)


@pytest.mark.parametrize(
    "name",
    [
        "Molten Duplication",  # the haste's figure is heard by the card's row
        "Devastating Onslaught",
        "Dragonbroods' Relic",  # flying and lifelink are in its token's body
        "Stasis Field",  # the defender is the attack its lock takes
    ],
)
def test_a_keyword_another_number_reads_is_no_silent_effect(name):
    assert not _not_read(name)


# invariant: haste given to a token for good is open, for its body never reads one (her
# other line is open too, so the word is asked for by its own line)
def test_haste_a_token_is_given_for_good_stays_open():
    name = "Chandra, Acolyte of Flame"
    (makes,) = card_token_body_links(card(name))
    assert makes.taught == ("haste",)
    left = {
        one.ability: one.why for one in vr.card_readout(card(name), LIMITED).not_read
    }
    assert left["unit 1"] == "silent: a keyword handed out"


# invariant: vigilance, indestructible and hexproof for a turn have no number
@pytest.mark.parametrize("name", ["Pym Particles", "Inspiring Call", "Veil of Summer"])
def test_the_other_keywords_for_a_turn_stay_open(name):
    assert _not_read(name)
