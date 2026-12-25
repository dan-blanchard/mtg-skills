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
def test_the_family_counts_every_link_counters_sized_the_rest_by_word():
    """Slices B1 and B2: the boost number sizes +1/+1 counters and a static on a
    group of yours (``boost_impact``); every other link is counted at 0 with its
    word."""
    fam = next(f for f in families.FAMILIES if f.name == "boost")
    rows = families.link_rows(fam, test_card("Luminarch Aspirant"))
    assert [(r["state"], r["input"]) for _lk, r in rows] == [("sized", "stated")]
    rows = families.link_rows(fam, test_card("Glorious Anthem"))
    assert [(r["state"], r["input"]) for _lk, r in rows] == [("sized", "stated")]
    rows = families.link_rows(fam, test_card("Avacyn, Angel of Hope"))
    assert [(r["state"], r["why"]) for _lk, r in rows] == [
        ("unsized", bo.PROTECTION_WORD)
    ]


@pytest.mark.parametrize(
    ("name", "word"),
    [
        (
            "Mass Hysteria",
            (
                "boost: a haste grant: the arrival attack of your arriving creatures,"
                " their power and kind unmeasured"
            ),
        ),
        ("Sozin's Comet", "boost: a pump-all: M-T measured one creature (INFO)"),
    ],
)
# invariant: a unit no number counts stays Z with the boost family's word (Swiftfoot
# Boots' units are the protection number's since slice P2:
# ``test_links_protection_grants.py``)
def test_a_unit_with_only_unsized_boost_links_is_z_with_its_word(name, word):
    """The family has a number (slice B1): a link it does not size is one no number
    counts (Z), with its word by kind, or the number's own."""
    from mtg_utils._analysis.links import ability_classes as ac

    row = families.card_row(test_card(name))
    got = [a for a in ac.classify(row) if "boost" in a.families.split(",")]
    assert got
    assert {a.cls for a in got} == {ac.Z}
    assert word in {r for a in got for r in a.reasons}


# ── the fix round (the B0 review's faults, G208) ──────────────────────────────────
def test_a_shrink_by_x_keeps_its_sign():
    """Toxic Deluge: "As an additional cost to cast this spell, pay X life. All
    creatures get -X/-X until end of turn." A shrink by X is a shrink: X's sign is
    kept (the review's fix 1), so the link neither raises nor reads as +X/+X."""
    (lk,) = _links("Toxic Deluge")
    assert (lk.verb, lk.amount, lk.x_signs) == ("PumpAll", "x", (-1, -1))
    assert (lk.who, lk.side, lk.held) == ("group", "each", "turn")
    assert bo._lowers(lk)
    assert not bo._raises(lk)


def test_doubling_counters_is_a_link_with_its_factor():
    """Mossborn Hydra: "Landfall — Whenever a land you control enters, double the
    number of +1/+1 counters on this creature." CR 701.10e: doubling counters gives
    as many again; the amount is what is there, multiplied by 2."""
    lk = _one("Mossborn Hydra", verb="MultiplyCounter")
    assert (lk.rule, lk.amount, lk.factor, lk.counter) == (
        "CR 701.10e",
        bo.MULTIPLIED,
        2,
        "P1P1",
    )
    assert (lk.power, lk.toughness, lk.count) == (1, 1, None)
    assert (lk.held, lk.who, lk.side) == ("counter", "self", "yours")
    assert bo.link_word(lk) == bo.COUNTERS_WORD


def test_doubling_power_and_toughness_is_a_one_turn_link():
    """Unnatural Growth: "At the beginning of each combat, double the power and
    toughness of each creature you control until end of turn." CR 701.10b: each
    gets +X/+Y, X its power and Y its toughness; no fixed amount."""
    (lk,) = _links("Unnatural Growth")
    assert (lk.verb, lk.rule, lk.amount, lk.factor) == (
        "DoublePTAll",
        "CR 701.10b",
        "counted",
        2,
    )
    # X is your average creature's power, for both stats
    assert (lk.counts, lk.count_per) == ("n:power", (1, 1))
    assert (lk.power, lk.toughness) == (None, None)
    assert (lk.held, lk.who, lk.side) == ("turn", "group", "yours")


def test_a_delayed_triggers_effect_is_held_unread():
    """Massacre Girl: "When Massacre Girl enters, each other creature gets -1/-1
    until end of turn. Whenever a creature dies this turn, each creature other than
    Massacre Girl gets -1/-1 until end of turn." The delayed trigger's pump carries
    no duration in the tree (its "this turn" is the delayed trigger's): held
    unread, so no number sizes it (G208). Both groups leave the card out ("other"):
    the effect path's ``others`` (the review's mutation R2)."""
    first, later = (lk for lk in _links("Massacre Girl") if lk.verb == "PumpAll")
    assert (first.held, later.held) == ("turn", bo.UNREAD)
    assert (first.who, first.side, first.others) == ("group", "each", True)
    assert later.others
    assert bo.link_word(later) == bo.HELD_UNREAD_WORD


def test_a_delayed_triggers_grant_is_held_unread():
    """The Last Ronin: "III — Whenever a creature you control attacks alone this
    turn, put three +1/+1 counters on it. It gains trample, lifelink, and
    indestructible until end of turn." The grant is the delayed trigger's effect,
    its "until end of turn" not in the tree: held unread, never lasting (G208)."""
    lk = _one("The Last Ronin", verb="GenericEffect")
    assert set(lk.keywords) == {"trample", "lifelink", "indestructible"}
    assert (lk.held, lk.duration) == (bo.UNREAD, "")


def test_enlists_pump_with_no_duration_is_held_for_the_turn():
    """Guardian of New Benalia's enlist (CR 702.154a: "this creature gets +X/+0 until
    end of turn"): phase writes the pump with no duration, read as the rule's
    turn, never lasting."""
    lk = _one("Guardian of New Benalia", verb="Pump")
    assert (lk.held, lk.duration, lk.who) == ("turn", "", "self")


def test_a_granted_pumps_duration_is_on_its_wrapper():
    """Nurturing Presence: "Enchanted creature has 'Whenever a creature you control
    enters, this creature gets +1/+1 until end of turn.'" The duration sits on the
    granted trigger's ``execute``: one turn, read from the tree."""
    (lk,) = _links("Nurturing Presence")
    assert (lk.granted, lk.held, lk.duration) == (True, "turn", "UntilEndOfTurn")


def test_an_equipment_its_own_trigger_attaches_moves_itself():
    """Mithril Coat: "Flash / Indestructible / When Mithril Coat enters, attach it to
    target legendary creature you control. / Equipped creature has indestructible. /
    Equip {3}" (G208): the enters trigger moves the Coat itself and carries its
    bearer's grant, as equip does."""
    lk = _one("Mithril Coat", verb="Attach", delivery="triggered:enters")
    assert (lk.moves, lk.keywords, lk.held) == (
        "itself",
        ("indestructible",),
        "attached",
    )


def test_a_role_token_attached_to_it_is_on_the_creature_named_before():
    """Royal Treatment: "Target creature you control gains hexproof until end of
    turn. Create a Royal Role token attached to that creature." The Role is on the
    creature the spell chose, with its rule's +1/+1 (CR 111.10m); its ward is in no
    field."""
    lk = _one("Royal Treatment", verb="Token")
    assert (lk.token, lk.held, lk.who, lk.side) == (
        "Royal Role",
        "attached",
        "one",
        "yours",
    )
    assert (lk.power, lk.toughness, lk.keywords) == (1, 1, ())


def test_a_removal_aura_on_a_land_is_no_creatures_body():
    """Ossification: "Enchant basic land you control / When this Aura enters, exile
    target creature or planeswalker an opponent controls until this Aura leaves the
    battlefield." The reason says no creature's body, the leave family's too."""
    assert _links("Ossification") == ()
    assert _reasons("Ossification") == {bo.LAND_AURA}
    assert "no creature's body" in bo.LAND_AURA


def test_counters_on_a_creature_attacking_you_are_a_shrink():
    """Tasha, Unholy Archmage: "+1: Until your next turn, whenever a creature attacks
    you or Tasha, Unholy Archmage, put a -1/-1 counter on that creature." The attacker is the attacking player's (CR
    506.2), another player's: a shrink, never "can land on yours"."""
    lk = _one("Tasha, Unholy Archmage", verb="PutCounter")
    assert (lk.counter, lk.side, lk.who) == ("M1M1", "theirs", "one")
    assert bo.link_word(lk) == bo.SHRINK_WORD
    assert bo.MINUS_COUNTER not in _reasons("Tasha, Unholy Archmage")


@pytest.mark.parametrize("name", ["Sigarda's Vanguard", "Sigardian Zealot"])
def test_what_is_said_of_a_chosen_set_is_said_of_every_one_of_it(name):
    """ "Choose any number of creatures with different powers. Those creatures gain
    double strike", "each of them gets +X/+X": phase has one word (``ParentTarget``) for
    one target and for a whole set; behind a choice of a set it is the set, of either
    side, and never the card itself."""
    (link,) = [one for one in _links(name) if one.verb == "GenericEffect"]
    assert (link.who, link.side, link.targeted) == ("group", "each", False)


def test_those_creatures_after_a_group_placement_are_that_group():
    """Elspeth, Storm Slayer: "0: Put a +1/+1 counter on each creature you control.
    Those creatures gain flying until your next turn." """
    lk = _one("Elspeth, Storm Slayer", verb="GenericEffect")
    assert (lk.who, lk.side, lk.held, lk.keywords) == (
        "group",
        "yours",
        "next turn",
        ("flying",),
    )


def test_an_it_naming_an_earlier_target_is_targeted():
    """Basri Ket: "+1: Put a +1/+1 counter on up to one target creature. It gains
    indestructible until end of turn." The "it" is the target."""
    lk = _one("Basri Ket", verb="GenericEffect")
    assert (lk.who, lk.targeted) == ("one", True)


def test_a_target_an_opponent_controls_is_targeted():
    """Shambling Ghast: "When this creature dies, choose one — Target creature an
    opponent controls gets -1/-1 until end of turn; or Create a Treasure token." """
    lk = _one("Shambling Ghast", verb="Pump")
    assert (lk.side, lk.targeted) == ("theirs", True)


def test_a_noncreatures_counter_its_static_counts_is_the_statics():
    """Banner of Kinship: "As this artifact enters, choose a creature type. This
    artifact enters with a fellowship counter on it for each creature you control of
    the chosen type. / Creatures you control of the chosen type get +1/+1 for each
    fellowship counter on this artifact." The counter is no creature's body: the
    static's link holds the boost."""
    assert bo.COUNTED_BY_ITS_STATIC in _reasons("Banner of Kinship")
    (lk,) = _links("Banner of Kinship")
    assert (lk.verb, lk.who, lk.amount) == ("Continuous", "group", "counted")


def test_counters_on_a_land_the_ability_animates_are_left_out():
    """Nissa, Who Shakes the World: "+1: Put three +1/+1 counters on up to one target
    noncreature land you control. Untap it. It becomes a 0/0 Elemental creature with
    vigilance and haste that's still a land." Earthbend's reason, widened."""
    assert _links("Nissa, Who Shakes the World") == ()
    assert _reasons("Nissa, Who Shakes the World") == {bo.EARTHBEND}


# ── the use facts a boost link carries (slice B1, ``boosts._with_use_facts``) ─────
def test_a_cycling_trigger_is_used_from_the_hand_once():
    """Agonasaur Rex: "When you cycle this card, put two +1/+1 counters on up to one
    target creature or Vehicle. ..." The unit's use facts: its event, from
    the hand, and the conservative rule's word; an object's one-shot trigger is
    not repeatable."""
    lk = _one("Agonasaur Rex", verb="PutCounter")
    assert lk.delivery == "triggered:cycled"
    assert lk.from_hand
    assert not lk.cast
    assert not lk.repeatable
    assert "the event cycled" in lk.unpriced


def test_a_turned_face_up_trigger_places_once():
    """Forum Familiar: "When this creature is turned face up, return another target
    permanent you control to its owner's hand and put a +1/+1 counter on this
    creature" (disguise): an object's own one-shot trigger
    (``reads.triggers_once_an_object``) counts once, not every turn."""
    lk = _one("Forum Familiar", verb="PutCounter")
    assert lk.who == "self"
    assert lk.own_moment
    assert not lk.repeatable


def test_a_spell_is_cast_and_counts_once():
    """Basri's Solidarity: "Put a +1/+1 counter on each creature you control." A
    spell's link is cast, from no other zone."""
    (lk,) = _links("Basri's Solidarity")
    assert lk.cast
    assert not lk.from_hand
    assert not lk.repeatable


def test_a_back_faces_link_says_it_transforms_first():
    """Avabruck Caretaker // Hollowhenge Huntmaster: the back face's "At the
    beginning of combat on your turn, put two +1/+1 counters on each creature you
    control" is reached only by transforming (nightbound); the front face's
    "put two +1/+1 counters on another target creature you control" is not."""
    lk = _one("Avabruck Caretaker // Hollowhenge Huntmaster", verb="PutCounterAll")
    assert lk.back_face
    assert "it transforms first" in lk.unpriced
    front = _one("Avabruck Caretaker // Hollowhenge Huntmaster", verb="PutCounter")
    assert not front.back_face
    assert "it transforms first" not in front.unpriced


def test_a_card_that_removes_its_own_counters_says_so():
    """Triskelion's "Remove a +1/+1 counter from this creature: ..." (a cost of its
    own, ``deaths.removes_own_counters``) marks the counters it enters with;
    Luminarch Aspirant's counter on a target creature of yours is not marked."""
    (lk,) = _links("Triskelion")
    assert lk.enters_with
    assert lk.spends_own_counters
    (other,) = _links("Luminarch Aspirant")
    assert not other.spends_own_counters


def test_the_defending_players_creature_is_theirs():
    """CR 508.5: your attacker's defending player is the one it attacks."""
    links = card_boost_links(test_card("Fear of Falling"))
    assert {link.side for link in links} == {"theirs"}


# invariant: the spell's side is as it was before the trigger's mend
def test_a_spell_cast_while_you_defend_keeps_its_creature_yours():
    """The defending player may be you (CR 506.2); only your own attacker's
    trigger (CR 508.5) says the defending player is an opponent."""
    links = card_boost_links(test_card("Yare"))
    assert {link.side for link in links} == {"yours"}
