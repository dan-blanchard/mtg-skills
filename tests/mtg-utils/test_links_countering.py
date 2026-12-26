"""The counter family's links (ADR-0070's amendment "the counter family's
links"): one :class:`CounteringLink` per way a card's own text counters a spell
or ability, read on real cards from the testkit. Nothing reads them yet."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.countering import (
    EFFECT_READS,
    NO_COUNTER_EFFECTS,
    RULE,
    UNREAD_COUNTER_EFFECTS,
    WARD_RULE,
    CounterArm,
    CounteringLink,
    card_countering_links,
)
from mtg_utils._analysis.links.labels import (
    counters_a_spell,
    counters_an_ability,
    counters_hard,
    counters_what_targets,
)
from mtg_utils._card_ir.mirror import EFFECT_VARIANTS
from mtg_utils._card_ir.oracle.slots import OUR_EFFECTS
from mtg_utils.testkit import test_card


def _links(name: str) -> tuple[CounteringLink, ...]:
    return card_countering_links(test_card(name))


def _one(name: str) -> CounteringLink:
    (link,) = _links(name)
    return link


# ── the roster gate ────────────────────────────────────────────────────────────


def test_every_phase_effect_is_classified():
    """phase's ``Effect`` enum is closed: each variant is read as a counter,
    is known to counter by a way not read yet, or counters nothing. A new
    variant fails here until classified."""
    tables = [set(EFFECT_READS), set(UNREAD_COUNTER_EFFECTS), set(NO_COUNTER_EFFECTS)]
    for i, one in enumerate(tables):
        for other in tables[i + 1 :]:
            assert not one & other
    assert set().union(*tables) == {*EFFECT_VARIANTS, *OUR_EFFECTS}
    assert set(EFFECT_READS.values()) == {"one", "all"}
    assert RULE == "CR 701.6a"


# ── what, whose, the target ────────────────────────────────────────────────────


def test_a_hard_counter():
    """ "Counter target spell." (CR 701.6a): a target spell anyone controls,
    put into its owner's graveyard; no "unless", no narrowing."""
    link = _one("Counterspell")
    assert link.what == ("spell",)
    assert link.whose == "any"
    assert link.targeted
    assert link.named_by == "target"
    assert link.destination == "graveyard"
    assert link.unless_cost == ""
    assert link.unless_payer == ""
    assert link.types == ()
    assert link.narrowed == ()
    assert link.delivery == "spell"
    assert not link.repeatable
    assert counters_a_spell(link)
    assert counters_hard(link)
    assert not counters_an_ability(link)


def test_unless_its_controller_pays():
    """ "Counter target spell unless its controller pays {3}." (CR 118.12a: the
    controller of the target spell decides): the terms record's decider, its
    cost, and another player's decision; no hard counter."""
    link = _one("Mana Leak")
    assert link.unless_cost == "Mana"
    assert link.unless_mana == 3
    assert link.unless_payer == "target_controller"
    assert link.opponent_decides
    assert counters_a_spell(link)
    assert not counters_hard(link)


@pytest.mark.parametrize(
    ("name", "types", "narrowed"),
    [
        # "Counter target noncreature spell."
        ("Negate", (), ("Non:Creature",)),
        # "Counter target spell with mana value 4 or greater."
        ("Disdainful Stroke", (), ("Cmc:GE:4",)),
        # "Counter target creature spell."
        ("Essence Scatter", ("Creature",), ()),
        # "Counter target enchantment, instant, or sorcery spell."
        ("Swan Song", ("Enchantment", "Instant", "Sorcery"), ()),
    ],
)
def test_a_narrowed_counter(name, types, narrowed):
    link = _one(name)
    assert link.types == types
    assert link.narrowed == narrowed
    assert counters_a_spell(link)
    assert not counters_hard(link)


@pytest.mark.parametrize(
    ("name", "destination"),
    [
        # "If that spell is countered this way, exile it instead …"
        ("Dissipate", "exile"),
        # "… put it into its owner's hand instead …"
        ("Remand", "hand"),
        # "… put it on top of its owner's library instead …"
        ("Memory Lapse", "library_top"),
        # "… put it on the bottom of its owner's library instead …"
        ("Spell Crumple", "library_bottom"),
    ],
)
def test_where_a_countered_spell_goes(name, destination):
    assert _one(name).destination == destination


def test_a_counter_of_an_ability():
    """ "Counter target activated or triggered ability." (CR 113.9)."""
    link = _one("Stifle")
    assert link.what == ("activated", "triggered")
    assert link.destination == ""
    assert counters_an_ability(link)
    assert not counters_a_spell(link)


def test_a_permanents_repeatable_counter_of_an_activated_ability():
    """ "{2}{U}: Counter target activated ability." on a creature: activated,
    each use paid, repeatable."""
    link = _one("Azorius Guildmage")
    assert link.what == ("activated",)
    assert link.delivery == "activated"
    assert link.repeatable
    assert counters_an_ability(link)


def test_a_counter_that_sacrifices_its_card_does_not_repeat():
    """ "{U}, Sacrifice this creature: Counter target noncreature spell."."""
    link = _one("Glen Elendra Archmage")
    assert link.spends_itself
    assert not link.repeatable


@pytest.mark.parametrize("name", ["Cryptic Command", "Three Steps Ahead"])
def test_a_modal_spells_counter_mode(name):
    """A mode of a modal spell (Cryptic Command's "Choose two"; spree)."""
    link = _one(name)
    assert link.mode == 0
    assert counters_a_spell(link)


@pytest.mark.parametrize("name", ["Carnage Tyrant", "Abrupt Decay"])
def test_cant_be_countered_is_no_link(name):
    """ "This spell can't be countered." (CR 113.6g, 101.2) stops a counter and
    makes none."""
    assert _links(name) == ()


def test_a_trigger_on_an_opponents_cast_counters_their_spell():
    """ "Whenever an opponent casts a spell, you may reveal … If you do,
    counter that spell if …": the watched spell, an opponent's, no target, a
    condition."""
    link = _one("Counterbalance")
    assert link.named_by == "trigger"
    assert link.whose == "theirs"
    assert not link.targeted
    assert link.conditional
    assert link.repeatable
    assert counters_a_spell(link)
    assert not counters_hard(link)


def test_a_becomes_target_trigger_counters_the_targeting_spell_or_ability():
    """ "Whenever this creature becomes the target of a spell or ability an
    opponent controls, counter that spell or ability unless its controller
    pays {2}.\""""
    link = _one("Frost Titan")
    assert link.what == ("activated", "spell", "triggered")
    assert link.whose == "theirs"
    assert link.unless_mana == 2
    assert link.opponent_decides


def test_a_counter_of_the_cards_own_spell():
    """ "When you cast this spell, any player may sacrifice a creature … If a
    player does, counter this spell": the card's own spell, a drawback."""
    link = _one("Brain Gorgers")
    assert link.whose == "self"
    assert link.named_by == "self"
    assert not counters_a_spell(link)


def test_a_handed_out_trigger_counters():
    """ "Creatures you control have 'Whenever this creature becomes the target
    of a spell or ability …, counter that spell or ability.'\""""
    link = _one("Kira, Great Glass-Spinner")
    assert link.delivery == "granted:triggered"
    assert link.named_by == "trigger"


def test_the_same_abilitys_other_instructions_are_named_not_read():
    """ "Counter target spell. You gain 3 life.": the gain is the life
    family's link; here it is only named."""
    link = _one("Absorb")
    assert link.with_effects == ("GainLife",)


def test_a_trigger_on_your_own_cast_counters_your_spell():
    """ "Whenever you cast a noncreature spell, counter that spell unless you
    sacrifice a creature.": the watched spell is yours (the shared
    ``reads.triggering_actor_side``), a drawback, in no view."""
    link = _one("Blood Funnel")
    assert link.whose == "yours"
    assert link.unless_payer == "you"
    assert not counters_a_spell(link)


def test_a_cast_trigger_of_the_card_itself_counters_its_own_spell():
    """The card's own spell: "When you cast this spell, counter it unless you
    sacrifice a land."""
    link = _one("Mana Vortex")
    assert link.whose == "self"
    assert link.named_by == "self"


# ── the review's faults (ADR-0070's amendment "the counter links: the review's
# faults fixed at their cause") ──────────────────────────────────────────────


_VIEWS = (counters_a_spell, counters_hard, counters_an_ability, counters_what_targets)


def _views(link: CounteringLink) -> set[str]:
    return {f.__name__ for f in _VIEWS if f(link)}


def test_an_or_target_keeps_each_arms_narrowing():
    """ "Counter target activated ability, triggered ability, or legendary
    spell.": two arms; the spell arm is narrowed, so no hard counter."""
    link = _one("Tale's End")
    assert link.arms == (
        CounterArm(("activated", "triggered"), (), ()),
        CounterArm(("spell",), (), ("HasSupertype:Legendary",)),
    )
    assert counters_a_spell(link)
    assert not counters_hard(link)


def test_an_or_arm_with_no_card_type_leaves_the_types_open():
    """ "Counter target creature or Aura spell.": an Aura is no creature, so
    the link's card types are not ``Creature`` alone; the Aura arm's subtype
    is its narrowing."""
    link = _one("Nullify")
    assert link.types == ()
    assert link.arms[1].narrowed == ("Subtype:Aura",)
    assert not counters_hard(link)


@pytest.mark.parametrize("name", ["Kadena's Silencer", "Complicate"])
def test_a_trigger_that_happens_once_to_an_object_does_not_repeat(name):
    """ "When this creature is turned face up" (CR 702.37e), "When you cycle
    this card" (CR 702.29a): once a copy (``reads.triggers_once_an_object``)."""
    assert not any(link.repeatable for link in _links(name))


@pytest.mark.parametrize(
    ("name", "targeting", "once"),
    [
        # "Whenever this creature becomes the target of a spell or ability
        # for the first time each turn, counter that spell or ability."
        ("Glyph Keeper", "self", True),
        # "Creatures you control have 'Whenever this creature becomes the
        # target … for the first time each turn, counter …'"
        ("Kira, Great Glass-Spinner", "holder", True),
        # "Whenever a Sliver creature you control becomes the target …"
        ("Diffusion Sliver", "yours", False),
        # "Whenever you become the target …"
        ("Amulet of Safekeeping", "you", False),
        ("Frost Titan", "self", False),
    ],
)
def test_a_becomes_target_trigger_protects_by_countering(name, targeting, once):
    link = _one(name)
    assert link.targeting == targeting
    assert link.once_each_turn == once
    assert _views(link) == {"counters_what_targets"}


def test_overload_counters_each_spell():
    """Overload (CR 702.96a-b): "target" reads "each", no target: a second
    link that reaches every spell you don't control."""
    one, every = _links("Counterflux")
    assert (one.reach, one.targeted) == ("one", True)
    assert (every.verb, every.reach, every.targeted) == ("Overload", "all", False)
    assert every.whose == "theirs"


def test_a_lost_flips_counter_is_a_link():
    """ "If you lose the flip, counter target artifact spell you control": the
    shared walk keeps the drawback for this family; your own spell, in no
    view."""
    link = _one("Goblin Artisans")
    assert link.whose == "yours"
    assert link.types == ("Artifact",)
    assert not _views(link)


@pytest.mark.parametrize(
    ("name", "destination"),
    [("Remand", "hand"), ("Memory Lapse", "library_top"), ("Delay", "suspended")],
)
def test_a_spell_that_comes_back_is_no_hard_counter(name, destination):
    """The spell returns (CR 614.1a replaces 701.6a's graveyard; Delay's
    suspended card, CR 702.62b): in ``counters_a_spell``, not hard."""
    link = _one(name)
    assert link.destination == destination
    assert counters_a_spell(link)
    assert not counters_hard(link)


def test_ward_is_a_keyword_link_in_no_view():
    """Ward {2} (CR 702.21a): an opponent's spell or ability that targets this
    permanent is countered unless that player pays {2}."""
    link = _one("Tolarian Terror")
    assert link.rule == WARD_RULE
    assert link.delivery == "keyword"
    assert link.targeting == "self"
    assert link.whose == "theirs"
    assert (link.unless_cost, link.unless_mana) == ("Mana", 2)
    assert link.unless_payer == "another"
    assert link.opponent_decides
    assert not _views(link)


def test_a_static_grant_of_ward_is_a_link():
    """ "Dragons you control have ward {1}.\""""
    link = _one("Dragon's Disciple")
    assert link.delivery == "granted:keyword"
    assert link.targeting == "holder"
    assert link.unless_mana == 1
    assert not _views(link)


# ── the flash fact (ADR-0070's amendment "the counterspell number: its inputs
# and the limited read") ───────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "flash", "delivery"),
    [
        # "Flash … When you cast this spell, counter target spell an opponent
        # controls unless they pay {1}."
        ("Hope-Ender Coatl", True, "triggered:cast_spell"),
        # "Flash … When Ertai Resurrected enters, choose up to one — • Counter
        # target spell, activated ability, or triggered ability. …"
        ("Ertai Resurrected", True, "triggered:enters"),
        # an instant is cast any time it could be, with no Flash keyword
        ("Counterspell", False, "spell"),
        # no Flash: its counter repeats on opponents' free spells
        ("Boromir, Warden of the Tower", False, "triggered:cast_spell"),
        # ward on a creature with no Flash
        ("Tolarian Terror", False, "keyword"),
    ],
)
def test_a_link_says_whether_its_face_has_printed_flash(name, flash, delivery):
    """CR 702.8a: "'Flash' means 'You may play this card any time you could
    cast an instant'": the face's own keyword (``ConceptTree.card_keywords``),
    beside the link's delivery; never a permission another card grants."""
    link = _one(name)
    assert link.flash is flash
    assert link.delivery == delivery
