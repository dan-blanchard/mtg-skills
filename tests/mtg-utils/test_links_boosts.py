"""The boost family's links (ADR-0070's amendment "the boost links", slice B0): one
:class:`BoostLink` per way a card's own text changes a creature's power or toughness or
grants it a keyword, FACTS only, read on real cards from the testkit through
``card_boost_links``. No number reads them; the family's registry row gives each link
its word by kind. Each assertion is the card's text as ``proof-kit card`` printed it."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import families
from mtg_utils._analysis.links.boosts import BoostLink, card_boost_links, card_left_out
from mtg_utils.testkit import test_card


def _links(name: str) -> tuple[BoostLink, ...]:
    return card_boost_links(test_card(name))


def _one(name: str, **match: object) -> BoostLink:
    got = [
        lk for lk in _links(name) if all(getattr(lk, k) == v for k, v in match.items())
    ]
    assert len(got) == 1, (name, match, _links(name))
    return got[0]


def _reasons(name: str) -> set[str]:
    return {g.reason for g in card_left_out(test_card(name))}


# ── one card a cell, the ten largest ──────────────────────────────────────────────
def test_a_counter_on_target_creature_you_control_each_combat():
    """Luminarch Aspirant: "At the beginning of combat on your turn, put a +1/+1
    counter on target creature you control." One counter, a target of yours chosen
    each time (the owner's decision 32), a repeating trigger."""
    (lk,) = _links("Luminarch Aspirant")
    assert (lk.verb, lk.counter, lk.count, lk.power, lk.toughness) == (
        "PutCounter",
        "P1P1",
        1,
        1,
        1,
    )
    assert (lk.held, lk.who, lk.side, lk.targeted) == ("counter", "one", "yours", True)
    assert lk.delivery.startswith("triggered:")
    assert lk.repeatable
    assert bo.link_word(lk) == bo.COUNTERS_WORD


def test_an_anthem_is_a_static_on_your_creatures():
    """Glorious Anthem: "Creatures you control get +1/+1." """
    (lk,) = _links("Glorious Anthem")
    assert (lk.verb, lk.power, lk.toughness, lk.amount) == ("Continuous", 1, 1, "fixed")
    assert (lk.held, lk.who, lk.side, lk.delivery) == (
        "static",
        "group",
        "yours",
        "static",
    )
    assert lk.keywords == ()
    assert bo.link_word(lk) == bo.ANTHEM_WORD


def test_a_lasting_keyword_grant_to_your_creatures():
    """Garruk's Uprising: "Creatures you control have trample." (its draws are the
    draw family's)."""
    (lk,) = _links("Garruk's Uprising")
    assert lk.keywords == ("trample",)
    assert (lk.power, lk.toughness, lk.amount) == (0, 0, "")
    assert (lk.held, lk.who, lk.side) == ("static", "group", "yours")
    assert bo.link_word(lk) == bo.KEYWORD_WORD


def test_an_equipment_its_bearer_and_its_equip():
    """Bonesplitter: "Equipped creature gets +2/+0. Equip {1}" (CR 702.6a: equip
    attaches it to target creature you control). The static's link is the bearer's;
    the equip's carries what attaching moves, never a second boost (``moves``)."""
    bearer = _one("Bonesplitter", verb="Continuous")
    assert (bearer.power, bearer.toughness) == (2, 0)
    assert (bearer.held, bearer.who, bearer.side) == ("attached", "bearer", "yours")
    equip = _one("Bonesplitter", verb="Attach")
    assert (equip.moves, equip.who, equip.side, equip.mana_in) == (
        "itself",
        "one",
        "yours",
        1,
    )
    assert equip.delivery == "activated"
    assert (equip.power, equip.toughness) == (2, 0)
    assert {bo.link_word(lk) for lk in (bearer, equip)} == {bo.ATTACHED_WORD}


def test_an_aura_boosts_its_bearer_of_either_side():
    """Rancor: "Enchant creature / Enchanted creature gets +2/+0 and has trample."
    Its enchant restriction names no controller, so the bearer is either side's."""
    lk = _one("Rancor", verb="Continuous")
    assert (lk.power, lk.toughness, lk.keywords) == (2, 0, ("trample",))
    assert (lk.held, lk.who, lk.side) == ("attached", "bearer", "either")
    assert bo.link_word(lk) == bo.ATTACHED_WORD


def test_a_one_turn_pump_is_unsized_with_its_word():
    """Giant Growth: "Target creature gets +3/+3 until end of turn." (the owner's
    decision 31: a one-turn boost is unsized with a word)."""
    (lk,) = _links("Giant Growth")
    assert (lk.verb, lk.power, lk.toughness) == ("Pump", 3, 3)
    assert (lk.held, lk.duration) == ("turn", "UntilEndOfTurn")
    assert (lk.who, lk.side, lk.delivery) == ("one", "either", "spell")
    assert bo.link_word(lk) == bo.ONE_TURN_WORD


def test_a_creature_entering_with_counters_says_its_own_body():
    """Walking Ballista: "This creature enters with X +1/+1 counters on it." (CR
    614.1c) and "{4}: Put a +1/+1 counter on this creature." The entering counters
    are its own body's size (the design's section 5: never counted twice)."""
    enters = _one("Walking Ballista", enters_with=True)
    assert (enters.who, enters.amount, enters.delivery) == ("self", "x", "replacement")
    assert bo.link_word(enters) == bo.ENTERS_WORD
    grow = _one("Walking Ballista", enters_with=False)
    assert (grow.who, grow.count, grow.delivery, grow.mana_in) == (
        "self",
        1,
        "activated",
        4,
    )
    assert bo.link_word(grow) == bo.COUNTERS_WORD


def test_a_shrink_of_opponents_is_its_own_part():
    """Elesh Norn, Grand Cenobite: "Other creatures you control get +2/+2. Creatures
    your opponents control get -2/-2." Two links, the sides apart (decision 11)."""
    yours = _one("Elesh Norn, Grand Cenobite", side="yours")
    assert (yours.power, yours.toughness) == (2, 2)
    assert yours.others
    theirs = _one("Elesh Norn, Grand Cenobite", side="theirs")
    assert (theirs.power, theirs.toughness, theirs.who) == (-2, -2, "group")
    assert bo.link_word(theirs) == bo.SHRINK_WORD
    assert bo.link_word(yours) == bo.ANTHEM_WORD


def test_a_symmetric_anthem_reaches_each_side():
    """Bad Moon: "Black creatures get +1/+1." Each side's black creatures."""
    (lk,) = _links("Bad Moon")
    assert (lk.who, lk.side, lk.power, lk.toughness) == ("group", "each", 1, 1)
    assert lk.narrowed == ("HasColor:Black",)


def test_a_protection_grant_is_the_protection_slices():
    """Gods Willing: "Target creature you control gains protection from the color of
    your choice until end of turn. Scry 1." The link carries the fact, its number is
    the protection slice's."""
    (lk,) = _links("Gods Willing")
    assert lk.keywords == ("protection",)
    assert (lk.held, lk.who, lk.side) == ("turn", "one", "yours")
    assert bo.link_word(lk) == bo.PROTECTION_WORD


def test_a_granted_haste_is_routed_to_the_arrival_attack():
    """Lightning Greaves: "Equipped creature has haste and shroud. Equip {0}" """
    lk = _one("Lightning Greaves", verb="Continuous")
    assert set(lk.keywords) == {"haste", "shroud"}
    assert bo.link_word(lk) == bo.HASTE_WORD


# ── what is left out, and why ─────────────────────────────────────────────────────
def test_a_charge_counter_is_no_boost():
    """Everflowing Chalice: "This artifact enters with a charge counter on it for each
    time it was kicked." CR 122.1a covers +X/+Y counters only."""
    assert _links("Everflowing Chalice") == ()
    assert _reasons("Everflowing Chalice") == {bo.NOT_A_BODY_COUNTER}


def test_a_mana_aura_on_a_land_is_the_mana_familys():
    """Wild Growth: "Enchant land / Whenever enchanted land is tapped for mana, its
    controller adds an additional {G}." """
    assert _links("Wild Growth") == ()
    assert _reasons("Wild Growth") == {bo.LAND_AURA}


def test_a_grant_to_a_card_in_a_graveyard_lands_on_no_creature():
    """Snapcaster Mage: "When this creature enters, target instant or sorcery card in
    your graveyard gains flashback until end of turn." """
    assert _links("Snapcaster Mage") == ()
    assert _reasons("Snapcaster Mage") == {bo.NO_CREATURE}


def test_a_keyword_a_player_gains_lands_on_no_creature():
    """The One Ring: "When The One Ring enters, if you cast it, you gain protection
    from everything until your next turn." and its burden counters (CR 122.1a)."""
    assert _links("The One Ring") == ()
    assert _reasons("The One Ring") == {bo.NO_CREATURE, bo.NOT_A_BODY_COUNTER}


def test_an_enters_with_replacement_over_a_filter_is_each_entering_creature():
    """Rhythm of the Wild: "Nontoken creatures you control have riot." Riot's counter
    lands on each entering creature, never on the enchantment (phase's ``Moved``
    replacement over a filter)."""
    counter = _one("Rhythm of the Wild", verb="PutCounter")
    assert (counter.who, counter.side, counter.enters_with) == ("one", "yours", True)
    assert "NonToken" in counter.narrowed


def test_a_granted_growth_is_the_bearers():
    """Sunbond: "Enchanted creature has 'Whenever you gain life, put that many +1/+1
    counters on this creature.'" """
    (lk,) = _links("Sunbond")
    assert (lk.who, lk.granted, lk.amount, lk.delivery) == (
        "bearer",
        True,
        "counted",
        "granted:trigger",
    )


# ── the registry and the coverage rows ────────────────────────────────────────────
def test_the_family_has_no_number_and_a_word_a_link():
    fam = next(f for f in families.FAMILIES if f.name == "boost")
    assert fam.counted is None
    assert fam.value is None
    assert fam.read is None
    rows = families.link_rows(fam, test_card("Luminarch Aspirant"))
    assert [(r["state"], r["why"]) for _lk, r in rows] == [
        ("no number", bo.COUNTERS_WORD)
    ]


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Glorious Anthem", "boost: anthem"),
        ("Giant Growth", "boost: one turn (unsized until measured)"),
        ("Rancor", "boost: attached"),
    ],
)
def test_a_unit_with_only_boost_links_is_l_with_its_word(name, word):
    from mtg_utils._analysis.links import ability_classes as ac

    row = families.card_row(test_card(name))
    got = [a for a in ac.classify(row) if "boost" in a.families.split(",")]
    assert got
    assert {a.cls for a in got} == {ac.L}
    assert word in {r for a in got for r in a.reasons}
