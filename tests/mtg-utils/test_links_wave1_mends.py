"""The mends of the round's first two reviews (``links/gates.py`` and its kin): what died
this turn and a Class's level at their counted chances, haste counted once, tapped
creatures on every turn. Each range is worked by hand from limited's pinned figures, a
tenth or so either way."""

from __future__ import annotations

import hashlib
from dataclasses import replace
from importlib.resources import files

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import (
    answers,
    bodies,
    draw_impact,
    draws,
    effect_events,
    effect_events_impact,
    gates,
    how_many,
    impact,
    learned,
    made_body_impact,
    mill_impact,
    protection_impact,
    token_body_impact,
)
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._card_ir.trees import trees_for

HASTE = "theirs, attacks of your creatures it gives haste"


def _figure(name: str, family: str, part: str) -> float:
    read = vr.card_readout(testkit.test_card(name), LIMITED)
    return sum(
        f.value
        for fam in read.families
        if fam.family == family
        for f in fam.figures
        if f.part.startswith(part)
    )


def test_the_class_curve_is_the_scripts_byte_for_byte():
    raw = files("mtg_utils").joinpath("data/class_levels.json").read_bytes()
    assert (
        hashlib.sha256(raw).hexdigest()
        == "8112943ece32605629eff27569b5c26d2fea76bbe017bf96383683c37855ba6a"
    )


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # 1.61 turns out x .95 x .3 (a creature died on that turn of yours)
        ("Zombie Ogre", "effect events", "VentureIntoDungeon", 0.40, 0.52),
        # 1.93 turns x .95 x .28
        ("Cackling Prowler", "boosts", "counters placed", 0.38, 0.55),
        # .837 cast x .95 x .55 (its player picks the turn), the counter's stay beside
        ("Blacksnag Buzzard", "boosts", "counters placed", 0.36, 0.47),
        # 5 life x .73 x .95 x .59
        ("Hollowhenge Scavenger", "life", "yours", 1.85, 2.2),
        # 3 mana x .73 cast x .59
        ("Dreaded Bat-Cloud", "cost changes", "own_arrival", 1.15, 1.9),
        # 3.08 at .7; on either turn of a round .43 to .52 on turns 5 to 7: x .7
        ("Barad-dûr", "bodies made (no token)", "yours", 1.95, 2.45),
        # .789 cast x .95 x .58
        ("Rictus Robber", "tokens", "yours", 0.39, 0.48),
        # a creature of YOURS: 1.93 turns x .95 x .14, on your own turn
        ("Faramir, Field Commander", "card draw", "yours", 0.23, 0.29),
        # level 3 at {5}: 3.0 turns x .14 standing there x .42 attacks x .95 x half a round
        # of +2.4/+2.4 on one creature, the points past size 6 bent
        # (a Class stays as counted for a Class: mends-a, x 1.3 to 1.7)
        ("Party Dude", "boosts", "yours", 0.29, 0.41),
        # two cards x .52 of the seen copies come to level 2 x .95
        ("Wizard Class", "card draw", "yours", 1.14, 1.4),
        # an activated haste once: the number before it was read in two places
        ("Raccoon Rallier", "boosts", HASTE, 1.2, 1.4),
        ("Hanweir Battlements", "boosts", HASTE, 1.2, 1.4),
        # creatures tapped by an attack, on every turn: 2.88 turns x .44 for .78
        ("Lost in the Maze", "protection", "yours", 0.7, 0.9),
        # +2/+2's .352, with flying .360, at 1 - (1 - .2) ** 2.1 = .4
        ("Revelation of Power", "boosts", "theirs, a trick's damage", 0.34, 0.38),
        # an artifact gone: 2.27 turns x (.10 yours + .10 theirs + .13 his outlet's) x .7
        ("Krenko, Baron of Tin Street", "tokens", "yours", 0.47, 0.62),
        # 2.77 turns x (.056 discards + .22 of its own loot) x .7 paid x .7 a creature
        ("Wharf Infiltrator", "tokens", "yours", 0.32, 0.42),
        # the one flip: .963 of a use x .425 a land; .67 at .7
        (
            "Bruse Tarl, Roving Rancher",
            "tokens",
            "yours",
            0.477,
            0.581,
        ),  # event counted (worked: Monument to Endurance, Bruse Tarl)
        # chapters add: .81 + .71
        ("History of Benalia", "tokens", "yours", 1.4, 1.65),
        # .81 + .71 + .60, a copy of the token still there taken as sure (HIGH)
        ("Three Blind Mice", "tokens", "yours", 1.9, 2.2),
        # the exile bought with a token: .378 x .44 / .7, LTR's tokens
        ("Shire Shirriff", "removal", "theirs", 0.213, 0.262),
        # hexproof for .27 of the round it came, 1.12 for half of it
        ("Zurgo and Ojutai", "protection", "yours", 0.53, 0.66),
        ("Crew Captain", "protection", "yours", 0.45, 0.56),
        # with flash it comes on their turn: half a round
        ("Drownyard Behemoth", "protection", "yours", 0.52, 0.64),
        # .84 cast x .54 that a spell is there, 2.0 attacks x .7 x .28 later
        ("Slickshot Lockpicker", "effect events", "GenericEffect", 0.41, 0.5),
        # one life past what it kills x .77 cast x .08 with trample
        ("Ram Through", "life", "theirs", 0.045, 0.07),
        # {R} and its own {T}, two mana a use at 1.3 attacks
        ("Hanweir Battlements", "boosts", "abilities' mana", -1.45, -1.18),
    ],
)
def test_the_figure_is_the_hand_figure(name, family, part, low, high):
    assert low < _figure(name, family, part) < high


@pytest.mark.parametrize("name", ["Raccoon Rallier", "Hanweir Battlements"])
def test_a_haste_an_ability_gives_is_the_ability_numbers_alone(name):
    card = testkit.test_card(name)
    alone = ab.ability_boosts(card, LIMITED).life
    assert alone > 0
    assert bi.boosted(card, LIMITED).life == 0
    assert _figure(name, "boosts", HASTE) == pytest.approx(alone)


# invariant: read before too; the haste of a creature that is gone with the turn is not
# its own (``test_links_returns_and_arrival_fights``)
def test_a_haste_a_trigger_gives_stays_the_boost_numbers():
    assert bi.boosted(testkit.test_card("Rapid Augmenter"), LIMITED).life > 0


def test_when_a_death_is_looked_at_decides_its_chance():
    def at(when: str) -> float:
        return gates.died(how_many.DIED_ANY, 1, 6, when)

    assert at(gates.OWN_TURN) == pytest.approx(0.288, abs=0.001)
    assert at(gates.AS_CAST) == pytest.approx(0.584, abs=0.001)
    assert at(gates.EITHER_TURN) == pytest.approx(0.489, abs=0.002)
    assert gates.died(how_many.DIED, 1, 5, gates.OWN_TURN) == pytest.approx(
        0.114, abs=0.001
    )


def test_a_level_is_reached_later_and_by_fewer_the_dearer_it_is():
    def reached(level: int, mana: int) -> float:
        gate = gates.Gate(gates.LEVEL, level, mana)
        return sum(n for _t, n in gates.gained(gate, 1, LIMITED, "other"))

    # .769 of the seen copies are cast; about .68 of them reach a {1}{B} level 2
    assert 0.47 < reached(2, 2) < 0.58
    assert 0.06 < reached(3, 7) < 0.13


def test_the_level_and_its_price_are_the_cards_own():
    assert gates.level_gate(testkit.test_card("Warlock Class"), 3) == gates.Gate(
        gates.LEVEL, 3, 7
    )


def test_each_answer_is_its_own_effects():
    """A +1/+1 counter's number does not answer for the keyword counter beside it. The
    charge counters a taken Spacecraft holds until the turn ends are the take's."""

    def silent(card: dict, unit: int) -> tuple[str, ...]:
        row = next(u for u in fm.card_row(card, LIMITED)["units"] if u["unit"] == unit)
        (tree, *_rest) = trees_for(dict(card))
        return answers.unanswered(answers.typed(tree.units[unit]), row["links"])

    marvel = testkit.test_card("Captain Marvel, Earth's Protector")
    assert silent(marvel, 0) == (answers.KEYWORD_PUT,)
    assert not silent(testkit.test_card("Systems Override"), 0)
    # a keyword counter whose keyword a rent reads is answered
    assert not silent(testkit.test_card("Acrobatic Cheerleader"), 0)


def test_a_lock_on_turning_face_up_is_read_as_nothing() -> None:
    # hardly any creature is face down
    (line,) = learned.learned_lines(testkit.test_card("Unable to Scream"), LIMITED)
    assert line.amount == 0


def test_a_chosen_nothing_and_a_counted_death_of_learned_lines():
    def amount(name: str) -> float:
        (line,) = learned.learned_lines(testkit.test_card(name), LIMITED)
        return line.amount

    assert amount("Karlov Watchdog") > 1
    # an Enduring card comes back once it has died: .48 of copies of a one-drop, fewer
    # of a dearer one
    assert 0.35 < amount("Enduring Curiosity") < amount("Enduring Vitality") < 0.5


# ── the reviews' surviving faults, each on a real card ─────────────────────────────


def test_a_copy_of_a_creature_is_no_noncreature_copy():
    def copies(card: dict) -> set[str]:
        links = effect_events.card_effect_event_links(card)
        return {lk.verb for lk in links if lk.verb.startswith("CopyTokenOf")}

    assert copies(testkit.test_card("Cackling Counterpart")) == set()
    assert copies(testkit.test_card("Mechanized Production")) == {
        "CopyTokenOf/noncreature"
    }


def test_a_land_that_grows_is_worth_more_than_its_first_size():
    card = testkit.test_card("Raging Ravine")
    link = next(lk for lk in bodies.card_made_body_links(card) if lk.grows)
    grown = made_body_impact._grown(card, link, LIMITED)
    still = made_body_impact._grown(card, replace(link, grows=0), LIMITED)
    # a 3/3 that attacks as a 4/4 the first time, a 5/5 the next: past size 6 a counter
    # is a turn's .55, of a body's 5.4
    assert 1.08 * still < grown < 1.25 * still


def test_a_price_its_trigger_asks_names_its_row():
    for name in ("Krenko, Baron of Tin Street", "Kavaron Harrier"):
        got = token_body_impact.token_bodies(testkit.test_card(name), LIMITED)
        assert "R2T.G9" in got.rows


def test_an_event_of_a_kind_asks_that_you_have_one():
    """ "Whenever a Rat you control becomes blocked, it gets +2/+0": the stated rate on
    the turns you have a Rat (.05 to .3 by turn), never on every turn (.264)."""
    card = testkit.test_card("Tattered Ratter")
    assert (
        0.0163 < ab.ability_boosts(card, LIMITED).parts[0].value < 0.0381
    )  # the step on the same creature, 2026-12-25


# invariant: a search that names no card; the card's own name is counted now
def test_a_search_made_again_finds_less():
    link = next(
        lk
        for lk in draws.card_draw_links(testkit.test_card("Shield-Wall Sentinel"))
        if lk.route == "to_hand"
    )
    first = draw_impact._sought_unread(link, 0.0, 30)
    again = draw_impact._sought_unread(link, 1.0, 30)
    assert again == pytest.approx(0.7 * first, rel=1e-3)


def test_a_permanent_of_yours_cast_again_is_no_card_gained():
    # an Aura of yours that went to the graveyard, exiled and cast again
    mazzy = testkit.test_card("Mazzy, Truesword Paladin")
    assert draw_impact.cards_gained(mazzy, LIMITED) == 0
    # a card you discarded, exiled and cast: gained
    moonstone = testkit.test_card("Moonstone, Harsh Mistress")
    assert draw_impact.cards_gained(moonstone, LIMITED) > 0


def test_an_upgrade_that_makes_as_many_tokens_adds_none():
    """ "Create a 1/1 Insect. If you control six or more lands, create a copy of this
    creature instead": one token a landfall either way, so the second sentence adds
    nothing to the count (it read a quarter more, the two at different shares)."""
    card = testkit.test_card("Scute Swarm")
    (plain,) = [
        lk
        for lk in bodies.card_body_links(card)
        if any(b.arm == "rest" for b in lk.branch)
    ]
    alone = impact.use_value(
        [(impact.body_worth(card, replace(plain, branch=()), LIMITED), plain)], LIMITED
    )
    assert impact.bodies(card, LIMITED) == pytest.approx(alone)


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # 1.93 turns out x .055 discards a turn x .8 played
        (
            "Moonstone, Harsh Mistress",
            0.0505,
            0.0624,
        ),  # event counted (worked: Monument to Endurance, Bruse Tarl)
        # 2.88 turns x .06
        (
            "Monument to Endurance",
            0.121,
            0.149,
        ),  # event counted (worked: Monument to Endurance, Bruse Tarl)
        # its own attack has you discard (.7 of the .71 turns you attack), beside the
        # average deck's: .84 turns out with one x .75 x .95
        ("Inti, Seneschal of the Sun", 0.54, 0.66),
    ],
)
def test_a_card_for_each_discard_reads_the_counted_discards(name, low, high):
    assert low < draw_impact.cards_gained(testkit.test_card(name), LIMITED) < high


def test_as_many_cards_as_the_life_a_player_lost():
    # 2.27 turns out x about 1.7 life an opponent loses on your turn
    got = mill_impact.cards_milled(
        testkit.test_card("The Master of Lake-town"), LIMITED
    )
    assert 3.4 < got.theirs < 4.2
    assert got.yours == got.theirs


def test_a_permanent_given_for_a_token_is_given_once_a_token():
    card = testkit.test_card("Iroh, Tea Master")
    ((_what, given),) = effect_events_impact.events(card, LIMITED).parts
    assert given == pytest.approx(impact.bodies(card, LIMITED))


def test_a_counter_put_this_turn_is_not_a_counter_held():
    # a creature in five holds a counter; one gets it this turn far more seldom
    got = protection_impact.protected(testkit.test_card("Kid Loki"), LIMITED)
    assert 0 < got.yours < 0.15


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # exiled only where it is black: .72 of a plain removal's worth x .22
        # .42 of a plain kill, as Execute finds its one colour (mends-a)
        ("Divine Smite", 0.26, 0.32),
        # -4/-1 kills .338 a copy seen, -4/-4 .706: .338 x .78 + .706 x .22
        ("Ray of Enfeeblement", 0.44, 0.54),
    ],
)
def test_if_that_creature_is_a_colour_reads_the_colours_share(name, low, high):
    got = impact.impact(testkit.test_card(name), LIMITED, "theirs")[0]
    assert low < got < high
