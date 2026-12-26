"""What an amount counts, read behind "where X is", "equal to" and "for each"
(``_card_ir/oracle/oracle_quantity``)."""

import json

import pytest

from mtg_utils._card_ir import oracle
from mtg_utils._card_ir.oracle import read_own_words
from mtg_utils._card_ir.oracle.context import ParseContext
from mtg_utils._card_ir.oracle.oracle_effect import sequence
from mtg_utils.testkit import test_card, test_phase_records, test_signals

YOU = {"type": "Controller"}


X_PAIRS = (
    "Draw X cards, where X is the number of different color pairs among permanents "
    "you control that are"
)


def _of(kind: str) -> dict:
    return {"type": kind}


def _ref(kind: str, **held) -> dict:
    return {"type": "Ref", "qty": {"type": kind, **held}}


def _at_least_0(amount: dict) -> dict:
    return {"type": "ClampMin", "inner": amount, "minimum": 0}


def _effects(name: str) -> list[dict]:
    """The instructions a card of phase's leaves, once our parser has read it."""
    out: list[dict] = []

    def walk(node: object) -> None:
        if isinstance(node, dict):
            if isinstance(node.get("effect"), dict):
                out.append(node["effect"])
            for held in node.values():
                walk(held)
        elif isinstance(node, list):
            for held in node:
                walk(held)

    for rec in test_phase_records(name):
        made = read_own_words(rec)
        walk([made.get("abilities"), made.get("triggers")])
    return out


def _one(name: str, kind: str) -> dict:
    (found,) = [e for e in _effects(name) if e.get("type") == kind]
    return found


def _read(words: str, ctx: ParseContext | None = None) -> sequence.Sentence | None:
    return sequence.sentence(ctx or ParseContext(), words)


# ── The cards phase parks on their amount ────────────────────────────────────

_THIS_WAY = {"function": "Sum", "source": {"type": "TrackedSet"}}


def test_candlekeep_inspiration_counts_both_zones():
    (static,) = _one("Candlekeep Inspiration", "GenericEffect")["static_abilities"]
    power, toughness = static["modifications"]
    assert power["type"] == "SetPowerDynamic"
    assert toughness["type"] == "SetToughnessDynamic"
    assert power["value"] == toughness["value"]
    assert power["value"]["type"] == "Sum"
    counts = [e["qty"] for e in power["value"]["exprs"]]
    assert [c["zone"] for c in counts] == ["Exile", "Graveyard"]
    assert {c["scope"] for c in counts} == {"Owner"}
    types, adventure = counts[0]["filter"]["filters"]
    assert types["type_filters"] == [{"AnyOf": ["Instant", "Sorcery"]}]
    assert adventure["properties"] == [{"type": "HasAdventure"}]


def test_the_size_of_the_card_returned_this_way():
    burst = _one("Morgue Burst", "DealDamage")
    power = _ref("PropertyAggregate", property="Power", **_THIS_WAY)
    assert (burst["amount"], burst["target"]) == (power, {"type": "Any"})
    renewal = _one("Foul Renewal", "Pump")
    lost = _ref("PropertyAggregate", property="Toughness", **_THIS_WAY)
    minus = {"type": "Multiply", "factor": -1, "inner": _at_least_0(lost)}
    assert renewal["power"] == {"type": "Quantity", "value": minus}
    assert renewal["toughness"] == renewal["power"]


@pytest.mark.parametrize("name", ["Impelled Giant", "Keldon Battlewagon"])
def test_the_power_of_the_creature_the_cost_tapped(name):
    power = _ref("Power", scope=_of("CostPaidObject"))
    pump = _one(name, "Pump")
    assert pump["power"] == {"type": "Quantity", "value": _at_least_0(power)}
    assert pump["toughness"] == {"type": "Fixed", "value": 0}


def test_unerring_sling_deals_the_tapped_creatures_power():
    damage = _one("Unerring Sling", "DealDamage")
    assert damage["amount"] == _ref("Power", scope=_of("CostPaidObject"))
    either = damage["target"]["filters"]
    flying = {"type": "WithKeyword", "value": "Flying"}
    assert [f["properties"] for f in either] == [
        [_of("Attacking"), flying],
        [_of("Blocking"), flying],
    ]


def test_tangled_colony_makes_a_rat_for_each_damage():
    rats = _one("Tangled Colony", "Token")
    assert rats["count"] == _ref(
        "DamageDealtThisTurn", source=_of("Any"), target=_of("SelfRef")
    )
    (quoted,) = rats["static_abilities"]
    assert (quoted["mode"], quoted["affected"]) == ("CantBlock", _of("SelfRef"))


def test_lich_lord_of_unx_does_both_by_its_zombies():
    lose, mill = _one("Lich Lord of Unx", "LoseLife"), _one("Lich Lord of Unx", "Mill")
    assert lose["amount"] == mill["count"]
    zombies = lose["amount"]["qty"]
    assert zombies["type"] == "ObjectCount"
    assert zombies["filter"]["type_filters"] == [{"Subtype": "Zombie"}]
    assert (lose["target"], mill["target"]["type"]) == (_of("Player"), "DeclaredPlayer")


def test_zenith_flare_counts_cards_by_a_keyword_in_both_instructions():
    """Phase keeps "where X is ..." alone for the first and the whole for the second."""
    cycling = {"type": "HasKeywordKind", "value": "Cycling"}
    cards = {
        "type": "Typed",
        "type_filters": ["Card"],
        "controller": "You",
        "properties": [cycling, {"type": "InZone", "zone": "Graveyard"}],
    }
    many = _ref("ObjectCount", filter=cards)
    assert _one("Zenith Flare", "DealDamage")["amount"] == many
    assert _one("Zenith Flare", "GainLife")["amount"] == many


def _to_player(controller: str) -> dict:
    whose = {"type_filters": [], "controller": controller, "properties": []}
    return {"type": "And", "filters": [_of("Player"), {"type": "Typed", **whose}]}


_PAIRS = _ref(
    "ObjectCountDistinct",
    filter={
        "type": "Typed",
        "type_filters": ["Permanent"],
        "controller": "You",
        "properties": [{"type": "ColorCount", "comparator": "EQ", "count": 2}],
    },
    qualities=["Color"],
)


def test_niv_mizzet_guildpact_does_three_things_by_the_color_pairs():
    """Permanents of two colors each differ in their colors where they differ in their
    pair (CR 105.5): phase's distinct count, by colors."""
    name = "Niv-Mizzet, Guildpact"
    damage, draw, life = _effects(name)
    assert damage == {"type": "DealDamage", "amount": _PAIRS, "target": _of("Any")}
    assert draw == {"type": "Draw", "count": _PAIRS, "target": _of("Player")}
    assert (life["type"], life["amount"]) == ("GainLife", _PAIRS)
    # both rest on the count alone: he is of five colors, and no pair himself
    keys = {(s.key, s.scope) for s in test_signals(name)}
    assert {("multicolor_matters", "you"), ("draw_for_each", "you")} <= keys


@pytest.mark.parametrize(
    ("name", "said", "differ"),
    [
        ("Lunar Insight", "for each different mana value among", "ManaValue"),
        ("Sudden Insight", "for each different mana value among", "ManaValue"),
        ("Golden Ratio", "for each different power among", "Power"),
    ],
)
def test_the_color_pairs_in_the_place_of_what_phase_counts(name, said, differ):
    """A sentence phase reads, as our grammar reads it and with the pairs in it: the
    quality counted and the kind of permanent are all that changes."""
    [phases] = [r["abilities"][0]["effect"] for r in test_phase_records(name)]
    words = test_card(name)["oracle_text"].split("\n")[0]
    assert said in words
    assert phases["count"]["qty"]["qualities"] == [differ]
    read = _read(words)
    assert read is not None
    [clause] = read.clauses
    assert clause.body.effect == phases
    front = words[: words.index(said)]
    pairs = "for each different color pair among permanents you control that are"
    exchanged = _read(f"{front}{pairs} exactly two colors.")
    assert exchanged is not None
    assert exchanged.clauses[0].body.effect == {**phases, "count": _PAIRS}


def test_the_damage_dealt_to_a_player_this_turn():
    """Phase took the "this turn" off its end for how long the instruction lasts."""
    faeries = _one("Notorious Throng", "Token")
    dealt = _ref(
        "DamageDealtThisTurn", source=_of("Any"), target=_to_player("Opponent")
    )
    assert faeries["count"] == dealt
    to_you = _ref("DamageDealtThisTurn", source=_of("Any"), target=_to_player("You"))
    assert _one("Simulacrum", "GainLife")["amount"] == to_you
    assert _one("Simulacrum", "DealDamage")["amount"] == to_you
    for rec in map(read_own_words, test_phase_records("Simulacrum")):
        assert rec["abilities"][0]["duration"] is None


# invariant: what no rule of ours may write
@pytest.mark.parametrize(
    "name",
    [
        "Blazing Effigy",  # "by other sources named Blazing Effigy"
        "Grothama, All-Devouring",  # "by sources they controlled"
        "Reverse Polarity",  # "so far this turn by artifacts"
        "Whipkeeper",  # "already dealt to it", a target: no record holds that
        "Anzrag's Rampage",  # "put into graveyards from the battlefield this turn"
        "Fall of Cair Andros",  # "that excess damage" of the event
        "Officious Interrogation",  # "creatures those players control"
        "Velukan Dragon",  # "the result minus 1"
    ],
)
def test_an_amount_no_form_of_phases_holds_is_left(name):
    for rec in test_phase_records(name):
        assert read_own_words(rec) is rec


def test_general_tazri_counts_the_colors_of_the_group_it_boosts():
    boost = _one("General Tazri", "PumpAll")
    counted = boost["power"]["value"]["inner"]["qty"]
    assert counted["type"] == "DistinctColorsAmong"
    assert counted["source"] == {"type": "Objects", "filter": boost["target"]}


# ── What each arm reads, and the sentence next to it that it does not ────────


@pytest.mark.parametrize(
    ("words", "amount"),
    [
        (
            "Draw X cards, where X is the number of creature cards in your graveyard.",
            _ref(
                "ZoneCardCount",
                zone="Graveyard",
                card_types=["Creature"],
                scope="Controller",
            ),
        ),
        (
            "Draw cards equal to the number of cards in your hand.",
            _ref("HandSize", player=YOU),
        ),
        (
            "Draw cards equal to twice the number of cards in your hand.",
            {
                "type": "Multiply",
                "factor": 2,
                "inner": _ref("HandSize", player=YOU),
            },
        ),
        (
            "Draw X cards, where X is 2 plus the number of cards in your hand.",
            {"type": "Offset", "inner": _ref("HandSize", player=YOU), "offset": 2},
        ),
        ("Draw cards equal to ~'s power.", _ref("Power", scope=_of("Source"))),
    ],
)
def test_an_amount_is_phases_own_node(words, amount):
    read = _read(words)
    assert read is not None
    assert read.clauses[0].body.effect["count"] == amount


@pytest.mark.parametrize(
    ("near", "read"),
    [
        # what counts it is not told, or stands in another place
        ("Draw X cards, where X is that much.", "Draw X cards, where X is ~'s power."),
        (
            "Draw cards equal to twice X.",
            "Draw cards equal to twice ~'s power.",
        ),
        (
            (
                "You gain life equal to the number of colors of mana spent to cast this "
                "spell."
            ),
            "You gain life equal to the number of colors among permanents you control.",
        ),
        # Anzrag's Rampage: no record of phase's holds the amount
        (
            (
                "You gain life equal to the number of artifacts that were put into "
                "graveyards from the battlefield this turn."
            ),
            "You gain life equal to the number of artifacts on the battlefield.",
        ),
        # Reverse Polarity, Whipkeeper: whose damage, and to an object of the words
        (
            (
                "You gain X life, where X is twice the damage dealt to you so far this "
                "turn by artifacts."
            ),
            "You gain X life, where X is twice the damage dealt to you this turn.",
        ),
        (
            (
                "~ deals damage to target creature equal to the damage already dealt to it "
                "this turn."
            ),
            (
                "~ deals damage to target creature equal to the damage dealt to ~ this "
                "turn."
            ),
        ),
        # Officious Interrogation: whose they are is not told
        (
            (
                "Investigate X times, where X is the number of creatures those players "
                "control."
            ),
            "Draw X cards, where X is the number of creatures your opponents control.",
        ),
        # "its" with nothing named, or the size of something no cost took
        ("You gain life equal to its power.", "You gain life equal to ~'s power."),
        (
            "~ deals damage equal to the tapped creature's power to any target.",
            "~ deals damage equal to ~'s power to any target.",
        ),
        (
            (
                "~ deals damage equal to the power of the card returned this way to any "
                "target."
            ),
            "Return target creature card from your graveyard to your hand.",
        ),
        # two amounts: the second is nobody's yet
        (
            (
                "Target creature gets +X/+Y until end of turn, where X is its power and Y "
                "is its toughness."
            ),
            "Target creature gets +X/+0 until end of turn, where X is its power.",
        ),
        # an instruction that is itself counted is not counted again
        (
            "Draw X cards for each creature you control, where X is ~'s power.",
            "Draw two cards for each creature you control.",
        ),
        (
            "Draw a card for each creature that died this turn.",
            "Draw a card for each creature you control.",
        ),
        (
            "Draw a card for each card with cycling in all graveyards.",
            "Draw a card for each card with cycling in your graveyard.",
        ),
        # a pair is of two colors (CR 105.5): a permanent of one or of three has none
        (
            "Draw a card for each different color pair among permanents you control.",
            "Draw a card for each different power among creatures you control.",
        ),
        (
            f"{X_PAIRS} exactly three colors.",
            f"{X_PAIRS} exactly two colors.",
        ),
        (
            "Draw a card for each different name among creatures you control.",
            "Draw a card for each different mana value among creatures you control.",
        ),
        # an X and what tells it go together
        ("Draw X cards.", "Draw X cards, where X is ~'s power."),
        ("Draw two cards, where X is ~'s power.", "Draw two cards."),
        (
            "Draw X cards, where X is ~'s power, then you gain X life.",
            "Draw X cards, then you gain X life, where X is ~'s power.",
        ),
        # the quote of another ability
        (
            'Create a 1/1 black Rat creature token with "~ can\'t attack."',
            'Create a 1/1 black Rat creature token with "~ can\'t block."',
        ),
    ],
)
def test_a_near_sentence_is_refused(near, read):
    assert _read(read) is not None
    assert _read(near) is None


def test_each_instruction_of_one_x_gets_the_amount():
    read = _read("Draw X cards, then you gain X life, where X is ~'s power.")
    assert read is not None
    draw, life = (c.body.effect for c in read.clauses)
    assert draw["count"] == life["amount"] == _ref("Power", scope=_of("Source"))


@pytest.mark.parametrize(
    ("cost", "word"),
    [
        ({"type": "Sacrifice", "target": _of("Any"), "count": 1}, "sacrificed"),
        ({"type": "Sacrifice", "target": _of("Any"), "count": 2}, None),
        ({"type": "Sacrifice", "target": _of("SelfRef"), "count": 1}, None),
        ({"type": "Tap"}, None),
    ],
)
def test_the_word_for_what_the_cost_took(cost, word):
    assert oracle.context.paid_as(cost) == word


# ── Phase reads it: take the arm's note to phase out of the open ones ────────


# invariant: a canary on phase's own record
@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    "name",
    [
        "Candlekeep Inspiration",
        "Foul Renewal",
        "General Tazri",
        "Impelled Giant",
        "Lich Lord of Unx",
        "Morgue Burst",
        "Niv-Mizzet, Guildpact",
        "Notorious Throng",
        "Simulacrum",
        "Tangled Colony",
        "Unerring Sling",
        "Zenith Flare",
    ],
)
def test_parked_amount_canary(name):
    held = json.dumps(test_phase_records(name))
    assert "Unimplemented" in held
