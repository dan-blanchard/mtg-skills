"""A second set of sentences of much played limited cards that phase parks or reads
otherwise (``_card_ir/oracle``): what our grammar writes for them, each beside phase's
own form for the same words, and the near sentences it leaves."""

import pytest
from test_oracle_top_unread import PARENT, _bodies, _but, _of, _said

from mtg_utils._card_ir.oracle import doc, read_own_words
from mtg_utils._card_ir.oracle.context import (
    GRANTING,
    LAST_CREATED,
    SELF,
    Named,
    ParseContext,
)
from mtg_utils._card_ir.oracle.oracle_condition import condition
from mtg_utils._card_ir.oracle.oracle_dispatch import of_an_ability, read_line
from mtg_utils._card_ir.oracle.oracle_effect.imperative import (
    add_mana_later,
    copy_it,
    for_each_kind,
)
from mtg_utils._card_ir.oracle.oracle_effect.sequence import sentence
from mtg_utils._card_ir.oracle.oracle_effect.subject import both_for_a_while
from mtg_utils._card_ir.oracle.oracle_static import asked_of_its_cast
from mtg_utils._card_ir.oracle.oracle_trigger import event_of
from mtg_utils._card_ir.trees import corrected_record
from mtg_utils.testkit import test_phase_records, test_signals


def _one(many: int = 1) -> dict:
    return {"type": "Fixed", "value": many}


def _records(name: str) -> tuple[dict, dict]:
    """The face ``name`` as phase has it, and as we do."""
    (rec,) = (rec for rec in test_phase_records(name) if rec["name"] == name)
    return rec, read_own_words(rec)


def _effects(rec: dict, n: int = 0) -> list[dict]:
    return [body["effect"] for body in _bodies(rec, n)]


def _of_trigger(rec: dict) -> list[dict]:
    """The effects of the last trigger of ``rec``."""
    return [body["effect"] for body in _bodies({"triggers": rec["triggers"]})]


def _given(rec: dict) -> dict:
    """The ability the last static of ``rec`` hands out."""
    return rec["static_abilities"][-1]["modifications"][-1]["definition"]


# ── An ability handed out that names what hands it out (CR 201.5a) ───────────

UNATTACHED = {"type": "UnattachFrom", "filter": GRANTING, "count": 1}


@pytest.mark.parametrize("name", ["Heartseeker", "Leonin Bola"])
def test_the_equipment_named_in_the_ability_is_what_is_unattached(name):
    before, after = _records(name)
    ability = _given(after)
    assert UNATTACHED in ability["cost"]["costs"]
    assert ability["kind"] == "Activated"
    assert after["static_abilities"][-1]["affected"] == _of(
        ["Creature"], {"type": "EquippedBy"}
    )
    assert before["abilities"][1]["effect"]["type"] == "Unimplemented"
    # what phase read of the card stands: its equip
    assert after["abilities"] == before["abilities"][:1]


def test_a_pump_beside_the_ability_is_read_with_it():
    """Heartseeker's "gets +2/+1", which an older fix of ours typed on its own."""
    _before, after = _records("Heartseeker")
    changes = after["static_abilities"][-1]["modifications"]
    assert changes[:2] == [
        {"type": "AddPower", "value": 2},
        {"type": "AddToughness", "value": 1},
    ]
    assert ("voltron_makers", "you", "pump") in {
        (s.key, s.scope, s.subject) for s in test_signals("Heartseeker")
    }


def test_the_creature_that_has_the_ability_is_not_the_card_that_gives_it():
    """Surestrike Trident: "This creature deals damage equal to its power" is the
    creature's, "Unattach Surestrike Trident" the Equipment's."""
    _before, after = _records("Surestrike Trident")
    ability = _given(after)
    assert UNATTACHED in ability["cost"]["costs"]
    assert ability["effect"]["type"] == "DealDamage"
    assert "damage_source" not in ability["effect"]
    kinds = [
        change["type"] for change in after["static_abilities"][-1]["modifications"]
    ]
    assert kinds == ["AddKeyword", "GrantAbility"]


def test_only_who_controls_the_aura_sacrifices_it():
    """Hold for Ransom: phase has "only its controller" of a card that names what gives
    it as it has Bonder's Ornament's."""
    _before, after = _records("Hold for Ransom")
    modes = [static["mode"] for static in after["static_abilities"]]
    assert modes == ["CantAttack", "CantBlock", "Continuous"]
    ability = _given(after)
    assert ability["effect"] == {**ability["effect"], "type": "Sacrifice"}
    assert ability["effect"]["target"] == GRANTING
    scope = ability["player_scope"]
    assert (scope["type"], scope["filter"]) == ("ControlsCount", GRANTING)
    (ornament,) = test_phase_records("Bonder's Ornament")
    whose = ornament["abilities"][1]["player_scope"]
    assert _but(scope, "filter") == _but(whose, "filter")
    assert ability["activation_restrictions"] == [{"type": "AsSorcery"}]


ITS_CONTROLLER = {"type": "ParentTargetController"}


@pytest.mark.parametrize(
    ("does", "effects"),
    [
        ("draws a card", [("Draw", "target")]),
        ("gains 2 life", [("GainLife", "player")]),
        ("draws a card and gains 2 life", [("Draw", "target"), ("GainLife", "player")]),
    ],
)
def test_who_gave_the_aura_up_does_the_rest(does, effects):
    """Hold for Ransom: once it is sacrificed nobody controls it, so the draw is its last
    controller's (CR 608.2h), as phase writes Acolyte Hybrid's "its controller draws"
    of what was destroyed. Asked again who controls it, phase would find nobody."""
    before, _after = _records("Hold for Ransom")
    said = before if does == "draws a card" else _said(before, "draws a card", does)
    ability = _given(read_own_words(said))
    rest = []
    while ability := ability.get("sub_ability"):
        assert "player_scope" not in ability
        rest.append(ability["effect"])
    assert [(one["type"], ITS_CONTROLLER) for one in rest] == [
        (kind, one[slot]) for (kind, slot), one in zip(effects, rest, strict=True)
    ]


def test_phase_has_the_draw_of_who_controlled_what_is_gone():
    """ "If an artifact is destroyed this way, its controller draws a card" (Acolyte
    Hybrid): the draw names the player itself, with no scope beside it."""
    _before, after = _records("Hold for Ransom")
    (hybrid,) = test_phase_records("Acolyte Hybrid")
    destroys = hybrid["triggers"][0]["execute"]
    assert destroys["effect"]["type"] == "Destroy"
    assert destroys["sub_ability"].get("player_scope") is None
    ours = _given(after)["sub_ability"]["effect"]
    assert ours == destroys["sub_ability"]["effect"]


@pytest.mark.parametrize(
    ("name", "was", "now"),
    [
        ("Heartseeker", "Unattach Heartseeker", "Return Heartseeker"),
        ("Heartseeker", "Destroy target creature", "Destroy that creature"),
        ("Leonin Bola", "Tap target creature", "Tap target creature or not"),
        ("Hold for Ransom", "can't attack or block", "can't attack or crew"),
        ("Hold for Ransom", "Activate only as a sorcery", "Activate only at noon"),
    ],
)
def test_an_ability_handed_out_with_a_word_left_stays_parked(name, was, now):
    before, _after = _records(name)
    near = _said(before, was.replace(name, "~"), now.replace(name, "~"))
    assert read_own_words(near) is near


def test_damage_the_equipment_deals_has_no_word_in_phases_types():
    """Razor Boomerang: "Razor Boomerang deals 1 damage to any target" in the creature's
    ability. ``DamageSource`` names no granter, so the line stays unread."""
    before, after = _records("Razor Boomerang")
    assert after is before


def test_mana_is_a_mana_ability():
    """No target, and mana: CR 605.1a."""
    adds, draws = map(of_an_ability, ("{T}: Add {G}.", "{T}: Draw a card."))
    assert adds["is_mana_ability"] is True
    assert "is_mana_ability" not in draws


def test_the_card_that_gives_is_told_from_the_one_that_has():
    line = 'Equipped creature has "{T}, Unattach Bolt Stick: Tap ~."'
    words = 'Equipped creature has "{T}, Unattach ~: Tap ~."'
    said, name = doc.with_its_granter(words, line.replace("Tap ~", "Tap this creature"))
    assert said == 'Equipped creature has "{T}, Unattach @: Tap ~."'.removesuffix(".")
    assert name == "Bolt Stick"


# ── What is kept of a look ───────────────────────────────────────────────────


@pytest.mark.parametrize("name", ["Codecracker Hound", "Faerie Snoop"])
def test_one_goes_to_the_hand_and_the_other_to_the_graveyard(name):
    before, after = _records(name)
    looks, back = _effects(before)
    assert (looks["keep_count"], back["origin"]) == (0, "Graveyard")
    (look,) = _effects(after)
    (door,) = test_phase_records("Orazca Puzzle-Door")
    theirs = door["abilities"][0]["effect"]
    assert look == theirs


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("the top two cards", "the top three cards"),
        ("Put one into your hand", "Put one onto the battlefield"),
        ("the other into your graveyard", "the other into exile"),
        ("Put one into your hand and", "Put one into your hand, untap ~, and"),
    ],
)
def test_a_look_kept_otherwise_is_left(was, now):
    before, _after = _records("Codecracker Hound")
    near = _said(before, was, now)
    assert _effects(read_own_words(near)) == _effects(near)


def test_one_of_three_and_the_other_says_nothing_of_the_third():
    before, _after = _records("Codecracker Hound")
    three = _said(before, "the top two cards", "the top three cards")
    _effects(three)[0]["count"] = _one(3)
    assert _effects(read_own_words(three)) == _effects(three)
    # and a look at another number than the words say
    other = _said(before, "Codecracker Hound", "Codecracker Hound")
    _effects(other)[0]["count"] = _one(4)
    assert _effects(read_own_words(other)) == _effects(other)


def test_any_number_of_them_may_be_taken():
    """You Meet in a Tavern: phase took "You" of its mode for the card's own name. Its
    Lead the Stampede has the same take, and there the word is "you"."""
    before, after = _records("You Meet in a Tavern")
    assert _effects(before)[1]["type"] == "Unimplemented"
    (look,) = _effects(after)
    (stampede,) = test_phase_records("Lead the Stampede")
    theirs = stampede["abilities"][0]["effect"]
    assert look["keep_count"] == theirs["keep_count"] > 1000
    assert (look["up_to"], look["reveal"]) == (True, True)
    assert look["filter"] == theirs["filter"] == _of(["Creature"])
    assert (look["destination"], look["rest_destination"]) == ("Hand", "Library")


def test_a_mode_is_read_past_its_name():
    assert doc.past_its_name("Form a Party — Look at it.") == "Look at it."
    assert doc.past_its_name("Look at it — then draw.") == "Look at it — then draw."
    assert doc.past_its_name("Draw a card.") == "Draw a card."


# ── A counter of each kind ───────────────────────────────────────────────────

YOURS = _of(["Creature"], controller="You")


def test_each_kind_of_counter_goes_on_one_of_the_two_tokens():
    before, after = _records("Exotic Pets")
    _tokens, choice, put = _bodies(after)
    kinds = {"type": "DistinctCounterKindsAmong", "filter": YOURS}
    assert choice["repeat_for"] == {"type": "Ref", "qty": kinds}
    assert choice["repeat_for"] == _bodies(before)[1]["repeat_for"]
    effect = choice["effect"]
    assert (effect["type"], effect["candidate_source"]) == ("ChooseFromZone", "Tracked")
    assert (effect["count"], effect["up_to"]) == (1, False)
    assert put["effect"]["target"] == PARENT
    (taker,) = test_phase_records("Bribe Taker")
    branches = [
        branch
        for body in _bodies(taker)
        for branch in body["effect"].get("branches") or ()
    ]
    bound = [
        b["iteration_kind_binding"] for b in branches if "iteration_kind" in str(b)
    ]
    assert put["iteration_kind_binding"] in bound


TWO_TOKENS = ParseContext(several=Named(LAST_CREATED, frozenset({"token"})))
EACH_KIND = "for each kind of counter among creatures you control, "
PUT_IT = "put a counter of that kind on "


@pytest.mark.parametrize(
    ("words", "read"),
    [
        (EACH_KIND + PUT_IT + "either of those tokens", True),
        (EACH_KIND + PUT_IT + "~", True),
        (EACH_KIND + PUT_IT + "each of those tokens", False),
        (EACH_KIND + "put two counters of that kind on ~", False),
        (EACH_KIND.replace("kind", "color", 1) + PUT_IT + "~", False),
    ],
)
def test_the_kinds_near_it_are_left(words, read):
    said = for_each_kind(TWO_TOKENS).run(words)
    assert (said is not None and said[1] == "") == read


def test_other_cards_print_the_same_phrases():
    """Three that repeat it for each kind, and three that put a counter of that kind."""
    for name in ("Bribe Taker", "Quarry Hauler", "Skyship Plunderer"):
        (rec,) = test_phase_records(name)
        assert "for each kind of counter on" in rec["oracle_text"].lower()
    (safeguard,) = test_phase_records("Contractual Safeguard")
    (courier,) = test_phase_records("Aven Courier")
    (gauntlet,) = test_phase_records("Ichormoon Gauntlet")
    for rec in (safeguard, courier, gauntlet):
        assert "counter of that kind on" in rec["oracle_text"]


def test_no_tokens_were_made_that_either_could_be():
    words = EACH_KIND + PUT_IT + "either of those tokens"
    assert for_each_kind(ParseContext()).run(words) is None


# ── Two objects that get the same ────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "size"), [("Deadly Dancer", (1, 0)), ("Razorgrass Invoker", (3, 3))]
)
def test_both_objects_get_it(name, size):
    """Phase has one creature of any kind: neither the card itself nor another."""
    before, after = _records(name)
    (wrong,) = _effects(before)
    assert wrong["target"] == {"type": "Any"}
    itself, other = _effects(after)
    assert (itself["target"], other["target"]) == (
        SELF,
        _of(["Creature"], {"type": "Another"}),
    )
    for effect in (itself, other):
        assert (effect["power"], effect["toughness"]) == tuple(map(_one, size))


def test_the_second_target_is_not_lost():
    before, after = _records("Fated Clash")
    yours, theirs, destroys = _effects(after)
    assert _but([yours, destroys], "description") == _but(
        _effects(before), "description"
    )
    assert yours["target"] == YOURS
    assert theirs["target"] == _of(["Creature"], controller="Opponent")
    assert _but(theirs, "target") == _but(yours, "target")


def test_the_choice_is_one_for_both():
    """Ballroom Brawlers, "You make the choice of first strike or lifelink only once"
    (its ruling of 2022-04-29), in the form phase has for one target."""
    before, after = _records("Ballroom Brawlers")
    assert _effects(before)[0]["type"] == "Unimplemented"
    picked, choice = _bodies(after)
    assert picked["effect"]["type"] == "TargetOnly"
    assert picked["multi_target"] == {"min": 0, "max": _one()}
    (apothecary,) = test_phase_records("Rattleback Apothecary")
    one_alone = _bodies(apothecary)[1]["effect"]
    assert choice["effect"]["chooser"] == one_alone["chooser"]
    gives = []
    for branch in choice["effect"]["branches"]:
        both = [branch, branch["sub_ability"]]
        statics = [body["effect"]["static_abilities"][0] for body in both]
        assert [static["affected"] for static in statics] == [SELF, PARENT]
        (change,), (again,) = (static["modifications"] for static in statics)
        assert change == again
        gives.append(change["keyword"])
    assert gives == ["FirstStrike", "Lifelink"]


@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("~ and another target creature each get +1/+0 until end of turn", True),
        ("~ and another target creature each get +1/+0", False),
        ("~ and another target creature may each get +1/+0 until end of turn", False),
        (
            (
                "target creature you control and target creature an opponent controls "
                "both gain your choice of flying or haste until end of turn"
            ),
            False,
        ),
        (
            "~ and another target creature each gain flying or haste until end of turn",
            False,
        ),
        # of a group the card is in it would be told twice, and gets it once
        ("~ and creatures you control each get +1/+0 until end of turn", False),
        ("creatures you control and ~ each get +1/+0 until end of turn", False),
        ("~ and Goblins you control both gain haste until end of turn", False),
        ("~ and other creatures you control each get +1/+0 until end of turn", True),
    ],
)
def test_two_objects_near_them_are_left(words, read):
    said = both_for_a_while(ParseContext()).run(words)
    assert (said is not None and said[1] == "") == read


# ── Mana at the main phase behind an attack ──────────────────────────────────


@pytest.mark.parametrize(
    ("name", "made"),
    [
        ("Conduit of Storms", {"type": "Fixed", "colors": ["Red"]}),
        ("Conduit of Emrakul", {"type": "Colorless", "count": _one(2)}),
    ],
)
def test_the_mana_comes_after_combat(name, made):
    """The main phase that follows an attack is a postcombat main phase (CR 505.1a)."""
    before, after = _records(name)
    assert _of_trigger(before)[0]["type"] == "Unimplemented"
    (waits,) = _of_trigger(after)
    (drain,) = test_phase_records("Mana Drain")
    theirs = _effects(drain)[1]["condition"]
    assert waits["condition"] == {**theirs, "phase": "PostCombatMain"}
    assert waits["effect"]["effect"] == {"type": "Mana", "produced": made}


LATER = "add {R} at the beginning of your next main phase"


@pytest.mark.parametrize(
    ("ctx", "words", "read"),
    [
        (ParseContext(attacks=True), f"{LATER} this turn", True),
        # of any other event the next main phase may be the first of a turn
        (ParseContext(), f"{LATER} this turn", False),
        (ParseContext(attacks=True), LATER, False),
        (ParseContext(attacks=True), f"{LATER} each turn", False),
    ],
)
def test_the_main_phase_of_another_turn_is_left(ctx, words, read):
    assert (add_mana_later(ctx).run(words) is not None) == read


# ── How big what was named before is ─────────────────────────────────────────


def test_the_exiled_cards_mana_value_is_asked():
    """Soul Search: phase makes the token for every card. Its Raze to the Ground asks
    the same of a permanent that was."""
    before, after = _records("Soul Search")
    asked = _bodies(after)[2]["condition"]
    (raze,) = test_phase_records("Raze to the Ground")
    assert asked == {**_bodies(raze)[1]["condition"], "use_lki": False}
    assert _but(after, "condition") == _but(before, "condition")


A_CARD = ParseContext(last=Named(PARENT, frozenset({"card"})))


@pytest.mark.parametrize(
    ("ctx", "words", "read"),
    [
        (A_CARD, "the card's mana value is 1 or less", True),
        (A_CARD, "that card's power is 4 or greater", True),
        (A_CARD, "its toughness is 2 or less", True),
        (A_CARD, "that creature's power is 4 or greater", False),
        # of the card itself phase compares a number (Deathknell Berserker)
        (ParseContext(last=Named(SELF)), "its power is 4 or greater", False),
        (A_CARD, "its mana value is less than ~'s", False),
        (ParseContext(), "that card's mana value is 1 or less", False),
    ],
)
def test_a_size_is_asked_of_what_was_named(ctx, words, read):
    said = condition(ctx).run(words)
    assert (said is not None and said[1] == "") == read


# ── A part of an event ───────────────────────────────────────────────────────


def test_the_spell_shares_its_name_with_a_card_in_their_graveyard():
    before, after = _records("Dragonlord Kolaghan")
    (was,), (now,) = before["triggers"], after["triggers"]
    types, name = now["valid_card"]["filters"]
    assert types == was["valid_card"]
    assert _but(now, "valid_card") == _but(was, "valid_card")
    (ascension,) = test_phase_records("Pyromancer Ascension")
    theirs = ascension["triggers"][0]["valid_card"]["filters"][1]
    assert _but(name, "controller") == _but(theirs, "controller")
    lies = name["properties"][0]["reference"]["properties"]
    assert lies[1] == {"type": "Owned", "controller": "TriggeringPlayer"}


NAMESAKE = "with the same name as a card in their graveyard"


@pytest.mark.parametrize(
    "words",
    [
        f"Whenever an opponent casts a creature spell {NAMESAKE} or hand, draw a card.",
        f"Whenever an opponent casts a creature card {NAMESAKE}, draw a card.",
        f"Whenever an opponent reveals a creature spell {NAMESAKE}, draw a card.",
    ],
)
def test_a_name_shared_otherwise_is_no_event_of_ours(words):
    assert event_of(words) is None
    twin = f"Whenever an opponent casts a creature spell {NAMESAKE}, draw a card."
    assert event_of(twin)["mode"] == "SpellCast"


def test_a_part_is_added_to_what_phase_has_and_to_nothing_else():
    """Kolaghan's words beside a node that watches other spells: it is left."""
    before, _after = _records("Dragonlord Kolaghan")
    before["triggers"][0]["valid_card"] = _of(["Instant"])
    assert read_own_words(before) is before


TEAMWORK = {
    "type": "CostPayment",
    "kind": {"type": "TapCreatures", "origin": "Teamwork"},
}


def test_the_tap_pays_for_teamwork():
    """OUR slot (``slots.SLOTS``): phase has the trigger for any tap."""
    before, after = _records("Agent Maria Hill")
    (was,), (now,) = before["triggers"], after["triggers"]
    assert now == {**was, "tap_cause": TEAMWORK}


@pytest.mark.parametrize(
    ("words", "why"),
    [
        ("Whenever ~ becomes tapped to pay a teamwork cost, draw a card.", TEAMWORK),
        ("Whenever ~ becomes tapped, draw a card.", None),
        ("Whenever ~ becomes tapped to pay a teamwork cost or attacks, draw.", None),
        ("Whenever ~ becomes tapped to pay a crew cost, draw a card.", None),
    ],
)
def test_a_tap_for_another_reason_names_none(words, why):
    assert (event_of(words) or {}).get("tap_cause") == why


# ── What a card has while it remains exiled ──────────────────────────────────


def test_the_exiled_card_has_the_permission():
    """Monk Class: phase gave the Class itself the permission, and asked for a second
    spell, where the exiled card is not cast yet and any other spell is "another"."""
    before, after = _records("Monk Class")
    was, now = (_of_trigger(rec)[-1]["static_abilities"][0] for rec in (before, after))
    assert was["affected"] == SELF
    assert now["affected"] == {"type": "TrackedSet", "id": 0}
    theirs, ours = (static["modifications"][0]["definition"] for static in (was, now))
    assert (theirs["condition"]["rhs"], ours["condition"]["rhs"]) == (_one(2), _one())
    assert _but(ours, "rhs") == _but(theirs, "rhs")
    (angel,) = test_phase_records("Illusory Angel")
    assert '"SpellsCast"' in str(angel).replace("'", '"')


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("it remains exiled", "you control ~"),
        ("exile the top card", "exile the top two cards"),
    ],
)
def test_what_a_card_has_for_another_while_is_left(was, now):
    before, _after = _records("Monk Class")
    near = _said(before, was, now)
    if "two" in now:
        _of_trigger(near)[0]["count"] = _one(2)
    assert _of_trigger(read_own_words(near))[-1] == _of_trigger(near)[-1]


@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("as long as you've cast another spell this turn", True),
        ("as long as you've cast two or more spells this turn", True),
        ("as long as you've cast another spell this game", False),
    ],
)
def test_the_other_spells_asked_of_a_card_not_cast_yet(words, read):
    said = asked_of_its_cast(f"You may cast this card from exile {words}")
    assert (said is not None and said[1] == "") == read


# ── The ability a token has in quotes ────────────────────────────────────────


def test_the_token_has_its_own_ability():
    """Mage's Attendant: phase put the token's "unless" on the trigger that makes it."""
    before, after = _records("Mage's Attendant")
    (was,), (now,) = before["triggers"], after["triggers"]
    assert (was["unless_pay"]["cost"]["cost"]["generic"], now["unless_pay"]) == (
        1,
        None,
    )
    (token,) = _effects(after)
    (static,) = token["static_abilities"]
    ability = static["modifications"][0]["definition"]
    (negate,) = test_phase_records("Negate")
    assert ability["effect"]["target"] == negate["abilities"][0]["effect"]["target"]
    assert ability["unless_pay"]["payer"] == {"type": "ParentTargetController"}
    gives_up = {"type": "Sacrifice", "target": SELF, "count": 1}
    assert gives_up in ability["cost"]["costs"]
    (monk,) = test_phase_records("Careful Cultivation")
    theirs = monk["abilities"][0]["effect"]["static_abilities"][0]
    assert _but(static, "definition") == _but(theirs, "definition")


@pytest.mark.parametrize(
    ("was", "now"),
    [
        ("Counter target noncreature spell", "Counter that noncreature spell"),
        ("a 1/1 blue Wizard", "a 2/2 blue Wizard"),
        ("{1}, Sacrifice ~", "{1}, Sing to ~"),
    ],
)
def test_a_token_read_otherwise_is_left(was, now):
    before, _after = _records("Mage's Attendant")
    near = _said(before, was, now)
    assert read_own_words(near) == near


# ── A card cast from the graveyard by its keyword (CR 118.9b) ────────────────


def _permission(rec: dict) -> dict:
    (one,) = (
        static
        for static in rec["static_abilities"]
        if "GraveyardCastPermission" in static["mode"]
    )
    return one


@pytest.mark.parametrize(
    ("name", "keyword"),
    [("Timeline Culler", "Warp"), ("Brokkos, Apex of Forever", "Mutate")],
)
def test_the_card_is_cast_from_the_graveyard_by_its_keyword(name, keyword):
    """As phase has it of blitz (Tenacious Underdog)."""
    before, after = _records(name)
    assert "GraveyardCastPermission" not in str(before["static_abilities"])
    (underdog,) = test_phase_records("Tenacious Underdog")
    by_blitz = _but(_permission(underdog), "description")
    assert by_blitz["mode"]["GraveyardCastPermission"]["required_cast_keyword"] == (
        "Blitz"
    )
    ours = _but(_permission(after), "description")
    assert ours == _said(by_blitz, '"Blitz"', f'"{keyword}"')


def test_the_creatures_there_are_cast_by_theirs_from_the_third_level_on():
    """Ninja Teen: the line stands under "{B}: Level 3" (CR 717.2a), and phase gives
    the line in front of it that level."""
    before, after = _records("Ninja Teen")
    (_boost, has_sneak) = before["static_abilities"]
    ours = _permission(after)
    assert ours["condition"] == has_sneak["condition"]
    assert ours["condition"] == {"type": "ClassLevelGE", "level": 3}
    may = {"frequency": "Unlimited", "play_mode": "Cast"}
    assert ours["mode"]["GraveyardCastPermission"] == (
        {**may, "required_cast_keyword": "Sneak"}
    )
    (karador,) = test_phase_records("Karador, Ghost Chieftain")
    assert ours["affected"] == _permission(karador)["affected"]
    # it is used from the battlefield, and not from the graveyard
    assert ours["active_zones"] == _permission(karador)["active_zones"] == []
    assert after["static_abilities"][:2] == before["static_abilities"]


def test_a_line_above_the_level_bar_has_no_level():
    """The bar's number is read off phase's own ability for it, by where it stands."""
    before, _after = _records("Ninja Teen")
    line = (
        "You may cast creature spells from your graveyard using their sneak abilities."
    )
    second = "Creatures you control get +1/+0 and have menace."
    text = before["oracle_text"]
    assert text.index(second) < text.index("Level 3") < text.index(line)
    text = text.replace(line, "~~").replace(second, line).replace("~~", second)
    moved = read_own_words({**before, "oracle_text": text})
    assert _permission(moved)["condition"] == {"type": "ClassLevelGE", "level": 2}


@pytest.mark.parametrize(
    "words",
    [
        "You may cast this card from your graveyard using its frobnicate ability.",
        "You may cast this card from any graveyard using its warp ability.",
        "You may cast this card from exile using its warp ability.",
        "You may cast this card from your graveyard using its warp ability this turn.",
        "You may play this card from your graveyard using its warp ability.",
        "You may cast lands from your graveyard using their sneak abilities.",
        "You may cast a creature spell from your graveyard using its sneak ability.",
        "You may cast creature spells from your graveyard using its sneak ability.",
        "You may cast this card from your graveyard using their warp abilities.",
    ],
)
def test_a_cast_near_them_is_left(words):
    assert read_line(words) is None


# ── What you next do this turn ───────────────────────────────────────────────


def test_the_next_exhaust_ability_is_copied():
    """Pit Automaton: the event and the copy are the ones phase has for "Whenever you
    activate an exhaust ability that isn't a mana ability, copy it. You may choose new
    targets for the copy." (Sala, Deck Boss)."""
    before, after = _records("Pit Automaton")
    assert [body["effect"]["type"] for body in _bodies(before, 1)] == (
        ["Unimplemented"] * 2
    )
    (waits,) = _effects(after, 1)
    assert waits["type"] == "CreateDelayedTrigger"
    (sala,) = test_phase_records("Sala, Deck Boss")
    (hers,) = (t for t in sala["triggers"] if "copy it" in t["description"])
    apart = ("execute", "description", "trigger_zones")
    trigger = waits["condition"]["trigger"]
    assert {k: v for k, v in trigger.items() if k not in apart} == (
        {k: v for k, v in hers.items() if k not in apart}
    )
    assert trigger["mode"] == {"KeywordAbilityActivated": {"type": "Exhaust"}}
    assert waits["effect"]["effect"] == hers["execute"]["effect"]
    # what it costs, and the mana ability in front, stand as they were
    assert after["abilities"][1]["cost"] == before["abilities"][1]["cost"]
    assert after["abilities"][0] == before["abilities"][0]


@pytest.mark.parametrize("name", ["Chandra, the Firebrand", "Howl of the Horde"])
def test_the_next_spell_is_copied_as_phase_has_it(name):
    """The frame of the delayed trigger, where phase reads the sentence itself."""
    (rec,) = test_phase_records(name)
    said = "When you next cast an instant or sorcery spell this turn, copy that spell."
    said = f"{said} You may choose new targets for the copy."
    read = sentence(ParseContext(), said)
    assert read is not None
    (clause,) = read.clauses
    firsts = [_effects(rec, n)[0] for n in range(len(rec["abilities"]))]
    assert clause.body.effect == next(
        effect for effect in firsts if effect["type"] == "CreateDelayedTrigger"
    )


@pytest.mark.parametrize(
    "words",
    [
        # Dynaheir, Invoker Adept: how it is paid for has no place in the event
        (
            "When you next activate an ability that isn't a mana ability this turn by "
            "spending four or more mana to activate it, copy that ability."
        ),
        # Magus Lucea Kane: either of two events
        (
            "When you next cast a spell with {X} in its mana cost or activate an "
            "ability with {X} in its activation cost this turn, copy that spell."
        ),
        "When you next activate an exhaust ability, copy it.",
        "When you next activate an exhaust ability this turn, copy that spell.",
        "When you next activate an exhaust ability this turn, copy it twice.",
        "When you next activate an equip ability this turn, copy it.",
        "When an opponent next activates an exhaust ability this turn, copy it.",
    ],
)
def test_what_is_waited_for_otherwise_is_left(words):
    assert sentence(ParseContext(), words) is None


@pytest.mark.parametrize("words", ["copy it", "copy that spell", "copy that ability"])
def test_nothing_was_cast_that_could_be_copied(words):
    """ "It" is a copy's only where the event is of a spell or an ability: a spell that
    is a target ("Counter target spell") is no event's."""
    targets = Named(PARENT, frozenset({"spell", "ability"}))
    named = (ParseContext(event=Named(SELF)), ParseContext(last=targets))
    for ctx in (ParseContext(), *named):
        assert copy_it(ctx).run(words) is None


def test_the_next_spell_at_the_head_of_a_spell_is_no_event_of_its_own():
    """ "When you next cast ... this turn, copy that spell" as a sorcery says it (Howl of
    the Horde): the sorcery makes the trigger that waits, and is under none."""
    (howl,) = test_phase_records("Howl of the Horde")
    first = howl["abilities"][0]
    said = "When you next cast an instant or sorcery spell this turn, copy that spell."
    said = f"{said} You may choose new targets for the copy."
    parked = {"type": "Unimplemented", "name": "x", "description": said}
    spell = {**first, "effect": parked, "description": said}
    (read,) = read_own_words({"abilities": [spell]})["abilities"]
    assert read["effect"] == first["effect"]


def test_a_word_on_the_copy_stands_with_the_copy():
    whole = "Copy it. You may choose new targets for the copy. Draw a card."
    first, second = doc.sentences(whole)
    assert whole[slice(*second)] == "Draw a card."
    assert whole[slice(*first)].startswith("Copy it. You may choose")


# ── Phase reads it itself ────────────────────────────────────────────────────


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    "name",
    [
        "Ballroom Brawlers",
        "Brokkos, Apex of Forever",
        "Conduit of Storms",
        "Exotic Pets",
        "Heartseeker",
        "Hold for Ransom",
        "Leonin Bola",
        "Ninja Teen",
        "Pit Automaton",
        "Surestrike Trident",
        "You Meet in a Tavern",
    ],
)
def test_phase_still_parks_the_sentence_canary(name):
    """Fails once phase types the sentence: the arm that reads it has no work left."""
    before, after = _records(name)
    assert "Unimplemented" in str(before), f"RETIRE-READY — {name}"
    assert "Unimplemented" not in str(after)


@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    "name",
    [
        "Codecracker Hound",
        "Deadly Dancer",
        "Dragonlord Kolaghan",
        "Faerie Snoop",
        "Fated Clash",
        "Mage's Attendant",
        "Monk Class",
        "Razorgrass Invoker",
        "Soul Search",
    ],
)
def test_phase_still_reads_it_otherwise_canary(name):
    """Fails once phase writes what we do: the rule has no work left."""
    before, after = _records(name)
    assert after is not before, f"RETIRE-READY — {name}"
    assert corrected_record(before)["name"] == name
