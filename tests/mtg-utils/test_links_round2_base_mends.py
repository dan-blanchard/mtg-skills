"""What the review of the second round's base found misread (its findings by number;
ruling G709). A range is the hand figure of the slice's table, a tenth either way."""

import hashlib
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import having, how_many, opened
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.creature_body import card_body
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draw_impact import cycled_share
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.families import FAMILIES, card_row, figures_by_way
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.links.life import card_life_links
from mtg_utils._analysis.links.token_bodies import card_token_body_links
from mtg_utils._analysis.links.ways import card_ways
from mtg_utils.testkit import test_card

_FAMILY = {family.name: family for family in FAMILIES}


def figure(name: str, family: str, part: str) -> float:
    """One part of one family's figure for a card, as the readout reads it."""
    ways = card_ways(test_card(name), LIMITED)
    got = figures_by_way(_FAMILY[family], ways, None)
    return sum(figure.value for figure in got if figure.part == part)


def _near(value: float, hand: float) -> bool:
    low, high = sorted((0.9 * hand, 1.1 * hand))
    return low <= value <= high


@pytest.mark.parametrize(
    ("name", "family", "part", "hand"),
    [
        # 7: it enters tapped as any such land does; the land is a card back in the hand
        # (.796 arrive x .95), beside the surveil's .13
        ("Arid Archway", "mana", "tapped entry", -0.292),
        ("Arid Archway", "mana", "had a use", 0),
        ("Arid Archway", "draw", "yours", 0.756 + 0.132),
        ("Azorius Chancery", "draw", "yours", 0.756),
        ("Lotus Field", "mana", "tapped entry", 0),  # two lands given up: unread
        ("Lotus Field", "draw", "yours", 0),
        # 6: a Treasure that costs more mana than it gives is made for no mana
        ("The Gold Saucer", "mana", "had a use", 0),
        ("Collector's Vault", "mana", "had a use", 0),
        ("Reckless Lackey", "mana", "had a use", 0),
        ("Spiked Pit Trap", "mana", "had a use", 0.361),  # the {5} is the damage's
        ("Narset's Rebuke", "mana", "had a use", 0.74),
        # 3 and 4: 4 damage x .09 of their casts on your turn x 1.48 turns out x .95
        ("Scytheclaw Raptor", "life", "theirs", 0.51),
        ("Scytheclaw Raptor", "life", "yours", 0),  # a spell you can hold (G698)
        ("Adrenaline Jockey", "life", "theirs", 0.51),
        # 6 damage x (.42 a turn x 1.28 rounds + .10 x .72) x .95; yours the same on
        # your casts, .43 and .11
        ("Ruric Thar, the Unbowed", "life", "theirs", 3.5),
        ("Ruric Thar, the Unbowed", "life", "yours", -2.6),
        ("Ash Zealot", "life", "theirs", 0),  # 5: "from a graveyard", opened
        ("Tokka & Rahzar, Terrible Twos", "life", "theirs", 0),
        # 1: .73 cast x ONE stun, on the opponents' side the condition is met
        ("Fear of Immobility", "taps", "theirs: kept down", 0.73),
        ("Fear of Immobility", "taps", "theirs: tapped", 0.73),
        ("Crimestopper Sprite", "taps", "theirs: kept down", 0.27),  # evidence: a price
        # "power 2 or less": .796 arrive x .80 have one
        # .64 as if the land were free: it goes for a basic, .048 of the copies seen for
        # this (data/land_uses.json), a creature of yours to aim at .83 of the time
        ("Escape Tunnel", "effect_events", "GenericEffect/AddStaticMode: yours", 0.04),
        # 9: {2} x .60 cast x .33 to .44 (three opposing creatures, turns 6 to 8)
        ("Lashwhip Predator", "cost", "own_arrival", 0.46),
        # {2} x .76 cast x .34 (a creature of two colours, by your own count in TDM)
        ("Ghostfire Slice", "cost", "own_arrival", 0.51),
        # {U} x .76 x .22 (a second spell in a turn, turn 5)
        ("Ertai's Scorn", "cost", "own_arrival", 0.167),
        # {2} x .738 cast x .09: your life at 5 or less, .036 to .16 on turns 6 to 9
        ("The End", "cost", "own_arrival", 0.13),
        ("Orysa, Tide Choreographer", "cost", "own_arrival", 1.07),
        # 8: .42 attacks a turn x 1.48 turns out x .34 extra mana with a use x .95 is
        # .20 were it never turned over; its front is up on about .6 of those turns
        ("Conduit of Storms", "mana", "had a use", 0.12),
        ("Flamecache Gecko", "mana", "had a use", 0.571),
        # 10: a static land play .30 x .12, the counted chance of another Elf in HOB
        ("Thranduil's Company", "mana", "had a use", 0.0365),
        # 11: .7 of the keyword read 3.39, 2.93 and 2.13; .12, 0 and .5 of it
        ("Niv-Mizzet, Guildpact", "protection", "yours", 3.39 / 0.7 * 0.12),
        ("Yawgmoth, Thran Physician", "protection", "yours", 0),
        ("Elenda, Saint of Dusk", "protection", "yours", 1.5),
        # 2: .187 for the next spell, and the raid copy at .7 of it
        ("Howl of the Horde", "effect_events", "CopySpell: yours", 0.318),
        # 13: .434 attacks x .32, the counted Equipment on the turns a seen copy attacks
        # (mostly 7 and later: .29 to .36), twice as many in FIN
        ("Barret Wallace", "life", "theirs", 0.29),
        # as many others as BLB's boards hold
        ("Valley Rotcaller", "life", "theirs", 0.51),
        # 14: each player's Lander: theirs beside yours, never netted
        # .018 x the 1.145 of a one-drop's own death
        ("Edge Rover", "mana", "had a use", 0.0206),
        ("Edge Rover", "mana", "theirs: had a use", 0.0206),
        # their land drops, about .5 a turn from turn 7 on (their_lands' own steps: .63,
        # .54, .47), x 1.77 rounds x 2 life
        ("Polluted Bonds", "life", "theirs", 1.77),
        ("Polluted Bonds", "life", "yours", 1.77),
        # the five-colour line opened, as Courier's Briefcase's is; its land stays
        # .2 uses a seen copy at the counted share of five colours, 3 life each
        ("Everything Pizza", "life", "aimed", 0.6),
        ("Izzet Generatorium", "draw", "yours", 0),  # its condition is unread
    ],
)
def test_the_reviews_cards(name: str, family: str, part: str, hand: float) -> None:
    assert _near(figure(name, family, part), hand)


@pytest.mark.parametrize("name", ["Ash Zealot", "Tokka & Rahzar, Terrible Twos"])
def test_a_cast_hardly_anyone_makes_is_open(name: str) -> None:
    assert {o.word for o in opened.open_lines(test_card(name)).values()} == {
        opened.RARE_CAST
    }


def test_a_count_of_energy_paid_is_open() -> None:
    """Izzet Generatorium: "Activate only if you've paid or lost four or more {E} this
    turn"; a cost that counts the same energy (Blaster Hulk) is a cost cut's to read, no
    condition."""
    lines = opened.open_lines(test_card("Izzet Generatorium")).values()
    assert {line.word for line in lines} == {opened.ENERGY_PAID}


def test_a_type_chosen_as_it_resolves_sweeps_no_creature() -> None:
    """Season of Gathering: "Choose artifact or enchantment. Destroy all permanents of
    the chosen type" (the options stand on the filter: ``misparsed_shapes``): .530 of
    theirs and .691 of yours, had the type gone unread."""
    assert figure("Season of Gathering", "leave", "theirs") == 0
    assert figure("Season of Gathering", "leave", "yours") == 0


def test_a_copy_of_a_card_picked_from_exile_is_a_creatures() -> None:
    """The Cloning of Shredder: chapter I exiles a creature card, "II, III — Create a
    token that's a copy of a card exiled with this Saga": each chapter's copy is of
    that creature card, an average creature."""
    links = card_token_body_links(test_card("The Cloning of Shredder"))
    assert [(link.chapter, link.source) for link in links] == [
        (chapter, "average") for chapter in (1, 2, 3)
    ]


def test_your_life_at_five_or_less_is_the_scripts_count() -> None:
    """``impact/round2-base-mends/life_at_most.py`` (G709.6), .03 to .11 by the review's
    own query on turns 6 to 8; another starting life has no count."""
    path = files("mtg_utils").joinpath("data/life_at_most.json")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == (
        "5245c2f666b1bc6afdb06f00211f09c731565f767527f6ff98f8dbb454039009"
    )
    got = [having.life_at_most(5, LIMITED, turn) or 0 for turn in (6, 7, 8)]
    assert got == pytest.approx([0.036, 0.076, 0.119], abs=1e-3)
    assert having.life_at_most(5, im.COMMANDER, 7) is None


def test_a_cut_for_four_draws_of_theirs_saves_almost_nothing() -> None:
    assert figure("Even the Score", "cost", "own_arrival") < 0.06


@pytest.mark.parametrize(
    ("name", "part"), [("Luminollusk", "yours"), ("Momentum Breaker", "yours")]
)
# invariant: a count whose least is one keeps row WW.9's status
def test_an_amount_read_as_one_is_a_quick_reading(name: str, part: str) -> None:
    # 12: row WW.9's own status, which the figure prints
    from mtg_utils._analysis.links import life_impact

    assert life_impact.input_status(life_impact.ONE_ROW, LIMITED) == "quick pass"
    assert figure(name, "life", part) > 0


def test_what_is_given_up_buys_the_stun_alone() -> None:
    """Vengeful Villagers taps without it: no more given up than counters put (.304)."""
    given = sum(
        got.value
        for got in figures_by_way(
            _FAMILY["leave"], card_ways(test_card("Vengeful Villagers"), LIMITED), None
        )
        if got.part.startswith("yours: paid")
    )
    assert _near(given, 0.304)


@pytest.mark.parametrize(
    ("name", "hand"),
    [("Ghostly Dancers", 0.355 + 0.044), ("Gremlin Tamer", 0.74 + 0.095)],
)
def test_an_enchantment_entering_makes_a_token_as_often_as_it_is_counted(
    name: str, hand: float
) -> None:
    """The enchantments of yours that enter while it is out, in the decks of the sets
    that play them (``data/turn_events.json``); a Room unlocked whole hardly ever: the
    line's second event, added."""
    assert im.bodies(test_card(name), LIMITED) == pytest.approx(hand, rel=0.1)


def test_a_kicked_gain_is_nothing_on_the_plain_cast() -> None:
    (gain,) = [
        link
        for link in card_life_links(test_card("Stronghold Arena"))
        if link.delivery == "triggered:enters"
    ]
    assert how_many.amount_on(gain.amount_key, gain, {}, LIMITED, 3) == 0


@pytest.mark.parametrize(
    ("name", "cycled"), [("Gempalm Incinerator", True), ("Lightning Rift", False)]
)
def test_a_card_cycled_kills_as_often_as_it_is_cycled(
    name: str, *, cycled: bool
) -> None:
    card = test_card(name)
    (link,) = [
        link
        for link in card_leave_links(card, 0.5)
        if link.creature and link.delivery == "triggered:cycled"
    ]
    assert (im.as_cycled(card, link, LIMITED) == cycled_share(card, LIMITED)) == cycled
    assert im.impact(card, LIMITED, "theirs")[0] < 0.4


def test_an_arm_the_opponent_chooses_takes_what_the_offer_leaves() -> None:
    # 15: the Landers are counted, and the two counters "if they don't" at the rest of
    # that one choice (row R2B.G8.o4)
    rows = ac.classify(card_row(test_card("Terrapact Intimidator"), LIMITED))
    assert ac.card_class(rows) == "covered"


def test_all_other_creatures_than_the_tokens_just_made_are_all_of_theirs() -> None:
    """Martial Coup: "Create X 1/1 white Soldier creature tokens. If X is 5 or more,
    destroy all other creatures": "other" spares the Soldiers and none of theirs."""
    (sweep,) = [
        k for k in card_leave_links(test_card("Martial Coup")) if k.verb == "DestroyAll"
    ]
    assert (sweep.reach, sweep.whose, sweep.narrowed) == ("all", "either", ())


def test_a_card_exiled_face_down_is_played_once() -> None:
    """Lobelia, Defender of Bag End exiles the top card of each opponent's library as
    she enters; "you may play a card exiled with Lobelia" is her other ability's, one
    link and not two."""
    links = card_draw_links(test_card("Lobelia, Defender of Bag End"))
    assert [(k.verb, k.delivery) for k in links] == [("CastFromZone", "activated")]


def test_counters_unless_it_escaped_are_the_body_cast_from_the_hand() -> None:
    """Polukranos, Unchained (0/0) "enters with six +1/+1 counters on it. It escapes
    with twelve +1/+1 counters on it instead": a 6/6 from the hand (CR 702.138b)."""
    body = card_body(test_card("Polukranos, Unchained"))
    assert (body.power, body.toughness, body.unread) == (6, 6, "")


def test_an_instead_on_a_paid_cost_is_a_way_its_caster_need_not_take() -> None:
    """Dragon's Fire: "you may reveal a Dragon card from your hand ... If you revealed a
    Dragon card ..., deals damage equal to the power of that card or creature instead":
    the second damage is under the cost its caster chose to pay."""
    links = [k for k in card_leave_links(test_card("Dragon's Fire")) if k.condition]
    assert {(k.condition, k.avoidable) for k in links} == {
        ("AdditionalCostPaidInstead", True)
    }
